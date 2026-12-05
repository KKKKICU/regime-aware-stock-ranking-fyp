"""Regime detection (statistical jump model) and exposure overlays.

Protocol: reports/regime_strategy/PROTOCOL_STAGE1.md. Pure numpy/pandas; no future data is
used for any state or exposure at date t (see tests/test_regime.py).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data/external"
TRAIN_WINDOW = 3000
LAMBDA_GRID = [0.0, 5.0, 15.0, 35.0, 50.0, 70.0, 150.0]
VAL_START, VAL_END = pd.Timestamp("1993-02-01"), pd.Timestamp("2007-12-31")
TEST_START = pd.Timestamp("2008-01-02")
VOL_TARGET = 0.16
BORROW_SPREAD = 0.01


# ----------------------------------------------------------------------------- data
def load_market() -> pd.DataFrame:
    """Daily frame: spy_ret (total return), gspc_ret (price), rf (daily T-bill), vix."""
    spy = pd.read_csv(EXT / "spy.csv", parse_dates=["date"]).set_index("date")
    gspc = pd.read_csv(EXT / "gspc.csv", parse_dates=["date"]).set_index("date")
    rf = pd.read_csv(EXT / "dtb3.csv", parse_dates=["date"]).set_index("date")["value"]
    vix = pd.read_csv(EXT / "vix.csv", parse_dates=["date"]).set_index("date")["value"]
    df = pd.DataFrame({"gspc": gspc["close"]}).sort_index()
    df["gspc_ret"] = df["gspc"].pct_change()
    df["spy_ret"] = spy["adj_close"].reindex(df.index).pct_change(fill_method=None)
    df["rf"] = rf.reindex(df.index).ffill() / 100 / 252
    df["vix"] = vix.reindex(df.index).ffill()
    return df.iloc[1:]


def jm_features(excess: pd.Series) -> pd.DataFrame:
    neg2 = (excess.clip(upper=0) ** 2)
    f = pd.DataFrame(index=excess.index)
    dd10 = np.sqrt(neg2.ewm(halflife=10).mean())
    f["log_dd10"] = np.log(dd10.clip(lower=1e-8))
    for hl in (20, 60):
        dd = np.sqrt(neg2.ewm(halflife=hl).mean()).clip(lower=1e-8)
        f[f"sortino{hl}"] = excess.ewm(halflife=hl).mean() / dd
    return f


# ------------------------------------------------------------------------ jump model
def _dp_states(L: np.ndarray, lam: float) -> np.ndarray:
    """Viterbi-style DP for K=2 with switching penalty lam; returns optimal states."""
    T = L.shape[0]
    back = np.zeros((T, 2), dtype=np.int8)
    v0, v1 = float(L[0, 0]), float(L[0, 1])
    l0, l1 = L[:, 0].tolist(), L[:, 1].tolist()
    for t in range(1, T):
        a, b = v0, v1 + lam
        if a <= b:
            n0, back[t, 0] = a, 0
        else:
            n0, back[t, 0] = b, 1
        a, b = v1, v0 + lam
        if a <= b:
            n1, back[t, 1] = a, 1
        else:
            n1, back[t, 1] = b, 0
        v0, v1 = n0 + l0[t], n1 + l1[t]
    s = np.empty(T, dtype=np.int8)
    s[-1] = 0 if v0 <= v1 else 1
    for t in range(T - 1, 0, -1):
        s[t - 1] = back[t, s[t]]
    return s


def _loss(X: np.ndarray, theta: np.ndarray) -> np.ndarray:
    return 0.5 * ((X[:, None, :] - theta[None, :, :]) ** 2).sum(axis=2)


def _kmeanspp(X: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    c0 = X[rng.integers(len(X))]
    d = ((X - c0) ** 2).sum(axis=1)
    c1 = X[rng.choice(len(X), p=d / d.sum())]
    return np.vstack([c0, c1])


def fit_jump_model(X: np.ndarray, lam: float, n_init: int = 10, max_iter: int = 20):
    best = None
    for seed in range(n_init):
        theta = _kmeanspp(X, np.random.default_rng(seed))
        s_prev = None
        for _ in range(max_iter):
            s = _dp_states(_loss(X, theta), lam)
            for k in (0, 1):
                if (s == k).any():
                    theta[k] = X[s == k].mean(axis=0)
            if s_prev is not None and np.array_equal(s, s_prev):
                break
            s_prev = s
        L = _loss(X, theta)
        obj = L[np.arange(len(X)), s].sum() + lam * np.count_nonzero(np.diff(s))
        if best is None or obj < best[0]:
            best = (obj, theta.copy(), s.copy())
    return best[1], best[2]


def _forward_argmin(L: np.ndarray, lam: float) -> np.ndarray:
    """Online state at each t: argmin of forward DP cost using data up to t only."""
    out = np.empty(len(L), dtype=np.int8)
    v0, v1 = float(L[0, 0]), float(L[0, 1])
    out[0] = 0 if v0 <= v1 else 1
    l0, l1 = L[:, 0].tolist(), L[:, 1].tolist()
    for t in range(1, len(L)):
        v0, v1 = min(v0, v1 + lam) + l0[t], min(v1, v0 + lam) + l1[t]
        out[t] = 0 if v0 <= v1 else 1
    return out


def online_regime(feat: pd.DataFrame, excess: pd.Series, lam: float, start: pd.Timestamp,
                  end: pd.Timestamp | None = None) -> pd.Series:
    """Bear indicator (1 = bear) for each day in [start, end], refit every January/July."""
    feat = feat.dropna()
    idx = feat.index
    end = end or idx[-1]
    days = idx[(idx >= start) & (idx <= end)]
    out = pd.Series(np.nan, index=days)
    half = days.year * 2 + (days.month > 6)
    bounds = list(pd.Series(days, index=days).groupby(half).first())  # first session per half-year
    for k, b in enumerate(bounds):
        nxt = bounds[k + 1] if k + 1 < len(bounds) else days[-1] + pd.Timedelta(days=1)
        seg_days = days[(days >= b) & (days < nxt)]
        if len(seg_days) == 0:
            continue
        i_fit_end = idx.searchsorted(b) - 1          # last session strictly before refit date
        win = slice(max(0, i_fit_end - TRAIN_WINDOW + 1), i_fit_end + 1)
        Xtr_raw = feat.iloc[win].to_numpy()
        mu, sd = Xtr_raw.mean(axis=0), Xtr_raw.std(axis=0)
        theta, s = fit_jump_model((Xtr_raw - mu) / sd, lam)
        ex = excess.reindex(feat.index[win]).to_numpy()
        bull = 0 if np.nansum(ex[s == 0]) >= np.nansum(ex[s == 1]) else 1
        i_last = idx.get_loc(seg_days[-1])
        Xall = (feat.iloc[win.start: i_last + 1].to_numpy() - mu) / sd
        states = _forward_argmin(_loss(Xall, theta), lam)
        st = pd.Series(states, index=feat.index[win.start: i_last + 1]).loc[seg_days]
        out.loc[seg_days] = (st != bull).astype(float).values
    return out


# ---------------------------------------------------------------------- exposures
def ewma_vol(ret: pd.Series, halflife: int = 21) -> pd.Series:
    return np.sqrt((ret ** 2).ewm(halflife=halflife).mean() * 252)


def ma_signal(price: pd.Series, months: int = 10) -> pd.Series:
    """1 if month-end close >= its 10-month average; held until the next month-end."""
    me = price.groupby(price.index.to_period("M")).tail(1)
    sig = (me >= me.rolling(months).mean()).astype(float).where(me.rolling(months).count() == months)
    return sig.reindex(price.index).ffill()


def apply_band(target: pd.Series, band: float = 0.10) -> pd.Series:
    """Only move exposure when the change is >= band; moves to/from zero (regime) always execute."""
    vals, cur = [], np.nan
    for x in target.to_numpy():
        if np.isnan(cur) or abs(x - cur) >= band or x == 0 or cur == 0:
            cur = x
        vals.append(cur)
    return pd.Series(vals, index=target.index)


def simulate(exposure: pd.Series, asset_ret: pd.Series, rf: pd.Series, cost_bps: float = 10.0,
             borrow_spread: float = BORROW_SPREAD) -> pd.DataFrame:
    """Exposure decided at close t applies to the return of day t+2 (one-day delay)."""
    e = exposure.shift(1)                     # position set at close t+1 ...
    held = e.shift(1)                         # ... earns day t+2's return
    trade = e.diff().abs().fillna(e.abs())    # traded at close t+1, cost charged that day
    fin = rf + np.where(held > 1, borrow_spread / 252, 0.0)
    gross = held * asset_ret + (1 - held) * fin
    net = gross - trade * cost_bps / 1e4
    return pd.DataFrame({"ret": net, "exposure": held, "turnover": trade}).dropna()
