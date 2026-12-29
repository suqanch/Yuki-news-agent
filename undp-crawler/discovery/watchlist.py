"""读取来源登记，并按回采日期构造查询。"""
import json
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode


def sources():
    return json.loads(Path(__file__).with_name("sources.json").read_text(encoding="utf-8"))


def entries(source: dict, target: date) -> list[str]:
    if source["source_type"] == "search":
        q = source["query"] + f" after:{target - timedelta(days=1)} before:{target + timedelta(days=2)}"
        return ["https://news.google.com/rss/search?" + urlencode(dict(q=q, **source["parameters"]))]
    return source["urls"]
