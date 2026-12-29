"""旧版政府采集和全来源回采的命令行入口。"""
import argparse
from datetime import date
from pathlib import Path
import subprocess
import sys

from access import probe
from config import URLS
from discovery.watchlist import sources
from full import run
from runner import run_crawler
from storage.export import export_archive, validate_archive


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=date.fromisoformat)
    parser.add_argument("--source", choices=[s["source_id"] for s in sources()])
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--watchlist", action="store_true")
    parser.add_argument("--tier", type=int, choices=range(1,5))
    parser.add_argument("--failed", action="store_true")
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--replay-baseline", action="store_true")
    parser.add_argument("--survey-file", type=Path, default=Path("docs/all_sources_access.json"))
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--export", type=Path)
    parser.add_argument("--validate-zip", type=Path)
    args = parser.parse_args()
    if args.probe:
        probe()
    elif args.validate_zip:
        print(validate_archive(args.validate_zip)["record_count"])
    elif args.replay_baseline:
        subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","tests","-p","test_replay.py"],check=True)
    elif args.date:
        folder = args.output_dir or Path("data") / f"{args.date}-full"
        if args.export:
            print(export_archive(folder,args.export,args.date))
        elif args.watchlist or args.tier or args.failed or args.replay or (args.source and args.source not in URLS):
            if not args.survey_file.is_file():
                parser.error("missing --survey-file, run the source survey first")
            run(args.date,folder,args.survey_file,args.source,args.tier,args.failed,args.replay)
        else:
            run_crawler(args.date,args.source,output_dir=args.output_dir)
    else:
        parser.error("use --date, --probe, --replay-baseline or --validate-zip")


if __name__ == "__main__":
    main()
