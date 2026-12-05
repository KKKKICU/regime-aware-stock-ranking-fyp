# LSEG coverage test — results (workbook pulled 2026-11-26, analysed locally)

Source: `~/Downloads/Coverage Testing.xlsx` (licensed; not copied into the repo). Only counts, dates and
ratios are recorded here. The workbook holds values only (no formula text), so the exact request
parameters are as given in `LSEG_Terminal_Guide.docx` Part 2, as reported by the user.

## Summary
**The earlier 2015 start came from the formulas, not from the subscription or coverage.** Every dataset
tested returned data before 2015, and none returned an entitlement error. There were two gaps: historical
constituent snapshots, and sector labels for delisted RICs.

| Test | Dataset | Result | Earliest tested | Delisted RIC |
|---|---|---|---|---|
| 1 | Daily stock prices | ✅ 20 days each for 4 RICs | 2005-01-03 | ✅ AABA.OQ^J19 |
| 2 | .SPX constituent list at 2010-12-31 | ❌ NULL | — | — |
| 3 | .SPX joiner/leaver log 2008–2014 | ✅ 304 events (153 joiners, 151 leavers); 55% of RICs delisted-style | 2008-01-02 | ✅ |
| 4 | Total-return indices .SPXTR, .XNDX | ✅ daily (single NULL is 2005-01-17, a market holiday) | 2005-01-03 | — |
| 5 | I/B/E/S consensus EPS mean (FY1, monthly) | ✅ 36 months each for 3 RICs | 2008-01 | ✅ ABMD.OQ^L22 |
| 6 | Actual EPS + report date (quarterly) | ✅ 12 quarters each; report date includes a time stamp | 2008-01-22 | ✅ ABMD.OQ^L22 |
| 7 | Dividends: ex-date, gross, adjusted gross | ✅ XOM from 2005; AAPL from 2012-08 (AAPL paid none before 2012) | 2005-02-08 | not tested |
| 8 | GICS sector and industry group | ⚠️ live RICs ✅; both delisted RICs NULL | current only | ❌ |
| 9, 10 | Total assets (quarterly), two reporting states | ✅ 12 quarters each for 4 RICs; 1 of 48 values differs | 2007-12 | ✅ ABMD.OQ^L22 |

## Details that matter for the experiment
- **Point-in-time consensus works.** The monthly FY1 value jumps when each company's fiscal year rolls
  over: AAPL in October (September year-end), JPM in January (December year-end). It changes in 34 of
  36 months for AAPL and JPM. Each monthly value is dated inside its month (AAPL days 19–31, ABMD
  days 4–20), so it was known by month-end.
- **EPS values are on today's share basis.** AAPL's Jan-2008 actual is 0.0629, which × 28 (the 7:1
  and 4:1 splits) = 1.76, Apple's reported figure. This matches `TR.PriceClose`, which is also
  split-adjusted to today's basis.
- **Earnings timing.** Report dates carry a time, for example 16:29 for AAPL, which is after the
  close. A signal can therefore use the result from the next session onward.
- **Dividends.** Gross ÷ adjusted gross for AAPL is 28 (2012–13), 4 (2015 to Aug-2020) and 1 after
  the Aug-2020 split. So **adjusted gross is on the same basis as our prices.** Use adjusted gross.
- **Original vs restated.** Tests 9 and 10 differ only for AAPL's 2008-09-27 quarter: Test 9 is 9.4%
  higher. That matches Apple's retrospective restatement of fiscal 2008 (recalled, not checked
  against the filing), **Confirmed by the user: Test 9 used the "Original" reporting state, Test 10
  restated.** So "Original" returns the first-reported value (higher before the restatement), as
  intended. One difference in 48 values is enough to show that the reporting state changes the
  output.
- **Not yet tested:**
  - gross profit;
  - a publication/filing date for fundamentals;
  - number of estimates and up/down revision counts;
  - dividends for a delisted RIC.

