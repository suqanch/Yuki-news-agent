"""只读 2026-12-17 样本。网络入口被替换，临时目录初始为空。"""

import csv
import json
import re
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import httpx

from config import MINISTRIES
from runner import run_crawler

ROOT = Path(__file__).resolve().parents[1] / "data" / "2026-12-17"


def records(folder: Path) -> dict:
    with (folder / "manifest.csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    result = {}
    for row in rows:
        key = row["source_id"], row["article_id"]
        article = json.loads((folder / row["article_file"]).read_text(encoding="utf8"))
        if key in result or not all(
            (folder / path).is_file() for path in article["raw_files"]
        ):
            raise AssertionError(key)
        result[key] = article
    return result


@unittest.skipUnless((ROOT / "manifest.csv").exists(), "缺少本地历史数据")
class Replay(unittest.TestCase):
    def test_live_output(self):
        articles = records(ROOT)
        self.assertEqual(len(articles), 25)
        for number in ("53838", "53823", "53781"):
            self.assertTrue(all(articles["economy", number]["content"].values()))
        for article in articles.values():
            self.assertEqual(article["published_at"][:10], ROOT.name)
            self.assertTrue(any(article["content"].values()))

    def test_raw_replay(self):
        expected = records(ROOT)
        # 部分页面有多份快照，优先选历史文章实际引用的那一份。
        refs = {path for article in expected.values() for path in article["raw_files"]}

        def response(source, label):
            paths = sorted((ROOT / "raw" / source).glob(label + "-*"))
            path = (
                next((p for p in paths if str(p.relative_to(ROOT)) in refs), None)
                or paths[0]
            )
            return httpx.Response(
                200,
                content=path.read_bytes(),
                headers={
                    "content-type": "application/json"
                    if path.suffix == ".json"
                    else "text/html"
                },
            )

        def get(url, *args, **kwargs):
            parts = urlsplit(url)
            query = parse_qs(parts.query)
            if parts.hostname == "www.nbkr.kg" and parts.path == "/index.jsp":
                return httpx.Response(200)
            if parts.hostname == "kenesh.kg":
                label = (
                    "list" + query["page"][0]
                    if "page" in query
                    else "post" + parts.path.split("/")[-1]
                )
                return response("parliament", label)
            if parts.hostname == "www.gov.kg":
                if parts.path.endswith("/all"):
                    return response("cabinet", "list" + query.get("page", ["1"])[0])
                lang, number = re.search(
                    r"/(ru|ky|en)/post/s/(\d+)", parts.path
                ).groups()
                if lang == "en":
                    # 当时未留存英语响应，不制造替代译文。
                    raise FileNotFoundError("English response not archived")
                return response("cabinet", number + ("kg" if lang == "ky" else lang))
            raise AssertionError(url)

        def bank(ctx, host, url):
            query = parse_qs(urlsplit(url).query)
            lang = {"RUS": "ru", "ENG": "en", "KGZ": "kg"}[query["lang"][0]]
            return response("nbkr", (query.get("item") or query["news_type"])[0] + lang)

        with (
            TemporaryDirectory() as temp,
            patch("runner.Access") as access,
            patch("collectors.nbkr._fetch_page", bank),
            patch("runner.URLS", [*MINISTRIES, "nbkr", "cabinet", "parliament"]),
        ):
            access.return_value.get.side_effect = get
            access.return_value.egov_page.side_effect = lambda source, page: response(
                source, str(page)
            )
            output = Path(temp) / ROOT.name
            for _ in range(2):
                result = run_crawler(
                    date.fromisoformat(ROOT.name), output_root=Path(temp)
                )
                actual = records(output)
                self.assertEqual(actual.keys(), expected.keys())
                self.assertEqual(
                    sum(s["articles_downloaded"] for s in result.values()), 25
                )
                for key, old in expected.items():
                    for field in old.keys() - {"fetched_at", "raw_files", "raw_file"}:
                        with self.subTest(key=key, field=field):
                            self.assertEqual(actual[key][field], old[field])
                self.assertEqual(
                    (output / "manifest.csv").read_bytes(),
                    (ROOT / "manifest.csv").read_bytes(),
                )
