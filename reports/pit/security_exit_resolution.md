# Historical security exit resolution

Frozen study: `artifacts/lseg_runs/20261008T045750866811Z`. Evidence archive: `reports/pit/exit_audit_20261008T101259515937Z`. Dataset `66d5c0c2d8af723b0ad2`. Executed on supplied real price-close data; economic exits remain unresolved.

## Result

97 distinct RICs, 107 market/RIC cases and 120 unique market/security/holding periods have a missing required price. Counts do not multiply by transaction-cost scenarios. Full and matched comparator copies are deduplicated in the unique-period count. All cases remain unresolved for primary accounting.

LambdaMART has three directly affected S&P 500 scheduled periods (Signature Bank once, First Republic twice) and one Nasdaq-100 period (Splunk). First Republic was hidden behind the initial Signature failure. The first incomplete period prevents the chained wealth path for 35 of 36 S&P periods and 23 of 24 Nasdaq periods. These are not 35/23 distinct missing-security events.

| market | ric | entry_date | period_end | first_missing | last_valid_price_date | last_valid_price | failure_kind |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | SBNY.OQ^C23 | 2023-03-01 | 2023-04-03 | 2023-03-13 | 2023-03-10 | 70.0 | held_price_disappears |
| sp500 | FRC.N^E23 | 2023-04-03 | 2023-05-01 | 2023-05-01 | 2023-04-28 | 3.51 | held_price_disappears |
| sp500 | FRC.N^E23 | 2023-05-01 | 2023-06-01 | 2023-05-01 | 2023-04-28 | 3.51 | entry_price_missing |
| ndx | SPLK.OQ^C24 | 2024-03-01 | 2024-04-01 | 2024-03-18 | 2024-03-15 | 156.9 | held_price_disappears |

No frozen LambdaMART rerun or retraining was attempted because the required exits remain unresolved. No claim that its advantage survives, becomes similar to momentum, or disappears is defensible yet.

## Evidence and membership

Signature Bank: source join 2021-12-20, leave 2023-03-15; last close 70 on 2023-03-10; first missing session 2023-03-13. No identity/action row or cross-reference action description supplies recovery or successor terms. Do not infer shareholder recovery from the bank name or dead-RIC suffix.

First Republic: source identity exists, but no populated action supplies terminal consideration. Last close 3.51 on 2023-04-28; missing 2023-05-01; leave 2023-05-04. April holdings require a May 1 mark; the April 28 decision also schedules a May 1 purchase. Resolving recovery for an existing holding would not create an executable May 1 purchase price. Skipping that purchase would change the frozen execution policy and needs a separately registered design.

Splunk: joined 2019-12-23, left 2022-12-19, rejoined 2023-12-18, left 2024-03-18. Its February 29 selection is therefore membership-valid. Last close 156.90 on March 15; Action row 403 is NULL in all three action fields; Identity row 175 names Splunk LLC but provides no dated acquisition terms. The supplied data does not establish a cash consideration; neither the last close nor remembered acquisition terms are an exit value.

Every blocked decision was checked against its reconstructed half-open membership intervals: zero nonmember decisions. Source events, checkpoints, reconstructed intervals, source-price rows, exact identity/action rows, and textual cross-reference candidates are in evidence.json.gz. Same-root identities are candidates only and are never joined to prices. This does not certify missing source transitions.

Praxair PX.N^J18 has no exact-RIC leave event: its removal occurs at the 2018-12-31 checkpoint although quotes stop October 30. The true transition remains unknown. LVLT and AZN leave during an already-held month; the frozen monthly policy does not liquidate on index removal. Moving a sale to the last quote retrospectively would introduce look-ahead.

Biogen has temporary missing sessions (2020-11-06 and 2023-06-09), with quotes resuming the next session. These are not established terminal exits. Liberty LILAK has a one-for-one Class A demerger description but predecessor membership names Class C and successor identities omit share class; cancellation, full consideration and adjustment basis are not established. Fox records specify a 0.263183-share distribution but not the complete terminal consideration or consolidation basis. Older buybacks, splits and demergers cannot value later disappearances.

