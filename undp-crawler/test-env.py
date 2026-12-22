"""在本机临时页面分别检查导入、启动浏览器、动态渲染。"""

import argparse
import inspect
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version
from threading import Thread
from typing import Any


class DemoPage(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        # 响应中没有目标节点，只有浏览器执行脚本后才能读到它。
        html = b"""<!doctype html><body><script>
        setTimeout(() => {
            const result = document.createElement('output');
            result.id = 'complete';
            result.textContent = String(6 * 7);
            document.body.appendChild(result);
        }, 150);
        </script></body>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(html)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--browser", action="store_true", help="用已安装的 Chrome 验证动态网页"
    )
    args = parser.parse_args()
    print(sys.executable)
    import scrapling
    import scrapling.fetchers as fetchers
    from scrapling.fetchers import StealthyFetcher

    print(version("scrapling"), scrapling.__file__)
    print(
        "classes",
        sorted(
            key for key in fetchers.__all__ if inspect.isclass(getattr(fetchers, key))
        ),
    )
    print("1 导入成功", inspect.getfile(StealthyFetcher), flush=True)
    if not args.browser:
        return
    launched = False

    def check_page(page: Any) -> None:
        nonlocal launched
        launched = not page.is_closed()
        if launched:
            print("2 浏览器启动成功，已创建页面", flush=True)

    with ThreadingHTTPServer(("127.0.0.1", 0), DemoPage) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            response = StealthyFetcher.fetch(
                f"http://127.0.0.1:{server.server_port}/",
                headless=True,
                real_chrome=True,
                page_setup=check_page,
                wait_selector="#complete",
                timeout=15000,
                retries=1,
            )
            result = response.css("#complete::text").get()
            if not launched or response.status != 200 or result != "42":
                raise RuntimeError(
                    f"验证失败，启动={launched} HTTP={response.status} DOM={result}"
                )
            print("3 动态渲染成功 HTTP", response.status, "DOM", result)
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
