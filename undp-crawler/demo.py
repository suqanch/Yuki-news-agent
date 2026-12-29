"""运行最近 48 小时的采集演示，并导出独立数据包。"""

import argparse
from collections import Counter, defaultdict
from contextlib import closing, contextmanager, redirect_stderr, redirect_stdout
from datetime import datetime
import logging
from pathlib import Path
from tempfile import mkdtemp
from time import monotonic
import traceback

from access import Access
from config import TIMEZONE
from demo_display import Dashboard
from demo_locale import DEFAULT_LANGUAGE
from full import run, runnable_sources
from processing.window import PublicationWindow
from storage.export import export_archive
from storage.files import read_json, write_json
from storage.reports import _manifest

PROJECT = Path(__file__).resolve().parent


def outcome(report: dict) -> str:
    status = report.get("access_status") or report.get("status")
    errors = " ".join(messages(report)).lower()
    limited = any(
        token in errors
        for token in (
            "robots disallow",
            "http 401",
            "http 403",
            "http 451",
            "401 unauthorized",
            "403 forbidden",
            "451 unavailable",
            "429",
            "robots 401",
            "robots 403",
            "robots 451",
        )
    )
    if status == "restricted" or (
        limited and status in {"failed", "parse_failed", "unreachable", "inaccessible"}
    ):
        return "restricted"
    if status in {"failed", "parse_failed", "inaccessible", "unreachable"}:
        return "failed"
    if status in {"success", "no_articles", "complete"}:
        return "success"
    return "partial" if status == "partial" else "review"


def messages(report: dict) -> list[str]:
    return [
        str(value) for value in (report.get("failures") or report.get("errors") or [])
    ]


def full_text(article: dict) -> bool:
    return article.get("content_status", "full_text") == "full_text" and any(
        article["content"].values()
    )


def read_articles(folder: Path, sid=None):
    pattern = "*.json" if sid is None else f"{sid}-*.json"
    return [read_json(path, {}) for path in sorted((folder / "articles").glob(pattern))]


def relocate_paths(row: dict, day: str) -> dict:
    prefix = Path("daily") / day
    result = dict(row)
    if result.get("raw_file"):
        result["raw_file"] = str(prefix / result["raw_file"])
    if result.get("raw_files"):
        result["raw_files"] = [str(prefix / path) for path in result["raw_files"]]
    if "attachments" in result:
        result["attachments"] = [
            {**item, "file": str(prefix / item["file"])} if item.get("file") else item
            for item in result["attachments"]
        ]
    return result


def review_article(article, reason):
    return {
        key: article.get(key)
        for key in (
            "source_id",
            "article_id",
            "source_url",
            "title",
            "raw_file",
            "published_at",
            "published_at_raw",
        )
    } | {"reason": reason}


def aggregate(
    folder: Path, window: PublicationWindow, selected: list[dict], attempts: dict
):
    """合并当次运行的日归档，所有正式文章重新核验发布时间。"""
    candidates = defaultdict(list)
    archived = Counter()
    review = []
    for day in window.dates():
        stamp = day.isoformat()
        daily = folder / "daily" / stamp
        for article in read_articles(daily):
            key = (article["source_id"], str(article["article_id"]))
            candidates[key].append(relocate_paths(article, stamp))
            archived[article["source_id"]] += 1
        review.extend(
            relocate_paths(row, stamp)
            for row in read_json(daily / "needs_review.json", [])
        )

    winners = defaultdict(list)
    for (sid, aid), matches in candidates.items():
        accepted = []
        for article in matches:
            decision, reason = window.classify(article)
            if decision == "include":
                accepted.append(article)
            elif decision == "review":
                review.append(review_article(article, reason))
        if accepted and len({article["published_at"] for article in matches}) != 1:
            review.extend(
                review_article(a, "conflicting publication evidence across daily runs")
                for a in accepted
            )
            continue
        if accepted:
            best = max(
                accepted,
                key=lambda a: (
                    full_text(a),
                    sum(bool(v) for v in a["content"].values()),
                ),
            )
            write_json(folder / "articles" / f"{sid}-{aid}.json", best)
            winners[sid].append(best)

    unique_reviews = {}
    for row in review:
        key = (
            row["source_id"],
            row.get("article_id") or row.get("source_url") or row.get("raw_file"),
            row.get("reason"),
            str(row.get("published_at_raw")),
        )
        unique_reviews.setdefault(key, row)
    review = list(unique_reviews.values())
    coverage = []
    for source in selected:
        sid = source["source_id"]
        jobs = attempts[sid]
        flags = [outcome(job["result"]) for job in jobs]
        saved = winners[sid]
        needs_review = sum(row["source_id"] == sid for row in review)
        if flags and len(set(flags)) == 1:
            status = flags[0]
        else:
            status = "partial" if flags else "review"
        if needs_review:
            flags.append("review")
            if status == "success":
                status = "review"
        coverage.append(
            dict(
                source_id=sid,
                publisher=source["publisher"],
                status=status,
                daily_statuses=sorted(set(flags)),
                attempts=jobs,
                archived_count=archived[sid],
                article_count=len(saved),
                full_text=sum(full_text(item) for item in saved),
                errors=sum(len(messages(job["result"])) for job in jobs),
                reviews=needs_review,
                languages=dict(
                    Counter(
                        lang
                        for item in saved
                        for lang, text in item["content"].items()
                        if text
                    )
                ),
            )
        )
    write_json(folder / "source_coverage.json", coverage)
    write_json(folder / "needs_review.json", review)
    _manifest(folder)
    return coverage


