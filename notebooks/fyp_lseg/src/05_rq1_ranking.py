# %% [markdown]
# # 05 · RQ1: how do the heuristic, Elastic Net and LambdaMART compare?
#
# **Research question (IR p.15):** *How do a transparent momentum-risk heuristic, Elastic Net, and XGBoost
# LambdaMART compare in out-of-sample monthly ranking performance?*
#
# This notebook answers it exactly as pre-registered in Protocol 2 (`reports/fyp_final/PROTOCOL.md` §2).
#
# | Aspect | Choice |
# |---|---|
# | Models (IR) | **MOMRISK** heuristic = mean rank of 12-1 momentum, 6-1 momentum and 52-week-high, minus volatility; **Elastic Net** (cross-validated inside each training window); **LambdaMART** (XGBoost ranking) |
# | Extended | Ridge (substitute if Elastic Net is degenerate), random forest, XGBoost, MLP, ensemble |
# | Features | **F2**: the 38 run1 features with the fiscal-year-roll bug in analyst revisions fixed (notebook 02 §4.5) |
# | Metrics (IR Table 11) | NDCG@5 and @10, IC, rank IC, top-10 hit rate, net top-10 return (top-5 robustness) |
# | Portfolios | Top-10 / top-5 equal weight, **one share class per company**, 10 bps |
# | Test | 92 monthly decisions 2019-01 → 2026-08, expanding walk-forward |
# | Decision rule | A ranks better than B if the paired monthly differences in **both** NDCG@10 and rank IC are > 0 with NW t ≥ 2 |
#
# **Reading the metrics**
# - **NDCG@10** asks: "of the 10 stocks the model ranks highest, how good were they, relative to the best possible
#   10?". It is the IR's primary ranking metric, because only the top of the list is bought.
# - **Rank IC** asks: "how well does the whole ordering match next month's returns?".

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
DEV = ROOT / "reports/fyp_final/dev"
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
sc = pd.read_parquet(DEV / "scores_rq1.parquet")
fits = pd.DataFrame(json.loads((DEV / "fits_rq1.json").read_text()))
run1 = pd.read_parquet(ROOT / "reports/ml_comparison/run1/scores_default.parquet")
test = panel.loc[sc.index]
sc["MOMRISK"] = fm.momrisk(test)
sc["MOM"] = test["r_mom12_1"]
sc["ENS_F2"] = fm.ensemble(panel, sc, [f"{m}_F2" for m in fm.MODELS])
print(f"{len(test):,} test stock-months, {test.decision.nunique()} decisions")

# %% [markdown]
# ## 1. Is Elastic Net degenerate again?
# In the earlier `benchmark_eval` run, Elastic Net's cross-validation chose so strong a penalty that every coefficient
# was zero, so it predicted a constant. The protocol says: report it as degenerate and use ridge as the labelled
# substitute.

# %%
en = fits[fits.variant == "ENET_F2"]
coef_nonzero = en["importance"].apply(lambda d: sum(abs(v) > 0 for v in d.values()))
enet_tab = pd.DataFrame({"year": en["year"], "chosen alpha": en["enet_alpha"], "l1 ratio": en["enet_l1"],
                         "non-zero coefficients (of 38)": coef_nonzero, "constant prediction": en["constant_prediction"]}).set_index("year")
ENET_DEGENERATE = bool(en["constant_prediction"].any() or (coef_nonzero == 0).any())
LINEAR = "RIDGE_F2" if ENET_DEGENERATE else "ENET_F2"
print("Elastic Net degenerate in at least one year:", ENET_DEGENERATE, "→ linear model used in the comparison:", LINEAR)
enet_tab

# %% [markdown]
# ## 2. Ranking metrics for every model

