# Approved Investigation Report versus frozen implementation

Audit date: 2026-10-15. Source: `/Users/shihongwong/FPY/Final Year Project Investigation Report (Wong Shi Hong TP071359).pdf`, 126 pages, SHA256 `dd0acbe6deafbe98e0efc3b627f733f91290c62c2016f85668f3c9dfb3664f75`. Page references below are 1-based PDF pages, matching printed pages in the relevant sections. Code inspected at checkpoint `86652f6`; exit infrastructure preserved at `c79c0f8`. Original missing-source audit archived separately.

## Finding

**The implementation is actual XGBoost LambdaMART and matches the report's central ranking family, monthly grouping, five-grade ordering and top-ten separation. It is NOT an exact replication of the report's complete experimental specification.** Material differences include linear versus exponential NDCG gain, target/execution endpoints, training calendar, limited depth-only tuning without early stopping, predictor set, missing-outcome groups, cash/exposure rules and absent reliability evaluation.

The user explicitly requires preserving registered models/features/parameters and saved predictions. Therefore these differences are documented, not silently repaired by retraining or changing A. `A_ORIGINAL_REGISTERED_LAMBDAMART` means the **registered repository experiment**, not a claim of exact Investigation Report replication. A literal report replication would need a separately approved experiment and data the current source lacks (validated adjusted opens, total returns and release-aware Treasury inputs).

The report (pp.14–17,44,57,114) explains the fixed survivor universe as a response to unavailable former-constituent prices, terminal returns and corporate-action evidence. Broader LSEG PIT membership is an intentional development-stage improvement consistent with RQ1, not an accidental implementation error. It reduces one limitation without automatically solving exits or identifying the effect of universe alone.

## Item-by-item fidelity

