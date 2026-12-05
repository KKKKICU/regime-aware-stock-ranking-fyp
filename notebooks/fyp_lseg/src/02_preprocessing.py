# %% [markdown]
# # 02 · Preprocessing: from raw tables to a point-in-time modelling panel
#
# This notebook turns the tidy LSEG tables explored in `01_eda.ipynb` into one modelling table:
# **one row per stock per month-end decision**, holding
# - the stock's features as they were knowable at that decision;
# - the label: its total return over the following month.
#
# The code lives in `lab/fyp_features.py`, so the same logic is unit-tested (`tests/test_fyp_pipeline.py`) and reused
# by every later notebook. This notebook runs it, explains each step, and checks the result.
#
# **Pipeline**
# 1. **Universe:** point-in-time S&P 500 members at each month-end.
# 2. **Identity repair:** fill a member's missing data from its *same-company* codes (same LSEG PermID).
# 3. **Labels:** next-month total return with a one-day execution lag, validated against the index.
# 4. **Features** in three families (price, fundamental, analyst) plus two market-regime variables, each computed only
#    from information public at the decision.
# 5. **Quality checks:** missingness, leakage, outliers, redundancy.
# 6. **Transformation:** cross-sectional percentile ranks.
# 7. **Save** the panel and a data dictionary.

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

