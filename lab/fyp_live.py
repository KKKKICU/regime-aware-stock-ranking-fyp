"""Live scoring for the paper-trading demonstration (reports/fyp_final/live/PROTOCOL.md).

The model is the Protocol 2 base, unchanged: feature set F2, the five default models of `fyp_models`, their
percentile ranks averaged, then the top 10 companies at 10% each.

Ranking needs no real-time data. The strategy decides once a month, at the month-end close, so the inputs are one
LSEG extract per decision. Features come from `fyp_features.build_panel`, the same code that built the research
panel. Scores come from the January walk-forward fit of the decision's year.

Vendor data stay local. Parsed tables go to data/lseg/live/ (git-ignored). Only the picks (tickers, scores,
weights) are written to reports/.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from lab import fyp_features as ff
from lab import fyp_models as fm
from lab import lseg_ingest as li

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data/lseg/phase_abd/model_panel.parquet"
SCORES = ROOT / "reports/fyp_final/dev/scores_rq1.parquet"
LIVE_DATA = ROOT / "data/lseg/live"            # git-ignored: parsed vendor tables
LIVE_REPORTS = ROOT / "reports/fyp_final/live"
BASE_MEMBERSHIP = pd.Timestamp("2026-09-30")   # last month of historical_coverage run3
F2 = fm.SETS["F2"]
F2_RAW = [c[2:] for c in F2]
K = 10
LIVE_SHEET = re.compile(r"^L\d")
GRID_MONTHS = 6                                # monthly snapshot sheets hold the 6 month-ends up to the decision


# ------------------------------------------------------------------------------- workbook parsing
def _has(df: pd.DataFrame | None, cols: list[str]) -> bool:
    return df is not None and len(df) > 0 and all(c in df.columns for c in cols)


def _sheets_with(sheets: dict, prefix: str, cols: list[str], problems: list[str]) -> pd.DataFrame:
    """Rows of every sheet of a request (all batches and joiners) that came back with the expected columns."""
    parts = []
    for name in sorted(k for k in sheets if k.split("_")[0] == prefix):
        if _has(sheets[name], cols):
            parts.append(sheets[name])
        else:
            problems.append(f"{name}: missing or unexpected columns, skipped")
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["ric"] + cols)


def _pick(df: pd.DataFrame, *options: str) -> str:
    """First column whose lower-case name contains one of the options, tried in order (LSEG header text varies)."""
    for n in options:
        for c in df.columns:
            if n in str(c).lower():
                return c
    raise KeyError(f"no column matching {options} in {list(df.columns)}")


def change_log(jl: pd.DataFrame) -> pd.DataFrame:
    """Joiner/leaver rows (columns by position: index, date, constituent RIC, name, change)."""
    if jl is None or jl.shape[1] < 5 or len(jl) == 0:
        return pd.DataFrame(columns=["date", "ric", "name", "change"])
    e = pd.DataFrame({"date": li._date(jl.iloc[:, 1]), "ric": jl.iloc[:, 2], "name": jl.iloc[:, 3],
                      "change": jl.iloc[:, 4]})
    return e[e["change"].isin(["Joiner", "Leaver"]) & e["date"].notna()].reset_index(drop=True)


def parse_live_workbook(path: Path, decision: pd.Timestamp, first: pd.Timestamp | None = None
                        ) -> tuple[dict, pd.DataFrame, pd.DataFrame, list[str]]:
    """(tables for build_panel, daily prices, change log, problems) from one live workbook.

    `first` is the earliest month-end the workbook scores (a multi-month update workbook); None means one month."""
    sheets = li.read_workbook(path, pattern=LIVE_SHEET)
    problems: list[str] = []
    old = ff.load_tables()
    t: dict[str, pd.DataFrame] = {}

    ix = sheets.get("L2IDX")
    if not _has(ix, ["Date", "Price Close"]):
        raise ValueError("L2IDX (index prices) is missing: it is required")
    t["index_tr"] = (pd.DataFrame({"ric": ix["ric"], "date": li._date(ix["Date"]), "close": li._num(ix["Price Close"])})
                     .dropna().drop_duplicates(["ric", "date"]).sort_values(["ric", "date"]).reset_index(drop=True))

    px = pd.concat([v for k, v in sheets.items() if k.startswith("L3PX_") and len(v) and v.shape[1] >= 5],
                   ignore_index=True)
    prices = pd.DataFrame({"ric": px["ric"], "date": li._date(px[_pick(px, "date")]),
                           "close": li._num(px[_pick(px, "close")]), "volume": li._num(px[_pick(px, "volume")]),
                           "cap": li._num(px[_pick(px, "capital", "market cap", "mkt cap")])})
    prices = prices.dropna(subset=["date", "close"]).drop_duplicates(["ric", "date"]).reset_index(drop=True)

    trm = _sheets_with(sheets, "L4TRM", ["Date", "Total Return"], problems)
    trm = pd.DataFrame({"ric": trm["ric"], "date": li._date(trm["Date"]), "tr_pct": li._num(trm["Total Return"])}).dropna()
    trm["month"] = trm["date"].dt.to_period("M").dt.to_timestamp(how="end").dt.normalize()
    t["tr_monthly"] = trm.drop_duplicates(["ric", "month"]).reset_index(drop=True)

    dv = _sheets_with(sheets, "L5DIV", ["Dividend Ex Date", "Adjusted Gross Dividend Amount"], problems)
    t["dividends"] = (pd.DataFrame({"ric": dv["ric"], "ex_date": li._date(dv["Dividend Ex Date"]),
                                    "div_adj": li._num(dv["Adjusted Gross Dividend Amount"]),
                                    "div_gross": li._num(dv.get("Gross Dividend Amount", np.nan))})
                      .dropna(subset=["ex_date"]).reset_index(drop=True))

    first = decision if first is None else first
    start = (first.to_period("M") - (GRID_MONTHS - 1)).strftime("%Y-%m")
    n_grid = GRID_MONTHS + (decision.to_period("M") - first.to_period("M")).n
    cons_cols = {"Earnings Per Share - Mean": "eps1_mean", "Earnings Per Share - Number of Estimates": "eps1_n",
                 "Earnings Per Share - Standard Deviation": "eps1_sd", "Earnings Per Share - High": "eps1_hi",
                 "Earnings Per Share - Low": "eps1_lo", "Revenue - Mean": "rev1_mean"}
    fy2_cols = {"Earnings Per Share - Mean": "eps2_mean", "Earnings Per Share - Number of Estimates": "eps2_n",
                "Revenue - Mean": "rev2_mean"}
    an_cols = {"Long Term Growth - Mean": "ltg", "Recommendation - Mean (1-5)": "rec_mean",
               "Price Target - Mean": "pt_mean"}
    for name, prefix, cols in [("cons_fy1", "L6CONS", cons_cols), ("cons_fy2", "L7FY2", fy2_cols),
                               ("analyst", "L8LTG", an_cols)]:
        raw = _sheets_with(sheets, prefix, ["Date"] + list(cols), problems)
        t[name] = li.monthly_grid(raw, start, n_grid, cols)
        t[name].attrs = {}

    ea = _sheets_with(sheets, "L9EARN", ["Report Date", "Earnings Per Share - Actual"], problems)
    t["earnings_q"] = (pd.DataFrame({"ric": ea["ric"], "report_date": li._date(ea["Report Date"]),
                                     "eps_act": li._num(ea["Earnings Per Share - Actual"]),
                                     "rev_act": li._num(ea.get("Revenue - Actual", np.nan))})
                       .dropna(subset=["report_date"]).drop_duplicates().reset_index(drop=True))

    # statements: the three sheets of a batch are the same rows in the same order; keep complete batches only
    keys = ["Original Announcement Date Time", "Period End Date"]
    fs = {k: v for k, v in sheets.items() if k.split("_")[0] in ("L10A", "L10B", "L10C")}
    good = {}
    for b in sorted({k.split("_")[1] for k in fs}):
        trio = [fs.get(f"{p}_{b}") for p in ("L10A", "L10B", "L10C")]
        if all(_has(x, keys) for x in trio) and len({len(x) for x in trio}) == 1:
            good.update({f"{p}_{b}": x for p, x in zip(("L10A", "L10B", "L10C"), trio)})
        else:
            problems.append(f"statements batch {b}: incomplete, skipped")
    t["fund_q"] = li.fundamentals(good, ("L10A", "L10B", "L10C"))

    idn = old["identity"]
    jid = sheets.get("LJID_jn")
    if _has(jid, ["Organization PermID"]):
        new = jid.rename(columns={
            "GICS Sector Name": "gics_sector", "GICS Industry Group Name": "gics_group",
            "TRBC Economic Sector Name": "trbc_sector", "TRBC Industry Group Name": "trbc_group",
            "Company Common Name": "name", "Ticker Symbol": "ticker", "Exchange Name": "exchange",
            "Organization PermID": "permid"})
        new = new[~new["ric"].isin(idn["ric"])].assign(permid=lambda x: x["permid"].astype(str), is_probe_code=False)
        idn = pd.concat([idn, new[[c for c in idn.columns if c in new.columns]]], ignore_index=True)
    t["identity"] = idn
    t["short_interest"] = old["short_interest"]     # only feeds the excluded si_ratio feature
    return t, prices, change_log(sheets.get("L1JL")), problems


# ------------------------------------------------------------------------------------ membership
def members_at(decision: pd.Timestamp, events: pd.DataFrame, base: set[str] | None = None) -> tuple[list[str], pd.DataFrame]:
    """S&P 500 members at the decision: run3 list at BASE_MEMBERSHIP, then joiners/leavers dated after it."""
    if base is None:
        mem = ff.load_membership()
        base = set(mem.loc[mem["decision"] == BASE_MEMBERSHIP, "ric"])
    cur = set(base)
    ev = events[(events["date"] > BASE_MEMBERSHIP) & (events["date"] <= decision)].sort_values("date")
    for r in ev.itertuples():
        (cur.add if r.change == "Joiner" else cur.discard)(r.ric)
    return sorted(cur), ev


# -------------------------------------------------------------------------------------- features
def decision_features(decision: pd.Timestamp, rics: list[str], tables: dict | None = None,
                      prices: pd.DataFrame | None = None, base: list[str] | None = None,
                      newest_on_tie: bool = True) -> pd.DataFrame:
    """Panel rows (raw features + r_ ranks) for one decision and the two month-ends before it.

    build_panel creates its label columns only when some decision has a following one, so the two earlier month-ends
    are included. They also give the consistency check against the research panel. Ranks are computed per decision.
    Same-day statement ties go to the newer period (PROTOCOL.md); `newest_on_tie=False` reproduces the research panel.
    """
    prior = [(decision.to_period("M") - j).to_timestamp(how="end").normalize() for j in (2, 1)]
    mem = pd.concat([pd.DataFrame({"decision": d, "ric": base or rics}) for d in prior]
                    + [pd.DataFrame({"decision": decision, "ric": rics})], ignore_index=True)
    panel = ff.build_panel(tables=tables, prices=prices, members=mem, newest_on_tie=newest_on_tie)
    return panel.join(ff.rank_transform(panel, F2_RAW))


# ----------------------------------------------------------------------------------------- models
def first_test_decision(panel: pd.DataFrame, year: int) -> pd.Timestamp:
    d = panel.loc[panel["decision"].between(fm.FIRST_TEST, fm.LAST_TEST) & (panel["decision"].dt.year == year), "decision"]
    if d.empty:
        raise NotImplementedError(f"no walk-forward fit for {year}: the research panel has no labels up to that January")
    return d.min()


def score_with_year_fit(panel: pd.DataFrame, live: pd.DataFrame, year: int,
                        stored: pd.DataFrame | None = None) -> tuple[pd.DataFrame, dict]:
    """Fit the five models exactly as walk_forward does for `year`, score the live rows, and check reproduction.

    One fit predicts both the year's backtest rows and the live rows, so the live scores come from the very fit
    whose backtest scores are compared with the stored ones.
    """
    first = first_test_decision(panel, year)
    tr = fm.train_rows(panel, first)
    bt = panel[panel["decision"].between(fm.FIRST_TEST, fm.LAST_TEST) & (panel["decision"].dt.year == year)]
    te = pd.concat([bt[F2], live[F2]], ignore_index=True)
    preds, repro = {}, {}
    for m in fm.MODELS:
        p, _ = fm._fit_predict(m, fm.DEFAULTS[m], tr, te, F2)
        preds[m] = pd.Series(p[len(bt):], index=live.index)
        if stored is not None:
            ref = stored.loc[bt.index, f"{m}_F2"].to_numpy()
            repro[m] = float(np.nanmax(np.abs(p[: len(bt)] - ref)))
    info = {"year": year, "first_test_decision": str(first.date()), "train_rows": int(len(tr)),
            "train_last_decision": str(tr["decision"].max().date()), "max_abs_diff_vs_stored": repro}
    return pd.DataFrame(preds), info


def ensemble_score(rows: pd.DataFrame, preds: pd.DataFrame) -> pd.Series:
    """Average of the models' percentile ranks within each decision (fyp_models.ensemble)."""
    return fm.ensemble(rows, preds.rename(columns=lambda m: f"{m}_F2"), [f"{m}_F2" for m in fm.MODELS])


