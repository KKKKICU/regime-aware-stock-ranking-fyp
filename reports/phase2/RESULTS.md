# Phase 2 bounded ML campaign — completed exploratory evidence

## Finding

Four distinct new stock learners were executed on BOTH historical universes, with
frozen LambdaMART, simple momentum, multi-momentum and native price-index controls.
No new learner beats both momentum controls by full-window return in either market.
S&P Ridge substantially improves on frozen LambdaMART's return; that does not transfer
as an improvement over LambdaMART in Nasdaq. A simple learner is informative here;
more nonlinear capacity did not provide a demonstrated advantage in this fixed pilot.

All results use matched Nov1,2023–Oct1,2026,35 completed monthly holdings, eight original
features, equalTop10,next-close execution and actual-notional costs. All supplied history
has already been inspected. These are LSEG PriceClose/event results, not total returns,
independent confirmation, live performance or proof of beating an investable index fund.

## Financial comparisons,10bps

Return, CAGR, volatility and drawdown columns are percentages. Sharpe uses zero RF.
Gross turnover is cumulative actual stock notional divided by pretrade wealth;
total_cost is in initial-capital units, not an annual fee or direct CAGR drag.

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | beta | sum_gross_turnover | total_cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | P2_RIDGE | 165.9761 | 39.8631 | 37.9479 | -31.9827 | 1.0786 | 1.7069 | 38.1945 | 0.0619 |
| sp500 | P2_LOGIT | 94.2903 | 25.5818 | 33.1877 | -29.9127 | 0.8553 | 1.5996 | 41.2034 | 0.0586 |
| sp500 | P2_RF | 72.0778 | 20.4602 | 33.3139 | -32.7178 | 0.7278 | 1.3951 | 30.4029 | 0.0400 |
| sp500 | P2_MLP | 81.7699 | 22.7454 | 32.4471 | -33.1583 | 0.7973 | 1.2805 | 42.6871 | 0.0611 |
| sp500 | momentum | 273.8005 | 57.1778 | 42.3542 | -36.7501 | 1.2862 | 1.9046 | 22.9879 | 0.0383 |
| sp500 | multi_momentum | 221.1873 | 49.2096 | 36.0678 | -40.7787 | 1.2965 | 1.4067 | 50.2353 | 0.0838 |
| sp500 | frozen_L0 | 94.8762 | 25.7115 | 36.9738 | -33.4985 | 0.8066 | 1.6674 | 42.4725 | 0.0556 |
| sp500 | benchmark | 80.7231 | 22.5025 | 15.0185 | -18.9022 | 1.4337 | 1.0000 | 0.9990 | 0.0010 |
| ndx | P2_RIDGE | 157.4404 | 38.3072 | 43.3349 | -40.9954 | 0.9687 | 1.7104 | 34.9625 | 0.0491 |
| ndx | P2_LOGIT | 108.3161 | 28.6200 | 38.6545 | -38.4742 | 0.8476 | 1.5475 | 33.4134 | 0.0433 |
| ndx | P2_RF | 106.4800 | 28.2301 | 41.0970 | -41.8736 | 0.8126 | 1.6042 | 37.0732 | 0.0452 |
| ndx | P2_MLP | 56.0552 | 16.4894 | 36.4427 | -42.5227 | 0.6028 | 1.4056 | 48.1905 | 0.0549 |
| ndx | momentum | 256.8981 | 54.7032 | 43.4450 | -39.1749 | 1.2275 | 1.6933 | 20.4259 | 0.0359 |
| ndx | multi_momentum | 255.2520 | 54.4581 | 38.9769 | -41.4533 | 1.3165 | 1.4364 | 36.7834 | 0.0650 |
| ndx | frozen_L0 | 168.8903 | 40.3867 | 40.9654 | -40.7768 | 1.0374 | 1.6515 | 43.9221 | 0.0611 |
| ndx | benchmark | 107.7824 | 28.5069 | 20.5517 | -22.9315 | 1.3294 | 1.0000 | 0.9990 | 0.0010 |

Simple momentum has the largest cumulative return in both markets on this window.
Multi-momentum's earlier two-year advantage is not a general dominance claim: it trails
simple momentum on both new35-period return comparisons, while its volatility/Sharpe
tradeoff differs. Both momentum controls have substantial drawdown and concentrated
profits. The price benchmarks have higher zero-RF Sharpe than any new learner.

