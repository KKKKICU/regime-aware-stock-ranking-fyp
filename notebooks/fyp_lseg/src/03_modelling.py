# %% [markdown]
# # 03 · Building and evaluating the models
#
# **Question.** Do the new fundamental and analyst data help machine-learning models pick S&P 500 stocks that beat
# the index next month, after costs and out of sample?
#
# Everything here follows the protocol written *before* any model was run: `reports/ml_comparison/PROTOCOL.md`.
# That document fixes:
# - the features;
# - the models and their settings;
# - the test period;
# - the pass/fail rules.
#
# This notebook evaluates the **default-setting** models. Tuning comes in notebook 04.
#
# ## The models, and why each is here
# | Model | What it does | Why include it |
# |---|---|---|
# | **Ridge regression** | Linear model with an L2 penalty that shrinks coefficients | The transparent baseline. Handles correlated features. The earlier lasso collapsed to zero. |
# | **Random forest** | Average of many decorrelated decision trees (bagging) | Captures non-linearities and interactions; robust to noise |
# | **XGBoost (regression)** | Trees added one at a time, each correcting the last (boosting) | Usually the strongest tabular learner (Gu, Kelly & Xiu 2020) |
# | **LambdaMART** | Boosted trees optimising a *ranking* objective (NDCG) | The task is ranking stocks, not predicting returns |
# | **Neural network (MLP)** | Two hidden layers, averaged over 3 random seeds | Flexible function approximator; the "deep learning" reference point |
# | **Ensemble (ENS)** | Average of the five models' monthly ranks | Combining weak, partly independent signals reduces noise |
#
# Each model is trained twice:
# - on **P**, the 12 price features of the earlier project;
# - on **F**, the same plus 16 fundamental and 10 analyst features.
#
# The **F − P** comparison is the cleanest test of whether the new data add information. One extra variant, **XGB_FR**,
# adds two market-regime variables so the trees can learn regime-dependent effects.
#
# **Walk-forward.** Each January from 2019 to 2026 every model is retrained on all earlier months whose outcome was
# already known, then scores the 12 months ahead. That gives 92 test months, none of them seen in training.

# %%
%matplotlib inline
import json
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from lab import benchmark_eval as be
from lab import fyp_features as ff
from lab import fyp_models as fm

