"""Live paper-trading demonstration of the FYP model (reports/fyp_final/live/PROTOCOL.md).

Steps
  check                              reproduce the backtest with the live code path (no new data, no broker)
  score  --decision D --workbook X   parse the live LSEG workbook, score the S&P 500 at D, write picks.csv
  plan   --decision D                read the paper account and show the orders that reach the picks (no orders)
  submit --decision D --confirm      send those orders to the Alpaca PAPER account (run this yourself)
  status                             paper account value and positions vs SPY since the first order

Usage: .venv/bin/python tools/paper_trade.py <step> [options]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from lab import fyp_features as ff  # noqa: E402
from lab import fyp_live as fl  # noqa: E402

warnings.simplefilter("ignore")
pd.set_option("display.width", 160)


def out_dir(decision: pd.Timestamp) -> Path:
    d = fl.LIVE_REPORTS / str(decision.date())
    d.mkdir(parents=True, exist_ok=True)
    return d


def log(decision: pd.Timestamp, line: str) -> None:
    p = out_dir(decision) / "LOG.md"
    if not p.exists():
        p.write_text(f"# Live decision {decision.date()}: log\n\n")
    with p.open("a") as f:
        f.write(f"- {pd.Timestamp.now():%Y-%m-%d %H:%M} {line}\n")


def load_research() -> tuple[pd.DataFrame, pd.DataFrame]:
    return pd.read_parquet(fl.PANEL), pd.read_parquet(fl.SCORES)


# ------------------------------------------------------------------------------------------ check
def cmd_check(args) -> None:
    from lab import fyp_models as fm
    from lab import fyp_rq as rq
    t0 = time.time()
    panel, stored = load_research()
    d = pd.Timestamp(args.decision or "2026-08-31")
    rics = sorted(ff.load_membership().query("decision == @d")["ric"])
    print(f"1/3 rebuilding features for {d.date()} with the live code path ({len(rics)} members)...", flush=True)
    rows = fl.decision_features(d, rics, newest_on_tie=False)   # research rule, for exact reproduction
    live = rows[rows.decision == d].set_index("ric")
    ref = panel[panel.decision == d].set_index("ric")
    common = live.index.intersection(ref.index)
    diff = {}
    for c in fl.F2_RAW + [f"r_{c}" for c in fl.F2_RAW]:
        a, b = live.loc[common, c], ref.loc[common, c]
        same_nan = (a.isna() == b.isna()).mean()
        diff[c] = {"max_abs_diff": float(np.nanmax(np.abs(a - b))) if (a.notna() & b.notna()).any() else 0.0,
                   "same_missing_share": float(same_nan)}
    worst = max(v["max_abs_diff"] for v in diff.values())
    print(f"    rows {len(live)} vs panel {len(ref)}, common {len(common)}; worst feature difference {worst:.2e}")

    print("2/3 refitting the five 2026 models and checking them against the stored backtest scores...", flush=True)
    live_rows = rows[rows.decision == d].reset_index(drop=True)
    preds, info = fl.score_with_year_fit(panel, live_rows, d.year, stored)
    for m, v in info["max_abs_diff_vs_stored"].items():
        print(f"    {m:6s} max |refit - stored| = {v:.2e}")

    print("3/3 selecting the top 10 and comparing with the backtest holdings...", flush=True)
    score = fl.ensemble_score(live_rows, preds)
    picks = fl.select_top(live_rows, score, ff.load_tables()["identity"])
    sc = stored.copy()
    sc["ENS"] = fm.ensemble(panel, sc, [f"{m}_F2" for m in fm.MODELS])
    held = rq.topk_holdings(panel, sc["ENS"].reindex(panel.index), fl.K)[d]
    same = sorted(set(picks.ric) & set(held))
    print(picks.to_string(index=False))
    print(f"    live path picks {len(same)}/{fl.K} of the backtest's holdings for {d.date()}")
    res = {"decision": str(d.date()), "rows_live": int(len(live)), "rows_panel": int(len(ref)),
           "worst_feature_abs_diff": worst, "features": diff, "fit": info,
           "picks": list(picks.ric), "backtest_holdings": held, "overlap": len(same),
           "passed": bool(worst < 1e-9 and max(info["max_abs_diff_vs_stored"].values()) < 1e-6 and len(same) == fl.K),
           "seconds": round(time.time() - t0)}
    fl.LIVE_REPORTS.mkdir(parents=True, exist_ok=True)
    (fl.LIVE_REPORTS / "check_results.json").write_text(json.dumps(res, indent=1))
    print(f"{'PASSED' if res['passed'] else 'NOT PASSED'} in {res['seconds']} s -> reports/fyp_final/live/check_results.json")


# ------------------------------------------------------------------------------------------ score
def price_overlap(prices: pd.DataFrame) -> dict:
    """Live closes vs the old snapshot on common dates: codes whose ratio is not ~1 (new splits) are counted."""
    old = ff.load_daily_prices()
    m = prices.merge(old[["ric", "date", "close"]], on=["ric", "date"], suffixes=("", "_old"))
    if m.empty:
        return {"common_rows": 0}
    m["ratio"] = m["close"] / m["close_old"]
    by = m.groupby("ric")["ratio"].agg(["median", "min", "max", "size"])
    moved = by[(by["max"] / by["min"] > 1.01) | ((by["median"] - 1).abs() > 0.01)]
    return {"common_rows": int(len(m)), "codes": int(len(by)), "codes_with_ratio_not_1": int(len(moved)),
            "examples": moved.head(10).round(4).reset_index().to_dict("records")}


def cmd_score(args) -> None:
    d = pd.Timestamp(args.decision)
    wb = Path(args.workbook).expanduser()
    od, store = out_dir(d), fl.LIVE_DATA / str(d.date())
    store.mkdir(parents=True, exist_ok=True)
    print(f"parsing {wb.name}...", flush=True)
    tables, prices, events, problems = fl.parse_live_workbook(wb, d)
    for k, v in tables.items():
        v.to_parquet(store / f"{k}.parquet", index=False)
    prices.to_parquet(store / "prices.parquet", index=False)
    rics, ev = fl.members_at(d, events)
    mem = ff.load_membership()
    base = sorted(mem.loc[mem.decision == fl.BASE_MEMBERSHIP, "ric"])
    print(f"members at {d.date()}: {len(rics)} ({len(ev)} index changes since {fl.BASE_MEMBERSHIP.date()}); "
          f"problems: {len(problems)}", flush=True)

    rows = fl.decision_features(d, rics, tables, prices, base)
    panel, stored = load_research()
    # consistency: September features from the live extract vs the research panel
    a = rows[rows.decision == fl.BASE_MEMBERSHIP].set_index("ric")
    b = panel[panel.decision == fl.BASE_MEMBERSHIP].set_index("ric")
    c = a.index.intersection(b.index)
    cons = pd.DataFrame({f: {"rank_corr": a.loc[c, f].corr(b.loc[c, f], method="spearman"),
                             "live_missing": a.loc[c, f].isna().mean(), "panel_missing": b.loc[c, f].isna().mean()}
                         for f in fl.F2_RAW}).T.round(4)
    cons.to_csv(od / "consistency_sep2026.csv")
    overlap = price_overlap(prices)

    live_rows = rows[rows.decision == d].reset_index(drop=True)
    no_price = live_rows.loc[live_rows["price"].isna(), "ric"].tolist()
    print("fitting the 2026 models and scoring...", flush=True)
    preds, info = fl.score_with_year_fit(panel, live_rows, d.year, stored)
    score = fl.ensemble_score(live_rows, preds)
    picks = fl.select_top(live_rows, score, tables["identity"])
    picks.to_csv(od / "picks.csv", index=False)
    live_rows.assign(score=score.values, **{f"{m}_F2": preds[m].to_numpy() for m in preds}).to_parquet(
        store / "scored_rows.parquet", index=False)        # model scores feed tools/export_fyp_explain.py
    report = {"decision": str(d.date()), "workbook": wb.name, "members": len(rics),
              "index_changes": ev.assign(date=ev.date.astype(str)).to_dict("records"),
              "members_without_price": no_price, "parse_problems": problems, "fit": info,
              "price_overlap": overlap, "sep2026_min_rank_corr": float(cons["rank_corr"].min())}
    (od / "score_report.json").write_text(json.dumps(report, indent=1, default=str))
    log(d, f"scored from {wb.name}: {len(rics)} members, {len(problems)} parse problems, "
           f"refit max diff {max(info['max_abs_diff_vs_stored'].values()):.1e}")
    print(cons.sort_values("rank_corr").head(8).to_string())
    print(f"price overlap: {overlap.get('codes_with_ratio_not_1')} of {overlap.get('codes')} codes moved (splits)")
    print(picks.to_string(index=False))
    print(f"-> {od / 'picks.csv'}")


# ------------------------------------------------------------------------------------ plan/submit
def current_plan(client, decision: pd.Timestamp) -> tuple[pd.DataFrame, dict]:
    picks = pd.read_csv(out_dir(decision) / "picks.csv")
    acct = client.account()
    equity = float(acct["equity"])
    pos = {p["symbol"]: float(p["market_value"]) for p in client.positions()}
    plan = fl.order_plan(dict(zip(picks["symbol"], picks["weight"])), equity, pos)
    return plan, {"equity": equity, "cash": float(acct["cash"]), "status": acct.get("status")}


def cmd_plan(args) -> None:
    from lab.alpaca_paper import PaperClient
    d = pd.Timestamp(args.decision)
    client = PaperClient()
    plan, acct = current_plan(client, d)
    clock = client.clock()
    plan.to_csv(out_dir(d) / "orders_plan.csv", index=False)
    print(f"paper account: equity ${acct['equity']:,.2f}, cash ${acct['cash']:,.2f}, status {acct['status']}; "
          f"market {'OPEN' if clock['is_open'] else 'closed, next open ' + clock['next_open']}")
    print(plan.to_string(index=False))
    print("No orders sent. Best sent while the US market is open (9:30-16:00 New York); outside hours they queue for\n"
          "the open. To send them to the PAPER account, run:\n"
          f"  .venv/bin/python tools/paper_trade.py submit --decision {d.date()} --confirm")


def cmd_submit(args) -> None:
    from lab.alpaca_paper import PaperClient
    d = pd.Timestamp(args.decision)
    if not args.confirm:
        sys.exit("submit needs --confirm (orders go to the Alpaca paper account)")
    client = PaperClient()
    plan, acct = current_plan(client, d)
    is_open = client.clock()["is_open"]
    sent = []
    for r in plan[plan.action != "HOLD"].itertuples():
        cid = f"fyp-{d.date()}-{r.symbol}-{r.action}".lower()
        try:
            if r.action == "SELL_ALL":
                o = client.close_position(r.symbol)
            else:
                side = "sell" if r.action == "SELL" else "buy"
                a = client.asset(r.symbol)
                if not a.get("tradable"):
                    raise RuntimeError(f"{r.symbol} is not tradable on Alpaca")
                if a.get("fractionable"):
                    o = client.market_order(r.symbol, side, cid, notional=r.notional)
                else:
                    bars = client.daily_bars(r.symbol, str((pd.Timestamp.now() - pd.Timedelta(days=10)).date()))
                    qty = int(r.notional // float(bars[-1]["c"])) if bars else 0
                    if qty == 0:
                        raise RuntimeError(f"{r.symbol} not fractionable and ${r.notional} buys no whole share")
                    o = client.market_order(r.symbol, side, cid, qty=qty)
            sent.append({"symbol": r.symbol, "action": r.action, "notional": r.notional, "order_id": o.get("id"),
                         "status": o.get("status"), "submitted_at": o.get("submitted_at")})
            print(f"  {r.action:8s} {r.symbol:6s} ${r.notional:>10,.2f}  -> {o.get('status')}")
        except Exception as e:  # keep going; every outcome is recorded
            sent.append({"symbol": r.symbol, "action": r.action, "notional": r.notional, "error": str(e)})
            print(f"  {r.action:8s} {r.symbol:6s} FAILED: {e}")
        if r.action != "BUY" and is_open:
            time.sleep(1)
    rec = {"decision": str(d.date()), "submitted": str(pd.Timestamp.now()), "equity_before": acct["equity"],
           "market_open": is_open, "orders": sent}
    p = out_dir(d) / "orders_submitted.json"
    prev = json.loads(p.read_text()) if p.exists() else []
    p.write_text(json.dumps(prev + [rec], indent=1))
    ok = sum("error" not in s for s in sent)
    log(d, f"submitted {ok}/{len(sent)} paper orders (market {'open' if is_open else 'closed: queued for the open'})")
    print(f"{ok}/{len(sent)} orders accepted -> {p}")


# ----------------------------------------------------------------------------------------- status
def cmd_status(args) -> None:
    from lab.alpaca_paper import PaperClient
    client = PaperClient()
    acct = client.account()
    pos = pd.DataFrame(client.positions())
    print(f"paper equity ${float(acct['equity']):,.2f}  cash ${float(acct['cash']):,.2f}")
    if len(pos):
        pos = pos[["symbol", "qty", "avg_entry_price", "current_price", "market_value", "unrealized_plpc"]]
        print(pos.to_string(index=False))
    fills = [o for o in client.orders("closed") if o.get("filled_at")]
    if not fills:
        print("no filled orders yet")
        return
    start = min(pd.Timestamp(o["filled_at"]) for o in fills).tz_convert("America/New_York").normalize()
    h = client.portfolio_history("3M", "1D")
    eq = pd.Series(h["equity"], index=pd.to_datetime(h["timestamp"], unit="s").normalize(), dtype=float)
    eq = eq[(eq.index >= start.tz_localize(None)) & (eq > 0)]
    spy = pd.DataFrame(client.daily_bars("SPY", str(start.date())))
    spy = pd.Series(spy["c"].to_numpy(float), index=pd.to_datetime(spy["t"]).dt.tz_localize(None).dt.normalize())
    track = pd.DataFrame({"portfolio": eq / eq.iloc[0], "SPY": spy / spy.iloc[0]}).dropna()
    fl.LIVE_REPORTS.mkdir(parents=True, exist_ok=True)
    track.to_csv(fl.LIVE_REPORTS / "track.csv")
    print(track.tail(10).round(4).to_string())
    last = track.iloc[-1] - 1
    print(f"since {start.date()}: portfolio {last['portfolio']:+.2%}, SPY {last['SPY']:+.2%} (price return; "
          "a few weeks is not evidence)")


# -------------------------------------------------------------------------------------- roundtrip
def fake_live_workbook(d: pd.Timestamp, path: Path) -> list[str]:
    """Write a live workbook for past decision d from the local tables, in LSEG's layout and header text."""
    from openpyxl import Workbook
    sys.path.insert(0, str(ROOT / "reports/lseg_data_request"))
    import build_live_workbook as blw
    w = blw.windows(d)
    start = lambda key: pd.Timestamp(w[key].split("SDate=")[1].split()[0])
    t = ff.load_tables()
    members = sorted(ff.load_membership().query("decision == @d")["ric"])
    rics = blw.data_rics(members)
    wb = Workbook(write_only=True)

    def sheet(name, header, rows):
        ws = wb.create_sheet(name)
        ws.append(["Updated at 00:00:00"] + header)
        for r in rows:
            ws.append(list(r))

    def win(df, col, key):
        return df[df["ric"].isin(rics) & (df[col] >= start(key)) & (df[col] <= d)]

    sheet("L1JL", ["Date", "Constituent RIC", "Constituent Name", "Change"], [])
    ix = t["index_tr"]
    ix = ix[ix.ric.isin([".SPXTR"]) & ix.date.between(start("IDX"), d)]
    sheet("L2IDX", ["Date", "Price Close"], ix[["ric", "date", "close"]].itertuples(index=False))
    px = win(ff.load_daily_prices(), "date", "PX").sort_values(["ric", "date"])
    sheet("L3PX_b01", ["Price Close", "Date", "Accumulated Volume", "Company Market Capitalization"],
          px[["ric", "close", "date", "volume", "cap"]].astype(object).where(px[["ric", "close", "date", "volume", "cap"]].notna(), None).itertuples(index=False))
    trm = win(t["tr_monthly"], "month", "TRM")
    sheet("L4TRM_b01", ["Date", "Total Return"], trm[["ric", "date", "tr_pct"]].itertuples(index=False))
    dv = t["dividends"]
    dv = dv[dv.ric.isin(rics) & dv.ex_date.between(start("DIV"), d)]
    sheet("L5DIV_b01", ["Dividend Ex Date", "Adjusted Gross Dividend Amount", "Gross Dividend Amount"],
          dv[["ric", "ex_date", "div_adj", "div_gross"]].itertuples(index=False))
    months = pd.period_range(end=d.to_period("M"), periods=fl.GRID_MONTHS, freq="M").to_timestamp(how="end").normalize()
    for name, table, cols in [
        ("L6CONS_b01", "cons_fy1", {"eps1_mean": "Earnings Per Share - Mean", "eps1_n": "Earnings Per Share - Number of Estimates",
                                    "eps1_sd": "Earnings Per Share - Standard Deviation", "eps1_hi": "Earnings Per Share - High",
                                    "eps1_lo": "Earnings Per Share - Low", "rev1_mean": "Revenue - Mean"}),
        ("L7FY2_b01", "cons_fy2", {"eps2_mean": "Earnings Per Share - Mean", "eps2_n": "Earnings Per Share - Number of Estimates",
                                   "rev2_mean": "Revenue - Mean"}),
        ("L8LTG_b01", "analyst", {"ltg": "Long Term Growth - Mean", "rec_mean": "Recommendation - Mean (1-5)",
                                  "pt_mean": "Price Target - Mean"})]:
        g = t[table].set_index(["ric", "month"])
        rows = []
        for r in rics:
            have = [m for m in months if (r, m) in g.index]
            if not have:
                rows.append([r, None] + [None] * len(cols))
                continue
            for m in months:
                v = g.loc[(r, m)] if (r, m) in g.index else None
                rows.append([r, None if v is None else v["last_change"]]
                            + [None if v is None or pd.isna(v[c]) else float(v[c]) for c in cols])
        sheet(name, ["Date"] + list(cols.values()), rows)
    ea = t["earnings_q"]
    ea = ea[ea.ric.isin(rics) & ea.report_date.between(start("EARN"), d)]
    sheet("L9EARN_b01", ["Date", "Earnings Per Share - Actual", "Report Date", "Revenue - Actual"],
          ea.assign(dt=ea.report_date)[["ric", "dt", "eps_act", "report_date", "rev_act"]].astype(object)
          .where(lambda x: x.notna(), None).itertuples(index=False))
    fq = t["fund_q"]
    fq = fq[fq.ric.isin(rics) & (fq.period_end >= start("FUND")) & (fq.period_end <= d)].sort_values(["ric", "period_end"])
    fq = fq.astype(object).where(fq.notna(), None)
    keys = ["Original Announcement Date Time", "Period End Date"]
    trio = {"L10A_b01": {"total_assets": "Total Assets", "common_equity": "Common Equity - Total", "debt": "Debt - Total",
                         "cash": "Cash & Short Term Investments - Total", "cur_assets": "Total Current Assets",
                         "cur_liab": "Total Current Liabilities"},
            "L10B_b01": {"revenue": "Revenue from Business Activities - Total",
                         "gross_profit": "Gross Profit - Industrials/Property - Total",
                         "op_profit": "Operating Profit before Non-Recurring Income/Expense",
                         "sga": "Selling General & Administrative Expenses - Total",
                         "cfo": "Net Cash Flow from Operating Activities", "capex": "Capital Expenditures - Total"},
            "L10C_b01": {"net_income": "Net Income after Minority Interest", "ni_common": "Income Available to Common Shares"}}
    for name, cols in trio.items():
        sheet(name, keys + list(cols.values()), fq[["ric", "ann", "period_end"] + list(cols)].itertuples(index=False))
    wb.save(path)
    return members


