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
        self.assertEqual(evaluate(rows)["folds"][0]["trained_through"], "1999-12-21")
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
