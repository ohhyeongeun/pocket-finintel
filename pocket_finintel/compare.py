"""Paired local CPU model check. Run each model in a separate process."""
import argparse
import json
import time
from .markets import load_series
from .analysis import early_warning
from .validation import EVENTS, metrics
from .analyst import local_gguf


def sample(folder=None, full=False):
    fx = load_series("DEXKOUS", folder)
    rows = [dict(day=d, value=fx[d], source="FRED", topic="USD/KRW") for d in sorted(fx)]
    cases = []
    for event in EVENTS.values():
        past = [r for r in rows if r["day"] < event]
        for i in range(len(past)-10, len(past)):
            w = early_warning(past[i-21:i+1], past[i]["day"])[0]
            w["source"] = w["day"]
            cases.append(w)
    if full:
        return cases
    return [w for tag in (True, False) for w in [x for x in cases if x["alert"] == tag][:4]]


def benchmark(path, folder=None, full=False):
    cases = sample(folder, full)
    start = time.monotonic()
    result = local_gguf(dict(warnings=cases, headlines=[]), path, draft=False)
    result["seconds"] = round(time.monotonic()-start, 2)
    result["scores"] = metrics((c["expected"] == "ALERT", c["predicted"] == "ALERT")
                               for c in result["checks"])
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("model")
    p.add_argument("--folder")
    p.add_argument("--full", action="store_true")
    args = p.parse_args()
    print(json.dumps(benchmark(args.model, args.folder, args.full), indent=2))