# %%
MODELS = ["MOMRISK", "ENET_F2", "RIDGE_F2", "LMART_F2", "RF_F2", "XGB_F2", "MLP_F2", "ENS_F2", "MOM"]
bench = fm.benchmark_returns(panel)
series, rows = {}, []
for v in MODELS:
    s = sc[v]
    deg = v == "ENET_F2" and ENET_DEGENERATE
    m = {"ndcg5": fm.ndcg_at_k(panel, s, 5), "ndcg10": fm.ndcg_at_k(panel, s, 10),
         "ic": fm.monthly_pearson_ic(panel, s), "rank_ic": fm.monthly_ic(panel, s), "hit10": fm.hit_rate(panel, s, 10)}
    series[v] = m
    row = {"model": v, "NDCG@5": m["ndcg5"].mean(), "NDCG@10": m["ndcg10"].mean(), "IC": m["ic"].mean(),
           "rank IC": m["rank_ic"].mean(), "rank IC t": be.nw_t(m["rank_ic"].dropna().values),
           "top-10 hit rate": m["hit10"].mean()}
    if deg:   # constant predictions: the "ranking" is an arbitrary tie-break, so its metrics mean nothing
        row = {"model": v + " (degenerate: constant)"}
    if not deg:
        for k in (10, 5):
            r = fm.portfolio(panel, s, k, dedupe=True)["ret"]
            st = be.summarize(r, bench["SPX TR"].loc[r.index])
            row[f"top{k} CAGR"], row[f"top{k} Sharpe"], row[f"top{k} excess/yr"] = st["CAGR"], st["sharpe"], st["excess_ann"]
    rows.append(row)
spx = be.summarize(bench["SPX TR"], bench["SPX TR"])
metrics = pd.DataFrame(rows).set_index("model")
print(f"S&P 500 TR over the same months: CAGR {spx['CAGR']:.1%}, Sharpe {spx['sharpe']:.2f} "
      "(chance levels for the ranking metrics are measured in the next cell).")
metrics

# %% [markdown]
# **What "random" looks like.** These metrics have no natural zero, so the chance level is estimated directly: the same
# NDCG/hit-rate calculations on randomly shuffled scores. Without that reference, an NDCG of 0.42 could look like either
# success or failure.

# %%
rng = np.random.default_rng(0)
rand = []
for i in range(20):
    s = pd.Series(rng.uniform(size=len(test)), index=test.index)
    rand.append({"NDCG@10": fm.ndcg_at_k(panel, s, 10).mean(), "hit10": fm.hit_rate(panel, s, 10).mean()})
rand = pd.DataFrame(rand)
print(f"Random scores (20 draws): NDCG@10 {rand['NDCG@10'].mean():.3f} ± {rand['NDCG@10'].std():.3f}; "
      f"hit rate {rand['hit10'].mean():.3f} ± {rand['hit10'].std():.3f}")

# %% [markdown]
# ### 2.1 A trap in NDCG: it rewards volatility
# NDCG gives credit when a pick lands in the top return quintile (gain 15) but **no penalty** when it lands in the
# bottom one (gain 0). Volatile stocks land in *both* extremes more often, so a list of volatile stocks can score well
# with no idea which way they will move. The check below scores three simple, model-free lists the same way.

# %%
diag = []
for name, s in [("highest beta", test["r_beta126"]), ("most volatile", test["r_vol63"]),
                ("least volatile", -test["r_vol63"])]:
    diag.append({"list": name, "NDCG@10": fm.ndcg_at_k(panel, s, 10).mean(), "rank IC": fm.monthly_ic(panel, s).mean()})
vol_corr = {v: test.assign(s=sc[v]).groupby("decision").apply(lambda g: g["s"].rank().corr(g["r_vol63"])).mean()
            for v in ["MOMRISK", "LMART_F2", LINEAR, "ENS_F2", "MOM"]}
display(pd.DataFrame(diag).set_index("list"))
pd.Series(vol_corr).to_frame("correlation of model score with volatility rank")