warnings.simplefilter("ignore", category=FutureWarning)
pd.set_option("display.float_format", "{:,.3f}".format)
pd.set_option("display.width", 160)
pd.set_option("display.max_colwidth", 70)
plt.rcParams.update({"figure.figsize": (10, 3.8), "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 110})
OUT_PANEL = ROOT / "data/lseg/phase_abd/model_panel.parquet"
OUT_DICT = ROOT / "reports/ml_comparison/data_dictionary.csv"
FIRST_TEST = pd.Timestamp("2019-01-31")

# %% [markdown]
# ## 1. Timing rules (the most important design decision)
# A backtest is only credible if every number fed to the model was public at the decision time. Otherwise the model
# learns from the future and the results are fiction.
#
# | Information | Usable at decision *t* when… | Why |
# |---|---|---|
# | Prices, volumes | close ≤ *t* | Decision at the month-end close |
# | Trade execution | close of the **next** session | No same-close trading (1-day lag) |
# | Quarterly fundamentals, reported EPS | announcement date **<** *t* | A filing on day *t* may come after the close |
# | Fundamentals without an announcement date | period end + 90 days | Conservative (only 0.1% of rows) |
# | Analyst consensus, recommendation, target | I/B/E/S snapshot of month *t* | Point-in-time snapshots |
# | Statements older than 270 days | not used | Stale data is treated as missing |
# | Index membership | point-in-time list at *t* | Includes later-delisted stocks |
#
# Each rule has a unit test using synthetic data (e.g. "a filing dated on the decision day is not used"; "corrupting
# all prices after *t* does not change features at *t*").

# %%
tables = ff.load_tables()
members = ff.load_membership("sp500")
prices = ff.load_daily_prices()
panel = ff.build_panel("sp500", tables=tables, prices=prices, members=members)
print(f"Panel: {panel.shape[0]:,} stock-months × {panel.shape[1]} columns; "
      f"{panel.decision.nunique()} decisions {panel.decision.min().date()} → {panel.decision.max().date()}")

# %% [markdown]
# ## 2. Identity repair: same company, different code
# Some companies moved stock exchange during the sample, e.g. Campbell's (`CPB.OQ` → `CPB.N`) and Kimberly-Clark.
# The membership file records them under the new code, but their earlier prices sit under the old one. Both codes share
# one LSEG **PermID** (permanent company identifier).
#
# The panel therefore fills a member's missing values from its same-PermID codes, own code first. The same applies to
# three "history codes" found in a probe at the terminal (FITB.K, GM.OQ, HLT.OQ). Without this repair those
# companies would silently drop out of the sample for years.

# %%
r2p, p2r = ff.sibling_map(tables["identity"])
close_w = prices.pivot(index="date", columns="ric", values="close").sort_index()
mr = sorted(members.ric.unique())
own = close_w.reindex(columns=mr)
stitched = ff.stitch(close_w, mr, r2p, p2r)
sess = close_w.index
pos = sess.searchsorted(members["decision"], side="right") - 1
own_ok = np.array([own.iat[i, own.columns.get_loc(r)] == own.iat[i, own.columns.get_loc(r)] for i, r in zip(pos, members.ric)])
st_ok = np.array([stitched.iat[i, stitched.columns.get_loc(r)] == stitched.iat[i, stitched.columns.get_loc(r)] for i, r in zip(pos, members.ric)])
filled = members[~own_ok & st_ok]
print(f"Member-months with no price under their own code: {(~own_ok).sum():,} ({(~own_ok).mean():.2%})")
print(f"  of which repaired from a same-company code: {len(filled):,}  → still missing: {(~st_ok).sum():,}")
filled.groupby("ric").size().sort_values(ascending=False).head(8).to_frame("member-months repaired")

# %% [markdown]
# The remaining gaps are companies whose earlier daily prices were never extracted under any code (e.g. Fifth Third
# before 2026). For those months the risk features are missing. Momentum and the label still work, because they come
# from LSEG's monthly total-return series, which the probe codes cover.

# %% [markdown]
# ## 3. The label: next-month total return
# - Entry at the close of the first session after the decision; exit at the close of the first session after the next
#   decision.
# - The return comes from a daily **total-return index** built from prices plus dividends on their ex-dates. Same-day
#   double dividends are summed (validated in notebook 01).
# - A stock that stops trading during the month (takeover, delisting) is valued at its last close and flagged
#   `terminal`.
# - Where no daily prices exist, LSEG's monthly total return for the next calendar month is used instead. This return
#   has no one-day lag, so it is flagged `monthly_tr`.

# %%
lab = panel[panel.decision < panel.decision.max()]
print(lab["label_source"].value_counts().to_frame("rows"))
print(f"Terminal exits: {int(lab.terminal.sum())} stock-months ({lab.terminal.mean():.2%})")
d = lab.dropna(subset=["ret", "cap"])
cw = d.groupby("decision").apply(lambda g: np.average(g.ret, weights=g.cap))
mk = d.groupby("decision")["mkt_ret"].first()
diff = cw - mk
print(f"Cap-weighted members vs S&P 500 TR (same dates): correlation {cw.corr(mk):.4f}, "
      f"tracking error {diff.std() * np.sqrt(12):.2%}/yr, mean difference {diff.mean() * 12:+.2%}/yr")
ax = pd.DataFrame({"Reconstructed (cap-weighted members)": (1 + cw).cumprod(), "S&P 500 TR": (1 + mk).cumprod()}).plot(
    title="Validation: rebuilding the index from member labels")

# %% [markdown]
# **Checks passed**
# - **The labels reproduce the index.** Weighting member returns by market cap tracks the S&P 500 TR with correlation
#   ≈0.998 and ≈1.0% tracking error. The small positive difference reflects LSEG's company-level market cap, which counts
#   both share classes of dual-class firms.
# - **Almost every label comes from the daily total-return index.** Fewer than 1% of labels use the monthly fallback.
#   The last decision (2026-09) has no label yet, because its holding month extends past the end of the price data.

# %% [markdown]
# ## 4. Features
# 40 candidate features were chosen *before* looking at any returns. Each comes from the published asset-pricing
# literature, grouped in three families plus two market-regime measures. Short interest is built but **excluded**
# (see notebook 01, §7).

# %%
info = pd.DataFrame(ff.FEATURE_INFO, index=["group", "definition", "data", "reference", "expected sign"]).T
info.index.name = "feature"
info

# %% [markdown]
# ### 4.1 Missingness and leakage check
# Missing values are tolerable. Missing values that *differ between stocks that later survived and stocks that were
# later delisted* are not: a model could exploit the gap to "predict" a takeover. The table compares missing rates for
# the two groups. A large gap is a red flag.

# %%
FEATS = ff.PRICE_FEATURES + ff.FUND_FEATURES + ff.ANALYST_FEATURES + ff.REGIME_FEATURES + ff.EXPLORATORY_ONLY
miss = panel.groupby("is_delisted_code")[FEATS].apply(lambda g: g.isna().mean()).T * 100
miss.columns = ["still trading (%)", "later delisted (%)"]
miss["overall (%)"] = panel[FEATS].isna().mean() * 100
miss["gap (pts)"] = miss["later delisted (%)"] - miss["still trading (%)"]
miss.sort_values("gap (pts)", key=abs, ascending=False).round(1).head(15)

# %%
by_year = panel.groupby(panel.decision.dt.year)[FEATS[:-1]].apply(lambda g: g.isna().mean() * 100)
fig, ax = plt.subplots(figsize=(13, 4.5))
im = ax.imshow(by_year.T, aspect="auto", cmap="Reds", vmin=0, vmax=30)
ax.set_yticks(range(len(by_year.columns)), by_year.columns, fontsize=7)
ax.set_xticks(range(len(by_year.index)), by_year.index)
ax.grid(False)
plt.colorbar(im, label="% missing")
ax.set_title("Missing values by feature and year (capped at 30%)")

# %% [markdown]
# ### 4.2 A leak found and repaired: market capitalisation
# The first run of this check (before the repair below) showed a second, unexpected problem:
#
# | Feature | Missing, still trading | Missing, later delisted |
# |---|---|---|
# | Market cap (`logcap`) and every ratio built on it (`bm`, `ep`, `sp`, `cfp`) | 1.2–1.5% | **27.5%** |
#
# **Cause.** LSEG serves no historical market cap at all for the codes of 63 companies delisted before about 2021.
# (Phase C was checked as well: same result.) So "market cap missing" quietly meant "this company will be taken over or
# delisted". Value, the most famous factor in finance, would have carried that leak into every model.
#
# **Is the leak exploitable?** The model predicts next-month return, not delisting, so I tested whether the missing rows
# had unusual next-month returns. They did not (table below; mean return rank ≈0.49, |t| < 1.3). But they were 16× more
# likely to be a takeover/delisting month. Even without a profitable leak, a feature that encodes the future is not
# acceptable.
#
# **Repair.**
# - Shares outstanding are estimated from public data: quarterly *net income to common ÷ reported EPS*, as the median of
#   the last four quarters.
# - Market cap = price × estimated shares. It is used **only** where LSEG has no cap.
# - Checked on the stocks where both exist, the estimate's median error is ≈8%. That is noisy, but it is unbiased,
#   point-in-time and far better than a missing value that leaks.

# %%
leak_test = []
for name, mask in [("market cap missing (before repair)", panel["cap_source"] != "lseg"),
                   ("analyst consensus missing", panel["fy1_ep"].isna()),
                   ("short interest missing", panel["si_ratio"].isna())]:
    g = panel[mask & panel["ret"].notna()].copy()
    g["rank"] = panel.loc[g.index, "ret"].groupby(panel.loc[g.index, "decision"]).rank(pct=True)
    allr = panel.dropna(subset=["ret"]).groupby("decision")["ret"].rank(pct=True)
    leak_test.append({"rows with this gap": name, "share of rows": mask.mean(),
                      "mean next-month return rank": allr.loc[g.index].mean(),
                      "terminal-exit rate": panel.loc[g.index, "terminal"].mean(),
                      "terminal rate, all rows": panel["terminal"].mean()})
display(pd.DataFrame(leak_test).set_index("rows with this gap"))
print(panel["cap_source"].value_counts().to_frame("stock-months by market-cap source"))
after = panel.groupby("is_delisted_code")[["logcap", "bm", "ep"]].apply(lambda g: g.isna().mean() * 100).round(1)
after.index = ["still trading (% missing)", "later delisted (% missing)"]
after

# %% [markdown]
# **Findings**
# - **After the repair, the market-cap gap shrinks from about 26 points to about 5.** The rest are months with no price
#   at all (e.g. Fifth Third before 2026), which also lack the risk features.
# - **Short interest still has the only large survivor/delisted gap** (≈2% missing vs 100%). It is excluded, as planned.
# - **Analyst fields have a gap of about 6–7 points.** A few delisted companies have no I/B/E/S history under their old
#   code (e.g. People's United, Duke Realty, Maxim). The table above shows these gaps do not predict next-month
#   returns.
# - **Treatment:** after ranking, a missing value becomes the median rank 0.5. A linear model therefore sees
#   "average". A tree model could in principle isolate exact-0.5 values, so the test above is the safeguard. Notebook
#   04 also re-checks it from the models' side.

# %% [markdown]
# ### 4.3 Distributions and outliers
# Raw accounting ratios are extremely skewed. A few firms with tiny equity have huge book-to-market or ROE values, and
# levels drift with interest rates and the economy. Two standard remedies:
# - **Winsorising:** clip at e.g. the 1st and 99th percentiles. This keeps the scale but still lets level shifts over
#   time leak in.
# - **Cross-sectional ranking:** each month, convert each feature to its percentile among that month's members.
#
# Ranking is chosen. It is immune to outliers and comparable across months (a "cheap" stock is cheap *relative to its
# peers that month*). It also matches the goal, which is ordering stocks, not forecasting return levels (Gu, Kelly &
# Xiu 2020 use the same transform).

# %%
show = ["bm", "roe", "agr", "tp_up", "accruals", "vol63"]
fig, axes = plt.subplots(2, len(show), figsize=(15, 4.8))
ranks_demo = ff.rank_transform(panel, show)
for j, c in enumerate(show):
    x = panel[c].dropna()
    axes[0, j].hist(x.clip(x.quantile(.005), x.quantile(.995)), bins=60, color="tab:red")
    axes[0, j].set_title(f"{c} raw (skew {x.skew():.1f})", fontsize=9)
    axes[1, j].hist(ranks_demo["r_" + c], bins=40, color="tab:blue")
    axes[1, j].set_title(f"{c} ranked", fontsize=9)
plt.tight_layout()
pd.DataFrame({"skewness": panel[FEATS].skew(), "kurtosis": panel[FEATS].kurt()}).sort_values("kurtosis", ascending=False).head(10).round(1)

# %% [markdown]
# **Finding.** Several raw features have kurtosis in the thousands (operating margin, ROE, sales growth, 12-month
# momentum). A handful of extreme firms would dominate any squared-error model. After ranking, every feature is uniform
# on (0, 1] by construction (bottom row of charts).

# %% [markdown]
# ### 4.4 Redundancy between features
# Highly correlated features carry the same information. Linear models then split weight between them unpredictably,
# and feature-importance plots become hard to read. The Spearman correlation matrix of the ranked features shows the
# clusters.

# %%
MODEL_FEATS = ff.PRICE_FEATURES + ff.FUND_FEATURES + ff.ANALYST_FEATURES
R = ff.rank_transform(panel, MODEL_FEATS)
R.columns = MODEL_FEATS
corr = R.sample(20000, random_state=0).corr(method="spearman")
fig, ax = plt.subplots(figsize=(10, 8.5))
im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(corr)), corr.columns, rotation=90, fontsize=7)
ax.set_yticks(range(len(corr)), corr.columns, fontsize=7)
ax.grid(False)
plt.colorbar(im, shrink=0.7)
ax.set_title("Spearman correlation of ranked features")
pairs = corr.where(np.triu(np.ones(corr.shape, bool), 1)).stack()
pairs[pairs.abs() > 0.6].sort_values(key=abs, ascending=False).round(2).to_frame("rho")

