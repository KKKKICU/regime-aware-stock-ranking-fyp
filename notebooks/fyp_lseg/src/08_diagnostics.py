# %% [markdown]
# # 08 · Diagnostics: beta, volatility drag, and whether the best Sharpe survives 58 variants
#
# Notebooks 05–07 compared strategies on their headline numbers. This notebook asks three follow-up questions about
# those **same return series**. It runs no new strategy and selects nothing, so it adds no variants (the count stays
# at 58).
#
# | # | Question | Method | Source |
# |---|---|---|---|
# | **D1** | Is any outperformance just extra market exposure? | CAPM regression: alpha, beta, Newey-West t | Sharpe (1964); Newey & West (1987) |
# | **D2** | How much of the gap to the index is lost to volatility? | Long-run growth ≈ arithmetic return − ½σ² | Booth & Fama (1992) |
# | **D3** | Is the best Sharpe or information ratio still convincing after 58 tries? | Non-normal Sharpe standard errors, probabilistic and **deflated** Sharpe ratio | Lo (2002); Mertens (2002); Bailey & López de Prado (2014) |
#
# **Pre-registered** in Protocol 2 §9 amendment A1, written before any of these numbers were computed. The prompt for
# these questions was a review of Roman Paolucci's Quant Guild lectures. The methods and readings come from the
# papers above, not from the lectures.
#
# **Series:** the S&P 500 TR and equal-weight members as controls; the eight non-degenerate RQ1 top-10 portfolios
# (one share class per company, 10 bps costs); the six RQ2 regime overlays. All cover 92 months, 2019-01 → 2026-08.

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
N_VARIANTS = 58          # project-wide count after RQ3 (RESULTS.md)
N_PROTOCOL2 = 14         # RQ1 (7) + RQ2 (6) + RQ3 (1)
panel = pd.read_parquet(ROOT / "data/lseg/phase_abd/model_panel.parquet")
sc = pd.read_parquet(DEV / "scores_rq1.parquet")
test = panel.loc[sc.index]
sc["MOMRISK"] = fm.momrisk(test)
sc["MOM"] = test["r_mom12_1"]
sc["ENS_F2"] = fm.ensemble(panel, sc, [f"{m}_F2" for m in fm.MODELS])
idx_tr = pd.read_parquet(ROOT / "data/lseg/phase_abd/index_tr.parquet")
level = idx_tr[idx_tr.ric == ".SPXTR"].set_index("date")["close"].sort_index()
tbill = rq.load_tbill()

win = panel[panel.decision.between(fm.FIRST_TEST, fm.LAST_TEST)].groupby("decision")[["entry_date", "exit_date", "mkt_ret"]].first()
decisions = list(win.index)
cash = pd.Series({d: rq.window_cash(tbill, level.index, r.entry_date, r.exit_date) for d, r in win.iterrows()})
spx = win["mkt_ret"]
x1, x2 = rq.r1_exposure(level, decisions), rq.r2_exposure(level, decisions)

series = {"S&P 500 TR": spx, "EW members": fm.benchmark_returns(panel)["EW members"]}
for m in ["MOMRISK", "RIDGE_F2", "RF_F2", "XGB_F2", "LMART_F2", "MLP_F2", "ENS_F2", "MOM"]:
    series[f"{m} top-10"] = rq.overlay_portfolio(panel, sc[m], 10, None, cash)["ret"]
for rname, x in [("R1", x1), ("R2", x2)]:
    series[f"S&P 500 TR + {rname}"] = rq.overlay_index(spx, x, cash)
    for m in ["MOMRISK", "LMART_F2"]:
        series[f"{m} top-10 + {rname}"] = rq.overlay_portfolio(panel, sc[m], 10, x, cash)["ret"]
CONTROLS = ["S&P 500 TR", "EW members"]
assert all(len(s) == 92 for s in series.values())
print(f"{len(series)} series × 92 months; T-bill {(1 + cash).prod() ** (12 / 92) - 1:.2%}/yr")

