# %% [markdown]
# # 04 · Hyper-parameter tuning and final model comparison
#
# Notebook 03 used fixed, textbook settings. Tuning asks whether better settings would have helped. It is also the
# step where most backtests go wrong: choosing settings by their **test-period** results makes those results
# meaningless.
#
# **How tuning is done here (pre-registered, protocol §5)**
# - Inside each yearly training window, the **last 12 months** become a validation block. Models are fitted on the
#   months before it, with the same purge as before, and every configuration in a small grid is scored by its mean
#   validation IC.
# - The best configuration is refitted on the whole training window and then scores the next (unseen) year.
# - The test years never influence the choice. The grids were written down before any run.
#
# | Model | Grid searched |
# |---|---|
# | Ridge | penalty α ∈ {0.1, 1, 10, 100, 1000} |
# | Random forest | depth ∈ {4, 6, 8} × min leaf size ∈ {100, 500} |
# | XGBoost / LambdaMART | depth ∈ {2, 3, 4} × learning rate ∈ {0.02, 0.05} × trees ∈ {200, 500} |
# | Neural network | layers ∈ {(16), (32, 16), (64, 32)} × L2 penalty ∈ {1e-4, 1e-2} |
#
# Tuning applies to the full feature set **F** only. The tuned ensemble is `ENS_T`.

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
from lab import fyp_models as fm

