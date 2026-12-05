"""Tests for the SHAP explanations (lab/fyp_shap.py): synthetic panels, plus checks of the exported files."""
import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from lab import fyp_models as fm
from lab import fyp_shap as fs

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "reports/fyp_final/dashboard"
COLS = [f"r_f{i}" for i in range(6)]


def panel(months: int = 8, n: int = 120, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for k, dec in enumerate(pd.date_range("2020-01-31", periods=months, freq="ME")):
        x = rng.uniform(size=(n, len(COLS)))
        d = pd.DataFrame(x, columns=COLS)
        d["decision"] = dec
        d["exit_date"] = dec + pd.offsets.MonthEnd(1)
        d["ret"] = 0.02 * x[:, 0] - 0.01 * x[:, 1] + rng.normal(0, 0.02, n)
        d["target_rank"] = d["ret"].rank(pct=True)
        rows.append(d)
    return pd.concat(rows, ignore_index=True)


class Shap(unittest.TestCase):
    def setUp(self):
        self.df = panel()
        self.tr = self.df[self.df["decision"] < self.df["decision"].max()]
        self.te = self.df[self.df["decision"] == self.df["decision"].max()]
        self.mean = self.tr[COLS].to_numpy(np.float32).mean(axis=0)

    def test_values_add_up_to_each_models_output(self):
        for m in fs.SHAP_MODELS:
            est = fs.fit(m, fm.DEFAULTS[m], self.tr, COLS)
            X = self.te[COLS].to_numpy()
            c, base = fs.shap_values(m, est, X, self.mean)
            np.testing.assert_allclose(c.sum(axis=1) + base, fs.raw_output(m, est, X), atol=1e-4, err_msg=m)

    def test_fit_matches_the_walk_forward_model(self):
        for m in fs.SHAP_MODELS:
            ref, _ = fm._fit_predict(m, fm.DEFAULTS[m], self.tr, self.te, COLS)
            est = fs.fit(m, fm.DEFAULTS[m], self.tr, COLS)
            self.assertLess(np.abs(est.predict(self.te[COLS].to_numpy(np.float32)) - ref).max(), 1e-9, m)

    def test_explanations_cannot_see_future_returns(self):
        """Corrupting the test month's labels leaves every SHAP value unchanged."""
        bad = self.te.assign(ret=99.0, target_rank=0.0)
        for m in fs.SHAP_MODELS:
            est = fs.fit(m, fm.DEFAULTS[m], self.tr, COLS)
            a, _ = fs.shap_values(m, est, self.te[COLS].to_numpy(), self.mean)
            b, _ = fs.shap_values(m, est, bad[COLS].to_numpy(), self.mean)
            np.testing.assert_array_equal(a, b)

    def test_agreement_and_stability_helpers(self):
        v = pd.Series([3.0, 2.0, 1.0, 0.0, -1.0, -2.0, -3.0], index=list("abcdefg"))
        rho, top = fs.agreement(v, v)
        self.assertAlmostEqual(rho, 1.0)
        self.assertEqual(top, 3)
        rho, top = fs.agreement(v, -v)
        self.assertAlmostEqual(rho, -1.0)
        self.assertEqual(top, 0)
        g = pd.DataFrame({"model": "X", "year": [1, 1, 2, 2], "feature": ["a", "b", "a", "b"], "mean_abs": [1, 2, 2, 1]})
        self.assertAlmostEqual(fs.year_to_year(g)["spearman"].iloc[0], -1.0)


@unittest.skipUnless((DASH / "shap_summary.json").exists(), "SHAP export not run")
class Exported(unittest.TestCase):
    def test_export_reproduces_the_tested_models(self):
        s = json.loads((DASH / "shap_summary.json").read_text())
        self.assertLess(s["max_reproduction_gap"], 1e-6)
        self.assertLess(s["max_additivity_gap"], 1e-4)
        picks = pd.read_csv(DASH / "picks.csv")
        self.assertEqual(s["picks_explained"], len(picks[["decision", "ric"]].drop_duplicates()))


if __name__ == "__main__":
    unittest.main()