Among NEW learners Ridge has the highest return in both markets. Among all learned
controls/candidates, Ridge leads S&P return while frozen LambdaMART leads Nasdaq.
There is no universal best portfolio: the index has much smaller risk; momentum leads
return; neither ranking quality nor return alone determines superiority. No default
is replaced and no ensemble is selected from this table.

## Ranking quality, separate from portfolio utility

| market | strategy | rank_ic | ndcg10 | exponential_ndcg10 | selected_mean_relative_return | unknown |
| --- | --- | --- | --- | --- | --- | --- |
| sp500 | P2_LOGIT | 0.0096 | 0.5143 | 0.4129 | 0.0056 | 16 |
| sp500 | P2_MLP | -0.0078 | 0.5193 | 0.4281 | 0.0039 | 16 |
| sp500 | P2_RF | 0.0013 | 0.4962 | 0.4135 | 0.0030 | 16 |
| sp500 | P2_RIDGE | 0.0164 | 0.5350 | 0.4485 | 0.0151 | 16 |
| sp500 | frozen_L0 | 0.0326 | 0.5027 | 0.4141 | 0.0061 | 16 |
| sp500 | momentum | 0.0337 | 0.5870 | 0.5021 | 0.0267 | 16 |
| sp500 | multi_momentum | 0.0280 | 0.5552 | 0.4500 | 0.0219 | 16 |
| ndx | P2_LOGIT | 0.0219 | 0.5266 | 0.3863 | 0.0084 | 5 |
| ndx | P2_MLP | 0.0032 | 0.4700 | 0.3530 | 0.0009 | 5 |
| ndx | P2_RF | -0.0014 | 0.4988 | 0.3940 | 0.0093 | 5 |
| ndx | P2_RIDGE | 0.0160 | 0.5349 | 0.4251 | 0.0160 | 5 |
| ndx | frozen_L0 | 0.0187 | 0.5305 | 0.4226 | 0.0174 | 5 |
| ndx | momentum | 0.0427 | 0.5703 | 0.4667 | 0.0254 | 5 |
| ndx | multi_momentum | 0.0470 | 0.5552 | 0.4408 | 0.0258 | 5 |

NDCG uses common FIVE evaluation grades for every learner, including the frozen
ten-training-grade control. Both gains are disclosed. Top-selected return uses the
actual chosen ten before omitting unavailable outcomes; unknown outcomes never cause
replacement by the eleventh stock. Diagnostics conditional on known outcomes remain
susceptible to missing-outcome bias. Stock scores from the classifier estimate a
SPX-outperformance ordering, not a certified probability of beating NDX.

The best observed ranker depends on metric. Simple momentum leads top-focused NDCG
among this campaign; broad RankIC can favor multi-momentum. S&P Ridge's economic
improvement over LambdaMART does not coincide with a higher broad RankIC. This is
evidence against treating a single ranking metric as equivalent to portfolio wealth.

## Forecast target evidence

Positive improvement favors the learner; values are fractions,not percentages.
Monthly means give each cohort equal evaluation weight. Classification AUC is the
mean within-month AUC. These do not certify calibrated probabilities.

| market | strategy | metric | value | mean_auc |
| --- | --- | --- | --- | --- |
| ndx | P2_LOGIT | Brier improvement vs earlier prior | -0.0008 | 0.5053 |
| ndx | P2_MLP | MSE improvement vs earlier mean | -0.0085 | unavailable |
| ndx | P2_RF | MSE improvement vs earlier mean | -0.0019 | unavailable |
| ndx | P2_RIDGE | MSE improvement vs earlier mean | 0.0004 | unavailable |
| sp500 | P2_LOGIT | Brier improvement vs earlier prior | 0.0011 | 0.5154 |
| sp500 | P2_MLP | MSE improvement vs earlier mean | 0.0007 | unavailable |
| sp500 | P2_RF | MSE improvement vs earlier mean | 0.0011 | unavailable |
| sp500 | P2_RIDGE | MSE improvement vs earlier mean | 0.0016 | unavailable |

The prior comparison is the training-only weighted mean or class prevalence at the
actual quarterly fit. Validation and in-sample diagnostics are separately saved in
fit_diagnostics.csv; outer financial outcomes never select configurations. Logistic
ignores payoff size, so correct winner probabilities need not maximize profits.
Ridge/RF/MLP share a continuous target; logistic changes target and loss and cannot
isolate architecture alone.

## Generalization, momentum and complementary information