# %% [markdown]
# ## D1. CAPM: alpha and beta against the S&P 500 TR
# Each series' monthly return over T-bills is regressed on the index's return over T-bills:
#
# $$r_p - r_f = \alpha + \beta\,(r_{SPX} - r_f) + \varepsilon$$
#
# - **β** measures market exposure: β = 1.5 means the portfolio moves 1.5% for every 1% move in the index.
# - **α** is the return left after paying for that exposure. That is what stock *selection* has to explain.
#
# A portfolio can beat the index in a rising market purely because β > 1. Raw excess returns (as in notebook 05)
# cannot tell this apart from skill; α can.
#
# **Pre-registered reading:** α counts as evidence of skill only if NW t ≥ 2 for an IR model (MOMRISK, RIDGE, LMART),
# or t ≥ 3 for anything else.

# %%
d1 = pd.DataFrame({k: rq.capm(v, spx, cash) for k, v in series.items() if k != "S&P 500 TR"}).T
d1 = d1[["beta", "alpha_ann", "alpha_t", "R2", "resid_vol", "appraisal"]]
d1.columns = ["β", "α / yr", "α NW t", "R²", "residual vol", "appraisal ratio"]
d1

# %%
half = {"2019-01 → 2022-10": spx.index[:46], "2022-11 → 2026-08": spx.index[46:]}
d1h = {}
for k, v in series.items():
    if k == "S&P 500 TR":
        continue
    for h, ix in half.items():
        c = rq.capm(v.loc[ix], spx.loc[ix], cash.loc[ix])
        d1h[(k, h)] = {"β": c["beta"], "α / yr": c["alpha_ann"], "α NW t": c["alpha_t"]}
d1h = pd.DataFrame(d1h).T.unstack()
d1h.columns = d1h.columns.swaplevel()
d1h.sort_index(axis=1)

# %%
excess = pd.Series({k: 12 * (v - spx).mean() for k, v in series.items() if k != "S&P 500 TR"})
beta_part = (d1["β"] - 1) * 12 * (spx - cash).mean()
attr = pd.DataFrame({"raw excess vs index / yr": excess, "from β ≠ 1": beta_part, "α": d1["α / yr"]})
attr["check (β part + α − raw)"] = attr["from β ≠ 1"] + attr["α"] - attr["raw excess vs index / yr"]
fig, ax = plt.subplots(figsize=(11, 4.2))
a = attr.drop(index="EW members").sort_values("raw excess vs index / yr")
ax.barh(a.index, a["from β ≠ 1"], color="tab:gray", label="from market exposure (β − 1)")
ax.barh(a.index, a["α"], left=np.where(np.sign(a["α"]) == np.sign(a["from β ≠ 1"]), a["from β ≠ 1"], 0),
        color="tab:blue", alpha=0.7, label="alpha")
ax.scatter(a["raw excess vs index / yr"], a.index, color="k", zorder=3, s=14, label="raw excess vs index")
ax.axvline(0, color="k", lw=0.8)
ax.set_title("Arithmetic excess return over the S&P 500 TR, split into beta and alpha (per year)")
ax.legend(fontsize=8, loc="lower right")
plt.tight_layout()
attr

# %% [markdown]
# **How the split works.** Raw excess over the index = (β − 1) × index premium over T-bills + α, which is exact for
# OLS (the "check" column is zero). In this period the index earned about 14% a year over T-bills. So every 0.1 of
# extra β was worth about 1.4 points of arithmetic excess return, without any stock-picking skill.

# %% [markdown]
# ## D2. Volatility drag: why arithmetic returns overstate what you keep
# An investor experiences *compounded* (geometric) growth, not the average monthly return. To a close approximation:
#
# $$\text{log growth} \approx \underbrace{12\,\bar r}_{\text{arithmetic}} - \underbrace{\tfrac12\sigma^2}_{\text{drag}}$$
#
# At equal arithmetic return, a portfolio with 41% volatility loses about 8.4 points a year to drag; one with 17%
# loses about 1.5. Concentrated top-10 portfolios pay this cost before skill comes into it.

# %%
d2 = pd.DataFrame({k: rq.vol_drag(v) for k, v in series.items()}).T
d2["approx. error"] = d2["predicted log growth"] - d2["actual log growth"]
ref = d2.loc["S&P 500 TR"]
d2["log-growth gap vs index"] = d2["actual log growth"] - ref["actual log growth"]
d2["…from arithmetic"] = d2["arithmetic"] - ref["arithmetic"]
d2["…from drag"] = -(d2["drag"] - ref["drag"])
d2

