"""Combine a private desk snapshot and two model runs without exporting articles."""
import argparse
import json
from pathlib import Path
from .korean import evaluate_replies
from .validation import EVENTS, metrics
from datetime import date


def validate_models(models):
    if len(models) != 2:
        raise ValueError("two benchmark runs required")
    reference = None
    for name, run in models.items():
        rows = run["checks"]
        samples = [(r["source"], r["expected"]) for r in rows]
        if len(set(k for k, _ in samples)) != 40 or len(samples) != 40:
            raise ValueError(f"{name}: need 40 distinct observations")
        days = [date.fromisoformat(d) for d, _ in samples]
        if days != sorted(days):
            raise ValueError("dates out of order")
        for event in EVENTS.values():
            delta = [(date.fromisoformat(event)-d).days for d in days]
            if sum(0 < n <= 25 for n in delta) != 10:
                raise ValueError("missing or out-of-window observations")
        if reference is not None and samples != reference:
            raise ValueError("models were not compared on the same cases")
        reference = samples
        if any(r[k] not in ("ALERT", "NORMAL") for r in rows for k in ("expected", "predicted")):
            raise ValueError("invalid model label")
        score = metrics((r["expected"] == "ALERT", r["predicted"] == "ALERT") for r in rows)
        if score != run["scores"] or any(r["agreement"] != (r["expected"] == r["predicted"]) for r in rows):
            raise ValueError("inconsistent model output")


def aggregate(report, cases, models):
    validate_models(models)
    if report["errors"] or not report["integration"]["sandbox"]["reconciled"]:
        raise ValueError("cannot publish an incomplete run as verified")
    return dict(as_of=report["as_of"], feeds=report["feeds"], errors=report["errors"],
                walk=report["performance"], replies=evaluate_replies(cases), models=models,
                ledger=report["integration"]["sandbox"],
                revisions=[dict(receipt=r["receipt"], changed=len(r["rows"]),
                                deltas=[x["delta"] for x in r["rows"] if x["delta"] is not None])
                           for r in report["revisions"]])


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--desk", default="private/desk.json")
    p.add_argument("--cases", default="examples/korean_claims.json")
    p.add_argument("--three", required=True)
    p.add_argument("--seven", required=True)
    a = p.parse_args()
    result = aggregate(json.loads(read(a.desk)), json.loads(read(a.cases)),
                       {"3B": json.loads(read(a.three)), "7B": json.loads(read(a.seven))})
    print(json.dumps(result, ensure_ascii=False, indent=2))