## Open questions (for live chat or a second terminal session)
1. The constituent snapshot was NULL at 2010-12-31, but the change log works from 2008, and a
   2015-12-31 snapshot worked in the earlier export. Is snapshot history limited, or is the
   formula the problem? Test 2014-12-31 and 2012-12-31 to find where it stops. Pre-2015
   membership could be rebuilt backwards from the 2015 snapshot using the change log, but that
   needs its own checks.
2. Sector for delisted RICs: is there a historical or alternative classification field (e.g. TRBC)?
3. Is there a fundamentals field for the date each figure was first published? If not, use the
   I/B/E/S report date for the same quarter as a proxy for when it became public, or apply a
   fixed lag.
4. What are the codes for number of estimates and up/down revisions? (Guide step M3.)

## T1 result: fundamentals announcement date (2026-11-27, `Phase A Extraction list.csv`)
`TR.F.OriginalAnnouncementDate` with `TR.F.TotAssets` (`Period=FQ0 Frq=FQ ReportingState=Orig`,
2014–2016) **works on this account. Status: verified.**
- **Coverage:** 48 of 48 quarters filled for AAPL, JPM, XOM and the delisted ABMD.OQ^L22, including
  total assets. A second refresh returned identical values.
- **Timing is plausible:** announcement minus period end is 11–15 days for JPM, 23–32 for AAPL,
  28–35 for XOM and 27–35 for ABMD. All fall within the 0–120 day check. AAPL's Dec-2013 quarter
  was announced 27 Jan 2014, with total assets 225.2bn.
- **The time of day is not reliable.**
  - 62% of the stamps are on the exact hour in UTC; 17:00 UTC appears 13 times.
  - AAPL shows 21:30 UTC in both winter and summer, so the same release lands at different New
    York times.

  These look like defaults rather than true release times.
- **Decision:**
  - Use A5a-1.
  - Treat a value as known from the **next New York session after the announcement date**, never
    the same day, whatever the time stamp says.
  - Conservative: early-morning releases lose one day, but nothing leaks.

## LSEG support reply 1 (received 2026-11-27): first 4 of 10 questions
| Question | Support's answer | Our evidence | Status |
|---|---|---|---|
| I/B/E/S included, from what year? | Full history is visible if entitled; no year given | Test 5 returned data from 2008 | Entitled. Start year not stated by support. |
| TR.EPSMean with past SDate: as known then? | **Yes:** values are the consensus stored on that historical date | Test 5: FY1 rolls once a year | **Point-in-time confirmed by support** |
| Quarterly actual EPS + announcement date | `TR.EPSActValue` with `Period=FQ0` | Test 6: `TR.EPSActReportDate` gives the date | Confirmed |
| Delisted RICs (estimates, dividends) | Yes, for the period the company was active | Tests 5 and 6 with ABMD.OQ^L22 | Confirmed. Delisted dividends still untested. |

Still with a second resolver team: questions 5–10 and the 43-item code list.

## LSEG support reply 2 (2026-11-27): declined
Under the university agreement, students must use self-help resources or go through their
librarian, administrator or professor. A librarian can raise a ticket through My Account. Field
codes will therefore come from Formula Builder / the Data Item Browser (tests T6–T8). Licence and
entitlement questions go to the university librarian.

## LSEG support reply 3 (John Patrick Novelozo, 2026-11-27): questions 5, 6, 7, 9
| # | Support's answer | Implication | Status |
|---|---|---|---|
| 5 | Constituent data goes back to index inception: .SPX from 1994, .NDX from 1997 | Contradicts Test 2 (NULL at 2010-12-31). The syntax may need changing (T4, or SDate variants). | **Unsure: needs a test** |
| 6 | Use the total-return RICs (.SPXTR, .XNDX) | Already verified (Test 4) | Confirmed |
| 7 | For dividend-inclusive returns use `TR.TotalReturn`. For adjusted/unadjusted prices use `TR.ClosePrice(Adjusted=1)` / `(Adjusted=0)` | New option: per-stock total return directly, instead of rebuilding it from dividends. Didn't say whether `TR.PriceClose` includes dividends; our AAPL check shows it is split-adjusted. | **Unsure: test T9** |
| 9 | Fundamentals are stored by period end. After a company publishes, large-cap core statements (income statement, balance sheet, cash flow) are loaded within **12 hours** (SLA, from the attached "Market Driven Metrics Smart categories" document) | Supports the rule "known from the next New York session after the announcement date". The SLA describes LSEG's loading time, not historical availability. First-reported values rely on `ReportingState=Orig`, which Tests 9/10 showed differ from restated values. | Consistent with the plan |

