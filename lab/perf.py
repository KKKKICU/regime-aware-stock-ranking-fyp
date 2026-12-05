"""Performance metrics on daily return series (excess over T-bills where relevant)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def to_monthly(r: pd.Series) -> pd.Series:
    return (1 + r).groupby(r.index.to_period("M")).prod() - 1


def max_dd(r: pd.Series) -> float:
    w = (1 + r).cumprod()
    return float((w / w.cummax() - 1).min())


def nw_t(x, lags: int = 3) -> float:
    x = np.asarray(x, float)
    n, mu = len(x), x.mean()
    d = x - mu
    s = d @ d / n
    for L in range(1, lags + 1):
        s += 2 * (1 - L / (lags + 1)) * (d[L:] @ d[:-L]) / n
    return float(mu / np.sqrt(s / n)) if s > 0 else np.nan


def stats(r: pd.Series, rf: pd.Series, bench: pd.Series, exposure: pd.Series | None = None,
          turnover: pd.Series | None = None, cost_bps: float = 10.0) -> dict:
    rf, bench = rf.reindex(r.index).fillna(0), bench.reindex(r.index)
    yrs = len(r) / 252
    ex = r - rf
    cagr = (1 + r).prod() ** (1 / yrs) - 1
    bcagr = (1 + bench).prod() ** (1 / yrs) - 1
    down = np.sqrt((ex.clip(upper=0) ** 2).mean() * 252)
    m, mb = to_monthly(r), to_monthly(bench)
    mex = m - mb
    q = m.quantile(0.05)
    up, dn = mb > 0, mb < 0
    out = {
        "CAGR": cagr, "vol": r.std() * np.sqrt(252),
        "sharpe": ex.mean() / ex.std() * np.sqrt(252),
        "sortino": ex.mean() * 252 / down if down > 0 else np.nan,
        "maxDD": max_dd(r), "calmar": cagr / abs(max_dd(r)) if max_dd(r) < 0 else np.nan,
        "CVaR5_m": float(m[m <= q].mean()),
        "up_capture": m[up].mean() / mb[up].mean(), "down_capture": m[dn].mean() / mb[dn].mean(),
        "excess_CAGR": cagr - bcagr, "TE": mex.std() * np.sqrt(12),
        "IR": mex.mean() / mex.std() * np.sqrt(12) if mex.std() > 0 else np.nan,
        "t_NW": nw_t(mex.values) if mex.std() > 0 else np.nan,
        "hit_m": float((mex > 0).mean()), "years": yrs,
    }
    if exposure is not None:
        out["avg_exposure"] = float(exposure.reindex(r.index).mean())
    if turnover is not None:
        t = turnover.reindex(r.index).fillna(0)
        out["turnover_yr"] = float(t.sum() / yrs)
        out["cost_yr"] = float(t.sum() / yrs * cost_bps / 1e4)
    return out


def sharpe_diff_pvalue(r: pd.Series, bench: pd.Series, rf: pd.Series, n_boot: int = 10000,
                       mean_block: float = 3.0, seed: int = 0) -> tuple[float, float]:
    """Stationary bootstrap on monthly excess returns. One-sided p for H0: SR(r) <= SR(bench)."""
    a = (to_monthly(r) - to_monthly(rf.reindex(r.index).fillna(0))).to_numpy()
    b = (to_monthly(bench.reindex(r.index)) - to_monthly(rf.reindex(r.index).fillna(0))).to_numpy()
    sr = lambda x: x.mean() / x.std() * np.sqrt(12)
    obs = sr(a) - sr(b)
    rng = np.random.default_rng(seed)
    n = len(a)
    diffs = np.empty(n_boot)
    p_new = 1 / mean_block
    for k in range(n_boot):
        idx = np.empty(n, dtype=int)
        idx[0] = rng.integers(n)
        jumps = rng.random(n) < p_new
        starts = rng.integers(n, size=n)
        for t in range(1, n):
            idx[t] = starts[t] if jumps[t] else (idx[t - 1] + 1) % n
        diffs[k] = sr(a[idx]) - sr(b[idx])
    p = float(np.mean(diffs - obs >= obs))
    return float(obs), p
