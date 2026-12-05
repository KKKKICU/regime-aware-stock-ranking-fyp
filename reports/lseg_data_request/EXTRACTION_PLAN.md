# LSEG extraction plan: data for explaining and predicting outperformance and risk

Written 2026-11-26, after the coverage test (`COVERAGE_TEST_RESULTS.md`) and while waiting for LSEG
support. The machine-readable version is in `field_spec.csv`, with one row per field.

**Status labels used throughout**

| Label | Meaning |
|---|---|
| ✅ **Verified** | Returned real data on *your* account in the coverage test or an earlier export |
| 🟡 **Documented** | Shown working by LSEG staff or users on the LSEG Developer Community, but not yet tested on your account |
| ⚪ **Unconfirmed** | My best guess at a code. Confirm it in the Data Item Browser (DIB) before use |

---

## 1. Date availability: when did each number become public?

The plan depends on this. A value can only be used from the first trading session after it became
public.

### 1a. Fundamentals (balance sheet, income statement, cash flow)

| Method | Status | What it gives | Notes |
|---|---|---|---|
| **`TR.F.OriginalAnnouncementDate`** with `Period=FQ0 Frq=FQ` | 🟡 Documented | Date and time the period's figures were first announced | An LSEG moderator used `TR.F.OriginalAnnouncementDate(Period=FY0,Frq=FY,SDate=1D)` and the output column was "Original Announcement Date Time". Per the thread, the time is in **UTC** ([LSEG forum 132921](https://community.developers.lseg.com/discussion/132921/how-to-return-result-of-tr-f-originalannouncementdate-in-local-timezone/p1)). It belongs to the same `TR.F.` family as your Test 9 field. **Best candidate; test first.** |
| `AlignType=PrelimDate` parameter on fundamentals requests | 🟡 Documented | Aligns the series on the **preliminary filing date** instead of the period end | LSEG forum answer: `...'Period':'FQ0','Frq':'FQ','AlignType':'PrelimDate'` with `.calcdate` and `.periodenddate` ([forum 27031](https://community.developers.lseg.com/discussion/27031)). Older non-`TR.F` fields, so it may not apply to `TR.F.*`. |
| `.calcdate` property, e.g. `TR.F.TotAssets.calcdate` | 🟡 Documented | The date the value is "as of" in the time series | Used together with `AlignType` in forum examples. It is **not** guaranteed to be a publication date: check against announcement dates. |
| Legacy statement dates: `TR.ISOriginalAnnouncementDate`, `TR.BSOriginalAnnouncementDate`, `TR.ISSourceDate`, `TR.BSSourceDate` | 🟡 Documented (older fields) | Original announcement date or source-document date per statement | Users report date-only values (no time) and source dates that repeat across years ([forum 22994](https://community.developers.lseg.com/discussion/22994)). Use only as a cross-check. |
| **I/B/E/S earnings report date** `TR.EPSActReportDate` (`Period=FQ0 Frq=FQ`) | ✅ **Verified** | Earnings release date and time (AAPL 16:29, after the close) | Available from 2008 for live and delisted RICs. Match each fundamentals quarter to the report for the same fiscal quarter. **Reliable fallback**, but the balance sheet can be filed later than the earnings release, so add a buffer (below). |
| Fixed lag rule | Always available | Assume figures are public N months after period end | Standard in the literature when dates are unknown. Conservative: **4 months for quarterly, 6 for annual.** Throws away some timeliness but cannot leak. |

**Decision rule, fixed before extraction (to go into the protocol):**
1. Use `TR.F.OriginalAnnouncementDate` if it fills at least 90% of quarters **and** passes the checks
   in §5.
2. Otherwise use the I/B/E/S report date for the same quarter **plus 5 trading days**, which covers
   10-Q filing after the press release.
3. Where neither is available, use period end + 4 months.

In every case the value is usable from the **next New York session** after that date. Convert UTC
to America/New_York first: an announcement at or after 16:00 ET counts from the next day.

### 1b. Analyst consensus (I/B/E/S)
- ✅ **Verified:** the monthly snapshots from `TR.EPSMean` (`Period=FY1 Frq=M`, `SDate` in the
  past) are point-in-time. FY1 rolls once a year at each company's fiscal year end. Each value is
  dated inside its month (Test 5).
- ⚠️ **Revision counts** (`TR.NumEstRevisingUp` / `TR.NumEstRevisingDown`) exist 🟡, but users report
  they **don't accept `SDate`**, so history may not be available
  ([forum 122677](https://community.developers.lseg.com/discussion/122677/how-can-i-add-date-to-get-data-when-i-want-to-to-pull-numestrevisingup-and-numestrevisingdown)).
  - **Verified-safe fallback:** compute revisions ourselves from the monthly consensus snapshots,
    as the change in FY1 mean over 1 and 3 months, scaled by price. This is the standard academic
    construction and needs only fields that already work.

### 1c. Index membership before 2015
- ✅ Joiner/leaver log works from 2008 (Test 3). ❌ `.SPX` with `TR.IndexConstituentRIC` at 2010-12-31
  returned NULL (Test 2).
- 🟡 **Alternative to test:** the dated chain RIC, e.g. `=RDP.Data("0#.SPX(2010-12-31)","TR.RIC;TR.CommonName")`.
  An LSEG answer recommends this form for historical constituents
  ([forum 50237](https://community.developers.lseg.com/discussion/comment/50237)). Forum reports
  disagree on how far back it goes.
- **Fallback:** rebuild membership backwards from the verified 2015-12-31 snapshot by undoing each
  joiner/leaver event. Check the result against any dated snapshot that works.

### 1d. Sector
- ✅ GICS works for live RICs. ❌ NULL for delisted RICs.
- ⚪ Try TRBC as an alternative (`TR.TRBCEconomicSector`, `TR.TRBCIndustryGroup`), and test whether
  GICS accepts `SDate`.
- **Fallback:** for delisted names, use the sector from the Nasdaq workbook where available, or
  label them "unknown". Report the unknown share and keep it out of sector-neutral tests.

---

## 2. Scope and phasing

**Universe:** the 818 RICs in `ric_batches/`: all S&P 500 and Nasdaq-100 members, 2015-12 → 2026-09,
including 146 delisted. They cover 65,443 S&P and 11,963 NDX member-months.

**Core period:** **2014-01 → 2026-10.** That is the 2016 start plus two years of history for features
(fundamentals need 4–8 past quarters, revisions need 12 months).

**Extension (Phase C):** 2007 → 2015. This needs pre-2015 membership (§1c) and the extra RICs that
were members only before 2015 (about 150 leavers in 2008–2014, from Test 3). That's about 7 more
years: more data for ML and roughly 1.8× the test months, so statistical power improves.

| Phase | Content | Terminal time (estimate) | Needed for |
|---|---|---|---|
| **A: Core** | Total-return benchmarks, dividends, monthly consensus, quarterly actuals, quarterly fundamentals with announcement dates, sector | 2 sessions | Any non-price model; fair ETF comparison |
| **B: Extended** | Annual fundamentals, extra estimate fields (FY2, dispersion, revenue, recommendations, targets), identity and delisting info | 1–2 sessions | Wider feature set for ML comparison; robustness |
| **C: History extension** | Membership, prices and all of A for 2007–2015 | 2–3 sessions | More training data and test power |
| **D: Exploratory** | Short interest, implied volatility, ownership | 1 session, after support confirms entitlement | Risk-forecasting questions |

**Honest timing note:** with about 4 weeks to submission, Phase A is realistic, B is possible, and C
and D are probably future work. More data and more models only become *results* after a
pre-registered evaluation. Every model added counts as a variant (currently 25).

---

## 3. Full extraction specification and analytical purpose

The full field list, with codes, parameters and status, is in `field_spec.csv`. This section groups
it by purpose.

### G1. Benchmarks and total returns (Phase A)
| Dataset | Fields | Freq | Range | Status |
|---|---|---|---|---|
| S&P 500 TR, Nasdaq-100 TR | `TR.PriceClose.Date; TR.PriceClose` on `.SPXTR; .XNDX` | Daily | 2007-01-01 → 2026-10-06 | ✅ |
| Dividends per stock | `TR.DivExDate; TR.DivAdjustedGross; TR.DivUnadjustedGross; TR.DivPayDate` | Event | 2007-01-01 → 2026-10-06 | ✅ (PayDate ⚪) |
| S&P 500 sector indices (optional) | `TR.PriceClose` on the 11 sector index RICs | Daily | same | ⚪ RICs to look up |

**Purpose:** like-for-like returns against an ETF holder, which removes the price-only bias in every
result so far. Dividend yield is also a feature (G4).

### G2. Analyst expectations: monthly I/B/E/S snapshots (Phase A, extras in B)
| Dataset | Fields (`Period=FY1`, also FY2 in B) | Status |
|---|---|---|
| Consensus EPS | `TR.EPSMean` | ✅ |
| Number of estimates | `TR.EPSNumberOfEstimates` | ⚪ |
| Dispersion | `TR.EPSStdDev`, `TR.EPSHigh`, `TR.EPSLow` | ⚪ |
| Revenue consensus | `TR.RevenueMean` | ⚪ |
| Long-term growth | `TR.LTGMean` | ⚪ |
| Recommendations, price targets (B) | `TR.RecMean`, `TR.PriceTargetMean` | ⚪ |
| Revision counts | `TR.NumEstRevisingUp`, `TR.NumEstRevisingDown` | 🟡 history doubtful |

Monthly, `SDate=2007-01-31 EDate=2026-09-30 Frq=M` (core can start 2014-01-31).

**Purpose:**
- **Predicting:** forecast revisions, analyst coverage, disagreement and expected growth. These are
  the best-known non-price signals.
- **Explaining:** whether winners were stocks whose expectations rose in the same month.
- **Risk:** analyst disagreement is a candidate predictor of future volatility.

### G3. Earnings events: quarterly I/B/E/S actuals (Phase A)
| Fields (`Period=FQ0 Frq=FQ`) | Status |
|---|---|
| `TR.EPSActValue`, `TR.EPSActReportDate` | ✅ |
| `TR.RevenueActValue` | ⚪ |
| `TR.EPSSurprise` / `TR.EPSSurprisePct` | ⚪ (can be computed from the snapshot before the report) |

Range 2007-01-01 → 2026-10-06.

**Purpose:**
- **Explaining:** is a beat or miss during the holding month the main thing separating winners from
  losers?
- **Predicting:** post-earnings drift, i.e. whether last quarter's surprise carries into next
  month's return.
- **Risk:** report dates mark scheduled jump risk, which helps a model forecast volatility.

### G4. Company fundamentals: quarterly and annual, `ReportingState=Orig` (A quarterly, B annual)
| Block | Fields (`TR.F.` family; codes ⚪ except where noted) |
|---|---|
| Dates | `TR.F.OriginalAnnouncementDate` 🟡, `.periodenddate` ✅ |
| Income statement | total revenue, gross profit, operating income, net income, R&D expense, SG&A |
| Balance sheet | total assets ✅ (your Test 9 code), common equity, total debt, cash and short-term investments, current assets, current liabilities, shares outstanding |
| Cash flow | cash from operations, capital expenditure, dividends paid, share repurchases |

**Purpose:** gives the models what prices can't show.

| Characteristic | Built from |
|---|---|
| Value | book-to-market, earnings yield, sales-to-price |
| Profitability / quality | gross profit ÷ assets, return on equity, accruals |
| Investment | asset growth |
| Financial risk | leverage, liquidity |
| Shareholder payout | net buybacks |

These are the main published characteristics beyond momentum. They let us test whether "quality"
or "value" separates outperformers from underperformers, and whether leverage predicts drawdowns.

### G5. Classification and identity (Phase A sector; identity in B)
| Fields | Status |
|---|---|
| `TR.GICSSector`, `TR.GICSIndustryGroup` | ✅ live only |
| `TR.TRBCEconomicSector`, `TR.TRBCIndustryGroup` | ⚪ |
| `TR.CommonName`, `TR.TickerSymbol`, `TR.ExchangeName` | ✅ (earlier export) |
| Delisting/retire date, permanent ID | ⚪ (DIB: "Retire Date", "Organization PermID") |

**Purpose:**
- sector-neutral tests (is an edge just a sector bet?);
- explaining winners by sector;
- correct handling of delisted stocks.

### G6. History extension (Phase C)
| Dataset | Method | Status |
|---|---|---|
| Membership 2007–2015 | dated chain `0#.SPX(YYYY-12-31)`, else backward rebuild from the change log | 🟡 / ✅ |
| Prices, volume, market cap for pre-2015-only RICs | same `RDP.Data` as the existing price workbooks | ✅ (Test 1 to 2005) |
| G1–G5 for the extra RICs | same as above | as above |

### G7. Exploratory risk data (Phase D, after support confirms entitlement)
| Data | Question | Status |
|---|---|---|
| Short interest, days to cover | Do heavily shorted stocks underperform or crash? | ⚪ coverage unknown |
| 30-day implied volatility | Does the options market forecast risk better than past volatility? | ⚪ |
| Institutional ownership | Does crowding raise drawdown risk? | ⚪ |

### Already held (no new extraction)
- Daily close, volume and market cap, 2015-01 → 2026-10.
- Membership from 2015-12.
- `.SPX` / `.NDX` price index.
- FRED T-bill and VIX.

---

## 4. Extraction instructions

**General rules:**
1. Pilot each dataset on `AAPL.OQ; JPM.N; XOM.N; ABMD.OQ^L22` before running the batches.
2. Prefer **Formula Builder** to write the formula. Record the exact code it produces in the log.
3. Use the existing batches `ric_batches/batch_01…09.csv` (100 RICs each). Paste a batch into column
   A of a sheet named `Batch`.
4. For monthly or daily series longer than about 5 years, split by date into blocks of 2007–2012,
   2013–2019 and 2020–2026 if requests time out.
5. **Paste values** into `<sheet>_values` before leaving, and keep the formula sheet.
6. Workbook names: **`LSEG_<group>_<dataset>_<YYYYMMDD>.xlsx`**, one sheet per batch (and date
   block): `b01`, `b01_2013`, ….
7. Raw files stay local and uncommitted. Share only counts and dates.

**Templates.** ✅ = verified syntax. Replace ⚪ codes with what the DIB shows.

```
G1  ✅ =RDP.Data(".SPXTR;.XNDX","TR.PriceClose.Date;TR.PriceClose","SDate=2007-01-01 EDate=2026-10-06 Frq=D CH=Fd RH=IN")
G1  ✅ =RDP.Data(Batch!A2:A101,"TR.DivExDate;TR.DivAdjustedGross;TR.DivUnadjustedGross;TR.DivPayDate","SDate=2007-01-01 EDate=2026-10-06 CH=Fd RH=IN")
G2  ✅ =RDP.Data(Batch!A2:A101,"TR.EPSMean.Date;TR.EPSMean;TR.EPSNumberOfEstimates;TR.EPSStdDev;TR.EPSHigh;TR.EPSLow","Period=FY1 SDate=2007-01-31 EDate=2026-09-30 Frq=M CH=Fd RH=IN")   (only TR.EPSMean verified)
G3  ✅ =RDP.Data(Batch!A2:A101,"TR.EPSActValue.Date;TR.EPSActValue;TR.EPSActReportDate;TR.RevenueActValue","Period=FQ0 SDate=2007-01-01 EDate=2026-10-06 Frq=FQ CH=Fd RH=IN")   (RevenueActValue ⚪)
G4  🟡 =RDP.Data(Batch!A2:A101,"TR.F.OriginalAnnouncementDate;TR.F.TotAssets.periodenddate;TR.F.TotAssets;<other TR.F fields>","Period=FQ0 Frq=FQ SDate=2007-01-01 EDate=2026-10-06 ReportingState=Orig CH=Fd RH=IN")
G5  ✅ =RDP.Data(Batch!A2:A101,"TR.GICSSector;TR.GICSIndustryGroup;TR.TRBCEconomicSector;TR.TRBCIndustryGroup;TR.CommonName","CH=Fd RH=IN")   (TRBC ⚪)
G6  🟡 =RDP.Data("0#.SPX(2010-12-31)","TR.RIC;TR.CommonName","CH=Fd RH=IN")
```
For G4, use the Total Assets code exactly as in your Test 9 workbook, and take the reporting-state
value exactly as Formula Builder writes it.

**Expected columns (wide layout, `RH=IN`):**

| Dataset | Columns |
|---|---|
| G1 index | Instrument, Date, Price Close |
| G1 dividends | Instrument, Dividend Ex Date, Adjusted Gross Dividend Amount, Gross Dividend Amount, Pay Date |
| G2 | Instrument, Date, EPS Mean, Number of Estimates, Std Dev, High, Low (one row per RIC-month) |
| G3 | Instrument, Date, EPS Actual, Report Date, Revenue Actual (one row per RIC-quarter) |
| G4 | Instrument, Original Announcement Date Time, Period End Date, one column per item (one row per RIC-quarter) |
| G5 | Instrument, sector and industry names (one row per RIC) |

**Approximate size (core 2014–2026):**

| Dataset | Rows | Cells |
|---|---:|---:|
| G2 (monthly × 818 RICs) | ~125,000 | ~750k |
| G3 / G4 (quarterly) | ~42,000 each | — |
| Dividends | ~30,000 | — |

Extending to 2007 roughly doubles each.

---

## 5. Quality checks and gaps

**After each pull** (I'll script these locally on the values sheets):

| Check | Pass condition | Catches |
|---|---|---|
| Coverage per member-month | ≥ 90% of S&P member-months have a consensus value and a fundamentals quarter; delisted share reported separately | Survivorship gaps |
| Delisted vs live coverage | Coverage for `^` RICs within 10 points of live RICs | Biased sample |
| Duplicates | One row per (RIC, date) or (RIC, period end) | Repeated rows (the price data had them) |
| FY1 roll | FY1 changes once per fiscal year for ≥ 95% of RIC-years | Current values leaking into history |
| Announcement after period end | 0 < announcement − period end ≤ 120 days (flag > 90) | Bad or misaligned dates |
| Report date vs announcement date | `TR.F.OriginalAnnouncementDate` within ±10 days of the I/B/E/S report date for the same quarter | Choosing between the §1a methods |
| Original vs restated | Spot-check 20 random quarters; differences rare and only after restatements | Restated values sneaking in |
| Share basis | EPS × split factor ≈ reported EPS; adjusted dividends move smoothly across AAPL's 2020 split | Mixed bases |
| Spot checks | 3 values vs public filings (one EPS, one total assets, one dividend) | Field meaning |
| Total-return index | `.SPXTR` grows 1.3–2% a year faster than `.SPX` | Wrong RIC |

**Point-in-time rules (written into each future protocol):**
1. A value enters features only from the first New York session **after** its public date
   (announcement, report or snapshot date). Never use the period-end date as the availability date.
2. Monthly consensus: use the snapshot dated on or before the decision date.
3. Fundamentals: always `ReportingState=Orig`. Never mix in restated values.
4. A missing public date means the fallback rule in §1a, not "assume it's known".
5. Price-scaled ratios use the decision-date price with the latest *available* fundamentals.
6. Extend the future-corruption test in `tests/test_benchmark_eval.py` to the new features.

**Known gaps:**
1. Constituent snapshots before 2015.
2. Sector for delisted RICs.
3. History for revision counts.
4. Exact `TR.F.` codes and whether `OriginalAnnouncementDate` fills for our RICs.
5. Entitlement for short interest and implied volatility.
6. Download limits.
7. Licence terms for storing and publishing.

These go to LSEG support (`support_followup_questions.md`).
