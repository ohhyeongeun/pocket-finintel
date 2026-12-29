import argparse
import csv
import json
from datetime import date
from . import brief, render
from .sources import live


def main():
    p = argparse.ArgumentParser(description="개인 금융 정보 브리핑")
    p.add_argument("--csv", action="append", default=[])
    p.add_argument("--live", action="store_true")
    p.add_argument("--db", default=":memory:")
    p.add_argument("--watch", action="append", default=[])
    p.add_argument("--as-of", type=date.fromisoformat)
    p.add_argument("--move", type=float, default=3)
    p.add_argument("--gap", type=float, default=0.5)
    p.add_argument("--age", type=int, default=5)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    if args.live and args.as_of:
        p.error("use archived CSV for historical runs")
    rows, errors = live() if args.live else ([], [])
    try:
        for path in args.csv:
            with open(path, encoding="utf-8-sig", newline="") as f:
                rows.extend(csv.DictReader(f))
        report = brief(rows, db=args.db, watch=args.watch, as_of=args.as_of,
                       move=args.move, gap=args.gap, age=args.age)
    except (ValueError, OSError, csv.Error) as exc:
        p.error(str(exc))
    report["errors"] = errors
    print(json.dumps(report, ensure_ascii=False, allow_nan=False) if args.json else render(report))
    return 2 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