# %% [markdown]
# **Findings**
# - **Only five pairs exceed |ρ| = 0.7**, and they form the expected clusters:
#   - volatility (`vol63`–`down63` 0.89, `vol63`–`idio126` 0.85);
#   - size with liquidity (`logcap`–`logdvol` 0.86);
#   - profitability (`roa`–`roe` 0.78).
# - **A second tier (0.6–0.7)** links the valuation ratios (`ep`, `cfp`, `sp` with the analyst-based `fy1_ep`) and the
#   two momentum horizons with the 52-week-high ratio.
# - **Across families, correlations are low.** Fundamental and analyst features therefore carry information the price
#   features do not. That is a precondition for the new data to add anything.
# - **Decision:** keep all features.
#   - The tree-based models are insensitive to redundancy.
#   - The linear model uses **ridge** regularisation, which shares weight across correlated inputs instead of picking
#     one arbitrarily. The earlier project found that the lasso (elastic net) shrank everything to zero.
#   - Removing features after looking at the data would be another (small) form of data snooping.

# %% [markdown]
# ### 4.5 A feature bug found after run1: the fiscal-year roll in analyst revisions
# "FY1" is the consensus for the *current* fiscal year. When a company's year ends, FY1 switches to the following
# year, so "FY1 now minus FY1 three months ago" suddenly compares two different years. The jump is an artefact, not a
# revision.
#
# This was spotted while auditing run1 and fixed under Protocol 2 (`reports/fyp_final/PROTOCOL.md`):
# - a roll is detected when today's FY1 is closer to the FY2 estimate of three months ago than to that date's FY1;
# - the revision is then measured against the old FY2, which is the same fiscal year.
#
# The run1 versions are kept as `rev3_eps_v1` / `rev3_rev_v1`, so run1 remains exactly reproducible.

