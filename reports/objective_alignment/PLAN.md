# OBJECTIVE-ALIGNMENT-1: one change in LambdaMART's relevance gain

Registered2026-11-01 before any new objective fit or outcome evaluation.

## Approved question and fidelity

The approved Investigation Report (PDF pp15-16) calls for developing/comparing the heuristic, Elastic Net and XGBoost LambdaMART and explicitly states **no assumption that LambdaMART wins**. Page65 Equation9 defines exponential DCG gain,2^grade−1, with five monthly grades. No separate assessment rubric was found in the inspected repository and supplied report directories; a passing grade or supervisor approval cannot be inferred from this methodological scope.

The frozen implementation's grade gain is linear, with topk10 pair construction already focused on the shortlist. Subtracting a common SPX or NDX return does not change within-month order. More trees, new features, timing changes, momentum anchors and final-return tuning would confound this comparison. Earlier experiments changed grade count together with paper-inspired features/pairwise loss, but did not isolate this gain choice in the original eight-feature rank:ndcg model.

## Hypothesis, control and single change

Question: Does prioritizing high relevance grades according to the approved exponential gain improve earlier-validation Top10 ranking and subsequent economic outcomes?

G0: exact original-config depth3 LambdaMART control, same100trees,0.05 learning rate,seed42,hist,original eight features, five original grades, topk10, original regularization/grouping and quarterly refits. G1: clone G0's parameters and change **only ndcg_exp_gain=False→True**. Scores are genuine fitted tree outputs. No momentum prior, new hyperparameter search, early stopping, synthetic price, terminal-price carry, stock override or new trading rule. Native booster configuration must prove the objective flag differs.

Use the verified extended panel and schedule in `artifacts/momentum_anchor/20261101T100324115767Z`, whose old rows reproduce original LSEG data. Hash all dependencies and verify original/frozen artifacts before/after. The source is the supplied immutable LSEG snapshot66d5c0c2d8af723b0ad2; price-close and identity/event limitations persist.

## Validation-first protocol

First fit each model on purged earlier training groups and score the preceding12 matured validation months for annual cutoffs2024/2025/2026, using existing split_history (at least60 training groups), complete monthly candidates, observed labels only for evaluation and strict label-end maturity. No parameter changes after viewing results.

Primary common metric: **exponential NDCG@10**, computed for BOTH variants using2^grade−1 as sklearn relevance input. Secondary common metrics: linear NDCG@10, RankIC, observed future Top10 capture and missing outcomes. Never compare G1's exponential score with G0's linear score as if their values were on the same scale.

Predeclared advancement screen, descriptive only: G1 must win exponential NDCG10 in at least2/3 folds, have positive mean paired improvement, and not lower mean validation RankIC. Record all three conditions. This does not select a new configuration or prove significance; overlapping/previously inspected folds limit independence. All fixed variants still receive the same later diagnostic evaluation regardless of screen outcome, so failures and losses remain visible.

## Real-case evaluation and accounting

Quarterly expanding refits use only matured labels. Preserve both windows from the prior study: legacy24 decisions/2024-02-01–2026-02-02, and later8 decisions/2026-02-02–2026-10-01. Both windows have now been inspected; **neither is a fresh holdout**. Controls are simple momentum and the native NDX price index. Monthly Top10,equal weight,next-session-close execution,0/5/10/25bps,existing reviewed event terms, no forced terminal liquidation. Missing held/execution prices stop a portfolio; preserve exact first failure and any reconciled prefix, never promote prefix return to full performance.

G0 must reproduce saved original-config predictions and wealth. Save native models, parameters, training fingerprints, features/scores/contributions/ranks/selections, validation, common metrics, labels, target-compression audit, daily/trade/event ledgers, independent reconciliation, source hashes, versions, and first later actual case. Compute pending final decision without claiming a complete outcome. No variant is selected from final returns.

## Target audit and decision

Quantify same-grade ordering loss, particularly how many observed top-grade stocks share the highest label versus ten selected stocks. A gain change cannot restore ordering inside a shared grade or directly optimize return magnitude, turnover or risk. Separate those limitations from implementation bugs. Recommendation priorities must distinguish demonstrated results, testable hypotheses, already-run approaches, missing data and extensions outside approved scope.

Execute real code, meaningful boundary/metric/native-objective tests, full suite, original-file checks and independent ledger validation. Retain failed attempts. Report whether the validation screen passes, the fixed candidate's actual outcomes, risk/cost/concentration and the supported next model step.
