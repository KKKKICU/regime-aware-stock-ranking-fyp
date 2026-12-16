"""Tests for the live paper-trading pipeline (synthetic data; no broker, no vendor files)."""
import unittest
from unittest import mock

import pandas as pd

from lab import alpaca_paper as ap
from lab import fyp_live as fl


class Symbols(unittest.TestCase):
    def test_share_class_and_plain(self):
        self.assertEqual(fl.alpaca_symbol("BRK B"), "BRK.B")
        self.assertEqual(fl.alpaca_symbol("BF B"), "BF.B")
        self.assertEqual(fl.alpaca_symbol(" aapl "), "AAPL")


class Membership(unittest.TestCase):
    def test_changes_after_base_up_to_decision(self):
        ev = pd.DataFrame({"date": pd.to_datetime(["2026-09-15", "2026-10-20", "2026-11-10", "2026-12-21"]),
                           "ric": ["OLD.N", "NEW.N", "A.N", "LATE.N"],
                           "change": ["Leaver", "Joiner", "Leaver", "Joiner"]})
        rics, used = fl.members_at(pd.Timestamp("2026-11-30"), ev, base={"A.N", "B.N", "OLD.N"})
        # September event already in the base list; December event is after the decision
        self.assertEqual(rics, ["B.N", "NEW.N", "OLD.N"])
        self.assertEqual(len(used), 2)

    def test_change_log_by_position(self):
        jl = pd.DataFrame([[".SPX", "2026-10-20", "NEW.N", "New Co", "Joiner"],
                           [".SPX", None, "X.N", "X", "Joiner"],
                           [".SPX", "2026-10-21", "Y.N", "Y", "Other"]],
                          columns=["ric", "Date", "Constituent RIC", "Name", "Change"])
        e = fl.change_log(jl)
        self.assertEqual(list(e["ric"]), ["NEW.N"])


class OrderPlan(unittest.TestCase):
    def test_moves_to_equal_weight_sells_first(self):
        w = {"A": 0.5, "B": 0.5}
        plan = fl.order_plan(w, 1000.0, {"B": 700.0, "C": 100.0})
        self.assertEqual(list(plan["action"]), ["SELL_ALL", "SELL", "BUY"])
        got = plan.set_index("symbol")
        self.assertEqual(got.loc["C", "notional"], 100.0)
        self.assertEqual(got.loc["B", "notional"], 200.0)
        self.assertEqual(got.loc["A", "notional"], 500.0)

    def test_small_trades_skipped_and_buys_rounded_down(self):
        plan = fl.order_plan({"A": 1 / 3}, 1000.0, {"A": 333.0}).set_index("symbol")
        self.assertEqual(plan.loc["A", "action"], "HOLD")
        plan = fl.order_plan({"A": 1 / 3}, 1000.0, {}).set_index("symbol")
        self.assertEqual(plan.loc["A", "notional"], 333.33)

    def test_never_spends_more_than_equity(self):
        w = {s: 0.1 for s in "ABCDEFGHIJ"}
        plan = fl.order_plan(w, 98765.43, {})
        self.assertLessEqual(plan["notional"].sum(), 98765.43)


class Selection(unittest.TestCase):
    def test_one_class_per_company_and_price_required(self):
        rows = pd.DataFrame({"decision": pd.Timestamp("2026-11-30"),
                             "ric": ["A.N", "Ab.N", "B.N", "C.N", "D.N"],
                             "permid": ["1", "1", "2", "3", "4"], "sector": "x",
                             "price": [10.0, 10.0, None, 5.0, 7.0]})
        score = pd.Series([0.9, 0.8, 0.95, 0.5, 0.6], index=rows.index)
        ident = pd.DataFrame({"ric": ["A.N", "Ab.N", "C.N", "D.N"], "ticker": ["A", "A B", "C", "D"],
                              "name": ["a", "a b", "c", "d"]})
        top = fl.select_top(rows, score, ident, k=2)
        self.assertEqual(list(top["ric"]), ["A.N", "D.N"])   # B has no price, Ab is A's second class
        self.assertEqual(list(top["weight"]), [0.5, 0.5])


class SameDayStatements(unittest.TestCase):
    def test_newer_period_wins_only_when_asked(self):
        from lab import fyp_features as ff
        from tests.test_fyp_pipeline import quarterly_fund
        q = quarterly_fund(n=10)
        late = q.iloc[[3]].copy()                    # an old quarter re-filed on the day of the newest one
        late["ann"] = q["ann"].iloc[-1]
        late["period_end"] = q["period_end"].iloc[-1] - pd.DateOffset(years=2) + pd.Timedelta(days=1)
        f = pd.concat([q.iloc[:-1], late, q.iloc[[-1]]], ignore_index=True)
        rows = ff.fundamental_rows(f, {"X.N": "P1"}, newest_on_tie=True)
        self.assertEqual(rows["period_end"].iloc[-1], q["period_end"].iloc[-1])


