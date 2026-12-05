# CHAPTER 4: DESIGN AND IMPLEMENTATION

## 4.1 Introduction

This chapter describes how the system was built. It covers three CRISP-DM phases: data understanding, data preparation and modelling.

- **Section 4.2 (data collection):** explains why the data source changed after the IR, how the data were extracted from LSEG Workspace, and what was collected.
- **Section 4.3 (data pre-processing):** describes each step from raw extracts to a clean point-in-time panel, including the treatment of missing values, outliers, transformations and the tests that rule out look-ahead.
- **Section 4.4 (data understanding):** describes the variables and observations and uses visualizations to show the properties of the data that shape the modelling.
- **Section 4.5 (model building):** explains how each model was built, step by step, with the code.

All code is in the project repository. The core logic is in three modules:

- `lab/lseg_ingest.py`: parsing the extraction workbooks;
- `lab/fyp_features.py`: building the point-in-time panel;
- `lab/fyp_models.py`: walk-forward modelling and evaluation.

Notebooks `01` to `10` in `notebooks/fyp_lseg/` run the analysis and show the outputs.

## 4.2 Data Collection

### 4.2.1 Why the Data Source Changed After the IR

The IR planned to use a free Kaggle snapshot of S&P 500 stocks (DarkMatterNet, 2026), supplemented by Yahoo Finance data (Aroussi, 2026). Its data audit found 503 companies and 2,937,390 daily records, and identified 306 companies as structurally eligible for a fixed-survivor sample. The IR was explicit that this design carried survivorship bias, because every company in the snapshot was a current member. It made modelling conditional on a "data gate" of further checks on benchmark data, corporate actions and ticker identities.

The IR feedback recommended completing this validation early, with a fallback that protected the core comparison. Work on the gate in October 2026 confirmed the weakness. The snapshot had no record of companies that had left the index, and corporate-action and identity histories could not be fully reconciled from free sources. Even a perfectly validated survivor sample would still answer the wrong question: how a strategy would have done on companies already known to have survived.

In November 2026 the project gained access to LSEG Workspace through the university's terminal licence. LSEG provides four things the free sources lacked:

- the historical constituents of the S&P 500, which allow the true membership at each month-end to be rebuilt, including companies that later left;
- daily prices for delisted companies;
- quarterly financial statements as originally reported, with their original announcement dates;
- monthly snapshots of analyst consensus forecasts.

Moving to LSEG therefore replaced the data gate with something stronger. Section 3.3 summarizes the investigation-stage assessment that led to this decision. Instead of validating a biased sample, the project removed the bias at its source. Table 4.1 summarizes the change.

| Aspect | IR plan | Implemented | Effect |
|---|---|---|---|
| Source | Kaggle snapshot and Yahoo Finance (free) | LSEG Workspace (university licence) | Licensed, documented data with history |
| Universe | 306 current members (fixed survivors) | Point-in-time members at each month-end, 726 stocks over the period | Survivorship bias removed |
| Period | Decisions 2014–2023 | Decisions December 2015 – September 2026; confirmation 2006–2015 | Longer, more recent test; untouched second sample |
| Return | Price return relative to SPY | Total return (with dividends), benchmark S&P 500 Total Return (`.SPXTR`) | Like-for-like comparison with an index investor |
| Features | About 15 price-based features | 38 features (price, fundamental, analyst) | Tests whether non-price information helps |

Table: Changes in data design from the IR

### 4.2.2 Extraction from LSEG Workspace

LSEG Workspace data were extracted at a university terminal using Excel workbooks containing LSEG data-retrieval formulas. Typing hundreds of formulas by hand would have been slow and error-prone, so the project generated the workbooks with a Python script (`reports/lseg_data_request/build_terminal_workbooks.py`).

Each sheet contains one formula requesting a set of fields for a batch of up to 100 stock codes over a date range. Batches keep each request within the terminal's limits. The workbooks open in manual-calculation mode, so each sheet is run deliberately and its completion can be checked against an expected last stock code listed in a README sheet. Figure 4.1 shows an example formula.