# %% [markdown]
# **Finding: NDCG@10 is largely a volatility measure here.**
# - Simply picking the **highest-beta** stocks scores NDCG@10 ≈ 0.44, and the **most volatile** ≈ 0.43. Both beat
#   LambdaMART (0.41). The **least volatile** list scores ≈ 0.30, about the heuristic's 0.32.
# - LambdaMART's scores correlate **+0.58** with volatility; the heuristic's **−0.57**, because it subtracts volatility
#   by design.
# - So the large NDCG gap between them mostly measures their opposite volatility tilts, not ranking skill.
# - This is why the protocol required NDCG **and** the symmetric rank IC to agree before declaring a winner.
#   Recommendation for the report: with a gain function like 2^g − 1, NDCG must be read alongside a symmetric metric
#   or a volatility-matched baseline.

# %% [markdown]
# ## 3. The pre-registered comparison
# Paired monthly differences: for each month, model A's metric minus model B's. This cancels out what the market did
# that month and isolates the ranking difference.

# %%
pairs = [("LMART_F2", "MOMRISK"), ("LMART_F2", LINEAR), (LINEAR, "MOMRISK")]
cmp_rows = []
for a, b in pairs:
    dn = series[a]["ndcg10"] - series[b]["ndcg10"]
    di = series[a]["rank_ic"] - series[b]["rank_ic"]
    tn, ti = be.nw_t(dn.dropna().values), be.nw_t(di.dropna().values)
    if dn.mean() > 0 and di.mean() > 0 and tn >= 2 and ti >= 2:
        verdict = f"{a} ranks better"
    elif dn.mean() < 0 and di.mean() < 0 and tn <= -2 and ti <= -2:
        verdict = f"{b} ranks better"
    else:
        verdict = "not distinguishable"
    cmp_rows.append({"comparison": f"{a} − {b}", "NDCG@10 diff": dn.mean(), "NW t": tn, "rank IC diff": di.mean(),
                     "NW t ": ti, "verdict": verdict})
rq1 = pd.DataFrame(cmp_rows).set_index("comparison")
rq1

# %% [markdown]
# ## 4. Did fixing the analyst-revision bug change anything?
# The same five models on run1's feature set (F, with the roll-contaminated revisions) and on F2 (corrected), over the
# identical test months.

# %%
fix = []
for m in fm.MODELS:
    a = fm.monthly_ic(panel, sc[f"{m}_F2"])
    b = fm.monthly_ic(panel, run1.loc[sc.index, f"{m}_F"])
    d = a - b
    fix.append({"model": m, "rank IC run1 (F)": b.mean(), "rank IC fixed (F2)": a.mean(), "difference": d.mean(),
                "NW t": be.nw_t(d.dropna().values)})
fix = pd.DataFrame(fix).set_index("model")
rv = test[["decision", "r_rev3_eps", "r_rev3_eps_v1", "target_rank"]].dropna()
single = pd.Series({
    "run1 revision feature (contaminated)": rv.groupby("decision").apply(lambda g: g["r_rev3_eps_v1"].corr(g["target_rank"])).mean(),
    "corrected revision feature": rv.groupby("decision").apply(lambda g: g["r_rev3_eps"].corr(g["target_rank"])).mean()})
display(fix)
single.to_frame("single-feature rank IC (test months)")

# %% [markdown]
# ## 5. Over time

# %%
fig, ax = plt.subplots(1, 2, figsize=(14, 3.8))
for v, c in [("LMART_F2", "tab:red"), ("MOMRISK", "tab:blue"), (LINEAR, "tab:green"), ("ENS_F2", "tab:purple")]:
    series[v]["rank_ic"].cumsum().plot(ax=ax[0], label=v, color=c)
    (series[v]["ndcg10"] - rand["NDCG@10"].mean()).cumsum().plot(ax=ax[1], label=v, color=c)
ax[0].set_title("Cumulative rank IC")
ax[1].set_title("Cumulative NDCG@10 above the random level")
for a in ax:
    a.axhline(0, color="k", lw=0.6)
    a.legend(fontsize=8)
