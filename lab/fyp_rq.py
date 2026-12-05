"""RQ2 helpers for Protocol 2 (reports/fyp_final/PROTOCOL.md §3): regime-controlled exposure.

Exposure is decided at the decision close from data up to that close and held for the holding window (the session
after the decision to the session after the next decision, the same window as the labels). The rest earns the
3-month T-bill (FRED DTB3) over the same window.

- R1 (primary): e = 1 if the S&P 500 TR month-end level is >= its 10-month average, else 0.5.
- R2 (secondary): e = min(1, 16% / sigma), sigma = EWMA (half-life 21) annualised volatility of daily S&P 500 TR
  returns, exactly the Stage 1 estimator (lab/regime.ewma_vol).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from lab import benchmark_eval as be
from lab import fyp_models as fm
from lab.regime import ewma_vol

ROOT = Path(__file__).resolve().parents[1]
DTB3 = ROOT / "data/external/dtb3.csv"
VOL_TARGET = 0.16
R1_LOW = 0.5


def load_tbill(path: Path = DTB3) -> pd.Series:
    t = pd.read_csv(path, na_values=["."], parse_dates=["date"]).set_index("date")["value"].sort_index()
    return (t / 100).ffill()


def window_cash(tbill: pd.Series, sessions: pd.DatetimeIndex, entry: pd.Timestamp, exit_: pd.Timestamp) -> float:
    """T-bill return over the sessions after entry up to and including exit (daily accrual rate/252)."""
    s = sessions[(sessions > entry) & (sessions <= exit_)]
    r = tbill.reindex(tbill.index.union(s)).ffill().reindex(s)
    return float(np.prod(1 + r.to_numpy() / 252) - 1)


def r1_exposure(level: pd.Series, decisions: list[pd.Timestamp]) -> pd.Series:
    """10-month moving-average rule on month-end levels known at each decision."""
    out = {}
    for d in decisions:
        h = level[level.index <= d]
        me = h.groupby(h.index.to_period("M")).last()
        out[d] = 1.0 if me.iloc[-1] >= me.iloc[-10:].mean() else R1_LOW
    return pd.Series(out)


def r2_exposure(level: pd.Series, decisions: list[pd.Timestamp]) -> pd.Series:
    """Volatility target: min(1, 16% / EWMA vol) at the last close on or before each decision."""
    vol = ewma_vol(level.pct_change().dropna())
    return pd.Series({d: float(min(1.0, VOL_TARGET / vol[vol.index <= d].iloc[-1])) for d in decisions})


def overlay_index(base: pd.Series, x: pd.Series, cash: pd.Series, cost_bps: float = 10.0) -> pd.Series:
    """Index held at exposure x, the rest in T-bills; cost on the change in exposure (starts fully invested)."""
    dx = x.diff().abs().fillna((x.iloc[:1] - 1.0).abs())
    return x * base + (1 - x) * cash - dx * cost_bps / 1e4


def overlay_portfolio(panel: pd.DataFrame, score: pd.Series, k: int, x: pd.Series | None, cash: pd.Series,
                      cost_bps: float = 10.0) -> pd.DataFrame:
    """Top-k equal weight (one share class per company) scaled by x; cash part earns T-bills.

    Trading costs come from benchmark_eval.backtest, which charges them on the change in every stock weight,
    so changes in total exposure are costed there and are not charged twice.
    """
    s = fm.one_class_per_company(panel, score)
    d = panel.loc[s.index].assign(spx_ret=panel.loc[s.index, "mkt_ret"])
    bt = be.backtest(d, s, k, cost_bps=cost_bps, exposure=x)
    xx = bt["exposure"]
    bt["ret"] = bt["ret"] + (1 - xx) * cash.loc[bt.index]
    return bt


def metrics(r: pd.Series, rf: pd.Series) -> dict:
    ex = r - rf.loc[r.index]
    wealth = (1 + r).cumprod()
    down = np.sqrt((ex.clip(upper=0) ** 2).mean())
    cagr = wealth.iloc[-1] ** (12 / len(r)) - 1
    mdd = float((wealth / wealth.cummax() - 1).min())
    return {"CAGR": cagr, "vol": r.std() * np.sqrt(12), "Sharpe": ex.mean() / ex.std() * np.sqrt(12),
            "Sortino": ex.mean() / down * np.sqrt(12) if down > 0 else np.nan, "maxDD": mdd,
            "Calmar": cagr / abs(mdd) if mdd < 0 else np.nan}


def block_bootstrap(a: pd.Series, b: pd.Series, rf: pd.Series, block: int = 6, draws: int = 5000,
                    seed: int = 0) -> dict:
    """Circular block bootstrap of paired months: 90% intervals for Sharpe, Sortino and max-drawdown differences."""
    idx = a.index.intersection(b.index)
    A, B, R = a.loc[idx].to_numpy(), b.loc[idx].to_numpy(), rf.loc[idx].to_numpy()
    n = len(idx)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, size=(draws, int(np.ceil(n / block))))
    paths = ((starts[:, :, None] + np.arange(block)) % n).reshape(draws, -1)[:, :n]
    out = {k: [] for k in ("Sharpe", "Sortino", "maxDD")}
    for p in paths:
        ma = metrics(pd.Series(A[p]), pd.Series(R[p]))
        mb = metrics(pd.Series(B[p]), pd.Series(R[p]))
        for k in out:
            out[k].append(ma[k] - mb[k])
    point_a, point_b = metrics(a.loc[idx], rf), metrics(b.loc[idx], rf)
    return {k: (point_a[k] - point_b[k], float(np.nanpercentile(v, 5)), float(np.nanpercentile(v, 95)))
            for k, v in out.items()}


def rq2_verdict(boot: dict) -> str:
    ds, lo, _ = boot["Sharpe"]
    dso, dmdd = boot["Sortino"][0], boot["maxDD"][0]
    if ds > 0 and dso > 0 and dmdd > 0:          # maxDD is negative: a larger (less negative) value is a smaller drawdown
        return "improves risk-adjusted outcomes" if lo > 0 else "directional improvement"
    return "no improvement"


# ------------------------------------------------------------------------------- RQ3 (§4)
def _topk(panel: pd.DataFrame, score: pd.Series, k: int) -> dict:
    """Top-k RICs per decision (one share class per company)."""
    s = fm.one_class_per_company(panel, score)
    d = panel.loc[s.index, ["decision", "ric"]].assign(s=s.values).dropna()
    top = d.sort_values("s", ascending=False).groupby("decision").head(k)
    return {dec: set(g["ric"]) for dec, g in top.groupby("decision")}


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else np.nan


def reliability_indicators(panel: pd.DataFrame, scores: pd.DataFrame, ens: str, members: list[str],
                           raw_features: list[str], k: int = 10) -> pd.DataFrame:
    """Four monthly indicators for the ensemble's top-k, each computed from information at the decision."""
    tops = {m: _topk(panel, scores[m], k) for m in members}
    ens_top = _topk(panel, scores[ens], k)
    s = fm.one_class_per_company(panel, scores[ens])
    d = panel.loc[s.index, ["decision", "ric"] + raw_features].assign(s=s.values).dropna(subset=["s"])
    rows, prev = {}, None
    for dec, g in d.groupby("decision"):
        g = g.sort_values("s", ascending=False)
        pairs = [_jaccard(tops[a].get(dec, set()), tops[b].get(dec, set()))
                 for i, a in enumerate(members) for b in members[i + 1:]]
        sd = g["s"].std()
        top = ens_top.get(dec, set())
        rows[dec] = {
            "agreement": float(np.mean(pairs)),
            "margin": (g["s"].iloc[:k].mean() - g["s"].iloc[k:2 * k].mean()) / sd if sd > 0 else np.nan,
            "stability": len(top & prev) / k if prev is not None else np.nan,
            "data_quality": 1 - g[g["ric"].isin(top)][raw_features].isna().to_numpy().mean(),
        }
        prev = top
    return pd.DataFrame(rows).T