```
=@RDP.Data(RICs!A2:A101,
  "TR.F.OriginalAnnouncementDate;TR.F.PeriodEndDate;TR.F.TotAssets;TR.F.ShHoldEqCom;
   TR.F.DebtTot;TR.F.CashSTInvst;TR.F.TotCurrAssets;TR.F.TotCurrLiab",
  "Period=FQ0 Frq=FQ ReportingState=Orig SDate=2013-12-01 EDate=2026-10-06",
  "CH=Fd RH=IN")
```

Code: Example LSEG data-retrieval formula for quarterly balance-sheet fields as originally reported

Two parameters are central to point-in-time correctness:

- **`ReportingState=Orig`** requests figures as first reported, not later restatements.
- **`TR.F.OriginalAnnouncementDate`** returns the date on which each statement became public.

**Coverage test.** Before the full extraction, each field code was tried on a small set of current and delisted stocks, to confirm what LSEG returns for each. The test shaped the extraction in three ways:

- the GICS sector is empty for most delisted stocks, so the TRBC economic sector, which has history, was added;
- earnings report dates are available for live and delisted codes from 2008, so they serve as a fallback announcement date;
- short interest has no history for delisted codes, so it was extracted for exploration only and later excluded (Section 4.3.7).

![The LSEG Workspace terminal running an extraction workbook [[USER: take this screenshot at the terminal during your next LSEG session: the workbook open with a sheet calculating]]](USER)

![One extraction sheet after it ran, showing the returned fields for a batch of stocks [[USER: screenshot of a completed sheet, for example L3PX_b01; crop or blur values if needed, since the data cannot be redistributed]]](USER)

The extraction was organized in phases so that the most important data were obtained first:

| Phase | Content | Main use |
|---|---|---|
| Earlier extract | Daily close, volume and market capitalization for all members since 2015; index membership changes; `.SPX` price index | Universe, price features, labels |
| A | `.SPXTR` total-return index; dividends; monthly FY1 consensus (EPS, revenue, dispersion, number of estimates); quarterly EPS actuals; quarterly fundamentals (`Orig`); sectors | Total returns, analyst and fundamental features |
| B | FY2 consensus; recommendations and price targets; long-term growth; annual fundamentals; identity (PermID, TRBC sector) | Remaining analyst features; identity repair |
| C | Index membership changes, `.SPXTR`, daily prices, dividends, FY1 consensus, earnings, quarterly fundamentals and monthly total returns for 2006–2015; a second file (extracted 30 Nov 2026) added the 230 members that left the index before 2016 | Confirmation sample (Section 5.2.6); membership rebuilt backwards from the December 2015 list |
| D | Exploratory risk data (short interest) | Tested and excluded (Section 4.3.7) |

Table: LSEG extraction phases

The 3-month Treasury bill rate (series DTB3) was downloaded from FRED (Federal Reserve Bank of St. Louis, 2026) and used as the cash return.

### 4.2.3 Datasets Collected

After parsing, the extracted data form the tables in Table 4.3. Every source workbook's SHA-256 hash is recorded in a manifest, so each analysis can be traced to the exact files extracted at the terminal.

| Table | Rows | Content |
|---|---:|---|
| `prices` (staging database) | 2,020,147 unique stock-days (817 codes, Jan 2015 – Oct 2026) | Close price (split-adjusted), volume, market capitalization |
| `index_tr` | 9,944 | Daily `.SPXTR` and Nasdaq-100 total-return levels |
| `dividends` | 25,152 | Ex-dates and dividend amounts |
| `tr_monthly` | 105,081 | LSEG monthly total return per stock (used as a fallback) |
| `fund_q` | 36,056 | Quarterly statements as originally reported, with announcement dates |
| `fund_a` | 10,773 | Annual statements (used to fill gaps) |
| `earnings_q` | 34,486 | Quarterly EPS and revenue actuals with report dates |
| `cons_fy1`, `cons_fy2` | 104,041 and 103,994 | Monthly consensus for the current and next fiscal year |
| `analyst` | 105,072 | Monthly long-term growth, mean recommendation and mean price target |
| `identity` | 821 | Company name, ticker, PermID, GICS and TRBC sector |
| `short_interest` | 93,364 | Short interest (exploratory; excluded) |

