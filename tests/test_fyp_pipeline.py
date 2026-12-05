"""Timing and accounting tests for the Phase A/B/D feature panel and model pipeline (synthetic data)."""
import unittest

import numpy as np
import pandas as pd

from lab import fyp_features as ff


def quarterly_fund(n=10, start="2016-03-31", permid="P1", ric="X.N", step_months=3, lag_days=30):
    pe = pd.date_range(start, periods=n, freq=f"{step_months}ME")
    return pd.DataFrame({
        "ric": ric, "period_end": pe, "ann": pe + pd.Timedelta(days=lag_days),
        "total_assets": 1000.0, "common_equity": 400.0, "debt": 100.0, "cash": 50.0, "cur_assets": 300.0,
        "cur_liab": 150.0, "revenue": np.arange(1, n + 1) * 10.0, "gross_profit": 5.0, "op_profit": 3.0,
        "sga": 1.0, "cfo": 4.0, "capex": 2.0, "net_income": 2.0, "ni_common": 2.0, "permid": permid})


class TTM(unittest.TestCase):
    def test_quarterly_sums_last_four(self):
        f = ff.ttm(quarterly_fund())
        row = f.iloc[6]  # revenues 4,5,6,7 (x10) -> 220
        self.assertAlmostEqual(row["revenue_ttm"], (4 + 5 + 6 + 7) * 10.0)

    def test_semiannual_sums_last_two(self):
        f = ff.ttm(quarterly_fund(step_months=6))
        self.assertAlmostEqual(f.iloc[4]["revenue_ttm"], (4 + 5) * 10.0)

    def test_gap_gives_nan(self):
        q = quarterly_fund().drop(index=4)  # a missing quarter
        f = ff.ttm(q).set_index("period_end")
        pe = quarterly_fund().period_end
        self.assertTrue(np.isnan(f.loc[pe.iloc[5], "revenue_ttm"]))


class Availability(unittest.TestCase):
    def setUp(self):
        self.fund = quarterly_fund()
        self.rows = ff.fundamental_rows(self.fund.drop(columns="permid"), {"X.N": "P1"})

    def _asof(self, decision):
        keys = pd.DataFrame({"decision": [pd.Timestamp(decision)], "permid": ["P1"]})
        return ff.asof_join(keys, self.rows, "period_end", ff.STALE_FUND_DAYS).iloc[0]

    def test_filing_on_decision_day_not_used(self):
        ann = self.fund["ann"].iloc[5]
        self.assertEqual(self._asof(ann)["period_end"], self.fund["period_end"].iloc[4])

    def test_filing_day_before_is_used(self):
        ann = self.fund["ann"].iloc[5]
        self.assertEqual(self._asof(ann + pd.Timedelta(days=1))["period_end"], self.fund["period_end"].iloc[5])

    def test_impossible_announcement_dropped(self):
        f = self.fund.drop(columns="permid").copy()
        f.loc[5, "ann"] = f.loc[5, "period_end"] - pd.Timedelta(days=10)
        rows = ff.fundamental_rows(f, {"X.N": "P1"})
        self.assertNotIn(f.loc[5, "period_end"], set(rows["period_end"]))

    def test_stale_statement_not_used(self):
        last_pe = self.fund["period_end"].iloc[-1]
        self.assertTrue(pd.isna(self._asof(last_pe + pd.Timedelta(days=ff.STALE_FUND_DAYS + 5))["roa"]))


class SharesEstimate(unittest.TestCase):
    def test_median_of_ni_over_eps_and_availability(self):
        f = quarterly_fund(n=6).drop(columns="permid")
        f["ni_common"] = [100.0, 100.0, 300.0, 100.0, 100.0, 100.0]
        e = pd.DataFrame({"ric": "X.N", "report_date": f["ann"], "eps_act": 1.0, "rev_act": 1.0})
        rows = ff.shares_estimate_rows(f, e, {"X.N": "P1"})
        self.assertAlmostEqual(rows["shares_est"].iloc[3], 100.0)       # median of 100,100,300,100
        self.assertTrue((rows["avail"] > f["ann"].dt.normalize().values).all())
        keys = pd.DataFrame({"decision": [f["ann"].iloc[2]], "permid": ["P1"]})
        j = ff.asof_join(keys, rows, "period_end", ff.STALE_FUND_DAYS).iloc[0]
        self.assertEqual(j["period_end"], f["period_end"].iloc[1])       # quarter 3 not yet public


