# PHASE2-PILOT-1 — registered before fitting, 2026-11-08

## Assessment and candidate matrix

Primary question: do representative new stock learners add information beyond frozen
LambdaMART, simple momentum and multi-momentum on identical historical candidates?
S&P is primary; Nasdaq is a separately reported replication, not pooled evidence.
All available completed outcomes have already been inspected. No independent holdout
is available in these supplied files. Every new result is exploratory.

| Family | Previous evidence | Decision / new hypothesis | Resource/statistical limits |
|---|---|---|---|
| Ridge return regression | Portfolio-level Ridge exists; stock Ridge absent | P2_RIDGE: does a smooth L2 stock-return mapping generalize better than trees? | Eight correlated inputs; linear specification |
| Logistic outperformance | Existing logistic heads predict severe loss, not outperformance | P2_LOGIT: does probability(stock minus SPX return > 0) supply a useful ordering? | Ignores payoff magnitudes; probability not calibrated by assumption |
| Random Forest regression | Extra Trees already tested and underperformed | P2_RF: bounded bootstrap/random-feature forest versus existing randomized forest evidence | Correlated months, small effective history; no forest tuning |
| Small MLP regression | No completed neural learner | P2_MLP: one shallow smooth nonlinear map on the same eight inputs | Fixed budget; convergence not guaranteed; no sequences |
| Elastic Net, Extra Trees, boosted regression | Completed comparisons | Import contextual findings; do not repeat | Older EN window noncomparable; Extra Trees matched Nasdaq evidence |
| LambdaMART/pairwise/rank blends | Extensive completed comparisons | Preserve native frozen ten-grade/stopping reference | Original five-grade A remains separate |
| Clustering/state/recency | Existing descriptive and predictive tests | Review, no additional pilot | Too few distinct stressed market months |
| LSTM/temporal CNN/RL | No established sample/information advantage | Defer | Sequence design and additional trials unjustified |
| New boosting libraries/news/fundamentals | Existing XGBoost; missing valid release-aware inputs | Defer | No new installation/API or invented feature history |

Each selected learner uses original COMPACT eight price/risk inputs. Return learners
predict the existing execution-to-execution stock-minus-SPX target. Logistic predicts
its strictly-positive indicator; unknown outcomes remain unknown. All use equal total
row weight per month, training-only weighted input scaling, and quarterly mature-label
refits. Regression targets are standardized using weighted training mean/SD and inverted
at inference (no clipping). This is shared numerical conditioning, not new information.

## Fixed configurations / budget

- P2_RIDGE: Ridge(alpha=10, solver=svd).
- P2_LOGIT: LogisticRegression(C=1, solver=lbfgs, l1_ratio=0,
  max_iter=2000, random_state=42), no class balancing or threshold selection.
- P2_RF: RandomForestRegressor(100 trees, max_depth=5, min_samples_leaf=50,
  max_features=.75, bootstrap=True, random_state=42, n_jobs=2).
- P2_MLP: MLPRegressor(hidden_layer_sizes=(16,), activation=tanh, solver=adam,
  alpha=.1, batch_size=256, learning_rate_init=.001, max_iter=100,
  shuffle=False, early_stopping=False, tol=0, n_iter_no_change=101, random_state=42).
  No random validation split. Save warnings and actual epochs/loss curve. A budget
  warning is a limitation, not authority to increase epochs after seeing returns.

One configuration/seed each, no grid, no automatic model selector or ensemble. At most
128 modest fits: four prior-year validation and twelve outer fits per learner/market.
One model in memory at a time, two forest threads; expected model memory well below
8GB. Save runtime/peak process RSS (RSS is process maximum, not per-model incremental).
No additional follow-up fits unless separately registered from a concrete diagnostic.

## Common design

Reuse saved original unfilled feature panels and the already registered common35
holding periods, Nov1,2023–Oct1,2026; monthly equal Top10, next-session-close,
0/5/10/25bps actual stock-notional costs, zero cash yield, no leverage/final liquidation.
Reuse existing membership and reviewed event accounting. Full inference cohorts stay
identical; missing held marks stop and preserve reconciled prefixes. Do not choose
eligible stocks by future outcome availability.

Annual earlier validation uses existing split_history (60+12 purged groups); it is
diagnostic, not hyperparameter selection for these fixed candidates. Quarterly outer
models fit all then-matured labelled history. Label end must be strictly before cutoff.
Retain pending/unavailable outcomes separately. Do not backcast models before warmup.

Controls: frozen ten-grade/stopping LambdaMART scores; simple mom12_1; mean of
contemporaneous percentile ranks of mom1,mom6,mom12_1; native price benchmark.
No learned control is refitted. Common ranking metrics use five grades and both
linear/exponential NDCG10; RankIC, top-selected relative returns, rank persistence,
classifier AUC/Brier/log loss or regression MSE against training mean. Historical
probability metrics use observed outcomes only, with missing counts visible.

Financial criteria: full net wealth, CAGR, zero-RF Sharpe, volatility, drawdown,
beta, actual turnover/costs, concentration top1/5/10, calendar segments, and paired
monthly excess against BOTH momentum rules. Six-month circular block bootstrap,
1000 draws seed42, descriptive intervals, not multiple-testing-adjusted significance.
Also diagnose co-movement and beta-adjusted daily excess; no unregistered risk-scaled
portfolio or claim that regression adjustment establishes alpha.

## Verification / failures / decision

Baseline full tests before fits; native reload and analytical inference for all model
families; train fingerprints/scalers/maturity checks; inference invariant to target
pollution; selections reproduce Top10 and historical membership; independently replay
every complete or prefix share/cash/event/cost ledger. Verify frozen upstream hashes,
cost monotonicity, matched endpoints and frozen controls. Preserve failures and warnings.

Output isolated under artifacts/phase2/<UTC>, reports/phase2. Register exact source,
input and plan hashes before fitting. A winning inspected curve is only best observed
under the stated metric, never verified optimal or promotion. No default/UI changes.
Stop after this bounded campaign and diagnostics; no performance-driven follow-up.

Sources reviewed: official scikit-learn Ridge, LogisticRegression,
RandomForestRegressor and MLPRegressor API documentation (2026-11-08). Installed
API inspected: MLPRegressor.fit supports sample_weight. Online documentation may
differ from installed versions; save installed versions and all estimator parameters.