Not answered: question 8 (sector history / delisted sector) and question 10 (download limits, licence). These go to the librarian.

## Tests T1–T9 (`Testing Phase.xlsx`, run 2026-11-27; formulas read from the workbook)
| Test | Result | Detail |
|---|---|---|
| T1 announcement date | ✅ pass | As before: 48/48 quarters, identical on refresh |
| T3 revision counts history | ❌ fail | Stuck on "Retrieving…" and refresh had no effect. **Fallback:** compute revisions from monthly `TR.EPSMean`. |
| T4a `0#.SPX(2010-12-31)` | ❌ date ignored | 503 rows, 0 delisted RICs, 498 in today's index: returns the **current** list |
| T4b/c `.SPX` constituents at 2014-12-31 / 2005-12-30 | ❌ NULL | The 2015-12-31 snapshot worked in the earlier export, so this method starts around end-2015. **Fallback for Phase C:** rebuild backwards from the 2015 list with the change log. Support says history goes back to 1994, but no tested method returns it. |
| T5 TRBC sector | ✅ pass | Filled for delisted ABMD and AABA, where GICS is NULL |
| T6a TR.F fundamentals | ⚠️ 11 of 17 new codes work | ✅ `TotRevenue`, `GrossProfIndPropTot`, `OpProfBefNonRecurIncExpn`, `ComEqTot`, `DebtTot`, `CashSTInvstTot`, `NetCashFlowOp`, `CAPEXTot`, `TotCurrAssets`, `TotCurrLiab`, `SGATot` (+ `TotAssets`). ❌ No column: `GrossProfit`, `NetIncAfterMinInt`, `ResDevExpnTot`, `ComShsOutsTot`, `DivPaidCashCom`, `RepurchRetireCom`. Values are discrete quarters (AAPL Dec-2014 revenue 74.6bn, cash from operations 33.7bn then 19.1bn). JPM gross profit is NULL, as expected for a bank. |
| T6b older fundamentals | ✅ all 12 columns | But cash from operations is **cumulative year-to-date**, as are dividends paid. Unknown whether `ReportingState=Orig` applies. Fallback only. |
| T7a EPS extras + revenue mean | ✅ pass | Number of estimates, std dev, high, low, revenue mean |
| T7b FY2 | ✅ pass | AAPL FY2 1.65 > FY1 1.53 |
| T7c LTG, recommendation, price target | ✅ pass | Price target on today's share basis (AAPL 20.9). Dates are last-change dates, so they repeat (ABMD: 12 rows, 6 dates). Use "latest value dated ≤ decision". |
| T7d revenue actual / EPS surprise % | ⚠️ | ✅ `TR.RevenueActValue`. ❌ `TR.EPSSurprisePct` has no column, so compute surprise ourselves. |
| T8a short interest | ⚠️ partial | "Short Interest" filled monthly for AAPL and JPM; **delisted ABMD empty**. "Short Interest %" 1 of 24 filled. No days-to-cover or publication-date column. Which of the two short-interest codes worked is unknown. |
| T8b implied volatility | ❌ | Column all NULL, no date column |
| T8c institutional ownership | ❌ | "The formula must contain at least one field or function": no valid code |
| T9a `TR.TotalReturn` per stock | ✅ pass | Daily total return in %. Equals our price return exactly on 124 of 126 days. The other two are ex-dividend days: XOM 2020-08-12 +1.93 pts, AAPL 2020-08-07 +0.18 pts. Correct on AAPL's split day. Delisted ABMD works. |
| T9b price adjustment | ✅ pass | `TR.ClosePrice(Adjusted=0)` 473.10 vs `(Adjusted=1)` 118.275 = `TR.PriceClose` 118.275 = our stored price. **`TR.PriceClose` is split-adjusted, not dividend-adjusted.** |