class PriceTiming(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        idx = pd.bdate_range("2017-01-02", periods=400)
        self.close = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0, 0.02, (400, 5)), axis=0), index=idx,
                                  columns=list("ABCDE"))
        self.cap = self.close * 1e6
        self.dvol = self.close * 1e5
        self.mkt = pd.Series(1000 * np.cumprod(1 + rng.normal(0, 0.01, 400)), index=idx)

    def test_daily_features_ignore_future(self):
        i = 300
        a = ff.daily_features(self.close, self.cap, self.dvol, self.mkt, i, list("ABCDE"))
        c2, m2 = self.close.copy(), self.mkt.copy()
        c2.iloc[i + 1:] *= 3
        m2.iloc[i + 1:] *= 0.1
        b = ff.daily_features(c2, self.cap, self.dvol, m2, i, list("ABCDE"))
        pd.testing.assert_frame_equal(a, b)

    def test_total_return_index_adds_dividend_on_ex_date(self):
        divs = pd.DataFrame({"ric": ["A"], "ex_date": [self.close.index[10]], "div_adj": [2.0]})
        tri = ff.total_return_index(self.close, divs)
        c = self.close["A"]
        g = tri["A"].iloc[10] / tri["A"].iloc[9]
        self.assertAlmostEqual(g, (c.iloc[10] + 2.0) / c.iloc[9])
        self.assertAlmostEqual(tri["A"].iloc[20] / tri["A"].iloc[11], c.iloc[20] / c.iloc[11])


class Momentum(unittest.TestCase):
    def test_twelve_minus_one_skips_latest_month(self):
        months = pd.period_range("2016-01", periods=14, freq="M").to_timestamp(how="end").normalize()
        r = np.linspace(-5, 8, 14)
        trm = pd.DataFrame({"src": "A", "month": months, "tr_pct": r})
        keys = pd.DataFrame({"month": [months[12]], "src": ["A"]})
        m = ff.momentum_features(trm, keys).iloc[0]
        g = r / 100
        self.assertAlmostEqual(m["mom12_1"], np.prod(1 + g[1:12]) - 1)
        self.assertAlmostEqual(m["mom6_1"], np.prod(1 + g[7:12]) - 1)
        self.assertAlmostEqual(m["mom1"], g[12])


class Grid(unittest.TestCase):
    def test_lag_and_sibling_fallback(self):
        months = pd.period_range("2020-01", periods=6, freq="M").to_timestamp(how="end").normalize()
        grid = pd.DataFrame({"ric": "OLD.OQ", "month": months, "v": np.arange(6.0)})
        keys = pd.DataFrame({"ric": ["NEW.N"], "sib0": ["OLD.OQ"], "month": [months[5]]})
        self.assertEqual(ff.grid_lookup(grid, keys, ["v"]).iloc[0]["v"], 5.0)
        self.assertEqual(ff.grid_lookup(grid, keys, ["v"], lag_months=3).iloc[0]["v"], 2.0)


def synthetic_model_panel(seed=0):
    from lab import fyp_models as fm
    rng = np.random.default_rng(seed)
    decs = pd.date_range("2016-01-31", "2020-12-31", freq="ME")
    rows = []
    for d in decs:
        x = rng.uniform(size=(40, 3))
        y = x[:, 0] + rng.normal(0, 1, 40)
        rows.append(pd.DataFrame({"decision": d, "ric": [f"S{i}" for i in range(40)],
                                  "exit_date": d + pd.offsets.MonthEnd(1) + pd.Timedelta(days=1),
                                  "r_a": x[:, 0], "r_b": x[:, 1], "r_c": x[:, 2], "ret": y}))
    df = pd.concat(rows, ignore_index=True)
    df["target_rank"] = df.groupby("decision")["ret"].rank(pct=True)
    return df, fm


