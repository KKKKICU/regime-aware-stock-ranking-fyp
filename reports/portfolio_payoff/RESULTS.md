# Portfolio downside versus missed upside: completed target-alignment test

**PORTFOLIO-PAYOFF-1 completed.** We replaced the previous stock-loser-count proxy with actual frozen portfolio payoff targets in a separate experiment. Original LambdaMART and momentum rankers, features, holdings and earlier results remain untouched. No new feature search, performance-driven hyperparameter changes or fabricated prices.

**Outcome:** the conditional LambdaMART payoff forecasts have lower held-out squared error than an earlier historical-mean forecast, but this did not produce a validated allocation improvement. The conditional model passes just one of six earlier-validation gates for LambdaMART and none for momentum. Both the gated policy and the mean-forecast policy choose full equity on every evaluated decision. Their actual wealth paths are exactly equal to the full-equity controls, so no new learned drawdown protection or extra return is established.

## Available history and fair comparison window

Only **35 real outer monthly observations per selector** exist for the frozen S&P deployed selections. There are 70 portfolio rows because there are two selectors, not 70 independent months. We did not backcast a later ranker, fit early historical holdings with future settings, or relabel the older annual-validation portfolios as the same deployed quarterly strategy.

Each conditional model needs twelve strictly matured earlier portfolio observations for each of six prequential validation dates. The first feasible cutoff is **June 30, 2025**, with nineteen mature observations and a purged boundary. This leaves **15 held-out monthly decisions**, executing **July 1, 2025–October 1, 2026**. All earlier exclusions and exact reasons are in warmup_exclusions.csv. No warm-up returns are attributed to the new policy.

Every allocation control starts with fresh capital of one on the same first execution close. We rerun accounting from that common start rather than normalize old carried positions with different initial trades. This shorter window does not include LambdaMART's original January 2024–April 2025 worst drawdown; it does include momentum's June–July 2026 loss. It must not be mixed with the earlier 35-period returns. Calendar 2025 and 2026 returns are partial years.

## What the portfolio model predicts

For each original frozen Top-10 basket, gross holding-period return R is the mean of ten execution-close to next-execution-close price ratios minus one, corresponding to equal initial stock weights and drifting shares. It is verified against the original zero-cost share ledger. Targets are:

- upside = max(R, 0): the positive payoff lost by moving entirely to cash;
- downside = max(−R, 0): the negative endpoint payoff avoided by moving entirely to cash;
- downside_square = max(−R, 0)^2: a lower partial second moment used by the fixed risk penalty.

This estimates payoff magnitude, rather than the number of stocks losing more than 10%. Within-period maximum adverse excursion from entry and peak-to-trough drawdown are saved as separate diagnostics. Endpoint targets are not a direct peak-to-trough drawdown forecast: a portfolio can rally, fall sharply and still finish a month positive. The three model outputs do not guarantee a future return distribution or a drawdown cap.

Exactly one conditional model per selector: StandardScaler -> multi-output Ridge(alpha=10, solver=svd), with only three decision-known inputs: SPX trailing 63-session return, PIT-member breadth above its trailing 200-close average, and the selected equal-weight basket's volatility over 63 observed trailing returns. No news, macro feed, model pooling, new ranking features or parameter search. Negative predicted moments are clipped to zero and the squared-downside forecast is floored at predicted-downside squared to satisfy a necessary moment-consistency bound. Raw and projected forecasts are both retained.

The strong fixed shrinkage limits complexity with the tiny sample; it is not a claimed optimal setting. The baseline is the expanding mean of each target from the same earlier portfolio observations, updated at each registered refit and held frozen between refits. This is more relevant to the portfolio decision than an unconditional stock-loss prevalence.

## Chronology and gates

At the initial eligible decision and Jan/Apr/Jul/Oct refits, six earlier mature portfolio observations are evaluated prequentially. At each validation date the model is fitted only on portfolio labels ending strictly before that date, with at least twelve observations. Scalers and historical means use exactly the same earlier rows. The six validation predictions precede their outcomes; all outcomes precede the outer fit cutoff. Native quarterly outer models then fit all then-matured observations.