See annual_returns.csv for complete2024/25 and partial2023/26 segments, period_returns.csv
for all35 holdings, and paired_uncertainty.csv for paired six-month circular-block
bootstrap intervals (1000draws,seed42). These are descriptive, correlated, inspected
samples; no multiple-testing correction or independent statistical discovery is claimed.
There are35 market months per universe,not independent trials equal to the stock rows.

Selection overlap, rank correlations and observed model-only/control-only returns are
saved in selection_differences.csv. Distinct selections show complementarity of holdings,
not incremental investment skill. Exposure_diagnostics gives daily correlation and beta
relative to momentum; its residual mean is descriptive,not causal alpha or an executed
risk-matched portfolio. No newly optimized combination or exposure strategy was tested.

Ridge overlaps simple momentum by only1.46/10 names in S&P and4.17/10 in Nasdaq;
its daily return correlations with momentum are0.734 and0.908 respectively. Model-only
stocks have lower observed subsequent mean relative returns than momentum-only stocks
in both markets. These descriptive comparisons retain negative cases.
S&P Ridge beta toSPX is1.71 versus frozen LambdaMART1.67; volatility is37.95% versus
36.97%. Its improvement is not a pure constant-risk architecture effect. Its lower
realized drawdown and higher Sharpe are useful observations,not independently proven
protection. Nasdaq Ridge has higher volatility and slightly worse drawdown than L0.

Ridge-minus-momentum mean monthly return differences are-1.20percentage points in S&P
and-0.99 in Nasdaq. Six-month block intervals are approximately[-3.51,+0.79] and
[-2.42,+0.66]percentage points. Both include zero; this small sample cannot resolve a
precise expected-return difference or demonstrate incremental skill.

## Calendar variation and concentration

2023 coversNov–Dec and2026 endsOct1; partial years are NOT annualized here.

| market | strategy | year | net_return |
| --- | --- | --- | --- |
| sp500 | P2_RIDGE | 2023 | 0.3073 |
| sp500 | P2_RIDGE | 2024 | 0.0796 |
| sp500 | P2_RIDGE | 2025 | 0.2722 |
| sp500 | P2_RIDGE | 2026 | 0.4812 |
| sp500 | frozen_L0 | 2023 | 0.3879 |
| sp500 | frozen_L0 | 2024 | -0.1670 |
| sp500 | frozen_L0 | 2025 | 0.1898 |
| sp500 | frozen_L0 | 2026 | 0.4167 |
| sp500 | momentum | 2023 | 0.2043 |
| sp500 | momentum | 2024 | 0.2453 |
| sp500 | momentum | 2025 | 0.2633 |
| sp500 | momentum | 2026 | 0.9729 |
| sp500 | multi_momentum | 2023 | 0.1669 |
| sp500 | multi_momentum | 2024 | 0.2413 |
| sp500 | multi_momentum | 2025 | 0.2815 |
| sp500 | multi_momentum | 2026 | 0.7304 |
| ndx | P2_RIDGE | 2023 | 0.2723 |
| ndx | P2_RIDGE | 2024 | -0.0990 |
| ndx | P2_RIDGE | 2025 | 0.3928 |
| ndx | P2_RIDGE | 2026 | 0.6125 |
| ndx | frozen_L0 | 2023 | 0.1958 |
| ndx | frozen_L0 | 2024 | 0.0269 |
| ndx | frozen_L0 | 2025 | 0.1852 |
| ndx | frozen_L0 | 2026 | 0.8476 |
| ndx | momentum | 2023 | 0.2141 |
| ndx | momentum | 2024 | 0.2873 |
| ndx | momentum | 2025 | 0.1958 |
| ndx | momentum | 2026 | 0.9095 |
| ndx | multi_momentum | 2023 | 0.1878 |
| ndx | multi_momentum | 2024 | 0.1958 |
| ndx | multi_momentum | 2025 | 0.3621 |
| ndx | multi_momentum | 2026 | 0.8362 |

Ridge's complete2024 return is+7.96% in S&P versus L0-16.70%,but Nasdaq Ridge loses9.90%
while L0 gains2.69%. The benefit does not transfer uniformly across universes or years.
Strong2026 segments lift most full-period returns; no stable annual rate follows.