warnings.simplefilter("ignore")
pd.set_option("display.float_format", "{:,.3f}".format)
pd.set_option("display.width", 170)
plt.rcParams.update({"figure.figsize": (10, 3.8), "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 110})
RUN = ROOT / "reports/ml_comparison/run1"
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
scores = pd.read_parquet(RUN / "scores_default.parquet")
fits = pd.DataFrame(json.loads((RUN / "fits_default.json").read_text()))
test = panel.loc[scores.index]
scores["MOM"] = test["r_mom12_1"]
scores["ENS_P"] = fm.ensemble(panel, scores, [f"{m}_P" for m in fm.MODELS])
scores["ENS_F"] = fm.ensemble(panel, scores, [f"{m}_F" for m in fm.MODELS])
VARIANTS = [c for c in scores.columns if c not in ("decision", "ric")]
print(f"Test rows: {len(test):,} stock-months, {test.decision.nunique()} decisions "
      f"{test.decision.min().date()} → {test.decision.max().date()}; variants: {len(VARIANTS)}")

# %% [markdown]
# ## 1. Did every model train properly?
# A model can "fit" and still be useless. In the earlier project, the elastic net predicted a constant every year. So
# the first check is that each model produced varying predictions, and how much data each yearly refit used.

# %%
fit_tab = fits.pivot_table(index="variant", columns="year", values="train_rows", aggfunc="first")
degenerate = fits.groupby("variant")["constant_prediction"].any()
spread = scores[VARIANTS].join(test["decision"]).groupby("decision")[VARIANTS].std().mean()
print("Any degenerate (constant) model?", bool(degenerate.any()))
display(fit_tab.iloc[:1].rename(index={fit_tab.index[0]: "training rows (all models)"}))
spread.to_frame("mean cross-sectional std of predictions").T

# %% [markdown]
# Every model produced genuinely varying scores in every year, and the training window grew from ≈18,000 to ≈60,000
# stock-months.

# %% [markdown]
# ## 2. Signal quality: rank information coefficient (IC)
# The **rank IC** is the correlation, across stocks in one month, between a model's score and the stock's
# next-month return. It is the standard measure of stock-ranking skill:
# - 0 means no skill;
# - 0.05 is considered strong in practice for large caps.
#
# The table reports the mean IC over 92 months, its Newey-West t-statistic, the share of months with positive IC, and
# the mean in each sub-period. **"Reliable"** applies the protocol's signal rule: mean ≥ 0.02, t ≥ 2, positive in both
# halves.

# %%
ic = pd.DataFrame({v: fm.monthly_ic(panel, scores[v]) for v in VARIANTS})
ic_tab = pd.DataFrame({v: fm.ic_summary(ic[v]) for v in VARIANTS}).T
ic_tab = ic_tab[["IC_mean", "IC_t", "IC_pos", "IC_2019-2021", "IC_2022-2026", "reliable_signal"]]
ic_tab.sort_values("IC_mean", ascending=False)

# %%
fig, ax = plt.subplots(figsize=(11, 4))
for v, style in [("ENS_F", dict(lw=2.5, color="tab:red")), ("ENS_P", dict(lw=2, color="tab:blue")),
                 ("MOM", dict(lw=1.5, color="k", ls="--"))]:
    ic[v].cumsum().plot(ax=ax, label=v, **style)
for v in [f"{m}_F" for m in fm.MODELS]:
    ic[v].cumsum().plot(ax=ax, lw=0.8, alpha=0.6, label=v)
ax.axhline(0, color="k", lw=0.6)
ax.set_title("Cumulative monthly rank IC (a steadily rising line = consistent skill)")
ax.legend(ncol=4, fontsize=8)

# %% [markdown]
# **Interpretation**
# - **No variant has a reliable signal.**
#   - Mean ICs range from −0.003 to +0.007, and every |t| is below 0.6. For comparison, a "strong" large-cap signal
#     would be about 0.03–0.05 with t > 2.
# - **The cumulative-IC chart shows *why* the averages are zero. Skill flipped sign over time.**
#   - Every machine-learning model, on either feature set, built up positive IC in 2019–2021 (≈+0.02 to +0.04 per month)
#     and gave it all back in 2022–2026.
#   - Momentum did the mirror image: −0.04 in 2019–2021, then +0.03.
# - **The cause:** the models learned from 2016–2020 to favour *recent losers*: short-term reversal and
#   anti-momentum, among profitable, high-beta growth stocks (§8.1). From 2022, recent winners kept winning, and the
#   learned pattern reversed.
# - **Takeaway:** that is regime change in action. A pattern that is "true" for a few years is not a stable law, and an
#   expanding-window model adapts too slowly.

# %% [markdown]
# ## 3. H1: do the new data improve prediction? (F vs P, model by model)
# For each model, the monthly IC on **F** minus the monthly IC on **P**. Pairing by month removes the common market
# noise, so this is a much sharper test than comparing two separate averages.

# %%
h1 = pd.DataFrame({m: ic[f"{m}_F"] - ic[f"{m}_P"] for m in fm.MODELS})
h1["average of 5 models"] = h1.mean(axis=1)
h1["ENS_F − ENS_P"] = ic["ENS_F"] - ic["ENS_P"]
h1_tab = pd.DataFrame({c: {"mean IC gain": h1[c].mean(), "NW t": be.nw_t(h1[c].values),
                           "months F better": (h1[c] > 0).mean()} for c in h1}).T
H1_PASS = bool(h1_tab.loc["average of 5 models", "mean IC gain"] > 0 and h1_tab.loc["average of 5 models", "NW t"] >= 2)
print("H1 (pre-registered: average gain > 0 with NW t ≥ 2):", "PASS" if H1_PASS else "FAIL")
h1_tab

# %% [markdown]
# **H1 fails.**
# - Adding 26 fundamental and analyst features raised the average monthly IC by only +0.003 (t 0.33). Three models
#   improved slightly (RF, LambdaMART, MLP) and two got slightly worse (ridge, XGBoost).
# - F beat P in fewer than half the months (46%).
# - The new data contain information the price features do not; notebook 02 showed low cross-family correlation. But
#   that information did not translate into better *month-ahead* ranking of S&P 500 stocks in this period.

# %% [markdown]
# ## 4. Does a higher score mean a higher return? (decile analysis)
# A useful ranking should give returns that rise steadily from the lowest-scored decile to the highest. The chart
# shows the average next-month return of each score decile over the test period.

# %%
def decile_means(score):
    d = test[["decision", "ret"]].assign(s=score).dropna()
    d["dec"] = d.groupby("decision")["s"].transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False)) + 1
    return d.groupby("dec")["ret"].mean() * 100

