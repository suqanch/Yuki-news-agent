"""从本轮证据生成全来源调查表。"""
import argparse
from collections import Counter
from pathlib import Path

from full import safe_evidence
from storage.files import atomic_write,read_json,write_json


def report(folder: Path, output: Path):
    coverage=read_json(folder/"source_coverage.json",[])
    rows=["# UNDP 全来源访问与历史覆盖","",
          "目标日为 2026-12-17，按 Asia/Bishkek 计算。调查结果记录实际访问的 URL、访问时间、状态、日期证据和范围。","",
          "来源状态及按语言和正文状态计数见本地 source_coverage.json。入口详情和复测请求同时保存在 all_sources_access.json。",""]
    for tier in range(1,5):
        rows += [f"## Tier {tier}","",
            "| 来源 | 历史覆盖状态 | 数据包记录数 | 入口或候选证据 | 缺口 |",
            "| --- | --- | ---: | --- | --- |"]
        for r in coverage:
            if r["tier"]!=tier:
                continue
            evidence=r["access_evidence"]
            statuses=Counter(str(e.get("status") or e["access_status"]) for e in evidence.get("entries",[]))
            entry_text=", ".join(f"{k} × {v}" for k,v in statuses.items()) or "尚无已确认的 URL"
            method={e["collection_method"] for e in evidence.get("entries",[])}
            if method:
                entry_text += "，" + " / ".join(sorted(method))
            if r["target_candidates"] is not None:
                entry_text += f"，{r['target_candidates']} 个详情候选"
            historical=evidence.get("historical_check",{})
            if historical.get("target_message_urls"):
                entry_text += f"，{len(historical['target_message_urls'])} 条目标日公开消息链接"
            notes="；".join([*r["limitations"],*r["failures"][:1]]) or "详见访问记录"
            notes=notes.replace("|","\\|").replace("\n"," ")
            rows.append(f"| {r['publisher']} ({r['source_id']}) | {r['status']} | {r['article_count']} | {entry_text} | {notes} |")
        rows.append("")
    rows += ["## 日期与内容证据","",
             "- 政府 API 保留原字段和时区假设。国家银行用列表日期，内阁优先用详情标注。政策 PDF 列表上的日期语义仍需独立核实。",
             "- 媒体查回发布者原页核实发布日期。RSS 时间和 sitemap lastmod 只供发现。需要保留的冲突日期写入 needs_review。",
             "- Telegram 只保存经过官网指向确认的公开频道证据。目标日消息链接作为调查记录保留。",
             "- Google News 五组查询的历史参数已构造，robots 禁止自动请求。本轮没有索引或重定向证据。",
             "- 站点未覆盖、日期未核验、请求失败或权限限制均不代表该站在目标日无新闻。",
             ""]
    atomic_write(output,("\n".join(rows)+"\n").encode("utf-8"))


def build_evidence(folder:Path, destination:Path):
    raw=read_json(folder/"routes.json",{})
    extras={
        "cabinet":"cabinet_independent_indexes",
        "nbkr":"nbkr_policy_archives",
        "telegram_news24":"telegram_news24",
        "telegram_akipress":"telegram_akipress",
        "telegram_economist":"telegram_economist",
    }
    for sid,key in extras.items():
        x=read_json(folder/f"{key}.json",None)
        if x is not None:
            if sid=="nbkr":
                x={name:dict(pdf_links=len(items),target_matches=sum(i["listed_date"]=="17.12.2026" for i in items))
                   for name,items in x.items()}
            raw[sid]["historical_check"]=x
    write_json(destination,safe_evidence(raw))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--folder",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    report(args.folder,args.output)