def expanding_percentile(x: pd.Series) -> pd.Series:
    """Percentile of each month's value among all months up to and including it (no future months)."""
    v = x.to_numpy(dtype=float)
    out = [np.nan if np.isnan(v[i]) else float(np.mean(v[:i + 1][~np.isnan(v[:i + 1])] <= v[i])) for i in range(len(v))]
    return pd.Series(out, index=x.index)


def reliability_states(composite: pd.Series, burn_in: int = 24) -> pd.Series:
    """normal / cautious / no strong recommendation, from expanding quantiles of EARLIER months' composites only."""
    states = {}
    vals = composite.to_numpy(dtype=float)
    for i, dec in enumerate(composite.index):
        past = vals[:i][~np.isnan(vals[:i])]
        if len(past) < burn_in or np.isnan(vals[i]):
            states[dec] = "burn-in"
            continue
        lo, hi = np.quantile(past, 1 / 3), np.quantile(past, 2 / 3)
        states[dec] = "normal" if vals[i] >= hi else ("no strong recommendation" if vals[i] <= lo else "cautious")
    return pd.Series(states)


def nw_spearman(a: pd.Series, b: pd.Series) -> tuple[float, float]:
    """Spearman correlation and a Newey-West t (mean of products of standardised ranks)."""
    idx = a.dropna().index.intersection(b.dropna().index)
    ra, rb = a.loc[idx].rank(), b.loc[idx].rank()
    za, zb = (ra - ra.mean()) / ra.std(), (rb - rb.mean()) / rb.std()
    u = (za * zb).to_numpy()
    return float(pd.Series(ra).corr(rb)), be.nw_t(u)


