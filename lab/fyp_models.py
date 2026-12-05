"""Walk-forward models and evaluation for the Phase A/B ML comparison.

Protocol (pre-registered): reports/ml_comparison/PROTOCOL.md. Every model is retrained each January on rows whose
holding period ended before that year's first test decision (expanding window, purged), then scores that year.
Tuning, when used, selects hyper-parameters on the last 12 decisions *inside* each training window.
"""
from __future__ import annotations

import itertools
import time

import numpy as np
import pandas as pd

from lab import benchmark_eval as be
from lab import fyp_features as ff

FIRST_TEST = pd.Timestamp("2019-01-31")
LAST_TEST = pd.Timestamp("2026-08-31")
SUBPERIODS = {"2019-2021": ("2019-01-01", "2021-12-31"), "2022-2026": ("2022-01-01", "2026-12-31")}
_F2 = ff.PRICE_FEATURES + ff.FUND_FEATURES + ff.ANALYST_FEATURES          # Protocol 2: revisions roll-corrected
_F_RUN1 = [{"rev3_eps": "rev3_eps_v1", "rev3_rev": "rev3_rev_v1"}.get(c, c) for c in _F2]
SETS = {
    "P": ["r_" + c for c in ff.PRICE_FEATURES],
    "F": ["r_" + c for c in _F_RUN1],                                     # run1 (as originally run)
    "FR": ["r_" + c for c in _F_RUN1 + ff.REGIME_FEATURES],
    "F2": ["r_" + c for c in _F2],
}
MODELS = ["RIDGE", "RF", "XGB", "LMART", "MLP"]
DEFAULTS = {
    "RIDGE": {"alpha": 1.0},
    "ENET": {},
    "RF": {"max_depth": 6, "min_samples_leaf": 200},
    "XGB": {"max_depth": 3, "learning_rate": 0.05, "n_estimators": 300},
    "LMART": {"max_depth": 3, "learning_rate": 0.05, "n_estimators": 300},
    "MLP": {"hidden": (32, 16), "alpha": 1e-3},
}
GRIDS = {
    "RIDGE": {"alpha": [0.1, 1.0, 10.0, 100.0, 1000.0]},
    "RF": {"max_depth": [4, 6, 8], "min_samples_leaf": [100, 500]},
    "XGB": {"max_depth": [2, 3, 4], "learning_rate": [0.02, 0.05], "n_estimators": [200, 500]},
    "LMART": {"max_depth": [2, 3, 4], "learning_rate": [0.02, 0.05], "n_estimators": [200, 500]},
    "MLP": {"hidden": [(16,), (32, 16), (64, 32)], "alpha": [1e-4, 1e-2]},
}


# ------------------------------------------------------------------------------------ models
def _fit_predict(model: str, p: dict, tr: pd.DataFrame, te: pd.DataFrame, cols: list[str]) -> tuple[np.ndarray, dict]:
    X, y = tr[cols].to_numpy(np.float32), tr["target_rank"].to_numpy(np.float32)
    Xt = te[cols].to_numpy(np.float32)
    info: dict = {}
    if model == "ENET":
        # IR specification, identical to benchmark_eval run1: l1 ratios {0.1, 0.5, 0.9}, year-blocked CV in training
        from sklearn.linear_model import ElasticNetCV
        from sklearn.model_selection import GroupKFold
        order = np.argsort(tr["decision"].to_numpy(), kind="stable")
        years = tr["decision"].dt.year.to_numpy()[order]
        folds = list(GroupKFold(n_splits=min(5, len(np.unique(years)))).split(X[order], groups=years))
        m = ElasticNetCV(l1_ratio=[0.1, 0.5, 0.9], cv=folds, alphas=30, max_iter=5000).fit(X[order], y[order])
        info["importance"] = dict(zip(cols, m.coef_.round(5).tolist()))
        info["enet_alpha"], info["enet_l1"] = float(m.alpha_), float(m.l1_ratio_)
        return m.predict(Xt), info
    if model == "RIDGE":
        from sklearn.linear_model import Ridge
        m = Ridge(alpha=p["alpha"]).fit(X, y - 0.5)
        info["importance"] = dict(zip(cols, m.coef_.round(5).tolist()))
        return m.predict(Xt), info
    if model == "RF":
        from sklearn.ensemble import RandomForestRegressor
        m = RandomForestRegressor(n_estimators=300, max_depth=p["max_depth"], min_samples_leaf=p["min_samples_leaf"],
                                  max_features=0.33, n_jobs=-1, random_state=0).fit(X, y)
        info["importance"] = dict(zip(cols, m.feature_importances_.round(5).tolist()))
        return m.predict(Xt), info
    if model in ("XGB", "LMART"):
        from xgboost import XGBRanker, XGBRegressor
        kw = dict(n_estimators=p["n_estimators"], max_depth=p["max_depth"], learning_rate=p["learning_rate"],
                  subsample=0.8, colsample_bytree=0.8, min_child_weight=50, tree_method="hist", random_state=0, n_jobs=8)
        if model == "XGB":
            m = XGBRegressor(**kw).fit(X, y)
        else:
            order = np.argsort(tr["decision"].to_numpy(), kind="stable")
            qid = tr["decision"].rank(method="dense").to_numpy()[order].astype(int)
            grade = np.minimum((y[order] * 5).astype(int), 4)
            m = XGBRanker(objective="rank:ndcg", **kw).fit(X[order], grade, qid=qid)
        gain = m.get_booster().get_score(importance_type="gain")
        info["importance"] = {c: round(gain.get(f"f{i}", 0.0), 5) for i, c in enumerate(cols)}
        return m.predict(Xt), info
    if model == "MLP":
        from sklearn.neural_network import MLPRegressor
        preds = []
        for seed in (0, 1, 2):
            m = MLPRegressor(hidden_layer_sizes=p["hidden"], alpha=p["alpha"], learning_rate_init=1e-3,
                             early_stopping=True, validation_fraction=0.1, max_iter=200, random_state=seed)
            m.fit(X, y)
            preds.append(m.predict(Xt))
        return np.mean(preds, axis=0), info
    raise ValueError(model)


