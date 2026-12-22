"""比什凯克当地日期和精度。"""

from datetime import date, datetime

from config import TIMEZONE


def now() -> str:
    return datetime.now(TIMEZONE).isoformat()


def in_window(timestamp: str, target_date: date) -> bool:
    """输入已换算成当地时间，比较自然日即左闭右开的午夜区间。"""
    return timestamp[:10] == target_date.isoformat()


def normalize_published_at(raw: str | None) -> tuple[str | None, bool]:
    """保留日期精度，并返回是否有明确的时区偏移。"""
    # 仅有日期时保留日期精度。无偏移时间按发布机构当地时间解释。
    if not raw:
        return None, False
    if len(raw) == 10 and raw[2] == ".":
        return datetime.strptime(raw, "%d.%m.%Y").date().isoformat(), False
    if len(raw) == 10:
        return date.fromisoformat(raw).isoformat(), False
    timestamp = datetime.fromisoformat(raw)
    return (
        timestamp.astimezone(TIMEZONE)
        if timestamp.tzinfo
        else timestamp.replace(tzinfo=TIMEZONE)
    ).isoformat(), bool(timestamp.tzinfo)
