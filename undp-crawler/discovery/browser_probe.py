"""只观察议会公开新闻页正常加载时产生的 API 请求。"""
import argparse
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from scrapling.fetchers import StealthySession

from discovery.survey import AGENT, SurveyAccess
from storage.files import write_json

NEWS="https://kenesh.kg/ru/posts/news"
PUBLIC_QUERY_KEYS={"page","limit","sortBy","sortDirection","category","lang","pinned"}


def run(output: Path) -> dict:
    info={"url":NEWS,"status":"unverified","api_requests":[]}
    with SurveyAccess(["kenesh.kg"]) as access:
        try:
            if not access.robot_rules(NEWS).can_fetch(AGENT,NEWS):
                raise PermissionError("robots disallow")
            remaining=32
            def setup(page):
                def check(route):
                    nonlocal remaining
                    request=route.request
                    if (remaining <= 0 or request.method!="GET"
                            or request.resource_type not in ("document","script","xhr","fetch")
                            or not access.authorized_host(request.url)):
                        route.abort()
                        return
                    remaining-=1
                    try:
                        answer=access.get(request.url)
                        if answer.status_code>=400:
                            route.abort()
                            return
                        route.fulfill(status=answer.status_code,body=answer.content,
                                      content_type=answer.headers.get("content-type"))
                    except Exception:
                        route.abort()
                page.route("**/*",check)
            with StealthySession(record_requests=True, real_chrome=True,headless=True,
                                 page_setup=setup,timeout=24000,retries=1,useragent=AGENT+"/1.0",
                                 solve_cloudflare=False,google_search=False) as session:
                page=session.fetch(NEWS,wait=3500)
                info["http_status"]=page.status
                info["links"]=len(page.css("a"))
                for record in session.network.search(url_pattern=r"^https://kenesh\.kg/api/",status=200):
                    parts=urlsplit(record.url)
                    query=dict(parse_qsl(parts.query))
                    if query.keys()<=PUBLIC_QUERY_KEYS:
                        info["api_requests"].append(dict(path=parts.path,query=query,status=record.status))
                info["status"]="observed_api" if info["api_requests"] else "no_api_observed"
        except Exception as error:
            info.update(status="failed",error=f"{type(error).__name__}: {str(error)[:180]}")
    write_json(output,info)
    return info


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    print(run(parser.parse_args().output))
