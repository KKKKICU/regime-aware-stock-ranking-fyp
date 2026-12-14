# %% [markdown]
# # 11 · Explorations E12, E13: the regime rule on the ensemble (the whole regime-aware system)
#
# **Why.** The title promises a regime-aware ML *system*: the model chooses the stocks and a regime rule decides how
# much to hold. RQ2 (notebook 06) tested the rules on the index, the MOMRISK top-10 and the LambdaMART top-10, the
# IR's named bases. The ensemble top-10 became the main model later, so the two layers were never tested together.
#
# | # | Name | Rule |
# |---|---|---|
# | **E12** | **Regime-aware system** = ensemble top-10 + R1 | hold 100% when the S&P 500 TR is at or above its 10-month average, 50% (rest in T-bills) when below |
# | **E13** | Ensemble top-10 + R2 | hold min(1, 16% ÷ the index's recent volatility) |
#
# **Pre-registered** in Protocol 2 §9 amendment A4 (commit `9f49865`, tag `pre-a4-2026-12-08`, before this notebook
# existed). **Post-hoc:** added after the RQ2, A2 and A3 results were seen. The last 2 of the 8 exploration slots, so
# the project count goes 64 → **66**. **Run once.** Development sample only: the Phase C confirmation is not repeated.
#
# **Two verdicts each:**
# - **vs the ensemble fully invested:** the RQ2 rule ("improves" = higher Sharpe, higher Sortino and smaller drawdown,
#   with the 90% bootstrap interval of the Sharpe gain above 0; "directional" = the three agree, interval includes 0).
# - **vs the S&P 500 TR:** the A2 rule (notebook 09).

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
from lab import fyp_plots as fp
from lab import fyp_rq as rq

warnings.simplefilter("ignore")
pd.set_option("display.float_format", "{:,.3f}".format)
pd.set_option("display.width", 170)
DEV = ROOT / "reports/fyp_final/dev"
N_VARIANTS = 66
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
sc = pd.read_parquet(DEV / "scores_rq1.parquet")
ens = fm.ensemble(panel, sc, [f"{m}_F2" for m in fm.MODELS]).reindex(panel.index)
idx_tr = pd.read_parquet(ROOT / "data/lseg/phase_abd/index_tr.parquet")
level = idx_tr[idx_tr.ric == ".SPXTR"].set_index("date")["close"].sort_index()
tbill = rq.load_tbill()
win = panel[panel.decision.between(fm.FIRST_TEST, fm.LAST_TEST)].groupby("decision")[["entry_date", "exit_date", "mkt_ret"]].first()
decisions = list(win.index)
cash = pd.Series({d: rq.window_cash(tbill, level.index, r.entry_date, r.exit_date) for d, r in win.iterrows()})
spx = win["mkt_ret"]
ew = fm.benchmark_returns(panel)["EW members"]
x1, x2 = rq.r1_exposure(level, decisions), rq.r2_exposure(level, decisions)

BASE = "Ensemble top-10 (fully invested)"
RULES = {"E12 regime-aware system (ENS + R1)": x1, "E13 ENS + R2": x2}
bt = {BASE: rq.overlay_portfolio(panel, ens, 10, None, cash)}
bt.update({n: rq.overlay_portfolio(panel, ens, 10, x, cash) for n, x in RULES.items()})
R = {"S&P 500 TR": spx, "EW members": ew, **{n: b["ret"].loc[win.index] for n, b in bt.items()}}
assert all(len(r) == 92 and r.notna().all() for r in R.values())
print(f"{len(decisions)} decisions {decisions[0].date()} → {decisions[-1].date()}")
pd.DataFrame({"average exposure": [x1.mean(), x2.mean()], "months not fully invested": [(x1 < 1).sum(), (x2 < 0.999).sum()],
              "lowest exposure": [x1.min(), x2.min()]}, index=["R1", "R2"])

# %% [markdown]
# ## 1. Pre-registered results

# %%
rows, boots = [], {}
vol_spx = rq.metrics(spx, cash)["vol"]
for name, r in R.items():
    m = rq.metrics(r, cash)
    row = {"name": name, **m, "avg exposure": bt[name]["exposure"].loc[win.index].mean() if name in bt else 1.0}
    if name != "S&P 500 TR":
        c = rq.capm(r, spx, cash)
        row.update({"β": c["beta"], "α / yr": c["alpha_ann"], "α NW t": c["alpha_t"],
                    "IR vs index": rq.sharpe_inference(r - spx)["Sharpe"]})
    if name in RULES:
        bb, bi = rq.block_bootstrap(r, R[BASE], cash), rq.block_bootstrap(r, spx, cash)
        boots[name] = {"vs base": bb, "vs index": bi}
        row.update({"ΔSharpe vs base": bb["Sharpe"][0], "CI vs base": f"[{bb['Sharpe'][1]:+.2f}, {bb['Sharpe'][2]:+.2f}]",
                    "ΔSortino vs base": bb["Sortino"][0], "Δ max DD vs base (pts)": bb["maxDD"][0] * 100,
                    "verdict vs base": rq.rq2_verdict(bb),
                    "ΔSharpe vs index": bi["Sharpe"][0], "CI vs index": f"[{bi['Sharpe'][1]:+.2f}, {bi['Sharpe'][2]:+.2f}]",
                    "Δ max DD vs index (pts)": bi["maxDD"][0] * 100,
                    "verdict vs index": rq.a2_verdict(bi, m["vol"], vol_spx),
                    "DSR (N=66)": rq.deflated_sharpe(r - cash, N_VARIANTS)["DSR"]})
    rows.append(row)
