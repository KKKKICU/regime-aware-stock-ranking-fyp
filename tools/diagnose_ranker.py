"""Diagnose why the LambdaMART ranker underperforms 12-1 momentum in run1.

Descriptive only: no new strategy is selected or tuned here. Re-creates run1's walk-forward
scores (deterministic, random_state=0) from the cached dataset and writes tables to
reports/benchmark_eval/ranker_diagnosis/.

Usage: .venv/bin/python tools/diagnose_ranker.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import benchmark_eval as be  # noqa: E402

RUN1 = Path("reports/benchmark_eval/run1")
OUT = Path("reports/benchmark_eval/ranker_diagnosis")
OUT.mkdir(parents=True, exist_ok=True)

df = pd.read_parquet(RUN1 / "dataset.parquet")
scores, _ = be.walk_forward(df)
df = df.join(scores[["MOM", "MOMRISK", "LMART"]])
df = df.dropna(subset=["ret"])
df["xret"] = df["ret"] - df.groupby("decision")["ret"].transform("mean")  # vs equal-weight members
test = df[df.decision >= be.FIRST_TEST]


def ic_series(d, col):
    return d.groupby("decision").apply(lambda g: g[col].corr(g["ret"], method="spearman"))


def tstat(s):
    s = s.dropna()
    return s.mean() / (s.std() / np.sqrt(len(s)))


periods = {"train_2016_2018": df[df.decision < be.FIRST_TEST],
           "test_2019_2021": test[test.decision.dt.year <= 2021],
           "test_2022_2026": test[test.decision.dt.year >= 2022],
           "test_all": test}

# 1. Feature information coefficients by period (what the ranker could learn vs what then happened)
rows = {}
for f in be.FEATURES:
    rows[f] = {}
    for p, d in periods.items():
        s = ic_series(d, f)
        rows[f][p + "_IC"] = s.mean()
        rows[f][p + "_t"] = tstat(s)
feat_ic = pd.DataFrame(rows).T
feat_ic.to_csv(OUT / "feature_ic_by_period.csv")

# 2. Market direction drives the label: beta / vol IC in up vs down SPX months
mkt = test.groupby("decision")["spx_ret"].first()
up = mkt[mkt > 0].index
rows = {}
for f in ["beta126", "vol63", "mom12_1", "logcap"]:
    s = ic_series(test, f)
    rows[f] = {"IC_up_months": s.loc[up].mean(), "IC_down_months": s.drop(up).mean(),
               "abs_IC_mean": s.abs().mean(), "IC_mean": s.mean()}
direction = pd.DataFrame(rows).T
direction.loc["_n_months", ["IC_up_months", "IC_down_months"]] = [len(up), len(mkt) - len(up)]
direction.to_csv(OUT / "ic_by_market_direction.csv")

# 3. What each model actually picks (mean percentile rank of characteristics in its top 50)
rows = {}
for m in ["MOM", "MOMRISK", "LMART"]:
    top = test.groupby("decision", group_keys=False).apply(lambda g: g.nlargest(50, m))
    rows[m] = {c: top["r_" + c].mean() for c in ["mom12_1", "vol63", "beta126", "max21", "logcap", "mom1"]}
    rows[m]["realised_next_month_xret"] = top["xret"].mean()
pick = pd.DataFrame(rows).T
pick.to_csv(OUT / "top50_characteristics.csv")

# 4. What LambdaMART learned: monthly Spearman of its score with each feature
lm_load = pd.Series({f: test.groupby("decision").apply(
    lambda g: g["LMART"].corr(g[f], method="spearman")).mean() for f in be.FEATURES})
lm_load.sort_values().to_csv(OUT / "lmart_score_vs_features.csv", header=["spearman"])

# 5. Where the signal lives: decile returns (excess vs equal-weight members, % per month)
rows = {}
for m in ["MOM", "LMART"]:
    dec = test.groupby("decision")[m].transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False))
    rows[m] = test.groupby(dec)["xret"].mean() * 100
deciles = pd.DataFrame(rows)
deciles.index = [f"D{i+1}" for i in deciles.index]
deciles.to_csv(OUT / "decile_excess_pct_per_month.csv")

# 6. Concentration of MOM top-10's edge: contribution to excess vs SPX by stock
top10 = test.groupby("decision", group_keys=False).apply(lambda g: g.nlargest(10, "MOM"))
top10["contrib"] = (top10["ret"] - top10["spx_ret"]) / 10
by_stock = top10.groupby("ric")["contrib"].sum().sort_values(ascending=False)
conc = {"total_excess_sum": by_stock.sum(), "top5_stock_sum": by_stock.head(5).sum(),
        "top5_names": ", ".join(by_stock.head(5).index), "n_stocks_ever_held": len(by_stock)}
pd.Series(conc).to_csv(OUT / "mom_top10_concentration.csv", header=["value"])

# 7. Effective sample size of the training set (independent cross-sections, not rows)
ntrain = {y: int((df.decision < pd.Timestamp(f"{y}-01-01")).sum()) for y in range(2019, 2027)}
nmonths = {y: int(df[df.decision < pd.Timestamp(f"{y}-01-01")].decision.nunique()) for y in range(2019, 2027)}
pd.DataFrame({"train_rows": ntrain, "train_months": nmonths}).to_csv(OUT / "training_size.csv")

pd.set_option("display.width", 160, "display.precision", 3)
for name, t in [("feature IC by period", feat_ic), ("IC by market direction", direction),
                ("top-50 characteristics (pct rank)", pick), ("LMART score vs features", lm_load.sort_values()),
                ("decile excess %/month", deciles), ("MOM top10 concentration", pd.Series(conc)),
                ("training size", pd.DataFrame({"rows": ntrain, "months": nmonths}))]:
    print(f"\n== {name}\n{t}")
