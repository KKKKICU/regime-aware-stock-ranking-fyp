# %% [markdown]
# # 07 · RQ3: can the system tell when its recommendations are reliable?
#
# **Research question (IR p.16):** *Do model agreement, rank margin, ranking stability, and data quality indicators
# distinguish periods in which top-ranked recommendations are more stable or fragile?*
#
# **Why this matters even if the models have little skill.** A responsible decision-support system should know when
# *not* to make a strong recommendation, and say so. RQ3 asks whether four simple, transparent signals, all
# available at decision time, can tell good months from bad ones.
#
# **Pre-registered design** (Protocol 2 §4). For the ensemble's top-10 (one share class per company):
#
# | Indicator | Definition | Intuition |
# |---|---|---|
# | **Agreement** | Average overlap (Jaccard) of the five models' top-10 lists | Do independent models pick the same stocks? |
# | **Margin** | Mean score of ranks 1–10 minus ranks 11–20, ÷ score spread | Is the top-10 clearly separated from the next 10? |
# | **Stability** | Share of this month's top-10 that were also in last month's | Is the list consistent, or churning? |
# | **Data quality** | 1 − share of missing feature values among the top-10 | Is the recommendation built on complete data? |
#
# **How the states are set:**
# - Each indicator becomes an **expanding percentile**: each month is ranked only against itself and earlier months.
# - The **composite** is their average.
# - Composite states, with thresholds taken from *earlier months only* after a 24-month burn-in:
#   - **normal** (top third);
#   - **cautious** (middle);
#   - **no strong recommendation** (bottom third).
#
# **Pre-registered tests:**
# 1. Spearman correlation between the composite and next-month top-10 excess return (NW t).
# 2. Coverage vs performance.
# 3. Normal minus other months, with a 90% bootstrap interval.
# 4. An abstention policy: hold the S&P 500 TR in "no strong recommendation" months.
#
# **"Reliability is informative"** requires test 1 to have NW t ≥ 2 **and** test 3's interval to exclude 0. Indicators
# are never presented as probabilities of profit.

# %%
%matplotlib inline
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from lab import fyp_models as fm
from lab import fyp_rq as rq

