"""Explanations for the FYP ensemble's picks (IR Objective 4: explainable recommendations).

Display only. Nothing here changes a score, a pick or a portfolio, so no strategy variant is added.

- Global: each refit year's Ridge coefficients and the tree models' feature importances, taken from the stored
  walk-forward fits (reports/fyp_final/dev/fits_rq1.json). The MLP has no built-in importance and is not shown.
- Per pick: the ensemble averages the percentile ranks of five models, so it has no coefficients of its own. Each
  month a linear surrogate is fitted to that month's ensemble scores on the 38 feature ranks (one cross-section,
  information at the decision only). A stock's contribution from feature j is b_j * (x_ij - mean_j). The
  contributions sum to the surrogate's prediction minus the month's average, and the surrogate's R^2 says how much
  of the ensemble ranking the explanation captures.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab import fyp_features as ff

F2_RAW = ff.PRICE_FEATURES + ff.FUND_FEATURES + ff.ANALYST_FEATURES
F2 = ["r_" + c for c in F2_RAW]

# plain-language name of each feature: what a HIGH value means (ranks are percentiles within the month)
FEATURE_INFO: dict[str, tuple[str, str]] = {
    "mom12_1": ("Price", "12-month price momentum"),
    "mom6_1": ("Price", "6-month price momentum"),
    "mom1": ("Price", "last month's return"),
    "vol63": ("Price", "recent volatility"),
    "down63": ("Price", "recent downside volatility"),
    "mdd252": ("Price", "1-year maximum fall"),
    "beta126": ("Price", "market beta"),
    "idio126": ("Price", "stock-specific volatility"),
    "hi52": ("Price", "closeness to 52-week high"),
    "logcap": ("Price", "company size"),
    "logdvol": ("Price", "trading volume"),
    "max21": ("Price", "biggest one-day jump last month"),
    "bm": ("Fundamental", "book-to-market (value)"),
    "ep": ("Fundamental", "earnings yield"),
    "sp": ("Fundamental", "sales yield"),
    "cfp": ("Fundamental", "cash-flow yield"),
    "roa": ("Fundamental", "return on assets"),
    "roe": ("Fundamental", "return on equity"),
    "gpa": ("Fundamental", "gross profitability"),
    "opm": ("Fundamental", "operating margin"),
    "accruals": ("Fundamental", "accruals"),
    "agr": ("Fundamental", "asset growth"),
    "sgr": ("Fundamental", "sales growth"),
    "lev": ("Fundamental", "leverage (debt / assets)"),
    "capex_ta": ("Fundamental", "capital spending"),
    "cash_ta": ("Fundamental", "cash holdings"),
    "curr": ("Fundamental", "current ratio"),
    "eps_chg": ("Fundamental", "year-on-year earnings change"),
    "fy1_ep": ("Analyst", "forward earnings yield"),
    "rev3_eps": ("Analyst", "upward earnings-forecast revisions"),
    "rev3_rev": ("Analyst", "upward revenue-forecast revisions"),
    "disp": ("Analyst", "analyst disagreement"),
    "log_nest": ("Analyst", "analyst coverage"),
    "fy2_g": ("Analyst", "expected next-year earnings growth"),
    "rec_mean": ("Analyst", "analyst rating (1 = strong buy, 5 = sell)"),
    "rec_chg3": ("Analyst", "3-month change in analyst rating"),
    "tp_up": ("Analyst", "price-target upside"),
    "ltg": ("Analyst", "long-term growth forecast"),
}
assert set(FEATURE_INFO) == set(F2_RAW)
# features whose high rank reads the wrong way round in plain words: (low-rank phrase, high-rank phrase)
PHRASES = {
    "mdd252": ("a large fall over the past year", "a small fall over the past year"),
    "rec_mean": ("strong analyst buy ratings", "weak analyst ratings"),
    "rec_chg3": ("recent analyst upgrades", "recent analyst downgrades"),
}


def label(feature: str) -> str:
    return FEATURE_INFO[feature.removeprefix("r_")][1]


def group(feature: str) -> str:
    return FEATURE_INFO[feature.removeprefix("r_")][0]


# ---------------------------------------------------------------------------------------------- global
def global_importance(fits: list[dict]) -> pd.DataFrame:
    """Long table (model, year, feature, value, share) from the stored walk-forward fits.

    `value` is the Ridge coefficient (signed) or the tree importance (RF impurity, XGB/LambdaMART gain). `share` is
    |value| as a fraction of the model-year total, so the models can be compared on one scale.
    """
    rows = []
    for f in fits:
        if f["model"] not in ("RIDGE", "RF", "XGB", "LMART") or not f.get("importance"):
            continue
        imp = {k.removeprefix("r_"): float(v) for k, v in f["importance"].items()}
        tot = sum(abs(v) for v in imp.values())
        for k, v in imp.items():
            rows.append({"model": f["model"], "year": int(f["year"]), "feature": k, "value": v,
                         "share": abs(v) / tot if tot > 0 else np.nan})
    return pd.DataFrame(rows, columns=["model", "year", "feature", "value", "share"])


# --------------------------------------------------------------------------------------------- per pick
def surrogate(rows: pd.DataFrame, score: pd.Series, cols: list[str] = F2) -> tuple[pd.Series, float, pd.DataFrame]:
    """Linear surrogate of one month's scores: (coefficients, R^2, contributions per stock and feature).

    `rows` holds one decision. Missing ranks are set to 0.5, the neutral value the models were trained with.
    """
    s = score.reindex(rows.index)
    ok = s.notna()
    X = rows.loc[ok, cols].fillna(0.5).to_numpy(float)
    y = s[ok].to_numpy(float)
    mu = X.mean(axis=0)
    Xc = X - mu
    A = np.column_stack([np.ones(len(Xc)), Xc])
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    fit = A @ beta
    ss = ((y - y.mean()) ** 2).sum()
    r2 = float(1 - ((y - fit) ** 2).sum() / ss) if ss > 0 else np.nan
    coef = pd.Series(beta[1:], index=[c.removeprefix("r_") for c in cols])
    contrib = pd.DataFrame(Xc * beta[1:], index=rows.index[ok], columns=coef.index)
    return coef, r2, contrib


def pick_contributions(rows: pd.DataFrame, contrib: pd.DataFrame, rics: list) -> pd.DataFrame:
    """Every feature's contribution for each listed stock, with the stock's percentile (NaN where the raw value is
    missing: the rank is then the neutral 0.5)."""
    out = []
    ric_of = rows.loc[contrib.index, "ric"]
    for ric in rics:
        idx = ric_of.index[ric_of.to_numpy() == ric]
        if len(idx) == 0:
            continue
        i = idx[0]
        for feat, val in contrib.loc[i].items():
            pct = rows.at[i, "r_" + feat]
            if feat in rows.columns and pd.isna(rows.at[i, feat]):
                pct = np.nan
            out.append({"ric": ric, "feature": feat, "percentile": float(pct) if pd.notna(pct) else np.nan,
                        "contribution": float(val)})
    return pd.DataFrame(out, columns=["ric", "feature", "percentile", "contribution"])


def drivers(contribs: pd.DataFrame, n_up: int = 3, n_down: int = 1) -> pd.DataFrame:
    """The strongest reasons for (largest positive contributions) and against (most negative) each stock."""
    parts = []
    for ric, g in contribs.groupby("ric", sort=False):
        up = g[g["contribution"] > 0].nlargest(n_up, "contribution").assign(kind="for")
        down = g[g["contribution"] < 0].nsmallest(n_down, "contribution").assign(kind="against")
        parts += [up, down]
    if not parts:
        return pd.DataFrame(columns=["ric", "kind", "feature", "percentile", "contribution"])
    return pd.concat(parts, ignore_index=True)[["ric", "kind", "feature", "percentile", "contribution"]]


def describe(feature: str, percentile: float) -> str:
    """Short phrase such as 'high 12-month price momentum (top 8%)'."""
    if pd.isna(percentile):
        return f"{label(feature)} (missing, treated as average)"
    f = feature.removeprefix("r_")
    hi = percentile >= 0.5
    where = f"top {max(1, round(100 * (1 - percentile)))}%" if hi else f"bottom {max(1, round(100 * percentile))}%"
    if f in PHRASES:
        return f"{PHRASES[f][hi]} (percentile {round(100 * percentile)})"
    return f"{'high' if hi else 'low'} {label(f)} ({where})"


# ------------------------------------------------------------------------------------------------ picks
def top_picks(rows: pd.DataFrame, score: pd.Series, identity: pd.DataFrame, member_scores: pd.DataFrame | None = None,
              k: int = 10, require: str = "price") -> pd.DataFrame:
    """Top-k of one decision, one share class per company, with names and each model's percentile for the stock.

    `require` is the column a stock must have to be held: "ret" reproduces the backtest's holdings
    (fyp_rq.topk_holdings), "price" the live selection (fyp_live.select_top).
    """
    from lab import fyp_models as fm
    s = fm.one_class_per_company(rows, score.reindex(rows.index))
    d = rows.assign(score=s).dropna(subset=["score", require])
    top = d.nlargest(k, "score")
    ident = identity.drop_duplicates("ric").set_index("ric")
    out = pd.DataFrame({
        "rank": range(1, len(top) + 1), "ric": top["ric"].to_numpy(),
        "ticker": [str(ident["ticker"].get(r, r.split(".")[0])) for r in top["ric"]],
        "name": [str(ident["name"].get(r, "")) for r in top["ric"]], "sector": top["sector"].to_numpy(),
        "score": top["score"].to_numpy()}, index=top.index)
    if member_scores is not None:
        pct = member_scores.reindex(rows.index).rank(pct=True)
        for m in member_scores.columns:
            out[m] = pct.loc[top.index, m].to_numpy()
    return out.reset_index(drop=True)
