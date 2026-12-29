"""来源调度、故障隔离和运行统计。"""

from contextlib import closing, nullcontext
from datetime import date
from pathlib import Path

import httpx

from access import Access
from collectors import cabinet, nbkr, parliament, president
from collectors.egov import EgovCollector
from config import LANGUAGES, MINISTRIES, URLS
from models import CollectionContext
from processing.dates import now
from storage.files import read_json
from storage.reports import write_reports


def run_crawler(
    target_date: date, source_id: str | None = None, output_root: Path = Path("data"),
    *, output_dir: Path | None = None, access: Access | None = None
) -> dict[str, dict]:
    """每次调用新建客户端，每个来源新建独立上下文。"""
    output_dir = output_dir or output_root / target_date.isoformat()
    results = {}
    with (closing(Access()) if access is None else nullcontext(access)) as client:
        for source in [source_id] if source_id else URLS:
            ctx = CollectionContext(source, target_date, output_dir, client)
            results[source] = run_source(ctx)
    return results


def run_source(ctx: CollectionContext) -> dict:
    """单站失败仍写入其状态，并允许下一个来源继续运行。"""
    collectors = {
        "nbkr": nbkr.collect,
        "cabinet": cabinet.collect,
        "parliament": parliament.collect,
        "president": president.collect,
    }
    stats = ctx.stats
    try:
        collect = (
            EgovCollector().collect
            if ctx.source_id in MINISTRIES
            else collectors[ctx.source_id]
        )
        collect(ctx)
        stats["access_status"] = (
            "partial"
            if ctx.reviews or stats["errors"]
            else ("success" if ctx.seen else "no_articles")
        )
    except Exception as e:
        ctx.record_error(e)
        stats["access_status"] = (
            "partial"
            if ctx.seen
            else (
                "inaccessible"
                if isinstance(e, httpx.HTTPError) or "robots" in str(e)
                else "failed"
            )
        )
        if isinstance(e, httpx.HTTPError):
            stats["failed_downloads"] += 1
    stats["languages"] = {
        language: sum(
            bool(
                read_json(
                    ctx.output_dir / "articles" / f"{ctx.source_id}-{article_id}.json",
                    {},
                )["content"][language]
            )
            for article_id in ctx.seen
        )
        for language in LANGUAGES
    }
    if ctx.source_id == "digital" and stats["access_status"] == "no_articles":
        stats["access_status"] = "partial"
        ctx.record_error(
            "portal empty for date; independent website unavailable during probe"
        )
    stats.update(
        articles_downloaded=len(ctx.seen), needs_review=len(ctx.reviews), run_at=now()
    )

    write_reports(ctx)
    print(ctx.source_id, stats, flush=True)
    return stats