class WalkForward(unittest.TestCase):
    def test_training_ends_before_each_test_year(self):
        df, fm = synthetic_model_panel()
        old_last = fm.LAST_TEST
        fm.LAST_TEST = pd.Timestamp("2020-12-31")
        try:
            s, fits = fm.walk_forward(df, "RIDGE", ["r_a", "r_b", "r_c"])
        finally:
            fm.LAST_TEST = old_last
        for f in fits:
            first_test = df[df.decision.dt.year == f["year"]].decision.min()
            used = fm.train_rows(df, first_test)
            self.assertTrue((used.exit_date < first_test).all())
            self.assertLess(pd.Timestamp(f["train_last_decision"]), first_test - pd.offsets.MonthEnd(1) + pd.Timedelta(days=1))
        self.assertTrue(s.notna().all())

    def test_tuning_validates_inside_training_window(self):
        df, fm = synthetic_model_panel()
        tr = fm.train_rows(df, pd.Timestamp("2019-01-31"))
        decs = np.sort(tr.decision.unique())
        inner = fm.train_rows(tr, decs[-12])
        self.assertTrue((inner.exit_date < decs[-12]).all())
        best, log = fm.tune("RIDGE", tr, ["r_a", "r_b", "r_c"])
        self.assertEqual(len(log), len(fm.GRIDS["RIDGE"]["alpha"]))
        self.assertIn(best["alpha"], fm.GRIDS["RIDGE"]["alpha"])

    def test_ic_detects_signal(self):
        df, fm = synthetic_model_panel()
        ic = fm.monthly_ic(df, df["r_a"])
        self.assertGreater(ic.mean(), 0.1)
        self.assertLess(abs(fm.monthly_ic(df, df["r_b"]).mean()), 0.1)


class Revisions(unittest.TestCase):
    def test_fiscal_year_roll_uses_old_fy2(self):
        s = lambda *v: pd.Series(v, dtype=float)
        # stock 0: genuine upgrade (FY1 2.0 -> 2.2, FY2 was 3.0); stock 1: roll (old FY2 2.5 is the new FY1 2.6)
        r = ff.revisions(eps1=s(2.2, 2.6), eps1_lag=s(2.0, 2.0), eps2_lag=s(3.0, 2.5), rev1=s(110, 260),
                         rev1_lag=s(100, 200), rev2_lag=s(150, 250), price=s(100, 100))
        self.assertFalse(r["fy_roll"].iloc[0])
        self.assertAlmostEqual(r["rev3_eps"].iloc[0], 0.002)
        self.assertTrue(r["fy_roll"].iloc[1])
        self.assertAlmostEqual(r["rev3_eps"].iloc[1], 0.001)           # 2.6 vs old FY2 2.5, not vs 2.0
        self.assertAlmostEqual(r["rev3_rev"].iloc[1], 260 / 250 - 1)
        self.assertAlmostEqual(r["rev3_eps_v1"].iloc[1], 0.006)        # run1 definition kept for reproducibility


class IRMetrics(unittest.TestCase):
    def setUp(self):
        from lab import fyp_models as fm
        self.fm = fm
        self.df = pd.DataFrame({"decision": pd.Timestamp("2020-01-31"), "ric": list("ABCDEFGHIJ"),
                                "permid": ["p1", "p1"] + [f"q{i}" for i in range(8)],
                                "ret": np.linspace(0.10, -0.08, 10), "mkt_ret": 0.0})

    def test_ndcg_perfect_and_reversed(self):
        perfect = self.fm.ndcg_at_k(self.df, self.df["ret"], 5).iloc[0]
        worst = self.fm.ndcg_at_k(self.df, -self.df["ret"], 5).iloc[0]
        self.assertAlmostEqual(perfect, 1.0)
        self.assertLess(worst, 0.2)

    def test_one_share_class_per_company(self):
        s = self.fm.one_class_per_company(self.df, self.df["ret"])
        self.assertTrue(np.isnan(s.iloc[1]))                            # B shares A's PermID, lower score
        self.assertEqual(s.notna().sum(), 9)

    def test_hit_rate_counts_beating_index(self):
        h = self.fm.hit_rate(self.df, self.df["ret"], k=4).iloc[0]
        self.assertAlmostEqual(h, 1.0)                                  # A, C, D, E all > 0 (B dropped)


