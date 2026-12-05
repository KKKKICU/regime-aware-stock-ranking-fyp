# Learned downside and individual-feature investigation

**LEARNED-DOWNSIDE-1 completed.** The user-authorized experiment fits real loss forecasts on earlier LSEG point-in-time S&P observations and executes monthly sales/restoration into cash under one predeclared policy. LambdaMART, momentum selections, their feature formulas and all earlier portfolios remain frozen. No final-return tuning, new seeds, hand-picked market periods or manufactured prices were used.

**Main finding:** some stock features discriminate subsequent severe individual-stock losses, but that does not translate into a successful portfolio-timing rule. The stock-only forecast provides modest probability-score improvement; the market-augmented forecast does not improve the full outer sample. The tested cash rule is too restrictive for these selection streams, misses profitable periods, and loses to its earlier-data fixed-exposure control. No automatic promotion or switch to an individual feature follows.

## What similar maximum drawdowns do and do not tell us

Original LambdaMART maximum drawdown is 33.50%, versus momentum's 36.75%. They are not the same event. LambdaMART's peak January 2, 2024 to trough April 8, 2025 loses 33.50%, while momentum gains 2.80% over those same endpoints. Momentum's June 22–July 29, 2026 drawdown loses 36.75%, while LambdaMART loses 11.08%. Daily return correlation is approximately 0.640; 225 days are negative for both, compared with 349 negative LambdaMART days and 312 negative momentum days. These counts describe co-movement, not causal attribution.

