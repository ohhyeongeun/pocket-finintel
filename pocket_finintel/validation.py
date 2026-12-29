"""Repeatable historical replay. Never fit thresholds on the event dates."""
import argparse
from itertools import combinations
import json
from pathlib import Path
from .analysis import early_warning, classify, graph, review
from .feeds import parse, URLS
from .sources import Direct
from urllib.request import Request, build_opener

EVENTS = {"Korea IMF request": "1997-11-21", "Lehman": "2008-09-15",
          "WHO pandemic": "2020-03-11", "SVB": "2023-03-10"}


def metrics(pairs):
    pairs = list(pairs)
    tp, fp, fn, tn = [pairs.count(x) for x in [(1, 1), (0, 1), (1, 0), (0, 0)]]

    def ratio(a, b):
        return a / b if b else None

    return dict(tp=tp, fp=fp, fn=fn, tn=tn, accuracy=ratio(tp+tn, len(pairs)),
                precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn),
                specificity=ratio(tn, tn+fp), f1=ratio(2*tp, 2*tp+fp+fn))


def backtest(raw):
    rows = sorted((r for r in parse("FRED", raw, URLS["FRED"])
                   if "1994-01-01" <= r["day"] < "2026-01-01"), key=lambda r: r["day"])
    days = [r["day"] for r in rows]
    if len(set(days)) != len(days) or len(days) < 7500:
        raise ValueError("incomplete or duplicate history")
    signals = {}
    for i, d in enumerate(days):
        if d >= "1995-01-01":
            point = early_warning(rows[i-21:i+1], d)
            if point:
                signals[d] = point[0]["alert"]
    result = {}
    for horizon in (10, 5, 20):
        positive, events = set(), {}
        for name, event in EVENTS.items():
            window = [d for d in days if d < event][-horizon:]
            positive.update(window)
            hits = [d for d in window if signals.get(d)]
            events[name] = dict(anchor=event, first=window[0], last=window[-1],
                                eligible=sum(d in signals for d in window), hits=hits)
        score = metrics((d in positive, alarm) for d, alarm in signals.items())
        score.update(events=events, detected=sum(bool(e["hits"]) for e in events.values()),
                     eligible=len(signals), skipped=sum(d >= "1995-01-01" for d in days)-len(signals),
                     no_alarm_accuracy=1-(score["tp"]+score["fn"])/len(signals))
        result[str(horizon)] = score
    return result


def opposed(a, b):
    pair = [dict(day="2026-01-01", title=t, evidence=[], sources=1) for t in (a, b)]
    classify(pair)
    graph(pair)
    review(pair)
    return any(flag.startswith("방향 상충") for h in pair for flag in h["flags"])


def evaluate(cases):
    outcomes = [(label, opposed(a, b)) for label, a, b in cases]
    return dict(metrics=metrics(outcomes),
                mistakes=[i+1 for i, (y, prediction) in enumerate(outcomes) if y != prediction])



def audit_desk(report):
    # Individually reviewed non-conflicting Yonhap titles from the Dec 29 snapshot.
    ids = """20261228113400030 20261229040051008 20261229042051008 20261229047400030
             20261229049451008 20261229084700002 20261229087700073 20261229131400002
             20261229134000008 20261229134051008 20261229140100002 20261229149600008
             20261229149651008""".split()
    by_url = {r["url"]: h for h in report["headlines"] for r in h["evidence"]}
    titles = [by_url["https://www.yna.co.kr/view/AKR"+i]["title"] for i in ids]
    dart = [h for h in report["headlines"] if h["topic"] == "DART"]
    from .dart import filings
    truth = filings("2026-12-29")
    flags = {h["evidence"][0]["url"]: "정정·부인 표현" in h["flags"] for h in dart}
    return dict(news=evaluate([(0, a, b) for a, b in combinations(titles, 2)]),
                corrections=metrics((r["correction_marker"], flags[r["url"]]) for r in truth))


def model_history(raw, path):
    from .analyst import local_gguf
    rows = sorted(parse("FRED", raw, URLS["FRED"]), key=lambda r: r["day"])
    sample = []
    for event in EVENTS.values():
        past = [r for r in rows if r["day"] < event]
        for i in range(len(past)-10, len(past)):
            w = early_warning(past[i-21:i+1], past[i]["day"])[0]
            w["source"] = w["day"]
            sample.append(w)
    checks = local_gguf(dict(warnings=sample, headlines=[]), path, draft=False)["checks"]
    return metrics((x["expected"] == "ALERT", x["predicted"] == "ALERT") for x in checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fred", type=Path)
    parser.add_argument("--pairs", type=Path, default=Path("examples/pairs.json"))
    parser.add_argument("--snapshot", type=Path, help="original 2026-12-29 UTC desk only")
    parser.add_argument("--gguf", type=Path)
    args = parser.parse_args()
    if args.fred:
        data = args.fred.read_bytes()
    else:
        req = Request(URLS["FRED"], headers={"User-Agent": "Pocket-FinIntel/1.1"})
        with build_opener(Direct()).open(req, timeout=45) as response:
            data = response.read()
    result = dict(backtest=backtest(data),
                  controlled=evaluate(json.loads(args.pairs.read_text(encoding="utf8"))))
    if args.snapshot:
        result["observed"] = audit_desk(json.loads(args.snapshot.read_text(encoding="utf8")))
    if args.gguf:
        result["llm_rule_agreement"] = model_history(data, args.gguf)
    print(json.dumps(result, indent=2))