def block_bootstrap_group_diff(y: pd.Series, group: pd.Series, block: int = 6, draws: int = 5000,
                               seed: int = 0) -> tuple[float, float, float]:
    """Mean(y | group) - mean(y | not group): point estimate and 90% circular-block-bootstrap interval."""
    Y, G = y.to_numpy(dtype=float), group.to_numpy(dtype=bool)
    n = len(Y)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, size=(draws, int(np.ceil(n / block))))
    paths = ((starts[:, :, None] + np.arange(block)) % n).reshape(draws, -1)[:, :n]
    diffs = [Y[p][G[p]].mean() - Y[p][~G[p]].mean() for p in paths if G[p].any() and (~G[p]).any()]
    return float(Y[G].mean() - Y[~G].mean()), float(np.percentile(diffs, 5)), float(np.percentile(diffs, 95))


# ------------------------------------------------------------------------------- diagnostics (§9 A1)
EULER_GAMMA = 0.5772156649015329


def capm(r: pd.Series, mkt: pd.Series, rf: pd.Series, lags: int = 3) -> dict:
    """OLS of (r - rf) on (mkt - rf) with Newey-West (Bartlett) HAC standard errors; alpha annualised x12."""
    idx = r.dropna().index.intersection(mkt.dropna().index)
    y = (r.loc[idx] - rf.loc[idx]).to_numpy(float)
    x = (mkt.loc[idx] - rf.loc[idx]).to_numpy(float)
    X = np.column_stack([np.ones_like(x), x])
    n = len(y)
    b = np.linalg.solve(X.T @ X, X.T @ y)
    e = y - X @ b
    u = X * e[:, None]
    S = u.T @ u / n
    for L in range(1, lags + 1):
        G = u[L:].T @ u[:-L] / n
        S += (1 - L / (lags + 1)) * (G + G.T)
    Q = np.linalg.inv(X.T @ X / n)
    se = np.sqrt(np.diag(Q @ S @ Q / n))
    resid_vol = e.std(ddof=2) * np.sqrt(12)
    return {"beta": b[1], "beta_t": b[1] / se[1], "alpha_ann": 12 * b[0], "alpha_t": b[0] / se[0],
            "R2": 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean())), "resid_vol": resid_vol,
            "appraisal": 12 * b[0] / resid_vol, "months": n}


