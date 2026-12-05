# %% [markdown]
# # 10 · Explorations E10, E11, E3: lowering the risk of our own ML portfolio
#
# **Why these three.** The ensemble top-10 (RQ1) had Sharpe 0.62 with β 1.61. Notebook 08 found it loses 3.9 points a
# year to extra volatility drag. Notebook 09 found that removing its beta (E8) or diluting it to 50 stocks (E9) removed
# the return too. And moving money to cash alone cannot raise Sharpe (RQ2).
#
# So these three keep the model's picks and target only risk that is **not paid for**:
#
# | # | Name | Rule | Literature |
# |---|---|---|---|
# | **E10** | Inverse-volatility weights | Same 10 stocks, each weighted ∝ 1 / its 63-day volatility | Maillard, Roncalli & Teïletche (2010); Kirby & Ostdiek (2012) |
# | **E11** | Sized to the index's risk | Same 10 stocks at equal weight, held at e = min(1, index vol ÷ portfolio vol) over the last 126 sessions; rest in T-bills | Barroso & Santa-Clara (2015); Moreira & Muir (2017) |
# | **E3** | ML volatility forecast screen | A walk-forward regression forecasts each stock's next-month volatility; from the ensemble top-20, hold the 10 with the lowest forecast | §5 candidate E3; Corsi (2009) |
#
# **Pre-registered** in Protocol 2 §9 amendment A3 (commit `bb8a516`, tag `pre-a3-2026-11-29`, before this notebook
# existed). Each exploration is one variant, so the project count goes 61 → **64**. **Run once.**
#
# **Two verdicts each:**
# - **vs the ensemble top-10 (our model):** "improves the model" = Sharpe higher, volatility lower and drawdown smaller,
#   with the 90% bootstrap interval of ΔSharpe above 0; "directional" = the three point estimates agree; "lower risk,
#   lower Sharpe"; otherwise "no improvement".
# - **vs the S&P 500 TR:** the A2 rule (notebook 09). Only this verdict can promote an exploration to Phase C.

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

from lab import fyp_features as ff
from lab import fyp_models as fm
from lab import fyp_plots as fp
from lab import fyp_rq as rq

warnings.simplefilter("ignore")
pd.set_option("display.float_format", "{:,.3f}".format)
pd.set_option("display.width", 170)
DEV = ROOT / "reports/fyp_final/dev"
N_VARIANTS = 64
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
sc = pd.read_parquet(DEV / "scores_rq1.parquet")
test = panel.loc[sc.index]
ens = fm.ensemble(panel, sc, [f"{m}_F2" for m in fm.MODELS]).reindex(panel.index)
idx_tr = pd.read_parquet(ROOT / "data/lseg/phase_abd/index_tr.parquet")
level = idx_tr[idx_tr.ric == ".SPXTR"].set_index("date")["close"].sort_index()
tbill = rq.load_tbill()
win = panel[panel.decision.between(fm.FIRST_TEST, fm.LAST_TEST)].groupby("decision")[["entry_date", "exit_date", "mkt_ret"]].first()
cash = pd.Series({d: rq.window_cash(tbill, level.index, r.entry_date, r.exit_date) for d, r in win.iterrows()})
spx = win["mkt_ret"]
ew = fm.benchmark_returns(panel)["EW members"]

# ---- daily closes of every member code (same-company codes stitched, as in the features), on index sessions
tables = ff.load_tables()
ric2perm, perm2rics = ff.sibling_map(tables["identity"])
prices = ff.load_daily_prices()
close_w = prices.pivot(index="date", columns="ric", values="close").sort_index()
close_w = close_w.loc[close_w.index.intersection(level.index)]
close = ff.stitch(close_w, sorted(panel.ric.unique()), ric2perm, perm2rics)
dec_session = panel.groupby("decision")["dec_session"].first().to_dict()
print(f"Daily closes: {close.shape[0]} sessions × {close.shape[1]} member codes, "
      f"{close.index[0].date()} → {close.index[-1].date()}")

# %% [markdown]
# ## 1. Building the three rules
# E11 needs each month's holdings' daily history; E3 needs the volatility forecast, refit every January on data that
# ended before that year's first decision.

