# %% [markdown]
# # 01 · Exploratory Data Analysis: LSEG Phase A, B and D data
#
# **Project:** Developing a Regime-Aware Machine Learning System for Large-Capitalisation Stock Ranking and Portfolio Decisions
#
# **Purpose of this notebook.** Before cleaning or modelling, understand what the newly extracted LSEG data contain,
# how complete and reliable they are, and which limitations must shape the later steps. Every decision taken in
# `02_preprocessing.ipynb` is traced back to a finding here.
#
# **Scope and rules**
# - Universe: point-in-time S&P 500 members, month-end decisions from 2015-12 to 2026-09.
# - Sources:
#   - LSEG Workspace extraction Phases A (prices, dividends, consensus, earnings, quarterly fundamentals, total return),
#     B (FY2 consensus, recommendations, targets, annual fundamentals) and D (short interest);
#   - the stored daily price panel;
#   - the point-in-time membership file.
# - **Licensing:** the LSEG data are licensed to the university. This notebook prints only aggregates (counts,
#   percentages, distributions, charts), never raw rows.
# - **No peeking at the test period for modelling choices.** This notebook describes data quality and structure over the
#   whole period, but does **not** study which characteristics predicted returns. That would bias model design.
#   A limited screen on the pre-test years only (2016–2018) appears at the end of notebook 02.

# %%
%matplotlib inline
import json
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from lab import fyp_features as ff

