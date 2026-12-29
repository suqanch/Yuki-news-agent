"""核对内阁独立语言列表、央行政策存档与公开 Telegram 归档。"""
from concurrent.futures import ThreadPoolExecutor,as_completed
from contextlib import closing
from datetime import date
from pathlib import Path
import re
from urllib.parse import urljoin

from scrapling import Selector

from access import Access
from discovery.survey import SurveyAccess, local_day
from storage.files import read_json, write_json


def cabinet_lists(target):
    output={}
    with closing(Access()) as access:
        for lang in ("ru","ky","en"):
            rows=[]
            for page in (1,2,3):
                url=f"https://www.gov.kg/{lang}/post/all"+(f"?page={page}" if page>1 else "")
                try:
                    response=access.get(url,tries=1)
                    doc=Selector(response.text)
                    for card in doc.css(".section-item"):
                        href=card.css(".section-item__title::attr(href)").get()
                        if not href:
                            continue
                        bits=[card.css(f".section-item__date_{name}::text").get() for name in ("day","month","year")]
                        rows.append(dict(url=urljoin(url,href),date=bits))
                except Exception as e:
                    rows.append(dict(error=str(e)[:200],url=url))
                    break
            output[lang]=rows
    return output


def bank_policies(folder):
    results={}
    for path in (folder/"raw"/"nbkr").glob("*.html"):
        if not path.name.startswith(("2546","141")):
            continue
        doc=Selector(path.read_bytes())
        links=[] 
        for link in doc.css('a[href]'):
            href=link.attrib["href"]
            if href.lower().split("?")[0].endswith(".pdf"):
                title=str(link.get_all_text(separator=" ",strip=True))
                stamp=re.match(r"(\d{2}\.\d{2}\.\d{4})",title)
                links.append(dict(url=urljoin("https://www.nbkr.kg/",href), title=title,
                                  listed_date=stamp[1] if stamp else None))
        results[path.name]=links
    return results


def telegram(source_id,url,target):
    dates,urls,seen=[],[],set()
    full_pages=0
    with SurveyAccess(["t.me"]) as access:
        try:
            for _ in range(12):
                if url in seen:
                    break
                seen.add(url)
                response=access.get(url)
                if response.status_code!=200:
                    raise ValueError(f"HTTP {response.status_code}")
                doc=Selector(response.text)
                cards=doc.css(".tgme_widget_message")
                page_days=[]
                if not cards:
                    break
                full_pages += 1
                for card in cards:
                    raw=card.css("time::attr(datetime)").get()
                    day=local_day(raw or "")
                    if day:
                        page_days.append(day)
                    if day==target.isoformat():
                        link=card.css(".tgme_widget_message_date::attr(href)").get()
                        if link and link.startswith("https://t.me/"):
                            urls.append(link)
                dates.extend(page_days)
                older=doc.css('a[href*="before="]::attr(href)').get()
                if not older or not page_days or max(page_days)<target.isoformat():
                    break
                url=urljoin(url,older)
        except Exception as error:
            limitation=f"{type(error).__name__}: {str(error)[:140]}"
        else:
            limitation="Public post links only; publisher article identities and publication dates require separate verification"
    return dict(pages=full_pages,min_date=min(dates,default=None),max_date=max(dates,default=None),
                target_message_urls=list(dict.fromkeys(urls)),limitation=limitation)


if __name__=="__main__":
    folder=Path("survey")
    results=read_json(folder/"routes.json",{})
    target=date(2026,12,17)
    jobs={}
    with ThreadPoolExecutor(3) as pool:
        jobs[pool.submit(cabinet_lists,target)]="cabinet_independent_indexes"
        jobs[pool.submit(bank_policies,Path("tier1-live/2026-12-17"))]="nbkr_policy_archives"
        for sid in ("telegram_news24","telegram_akipress","telegram_economist"):
            entries=results[sid]["entries"]
            if entries and entries[0]["access_status"]=="reachable":
                jobs[pool.submit(telegram,sid,entries[0]["url"],target)]=sid
        for future in as_completed(jobs):
            key=jobs[future]
            val=future.result()
            write_json(folder/f"{key}.json",val)
            print(key,len(val),flush=True)