# %%
holdings = rq.topk_holdings(panel, ens, 10)
expo = rq.risk_matched_exposure(close, level, holdings, dec_session).loc[win.index]

label = rq.realised_vol(close, panel)
forecast, fits = rq.vol_forecast(panel, label)
display(pd.DataFrame(fits).set_index("year"))

e3_score = rq.vol_screen_score(panel, ens, forecast, pool=20)
BASE = "Ensemble top-10 (base)"
RULES = {
    "E10 inverse-vol weights": dict(score=ens, weight_fn=rq.inverse_vol_weights, x=None),
    "E11 sized to index risk": dict(score=ens, weight_fn=None, x=expo["exposure"]),
    "E3 vol-forecast screen": dict(score=e3_score, weight_fn=None, x=None),
}
bt = {BASE: rq.weighted_portfolio(panel, ens, 10, cash)}
bt.update({n: rq.weighted_portfolio(panel, a["score"], 10, cash, a["weight_fn"], a["x"]) for n, a in RULES.items()})
R = {"S&P 500 TR": spx, "EW members": ew, **{n: b["ret"].loc[win.index] for n, b in bt.items()}}
assert all(len(r) == 92 and r.notna().all() for r in R.values())
print(f"E11 exposure: mean {expo['exposure'].mean():.2f}, range {expo['exposure'].min():.2f}–{expo['exposure'].max():.2f}; "
      f"holdings' trailing vol {expo['sd_port'].mean():.1%} vs index {expo['sd_index'].mean():.1%} on average.")

# %% [markdown]
# ## 2. How good is the volatility forecast? (diagnostic, not a variant)
# Mean monthly Spearman correlation between forecast and realised next-month volatility, across all test stocks, next
# to the plain 63-day volatility. Volatility is far more predictable than returns (the ensemble's return IC is ~0.03).

# %%
fq = pd.DataFrame({"decision": panel.loc[forecast.index, "decision"], "forecast": forecast,
                   "vol63": panel.loc[forecast.index, "vol63"], "realised": label.loc[forecast.index]}).dropna()
by_month = fq.groupby("decision").apply(lambda g: pd.Series({
    "forecast": g["forecast"].corr(g["realised"], method="spearman"),
    "vol63 alone": g["vol63"].corr(g["realised"], method="spearman")}))
forecast_quality = pd.DataFrame({"mean Spearman": by_month.mean(), "worst month": by_month.min(),
                                 "months forecast better": [(by_month["forecast"] > by_month["vol63 alone"]).mean(), np.nan]})
forecast_quality

# %% [markdown]
# ## 3. What the portfolios hold
# Averages at each decision of the stocks held (equal-weighted across holdings), plus turnover, the largest single
# weight within the risky part, and the share of the portfolio invested.

# %%
hold = {}
for name, b in bt.items():
    s = ens if name != "E3 vol-forecast screen" else e3_score
    picks = rq.topk_holdings(panel, s, 10)
    rows = pd.concat([test[(test.decision == d) & test.ric.isin(r)] for d, r in picks.items() if d in win.index])
    hold[name] = {"avg beta126": rows["beta126"].mean(), "avg vol63 (annual)": rows["vol63"].mean() * np.sqrt(252),
                  "monthly turnover": b["turnover"].loc[win.index].mean(),
                  "max weight in risky part": b["max_weight"].loc[win.index].mean(),
                  "avg exposure": b["exposure"].loc[win.index].mean()}
overlap = np.mean([len(set(holdings[d]) & set(rq.topk_holdings(panel, e3_score, 10)[d])) / 10 for d in win.index])
print(f"E3 keeps on average {overlap:.0%} of the base's 10 names.")
pd.DataFrame(hold).T

# %% [markdown]
# ## 4. Pre-registered results

