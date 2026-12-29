"""从允许的来源核查网站声明的历史入口及结构。"""
from datetime import date

from discovery.survey import local_day, parse_feed


def date_from_node(node) -> str:
    for field in ("datetime", "content"):
        if node.attrib.get(field):
            return node.attrib[field]
    return str(node.get_all_text(separator=" ", strip=True))


def dated_links(doc, selector: str, time_selector: str, link_selector: str):
    """同一张列表卡片内配对链接与日期。"""
    for card in doc.css(selector):
        links = card.css(link_selector)
        dates = card.css(time_selector)
        if len(links) == 1 and len(dates) == 1:
            yield str(links[0].attrib.get("href") or ""), date_from_node(dates[0])


def feed_candidates(body: bytes, target: date):
    """Feed 的时间仅供发现候选，正文必须再回到发布者核验。"""
    rows = parse_feed(body)
    if rows is None:
        raise ValueError("expected RSS or Atom")
    for item in rows:
        date_raw = item.get("published") or item.get("pubDate") or item.get("date") or ""
        if local_day(date_raw) == target.isoformat() and item.get("link"):
            yield item["link"], date_raw
