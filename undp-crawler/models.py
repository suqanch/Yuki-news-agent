"""一次来源采集的状态。"""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from access import Access


@dataclass
class CollectionContext:
    """独立统计和复核队列，网络客户端只在同轮任务内共享。"""

    source_id: str
    target_date: date
    output_dir: Path
    access: Access
    seen: set[str] = field(default_factory=set, init=False)
    reviews: list[dict] = field(default_factory=list, init=False)
    stats: dict = field(init=False)

    def __post_init__(self) -> None:
        method = {
            "cabinet": "system_curl_scrapling",
            "nbkr": "scrapling",
            "president": "httpx_access_only",
        }.get(self.source_id, "httpx_api")
        self.stats = dict(
            access_status="failed",
            collection_method=method,
            pages_fetched=0,
            articles_discovered=0,
            articles_in_date_range=0,
            articles_downloaded=0,
            duplicates=0,
            needs_review=0,
            failed_downloads=0,
            errors=[],
        )

    def record_error(self, message: object) -> None:
        self.stats["errors"].append(str(message)[:250])


@dataclass(kw_only=True)
class ArticleInput:
    """采集器从网页或接口提取的原始字段，尚未判定日期或合并语言。"""

    article_id: str | int
    raw: str | None
    evidence: str
    language_urls: dict[str, str | None]
    titles: dict[str, str | None]
    texts: dict[str, str | None]
    raw_file: str
    links: list[str] | tuple[str, ...] = ()
    updated: str | None = None
    extra_files: list[str] | tuple[str, ...] = ()

    @property
    def source_url(self) -> str | None:
        return next(
            (
                self.language_urls[code]
                for code in ("ru", "kg", "en")
                if self.language_urls.get(code)
            ),
            None,
        )