plt.tight_layout()

# %% [markdown]
# ### 5.1 Walk-forward trading: what would $1 have become?
# This is the out-of-sample test in money terms:
# - Each January every model is refit on data available at that point.
# - The model then picks a top-10 (one share class per company, equal weight, 10 bps costs) at each month-end of that
#   year, without seeing those months.
#
# The top panel shows growth of $1 on a log scale; the bottom panel shows the loss from the previous peak.
# Five series are coloured: the three IR models, the best ML model and the momentum baseline. The rest are grey.

# %%
from lab import fyp_plots as fp

win = panel[panel.decision.between(fm.FIRST_TEST, fm.LAST_TEST)].groupby("decision")[["entry_date", "exit_date"]].first()
NAMES = {"MOM": "Momentum (baseline)", "MLP_F2": "MLP", "XGB_F2": "XGBoost", "ENS_F2": "Ensemble",
         "RF_F2": "Random forest", "LMART_F2": "LambdaMART (IR)", LINEAR: f"{LINEAR.split('_')[0].title()} (IR linear)",
         "MOMRISK": "MOMRISK heuristic (IR)"}
wf = {"S&P 500 TR": bench["SPX TR"], "EW all members": bench["EW members"]}
for v, n in NAMES.items():
    wf[n] = fm.portfolio(panel, sc[v], 10, dedupe=True)["ret"]
wf = pd.DataFrame(wf).loc[win.index]
hold_year = pd.DatetimeIndex(win["entry_date"]).year   # the month a position is held
wf.index = pd.DatetimeIndex(win["exit_date"])         # plotted at the end of each holding window
FIG = ROOT / "reports/fyp_final/figures"
FIG.mkdir(exist_ok=True)
f1 = fp.growth_and_drawdown(
    wf, win["entry_date"].iloc[0],
    highlight=["Momentum (baseline)", "MLP", "LambdaMART (IR)", "MOMRISK heuristic (IR)", NAMES[LINEAR]],
    context=["XGBoost", "Ensemble", "Random forest", "EW all members"],
    title=f"Walk-forward out-of-sample trading, top-10 equal weight, 10 bps costs "
          f"({wf.index[0]:%b %Y} to {wf.index[-1]:%b %Y})",
    note="Grey lines: XGBoost, ensemble, random forest, equal-weight members. Development sample; Phase C "
         "confirmation pending. Research, not investment advice.")
f1.savefig(FIG / "walk_forward_growth.png", dpi=160)
plt.show()

# %% [markdown]
# ### 5.2 Year by year: did any model beat the index consistently?
# Each cell is that calendar year's compounded return minus the S&P 500 TR's, in percentage points. Blue cells beat
# the index and red cells lagged. The last column is the whole-period difference in compound annual growth.

# %%
order = ["Momentum (baseline)", "MLP", "XGBoost", "Ensemble", "Random forest", "LambdaMART (IR)", NAMES[LINEAR],
         "MOMRISK heuristic (IR)", "EW all members"]
first, last = win["entry_date"].iloc[0], win["entry_date"].iloc[-1]
f2 = fp.excess_by_year(
    wf, hold_year, order,
    title="Each year's return minus the S&P 500 TR (percentage points). Blue = beat the index, red = lagged",
    note=f"* partial year ({first.year}: {first:%b}–Dec, {last.year}: Jan–{last:%b}). CAGR gap = whole-period compound "
         "annual return minus the S&P 500 TR's.")
f2.savefig(FIG / "walk_forward_by_year.png", dpi=160)
plt.show()
yr = (1 + wf).groupby(np.asarray(hold_year)).prod() - 1
beat = yr[order].gt(yr["S&P 500 TR"], axis=0)
pre26 = (1 + wf[np.asarray(hold_year) < 2026]).prod()
pd.DataFrame({"years beating the index": beat.sum(), "of": len(yr),
              "growth of $1, full period": (1 + wf).prod()[order], "growth of $1 to end-2025": pre26[order]}).assign(
    **{"index, to end-2025": pre26["S&P 500 TR"]})