The conditional head activates only if it beats the mean's aggregate squared error for BOTH upside and downside, while squared downside is nonworse. Otherwise the deployed forecast falls back to the earlier mean. Six overlapping validation windows are not six independent confirmations. No gate uses final financial returns.

| Selector | Fit cutoff | Upside improves | Downside improves | Squared downside nonworse | Activated |
|---|---|---|---|---|---|
| SP500_L0 | 2025-06-30 | False | True | True | False |
| SP500_L0 | 2025-07-31 | False | True | True | False |
| SP500_L0 | 2025-10-31 | False | True | True | False |
| SP500_L0 | 2026-01-30 | True | False | False | False |
| SP500_L0 | 2026-04-30 | False | False | False | False |
| SP500_L0 | 2026-07-31 | True | True | True | True |
| momentum | 2025-06-30 | False | False | False | False |
| momentum | 2025-07-31 | False | False | False | False |
| momentum | 2025-10-31 | False | False | False | False |
| momentum | 2026-01-30 | False | False | False | False |
| momentum | 2026-04-30 | False | False | False | False |
| momentum | 2026-07-31 | False | False | False | False |

The only active conditional fit is July 31, 2026 for LambdaMART, applying to its last two scored decisions. Momentum always falls back to the mean. The raw conditional forecasts are still evaluated diagnostically across all fifteen periods; those diagnostics are not fifteen periods of deployed conditional allocation.

## Forecast accuracy on the held-out periods

Squared-error improvement = 1 − model_MSE / contemporaneous_mean_MSE. Positive values favor the conditional forecast. These are exploratory estimates from fifteen correlated market periods, without a confidence or significance claim.

| Portfolio | Target | Conditional MSE | Earlier-mean MSE | MSE improvement |
|---|---|---:|---:|---:|
| SP500_L0 | upside | 0.00384742 | 0.00501748 | 23.32% |
| SP500_L0 | downside | 0.000406373 | 0.000426656 | 4.75% |
| SP500_L0 | downside_square | 1.82718e-06 | 1.93106e-06 | 5.38% |
| momentum | upside | 0.0129108 | 0.0118331 | -9.11% |
| momentum | downside | 0.00209804 | 0.00197132 | -6.43% |
| momentum | downside_square | 6.097e-05 | 5.95367e-05 | -2.41% |

LambdaMART upside MSE improves by **23.32%**, downside by **4.75%**, and squared downside by **5.38%**. Momentum is worse on all three, approximately **−9.11% / −6.43% / −2.41%**. Average accuracy improvements can coexist with an incorrect forecast at the largest loss and do not establish useful timing.

![Portfolio payoff forecasts and observed endpoints](figures/payoff_forecasts.png)

The raw LambdaMART model forecasts a negative payoff balance at June 30, 2026, before a losing holding period. Its prior validation gate was still off. That single retrospectively correct warning does not justify overriding the frozen gate or launching an unregistered ungated strategy. The report retains both the raw forecast and the actual deployed fallback.

## The fixed economic decision rule

Choose equity exposure e from **0%, 25%, 50%, 75%, 100%**, maximizing:

`e * (forecast_upside - forecast_downside) - (5/2) * e^2 * forecast_downside_square - estimated_stock_trading_cost`

The fixed gamma of five is a hypothetical risk-aversion choice, not an inferred preference or a tuned optimum. It penalizes lower partial second moment, not maximum drawdown. Costs are estimated at the decision close from actual marked existing holdings and the new frozen Top-10 equal-within-equity target. The next execution close values the actual shares/cash/cost; it does not choose the action. Ties prefer lower estimated turnover then smaller equity exposure. The positive conditional and mean payoff balances outweigh this particular risk penalty in the actions actually selected.

Monthly sales/restoration into zero-yield cash remain the action; there are no new contributions or daily learned exits. We retain the previous daily volatility-control policy as a separate comparator, with its original rule and existing nonmember-increase restriction. No allocation rule can guarantee protection against an unanticipated overnight gap or a decline before its next allowed execution.

