import re
from datetime import date
from urllib.parse import urljoin

from scrapling import Selector

from config import URLS
from models import ArticleInput, CollectionContext
from processing.article import process_article
from processing.text import clean_html, extract_links
from storage.files import save_raw_response


def _details(
    ctx: CollectionContext,
    article_id: str,
    link: str,
    published_day: str,
    raw_file: str,
) -> None:
    variants = {"ru": link}
    titles = {}
    texts = {}
    raw_files = []
    attachments = []
    raw = None
    for language in ["ru", "kg", "en"]:
        if language not in variants:
            continue
        try:
            detail_response = ctx.access.get(variants[language])
            detail = Selector(detail_response.text)
            stamp = detail.css(
                'meta[property="article:published_timed"]::attr(content)'
            ).get()
            if language == "ru":
                raw = stamp
                for href in detail.css("a::attr(href)").getall():
                    for code, lang in [("ky", "kg"), ("en", "en")]:
                        if f"/{code}/post/s/{article_id}-" in href:
                            variants[lang] = urljoin(link, href)
            body = detail.css(".news-inner-content")
            if not body:
                raise ValueError("body missing")
            html = body[0].html_content
            value = clean_html(html)
            if not value or value in texts.values():
                continue
            raw_files.append(
                save_raw_response(ctx, detail_response, article_id + language)
            )
            texts[language] = value
            titles[language] = detail.css(
                'meta[property="og:title"]::attr(content)'
            ).get()
            attachments.extend(
                urljoin(variants[language], h) for h in extract_links(html)
            )
        except Exception as e:
            ctx.record_error(article_id + language + " " + str(e))
            ctx.stats["failed_downloads"] += 1
    process_article(
        ctx,
        ArticleInput(
            article_id=article_id,
            raw=raw or published_day,
            evidence="article:published_timed" if raw else "list date",
            language_urls=variants,
            titles=titles,
            texts=texts,
            raw_file=raw_files[0] if raw_files else raw_file,
            links=attachments,
            extra_files=[*raw_files, raw_file],
        ),
    )


def collect(ctx: CollectionContext) -> None:
    """从俄语列表跟随同一文章的语言链接，优先采纳详情日期。"""
    target_day = ctx.target_date.isoformat()
    # 用俄语索引定位 ID，再跟随官网语言切换链接。
    months = "январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь".split()
    previous = None
    page_number = 1
    visited = set()
    while True:
        url = URLS[ctx.source_id][0] + (
            f"?page={page_number}" if page_number > 1 else ""
        )
        response = ctx.access.get(url)
        raw_file = save_raw_response(ctx, response, "list" + str(page_number))
        doc = Selector(response.text)
        page = []
        cards = doc.css(".section-item")
        if not cards:
            raise ValueError("invalid cabinet list")
        for card in cards:
            link = card.css(".section-item__title::attr(href)").get()
            if not link:
                raise ValueError("news card missing link")
            day_text, month_text, year_text = [
                card.css(f".section-item__date_{field}::text").get() or ""
                for field in ("day", "month", "year")
            ]
            article_id = re.search("/post/s/([0-9]+)", link)[1]
            if article_id in visited:
                raise ValueError("repeated page entry")
            visited.add(article_id)
            try:
                published_day = date(
                    int(year_text),
                    months.index(month_text.strip().lower()) + 1,
                    int(day_text),
                ).isoformat()
            except ValueError:
                process_article(
                    ctx,
                    ArticleInput(
                        article_id=article_id,
                        raw=f"{day_text} {month_text} {year_text}",
                        evidence="list",
                        language_urls={"ru": link},
                        titles={},
                        texts={},
                        raw_file=raw_file,
                    ),
                )
                continue
            if previous and published_day > previous:
                raise ValueError("cabinet order changed")
            previous = published_day
            page.append(published_day)
            if published_day != target_day:
                ctx.stats["articles_discovered"] += 1
                continue
            _details(ctx, article_id, link, published_day, raw_file)
        # 至少核查两页，并确认整页早于目标日或确无下一页。
        page_number += 1
        if (
            not page
            or (page_number > 2 and max(page) < target_day)
            or not any(
                h.endswith(f"page={page_number}")
                for h in doc.css(".page-link::attr(href)").getall()
            )
        ):
            break
    ctx.record_error(
        "Russian index with linked language versions; independent language indexes not checked"
    )