# %% [markdown]
# **What the walk-forward shows.**
# - **Momentum's lead comes from one year.** Four strategies end above the index's $3.19: momentum, the MLP,
#   XGBoost and the ensemble.
#   - Momentum's whole lead comes from 2026. At the end of 2025 it was still slightly *behind* the index ($2.73 vs $2.83).
# - **No model beats the index consistently.** The best records are the MLP and XGBoost, which each beat it in 5 of
#   8 years.
#   - Gains cluster in a few large years: the ensemble +67 and random forest +51 points in the 2020 rebound;
#     LambdaMART +30 and +34 in 2025–26.
#   - Those are offset by large losses elsewhere: LambdaMART −29 and the ensemble −30 in 2024.
# - **Drawdowns show the price of the high-beta tilt.** LambdaMART lost 56% in COVID (index −24%) and stayed far
#   below its peak through most of 2022–2025.
# - **The IR's heuristic is the mirror image.** MOMRISK beat the index mainly in the 2022 bear market (+20 points),
#   which fits its low beta (notebook 08).

# %% [markdown]
# ## 6. Answer to RQ1
#
# **Elastic Net is degenerate in all eight years.**
# - Its own cross-validation inside each training window chose a penalty (α ≈ 0.014–0.038) that sets every one of the
#   38 coefficients to zero. It predicts a constant.
# - That is itself a finding: on data available at the time, the best *linear* forecast of next month's ranking was
#   "no ranking".
# - As pre-registered, ridge stands in as the linear model and is labelled as the substitute.
#
# **The pre-registered comparison: all three pairs are "not distinguishable".**
# - LambdaMART beats the heuristic (+0.094, t 2.6) and ridge (+0.054, t 2.3) on NDCG@10.
# - But it does not beat them on rank IC (t 0.35 and 0.50).
# - §2.1 shows why the two metrics disagree: NDCG rewards volatile picks. LambdaMART leans toward volatile stocks and
#   the heuristic away from them, so the NDCG gap measures their volatility tilts.
#
# **Against chance:**
# - Every model's rank IC is within ±0.011 of zero (|t| < 0.8).
# - Top-10 hit rates range from 0.45 to 0.51, around the random level of 0.47. Only plain momentum (0.51) and the MLP
#   (0.505) are slightly above it.
#
# **Portfolios** (top-10, one share class per company, net 10 bps):
# - **None matches the S&P 500 TR's Sharpe of 0.98.** Plain momentum comes closest (0.84, +7.6%/yr, 31% volatility),
#   then the MLP (0.73).
# - **The IR's heuristic loses 10.5%/yr.** Its low-volatility tilt was the wrong side of a decade led by high-beta
#   mega-caps.
#
# **The analyst-revision bug was real, but fixing it changed little.** Rank IC rose by +0.003 on average (t ≈ 1, not
# significant), and the corrected revision feature on its own has the same IC (0.009) as the contaminated one. So
# run1's negative H1 result was *not* caused by the bug.
#
# **Answer to RQ1.**
# - In out-of-sample monthly ranking of point-in-time S&P 500 stocks (2019–2026), the transparent heuristic, Elastic
#   Net (degenerate; ridge as substitute) and LambdaMART are **statistically indistinguishable**.
# - **None ranks better than chance on the symmetric rank-IC metric.**
# - Differences on NDCG@10 mainly reflect each method's exposure to volatility, not ranking skill.
#
# These are development-sample results; their ordering is re-tested once on the untouched 2006–2015 data (Protocol 2,
# §6, claim C1).

# %%
metrics.to_csv(DEV / "rq1_metrics.csv")
rq1.to_csv(DEV / "rq1_comparison.csv")
fix.to_csv(DEV / "rq1_bugfix_effect.csv")