## Lookups T10 (`Testing Phase 2.xlsx`, run 2026-11-27)
| Lookup | Result | Detail |
|---|---|---|
| T10a missing fundamentals | ⚠️ net income only | ✅ `TR.F.NetIncAfterMinIntr` and `TR.F.IncAvailToComShr` (AAPL Dec-2014 quarter 18.024bn; JPM differs by preferred dividends, as expected). ❌ No column for any R&D, shares-outstanding, dividends-paid or buyback candidate. |
| T10b short interest | ✅ `TR.ShortInterest` | Monthly history (6 months each for AAPL and JPM). `TR.SIShortInterest` returns only today's "Short Interest %" (dated 2026-11-24): no history. |
| T10c annual fundamentals | ✅ pass | `Period=FY0 Frq=FY` with `ReportingState=Orig`: one row per fiscal year. AAPL FY2015 revenue 233.7bn and total assets 290.5bn equal the Sept-quarter value. Announcement dates are plausible. |
| T10d monthly total return | ✅ pass | 12 month-end values per stock, including delisted ABMD. Equals our month-end price return to 0.00 pts in non-dividend months. Adds the dividend in ex-dividend months (XOM Aug +1.87, Nov +2.76; AAPL +0.2). |
| T10e identity / sector indices | ⚠️ partial | `TR.OrganizationID` returned a PermID for `.SPX` (not yet tried on a stock). `CF_DATE` gave "Access Denied" (real-time field, not needed). Retire date and sector-index RICs not found. |

**Decision:**
- R&D, buybacks and dividends paid are dropped as optional.
- Shares outstanding is derived as market cap ÷ price, both already held.
- Phase A is now fully specified with verified codes.

## Phase A batch 1 (`Phase A core data.xlsx`, 2026-11-27): 100 RICs, 17 delisted
All 9 formulas match guide v3. Every step returned all 100 RICs.
| Step | Result |
|---|---|
| A1 TR indices | 5,157 days each from 2006-12-29. `.SPXTR` beat `.SPX` by 1.0–2.6 pts every year (the dividend yield). |
| A2 dividends | 3,000 rows (that exact count is a coincidence: every RIC is present, max 67 per RIC, AAPL 51). Ten future ex-dates are beyond the request end; drop them. |
| A3 consensus | 98.6% of member-months have a consensus value dated within 62 days (delisted 99.4%). Repeated last-change dates and filler rows are expected. |
| A4 earnings | 4.5% blank rows, almost all filler after delisting (delisted 26%, live 1%). |
| A5 fundamentals | Announcement date 99% filled; median lag 31 days (p5 17, p95 54); none negative. 67 rows (16 RICs) lag over 120 days: pre-IPO quarters such as ABNB and APP, first published in the IPO filing. That timing is correct point-in-time. Blanks: current assets/liabilities 17.7%, gross profit 12.7% (financials/REITs); others 1–7%. 100% of member-months have fundamentals announced within 200 days. |
| A6 sector | TRBC 100% (17/17 delisted), GICS 90% (7/17 delisted). **`TR.OrganizationID` verified: 100% filled.** |
| A7 total return | After removing filler rows (a delisted RIC repeats its last date with blank values), **99.95% of member-months have next-month total return.** Live 100%, delisted 99.45%. The 4 gaps are stocks delisted on or just before the decision date. Matches month-end price return except ex-dividend months; 3 larger gaps are special/liquidation distributions (AIV 2026, AABA 2019) that the total return includes correctly. |

## Phase A full extraction (`Phase_A_PartA/PartB_LSEG_extraction 1.xlsx`, checked 2026-11-27): all 818 RICs
Checked locally from the saved values; scripts in the session scratchpad. Coverage is measured on the 67,594 point-in-time member-months (2015-12 → 2026-09) from `historical_coverage/run3`.