def cmd_roundtrip(args) -> None:
    """Parser test: fake live workbook for a past decision -> parse -> features and picks vs the research panel."""
    d = pd.Timestamp(args.decision or "2026-08-31")
    path = fl.LIVE_DATA / f"_roundtrip_{d.date()}.xlsx"
    path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rics = fake_live_workbook(d, path)
    print(f"wrote fake workbook ({len(rics)} members) in {time.time() - t0:.0f} s; parsing...", flush=True)
    tables, prices, events, problems = fl.parse_live_workbook(path, d)
    members, _ = fl.members_at(d, events, base=set(rics))
    rows = fl.decision_features(d, members, tables, prices)
    panel, stored = load_research()
    a = rows[rows.decision == d].set_index("ric")
    b = panel[panel.decision == d].set_index("ric")
    c = a.index.intersection(b.index)
    res = {}
    for f in fl.F2_RAW:
        x, y = a.loc[c, f], b.loc[c, f]
        both = x.notna() & y.notna()
        res[f] = {"equal_share": float(((x - y).abs() < 1e-9)[both].mean()) if both.any() else 1.0,
                  "live_missing": int(x.isna().sum()), "panel_missing": int(y.isna().sum())}
    res = pd.DataFrame(res).T
    bad = res[(res.equal_share < 1) | (res.live_missing != res.panel_missing)]
    print(bad.to_string() if len(bad) else f"all {len(res)} F2 features identical for {len(c)} stocks")
    live_rows = rows[rows.decision == d].reset_index(drop=True)
    preds, info = fl.score_with_year_fit(panel, live_rows, d.year, stored)
    picks = fl.select_top(live_rows, fl.ensemble_score(live_rows, preds), tables["identity"])
    ref = json.loads((fl.LIVE_REPORTS / "check_results.json").read_text())["backtest_holdings"]
    print(f"problems: {problems}; picks matching backtest: {len(set(picks.ric) & set(ref))}/{fl.K}; "
          f"{time.time() - t0:.0f} s")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="step", required=True)
    c = sub.add_parser("check")
    c.add_argument("--decision")
    s = sub.add_parser("score")
    s.add_argument("--decision", required=True)
    s.add_argument("--workbook", required=True)
    for name in ("plan", "submit"):
        p = sub.add_parser(name)
        p.add_argument("--decision", required=True)
        if name == "submit":
            p.add_argument("--confirm", action="store_true")
    sub.add_parser("status")
    rt = sub.add_parser("roundtrip")
    rt.add_argument("--decision")
    args = ap.parse_args()
    {"check": cmd_check, "score": cmd_score, "plan": cmd_plan, "submit": cmd_submit, "status": cmd_status,
     "roundtrip": cmd_roundtrip}[args.step](args)


if __name__ == "__main__":
    main()
