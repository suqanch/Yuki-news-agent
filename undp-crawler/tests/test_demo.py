import io
from contextlib import redirect_stdout
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from config import TIMEZONE
from demo import main, run_demo
from processing.window import PublicationWindow
from storage.export import validate_archive
from storage.files import read_json, write_json

END = datetime(2027, 1, 1, 12, tzinfo=TIMEZONE)


def article(article_id, stamp, *, verified=True):
    return dict(
        source_id="economy",
        institution="Economy",
        article_id=article_id,
        source_url=f"https://egov.kg/{article_id}",
        published_at=stamp,
        published_at_raw=stamp,
        date_evidence="API publishedAt",
        timezone_verified=verified,
        date_precision="date" if len(stamp) == 10 else "datetime",
        content_status="full_text",
        content={"ru": "Article", "kg": None, "en": None},
        title={"ru": "Title", "kg": None, "en": None},
        raw_file="raw/detail.json",
        attachments=[],
        collection_method="httpx_api",
        validation_status="verified",
    )


class DemoTests(unittest.TestCase):
    def test_window_crosses_year_and_has_half_open_boundaries(self):
        window = PublicationWindow.last_48_hours(END)
        self.assertEqual(
            window.dates(), (date(2026, 12, 30), date(2026, 12, 31), date(2027, 1, 1))
        )
        decisions = {
            "2026-12-30T05:59:59Z": "outside",
            "2026-12-30T06:00:00Z": "include",
            "2027-01-01T05:59:59.999Z": "include",
            "2027-01-01T06:00:00Z": "outside",
            "2026-12-30": "review",
            "2026-12-31": "include",
            "2027-01-01": "review",
        }
        for stamp, expected in decisions.items():
            with self.subTest(stamp=stamp):
                self.assertEqual(window.classify(article("1", stamp))[0], expected)
        self.assertEqual(
            window.classify(article("1", "2026-12-31T12:00:00+06:00", verified=False))[
                0
            ],
            "review",
        )
        midnight = PublicationWindow.last_48_hours(
            datetime(2027, 1, 1, tzinfo=TIMEZONE)
        )
        self.assertEqual(midnight.dates(), (date(2026, 12, 30), date(2026, 12, 31)))

    def test_captured_technical_stdout_does_not_capture_console(self):
        from demo_display import Dashboard

        console_output, technical = io.StringIO(), io.StringIO()
        window = PublicationWindow.last_48_hours(END)
        with redirect_stdout(console_output):
            view = Dashboard(window, ["economy"], no_live=True, no_color=True)
            with redirect_stdout(technical):
                view.stage("筛选时间窗口")
        self.assertIn("筛选时间窗口", console_output.getvalue())
        self.assertEqual(technical.getvalue(), "")

    def test_mock_daily_collectors_then_real_rolling_export_and_plain_display(self):
        window = PublicationWindow.last_48_hours(END)
        selected = [
            dict(source_id="economy", publisher="Economy"),
            dict(source_id="president", publisher="President"),
        ]
        output = io.StringIO()

        def daily(day, folder, survey, *, source_ids, on_source, legacy_access):
            self.assertFalse(survey.exists())
            self.assertEqual(source_ids, {"economy", "president"})
            on_source("economy", None)
            stamp = day.isoformat()
            if day == date(2026, 12, 30):
                items = [
                    article("before", stamp + "T08:00:00+06:00"),
                    article("uncertain", stamp),
                ]
            elif day == date(2026, 12, 31):
                items = [
                    article("one", stamp + "T12:00:00+06:00"),
                    article("two", stamp),
                ]
            else:
                items = [article("at-end", stamp + "T12:00:00+06:00")]
            for item in items:
                write_json(
                    folder / "articles" / f"economy-{item['article_id']}.json", item
                )
            print("raw technical collector stderr/stdout")
            on_source("economy", dict(access_status="success", errors=[]))
            on_source("president", None)
            on_source(
                "president",
                dict(access_status="inaccessible", errors=["robots disallow"]),
            )

        with (
            TemporaryDirectory() as root,
            patch("demo.run", side_effect=daily) as mocked,
        ):
            history = Path(root) / "existing-history"
            history.mkdir()
            sentinel = history / "keep.txt"
            sentinel.write_text("unchanged")
            folder = run_demo(
                window,
                selected,
                Path(root) / "runs",
                lang="zh",
                no_color=True,
                no_live=True,
                stream=output,
            )
            self.assertEqual(mocked.call_count, 3)
            self.assertEqual(sentinel.read_text(), "unchanged")
            self.assertIn("raw technical collector", (folder / "run.log").read_text())
            self.assertNotIn("raw technical collector", output.getvalue())
            self.assertNotIn("\x1b[", output.getvalue())
            self.assertIn("6/6", output.getvalue())
            self.assertIn("运行完成", output.getvalue())
            manifest = validate_archive(folder / "undp_articles_48h.zip")
            self.assertEqual(manifest["record_count"], 2)
            self.assertEqual(manifest["review_count"], 1)
            self.assertEqual(manifest["source_count"], 2)
            stats = read_json(folder / "source_coverage.json", [])
            self.assertEqual(
                {row["source_id"]: row["status"] for row in stats},
                {"economy": "review", "president": "restricted"},
            )
            self.assertEqual(stats[0]["languages"], {"ru": 2})
            self.assertTrue(
                read_json(folder / "articles" / "economy-one.json", {})[
                    "raw_file"
                ].startswith("daily/")
            )

    def test_cli_defaults_to_english_and_can_select_chinese(self):
        for args, expected in (([], "en"), (["--lang", "zh"], "zh")):
            with (
                self.subTest(args=args),
                patch("sys.argv", ["demo", *args]),
                patch("demo.run_demo") as demo,
            ):
                self.assertEqual(main(), 0)
                self.assertEqual(demo.call_args.kwargs["lang"], expected)

    def test_english_run_localizes_progress_summary_and_zip_readme(self):
        output = io.StringIO()
        window = PublicationWindow.last_48_hours(END)

        def daily(day, folder, survey, *, source_ids, on_source, legacy_access):
            on_source("economy", None)
            if day == date(2026, 12, 31):
                write_json(
                    folder / "articles" / "economy-one.json",
                    article("one", "2026-12-31T12:00:00+06:00"),
                )
            on_source("economy", {"access_status": "success", "errors": []})

        with TemporaryDirectory() as temp, patch("demo.run", side_effect=daily):
            folder = run_demo(
                window,
                [{"source_id": "economy", "publisher": "Economy"}],
                Path(temp),
                lang="en",
                no_live=True,
                no_color=True,
                stream=output,
            )
            log = output.getvalue()
            for label in (
                "Public news collection",
                "Collecting",
                "Filtering the exact",
                "Run complete",
                "Validation passed",
                "In window 1",
            ):
                self.assertIn(label, log)
            self.assertNotRegex(log, "[一-龯]")
            package = folder / "undp_articles_48h.zip"
            self.assertEqual(validate_archive(package)["record_count"], 1)
            with ZipFile(package) as archive:
                self.assertIn(b"Article Evidence Package", archive.read("README.md"))