Raw action/identity sheets were inspected beyond their normalized four columns. S&P sheets have formatting extending to 85,972/86,475 rows, but only 831/381 populated rows and no populated extra columns; Nasdaq has four columns. No additional acquisition-term table was hidden in those columns. All supplied action descriptions were inspected, including cross-company name/RIC mentions. Missing dated identity, currency and price-adjustment basis remain limitations.

## Frozen comparison at 10 bps

| market | strategy | start | end | terminal_wealth | CAGR | max_drawdown | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | SPX price benchmark | 2023-02-01 | 2026-02-02 | 1.6919434866079912 | 0.1913568637284062 | -0.1890220779115093 | Previously completed; frozen artifacts verified |
| sp500 | Momentum | 2023-02-01 | 2026-02-02 | 2.2387433496014726 | 0.3077814200884547 | -0.3305448709228644 | Previously completed; frozen artifacts verified |
| sp500 | Fixed Elastic Net | 2023-02-01 | 2026-02-02 | 1.0316254413069854 | 0.0104206468457663 | -0.2942504129138177 | Previously completed; frozen artifacts verified |
| sp500 | Adaptive Elastic Net | 2023-02-01 | 2026-02-02 | 1.061784654596064 | 0.0201614904547762 | -0.2709133244205342 | Previously completed; frozen artifacts verified |
| sp500 | Equal-weight universe | Unavailable | Unavailable | Unavailable | Unavailable | Unavailable | BLOCKED; no complete result |
| sp500 | LambdaMART | Unavailable | Unavailable | Unavailable | Unavailable | Unavailable | BLOCKED; no complete result |
| ndx | SPX price benchmark | 2024-02-01 | 2026-02-02 | 1.4205463974021637 | 0.1914381638758671 | -0.1890220779115091 | Previously completed; frozen artifacts verified |
| ndx | Momentum | 2024-02-01 | 2026-02-02 | 1.6113560921233347 | 0.2687716800140114 | -0.3683894548035342 | Previously completed; frozen artifacts verified |
| ndx | Fixed Elastic Net | 2024-02-01 | 2026-02-02 | 1.1863798556124685 | 0.0890199430771108 | -0.236957623290777 | Previously completed; frozen artifacts verified |
| ndx | Adaptive Elastic Net | 2024-02-01 | 2026-02-02 | 1.175637083871787 | 0.0840882495313513 | -0.221924339620629 | Previously completed; frozen artifacts verified |
| ndx | Equal-weight universe | Unavailable | Unavailable | Unavailable | Unavailable | Unavailable | BLOCKED; no complete result |
| ndx | LambdaMART | Unavailable | Unavailable | Unavailable | Unavailable | Unavailable | BLOCKED; no complete result |
| ndx | NDX price benchmark | 2024-02-01 | 2026-02-02 | 1.4824636780531188 | 0.21707360020812683 | -0.22931498848418896 | Previously completed; frozen artifacts verified |

These are price-close changes, not total returns. Benchmark-labelled spy files here contain the SPX price-index proxy. Native NDX benchmark remains separately available in the frozen study. No incomplete strategy is ranked against complete controls.

## LambdaMART concentration

The preserved old fixed-sample matched-window LambdaMART CAGR was 50.83% (S&P window) and 47.59% (Nasdaq window); new complete-period results remain unavailable. These contrasts also change return conventions and training-history coverage. New PIT top 1/5/10 contributions: unavailable for a complete wealth path. Reporting only the successful prefix would conceal the unresolved exits. The following is explicitly the OLD fixed-sample full-history LambdaMART result, not the PIT result:

| top_securities | wealth_contribution | share_positive_profit | share_net_gain |
| --- | --- | --- | --- |
| 1 | 1.4211497003971287 | 0.12983815770208862 | 0.14321707023600594 |
| 5 | 5.597627858096667 | 0.5114068478458428 | 0.5641037407136152 |
| 10 | 8.33413157115639 | 0.761417526206689 | 0.8398762679602862 |

