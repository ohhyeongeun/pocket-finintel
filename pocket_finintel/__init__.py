"""Small local evidence store and daily briefing engine."""
import math
import sqlite3
from collections import defaultdict
from contextlib import closing
from datetime import date, datetime, timezone
from urllib.parse import urlsplit


def normalize(row):
    def field(key):
        value = row.get(key)
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            raise ValueError(f"invalid {key}")
        return value.strip()

    day = date.fromisoformat(field("day")).isoformat()
    topic, source, url = field("topic"), field("source"), field("url")
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None:
        raise ValueError("expected public HTTPS reference")
    if row.get("value") in ("", None):
        value, title = None, " ".join(field("title").split())
    else:
        value, title = float(row["value"]), ""
        if row.get("title") or not math.isfinite(value) or value <= 0:
            raise ValueError("provide either positive price or headline")
    return day, topic, source, url, title, value


def brief(rows=(), *, db=":memory:", watch=(), as_of=None, move=3.0, gap=0.5, age=5):
    """Ingest observations atomically and return a JSON-ready daily snapshot."""
    today = as_of or datetime.now(timezone.utc).date()
    if not (0 < move < math.inf and 0 <= gap < math.inf and age >= 0):
        raise ValueError("invalid thresholds")
    records = [normalize(r) for r in rows]
    if any(day > today.isoformat() for day, *_ in records):
        raise ValueError("future observation")
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("""CREATE TABLE IF NOT EXISTS evidence(
            day TEXT, topic TEXT, source TEXT, url TEXT, title TEXT, value REAL,
            PRIMARY KEY(day,topic,source,url,title))""")
        before = con.total_changes
        con.executemany("""INSERT INTO evidence VALUES(?,?,?,?,?,?)
            ON CONFLICT DO UPDATE SET value=excluded.value
            WHERE evidence.value IS NOT excluded.value""", records)
        updated_count = con.total_changes - before
        con.row_factory = sqlite3.Row
        data = con.execute("SELECT * FROM evidence WHERE day<=? ORDER BY day DESC,topic,source,url,title",
                           (today.isoformat(),)).fetchall()

    prices = defaultdict(lambda: defaultdict(list))
    news = defaultdict(list)
    for record in data:
        r = dict(record)
        topic, day = r["topic"], r["day"]
        if watch and topic not in watch:
            continue
        if r["title"]:
            news[day, topic, r["url"] if topic == "DART" else r["title"].casefold()].append(r)
        else:
            prices[topic][day].append(r)

    def stale(day):
        return (today - date.fromisoformat(day)).days > age

    def spread(items):
        values = [r["value"] for r in items]
        return (max(values) - min(values)) / min(values) * 100

    signals = []
    for topic, history in prices.items():
        day = next(iter(history))
        latest = history[day]
        signal = dict(topic=topic, day=day, evidence=latest, gap_pct=spread(latest),
                      stale=stale(day), changes_pct={}, previous=[])
        signals.append(signal)
        if spread(latest) > gap:
            signal["status"] = "conflict"
        elif stale(day):
            signal["status"] = "stale"
        elif len(history) == 1:
            signal["status"] = "baseline"
        else:
            prev_day = list(history)[1]
            previous = history[prev_day]
            signal["previous"] = previous
            if spread(previous) > gap:
                signal["status"] = "prior_conflict"
                continue
            if (date.fromisoformat(day) - date.fromisoformat(prev_day)).days > age:
                signal["status"] = "long_gap"
                continue
            changes = signal["changes_pct"]
            for source in sorted({r["source"] for r in latest}):
                a, b = ([r["value"] for r in group if r["source"] == source]
                        for group in (previous, latest))
                if len(set(a)) == len(set(b)) == 1:
                    changes[source] = (b[0] - a[0]) / a[0] * 100
            signal["status"] = ("unmatched" if not changes else
                                "move" if any(abs(v) >= move for v in changes.values()) else "quiet")
    headlines = [dict(day=d, topic=t, title=items[0]["title"],
                      sources=len({r["source"].casefold() for r in items}), evidence=items)
                 for (d, t, _), items in news.items() if not stale(d)]
    return dict(as_of=today.isoformat(), updated=updated_count,
                signals=signals, headlines=headlines)


def render(report):
    lines = ["금융 정보 브리핑 · " + report["as_of"]]
    lines.extend("수집 실패 · " + e for e in report.get("errors", []))
    for s in report["signals"]:
        change = " ".join(f"{k} {v:+.2f}%" for k, v in s["changes_pct"].items())
        comparison = (f'관측값 차이 {s["gap_pct"]:.2f}%' if len(s["evidence"]) > 1
                      else "단일 관측값")
        lines.append(f'{s["day"]} {s["topic"]} [{s["status"]}] {change} {comparison}')
        lines.extend(f'  {r["source"]} {r["value"]:.6g} {r["url"]}' for r in s["evidence"])
    for h in report["headlines"]:
        lines.append(f'{h["day"]} {h["topic"]} · {h["title"]} ({h["sources"]}개 출처)')
        lines.extend(f'  {r["source"]} {r["url"]}' for r in h["evidence"])
    if not report["signals"] and not report["headlines"]:
        lines.append("표시할 관측값이나 최근 기사가 없습니다.")
    return "\n".join(lines)
