import csv
import tempfile
import unittest
from datetime import date
from xml.etree.ElementTree import fromstring
from pocket_finintel import brief, render
from pocket_finintel.sources import live, FED, read_xml

DAY = date(2026, 1, 2)
with open("examples/demo.csv", encoding="utf8") as f:
    rows = list(csv.DictReader(f))


def status(data, **kw):
    return brief(data, as_of=DAY, **kw)["signals"][0]["status"]


class Checks(unittest.TestCase):
    def test_move(self):
        s = brief(rows, as_of=DAY)["signals"][0]
        self.assertEqual(s["changes_pct"], {"A": 5})
        self.assertEqual(s["status"], "move")
        self.assertEqual(status(rows, move=6), "quiet")

    def test_conflict(self):
        self.assertEqual(status(rows[-2:]), "conflict")
        self.assertEqual(status(rows[:2]+[dict(rows[0], source="B", value=120)]), "prior_conflict")

    def test_sources(self):
        self.assertEqual(status([rows[0], rows[2]]), "unmatched")
        self.assertEqual(status(rows[:1]), "baseline")
        self.assertIn("단일 관측값", render(brief(rows[:1], as_of=DAY)))

    def test_stale(self):
        self.assertEqual(status(rows[:1], age=0), "stale")
        self.assertEqual(status(rows[:2], age=0), "long_gap")

    def test_news(self):
        report = brief(rows*2, as_of=DAY, watch=["DEMO"])
        self.assertEqual(len(report["signals"]), 1)
        self.assertEqual(len(report["headlines"]), 1)
        self.assertEqual(report["headlines"][0]["sources"], 2)
        self.assertEqual(report["updated"], 7)

    def test_invalid(self):
        for v in (0, -1, "nan", "inf", "abc"):
            with self.assertRaises(ValueError):
                brief([dict(rows[0], value=v)], as_of=DAY)
        with self.assertRaises(ValueError):
            brief(rows, as_of=date(2026, 1, 1))
        with self.assertRaises(ValueError):
            read_xml("https://example.org/")

    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            db = d + "/test.sqlite"
            brief(rows, db=db, as_of=DAY)
            self.assertEqual(brief(rows, db=db, as_of=DAY)["updated"], 0)
            past = brief(db=db, as_of=date(2026, 1, 1))
            self.assertEqual(past["signals"][0]["status"], "baseline")
            self.assertFalse(past["headlines"])

    def test_feeds(self):
        def fetch(url):
            if url == FED:
                return fromstring("""<rss><channel><item><title>Policy</title>
                <pubDate>Fri, 02 Jan 2026 10:00:00 GMT</pubDate>
                <link>https://example.org/</link></item></channel></rss>""")
            return fromstring("""<e xmlns="urn:fx"><Cube time="2026-01-02">
            <Cube currency="KRW" rate="1500"/><Cube currency="USD" rate="1.2"/></Cube></e>""")
        data, errors = live(fetch)
        self.assertFalse(errors)
        self.assertEqual(data[1]["value"], 1250)
        self.assertEqual(brief(data, as_of=DAY)["headlines"][0]["title"], "Policy")
        data, errors = live(lambda url: fromstring("<empty/>") if url == FED else fetch(url))
        self.assertEqual((len(data), len(errors)), (1, 1))
