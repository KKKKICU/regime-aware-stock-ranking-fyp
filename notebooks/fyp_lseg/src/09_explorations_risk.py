# %% [markdown]
# # 09 · Explorations E7–E9: can we get lower risk without giving up risk-adjusted return?
#
# **Why these three.** Notebook 08 showed:
# - the ML top-10 portfolios have **β 1.25–2.0 and α ≤ 0**, so their extra return was market exposure;
# - they carry **16–23% a year of residual (unpaid) volatility** from holding only 10 stocks.
#
# RQ2 showed that, without alpha, scaling exposure up or down cannot beat the index's Sharpe. So the explorations
# try two other routes to **lower risk**: a documented low-risk effect, and removing unpaid risk.
#
# | # | Name | Rule | Question |
# |---|---|---|---|
# | **E7** | Low volatility | Top-10 by **lowest** 63-day volatility | Does predicting *risk* (easier than return) beat the index risk-adjusted? (Ang et al. 2006; Baker, Bradley & Wurgler 2011) |
# | **E8** | Beta-capped ML | Ensemble top-10 among stocks with **beta ≤ 1** | Is there any selection skill once the high-beta tilt is removed? (Frazzini & Pedersen 2014) |
# | **E9** | Diversified ML | Ensemble **top-50** | How much risk is unpaid concentration? |
#
# **Pre-registered** in Protocol 2 §9 amendment A2 (commit `80e7785`, before this notebook existed). Each exploration
# is one variant, so the project count goes 58 → **61**. **Run once.**
#
# **Verdict vs the S&P 500 TR:**
# - **"improves"**: higher Sharpe **and** smaller max drawdown, with the 90% bootstrap interval of ΔSharpe above 0;
# - **"directional"**: both point estimates better, interval includes 0;
# - **"lower risk, lower Sharpe"**: lower volatility and smaller drawdown, but Sharpe not higher;
# - **"no improvement"**: otherwise.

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
N_VARIANTS = 61
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
sc = pd.read_parquet(DEV / "scores_rq1.parquet")
test = panel.loc[sc.index]
sc["ENS_F2"] = fm.ensemble(panel, sc, [f"{m}_F2" for m in fm.MODELS])
idx_tr = pd.read_parquet(ROOT / "data/lseg/phase_abd/index_tr.parquet")
level = idx_tr[idx_tr.ric == ".SPXTR"].set_index("date")["close"].sort_index()
tbill = rq.load_tbill()
win = panel[panel.decision.between(fm.FIRST_TEST, fm.LAST_TEST)].groupby("decision")[["entry_date", "exit_date", "mkt_ret"]].first()
cash = pd.Series({d: rq.window_cash(tbill, level.index, r.entry_date, r.exit_date) for d, r in win.iterrows()})
spx = win["mkt_ret"]
ew = fm.benchmark_returns(panel)["EW members"]

# ---- the three pre-registered scores (features known at the decision close)
SCORES = {
    "E7 low volatility": (-test["vol63"], 10),
    "E8 beta-capped ML": (sc["ENS_F2"].where(test["beta126"] <= 1.0), 10),
    "E9 diversified ML": (sc["ENS_F2"], 50),
}
REF = {"Ensemble top-10 (RQ1)": (sc["ENS_F2"], 10)}
bt = {name: rq.overlay_portfolio(panel, s, k, None, cash) for name, (s, k) in {**SCORES, **REF}.items()}
R = {"S&P 500 TR": spx, "EW members": ew, **{n: b["ret"] for n, b in bt.items()}}
assert all(len(r) == 92 for r in R.values())
eligible = (test["beta126"] <= 1.0).groupby(test["decision"]).sum().loc[win.index]
print(f"92 months. E8 chooses from {eligible.mean():.0f} stocks with beta ≤ 1 per month on average "
      f"(range {eligible.min()}–{eligible.max()}).")

# %% [markdown]
# ## 1. What the portfolios hold
# Average characteristics of the stocks held, measured at each decision, plus monthly turnover.

# %%
hold = {}
for name, (s, k) in {**SCORES, **REF}.items():
    picks = rq._topk(panel, s, k)
    rows = pd.concat([test[(test.decision == d) & test.ric.isin(r)] for d, r in picks.items() if d in win.index])
    hold[name] = {"stocks held": k, "avg beta126": rows["beta126"].mean(), "avg vol63 (annual)": rows["vol63"].mean() * np.sqrt(252),
                  "avg log market cap": rows["logcap"].mean(), "monthly turnover": bt[name]["turnover"].mean()}