Table: Datasets extracted from LSEG

Table 4.4 lists the fields extracted for each dataset and why each was needed.

| Dataset | Main fields (LSEG codes) | Why it was needed |
|---|---|---|
| Index membership events | Joiner and leaver dates, codes and names for `.SPX` (`TR.IndexJLConstituentChangeDate`, `TR.IndexJLConstituentRIC`) | Rebuild who was a member at each month-end, including later leavers |
| Daily prices | Close (`TR.PriceClose`, split-adjusted), volume (`TR.AccumulatedVolume`), market capitalization (`TR.CompanyMarketCapitalization`) | Price features, size, liquidity and the price part of returns |
| Dividends | Ex-date and amount (`TR.DivExDate`, `TR.DivAdjustedGross`) | LSEG prices exclude dividends; total returns need them |
| Total-return index | Daily `.SPXTR` level (`TR.PriceClose` on `.SPXTR`) | Fair benchmark, beta and the regime rules |
| Monthly total return | LSEG monthly total return per stock | Back-up label where daily prices are missing |
| Quarterly statements | Total assets, equity, debt, cash, current assets and liabilities, revenue, gross and operating profit, SG&A, operating cash flow, capital expenditure, net income (`TR.F.*` with `ReportingState=Orig`), and `TR.F.OriginalAnnouncementDate` | The 16 fundamental features, as first reported and dated by publication |
| Annual statements | The same items, annual | Fill gaps in the quarterly history |
| Earnings actuals | EPS and revenue actuals with report dates (`TR.EPSActValue`, `TR.EPSActReportDate`) | Earnings change and a second source of release dates |
| FY1 consensus | Mean, count, standard deviation, high and low of EPS estimates; mean revenue (`TR.EPSMean`, `TR.EPSNumberOfEstimates`, `TR.EPSStdDev`, `TR.RevenueMean`), monthly snapshots | Forward earnings yield, revisions, disagreement and coverage |
| FY2 consensus | Mean EPS, count and mean revenue for the next fiscal year | Expected growth and the fiscal-year roll correction |
| Other analyst data | Long-term growth, mean recommendation, mean price target (`TR.LTGMean`, `TR.RecMean`, `TR.PriceTargetMean`) | Growth, recommendation and target-upside features |
| Identity | Name, ticker, exchange, PermID, GICS and TRBC sector | Join a company's codes, sectors, and tickers for paper trading |
| Short interest | Shares sold short | Exploratory; excluded because it is missing for delisted stocks |

Table: Fields extracted for each dataset

The data source is LSEG Workspace (LSEG, 2026). Because the licence does not allow redistribution, the raw data are not included with the submitted source code. The repository contains the scripts that generate the extraction workbooks and parse the results, so anyone with LSEG access can reproduce the dataset. Only aggregated results appear in this report and the dashboard.

### 4.2.4 Point-in-Time Index Membership

The universe at each month-end is the set of stocks that were S&P 500 members on that date. Membership was rebuilt from LSEG's constituent history, starting from the members listed at 31 December 2015 and applying each dated joiner and leaver event. Members whose status could not be confirmed were flagged as uncertain and excluded.

The result has 501 to 506 members at each of the 130 month-ends from December 2015 to September 2026: 65,443 stock-months covering 726 distinct stocks. Of the 504 members in December 2015, 104 were later delisted, merged or renamed. A survivor-only design would have dropped exactly these stocks (Figure 4.4).

