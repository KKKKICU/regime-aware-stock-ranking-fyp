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


if __name__ == "__main__":
    unittest.main()
