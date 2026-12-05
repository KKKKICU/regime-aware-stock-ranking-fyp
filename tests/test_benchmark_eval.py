import unittest

import numpy as np
import pandas as pd

from lab import benchmark_eval as be


def synthetic_panel(n_days=400, n_stocks=30, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2017-01-02", periods=n_days)
    rics = [f"S{i}" for i in range(n_stocks)]
    rets = rng.normal(0.0005, 0.02, (n_days, n_stocks))
    close = pd.DataFrame(100 * np.cumprod(1 + rets, axis=0), index=idx, columns=rics)
    spx = pd.Series(1000 * np.cumprod(1 + rets.mean(axis=1)), index=idx)
    cap = close * 1e6
    ends = pd.Series(idx, index=idx).groupby(idx.to_period("M")).last()
    members = {pd.Timestamp(d): set(rics) for d in ends}
    return be.Panel(close, cap, close * 1e5, spx, members)


class FeatureTiming(unittest.TestCase):
    def test_features_ignore_future_prices(self):
        p = synthetic_panel()
        i = 300
        rics = list(p.close.columns)
        a = be.features_at(p, i, rics)
        p.close.iloc[i + 1:] *= 3.0  # corrupt the future
        p.spx.iloc[i + 1:] *= 0.1
        b = be.features_at(p, i, rics)
        pd.testing.assert_frame_equal(a, b)

    def test_momentum_definition(self):
        p = synthetic_panel()
        i = 300
        f = be.features_at(p, i, ["S0"])
        c = p.close["S0"]
        self.assertAlmostEqual(f.loc["S0", "mom12_1"], c.iloc[i - 21] / c.iloc[i - 252] - 1)
        self.assertAlmostEqual(f.loc["S0", "mom1"], c.iloc[i] / c.iloc[i - 21] - 1)


class ForwardReturns(unittest.TestCase):
    def test_terminal_exit_uses_last_close(self):
        p = synthetic_panel()
        p.close.iloc[310:, 0] = np.nan  # S0 stops trading mid-window
        fr = be.forward_returns(p, 301, 321, ["S0", "S1"])
        self.assertTrue(fr.loc["S0", "terminal"])
        self.assertFalse(fr.loc["S1", "terminal"])
        self.assertAlmostEqual(fr.loc["S0", "ret"], p.close.iloc[309, 0] / p.close.iloc[301, 0] - 1)
        self.assertAlmostEqual(fr.loc["S1", "ret"], p.close.iloc[321, 1] / p.close.iloc[301, 1] - 1)

    def test_dataset_label_starts_after_decision(self):
        p = synthetic_panel()
        df = be.build_dataset(p)
        self.assertTrue((df["entry_date"] > df["decision"]).all())
        self.assertTrue((df["exit_date"] > df["entry_date"]).all())


class Backtest(unittest.TestCase):
    def test_costs_and_equal_weight(self):
        dec = pd.Timestamp("2019-01-31")
        dec2 = pd.Timestamp("2019-02-28")
        df = pd.DataFrame({
            "decision": [dec] * 3 + [dec2] * 3, "ric": ["A", "B", "C"] * 2,
            "ret": [0.10, 0.0, -0.5, 0.0, 0.0, 0.0], "terminal": [False] * 6,
            "spx_ret": [0.01] * 6})
        score = pd.Series([3, 2, 1, 1, 2, 3], dtype=float)
        bt = be.backtest(df, score, k=2, cost_bps=10)
        self.assertAlmostEqual(bt.loc[dec, "gross"], 0.05)
        self.assertAlmostEqual(bt.loc[dec, "turnover"], 1.0)
        self.assertAlmostEqual(bt.loc[dec, "ret"], 0.05 - 0.001)
        # month 2 holds C,B; drifted old weights A=0.55/1.05, B=0.5/1.05
        exp_turn = abs(0.5 - 0.5 / 1.05) + 0.55 / 1.05 + 0.5
        self.assertAlmostEqual(bt.loc[dec2, "turnover"], exp_turn)

    def test_newey_west_matches_simple_t_without_autocorr(self):
        x = np.random.default_rng(1).normal(0.01, 0.05, 5000)
        t_simple = x.mean() / (x.std() / np.sqrt(len(x)))
        self.assertAlmostEqual(be.nw_t(x, lags=0), t_simple, delta=0.01 * abs(t_simple))


if __name__ == "__main__":
    unittest.main()