**Structure (66 request sheets):**
- Every sheet has the expected column count and ends on the expected last RIC.
- No RIC is missing or extra, and RICs appear in list order.
- No leftover rows.
- Each sheet also holds an identical second copy to the right (dates as serial numbers); only the left block is used.
- Excel added 27 "very hidden" LSEG audit sheets (`AuditId=…`); they are harmless.
- Saving removed manual calculation mode (`calcPr` has no `calcMode`), so these files re-request on reopening.

**Repeat-run check:**
- Batches 1–3 were also pulled one-by-one on 2026-11-26.
- Per-RIC non-null counts are identical, or higher in the new run (CVNA A4 38 vs 8).
- So running 31 requests at once lost nothing, and the gaps below are vendor gaps, not failed requests.

| Step | Result |
|---|---|
| A1 TR indices | 4,972 days from 2006-12-29 after dropping 370 holiday-fill duplicates (a holiday repeats the previous date). Daily corr with price index 0.99998. `.SPXTR` − `.SPX` = 1.0–2.6 pts/yr; `.XNDX` − `.NDX` = 0.6–1.5 pts/yr. |
| A2 dividends | 25,388 rows; 617 RICs pay, 201 never pay in the window (expected). Same-RIC same-ex-date pairs are mostly genuine regular + special/variable payments (FCX, DVN, F, ROL), so **do not deduplicate**. COF 2021-08-06 looks like a true duplicate. |
| A2 + prices → A7 | Rebuilding monthly total return from stored prices + adjusted dividends matches A7 within 0.05 pts on **97.98%** of 96,034 stock-months (within 0.5 pts 99.12%). |
| A3 consensus | FY1 EPS mean at month end: **98.49%** of member-months (revenue mean 98.45%), rising from 97.4% (2015) to 99.5% (2026). Each live RIC has exactly 72 + 81 monthly rows. Persistent gaps for FDX, AMCR, L, UAA/UA, HRB, LHX, JEF, VFC, and delisted PBCT, DRE, MXIM, DAY, XL, GGP. |
| A4 earnings | EPS actual reported within 200 days before the decision: **98.39%**. Same gap list as A3 (I/B/E/S-level). |
| A5 fundamentals | Total assets announced before the decision, period end ≤ 270 days old: 99.53% by own RIC, **99.79%** using the same-PermID code. Revenue 99.50%, operating cash flow 99.35%, net income 99.44%, equity 99.16%, gross profit 90.13% (financials). Median lag 31 days, none negative; 141 rows lag > 120 days (69 RICs, IPO filings and late filers such as IP). Error cell "Unable to collect data…" for WBD.OQ, PX.N^J18, FTR.OQ^D20, LSXMA/LSXMK.OQ^I24. WBD is filled from DISCK.OQ^D22 (same PermID). |
| A6 identity | TRBC 100%, PermID 100%, GICS 90.3% of member RICs (96.2% of member-months). Use TRBC for sectors. |
| A7 total return | Next-month total return: 98.90% by own RIC, **99.43%** with same-PermID codes. |

**Exchange moves (pre-existing panel issue, now fixable):**
- Some companies moved exchange, and the membership file keys all months to the new code. Old prices are missing there: FITB.N (prices from 2026-06), KMB.N (2025-05), CPB.N (2024-08), BKR.N (2021-12).
- In total, 640 member-months (0.95%) lack a decision price.
- KMB.OQ, CPB.OQ, BKR.OQ, HST.OQ and LUMN.OQ are in the RIC list, share the PermID, and have the full 2014–2026 history in A7/A2.
- SKYD.N and QRVO.OQ^J26 have no stored prices but full A7 history.

**Still missing after PermID stitching:**
- **Total return:** GM.N (129 member-months), FITB.N (125), HLT.N (111). GM and HLT return no total return and no dividends at all, although stored prices are complete.
- **Delisted stocks:** 1 month each in their delisting month (normal).
- **Fix:** one small probe of the old/alternative codes (FITB.OQ, GM.OQ, HLT.OQ are guesses: invalid codes are silently dropped). Fallback: price return + flag.