res = pd.DataFrame(rows).set_index("name")
res[["CAGR", "vol", "Sharpe", "Sortino", "maxDD", "Calmar", "avg exposure", "β", "α / yr", "α NW t", "IR vs index"]]

# %%
res.loc[list(RULES), ["ΔSharpe vs base", "CI vs base", "ΔSortino vs base", "Δ max DD vs base (pts)", "verdict vs base",
                      "ΔSharpe vs index", "CI vs index", "Δ max DD vs index (pts)", "verdict vs index", "DSR (N=66)"]]

# %% [markdown]
# **Reading the columns:** Sharpe is over T-bills; the 90% intervals come from a 6-month block bootstrap of paired
# months. A **positive** Δ max DD means a *smaller* worst loss. DSR = the probability that the Sharpe is genuinely
# above zero after 66 tries.

# %%
vs_ew = pd.DataFrame({n: {"Sharpe": rq.metrics(R[n], cash)["Sharpe"], "EW members Sharpe": rq.metrics(ew, cash)["Sharpe"],
                          "excess vs EW / yr": 12 * (R[n] - ew).mean(),
                          "NW t": rq.be.nw_t((R[n] - ew).to_numpy())} for n in [BASE, *RULES]}).T
vs_ew

# %% [markdown]
# ## 2. Did the rule step aside in the right months?
# Next-month return of the index and of the ensemble, split by the state each rule was in at the decision.

# %%
state = pd.DataFrame({"S&P 500 TR": spx, "Ensemble top-10": R[BASE],
                      "R1 state": np.where(x1 < 1, "below average (50%)", "above average (100%)"),
                      "R2 state": np.where(x2 < 0.999, "high volatility (<100%)", "calm (100%)")})
by_state = pd.concat({s: state.groupby(s)[["S&P 500 TR", "Ensemble top-10"]].agg(["count", "mean", "std", "min"])
                      for s in ("R1 state", "R2 state")})
by_state

# %% [markdown]
# ## 3. The two big falls

# %%
def episode_dd(r: pd.Series, start: str, end: str) -> float:
    w = (1 + r).cumprod()
    w = pd.concat([pd.Series([1.0]), w.reset_index(drop=True)]).set_axis([w.index[0] - pd.Timedelta(days=1), *w.index])
    dd = w / w.cummax() - 1
    ex = pd.DatetimeIndex(win["exit_date"].reindex(dd.index[1:]))
    sel = dd.iloc[1:][(ex >= pd.Timestamp(start)) & (ex <= pd.Timestamp(end))]
    return float(sel.min())

episodes = {"COVID (Jan–Dec 2020)": ("2020-01-01", "2020-12-31"), "2022 bear market (Jan–Dec 2022)": ("2022-01-01", "2022-12-31")}
ep = pd.DataFrame({n: {e: episode_dd(R[n], *w) for e, w in episodes.items()} for n in ["S&P 500 TR", BASE, *RULES]}).T
ep

# %% [markdown]
# ## 4. Robustness (reported, not part of the verdicts)

# %%
half = {"2019-01 → 2022-10": win.index[:46], "2022-11 → 2026-08": win.index[46:]}
hrows = []
for h, ix in half.items():
    for n in ["S&P 500 TR", BASE, *RULES]:
        m = rq.metrics(R[n].loc[ix], cash.loc[ix])
        hrows.append({"half": h, "name": n, "CAGR": m["CAGR"], "vol": m["vol"], "Sharpe": m["Sharpe"], "maxDD": m["maxDD"]})
display(pd.DataFrame(hrows).set_index(["half", "name"]))

crows = []
spx_sharpe = rq.metrics(spx, cash)["Sharpe"]
for cost in (5, 25):
    base_c = rq.metrics(rq.overlay_portfolio(panel, ens, 10, None, cash, cost_bps=cost)["ret"].loc[win.index], cash)["Sharpe"]
    for n, x in RULES.items():
        r = rq.overlay_portfolio(panel, ens, 10, x, cash, cost_bps=cost)["ret"].loc[win.index]
        s = rq.metrics(r, cash)["Sharpe"]
        crows.append({"name": n, "cost (bps)": cost, "Sharpe": s, "ΔSharpe vs base": s - base_c,
                      "ΔSharpe vs index": s - spx_sharpe})