## Actual matched financial results, 10 bps

| Selector | Allocation rule | Cumulative return | CAGR | Max drawdown | Actual mean equity exposure |
|---|---|---:|---:|---:|---:|
| SP500_L0 | full | 46.69% | 35.83% | -19.05% | 100.00% |
| SP500_L0 | fixed50 | 22.57% | 17.66% | -9.93% | 50.48% |
| SP500_L0 | vol20 | 13.85% | 10.92% | -12.83% | 56.01% |
| SP500_L0 | stock_loss | 44.24% | 34.02% | -15.90% | 53.16% |
| SP500_L0 | payoff_mean | 46.69% | 35.83% | -19.05% | 100.00% |
| SP500_L0 | payoff_conditional | 46.69% | 35.83% | -19.05% | 100.00% |
| momentum | full | 126.08% | 91.93% | -36.75% | 100.00% |
| momentum | fixed50 | 54.99% | 41.94% | -19.47% | 50.74% |
| momentum | vol20 | 40.40% | 31.16% | -12.94% | 51.46% |
| momentum | stock_loss | 5.68% | 4.51% | -8.21% | 22.33% |
| momentum | payoff_mean | 126.08% | 91.93% | -36.75% | 100.00% |
| momentum | payoff_conditional | 126.08% | 91.93% | -36.75% | 100.00% |
| benchmark | benchmark | 23.57% | 18.43% | -9.10% | 100.00% |

`payoff_conditional` and `payoff_mean` choose **100% equity at every decision**, at every tested cost, and exactly reproduce full-equity wealth for both selectors. There are no new cash pauses/restorations, avoided losses or missed gains attributable to these payoff policies. They preserve the winners missed by the previous stock-loss-count policy, but they do not avoid the losses. Matching a control is not beating it.

The old stock-loss rule is replayed from its frozen exposure targets with fresh initial capital. It sharply reduces exposure, especially for momentum, and consequently has much lower return and drawdown here. Fixed50 and volatility20 likewise trade away return for lower risk. The full-equity and benchmark series in this table are new common-start accounting comparisons; they do not replace their original 35-period records.

![Matched fresh-start wealth and drawdowns](figures/wealth_drawdown.png)

## Inspecting the actual loss

For momentum's June 30, 2026 decision, the July 1–August 3 gross basket endpoint return is approximately **−17.52%**, with maximum adverse excursion from entry **28.85%**. The continuous original portfolio's worst loss of **36.75%** starts from an earlier June peak and crosses a monthly rebalance. These are different path measurements and must not be substituted for each other.

Before the losing July basket, the raw conditional momentum forecast has expected upside about **4.66%** and downside **2.11%**; the deployed mean forecast has about **5.04% / 1.75%**. Neither gives a sufficiently pessimistic payoff/risk balance under the registered utility rule to reduce equity. This is a missed loss, not an accounting failure or evidence that every loss was predictable.

Averaging only fifteen periods cannot establish reliable tail-event forecasts. The current result is narrower: portfolio-target alignment removes one conceptual mismatch, while conditional timing skill and drawdown protection remain unproven. No new threshold, gamma, model or best-period exception was tried after seeing the result.

## Verification, bugs found and repairs

**185 tests pass** (177 baseline plus eight tests in the new module). Tests cover target magnitudes, strict label maturity and purging, native fitting/inference, moment consistency, failed-gate fallback, payoff/cost utility choices, deterministic turnover, next-close accounting, future-price invariance, selector model namespaces and period boundary partitioning. Synthetic fixtures are software checks only; all reported financial outcomes use the supplied LSEG prices and frozen real portfolios.

Independent review verifies:

- all **70 portfolio rows** and selected-basket price paths, zero-cost returns, risk predictors, current PIT breadth and adverse excursions;
- **84 saved multi-output ridge pipelines**, earlier training hashes, scaler statistics, analytical ridge solutions, native predictions and target-pollution invariance;
- **12 prequential gates** and **240 payoff action decisions**, including actual decision-close holdings, all five utilities and next-close orders;
- all **52 complete share/cash/cost ledgers**, including four benchmark ledgers, maximum wealth error 3.55e-15, and all 2,735 frozen research hashes;
- native prediction replay error 0.0; period-return partitions multiply back to wealth without double-counting rebalance-day marks.

The first run completed financial calculations but failed native saved-model replay: identical cutoff filenames allowed momentum to overwrite 42 LambdaMART model artifacts. This was a real saving bug, corrected by selector-specific directories that reject reuse, with a regression test. The original failed run remains in `artifacts/portfolio_payoff/20261103T025831647963Z`; it is explicitly invalid for saved-model reproduction even though its original manifest said COMPLETE.

A namespaced rerun `20261103T030317516836Z` restored correct native files. Utility logging then exposed process-dependent last-bit floating-point differences from summing over an unordered stock set; summation is now explicitly sorted and permutation-tested. Final run **`artifacts/portfolio_payoff/20261103T030600862817Z`** reproduces **all 84 originally recorded model hashes, all five forecast/label/gate/comparison artifacts and all 52 daily wealth files exactly**. All240actions match; old/new utility metadata differences are below 8.89e-16. No model specification, economic rule, prediction or return changed. Evidence: rerun_equivalence.json. Previous attempts are preserved, not silently overwritten.

A reviewer-only period table initially used previous-session capital at a new period's start, double-counting the rebalance-session mark. It was corrected to pretrade entry-close capital with an explicit product-to-final-wealth assertion and regression test. All authoritative daily ledgers and headline results were already correct and remain unchanged. This repair affects diagnostic period tables only.

## Limitations and decision

**KEEP as an exploratory target-alignment test; no promotion.** The conditional LambdaMART payoff forecast is modestly more accurate against a relevant baseline on this small sample; momentum's is worse. The actual policy supplies no incremental return or drawdown reduction because the registered gate/utility combination never selects less equity. It would be misleading to advertise the +46.69% or +126.08% returns as a new model gain: those are the unchanged full-exposure paths on this shorter window.

Limitations: only35available original time observations and15held-out periods; two correlated selectors do not create independent market history; small overlapping six-period validation blocks; already-inspected market history; fixed hypothetical risk aversion/costs/zero cash yield; endpoint partial moments that do not directly forecast intramonth path extremes; uncertified provider-wide adjustment/dividend/identity conventions and incomplete external price coverage. Older exit blockers are not repaired by avoiding their dates. No total-return certification, causal explanation, live-trading result or independent confirmation is claimed.

Next justified evaluation is to preserve these forecasts and compare them on new completed, reconciled portfolio outcomes. A learned maximum-drawdown objective or a different risk constraint would be a different registered question, not a parameter change justified by these curves. More features or further gamma searches are not supported by this tiny sample. The existing volatility and fixed-exposure controls remain useful transparent risk comparators, not evidence that a learned exit policy has succeeded.

## Exact files and reproduction

Financial/model run: `artifacts/portfolio_payoff/20261103T030600862817Z`. Source, configs, all portfolio targets, warm-up exclusions, fit records, projected/raw forecasts, gate evidence, utility logs,52daily/trade ledgers and hashes are saved separately. The report folder includes forecast_metrics.csv, period_returns.csv, annual_returns.csv, drawdowns.csv, opportunities.csv, native_replays.csv, utility_checks.csv, verification.json, rerun_equivalence.json and figures. EXPERIMENT_REGISTER.csv records every cost/strategy case; REPRODUCIBILITY.json records final source/report/environment hashes and the status of every retained attempt.

```sh
.venv/bin/python -m lab.portfolio_payoff
.venv/bin/python -m lab.portfolio_payoff_review artifacts/portfolio_payoff/20261103T030600862817Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The first command creates a fresh timestamped run; pass its printed path to the reviewer for a new execution. Reviewing the completed checkpoint does not fit a ranker, fetch alternate prices or change the app default. Run commands from the existing repository root and virtual environment.