# %%
r = panel.dropna(subset=["rev3_eps", "rev3_eps_v1"])
big = r["rev3_eps_v1"].abs() > r["rev3_eps_v1"].abs().quantile(0.9)
pd.Series({"revisions flagged as a fiscal-year roll": r["fy_roll"].mean(),
           "…among the largest 10% of run1 revisions": r.loc[big, "fy_roll"].mean(),
           "rank correlation, corrected vs run1 revision": r["rev3_eps"].corr(r["rev3_eps_v1"], method="spearman")}
          ).to_frame("value")

# %% [markdown]
# **Finding.** About 30% of all 3-month revisions, and 57% of the largest 10%, were roll artefacts. The corrected
# revision has a rank correlation of only 0.66 with the old one. Run1's "analyst revisions" were therefore largely
# measuring *which month a company's fiscal year ends*. RQ1 in notebook 05 uses the corrected feature set (F2) and
# reports both.

# %% [markdown]
# ## 5. Final transformation and the target
# - **Features:** cross-sectional percentile rank per decision (`r_<name>`); missing → 0.5.
# - **Target for training:** the cross-sectional percentile rank of next-month total return (`target_rank`).
#   Every month then contributes equally, whatever the market did, and outliers cannot dominate.
# - **Kept for evaluation:** the raw return (`ret`), the S&P 500 TR over the same holding window (`mkt_ret`) and
#   the `terminal` flag. Portfolios are evaluated on real returns, not ranks.