# %%
fig, ax = plt.subplots(figsize=(11, 4.2))
b = d2.drop(index=CONTROLS).sort_values("log-growth gap vs index")
ax.barh(b.index, b["…from arithmetic"], color="tab:green", alpha=0.7, label="arithmetic return gap")
ax.barh(b.index, b["…from drag"], color="tab:red", alpha=0.7, label="extra volatility drag")
ax.scatter(b["log-growth gap vs index"], b.index, color="k", s=14, zorder=3, label="net log-growth gap")
ax.axvline(0, color="k", lw=0.8)
ax.set_title("Growth gap to the S&P 500 TR: arithmetic return vs volatility drag (per year)")
ax.legend(fontsize=8, loc="lower left")
plt.tight_layout()

# %% [markdown]
# ## D3. Is the best result convincing after 58 variants?
#
# **Two Sharpe-type ratios:**
# - **Sharpe:** monthly return over T-bills ÷ its volatility. Asks "is it worth holding at all?" The index itself
#   passes this.
# - **Information ratio (IR):** monthly return over the **S&P 500 TR** ÷ its volatility (tracking error). Asks "does
#   the stock selection add anything over the index?" This is the question the project is about.
#
# **Three statistics for each:**
# - **Standard error (Mertens 2002).** Sharpe ratios are estimates. With 92 months, the SE of an annual Sharpe is
#   about 0.36. Fat tails and negative skew make it larger.
# - **Lo (2002) adjustment.** Multiplying a monthly Sharpe by √12 assumes returns are uncorrelated month to month. The
#   adjusted value corrects for autocorrelation.
# - **PSR(0):** the probability that the true ratio is above zero, given its estimate, skew and kurtosis.
#
# **Deflated Sharpe ratio (DSR).** The best of 58 tries will look good even if none has skill. The DSR asks
# whether the best ratio clears the *expected maximum* of 58 skill-less ratios (SR*). DSR ≥ 0.95 means it does.

# %%
d3 = {}
for k, v in series.items():
    s = rq.sharpe_inference(v - cash)
    row = {"Sharpe": s["Sharpe"], "SE": s["SE"], "Lo-adj. Sharpe": s["Lo-adjusted Sharpe"], "PSR(0)": s["PSR(0)"],
           "skew": s["skew"], "kurtosis": s["kurtosis"]}
    if k != "S&P 500 TR":
        i = rq.sharpe_inference(v - spx)
        row.update({"IR vs index": i["Sharpe"], "IR SE": i["SE"], "IR PSR(0)": i["PSR(0)"]})
    d3[k] = row
d3 = pd.DataFrame(d3).T
d3

# %%
cands = [k for k in series if k not in CONTROLS]
best_ir = d3.loc[cands, "IR vs index"].idxmax()
best_sr = d3.loc[cands, "Sharpe"].idxmax()
ir_m = pd.Series({k: (series[k] - spx).mean() / (series[k] - spx).std() for k in cands})
sr_m = pd.Series({k: (series[k] - cash).mean() / (series[k] - cash).std() for k in cands})
rows = []
for label, name, ex, cross_var in [("best IR vs S&P 500 TR (primary)", best_ir, series[best_ir] - spx, ir_m.var()),
                                   ("best Sharpe vs T-bills", best_sr, series[best_sr] - cash, sr_m.var())]:
    for N in (N_VARIANTS, N_PROTOCOL2):
        for vname, v in [("null 1/(T−1)", None), ("cross-sectional", cross_var)]:
            dsr = rq.deflated_sharpe(ex, N, v)
            rows.append({"test": label, "series": name, "N trials": N, "variance": vname,
                         "observed (annual)": ex.mean() / ex.std() * np.sqrt(12),
                         "SR* expected best of N (annual)": dsr["SR* (annual)"], "DSR": dsr["DSR"]})