allm = test[test.decision.isin(win.index)]
hold["All members (reference)"] = {"stocks held": np.nan, "avg beta126": allm["beta126"].mean(),
                                   "avg vol63 (annual)": allm["vol63"].mean() * np.sqrt(252),
                                   "avg log market cap": allm["logcap"].mean(), "monthly turnover": np.nan}
pd.DataFrame(hold).T

# %% [markdown]
# ## 2. Pre-registered results

# %%
rows, boots = [], {}
for name, r in R.items():
    m = rq.metrics(r, cash)
    row = {"name": name, **m}
    if name != "S&P 500 TR":
        c = rq.capm(r, spx, cash)
        row.update({"β": c["beta"], "α / yr": c["alpha_ann"], "α NW t": c["alpha_t"],
                    "IR vs index": rq.sharpe_inference(r - spx)["Sharpe"]})
    if name in SCORES:
        b = rq.block_bootstrap(r, spx, cash)
        boots[name] = b
        row.update({"ΔSharpe vs index": b["Sharpe"][0], "ΔSharpe 90% CI": f"[{b['Sharpe'][1]:+.2f}, {b['Sharpe'][2]:+.2f}]",
                     "Δ max DD (pts)": b["maxDD"][0] * 100,
                     "DSR (N=61)": rq.deflated_sharpe(r - cash, N_VARIANTS)["DSR"],
                     "verdict": rq.a2_verdict(b, m["vol"], rq.metrics(spx, cash)["vol"])})
    rows.append(row)
res = pd.DataFrame(rows).set_index("name")
res

# %% [markdown]
# **Reading the columns:**
# - **Sharpe** is measured over T-bills.
# - **Δ max DD** is positive when the exploration's worst loss was *smaller* than the index's.
# - **DSR** is the probability that the Sharpe is genuinely above zero after 61 tries (deflated Sharpe ratio).
# - **IR vs index** is the information ratio: return over the index divided by tracking error.

# %%
vs_ew = pd.DataFrame({n: {"Sharpe": rq.metrics(R[n], cash)["Sharpe"], "EW members Sharpe": rq.metrics(ew, cash)["Sharpe"],
                          "excess vs EW / yr": 12 * (R[n] - ew).mean(),
                          "NW t": rq.be.nw_t((R[n] - ew).to_numpy())} for n in SCORES}).T
vs_ew

# %% [markdown]
# ## 3. Robustness (reported, not part of the verdict)

# %%
half = {"2019-01 → 2022-10": win.index[:46], "2022-11 → 2026-08": win.index[46:]}
hrows = []
for h, ix in half.items():
    for n in ["S&P 500 TR", *SCORES]:
        m = rq.metrics(R[n].loc[ix], cash.loc[ix])
        hrows.append({"half": h, "name": n, "CAGR": m["CAGR"], "vol": m["vol"], "Sharpe": m["Sharpe"], "maxDD": m["maxDD"]})
display(pd.DataFrame(hrows).set_index(["half", "name"]))

crows = []
spx_sharpe = rq.metrics(spx, cash)["Sharpe"]
for n, (s, k) in SCORES.items():
    for cost in (5, 25):
        r = rq.overlay_portfolio(panel, s, k, None, cash, cost_bps=cost)["ret"]
        crows.append({"name": n, "cost (bps)": cost, "Sharpe": rq.metrics(r, cash)["Sharpe"],
                      "ΔSharpe vs index": rq.metrics(r, cash)["Sharpe"] - spx_sharpe})
    if k == 10:
        r5 = rq.overlay_portfolio(panel, s, 5, None, cash)["ret"]
        crows.append({"name": n, "cost (bps)": "top-5, 10", "Sharpe": rq.metrics(r5, cash)["Sharpe"],
                      "ΔSharpe vs index": rq.metrics(r5, cash)["Sharpe"] - spx_sharpe})
pd.DataFrame(crows).set_index(["name", "cost (bps)"])

# %% [markdown]
# ## 4. Walk-forward picture

