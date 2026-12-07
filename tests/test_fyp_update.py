"""Monthly-update engine (lab/fyp_update.py): which months are due, the freshness checks, and the workbook's month list.

These run without the licensed data. The end-to-end check (a fake three-month workbook scored by run_update reproduces
the backtest's top 10 for Jul, Aug and Sep 2026) needs the local LSEG panel and is in tools/paper_trade.py roundtrip.
"""
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from openpyxl import Workbook

from lab import fyp_update as fu

T = pd.Timestamp


class MonthsDue(unittest.TestCase):
    def test_two_months_behind(self):
        r = fu.months_due(today=T("2026-12-07"), live_data=Path("/nonexistent"), last=T("2026-09-30"))
        self.assertEqual(r["ready"], [T("2026-10-31"), T("2026-11-30")])
        self.assertEqual(r["blocked"], [])
        self.assertEqual(r["next_final"], T("2027-01-04"))   # 1 Jan is a holiday: first working day after 31 Dec

    def test_month_not_final_until_next_working_day(self):
        # 30 Nov 2026 is a Monday: its data are final from Tuesday 1 Dec
        self.assertEqual(fu.months_due(today=T("2026-11-30"), last=T("2026-10-31"))["ready"], [])
        self.assertEqual(fu.months_due(today=T("2026-12-01"), last=T("2026-10-31"))["ready"], [T("2026-11-30")])

    def test_weekend_month_end(self):
        # 31 Jan 2026 is a Saturday: final from Monday 2 Feb
        self.assertEqual(fu.months_due(today=T("2026-02-01"), last=T("2025-12-31"))["ready"], [])
        self.assertEqual(fu.months_due(today=T("2026-02-02"), last=T("2025-12-31"))["ready"], [T("2026-01-31")])

    def test_months_without_a_fit_are_blocked_in_order(self):
        r = fu.months_due(today=T("2027-03-03"), last=T("2026-11-30"))
        self.assertEqual(r["ready"], [T("2026-12-31")])
        self.assertEqual(r["blocked"], [T("2027-01-31"), T("2027-02-28")])

    def test_up_to_date(self):
        r = fu.months_due(today=T("2026-12-15"), last=T("2026-11-30"))
        self.assertEqual((r["ready"], r["blocked"]), ([], []))


class Freshness(unittest.TestCase):
    d = T("2026-11-30")
    members = [f"S{i}" for i in range(100)]

    def prices(self, last_day, n=100):
        days = pd.bdate_range("2026-11-02", last_day)
        return pd.DataFrame([(f"S{i}", x, 10.0) for i in range(n) for x in days], columns=["ric", "date", "close"])

    def index(self, last_day):
        return pd.DataFrame({"ric": ".SPXTR", "date": pd.bdate_range("2026-10-01", last_day), "close": 1.0})

    def test_complete_month_passes(self):
        e, w = fu.check_month(self.d, self.members, self.prices("2026-11-30"), self.index("2026-11-30"))
        self.assertEqual((e, w), ([], []))

    def test_workbook_run_before_month_end_is_refused(self):
        e, _ = fu.check_month(self.d, self.members, self.prices("2026-11-20"), self.index("2026-11-20"))
        self.assertEqual(len(e), 2)
        self.assertIn("index data stop on 2026-11-20", e[0])

    def test_unfinished_price_sheets_are_refused(self):
        e, _ = fu.check_month(self.d, self.members, self.prices("2026-11-30", n=80), self.index("2026-11-30"))
        self.assertTrue(any("80%" in x for x in e))

    def test_few_missing_prices_only_warn(self):
        e, w = fu.check_month(self.d, self.members, self.prices("2026-11-30", n=95), self.index("2026-11-30"))
        self.assertEqual(e, [])
        self.assertEqual(len(w), 1)

    def test_missing_index_is_refused(self):
        e, _ = fu.check_month(self.d, self.members, self.prices("2026-11-30"), self.index("2026-11-30").iloc[0:0])
        self.assertTrue(any("L2IDX" in x for x in e))


class WorkbookMonths(unittest.TestCase):
    def save(self, wb):
        f = Path(tempfile.mkdtemp()) / "w.xlsx"
        wb.save(f)
        return f

    def test_meta_sheet(self):
        wb = Workbook()
        wb.active.title = "README"
        m = wb.create_sheet("META")
        for v in ["decision", "2026-10-31", "2026-11-30"]:
            m.append([v])
        m.sheet_state = "hidden"
        self.assertEqual(fu.workbook_months(self.save(wb)), [T("2026-10-31"), T("2026-11-30")])

    def test_old_single_month_workbook_title(self):
        wb = Workbook()
        wb.active.title = "README"
        wb.active["A1"] = "LSEG extraction workbook: live paper-trading decision 2026-11-30"
        self.assertEqual(fu.workbook_months(self.save(wb)), [T("2026-11-30")])

    def test_foreign_file_is_rejected(self):
        wb = Workbook()
        wb.active["A1"] = "my budget"
        with self.assertRaises(ValueError):
            fu.workbook_months(self.save(wb))


if __name__ == "__main__":
    unittest.main()
