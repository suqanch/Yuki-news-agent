"""按来源刷新状态，保留已成功归档的文章。"""

import csv
import io
import json
from pathlib import Path

from config import LANGUAGES
from models import CollectionContext
from storage.files import atomic_write, read_json, write_json


def write_csv(path: Path, rows: list[dict], columns: str) -> None:
    """保留 CSV 字段顺序和 UTF-8 编码。"""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, columns.split(), extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    atomic_write(path, buffer.getvalue().encode())


def write_reports(ctx: CollectionContext) -> None:
    """汇总按最近一次尝试更新，清单以磁盘上的文章并集为准。"""
    output_dir = ctx.output_dir
    source_id = ctx.source_id
    stats = ctx.stats
    summary = read_json(output_dir / "summary.json", {})
    summary[source_id] = stats
    write_json(output_dir / "summary.json", summary)
    with (output_dir / "run.log").open("a", encoding="utf8") as log:
        print(source_id, json.dumps(stats, ensure_ascii=False), file=log)
    path = output_dir / "needs_review.csv"
    old = []
    if path.exists():
        with path.open(encoding="utf8", newline="") as stream:
            old = list(csv.DictReader(stream))
    preserved = [
        row
        for row in old
        if row["source_id"] != source_id
        or stats["access_status"] in ("failed", "inaccessible")
    ]
    write_csv(
        path,
        preserved + ctx.reviews,
        "source_id article_id source_url published_at_raw raw_file reason",
    )
    _manifest(output_dir)


def _manifest(output_dir: Path) -> None:
    rows = []
    for path in sorted((output_dir / "articles").glob("*.json")):
        article = read_json(path, {})
        article.update(
            title=article["title"]["ru"]
            or article["title"]["kg"]
            or article["title"]["en"],
            languages=",".join(
                language for language in LANGUAGES if article["content"][language]
            ),
            article_file=str(path.relative_to(output_dir)),
            attachment_count=len(article["attachments"]),
        )
        rows.append(article)
    write_csv(
        output_dir / "manifest.csv",
        rows,
        "institution source_id article_id title languages source_url published_at_raw published_at date_evidence collection_method article_file attachment_count validation_status",
    )