# %%
W = pd.DataFrame(R)
hold_year = pd.DatetimeIndex(win["entry_date"]).year
W.index = pd.DatetimeIndex(win["exit_date"])
f1 = fp.growth_and_drawdown(W, win["entry_date"].iloc[0],
                            highlight=["E7 low volatility", "E8 beta-capped ML", "E9 diversified ML", "Ensemble top-10 (RQ1)"],
                            context=["EW members"],
                            title="Explorations E7–E9 vs the S&P 500 TR, walk-forward, 10 bps costs",
                            note="Grey line: equal-weight members. Development sample, pre-registered (A2); "
                                 "Phase C confirmation pending. Research, not investment advice.")
plt.show()
f2 = fp.excess_by_year(W, hold_year, ["E7 low volatility", "E8 beta-capped ML", "E9 diversified ML",
                                       "Ensemble top-10 (RQ1)", "EW members"],
                       title="Each year's return minus the S&P 500 TR (percentage points). Blue = beat the index, red = lagged",
                       note="* partial year. CAGR gap = whole-period compound annual return minus the S&P 500 TR's.")
plt.show()

# %% [markdown]
# ## 5. Findings
#
# **Pre-registered verdicts:**
# - **E7** low volatility: **lower risk, lower Sharpe**.
# - **E8** beta-capped ML: **no improvement**.
# - **E9** diversified ML: **no improvement**.
#
# None qualifies for promotion to Phase C ("directional" or better was required). The variant count is now 61.
#
# **E7, low volatility: genuinely lower risk, but not better risk-adjusted.**
# - Volatility was 12.6% vs 17.0%, the worst drawdown −16% vs −24%, and β 0.43.
# - But Sharpe was 0.44 vs the index's 0.82 (ΔSharpe −0.38, 90% CI −0.96 to +0.11).
# - Alpha is almost exactly zero (−0.4% a year, t −0.13). The portfolio earned what its low beta predicts and nothing
#   more: **there was no low-volatility anomaly in 2019–2026**.
# - **By half:**
#   - It *beat* the index on Sharpe in 2019-01 → 2022-10 (0.76 vs 0.66), the half with COVID and the 2022 bear market.
#   - It collapsed in the 2022-11 → 2026-08 rally (0.04 vs 1.12).
#
# **E8, beta-capped ML: removing the beta tilt removes the return, and no skill is left.**
# - The holdings' *trailing* beta averaged 0.74, but the portfolio's *realised* beta was 1.03. The ensemble picks
#   stocks whose beta is rising, so a trailing cap does not hold.
# - α was −5.1% a year (t −1.1).
# - Sharpe 0.43: significantly *below* the index (90% CI of ΔSharpe −0.91 to −0.01).
# - This is the cleanest answer to "is there selection skill under the beta?": **no**.
#
# **E9, top-50 ML: diversification did not lower risk much, and it exposed negative alpha.**
# - Volatility fell only from 32.7% (top-10) to 27.5%, because the top-50 is still a high-beta basket (β 1.49).
# - Its worst drawdown was −39%.
# - α was −8.1% a year with t −2.8. That is the most negative of any series, but below the |t| ≥ 3 bar, so it is
#   suggestive only.
# - Sharpe 0.46, significantly below the index (CI −0.62 to −0.17). The top-10's better raw result looks like luck
#   in a few names, not depth in the ranking.
#
# **What this means for a lower-risk goal.** In this sample, the most efficient way to lower risk was **not stock
# selection; it was holding less of the index**:
# - the R1 overlay (notebook 06) had volatility of 13.1% and a drawdown of −20% with Sharpe 0.81;
# - a plain index + T-bill mix keeps the index's Sharpe (0.82) at any lower risk level by construction;
# - E7 reached similar volatility (12.6%) only with Sharpe 0.44.
#
# **One observation, recorded, not claimed (post-hoc).** E7's better first-half Sharpe, which includes COVID and
# 2022, fits the literature: low-volatility stocks help in sustained sell-offs. Phase C, which includes 2008, is
# where that could be tested. But E7 did not meet the pre-registered promotion rule. Testing it there would need a
# new, separately labelled hypothesis, not a promotion.

# %%
res.to_csv(DEV / "expl_a2_results.csv")
pd.DataFrame(hold).T.to_csv(DEV / "expl_a2_holdings.csv")
pd.DataFrame(hrows).to_csv(DEV / "expl_a2_halves.csv", index=False)
pd.DataFrame(crows).to_csv(DEV / "expl_a2_costs.csv", index=False)
