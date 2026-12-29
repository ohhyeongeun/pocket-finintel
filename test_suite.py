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