class RQ2Rules(unittest.TestCase):
    def setUp(self):
        from lab import fyp_rq
        self.rq = fyp_rq
        rng = np.random.default_rng(1)
        idx = pd.bdate_range("2016-01-01", periods=900)
        self.level = pd.Series(100 * np.cumprod(1 + rng.normal(0.0003, 0.01, 900)), index=idx)
        self.decs = list(self.level.groupby(idx.to_period("M")).apply(lambda s: s.index[-1]).iloc[12:30])

    def test_rules_ignore_future_data(self):
        d = self.decs[5]
        a1, a2 = self.rq.r1_exposure(self.level, [d]), self.rq.r2_exposure(self.level, [d])
        future = self.level.copy()
        future[future.index > d] *= 0.3
        pd.testing.assert_series_equal(a1, self.rq.r1_exposure(future, [d]))
        pd.testing.assert_series_equal(a2, self.rq.r2_exposure(future, [d]))

    def test_rule_values(self):
        x1, x2 = self.rq.r1_exposure(self.level, self.decs), self.rq.r2_exposure(self.level, self.decs)
        self.assertTrue(set(x1.unique()) <= {1.0, 0.5})
        self.assertTrue(((x2 > 0) & (x2 <= 1)).all())

    def test_overlay_arithmetic(self):
        base = pd.Series([0.05, -0.04, 0.02])
        cash = pd.Series([0.001, 0.001, 0.001])
        full = self.rq.overlay_index(base, pd.Series([1.0, 1.0, 1.0]), cash)
        pd.testing.assert_series_equal(full, base)                       # fully invested, no exposure change
        half = self.rq.overlay_index(base, pd.Series([0.5, 0.5, 0.5]), cash, cost_bps=10)
        self.assertAlmostEqual(half.iloc[0], 0.5 * 0.05 + 0.5 * 0.001 - 0.5 * 10 / 1e4)
        self.assertAlmostEqual(half.iloc[1], 0.5 * -0.04 + 0.5 * 0.001)

    def test_bootstrap_identical_series_gives_zero(self):
        r = pd.Series(np.random.default_rng(2).normal(0.01, 0.04, 60))
        b = self.rq.block_bootstrap(r, r, pd.Series(0.0, index=r.index), draws=200)
        for k in ("Sharpe", "Sortino", "maxDD"):
            self.assertAlmostEqual(b[k][0], 0.0)
            self.assertAlmostEqual(b[k][1], 0.0)


class RQ3Reliability(unittest.TestCase):
    def setUp(self):
        from lab import fyp_rq
        self.rq = fyp_rq

    def test_expanding_percentile_ignores_future(self):
        x = pd.Series([3.0, 1.0, 2.0, 5.0, 4.0])
        p = self.rq.expanding_percentile(x)
        self.assertEqual(p.tolist(), [1.0, 0.5, 2 / 3, 1.0, 0.8])
        x2 = x.copy()
        x2.iloc[4] = -99
        pd.testing.assert_series_equal(p.iloc[:4], self.rq.expanding_percentile(x2).iloc[:4])

    def test_states_use_only_earlier_months(self):
        x = pd.Series(np.arange(40, dtype=float))
        st = self.rq.reliability_states(x, burn_in=24)
        self.assertTrue((st.iloc[:24] == "burn-in").all())
        self.assertEqual(st.iloc[24], "normal")                          # above all earlier values
        x2 = x.copy()
        x2.iloc[30:] = -5                                                # changing later months
        pd.testing.assert_series_equal(st.iloc[:30], self.rq.reliability_states(x2, burn_in=24).iloc[:30])
        self.assertEqual(self.rq.reliability_states(x2, burn_in=24).iloc[30], "no strong recommendation")

    def test_jaccard_and_group_diff(self):
        self.assertAlmostEqual(self.rq._jaccard({1, 2, 3}, {2, 3, 4}), 0.5)
        y = pd.Series([1.0, 1.0, 1.0, 0.0, 0.0, 0.0] * 5)
        g = pd.Series([True, True, True, False, False, False] * 5)
        point, lo, hi = self.rq.block_bootstrap_group_diff(y, g, block=3, draws=300)
        self.assertAlmostEqual(point, 1.0)