fig, axes = plt.subplots(1, 3, figsize=(14, 3.6), sharey=True)
for ax, v in zip(axes, ["ENS_F", "ENS_P", "MOM"]):
    decile_means(scores[v]).plot.bar(ax=ax, color="tab:red" if v == "ENS_F" else "tab:gray")
    sp = fm.decile_spread(panel, scores[v])
    ax.set_title(f"{v}: top − bottom {sp.mean() * 100:+.2f}%/month (t {be.nw_t(sp.values):+.2f})", fontsize=9)
    ax.set_xlabel("score decile (10 = highest)")
axes[0].set_ylabel("mean next-month return (%)")
plt.tight_layout()

# %% [markdown]
# **Interpretation.** No ranking produces a staircase.
# - Decile returns jump around between ≈0.8% and ≈1.5% a month with no trend. The top-minus-bottom spreads (+0.24% to
#   +0.26% a month) have t-statistics around 0.5.
# - In the ensemble, the *second*-lowest decile earned about as much as the top one. That is noise, not a monotone
#   relationship.
# %% [markdown]
# ## 5. H2: does it beat the S&P 500? (portfolios)
# - **Primary portfolio (pre-registered):** the 50 highest-scored stocks, equal weight, rebalanced monthly, 10 bps
#   cost on every trade.
# - **Secondary:** top 10.
# - **Controls:**
#   - the **S&P 500 total-return index**, which answers "does it beat an index fund?";
#   - **equal-weight all members**, which answers "does it pick better than holding everything?".
#
# Excess return, tracking error (TE), information ratio (IR) and the Newey-West t-statistic are measured against the
# S&P 500 TR.

# %%
bench = fm.benchmark_returns(panel)
port = {}
for v in VARIANTS:
    for k in (50, 10):
        port[(v, k)] = fm.portfolio(panel, scores[v], k)
rets = {"S&P 500 TR": bench["SPX TR"], "EW all members": bench["EW members"]}
rets.update({f"{v} top50": port[(v, 50)]["ret"] for v in VARIANTS})
perf50 = fm.perf_table(rets, bench["SPX TR"])
perf50["turnover/month"] = [np.nan, np.nan] + [port[(v, 50)]["turnover"].mean() for v in VARIANTS]
perf50.sort_values("sharpe", ascending=False)

# %%
r10 = {"S&P 500 TR": bench["SPX TR"], "EW all members": bench["EW members"]}
r10.update({f"{v} top10": port[(v, 10)]["ret"] for v in ["ENS_F", "ENS_P", "MOM", "XGB_F", "RIDGE_F", "LMART_F"]})
fm.perf_table(r10, bench["SPX TR"]).sort_values("sharpe", ascending=False)

