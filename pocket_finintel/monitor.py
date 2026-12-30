"""Read-only intraday polling, separate from the daily macro score."""
import argparse
from datetime import datetime, timezone
from html import escape
import json
from math import isfinite
from pathlib import Path
import time
from urllib.request import Request, build_opener
from .sources import Direct

URL = "https://api.upbit.com/v1/ticker?markets=KRW-BTC"


def sample(previous=None, raw=None, now=None, threshold=1.0):
    if not 0 < threshold < float("inf"):
        raise ValueError("invalid threshold")
    if raw is None:
        with build_opener(Direct()).open(Request(URL), timeout=10) as r:
            raw = r.read(65536)
    point, = json.loads(raw)
    now = now or datetime.now(timezone.utc)
    ts = datetime.fromtimestamp(point["trade_timestamp"]/1000, timezone.utc)
    price = float(point["trade_price"])
    if point["market"] != "KRW-BTC" or not isfinite(price) or price <= 0:
        raise ValueError("invalid tick")
    if not -5 <= (now-ts).total_seconds() <= 120:
        raise ValueError("stale tick")
    if previous and ts < datetime.fromisoformat(previous["time"]):
        raise ValueError("out of order")
    move = ((price/previous["price"]-1)*100 if previous else None)
    return dict(time=ts.isoformat(timespec="milliseconds"), price=price, move=move,
                alert=move is not None and abs(move) >= threshold)


def publish(folder, history, interval, threshold):
    def line(p):
        if "error" in p:
            return f'<p>수집 실패 · {escape(p["error"])}</p>'
        label = "기준" if p["move"] is None else f'{p["move"]:+.3f}%'
        level = "점검" if p["alert"] else ""
        return f'<p>{escape(p["time"])}　{p["price"]:,.0f}원　{label} <b>{level}</b></p>'

    html = f"""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="{interval}">
<title>실시간 관측 기록</title><style>body{{font:16px system-ui;background:#102e40;color:#ecf6f8;
max-width:760px;margin:5vw auto;padding:20px}}p{{padding:12px;border-bottom:1px solid #365463}}
b{{color:#ffca81}}</style><h1>KRW-BTC · 장중 관측</h1>
업비트 최근 체결 · {interval}초 간격 · 직전 표본 대비 ±{threshold}% 점검<br>
마지막 기록의 시각을 확인하세요. 수집 프로세스가 종료되면 기록이 멈춥니다.
{''.join(line(p) for p in reversed(history))}</html>"""
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in (("monitor.json", json.dumps(history)), ("monitor.html", html)):
        tmp = folder/(name+".tmp")
        tmp.write_text(data, encoding="utf8")
        tmp.replace(folder/name)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--interval", type=int, default=30)
    p.add_argument("--count", type=int, default=1, help="0 = poll until stopped")
    p.add_argument("--threshold", type=float, default=1.)
    p.add_argument("--out", type=Path, default=Path("private"))
    args = p.parse_args()
    if args.count < 0 or args.interval < 5 or not 0 < args.threshold < float("inf"):
        p.error("count >= 0, interval >= 5, finite positive threshold required")
    history = []
    i = 0
    while True:
        try:
            prev = history[-1] if history and "price" in history[-1] else None
            point = sample(prev, threshold=args.threshold)
        except Exception as exc:
            point = dict(error=type(exc).__name__, time=datetime.now(timezone.utc).isoformat())
        history = history[-119:]+[point]
        print(json.dumps(point), flush=True)
        publish(args.out, history, args.interval, args.threshold)
        i += 1
        if args.count and i >= args.count:
            return 2 if any("error" in x for x in history) else 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