def _grid(model: str) -> list[dict]:
    g = GRIDS[model]
    return [dict(zip(g, v)) for v in itertools.product(*g.values())]


def monthly_ic(df: pd.DataFrame, score: pd.Series) -> pd.Series:
    """Spearman correlation of score with next-month return, per decision."""
    d = df.loc[score.index, ["decision", "target_rank"]].assign(s=score.values).dropna()
    d["sr"] = d.groupby("decision")["s"].rank(pct=True)
    return d.groupby("decision").apply(lambda g: g["sr"].corr(g["target_rank"]))


def train_rows(df: pd.DataFrame, first_test: pd.Timestamp) -> pd.DataFrame:
    """Rows whose holding period ended before the first test decision (no label overlap)."""
    return df[(df["exit_date"] < first_test) & df["target_rank"].notna()]


def tune(model: str, train: pd.DataFrame, cols: list[str]) -> tuple[dict, list[dict]]:
    """Pick hyper-parameters on the last 12 decisions of the training window (time-ordered, purged)."""
    decs = np.sort(train["decision"].unique())
    val_first = decs[-12]
    inner = train_rows(train, val_first)
    val = train[train["decision"] >= val_first]
    log = []
    for p in _grid(model):
        pred, _ = _fit_predict(model, p, inner, val, cols)
        ic = monthly_ic(val, pd.Series(pred, index=val.index))
        log.append({**{k: str(v) for k, v in p.items()}, "val_ic": float(ic.mean())})
    best = max(range(len(log)), key=lambda i: log[i]["val_ic"])
    return _grid(model)[best], log


def walk_forward(df: pd.DataFrame, model: str, cols: list[str], params: dict | None = None,
                 tuned: bool = False, first_test: pd.Timestamp | None = None,
                 last_test: pd.Timestamp | None = None) -> tuple[pd.Series, list[dict]]:
    """Yearly expanding-window refits; the test window defaults to the development sample (Phase C passes its own)."""
    first_test = FIRST_TEST if first_test is None else first_test
    last_test = LAST_TEST if last_test is None else last_test
    test_mask = df["decision"].between(first_test, last_test)
    scores = pd.Series(np.nan, index=df.index[test_mask])
    fits = []
    for year in range(first_test.year, last_test.year + 1):
        idx = df.index[test_mask & (df["decision"].dt.year == year)]
        first = df.loc[idx, "decision"].min()
        tr = train_rows(df, first)
        t0 = time.time()
        if tuned:
            p, log = tune(model, tr, cols)
        else:
            p, log = (params or DEFAULTS[model]), []
        pred, info = _fit_predict(model, p, tr, df.loc[idx], cols)
        scores.loc[idx] = pred
        fits.append({"model": model, "year": year, "train_rows": len(tr), "train_last_decision": str(tr.decision.max().date()),
                     "params": {k: str(v) for k, v in p.items()}, "tuning": log, "seconds": round(time.time() - t0, 1),
                     "constant_prediction": bool(np.nanstd(pred) < 1e-9), **info})
    return scores, fits


def ensemble(df: pd.DataFrame, scores: pd.DataFrame, members: list[str]) -> pd.Series:
    r = scores[members].join(df["decision"]).groupby("decision")[members].rank(pct=True)
    return r.mean(axis=1, skipna=False)


