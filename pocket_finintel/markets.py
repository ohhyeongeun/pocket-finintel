"""Daily observation-date replay. No backfill from the future."""
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date
from math import isfinite
from pathlib import Path
from urllib.request import Request, build_opener
from .sources import Direct
from .analysis import early_warning

SERIES = ("DEXKOUS", "VIXCLS", "BAA10Y", "T10Y2Y")


def load_series(key, folder=None):
    if key not in SERIES:
        raise ValueError(key)
    if folder:
        raw = (Path(folder)/key).read_bytes()
    else:
        url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="+key
        req = Request(url, headers={"User-Agent": "Pocket-FinIntel/1.0 (+https://github.com/ohhyeongeun/pocket-finintel)"})
        with build_opener(Direct()).open(req, timeout=45) as r:
            raw = r.read(3000001)
        if len(raw) > 3000000:
            raise ValueError("oversized CSV")
    reader = csv.reader(raw.decode("utf-8-sig").splitlines())
    if next(reader)[-1] != key:
        raise ValueError("unexpected series")
    values = {}
    for d, value in reader:
        if value in ("", "."):
            continue
        x = float(value)
        if d in values or not isfinite(x) or (key in SERIES[:2] and x <= 0):
            raise ValueError("invalid observation")
        values[date.fromisoformat(d).isoformat()] = x
    return values


def panel(folder=None, end=None):
    with ThreadPoolExecutor(4) as pool:
        tables = dict(zip(SERIES, pool.map(lambda k: load_series(k, folder), SERIES)))
    indexes = {k: sorted(t) for k, t in tables.items()}
    fx = tables["DEXKOUS"]
    history = []
    for d in indexes["DEXKOUS"]:
        if d < "1994-01-01" or (end and d > end):
            continue
        history.append(dict(topic="USD/KRW", source="FRED", day=d, value=fx[d]))
        signal = early_warning(history[-22:], d)
        if not signal or d < "1995-01-01":
            continue
        item = signal[0]
        item["fixing"] = fx[d]
        item["observed"] = {}
        for key in SERIES[1:]:
            # Strictly earlier macro observation, maximum seven calendar days.
            idx = bisect_right(indexes[key], d)-1
            if idx >= 0 and indexes[key][idx] == d:
                idx -= 1
            if idx < 0:
                break
            prev = indexes[key][idx]
            if (date.fromisoformat(d)-date.fromisoformat(prev)).days > 7:
                break
            item[key] = tables[key][prev]
            item["observed"][key] = prev
        else:
            yield item


def regime(point):
    """FX shock plus one corroborating flag. Thresholds are engineering choices."""
    reasons = [label for label, active in (
        ("VIX ≥ 25", point["VIXCLS"] >= 25),
        ("Baa spread ≥ 2.5pp", point["BAA10Y"] >= 2.5),
        ("10Y−2Y ≤ 0", point["T10Y2Y"] <= 0)) if active]
    return dict(point, reasons=reasons, confirmed=bool(point["alert"] and reasons))


def smoothed(hits, count, prior, strength=100):
    """Shrink sparse bucket frequencies toward the training-set base rate."""
    if not 0 <= hits <= count or not 0 <= prior <= 1 or strength <= 0:
        raise ValueError("invalid calibration parameters")
    return (hits + prior*strength)/(count+strength)


def calibrate(past, flag):
    # past consists solely of mature (confirmed, pre-event) pairs.
    if not past:
        return None
    prior = (sum(y for _, y in past)+1)/(len(past)+2)
    bucket = [y for f, y in past if f == flag]
    return smoothed(sum(bucket), len(bucket), prior)
