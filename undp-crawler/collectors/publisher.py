"""读取已实测的归档、订阅和站点地图，并向发布者核对日期与正文。"""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json
import re
import httpx
from urllib.parse import urljoin, urlsplit, urlunsplit
import xml.etree.ElementTree as ET

from scrapling import Selector

from discovery.survey import local_day
from discovery.routes import feed_candidates
from processing.dates import listing_day, normalize_published_at, now
from processing.text import clean_html, extract_links
from storage.files import atomic_write, calculate_sha256, read_json, write_json

SELECTORS = {
    "knews": ".td-post-content,.entry-content",
    "economist": ".gh-post-page__content",
    "kabar": ".page-article-text-block",
    "news24": ".article-viewer-content",
    "vesti": ".itemFullText,.itemBody",
    "unct": ".field--name-field-body,.field--name-body",
    "undp": ".article-text,.field--name-body",
}
PATHS = {
    "kabar": (r"/news/[^/]+/?$", "/archive/{date}/"),
    "economist": (r"/\d{4}/\d{2}/\d{2}/[^/]+/?$", "/archive/"),
}
QUERY_SECRETS = re.compile(r"(?i)(?:[?&](?:token|key|api_key|access_token|signature|auth|session)=)")


def xml_urls(data: bytes):
    """区分新闻 publication_date 与通用 lastmod。"""
    root = ET.fromstring(data)
    for entry in root:
        parts = {node.tag.rsplit("}", 1)[-1]: node.text for node in entry.iter()}
        if parts.get("loc"):
            yield parts["loc"], parts.get("publication_date"), parts.get("lastmod")


def article_metadata(doc):
    for node in doc.css('script[type="application/ld+json"]::text').getall():
        try:
            parsed = json.loads(node)
        except ValueError:
            continue
        queue = deque(parsed if isinstance(parsed, list) else [parsed])
        while queue:
            item = queue.popleft()
            if not isinstance(item, dict):
                continue
            if isinstance(item.get("@graph"), list):
                queue.extend(item["@graph"])
            types = item.get("@type", [])
            types = [types] if isinstance(types, str) else types
            if isinstance(types, list) and any(str(t).endswith(("Article","Posting","Report")) for t in types):
                yield item


def parse_article(doc, sid: str) -> dict:
    """只采纳发布元数据，且要求站点正文容器或明确的 Article 标记。"""
    metadata = list(article_metadata(doc))
    raw_dates = [("JSON-LD datePublished", item["datePublished"]) for item in metadata
                 if isinstance(item.get("datePublished"),str)]
    raw_dates += [("meta article:published_time", value)
                  for value in doc.css('meta[property="article:published_time"]::attr(content),meta[itemprop="datePublished"]::attr(content),time[itemprop="datePublished"]::attr(datetime)').getall()]
    if sid == "undp":
        from datetime import datetime
        for value in doc.css(".posted-date::text,.article-date::text,.article-date time::text").getall():
            try:
                raw_dates.append(("UNDP article date",datetime.strptime(value.strip(),"%B %d, %Y").date().isoformat()))
            except ValueError:
                continue
    dates = {(key, val) for key,val in raw_dates}
    normalized = set()
    valid = []
    for evidence, raw in raw_dates:
        try:
            value, offset = normalize_published_at(raw)
        except ValueError:
            continue
        if value:
            normalized.add(value[:10])
            valid.append((evidence,raw,value,offset))
    title = doc.css("h1::text").get() or doc.css('meta[property="og:title"]::attr(content)').get() or next((m.get("headline") for m in metadata if m.get("headline")),None)
    candidates = doc.css(SELECTORS[sid] + ',[itemprop="articleBody"]')
    main = candidates[0] if len(candidates) == 1 else None
    rendered = str(main.html_content) if main is not None else ""
    body = clean_html(rendered) or next((clean_html(m.get("articleBody"))
                 for m in metadata if isinstance(m.get("articleBody"),str)), None)
    gated = any(m.get("isAccessibleForFree") in (False, "false") for m in metadata)
    gated |= bool(doc.css(".paywall,.subscription-wall,[data-paywall]"))
    if gated or sid == "tazabek":
        body = None
    snippet = doc.css('meta[property="og:description"]::attr(content),meta[name="description"]::attr(content)').get()
    language = (doc.css("html::attr(lang)").get() or "").lower().split("-")[0]
    if language in ("ky","kir","kg"):
        language = "kg"
    valid.sort(key=lambda item: len(item[2]), reverse=True)
    return dict(title=str(title).strip() if title else None, body=body or snippet,
                status="full_text" if body else ("snippet_only" if snippet else "headline_only"),
                language=language, original_dates=sorted(dates), date=valid[0] if valid and len(normalized)==1 else None,
                updated=next((m.get("dateModified") for m in metadata if m.get("dateModified")),None),
                links=extract_links(rendered) if body else [])


