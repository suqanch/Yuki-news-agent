"""一次任务共用网络连接与域名限速，不跨任务保存状态。"""

import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx
from scrapling import Selector

from config import ALLOWED_HOSTS, ATTEMPTS, EGOV, STATIC_TIMEOUT, TIMEOUT, URLS


class Access:
    """管理访问策略和客户端生命周期。"""

    def __init__(self) -> None:
        self.proxy = os.getenv("https_proxy") or os.getenv("HTTPS_PROXY")
        self.client = httpx.Client(
            proxy=self.proxy,
            timeout=TIMEOUT,
            headers={"User-Agent": "UNDP-News-POC/1.0"},
        )
        self.blocked: set[str] = set()
        self.rules: dict[str, RobotFileParser] = {}
        self.last: dict[str, float] = {}

    def close(self) -> None:
        self.client.close()

    def _cabinet_request(self, url: str, host: str) -> httpx.Response:
        # 系统 curl 使用 macOS 系统信任链，保持证书验证，不自动跟随重定向。
        import subprocess

        result = subprocess.run(
            [
                "/usr/bin/curl",
                "-q",
                "-sS",
                "--max-time",
                str(STATIC_TIMEOUT),
                "-A",
                "UNDP-News-POC/1.0",
                "-w",
                "\n%{http_code}",
                url,
            ],
            capture_output=True,
        )
        if result.returncode:
            raise httpx.ConnectError(result.stderr.decode()[:130])
        data, status = result.stdout.rsplit(b"\n", 1)
        if 300 <= int(status) < 400:
            raise ValueError("cabinet redirect")
        if int(status) == 429:
            self.blocked.add(host)
            raise ValueError("429 pause cabinet")
        data = re.sub(rb"(?i)<(?:meta|input)\b[^>]*token[^>]*>", b"", data)
        return httpx.Response(
            int(status), content=data, request=httpx.Request("GET", url)
        )

    def _request(
        self, url: str, body: dict | None = None, tries: int = ATTEMPTS
    ) -> httpx.Response:
        host = urlsplit(url).netloc
        if host in self.blocked:
            raise ValueError("429 host paused")
        for attempt in range(tries):
            time.sleep(
                max(
                    0,
                    self.last.get(host, 0)
                    + max(
                        1,
                        (self.rules.get(host) and self.rules[host].crawl_delay("*"))
                        or 1,
                    )
                    - time.monotonic(),
                )
            )
            self.last[host] = time.monotonic()
            try:
                if host == "www.gov.kg" and body is None:
                    response = self._cabinet_request(url, host)
                else:
                    response = self.client.request(
                        "GET" if body is None else "POST", url, json=body
                    )
                if response.status_code == 429:
                    delay = response.headers.get("retry-after", "60")
                    if not delay.isdigit() or int(delay) > 60:
                        self.blocked.add(host)
                        raise ValueError("429 Retry-After " + delay)
                    self.last[host] += int(delay)
                    if attempt == tries - 1:
                        self.blocked.add(host)
                elif response.status_code < 500:
                    return response
                response.raise_for_status()
            except httpx.HTTPError as error:
                if attempt == tries - 1 or "CERTIFICATE" in str(error):
                    raise
                time.sleep(2**attempt)

    def get(
        self, url: str, body: dict | None = None, tries: int = ATTEMPTS
    ) -> httpx.Response:
        """逐跳检查允许的域名和 robots，再发起请求。"""
        for _ in range(5):
            host = urlsplit(url).netloc
            if host not in ALLOWED_HOSTS or urlsplit(url).scheme != "https":
                raise ValueError("outside scope " + host)
            if host not in self.rules:
                response = self._request("https://" + host + "/robots.txt", tries=tries)
                for _ in range(5):
                    if not response.is_redirect:
                        break
                    dest = urljoin(str(response.url), response.headers["location"])
                    if urlsplit(
                        dest
                    ).netloc not in ALLOWED_HOSTS or not dest.startswith("https://"):
                        raise ValueError("robots redirect")
                    response = self._request(dest, tries=tries)
                if response.status_code not in (200, 404, 410):
                    raise ValueError("robots " + str(response.status_code))
                parser = RobotFileParser()
                parser.parse(
                    response.text.splitlines() if response.status_code == 200 else []
                )
                self.rules[host] = parser
            if not self.rules[host].can_fetch("UNDP-News-POC", url):
                raise ValueError("robots disallow")
            response = self._request(url, body, tries)
            if not response.is_redirect:
                response.raise_for_status()
                return response
            url = urljoin(url, response.headers["location"])
        raise ValueError("redirect loop")

    def egov_page(
        self, source_id: str, page: int, tries: int = ATTEMPTS
    ) -> httpx.Response:
        """用门户公开的请求体读取一页。"""
        return self.get(
            EGOV + "/api/v1/news/search?ministry=" + source_id,
            {
                "filter": {"code": "news", "title": "", "active": True},
                "pageRequest": {"page": page, "limit": 8},
                "sorting": {"sortBy": "PUBLISHED_AT", "sortDirection": "DESC"},
            },
            tries,
        )


def _probe(access: Access) -> None:
    def check(host: str) -> None:
        for source_id, group in URLS.items():
            for url in group:
                if urlsplit(url).netloc != host:
                    continue
                try:
                    response = access.get(url, tries=2)
                    document = Selector(response.text)
                    print(
                        source_id,
                        url,
                        response.status_code,
                        response.url,
                        len(response.content),
                        "links",
                        len(document.css("a")),
                        "rss",
                        document.css('link[type*="rss"]::attr(href)').getall(),
                        flush=True,
                    )
                    if host == "egov.kg" and url.endswith("news"):
                        payload = access.egov_page(source_id, 0, 2).json()
                        print(
                            source_id,
                            "API",
                            payload["totalPages"],
                            [
                                (item["id"], item["publishedAt"])
                                for item in payload["content"]
                            ],
                            flush=True,
                        )
                except Exception as e:
                    print(source_id, url, str(e)[:180], flush=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(check, sorted(ALLOWED_HOSTS)))


def probe() -> None:
    """只探测可访问性，不生成文章。"""
    with closing(Access()) as access:
        _probe(access)


if __name__ == "__main__":
    probe()
