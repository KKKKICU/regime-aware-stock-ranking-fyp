import unittest

import numpy as np
import pandas as pd

from lab import regime as rg


def synthetic(n=3400, seed=0):
    rng = np.random.default_rng(seed)
    state = np.zeros(n, dtype=int)
    for a, b in [(500, 700), (1500, 1650), (2600, 2800), (3200, 3300)]:
        state[a:b] = 1
    r = np.where(state == 1, rng.normal(-0.002, 0.025, n), rng.normal(0.0006, 0.008, n))
    idx = pd.bdate_range("2000-01-03", periods=n)
    return pd.Series(r, index=idx), pd.Series(state, index=idx)


class JumpModel(unittest.TestCase):
    def test_recovers_regimes_and_penalty_reduces_switches(self):
        r, state = synthetic()
        X = rg.jm_features(r).to_numpy()[60:]
        X = (X - X.mean(0)) / X.std(0)
        _, s_low = rg.fit_jump_model(X, lam=0.0, n_init=3)
        _, s_high = rg.fit_jump_model(X, lam=50.0, n_init=3)
        self.assertLess(np.count_nonzero(np.diff(s_high)), np.count_nonzero(np.diff(s_low)))
        truth = state.to_numpy()[60:]
        acc = max((s_high == truth).mean(), (s_high != truth).mean())
        self.assertGreater(acc, 0.85)

    def test_online_regime_ignores_future(self):
        r, _ = synthetic()
        f = rg.jm_features(r)
        start, cut = r.index[3050], r.index[3250]
        a = rg.online_regime(f, r, 15.0, start)
        f2, r2 = f.copy(), r.copy()
        f2.loc[f2.index > cut] *= -5.0
        r2.loc[r2.index > cut] *= -5.0
        b = rg.online_regime(f2, r2, 15.0, start)
        pd.testing.assert_series_equal(a.loc[:cut], b.loc[:cut])

    def test_features_are_causal(self):
        r, _ = synthetic()
        a = rg.jm_features(r).iloc[:2000]
        r2 = r.copy()
        r2.iloc[2000:] = 0.5
        pd.testing.assert_frame_equal(a, rg.jm_features(r2).iloc[:2000])


class Execution(unittest.TestCase):
    def test_one_day_delay_and_cost_timing(self):
        idx = pd.bdate_range("2020-01-01", periods=6)
        expo = pd.Series([0, 0, 1, 1, 1, 1], index=idx, dtype=float)
        ret = pd.Series([0.0, 0.0, 0.05, 0.07, 0.11, 0.0], index=idx)
        rf = pd.Series(0.0, index=idx)
        sim = rg.simulate(expo, ret, rf, cost_bps=10)
        # decided at idx[2], traded at close idx[3] (cost), first earns idx[4]
        self.assertAlmostEqual(sim.loc[idx[3], "ret"], -0.001)
        self.assertAlmostEqual(sim.loc[idx[4], "ret"], 0.11)

    def test_leverage_pays_borrow_spread(self):
        idx = pd.bdate_range("2020-01-01", periods=4)
        sim = rg.simulate(pd.Series(1.5, index=idx), pd.Series(0.0, index=idx),
                          pd.Series(0.0001, index=idx), cost_bps=0)
        self.assertAlmostEqual(sim["ret"].iloc[-1], -0.5 * (0.0001 + 0.01 / 252))

    def test_band(self):
        t = pd.Series([1.0, 0.95, 0.85, 0.0, 0.5, 0.55])
        self.assertEqual(rg.apply_band(t).tolist(), [1.0, 1.0, 0.85, 0.0, 0.5, 0.5])


if __name__ == "__main__":
    unittest.main()