# %%
ALL_RANKED = MODEL_FEATS + ff.REGIME_FEATURES
model_panel = panel.copy()
model_panel = model_panel.join(ff.rank_transform(model_panel, MODEL_FEATS + ff.RUN1_REVISIONS))
for c in ff.REGIME_FEATURES:               # market-level: same for all stocks, so keep the raw value
    model_panel["r_" + c] = model_panel[c]
model_panel["target_rank"] = model_panel.groupby("decision")["ret"].rank(pct=True)
model_panel["excess_ret"] = model_panel["ret"] - model_panel["mkt_ret"]
print(model_panel[["r_" + c for c in MODEL_FEATS]].describe().T[["min", "mean", "max"]].agg(["min", "max"]).round(3))

# %% [markdown]
# ## 6. Walk-forward design (how the panel will be split)
# Financial data are ordered in time, so random train/test splits would leak the future into training. Models are
# trained by **expanding-window walk-forward**:
# - Every January from 2019 to 2026, a model is (re)trained on all decisions whose holding month **ended before** that
#   January's first decision. This "purge" stops the last training label overlapping the test month.
# - It then scores each month of that year.
# - Test window: 2019-01 → 2026-08, 92 monthly decisions. Training starts at 2015-12 (the first decision with
#   complete features).

# %%
dec = model_panel.decision.drop_duplicates().sort_values()
fig, ax = plt.subplots(figsize=(11, 3.2))
for k, y in enumerate(range(2019, 2027)):
    first = dec[dec.dt.year == y].min()
    tr_end = model_panel.loc[model_panel.exit_date < first, "decision"].max()
    ax.barh(k, (tr_end - dec.min()).days, left=dec.min(), color="tab:blue", alpha=0.6)
    last = dec[(dec.dt.year == y) & (dec <= "2026-08-31")].max()
    ax.barh(k, (last - first).days + 25, left=first, color="tab:orange")