warnings.simplefilter("ignore")
pd.set_option("display.float_format", "{:,.3f}".format)
pd.set_option("display.width", 170)
plt.rcParams.update({"figure.figsize": (10, 3.8), "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 110})
RUN = ROOT / "reports/ml_comparison/run1"
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
sd = pd.read_parquet(RUN / "scores_default.parquet")
st = pd.read_parquet(RUN / "scores_tuned.parquet")
fits_t = pd.DataFrame(json.loads((RUN / "fits_tuned.json").read_text()))
scores = sd.join(st.drop(columns=["decision", "ric"]))
test = panel.loc[scores.index]
scores["MOM"] = test["r_mom12_1"]
scores["ENS_P"] = fm.ensemble(panel, scores, [f"{m}_P" for m in fm.MODELS])
scores["ENS_F"] = fm.ensemble(panel, scores, [f"{m}_F" for m in fm.MODELS])
scores["ENS_T"] = fm.ensemble(panel, scores, [f"{m}_F_T" for m in fm.MODELS])
ic = pd.DataFrame({v: fm.monthly_ic(panel, scores[v]) for v in scores.columns if v not in ("decision", "ric")})
bench = fm.benchmark_returns(panel)
print("Loaded", len(ic.columns), "variants over", len(ic), "test months")

# %% [markdown]
# ## 1. What did tuning choose, and was it stable?
# If the "best" settings jump around from year to year, the validation signal is mostly noise. Stable choices suggest
# a real preference.

# %%
chosen = fits_t.assign(p=fits_t["params"].apply(lambda d: ", ".join(f"{k}={v}" for k, v in d.items())))
chosen.pivot(index="year", columns="model", values="p")

# %%
val = []
for r in fits_t.to_dict("records"):
    v = pd.DataFrame(r["tuning"])["val_ic"]
    val.append({"model": r["model"], "year": r["year"], "best validation IC": v.max(), "worst validation IC": v.min(),
                "range": v.max() - v.min()})
val = pd.DataFrame(val)
val.groupby("model")[["best validation IC", "worst validation IC", "range"]].mean()

# %% [markdown]
# **Interpretation: the tuning signal is mostly noise.**
# - **The chosen settings are unstable.** Ridge's penalty jumps between the extremes of its grid (0.1 and 1000) from
#   one year to the next. The forest alternates between depth 4 and depth 8.
# - **The validation scores barely differ.** Within each grid, the best and worst configurations' validation ICs are
#   only 0.01–0.03 apart, and all of them are near zero.
# - **What this means:** when every option scores about zero, picking the "best" one is picking the luckiest one. That
#   is an important practical lesson: tuning cannot extract a signal that is not in the data.

# %% [markdown]
# ## 2. Tuned vs default: out-of-sample IC

# %%
rows = []
for m in fm.MODELS:
    d = ic[f"{m}_F_T"] - ic[f"{m}_F"]
    rows.append({"model": m, "default IC": ic[f"{m}_F"].mean(), "tuned IC": ic[f"{m}_F_T"].mean(),
                 "difference": d.mean(), "NW t": be.nw_t(d.values)})
d5 = ic["ENS_T"] - ic["ENS_F"]
rows.append({"model": "ENSEMBLE", "default IC": ic["ENS_F"].mean(), "tuned IC": ic["ENS_T"].mean(),
             "difference": d5.mean(), "NW t": be.nw_t(d5.values)})
H5_PASS = bool(d5.mean() > 0 and be.nw_t(d5.values) >= 2)
print("H5 (tuning helps: ENS_T − ENS_F > 0 with NW t ≥ 2):", "PASS" if H5_PASS else "FAIL")
pd.DataFrame(rows).set_index("model")

# %% [markdown]
# **H5 fails.** Tuning lowered the out-of-sample IC of four of the five models and of the ensemble (0.002 → 0.001,
# t −0.74). Only LambdaMART improved, by +0.002 (t 0.54). That is consistent with the validation results above: the
# selection mostly chased noise.

# %% [markdown]
# ## 3. Final comparison
# The summary of all signals, then the portfolios that matter for the research question. All portfolios are top-50
# equal weight, net of 10 bps costs, over the same 92 months, against the S&P 500 total-return index.

# %%
KEY = ["MOM", "ENS_P", "ENS_F", "ENS_T"] + [f"{m}_F_T" for m in fm.MODELS]
ic_tab = pd.DataFrame({v: fm.ic_summary(ic[v]) for v in ic.columns}).T
ic_tab = ic_tab[["IC_mean", "IC_t", "IC_pos", "IC_2019-2021", "IC_2022-2026", "reliable_signal"]]
ic_tab.loc[KEY]

# %%
ports = {v: fm.portfolio(panel, scores[v], 50) for v in KEY}
rets = {"S&P 500 TR": bench["SPX TR"], "EW all members": bench["EW members"]}
rets.update({f"{v} top50": ports[v]["ret"] for v in KEY})
final = fm.perf_table(rets, bench["SPX TR"])
final["vs EW members /yr"] = [np.nan, 0] + [be.summarize(ports[v]["ret"], bench["EW members"])["excess_ann"] for v in KEY]
final["turnover/month"] = [np.nan, np.nan] + [ports[v]["turnover"].mean() for v in KEY]
final

# %%
cum = pd.DataFrame({k: (1 + rets[k]).cumprod() for k in ["S&P 500 TR", "EW all members", "MOM top50", "ENS_F top50", "ENS_T top50"]})
fig, ax = plt.subplots(1, 2, figsize=(14, 4))
cum.plot(ax=ax[0], logy=True, title="Growth of $1, net of costs")
rel = cum.drop(columns="S&P 500 TR").div(cum["S&P 500 TR"], axis=0)
rel.plot(ax=ax[1], title="Relative to the S&P 500 TR (above 1 = ahead)")
ax[1].axhline(1, color="k", lw=0.8)
plt.tight_layout()

# %% [markdown]
# **Interpretation**
# - **Nothing beats the S&P 500 TR on a risk-adjusted basis.** The index returned 16.3%/yr with a Sharpe of 0.98.
# - **The best single result is the tuned LambdaMART top-50:** +2.4%/yr over the index, t 1.02, but at double the
#   volatility (34%), so its Sharpe is only 0.69.
#   - It was selected as the best of 19 new variants (44 in the whole project). The protocol requires |t| ≥ 3 for such a
#     claim, and t 1.02 is far from that.
#   - It is the kind of result that looks good in a slide and is most likely luck.
# - **Against equal-weight members (the fairer test of stock-picking skill), most model portfolios are within ±2%/yr.**
#   Momentum (+4.6%/yr) and LambdaMART-tuned (+6.3%/yr) are the exceptions, and neither is significant.
# - **Momentum top-50 remains the best-behaved strategy:** closest to the index's Sharpe (0.88) with the lowest
#   turnover (63%/month). Simplicity wins again.

# %% [markdown]
# ## 4. Pre-specified diagnostics
# ### 4.1 Leak check from the model side
# Notebook 02 showed that some features are missing more often for stocks that were later delisted. If the models
# were exploiting that, their skill would concentrate in those stocks. Here the ensembles' IC is recomputed using only
# codes still trading today.

# %%
alive = test.index[~test["is_delisted_code"]]
leak = pd.DataFrame({v: {"IC all stocks": ic[v].mean(),
                         "IC still-trading codes only": fm.monthly_ic(panel, scores.loc[alive, v]).mean()}
                     for v in ["ENS_F", "ENS_T", "XGB_F", "LMART_F"]}).T
leak["difference"] = leak["IC all stocks"] - leak["IC still-trading codes only"]
leak

# %% [markdown]
# **No leak.** Excluding the later-delisted stocks changes the ensembles' IC by at most 0.002. The missingness patterns
# found in notebook 02 did not drive any result.

# %% [markdown]
# ### 4.2 Regime breakdown: does skill depend on the market state?
# The project is regime-aware, so it matters *when* a signal works. Months are split by whether the S&P 500 TR was
# above its 10-month average at the decision (an "uptrend" regime) or below it ("downtrend").

# %%
reg = test.groupby("decision")["spx_trend"].first().loc[ic.index] > 0
rb = []
for v in ["MOM", "ENS_P", "ENS_F", "ENS_T"]:
    ex = ports[v]["ret"] - bench["SPX TR"].loc[ports[v].index] if v in ports else None
    for name, mask in (("uptrend", reg), ("downtrend", ~reg)):
        e = ex.loc[mask[mask].index.intersection(ex.index)] if ex is not None else pd.Series(dtype=float)
        rb.append({"variant": v, "regime": name, "months": int(mask.sum()), "mean IC": ic.loc[mask, v].mean(),
                   "IC NW t": be.nw_t(ic.loc[mask, v].values), "mean monthly excess vs SPX TR": e.mean()})
pd.DataFrame(rb).set_index(["variant", "regime"])

# %% [markdown]
# **The most interesting pattern in the project, and also the least certain.**
# - **In the 18 downtrend months, all three ensembles ranked stocks well:** mean IC ≈ +0.074, beating the index by
#   ≈1.0–1.5% a month.
# - **In the 74 uptrend months they ranked slightly *wrongly*** (IC ≈ −0.015).
# - **The models' main bet is a rebound bet** (notebook 03 §8.1): buy recent losers among profitable, high-beta growth
#   stocks.
#   - Such a bet pays when a falling market bounces back, which often happened in the month after the index had dropped
#     below its trend (April 2020, the 2022 rallies, April 2025).
#   - It costs money in steady uptrends, where winners keep winning.
#   - That is what a *regime-aware* system would want to exploit: use the model after declines, the index otherwise.
# - **Caution:**
#   - 18 downtrend months is a tiny sample, and the t-statistics are about 1.2–1.3.
#   - This breakdown was pre-specified as a diagnostic, not a decision rule.
#   - Any strategy built on it now would be designed after seeing the result.
# - **Honest framing:** this is a **hypothesis to test on new data**, ideally the 2006–2015 Phase C history, which
#   contains the 2008 crash and several more downtrends. It is not a finding to claim.

# %% [markdown]
# ### 4.3 How large an edge could this test detect?
# With *n* years of data and tracking error TE, the smallest annual excess return that would reach t ≈ 2 is about
# 2 × TE / √n. If that is larger than any plausible edge, a "fail" means "not detectable", not "proven absent".

# %%
yrs = len(ic) / 12
power = []
for v in ["MOM", "ENS_F", "ENS_T"]:
    te = final.loc[f"{v} top50", "TE"]
    power.append({"variant": v, "tracking error": te, "years": yrs, "minimum detectable excess /yr": 2 * te / np.sqrt(yrs),
                  "observed excess /yr": final.loc[f"{v} top50", "excess_ann"]})
pd.DataFrame(power).set_index("variant")

# %% [markdown]
# **Interpretation.**
# - **This test could detect only large edges.** With 7.7 years of data and 11–13% tracking error, an edge would need
#   to be about 8–10% a year before it could show up as statistically significant.
# - **The observed excess returns are between −4.8% and +0.7%.** A "fail" therefore means two different things:
#   - for large edges: "no edge of a size this test could detect";
#   - for small edges: "unproven", not "proven absent".
# - **A small real edge (1–2%/yr) would need decades of data to confirm.** That is one more reason why a longer history
#   (Phase C) is valuable.

# %% [markdown]
# ## 5. Verdict
#
# | Rule (pre-registered) | Result | Evidence |
# |---|---|---|
# | H1: fundamental + analyst data improve prediction | **FAIL** | IC gain +0.003, t 0.33; F better in 46% of months |
# | H2: ENS_F top-50 beats the S&P 500 TR | **FAIL** | −4.8%/yr, Sharpe 0.54 vs 0.98 |
# | H3: non-linear beats linear | **FAIL** | best (chosen after the fact) +0.007, t 1.04 |
# | H4: regime variables help | **FAIL** | +0.008, t 1.06; helped 2019–21, hurt 2022–26 |
# | H5: tuning helps | **FAIL** | ensemble IC 0.002 → 0.001 |
# | Signal rule (IC ≥ 0.02, t ≥ 2, both halves) | **No variant passes** | best mean IC 0.009 |
#
# **What the evidence says**
# 1. **Among S&P 500 stocks, month-ahead returns are close to unpredictable from public characteristics.** This holds
#    with richer data (fundamentals, analyst forecasts), more flexible models (forests, boosting, ranking, neural
#    networks) and tuning. It is consistent with the efficiency of the most heavily analysed market in the world, and
#    with Gu, Kelly & Xiu (2020), who find ML gains concentrated in small, illiquid stocks.
# 2. **Explaining is not predicting.** With hindsight the same features explain about 31% of the cross-section of
#    returns; in advance, about 0%. Winners and losers differ in beta, volatility and valuation, but which of those wins
#    each month depends on what the market does, and that cannot be known in advance.
# 3. **Relationships are regime-dependent.** Learned patterns worked in 2019–2021 and reversed in 2022–2026. The models
#    ranked stocks well in the few downtrend months and slightly wrongly in uptrends. That is the strongest argument for
#    regime-aware design, and also the main open question.
# 4. **The index is a tough benchmark.** In a decade led by mega-caps, equal-weight portfolios of 50 stocks start about
#    3.5 points a year behind.
#
# **Has this approach reached its practical limit?** For *monthly ranking of S&P 500 stocks with this feature set*:
# yes. Adding more models or tuning more finely would mostly add variants to the multiple-testing count.
#
# **What could change the conclusion (worth doing; not more complexity):**
# - **Testing the downtrend hypothesis on independent data**, the 2006–2015 Phase C history with the extra file
#   pending. Pre-register the rule "use the model only below the 10-month average", then run it once on years it has
#   never seen.
# - **A longer horizon** (quarterly or 12-month), where fundamentals and analyst revisions are documented to matter more
#   than for next month.
#
# **Variants tried in this project: 44** (25 earlier + 19 here).

# %%
def rule(diff):
    return bool(diff.mean() > 0 and be.nw_t(diff.values) >= 2)

h1 = pd.concat([ic[f"{m}_F"] - ic[f"{m}_P"] for m in fm.MODELS], axis=1).mean(axis=1)
best_nl = max([f"{m}_F" for m in ["RF", "XGB", "LMART", "MLP"]], key=lambda v: ic[v].mean())
e = final.loc["ENS_F top50"]
verdict = {
    "H1 new data help": rule(h1),
    "H2 ENS_F top-50 beats S&P 500 TR": bool(e["sharpe"] > final.loc["S&P 500 TR", "sharpe"] and e["excess_ann"] > 0 and e["t_NW"] >= 2),
    "H3 non-linear beats linear": rule(ic[best_nl] - ic["RIDGE_F"]),
    "H4 regime variables help": rule(ic["XGB_FR"] - ic["XGB_F"]),
    "H5 tuning helps": H5_PASS,
    "Signal rule passed by any variant": bool(ic_tab["reliable_signal"].any()),
}
pd.Series({k: "PASS" if v else "FAIL" for k, v in verdict.items()}).to_frame("result (computed)")

# %%
ic_tab.to_csv(RUN / "ic_all.csv")
final.to_csv(RUN / "perf_top50_final.csv")
