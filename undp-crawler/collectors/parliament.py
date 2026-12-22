from config import PARLIAMENT
from models import ArticleInput, CollectionContext
from processing.article import process_article
from processing.dates import normalize_published_at
from processing.text import clean_html, extract_links
from storage.files import save_raw_response


def collect(ctx: CollectionContext) -> None:
    """议会通过列表定位候选文章，再读取双语详情。"""
    target_day = ctx.target_date.isoformat()
    page_number = older_pages = 0
    previous = None
    visited = set()
    while True:
        response = ctx.access.get(
            f"{PARLIAMENT}/api/posts?sortBy=publishDate&sortDirection=desc&page={page_number}&limit=9&category=1&lang=ru"
        )
        list_file = save_raw_response(ctx, response, "list" + str(page_number))
        payload = response.json()
        if payload["page"]["number"] != page_number:
            raise ValueError("unexpected page")
        ordinary = []
        for item in payload["content"]:
            article_id = item["id"]
            raw = item.get("publishDate")
            try:
                published = normalize_published_at(raw)[0]
            except ValueError:
                published = None
            if published and not item.get("pinned"):
                if previous and published > previous:
                    raise ValueError("non-pinned order changed")
                previous = published
                ordinary.append(published[:10])
            if article_id in visited:
                if published and published[:10] == target_day:
                    ctx.stats["duplicates"] += 1
                continue
            visited.add(article_id)
            links = {
                language: f"{PARLIAMENT}/{language}/posts/{article_id}"
                for language in ["kg", "ru"]
            }
            raw_file = list_file
            updated = None
            texts = {}
            files = []
            evidence = "list publishDate"
            if published and published[:10] == target_day:
                try:
                    detail = ctx.access.get(f"{PARLIAMENT}/api/posts/{article_id}")
                    detail_file = save_raw_response(
                        ctx, detail, "post" + str(article_id)
                    )
                    article = detail.json()
                    if article.get("id") != article_id:
                        raise ValueError("detail mismatch")
                    raw_file = detail_file
                    updated = article.get("updatedAt")
                    for language in ["kg", "ru"]:
                        html = article.get("content" + language.title())
                        texts[language] = clean_html(html)
                        files.extend(extract_links(html))
                    if article.get("publishDate"):
                        raw = article["publishDate"]
                        evidence = "detail publishDate"
                except Exception as e:
                    ctx.record_error(str(article_id) + " " + str(e))
                    ctx.stats["failed_downloads"] += 1
            process_article(
                ctx,
                ArticleInput(
                    article_id=article_id,
                    raw=raw,
                    evidence=evidence,
                    language_urls=links,
                    titles={
                        language: item.get("title" + language.title())
                        for language in links
                    },
                    texts=texts,
                    raw_file=raw_file,
                    links=files,
                    updated=updated,
                ),
            )
        # 置顶稿可出现在任意位置，仅用普通稿件判断跨页顺序。
        older_pages = older_pages + 1 if ordinary and max(ordinary) < target_day else 0
        page_number += 1
        if page_number >= payload["page"]["totalPages"] or older_pages >= 2:
            break
