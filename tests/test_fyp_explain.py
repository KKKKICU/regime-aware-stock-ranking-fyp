"""Tests for the dashboard explanations (lab/fyp_explain.py). Synthetic data, plus a check of the exported files
when they exist."""
import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from lab import fyp_explain as fx

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "reports/fyp_final/dashboard"


def month(n: int = 60, seed: int = 0) -> pd.DataFrame:
    """One synthetic decision: raw features, their ranks, labels and identity columns."""
    rng = np.random.default_rng(seed)
    raw = pd.DataFrame(rng.normal(size=(n, len(fx.F2_RAW))), columns=fx.F2_RAW)
    raw.iloc[0, 0] = np.nan                                         # one missing raw value
    ranks = raw.rank(pct=True).fillna(0.5).add_prefix("r_")
    rows = pd.concat([raw, ranks], axis=1)
    rows["ric"] = [f"S{i}.N" for i in range(n)]
    rows["permid"] = range(n)
    rows["sector"] = "Technology"
    rows["decision"] = pd.Timestamp("2024-01-31")
    rows["ret"] = rng.normal(0, 0.05, n)
    rows["mkt_ret"] = 0.01
    rows["price"] = 100.0
    return rows


class Surrogate(unittest.TestCase):
    def test_recovers_a_linear_score_exactly(self):
        rows = month()
        w = np.linspace(-1, 1, len(fx.F2))
        score = pd.Series(rows[fx.F2].to_numpy() @ w + 3.0, index=rows.index)
        coef, r2, contrib = fx.surrogate(rows, score)
        np.testing.assert_allclose(coef.to_numpy(), w, atol=1e-9)
        self.assertAlmostEqual(r2, 1.0, places=9)
        # contributions add up to the score minus the month's average
        np.testing.assert_allclose(contrib.sum(axis=1), score - score.mean(), atol=1e-9)

    def test_uses_no_label_columns(self):
        rows = month()
        score = pd.Series(np.random.default_rng(1).random(len(rows)), index=rows.index)
        a = fx.surrogate(rows, score)[2]
        corrupted = rows.assign(ret=rows["ret"] * -50 + 3, mkt_ret=9.9)
        b = fx.surrogate(corrupted, score)[2]
        pd.testing.assert_frame_equal(a, b)

    def test_missing_scores_are_skipped(self):
        rows = month()
        score = pd.Series(np.arange(len(rows), dtype=float), index=rows.index)
        score.iloc[:5] = np.nan
        _, _, contrib = fx.surrogate(rows, score)
        self.assertEqual(len(contrib), len(rows) - 5)


class Drivers(unittest.TestCase):
    def test_reasons_for_and_against(self):
        c = pd.DataFrame({"ric": "A", "feature": ["mom12_1", "vol63", "bm", "ep", "roe"],
                          "percentile": [0.9, 0.2, 0.6, 0.5, 0.1], "contribution": [0.3, -0.2, 0.1, 0.05, -0.4]})
        d = fx.drivers(c)
        self.assertEqual(list(d.loc[d.kind == "for", "feature"]), ["mom12_1", "bm", "ep"])
        self.assertEqual(list(d.loc[d.kind == "against", "feature"]), ["roe"])

    def test_missing_raw_value_has_no_percentile(self):
        rows = month()
        score = pd.Series(np.random.default_rng(2).random(len(rows)), index=rows.index)
        _, _, contrib = fx.surrogate(rows, score)
        pc = fx.pick_contributions(rows, contrib, ["S0.N", "S1.N"])
        first = fx.F2_RAW[0]
        self.assertTrue(np.isnan(pc.loc[(pc.ric == "S0.N") & (pc.feature == first), "percentile"].iloc[0]))
        self.assertFalse(np.isnan(pc.loc[(pc.ric == "S1.N") & (pc.feature == first), "percentile"].iloc[0]))
        self.assertEqual(len(pc), 2 * len(fx.F2_RAW))

    def test_plain_language(self):
        self.assertEqual(fx.describe("mom12_1", 0.92), "high 12-month price momentum (top 8%)")
        self.assertEqual(fx.describe("r_vol63", 0.03), "low recent volatility (bottom 3%)")
        self.assertIn("strong analyst buy ratings", fx.describe("rec_mean", 0.05))
        self.assertIn("missing", fx.describe("bm", np.nan))


class Importance(unittest.TestCase):
    def test_shares_sum_to_one_and_skip_models_without_importance(self):
        cols = ["r_" + f for f in fx.F2_RAW]
        fits = [{"model": "RIDGE", "year": 2019, "importance": dict(zip(cols, np.linspace(-1, 1, len(cols))))},
                {"model": "RF", "year": 2019, "importance": dict(zip(cols, np.ones(len(cols))))},
                {"model": "MLP", "year": 2019},
                {"model": "ENET", "year": 2019, "importance": dict(zip(cols, np.zeros(len(cols))))}]
        imp = fx.global_importance(fits)
        self.assertEqual(set(imp["model"]), {"RIDGE", "RF"})
        np.testing.assert_allclose(imp.groupby("model")["share"].sum(), 1.0)
        self.assertTrue((imp.loc[imp.model == "RIDGE", "value"] < 0).any())      # Ridge keeps its sign


class Picks(unittest.TestCase):
    def test_one_class_per_company_and_required_column(self):
        rows = month(30)
        rows.loc[1, "permid"] = rows.loc[0, "permid"]                 # S0 and S1 are share classes of one company
        rows.loc[2, "ret"] = np.nan                                   # S2 has no return (not held in the backtest)
        score = pd.Series(np.arange(30, 0, -1, dtype=float), index=rows.index)   # S0 best, then S1, S2, ...
        ident = pd.DataFrame({"ric": rows["ric"], "ticker": rows["ric"].str[:-2], "name": "Co"})
        held = fx.top_picks(rows, score, ident, k=5, require="ret")
        self.assertEqual(list(held["ric"]), ["S0.N", "S3.N", "S4.N", "S5.N", "S6.N"])
        live = fx.top_picks(rows, score, ident, k=5, require="price")
        self.assertEqual(list(live["ric"]), ["S0.N", "S2.N", "S3.N", "S4.N", "S5.N"])


@unittest.skipUnless((DASH / "this_month.json").exists(), "run tools/export_fyp_explain.py first")
class ExportedFiles(unittest.TestCase):
    def test_consistent(self):
        tm = json.loads((DASH / "this_month.json").read_text())
        picks = pd.read_csv(DASH / "picks.csv", parse_dates=["decision"])
        con = pd.read_csv(DASH / "contributions.csv", parse_dates=["decision"])
        sur = pd.read_csv(DASH / "surrogate.csv", parse_dates=["decision"])
        self.assertTrue((picks.groupby("decision").size() == 10).all())
        newest = picks[picks.decision == pd.Timestamp(tm["decision"])]
        self.assertEqual(len(newest), 10)
        self.assertTrue(newest["ret"].isna().all())                 # outcome not known at the decision
        self.assertEqual(len(con), len(picks) * len(fx.F2_RAW))
        self.assertGreater(sur["r2"].min(), 0.5)
        self.assertLess(tm["model"]["refit_max_abs_diff_vs_stored"], 1e-6)
        self.assertIn(tm["reliability_state"], ["normal", "cautious", "no strong recommendation", "burn-in"])


if __name__ == "__main__":
    unittest.main()