def vol_drag(r: pd.Series) -> dict:
    """Arithmetic return, drag 0.5*sigma^2, predicted vs actual log growth, CAGR (all annual)."""
    r = r.dropna()
    arith = 12 * r.mean()
    drag = 0.5 * 12 * r.var()
    log_g = 12 * np.log1p(r).mean()
    return {"arithmetic": arith, "drag": drag, "predicted log growth": arith - drag, "actual log growth": log_g,
            "CAGR": np.expm1(log_g)}


def _moments(x: np.ndarray) -> tuple[float, float, float]:
    sr = x.mean() / x.std(ddof=1)
    z = (x - x.mean()) / x.std(ddof=0)
    return float(sr), float((z ** 3).mean()), float((z ** 4).mean())


def psr(ex: pd.Series, sr_star: float = 0.0) -> float:
    """Probabilistic Sharpe ratio: P(true monthly SR > sr_star), non-normal returns (Bailey & Lopez de Prado 2012)."""
    from scipy.stats import norm
    x = ex.dropna().to_numpy(float)
    sr, g3, g4 = _moments(x)
    return float(norm.cdf((sr - sr_star) * np.sqrt(len(x) - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2)))


def sharpe_inference(ex: pd.Series, q: int = 12) -> dict:
    """Annual Sharpe, its non-normal standard error (Mertens 2002), Lo (2002) autocorrelation-adjusted Sharpe, PSR(0)."""
    x = ex.dropna().to_numpy(float)
    sr, g3, g4 = _moments(x)
    se_m = np.sqrt((1 - g3 * sr + (g4 - 1) / 4 * sr ** 2) / (len(x) - 1))
    rho = [pd.Series(x).autocorr(k) for k in range(1, q)]
    eta = q / np.sqrt(q + 2 * sum((q - k) * rk for k, rk in enumerate(rho, start=1)))
    return {"Sharpe": sr * np.sqrt(12), "SE": se_m * np.sqrt(12), "Lo-adjusted Sharpe": eta * sr,
            "skew": g3, "kurtosis": g4, "PSR(0)": psr(ex)}


def expected_max_sharpe(n_trials: int, var_sr: float) -> float:
    """Expected maximum of n_trials monthly Sharpe estimates with zero true skill (Bailey & Lopez de Prado 2014)."""
    from scipy.stats import norm
    if n_trials <= 1:
        return 0.0
    return float(np.sqrt(var_sr) * ((1 - EULER_GAMMA) * norm.ppf(1 - 1 / n_trials)
                                    + EULER_GAMMA * norm.ppf(1 - 1 / (n_trials * np.e))))


def deflated_sharpe(ex: pd.Series, n_trials: int, var_sr: float | None = None) -> dict:
    """DSR = PSR(SR*), SR* the expected best monthly Sharpe of n_trials null trials; var_sr defaults to 1/(T-1)."""
    T = ex.dropna().shape[0]
    v = 1 / (T - 1) if var_sr is None else var_sr
    s0 = expected_max_sharpe(n_trials, v)
    return {"SR* (annual)": s0 * np.sqrt(12), "DSR": psr(ex, s0), "N": n_trials, "V": v}


def a2_verdict(boot: dict, vol_strategy: float, vol_index: float) -> str:
    """§9 A2 verdict vs the index. boot = block_bootstrap(strategy, index, rf); maxDD diff > 0 = smaller drawdown."""
    ds, lo, _ = boot["Sharpe"]
    dmdd = boot["maxDD"][0]
    if ds > 0 and dmdd > 0:
        return "improves" if lo > 0 else "directional"
    if vol_strategy < vol_index and dmdd > 0:
        return "lower risk, lower Sharpe"
    return "no improvement"


