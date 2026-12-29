"""精确筛选由自然日采集的比什凯克新闻。"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from config import TIMEZONE

Decision = Literal["include", "outside", "review"]


@dataclass(frozen=True)
class PublicationWindow:
    start: datetime
    end: datetime

    def __post_init__(self):
        if self.start.utcoffset() is None or self.end.utcoffset() is None:
            raise ValueError("window boundaries must use explicit offsets")
        if self.start >= self.end:
            raise ValueError("publication window must have positive duration")

    @classmethod
    def last_48_hours(cls, end: datetime) -> "PublicationWindow":
        if end.utcoffset() is None:
            raise ValueError("window end must use an explicit offset")
        start = end.astimezone(timezone.utc) - timedelta(hours=48)
        return cls(start.astimezone(TIMEZONE), end.astimezone(TIMEZONE))

    def dates(self) -> tuple[date, ...]:
        begin = self.start.astimezone(TIMEZONE).date()
        last = (self.end.astimezone(TIMEZONE) - timedelta(microseconds=1)).date()
        return tuple(begin + timedelta(days=n) for n in range((last - begin).days + 1))

    def classify(self, article: dict) -> tuple[Decision, str]:
        value = article.get("published_at")
        if not isinstance(value, str):
            return "review", "missing publication time"
        try:
            if len(value) == 10 or article.get("date_precision") == "date":
                day = date.fromisoformat(value[:10])
                earliest = datetime.combine(day, time.min, TIMEZONE)
                latest = earliest + timedelta(days=1)
                if latest <= self.start or earliest >= self.end:
                    return "outside", ""
                if self.start <= earliest and latest <= self.end:
                    return "include", ""
                return "review", "publication date overlaps a window boundary"
            stamp = datetime.fromisoformat(value)
            if stamp.utcoffset() is None or article.get("timezone_verified") is False:
                return "review", "publication time zone is missing or inferred"
        except ValueError:
            return "review", "invalid publication time"
        return ("include", "") if self.start <= stamp < self.end else ("outside", "")
