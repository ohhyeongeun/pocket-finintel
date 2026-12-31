import unittest
from pocket_finintel.markets import load_series


class Platform(unittest.TestCase):
    def test_reject_unknown(self):
        with self.assertRaises(ValueError):
            load_series("unknown")

    def test_filter(self):
        from pocket_finintel.markets import regime, calibrate
        p = dict(VIXCLS=10, BAA10Y=1, T10Y2Y=1, alert=True)
        self.assertFalse(regime(p)["confirmed"])
        self.assertTrue(regime(dict(p, T10Y2Y=-1))["confirmed"])
        self.assertIsNone(calibrate([], True))
        self.assertGreater(calibrate([(True, True), (False, False)], True), 0.5)

    def test_scoped(self):
        from pocket_finintel.korean import infer
        self.assertEqual(infer("A 인수", "B 인수 사실무근", ["A", "인수"]), "unknown")
        self.assertEqual(infer("A 인수", "A 인수 사실무근", ["A", "인수"]), "denied")

    def test_amount(self):
        from pocket_finintel.revisions import amount
        self.assertIsNone(amount("계약금액", "1,000 / 2,000"))
        self.assertIsNone(amount("계약금액", "1,000 천원"))
        self.assertEqual(amount("계약금액", "1,000원"), 1000)

    def test_embargo(self):
        from pocket_finintel.walk import evaluate
        from datetime import date, timedelta
        rows = [dict(day=(date(1999, 1, 1)+timedelta(days=i)).isoformat(),
                     alert=False, confirmed=False) for i in range(400)]
        fold = evaluate(rows)["folds"][0]
        self.assertEqual(fold["trained_through"], "1999-12-21")
        self.assertEqual((fold["hits"], fold["alarms"], fold["fx_only"]), (0, 0, 0))
        with self.assertRaises(ValueError):
            evaluate(rows[::-1])

    def test_tick(self):
        from pocket_finintel.monitor import sample
        from datetime import datetime, timezone
        import json
        def tick(t, price):
            return json.dumps([dict(market="KRW-BTC", trade_timestamp=t*1000, trade_price=price)])
        now = datetime.fromtimestamp(500, timezone.utc)
        a = sample(raw=tick(496, 100), now=now)
        self.assertTrue(sample(a, tick(500, 103), now)["alert"])
        with self.assertRaises(ValueError):
            sample(raw=tick(100, 100), now=now)
        with self.assertRaises(ValueError):
            sample(a, tick(495, 90), now)

    def test_lag_and_sparse_macro(self):
        from datetime import date, timedelta
        from pocket_finintel.markets import panel
        from unittest.mock import patch
        days = [(date(1995, 1, 1)+timedelta(days=i)).isoformat() for i in range(30)]
        def fixture(key, folder):
            n = 22 if key == "BAA10Y" else 30
            return {d: 100+i for i, d in enumerate(days[:n])}
        with patch("pocket_finintel.markets.load_series", side_effect=fixture):
            output = list(panel())
        self.assertEqual(output[-1]["day"], days[28])
        self.assertTrue(all(max(row["observed"].values()) < row["day"] for row in output))
        self.assertEqual(output[-1]["BAA10Y"], 121)

    def test_correction_layout(self):
        from pocket_finintel.revisions import changes
        html = """<table><tr><td>정정항목</td><td>정정 전</td><td>정정 후</td></tr>
        <tr><td>계약금액(원)</td><td>1,000</td><td>2,500</td></tr>
        <tr><td>종료일</td><td>2027-01-01</td><td>2028-01-01</td></tr></table>"""
        self.assertEqual([r["delta"] for r in changes(html.encode("cp949"))], [1500, None])

    def test_macro_delay(self):
        from pocket_finintel.platform import enrich, cards
        from pathlib import Path
        from unittest.mock import patch
        p = dict(alert=True, VIXCLS=30, BAA10Y=3, T10Y2Y=-1, day="2026-01-01", fixing=1300,
                 move_pct=4, threshold_pct=3, observed={})
        with patch("pocket_finintel.platform.panel", return_value=[p]):
            report = dict(as_of="2026-01-10", errors=[])
            enrich(report, [], Path("missing_monitor"))
            self.assertIn("시장 점검 · 지연", cards(report))

    def test_html(self):
        from pocket_finintel.platform import cards
        report = dict(revisions=[dict(receipt="1", url="https://example.org", rows=[
            dict(field="계약", before="<script>", after="B", delta=None)])])
        self.assertNotIn("<script>", cards(report))

    def test_mismatched_runs(self):
        from pocket_finintel.audit import validate_models
        from pocket_finintel.validation import metrics
        from pocket_finintel.validation import EVENTS
        from datetime import date, timedelta
        rows = [dict(source=str(date.fromisoformat(event)-timedelta(days=i)),
                     expected="NORMAL", predicted="NORMAL", agreement=True)
                for event in EVENTS.values() for i in range(10, 0, -1)]
        model = dict(checks=rows, scores=metrics([(False, False)]*40))
        validate_models({"3B": model, "7B": model})
        with self.assertRaises(ValueError):
            validate_models({"3B": model, "7B": dict(model, checks=rows[::-1])})

    def test_ledger_and_dashboard(self):
        from pocket_finintel.desk import html, build
        from datetime import date
        page = html(build([], {}, date(2026, 1, 1)))
        self.assertIn("2.0", page)
        self.assertNotIn("대사 일치", page)

    def test_partial_snapshot(self):
        from pocket_finintel.audit import aggregate
        from unittest.mock import patch
        with patch("pocket_finintel.audit.validate_models"):
            with self.assertRaisesRegex(ValueError, "incomplete"):
                aggregate(dict(errors=["FRED"]), [], {})

    def test_incorrect_model_metrics(self):
        from pocket_finintel.audit import validate_models
        from pocket_finintel.validation import EVENTS
        from datetime import date, timedelta
        rows = [dict(source=str(date.fromisoformat(event)-timedelta(days=i)),
                     expected="ALERT", predicted="NORMAL", agreement=False)
                for event in EVENTS.values() for i in range(10, 0, -1)]
        run = dict(checks=rows, scores={"accuracy": 1})
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            validate_models({"3B": run, "7B": run})
