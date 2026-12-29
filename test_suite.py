import unittest
from pocket_finintel.feeds import parse


class Suite(unittest.TestCase):
    def test_macro(self):
        self.assertEqual(len(list(parse("FRED", b"date,v\n2025-01-01,.\n2025-01-02,1350", ""))), 1)
        self.assertEqual(list(parse("DART", b"<rss><channel/></rss>", "")), [])

    def test_graph(self):
        from pocket_finintel.analysis import graph
        h = dict(title="삼성전자 반도체", evidence=[dict(url="a")])
        self.assertEqual(graph([h, h])[0]["urls"], ["a"])

    def test_shock(self):
        from pocket_finintel.analysis import early_warning
        rows = [dict(day=f"2025-01-{i:02}", topic="FX", source="A",
                     value=105 if i == 22 else 100) for i in range(1, 23)]
        self.assertTrue(early_warning(rows, "2025-01-22")[0]["alert"])
        self.assertFalse(early_warning(rows, "2025-02-10"))

    def test_claims(self):
        from pocket_finintel.analysis import classify, graph, review, exposures
        h = [dict(day="2026-01-01", title=t, sources=1, evidence=[]) for t in
             ("한국 금리 인상 관세", "한국 금리 인하")]
        classify(h)
        exposures(h, graph(h))
        review(h)
        self.assertTrue(h[0]["risks"] and all(x["flags"] for x in h))

    def test_local_only(self):
        from pocket_finintel.analyst import summarize
        from unittest.mock import Mock
        from io import BytesIO
        client = Mock()
        client.open.return_value = BytesIO(b'{"response":"ok"}')
        h = dict(risks=[], flags=[], events={}, title="SECRET")
        self.assertEqual(summarize(dict(warnings=[], headlines=[h]), "test", client), "ok")
        self.assertNotIn(b"SECRET", client.open.call_args.args[0].data)

    def test_replay(self):
        from pocket_finintel.bridge import replay
        try:
            import quant_portfolio_audit, ledger_bridge
        except ImportError:
            self.skipTest("optional sibling repositories")
        rows = [dict(day=f"2025-01-{i:02}", topic="USD/KRW", source="ECB",
                     value=100+i*i/100) for i in range(1, 23)]
        self.assertTrue(replay(rows, "2025-01-22")["sandbox"]["reconciled"])
        with self.assertRaises(ValueError):
            replay(rows + [dict(rows[-1], value=200)], "2025-01-22")

    def test_dashboard(self):
        from pocket_finintel.desk import build, html
        from datetime import date
        row = dict(day="2026-01-01", title="<script>alert(1)</script>", source="A",
                   url="https://example.org/", topic="A")
        report = build([row], {"A": 1, "B": 0, "C": "HTTPError"}, date(2026, 1, 1))
        self.assertEqual(report["errors"], ["C"])
        page = html(report)
        self.assertNotIn("<script>", page)
        self.assertIn("자료 없음", page)

    def test_dart_item(self):
        xml = b"""<rss><channel><item><title>Example</title>
        <link>https://dart.fss.or.kr/</link><pubDate>Tue, 29 Dec 2026 15:39:22 GMT</pubDate>
        </item></channel></rss>"""
        self.assertEqual(list(parse("DART", xml, ""))[0]["source"], "DART")