pd.set_option("display.float_format", "{:,.3f}".format)
pd.set_option("display.width", 160)
plt.rcParams.update({"figure.figsize": (10, 3.8), "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 110})

t = ff.load_tables()
mem = ff.load_membership("sp500")
prices = ff.load_daily_prices()
manifest = json.loads((ROOT / "reports/lseg_data_request/phase_abd_manifest.json").read_text())
ident = t["identity"].drop_duplicates("ric").set_index("ric")
print("Tables loaded:", ", ".join(t))

# %% [markdown]
# ## 1. Data inventory
# The six workbooks were parsed by `lab/lseg_ingest.py` into tidy tables. The manifest records each source file's
# SHA-256 hash, so the analysis can be traced to the exact files extracted at the terminal.

# %%
date_col = {"index_tr": "date", "dividends": "ex_date", "tr_monthly": "month", "cons_fy1": "month", "cons_fy2": "month",
            "analyst": "month", "earnings_q": "report_date", "fund_q": "period_end", "fund_a": "period_end",
            "short_interest": "date"}
phase = {"index_tr": "A1", "dividends": "A2", "identity": "A6", "cons_fy1": "A3", "earnings_q": "A4", "fund_q": "A5",
         "tr_monthly": "A7", "cons_fy2": "B1", "analyst": "B2", "fund_a": "B3", "short_interest": "D1"}
what = {"index_tr": "Daily S&P 500 / Nasdaq-100 total-return indices", "dividends": "Dividend events (ex-date, amount)",
        "identity": "Sector (GICS, TRBC), name, PermID", "cons_fy1": "Monthly FY1 EPS & revenue consensus",
        "earnings_q": "Reported quarterly EPS & revenue", "fund_q": "Quarterly fundamentals, as originally reported",
        "tr_monthly": "Monthly total return per stock", "cons_fy2": "Monthly FY2 consensus",
        "analyst": "Long-term growth, recommendation, price target", "fund_a": "Annual fundamentals, as originally reported",
        "short_interest": "Monthly short interest"}
inv = []
for k, df in t.items():
    dc = date_col.get(k)
    inv.append({"table": k, "phase": phase[k], "content": what[k], "rows": len(df), "stocks": df["ric"].nunique(),
                "from": df[dc].min().date() if dc else "", "to": df[dc].max().date() if dc else ""})
inv = pd.DataFrame(inv).sort_values("phase").set_index("table")
inv

# %%
print("Stored daily prices:", f"{len(prices):,} rows, {prices.ric.nunique()} codes,",
      prices.date.min().date(), "to", prices.date.max().date())
print("Membership file:", f"{len(mem):,} member-months, {mem.ric.nunique()} distinct codes,",
      mem.decision.min().date(), "to", mem.decision.max().date())
print("Source workbooks (hash prefix):", {k: v["sha256"][:10] for k, v in manifest["sources"].items()})

# %% [markdown]
# **Findings**
# - **Eleven tables cover 2014–2026.** Each was extracted for the 818 codes in the request list, which includes every
#   code that was an S&P 500 member from 2015-12 or a Nasdaq-100 member from 2017-01.
#   - Daily stock prices come from the earlier stored extraction (2015-01 → 2026-10).
#   - Daily index levels go back to 2006, which allows longer benchmark statistics.
# - **The dividend table contains ex-dates up to 2027.** These are declared but not yet paid, and lie beyond the end
#   of the price data. They can never be used at a past decision, because every lookup is "on or before the decision".
# - **Quarterly fundamentals start with period ends in 2013.** That allows trailing-twelve-month (TTM) sums and
#   year-on-year growth from the first decision in 2015-12.

# %% [markdown]
# ## 2. The investable universe and survivorship
# A point-in-time universe contains the stocks that were actually in the index at each decision, including those
# later removed (acquired, demoted or bankrupt). A universe built from *today's* members would keep only survivors and
# overstate any strategy's return.

# %%
per_month = mem.groupby("decision").size()
sets = mem.groupby("decision")["ric"].apply(set)
joins = pd.Series({d: len(sets.iloc[i] - sets.iloc[i - 1]) for i, d in enumerate(sets.index) if i > 0})
mem["delisted_code"] = mem["ric"].str.contains(r"\^")
fig, ax = plt.subplots(1, 2, figsize=(12, 3.6))
per_month.plot(ax=ax[0], title="S&P 500 members per month-end")
ax[0].set_ylim(480, 515)
joins.groupby(joins.index.year).sum().plot.bar(ax=ax[1], title="Index joiners per year")
plt.tight_layout()
print(f"Members per month: min {per_month.min()}, max {per_month.max()} (dual share classes push it above 500)")
print(f"Distinct stocks ever in the universe: {mem.ric.nunique()}")
print(f"Member-months on codes of companies that no longer trade under that code: {mem.delisted_code.mean():.1%} "
      f"({mem.loc[mem.delisted_code, 'ric'].nunique()} stocks)")

# %% [markdown]
# **Findings**
# - **Membership is stable and complete.** The universe holds 501–506 stocks every month. It sits slightly above 500
#   because some companies have two share classes in the index (e.g. GOOG/GOOGL).
# - **Former members matter.** 726 different stocks passed through the index in under 11 years, about 20–30 joiners a
#   year. 121 of them now trade under a "dead" code (marked `^`) and account for 8.2% of all stock-months.
#   - Dropping them would leave a survivor-only sample and inflate every strategy's apparent return.
#   - **Decision:** keep the full point-in-time universe.

# %% [markdown]
# ## 3. Returns and the benchmark
# ### 3.1 Total return vs price return
# The S&P 500 *price* index ignores dividends; the *total-return* index (`.SPXTR`, new in Phase A) reinvests them.
# The gap is the dividend yield, and comparing a strategy that earns dividends to a price index would flatter it.

# %%
import sqlite3
con = sqlite3.connect(ff.STAGING)
spx = pd.read_sql("select date, value from benchmark where ric='.SPX' and field='Price Close'", con)
con.close()
spx = spx.assign(date=pd.to_datetime(spx.date)).dropna().drop_duplicates("date").set_index("date")["value"].sort_index()
spxtr = t["index_tr"].query("ric == '.SPXTR'").set_index("date")["close"].sort_index()
yr = pd.DataFrame({"price": spx.resample("YE").last().pct_change(), "total": spxtr.resample("YE").last().pct_change()}).dropna()
yr = yr[yr.index.year >= 2016]
yr["dividend gap"] = yr["total"] - yr["price"]
yr.index = yr.index.year
ax = (yr["dividend gap"] * 100).plot.bar(title="S&P 500: total return minus price return (percentage points per year)")
yr.mul(100).round(2).T

# %% [markdown]
# **Finding.** Dividends add **1.0–2.6 percentage points a year** to the S&P 500's return. Earlier project runs compared
# price returns on both sides because the total-return index was unavailable.
#
# **Decision:** use stock **total returns** as the label and **`.SPXTR`** as the benchmark, so both sides include dividends.

# %% [markdown]
# ### 3.2 Monthly stock returns: the target we want to predict
# The "next-month total return" of each member stock is the quantity the models will try to rank. Its properties set
# expectations: how noisy is it, how fat are its tails, and how often does a stock beat the index?

# %%
trm = t["tr_monthly"]
nxt = (mem["decision"].dt.to_period("M") + 1).dt.to_timestamp(how="end").dt.normalize()
ret = trm.set_index(["ric", "month"])["tr_pct"].reindex(pd.MultiIndex.from_arrays([mem.ric, nxt])).to_numpy() / 100
spx_m = spxtr.resample("ME").last().pct_change()
m = mem.assign(ret=ret, month=nxt, spx=nxt.map(spx_m)).dropna(subset=["ret", "spx"])
m["beat"] = m["ret"] > m["spx"]
r = m["ret"]
stats = pd.Series({"stock-months": len(r), "mean": r.mean(), "median": r.median(), "std": r.std(),
                   "skewness": r.skew(), "excess kurtosis": r.kurt(), "1st pct": r.quantile(.01),
                   "99th pct": r.quantile(.99), "share beating S&P 500 TR": m["beat"].mean()})
fig, ax = plt.subplots(1, 2, figsize=(12, 3.6))
ax[0].hist(r.clip(-0.4, 0.4), bins=120, color="tab:blue")
ax[0].set_title("Monthly total return of member stocks (clipped at ±40%)")
m.groupby(m.month.dt.year)["beat"].mean().plot.bar(ax=ax[1], title="Share of members beating the index, by year")
ax[1].axhline(0.5, color="k", lw=0.8)
plt.tight_layout()
stats.to_frame("value")

# %% [markdown]
# **Findings**
# - **Noise dominates.** A typical stock-month returns about +1.1% with a standard deviation of about 9.2%.
#   - The distribution is fat-tailed (excess kurtosis about 11.5) and right-skewed. A few takeovers and crashes produce
#     ±25–40% months.
#   - Any model predicting raw returns would be pulled around by these outliers.
#   - **Decision:** train on each month's cross-sectional **rank** of return, which is bounded and robust to tails, and
#     evaluate with rank correlations.
# - **Fewer than half the members beat the index in a typical month (47.8%).** The index is cap-weighted, and a handful
#   of mega-caps drove much of its return. So "pick a random member" loses to the index on average. That is the base
#   rate a model must overcome.


# %% [markdown]
# ### 3.3 How much do stocks differ from each other, and does it persist?
# Stock selection can only add value when stocks' returns differ (cross-sectional dispersion). It can only be
# *predicted* if the differences persist. A transition matrix of return quintiles from one month to the next shows
# how much a stock's rank carries over without any model.

# %%
disp = m.groupby("month")["ret"].std()
mvol = spxtr.pct_change().rolling(21).std().resample("ME").last() * np.sqrt(21)
ax = disp.plot(label="Cross-sectional std of monthly returns", title="Dispersion across stocks vs index volatility")
mvol.reindex(disp.index).plot(ax=ax, label="Index 1-month volatility")
ax.legend()

m["q"] = m.groupby("month")["ret"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
q = m.sort_values("month").pivot_table(index="month", columns="ric", values="q")
pairs = pd.DataFrame({"now": q.iloc[:-1].to_numpy().ravel(), "next": q.iloc[1:].to_numpy().ravel()}).dropna()
trans = pd.crosstab(pairs["now"] + 1, pairs["next"] + 1, normalize="index")
trans.index.name, trans.columns.name = "quintile this month", "quintile next month"
trans

# %% [markdown]
# **Findings: explaining vs predicting**
# - **Past winners are easy to describe and hard to predict.** If ranks were random, every cell of the matrix would be
#   0.20. Observed values are 0.18–0.22.
#   - Last month's best quintile is no more likely to be next month's best (0.20) than any other.
#   - Both extreme quintiles are slightly more likely to land in an extreme again (about 0.21–0.22), in *either*
#     direction.
#   - What persists is **volatility**, not direction.
# - **Dispersion exists but varies with the market.** The cross-sectional standard deviation of monthly returns is
#   typically 6–10% (median 7.2%) and peaked at 16% in March 2020.
# - **Implication:** the opportunity for stock selection is real, but month-ahead return differences are mostly noise.
#   Realistic predictive correlations are small (≈0.01–0.05), so the evaluation must be statistical, not anecdotal.

# %% [markdown]
# ### 3.4 Equal weight vs cap weight
# Any "top-k equal-weight" portfolio inherits a small-stock tilt relative to the cap-weighted index. This comparison
# isolates how large that tilt alone was over the period, before any model is involved.

# %%
caps = prices.pivot_table(index="date", columns="ric", values="cap").resample("ME").last()
mm = m.copy()
mm["cap"] = [caps.at[d, r_] if (d in caps.index and r_ in caps.columns) else np.nan
             for d, r_ in zip((mm.month.dt.to_period("M") - 1).dt.to_timestamp(how="end").dt.normalize(), mm.ric)]
ew = mm.groupby("month")["ret"].mean()
cw = mm.dropna(subset=["cap"]).groupby("month").apply(lambda g: np.average(g.ret, weights=g.cap))
cum = pd.DataFrame({"Equal-weight members": (1 + ew).cumprod(), "Cap-weight members": (1 + cw).cumprod(),
                    "S&P 500 TR": (1 + spx_m.reindex(ew.index)).cumprod()})
cum.plot(title="Growth of $1: equal weight vs cap weight (total return)", logy=True)
ann = cum.iloc[-1] ** (12 / len(cum)) - 1
ann.to_frame("annualised return")

# %% [markdown]
# **Findings**
# - **Equal weighting the same stocks earned about 11.9% a year against about 15.5% cap-weighted.** That is a headwind of
#   roughly 3.5 points a year, caused purely by under-weighting the mega-caps that led this decade.
# - **The cap-weighted reconstruction tracks `.SPXTR` closely** (15.5% vs 15.0%). This confirms that the membership file
#   and the total-return data are consistent.
# - **Decision:** every equal-weight top-k portfolio will be compared with two controls:
#   - the S&P 500 TR, which answers "does it beat an index fund?";
#   - **equal-weight all members**, which answers "does the model pick better stocks than holding all of them equally?".

# %% [markdown]
# ## 4. Fundamentals: timing, frequency and completeness
# ### 4.1 When does accounting information become public?
# A balance sheet dated 31 March is not known on 31 March. The original announcement date (`TR.F.OriginalAnnouncementDate`)
# says when it became public. This is the single most important timing variable for avoiding look-ahead bias.

# %%
fq = t["fund_q"].copy()
fq["lag_days"] = (fq["ann"].dt.normalize() - fq["period_end"]).dt.days
fq["sector"] = fq["ric"].map(ident["trbc_sector"])
lag = fq["lag_days"].dropna()
fig, ax = plt.subplots(1, 2, figsize=(12, 3.6))
ax[0].hist(lag.clip(-30, 150), bins=90, color="tab:green")
ax[0].set_title("Days from period end to announcement (clipped −30…150)")
fq["permid"] = fq["ric"].map(ident["permid"])
gap = fq.sort_values(["permid", "period_end"]).drop_duplicates(["permid", "period_end"]).groupby("permid")["period_end"].diff().dt.days
ax[1].hist(gap.clip(0, 400).dropna(), bins=80, color="tab:purple")
ax[1].set_title("Days between consecutive statements (reporting frequency)")
plt.tight_layout()
pd.Series({"statements": len(fq), "announcement date present": fq["ann"].notna().mean(),
           "median lag (days)": lag.median(), "90th pct lag": lag.quantile(.9), "lag > 120 days": (lag > 120).mean(),
           "announced before period end (impossible)": int((lag < 0).sum()),
           "semi-annual reporters (median gap > 150 days)": int((gap.groupby(fq.sort_values(['permid','period_end']).drop_duplicates(['permid','period_end'])['permid']).median() > 150).sum())}).to_frame("value")

# %% [markdown]
# **Findings**
# - **Announcement dates are almost complete** (99.9%).
# - **Results arrive about a month after the quarter ends.** The median is 31 days and the 90th percentile 45 days.
#   About 1.6% of statements appear more than 120 days late. These are mostly pre-IPO quarters first published in a
#   prospectus, which is still correct point-in-time.
# - **No quarterly statement is dated before its own period end.** The annual table (Phase B) has three such
#   impossible rows; the cleaning rule removes them anyway.
# - **Almost every company reports quarterly** (gaps of about 91 days); one reports half-yearly.
#
# **Decisions**
# - A statement is usable only from the day after its announcement date.
# - Twelve-month figures are built from four quarters *or* two half-years. A missing quarter makes the TTM value
#   missing rather than silently summing three quarters. A unit test caught exactly this bug.

# %% [markdown]
# ### 4.2 Which fields are missing, and for whom?
# Missing values are rarely random. If a field is structurally absent for one industry, models must not read the
# gap as information about the stock.

# %%
fields = ["total_assets", "common_equity", "debt", "cash", "cur_assets", "cur_liab", "revenue", "gross_profit",
          "op_profit", "sga", "cfo", "capex", "net_income"]
miss = fq.groupby("sector")[fields].apply(lambda g: g.isna().mean()).T
miss["ALL"] = fq[fields].isna().mean()
(miss * 100).round(0).astype(int).style.background_gradient(cmap="Reds", vmin=0, vmax=100).format("{}%")

# %% [markdown]
# **Findings: missingness is structural, not random**
# - **Financials drive most of it.** Banks and insurers have no "gross profit" (68% missing) and no current
#   assets/liabilities split (84% missing). Their balance sheets are not organised that way.
# - **Elsewhere, core fields are 95–100% complete.** Revenue, net income and operating cash flow are essentially complete
#   for every sector.
#
# **Decisions**
# - Ratios built from these fields (gross profitability, current ratio) will be missing for most financials. They are
#   filled with the cross-sectional **median** (neutral) rank, so a bank is not treated as "very low gross profit".
# - Sector-specific accounting is a known limitation of a one-size-fits-all feature set.

# %% [markdown]
# ## 5. Sector classification
# Two sector schemes were extracted. Delisted companies often lose their GICS code in LSEG's current snapshot, so the
# scheme chosen must be complete for former members too.

# %%
mem["sector_trbc"] = mem["ric"].map(ident["trbc_sector"])
mem["sector_gics"] = mem["ric"].map(ident["gics_sector"])
cov = mem.groupby("delisted_code")[["sector_trbc", "sector_gics"]].apply(lambda g: g.notna().mean())
cov.index = ["still trading", "delisted code"]
display((cov * 100).round(1))
share = mem.groupby([mem.decision.dt.year, "sector_trbc"]).size().unstack().apply(lambda r_: r_ / r_.sum(), axis=1)
share.plot.area(figsize=(11, 4), title="Universe composition by TRBC economic sector (share of members)", cmap="tab20")
plt.legend(bbox_to_anchor=(1.01, 1), loc="upper left", fontsize=8)

# %% [markdown]
# **Findings**
# - **TRBC sectors are 100% complete; GICS is complete only for current listings.** GICS covers just 52.7% of
#   delisted-code stock-months.
#   - Using GICS would create a feature whose *missingness* reveals that a stock will later be delisted. That is a
#     look-ahead leak.
#   - **Decision:** use TRBC for any sector analysis.
# - **The universe shifted toward Technology over the decade.** Its share rose from about 14% to about 20%. Energy
#   and Financials shrank.
# - **Limitation:** sector labels are today's classification, not the one in force at each decision. They are used
#   for description and attribution, not as a predictive feature.

# %% [markdown]
# ## 6. Analyst data
# Consensus forecasts, recommendations and price targets come from I/B/E/S monthly snapshots. Coverage and the number
# of contributing analysts matter: a consensus from 2 analysts is far noisier than one from 30.

# %%
key = pd.MultiIndex.from_arrays([mem.ric, mem.decision.dt.to_period("M").dt.to_timestamp(how="end").dt.normalize()])
c1 = t["cons_fy1"].set_index(["ric", "month"]).reindex(key)
an = t["analyst"].set_index(["ric", "month"]).reindex(key)
a = pd.DataFrame({"year": mem.decision.dt.year.to_numpy(), "eps1": c1["eps1_mean"].notna().to_numpy(),
                  "n_est": c1["eps1_n"].to_numpy(), "rec": an["rec_mean"].to_numpy(), "ltg": an["ltg"].notna().to_numpy(),
                  "pt": an["pt_mean"].notna().to_numpy()})
fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
(a.groupby("year")[["eps1", "pt", "ltg"]].mean() * 100).plot(ax=ax[0], title="Coverage of member-months (%)", marker="o")
ax[1].hist(a["n_est"].dropna(), bins=50, color="tab:orange")
ax[1].set_title("Number of analysts behind the FY1 EPS consensus")
a.groupby("year")["rec"].mean().plot(ax=ax[2], marker="o", title="Average recommendation (1 = strong buy, 5 = sell)")
plt.tight_layout()
pd.Series({"median analysts": a["n_est"].median(), "share with < 5 analysts": (a["n_est"] < 5).mean(),
           "LTG coverage": a["ltg"].mean(), "mean recommendation": a["rec"].mean()}).to_frame("value")

# %% [markdown]
# **Findings**
# - **Consensus EPS and price targets cover 97–99.5% of stock-months.** Coverage is deep: a median of 21 analysts per
#   stock, and only 0.6% of cases have fewer than 5.
# - **Long-term growth (LTG) is the weak field.** Its coverage fell from 92% (2015) to 74% (2023) before recovering to
#   87%.
#   - When a feature's availability changes over time, a model can learn the availability pattern instead of the
#     signal.
#   - **Decision:** keep LTG, fill gaps with the neutral rank, and treat it as one of the less reliable inputs.
# - **Recommendations cluster tightly between "buy" and "hold".** The monthly average stays between 2.27 and 2.37.
#   - The level barely separates stocks; **changes** (upgrades/downgrades) are more informative in the literature.
#   - **Decision:** include both the level and the 3-month change.

# %% [markdown]
# ## 7. Short interest: a hidden look-ahead trap
# Short interest is available monthly, but LSEG returns it only for securities still trading. For a stock that
# was later delisted, the *absence* of short-interest data is therefore a message from the future.

# %%
si = t["short_interest"].assign(month=lambda x: x.date.dt.to_period("M").dt.to_timestamp(how="end").dt.normalize())
has = si.set_index(["ric", "month"])["short_interest"].reindex(key).notna().to_numpy()
tab = pd.Series(has, index=mem.index).groupby(mem["delisted_code"].map({False: "still trading", True: "later delisted"})).mean()
(tab * 100).round(1).to_frame("short interest available (%)")

# %% [markdown]
# **Finding: the clearest leakage risk in the whole dataset.**
# - Short interest exists for 98.6% of months of stocks still trading, and for **0%** of stocks that were later
#   delisted.
# - A model given this feature could learn "no short-interest data ⇒ this stock will soon be taken over", and takeover
#   targets usually jump in price.
# - That would look like brilliant prediction while using information nobody had at the time.
#
# **Decision:** short interest is **excluded from all models**. It is kept in the panel only for description.

# %% [markdown]
# ## 8. Dividends

# %%
dv = t["dividends"]
payers = mem.ric.isin(set(dv.ric))
yr_div = dv.assign(y=dv.ex_date.dt.year).query("2016 <= y <= 2025").groupby("y").ric.nunique()
print(f"Members that paid at least one dividend 2014–2026: {mem.loc[payers, 'ric'].nunique()} of {mem.ric.nunique()}")
print(f"Same-stock same-day dividend pairs (regular + special/variable, kept): "
      f"{int(dv.duplicated(['ric', 'ex_date'], keep=False).sum())} rows")
yr_div.plot.bar(title="Number of stocks paying dividends, by year")

# %% [markdown]
# **Findings**
# - **Most members pay dividends.** 586 of the 726 did so at least once.
# - **953 rows are two payments on the same stock and ex-date**, typically a regular plus a special or variable dividend
#   (e.g. Freeport-McMoRan's base + variable, Ford's supplemental).
#   - A data-cleaning reflex would delete them as duplicates. Instead, I tested both treatments against LSEG's own
#     monthly total return for the affected months:
#     - **summing both payments** matches it within 0.05 points in 80% of those months;
#     - keeping only one payment matches in only 18–21%.
#   - **Decision:** sum same-day dividends.

# %% [markdown]
# ## 9. Summary: characteristics, limitations and decisions carried forward
#
# | Aspect | What the data show | Consequence for the next steps |
# |---|---|---|
# | Universe | 501–506 point-in-time members a month; 8.2% of stock-months on later-delisted codes | Keep former members (no survivorship bias) |
# | Benchmark | Dividends add 1.0–2.6 pts/yr | Total-return labels and `.SPXTR` benchmark |
# | Target | Monthly returns: sd ≈ 9%, fat tails, 47.8% beat the index | Rank-based target; robust evaluation (rank IC, Newey-West t) |
# | Predictability | Quintile ranks barely persist (0.18–0.22 vs 0.20 random) | Expect small effects; judge statistically |
# | Weighting | Equal weight trailed cap weight by ≈3.5 pts/yr | Compare portfolios with both SPX TR and equal-weight members |
# | Fundamentals | Public ≈31 days after quarter end; 99.9% dated | Use from the day after announcement; TTM from 4 quarters or 2 half-years |
# | Missingness | Structural (financials lack gross profit/current ratio) | Neutral (median-rank) fill; noted as a limitation |
# | Sectors | TRBC complete; GICS missing for half of delisted | TRBC only; descriptive use |
# | Analysts | 97–99% coverage, ≈21 analysts; LTG patchy (74–92%) | Keep, neutral fill; use revisions and changes |
# | Short interest | 0% for later-delisted stocks | **Excluded** (look-ahead leak) |
# | Dividends | 953 same-day pair rows | Summed (validated against LSEG total return) |
#
# **Limitations that cannot be fixed with this data**
# - The sample is short: 129 monthly decisions, of which about 92 are test months.
# - Membership before 2015-12 is not yet available (the Phase C extension is pending).
# - Sector labels are current, not historical.
# - A few companies' early price histories exist only under a sibling code. These are filled by PermID in notebook 02.