def select_top(rows: pd.DataFrame, score: pd.Series, identity: pd.DataFrame, k: int = K) -> pd.DataFrame:
    """Highest-scored share class per company, top k with a price at the decision, equal weight."""
    s = fm.one_class_per_company(rows, score)
    d = rows.assign(score=s).dropna(subset=["score", "price"])
    top = d.nlargest(k, "score")
    ident = identity.drop_duplicates("ric").set_index("ric")
    return pd.DataFrame({
        "rank": range(1, len(top) + 1), "ric": top["ric"].to_numpy(),
        "symbol": [alpaca_symbol(ident["ticker"].get(r, r.split(".")[0])) for r in top["ric"]],
        "name": [ident["name"].get(r, "") for r in top["ric"]], "sector": top["sector"].to_numpy(),
        "score": top["score"].round(4).to_numpy(), "weight": 1.0 / k})


# ---------------------------------------------------------------------------------------- orders
def alpaca_symbol(ticker: str) -> str:
    """LSEG ticker to Alpaca symbol: share-class suffix after a space becomes a dot ("BRK B" -> "BRK.B")."""
    return re.sub(r"\s+", ".", str(ticker).strip()).upper()


def order_plan(weights: dict[str, float], equity: float, positions: dict[str, float], min_trade: float = 1.0) -> pd.DataFrame:
    """Orders that move current market values to weight x equity. Sells come first, then buys.

    Buys are rounded down to the cent, so the total never exceeds equity. Trades under `min_trade` dollars are skipped
    (the broker's minimum order is $1).
    """
    rows = []
    for sym in sorted(set(weights) | set(positions)):
        cur = float(positions.get(sym, 0.0))
        tgt = float(weights.get(sym, 0.0)) * equity
        delta = tgt - cur
        if tgt == 0 and cur > 0:
            action = "SELL_ALL"
        elif delta <= -min_trade:
            action = "SELL"
        elif delta >= min_trade:
            action = "BUY"
        else:
            action = "HOLD"
        notional = np.floor(abs(delta) * 100) / 100 if action == "BUY" else round(abs(delta), 2)
        rows.append({"symbol": sym, "current_value": round(cur, 2), "target_value": round(tgt, 2),
                     "action": action, "notional": notional if action != "HOLD" else 0.0})
    order = {"SELL_ALL": 0, "SELL": 1, "BUY": 2, "HOLD": 3}
    out = pd.DataFrame(rows, columns=["symbol", "current_value", "target_value", "action", "notional"])
    return out.sort_values(["action", "symbol"], key=lambda s: s.map(order) if s.name == "action" else s).reset_index(drop=True)


