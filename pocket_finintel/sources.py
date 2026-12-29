"""Fixed public endpoints. No credentials, custom URLs or redirects."""
from urllib.request import Request, build_opener, HTTPRedirectHandler
from xml.etree import ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import timezone

FED = "https://www.federalreserve.gov/feeds/press_monetary.xml"
ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"


class Direct(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read_xml(url):
    if url not in (FED, ECB):
        raise ValueError("unknown feed")
    req = Request(url, headers={"User-Agent": "Pocket-FinIntel/0.1 (+https://github.com/ohhyeongeun/pocket-finintel)"})
    with build_opener(Direct()).open(req, timeout=12) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000 or b"<!DOCTYPE" in raw.upper() or b"\0" in raw:
        raise ValueError("unsupported XML")
    return ET.fromstring(raw)


def fed(root):
    for item in root.findall(".//{*}item"):
        dt = parsedate_to_datetime(item.findtext("{*}pubDate", ""))
        if dt.tzinfo is None:
            raise ValueError("missing timezone")
        yield dict(day=dt.astimezone(timezone.utc).date().isoformat(),
                   topic="FED", source="Federal Reserve",
                   title=item.findtext("{*}title"), url=item.findtext("{*}link"))


def ecb(root):
    for cube in root.findall(".//{*}Cube[@time]"):
        rates = {c.get("currency"): float(c.attrib["rate"]) for c in cube}
        yield dict(day=cube.attrib["time"], topic="USD/KRW", source="ECB",
                   value=rates["KRW"] / rates["USD"], url=ECB)


def live(fetch=read_xml):
    rows, errors = [], []
    for url, parse in [(FED, fed), (ECB, ecb)]:
        try:
            batch = list(parse(fetch(url)))
            if not batch:
                raise ValueError("empty feed")
            rows.extend(batch)
        except (OSError, ValueError, TypeError, KeyError, ArithmeticError, ET.ParseError) as exc:
            errors.append(f"{url} · {type(exc).__name__} {getattr(exc, 'code', '')}")
    return rows, errors
