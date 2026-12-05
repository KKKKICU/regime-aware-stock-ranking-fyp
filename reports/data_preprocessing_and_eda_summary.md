# Data preprocessing and EDA — executed evidence

Generated from saved immutable inputs; no model refits or cleaning decisions in this notebook. Figures use full distributions unless explicitly noted.

## Data sources

Seven immutable LSEG workbooks; source_inventory.csv preserves formulas, dates, fields, sheet sizes and hashes. Legacy Yahoo adjusted-price artifacts remain separate.

## Historical-universe reconstruction

[join, leave) eligibility; checkpoint discrepancies are corrected only when observed. Anchor starts and right-censored durations are explicitly labelled.

## Data quality

| rows | rics | first_date | last_date | null_dates | missing_close | nonpositive_close | zero_volume | missing_capitalization | market | membership_rics | price_rics | price_rows | out_of_requested_range_rows | null_date_rows | null_close_rows | duplicate_price_keys | invalid_price_keys | identity_rics | dead_membership_rics | securities_with_interior_gaps | action_rows | action_rows_with_ex_date | sector_rows | benchmark_missing_sessions | benchmark_conflicting_keys | diagnostic_feature_rows | membership_issues | extreme_price_returns |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2133910 | 761 | 2015-01-02 | 2026-10-06 | 31096 | 37599 | 0 | 0 | 206034 | sp500 | 764 | 758 | 2133910 | 215441 | 31096 | 37599 | 802 | 41 | 380 | 134 | 22 | 830 | 141 | 0 | 0 | 0 | 63959 | 21 | 135 |
| 577218 | 212 | 2015-01-02 | 2026-10-06 | 12991 | 19227 | 0 | 0 | 33773 | ndx | 212 | 211 | 577218 | 55700 | 12991 | 19227 | 214 | 11 | 212 | 38 | 11 | 480 | 120 | 2544 | 251 | 0 | 12068 | 10 | 47 |

## Price coverage

price_coverage.csv records first/last, member-session coverage, longest missing run and post-leave observations. Missing dates are never interpolated.

## Identity and corporate actions

Canonical register: 65 of 120 affected periods can be valued under reviewed terms; 55 remain unresolved. Undated sectors cannot support PIT sector attribution.

## Return convention

Observed evidence is TR.PriceClose plus explicit documented event consideration. No dividends invented; split/adjustment and share-unit conventions remain provisional.

## Feature construction

Reusable availability.partial_features and engine.feature_frame remain authoritative. All A rows and eight features reproduce exactly within tolerance. Correlation is descriptive, not a feature-selection rule.

## Target construction

Execution-close to next execution-close stock minus SPX price return. Monthly average-rank quintiles 0–4; missing outcomes excluded only from fitting/diagnostics, not prediction eligibility.

## Newcomer/history coverage

| market | members | current_price | complete_eight | rankable_A | rankable_B |
|---|---|---|---|---|---|
| sp500 | 60538 | 59873 | 59529 | 59529 | 59856 |
| ndx | 11070 | 11058 | 10988 | 10988 | 11052 |
No exclusions recovered by a pre-entry-history fix (already correct). B adds 327 S&P and 64 Nasdaq rankable member-months; provider-short histories do not establish IPO status.

## Leakage controls

Chronological 60+12-month split, strict label maturity, quarterly refits. Fold chart and tests document boundaries. Native missing defaults are persisted in tree JSON.

## Model readiness

| component | sp500 | ndx | remaining_issue |
|---|---|---|---|
| Membership | Provisional | Provisional | 31 original transition/checkpoint issues; no backdating |
| Prices | Provisional | Provisional | Missing RICs/gaps; TR.PriceClose adjustment not certified |
| Benchmarks | Price-only ready | Price-only ready | SPX labels; native SPX/NDX comparisons; no total-return claim |
| Identity | Incomplete | Undated | No effective-dated permanent IDs; no name-based merges |
| Corporate actions | Partial | Partial | Reviewed terms; unit/adjustment basis provisional |
| Features A | Computed | Computed | Strict complete cases; pre-entry history permitted |
| Labels | Partial | Partial | Missing matured outcomes excluded; outcome availability bias remains |
| Exit accounting | Blocked | Lambda complete | SBNY/FRC; Nasdaq universe/heuristic AZN successor absent |
| Monthly ranking groups | Verified | Verified | Five within-month grades; chronological maturity checks |
| Availability B | Computed; ledger blocked | Computed; ledger complete | Native NaN + indicators; unknown short-history causes |

## Unresolved limitations

Interpretation: PIT membership reduces fixed-survivor selection bias but does not solve terminal return, missing-label, identity, or adjustment bias. Short Nasdaq test period and unfinished RQ2/RQ3 prohibit broad reliability claims.

## Approved-report relationship

Fixed-survivor proposed design → broader LSEG PIT implementation → development-stage bias-control improvement after data became available. Proposed action gate → explicit reviewed event engine with unresolved cases retained. Complete-case A → separately registered B robustness; no retrospective rewrite of the report. See methodology/lambdamart_report_vs_code_audit.md for material non-equivalences.