# %%
p = perf50.loc["ENS_F top50"]
H2_PASS = bool(p["sharpe"] > perf50.loc["S&P 500 TR", "sharpe"] and p["excess_ann"] > 0 and p["t_NW"] >= 2)
print("H2 (pre-registered: ENS_F top-50 Sharpe > S&P 500 TR and excess > 0 with NW t ≥ 2):", "PASS" if H2_PASS else "FAIL")
cum = pd.DataFrame({"S&P 500 TR": (1 + bench["SPX TR"]).cumprod(), "EW all members": (1 + bench["EW members"]).cumprod(),
                    "ENS_F top50": (1 + port[("ENS_F", 50)]["ret"]).cumprod(),
                    "ENS_P top50": (1 + port[("ENS_P", 50)]["ret"]).cumprod(),
                    "MOM top50": (1 + port[("MOM", 50)]["ret"]).cumprod()})
ax = cum.plot(logy=True, title="Growth of $1 (net of 10 bps costs, total return)")

# %% [markdown]
# **H2 fails, and the index was hard to beat.**
# - **The S&P 500 TR is the benchmark to beat:** 16.3% a year, Sharpe 0.98 over 2019–2026.
# - **The pre-registered primary strategy (ENS_F top-50) lost to it by 4.8%/yr,** with much higher volatility (27% vs
#   17%). It also lost to simply holding every member equally weighted.
# - **Plain 12-month momentum was the closest challenger:**
#   - top-50: +0.7%/yr, t 0.34, Sharpe 0.88 vs 0.98;
#   - top-10: +7.6%/yr, t 1.18, at 32% volatility.
#   - Neither is statistically distinguishable from luck, and both have lower risk-adjusted returns than the index.
# - **Every model portfolio is riskier than the index.** Equal-weighting 50 stocks chosen by a noisy signal tilts toward
#   smaller, more volatile names. Turnover is high (63–130% a month), so costs compound the problem.

# %% [markdown]
# ### 5.1 Robustness: sub-periods, costs and delisting
# A result that holds in only one half of the sample, or that disappears at slightly higher costs, is not robust.

# %%
rob = []
for v in ["ENS_F", "ENS_P", "MOM"]:
    base = port[(v, 50)]["ret"]
    for name, (a, b) in fm.SUBPERIODS.items():
        s = base[(base.index >= a) & (base.index <= b)]
        m = be.summarize(s, bench["SPX TR"].loc[s.index])
        rob.append({"variant": v, "test": name, "excess/yr": m["excess_ann"], "NW t": m["t_NW"], "sharpe": m["sharpe"]})
    for c in (5, 25):
        s = fm.portfolio(panel, scores[v], 50, cost_bps=c)["ret"]
        m = be.summarize(s, bench["SPX TR"].loc[s.index])
        rob.append({"variant": v, "test": f"cost {c} bps", "excess/yr": m["excess_ann"], "NW t": m["t_NW"], "sharpe": m["sharpe"]})
    s = fm.portfolio(panel, scores[v], 50, haircut=0.30)["ret"]
    m = be.summarize(s, bench["SPX TR"].loc[s.index])
    rob.append({"variant": v, "test": "−30% on delisting exits", "excess/yr": m["excess_ann"], "NW t": m["t_NW"], "sharpe": m["sharpe"]})
spx_sub = {name: be.summarize(bench["SPX TR"][(bench.index >= a) & (bench.index <= b)],
                              bench["SPX TR"][(bench.index >= a) & (bench.index <= b)])["sharpe"]
           for name, (a, b) in fm.SUBPERIODS.items()}
print("S&P 500 TR Sharpe by sub-period:", {k: round(v, 2) for k, v in spx_sub.items()})
pd.DataFrame(rob).pivot(index="test", columns="variant", values=["excess/yr", "NW t"]).round(3)

