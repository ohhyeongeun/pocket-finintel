"""Opt-in public sources. Keep each fixing in its own series."""
import csv
import json
from datetime import date, timedelta, datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET
from urllib.request import Request, build_opener
from .sources import Direct, fed, ecb, FED, ECB
from . import normalize

URLS = {"ECB": ECB, "Fed": FED,
        "연합뉴스": "https://www.yna.co.kr/rss/economy.xml",
        "BBC": "https://feeds.bbci.co.uk/news/business/rss.xml",
        "DART": "https://dart.fss.or.kr/api/todayRSS.xml",
        "FRED": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXKOUS",
        "ECOS": "https://ecos.bok.or.kr/api/StatisticSearch/sample/json/kr/1/10/731Y001/D/{start}/{end}/0000001"}


def parse(name, data, url):
    if name == "ECOS":
        for item in json.loads(data)["StatisticSearch"]["row"]:
            yield dict(day=datetime.strptime(item["TIME"], "%Y%m%d").date().isoformat(),
                       value=item["DATA_VALUE"], topic="USD/KRW.ECOS", source=name, url=url)
    elif name == "FRED":
        for day, value in list(csv.reader(data.decode("utf-8-sig").splitlines()))[1:]:
            if value not in ("", "."):
                yield dict(day=day, value=value, topic="USD/KRW.FRED", source=name, url=url)
    else:
        if b"<!DOCTYPE" in data.upper() or b"\0" in data:
            raise ValueError("unsupported XML")
        root = ET.fromstring(data)
        if name == "ECB":
            yield from ecb(root)
        else:
            if root.find(".//{*}channel") is None:
                raise ValueError("missing channel")
            for row in fed(root):
                if name != "Fed":
                    row.update(source=name, topic=name)
                row["title"] = " ".join(row["title"].split())
                yield row


def collect(today=None, names=None):
    today = today or datetime.now(timezone.utc).date()

    def one(name):
        url = URLS[name].format(start=(today-timedelta(days=9)).strftime("%Y%m%d"),
                                end=today.strftime("%Y%m%d"))
        try:
            req = Request(url, headers={"User-Agent": "Pocket-FinIntel/1.0 (+https://github.com/ohhyeongeun/pocket-finintel)"})
            with build_opener(Direct()).open(req, timeout=18) as response:
                raw = response.read(4000001)
            if len(raw) > 4000000:
                raise ValueError("large feed")
            rows = [r for r in parse(name, raw, url)
                    if today.isoformat() >= normalize(r)[0] >= (today-timedelta(days=100)).isoformat()]
            return rows, len(rows)
        except Exception as exc:
            return [], f"{type(exc).__name__} {getattr(exc, 'code', '')}".strip()

    keys = list(URLS if names is None else names)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(one, keys))
    return [r for batch, _ in results for r in batch], dict(zip(keys, [n for _, n in results]))
