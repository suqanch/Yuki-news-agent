"""按直链保存文档，校验已有文件后复用。"""

from collections.abc import Iterable
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from models import CollectionContext
from storage.files import atomic_write, calculate_sha256


def save_attachments(
    ctx: CollectionContext, url: str | None, links: Iterable[str], existing: list[dict]
) -> list[dict]:
    attachments = {item["url"]: item for item in existing}
    for link in set(links):
        attachment_url = urljoin(url, link)
        ext = Path(urlsplit(attachment_url).path).suffix.lower()
        if ext not in [
            ".pdf",
            ".doc",
            ".docx",
            ".xls",
            ".xlsx",
            ".ppt",
            ".pptx",
            ".zip",
        ]:
            continue
        path = (
            ctx.output_dir
            / "attachments"
            / (calculate_sha256(attachment_url.encode()) + ext)
        )
        if path.exists() and attachments.get(attachment_url, {}).get(
            "sha256"
        ) == calculate_sha256(path.read_bytes()):
            continue
        try:
            data = ctx.access.get(attachment_url).content
            if not data or data.lstrip().startswith(b"<"):
                raise ValueError("invalid attachment")
            atomic_write(path, data)
            attachments[attachment_url] = dict(
                url=attachment_url,
                status="downloaded",
                file=str(path.relative_to(ctx.output_dir)),
                sha256=calculate_sha256(data),
            )
        except Exception as e:
            ctx.record_error(e)
            ctx.stats["failed_downloads"] += 1
            attachments[attachment_url] = dict(url=attachment_url, status="failed")
    return list(attachments.values())