# ------------------------------------------------------------------------- §9 A3 (E10, E11, E3)
A3_VOL_FEATURES = ["vol63", "down63", "idio126", "max21", "beta126", "logcap", "mkt_vol63"]
_A3_LOGGED = {"vol63", "down63", "idio126", "mkt_vol63"}


def inverse_vol_weights(top: pd.DataFrame) -> np.ndarray:
    """E10: raw weights 1 / vol63; a holding without vol63 takes the median vol63 of the other holdings."""
    v = top["vol63"].astype(float)
    v = v.fillna(v.median())
    return (1 / v).to_numpy()


def weighted_portfolio(panel: pd.DataFrame, score: pd.Series, k: int, cash: pd.Series, weight_fn=None,
                       x: pd.Series | None = None, cost_bps: float = 10.0) -> pd.DataFrame:
    """Top-k (one share class per company) with weights from `weight_fn(top)` (equal if None), scaled by exposure x.

    Same selection, drift and cost accounting as benchmark_eval.backtest (cost on the change in every stock weight,
    so exposure changes are costed once); the cash part earns T-bills. With weight_fn=None it equals
    overlay_portfolio.
    """
    s = fm.one_class_per_company(panel, score)
    d = panel.loc[s.index].assign(score=s.values).dropna(subset=["score", "ret"])
    d = d[d["decision"] >= be.FIRST_TEST]
    prev_w = pd.Series(dtype=float)
    recs = []
    for dec, g in d.groupby("decision"):
        top = g.nlargest(k, "score")
        e = 1.0 if x is None else float(x.loc[dec])
        raw = np.ones(len(top)) if weight_fn is None else np.asarray(weight_fn(top), float)
        w = pd.Series(e * raw / raw.sum(), index=top["ric"].values)
        r = top["ret"].to_numpy()
        allr = w.index.union(prev_w.index)
        turnover = (w.reindex(allr, fill_value=0) - prev_w.reindex(allr, fill_value=0)).abs().sum()
        gross = float((w * r).sum())
        grown = w * (1 + r)
        prev_w = grown[~top["terminal"].to_numpy()] / (1 + gross)
        recs.append({"decision": dec, "ret": gross - turnover * cost_bps / 1e4 + (1 - e) * cash.loc[dec],
                     "turnover": turnover, "exposure": e, "max_weight": float(w.max() / e) if e > 0 else np.nan})
    return pd.DataFrame(recs).set_index("decision")


def topk_holdings(panel: pd.DataFrame, score: pd.Series, k: int) -> dict:
    """The RICs weighted_portfolio holds at each decision (same selection)."""
    s = fm.one_class_per_company(panel, score)
    d = panel.loc[s.index].assign(score=s.values).dropna(subset=["score", "ret"])
    d = d[d["decision"] >= be.FIRST_TEST]
    return {dec: list(g.nlargest(k, "score")["ric"]) for dec, g in d.groupby("decision")}


def risk_matched_exposure(close: pd.DataFrame, level: pd.Series, holdings: dict, dec_session: dict,
                          window: int = 126) -> pd.DataFrame:
    """E11: e = min(1, sd(index) / sd(equal-weight holdings)) over the `window` sessions ending at the decision close.

    `close` is a wide frame of daily closes (sessions x RICs). A day's portfolio return is the mean over holdings with
    a return that day. Only closes up to and including the decision session are used.
    """
    rets = close.pct_change(fill_method=None)
    mret = level.reindex(close.index).pct_change(fill_method=None)
    out = {}
    for dec, rics in holdings.items():
        end = close.index.get_loc(dec_session[dec])
        sl = slice(end - window + 1, end + 1)
        port = rets.iloc[sl].reindex(columns=rics).mean(axis=1, skipna=True)
        sp, si = float(port.std()), float(mret.iloc[sl].std())
        out[dec] = {"sd_port": sp * np.sqrt(252), "sd_index": si * np.sqrt(252), "exposure": min(1.0, si / sp)}
    return pd.DataFrame(out).T