NY = "America/New_York"


def paper_track(history: dict, spy_bars: list[dict], first_fill: pd.Timestamp) -> pd.DataFrame:
    """Paper account value and SPY, both 1.0 at the last close before the first fill, indexed by New York date.

    Alpaca stamps each daily account value at 8 pm New York time, which is the next calendar day in UTC, so the
    timestamps are converted to New York time before taking the date. SPY bars are dated the same way."""
    eq = pd.Series(history["equity"], dtype=float,
                   index=pd.to_datetime(history["timestamp"], unit="s", utc=True).tz_convert(NY).tz_localize(None).normalize())
    eq = eq[eq > 0]
    fill_day = pd.Timestamp(first_fill).tz_convert(NY).tz_localize(None).normalize()
    before = eq.index[eq.index < fill_day]
    eq = eq[eq.index >= (before.max() if len(before) else fill_day)]
    spy = pd.Series([float(b["c"]) for b in spy_bars],
                    index=pd.to_datetime([b["t"] for b in spy_bars], utc=True).tz_convert(NY).tz_localize(None).normalize())
    track = pd.DataFrame({"portfolio": eq, "SPY": spy}).dropna()
    return track / track.iloc[0]


def site_portfolio(orders: list[dict], history: dict, cash: float, fees: float = 0.0) -> dict:
    """The public website's portfolio block: the first decision's buy fills and the latest closing account value.

    Prices and shares come from the broker's fills, never from LSEG, so the block is safe to publish."""
    buys = [o for o in orders if o.get("side") == "buy" and o.get("filled_at") and float(o.get("filled_qty") or 0) > 0]
    if not buys:
        raise ValueError("no filled buy orders")
    first = min(pd.Timestamp(o["filled_at"]) for o in buys).tz_convert(NY)
    day = [o for o in buys if pd.Timestamp(o["filled_at"]).tz_convert(NY).date() == first.date()]
    rows = {}
    for o in day:
        q, px = float(o["filled_qty"]), float(o["filled_avg_price"])
        r = rows.setdefault(o["symbol"], [0.0, 0.0])
        r[0] += q
        r[1] += q * px
    invested = sum(c for _, c in rows.values())
    positions = [{"ticker": s, "qty": round(q, 6), "price": round(c / q, 4), "cost": round(c, 2), "weight": c / invested}
                 for s, (q, c) in rows.items()]
    eq = pd.Series(history["equity"], dtype=float,
                   index=pd.to_datetime(history["timestamp"], unit="s", utc=True).tz_convert(NY).tz_localize(None).normalize())
    eq = eq[eq > 0]
    return {"trade_date": str(first.date()), "as_of": str(eq.index[-1].date()), "value": round(float(eq.iloc[-1]), 2),
            "positions": positions, "invested": round(invested, 2), "cash": round(float(cash), 2), "fees": round(fees, 2)}