# %% [markdown]
# **Interpretation**
# - **The sub-periods confirm the regime flip.**
#   - ENS_F was roughly level with the index in 2019–2021 (−0.7%/yr) but −7.3%/yr in 2022–2026.
#   - Momentum lost 8.2%/yr in the first half (t −2.2) and gained 6.5%/yr in the second.
#   - No strategy wins in both halves.
# - **Conclusions survive costs and delistings.** Changing costs from 5 to 25 bps or haircutting delisting exits by
#   30% moves results by 1–2 points but does not change any conclusion.

# %% [markdown]
# ## 6. H3 and H4: complexity and regime information

# %%
nonlin = [f"{m}_F" for m in ["RF", "XGB", "LMART", "MLP"]]
best = max(nonlin, key=lambda v: ic[v].mean())
d3 = ic[best] - ic["RIDGE_F"]
d4 = ic["XGB_FR"] - ic["XGB_F"]
H3_PASS = bool(d3.mean() > 0 and be.nw_t(d3.values) >= 2)
H4_PASS = bool(d4.mean() > 0 and be.nw_t(d4.values) >= 2)
pd.DataFrame({"comparison": [f"H3: best non-linear ({best}) − RIDGE_F", "H4: XGB_FR − XGB_F"],
              "mean IC difference": [d3.mean(), d4.mean()], "NW t": [be.nw_t(d3.values), be.nw_t(d4.values)],
              "verdict": ["PASS" if H3_PASS else "FAIL", "PASS" if H4_PASS else "FAIL"]}).set_index("comparison")

# %% [markdown]
# **Both fail.**
# - The best non-linear model (the neural network, chosen *after* seeing results, so this is generous) beat ridge by
#   +0.007 IC, t 1.04.
# - Giving XGBoost the two regime variables added +0.008, t 1.06. It helped in 2019–2021 (best IC of any variant,
#   0.042) and hurt in 2022–2026 (−0.019).
# - So the regime information made the model *more* confident in the pattern that later broke.

# %% [markdown]
# ## 7. Explaining vs predicting
# How much of the cross-section of returns can these 38 features **explain with hindsight**, and how much can they
# **predict**?
# - **Hindsight:** each month, regress that month's return ranks on the same month's features (OLS) and record R².
# - **Chance level:** the same regression with the returns randomly shuffled. With 38 regressors and about 500 stocks,
#   R² is about 38/500 ≈ 7.6% *by pure chance*.
# - **Prediction:** the out-of-sample R² implied by the ensemble's IC (IC²).

# %%
F = fm.SETS["F"]
rng = np.random.default_rng(0)
ins, null = [], []
for d, g in test.dropna(subset=["target_rank"]).groupby("decision"):
    X = np.column_stack([np.ones(len(g)), g[F].to_numpy()])
    y = g["target_rank"].to_numpy()
    for target, store in ((y, ins), (rng.permutation(y), null)):
        beta, *_ = np.linalg.lstsq(X, target, rcond=None)
        res = target - X @ beta
        store.append(1 - res.var() / target.var())
ev = pd.Series({"hindsight R² (same month)": np.mean(ins), "chance-level R² (shuffled returns)": np.mean(null),
                "hindsight minus chance": np.mean(ins) - np.mean(null),
                "out-of-sample: mean IC of ENS_F": ic["ENS_F"].mean(), "out-of-sample R² ≈ IC²": ic["ENS_F"].mean() ** 2})
ev.to_frame("value")

# %% [markdown]
# **The central finding of the project in one table.**
# - **With hindsight, the 38 characteristics explain about 31% of the differences between stocks' returns in a given
#   month.** That is 23 points above the 7.8% that pure chance gives.
#   - So winners and losers *do* differ systematically in their characteristics: beta, volatility, size, valuation.
#   - The catch: *which* characteristics win changes from month to month (a high-beta stock wins in a rally and loses
#     in a sell-off).
# - **Before the month starts, the same characteristics predict essentially nothing** (IC 0.002, implied R² ≈ 0).
# - **Explaining past winners is easy; predicting future winners among S&P 500 stocks is not.** That is exactly what
#   a reasonably efficient market for heavily analysed large caps implies.