## Probe for GM / HLT / FITB total return (`Phase_B_PartA…` Sheet16/17, 2026-11-27)
- **Codes that work:** `GM.OQ` and `HLT.OQ` return total return and dividends; `FITB.K` (found by the user) returns total return. `GM.N` and `HLT.N` return nothing; `FITB.N` returns only 2026-06 onward.
- **No Date column in the total-return sheet.** Rows are aligned by order: 153 monthly rows, 2014-01 → 2026-09.
- **Alignment verified:**
  - Total return equals the stored price return in every non-dividend month (GM 102/102, HLT 103/103) and is higher in every ex-dividend month (38/38, 37/37).
  - A one-month shift drops corr from 0.999 to −0.05.
  - FITB.K equals FITB.N's A7 in 2026-07..09. June differs only because FITB.N listed mid-June.
- **Next-month total return** with same-PermID codes plus the probe is **99.97%** of 67,078 member-months. The 19 gaps are all takeover/delisting months (TWTR, CTXS, FRC, …) and need a delisting-return rule.

## Phase B (`Phase_B_PartA/PartB_LSEG_extraction 1.xlsx`, checked 2026-11-27): all 818 RICs
**Structure:**
- All 54 request sheets have the expected column count and last RIC.
- No RIC is missing or extra, and none had an "Unable to collect" cell.
- Each live RIC has the full monthly grid (72 + 81 rows for B1, 153 for B2).
- As in Phase A, saving removed manual calculation mode.

Coverage is on member-months, using the same-PermID code where needed.
| Step | Result |
|---|---|
| B1 FY2 consensus | EPS mean **98.56%**, revenue mean 98.52%, no. of estimates 98.56% (97% in 2015 → 99% in 2026). FY2 > FY1 in 91.3% of stock-months (median ratio 1.11), so it really is next year. |
| B2 LTG / recommendation / target | Recommendation mean **99.37%** (range 1–5, median 2.29). Price target mean **99.33%**: on today's split-adjusted basis like `TR.PriceClose` (NVDA 2014 ≈ 0.38); Diamond Offshore pre-bankruptcy 0–0.125. LTG mean only **83.33%**, dipping to 75–78% in 2021–23 (median 10.3%, p1 −23%, p99 77%): use with a missing indicator or as optional. |
| B3 annual fundamentals (orig.) | About 15 fiscal years per RIC from FY2010–11. Latest FY announced before the decision and ≤ 550 days old: **99.78%** (assets), 99.76% (revenue), 99.75% (net income). Annual total assets equal the quarterly A5 value at the same period end in **100%** of 8,991 cases; annual revenue equals the 4-quarter sum within 1% in 96.9%. Median lag 37 days. 419 rows lag > 120 days: carve-out/IPO histories first published in Form 10/S-1 (VST, ABNB, DLPH, CNDT, AA), 64% before the stock joined the index, so correct point-in-time. **3 rows have negative lag** (META FY2011 dated 2010, NCLH FY2012, QVCGA FY2012). All are pre-2013 and superseded before 2015-12, but drop rows with announcement < period end as a rule. |

## Phase D (`Phase_D_PartA/PartB_LSEG_extraction 1.xlsx`, checked 2026-11-27): short interest
**Structure:**
- All 9 sheets are complete: right columns, expected last RIC, no missing or extra RICs.
- 93,364 rows for 662 RICs, 2014-01 → 2026-09.
- One value per RIC-month, dated at month end; 2 values ≤ 0.

**Coverage (member-months, SI dated ≤ 62 days before the decision):**
- **90.9%** overall: live **99.2%**, delisted **0.4%**.
- By year it rises from 79% (2015) to 99% (2026), only because delisted stocks have none.
- Assuming a 14-day publication lag changes nothing (90.9%), because the month-end value is used from the following month.

**Warning:** short-interest missingness almost perfectly marks stocks that later delisted, which is look-ahead.
- Never use "SI missing" as a feature or a filter.
- Use SI only as an exploratory feature, tested on the live subset or with neutral imputation.