![Point-in-time S&P 500 universe by month. The orange band shows members whose code was later delisted, merged or renamed.](../figures/report/fig4_01_universe_members.png)

## 4.3 Data Pre-processing

Pre-processing turns the raw tables into a panel with one row per stock per month-end decision. Each row holds the 38 features known at the decision and the return over the following month. The code is in `lab/fyp_features.py`, and notebook `02_preprocessing` runs and checks each step. Every timing rule has a unit test on synthetic data, for example "a statement announced on the decision day is not used". Figure 4.5 shows the overall flow.

![Pre-processing pipeline from LSEG extracts to the modelling panel](../figures/report/diagram_preprocessing_pipeline.png)

[[USER: draft diagram. The briefing says AI-drawn diagrams score 0: open reports/fyp_final/figures/diagrams/preprocessing_pipeline.drawio in draw.io, adjust it in your own style, export a PNG and replace this figure.]]

### 4.3.1 Parsing and Duplicate Removal

Each workbook sheet is read into a long table, with one row per stock, date and field, and then pivoted into tidy tables. Three problems were found and fixed at this stage:

- **Exact duplicate price rows.** The price table contained exact duplicate rows for some stock-dates, caused by overlapping extraction batches. They were removed with `drop_duplicates(["ric", "date"])`.
- **Future-dated consensus rows.** 97 consensus rows were dated after the month they described, from the first month of a stock's analyst coverage. Using them would have leaked future information, so they were blanked at ingestion.
- **Impossible dates.** Statements announced before their own period ended were removed as impossible.

### 4.3.2 Universe Construction and Identity Repair

A company can appear under more than one LSEG code over time, for example after an exchange move, a name change or a corporate restructuring. If the panel used only the code at membership, some companies would have gaps in their price or fundamental history. Each code was mapped to LSEG's permanent company identifier (PermID). When a member's own code lacked data, values were taken from another code of the same company. These "sibling" codes are used only as data sources and are never added to the universe.

**Share classes.** Where a company has two listed share classes in the index, such as Alphabet, both remain in the panel, because both are index members. Only one of them, the one with the higher score, can enter a portfolio (Section 4.5.9).

### 4.3.3 Missing Values

Missing data were handled differently depending on their cause.

**Market capitalization of delisted stocks.** LSEG has no market capitalization history for codes delisted before about 2021. This affected 27.5% of later-delisted stock-months. Dropping these rows would have reintroduced survivorship bias, so capitalization was rebuilt as:

- price × shares outstanding;
- with shares estimated as net income divided by earnings per share.

On stocks where both are available, this estimate has a median error of 8%. After the repair, capitalization is missing for 6.1% of later-delisted stock-months and 1.0% of others.

**Sector.** The GICS sector is missing for 47% of delisted stock-months, so the TRBC economic sector, which is available historically, is used instead.

**Labels.** The next-month return comes from the daily total-return index (64,448 rows). When daily prices are missing, LSEG's monthly total return is used (473 rows). The 522 rows without either source are excluded from training and evaluation. A check showed that these rows are not systematically different: their average return rank is 0.49 when observable from other sources, and the model results change by at most 0.002 IC when later-delisted stocks are excluded entirely.

**Features.** After all repairs, the median feature is missing in 1.4% of stock-months. The worst are long-term growth (16.3%), the current ratio (11.5%, not reported by banks) and gross profitability (10.1%, not meaningful for financial companies) (Figure 4.6). Missing feature values are set to the neutral rank of 0.5 after the rank transformation (Section 4.3.6). This means a missing value neither raises nor lowers a stock's score, and the stock stays in the universe. Dropping stocks with any missing feature would remove financial companies almost entirely and bias the universe.

![Share of stock-months with each feature missing, coloured by feature family](../figures/report/fig4_03_missing_by_feature.png)

### 4.3.4 Outliers

Financial data contain two kinds of extreme values:

- **genuine events**, such as a 50% fall after a failed drug trial;
- **errors**, such as a missing split adjustment.