| Item / report evidence | Classification | Actual implementation and material difference | Difference type / treatment |
|---|---|---|---|
| XGBoost LambdaMART, pp.59,63,102–103 | MATCHES REPORT | XGBRanker, rank:ndcg, boosted trees; not generic regression | No change |
| LambdaRank versus LambdaMART, p.65 | MATCHES REPORT | LambdaRank-style NDCG swap gradients inside boosted-tree LambdaMART | Terminology clarified; no model substitution |
| Monthly query groups, pp.102–103 | MATCHES REPORT | Sort decision,ticker; group-size array per decision; no shuffled stock split | Preserve |
| Five relevance grades, pp.64,102 | PARTIALLY MATCHES | Within-month average-rank formula floor((rank-1)*5/n), capped at 4; equal outcomes equal grades; ties may unbalance bins. Report says near-equal grades but does not settle ties | Documented implementation choice; preserve |
| NDCG gain, Eq.9 p.65 | DIFFERS | Report uses 2^grade−1; saved training sets ndcg_exp_gain=False and sklearn diagnostics use linear grades | Explicit registered S3 deviation, not accidental code drift; preserve A, no retrospective retuning |
| Complete monthly groups, p.102 | DIFFERS | Report says incomplete group fails. PIT excludes missing matured outcomes from training/metrics while retaining all prediction candidates | Authorized development adaptation; missing-outcome bias unresolved; do not equate group-safe splits with complete source outcomes |
| Target economic concept, pp.64,101–102 | PARTIALLY MATCHES | Stock return minus aligned benchmark return; ordered version feeds ranker | Matches relative ordering, not exact return convention/endpoints |
| Target timing, p.102 / Table37 p.94 | DIFFERS | Report month-end-close labels; code next-execution-close to next-execution-close labels | Registered handoff convention; materially different target; do not relabel as exact replication |
| Portfolio execution, p.102 | DIFFERS | Report next-session validated OPEN; code next-session CLOSE | Registered execution assumption; supplied LSEG data lacks verified adjusted opens; preserve |
| Return/benchmark convention, pp.16,64,97 | DIFFERS | Report total-return-consistent stocks/SPY; PIT PriceClose and .SPX; native .NDX additionally | Explicit user-authorized provisional price-return study, not a verified total-return improvement |
| Features, Tables38–39 pp.98–100 | PARTIALLY MATCHES | Report broader candidate set; code frozen eight includes idio126 rather than report optional idio63; excludes MA/mom3/vol126/volume/macro from learned models | Registered compact development specification; report permits reduction p.100, but does not establish exact equivalence or validate every reduction |
| Downside formula, pp.64,99 | AMBIGUOUS | Equation5 gives RMS shortfall, table39 says SD below threshold. Code RMS over all days at threshold zero, annualized | Equation agrees economically; annualization convention documented; no formula change |
| Drawdown sign, pp.65,99 | DIFFERS | Report negative decline; code positive magnitude as risk input | Explicit handoff convention; economic risk direction preserved in heuristic; learned variable encoding differs |
| Scaling/missing features, pp.93,95–97 | MATCHES REPORT | Training-only EN scaler; no required tree scaling; original A full trailing history, no price fill | Preserve; B relaxes predictor gate only as new robustness |
| Exact shared information, pp.97,102 | PARTIALLY MATCHES | EN/Lambda identical eight; legacy heuristic also uses mom3 and MA50/200 | Original handoff explicitly preserves heuristic; comparison is methods, not pure same-input functional-form isolation |
| Chronological purge, pp.60,105 | MATCHES REPORT | Strict label_end < fitting boundary, additional validation purge, whole decision groups in folds | Preserve |
| Fold calendar/history/refits, p.105 | DIFFERS | Report 2014–16 train/2017 validate/2018 test through 2023; registered code minimum60+12, annual selection/quarterly refits; PIT tests2023–25/SP and2024–25/NDX | Data/history and registered workflow adaptation; not the report's exact calendar |
| Hyperparameter search, pp.60,103 | DIFFERS | Report bounded random search / small multiparameter grid wording; code only depth[2,3],100trees,.05 rate, no early stop | Registered bounded configuration, not a bug; preserve frozen fits |
| EN selection, p.103 | DIFFERS | Report NDCG/RankIC primary; implementation minimum validation MSE | Registered S2 methodological difference, not repaired after observing results |
| Equal-weight Top10, p.104 | MATCHES REPORT | Long-only ten stocks, monthly, no score weighting; allocation variants separate | Preserve |
| Top5 / three-grade robustness, pp.102,104 | NOT IMPLEMENTED | Frozen requested work keeps Top10/five grades | Unimplemented report sensitivities; not silently added to A/B |
| Costs, pp.66,105 | PARTIALLY MATCHES | Same10bps and5/25 scenarios; code charges gross buys+sells incl.initial. Eq12 text charges half-L1 turnover×rate | Report convention ambiguous relative to per-dollar trade cost; registered self-financing ledger explicit; no silent factor-two change |
| Exposure separation, pp.104–105 | PARTIALLY MATCHES | Exposure separated, but registered15% vol target differs from SPY MA200/vol-percentile states100/50/0 | Separate prior extension; NOT implementation of report RQ2 regime |
| Cash proxy, p.104 | NOT IMPLEMENTED | Zero interest in registered cash instead of lagged3-month Treasury | Missing release-aware inputs; not equivalent |
| Recommendation reliability, pp.106–107 | PARTIALLY MATCHES | Data/failure warnings and explanations exist; no trained agreement/margin/stability/drift strata or coverage-performance evaluation | RQ3 not completed. Failure warnings alone are not validated recommendation reliability |
| Metrics, pp.105–106 | PARTIALLY MATCHES | RankIC,NDCG10,return/risk/cost/turnover/attribution present; full report PearsonIC,NDCG5,defined hit-rate and reliability/regime evaluation absent | Explicit gaps; no unsupported completion claim |
| Preprocessing, pp.92–95 | PARTIALLY MATCHES | Hashing, source lineage, no-fill, uniqueness/calendar/endpoint checks present; LSEG lacks OHLC/adjustment certification; provisional gate bypass explicitly labelled | Development data improvement with remaining validity limitations |
| Universe, pp.14,16,57,114 | DIFFERS | Report306 provisional formation-date survivors; old repo40-stock exploration is also NOT that306 universe; new LSEG dynamic historical membership | Intentional improvement; preserve all three descriptions distinctly |
| Storage, p.59 | DIFFERS | SQLite staging and compressed CSV panels rather than predominantly Parquet | Engineering adaptation; manifests/lineage retained |
| Explanations/UI, pp.61,107 | PARTIALLY MATCHES | Saved contributions and precomputed Streamlit; no full reliability or report regime outputs | Working delivery, incomplete report scope |
| Availability-aware B, pp.95–97 | NOT IMPLEMENTED | Report excludes new listings and requires full windows; B explicitly permits partial predictors with NaNs | New user-authorized robustness extension, not retrospective report design |

