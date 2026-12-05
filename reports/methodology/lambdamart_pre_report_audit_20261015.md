# LambdaMART implementation-fidelity audit

Inspected 2026-10-15. Baseline checkpoint: `128bb19`; preserved exit-engine/source-research checkpoint: `c79c0f8`. Frozen PIT run: `artifacts/lseg_runs/20261008T045750866811Z`. This audit precedes any new modelling changes.

## Source gate

**Investigation Report comparison: AMBIGUOUS / source unavailable.** The approved report was not found in the repository, Downloads, Documents or Desktop search. Downloads contains Word owner-lock files named for investigation reports, not the documents themselves. `FYP PROJECT REPORT - FINAL.pdf` was inspected and is an unrelated road-defect project; it must not be used as this project's methodology. The user has been asked for the approved report path. No statement below claims that code matches an unseen report.

The project handoff and experiment register are available and are used as secondary, explicitly identified methodology references. Current code and saved fits establish implementation facts. Report-fidelity classifications remain AMBIGUOUS until the primary document is supplied.

## Structured audit

| Item | Investigation Report classification | Observed implementation | Registered-design comparison |
|---|---|---|---|
| Model family | AMBIGUOUS | `xgboost.XGBRanker`, `rank:ndcg`, boosted trees; not a regressor | MATCHES register S3 |
| LambdaRank/LambdaMART | AMBIGUOUS | LambdaMART: gradient-boosted trees using LambdaRank-style ranking gradients | MATCHES declared family |
| Query grouping | AMBIGUOUS | Sort by decision,ticker; one group length per month; pass `group=groups` to fit, not qid | MATCHES |
| Relevance grades | AMBIGUOUS | `min(4,floor((average_rank(target)-1)*5/n))` within each month's observed label cross-section | MATCHES; tied outcomes share grades, bins need not be equal |
| Economic target | AMBIGUOUS | Next execution-close to next-execution-close stock return minus benchmark return | MATCHES horizon; PIT price/.SPX convention differs from original adjusted/SPY convention under explicit authorization |
| Features | AMBIGUOUS | Eight COMPACT inputs; exact formulas below; no LambdaMART scaling | MATCHES frozen register |
| Missingness | AMBIGUOUS | All 253 trailing stock prices and benchmark prices required; incomplete features excluded; unknown future outcomes remain prediction candidates | MATCHES complete-case A; B not implemented |
| Chronology | AMBIGUOUS | Expanding history, annual test blocks, earlier 12-month validation, at least 60 purged training months | MATCHES |
| Label maturity/purge | AMBIGUOUS | `label_end < cutoff`; training also purged against first validation decision | MATCHES |
| Refit/tuning | AMBIGUOUS | Depth selected annually; quarterly January/April/July/October fits retain that year's depth | MATCHES |
| Portfolio | AMBIGUOUS | Monthly top 10, equal weight, long-only, next XNYS close, no leverage; allocation/exposure separate | MATCHES |
| Costs | AMBIGUOUS | 10bps per actual traded stock dollar, 0/5/25 scenarios, initial costs included, self financing | MATCHES |
| Evaluation | AMBIGUOUS | NDCG@10, Spearman Rank IC, wealth/risk/cost/turnover/attribution; blocked ledgers not reported as complete | MATCHES; full PIT LambdaMART portfolios still blocked |
| Exit accounting | AMBIGUOUS | Optional evidence-gated event engine exists; no reviewed real-data event replay yet | PARTIALLY IMPLEMENTED robustness layer |
| Availability-aware ranking | AMBIGUOUS | Not implemented; no fabricated history or NaN-to-zero features | NOT IMPLEMENTED separate B |

## Exact original features

Let P_t be the supplied price at decision close; r_t=P_t/P_(t-1)-1. Session offsets use the exchange calendar. The PIT study uses .SPX as market proxy for both universes; .NDX is an additional Nasdaq performance comparator. Legacy uses adjusted stocks/SPY. No claim of certified total return applies to LSEG.