| market | strategy | positive_profit_share | net_gain_share | names |
| --- | --- | --- | --- | --- |
| sp500 | P2_LOGIT | 0.3052 | 0.6115 | SMCI.OQ;AMD.OQ;CNC.N;TER.OQ;MU.OQ |
| sp500 | P2_MLP | 0.2968 | 0.6340 | ALB.N;AMD.OQ;CNC.N;TSLA.OQ;TER.OQ |
| sp500 | P2_RF | 0.3732 | 0.8945 | MU.OQ;AMD.OQ;CNC.N;SNDK.OQ;SMCI.OQ |
| sp500 | P2_RIDGE | 0.3215 | 0.5366 | SNDK.OQ;CNC.N;TER.OQ;WDC.OQ;AMD.OQ |
| sp500 | frozen_L0 | 0.3335 | 0.6295 | SMCI.OQ;AMD.OQ;MU.OQ;MCHP.OQ;KLAC.OQ |
| sp500 | momentum | 0.4739 | 0.6196 | MU.OQ;SNDK.OQ;STX.OQ;WDC.OQ;PLTR.OQ |
| sp500 | multi_momentum | 0.4254 | 0.6123 | STX.OQ;SNDK.OQ;MU.OQ;PLTR.OQ;WDC.OQ |
| ndx | P2_LOGIT | 0.4549 | 0.6775 | AMD.OQ;AMAT.OQ;MU.OQ;LRCX.OQ;SNDK.OQ |
| ndx | P2_MLP | 0.4409 | 1.2637 | INTC.OQ;STX.OQ;AMD.OQ;APP.OQ;WDC.OQ |
| ndx | P2_RF | 0.5025 | 0.9096 | MU.OQ;STX.OQ;WDC.OQ;MRVL.OQ;APP.OQ |
| ndx | P2_RIDGE | 0.4730 | 0.6950 | MU.OQ;LRCX.OQ;WDC.OQ;AMD.OQ;STX.OQ |
| ndx | frozen_L0 | 0.4324 | 0.6649 | MU.OQ;MRVL.OQ;SNDK.OQ;AMD.OQ;INTC.OQ |
| ndx | momentum | 0.4881 | 0.6297 | MU.OQ;INTC.OQ;STX.OQ;LRCX.OQ;WDC.OQ |
| ndx | multi_momentum | 0.4202 | 0.5630 | MU.OQ;STX.OQ;MRVL.OQ;AMD.OQ;WDC.OQ |

S&P Ridge top1/5/10 explain15.05%/53.66%/84.32% of net gain; Nasdaq23.32%/69.50%/99.26%.
Those profits remain concentrated. Full top1/5/10 tables include all strategies.

Top1/5/10 contributions, positive-profit and net-gain denominators are separate in
concentration.csv. Net-gain shares above100% mean losses/costs offset winners; they are
not portfolio weights. Calendar and contributor tables should accompany any headline
return. Current evidence does not justify claiming stable complementary alpha.

## Feature and family assessment

Earlier-only feature correlation matrices and feature_evidence.csv show redundancy and
fitted use of the same eight inputs. Linear values are effects per training input SD
(return units or log odds); forest values are impurity importances, not causal effects.
MLP has no fabricated SHAP/feature-importance explanation; its native weights, loss
curves and analytical forward replay are preserved.

Existing ElasticNet,ExtraTrees,boosted regression,pairwise ranking,state features,
clustering,relative representations and allocation experiments were reviewed rather
than renamed and repeated. Earlier EN results are not spliced into this35-period table.
Six-candidates results provide a matched Nasdaq ExtraTrees/robust-boosting comparator;
different settings do not support a causal family-wide ranking. Existing full_timeline
and sp500_transfer reports retain all original models and outcomes.

The small MLP is one fixed100epoch experiment. Every MLP fit reaches the budget with a
convergence warning; it is executable but not proven converged or a rejection of neural
networks generally. It was not retuned. Forest nonlinearity also fails to improve on
Ridge here; more capacity is not evidence of more useful information.

RandomForest mean in-sample versus earlier-validation RankIC is0.096/0.006 in S&P and
0.150/0.034 in Nasdaq; outer RankIC is approximately0.001/-0.001. This is consistent
with weak generalization,although periods differ and no causal diagnosis follows from
the gap alone. S&P MLP training/validation RankIC0.061/-0.027 similarly warns against
inferring useful learning from training performance. Ridge's outer MSE advantage over
its earlier mean is only0.16% S&P/0.04% Nasdaq; logistic monthly AUC is0.515/0.505.
Strong price-path compounding coexists with weak forecast accuracy. Feature diversity,
noise and target-to-portfolio mismatch remain plausible bottlenecks; this campaign
cannot uniquely identify their causal shares.