The IR planned to winsorize features using thresholds estimated in each training fold. The final design uses cross-sectional percentile ranks instead (Section 4.3.6). These make every model insensitive to extreme feature values without deleting any observation, so genuine events are kept.

For returns, used as labels and for portfolio accounting, extreme values are kept because they are real outcomes an investor would have experienced. Errors were removed at source:

- **Double dividends:** some dividends were recorded twice on the same ex-date. Summing them, rather than keeping one, matched LSEG's own monthly total return in 80% of affected stock-months, against 18–21% for keeping one. Summing was therefore used.
- **Splits and outliers:** split adjustment was verified by checking that the cap-weighted rebuild of the index tracks the official `.SPXTR` (Section 4.4.2). Any unadjusted split would have produced a visible spike.

### 4.3.5 Data Transformation

#### Total-return index and labels

LSEG's close price is split-adjusted but not dividend-adjusted, so price returns understate what a shareholder earns. A daily total-return index was built for each stock by reinvesting each dividend on its ex-date. Figure 4.7 shows the code.

```python
def total_return_index(close, divs):
    """Daily total-return index: g_t = (P_t + D_t) / P_{t-1}, dividends on their ex-date session."""
    sess = close.index
    d = divs.copy()
    d["pos"] = sess.searchsorted(d["ex_date"], side="left")
    d = d[(d["pos"] < len(sess)) & d["ric"].isin(close.columns)]
    d["date"] = sess[d["pos"].to_numpy()]
    D = (d.groupby(["date", "ric"])["div_adj"].sum().unstack()
           .reindex(index=sess, columns=close.columns).fillna(0))
    prev = close.ffill().shift(1)
    g = (close + D) / prev                       # gross daily return including the dividend
    g = g.where(close.notna())
    tri = g.fillna(1.0).cumprod().where(close.notna())
    return tri.where(close.notna().cumsum() > 0)
```

Code: Construction of the daily total-return index (`lab/fyp_features.py`)

The **label** for decision month t is the total return from the close of the first trading session after the decision to the close of the first session after the next decision. This one-day lag reflects that a decision made at the month-end close can only be traded in the next session. When a stock leaves the index or is delisted during the holding month, its last available close is used as its exit price. This keeps the losses of failing companies in the results.

For the learning models, the training target is the label's **percentile rank within its month** (`target_rank`). This removes the market-wide return that is common to all stocks and focuses the model on relative performance, which is what ranking requires.

#### Timing rules for fundamentals

A quarterly statement becomes usable on the day after its original announcement date. If no announcement date is recorded, it becomes usable 90 days after the period end, a conservative lag. Trailing-twelve-month (TTM) values sum the last four quarters, with checks for gaps and for companies that report semi-annually. Year-on-year growth compares with the statement nearest to one year earlier. Figure 4.8 shows the core of this logic.

```python
f = f[~(f["ann"].notna() & (f["ann"].dt.normalize() < f["period_end"]))]     # impossible dates
f = f.sort_values(["permid", "period_end", "ann"]).drop_duplicates(["permid", "period_end"])
f["avail"] = (f["ann"].dt.normalize() + pd.Timedelta(days=1)).fillna(
              f["period_end"] + pd.Timedelta(days=NO_ANN_LAG_DAYS))          # usable from the next day
f = ttm(f)                                                                    # trailing twelve months
f["roa"] = f["net_income_ttm"] / ta
f["gpa"] = f["gross_profit_ttm"] / ta
f["accruals"] = (f["net_income_ttm"] - f["cfo_ttm"]) / ta
f["agr"] = f["total_assets"] / f["ta_lag"].where(f["ta_lag"] > 0) - 1
```

Code: Point-in-time availability and trailing-twelve-month fundamentals (excerpt from `fundamental_rows`)

At each decision, each stock takes the most recent statement whose availability date is on or before the decision date. Ratios that need a price, such as book-to-market and earnings yield, combine that statement with the market capitalization at the decision date.