# %%
rows, boots = [], {}
vol_spx = rq.metrics(spx, cash)["vol"]
vol_base = rq.metrics(R[BASE], cash)["vol"]
for name, r in R.items():
    m = rq.metrics(r, cash)
    row = {"name": name, **m}
    if name != "S&P 500 TR":
        c = rq.capm(r, spx, cash)
        row.update({"β": c["beta"], "α / yr": c["alpha_ann"], "α NW t": c["alpha_t"],
                    "IR vs index": rq.sharpe_inference(r - spx)["Sharpe"]})
    if name in RULES:
        bb, bi = rq.block_bootstrap(r, R[BASE], cash), rq.block_bootstrap(r, spx, cash)
        boots[name] = {"vs base": bb, "vs index": bi}
        row.update({"ΔSharpe vs base": bb["Sharpe"][0], "CI vs base": f"[{bb['Sharpe'][1]:+.2f}, {bb['Sharpe'][2]:+.2f}]",
                    "verdict vs base": rq.a3_verdict_vs_base(bb, m["vol"], vol_base),
                    "ΔSharpe vs index": bi["Sharpe"][0], "CI vs index": f"[{bi['Sharpe'][1]:+.2f}, {bi['Sharpe'][2]:+.2f}]",
                    "Δ max DD vs index (pts)": bi["maxDD"][0] * 100,
                    "verdict vs index": rq.a2_verdict(bi, m["vol"], vol_spx),
                    "DSR (N=64)": rq.deflated_sharpe(r - cash, N_VARIANTS)["DSR"]})
    rows.append(row)
res = pd.DataFrame(rows).set_index("name")
res[["CAGR", "vol", "Sharpe", "Sortino", "maxDD", "β", "α / yr", "α NW t", "IR vs index"]]

# %%
res.loc[list(RULES), ["ΔSharpe vs base", "CI vs base", "verdict vs base", "ΔSharpe vs index", "CI vs index",
                      "Δ max DD vs index (pts)", "verdict vs index", "DSR (N=64)"]]

# %% [markdown]
# **Reading the columns:**
# - **Sharpe** is measured over T-bills; the 90% intervals come from a 6-month block bootstrap of paired months.
# - **Δ max DD** is positive when the exploration's worst loss was *smaller* than the index's.
# - **DSR** is the probability that the Sharpe is genuinely above zero after 64 tries.

# %%
vs_ew = pd.DataFrame({n: {"Sharpe": rq.metrics(R[n], cash)["Sharpe"], "EW members Sharpe": rq.metrics(ew, cash)["Sharpe"],
                          "excess vs EW / yr": 12 * (R[n] - ew).mean(),
                          "NW t": rq.be.nw_t((R[n] - ew).to_numpy())} for n in [BASE, *RULES]}).T
vs_ew

# %% [markdown]
# ## 5. Robustness (reported, not part of the verdicts)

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
    base_c = rq.metrics(rq.weighted_portfolio(panel, ens, 10, cash, cost_bps=cost)["ret"].loc[win.index], cash)["Sharpe"]
    for n, a in RULES.items():
        r = rq.weighted_portfolio(panel, a["score"], 10, cash, a["weight_fn"], a["x"], cost_bps=cost)["ret"].loc[win.index]
        s = rq.metrics(r, cash)["Sharpe"]
        crows.append({"name": n, "cost (bps)": cost, "Sharpe": s, "ΔSharpe vs base": s - base_c,
                      "ΔSharpe vs index": s - spx_sharpe})
pd.DataFrame(crows).set_index(["name", "cost (bps)"])

# %% [markdown]
# ## 6. Walk-forward picture

# %%
W = pd.DataFrame(R)
hold_year = pd.DatetimeIndex(win["entry_date"]).year
W.index = pd.DatetimeIndex(win["exit_date"])
f1 = fp.growth_and_drawdown(W, win["entry_date"].iloc[0], highlight=[*RULES, BASE], context=["EW members"],
                            title="Lowering the risk of the ensemble top-10 (E10, E11, E3) vs the S&P 500 TR, 10 bps costs",
                            note="Grey line: equal-weight members. Development sample, pre-registered (A3); "
                                 "Phase C confirmation pending. Research, not investment advice.")
plt.show()
f2 = fp.excess_by_year(W, hold_year, [*RULES, BASE, "EW members"],
                       title="Each year's return minus the S&P 500 TR (percentage points). Blue = beat the index, red = lagged",
                       note="* partial year. CAGR gap = whole-period compound annual return minus the S&P 500 TR's.")
