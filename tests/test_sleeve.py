import unittest

import numpy as np
import pandas as pd

from lab import regime as rg
from lab import sleeve as sl


class Selection(unittest.TestCase):
    def test_buffer_keeps_holdings_inside_keep_rank(self):
        scores = pd.Series(np.arange(100, 0, -1), index=[f"S{i}" for i in range(100)], dtype=float)
        prev = ["S40", "S70"]  # rank 41 kept, rank 71 dropped
        names = sl.select(scores, prev, k=5, keep=50)
        self.assertIn("S40", names)
        self.assertNotIn("S70", names)
        self.assertEqual(names[1:], ["S0", "S1", "S2", "S3"])

    def test_capped_inverse_vol(self):
        vol = pd.Series([0.01] + [0.5] * 24, index=[f"S{i}" for i in range(25)])
        w = sl.capped_inverse_vol(vol, cap=0.08)
        self.assertAlmostEqual(w.sum(), 1.0)
        self.assertLessEqual(w.max(), 0.08 + 1e-9)


class Path(unittest.TestCase):
    def test_daily_path_returns_and_costs(self):
        idx = pd.bdate_range("2020-01-01", periods=6)
        close = pd.DataFrame({"A": [10, 10, 11, 12.1, 12.1, 12.1], "B": [5, 5, 5, 5, 5, 5]}, index=idx, dtype=float)
        w = {idx[0]: pd.Series({"A": 0.5, "B": 0.5})}
        r, rebal, _ = sl.daily_path(close, w, cost_bps=10)
        self.assertAlmostEqual(r.loc[idx[1]], -0.001)            # trade day: cost only
        self.assertAlmostEqual(r.loc[idx[2]], 0.5 * 0.1)         # A +10%
        self.assertAlmostEqual(r.loc[idx[3]], (0.5 * 1.21 + 0.5) / (0.5 * 1.1 + 0.5) - 1)
        self.assertAlmostEqual(rebal["turnover"].iloc[0], 1.0)


class Attribution(unittest.TestCase):
    def test_components_reconcile(self):
        rng = np.random.default_rng(0)
        idx = pd.bdate_range("2020-01-01", periods=300)
        a = pd.Series(rng.normal(0.0005, 0.015, 300), index=idx)
        b = pd.Series(rng.normal(0.0004, 0.012, 300), index=idx)
        rf = pd.Series(0.0001, index=idx)
        expo = pd.Series(np.clip(rng.normal(1.0, 0.4, 300), 0, 1.5), index=idx)
        sim = rg.simulate(expo, a, rf, cost_bps=10)
        att = sl.attribution(sim, a, b, rf, cost_bps=10)
        self.assertLess(att["residual"].abs().max(), 1e-12)


if __name__ == "__main__":
    unittest.main()