def realised_vol(close: pd.DataFrame, panel: pd.DataFrame, min_obs: int = 10) -> pd.Series:
    """E3 label: std of daily close-to-close returns from the entry session to the exit session (annualised)."""
    rets = close.pct_change(fill_method=None)
    pos = {d: i for i, d in enumerate(close.index)}
    out = pd.Series(np.nan, index=panel.index)
    for (e, x), g in panel.groupby(["entry_date", "exit_date"]):
        if e not in pos or x not in pos:
            continue
        seg = rets.iloc[pos[e] + 1: pos[x] + 1].reindex(columns=g["ric"].unique())
        sd = seg.std().where(seg.notna().sum() >= min_obs) * np.sqrt(252)
        out.loc[g.index] = g["ric"].map(sd).to_numpy()
    return out


def _vol_design(df: pd.DataFrame) -> np.ndarray:
    cols = [np.log(df[c].astype(float).clip(lower=1e-6)) if c in _A3_LOGGED else df[c].astype(float)
            for c in A3_VOL_FEATURES]
    return np.column_stack([np.ones(len(df)), *cols])


def vol_forecast(panel: pd.DataFrame, label: pd.Series) -> tuple[pd.Series, list[dict]]:
    """E3: walk-forward OLS of log realised vol on A3_VOL_FEATURES, refit each January (fyp_models.train_rows)."""
    df = panel.assign(_y=np.log(label))
    test_mask = df["decision"].between(fm.FIRST_TEST, fm.LAST_TEST)
    ok = df[A3_VOL_FEATURES].notna().all(axis=1)
    pred = pd.Series(np.nan, index=df.index[test_mask])
    fits = []
    for year in range(fm.FIRST_TEST.year, fm.LAST_TEST.year + 1):
        year_rows = df.index[test_mask & (df["decision"].dt.year == year)]
        if len(year_rows) == 0:
            continue
        idx = df.index[test_mask & (df["decision"].dt.year == year) & ok]
        first = df.loc[year_rows, "decision"].min()
        tr = fm.train_rows(df, first)
        tr = tr[tr[A3_VOL_FEATURES].notna().all(axis=1) & np.isfinite(tr["_y"])]
        beta, *_ = np.linalg.lstsq(_vol_design(tr), tr["_y"].to_numpy(), rcond=None)
        pred.loc[idx] = np.exp(_vol_design(df.loc[idx]) @ beta)
        fits.append({"year": year, "train_rows": len(tr), "train_last_exit": str(tr["exit_date"].max().date()),
                     **dict(zip(["const", *A3_VOL_FEATURES], np.round(beta, 4)))})
    return pred, fits


def vol_screen_score(panel: pd.DataFrame, score: pd.Series, forecast: pd.Series, pool: int = 20) -> pd.Series:
    """E3 score: within each decision's top-`pool` (one class per company, stocks with a forecast), rank by lowest
    forecast; everything outside the pool gets NaN. Feed to a top-10 portfolio."""
    s = fm.one_class_per_company(panel, score.where(forecast.reindex(score.index).notna()))
    d = panel.loc[s.index, ["decision"]].assign(s=s.values, f=forecast.reindex(s.index).values)
    d = d[panel.loc[s.index, "ret"].notna().to_numpy()].dropna()
    top = d.sort_values("s", ascending=False).groupby("decision").head(pool)
    return (-top["f"]).reindex(score.index)


def a3_verdict_vs_base(boot: dict, vol_strategy: float, vol_base: float) -> str:
    """A3 verdict against the base portfolio: Sharpe up, volatility down and drawdown smaller."""
    ds, lo, _ = boot["Sharpe"]
    dmdd = boot["maxDD"][0]
    if ds > 0 and vol_strategy < vol_base and dmdd > 0:
        return "improves the model" if lo > 0 else "directional"
    if vol_strategy < vol_base and dmdd > 0:
        return "lower risk, lower Sharpe"
    return "no improvement"
