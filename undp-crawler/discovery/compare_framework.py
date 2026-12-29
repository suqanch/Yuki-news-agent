"""以本地 HTTP 回放比较请求流程，避免重复访问线上来源。"""
import argparse
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import perf_counter
from urllib.parse import urlsplit

import httpx
from scrapling.fetchers import FetcherSession
from scrapling.spiders import Spider

from storage.files import calculate_sha256, write_json


def compare(baseline: Path, full: Path, out: Path):
    patterns=[
        (baseline,"economy","*.json"),(baseline,"nbkr","news-mainru*.html"),
        (full,"knews","feed*.xml"),(full,"kabar","archive-ru*.html"),
        (full,"unct","listing*.html"),
    ]
    fixtures={}
    for root,sid,pattern in patterns:
        path=next(iter(sorted((root/"raw"/sid).glob(pattern))))
        fixtures[f"/{sid}"]=path.read_bytes()
    served=Counter()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            served[self.path]+=1
            if self.path not in fixtures:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Length",str(len(fixtures[self.path])))
            self.end_headers()
            self.wfile.write(fixtures[self.path])

        def log_message(self,*_):
            pass

    class ReplaySpider(Spider):
        name="undp_replay"
        concurrent_requests=1

        def configure_sessions(self, manager):
            manager.add("default",FetcherSession(impersonate=None,stealthy_headers=False,retries=1))

        async def parse(self,response):
            if response.status == 200:
                yield {"path":urlsplit(response.url).path,"sha":calculate_sha256(response.body)}

    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            base=f"http://127.0.0.1:{server.server_port}"
            paths=list(fixtures)+["/missing",next(iter(fixtures))]
            methods={}
            started=perf_counter()
            with httpx.Client(trust_env=False) as client:
                existing={}
                seen=set()
                for path in paths:
                    if path in seen:
                        continue
                    seen.add(path)
                    response=client.get(base+path)
                    if response.status_code==200:
                        existing[path]=calculate_sha256(response.content)
            methods["httpx"]=dict(elapsed_ms=round(1000*(perf_counter()-started),2),requests=dict(served))
            served.clear()
            started=perf_counter()
            with FetcherSession(impersonate=None,stealthy_headers=False,retries=1) as client:
                static={}
                for path in dict.fromkeys(paths):
                    response=client.get(base+path)
                    if response.status==200:
                        static[path]=calculate_sha256(response.body)
            methods["fetcher_session"]=dict(elapsed_ms=round(1000*(perf_counter()-started),2),requests=dict(served))
            served.clear()
            started=perf_counter()
            spider=ReplaySpider()
            spider.start_urls=[base+p for p in paths]
            crawl=spider.start()
            framework={item["path"]:item["sha"] for item in crawl.items}
            methods["spider"]=dict(elapsed_ms=round(1000*(perf_counter()-started),2),requests=dict(served))
        finally:
            server.shutdown()
            worker.join()
    if not existing==static==framework:
        raise AssertionError("response mismatch in framework comparison")
    write_json(out,dict(fixture_sha256=existing,methods=methods,comparison="loopback raw response replay; no publication recall or production throughput claim"))
    print(methods)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline",type=Path,required=True)
    parser.add_argument("--full",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    compare(args.baseline,args.full,args.output)