## Phase C (`Phase_C_PartA/PartB_LSEG_extraction 2.xlsx`, checked 2026-11-27): 2006–2015
**Structure:**
- All 85 sheets are complete: right columns, expected last RIC, no missing or extra RICs.
- "No data" RICs (60–110 per C3 year) are companies not yet listed.
- Error cells are the same five RICs as Phase A (WBD, PX^J18, FTR^D20, LSXMA/K^I24), all handled.

| Step | Result |
|---|---|
| C1 change log | S&P 500: 257 joiners / 253 leavers (2006-01 → 2016-01). Nasdaq-100: 119 / 113 (2006-01 → 2015-12). Two same-day join+leave reorganisations (SKYD.N 2006, JCI.N 2007). |
| **S&P membership rebuild** | Backwards from the 2015-12-31 list (504). Validation: applying the Jan-2016 changes reproduces the 2016-01-29 list exactly (504 = 504, 0 mismatches). Two codes needed ticker-root matching (C1 `GM.OQ` = our `GM.N`, rejoined 2013-06-07; `WBD.OQ^J26` = `WBD.OQ`), 0 unresolved. **Exactly 500 members every December 2005–2013** (502 in 2014 with dual classes), min 499, max 506. 742 distinct members, 512 already in the 818 list, **230 new** (17.9% of 60,045 member-months 2005-12 → 2015-11). Saved: `sp500_membership_rebuilt_2005_2015.csv`. |
| Nasdaq-100 rebuild | **Blocked:** our NDX membership starts 2017-01 but C1_NDX ends 2016-01, so 2016 changes are missing. Gap pull added to the extra workbook. |
| C2 indices | Identical to A1 on all 4,070 overlapping days. `.SPXTR` − `.SPX` = 1.5–3.0 pts/yr; `.XNDX` − `.NDX` = 0.3–1.9. |
| C3 daily prices | 1.41M clean rows, 674 RICs, 2006-01-03 → 2014-12-31; volume 100%, market cap 89.8%. Joins the stored 2015 prices with no jump > 10% (670 RICs, median −0.1%). 35 daily moves > 50% are real (AIG/C 2008, biotech). Of member-months with a pulled RIC, only the same-company exchange-move codes lack C3 prices (CPB/KMB/BKR/LUMN.N, covered by their .OQ siblings), plus GM.N, FITB.N and AMCR.N (= Bemis in C1). FITB.K, GM.OQ and a Bemis probe are in the extra workbook. |
| C4f total return | Next-month TR 98.2% (decisions to 2013-11). TR ≥ price return in 100% of 58,627 stock-months; equal in non-dividend months. |
| C4b consensus | FY1 at month end **95.1% (2006) → 96.9% (2013)**; 2014+ comes from A3. Each listed RIC has the full 60 + 36 month grid. |
| C4d fundamentals | Announced before decision and ≤ 270 days old: **97.5% (2007) → 98.9% (2013)**; 2014+ from A5. Median lag 28 days. **69 rows (41 RICs) have announcement before period end** (down to −972 days, e.g. APTV, BR, CF, CPAY: spin-off/IPO histories): drop rows with announcement < period end. |
| C4c earnings | 76.8% over all rebuilt months, but this includes 2014–15, which come from A4 (same pattern as C4b/C4d). |
| C4a dividends | 13,171 rows, 502 paying RICs, ex-dates to 2014-04-03 (drop > 2013-12-31; A2 covers 2014+). |

**Extra workbook:** `terminal_workbooks/Phase_C_Extra_LSEG_extraction.xlsx`, built by `build_phase_c_extra.py` from `ric_batches/phase_c_extra_rics.csv`. It has 34 requests for 268 RICs:
- the 230 S&P pre-2016-only members;
- 35 Nasdaq-100 change-log RICs not held;
- the history codes FITB.K and GM.OQ;
- the unverified Bemis probe BMS.N^F19;
- the NDX change-log gap 2015-12 → 2017-02.

Window 2006–2015, same verified codes. Nasdaq-100 members that left during 2016 and were never S&P members can only be found after the gap pull, so a tiny follow-up may be needed.