class Diagnostics(unittest.TestCase):
    """§9 A1: CAPM attribution, volatility drag, Sharpe inference and the deflated Sharpe ratio."""

    def setUp(self):
        from lab import fyp_rq
        self.rq = fyp_rq
        rng = np.random.default_rng(1)
        self.idx = pd.period_range("2010-01", periods=240, freq="M").to_timestamp()
        self.rf = pd.Series(0.002, index=self.idx)
        self.mkt = self.rf + 0.006 + pd.Series(rng.normal(0, 0.045, 240), index=self.idx)
        self.noise = pd.Series(rng.normal(0, 0.01, 240), index=self.idx)

    def test_capm_recovers_alpha_and_beta(self):
        r = self.rf + 0.002 + 1.5 * (self.mkt - self.rf) + self.noise
        c = self.rq.capm(r, self.mkt, self.rf)
        self.assertAlmostEqual(c["beta"], 1.5, delta=0.03)
        self.assertAlmostEqual(c["alpha_ann"], 0.024, delta=0.012)
        self.assertGreater(c["alpha_t"], 2)
        self.assertGreater(c["R2"], 0.95)
        pure_beta = self.rf + 1.5 * (self.mkt - self.rf) + self.noise - self.noise.mean()
        self.assertLess(abs(self.rq.capm(pure_beta, self.mkt, self.rf)["alpha_t"]), 0.5)

    def test_vol_drag(self):
        flat = self.rq.vol_drag(pd.Series(0.01, index=self.idx))
        self.assertAlmostEqual(flat["drag"], 0.0)
        self.assertAlmostEqual(flat["CAGR"], 1.01 ** 12 - 1)
        d = self.rq.vol_drag(self.mkt)
        self.assertAlmostEqual(d["predicted log growth"], d["actual log growth"], delta=0.005)

    def test_psr_and_deflation(self):
        ex = self.mkt - self.rf
        sr = ex.mean() / ex.std()
        self.assertAlmostEqual(self.rq.psr(ex, sr), 0.5)
        self.assertGreater(self.rq.psr(ex, 0.0), 0.5)
        self.assertAlmostEqual(self.rq.deflated_sharpe(ex, 1)["DSR"], self.rq.psr(ex, 0.0))
        self.assertLess(self.rq.deflated_sharpe(ex, 58)["DSR"], self.rq.deflated_sharpe(ex, 14)["DSR"])

    def test_expected_max_sharpe_matches_simulation(self):
        rng = np.random.default_rng(2)
        T, N = 92, 58
        x = rng.normal(0, 0.04, size=(1000, N, T))
        best = (x.mean(axis=2) / x.std(axis=2, ddof=1)).max(axis=1).mean()
        self.assertAlmostEqual(self.rq.expected_max_sharpe(N, 1 / (T - 1)), best, delta=0.1 * best)

    def test_lo_adjustment_is_sqrt12_for_iid(self):
        rng = np.random.default_rng(3)
        ex = pd.Series(rng.normal(0.005, 0.04, 6000))
        s = self.rq.sharpe_inference(ex)
        self.assertAlmostEqual(s["Lo-adjusted Sharpe"] / s["Sharpe"], 1.0, delta=0.06)

    def test_a2_verdict(self):
        v = self.rq.a2_verdict
        self.assertEqual(v({"Sharpe": (0.2, 0.05, 0.4), "maxDD": (0.05, 0, 0)}, 0.10, 0.17), "improves")
        self.assertEqual(v({"Sharpe": (0.2, -0.05, 0.4), "maxDD": (0.05, 0, 0)}, 0.10, 0.17), "directional")
        self.assertEqual(v({"Sharpe": (-0.1, -0.3, 0.1), "maxDD": (0.05, 0, 0)}, 0.10, 0.17), "lower risk, lower Sharpe")
        self.assertEqual(v({"Sharpe": (0.2, 0.05, 0.4), "maxDD": (-0.05, 0, 0)}, 0.30, 0.17), "no improvement")
        self.assertEqual(v({"Sharpe": (-0.1, -0.3, 0.1), "maxDD": (0.05, 0, 0)}, 0.20, 0.17), "no improvement")

