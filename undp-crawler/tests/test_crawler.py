"""本地测试，所有写操作都指向临时目录。"""

import csv
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import httpx

from access import Access
from models import ArticleInput, CollectionContext
from processing.article import process_article
from processing.dates import in_window, normalize_published_at
from processing.text import clean_html
from runner import run_crawler, run_source
from storage.files import read_json
from storage.reports import write_reports

DAY = date(2026, 12, 17)


def csv_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def page(
    number: int, stamp: str | None, total: int = 5, pinned: bool = False
) -> httpx.Response:
    item = dict(
        id=number,
        ministryPath="economy",
        publishedAt=stamp,
        titleRu="А",
        contentRu="<p>Б</p><p>В</p>",
        contentKg="Ө",
        pinned=pinned,
    )
    return httpx.Response(
        200,
        json=dict(
            page=number,
            totalPages=total,
            totalElements=total,
            numberOfElements=1,
            content=[item],
        ),
    )


class Checks(unittest.TestCase):
    def setUp(self) -> None:
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name)
        self.access = Mock(spec=Access)
        self.ctx = CollectionContext("economy", DAY, self.output, self.access)

    def test_window(self):
        for raw, expected in [
            ("2026-12-16T17:59:59.999Z", False),
            ("2026-12-16T18:00:00Z", True),
            ("2026-12-17T17:59:59.999Z", True),
            ("2026-12-17T18:00:00Z", False),
            ("2026-12-16", False),
            ("17.12.2026", True),
            ("2026-12-18", False),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(
                    in_window(normalize_published_at(raw)[0], DAY), expected
                )

    def test_timezone_precision(self):
        self.assertEqual(normalize_published_at("17.12.2026"), ("2026-12-17", False))
        self.assertEqual(
            normalize_published_at("2026-12-16T18:00:00Z"),
            ("2026-12-17T00:00:00+06:00", True),
        )
        self.assertEqual(
            normalize_published_at("2026-12-17T03:15:00"),
            ("2026-12-17T03:15:00+06:00", False),
        )

    def test_pages(self):
        dates = ["2026-12-18", "2026-12-17", None, "2026-12-16", "2026-12-16"]
        for _ in range(2):
            self.access.egov_page.side_effect = [
                page(i, stamp) for i, stamp in enumerate(dates)
            ]
            stats = run_source(
                CollectionContext("economy", DAY, self.output, self.access)
            )
            self.assertEqual((stats["needs_review"], stats["pages_fetched"]), (1, 5))
            self.assertEqual(len(csv_rows(self.output / "manifest.csv")), 1)
            self.assertEqual(len(csv_rows(self.output / "needs_review.csv")), 1)
        self.assertEqual(len(list((self.output / "articles").glob("*.json"))), 1)
        article = read_json(self.output / "articles/economy-1.json", {})
        self.assertEqual(article["content"], {"ru": "Б\n\nВ", "kg": "Ө", "en": None})
        self.assertEqual(len(article["raw_files"]), 1)

    def test_early_stop(self):
        self.access.egov_page.side_effect = [
            page(i, stamp)
            for i, stamp in enumerate(["2026-12-17", "2026-12-16", "2026-12-15"])
        ]
        self.assertEqual(run_source(self.ctx)["access_status"], "success")
        self.assertEqual(self.access.egov_page.call_count, 3)

    def test_pinned_disables_early_stop(self):
        self.access.egov_page.side_effect = [
            page(0, "2026-12-15", 3, True),
            page(1, "2026-12-14", 3),
            page(2, "2026-12-17", 3),
        ]
        self.assertEqual(run_source(self.ctx)["articles_downloaded"], 1)
        self.assertEqual(self.ctx.seen, {"2"})

    def test_merge_and_isolation(self):
        for lang in ["ru", "kg"]:
            process_article(
                self.ctx,
                ArticleInput(
                    article_id=1,
                    raw=DAY.isoformat(),
                    evidence="list",
                    language_urls={lang: "https://egov.kg/"},
                    titles={lang: "a,b"},
                    texts={lang: lang},
                    raw_file=lang + ".json",
                ),
            )
        write_reports(self.ctx)
        self.assertEqual(self.ctx.stats["duplicates"], 1)
        self.assertEqual(csv_rows(self.output / "manifest.csv")[0]["title"], "a,b")
        article = read_json(self.output / "articles/economy-1.json", {})
        self.assertEqual(article["content"], {"kg": "kg", "ru": "ru", "en": None})
        other = CollectionContext("finance", DAY, self.output, self.access)
        self.assertFalse(other.seen)
        self.assertIsNot(other.reviews, self.ctx.reviews)
        self.assertIsNot(other.stats["errors"], self.ctx.stats["errors"])

    def test_review_survives_failure(self):
        process_article(
            self.ctx,
            ArticleInput(
                article_id=2,
                raw="bad",
                evidence="list",
                language_urls={},
                titles={},
                texts={},
                raw_file="page.json",
            ),
        )
        write_reports(self.ctx)
        self.access.egov_page.side_effect = httpx.ConnectError("offline")
        run_source(CollectionContext("economy", DAY, self.output, self.access))
        write_reports(CollectionContext("finance", DAY, self.output, self.access))
        self.assertEqual(
            csv_rows(self.output / "needs_review.csv")[0]["article_id"], "2"
        )

    def test_failure_isolation(self):
        with (
            patch("runner.URLS", ["cabinet", "economy"]),
            patch("runner.Access", return_value=self.access),
        ):
            self.access.get.side_effect = httpx.ConnectError("offline")
            self.access.egov_page.return_value = httpx.Response(
                200,
                json=dict(
                    page=0,
                    totalPages=0,
                    totalElements=0,
                    numberOfElements=0,
                    content=[],
                ),
            )
            result = run_crawler(DAY, output_root=self.output)
        self.assertEqual(result["cabinet"]["access_status"], "inaccessible")
        self.assertEqual(result["economy"]["access_status"], "no_articles")
        self.assertEqual(
            read_json(self.output / DAY.isoformat() / "summary.json", {}), result
        )

    def test_attachment_reuse(self):
        self.access.get.return_value = httpx.Response(200, content=b"%PDF-sample")
        for _ in range(2):
            process_article(
                self.ctx,
                ArticleInput(
                    article_id=3,
                    raw=DAY.isoformat(),
                    evidence="list",
                    language_urls={"ru": "https://egov.kg/"},
                    titles={},
                    texts={"ru": "x"},
                    raw_file="page.json",
                    links=["/file.pdf", "/photo.jpg"],
                ),
            )
        self.access.get.assert_called_once_with("https://egov.kg/file.pdf")
        article = read_json(self.output / "articles/economy-3.json", {})
        self.assertEqual(article["attachments"][0]["status"], "downloaded")

    def test_text(self):
        self.assertEqual(clean_html("<script>x</script><p>Ө</p><p>Б</p>"), "Ө\n\nБ")
        self.assertIsNone(clean_html("<p></p>"))