Old terminal wealth 10.923046869; net gain 9.923046869. Attribution sums to net gain including costs. Positive-profit shares use gross positive security contributions as denominator; net-gain shares use net portfolio gain. Top securities are ranked by additive realized wealth contribution. This is concentration in the realized path, not a counterfactual removal backtest.

## Sensitivity assessment

A zero-recovery write-down at the first missing mark could be registered as a punitive stress scenario for existing holdings, with no invented proceeds. It is not a factual exit value or a guaranteed lower bound on the entire strategy: altered wealth, later reinvestment and temporary gaps change the path. It also cannot execute a purchase at a missing price. Last-close carry, last-close cash exits, and deleting affected stocks/months can bias results upward or use future information. No fallback was applied or sensitivity performance manufactured.

## Validation and scope

Raw/processed snapshot hashes and all registered frozen study artifact hashes pass. 56 saved simulator first-failure records agree with the exhaustive scan. Every period includes both execution endpoints, including the final valuation; later intended selections are explicitly not executed trades. entry_date denotes the scheduled execution/rebalance date for the affected holding period, not necessarily the first purchase in a continuous holding episode. No model, feature, hyperparameter, cost, portfolio-size, membership interval or primary accounting rule was changed.

| market | strategy | scheduled_periods | affected_periods | security_periods | first_failure |
| --- | --- | --- | --- | --- | --- |
| sp500 | universe_full | 120 | 64 | 103 | 2016-02-01 |
| sp500 | momentum_full | 120 | 3 | 3 | 2016-04-04 |
| sp500 | heuristic_full | 120 | 4 | 4 | 2016-05-18 |
| sp500 | fixed | 36 | 0 | 0 |  |
| sp500 | adaptive | 36 | 0 | 0 |  |
| sp500 | lambdamart | 36 | 3 | 3 | 2023-03-13 |
| sp500 | universe_matched | 36 | 14 | 17 | 2023-03-10 |
| sp500 | momentum_matched | 36 | 0 | 0 |  |
| sp500 | heuristic_matched | 36 | 0 | 0 |  |
| sp500 | allocation | 36 | 0 | 0 |  |
| sp500 | exposure | 36 | 0 | 0 |  |
| ndx | universe_full | 108 | 16 | 17 | 2018-01-02 |
| ndx | momentum_full | 108 | 4 | 5 | 2018-12-21 |
| ndx | heuristic_full | 108 | 5 | 5 | 2018-11-05 |
| ndx | fixed | 24 | 0 | 0 |  |
| ndx | adaptive | 24 | 0 | 0 |  |
| ndx | lambdamart | 24 | 1 | 1 | 2024-03-18 |
| ndx | universe_matched | 24 | 3 | 3 | 2024-03-18 |
| ndx | momentum_matched | 24 | 0 | 0 |  |
| ndx | heuristic_matched | 24 | 1 | 1 | 2026-02-02 |
| ndx | allocation | 24 | 0 | 0 |  |
| ndx | exposure | 24 | 0 | 0 |  |

## Next justified action

Obtain auditable event-level terminal terms and execution availability for SBNY, FRC and SPLK, including effective date, share/unit basis, cash currency, successor identifier/ratio and any delayed recovery. Resolve First Republic missing entry execution separately. For complete equal-universe histories, resolve every row in security_exit_resolution.csv, including temporary price gaps and absent membership transitions. Do not tune the model or infer that incomplete evidence disproves its old result.

## Reproduce

```sh
cd "/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab"
.venv/bin/python -m lab.security_exits --run artifacts/lseg_runs/20261008T045750866811Z
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/streamlit run app.py
```

The audit creates a new timestamped evidence directory and refreshes the two requested report paths. Previous studies and prior audit attempts remain preserved.