dsr_tab = pd.DataFrame(rows).set_index(["test", "N trials", "variance"])
PRIMARY = dsr_tab.loc[("best IR vs S&P 500 TR (primary)", N_VARIANTS, "null 1/(T−1)")]
print(f"Primary: {best_ir}, IR {PRIMARY['observed (annual)']:.2f} vs expected best of {N_VARIANTS} null trials "
      f"{PRIMARY['SR* expected best of N (annual)']:.2f} → DSR {PRIMARY['DSR']:.2f} "
      f"({'survives' if PRIMARY['DSR'] >= 0.95 else 'does not survive'} the multiple-testing adjustment)")
dsr_tab

# %% [markdown]
# ## Findings
#
# **D1. No portfolio shows alpha; the ML "outperformance" is leveraged beta.**
# - All six ML top-10 portfolios (ridge, RF, XGBoost, LambdaMART, MLP, ensemble) have **β between 1.25 and 2.0** (LambdaMART 2.0) and **negative α** (−1.4% to
#   −12.1% a year). None is significant (largest |t| = 1.9, ridge, negative).
# - Their positive arithmetic excess over the index (XGBoost +9.0, MLP +9.3, LambdaMART +6.7, ensemble +6.3 points a
#   year) is **more than explained by market exposure**. With the index 14% a year above T-bills, β − 1 alone was worth
#   +3.5 to +14.1 points. 2019–2026 was a strong, V-shaped market, which rewards high beta.
# - The IR heuristic MOMRISK is the opposite: β 0.59. Its −9.9-point shortfall is mostly low exposure (−5.7) plus
#   α −4.2 (t −1.1).
# - Plain momentum is the only series with positive α (+6.1% a year), but t = 0.77, far below 3.
# - The regime overlays on the index have β 0.73–0.77 and α ≈ 0. They de-risk; they do not time the market. That
#   is consistent with RQ2.
# - **Betas are unstable.** Momentum went from 1.05 to 1.81 between the two halves; the MLP from 1.97 to 1.24. No
#   series has α with |t| ≥ 2 in either half.
#
# **D2. Volatility drag decides who compounds faster.**
# - LambdaMART's arithmetic return was 6.7 points a year *above* the index. Its extra drag (8.4% vs 1.5%) took 7.0
#   points back, so it compounded 0.4 points *slower*.
# - XGBoost, the MLP, the ensemble and momentum kept a net gain, but drag removed 3.5–5.2 points of it. Those gains
#   are the β of D1, not α.
# - The ½σ² approximation is accurate here (error ≤ 0.6 points).
#
# **D3. Nothing survives the multiple-testing adjustment.**
# - **Sharpe estimates are imprecise:** the standard error is 0.34–0.40 on an annual Sharpe. Most gaps in the
#   strategy tables (0.1–0.3) are within one standard error.
# - **No stock strategy beats the index's own Sharpe** (0.82 over T-bills).
# - **Best information ratio:** plain momentum, 0.42 (PSR 0.88). The expected best of 58 skill-less trials is 0.85,
#   so **DSR = 0.11** (0.02–0.27 across the sensitivity settings). It does not survive.
# - **Best Sharpe among the strategies:** R1 on the index, 0.81. DSR 0.46 (0.68–0.88 in sensitivities), still
#   below the index's own Sharpe.
# - **Lo's adjustment raises the index's annual Sharpe to 1.10.** Monthly returns were negatively autocorrelated
#   (crash, then rebound), so √12 understates the annual ratio. This is a property of the period, not of skill.
#
# **What this adds to RQ1–RQ3.** The negative answer now holds three independent ways:
# - after adjusting for market exposure (α ≤ 0 for every ML model);
# - after compounding (drag cancels the raw gains);
# - after accounting for 58 tries (DSR ≈ 0.1).
#
# It also names *what the models found*: a high-beta tilt that pays in rising markets. Paolucci's lectures make the
# same point ("stock picking is mostly beta"). Here it is measured on point-in-time data instead of simulated.

# %%
d1.to_csv(DEV / "diag_capm.csv")
d1h.to_csv(DEV / "diag_capm_halves.csv")
d2.to_csv(DEV / "diag_vol_drag.csv")
d3.to_csv(DEV / "diag_sharpe.csv")
dsr_tab.to_csv(DEV / "diag_dsr.csv")
