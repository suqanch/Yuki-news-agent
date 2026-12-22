"""不访问外网，检查请求参数、限速和访问规则。"""

import unittest
from unittest.mock import patch

import httpx

from access import Access


class AccessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.access = Access()
        self.addCleanup(self.access.close)

    def test_egov_request(self):
        with patch.object(self.access, "get") as get:
            self.access.egov_page("finance", 2)
        get.assert_called_once_with(
            "https://egov.kg/api/v1/news/search?ministry=finance",
            {
                "filter": {"code": "news", "title": "", "active": True},
                "pageRequest": {"page": 2, "limit": 8},
                "sorting": {"sortBy": "PUBLISHED_AT", "sortDirection": "DESC"},
            },
            3,
        )

    def test_robots(self):
        with patch.object(
            self.access,
            "_request",
            return_value=httpx.Response(200, text="User-agent: *\nDisallow: /"),
        ) as request:
            with self.assertRaisesRegex(ValueError, "robots disallow"):
                self.access.get("https://president.kg/ru/sobytiya")
            request.assert_called_once_with("https://president.kg/robots.txt", tries=3)

    def test_retry_after(self):
        url = "https://egov.kg/"
        req = httpx.Request("GET", url)
        with (
            patch("access.time.sleep") as sleep,
            patch("access.time.monotonic", return_value=100),
            patch.object(
                self.access.client,
                "request",
                side_effect=[
                    httpx.Response(429, headers={"retry-after": "4"}, request=req),
                    httpx.Response(200, request=req),
                ],
            ),
        ):
            self.assertEqual(self.access._request(url).status_code, 200)
            self.assertGreaterEqual(sleep.call_args.args[0], 4)

    def test_retry_limit(self):
        with (
            patch("access.time.sleep"),
            patch.object(
                self.access.client, "request", side_effect=httpx.ConnectError("offline")
            ) as request,
        ):
            with self.assertRaises(httpx.ConnectError):
                self.access._request("https://egov.kg/")
            self.assertEqual(request.call_count, 3)
