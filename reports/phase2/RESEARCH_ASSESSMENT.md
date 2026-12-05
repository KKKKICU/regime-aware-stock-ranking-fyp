# Phase 2 evidence assessment — 2026-11-08

Reviewed PROJECT_STATUS, the80-entry register and FINAL_EXPERIMENTAL_INSIGHTS,
full_timeline,sp500_transfer,six_candidates,diagnostics/performance_gap_decomposition,
the existing research/feature/accounting/allocation modules and Git ea52632.
This campaign follows the two user-supplied Phase2/integrity documents. It does not
claim that the old80-entry matrix represents80stocks or80independent model families.

## What is already answered and is not repeated

ElasticNet fixed/adaptive,ExtraTrees,robust XGBoost regression,linear/exponential
ranking gain,pairwise objectives,grade resolution,nested stopping,relative features,
feature-family subsets,query recency,regularization,market state/interactions,
momentum initialization,postfit rank blends,correction gates,clustering descriptions,
portfolio-size/schedule/weight changes,volatility and learned-loss allocation all have
executed evidence. Their negative findings are retained. The new RandomForest is a
bootstrap/random-feature comparison,not a renamed ExtraTrees rerun. New Ridge predicts
individual stock returns,not portfolio payoff. New logistic predicts SPX outperformance,
not stock loss below-10%. Only the smallMLP introduces a new neural family.

## Inputs, objective and interpretation

The four learners share exactly eight numerical predictors,monthly cohorts and equal
month training weights. Ridge/RF/MLP share the identical continuous target. The logistic
comparison deliberately changes target as well as loss: it cannot isolate architecture
alone. Probability of beating SPX is not probability of beating NDX, nor a calibrated
investment-confidence score. Benchmark subtraction leaves continuous within-month
ordering invariant; changing the benchmark changes the binary outperformance target.

Feature diversity is limited: three momentum measures and five risk measures. Existing
EDA already includes feature correlations,IC,SHAP/interactions and distribution shifts.
Neither correlation nor tree importance establishes causal effects or feature value.
Price history makes return and risk features available; it does not supply release-aware
fundamentals or systematic historical news. Adding them without dates would be leakage.

The original relative ranking loss cannot impose a portfolio drawdown limit. The
stock-loss and portfolio-payoff experiments already demonstrate that target accuracy,
allocation actions and realized utility are separate. Allocation is frozen out of this
stock-selection pilot. Lower full-equity drawdown may still reflect different beta or
concentration rather than successful market timing.

## Validation boundary

All current completed historical outcomes are inspected. Earlier validation is
chronologically out-of-sample to each fitted model, but the research process has used
this history repeatedly. No new untouched confirmation is created by another split.
Independent evidence needs new completed prices, membership, executable economic exits
and frozen dated predictions; longer modelling history additionally needs enough earlier
verified membership/features for the registered warmup.

Missing labels remain NaN,including troubled exits; conditional diagnostics can be
biased by nonrandom outcome availability. Native models and share/cash reconciliation
establish implementation evidence,not certified source adjustments or investment skill.
No dividends,missing exit prices,or new tradeability evidence are invented.

## Official implementation references checked

- Ridge: https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html
- Logistic: https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html
- RandomForest: https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html
- MLP: https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPRegressor.html

Consulted2026-11-08; local signatures and serialized parameters are authoritative for
installed behavior. MLP automatic early stopping uses an internal validation fraction;
it is disabled here to avoid an unregistered stock-row validation split. Fixed100epoch
warnings are retained and do not establish that the neural family has been optimized.
No packages installed and no GPUs/APIs/new data used.
