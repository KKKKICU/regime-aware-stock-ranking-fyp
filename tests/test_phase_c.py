"""Tests for the Phase C (2006-2015) confirmation build (synthetic data; no vendor files needed)."""
import unittest

import numpy as np
import pandas as pd

from lab import fyp_features as ff
from lab import phase_c as pc


class FeatureSet(unittest.TestCase):
    def test_f_c_is_f2_minus_the_five_unextracted(self):
        self.assertEqual(len(pc.F_C), 33)
        for f in ["fy2_g", "rec_mean", "rec_chg3", "tp_up", "ltg"]:
            self.assertNotIn("r_" + f, pc.F_C)
        self.assertIn("r_rev3_eps", pc.F_C)


class Combine(unittest.TestCase):
    def test_development_rows_win_on_overlap_and_unextracted_tables_come_from_development(self):
        d = {k: pd.DataFrame({"ric": ["A"], "month": [pd.Timestamp("2014-01-31")], "v": [1.0]})
             for k in ["cons_fy1", "tr_monthly"]}
        d.update({k: pd.DataFrame({"ric": ["A"]}) for k in ["cons_fy2", "analyst", "short_interest", "fund_a"]})
        c = {"cons_fy1": pd.DataFrame({"ric": ["A", "A"], "month": pd.to_datetime(["2013-12-31", "2014-01-31"]),
                                       "v": [5.0, 9.0]}),
             "tr_monthly": pd.DataFrame({"ric": ["B"], "month": [pd.Timestamp("2010-01-31")], "v": [2.0]})}
        for k in ["index_tr", "identity", "dividends", "earnings_q", "fund_q"]:
            cols = {"index_tr": ["ric", "date"], "identity": ["ric"], "dividends": ["ric", "ex_date", "div_adj"],
                    "earnings_q": ["ric", "report_date"], "fund_q": ["ric", "period_end", "ann"]}[k]
            c[k] = pd.DataFrame({col: [] for col in cols})
            d[k] = pd.DataFrame({col: [] for col in cols})
        t = pc.combine(c, d)
        cf = t["cons_fy1"].set_index("month")["v"]
        self.assertEqual(cf[pd.Timestamp("2014-01-31")], 1.0)          # development value kept
        self.assertEqual(cf[pd.Timestamp("2013-12-31")], 5.0)          # Phase C fills the earlier month
        self.assertEqual(len(t["tr_monthly"]), 2)
        self.assertIs(t["analyst"], d["analyst"])


class Usability(unittest.TestCase):
    def test_bar_passes_on_clean_data_and_fails_without_labels(self):
        rng = np.random.default_rng(0)
        rows = []
        for d in pd.date_range("2007-01-31", periods=24, freq="ME"):
            m = rng.normal(0.01, 0.04)
            n = 50
            df = pd.DataFrame({"decision": d, "ric": [f"S{i}" for i in range(n)], "cap": rng.uniform(1, 10, n),
                               "ret": m + rng.normal(0, 0.002, n), "mkt_ret": m,
                               "label_source": "daily_tri", "cap_source": "lseg"})
            for c in ff.PRICE_FEATURES:
                df[c] = rng.normal(size=n)
            rows.append(df)
        p = pd.concat(rows, ignore_index=True)
        q = pc.usability(p, None)
        self.assertTrue(q["passes"])
        self.assertGreater(q["cap_weighted_corr_with_spxtr"], 0.99)
        p.loc[p.index[: len(p) // 10], "ret"] = np.nan              # 10% unlabelled -> below the 95% bar
        self.assertFalse(pc.usability(p, None)["passes"])


if __name__ == "__main__":
    unittest.main()