**Known quirk.** In 59 of 65,443 stock-months (0.09%), two statements of the same company became available on the same day, typically when a spin-off filed an old quarter together with its newest one. The research panel picks between them by sort order and chose the older period in these 59 rows. This was found late in the project. It was left unchanged so that the reported results stay reproducible, and it is listed as a limitation. The live paper-trading pipeline uses the deterministic rule that the newer period wins.

#### Analyst revisions and the fiscal-year roll

The three-month revision feature compares the current-fiscal-year (FY1) consensus with its value three months earlier. When a company's fiscal year ends, "FY1" switches from the old year to the next one. A naive revision then compares forecasts for two different years and records a large artificial "upgrade". Detailed checks found that 29.5% of all three-month revisions, and 64% of the largest 10%, were such roll artefacts.

The correction uses information known at the decision:

- If the current FY1 forecast is closer to the FY2 forecast of three months ago than to the FY1 forecast of three months ago, a roll has occurred.
- In that case the revision is measured against the old FY2 value, which refers to the same fiscal year.

This fix defines feature set F2, used in the final experiments.

#### Price features

Price features are computed from the total-return index and daily data up to the decision date:

- **Momentum** (`mom12_1`, `mom6_1`) skips the most recent month.
- **Volatility**, **downside deviation** and **idiosyncratic volatility** use 63 or 126 trading sessions.
- **Beta** is estimated against `.SPXTR` over 126 sessions.
- **Maximum drawdown** and **nearness to the 52-week high** use 252 sessions.

A feature is computed only if enough non-missing observations exist in its window.

### 4.3.6 Data Standardization and Normalization

All features are converted to cross-sectional percentile ranks within each decision month. Missing values become 0.5. Figure 4.9 shows the function.

```python
def rank_transform(df, cols, by="decision"):
    """Cross-sectional percentile rank in (0, 1] per decision; missing -> 0.5 (neutral)."""
    r = df.groupby(by)[cols].rank(pct=True)
    return r.fillna(0.5).add_prefix("r_")
```

Code: Cross-sectional rank transformation (`lab/fyp_features.py`)

This single step standardizes and normalizes at once:

- every feature lies between 0 and 1, so no scaling is needed for Ridge, Elastic Net or the MLP;
- extreme values cannot dominate;
- the market-wide level of a feature, such as overall valuation, which changes over time, is removed.

Because the ranks are computed within each month from that month's data only, the transformation itself cannot leak information from other months.

Figure 4.10 shows the effect on book-to-market. Before ranking, the distribution is skewed, with a long right tail and 1,288 extreme values outside the 1st–99th percentiles. After ranking it is uniform. The spike at 0.5 consists of the missing values set to the neutral rank.

![Book-to-market before and after the monthly percentile rank transformation](../figures/report/fig4_09_rank_transform_before_after.png)

### 4.3.7 Leakage Tests

Three checks guard against look-ahead.

**Future-corruption test.** The test `tests/test_benchmark_eval.py` builds features and model scores, then corrupts every price after a chosen date and rebuilds them. All features and scores on or before that date must be identical. The test passes. It is the strongest available evidence that no feature uses future information.

**Unit tests of timing rules.** 40 unit tests in `tests/test_fyp_pipeline.py` check the individual rules on small synthetic datasets:

- a statement announced on the decision day is not used;
- stale statements are not used;
- trailing-twelve-month sums are correct with gaps and for semi-annual reporters;
- the momentum skip is correct;
- the walk-forward purge works.

**Field availability by survival status.** A feature that is systematically missing for stocks that later fail leaks their future: its missingness alone predicts failure. Short interest was missing for 100% of later-delisted stocks, because LSEG does not keep the history for delisted codes. It was therefore excluded from all models, even though it is a well-known predictor. Other features were checked in the same way. For the eight core price features, coverage of former members is about 4 percentage points lower than for current members, a small gap after the identity repair.
