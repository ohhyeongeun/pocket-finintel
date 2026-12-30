import unittest
from pocket_finintel.markets import load_series


class Platform(unittest.TestCase):
    def test_reject_unknown(self):
        with self.assertRaises(ValueError):
            load_series("unknown")
