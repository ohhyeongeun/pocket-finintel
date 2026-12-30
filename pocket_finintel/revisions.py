"""Read KR XForms correction tables. Keep unlike units and dates separate."""
from html import unescape
import re
from urllib.request import Request, build_opener
from .sources import Direct
from .dart import BASE


def read(path):
    request = Request(BASE+path, headers={"User-Agent": "Pocket-FinIntel/1.1"})
    with build_opener(Direct()).open(request, timeout=30) as response:
        raw = response.read(4000001)
    if len(raw) > 4000000:
        raise ValueError("oversized DART file")
    return raw


def amendment(receipt):
    if not re.fullmatch(r"[0-9]{14}", receipt):
        raise ValueError("invalid receipt")
    main = "/dsaf001/main.do?rcpNo="+receipt
    doc = re.search(r'viewDoc\("'+receipt+r'",\s*"(\d+)",\s*"0",\s*"0",\s*"0",\s*"HTML"',
                    read(main).decode())
    if not doc:
        raise ValueError("unsupported filing format")
    path = f"/report/viewer.do?rcpNo={receipt}&dcmNo={doc[1]}&eleId=0&offset=0&length=0&dtd=HTML"
    return dict(receipt=receipt, url=BASE+main, viewer=BASE+path, rows=changes(read(path)))


def amount(field, cell):
    if not re.search("계약금액|계약내역|보증잔액", field):
        return None
    values = re.findall(r"(?<![\d,.-])\d{1,3}(?:,\d{3})+(?![\d,])", cell)
    if len(values) != 1 or any(u in cell+field for u in ("천원", "백만원", "USD", "달러", "억원")):
        return None
    return int(values[0].replace(",", ""))


def changes(raw):
    try:
        text = raw.decode()
    except UnicodeDecodeError:
        text = raw.decode("cp949")
    active = False
    rows = []
    for tr in re.findall(r"<tr\b[^>]*>(.*?)</tr>", text, re.S | re.I):
        cells = [" ".join(unescape(re.sub("<[^>]*>", " ", c)).split()) for c in
                 re.findall(r"<td\b[^>]*>(.*?)</td>", tr, re.I | re.S)]
        if not active:
            active = [c.replace(" ", "") for c in cells] == ["정정항목", "정정전", "정정후"]
            continue
        if len(cells) != 3:
            break
        field, old, new = cells
        if old == new:
            continue
        a, b = amount(field, old), amount(field, new)
        rows.append(dict(field=field, before=old, after=new,
                         delta=b-a if a is not None and b is not None else None))
    if not rows:
        raise ValueError("no comparable correction rows")
    return rows