Maximum drawdown is one extremum of a wealth path. Similar extrema do not prove identical losses, that all risk features are useless, or that their objective was implemented incorrectly. The current LambdaMART optimizes relative NDCG ranking on graded next-period excess-return outcomes; it has no maximum-drawdown loss or exposure constraint. A risk feature can identify cross-sectional differences or rebound candidates without imposing a portfolio risk cap. It learns interactions, not a manual sum of the best standalone features. [XGBoost ranking documentation](https://xgboost.readthedocs.io/en/release_3.2.0/tutorials/learning_to_rank.html)

## What was learned, and what was kept fixed

Label: the stock's absolute PriceClose return from next-session execution close to the following monthly execution close is below −10%. This is an endpoint stock-loss event, not a portfolio-crash probability or intramonth drawdown target. Unknown outcomes remain unknown. All 63,409 observed labels were independently reconstructed from endpoints; 108 unknown labels are retained.

H0 uses the original eight features. H1 adds exactly four observable state inputs: SPX trailing 63-session return, 63-return annual volatility, worst 253-close drawdown magnitude, and current-PIT-member breadth above its trailing 200-close average. Breadth uses only members with complete observed history; denominator and missing coverage are saved. It does not use future members or interpolate prices.

All forecast models are the existing C6-style month-weighted StandardScaler and regularized logistic regression (C=1, lbfgs, l1_ratio=0, max_iter=2000, seed42, no class balancing). Eight additional one-feature logistic models are diagnostic controls; none is eligible to become the allocation model. There are **160 fitted artifacts**: 16 temporal fits per input set (four earlier-validation and twelve outer-quarterly fits) across ten input sets. These are not 160 tuned portfolio strategies. Only two joint heads can enter the predeclared annual gate.

Annual decisions use at least 60 purged training cohorts and 12 mature validation cohorts. Validation heads fit only outcomes ending before the validation start; deployed quarterly models fit only outcomes ending strictly before their cutoff. Earlier validation is recorded before outer fitting. Scalers, coefficients, priors and training fingerprints are saved. Overlapping annual validation windows and stocks sharing a month are not independent market observations.

## Individual features: useful for which objective?

Matched outer sample: 35 monthly cohorts, November 2023–October 2026 holdings. AUC is pooled stock-loss discrimination, not trading accuracy; 0.5 is the no-discrimination reference. Brier improvement compares against the same fit's month-weighted training stock-loss prior; this unconditional benchmark is weaker than a strategy-specific historical risk forecast. Values are descriptive and not multiple-testing-adjusted proof of superiority.

| Forecast inputs | Loss AUC | Brier score (lower better) | Brier improvement over training prior |
|---|---:|---:|---:|
| single_idio126 | 0.680 | 0.07451 | 2.07% |
| single_drawdown252 | 0.618 | 0.07508 | 1.33% |
| single_vol63 | 0.653 | 0.07517 | 1.20% |
| H0 | 0.615 | 0.07527 | 1.07% |
| single_downside63 | 0.637 | 0.07530 | 1.03% |
| single_beta126 | 0.567 | 0.07572 | 0.48% |
| single_mom12_1 | 0.507 | 0.07619 | -0.13% |
| single_mom1 | 0.493 | 0.07622 | -0.18% |
| single_mom6 | 0.498 | 0.07630 | -0.28% |
| H1 | 0.590 | 0.07712 | -1.36% |

Idiosyncratic volatility alone has AUC 0.680 and about 2.07% Brier improvement, versus H0 AUC 0.615 and 1.07% improvement. H1 has AUC 0.590 and **negative** Brier improvement (−1.36%). More inputs did not automatically improve this simple classifier. This does not establish that deleting features from LambdaMART would improve its different ranking objective, nor authorize selecting idiosyncratic volatility from the inspected outer period.

Momentum features have almost no standalone discrimination for this particular −10% stock-loss event. That does not contradict momentum's high portfolio returns: choosing winners and predicting severe losses are different tasks. A strategy may tolerate some sizeable losers while a few winners supply most of its profit.

The feature definitions are preserved: mom1 is the last approximately one-month return; mom6 the six-month return; mom12_1 the approximately twelve-month return skipping the latest month; vol63 annualized recent return standard deviation; downside63 annualized root-mean-square negative return component; drawdown252 the positive magnitude of the worst trailing drawdown; beta126 the trailing market slope; idio126 the trailing market-residual volatility. High past drawdown is not a forecast price ceiling or proof of future decline.

## Do metrics behave differently across periods?

Yes, descriptively. The new S&P audit and the already-completed Nasdaq diagnostics both show changing signs and modest, unstable average signal-return correlations. The old work is preserved in reports/diagnostics/signal_effectiveness.md and the historical family-A entries in reports/experiments/EXPERIMENT_REGISTER.csv. This run adds S&P one-feature out-of-sample loss forecasts, not another high/low portfolio sweep.

In the current outer S&P sample, mom12_1 mean within-month Rank IC is +0.044 in the 29 positive-market-trend months and −0.017 in the six negative-trend months. vol63 is about +0.008 versus +0.247. These states use only the contemporaneous trailing SPX trend sign. Six negative months are far too few to infer a reliable switching policy; stock counts do not create extra independent regimes. Broad return dispersion and rebounds can reward risky names after market declines.

Across all 35 months, vol63 has positive association both with future return rank (mean IC about +0.049) and with the severe-loss label (mean rank association about +0.143). Idiosyncratic volatility similarly has weakly positive return IC (+0.021) and positive loss association (+0.155). Higher upside opportunity and higher loss risk can coexist. These are marginal associations, not demonstrated causes or independent feature effects.

`single_feature_year_ranks.csv` reports all eight standalone models' earlier-validation and outer Brier ranks by year. No final-year winner feeds a switching rule. `feature_monthly.csv`, `feature_periods.csv` and the figure show full histories, including weak and negative periods. The rolling IC figure is plotted at the outcome-availability date, not backdated as though the return was known at its original selection date. A future signal-switching experiment would require a rule selected on earlier validation and strictly matured signal histories, rather than retrospectively assigning each feature its best period.

![Individual signals over time](figures/feature_time.png)

## Does stock-loss discrimination predict portfolio deterioration?

Not reliably here. H0's mean selected-stock probability versus the realized fraction of severe selected-stock losses has monthly correlation approximately **−0.215 for LambdaMART** and **+0.066 for momentum** across only 35 outer months. H1's corresponding correlations are about −0.068 and +0.308. These are uncertain descriptive associations, not calibrated portfolio-loss probabilities, and do not override earlier gates.

An average of stock probabilities estimates the expected fraction of severe stock losers. It does not predict portfolio return magnitude, the gains of other holdings, correlations of losses, or the path maximum drawdown. A classifier can correctly flag risky stocks that still sit in a profitable basket. This target-to-decision mismatch is central to the poor cash-allocation result.

## Actual allocation experiment and controls

User clarification permits selling existing holdings into cash and restoring later in this simulation; there is no recurring-contribution model. We retain monthly decisions for this first learned test. No daily learned-action claim is made.

The fixed mapping is equity_fraction = clip(2 − mean_selected_probability / fitted_training_loss_prior, 0, 1). At or below baseline risk it maintains full equity; between one and two times that prior it reduces exposure continuously; at or above twice baseline it pauses equity; lower later risk restores it. It is a **learned forecast plus a prespecified rule**, not an end-to-end learned optimal allocation policy. The mapping itself was not tuned to the observed returns.

An annual strategy-specific activation gate requires selected-stock validation coverage, sufficient positive/negative examples, Brier improvement and nonworse log loss against the training prior. H1 can replace H0 only with better selected-stock Brier AND log loss and a passing gate. Otherwise H0 or full-exposure fallback applies. The comparator uses the selected policy's mean target exposure in earlier validation, fixed for the next outer year; it never matches final-test exposure retrospectively.

| Selector | Year | Earlier-selected head | Earlier-fixed equity target |
|---|---:|---|---:|
| SP500_L0 | 2023 | H0 | 15.88% |
| SP500_L0 | 2024 | H0 | 18.41% |
| SP500_L0 | 2025 | H1 | 0.00% |
| SP500_L0 | 2026 | None: full-exposure fallback | 100.00% |
| momentum | 2023 | H0 | 88.93% |
| momentum | 2024 | None: full-exposure fallback | 100.00% |
| momentum | 2025 | H0 | 52.89% |
| momentum | 2026 | H0 | 47.42% |

At 10 bps, over the same November 1, 2023–October 1, 2026 interval:

| Frozen selector | Allocation | Cumulative | CAGR | Max drawdown | Mean equity exposure |
|---|---|---:|---:|---:|---:|
| SP500_L0 | learned | 37.08% | 11.42% | -16.82% | 24.59% |
| SP500_L0 | earlier_fixed | 48.03% | 14.40% | -15.90% | 30.71% |
| momentum | learned | 70.29% | 20.03% | -24.51% | 55.90% |
| momentum | earlier_fixed | 149.69% | 36.86% | -24.51% | 71.23% |

The learned rule loses to its earlier-fixed control for both streams. Its gains must not be interpreted as forecasting success. LambdaMART is fully cash for 26 of the 35 holding periods and restores full exposure under the failed-gate fallback in 2026; momentum is fully cash for eight. Mean monthly target exposures are about 24.52% and 55.71% respectively; actual drifted exposures are in comparison.csv. Both sides of every purchase/sale incur the original traded-notional costs. Cash earns zero.

Prior controls remain unchanged: LambdaMART original +94.88% cumulative/−33.50% maximum drawdown, fixed50 +43.69%/−17.97%, volatility20 +35.46%/−18.99%; momentum original +273.80%/−36.75%, fixed50 +103.28%/−19.47%, volatility20 +109.73%/−19.37%. SPX price +80.72%/−18.90%. The learned overlay does not dominate these alternatives.

Calendar-year values include the capital/holdings state inherited from the preceding year. For example, the learned LambdaMART 2026 calendar return differs from the original portfolio even after fallback because it starts the first execution session in cash and then incurs a real restoration trade. This is not a rewritten original return. No year-end capital reset or terminal liquidation is used.

![Learned exposure against existing controls](figures/wealth_exposure.png)

## Losses avoided versus recoveries missed

The learned LambdaMART rule reduces exposure before 14 of 18 negative full-equity holding periods, but also before 13 profitable periods. Momentum reduces before six of ten negative periods and **17 profitable periods**. Cash exit/restoration counts and every interval are in cash_opportunities.csv; there are two upward exposure transitions for LambdaMART and nine for momentum.

The gross per-period counterfactual sums show approximately 50.92 percentage points of avoided negative-period exposure versus 96.30 points of forgone positive-period exposure for LambdaMART; momentum 30.74 versus 124.29 points. These are sums of period-return opportunity differences, **not compounded wealth attribution**, and exclude transaction costs. The full share/cash ledgers provide the actual net financial outcome. The asymmetry demonstrates why avoiding some losses is not enough if the strategy also misses large gains and recoveries.

## Validation and limitations

**177 tests pass**, including six new regressions for absolute versus relative labels, unknown outcomes, current-membership breadth, future-price invariance, bounded pause/restoration rules, failed-gate fallback, market-head selection and strict training cutoff. Independent review replays all **160 saved logistic models** and their training hashes/scalers/priors, all **128 state/breadth dates**, **8 annual gates**, **140 monthly allocation records**, and **16 complete cost ledgers**. Prediction replay error 0.0; maximum wealth reconciliation error 5.77e-15; **2,507 frozen research files unchanged**. The review independently checks raw price labels and native inference invariance to target pollution.

One reviewer-only check initially compared identical selected identities with a different dataframe column order. The check was corrected to compare aligned columns and the full reviewer rerun; the failed trace is preserved. No model, forecast, gate, selection or financial result changed. There was no fitting or portfolio-accounting failure.

Unresolved: incomplete independent historical price coverage, uncertified provider-wide dividend/action/identity conventions, missing labels, older bank-exit blockers, shared market exposure between universes, short and already-inspected histories, weak unconditional-prior probability baseline, and a target/mapping that does not estimate portfolio expected payoff. Small state/validation samples, overlapping horizons and multiple diagnostics preclude broad significance claims. Unknown labels may be concentrated in troubled or exited securities, so omitting them from supervised scoring can understate precisely the tail risk being investigated. They are never converted into non-losses, and both joint heads use the same observed subset. Stock observations within a month are not independent market regimes. No causal explanation or reliable future-performance claim is made.

## Decision and next justified action

**Keep as negative/mixed evidence; do not promote or stack the apparent best features.** The user's suggestion is worth investigating and has now produced a concrete distinction: some metrics identify individual downside better, yet the original return-ranking objective and portfolio cash decision require different evidence. Similar maximum drawdowns alone cannot choose which features to retain.

The justified next modelling question is portfolio-target alignment: can earlier out-of-sample portfolio observations forecast both downside and missed upside well enough to improve allocation? That requires genuinely chronological portfolio-level examples, an appropriately strong conditional baseline and adequate independent time periods. Do not simply tune the probability multiplier or select idio126 because it wins this inspected table. The current diagnostic models and frozen alternatives can be evaluated on new completed outcomes; a later portfolio-target experiment must be separately registered. Daily monitoring and news enrichment remain separate from this monthly test.

## Artifacts and reproduction

Run `artifacts/learned_downside/20261103T014217276267Z` contains the processed state/label panel, 160 model files, native fit records, all validation and outer predictions, gates, allocations, source/config snapshots, full trade/wealth ledgers and hashes. Original controls remain in their original directories. Separate study register: EXPERIMENT_REGISTER.csv. Full source/report/environment hashes: REPRODUCIBILITY.json.

```sh
.venv/bin/python -m lab.learned_downside
.venv/bin/python -m lab.learned_downside_review artifacts/learned_downside/20261103T014217276267Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The runner creates a new timestamped execution; use its printed path with the reviewer for a fresh run. Reviewing the saved checkpoint does not train or fetch data. The Streamlit default is unchanged. This report is a frozen interpretation of the registered run; the reviewer regenerates its numerical tables and figures.
