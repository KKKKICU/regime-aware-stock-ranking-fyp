"""Out-of-sample benchmark evaluation of monthly S&P 500 ranking strategies.

Protocol (pre-registered): reports/benchmark_eval/PROTOCOL.md.
Self-contained: reads the LSEG staging SQLite + the historical-coverage
membership file; does not modify any existing artifact.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STAGING = ROOT / "data/lseg/snapshots/66d5c0c2d8af723b0ad2/staging.sqlite"
ELIGIBILITY = ROOT / "reports/historical_coverage/run3/security_month_eligibility.csv"

FEATURES = [
    "mom12_1", "mom6_1", "mom1", "vol63", "down63", "mdd252", "beta126", "idio126",
    "hi52", "logcap", "logdvol", "max21",
]
FIRST_TEST = pd.Timestamp("2019-01-31")
COST_BPS = 10.0
TERMINAL_GAP = 5  # sessions between last close and exit that mark a terminal exit


# ----------------------------------------------------------------------------- data
@dataclass
class Panel:
    close: pd.DataFrame      # sessions x ric (raw, NaN where no quote)
    cap: pd.DataFrame
    dvol: pd.DataFrame
    spx: pd.Series
    members: dict            # decision Timestamp -> set of ric


def load_panel(market: str = "sp500") -> Panel:
    con = sqlite3.connect(STAGING)
    p = pd.read_sql(
        "select ric, date, close, capitalization, volume from prices where market=?",
        con, params=(market,))
    b = pd.read_sql(
        "select date, value from benchmark where ric=? and field='Price Close'",
        con, params=(".SPX" if market == "sp500" else ".NDX",))
    con.close()
    p = p.dropna(subset=["close"]).drop_duplicates(["ric", "date"])
    p["date"] = pd.to_datetime(p["date"])
    close = p.pivot(index="date", columns="ric", values="close").sort_index()
    cap = p.pivot(index="date", columns="ric", values="capitalization").reindex(close.index)
    vol = p.pivot(index="date", columns="ric", values="volume").reindex(close.index)
    b["date"] = pd.to_datetime(b["date"])
    spx = b.dropna().drop_duplicates("date").set_index("date")["value"].sort_index()
    sessions = close.index.intersection(spx.index)
    close, cap, vol, spx = close.loc[sessions], cap.loc[sessions], vol.loc[sessions], spx.loc[sessions]

    e = pd.read_csv(ELIGIBILITY, usecols=["market", "decision", "ric", "observed_member",
                                          "membership_uncertain"], low_memory=False)
    e = e[(e.market == market) & e.observed_member.astype(bool) & ~e.membership_uncertain.astype(bool)]
    members = {pd.Timestamp(d): set(g.ric) for d, g in e.groupby("decision")}
    return Panel(close, cap, close * vol, spx, members)


def session_on_or_before(idx: pd.DatetimeIndex, d: pd.Timestamp) -> int:
    return int(idx.searchsorted(d, side="right")) - 1


# ------------------------------------------------------------------------- features
def features_at(panel: Panel, i: int, rics: list[str]) -> pd.DataFrame:
    """Raw features at session index i using closes up to and including i."""
    c = panel.close[rics].iloc[max(0, i - 252): i + 1]
    m = panel.spx.iloc[max(0, i - 252): i + 1]
    ok = (c.notna().sum() >= 200) & c.iloc[-1].notna()
    c = c.loc[:, ok].ffill()
    r = c.pct_change().iloc[1:]
    mr = m.pct_change().iloc[1:]
    out = pd.DataFrame(index=c.columns)
    p = c.iloc[-1]
    out["mom12_1"] = c.iloc[-22] / c.iloc[0] - 1
    out["mom6_1"] = c.iloc[-22] / c.iloc[-127] - 1
    out["mom1"] = p / c.iloc[-22] - 1
    r63 = r.iloc[-63:]
    out["vol63"] = r63.std()
    out["down63"] = np.sqrt((r63.clip(upper=0) ** 2).mean())
    out["mdd252"] = (c / c.cummax() - 1).min()
    r126, m126 = r.iloc[-126:], mr.iloc[-126:]
    mv = m126.var()
    beta = r126.apply(lambda s: s.cov(m126)) / mv
    out["beta126"] = beta
    out["idio126"] = np.sqrt((r126.var() - beta ** 2 * mv).clip(lower=0))
    out["hi52"] = p / c.max()
    capi = panel.cap[c.columns].iloc[max(0, i - 5): i + 1].ffill().iloc[-1]
    out["logcap"] = np.log(capi.where(capi > 0))
    out["logdvol"] = np.log(panel.dvol[c.columns].iloc[i - 62: i + 1].mean().where(lambda s: s > 0))
    out["max21"] = r.iloc[-21:].max()
    out["cap"] = capi
    return out


def forward_returns(panel: Panel, entry: int, exit_: int, rics) -> pd.DataFrame:
    """Entry close at session `entry`; exit at `exit_` or last available close."""
    seg = panel.close[list(rics)].iloc[entry: exit_ + 1]
    p0 = panel.close[list(rics)].iloc[max(0, entry - 5): entry + 1].ffill().iloc[-1]
    last_idx = seg.notna()[::-1].idxmax()  # last valid date in window
    pos = {d: k for k, d in enumerate(seg.index)}
    gap = pd.Series({ric: (len(seg) - 1) - pos[last_idx[ric]] for ric in seg.columns})
    p1 = seg.ffill().iloc[-1]
    ret = p1 / p0 - 1
    has_any = seg.notna().any()
    return pd.DataFrame({"ret": ret.where(has_any & p0.notna()),
                         "terminal": (gap > TERMINAL_GAP) & has_any})


def build_dataset(panel: Panel) -> pd.DataFrame:
    idx = panel.close.index
    decisions = sorted(d for d in panel.members if d <= idx[-1])
    rows = []
    for k, d in enumerate(decisions[:-1]):
        i = session_on_or_before(idx, d)
        if i < 252:
            continue
        nxt = decisions[k + 1]
        j = session_on_or_before(idx, nxt)
        entry, exit_ = i + 1, j + 1
        if exit_ >= len(idx):
            break
        rics = sorted(r for r in panel.members[d] if r in panel.close.columns)
        f = features_at(panel, i, rics)
        fr = forward_returns(panel, entry, exit_, f.index)
        f = f.join(fr)
        f["decision"] = d
        f["entry_date"], f["exit_date"] = idx[entry], idx[exit_]
        f["spx_ret"] = panel.spx.iloc[exit_] / panel.spx.iloc[entry] - 1
        f["spx_level"] = panel.spx.iloc[i]
        rows.append(f.rename_axis("ric").reset_index())
    df = pd.concat(rows, ignore_index=True)
    ranks = df.groupby("decision")[FEATURES].rank(pct=True).fillna(0.5)
    for col in FEATURES:
        df["r_" + col] = ranks[col]
    df["target_rank"] = df.groupby("decision")["ret"].rank(pct=True)
    return df


# --------------------------------------------------------------------------- models
RCOLS = ["r_" + c for c in FEATURES]


def score_heuristics(df: pd.DataFrame) -> pd.DataFrame:
    s = pd.DataFrame(index=df.index)
    s["MOM"] = df["r_mom12_1"]
    s["MOMRISK"] = (df["r_mom12_1"] + df["r_mom6_1"] + df["r_hi52"] - df["r_vol63"]) / 4
    return s


def fit_predict_ml(train: pd.DataFrame, test: pd.DataFrame) -> pd.DataFrame:
    from sklearn.linear_model import ElasticNetCV
    from sklearn.model_selection import GroupKFold
    from xgboost import XGBRanker

    tr = train.dropna(subset=["target_rank"]).sort_values("decision")
    years = tr["decision"].dt.year
    n_splits = min(5, years.nunique())
    folds = list(GroupKFold(n_splits=n_splits).split(tr[RCOLS], groups=years))
    en = ElasticNetCV(l1_ratio=[0.1, 0.5, 0.9], cv=folds, alphas=30, max_iter=5000)
    en.fit(tr[RCOLS], tr["target_rank"])

    grade = np.minimum((tr["target_rank"] * 5).astype(int), 4)
    qid = tr["decision"].rank(method="dense").astype(int)
    rk = XGBRanker(objective="rank:ndcg", n_estimators=300, max_depth=3, learning_rate=0.05,
                   subsample=0.8, colsample_bytree=0.8, min_child_weight=50,
                   tree_method="hist", random_state=0, n_jobs=4)
    rk.fit(tr[RCOLS], grade, qid=qid)
    out = pd.DataFrame(index=test.index)
    out["ENET"] = en.predict(test[RCOLS])
    out["LMART"] = rk.predict(test[RCOLS])
    out.attrs["enet_coef"] = dict(zip(RCOLS, en.coef_.round(4)))
    out.attrs["enet_alpha"] = float(en.alpha_)
    out.attrs["enet_l1"] = float(en.l1_ratio_)
    out.attrs["lmart_gain"] = rk.get_booster().get_score(importance_type="gain")
    return out


def walk_forward(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    scores = score_heuristics(df)
    scores["ENET"] = np.nan
    scores["LMART"] = np.nan
    fits = []
    test_dec = sorted(d for d in df["decision"].unique() if d >= FIRST_TEST)
    for year in sorted({d.year for d in test_dec}):
        first = min(d for d in test_dec if d.year == year)
        train = df[df["exit_date"] < first]
        mask = (df["decision"].dt.year == year) & (df["decision"] >= FIRST_TEST)
        pred = fit_predict_ml(train, df[mask])
        scores.loc[mask, ["ENET", "LMART"]] = pred[["ENET", "LMART"]]
        fits.append({"year": year, "train_rows": len(train),
                     "train_first": str(train.decision.min().date()),
                     "train_last": str(train.decision.max().date()),
                     "enet_alpha": pred.attrs["enet_alpha"], "enet_l1": pred.attrs["enet_l1"],
                     "enet_coef": pred.attrs["enet_coef"], "lmart_gain": pred.attrs["lmart_gain"]})
    scores["decision"] = df["decision"]
    ranked = scores.groupby("decision")[["MOMRISK", "ENET", "LMART"]].rank(pct=True)
    scores["ENSEMBLE"] = ranked.mean(axis=1, skipna=False)
    return scores.drop(columns="decision"), fits


# ------------------------------------------------------------------------ portfolio
def backtest(df: pd.DataFrame, score: pd.Series, k: int, cost_bps: float = COST_BPS,
             exposure: pd.Series | None = None, terminal_haircut: float = 0.0) -> pd.DataFrame:
    """Monthly top-k equal-weight long-only; drifted-weight turnover costs."""
    d = df.assign(score=score).dropna(subset=["score", "ret"])
    d = d[d["decision"] >= FIRST_TEST]
    prev_w = pd.Series(dtype=float)  # end-of-month drifted weights (risky part)
    recs = []
    for dec, g in d.groupby("decision"):
        top = g.nlargest(k, "score")
        x = 1.0 if exposure is None else float(exposure.loc[dec])
        r = top["ret"] - terminal_haircut * top["terminal"].astype(float)
        w = pd.Series(x / len(top), index=top["ric"].values)
        allr = w.index.union(prev_w.index)
        turnover = (w.reindex(allr, fill_value=0) - prev_w.reindex(allr, fill_value=0)).abs().sum()
        gross = float((w * r.values).sum())
        cost = turnover * cost_bps / 1e4
        grown = w * (1 + r.values)
        alive = ~top["terminal"].values
        prev_w = grown[alive] / (1 + gross)
        recs.append({"decision": dec, "ret": gross - cost, "gross": gross, "turnover": turnover,
                     "spx": g["spx_ret"].iloc[0], "n_terminal": int(top["terminal"].sum()),
                     "exposure": x})
    return pd.DataFrame(recs).set_index("decision")


def regime_exposure(df: pd.DataFrame) -> pd.Series:
    lvl = df.groupby("decision")["spx_level"].first().sort_index()
    sma = lvl.rolling(10, min_periods=10).mean()
    return pd.Series(np.where(lvl < sma, 0.5, 1.0), index=lvl.index)


# -------------------------------------------------------------------------- metrics
def nw_t(ret: np.ndarray, lags: int = 3) -> float:
    ret = np.asarray(ret, float)
    n = len(ret)
    mu = ret.mean()
    x = ret - mu
    s = x @ x / n
    for L in range(1, lags + 1):
        s += 2 * (1 - L / (lags + 1)) * (x[L:] @ x[:-L]) / n
    return float(mu / np.sqrt(s / n))


def summarize(r: pd.Series, bench: pd.Series) -> dict:
    n = len(r)
    wealth = (1 + r).cumprod()
    ex = r - bench
    return {
        "months": n,
        "CAGR": wealth.iloc[-1] ** (12 / n) - 1,
        "vol": r.std() * np.sqrt(12),
        "sharpe": r.mean() / r.std() * np.sqrt(12),
        "maxDD": float((wealth / wealth.cummax() - 1).min()),
        "excess_ann": ((1 + r).prod() ** (12 / n)) - ((1 + bench).prod() ** (12 / n)),
        "TE": ex.std() * np.sqrt(12),
        "IR": ex.mean() / ex.std() * np.sqrt(12) if ex.std() > 0 else np.nan,
        "t_NW": nw_t(ex.values) if ex.std() > 0 else np.nan,
        "hit": float((ex > 0).mean()),
    }


def rank_ic(df: pd.DataFrame, scores: pd.DataFrame) -> pd.DataFrame:
    d = df[["decision", "ret"]].join(scores)
    d = d[d["decision"] >= FIRST_TEST].dropna(subset=["ret"])
    out = {}
    for m in scores.columns:
        ic = d.groupby("decision").apply(lambda g: g[m].corr(g["ret"], method="spearman"))
        out[m] = {"IC_mean": ic.mean(), "IC_t": ic.mean() / ic.std() * np.sqrt(len(ic)),
                  "IC_pos": (ic > 0).mean()}
    return pd.DataFrame(out).T


def index_reconstruction_check(df: pd.DataFrame) -> dict:
    d = df.dropna(subset=["ret", "cap"])
    cw = d.groupby("decision").apply(lambda g: np.average(g["ret"], weights=g["cap"]))
    spx = df.groupby("decision")["spx_ret"].first().loc[cw.index]
    diff = cw - spx
    return {"months": len(cw), "corr": float(cw.corr(spx)),
            "TE_ann": float(diff.std() * np.sqrt(12)), "mean_diff_ann": float(diff.mean() * 12)}
