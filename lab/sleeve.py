"""Stage 2: momentum stock sleeve, overlay attribution and strategy-health monitor.

Protocol: reports/regime_strategy/PROTOCOL_STAGE2.md.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

K_HOLD, K_KEEP, W_CAP = 25, 50, 0.08


# ------------------------------------------------------------------------ selection
def capped_inverse_vol(vol: pd.Series, cap: float = W_CAP) -> pd.Series:
    w = (1 / vol).replace([np.inf, -np.inf], np.nan).fillna((1 / vol).median())
    w = w / w.sum()
    for _ in range(50):
        over = w > cap + 1e-12
        if not over.any():
            break
        excess = (w[over] - cap).sum()
        w[over] = cap
        w[~over] += excess * w[~over] / w[~over].sum()
    return w


def select(scores: pd.Series, prev: list[str], k: int = K_HOLD, keep: int = K_KEEP) -> list[str]:
    """Buffer rule: keep holdings ranked <= keep, fill to k with best-ranked others."""
    order = scores.sort_values(ascending=False).index.tolist()
    rank = {r: i + 1 for i, r in enumerate(order)}
    kept = [r for r in prev if r in rank and rank[r] <= keep]
    kept = sorted(kept, key=lambda r: rank[r])[:k]
    fill = [r for r in order if r not in kept][: k - len(kept)]
    return kept + fill


def sleeve_weights(ds: pd.DataFrame) -> dict[pd.Timestamp, pd.Series]:
    """Monthly target weights from the run1 feature dataset (features use data <= decision)."""
    out, prev = {}, []
    for d, g in ds.groupby("decision"):
        g = g.dropna(subset=["mom12_1", "vol63"]).set_index("ric")
        names = select(g["mom12_1"], prev)
        out[d] = capped_inverse_vol(g.loc[names, "vol63"])
        prev = names
    return out


def equal_weights(ds: pd.DataFrame) -> dict[pd.Timestamp, pd.Series]:
    out = {}
    for d, g in ds.groupby("decision"):
        rics = g["ric"].tolist()
        out[d] = pd.Series(1 / len(rics), index=rics)
    return out


# ---------------------------------------------------------------- daily portfolio path
def daily_path(close: pd.DataFrame, weights: dict, cost_bps: float = 10.0):
    """Daily returns of a monthly-rebalanced portfolio traded at the session after each decision.

    Returns (daily return Series, per-rebalance DataFrame with turnover and stock contributions).
    """
    px = close.ffill()
    idx = px.index
    decs = sorted(weights)
    rets = pd.Series(np.nan, index=idx)
    recs, contribs = [], []
    drift = pd.Series(dtype=float)
    for n, d in enumerate(decs):
        e = int(idx.searchsorted(d, side="right"))  # first session after decision
        if e >= len(idx):
            break
        e_next = int(idx.searchsorted(decs[n + 1], side="right")) if n + 1 < len(decs) else len(idx) - 1
        e_next = min(e_next, len(idx) - 1)
        w = weights[d]
        allr = w.index.union(drift.index)
        turnover = float((w.reindex(allr, fill_value=0) - drift.reindex(allr, fill_value=0)).abs().sum())
        P = px[w.index].iloc[e: e_next + 1]
        rel = P / P.iloc[0]
        V = (rel * w.values).sum(axis=1)
        r = V.pct_change().iloc[1:]
        rets.iloc[e + 1: e_next + 1] = r.values
        # cost of this rebalance is charged on the trade day (session e)
        rets.iloc[e] = (rets.iloc[e] if not np.isnan(rets.iloc[e]) else 0.0) - turnover * cost_bps / 1e4
        drift = (w * rel.iloc[-1].values) / V.iloc[-1]
        recs.append({"decision": d, "entry": idx[e], "exit": idx[e_next], "turnover": turnover,
                     "n": len(w), "period_return": float(V.iloc[-1] - 1)})
        c = (w * (rel.iloc[-1].values - 1)).rename("contribution").to_frame()
        c["weight"] = w
        c["stock_return"] = rel.iloc[-1].values - 1
        c["decision"] = d
        contribs.append(c.rename_axis("ric").reset_index())
        if e_next >= len(idx) - 1:
            break
    first = idx.searchsorted(decs[0], side="right")
    return rets.iloc[first:].dropna(), pd.DataFrame(recs), pd.concat(contribs, ignore_index=True)


# -------------------------------------------------------------------- attribution
def attribution(sim: pd.DataFrame, asset_ret: pd.Series, bench_ret: pd.Series, rf: pd.Series,
                cost_bps: float = 10.0, borrow_spread: float = 0.01) -> pd.DataFrame:
    """Daily decomposition of (strategy − benchmark); components sum exactly to the difference."""
    i = sim.index
    e, a, b, f = sim["exposure"], asset_ret.reindex(i), bench_ret.reindex(i), rf.reindex(i)
    fin = f + np.where(e > 1, borrow_spread / 252, 0.0)
    out = pd.DataFrame(index=i)
    out["exposure_effect"] = (e - 1) * (b - f)
    out["selection_effect"] = e * (a - b)
    out["financing"] = (1 - e) * (fin - f)
    out["overlay_costs"] = -sim["turnover"] * cost_bps / 1e4
    out["total_minus_bench"] = sim["ret"] - b
    out["residual"] = out["total_minus_bench"] - out[["exposure_effect", "selection_effect",
                                                      "financing", "overlay_costs"]].sum(axis=1)
    return out


# ------------------------------------------------------------------ health monitor
def health_monitor(sleeve: pd.Series, spy: pd.Series, ds: pd.DataFrame, rebal: pd.DataFrame) -> pd.DataFrame:
    """One row per decision; every input uses information available at the decision close."""
    spy = spy.reindex(sleeve.index).fillna(0)
    ws = (1 + sleeve).cumprod()
    dd = ws / ws.cummax() - 1
    ex126 = (1 + sleeve).rolling(126).apply(np.prod, raw=True) - (1 + spy).rolling(126).apply(np.prod, raw=True)
    ic = ds.dropna(subset=["ret"]).groupby("decision").apply(
        lambda g: g["mom12_1"].corr(g["ret"], method="spearman"))
    exit_of = ds.groupby("decision")["exit_date"].first()
    beta = sleeve.rolling(63).cov(spy) / spy.rolling(63).var()
    spy24 = (1 + spy).rolling(504).apply(np.prod, raw=True) - 1
    spyvol = spy.rolling(21).std() * np.sqrt(252)
    turn = rebal.set_index("decision")["turnover"]
    rows = []
    for d in rebal["decision"]:
        t = sleeve.index[sleeve.index.searchsorted(d, side="right") - 1] if (sleeve.index <= d).any() else None
        if t is None:
            continue
        hist = ex126.loc[:t].dropna()
        flags = {}
        if len(hist) > 60:
            p = (hist < hist.iloc[-1]).mean()
            flags["excess_6m"] = "red" if p < 0.10 else "amber" if p < 0.25 else "green"
        done = ic[exit_of.reindex(ic.index) <= t].tail(6)
        if len(done) == 6:
            flags["momentum_ic"] = "red" if done.mean() < -0.05 else "amber" if done.mean() < 0 else "green"
        past = dd.loc[:t]
        if len(past) > 126:
            flags["drawdown"] = "red" if past.iloc[-1] < past.quantile(0.10) else "green"
        if not np.isnan(beta.loc[t]):
            flags["beta"] = "amber" if (beta.loc[t] > 1.4 or beta.loc[t] < 0.7) else "green"
        prior = turn.loc[:d].iloc[:-1].tail(12)
        if len(prior) >= 6:
            flags["turnover"] = "amber" if turn.loc[d] > 2 * prior.mean() else "green"
        if not np.isnan(spy24.loc[t]):
            flags["momentum_crash"] = "red" if (spy24.loc[t] < 0 and spyvol.loc[t] > 0.25) else "green"
        level = {"green": 0, "amber": 1, "red": 2}
        status = max(flags.values(), key=lambda s: level[s]) if flags else "n/a"
        rows.append({"decision": d, "status": status, "n_flags": sum(v != "green" for v in flags.values()),
                     "beta63": float(beta.loc[t]), "excess_6m": float(ex126.loc[t]) if t in ex126 else np.nan,
                     "sleeve_dd": float(dd.loc[t]), **{f"flag_{k}": v for k, v in flags.items()}})
    return pd.DataFrame(rows)
