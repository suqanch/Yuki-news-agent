import re
import time
from datetime import datetime
from html import unescape
from urllib.parse import parse_qs, urljoin, urlsplit

import httpx
from scrapling.fetchers import Fetcher

from config import BANK, STATIC_TIMEOUT
from models import ArticleInput, CollectionContext
from processing.article import process_article
from processing.text import clean_html, extract_links
from storage.files import save_raw_response


def _fetch_page(ctx: CollectionContext, host: str, url: str) -> httpx.Response:
    if not ctx.access.rules[host].can_fetch("UNDP-News-POC", url):
        raise ValueError("robots disallow")
    time.sleep(1.2)
    try:
        result = Fetcher.get(
            url,
            proxy=ctx.access.proxy,
            verify=True,
            retries=1,
            timeout=STATIC_TIMEOUT,
            follow_redirects=False,
            headers={"User-Agent": "UNDP-News-POC/1.0"},
        )
    except Exception as error:
        if "timed out" not in str(error).lower():
            raise
        # 仅在静态抓取超时后用同一代理重试。
        fallback = ctx.access.get(url, tries=2)
        return httpx.Response(200, content=fallback.content)
    if result.status == 429:
        ctx.access.blocked.add(host)
        raise RuntimeError("429 stop bank")
    if result.status != 200:
        raise ValueError(str(result.status))
    return httpx.Response(200, content=result.body)


def collect(ctx: CollectionContext) -> None:
    """按银行栏目、语言及永久链接的 material ID 归档。"""
    target_day = ctx.target_date.isoformat()
    # 先通过统一请求入口核对 robots。静态页面只取正文片段。
    home = BANK
    host = urlsplit(home).netloc
    ctx.access.get(home + "index.jsp?lang=RUS")
    groups = {}
    for language, code in [("ru", "RUS"), ("kg", "KGZ"), ("en", "ENG")]:
        for section in ["news-main", "news-fin", "141", "2546"]:
            url = home + (
                f"index1.jsp?item={section}&lang={code}"
                if section.isdigit()
                else f"all_news.jsp?lang={code}&news_type={section}"
            )
            try:
                response = _fetch_page(ctx, host, url)
                raw_file = save_raw_response(ctx, response, section + language)
                markup = response.text
                if section.isdigit():
                    if ctx.target_date.strftime("%d.%m.%Y") in markup:
                        ctx.record_error("review release " + raw_file)
                    continue
                blocks = re.findall(
                    r"""<span>[^<>]*?(\d{2}\.\d{2}\.\d{4})[^<>]*</span>\s*<br>\s*<span><a href=['"]([^'"]+material=\d+)[^'"]*['"].*?</span>(.*?)</html>""",
                    markup,
                    re.I | re.S,
                )
                if not blocks:
                    raise ValueError("unrecognized archive")
                dates = []
                for raw, link, html in blocks:
                    published_day = (
                        datetime.strptime(raw, "%d.%m.%Y").date().isoformat()
                    )
                    dates.append(published_day)
                    link = urljoin(url, unescape(link))
                    article_id = parse_qs(urlsplit(link).query)["material"][0]
                    if published_day == target_day:
                        groups.setdefault(section, set()).add(article_id)
                    if published_day != target_day:
                        ctx.stats["articles_discovered"] += 1
                        continue
                    body = clean_html(html)
                    title = (
                        body.split("\n")[0]
                        if body and "\n" in body and re.search(r"(?i)<h[1-4]", html)
                        else None
                    )
                    process_article(
                        ctx,
                        ArticleInput(
                            article_id=article_id,
                            raw=raw,
                            evidence="NBKR list date",
                            language_urls={language: link},
                            titles={language: title},
                            texts={language: body},
                            raw_file=raw_file,
                            links=extract_links(html),
                        ),
                    )
                if len(blocks) != len(
                    re.findall(r"<span>[^<>]*?\d{2}\.\d{2}\.\d{4}[^<>]*</span>", markup)
                ):
                    ctx.record_error("archive boundaries " + raw_file)
                if min(dates) > target_day:
                    ctx.record_error("archive too recent " + raw_file)
            except RuntimeError:
                raise
            except Exception as e:
                ctx.stats["failed_downloads"] += 1
                ctx.record_error(section + language + " " + str(e))
    ctx.stats["section_ids"] = {section: sorted(ids) for section, ids in groups.items()}
    ctx.stats["main_fin_shared_ids"] = sorted(
        groups.get("news-main", set()) & groups.get("news-fin", set())
    )
    ctx.record_error("release archives require manual date verification")
