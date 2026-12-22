"""筛选、验证和合并同一机构的官方文章。"""

import json

from config import INSTITUTIONS, LANGUAGES
from models import ArticleInput, CollectionContext
from processing.dates import in_window, normalize_published_at, now
from storage.attachments import save_attachments
from storage.files import calculate_sha256, read_json, write_json


def _count_article(ctx: CollectionContext, article_id: str) -> None:
    ctx.stats["articles_in_date_range"] += 1
    if article_id in ctx.seen:
        ctx.stats["duplicates"] += 1
    ctx.seen.add(article_id)


def _build_article(
    ctx: CollectionContext,
    article: dict,
    item: ArticleInput,
    published: str,
    verified: bool,
) -> dict:
    """缺失的语言沿用历史值，保留所有已关联的原始响应。"""
    article_id = str(item.article_id)
    raw, evidence, url = item.raw, item.evidence, item.source_url
    language_urls, titles, texts = item.language_urls, item.titles, item.texts
    raw_file, extra_files, updated = item.raw_file, item.extra_files, item.updated
    if article and article["published_at"][:10] != published[:10]:
        raise ValueError("date conflict")
    for name, values in [
        ("language_urls", language_urls),
        ("title", titles),
        ("content", texts),
    ]:
        old = article.get(name, {})
        article[name] = {
            language: values.get(language) or old.get(language)
            for language in LANGUAGES
        }
    files = list(dict.fromkeys(article.get("raw_files", []) + [raw_file, *extra_files]))
    article.update(
        source_id=ctx.source_id,
        institution=INSTITUTIONS[ctx.source_id],
        article_id=article_id,
        source_url=article.get("source_url") or url,
        published_at_raw=raw,
        published_at=published,
        date_precision="date" if len(published) == 10 else "datetime",
        date_evidence=evidence,
        timezone_verified=verified,
        timezone_assumption=(
            None if verified else "Asia/Bishkek, institution local calendar"
        ),
        updated_at=updated,
        event_date=None,
        fetched_at=now(),
        collection_method=ctx.stats["collection_method"],
        raw_file=raw_file,
        raw_files=files,
        content_hash=calculate_sha256(
            json.dumps(article["content"], sort_keys=True).encode()
        ),
        validation_status=(
            "date_only"
            if len(published) == 10
            else ("verified_offset" if verified else "local_time_assumed")
        ),
    )
    return article


def process_article(ctx: CollectionContext, item: ArticleInput) -> None:
    """异日记录跳过，证据不足的保留待核查，合格记录按机构和 ID 合并。"""
    ctx.stats["articles_discovered"] += 1
    article_id = str(item.article_id)
    try:
        published, verified = normalize_published_at(item.raw)
    except ValueError:
        published, verified = None, False
    if published and not in_window(published, ctx.target_date):
        return
    if not published or not article_id.isdigit() or not any(item.texts.values()):
        ctx.reviews.append(
            dict(
                source_id=ctx.source_id,
                article_id=article_id,
                source_url=item.source_url,
                published_at_raw=item.raw,
                raw_file=item.raw_file,
                reason="missing date, id or body",
            )
        )
        return
    _count_article(ctx, article_id)
    path = ctx.output_dir / "articles" / f"{ctx.source_id}-{article_id}.json"
    article = _build_article(ctx, read_json(path, {}), item, published, verified)
    article["attachments"] = save_attachments(
        ctx, item.source_url, item.links, article.get("attachments", [])
    )
    write_json(path, article)
