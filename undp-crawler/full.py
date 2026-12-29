"""按来源编排全名单回采，并以实际结果生成覆盖清单。"""
from collections import Counter
from collections.abc import Callable
from datetime import date
import json
from pathlib import Path

from collectors.publisher import harvest
from discovery.survey import SurveyAccess
from discovery.watchlist import sources
from processing.dates import now
from runner import run_crawler
from storage.files import read_json, write_json
from storage.reports import _manifest, write_csv

ADAPTERS = frozenset({"knews","kabar","economist","news24","vesti","unct","undp"})
RESTRICTED_STATUS = (401,403,451)


def survey_status(evidence):
    entries=evidence.get("entries", [])
    if any(e["access_status"]=="reachable" for e in entries):
        return "date_unverified"
    if any(e["access_status"]=="restricted" or e.get("robots_status") in RESTRICTED_STATUS
           or any(str(code) in " ".join(e["limitations"]) for code in RESTRICTED_STATUS)
           for e in entries):
        return "restricted"
    return "unreachable" if entries else "date_unverified"


def safe_evidence(survey):
    """保留公开入口和可解释的观察，不带临时页面文件名。"""
    return {sid:{**row, "entries":[{k:v for k,v in entry.items() if k!="probe_file"}
                     for entry in row.get("entries",[])]} for sid,row in survey.items()}


def finalize(folder: Path, survey: dict, extra_results: dict | None = None) -> list[dict]:
    """用本地清单与本轮结果统计来源、内容和复核记录。"""
    tier1=read_json(folder/"summary.json",{})
    reviews=read_json(folder/"needs_review.json",[])
    results={p.stem:read_json(p,{}) for p in (folder/"results").glob("*.json")}
    results.update(extra_results or {})
    reviews=[r for r in reviews if r["source_id"] not in results]
    for report in results.values():
        reviews.extend(report.get("reviews",[]))
    original_reviews=[]
    if (folder/"needs_review.csv").exists():
        import csv
        with (folder/"needs_review.csv").open(encoding="utf-8",newline="") as f:
            original_reviews=list(csv.DictReader(f))
    review_keys={(r["source_id"],r.get("source_url")) for r in reviews}
    reviews.extend(r for r in original_reviews if r["source_id"] not in results and
                   (r["source_id"],r.get("source_url")) not in review_keys)
    coverage=[]
    for source in sources():
        sid=source["source_id"]
        evidence=survey.get(sid,{})
        report=results.get(sid,{})
        old=tier1.get(sid,{}) if sid not in ADAPTERS else {}
        saved=[]
        for path in sorted((folder/"articles").glob(f"{sid}-*.json")):
            article=read_json(path,{})
            if "tier" not in article:
                method=article["collection_method"]
                article.update(tier=source["tier"],source_type=source["source_type"],publisher=source["publisher"],
                               canonical_url=article["source_url"],content_status="full_text",
                               extraction_method="scrapling_selector",discovered_via=[method],
                               first_publication_verified=False)
                write_json(path,article)
            saved.append(article)
        status=report.get("status") or survey_status(evidence)
        limitations=list(report.get("limitations",[]))
        if old:
            if old.get("access_status") in ("partial","success") and saved:
                status="partial"
            elif old.get("access_status")=="failed":
                status="parse_failed"
            elif any("robots disallow" in str(e).lower() for e in old.get("errors",[])):
                status="restricted"
            elif old.get("access_status")=="inaccessible":
                status="unreachable"
            elif old.get("access_status")=="no_articles":
                status="date_unverified"
            limitations.extend(old.get("errors",[]))
        if sid == "cabinet" and evidence.get("historical_check"):
            limitations = [value for value in limitations if "independent language indexes not checked" not in value]
            limitations.append("Three pages each from Russian, Kyrgyz and English indexes. Target-day Russian and Kyrgyz IDs matched; no target-day English index entry observed.")
        if sid == "nbkr" and evidence.get("historical_check"):
            limitations.append("327 policy-rate PDF links across three languages; no label matched 17.12.2026. Label date semantics still unverified.")
        if sid == "kabar" and report:
            limitations.append("Three dated language archives checked. Cross-language versions with independent URLs kept separately.")
        if sid in ("finance","economy","digital","agriculture") and old:
            limitations.append("Egov API only. Robots URL returned HTML with no parsed rule under the prior Access behavior.")
        if saved and not limitations:
            limitations.append("Coverage restricted to traversed lists and available languages")
        if not saved and not report and not old:
            limitations.append("Access investigation only. Date coverage has not been verified.")
        if source["source_type"]=="telegram" and evidence.get("historical_check",{}).get("target_message_urls"):
            status="partial"
            limitations.append("Public messages observed. Publisher article identity not verified for these links.")
        if source["source_type"]=="telegram" and not evidence.get("entries"):
            limitations.append("No channel confirmed from accessible publisher pages")
        limitations.extend(evidence.get("limitations",[]))
        row=dict(source_id=sid,tier=source["tier"],source_type=source["source_type"],publisher=source["publisher"],
                 status=status,article_count=len(saved), content_status=dict(Counter(a["content_status"] for a in saved)),
                 languages={lang:sum(bool(a["content"].get(lang)) for a in saved) for lang in source["languages"]},
                 target_candidates=report.get("candidates"),pages_fetched=report.get("pages_fetched",old.get("pages_fetched")),
                 last_attempt_new_records=report.get("records",old.get("articles_downloaded")),
                 failures=report.get("failures",[]),limitations=list(dict.fromkeys(limitations)),
                 access_evidence=evidence,sample_urls=[a["source_url"] for a in saved[:3]])
        coverage.append(row)
        if sid in results:
            tier1[sid]=dict(access_status=status,articles_downloaded=len(saved),
                             pages_fetched=report.get("pages_fetched"),errors=report.get("failures",[]),
                             limitations=limitations)
    write_json(folder/"summary.json",tier1)
    write_json(folder/"source_coverage.json",coverage)
    write_json(folder/"needs_review.json",reviews)
    write_csv(folder/"needs_review.csv",reviews,"source_id article_id source_url published_at_raw raw_file reason")
    _manifest(folder)
    with (folder/"run.log").open("a",encoding="utf-8") as log:
        print(now(),json.dumps({r["source_id"]:r["status"] for r in coverage},ensure_ascii=False),file=log)
    return coverage