## Resources and executed model inventory

| market | strategy | fits | fit_seconds | warning_fits | max_process_rss_MB |
| --- | --- | --- | --- | --- | --- |
| sp500 | P2_RIDGE | 16 | 10.0483 | 0 | 274.0469 |
| sp500 | P2_LOGIT | 16 | 9.7768 | 0 | 391.8281 |
| sp500 | P2_RF | 16 | 135.4202 | 0 | 391.8281 |
| sp500 | P2_MLP | 16 | 56.4339 | 16 | 391.8281 |
| ndx | P2_RIDGE | 16 | 1.7770 | 0 | 391.8281 |
| ndx | P2_LOGIT | 16 | 1.8570 | 0 | 391.8281 |
| ndx | P2_RF | 16 | 27.3341 | 0 | 391.8281 |
| ndx | P2_MLP | 16 | 11.8085 | 16 | 391.8281 |

There are four new definitions,eight market/learner cases and128 temporal fitted models,
not128 independently searched strategies. Peak RSS is cumulative process maximum on
macOS,not incremental model memory. No packages,GPU,news API or new source substituted.

## Verification and repair record

{
  "run": "artifacts/phase2/20261108T123253044687Z",
  "native_replays": 128,
  "complete_ledgers": 64,
  "reconciled_prefixes": 0,
  "actual_selection_checks": 1960,
  "frozen_files_verified": 1450,
  "artifact_hashes_verified": 502,
  "max_score_error": 2.7755575615628914e-17,
  "max_wealth_error": 7.993605777301127e-15,
  "frozen_control_checks": 24
}

The full suite passes191tests (185baseline+sixnew). All new models reload; training
hashes, weighted scalers and label boundaries replay. Independent Ridge equations,
logistic dot products,ordered forest averaging and MLP forward passes reproduce native
scores. Actual Top10/member/equal-weight selections and all complete share/cash/event/
cost ledgers reconcile. Frozen LambdaMART,momentum and benchmark paths match prior
artifacts at every cost. All earlier research files checked by the run remain unchanged.

First review failed an overly strict bitwise native-forest prediction comparison:
parallel tree summation varied by at most2.78e-17 on repeated identical input. The
review now checks EXACT transformed-input equality and EXACT ordered analytical
prediction equality under target pollution,alongside tight native replay tolerance.
The failed trace is retained as review_attempt1_float_order.log. No model,score,
portfolio result or trading assumption was changed or retrained for this repair.
The second review incorrectly expected only one benchmark ledger record; the engine
records35 scheduled dates with zero later notionals. Corrected that review assumption
and explicitly verified all later benchmark notionals are zero. Trace preserved as
review_attempt2_benchmark_records.log. No economic repair was required.

## Limitations, decisions and supported follow-up

KEEP all four as useful exploratory comparators; no promotion. Ridge is the strongest
new return comparator and deserves frozen tracking,not a historical parameter search.
No candidate establishes durable superiority over both momentum controls. Independent
confirmation is missing. Existing identity,dividend,share-unit,membership gaps and
nonrandom unavailable labels remain; a completed selected path does not resolve older
SBNY/FRC/SIVB/AZN/ESRX cases or certify every newly selected price externally.

No StageD follow-up model is launched: this pilot supports simpler conditional mapping
as a comparator and exposes instability across markets,not a specific new configuration
whose independent benefit can presently be tested. New reconciled completed outcomes
for these frozen definitions are the strongest next evidence. Additional release-aware
features or a different portfolio-risk objective would be separately registered research,
not an automatic response to weaker returns. Approved LambdaMART remains central.

## Reproduction

From the repository root, with the existing environment and supplied files:

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 .venv/bin/python -m lab.phase2 run
.venv/bin/python -m lab.phase2 review RUN_PATH
.venv/bin/python -m lab.phase2_report RUN_PATH
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

Use the runner's printed new path for a new execution. Completed checkpoint: `artifacts/phase2/20261108T123253044687Z`.
Review/report do not train models. MPLCONFIGDIR may be set to a writable temporary
directory if macOS font-cache warnings occur. Registration precedes fitting and records
configurations,plan/source hashes,parent commit and installed versions. Final review,
report/source hashes and logs are indexed by REPRODUCIBILITY.json.

Official API references and the reasons for candidate deferrals are in RESEARCH_ASSESSMENT.md.
The documentation supports implementation choices; it is not empirical performance evidence.
