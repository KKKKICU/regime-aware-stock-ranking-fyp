# %% [markdown]
# # 06 · RQ2: does regime-dependent exposure improve risk-adjusted outcomes?
#
# **Research question (IR p.16):** *Does regime-dependent equity exposure improve risk-adjusted portfolio outcomes
# and drawdown behaviour relative to an otherwise identical fully invested portfolio?*
#
# **Idea.** Notebooks 03–05 showed that *which* stocks will win next month is close to unpredictable. *Risk* is
# different:
# - volatility clusters, so a turbulent month tends to follow a turbulent month;
# - long declines tend to persist for a while.
#
# A regime rule does not pick stocks. It decides **how much** to hold in the market and how much to park in T-bills.
#
# **Pre-registered design** (Protocol 2 §3, written before this run):
#
# | | Rule | Exposure | Why |
# |---|---|---|---|
# | **R1** (primary) | S&P 500 TR vs its 10-month moving average (month-end levels) | 100% above, 50% below | The IR's "transparent market risk rule"; Faber (2007) trend following |
# | **R2** (secondary) | Volatility target: min(1, 16% ÷ EWMA volatility of daily index returns) | 0–100% | Moreira & Muir (2017); best rule in this project's Stage 1 study |
#
# - **Timing:** both rules use only data up to the decision close and are held for the next holding month.
# - **Cash:** earns the 3-month T-bill.
# - **Costs:** 10 bps per unit of exposure change and on every stock trade.
#
# **Three base portfolios,** each compared with *itself* fully invested:
# - the S&P 500 TR index;
# - the IR's heuristic top-10;
# - LambdaMART top-10 (from notebook 05).
#
# **Decision rule:**
# - "**Improves**" = higher Sharpe, higher Sortino **and** smaller max drawdown, with the 90% bootstrap interval of the
#   Sharpe gain above 0.
# - "**Directional**" = all three point estimates improve, but the interval includes 0.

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

win = panel[panel.decision.between(fm.FIRST_TEST, fm.LAST_TEST)].groupby("decision")[["entry_date", "exit_date", "mkt_ret"]].first()
decisions = list(win.index)
cash = pd.Series({d: rq.window_cash(tbill, level.index, r.entry_date, r.exit_date) for d, r in win.iterrows()})
spx = win["mkt_ret"]
x1, x2 = rq.r1_exposure(level, decisions), rq.r2_exposure(level, decisions)
print(f"{len(decisions)} decisions {decisions[0].date()} → {decisions[-1].date()}; "
      f"T-bill over the period {(1 + cash).prod() ** (12 / len(cash)) - 1:.2%}/yr")

# %% [markdown]
# ## 1. What the rules did

# %%
fig, ax = plt.subplots(2, 1, figsize=(11, 5.5), sharex=True)
(1 + spx).cumprod().plot(ax=ax[0], color="k", title="S&P 500 TR (growth of $1)")
ax[1].step(x1.index, x1, where="post", label="R1: 10-month average (primary)", color="tab:red")
ax[1].step(x2.index, x2, where="post", label="R2: volatility target", color="tab:blue")
ax[1].set_ylim(0, 1.05)
ax[1].set_title("Equity exposure decided at each month-end")
ax[1].legend(fontsize=8)
plt.tight_layout()
pd.DataFrame({"average exposure": [x1.mean(), x2.mean()], "months not fully invested": [(x1 < 1).sum(), (x2 < 1).sum()],
              "exposure changes": [(x1.diff().abs() > 0).sum(), (x2.diff().abs() > 1e-9).sum()]}, index=["R1", "R2"])

# %% [markdown]
# ## 2. Results: each base portfolio vs itself fully invested

# %%
bases = {"S&P 500 TR": None, "MOMRISK top-10": fm.momrisk(panel.loc[sc.index]), "LMART top-10": sc["LMART_F2"]}
rets, table, boots = {}, [], {}
for bname, score in bases.items():
    for rname, x in [("fully invested", None), ("R1", x1), ("R2", x2)]:
        if score is None:
            r = spx.copy() if x is None else rq.overlay_index(spx, x, cash)
        else:
            r = rq.overlay_portfolio(panel, score, 10, x, cash)["ret"]
        rets[(bname, rname)] = r
        m = rq.metrics(r, cash)
        table.append({"base": bname, "exposure": rname, **m, "avg exposure": 1.0 if x is None else x.mean()})
    for rname in ("R1", "R2"):
        boots[(bname, rname)] = rq.block_bootstrap(rets[(bname, rname)], rets[(bname, "fully invested")], cash)
res = pd.DataFrame(table).set_index(["base", "exposure"])
res