## Development comparison and evidence

| Investigation design | Current development | Final treatment in this task | Reason / evidence type |
|---|---|---|---|
| Fixed306 provisional survivors | Preserved40-stock legacy plus new historical LSEG membership | Preserve legacy; use PIT A and separately B | Larger supplied history; source workbooks, membership audit and hashes |
| Former constituents unavailable | Dead RIC prices and join/leave records now supplied, some exit marks absent | Evidence-gated events; unresolved remains explicit | Raw supplied data plus primary event sources; not completeness certification |
| Stop at provisional identity/action gate | Authorized price-return research with disclosed provisional identities | Separate observed-event mode and hypothetical sensitivity | User authorization, register, source records, ledger tests |
| Full-window predictors | Eight frozen complete-case inputs | A unchanged; native-NaN availability B separate | Frozen configuration and predeclared robustness design |
| Report open execution / close labels / exponential NDCG | Registered close execution / execution labels / linear gain | Preserve A, explicitly disclose differences | Code/savedfits/register; not literal replication |
| Three-state trend/vol regime and reliability | Continuous vol-target comparator; warnings/SHAP only | No claim report RQ2 orRQ3 completed | Code and missing artifacts; unresolved scope outside this exit/newcomer task |

No confirmed accidental LambdaMART implementation bug was found in these comparisons. Differences supported by the frozen register must not be “fixed” by changing historical predictions. This audit does not justify calling every deviation an improvement: return convention, incomplete groups, reliability omissions and unavailable cash/execution data remain limitations.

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

The 75-test baseline passed on 2026-10-15. Existing saved study results remain unchanged. The approved report comparison is now completed above. No model redesign or methodology-restoration fix has been made.

## Implementation evidence

- `lab/research.py`: COMPACT, split_history, grade_targets, diagnostics, fit_ranker, lambdamart, prediction_schedule.
- `lab/engine.py`: feature_frame, ranking, monthly_labels, simulate.
- `lab/lseg.py`: run_price_study and observed_membership.
- Frozen market folders: configuration.json, lambdamart/fits.json, tuning_attempts.json, predictions.csv, ranking_diagnostics.csv and model JSONs.
- `reports/EXPERIMENT_REGISTER.md`: S2, S3 and PIT-1 authorization.

Official XGBoost documentation identifies rank:ndcg as LambdaMART and describes group/query inputs: https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html (consulted 2026-10-15; online stable version can differ from installed 3.4.1).

## Final continuation state (2026-10-15)

The table above describes the frozen A state inspected before changes. Availability B, initially absent, is now implemented as a **separate robustness extension (DIFFERS from the report’s complete-case design)**; it does not change A. Event-aware saved-prediction replay is executed and independently reconciled. Nasdaq A completes; S&P A remains blocked. No fidelity deviation was silently repaired, and no frozen feature, parameter, model JSON or prediction file was changed.

The final report-design → before → after → reason → evidence table is in `method_to_literature_traceability.md`. The complete-case feature/target reproduction, native-NaN tests, model reload checks, executed notebook, accounting and missing-exit results provide implementation evidence; they do not certify the report's unimplemented reliability or regime research questions.
