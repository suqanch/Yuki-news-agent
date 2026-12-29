"""复核历史入口、RSS 和已验证政府接口的公开访问。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
import json
from contextlib import closing
from urllib.parse import urlsplit

from access import Access
from config import MINISTRIES
from discovery.survey import describe, SurveyAccess
from discovery.watchlist import sources
from scrapling import Selector

ROUTES = {
    "news24": ["https://24.kg/news-sitemap.xml", "https://24.kg/sitemap.xml"],
    "akipress": ["https://kg.akipress.org/rss/"],
    "kabar": ["https://kabar.kg/archive/", "https://ru.kabar.kg/archive/", "https://en.kabar.kg/archive/"],
    "economist": ["https://economist.kg/archive/", "https://economist.kg/sitemap.xml", "https://economist.kg/sitemap-news/"],
    "vesti": ["https://vesti.kg/sitemap_xml_ru_0.xml"],
    "unct": ["https://kyrgyzstan.un.org/en/press-centre/press-releases", "https://kyrgyzstan.un.org/ru/press-centre/press-releases"],
    "world_bank": ["https://www.worldbank.org/en/news/all?count_exact=Kyrgyz%20Republic&lang_exact=English&displayconttype_exact=Press%20Release"],
    "akchabar": ["https://www.akchabar.kg/news", "https://www.akchabar.kg/sitemap.xml"],
    "parliament": ["https://kenesh.kg/api/posts?sortBy=publishDate&sortDirection=desc&page=0&limit=9&category=1&lang=ru"],
}


def run(target: date, folder: Path):
    survey = json.loads((folder / "survey.json").read_text())
    records = {s["source_id"]:s for s in sources()}
    def check(pair):
        source_id, urls = pair
        with SurveyAccess(records[source_id]["allowed_hosts"] + [urlsplit(u).hostname for u in urls]) as access:
            return source_id, [describe(access, url, target, folder / "pages") for url in urls]
    with ThreadPoolExecutor(4) as pool:
        result = dict(pool.map(check, ROUTES.items()))
    for sid, rows in result.items():
        survey.setdefault(sid, {"source_id":sid,"entries":[]})["entries"].extend(rows)
        print(sid, [(r["url"],r["access_status"],r.get("status")) for r in rows], flush=True)
    with closing(Access()) as access:
        for sid in [*MINISTRIES, "cabinet"]:
            try:
                if sid in MINISTRIES:
                    response = access.egov_page(sid, 0, tries=1)
                    payload = response.json()
                    info = dict(url=str(response.url), status=response.status_code,
                                total_pages=payload["totalPages"], samples=[
                                    [item["id"], item.get("publishedAt"), [key for key in ("contentKg","contentRu","contentEn") if item.get(key)]]
                                    for item in payload["content"]])
                else:
                    info = []
                    for url in [r["url"] for r in survey[sid]["entries"] if "post/all" in r["url"]]:
                        try:
                            response = access.get(url, tries=1)
                            doc = Selector(response.text)
                            info.append(dict(url=url,status=response.status_code,cards=len(doc.css(".section-item"))))
                        except Exception as error:
                            info.append(dict(url=url, error=str(error)[:150]))
                survey[sid]["verified_existing_route"] = info
            except Exception as error:
                survey[sid]["verified_existing_route"] = dict(error=str(error)[:200])
    (folder / "routes.json").write_text(json.dumps(survey,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True, type=date.fromisoformat)
    parser.add_argument("--survey", required=True, type=Path)
    args = parser.parse_args()
    run(args.date, args.survey)
