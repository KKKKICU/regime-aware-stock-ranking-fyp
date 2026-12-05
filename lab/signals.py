"""Signal comparison: residual momentum, risk-adjusted LambdaMART label, shared portfolio rules.

Protocol (pre-registered 2026-11-25): reports/signal_comparison/PROTOCOL.md.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab import benchmark_eval as be
from lab.sleeve import capped_inverse_vol, select

LMART_PARAMS = dict(objective="rank:ndcg", n_estimators=300, max_depth=3, learning_rate=0.05,
                    subsample=0.8, colsample_bytree=0.8, min_child_weight=50,
                    tree_method="hist", random_state=0, n_jobs=4)  # identical to run1
RCOLS2 = be.RCOLS + ["r_resmom"]


# ------------------------------------------------------------------- residual momentum
def residual_momentum_at(panel: be.Panel, i: int, rics: list[str]) -> pd.Series:
    """Market-model residual momentum at session i using closes <= i (protocol §1).

    OLS of daily stock returns on index returns over the 252 returns ending at i; score is the sum of
    residuals excluding the last 21 returns, divided by the residual std over the same span.
    """
    c = panel.close[rics].iloc[max(0, i - 252): i + 1]
    m = panel.spx.iloc[max(0, i - 252): i + 1]
    ok = (c.notna().sum() >= 200) & c.iloc[-1].notna()
    c = c.loc[:, ok].ffill()
    r = c.pct_change().iloc[1:]
    mr = m.pct_change().iloc[1:]
    X = mr.to_numpy()
    R = r.to_numpy()
    valid = ~np.isnan(R)
    out = pd.Series(np.nan, index=c.columns, name="resmom")
    for j, ric in enumerate(c.columns):
        v = valid[:, j]
        if v.sum() < 200:
            continue
        x, y = X[v], R[v, j]
        beta = np.cov(x, y, bias=True)[0, 1] / x.var()
        resid = np.full(len(X), np.nan)
        resid[v] = y - (y.mean() - beta * x.mean()) - beta * x
        span = resid[:-21]
        span = span[~np.isnan(span)]
        sd = span.std(ddof=1)
        if sd > 1e-10:  # numerical guard: no residual variation -> undefined
            out[ric] = span.sum() / sd
    return out


def residual_momentum_v2_at(panel: be.Panel, i: int, rics: list[str]) -> pd.Series:
    """Amendment 1 (Blitz-Huij-Martens style, market-only) at session i using closes <= i.

    OLS of monthly stock on monthly index returns over the 36 months ending at the month of session i;
    score = sum of residuals of months t-12..t-2 (positions 24..34) / their std. Needs >= 24 valid
    months and all 11 formation months.
    """
    lo = max(0, i - 900)
    c = panel.close[rics].iloc[lo: i + 1]
    m = panel.spx.iloc[lo: i + 1]
    cm = c.resample("ME").last()           # last valid close in each month (NaN-skipping)
    mm = m.resample("ME").last()
    R = cm.pct_change(fill_method=None).iloc[-36:]
    X = mm.pct_change(fill_method=None).iloc[-36:].to_numpy()
    out = pd.Series(np.nan, index=rics, name="resmom2")
    if len(R) < 36:
        return out
    form = slice(24, 35)
    for ric in rics:
        y = R[ric].to_numpy()
        v = ~np.isnan(y) & ~np.isnan(X)
        if v.sum() < 24 or not v[form].all():
            continue
        b = np.cov(X[v], y[v], bias=True)[0, 1] / X[v].var()
        a = y[v].mean() - b * X[v].mean()
        e = (y - a - b * X)[form]
        sd = e.std(ddof=1)
        if sd > 1e-10:
            out[ric] = e.sum() / sd
    return out


def add_resmom2(df: pd.DataFrame, panel: be.Panel) -> pd.DataFrame:
    idx = panel.close.index
    parts = []
    for d, g in df.groupby("decision"):
        if d < be.FIRST_TEST:
            continue  # heuristic signal: only test decisions are needed
        s = residual_momentum_v2_at(panel, be.session_on_or_before(idx, d), g["ric"].tolist())
        parts.append(pd.DataFrame({"decision": d, "ric": s.index, "resmom2": s.values}))
    rm = pd.concat(parts, ignore_index=True)
    return df.drop(columns=[c for c in ("resmom2",) if c in df]).merge(rm, on=["decision", "ric"], how="left")


def add_resmom(df: pd.DataFrame, panel: be.Panel) -> pd.DataFrame:
    idx = panel.close.index
    parts = []
    for d, g in df.groupby("decision"):
        i = be.session_on_or_before(idx, d)
        s = residual_momentum_at(panel, i, g["ric"].tolist())
        parts.append(pd.DataFrame({"decision": d, "ric": s.index, "resmom": s.values}))
    rm = pd.concat(parts, ignore_index=True)
    out = df.drop(columns=[c for c in ("resmom", "r_resmom") if c in df]).merge(rm, on=["decision", "ric"], how="left")
    out["r_resmom"] = out.groupby("decision")["resmom"].rank(pct=True).fillna(0.5)
    return out


# ---------------------------------------------------------------------------- labels
def grade_raw(d: pd.DataFrame) -> pd.Series:
    """run1 label: grade of raw next-period return rank."""
    return np.minimum((d["target_rank"] * 5).astype(int), 4)


def grade_risk_adjusted(d: pd.DataFrame) -> pd.Series:
    """LMART2 label: market-residual return scaled by ex-ante monthly vol, graded by rank."""
    z = (d["ret"] - d["beta126"] * d["spx_ret"]) / (d["vol63"] * np.sqrt(21))
    z = z.replace([np.inf, -np.inf], np.nan)
    pr = z.groupby(d["decision"]).rank(pct=True)
    return np.minimum(np.floor(pr * 5), 4)  # NaN kept; dropped before fitting


def _fit_rank(train: pd.DataFrame, cols: list[str], label) -> "object":
    from xgboost import XGBRanker
    tr = train.sort_values("decision")
    y = label(tr)
    keep = y.notna()
    tr, y = tr[keep], y[keep].astype(int)
    rk = XGBRanker(**LMART_PARAMS)
    rk.fit(tr[cols], y, qid=tr["decision"].rank(method="dense").astype(int))
    return rk


def walk_forward_ranks(train_df: pd.DataFrame, score_df: pd.DataFrame) -> pd.DataFrame:
    """Yearly expanding-window fits on train_df (rows with exit < first test decision of the year),
    applied to score_df rows of that year. Returns LMART and LMART2 scores for score_df."""
    out = pd.DataFrame(index=score_df.index, columns=["LMART", "LMART2"], dtype=float)
    test_dec = sorted(d for d in score_df["decision"].unique() if d >= be.FIRST_TEST)
    for year in sorted({d.year for d in test_dec}):
        first = min(d for d in test_dec if d.year == year)
        tr = train_df[train_df["exit_date"] < first]
        tr1 = tr.dropna(subset=["target_rank"])  # run1 training set
        tr2 = tr.dropna(subset=["ret", "beta126", "vol63"])
        mask = (score_df["decision"].dt.year == year) & (score_df["decision"] >= be.FIRST_TEST)
        out.loc[mask, "LMART"] = _fit_rank(tr1, be.RCOLS, grade_raw).predict(score_df.loc[mask, be.RCOLS])
        out.loc[mask, "LMART2"] = _fit_rank(tr2, RCOLS2, grade_risk_adjusted).predict(score_df.loc[mask, RCOLS2])
    return out


# ------------------------------------------------------------------ portfolio rule P1
def backtest_p1(df: pd.DataFrame, score: pd.Series, k: int, keep: int, cap: float,
                cost_bps: float = 10.0) -> pd.DataFrame:
    """Buffer selection + capped inverse-vol weights, monthly, drifted-weight turnover costs.

    Same return/terminal/cost conventions as run1 `be.backtest` (protocol §3)."""
    d = df.assign(score=score).dropna(subset=["score", "ret", "vol63"])
    d = d[d["decision"] >= be.FIRST_TEST]
    prev_w, prev_names, recs = pd.Series(dtype=float), [], []
    for dec, g in d.groupby("decision"):
        g = g.set_index("ric")
        names = select(g["score"], prev_names, k=k, keep=keep)
        w = capped_inverse_vol(g.loc[names, "vol63"], cap=cap)
        r = g.loc[names, "ret"]
        allr = w.index.union(prev_w.index)
        turnover = float((w.reindex(allr, fill_value=0) - prev_w.reindex(allr, fill_value=0)).abs().sum())
        gross = float((w * r).sum())
        grown = w * (1 + r)
        alive = ~g.loc[names, "terminal"].astype(bool)
        prev_w = grown[alive] / (1 + gross)
        prev_names = list(prev_w.index)
        recs.append({"decision": dec, "ret": gross - turnover * cost_bps / 1e4, "gross": gross,
                     "turnover": turnover, "n_terminal": int((~alive).sum()),
                     "holdings": ",".join(names), "max_w": float(w.max())})
    return pd.DataFrame(recs).set_index("decision")


def contributions(df: pd.DataFrame, score: pd.Series, bt: pd.DataFrame, bench: pd.Series,
                  k: int, keep: int, cap: float) -> pd.Series:
    """Per-stock summed contribution to monthly excess vs bench (weight × (ret − bench))."""
    d = df.assign(score=score).dropna(subset=["score", "ret", "vol63"]).set_index(["decision", "ric"])
    tot = {}
    for dec, row in bt.iterrows():
        names = row["holdings"].split(",")
        g = d.loc[dec].loc[names]
        w = capped_inverse_vol(g["vol63"], cap=cap)
        for ric, c in (w * (g["ret"] - bench.loc[dec])).items():
            tot[ric] = tot.get(ric, 0.0) + c
    return pd.Series(tot).sort_values(ascending=False)


# ------------------------------------------------------------------- signal diagnostics
def signal_stats(df: pd.DataFrame, score: pd.Series) -> dict:
    d = df.assign(score=score).dropna(subset=["score", "ret"])
    d = d[d["decision"] >= be.FIRST_TEST].copy()
    d["xret"] = d["ret"] - d.groupby("decision")["ret"].transform("mean")
    g = d.groupby("decision")
    ic = g.apply(lambda x: x["score"].corr(x["ret"], method="spearman"))
    dec = g["score"].transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
    corr = lambda col: g.apply(lambda x: x["score"].corr(x[col], method="spearman")).mean()
    return {"IC_mean": ic.mean(), "IC_t": ic.mean() / (ic.std() / np.sqrt(len(ic))),
            "top_decile_xret_m": d.loc[dec == 9, "xret"].mean(),
            "bottom_decile_xret_m": d.loc[dec == 0, "xret"].mean(),
            "corr_vol63": corr("vol63"), "corr_beta126": corr("beta126"), "corr_mom12_1": corr("mom12_1")}
