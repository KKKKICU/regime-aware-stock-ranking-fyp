"""Point-in-time feature panel for monthly S&P 500 stock ranking (Phase A/B/D LSEG data).

One row per (month-end decision, member stock). Features use only information available at the
decision close. The label is the stock's total return from the close of the first session after
the decision to the close of the first session after the next decision (one-day execution lag).

Timing rules (each covered by tests/test_fyp_pipeline.py)
- Prices and dividends: closes on or before the decision session.
- Fundamentals and reported earnings: usable when announcement date < decision date. A filing
  dated on the decision day is not usable (it may arrive after the close). Rows with no
  announcement date are assumed available 90 days after period end. Rows announced before their
  own period end are impossible and dropped.
- Analyst consensus / recommendations / targets: the month-end snapshot of the decision month.
- Short interest: the previous month-end's value (it is published about two weeks later).
- Index membership: point-in-time list at the decision (historical_coverage run3).

Same-company codes: some companies changed exchange, so their history sits under another RIC with
the same LSEG PermID (e.g. CPB.N / CPB.OQ). A member RIC's missing data are filled from these
sibling codes, own code first. Fundamentals are company-level and keyed by PermID.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/lseg/phase_abd"
STAGING = ROOT / "data/lseg/snapshots/66d5c0c2d8af723b0ad2/staging.sqlite"
ELIGIBILITY = ROOT / "reports/historical_coverage/run3/security_month_eligibility.csv"
TERMINAL_GAP = 5          # sessions between last close and exit that mark a terminal exit
STALE_FUND_DAYS = 270     # a quarterly statement older than this (period end) is not used
STALE_EARN_DAYS = 200
NO_ANN_LAG_DAYS = 90

PRICE_FEATURES = ["mom12_1", "mom6_1", "mom1", "vol63", "down63", "mdd252", "beta126", "idio126",
                  "hi52", "logcap", "logdvol", "max21"]
FUND_FEATURES = ["bm", "ep", "sp", "cfp", "roa", "roe", "gpa", "opm", "accruals", "agr", "sgr",
                 "lev", "capex_ta", "cash_ta", "curr", "eps_chg"]
ANALYST_FEATURES = ["fy1_ep", "rev3_eps", "rev3_rev", "disp", "log_nest", "fy2_g", "rec_mean",
                    "rec_chg3", "tp_up", "ltg"]
REGIME_FEATURES = ["spx_trend", "mkt_vol63"]
RUN1_REVISIONS = ["rev3_eps_v1", "rev3_rev_v1"]  # run1 analyst revisions, before the fiscal-year-roll fix
EXPLORATORY_ONLY = ["si_ratio"]   # short interest: missing for delisted stocks -> leaks the future


# ------------------------------------------------------------------------------------- inputs
def load_tables(data: Path = DATA) -> dict[str, pd.DataFrame]:
    return {p.stem: pd.read_parquet(p) for p in sorted(data.glob("*.parquet")) if not p.stem.startswith(("_", "model_panel"))}


def load_membership(market: str = "sp500") -> pd.DataFrame:
    e = pd.read_csv(ELIGIBILITY, usecols=["market", "decision", "ric", "observed_member", "membership_uncertain"],
                    low_memory=False)
    e = e[(e.market == market) & e.observed_member.astype(bool) & ~e.membership_uncertain.astype(bool)]
    out = e[["decision", "ric"]].drop_duplicates().copy()
    out["decision"] = pd.to_datetime(out["decision"])
    return out.sort_values(["decision", "ric"]).reset_index(drop=True)


def load_daily_prices() -> pd.DataFrame:
    con = sqlite3.connect(STAGING)
    p = pd.read_sql("select ric, date, close, volume, capitalization as cap from prices", con)
    con.close()
    p = p.dropna(subset=["close"]).drop_duplicates(["ric", "date"])
    p["date"] = pd.to_datetime(p["date"])
    return p


def sibling_map(identity: pd.DataFrame) -> tuple[dict, dict]:
    ric2perm = dict(zip(identity["ric"], identity["permid"]))
    perm2rics: dict[str, list[str]] = {}
    for r, p in ric2perm.items():
        perm2rics.setdefault(p, []).append(r)
    return ric2perm, perm2rics


def stitch(wide: pd.DataFrame, rics: list[str], ric2perm: dict, perm2rics: dict) -> pd.DataFrame:
    """Column per member RIC: own values first, gaps filled from same-PermID sibling codes."""
    cols = {}
    for r in rics:
        s = wide[r] if r in wide.columns else pd.Series(np.nan, index=wide.index)
        for sib in perm2rics.get(ric2perm.get(r), []):
            if sib != r and sib in wide.columns:
                s = s.combine_first(wide[sib])
        cols[r] = s
    return pd.DataFrame(cols, index=wide.index)


def total_return_index(close: pd.DataFrame, divs: pd.DataFrame) -> pd.DataFrame:
    """Daily total-return index: g_t = (P_t + D_t) / P_{t-1}, dividends on their ex-date session."""
    sess = close.index
    d = divs.copy()
    d["pos"] = sess.searchsorted(d["ex_date"], side="left")
    d = d[(d["pos"] < len(sess)) & d["ric"].isin(close.columns)]
    d["date"] = sess[d["pos"].to_numpy()]
    D = d.groupby(["date", "ric"])["div_adj"].sum().unstack().reindex(index=sess, columns=close.columns).fillna(0)
    prev = close.ffill().shift(1)
    g = (close + D) / prev
    g = g.where(close.notna())
    tri = g.fillna(1.0).cumprod().where(close.notna())
    first = close.notna().cumsum() > 0
    return tri.where(first)


def member_dividends(divs: pd.DataFrame, rics: list[str], ric2perm: dict, perm2rics: dict) -> pd.DataFrame:
    """Own dividends; if a code has none, use the first same-company code that has some."""
    have = set(divs["ric"])
    parts = []
    for r in rics:
        src = r if r in have else next((s for s in perm2rics.get(ric2perm.get(r), []) if s in have), None)
        if src is not None:
            parts.append(divs[divs["ric"] == src].assign(ric=r))
    return pd.concat(parts, ignore_index=True) if parts else divs.iloc[:0]


# ---------------------------------------------------------------------------- price features
def daily_features(close: pd.DataFrame, cap: pd.DataFrame, dvol: pd.DataFrame, mkt: pd.Series, i: int,
                   rics: list[str]) -> pd.DataFrame:
    """Risk/technical features at session i from closes up to and including i."""
    c = close[rics].iloc[max(0, i - 252): i + 1]
    m = mkt.iloc[max(0, i - 252): i + 1]
    ok = (c.notna().sum() >= 200) & c.iloc[-1].notna()
    c = c.loc[:, ok].ffill()
    out = pd.DataFrame(index=pd.Index(rics, name="ric"))
    if c.shape[1] == 0:
        return out.assign(**{k: np.nan for k in ["vol63", "down63", "mdd252", "beta126", "idio126", "hi52",
                                                 "logcap", "logdvol", "max21", "price", "cap"]})
    r = c.pct_change().iloc[1:]
    mr = m.pct_change().iloc[1:]
    r63 = r.iloc[-63:]
    f = pd.DataFrame(index=c.columns)
    f["vol63"] = r63.std()
    f["down63"] = np.sqrt((r63.clip(upper=0) ** 2).mean())
    f["mdd252"] = (c / c.cummax() - 1).min()
    r126, m126 = r.iloc[-126:], mr.iloc[-126:]
    mv = m126.var()
    beta = r126.apply(lambda s: s.cov(m126)) / mv
    f["beta126"] = beta
    f["idio126"] = np.sqrt((r126.var() - beta ** 2 * mv).clip(lower=0))
    f["hi52"] = c.iloc[-1] / c.max()
    f["max21"] = r.iloc[-21:].max()
    capi = cap[c.columns].iloc[max(0, i - 5): i + 1].ffill().iloc[-1]
    f["cap"] = capi.where(capi > 0)
    f["logcap"] = np.log(f["cap"])
    f["logdvol"] = np.log(dvol[c.columns].iloc[max(0, i - 62): i + 1].mean().where(lambda s: s > 0))
    f["price"] = c.iloc[-1]
    return out.join(f)


def momentum_features(trm: pd.DataFrame, keys: pd.DataFrame) -> pd.DataFrame:
    """12-1, 6-1 and 1-month momentum from monthly total returns (key: 'src' code, month end)."""
    w = trm.pivot_table(index="month", columns="src", values="tr_pct", aggfunc="first").sort_index() / 100
    lg = np.log1p(w)
    s11 = lg.shift(1).rolling(11, min_periods=11).sum()   # months m-11 .. m-1
    s5 = lg.shift(1).rolling(5, min_periods=5).sum()      # months m-5 .. m-1
    stack = lambda x, n: x.stack().rename(n)
    mom = pd.concat([stack(np.expm1(s11), "mom12_1"), stack(np.expm1(s5), "mom6_1"), stack(w, "mom1")], axis=1)
    mom.index.names = ["month", "src"]
    return keys.merge(mom.reset_index(), on=["month", "src"], how="left")[["mom12_1", "mom6_1", "mom1"]]


# ----------------------------------------------------------------------------- fundamentals
FLOWS = ["revenue", "gross_profit", "op_profit", "sga", "cfo", "capex", "net_income"]


def ttm(fund: pd.DataFrame) -> pd.DataFrame:
    """Trailing-twelve-month sums of quarterly (or semi-annual) flows, per company.

    Sums rows whose period end lies in (pe - 360 days, pe]. Valid only when the summed periods
    cover 330-400 days and every summed value is present, so quarterly and semi-annual reporters
    both work and gaps give NaN instead of a partial year.
    """
    f = fund.sort_values(["permid", "period_end"]).copy()
    f["plen"] = f.groupby("permid")["period_end"].diff().dt.days
    out = []
    for _, g in f.groupby("permid", sort=False):
        g = g.set_index("period_end")
        roll = g[FLOWS + ["plen"]].rolling("360D")
        sums, cnt, n = roll.sum(), roll.count(), g["plen"].rolling("360D").apply(len, raw=True)
        lo, hi = g["plen"].rolling("360D").min(), g["plen"].rolling("360D").max()
        span = sums["plen"].where(cnt["plen"] == n)
        # four quarters or two half-years; a missing quarter shows up as one long period and fails
        regular = ((n == 4) & (lo >= 60) & (hi <= 120)) | ((n == 2) & (lo >= 150) & (hi <= 210))
        ok = span.between(330, 400) & regular
        t = pd.DataFrame(index=g.index)
        for c in FLOWS:
            t[c + "_ttm"] = sums[c].where(ok & (cnt[c] == n))
        t["permid"] = g["permid"].iloc[0]
        out.append(t.reset_index())
    return fund.merge(pd.concat(out, ignore_index=True), on=["permid", "period_end"], how="left")


def fundamental_rows(fund_q: pd.DataFrame, ric2perm: dict, newest_on_tie: bool = False) -> pd.DataFrame:
    """Company-quarter rows with availability date and cap-free features.

    Two statements of one company can become available on the same day (e.g. a spin-off files an old quarter
    together with the new one). The research panel leaves that tie to the sort order (it picks the older period in
    59 of 65,443 rows). `newest_on_tie=True` (used by the live pipeline only) makes the newer period win.
    """
    f = fund_q.copy()
    f["permid"] = f["ric"].map(ric2perm)
    f = f.dropna(subset=["permid"])
    f = f[~(f["ann"].notna() & (f["ann"].dt.normalize() < f["period_end"]))]       # impossible dates
    f = f.sort_values(["permid", "period_end", "ann"]).drop_duplicates(["permid", "period_end"])
    f["avail"] = (f["ann"].dt.normalize() + pd.Timedelta(days=1)).fillna(f["period_end"] + pd.Timedelta(days=NO_ANN_LAG_DAYS))
    f = ttm(f)
    lag = f[["permid", "period_end", "total_assets", "revenue_ttm"]].rename(
        columns={"total_assets": "ta_lag", "revenue_ttm": "rev_ttm_lag", "period_end": "pe_lag"})
    f["pe_target"] = f["period_end"] - pd.Timedelta(days=365)
    f = pd.merge_asof(f.sort_values("pe_target"), lag.sort_values("pe_lag"), left_on="pe_target", right_on="pe_lag",
                      by="permid", direction="nearest", tolerance=pd.Timedelta(days=45))
    ta = f["total_assets"].where(f["total_assets"] > 0)
    be = f["common_equity"]
    f["be"] = be
    f["roa"] = f["net_income_ttm"] / ta
    f["roe"] = f["net_income_ttm"] / be.where(be > 0)
    f["gpa"] = f["gross_profit_ttm"] / ta
    f["opm"] = f["op_profit_ttm"] / f["revenue_ttm"].where(f["revenue_ttm"] > 0)
    f["accruals"] = (f["net_income_ttm"] - f["cfo_ttm"]) / ta
    f["agr"] = f["total_assets"] / f["ta_lag"].where(f["ta_lag"] > 0) - 1
    f["sgr"] = f["revenue_ttm"] / f["rev_ttm_lag"].where(f["rev_ttm_lag"] > 0) - 1
    f["lev"] = f["debt"] / ta
    f["capex_ta"] = f["capex_ttm"].abs() / ta
    f["cash_ta"] = f["cash"] / ta
    f["curr"] = f["cur_assets"] / f["cur_liab"].where(f["cur_liab"] > 0)
    keep = ["permid", "period_end", "avail", "be", "net_income_ttm", "revenue_ttm", "cfo_ttm", "roa", "roe", "gpa",
            "opm", "accruals", "agr", "sgr", "lev", "capex_ta", "cash_ta", "curr"]
    if newest_on_tie:
        return f[keep].sort_values(["avail", "period_end"], kind="stable").reset_index(drop=True)
    return f[keep].sort_values("avail").reset_index(drop=True)


def earnings_rows(earn: pd.DataFrame, ric2perm: dict) -> pd.DataFrame:
    e = earn.dropna(subset=["eps_act"]).copy()
    e["permid"] = e["ric"].map(ric2perm)
    e["rd"] = e["report_date"].dt.normalize()
    e = e.dropna(subset=["permid"]).sort_values(["permid", "rd"]).drop_duplicates(["permid", "rd"])
    lag = e[["permid", "rd", "eps_act"]].rename(columns={"rd": "rd_lag", "eps_act": "eps_lag"})
    e["rd_target"] = e["rd"] - pd.Timedelta(days=365)
    e = pd.merge_asof(e.sort_values("rd_target"), lag.sort_values("rd_lag"), left_on="rd_target", right_on="rd_lag",
                      by="permid", direction="nearest", tolerance=pd.Timedelta(days=45))
    e["avail"] = e["rd"] + pd.Timedelta(days=1)
    e["eps_diff"] = e["eps_act"] - e["eps_lag"]
    return e[["permid", "rd", "avail", "eps_diff"]].sort_values("avail").reset_index(drop=True)


def shares_estimate_rows(fund: pd.DataFrame, earn: pd.DataFrame, ric2perm: dict) -> pd.DataFrame:
    """Shares outstanding estimated as quarterly net income to common / reported EPS.

    Used only where LSEG serves no market cap: codes of companies delisted before about 2021 have none,
    so 'cap missing' would otherwise flag a future delisting. The median of the last four quarterly
    estimates reduces noise. Each row is usable after both the statement and the EPS report are public.
    """
    f = fund.dropna(subset=["ann", "ni_common"]).copy()
    f["permid"] = f["ric"].map(ric2perm)
    f["d"] = f["ann"].dt.normalize()
    f = f.dropna(subset=["permid"]).sort_values(["permid", "period_end"]).drop_duplicates(["permid", "period_end"])
    e = earn.dropna(subset=["eps_act"]).copy()
    e["permid"] = e["ric"].map(ric2perm)
    e["d"] = e["report_date"].dt.normalize()
    e = e.dropna(subset=["permid"]).drop_duplicates(["permid", "d"])
    j = pd.merge_asof(f.sort_values("d"), e[["permid", "d", "eps_act"]].sort_values("d"), on="d", by="permid",
                      direction="nearest", tolerance=pd.Timedelta(days=5))
    j["sh"] = j["ni_common"] / j["eps_act"].where(j["eps_act"].abs() > 0.05)
    j = j[j["sh"] > 0].sort_values(["permid", "period_end"])
    j["shares_est"] = j.groupby("permid")["sh"].transform(lambda s: s.rolling(4, min_periods=1).median())
    j["avail"] = j["d"] + pd.Timedelta(days=6)          # both the filing and the EPS report are public
    return j[["permid", "period_end", "avail", "shares_est"]].sort_values("avail").reset_index(drop=True)


def asof_join(keys: pd.DataFrame, rows: pd.DataFrame, date_col: str, max_age_days: int) -> pd.DataFrame:
    """Latest row per company available on or before the decision, if not stale."""
    k = keys[["decision", "permid"]].reset_index().sort_values("decision")
    j = pd.merge_asof(k, rows, left_on="decision", right_on="avail", by="permid", direction="backward")
    stale = (j["decision"] - j[date_col]).dt.days > max_age_days
    j.loc[stale, [c for c in rows.columns if c not in ("permid",)]] = np.nan
    return j.set_index("index").sort_index()


# ---------------------------------------------------------------------------- monthly grids
def grid_lookup(grid: pd.DataFrame, keys: pd.DataFrame, cols: list[str], lag_months: int = 0) -> pd.DataFrame:
    """Value of a monthly snapshot grid at decision month minus lag, own code first then siblings."""
    g = grid.set_index(["ric", "month"])[cols]
    month = (keys["month"].dt.to_period("M") - lag_months).dt.to_timestamp(how="end").dt.normalize()
    out = pd.DataFrame(np.nan, index=keys.index, columns=cols)
    for codes_col in ["ric"] + [c for c in keys.columns if c.startswith("sib")]:
        idx = pd.MultiIndex.from_arrays([keys[codes_col], month])
        vals = g.reindex(idx)
        vals.index = keys.index
        out = out.combine_first(vals)
    return out


def revisions(eps1: pd.Series, eps1_lag: pd.Series, eps2_lag: pd.Series, rev1: pd.Series, rev1_lag: pd.Series,
              rev2_lag: pd.Series, price: pd.Series) -> pd.DataFrame:
    """3-month consensus revisions, corrected for the fiscal-year roll (Protocol 2, §1).

    When the fiscal year ends, "FY1" switches to the next year, so FY1 now vs FY1 three months ago compares two
    different years. A roll is flagged when today's FY1 is closer to the FY2 estimate of three months ago than to that
    date's FY1. Then the revision is measured against the old FY2, which is the same fiscal year. All inputs are known at
    the decision. The run1 versions (no correction) are returned as *_v1 for reproducibility.
    """
    roll = (eps1 - eps2_lag).abs() < (eps1 - eps1_lag).abs()
    base_eps = eps1_lag.where(~roll, eps2_lag)
    base_rev = rev1_lag.where(~roll, rev2_lag)
    return pd.DataFrame({
        "rev3_eps": (eps1 - base_eps) / price,
        "rev3_rev": rev1 / base_rev.where(base_rev > 0) - 1,
        "fy_roll": roll,
        "rev3_eps_v1": (eps1 - eps1_lag) / price,
        "rev3_rev_v1": rev1 / rev1_lag.where(rev1_lag > 0) - 1,
    })


# ------------------------------------------------------------------------------- the panel
def build_panel(market: str = "sp500", tables: dict | None = None, prices: pd.DataFrame | None = None,
                members: pd.DataFrame | None = None, newest_on_tie: bool = False) -> pd.DataFrame:
    t = tables if tables is not None else load_tables()
    ric2perm, perm2rics = sibling_map(t["identity"])
    mem = members if members is not None else load_membership(market)
    p = prices if prices is not None else load_daily_prices()
    member_rics = sorted(mem["ric"].unique())

    close_w = p.pivot(index="date", columns="ric", values="close").sort_index()
    idx_tr = t["index_tr"]
    mkt_code = ".SPXTR" if market == "sp500" else ".XNDX"
    mkt = idx_tr[idx_tr["ric"] == mkt_code].set_index("date")["close"].sort_index()
    sess = close_w.index.intersection(mkt.index)
    close_w = close_w.loc[sess]
    vol_w = p.pivot(index="date", columns="ric", values="volume").reindex(index=sess, columns=close_w.columns)
    cap_w = p.pivot(index="date", columns="ric", values="cap").reindex(index=sess, columns=close_w.columns)
    mkt = mkt.loc[sess]

    close = stitch(close_w, member_rics, ric2perm, perm2rics)
    cap = stitch(cap_w, member_rics, ric2perm, perm2rics)
    dvol = stitch(close_w * vol_w, member_rics, ric2perm, perm2rics)
    tri = total_return_index(close, member_dividends(t["dividends"], member_rics, ric2perm, perm2rics))

    decisions = sorted(d for d in mem["decision"].unique() if d <= sess[-1])
    pos = {d: int(sess.searchsorted(d, side="right")) - 1 for d in decisions}
    rows = []
    for k, d in enumerate(decisions):
        i = pos[d]
        rics = sorted(mem.loc[mem["decision"] == d, "ric"])
        f = daily_features(close, cap, dvol, mkt, i, rics)
        f["decision"], f["dec_session"] = d, sess[i]
        if k + 1 < len(decisions) and pos[decisions[k + 1]] + 1 < len(sess):
            e, x = i + 1, pos[decisions[k + 1]] + 1
            seg = tri[rics].iloc[e: x + 1]
            p0 = tri[rics].iloc[max(0, e - 5): e + 1].ffill().iloc[-1]
            valid = seg.notna()
            last = valid[::-1].idxmax()
            gap = pd.Series({r: (x - e) - seg.index.get_loc(last[r]) for r in rics})
            f["ret"] = (seg.ffill().iloc[-1] / p0 - 1).where(valid.any() & p0.notna())
            f["terminal"] = (gap > TERMINAL_GAP) & valid.any()
            f["mkt_ret"] = mkt.iloc[x] / mkt.iloc[e] - 1
            f["entry_date"], f["exit_date"] = sess[e], sess[x]
        rows.append(f.reset_index())
    df = pd.concat(rows, ignore_index=True)
    df["month"] = df["decision"].dt.to_period("M").dt.to_timestamp(how="end").dt.normalize()
    df["permid"] = df["ric"].map(ric2perm)
    sib_lists = [([s for s in perm2rics.get(p, []) if s != r] + [None] * 3)[:3]
                 for r, p in zip(df["ric"], df["permid"])]
    for j in range(3):
        df[f"sib{j}"] = [s[j] for s in sib_lists]

    # momentum from monthly total returns (own code, then siblings; history codes attached via PermID)
    trm = t["tr_monthly"].rename(columns={"ric": "src"})
    mom = pd.DataFrame(np.nan, index=df.index, columns=["mom12_1", "mom6_1", "mom1"])
    for codes_col in ["ric", "sib0", "sib1", "sib2"]:
        m = momentum_features(trm, df[["month"]].assign(src=df[codes_col]))
        m.index = df.index
        mom = mom.combine_first(m)
    df = df.join(mom)

    # label fallback: monthly total return of the following month where daily data are missing
    nxt = df[["month"]].assign(month=(df["month"].dt.to_period("M") + 1).dt.to_timestamp(how="end").dt.normalize())
    fb = pd.Series(np.nan, index=df.index)
    for codes_col in ["ric", "sib0", "sib1", "sib2"]:
        key = pd.MultiIndex.from_arrays([df[codes_col], nxt["month"]])
        v = trm.set_index(["src", "month"])["tr_pct"].reindex(key) / 100
        fb = fb.combine_first(pd.Series(v.to_numpy(), index=df.index))
    has_exit = df["exit_date"].notna()
    df["label_source"] = np.where(df["ret"].notna(), "daily_tri", np.where(fb.notna() & has_exit, "monthly_tr", "none"))
    df["ret"] = df["ret"].where(df["ret"].notna(), fb.where(has_exit))
    df["terminal"] = df["terminal"].fillna(False).astype(bool)

    # market cap repair: LSEG serves no market cap for codes delisted before ~2021
    sj = asof_join(df, shares_estimate_rows(t["fund_q"], t["earnings_q"], ric2perm), "period_end", STALE_FUND_DAYS)
    imp = df["cap"].isna() & df["price"].notna() & sj["shares_est"].notna()
    df["cap_source"] = np.where(df["cap"].notna(), "lseg", np.where(imp, "ni_eps_estimate", "missing"))
    df.loc[imp, "cap"] = df.loc[imp, "price"] * sj.loc[imp, "shares_est"]
    df.loc[imp, "logcap"] = np.log(df.loc[imp, "cap"])

    # fundamentals and earnings (company-level, point in time)
    fr = fundamental_rows(t["fund_q"], ric2perm, newest_on_tie)
    fj = asof_join(df, fr, "period_end", STALE_FUND_DAYS)
    for c in ["roa", "roe", "gpa", "opm", "accruals", "agr", "sgr", "lev", "capex_ta", "cash_ta", "curr"]:
        df[c] = fj[c]
    capv = df["cap"]
    df["bm"] = fj["be"] / capv
    df["ep"] = fj["net_income_ttm"] / capv
    df["sp"] = fj["revenue_ttm"] / capv
    df["cfp"] = fj["cfo_ttm"] / capv
    df["fund_period_end"] = fj["period_end"]
    ej = asof_join(df, earnings_rows(t["earnings_q"], ric2perm), "rd", STALE_EARN_DAYS)
    df["eps_chg"] = ej["eps_diff"] / df["price"]

    # analyst snapshots for the decision month
    c1 = grid_lookup(t["cons_fy1"], df, ["eps1_mean", "eps1_n", "eps1_sd", "rev1_mean"])
    c1l = grid_lookup(t["cons_fy1"], df, ["eps1_mean", "rev1_mean"], lag_months=3)
    c2 = grid_lookup(t["cons_fy2"], df, ["eps2_mean"])
    c2l = grid_lookup(t["cons_fy2"], df, ["eps2_mean", "rev2_mean"], lag_months=3)
    an = grid_lookup(t["analyst"], df, ["ltg", "rec_mean", "pt_mean"])
    anl = grid_lookup(t["analyst"], df, ["rec_mean"], lag_months=3)
    px = df["price"]
    df["fy1_ep"] = c1["eps1_mean"] / px
    rv = revisions(c1["eps1_mean"], c1l["eps1_mean"], c2l["eps2_mean"], c1["rev1_mean"], c1l["rev1_mean"],
                   c2l["rev2_mean"], px)
    df["rev3_eps"], df["rev3_rev"], df["fy_roll"] = rv["rev3_eps"], rv["rev3_rev"], rv["fy_roll"]
    df["rev3_eps_v1"], df["rev3_rev_v1"] = rv["rev3_eps_v1"], rv["rev3_rev_v1"]
    df["disp"] = c1["eps1_sd"] / px
    df["log_nest"] = np.log1p(c1["eps1_n"])
    df["fy2_g"] = (c2["eps2_mean"] - c1["eps1_mean"]) / px
    df["rec_mean"] = an["rec_mean"]
    df["rec_chg3"] = an["rec_mean"] - anl["rec_mean"]
    df["tp_up"] = an["pt_mean"] / px - 1
    df["ltg"] = an["ltg"]

    # short interest (exploratory only): previous month-end value / shares outstanding
    si = t["short_interest"].assign(month=lambda x: x["date"].dt.to_period("M").dt.to_timestamp(how="end").dt.normalize())
    sig = grid_lookup(si.rename(columns={"short_interest": "si"}), df, ["si"], lag_months=1)
    shares = df["cap"] / px
    df["si_ratio"] = sig["si"] / shares

    # market regime (same value for every stock in a month)
    lvl = mkt.groupby(mkt.index.to_period("M")).last()
    trend = lvl / lvl.rolling(10, min_periods=10).mean() - 1
    mvol = mkt.pct_change().rolling(63).std() * np.sqrt(252)
    df["spx_trend"] = df["month"].dt.to_period("M").map(trend)
    df["mkt_vol63"] = df["dec_session"].map(mvol)

    ident = t["identity"].drop_duplicates("ric").set_index("ric")
    df["sector"] = df["ric"].map(ident["trbc_sector"])
    df["is_delisted_code"] = df["ric"].str.contains(r"\^", regex=True)
    df["market"] = market
    df = df.drop(columns=["sib0", "sib1", "sib2"])
    front = ["decision", "ric", "permid", "market", "sector", "is_delisted_code", "cap", "price"]
    labels = ["ret", "mkt_ret", "terminal", "label_source", "entry_date", "exit_date"]
    feats = PRICE_FEATURES + FUND_FEATURES + ANALYST_FEATURES + REGIME_FEATURES + EXPLORATORY_ONLY
    rest = [c for c in df.columns if c not in front + labels + feats]
    return df[front + feats + labels + rest].sort_values(["decision", "ric"]).reset_index(drop=True)


# ------------------------------------------------------------------------ dictionary/transform
# name: (group, definition, source data, reference, expected relation with future return)
FEATURE_INFO = {
    "mom12_1": ("price", "Total return months t-12..t-2 (skips latest month)", "A7", "Jegadeesh & Titman (1993)", "+"),
    "mom6_1": ("price", "Total return months t-6..t-2", "A7", "Jegadeesh & Titman (1993)", "+"),
    "mom1": ("price", "Total return of the latest month", "A7", "Jegadeesh (1990) short-term reversal", "-"),
    "vol63": ("price", "Std of daily returns, 63 sessions", "prices", "Ang et al. (2006) low volatility", "-"),
    "down63": ("price", "Downside semi-deviation, 63 sessions", "prices", "Ang, Chen & Xing (2006)", "-"),
    "mdd252": ("price", "Maximum drawdown over 252 sessions", "prices", "risk control heuristic", "?"),
    "beta126": ("price", "Beta to S&P 500 TR, 126 sessions", "prices, A1", "Frazzini & Pedersen (2014)", "-"),
    "idio126": ("price", "Idiosyncratic volatility, 126 sessions", "prices, A1", "Ang et al. (2006)", "-"),
    "hi52": ("price", "Price / 52-week high", "prices", "George & Hwang (2004)", "+"),
    "logcap": ("price", "Log market capitalisation", "prices", "Banz (1981) size", "-"),
    "logdvol": ("price", "Log average daily dollar volume, 63 sessions", "prices", "Amihud (2002) liquidity", "-"),
    "max21": ("price", "Largest daily return in 21 sessions", "prices", "Bali, Cakici & Whitelaw (2011)", "-"),
    "bm": ("fundamental", "Book equity / market cap", "A5", "Fama & French (1992) value", "+"),
    "ep": ("fundamental", "TTM net income / market cap", "A5", "Basu (1977)", "+"),
    "sp": ("fundamental", "TTM revenue / market cap", "A5", "Barbee, Mukherji & Raines (1996)", "+"),
    "cfp": ("fundamental", "TTM operating cash flow / market cap", "A5", "Lakonishok, Shleifer & Vishny (1994)", "+"),
    "roa": ("fundamental", "TTM net income / total assets", "A5", "Fama & French (2006) profitability", "+"),
    "roe": ("fundamental", "TTM net income / book equity", "A5", "Hou, Xue & Zhang (2015)", "+"),
    "gpa": ("fundamental", "TTM gross profit / total assets", "A5", "Novy-Marx (2013)", "+"),
    "opm": ("fundamental", "TTM operating profit / TTM revenue", "A5", "operating efficiency", "+"),
    "accruals": ("fundamental", "(TTM net income - TTM operating cash flow) / total assets", "A5", "Sloan (1996)", "-"),
    "agr": ("fundamental", "Total assets growth, year on year", "A5", "Cooper, Gulen & Schill (2008)", "-"),
    "sgr": ("fundamental", "TTM revenue growth, year on year", "A5", "Lakonishok, Shleifer & Vishny (1994)", "-"),
    "lev": ("fundamental", "Total debt / total assets", "A5", "Bhandari (1988)", "?"),
    "capex_ta": ("fundamental", "TTM capital expenditure / total assets", "A5", "Titman, Wei & Xie (2004)", "-"),
    "cash_ta": ("fundamental", "Cash and short-term investments / total assets", "A5", "Palazzo (2012)", "?"),
    "curr": ("fundamental", "Current assets / current liabilities", "A5", "liquidity / distress", "?"),
    "eps_chg": ("fundamental", "Latest quarterly EPS minus same quarter a year earlier, / price", "A4",
                "Bernard & Thomas (1989) earnings drift", "+"),
    "fy1_ep": ("analyst", "FY1 consensus EPS / price (forward earnings yield)", "A3", "forward value", "+"),
    "rev3_eps": ("analyst", "3-month change in FY1 EPS consensus / price", "A3",
                 "Chan, Jegadeesh & Lakonishok (1996)", "+"),
    "rev3_rev": ("analyst", "3-month % change in FY1 revenue consensus", "A3", "Jegadeesh & Livnat (2006)", "+"),
    "disp": ("analyst", "Std of FY1 EPS estimates / price", "A3", "Diether, Malloy & Scherbina (2002)", "-"),
    "log_nest": ("analyst", "Log(1 + number of FY1 EPS estimates)", "A3", "Hong, Lim & Stein (2000)", "?"),
    "fy2_g": ("analyst", "(FY2 - FY1 consensus EPS) / price", "A3, B1", "expected growth", "?"),
    "rec_mean": ("analyst", "Mean recommendation (1 strong buy - 5 sell)", "B2", "Womack (1996); Barber et al. (2001)", "-"),
    "rec_chg3": ("analyst", "3-month change in mean recommendation (negative = upgrades)", "B2", "Womack (1996)", "-"),
    "tp_up": ("analyst", "Mean price target / price - 1", "B2", "Brav & Lehavy (2003)", "+"),
    "ltg": ("analyst", "Mean long-term growth forecast (%)", "B2", "La Porta (1996)", "-"),
    "spx_trend": ("regime", "S&P 500 TR / its 10-month average - 1 (same for all stocks)", "A1", "Faber (2007)", "n/a"),
    "mkt_vol63": ("regime", "S&P 500 TR 63-session volatility, annualised (same for all stocks)", "A1",
                  "Moreira & Muir (2017)", "n/a"),
    "si_ratio": ("excluded", "Previous month short interest / shares outstanding", "D1",
                 "Dechow et al. (2001); EXCLUDED: missing for later-delisted stocks", "-"),
}


def rank_transform(df: pd.DataFrame, cols: list[str], by: str = "decision") -> pd.DataFrame:
    """Cross-sectional percentile rank in (0, 1] per decision; missing -> 0.5 (neutral)."""
    r = df.groupby(by)[cols].rank(pct=True)
    return r.fillna(0.5).add_prefix("r_")
