"""SHAP explanations for the FYP models (IR §2.4.5, §3.5.8 and FR8: "stored coefficient / SHAP evidence").

Display only. Nothing here changes a score, a pick or a portfolio, so no strategy variant is added.

- The IR chose SHAP for global summaries and local tree-model attributions, and signed coefficients for the linear
  model. So SHAP is computed for the tree models (RF, XGB, LambdaMART) with exact TreeSHAP, and for Ridge with the
  exact linear SHAP formula coef_j * (x_j - training mean_j). The MLP is not covered (the IR did not promise it,
  and sampling-based SHAP for it would be an approximation); the monthly surrogate in fyp_explain still covers it.
- Every model is refitted exactly as fyp_models.walk_forward fits it, and the refit must reproduce the stored
  walk-forward scores before any SHAP value is used, so the explanations belong to the models that were evaluated.
- SHAP explains the fitted model, not the market: an attribution is an association, not a cause (IR §2.2.6).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab import fyp_models as fm

SHAP_MODELS = ["RIDGE", "RF", "XGB", "LMART"]


def fit(model: str, p: dict, tr: pd.DataFrame, cols: list[str]):
    """The estimator fyp_models._fit_predict builds for `model` (same data, parameters and seeds)."""
    X, y = tr[cols].to_numpy(np.float32), tr["target_rank"].to_numpy(np.float32)
    if model == "RIDGE":
        from sklearn.linear_model import Ridge
        return Ridge(alpha=p["alpha"]).fit(X, y - 0.5)
    if model == "RF":
        from sklearn.ensemble import RandomForestRegressor
        return RandomForestRegressor(n_estimators=300, max_depth=p["max_depth"], min_samples_leaf=p["min_samples_leaf"],
                                     max_features=0.33, n_jobs=-1, random_state=0).fit(X, y)
    if model in ("XGB", "LMART"):
        from xgboost import XGBRanker, XGBRegressor
        kw = dict(n_estimators=p["n_estimators"], max_depth=p["max_depth"], learning_rate=p["learning_rate"],
                  subsample=0.8, colsample_bytree=0.8, min_child_weight=50, tree_method="hist", random_state=0, n_jobs=8)
        if model == "XGB":
            return XGBRegressor(**kw).fit(X, y)
        order = np.argsort(tr["decision"].to_numpy(), kind="stable")
        qid = tr["decision"].rank(method="dense").to_numpy()[order].astype(int)
        grade = np.minimum((y[order] * 5).astype(int), 4)
        return XGBRanker(objective="rank:ndcg", **kw).fit(X[order], grade, qid=qid)
    raise ValueError(f"no SHAP for {model}")


def shap_values(model: str, est, X: np.ndarray, train_mean: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(contributions n x p, base value per row). Contributions + base = the model's raw output for each row."""
    X = np.asarray(X, dtype=np.float32)
    if model == "RIDGE":
        contrib = (X - train_mean) * est.coef_
        base = np.full(len(X), float(est.intercept_ + train_mean @ est.coef_))
        return contrib, base
    if model in ("XGB", "LMART"):
        import xgboost as xgb
        out = est.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)
        return out[:, :-1], out[:, -1]
    if model == "RF":
        import shap
        ex = shap.TreeExplainer(est)
        contrib = ex.shap_values(X, check_additivity=False)
        return np.asarray(contrib), np.full(len(X), float(np.ravel(ex.expected_value)[0]))
    raise ValueError(model)


def raw_output(model: str, est, X: np.ndarray) -> np.ndarray:
    """What the SHAP values add up to (for XGBoost: the margin, which equals predict() for these objectives)."""
    if model in ("XGB", "LMART"):
        import xgboost as xgb
        return est.get_booster().predict(xgb.DMatrix(np.asarray(X, dtype=np.float32)), output_margin=True)
    return est.predict(np.asarray(X, dtype=np.float32))


def global_summary(contrib: np.ndarray, cols: list[str]) -> pd.DataFrame:
    """Mean |SHAP| per feature and its share of the total: the IR's 'fold-specific SHAP summary'."""
    m = np.abs(contrib).mean(axis=0)
    return pd.DataFrame({"feature": [c.removeprefix("r_") for c in cols], "mean_abs": m, "share": m / m.sum()})


def top_features(v: pd.Series, n: int = 3) -> list[str]:
    """The n features pushing a stock up the list the most."""
    return list(v.sort_values(ascending=False).index[:n])


def agreement(shap_row: pd.Series, surrogate_row: pd.Series, n: int = 3) -> tuple[float, int]:
    """Spearman correlation of two attribution vectors over the shared features, and the overlap of their top n."""
    both = pd.concat([shap_row, surrogate_row], axis=1, join="inner").dropna()
    rho = float(both.iloc[:, 0].rank().corr(both.iloc[:, 1].rank())) if len(both) > 2 else np.nan
    return rho, len(set(top_features(both.iloc[:, 0], n)) & set(top_features(both.iloc[:, 1], n)))


def year_to_year(summary: pd.DataFrame) -> pd.DataFrame:
    """Spearman correlation of each model's global SHAP importance between consecutive refit years."""
    rows = []
    for m, g in summary.groupby("model"):
        piv = g.pivot(index="feature", columns="year", values="mean_abs")
        ys = sorted(piv.columns)
        for a, b in zip(ys, ys[1:]):
            rows.append({"model": m, "year_from": a, "year_to": b, "spearman": float(piv[a].rank().corr(piv[b].rank()))})
    return pd.DataFrame(rows)


def driver_persistence(local: pd.DataFrame, n: int = 3) -> pd.DataFrame:
    """For stocks picked in consecutive months: how many of their top-n drivers stayed the same (per explainer).

    `local` has columns decision, ric, explainer, feature, value (one row per feature)."""
    rows = []
    decs = sorted(local["decision"].unique())
    nxt = dict(zip(decs, decs[1:]))
    tops = {k: top_features(g.set_index("feature")["value"], n)
            for k, g in local.groupby(["explainer", "decision", "ric"])}
    for (ex, dec, ric), t in tops.items():
        later = tops.get((ex, nxt.get(dec), ric))
        if later is not None:
            rows.append({"explainer": ex, "decision": dec, "ric": ric, "same_top": len(set(t) & set(later))})
    return pd.DataFrame(rows)


def reproduce_check(model: str, est, rows: pd.DataFrame, cols: list[str], stored: pd.Series) -> float:
    """Largest gap between the refit's predictions and the stored walk-forward scores (must be ~0)."""
    pred = est.predict(rows[cols].to_numpy(np.float32))
    return float(np.nanmax(np.abs(pred - stored.loc[rows.index].to_numpy())))


__all__ = ["SHAP_MODELS", "fit", "shap_values", "raw_output", "global_summary", "agreement", "year_to_year",
           "driver_persistence", "reproduce_check", "fm"]