def record_raw(folder, sid, response, label, ext):
    data = response.content
    if ext=="html":
        data = re.sub(rb"(?i)<(?:meta|input)\b[^>]*(?:csrf|token|api[-_]?key)[^>]*>", b"", data)
    path = folder / "raw" / sid / f"{label}-{calculate_sha256(data)[:14]}.{ext}"
    atomic_write(path, data)
    return str(path.relative_to(folder))


def harvest(access, source: dict, target, folder, entries: list[dict], *, replay=False, reuse=False):
    sid = source["source_id"]
    limits, archive, candidates, failures, reviews = [], [], {}, [], []

    def fetch(url, label, ext):
        if QUERY_SECRETS.search(url):
            raise ValueError("sensitive query parameter")
        saved = list((folder / "raw" / sid).glob(f"{label}-*.{ext}")) if replay or reuse else []
        if saved:
            response = httpx.Response(200, content=max(saved,key=lambda p:p.stat().st_mtime).read_bytes(),
                                      request=httpx.Request("GET", url))
        elif replay:
            raise FileNotFoundError(f"archive missing {label}")
        else:
            response = access.get(url)
        if response.status_code != 200:
            raise ValueError(f"HTTP {response.status_code}")
        raw = record_raw(folder,sid,response,label,ext)
        archive.append(raw)
        return response,raw

    def add(url, method, raw):
        parts = urlsplit(url)
        url = urlunsplit((parts.scheme,parts.netloc,parts.path,parts.query,""))
        if access.authorized_host(url) and not QUERY_SECRETS.search(url):
            candidates.setdefault(url,[]).append((method,raw))

    try:
        if sid == "knews":
            url = "https://knews.kg/feed"
            response,raw = fetch(url,"feed","xml")
            for link, stamp in feed_candidates(response.content,target):
                add(urljoin(url,link),"RSS pubDate candidate",raw)
            limits.append("RSS retention and scope require independent archive verification")
        if sid == "kabar":
            for base in ("https://kabar.kg","https://ru.kabar.kg","https://en.kabar.kg"):
                url = base + PATHS[sid][1].format(date=target)
                visited=set()
                for page in range(12):
                    try:
                        response,raw=fetch(url,f"archive-{urlsplit(base).hostname}-{page}","html")
                        doc=Selector(response.text)
                        paths = {href for href in doc.css('a[href^="/news/"]::attr(href)').getall()
                                 if re.fullmatch(PATHS[sid][0],href)}
                        if not paths or paths.issubset(visited):
                            limits.append(f"Empty or repeated archive page {url}")
                            break
                        visited.update(paths)
                        for href in sorted(paths):
                            add(urljoin(url,href),"Kabar date archive",raw)
                        following = doc.css('a[rel="next"]::attr(href),a.pagination-next::attr(href)').get()
                        if not following:
                            if doc.css(".pagination"):
                                limits.append("Kabar pagination needs confirmation")
                            break
                        url=urljoin(url,following)
                    except Exception as error:
                        failures.append(f"{url}: {str(error)[:200]}")
                        break
                else:
                    limits.append("Kabar archive pagination cap")
        if sid == "economist":
            url = "https://economist.kg/archive/"
            visited = set()
            for page in range(16):
                response, raw = fetch(url, f"archive-{page}", "html")
                doc = Selector(response.text)
                dates = []
                for card in doc.css("article"):
                    stamp = card.css("time.gh-post-info__date::attr(datetime)").get()
                    links = card.css('a::attr(href)').getall()
                    href = next((x for x in links if re.search(PATHS[sid][0],urlsplit(x).path)), None)
                    if stamp and href:
                        if href in visited:
                            continue
                        visited.add(href)
                        dates.append(stamp)
                        if stamp == target.isoformat():
                            add(urljoin(url,href), "Economist date archive", raw)
                following = doc.css('link[rel="next"]::attr(href)').get()
                if not dates:
                    limits.append("Empty or repeated archive entries")
                    break
                if max(dates) < target.isoformat() or not following:
                    break
                url = urljoin(url,following)
            else:
                limits.append("16 archive page cap reached")
            limits.append("Russian archive only")
        if sid in ("news24","vesti"):
            url = ("https://24.kg/sitemap.xml" if sid=="news24" else "https://vesti.kg/sitemap_xml_ru_0.xml")
            response,raw=fetch(url,"sitemap","xml")
            maps=[(response,raw)]
            if sid=="news24":
                maps=[]
                for link,_,_ in xml_urls(response.content):
                    if re.fullmatch(rf"/sitemaps/current/sitemap_(?:rus|eng|kyr)_{target.year}\.xml",urlsplit(link).path):
                        maps.append(fetch(link,Path(urlsplit(link).path).stem,"xml"))
            for content,source_raw in maps:
                for link,published,modified in xml_urls(content.content):
                    if local_day(published or modified or "")==target.isoformat():
                        add(link,"sitemap timestamp candidate",source_raw)
            limits.append("Sitemap lastmod is a candidate filter and can miss changed or unindexed articles")
        if sid in ("unct","undp"):
            # 历史回放保留当时的入口。实时演示直接读取现有登记的国别栏目。
            listings = entries or [{"url": url} for url in source["urls"]]
            for page in listings:
                url=page["url"]
                if page.get("access_status", "reachable") != "reachable":
                    continue
                if sid == "unct" and not any(x in url for x in ("/stories","/press-releases")):
                    continue
                if sid == "undp" and not entries and urlsplit(url).path.rstrip("/") != "/kyrgyzstan":
                    continue
                response,raw=fetch(url,f"listing-{len(archive)}","html")
                doc=Selector(response.text)
                if sid=="unct":
                    for card in doc.css(".views-row"):
                        href=card.css("article a::attr(href)").get()
                        node=card.css(".text-gray-500.text-xs,time")
                        if not node:
                            continue
                        stamp = node[0].attrib.get("datetime") or node[0].get_all_text(separator=" ",strip=True)
                        if href and listing_day(str(stamp)) == target.isoformat():
                            add(urljoin(url,href),"UNCT country archive",raw)
                else:
                    links = page.get("related_links",[]) if replay else doc.css("a::attr(href)").getall()
                    for href in links:
                        link = urljoin(url,href)
                        if re.search(r"/kyrgyzstan/(news|press-releases|stories)/[^/]+",link):
                            add(link,"UNDP country landing page",raw)
            limits.append("Country landing/listing only, independent date coverage unverified")
    except (ValueError, OSError, PermissionError, RuntimeError, ET.ParseError, httpx.HTTPError) as error:
        failures.append(str(error)[:200])
    kept=[]
    seen=set()
    for number,(url,found) in enumerate(candidates.items()):
        if number>=300:
            limits.append("300 article request cap reached")
            break
        try:
            response,raw=fetch(url,f"article-{sha256(url.encode()).hexdigest()[:12]}","html")
            doc=Selector(response.text)
            published=parse_article(doc,sid)
            if not published["date"]:
                reviews.append(dict(source_id=sid,source_url=url,title=published["title"],reason="missing or conflicting publication metadata",published_at_raw=published["original_dates"],raw_file=raw))
                continue
            evidence,raw_date,stamp,offset=published["date"]
            if stamp[:10]!=target.isoformat():
                continue
            language=published["language"]
            if language not in {"ru","kg","en"} or not published["title"]:
                reviews.append(dict(source_id=sid,source_url=url,reason="title or language unverified",published_at_raw=raw_date,raw_file=raw))
                continue
            final=str(response.url)
            candidate=urljoin(final,doc.css('link[rel="canonical"]::attr(href)').get() or final)
            canonical=candidate if access.authorized_host(candidate) and not QUERY_SECRETS.search(candidate) else final
            if canonical in seen:
                continue
            seen.add(canonical)
            article_id=sha256(canonical.encode()).hexdigest()[:24]
            lang_fields={lang:None for lang in ("kg","ru","en")}
            raw_files=list(dict.fromkeys([raw,*(path for _,path in found)]))
            article_path=folder/"articles"/f"{sid}-{article_id}.json"
            prior={a["url"]:a for a in read_json(article_path,{}).get("attachments",[])}
            attachments=[]
            for href in published["links"]:
                attachment=urljoin(final,href)
                if urlsplit(attachment).path.lower().endswith((".pdf",".docx",".xlsx")) and not QUERY_SECRETS.search(attachment):
                    if any(x["url"]==attachment for x in attachments):
                        continue
                    item=prior.get(attachment) or dict(url=attachment,status="not_downloaded")
                    if access.authorized_host(attachment) and not replay and item["status"]!="downloaded":
                        try:
                            result=access.get(attachment)
                            if result.status_code!=200 or result.content.lstrip().startswith(b"<") or not result.content:
                                raise ValueError("invalid attachment response")
                            attachment_file=folder/"attachments"/(calculate_sha256(attachment.encode())+Path(urlsplit(attachment).path).suffix.lower())
                            atomic_write(attachment_file,result.content)
                            item.update(status="downloaded",file=str(attachment_file.relative_to(folder)),sha256=calculate_sha256(result.content))
                        except Exception as error:
                            item["status"]="failed"
                            failures.append(str(error)[:200])
                    attachments.append(item)
            item=dict(article_id=article_id,source_id=sid,institution=source["publisher"],publisher=source["publisher"],
                      tier=source["tier"],source_type=source["source_type"],source_url=final,canonical_url=canonical,
                      language_urls={**lang_fields,language:final},published_at_raw=raw_date,published_at=stamp,publication_date_candidates=published["original_dates"],
                      date_evidence=evidence,date_precision="date" if len(stamp)==10 else "datetime",
                      first_publication_verified=True,timezone_verified=offset,
                      timezone_assumption=None if offset else "Asia/Bishkek source calendar",
                      updated_at=published["updated"],event_date=None,fetched_at=now(),
                      title={**lang_fields,language:published["title"]},
                      content={**lang_fields,language:published["body"]},content_status=published["status"],
                      collection_method="httpx_html",extraction_method="scrapling_selector",
                      discovered_via=sorted(set(method for method,_ in found)),attachments=attachments,
                      raw_file=raw,raw_files=raw_files,content_hash=calculate_sha256((published["body"] or "").encode()),
                      validation_status="verified_offset" if offset else ("date_only" if len(stamp)==10 else "local_time_assumed"))
            write_json(article_path,item)
            kept.append(article_id)
        except Exception as error:
            failures.append(f"{url}: {str(error)[:180]}")
    return dict(status="partial" if kept or candidates else ("unreachable" if failures else "date_unverified"),
                candidates=len(candidates), records=len(kept), reviews=reviews, failures=failures,
                limitations=limits, pages_fetched=len(archive))
