"""Verify the date and receipt IDs on DART's first daily results page."""
from datetime import date
import re
from html import unescape
from urllib.request import Request, build_opener
from .sources import Direct

BASE = "https://dart.fss.or.kr"


def filings(day, raw=None):
    stamp = date.fromisoformat(day).strftime("%Y.%m.%d")
    if raw is None:
        req = Request(BASE+"/dsac001/mainAll.do?selectDate="+stamp,
                      headers={"User-Agent": "Pocket-FinIntel/1.1"})
        with build_opener(Direct()).open(req, timeout=30) as r:
            raw = r.read(4000000)
    result = {}
    for tr in re.findall(r"<tr\b[^>]*>(.*?)</tr>", raw.decode(), re.S | re.I):
        item = re.search(r'href="/dsaf001/main.do\?rcpNo=(\d{14})"[^>]*>(.*?)</a>', tr, re.S)
        if not item:
            continue
        company = re.search(r'title="([^"]+) 기업개황 새창"', tr)
        if not company or not re.search(r"<td>\s*"+re.escape(stamp)+r"\s*</td>", tr):
            raise ValueError("DART date or company mismatch")
        receipt, title = item.groups()
        if receipt in result:
            raise ValueError("duplicate receipt")
        text = " ".join(unescape(re.sub("<[^>]*>", "", title)).split())
        result[receipt] = dict(day=day, topic="DART", source="DART",
                               title=unescape(company[1])+" · "+text,
                               url=BASE+"/dsaf001/main.do?rcpNo="+receipt,
                               correction_marker='class="txtCB"' in title and "정정" in title)
    if not result:
        raise ValueError("empty DART page or markup changed")
    return list(result.values())
