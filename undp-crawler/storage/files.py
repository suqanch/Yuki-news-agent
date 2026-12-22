"""原子写入和原始响应归档。"""

import hashlib
import json
from pathlib import Path
from typing import Any

import httpx

from models import CollectionContext


def calculate_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_bytes(data)
    temp.replace(path)


def write_json(path: Path, obj: Any) -> None:
    atomic_write(path, json.dumps(obj, ensure_ascii=False, indent=2).encode())


def read_json(path: Path, default: Any) -> Any:
    return json.loads(path.read_text("utf8")) if path.exists() else default


def save_raw_response(
    ctx: CollectionContext, response: httpx.Response, label: str
) -> str:
    """按响应摘要保存并返回相对路径。"""
    data = response.content
    path = (
        ctx.output_dir
        / "raw"
        / ctx.source_id
        / (
            label
            + "-"
            + calculate_sha256(data)[:14]
            + (
                ".json"
                if "json" in response.headers.get("content-type", "")
                else ".html"
            )
        )
    )
    atomic_write(path, data)
    ctx.stats["pages_fetched"] += 1
    return str(path.relative_to(ctx.output_dir))