# %%
rows = []
for (bname, rname), b in boots.items():
    rows.append({"base": bname, "rule": rname,
                 "ΔSharpe": b["Sharpe"][0], "ΔSharpe 90% CI": f"[{b['Sharpe'][1]:+.2f}, {b['Sharpe'][2]:+.2f}]",
                 "ΔSortino": b["Sortino"][0], "Δ max drawdown (pts)": b["maxDD"][0] * 100,
                 "Δ drawdown 90% CI": f"[{b['maxDD'][1] * 100:+.1f}, {b['maxDD'][2] * 100:+.1f}]",
                 "verdict": rq.rq2_verdict(b)})
rq2 = pd.DataFrame(rows).set_index(["base", "rule"])
rq2

# %% [markdown]
# **How to read Δ drawdown:** drawdowns are negative numbers, so a **positive** Δ means the rule's worst peak-to-trough
# loss was *smaller* than fully invested.

# %% [markdown]
# ## 3. Drawdowns over time (S&P 500 TR base)

# %%
fig, ax = plt.subplots(figsize=(11, 3.8))
for rname, c in [("fully invested", "k"), ("R1", "tab:red"), ("R2", "tab:blue")]:
    w = (1 + rets[("S&P 500 TR", rname)]).cumprod()
    (w / w.cummax() - 1).plot(ax=ax, label=rname, color=c, lw=1.6 if rname != "fully invested" else 1.0)
ax.set_title("Drawdown from previous peak, S&P 500 TR base")
ax.legend()

# %% [markdown]
# ## 4. Outcomes by regime state
# Did the rules cut exposure in months that turned out badly, or just pay T-bill rates while the market rose?

# %%
state = pd.DataFrame({"S&P 500 TR next month": spx, "R1 state": np.where(x1 < 1, "below average (50%)", "above average (100%)"),
                      "R2 state": np.where(x2 < 0.999, "high volatility (<100%)", "calm (100%)")})
by_r1 = state.groupby("R1 state")["S&P 500 TR next month"].agg(["count", "mean", "std", "min"])
by_r2 = state.groupby("R2 state")["S&P 500 TR next month"].agg(["count", "mean", "std", "min"])
display(by_r1)
by_r2

# %% [markdown]
# ## 5. Robustness: trading costs

# %%
rob = []
for c in (5, 25):
    for rname, x in [("R1", x1), ("R2", x2)]:
        r = rq.overlay_index(spx, x, cash, cost_bps=c)
        rob.append({"cost (bps)": c, "rule": rname, "ΔSharpe vs index": rq.metrics(r, cash)["Sharpe"] - rq.metrics(spx, cash)["Sharpe"]})
pd.DataFrame(rob).pivot(index="rule", columns="cost (bps)", values="ΔSharpe vs index")

# %% [markdown]
# **What the state tables show.** Both rules identified genuinely riskier months:
# - after the index fell below its 10-month average, next-month volatility was about 8.2% vs 3.7%;
# - the single worst month (−19.9%) fell in a flagged state.
#
# But in 2019–2026 those months were *also* followed by the strongest rebounds: +3.0% a month on average vs +1.0% in
# calm months. Cutting exposure removed part of the crash and part of the recovery.

# %% [markdown]
# ## 6. Answer to RQ2
#
# **Pre-registered verdict: "no improvement" for all six combinations** (2 rules × 3 base portfolios).
# - **Sharpe is unchanged or slightly lower:** ΔSharpe from −0.01 (R1 on the index) to −0.10 (R2 on LambdaMART), and
#   every 90% interval includes 0. Sortino moves the same way.
# - **Drawdowns are smaller in every case.** The worst loss is 3.6–8.3 points smaller (e.g. index −23.8% → −20.2% with
#   R1), but the intervals include 0.
# - **The trade-off is clear:** R1 cut volatility from 17.0% to 13.1% (−23%) while average exposure fell only 10%. That
#   is real risk timing. But CAGR fell from 16.3% to 13.2%, because the flagged months included the sharpest
#   rebounds.
#
# **Why it differs from the project's earlier Stage 1 result.** Over 2008–2026, the volatility target beat buy-and-hold
# on Sharpe (0.64 vs 0.55), largely by side-stepping 2008. 2008 was a *slow* decline lasting more than a year, exactly
# what trend and volatility rules are built for. 2019–2026 had only *fast*, V-shaped crashes:
# - **COVID (2020):** R1 helped, with a drawdown of −14% vs −24%.
# - **2022–23:** R1 was whipsawed, at 50% exposure during the rally, so its drawdown lasted longer.
#
# **Answer to RQ2 (development sample).** Regime-dependent exposure **reduced volatility and drawdowns but did not
# improve risk-adjusted returns** in 2019–2026, for the index or for either stock portfolio. Its value depends on the
# *type* of crisis: protective in prolonged declines, costly in rapid crash-and-rebound episodes. The untouched 2006–2015
# sample, which contains the 2008 crisis, is the decisive test of the stock-portfolio versions (Protocol 2, claim C2).

# %%
res.to_csv(DEV / "rq2_metrics.csv")
rq2.to_csv(DEV / "rq2_comparison.csv")
