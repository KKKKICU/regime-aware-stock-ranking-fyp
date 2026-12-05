# LAMBDAMART-PATHS-1: four sequential, isolated development tests

Registered2026-11-01 before new fitting or selection. User explicitly authorizes all four proposed paths. This is a controlled continuation of the original system, using the supplied LSEG observations, existing PIT candidate panel and independently checked share/cash/event engine. All previous fits/data/results remain frozen. Neither historical evaluation window is an untouched holdout.

## Shared controls and rules

Reference C is the saved G1 exponential-gain original-eight-feature LambdaMART in `artifacts/objective_alignment/20261101T121544054497Z`: five monthly relevance grades, depth3,100trees,0.05 learning rate,seed42,topk10,hist,two CPU threads and original regularization. Stages1–3 each change ONE component relative to C. They do not automatically stack favorable final results or choose an architecture from final returns. All variants are retained regardless of outcome.

Use the verified extended source panel/schedule in `artifacts/momentum_anchor/20261101T100324115767Z`. Features remain the eight original economic quantities and labels remain next-execution-close stock-minus-SPX PriceClose returns, with current missing-label policy. Preserve monthly Top10,equal weights,next-session-close execution,quarterly refits,all0/5/10/25bps costs,reviewed exits and membership bounds. Raw missing prices stop a ledger; no substituted dates/proceeds or survivor filtering.

Existing split_history supplies at least60 purged training months and12 matured outer-validation months at2024/2025/2026 cutoffs. All candidates in a month remain together. Full monthly candidate cohorts determine feature percentiles and momentum priors before excluding missing training labels. Outer refits use labels ending strictly before the fit date. Common diagnostics always use the ORIGINAL FIVE evaluation grades, both linear and exponential NDCG10, plus continuous-target RankIC and observed later Top10 capture. Never compare different gain/grade scales as a model improvement.

Windows: legacy24 decisions,holdings2024-02-01–2026-02-02; later8 decisions,holdings2026-02-02–2026-10-01. The latter is now inspected. Eight-period cumulative return is primary there; annualization is mechanical only. Import verified C,momentum,benchmark and full-anchor controls with their source hashes. Record stage status and results before proceeding.

## Stage1: finer relevance labels

S1_deciles changes only training grade count5→10, using the existing tie-preserving average-rank formula capped at9. All other C parameters and raw features stay fixed. Earlier validation and later ranking metrics use common five-grade gains; native training uses exponential ten-grade gains. Audit highest-grade size and original/ten-grade target ties. No fitting on the evaluated month's later winner identities.

## Stage2: earlier stopping, with a separate validation comparison

S2_early_stop keeps five grades/raw features and changes only fitted tree count. Predeclare maximum300 rounds and patience25; no depth/rate/grid search.

To avoid reporting the same data used to choose a stopping point as independent validation, split EACH existing earlier training block again: last SIX matured decision groups are the inner stopping block; remove earlier fitting labels overlapping its first decision. Require at least60 purged inner fitting groups. Select best_iteration+1 on native exponential `ndcg@10` with correct query groups, train/stop evaluation sets, and explicit patience. Save all curves, native best score and actual built tree count. This earlier6-month selection is small and noisy.

Refit on the entire earlier training block at that selected count and score the ORIGINAL later12-month validation block. Thus outer-validation labels do not choose the stopping point. At the outer-year cutoff and quarterly refits, refit all then-matured data at the same selected annual tree count, without early stopping or outer labels. This is an explicitly nested extension; comparisons against C keep its original60+12 boundaries. Selector models are not used for SHAP/default inference beyond their intended stopping role.

## Stage3: contemporaneous relative representation

S3_relative_features keeps five grades/100trees and transforms each of the eight raw features to average-tie percentile ranks among ALL eligible stocks of that same decision. Economic feature definitions do not change. No full-history scaling or label-based transform. Store raw and transformed values, require the same candidate rows, and verify native scores from the actual processed matrix. This tests relative economic representation, not a claim that tree models require scaling.

## Stage4: correction trust and reliability

Use the EXISTING momentum-initialized LambdaMART M1 from the source anchor study; its prior plus actual trained-tree correction is frozen. Reconstruct each year's earlier12-month out-of-sample validation predictions from the saved validation model and full eligible cohorts. Fit/label cutoffs must precede validation and outer evaluation respectively. No new underlying ranker is fitted in this stage.

Predeclare FOUR policies:

1. zero correction: prior only;
2. half correction: prior+0.5×tree correction;
3. full correction: prior+tree correction;
4. margin gate: full correction only when current normalized score gap between ranks10/11 is STRICTLY above the median of that year's earlier-validation gaps; otherwise prior only.

Normalize gap by contemporaneous model-score IQR; IQR<=1e-12 yields gap0. Median threshold uses validation SCORES only. At each outer-year cutoff, select policy by mean common five-grade exponential NDCG10 on the matured earlier validation block. Exact ties choose the listed order (less reliance on corrections). Save every candidate score, not just the winner. Apply that annual policy and threshold to all later monthly cases; do not pick from final returns or change policy midyear from later outcomes.

This is a small validation-fitted trust rule, not a probability calibration or a new regime classifier. If prior-only wins, report pure momentum explicitly and do not attribute its performance to the learned corrections. Separately report high/low margin strata, agreement/overlap, selection coverage, future ranking diagnostics and ledger-period net outcomes of the FROZEN full-anchor portfolio. Sparse months prevent broad reliability or causal claims.

## Evaluation and validation evidence

Run stages1→2→3→4 sequentially using actual XGBRanker fits or verified native replays. For each stage, save validation diagnostics, all training fingerprints/cutoffs, processed inputs, native model/parameter records, quarterly predictions, actual first later case and pending final as-of case, Top10 ranks/weights/trades, daily ledgers, costs/risk/concentration, exact failures/prefixes and independent reconciliation. No selected-variant or subperiod deletion.

Before each next stage verify current stage artifacts and source hashes. Full suite and independent review must cover labels/ties, rank transforms before missing-label removal, nested temporal purging, selected round count, native model reload/contributions, policy fit cutoff and future-outcome invariance, real-case inference, membership and actual trade reconciliation. No performance claim uses synthetic fixtures. Save versions/seeds/source snapshots/manifests and preserve failed runs.

Validation advancement screen for each fixed variant versus its appropriate control remains descriptive: primary common exponential NDCG10 wins>=2/3 annual validation blocks, positive mean paired gain, and nonlower mean RankIC. Stage4 candidate-selection validation metrics are explicitly in-sample to the trust-policy choice, not independent evidence. Do not relax criteria after viewing returns, and do not claim the reference G1 itself passed its prior full screen.

Record each result and the supported next decision. Data adjustment/identity/member/outcome limitations, repeated history and multiple testing remain; successful accounting does not prove investment skill.
