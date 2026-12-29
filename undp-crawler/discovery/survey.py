"""以低并发核查入口，记录实际访问范围和日期证据。"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from email.utils import parsedate_to_datetime
import hashlib
import json
import os
import re
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET
from pathlib import Path
from threading import Lock
from time import monotonic, sleep
from urllib.robotparser import RobotFileParser

import httpx
from scrapling import Selector

from config import TIMEZONE
from processing.dates import normalize_published_at, now
from discovery.watchlist import entries, sources

AGENT = "UNDP-News-POC"
ORIGINS = {}
ORIGINS_LOCK = Lock()


def host(url: str) -> str | None:
    return urlsplit(url).hostname


class SurveyAccess:
    """调查和新采集器共用逐跳检查，维持同域速率。"""

    def __init__(self, domains: list[str]):
        self.domains = set(domains)
        for domain in domains:
            self.domains.add(domain[4:] if domain.startswith("www.") else "www." + domain)
        self.client = httpx.Client(proxy=os.getenv("https_proxy") or os.getenv("HTTPS_PROXY"), headers={"User-Agent": AGENT + "/1.0"}, timeout=12, follow_redirects=False)
        self.rules = {}
        self.blocked = set()
        self.robots_status = {}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.client.close()

    def authorized_host(self, url: str) -> bool:
        parts = urlsplit(url)
        return parts.scheme == "https" and host(url) in self.domains and parts.username is None and parts.port in (None, 443)

    def request(self, url: str, delay: float = 1.2, method: str = "GET", body: dict | None = None) -> httpx.Response:
        if not self.authorized_host(url):
            raise ValueError("redirect/domain outside registered scope: " + str(host(url)))
        domain = host(url)
        with ORIGINS_LOCK:
            state = ORIGINS.setdefault(domain, [Lock(), 0.0, False])
        with state[0]:
            if state[2]:
                raise ValueError("429 domain paused")
            for attempt in range(2):
                sleep(max(0, state[1] + delay - monotonic()))
                state[1] = monotonic()
                try:
                    response = self.client.request(method, url, json=body)
                except (httpx.TimeoutException, httpx.NetworkError):
                    if attempt:
                        raise
                    continue
                if response.status_code == 429:
                    # 暂停该域，避免其他来源立即重发。
                    state[2] = True
                    raise ValueError("429 Retry-After " + response.headers.get("retry-after", "unspecified"))
                if response.status_code < 500 or attempt:
                    return response
            raise RuntimeError("request attempts exhausted")

    def robot_rules(self, url: str) -> RobotFileParser:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self.rules:
            robot_url = origin + "/robots.txt"
            for _ in range(5):
                response = self.request(robot_url)
                self.robots_status[origin] = response.status_code
                if not response.is_redirect:
                    break
                robot_url = urljoin(robot_url, response.headers["location"])
            status = response.status_code
            if status not in (200, 404, 410):
                raise ValueError(f"robots HTTP {status}")
            if status == 200 and response.text.lstrip("\ufeff \r\n").startswith("<"):
                raise ValueError("robots returned HTML")
            parser = RobotFileParser(robot_url)
            parser.parse(response.text.splitlines() if status == 200 else [])
            self.rules[origin] = parser
        return self.rules[origin]

    def get(self, url: str, method: str = "GET", body: dict | None = None) -> httpx.Response:
        for _ in range(5):
            rules = self.robot_rules(url)
            if not rules.can_fetch(AGENT, url):
                raise PermissionError("robots disallow")
            response = self.request(url, max(1.2, rules.crawl_delay(AGENT) or 0), method, body)
            if not response.is_redirect:
                return response
            if method != "GET":
                raise ValueError("API redirect")
            url = urljoin(url, response.headers["location"])
        raise ValueError("redirect limit")


def parse_feed(body: bytes) -> list[dict] | None:
    """解析 RSS / Atom 条目，保留来源字段供后续核对。"""
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return None
    if root.tag.rsplit("}", 1)[-1] not in {"rss", "RDF", "feed"}:
        return None
    rows = []
    for entry in root.iter():
        if entry.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        fields = {}
        for node in entry:
            key = node.tag.rsplit("}", 1)[-1]
            if key == "link":
                if node.get("rel", "alternate") == "alternate":
                    fields[key] = node.get("href") or node.text
            elif key in ("title", "pubDate", "published", "updated", "date"):
                fields[key] = (node.text or "").strip()
        rows.append(fields)
    return rows


def local_day(value: str) -> str:
    try:
        stamp = parsedate_to_datetime(value)
        if stamp.tzinfo:
            return stamp.astimezone(TIMEZONE).date().isoformat()
    except (TypeError, ValueError, OverflowError):
        pass
    try:
        stamp, _ = normalize_published_at(value)
        return stamp[:10] if stamp else ""
    except (TypeError, ValueError, OverflowError):
        return ""


def describe(access: SurveyAccess, url: str, target: date, cache: Path) -> dict:
    entry = dict(url=url, access_status="unreachable", collection_method="httpx",
                 historical_coverage="date_unverified", date_evidence=[], content_access="unverified",
                 sample_urls=[], tested_at=now(), limitations=[])
    try:
        response = access.get(url)
        info = dict(status=response.status_code, final_url=str(response.url),
                    content_type=response.headers.get("content-type"), bytes=len(response.content))
        entry.update(info)
        if response.status_code in (401, 403, 451):
            entry["access_status"] = "restricted"
            return entry
        if response.status_code != 200:
            return entry
        entry["access_status"] = "reachable"
        page = cache / (hashlib.sha256(url.encode()).hexdigest() + ".body")
        # 临时调查样本仅用于离线分析，交付件不包含整站响应。
        page.write_bytes(response.content)
        entry["probe_file"] = page.name
        feed = parse_feed(response.content)
        if feed is not None:
            entry.update(collection_method="rss_atom", content_access="feed_only",
                         feed_items=len(feed))
            days = [local_day(r.get("published") or r.get("pubDate") or r.get("date") or "") for r in feed]
            entry["date_evidence"] = sorted(set(days) - {""})
            entry["sample_urls"] = [r["link"] for r,d in zip(feed,days)
                                    if d == target.isoformat() and r.get("link")][:20]
            if entry["sample_urls"]:
                entry["historical_coverage"] = "partial"
                entry["limitations"].append("Feed timestamps require publisher verification")
            return entry
        if "json" in (entry["content_type"] or ""):
            entry["collection_method"] = "httpx_json"
            return entry
        if "html" not in (entry["content_type"] or ""):
            return entry
        doc = Selector(response.text)
        relative = doc.css("a::attr(href)").getall()
        all_links = list(dict.fromkeys(urljoin(str(response.url), link) for link in relative))
        entry["html_links"] = len(all_links)
        entry["content_access"] = "html_unverified"
        entry["rss"] = [
            urljoin(str(response.url), href)
            for href in doc.css('link[type*="rss"]::attr(href),link[type*="atom"]::attr(href)').getall()
        ][:5]
        entry["sitemap"] = access.robot_rules(str(response.url)).site_maps() or []
        entry["related_links"] = [link for link in all_links if re.search(
            r"/(?:news(?:room|s)?|press-releases|media-center|archive|sitemap|stories|novosti|arhiv|rss)(?:/|\.|\?|$)|://t\.me/", link, re.I)][:25]
        stamps = doc.css("time::attr(datetime),meta[property='article:published_time']::attr(content)").getall()
        entry["date_evidence"] = sorted(set(stamps))[:20]
        if re.search(r"captcha|just a moment|access denied", doc.css("title::text").get() or "", re.I):
            entry["access_status"] = "restricted"
            entry["content_access"] = "unverified"
    except (httpx.HTTPError, ValueError, PermissionError) as error:
        entry["access_status"] = "restricted" if isinstance(error, PermissionError) or str(error).startswith("429") else "unreachable"
        entry["limitations"].append(str(error)[:200] or type(error).__name__)
        if str(error).startswith("robots HTTP "):
            entry["robots_status"] = int(str(error).rsplit(" ",1)[-1])
    return entry


def survey_source(source: dict, target: date, cache: Path) -> dict:
    with SurveyAccess(source["allowed_hosts"]) as access:
        checked = [describe(access,url,target,cache) for url in entries(source,target)]
        feeds = list(dict.fromkeys(url for row in checked for url in row.get("rss", [])))
        checked.extend(describe(access,url,target,cache) for url in feeds[:2]
                       if access.authorized_host(url) and not any(row["url"] == url for row in checked))
        return dict(source_id=source["source_id"], entries=checked, robots=access.robots_status,
                    tested_at=now())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True, type=date.fromisoformat)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    cache = args.output / "pages"
    cache.mkdir(exist_ok=True)
    records = sources()
    direct = [r for r in records if r["source_type"] != "telegram"]
    checkpoint = args.output / "survey.json"
    results = json.loads(checkpoint.read_text()) if args.resume and checkpoint.exists() else {}
    with ThreadPoolExecutor(4) as pool:
        pending = [pool.submit(survey_source, source, args.date, cache)
                   for source in direct if source["source_id"] not in results]
        for future in as_completed(pending):
            result = future.result()
            sid = result["source_id"]
            results[sid] = result
            print(sid, [(e["access_status"],e.get("status")) for e in result["entries"]], flush=True)
            (args.output / "survey.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
    for source in [r for r in records if r["source_type"] == "telegram"]:
        publisher = results[source["publisher_source"]]["entries"]
        urls = {link for row in publisher for link in row.get("related_links", [])
                if re.fullmatch(r"https://t\.me/[A-Za-z][A-Za-z0-9_]{3,}/?", link)
                and urlsplit(link).path.strip("/") not in {"share","joinchat","addlist"}}
        source["urls"] = [f"https://t.me/s/{urlsplit(u).path.strip('/')}" for u in sorted(urls)]
        result = survey_source(source,args.date,cache)
        if not source["urls"]:
            result["limitations"] = ["No channel handle found on successfully fetched publisher pages"]
        results[source["source_id"]] = result
        print(source["source_id"], source["urls"], flush=True)
    (args.output / "survey.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