| Feature | Formula | Standalone observations needed |
|---|---|---|
| mom12_1 | P_(t-21)/P_(t-252)-1 | 253-session span; endpoint ratio |
| mom6 | P_t/P_(t-126)-1 | 127-price span |
| mom1 | P_t/P_(t-21)-1 | 22-price span |
| vol63 | sample SD(last 63 daily returns) × sqrt(252) | 64 consecutive prices |
| downside63 | sqrt(mean(min(r,0)^2) over all last 63 returns) × sqrt(252) | 64 consecutive prices; positive days contribute zero |
| drawdown252 | -min(P/running_max(P)-1) over last 253 prices | 253 consecutive prices / 252 return intervals |
| beta126 | sample covariance(stock,benchmark)/sample variance(benchmark) over 126 returns | 127 aligned prices; positive benchmark variance |
| idio126 | sample SD(stock returns - fitted intercept - beta×market returns) × sqrt(252) | 127 aligned prices; regression includes intercept |

**Actual A gate is stricter than individual feature needs:** `feature_frame` requires all 253 trailing stock and benchmark prices finite/positive before returning any feature. Pre-index-entry prices are already included: membership filters candidate names at the decision date, not historical price rows. No feature-rule correction is justified merely from recent index entry.

Elastic Net uses training-fitted StandardScaler. LambdaMART takes unscaled complete-case features. No clipping, imputation, liquidity or current market-cap predictor is present in A.

## Installed and saved LambdaMART configuration

Installed and frozen run XGBoost: **3.4.1**. Estimator `XGBRanker`; objective `rank:ndcg`; tree method `hist`; 100 trees; learning rate .05; subsample 1; colsample_bytree 1; min_child_weight 1; reg_lambda 1; seed 42; 2 CPU threads; topk pair method with k=10; linear relevance gain (`ndcg_exp_gain=False`). Full explicit search space: max_depth in [2,3].

`eval_metric=None` in the saved sklearn parameter record. There is no fit-time eval_set, early stopping, or explicit fit-time NDCG@10 callback. Model selection is implemented externally by mean validation-month sklearn NDCG@10, with ties averaged. Do not misreport this as an explicit `eval_metric='ndcg@10'` fit argument. Unspecified library defaults, including reg_alpha, are not independently tuned; saved parameter records and model JSON retain the implementation evidence.

Selected depths: S&P 2023=2, 2024=3, 2025=2; Nasdaq 2024=3, 2025=3. Each annual depth persists for all quarterly fits in that year. No final-test performance selects depth.

S&P first test decision 2023-01-31, Nasdaq 2024-01-31. First fits each have 83 matured monthly groups; last training label endpoints 2023-01-03 / 2024-01-02 respectively, strictly before the decision. Later matured test outcomes may enter later fits under the registered sequential policy; that is distinct from using future outcomes.

## Interpretation and pending checks

Scores are ordinal ranking scores, not probabilities or expected returns. Undefined Rank IC for constant scores is not zero skill evidence; diagnostics omit unavailable outcomes and therefore remain susceptible to missing-outcome bias. No registered Top-10 hit-rate definition was found in the inspected evaluation code; do not invent one retrospectively as an original metric.

The 75-test baseline passed on 2026-10-15. Existing saved study results remain unchanged. The report comparison cannot be completed until the actual approved Investigation Report is available. No model redesign or methodology-restoration fix has been made.

## Implementation evidence

- `lab/research.py`: COMPACT, split_history, grade_targets, diagnostics, fit_ranker, lambdamart, prediction_schedule.
- `lab/engine.py`: feature_frame, ranking, monthly_labels, simulate.
- `lab/lseg.py`: run_price_study and observed_membership.
- Frozen market folders: configuration.json, lambdamart/fits.json, tuning_attempts.json, predictions.csv, ranking_diagnostics.csv and model JSONs.
- `reports/EXPERIMENT_REGISTER.md`: S2, S3 and PIT-1 authorization.

Official XGBoost documentation identifies rank:ndcg as LambdaMART and describes group/query inputs: https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html (consulted 2026-10-15; online stable version can differ from installed 3.4.1).
