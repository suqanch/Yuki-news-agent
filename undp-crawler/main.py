"""命令行入口。"""

import argparse
from datetime import date

from access import probe
from config import URLS
from runner import run_crawler


def main() -> None:
    """选择访问探测或按日期采集。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=date.fromisoformat)
    parser.add_argument("--source", choices=URLS)
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    if args.probe:
        probe()
    elif args.date:
        run_crawler(args.date, args.source)
    else:
        parser.error("use --date or --probe")


if __name__ == "__main__":
    main()