warnings.simplefilter("ignore")
pd.set_option("display.float_format", "{:,.3f}".format)
pd.set_option("display.width", 170)
plt.rcParams.update({"figure.figsize": (10, 3.8), "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 110})
DEV = ROOT / "reports/fyp_final/dev"
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
sc = pd.read_parquet(DEV / "scores_rq1.parquet")
idx_tr = pd.read_parquet(ROOT / "data/lseg/phase_abd/index_tr.parquet")
level = idx_tr[idx_tr.ric == ".SPXTR"].set_index("date")["close"].sort_index()
tbill = rq.load_tbill()
MEMBERS = [f"{m}_F2" for m in fm.MODELS]
sc["ENS_F2"] = fm.ensemble(panel, sc, MEMBERS)
RAW = [c[2:] for c in fm.SETS["F2"]]

win = panel[panel.decision.between(fm.FIRST_TEST, fm.LAST_TEST)].groupby("decision")[["entry_date", "exit_date", "mkt_ret"]].first()
cash = pd.Series({d: rq.window_cash(tbill, level.index, r.entry_date, r.exit_date) for d, r in win.iterrows()})
spx = win["mkt_ret"]
ew = fm.benchmark_returns(panel)["EW members"]
port = rq.overlay_portfolio(panel, sc["ENS_F2"], 10, None, cash)["ret"]
ic = fm.monthly_ic(panel, sc["ENS_F2"])
out = pd.DataFrame({"top10": port, "excess_vs_spx": port - spx.loc[port.index], "excess_vs_ew": port - ew.loc[port.index],
                    "rank_ic": ic})
print(f"{len(out)} test months; ensemble top-10 mean monthly excess vs S&P 500 TR {out.excess_vs_spx.mean():+.2%}")

# %% [markdown]
# ## 1. The four indicators

# %%
ind = rq.reliability_indicators(panel, sc, "ENS_F2", MEMBERS, RAW, k=10)
pct = ind.apply(rq.expanding_percentile)
composite = pct.mean(axis=1, skipna=False)
states = rq.reliability_states(composite, burn_in=24)
display(ind.describe().T[["mean", "std", "min", "max"]])
ind.corr(method="spearman").round(2)

# %%
fig, ax = plt.subplots(2, 1, figsize=(11, 5.5), sharex=True)
ind.plot(ax=ax[0], title="Raw indicators", lw=1)
ax[0].legend(fontsize=8, ncol=4)
colors = states.map({"normal": "tab:green", "cautious": "tab:orange", "no strong recommendation": "tab:red", "burn-in": "lightgray"})
ax[1].bar(composite.index, composite, width=25, color=colors)
ax[1].set_title("Composite reliability (green normal, orange cautious, red no strong recommendation, grey burn-in)")
plt.tight_layout()
states.value_counts().to_frame("months")

# %% [markdown]
# ## 2. Test 1: does reliability predict the outcome?

# %%
ev = out.join(composite.rename("composite")).join(states.rename("state")).join(pct)
ev = ev[ev.state != "burn-in"]
t1 = {}
for col in ["composite", "agreement", "margin", "stability", "data_quality"]:
    for y in ["excess_vs_spx", "excess_vs_ew", "rank_ic"]:
        rho, t = rq.nw_spearman(ev[col], ev[y])
        t1[(col, y)] = {"Spearman ρ": rho, "NW t": t}
t1 = pd.DataFrame(t1).T
t1.index.names = ["indicator", "outcome"]
T1_RHO, T1_T = t1.loc[("composite", "excess_vs_spx"), "Spearman ρ"], t1.loc[("composite", "excess_vs_spx"), "NW t"]
print(f"Evaluation months after burn-in: {len(ev)}. Pre-registered test 1 (composite vs excess over S&P 500 TR): "
      f"ρ = {T1_RHO:+.3f}, NW t = {T1_T:+.2f}")
t1.unstack("outcome").round(3)

# %% [markdown]
# ## 3. Tests 2 and 3: acting only when reliability is high

# %%
cov = []
for name, mask in [("all months", ev.state.notna()), ("normal or cautious", ev.state != "no strong recommendation"),
                   ("normal only", ev.state == "normal")]:
    g = ev[mask]
    cov.append({"act in": name, "months": len(g), "coverage": len(g) / len(ev),
                "mean excess vs S&P 500 TR": g.excess_vs_spx.mean(), "mean excess vs EW": g.excess_vs_ew.mean(),
                "mean rank IC": g.rank_ic.mean(), "share of months beating index": (g.excess_vs_spx > 0).mean()})
display(pd.DataFrame(cov).set_index("act in"))
by_state = ev.groupby("state")[["excess_vs_spx", "excess_vs_ew", "rank_ic", "top10"]].agg(["mean", "std", "count"])
display(by_state.round(4))
D3 = rq.block_bootstrap_group_diff(ev.excess_vs_spx, ev.state == "normal")
print(f"Test 3, normal minus other months (excess vs S&P 500 TR): {D3[0]:+.2%} per month, 90% CI [{D3[1]:+.2%}, {D3[2]:+.2%}]")

# %% [markdown]
# ## 4. Test 4: an abstention policy
# In "no strong recommendation" months, hold the S&P 500 TR instead of the top-10. A switch costs 10 bps each way.

# %%
use_index = (ev.state == "no strong recommendation").astype(float)
switch = use_index.diff().abs().fillna(0) * 2 * 10 / 1e4
policy = np.where(use_index == 1, spx.loc[ev.index], ev.top10) - switch
policy = pd.Series(policy, index=ev.index)
cmp = pd.DataFrame({k: rq.metrics(v, cash) for k, v in
                    {"S&P 500 TR": spx.loc[ev.index], "Ensemble top-10, always": ev.top10,
                     "Ensemble top-10 with abstention": policy}.items()}).T
cmp["months in index"] = [np.nan, 0, int(use_index.sum())]
cmp

# %% [markdown]
# ### 4.1 Is the abstention gain due to reliability, or would any abstention help?
# The ensemble's top-10 trails the index on average, so replacing *any* months with the index will tend to help. The
# fair benchmark is abstaining in the **same number of randomly chosen months** (descriptive check, added after the
# results).

# %%
rng = np.random.default_rng(0)
k = int(use_index.sum())
rand_sharpe = []
for _ in range(2000):
    m = np.zeros(len(ev), dtype=bool)
    m[rng.choice(len(ev), k, replace=False)] = True
    mm = pd.Series(m.astype(float), index=ev.index)
    sw = mm.diff().abs().fillna(0) * 2 * 10 / 1e4
    r = pd.Series(np.where(m, spx.loc[ev.index], ev.top10), index=ev.index) - sw
    rand_sharpe.append(rq.metrics(r, cash)["Sharpe"])
rand_sharpe = np.array(rand_sharpe)
pol_sharpe = cmp.loc["Ensemble top-10 with abstention", "Sharpe"]
print(f"Abstention guided by reliability: Sharpe {pol_sharpe:.3f}. Random abstention in {k} months: median "
      f"{np.median(rand_sharpe):.3f}, 90% range [{np.percentile(rand_sharpe, 5):.3f}, {np.percentile(rand_sharpe, 95):.3f}]; "
      f"share of random draws doing at least as well: {(rand_sharpe >= pol_sharpe).mean():.0%}")

# %% [markdown]
# ## 5. Answer to RQ3
#
# **Pre-registered verdict: reliability is not informative.**
# - **Test 1:** the composite is unrelated to the next month's excess return over the index (ρ = −0.03, NW t = −0.24,
#   67 months after burn-in).
# - **Test 3:** "normal" months did no better than the others (−0.16% a month, 90% interval −2.0% to +2.1%).
# - **Coverage vs performance:** acting only in high-reliability months does not improve outcomes. "Normal only" months
#   averaged −0.4% a month against the index, the same as all months.
#
# **The abstention policy looked helpful, but was not.**
# - Holding the index in the 22 "no strong recommendation" months raised Sharpe from 0.33 to 0.40 and cut the worst
#   drawdown from −32% to −26%.
# - But abstaining in 22 *random* months does about as well (median Sharpe 0.37; 41% of random choices match or beat
#   it).
# - The gain comes from replacing an underperforming portfolio with the index, not from the indicators knowing which
#   months were bad.
#
# **One pattern worth recording, not claiming.** Higher model **agreement** went with *worse* outcomes (ρ −0.27 with
# the ensemble's rank IC, t −2.4; ρ −0.23 with excess over equal-weight, t −2.7).
# - A plausible reading: the five models agree when they lean on the same factor tilt (e.g. the reversal / high-beta
#   bet of notebook 03), so agreement signals a crowded single bet, not robustness.
# - But it is 2 of 15 correlations computed here, its sign was not pre-specified, and it would need confirmation on
#   new data.
#
# **Why it fails, in one sentence:** reliability indicators can only flag *when* a model's signal is trustworthy if
# there is a signal to begin with. Notebooks 03–05 showed the rankings have essentially no out-of-sample skill, so
# there is nothing for the indicators to separate.
#
# **Answer to RQ3 (development sample).** Model agreement, rank margin, ranking stability and data quality, combined
# as pre-registered, **do not distinguish** months in which the top-ranked recommendations performed better or worse.
# The system's honest default state is therefore "no strong recommendation". That is an appropriate output for a
# responsible decision-support tool, and the dashboard should show it.

# %%
INFORMATIVE = bool(T1_T >= 2 and (D3[1] > 0 or D3[2] < 0))
print("Pre-registered verdict:", "reliability is informative" if INFORMATIVE else "reliability is NOT informative")
ind.to_csv(DEV / "rq3_indicators.csv")
t1.to_csv(DEV / "rq3_tests.csv")
cmp.to_csv(DEV / "rq3_abstention.csv")