def runnable_sources() -> list[dict]:
    """返回已有采集器的来源，排除仅调查的登记项。"""
    return [source for source in sorted(sources(), key=lambda item: item["tier"])
            if source["tier"] == 1 or source["source_id"] in ADAPTERS]


def run(target: date, folder: Path, survey_file: Path, source_id=None, tier=None, failed=False, replay=False,
        *, source_ids: set[str] | None = None,
        on_source: Callable[[str, dict | None], None] | None = None, legacy_access=None):
    survey=read_json(survey_file,{})
    previous={r["source_id"]:r for r in read_json(folder/"source_coverage.json",[])}
    folder.mkdir(parents=True,exist_ok=True)
    for source in runnable_sources():
        sid=source["source_id"]
        if (source_id and sid!=source_id) or (tier and source["tier"]!=tier):
            continue
        if source_ids is not None and sid not in source_ids:
            continue
        if failed and previous.get(sid,{}).get("status") not in ("partial","unreachable","parse_failed","date_unverified"):
            continue
        if source["tier"] == 1 and replay:
            continue
        if on_source:
            on_source(sid,None)
        try:
            if source["tier"] == 1:
                report = run_crawler(target,sid,output_dir=folder,access=legacy_access)[sid]
            else:
                domains=source["allowed_hosts"]+(["en.kabar.kg"] if sid=="kabar" else [])
                with SurveyAccess(domains) as access:
                    report=harvest(access,source,target,folder,survey.get(sid,{}).get("entries",[]),replay=replay)
        except Exception as error:
            report=dict(status="parse_failed",records=0,reviews=[],failures=[str(error)[:250]],
                        limitations=["Source attempt stopped before normal reporting"])
        if "status" in report:
            write_json(folder/"results"/f"{sid}.json",report)
            print(sid,report,flush=True)
        if on_source:
            on_source(sid,report)
    return finalize(folder,safe_evidence(survey))