class PaperOnly(unittest.TestCase):
    keys = {"APCA_API_KEY_ID": "k", "APCA_API_SECRET_KEY": "s"}

    def test_refuses_live_endpoint(self):
        with self.assertRaises(ap.PaperOnlyError):
            ap.PaperClient(env=dict(self.keys, APCA_API_BASE_URL="https://api.alpaca.markets"))

    def test_requires_keys(self):
        with self.assertRaises(ap.PaperOnlyError):
            ap.PaperClient(env={})

    def test_requests_go_to_paper_url(self):
        sess = mock.Mock()
        sess.headers = {}
        sess.request.return_value = mock.Mock(status_code=200, content=b"{}", json=lambda: {})
        c = ap.PaperClient(env=dict(self.keys, APCA_API_BASE_URL="https://paper-api.alpaca.markets/v2"), session=sess)
        c.market_order("AAPL", "buy", "fyp-x", notional=12.346)
        method, url = sess.request.call_args[0]
        self.assertEqual(url, "https://paper-api.alpaca.markets/v2/orders")
        self.assertEqual(sess.request.call_args[1]["json"]["notional"], "12.35")
        self.assertEqual(sess.request.call_args[1]["json"]["time_in_force"], "day")


class PaperTrack(unittest.TestCase):
    # Alpaca stamps each daily account value at 8 pm New York time (01:00 UTC the next day); SPY bars at midnight.
    ts = [int(pd.Timestamp(f"2026-12-{d} 20:00", tz="America/New_York").timestamp()) for d in ("08", "09", "10", "14")]
    history = {"timestamp": ts, "equity": [100000.0, 100879.26, 96299.90, 94553.25]}
    bars = [{"t": f"2026-12-{d}T05:00:00Z", "c": c} for d, c in
            (("08", 724.57), ("09", 724.61), ("10", 703.47), ("11", 705.35), ("14", 697.40))]

    def test_account_values_keep_their_new_york_dates(self):
        t = fl.paper_track(self.history, self.bars, pd.Timestamp("2026-12-09 14:31", tz="UTC"))
        self.assertEqual([str(d.date()) for d in t.index], ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-14"])
        self.assertAlmostEqual(t.loc["2026-12-14", "portfolio"], 0.9455325)
        self.assertAlmostEqual(t.loc["2026-12-14", "SPY"], 697.40 / 724.57)

    def test_baseline_is_the_close_before_the_first_fill(self):
        t = fl.paper_track(self.history, self.bars, pd.Timestamp("2026-12-09 14:31", tz="UTC"))
        self.assertEqual(str(t.index[0].date()), "2026-12-08")
        self.assertEqual(t.iloc[0].tolist(), [1.0, 1.0])
        self.assertAlmostEqual(t.loc["2026-12-09", "SPY"], 724.61 / 724.57)


class SitePortfolio(unittest.TestCase):
    orders = [
        {"symbol": "NVDA", "side": "buy", "filled_at": "2026-12-09T14:31:05Z", "filled_qty": "76.8373", "filled_avg_price": "130.144978"},
        {"symbol": "COF", "side": "buy", "filled_at": "2026-12-09T14:32:00Z", "filled_qty": "56.1797", "filled_avg_price": "178"},
        {"symbol": "XYZ", "side": "buy", "filled_at": None, "filled_qty": "0", "filled_avg_price": None},
    ]
    history = PaperTrack.history

    def test_positions_cost_and_weights(self):
        p = fl.site_portfolio(self.orders, self.history, cash=0.09)
        self.assertEqual(p["trade_date"], "2026-12-09")
        self.assertEqual([x["ticker"] for x in p["positions"]], ["NVDA", "COF"])
        self.assertAlmostEqual(p["positions"][0]["cost"], round(76.8373 * 130.144978, 2))
        self.assertAlmostEqual(sum(x["weight"] for x in p["positions"]), 1.0, places=6)
        self.assertAlmostEqual(p["invested"], round(76.8373 * 130.144978 + 56.1797 * 178, 2))

    def test_value_is_the_latest_close_on_its_new_york_date(self):
        p = fl.site_portfolio(self.orders, self.history, cash=0.09)
        self.assertEqual(p["as_of"], "2026-12-14")
        self.assertEqual(p["value"], 94553.25)
        self.assertEqual(p["cash"], 0.09)
        self.assertEqual(p["fees"], 0.0)


if __name__ == "__main__":
    unittest.main()
