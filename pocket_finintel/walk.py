"""Conditional event frequencies with annual expanding, purged training windows."""
from .markets import panel, regime, calibrate
from .validation import EVENTS, metrics


def evaluate(rows):
    days = [r["day"] for r in rows]
    if sorted(set(days)) != days or not days:
        raise ValueError("need unique ordered dates")
    windows = {k: set([d for d in days if d < event][-10:])
               for k, event in EVENTS.items() if days[0] < event <= days[-1]}
    positives = set().union(*windows.values())
    labels = [d in positives for d in days]

    def compare(indices, field):
        alarms = {days[i] for i in indices if rows[i][field]}
        tested = set(days[i] for i in indices)
        return dict(metrics=metrics((labels[i], rows[i][field]) for i in indices),
                    events={k: sorted(alarms & w) for k, w in windows.items() if w <= tested})

    folds = []
    squared, constant, test = [], [], []
    for year in sorted({d[:4] for d in days if d >= "2000"}):
        ids = [i for i, d in enumerate(days) if d[:4] == year]
        cutoff = ids[0]-10
        if cutoff < 252:
            continue
        past = [(rows[i]["confirmed"], labels[i]) for i in range(cutoff)]
        rates = [calibrate(past, flag) for flag in (False, True)]
        base = (sum(labels[:cutoff])+1)/(cutoff+2)
        for i in ids:
            squared.append((rates[rows[i]["confirmed"]]-labels[i])**2)
            constant.append((base-labels[i])**2)
        folds.append(dict(year=year, trained_through=days[cutoff-1], n=len(ids),
                          train_rates=rates, observed=sum(labels[i] for i in ids),
                          alarms=sum(rows[i]["confirmed"] for i in ids),
                          hits=sum(labels[i] and rows[i]["confirmed"] for i in ids),
                          fx_only=sum(rows[i]["alert"] for i in ids)))
        test.extend(ids)
    if not test:
        raise ValueError("insufficient history")
    return dict(first=days[0], last=days[-1], count=len(rows), folds=folds,
                full={k: compare(range(len(rows)), k) for k in ("alert", "confirmed")},
                forward={k: compare(test, k) for k in ("alert", "confirmed")},
                brier=sum(squared)/len(test), base_brier=sum(constant)/len(test))


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder")
    args = parser.parse_args()
    series = [regime(r) for r in panel(args.folder, "2025-12-31")]
    if not series or series[0]["day"] > "1995-01-10" or series[-1]["day"] < "2025-12-20":
        raise ValueError("history coverage incomplete")
    print(json.dumps(evaluate(series), indent=2))