if __name__ == "__main__":
    unittest.main()


class RiskControlA3(unittest.TestCase):
    """§9 A3: weighted portfolios, risk-matched exposure and the walk-forward volatility forecast (synthetic data)."""

    def setUp(self):
        from lab import fyp_rq
        self.rq = fyp_rq
        rng = np.random.default_rng(3)
        self.sess = pd.bdate_range("2016-01-01", "2021-03-31")
        rics = [f"S{i}" for i in range(30)]
        sig = np.linspace(0.008, 0.03, 30)
        self.close = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0, 1, (len(self.sess), 30)) * sig, axis=0),
                                  index=self.sess, columns=rics)
        self.level = pd.Series(100 * np.cumprod(1 + rng.normal(0, 0.01, len(self.sess))), index=self.sess)
        me = pd.Series(self.sess, index=self.sess).groupby(self.sess.to_period("M")).last()
        decs = list(me.iloc[:-1])
        rows = []
        for i, d in enumerate(decs[:-1]):
            e = self.sess[self.sess.get_loc(d) + 1]
            x = self.sess[self.sess.get_loc(decs[i + 1]) + 1]
            for j, r in enumerate(rics):
                rows.append({"decision": d, "dec_session": d, "entry_date": e, "exit_date": x, "ric": r,
                             "permid": f"P{j}", "ret": self.close.at[x, r] / self.close.at[e, r] - 1,
                             "mkt_ret": 0.01, "terminal": False, "target_rank": 0.5, "vol63": sig[j] * 15.9,
                             "down63": sig[j] * 11, "idio126": sig[j] * 14, "max21": sig[j] * 2.5,
                             "beta126": 1.0, "logcap": 10.0, "mkt_vol63": 0.16})
        self.panel = pd.DataFrame(rows)
        self.score = pd.Series(rng.normal(size=len(self.panel)), index=self.panel.index)
        self.cash = pd.Series(0.001, index=sorted(self.panel.decision.unique()))

    def test_equal_weight_matches_overlay_portfolio(self):
        a = self.rq.weighted_portfolio(self.panel, self.score, 10, self.cash)
        b = self.rq.overlay_portfolio(self.panel, self.score, 10, None, self.cash)
        pd.testing.assert_series_equal(a["ret"], b["ret"], check_names=False)
        x = pd.Series(0.6, index=self.cash.index)
        a = self.rq.weighted_portfolio(self.panel, self.score, 10, self.cash, x=x)
        b = self.rq.overlay_portfolio(self.panel, self.score, 10, x, self.cash)
        pd.testing.assert_series_equal(a["ret"], b["ret"], check_names=False)

    def test_inverse_vol_weights(self):
        top = pd.DataFrame({"vol63": [0.1, 0.2, np.nan, 0.4]})
        w = self.rq.inverse_vol_weights(top)
        np.testing.assert_allclose(w, [10, 5, 5, 2.5])
        bt = self.rq.weighted_portfolio(self.panel, self.score, 10, self.cash, self.rq.inverse_vol_weights)
        self.assertTrue((bt["max_weight"] > 0.1).all())

    def test_risk_matched_exposure_uses_no_future_prices(self):
        hold = self.rq.topk_holdings(self.panel, self.score, 10)
        ds = dict(zip(self.panel.decision, self.panel.dec_session))
        e1 = self.rq.risk_matched_exposure(self.close, self.level, hold, ds)
        dec = sorted(hold)[5]
        bad = self.close.copy()
        bad.loc[bad.index > dec] *= np.random.default_rng(9).uniform(0.2, 5, bad.loc[bad.index > dec].shape)
        lvl = self.level.copy()
        lvl.loc[lvl.index > dec] *= 3
        e2 = self.rq.risk_matched_exposure(bad, lvl, hold, ds)
        self.assertAlmostEqual(e1.loc[dec, "exposure"], e2.loc[dec, "exposure"])
        self.assertTrue(((e1["exposure"] > 0) & (e1["exposure"] <= 1)).all())

    def test_risk_matched_exposure_halves_a_twice_as_volatile_portfolio(self):
        r = np.random.default_rng(5).normal(0, 0.01, len(self.sess))
        lvl = pd.Series(np.cumprod(1 + r), index=self.sess)
        close = pd.DataFrame({"A": np.cumprod(1 + 2 * r)}, index=self.sess)
        d = self.sess[300]
        e = self.rq.risk_matched_exposure(close, lvl, {d: ["A"]}, {d: d})
        self.assertAlmostEqual(e.loc[d, "exposure"], 0.5, places=6)

    def test_realised_vol_label(self):
        lab_ = self.rq.realised_vol(self.close, self.panel)
        g = self.panel.iloc[0]
        seg = self.close[g.ric].loc[g.entry_date: g.exit_date].pct_change().dropna()
        self.assertAlmostEqual(lab_.iloc[0], seg.std() * np.sqrt(252))
        self.assertGreater(lab_[self.panel.ric == "S29"].mean(), 2 * lab_[self.panel.ric == "S0"].mean())

    def test_vol_forecast_is_walk_forward(self):
        y = self.rq.realised_vol(self.close, self.panel)
        f1, fits = self.rq.vol_forecast(self.panel, y)
        y2 = y.copy()
        y2[self.panel["exit_date"] >= pd.Timestamp("2020-01-01")] *= 7     # corrupt labels from 2020 onwards
        f2, _ = self.rq.vol_forecast(self.panel, y2)
        m19 = self.panel.loc[f1.index, "decision"].dt.year == 2019
        pd.testing.assert_series_equal(f1[m19], f2[m19])
        self.assertTrue(all(pd.Timestamp(f["train_last_exit"]) < pd.Timestamp(f"{f['year']}-01-31") for f in fits))
        rho = pd.Series(f1.values).corr(pd.Series(y.loc[f1.index].values), method="spearman")
        self.assertGreater(rho, 0.5)

    def test_vol_screen_keeps_lowest_forecast_within_pool(self):
        f = pd.Series(self.panel["vol63"].to_numpy(), index=self.panel.index)
        s = self.rq.vol_screen_score(self.panel, self.score, f, pool=20)
        d0 = self.panel.decision.iloc[0]
        m = self.panel.decision == d0
        pool = self.score[m].nlargest(20).index
        self.assertEqual(set(s[m].dropna().index), set(pool))
        held = s[m].nlargest(10).index
        self.assertLessEqual(f[held].max(), f[pool.difference(held)].min())

    def test_a3_verdict_vs_base(self):
        v = self.rq.a3_verdict_vs_base
        self.assertEqual(v({"Sharpe": (0.2, 0.05, 0.4), "maxDD": (0.1, 0, 0)}, 0.2, 0.3), "improves the model")
        self.assertEqual(v({"Sharpe": (0.2, -0.1, 0.4), "maxDD": (0.1, 0, 0)}, 0.2, 0.3), "directional")
        self.assertEqual(v({"Sharpe": (-0.1, -0.3, 0.1), "maxDD": (0.1, 0, 0)}, 0.2, 0.3), "lower risk, lower Sharpe")
        self.assertEqual(v({"Sharpe": (0.2, 0.05, 0.4), "maxDD": (0.1, 0, 0)}, 0.35, 0.3), "no improvement")