# %% [markdown]
# ## 8. What the model sees: feature importance
# - **Ridge:** the average standardised coefficient over the eight yearly refits, with its sign.
# - **XGBoost:** the average gain share, i.e. how much each feature improved the trees' fit.
#
# Importance describes what the model *used*, not what *worked* out of sample.

# %%
def avg_importance(variant):
    imp = pd.DataFrame([f["importance"] for f in fits.loc[fits.variant == variant].to_dict("records")])
    return imp.mean()

ridge = avg_importance("RIDGE_F").rename(lambda c: c[2:])
xgb = avg_importance("XGB_F").rename(lambda c: c[2:])
xgb = xgb / xgb.sum()
fam = {c: ff.FEATURE_INFO[c][0] for c in ridge.index}
fig, ax = plt.subplots(1, 2, figsize=(13, 7))
r_sorted = ridge.sort_values()
ax[0].barh(r_sorted.index, r_sorted, color=[{"price": "tab:blue", "fundamental": "tab:green", "analyst": "tab:orange"}[fam[c]] for c in r_sorted.index])
ax[0].set_title("Ridge coefficient (blue price, green fundamental, orange analyst)", fontsize=9)
x_sorted = xgb.sort_values()
ax[1].barh(x_sorted.index, x_sorted, color=[{"price": "tab:blue", "fundamental": "tab:green", "analyst": "tab:orange"}[fam[c]] for c in x_sorted.index])
ax[1].set_title("XGBoost gain share", fontsize=9)
plt.tight_layout()
pd.DataFrame({"ridge |coef| share": ridge.abs().groupby(fam).sum() / ridge.abs().sum(),
              "xgb gain share": xgb.groupby(fam).sum()}).round(3)

# %% [markdown]
# **Interpretation**
# - **Ridge leans on the price features** (59% of the coefficient weight).
#   - Its largest weights are negative on 12-month momentum and volatility, and positive on downside deviation and beta.
#   - Correlated features offset each other (notebook 02 §4.4), so individual coefficients are misleading on their own.
#     For example, the negative volatility weight does *not* make the picks low-risk; see §8.1.
# - **XGBoost spreads its gain almost evenly over all 38 features** (2.3–3.0% each). With no dominant input, the trees
#   are splitting on many small, unstable patterns. That is typical of fitting noise.
# - **Fundamental and analyst features get 41% of ridge's weight and 68% of XGBoost's gain.** The models *used* the new
#   data heavily. It simply did not generalise.

# %% [markdown]
# ### 8.1 What are the models actually learning? (post-hoc diagnostic)
# Coefficients and importances describe a model's *inputs*. A clearer question is what its *output* looks like:
# - each month, correlate the model's score with each feature;
# - look at the kind of stocks that end up in its top-50 portfolio;
# - track how its momentum bet changed over the years.
#
# This analysis was added after the results were seen. It explains them and is not a new test.

# %%
FEATS = [c[2:] for c in fm.SETS["F"]]   # run1 feature definitions (as the models were trained)

def exposure(v):
    d = test[["decision"] + ["r_" + f for f in FEATS]].assign(s=scores[v])
    d["s"] = d.groupby("decision")["s"].rank(pct=True)
    return pd.Series({f: d.groupby("decision").apply(lambda g: g["s"].corr(g["r_" + f])).mean() for f in FEATS})

expo = pd.DataFrame({v: exposure(v) for v in [f"{m}_F" for m in fm.MODELS] + ["ENS_F"]})
expo["average"] = expo[[f"{m}_F" for m in fm.MODELS]].mean(axis=1)
top_bottom = expo.sort_values("average")
display(pd.concat([top_bottom.head(6), top_bottom.tail(6)]).round(2))

