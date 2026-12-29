import unittest
from pocket_finintel import brief
from pocket_finintel.dart import filings
from pocket_finintel.validation import metrics, opposed


class Validation(unittest.TestCase):
    def test_no_positives(self):
        r = metrics([(0, 0)]*2)
        self.assertIsNone(r["recall"])
        self.assertIsNone(r["precision"])

    def test_metrics(self):
        r = metrics([(1, 1), (1, 0), (0, 1), (0, 0)])
        self.assertEqual(r["f1"], 0.5)

    def test_direction(self):
        self.assertTrue(opposed("한국 금리 인상", "한국 금리 인하"))
        self.assertFalse(opposed("한국 금리 인상", "미국 금리 인하"))

    def test_receipts(self):
        tr = """<tr><td><a title="가상 기업개황 새창">가상</a></td>
        <td><a href="/dsaf001/main.do?rcpNo=2025122912345{}"><span class="txtCB">[기재정정]</span>계약</a></td>
        <td>2025.12.29</td></tr>"""
        data = (tr.format(1)+tr.format(2)).encode()
        r = filings("2025-12-29", data)
        self.assertTrue(r[0]["correction_marker"])
        from datetime import date
        self.assertEqual(len(brief(r, as_of=date(2025, 12, 29))["headlines"]), 2)
        with self.assertRaises(ValueError):
            filings("2025-12-28", data)

    def test_historical_windows_exclude_event(self):
        from pocket_finintel.validation import EVENTS, model_history
        from datetime import date, timedelta
        from unittest.mock import patch
        lines = ["observation_date,DEXKOUS"]
        for event in EVENTS.values():
            d = date.fromisoformat(event)
            lines.extend(f"{d-timedelta(days=i)},100" for i in range(35, 0, -1))
            lines.append(f"{event},300")
        with patch("pocket_finintel.analyst.local_gguf", return_value={"checks": []}) as model:
            model_history("\n".join(lines).encode(), "unused")
            rows = model.call_args.args[0]["warnings"]
            self.assertEqual(len(rows), 40)
            self.assertFalse(any(w["alert"] for w in rows))
            self.assertFalse(model.call_args.kwargs["draft"])

    def test_llm_isolation(self):
        from pocket_finintel.desk import build, html
        from datetime import date
        from unittest.mock import patch
        with patch("pocket_finintel.desk.local_gguf", return_value=dict(checks=[], draft="PRIVATE")):
            result = build([], {}, date(2026, 1, 1), gguf="mock")
            self.assertNotIn("PRIVATE", html(result))
            self.assertIn("gguf", result)