pd.DataFrame(crows).set_index(["name", "cost (bps)"])

# %% [markdown]
# ## 5. Walk-forward picture

# %%
W = pd.DataFrame(R)
hold_year = pd.DatetimeIndex(win["entry_date"]).year
W.index = pd.DatetimeIndex(win["exit_date"])
f1 = fp.growth_and_drawdown(W, win["entry_date"].iloc[0], highlight=[*RULES, BASE], context=["EW members"],
                            title="The regime-aware system (ensemble top-10 + R1/R2) vs the S&P 500 TR, 10 bps costs",
                            note="Grey line: equal-weight members. Development sample; post-hoc exploration pre-registered "
                                 "as A4. Research, not investment advice.")
plt.show()
f2 = fp.excess_by_year(W, hold_year, [*RULES, BASE, "EW members"],
                       title="Each year's return minus the S&P 500 TR (percentage points). Blue = beat the index, red = lagged",
                       note="* partial year. CAGR gap = whole-period compound annual return minus the S&P 500 TR's.")
plt.show()

# %% [markdown]
# ## 6. Findings
#
# **Pre-registered verdicts:**
#
# | | vs the ensemble fully invested | vs the S&P 500 TR |
# |---|---|---|
# | **E12** regime-aware system (ENS + R1) | **no improvement** (ΔSharpe −0.08, CI −0.26 to +0.06; drawdown 9.1 pts smaller) | no improvement |
# | **E13** ENS + R2 | **no improvement** (ΔSharpe −0.17, CI −0.38 to +0.01; drawdown 5.5 pts smaller) | no improvement |
#
# The project count is now 66 (all 8 exploration slots used). Development sample only.
#
# **E12, the regime-aware system: safer, but it earned less per unit of risk.**
# - It cut the risk a lot: volatility 24.1% vs 32.7%, worst drawdown −27.4% vs −36.5%, β 1.12 vs 1.61. In COVID its
#   fall was −23% against the model's −37% (the index fell −24%); in 2022, −26% against −32%.
# - But its return fell more than its risk: growth 13.7% a year vs 19.6% ($10,000 → $26,700 vs $39,400; index
#   $31,900), Sharpe 0.53 vs 0.62 and Sortino 0.94 vs 1.18.
# - **Why:** in the 18 months the rule held 50%, the ensemble went on to return **+6.4%** on average, against +0.8% in
#   the other months. The flagged months were risky (monthly volatility 16% vs 7%) but they were mostly *rebounds*,
#   and high-beta stocks rebound hardest: April 2020 +47%, January 2023 +23%, July 2022 +16%. The rule paid its
#   insurance premium in the months that mattered most to this model.
# - By half: better than both the model and the index in 2019–Oct 2022 (Sharpe 0.73 vs 0.68 and 0.66, which includes
#   COVID and 2022), far behind in Nov 2022–2026 (0.27 vs 0.56 and 1.12), when the rule stepped aside before rallies
#   (Oct 2023, Mar–Apr 2025, Mar 2026).
# - Costs at 5 and 25 bps do not change the verdicts. DSR 0.17.
#
# **E13, the volatility target: worse on every count except drawdown.** Sharpe 0.45, and its interval against the
# index lies entirely below 0 (ΔSharpe −0.37, CI −0.74 to −0.12).
#
# **What this means for the report.**
# - The full system behaves as RQ2 found for the other bases: the regime layer is **insurance**. It cuts drawdowns
#   (here by 9 points, and by 14 points in COVID) and costs return, and in 2019–2026, with fast V-shaped recoveries,
#   it cost more than it saved. The effect is larger on the ensemble than on the index because a high-beta portfolio
#   loses more in the fall *and* gains more in the rebound the rule partly misses.
# - The regime-aware system does not beat the index (0.53 vs 0.82) or the model fully invested. It is the right
#   design for an investor whose main concern is the size of the worst loss, not for one maximising return per unit
#   of risk.
# - **Not tested:** whether it helps in a slow bear market such as 2008. Phase C (where R1 helped the index and
#   MOMRISK) ran once and is not repeated, so this stays a limitation.

# %%
res.to_csv(DEV / "expl_a4_results.csv")
by_state.to_csv(DEV / "expl_a4_by_state.csv")
ep.to_csv(DEV / "expl_a4_episodes.csv")
pd.DataFrame(hrows).to_csv(DEV / "expl_a4_halves.csv", index=False)
pd.DataFrame(crows).to_csv(DEV / "expl_a4_costs.csv", index=False)
vs_ew.to_csv(DEV / "expl_a4_vs_ew.csv")
pd.DataFrame({"r1_exposure": x1, "r2_exposure": x2, **{n: R[n] for n in [BASE, *RULES]}}).to_csv(DEV / "expl_a4_monthly.csv")