top = test.assign(s=scores["ENS_F"]).groupby("decision", group_keys=False).apply(lambda g: g.nlargest(50, "s"))
prof = top[["r_" + f for f in ["mom1", "mom12_1", "hi52", "beta126", "vol63", "logcap", "bm", "gpa", "tp_up"]]].mean()
prof.index = [i[2:] for i in prof.index]
sect = pd.concat([top["sector"].value_counts(normalize=True), test["sector"].value_counts(normalize=True)],
                 axis=1, keys=["ENS_F top 50", "universe"])
mom_corr = test.assign(e=scores["ENS_F"]).groupby("decision").apply(lambda g: g["e"].corr(g["r_mom12_1"], method="spearman"))
fig, ax = plt.subplots(1, 2, figsize=(13, 3.6))
prof.plot.bar(ax=ax[0], color="tab:red", title="ENS_F top-50: average percentile (0.5 = typical stock)")
ax[0].axhline(0.5, color="k", lw=0.8)
mom_corr.groupby(mom_corr.index.year).mean().plot.bar(ax=ax[1], color="tab:gray",
                                                      title="Correlation of ENS_F score with 12-month momentum")
plt.tight_layout()
sect.round(3)

# %% [markdown]
# **What the models learned: one consistent bet.** Across all five model types, the scores amount to:
#
# > *Buy recent losers among profitable, high-beta, growth-oriented (often technology) stocks that analysts see as
# > having price-target upside.*
#
# - **Strongest ingredient: short-term reversal.** Scores are most negatively related to last month's return (about
#   −0.36 on average across the five models, −0.45 for the ensemble). They are also negative on the 52-week-high ratio and 12-month momentum,
#   so the models buy the dip.
# - **Quality and growth:** positive on cash holdings, gross profitability, ROA/ROE, asset growth and analyst target
#   upside; negative on book-to-market (they prefer expensive growth over value).
# - **Not defensive.** The top-50 sits at about the 68th percentile of beta. Technology makes up about 42% of picks
#   versus 17.5% of the universe; utilities and real estate are almost absent.
#
# **Why it failed.**
# - The anti-momentum bet was learned from 2016–2020, when it paid. It was strongest in 2022 (correlation with
#   momentum about −0.55), just before two years in which momentum leaders kept winning.
# - The expanding training window adapts slowly. Ridge's momentum weight shrank each year (−0.087 in 2019 to −0.029 in
#   2026), but the old years keep pulling it back.
# - It also explains the regime pattern in notebook 04: a dip-buying bet pays when a falling market rebounds, and
#   loses in steady uptrends where winners keep winning.
#
# **How "deep" is it?** A plain weighted sum of the features reproduces about 79% of the ensemble's monthly ranking, and
# just five price features about 42%. The machine-learning models mostly rediscovered well-known tilts (reversal,
# quality, beta) rather than finding new non-linear structure.

# %% [markdown]
# ## 9. Summary of notebook 03
# Four pre-registered rules, four failures. With default settings:
# - the new data did not improve prediction;
# - no portfolio beat the S&P 500 total return on a risk-adjusted basis;
# - complexity did not beat a linear model;
# - regime variables did not help.
#
# The diagnostics explain the failure, and they are themselves a finding:
# - signals that work for 2–3 years and then reverse (regime dependence);
# - a large gap between hindsight explanation (R² ≈ 31%) and prediction (≈ 0).
#
# Notebook 04 asks whether careful tuning changes any of this.

# %%
summary = pd.DataFrame({
    "rule": ["H1: F improves on P", "H2: ENS_F top-50 beats S&P 500 TR", "H3: non-linear beats ridge",
             "H4: regime variables help XGB"],
    "result": ["PASS" if x else "FAIL" for x in (H1_PASS, H2_PASS, H3_PASS, H4_PASS)]}).set_index("rule")
RUN.mkdir(parents=True, exist_ok=True)
ic_tab.to_csv(RUN / "ic_default.csv")
perf50.to_csv(RUN / "perf_top50_default.csv")
h1_tab.to_csv(RUN / "h1_f_vs_p.csv")
summary