plt.show()

# %% [markdown]
# ## 7. Findings
#
# **Pre-registered verdicts:**
#
# | | vs the ensemble top-10 (our model) | vs the S&P 500 TR |
# |---|---|---|
# | **E10** inverse-vol weights | **directional** (ΔSharpe +0.07, CI −0.01 to +0.17) | no improvement |
# | **E11** sized to index risk | **directional** (ΔSharpe +0.04, CI −0.04 to +0.13) | no improvement |
# | **E3** vol-forecast screen | lower risk, lower Sharpe | no improvement |
#
# None is promoted to Phase C: that needed "directional" or better **against the index**. The variant count is now 64.
#
# **E10, inverse-volatility weights: the best change to the model, and it costs nothing in return.**
# - Same 10 stocks with different weights: Sharpe 0.69 vs 0.62, volatility 30.1% vs 32.7%, worst drawdown −34% vs
#   −37%, and CAGR *higher* (21.0% vs 19.6%).
# - The gain was steady: +0.04 and +0.11 in the two halves, and +0.06 to +0.07 at 5 and 25 bps. The interval only just
#   includes 0.
# - α moved from −2.2% to −0.3% a year: the most volatile picks were the ones costing money.
# - It is still a high-risk portfolio (β 1.5), so against the index it lost on Sharpe (0.69 vs 0.82) and drawdown.
#
# **E11, sized to the index's risk: the model at the index's risk level.**
# - Holding on average 62% of the portfolio (range 41–100%) brought volatility to 18.7% (index 17.0%) and β to 0.93.
# - Its worst drawdown was **−20%, smaller than the index's −24%**, at about the same volatility.
# - But its Sharpe (0.66) is below the index's (0.82). At equal risk, the index still earned more per unit of risk.
# - It beat the index in the first half (Sharpe 0.75 vs 0.66, which includes COVID and 2022). In the 2023–26 rally it
#   was far behind (0.57 vs 1.12).
#
# **E3, volatility forecast screen: the forecast works, but the screen dropped the wrong names.**
# - The forecast is good: mean monthly Spearman 0.67 with realised volatility, a little better than 63-day volatility
#   alone (0.65; better in 77% of months). Risk is far more predictable than return (the return IC is ~0.03).
# - But picking the 10 calmest of the top-20 replaced 60% of the model's names. Volatility fell to 22.9%, and the
#   return fell more (Sharpe 0.58 vs 0.62). In this sample the ensemble's best-ranked names were also its most volatile,
#   so screening on risk removed the part of the ranking that worked.
#
# **What this means.**
# - **Our model can be made safer without losing Sharpe**: weighting by inverse volatility (E10) and sizing to the
#   index's risk (E11) both raised its Sharpe and cut its volatility and drawdown. Neither result is statistically
#   significant, but every split (halves, costs) points the same way.
# - **They do not make it beat the index.** None of the 64 variants so far has, on Sharpe. A1's finding still holds:
#   the model has no alpha to protect. Risk control trims unpaid risk; it does not create skill.
# - For the report this is a usable decision-support result: rank with the model, then **weight by inverse volatility
#   and size the position to a risk budget**. That gives index-like risk with a smaller worst drawdown, at a lower
#   Sharpe than simply holding the index in 2019–2026.
#
# **Not claimed (post-hoc).** Combining E10 and E11 is the obvious next step. It was not pre-registered, so it was not
# run here. If tried, it would use one of the last 2 slots and be labelled as motivated by these results.

# %%
res.to_csv(DEV / "expl_a3_results.csv")
pd.DataFrame(hold).T.to_csv(DEV / "expl_a3_holdings.csv")
pd.DataFrame(hrows).to_csv(DEV / "expl_a3_halves.csv", index=False)
pd.DataFrame(crows).to_csv(DEV / "expl_a3_costs.csv", index=False)
forecast_quality.to_csv(DEV / "expl_a3_forecast_quality.csv")
pd.DataFrame(fits).to_csv(DEV / "expl_a3_forecast_fits.csv", index=False)
expo.to_csv(DEV / "expl_a3_e11_exposure.csv")
