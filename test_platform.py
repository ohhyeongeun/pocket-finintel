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