@contextmanager
def capture_technical_log(path: Path):
    """收集脚本输出及 HTTPX 请求状态，不记录请求头或响应体。"""
    with path.open("a", encoding="utf-8", buffering=1) as stream:
        handler = logging.StreamHandler(stream)
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s")
        )
        logger = logging.getLogger("httpx")
        old_level = logger.level
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
        try:
            with redirect_stdout(stream), redirect_stderr(stream):
                yield stream
        finally:
            logger.removeHandler(handler)
            logger.setLevel(old_level)


def run_demo(
    window,
    selected,
    output_root,
    *,
    lang=DEFAULT_LANGUAGE,
    no_color=False,
    no_live=False,
    stream=None,
):
    started = monotonic()
    output_root.mkdir(parents=True, exist_ok=True)
    folder = Path(
        mkdtemp(prefix=window.end.strftime("%Y%m%dT%H%M%S-"), dir=output_root)
    ).resolve()
    log = folder / "run.log"
    ids = {row["source_id"] for row in selected}
    attempts = defaultdict(list)
    display = Dashboard(
        window,
        [row["source_id"] for row in selected],
        lang=lang,
        no_color=no_color,
        no_live=no_live,
        stream=stream,
    )
    try:
        with (
            display.show(),
            capture_technical_log(log) as technical,
            closing(Access()) as legacy_access,
        ):
            for day in window.dates():
                daily = folder / "daily" / day.isoformat()
                print(f"Collect {day}", file=technical)

                def on_source(sid, result):
                    if result is None:
                        display.source_started(sid, day)
                        return
                    attempts[sid].append({"date": day.isoformat(), "result": result})
                    daily_articles = [
                        article
                        for item in attempts[sid]
                        for article in read_articles(
                            folder / "daily" / item["date"], sid
                        )
                    ]
                    display.source_finished(
                        sid,
                        dict(
                            status=outcome(result),
                            article_count=len(daily_articles),
                            full_text=sum(
                                full_text(article) for article in daily_articles
                            ),
                            errors=sum(
                                len(messages(job["result"])) for job in attempts[sid]
                            ),
                            reviews=sum(
                                len(job["result"]["reviews"])
                                if "reviews" in job["result"]
                                else job["result"].get("needs_review", 0)
                                for job in attempts[sid]
                            ),
                        ),
                    )

                # 国别入口从现有来源登记读取。旧调查快照不参与滚动窗口。
                run(
                    day,
                    daily,
                    folder / "current_survey.json",
                    source_ids=ids,
                    on_source=on_source,
                    legacy_access=legacy_access,
                )
            display.stage("filter")
            rows = aggregate(folder, window, selected, attempts)
            display.stage("export")
            archive = folder / "undp_articles_48h.zip"
            validation = export_archive(
                folder, archive, window.end.date(), window=window, readme_language=lang
            )
            write_json(folder / "package_validation.json", validation)
            print(validation, file=technical)
    except BaseException:
        with log.open("a", encoding="utf-8") as technical:
            traceback.print_exc(file=technical)
        display.console.print(display.copy["incomplete"].format(folder=folder))
        raise
    display.finish(rows, archive, validation, monotonic() - started, log)
    return folder


def main():
    parser = argparse.ArgumentParser(
        description="Collect the last 48 hours of UNDP news / 采集最近 48 小时新闻"
    )
    available = runnable_sources()
    names = [row["source_id"] for row in available]
    parser.add_argument(
        "--source", action="append", choices=names, help="只运行指定来源，可重复"
    )
    parser.add_argument(
        "--lang",
        choices=("zh", "en"),
        default=DEFAULT_LANGUAGE,
        help=f"Display language / 展示语言 (default: {DEFAULT_LANGUAGE})",
    )
    parser.add_argument("--no-color", action="store_true", help="关闭 ANSI 颜色")
    parser.add_argument("--no-live", action="store_true", help="逐行输出，禁用屏幕刷新")
    parser.add_argument("--output-root", type=Path, default=PROJECT / "data" / "demo")
    args = parser.parse_args()
    selected = [
        row for row in available if not args.source or row["source_id"] in args.source
    ]
    try:
        run_demo(
            PublicationWindow.last_48_hours(datetime.now(TIMEZONE)),
            selected,
            args.output_root,
            lang=args.lang,
            no_color=args.no_color,
            no_live=args.no_live,
        )
    except KeyboardInterrupt:
        return 130
    except Exception:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
