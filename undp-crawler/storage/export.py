"""构建 Agent 上传 ZIP，核对每条文章和来源索引。"""
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

from config import TIMEZONE
from processing.dates import in_window, normalize_published_at
from storage.files import calculate_sha256, read_json
from processing.window import PublicationWindow
from datetime import datetime

CONTENT_STATUSES = {"full_text","snippet_only","headline_only","unavailable"}


PACKAGE_README = {
    "zh": (
        "# UNDP Kyrgyzstan 文章证据包\n\n"
        "manifest.json 记录日期、时区、文件及内容状态。source_coverage.json 说明覆盖范围。\n"
        "articles/ 保留发布者原文与日期证据。needs_review.json 包含待核记录。\n"
        "raw_file、raw_files 和附件 file 指向本机完整档案。原始响应及二进制附件另存。\n"
        "保留月份、日期和时区假设。引用时使用发布者链接，关注正文及日期证据字段。\n"
    ),
    "en": (
        "# UNDP Kyrgyzstan Article Evidence Package\n\n"
        "manifest.json describes the collection window, time zone, files and content status. "
        "source_coverage.json documents coverage.\n"
        "articles/ contains original publisher text and publication evidence. "
        "needs_review.json lists records that need review.\n"
        "raw_file, raw_files and attachment file paths refer to the local run archive. "
        "Original responses and binary attachments are stored separately.\n"
        "Use publisher links when citing articles and retain date precision and time-zone assumptions.\n"
    ),
}


def validate_archive(path: Path) -> dict:
    """验证路径、UTF-8、文章、复核区与清单的一致性。"""
    with ZipFile(path) as zip_file:
        names = zip_file.namelist()
        if len(set(names)) != len(names) or zip_file.testzip() is not None:
            raise ValueError("ZIP integrity or duplicate filename")
        for name in names:
            path_parts = PurePosixPath(name)
            if path_parts.is_absolute() or ".." in path_parts.parts or "\\" in name:
                raise ValueError("unsafe archive path")
            zip_file.read(name).decode("utf-8")
        manifest = json.loads(zip_file.read("manifest.json"))
        coverage = json.loads(zip_file.read("source_coverage.json"))
        reviews = json.loads(zip_file.read("needs_review.json"))
        if len(reviews)!=manifest["review_count"]:
            raise ValueError("review count mismatch")
        sources = {item["source_id"] for item in coverage}
        if len(sources) != len(coverage) or len(sources) != manifest["source_count"]:
            raise ValueError("coverage count mismatch")
        index = manifest["articles"]
        if set(names) != {"manifest.json","source_coverage.json","needs_review.json","README.md",*index} or len(index) != manifest["record_count"]:
            raise ValueError("file index mismatch")
        window = None
        if manifest.get("window_type") == "rolling":
            window = PublicationWindow(
                datetime.fromisoformat(manifest["start_inclusive"]),
                datetime.fromisoformat(manifest["end_exclusive"]),
            )
        else:
            target = date.fromisoformat(manifest["target_date"])
        per_source = Counter()
        statuses = Counter()
        ids = set()
        for filename, digest in index.items():
            if not filename.startswith("articles/") or PurePosixPath(filename).suffix != ".json":
                raise ValueError("invalid record path")
            contents = zip_file.read(filename)
            if calculate_sha256(contents)!=digest:
                raise ValueError("article digest mismatch")
            article = json.loads(contents)
            sid=article["source_id"]
            key=sid,article["article_id"]
            if window is not None:
                eligible = window.classify(article)[0] == "include"
            else:
                published,_=normalize_published_at(article["published_at"])
                eligible = bool(published and in_window(published,target))
            if not eligible:
                raise ValueError("wrong publication window")
            if key in ids or sid not in sources or not article["date_evidence"] or not article["source_url"].startswith("https://"):
                raise ValueError("invalid article identity or evidence")
            if article["content_status"] not in CONTENT_STATUSES:
                raise ValueError("invalid content status")
            if article["content_status"] == "full_text" and not any(article["content"].values()):
                raise ValueError("missing full text")
            ids.add(key)
            per_source[sid]+=1
            statuses[article["content_status"]]+=1
        if any(row["article_count"] != per_source[row["source_id"]] for row in coverage):
            raise ValueError("coverage article counts mismatch")
        if statuses != Counter(manifest["content_status_counts"]):
            raise ValueError("content counts mismatch")
        return manifest


def export_archive(folder: Path, destination: Path, target: date, *,
                   window: PublicationWindow | None = None,
                   readme_language: str = "zh") -> dict:
    """按本地清单导出可复核的文章和覆盖信息。"""
    coverage=read_json(folder/"source_coverage.json",[])
    reviews=read_json(folder/"needs_review.json",[])
    original_files = sorted((folder/"articles").glob("*.json"))
    records={}
    for path in original_files:
        article=read_json(path,{})
        # 上传包保留可追溯的原链接。原件路径只适用于本地完整档案。
        records[f"articles/{path.name}"]=article
    manifest=dict(schema_version="1.1",target_date=target.isoformat(),timezone=TIMEZONE.key,
                  start_inclusive=target.isoformat()+"T00:00:00+06:00",
                  end_exclusive=(target+timedelta(days=1)).isoformat()+"T00:00:00+06:00",
                  record_count=len(records),source_count=len(coverage),review_count=len(reviews),
                  content_status_counts=dict(Counter(row["content_status"] for row in records.values())),articles={})
    if window is not None:
        manifest.update(schema_version="1.2", window_type="rolling", target_date=None,
                        start_inclusive=window.start.isoformat(), end_exclusive=window.end.isoformat())
    def encode(value):
        return json.dumps(value,ensure_ascii=False,indent=2).encode("utf-8")
    destination.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent,suffix=".zip",delete=False) as stream:
        temporary=Path(stream.name)
    try:
        with ZipFile(temporary,"w",ZIP_DEFLATED) as zip_file:
            for name,article in records.items():
                data=encode(article)
                zip_file.writestr(name,data)
                manifest["articles"][name]=calculate_sha256(data)
            zip_file.writestr("source_coverage.json",encode(coverage))
            zip_file.writestr("needs_review.json",encode(reviews))
            zip_file.writestr("manifest.json",encode(manifest))
            zip_file.writestr("README.md", PACKAGE_README[readme_language])
        result=validate_archive(temporary)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return dict(record_count=result["record_count"],source_count=result["source_count"],
                review_count=result["review_count"],bytes=destination.stat().st_size,
                sha256=calculate_sha256(destination.read_bytes()))
