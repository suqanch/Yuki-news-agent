import re

from config import EGOV, LANGUAGES
from models import ArticleInput, CollectionContext
from processing.article import process_article
from processing.dates import normalize_published_at
from processing.text import clean_html, extract_links
from storage.files import save_raw_response


class EgovCollector:
    """统一门户的四个部门共用相同分页与多语言字段。"""

    def collect(self, ctx: CollectionContext) -> None:
        """检查返回的部门代码、页码与排序，再判断是否提前结束。"""
        ministry = ctx.source_id
        target_day = ctx.target_date.isoformat()
        page_number = older_pages = 0
        previous = None
        ordered = True
        ids = set()
        while True:
            response = ctx.access.egov_page(ministry, page_number)
            payload = response.json()
            raw_file = save_raw_response(ctx, response, str(page_number))
            rows = payload["content"]
            if (
                payload["page"] != page_number
                or len(rows) != payload["numberOfElements"]
                or (not rows and payload["totalElements"])
            ):
                raise ValueError("pagination mismatch")
            dates = []
            for item in rows:
                if item["ministryPath"] != ministry:
                    raise ValueError("ministry mismatch")
                article_id = item["id"]
                if article_id in ids:
                    ordered = False
                ids.add(article_id)
                raw = item.get("publishedAt")
                try:
                    published = normalize_published_at(raw)[0]
                except ValueError:
                    published = None
                if (
                    not published
                    or item.get("pinned")
                    or (previous and published > previous)
                ):
                    ordered = False
                previous = published
                dates.append(published)

                _process_item(ctx, item, raw_file, published)
            page_number += 1
            # 连续整页早于目标日，且已核查跨页顺序、置顶和重复 ID。
            older_pages = (
                older_pages + 1
                if ordered
                and dates
                and all(published[:10] < target_day for published in dates)
                else 0
            )
            if page_number >= payload["totalPages"] or older_pages >= 2:
                break


def _fields(item: dict, field: str) -> dict:
    return {language: item.get(field + language.title()) for language in LANGUAGES}


def _process_item(
    ctx: CollectionContext, item: dict, raw_file: str, published: str | None
) -> None:
    """按语言提取正文和可下载链接，保留无直链的附件警告。"""
    ministry = ctx.source_id
    article_id = item["id"]
    raw = item.get("publishedAt")
    target_day = ctx.target_date.isoformat()
    html = _fields(item, "content")
    texts = {language: clean_html(markup) for language, markup in html.items()}
    links = [link_url for markup in html.values() for link_url in extract_links(markup)]
    if published and published[:10] == target_day:
        for group in _fields(item, "fileAttachments").values():
            for attachment in group or []:
                link = (
                    attachment.get("url")
                    if isinstance(attachment, dict)
                    else attachment
                )
                if link:
                    links.append(link)
                if not link or not re.search(r"\.(pdf|docx?|xlsx?|zip)$", link, re.I):
                    ctx.record_error("inspect attachment metadata " + str(article_id))
    process_article(
        ctx,
        ArticleInput(
            article_id=article_id,
            raw=raw,
            evidence="API publishedAt",
            language_urls={
                language: f"{EGOV}/{language}/ministry/{ministry}/news/{article_id}"
                for language in LANGUAGES
                if texts[language]
            },
            titles=_fields(item, "title"),
            texts=texts,
            raw_file=raw_file,
            links=links,
            updated=item.get("updatedAt"),
        ),
    )
