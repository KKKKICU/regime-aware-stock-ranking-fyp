import unittest

import numpy as np
import pandas as pd

from lab import benchmark_eval as be
from lab import signals as sg


def _panel(n_days=320, n_stocks=6, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2018-01-01", periods=n_days)
    m = pd.Series(100 * np.cumprod(1 + rng.normal(0.0004, 0.01, n_days)), index=idx)
    mr = m.pct_change().fillna(0).to_numpy()
    cols = {}
    for j in range(n_stocks):
        r = 0.0002 * j + (0.5 + 0.2 * j) * mr + rng.normal(0, 0.01, n_days)
        cols[f"S{j}"] = 50 * np.cumprod(1 + r)
    close = pd.DataFrame(cols, index=idx)
    return be.Panel(close=close, cap=close * 1e6, dvol=close * 1e5, spx=m, members={})


class ResidualMomentum(unittest.TestCase):
    def test_no_look_ahead(self):
        p = _panel()
        i = 290
        base = sg.residual_momentum_at(p, i, list(p.close.columns))
        p.close.iloc[i + 1:] = p.close.iloc[i + 1:] * 3.0      # corrupt the future
        p.spx.iloc[i + 1:] = p.spx.iloc[i + 1:] * 0.2
        after = sg.residual_momentum_at(p, i, list(p.close.columns))
        pd.testing.assert_series_equal(base, after)

    def test_matches_manual_definition(self):
        p = _panel()
        i = 290
        got = sg.residual_momentum_at(p, i, ["S2"])["S2"]
        y = p.close["S2"].iloc[i - 252: i + 1].pct_change().iloc[1:].to_numpy()
        x = p.spx.iloc[i - 252: i + 1].pct_change().iloc[1:].to_numpy()
        b, a = np.polyfit(x, y, 1)                      # OLS over all 252 returns
        e = (y - a - b * x)[:-21]                      # skip the latest 21
        self.assertAlmostEqual(got, e.sum() / e.std(ddof=1), places=8)

    def test_pure_market_stock_scores_near_zero(self):
        p = _panel()
        p.close["B"] = 30 * (p.spx / p.spx.iloc[0]) ** 1.0      # exactly beta 1, no residual
        s = sg.residual_momentum_at(p, 300, ["B", "S0"])
        self.assertTrue(np.isnan(s["B"]) or abs(s["B"]) < 1e-6)


def _monthly_panel(seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2016-01-01", "2019-12-31")
    n = len(idx)
    m = pd.Series(100 * np.cumprod(1 + rng.normal(0.0004, 0.01, n)), index=idx)
    mr = m.pct_change().fillna(0).to_numpy()
    drift = np.where(np.arange(n) > n - 300, 0.002, 0.0)        # positive residual drift in the last ~14 months
    close = pd.DataFrame({"UP": 50 * np.cumprod(1 + mr + drift + rng.normal(0, 0.005, n)),
                          "FLAT": 50 * np.cumprod(1 + mr + rng.normal(0, 0.005, n))}, index=idx)
    return be.Panel(close=close, cap=close, dvol=close, spx=m, members={})


class ResidualMomentumV2(unittest.TestCase):
    def test_no_look_ahead(self):
        p = _monthly_panel()
        i = p.close.index.get_loc(pd.Timestamp("2019-06-28"))
        base = sg.residual_momentum_v2_at(p, i, ["UP", "FLAT"])
        p.close.iloc[i + 1:] *= 4.0
        p.spx.iloc[i + 1:] *= 0.3
        pd.testing.assert_series_equal(base, sg.residual_momentum_v2_at(p, i, ["UP", "FLAT"]))

    def test_matches_manual_definition_and_detects_drift(self):
        p = _monthly_panel()
        i = p.close.index.get_loc(pd.Timestamp("2019-11-29"))
        got = sg.residual_momentum_v2_at(p, i, ["UP", "FLAT"])
        cm = p.close.iloc[: i + 1].resample("ME").last().pct_change().iloc[-36:]
        x = p.spx.iloc[: i + 1].resample("ME").last().pct_change().iloc[-36:].to_numpy()
        y = cm["UP"].to_numpy()
        b, a = np.polyfit(x, y, 1)
        e = (y - a - b * x)[24:35]
        self.assertAlmostEqual(got["UP"], e.sum() / e.std(ddof=1), places=8)
        self.assertGreater(got["UP"], got["FLAT"])            # drifting stock ranks higher

    def test_not_last_month_reversal(self):
        """Run1's degenerate score had rank corr ~ -0.9 with last-month return; v2 must not."""
        rng = np.random.default_rng(3)
        idx = pd.bdate_range("2016-01-01", "2019-12-31")
        m = pd.Series(100 * np.cumprod(1 + rng.normal(0.0004, 0.01, len(idx))), index=idx)
        mr = m.pct_change().fillna(0).to_numpy()[:, None]
        close = pd.DataFrame(50 * np.cumprod(1 + mr + rng.normal(0, 0.01, (len(idx), 200)), axis=0),
                             index=idx, columns=[f"S{j}" for j in range(200)])
        p = be.Panel(close=close, cap=close, dvol=close, spx=m, members={})
        i = len(idx) - 1
        v2 = sg.residual_momentum_v2_at(p, i, list(close.columns))
        last = close.iloc[i] / close.loc[:"2019-11-30"].iloc[-1] - 1
        self.assertLess(abs(v2.corr(last, method="spearman")), 0.4)
        v1 = sg.residual_momentum_at(p, i, list(close.columns))
        self.assertLess(v1.corr(last, method="spearman"), -0.6)   # documents the run1 defect


class Labels(unittest.TestCase):
    def test_risk_adjusted_label_removes_market(self):
        d = pd.DataFrame({"decision": pd.Timestamp("2020-01-31"), "ret": [0.10, 0.05, 0.02],
                          "beta126": [2.0, 1.0, 0.0], "vol63": [0.02, 0.02, 0.02], "spx_ret": 0.05})
        g = sg.grade_risk_adjusted(d)
        # residuals: 0.00, 0.00, +0.02 -> the zero-beta stock ranks top despite lowest raw return
        self.assertEqual(g.iloc[2], g.max())
        self.assertLess(g.iloc[0], g.iloc[2])


class Portfolio(unittest.TestCase):
    def test_p1_buffer_weights_and_costs(self):
        decs = pd.to_datetime(["2019-01-31", "2019-02-28"])
        rows = []
        for d in decs:
            for j in range(6):
                rows.append({"decision": d, "ric": f"S{j}", "ret": 0.01 * j, "vol63": 0.01 + 0.001 * j,
                             "terminal": False})
        df = pd.DataFrame(rows)
        score = pd.Series(np.tile(np.arange(6, 0, -1), 2), index=df.index, dtype=float)
        bt = sg.backtest_p1(df, score, k=2, keep=3, cap=0.6, cost_bps=10)
        self.assertEqual(bt["holdings"].iloc[0], "S0,S1")
        w = sg.capped_inverse_vol(pd.Series({"S0": 0.01, "S1": 0.011}), cap=0.6)
        self.assertAlmostEqual(bt["gross"].iloc[0], w["S1"] * 0.01)
        self.assertAlmostEqual(bt["ret"].iloc[0], bt["gross"].iloc[0] - 1.0 * 10 / 1e4)
        self.assertLessEqual(bt["max_w"].max(), 0.6 + 1e-12)


if __name__ == "__main__":
    unittest.main()