# -------------------------------------------------------------------------------- evaluation
def ic_summary(ic: pd.Series) -> dict:
    out = {"IC_mean": ic.mean(), "IC_t": be.nw_t(ic.dropna().values), "IC_pos": (ic > 0).mean(), "months": ic.notna().sum()}
    for name, (a, b) in SUBPERIODS.items():
        s = ic[(ic.index >= a) & (ic.index <= b)]
        out[f"IC_{name}"] = s.mean()
    out["reliable_signal"] = bool(out["IC_mean"] >= 0.02 and out["IC_t"] >= 2
                                  and np.sign(out["IC_2019-2021"]) == np.sign(out["IC_2022-2026"]) == 1)
    return out


def decile_spread(df: pd.DataFrame, score: pd.Series) -> pd.Series:
    d = df.loc[score.index, ["decision", "ret"]].assign(s=score.values).dropna()
    d["dec"] = d.groupby("decision")["s"].transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
    m = d.groupby(["decision", "dec"])["ret"].mean().unstack()
    return m[9] - m[0]


def momrisk(df: pd.DataFrame) -> pd.Series:
    """IR's transparent momentum-risk heuristic (same definition as benchmark_eval.score_heuristics)."""
    return (df["r_mom12_1"] + df["r_mom6_1"] + df["r_hi52"] - df["r_vol63"]) / 4


def one_class_per_company(df: pd.DataFrame, score: pd.Series) -> pd.Series:
    """Keep only the highest-scored share class of each company (PermID) per decision; others get NaN."""
    d = df.loc[score.index, ["decision", "permid"]].assign(s=score.values)
    best = d.sort_values("s", ascending=False).duplicated(["decision", "permid"])
    return score.where(~best.reindex(score.index).fillna(False).astype(bool))


def portfolio(df: pd.DataFrame, score: pd.Series, k: int, cost_bps: float = 10.0, haircut: float = 0.0,
              dedupe: bool = False) -> pd.DataFrame:
    if dedupe:
        score = one_class_per_company(df, score)
    d = df.loc[score.index].assign(spx_ret=df.loc[score.index, "mkt_ret"])
    return be.backtest(d, score, k, cost_bps=cost_bps, terminal_haircut=haircut)


def ndcg_at_k(df: pd.DataFrame, score: pd.Series, k: int) -> pd.Series:
    """Monthly NDCG@k. Relevance = within-month return quintile (0-4); gain 2^g - 1 (IR Table 11)."""
    d = df.loc[score.index, ["decision", "ret"]].assign(s=score.values).dropna()
    d["g"] = d.groupby("decision")["ret"].transform(lambda r: pd.qcut(r.rank(method="first"), 5, labels=False))
    disc = 1 / np.log2(np.arange(2, k + 2))

    def one(g):
        gain = 2.0 ** g["g"].to_numpy() - 1
        top = gain[np.argsort(-g["s"].to_numpy(), kind="stable")[:k]]
        ideal = np.sort(gain)[::-1][:k]
        return float((top * disc[:len(top)]).sum() / (ideal * disc[:len(ideal)]).sum())
    return d.groupby("decision").apply(one)


def monthly_pearson_ic(df: pd.DataFrame, score: pd.Series) -> pd.Series:
    """IC: Pearson correlation of the score's percentile with the raw return, per decision."""
    d = df.loc[score.index, ["decision", "ret"]].assign(s=score.values).dropna()
    d["sr"] = d.groupby("decision")["s"].rank(pct=True)
    return d.groupby("decision").apply(lambda g: g["sr"].corr(g["ret"]))


def hit_rate(df: pd.DataFrame, score: pd.Series, k: int = 10, dedupe: bool = True) -> pd.Series:
    """Share of the top-k whose return beat the S&P 500 TR over the same holding window."""
    if dedupe:
        score = one_class_per_company(df, score)
    d = df.loc[score.index, ["decision", "ret", "mkt_ret"]].assign(s=score.values).dropna()
    top = d.sort_values("s", ascending=False).groupby("decision").head(k)
    return top.assign(hit=top["ret"] > top["mkt_ret"]).groupby("decision")["hit"].mean()


def benchmark_returns(df: pd.DataFrame) -> pd.DataFrame:
    d = df[df["decision"].between(FIRST_TEST, LAST_TEST)]
    return pd.DataFrame({"SPX TR": d.groupby("decision")["mkt_ret"].first(),
                         "EW members": d.groupby("decision")["ret"].mean()})


def perf_table(returns: dict[str, pd.Series], bench: pd.Series) -> pd.DataFrame:
    rows = {}
    for name, r in returns.items():
        s = be.summarize(r.dropna(), bench.loc[r.dropna().index])
        rows[name] = s
    t = pd.DataFrame(rows).T
    return t[["CAGR", "vol", "sharpe", "maxDD", "excess_ann", "TE", "IR", "t_NW", "hit"]]