ax.set_yticks(range(8), [f"model {y}" for y in range(2019, 2027)])
ax.set_title("Expanding-window walk-forward: training (blue) and test year (orange)")
ax.invert_yaxis()

# %% [markdown]
# ## 7. A limited, honest look at the training period only
# Before any model is built, how did each feature relate to next-month returns **in the pre-test years (decisions
# 2015-12 → 2018-11)**? This is the only data the first model may learn from.
#
# This is description, not selection: the feature list above was fixed beforehand and is not changed by this table.
# Statistic: the **rank information coefficient (IC)**, the Spearman correlation between a feature and next-month return
# across stocks, computed each month and then averaged. The t-statistic uses Newey-West standard errors (3 lags).

# %%
from lab.benchmark_eval import nw_t

pre = model_panel[(model_panel.exit_date < FIRST_TEST) & model_panel.target_rank.notna()]
rows = []
for c in MODEL_FEATS:
    ic = pre.groupby("decision").apply(lambda g: g["r_" + c].corr(g["target_rank"]))
    rows.append({"feature": c, "group": ff.FEATURE_INFO[c][0], "expected": ff.FEATURE_INFO[c][4],
                 "mean IC": ic.mean(), "NW t": nw_t(ic.values), "share of months IC>0": (ic > 0).mean()})
screen = pd.DataFrame(rows).set_index("feature").sort_values("mean IC")
print(f"Pre-test months: {pre.decision.nunique()}, stock-months: {len(pre):,}")
ax = screen["mean IC"].plot.barh(figsize=(8, 9), color=np.where(screen["NW t"].abs() >= 2, "tab:red", "tab:gray"),
                                 title="Mean rank IC, pre-test period (red: |t| ≥ 2)")
screen.round(3).sort_values("NW t", key=abs, ascending=False).head(12)

# %% [markdown]
# **Interpretation**
# - **Only one of 38 features reaches |t| ≥ 2 in the 36 pre-test months**, the 3-month change in recommendation. With
#   38 tests, about two such results are expected by luck alone at the 5% level.
#   - Its sign is also opposite to the literature: here, *downgrades* were followed by slightly higher returns.
# - **The strongest effects are tiny.** No feature's mean IC exceeds 0.03 in absolute value.
#   - The short-term reversal (`mom1`, IC −0.03) has the expected sign but is not significant.
#   - So do the "lottery" measure `max21` and idiosyncratic volatility.
# - **Conclusion before modelling:** individually, none of these characteristics is a reliable predictor of next-month
#   returns among large caps. This is consistent with notebook 01's near-random rank persistence.
#   - Any value from the models must come from *combining* many weak signals, which is the case for machine learning.
#   - Expectations should stay modest.
# - Because this screen used the training years only, it does not bias the test results.

# %% [markdown]
# ## 8. Final checks and save

# %%
key_ok = not model_panel.duplicated(["decision", "ric"]).any()
rank_cols = ["r_" + c for c in MODEL_FEATS]
in_range = bool(((model_panel[rank_cols] > 0) & (model_panel[rank_cols] <= 1)).all().all())
labelled = model_panel[model_panel.decision <= "2026-08-31"]["ret"].notna().mean()
no_future_exit = bool((model_panel.dropna(subset=["exit_date"]).exit_date > model_panel.dropna(subset=["exit_date"]).decision).all())
checks = pd.Series({"one row per (decision, stock)": key_ok, "ranks within (0, 1]": in_range,
                    "labels present for decisions to 2026-08": f"{labelled:.2%}",
                    "every exit is after its decision": no_future_exit,
                    "short interest excluded from model features": "si_ratio" not in MODEL_FEATS})
assert key_ok and in_range and no_future_exit and labelled > 0.99
OUT_PANEL.parent.mkdir(parents=True, exist_ok=True)
model_panel.to_parquet(OUT_PANEL, index=False)
OUT_DICT.parent.mkdir(parents=True, exist_ok=True)
info.assign(missing_pct=(panel[info.index].isna().mean() * 100).round(1)).to_csv(OUT_DICT)
print(f"Saved {OUT_PANEL.relative_to(ROOT)} ({len(model_panel):,} rows, local only: licensed data) "
      f"and {OUT_DICT.relative_to(ROOT)} (definitions only)")
checks.to_frame("result")
