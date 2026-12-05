# Four LambdaMART development paths: executed results

**Implemented, executed on supplied real LSEG observations, independently reconciled.** All four stages completed in the registered order. Run: `artifacts/lambdamart_paths/20261101T154216847642Z`. Plan: `PLAN.md`. No failed main run, substituted price, fabricated proceeds, final-return parameter selection or overwritten historical artifact.

## Design and controls

The first three stages each use the SAME original-eight-feature, five-grade, exponential-gain reference G1 (depth3,100trees,0.05 learning rate,seed42). They isolate label resolution, tree count or relative representation. They are not a stack of improvements selected from final returns. Stage4 independently evaluates how much to trust the already-trained momentum-starting model's corrections.

All use existing PIT candidate rows, raw missing-label policy, monthly equal-weight Top10, next-session-close execution, quarterly refits and0/5/10/25bps. The unchanged existing event/share/cash engine and independent reconciliation are reused. Common ranking diagnostics always use five evaluation grades and common gains, even when training uses ten grades. Stage4 choices use earlier validation only.

The original24-period and later8-period windows have both been inspected in prior development. None is an untouched confirmation sample. Prices remain LSEG PriceClose plus reviewed event consideration, **not certified total returns**. Imported references and source workbooks retain their hashes.

## Main results,10bps

| Method | 2024-02-01–2026-02-02 CAGR | Same window max drawdown | 2026-02-02–2026-10-01 cumulative return | Later max drawdown |
|---|---:|---:|---:|---:|
| Reference G1: five grades/exponential gain | 19.71% | −39.91% | 38.14% | −20.63% |
| S1: ten training grades | 9.29% | −35.81% | 63.04% | −37.40% |
| S2: nested earlier stopping | 16.13% | −31.77% | 32.43% | −14.14% |
| S3: relative feature percentiles | 4.29% | −41.89% | 26.14% | −30.21% |
| S4: earlier-validation correction trust | 18.38% | −36.84% | 67.03% | −39.17% |
| Simple momentum | 26.88% | −36.84% | 67.03% | −39.17% |
| NDX price benchmark | 21.71% | −22.93% | 18.39% | −11.31% |

The later column is **eight-period cumulative return, not annual return**. S4's later result equals momentum because its earlier validation selected zero correction; it is not a learned-ranker outperformance result. Original frozen A remains6.19%CAGR on the old window and is not replaced. No new trained variant beats momentum across either full matched window by return.

![Complete portfolio wealth](figures/wealth_comparison.png)

## Stage1 — finer labels

Training alone changes five to ten tie-preserving relevance grades; all other reference settings remain fixed. Common earlier-validation exponential NDCG10 differences versus reference are **+0.02080,−0.02605,−0.00277** for2024/25/26 cutoffs. Mean difference−0.00267 and mean RankIC difference−0.02469; the full preregistered advancement screen **FAILS**.

The later63.04% return approaches momentum's67.03%, but the original-window CAGR falls to9.29%. Later volatility is57.54%, beta2.24 and drawdown37.40%; five names MU/MRVL/SNDK/ARM/AMD account for100.04% of net profit. A few strong stock-period outcomes offset losses.

Observed later-best10 capture rises to2.50names/month in the eight later periods versus momentum2.25, despite lower portfolio return. In the old window capture1.92 also exceeds reference1.83, but return is much lower. **More captured winners does not imply higher profit**: sizes of gains/losses, other holdings, persistence and costs matter. The results do not support adopting ten grades generally.

**Decision: KEEP — useful experimental comparator; do not promote.** Label coarsening is real, but its removal is not a demonstrated general cure.

## Stage2 — earlier stopping with independent outer validation

For each annual cutoff, the existing earlier training block is split again: at least60 purged inner fitting months plus the last6 matured stopping months. Maximum300 rounds,patience25 were fixed in advance. The original later12-month validation block is not used to select tree count. After selecting a count, the model refits the entire earlier training block for validation; later quarterly outer fits use all then-matured labels at that SAME annual count.

| Outer year | Purged inner fitting months | Stopping months | Selected trees | Trees actually built before stopping |
|---|---:|---:|---:|---:|
| 2024 | 63 | 6 | 45 | 70 |
| 2025 | 75 | 6 | 1 | 26 |
| 2026 | 87 | 6 | 5 | 30 |

Native curves confirm the selected counts are the best stopping iterations; deployed refits contain exactly45/1/5 trees, not the extra patience trees. Very small selected models are retained, not tuned upward after viewing outcomes.

The independent outer-validation screen **PASSES**: primary differences+0.00624,−0.01441,+0.02187, mean+0.00457; mean RankIC improves0.01340. Outer returns are lower than the100-tree reference in both windows, while drawdown improves39.91%→31.77% and20.63%→14.14%. This is a risk/return tradeoff, not a demonstrated net-return improvement.

The curves show training NDCG continuing to improve while stopping-block performance weakens, especially before2025/26. This is evidence of poor generalization in those six-month blocks, not proof that one or five trees is universally optimal. Stopping estimates from six months are noisy.

![Actual native learning curves and selected rounds](figures/inner_stopping_curves.png)

**Decision: RETAIN PROVISIONALLY — a lower-drawdown LambdaMART comparator.** Independent confirmation is still required; no production model is selected.

## Stage3 — relative feature representations

Each of the original eight economic quantities becomes an average-tie percentile rank within the FULL contemporaneous eligible cross-section. Transformation happens before removing missing training labels. Raw values and processed percentiles are both saved. No full-history or outcome scaling enters the model.

Primary validation improves in all3 folds: **+0.00581,+0.02808,+0.00801**; mean+0.01397, RankIC+0.02148. Its full validation screen **PASSES**, but outer economic performance deteriorates to4.29%CAGR and26.14%later cumulative, with worse drawdown than reference in both windows.

Thus the apparent validation improvement did not persist into portfolio outcomes here. This is not evidence of a timing bug: native inputs, cutoffs and trades passed independent checks. It illustrates why earlier ranking validation alone cannot establish profitability, especially on short, repeatedly researched histories. The first later case happens to gain0.42% net; that favorable single case does not rescue the full result.

**Decision: REJECT — evidence does not justify replacing raw features with this representation.** Preserve the executable comparator and complete outcomes.

## Stage4 — correction trust and reliability

The underlying momentum-initialized LambdaMART is frozen. For each year, its saved earlier validation model produces12 monthly out-of-sample cross-sections. Four predeclared policies are compared using common five-grade exponential NDCG10: prior only,half correction,full correction,or full correction only above an earlier-median normalized rank10/11 score gap. No later outcomes select the policy.

| Outer year | Policy chosen from earlier validation | Median normalized gap |
|---|---|---:|
| 2024 | Full correction | 0.02563 |
| 2025 | Prior only | 0.02355 |
| 2026 | Prior only | 0.06968 |

Native validation replay reconstructs these choices. The later portfolio matches momentum's daily wealth exactly at all four costs because every2026 decision uses prior-only. Half correction and margin gating were not selected. The policy improves on the unconditional full-anchor legacy CAGR11.11%→18.38%, but remains below momentum26.88%. Corrections are active for12/32 evaluated decisions; this is not evidence that learned corrections explain the later67.03%.

Reliability strata evaluate the unchanged FULL-anchor portfolio rather than substituting favorable gated outcomes:

| Window | Margin group | Months | Mean exponential NDCG10 | Mean RankIC | Mean net holding-period return |
|---|---|---:|---:|---:|---:|
| Original | Lower margin | 9 | 0.3614 | −0.0562 | −0.72% |
| Original | Higher margin | 15 | 0.3530 | 0.0241 | 2.42% |
| Later | Lower margin | 5 | 0.3512 | 0.0341 | 4.70% |
| Later | Higher margin | 3 | 0.4849 | 0.0605 | 3.03% |

A larger gap does not consistently improve ranking AND return, and the later high group has only3 observations. These are descriptive conditional means, not investable state portfolios, causal findings or calibrated probabilities. They do not satisfy a broad monotonic coverage/performance reliability claim. Policy-selection validation is in-sample to the four-policy choice and is labelled accordingly.

**Decision: KEEP — useful experimental comparator and reliability infrastructure.** The gate can decline unhelpful corrections; the evidence does not validate gap-based confidence or establish learned alpha.

## Real first cases, all retained

Every stage uses the same first later decision2026-01-30, holding2026-02-02–2026-03-02. Their actual net outcomes are:

| Stage | Net return | Observed later-best10 captured |
|---|---:|---:|
| S1 ten grades | −5.26% | 0 |
| S2 earlier stopping | −4.22% | 1 |
| S3 relative features | 0.42% | 2 |
| S4 trust policy, prior only | −6.15% | 0 |

All101 candidate rows, features, inputs, scores, choices and later verified PriceClose returns are in `first_real_cases.csv`. The final supported September30,2026 cases are scored with existing fit/policy cutoffs and explicitly pending outcomes. They are not live November recommendations or completed next-month performance.

## What is validated and what remains uncertain

- **141 tests pass**, including relevance ties, original-five-grade control identity, percentile transforms before outcome removal, future-month invariance, strict nested stopping boundaries, native model reload, correct deployed tree counts, trust-policy maturity and outcome-free inference.
- **45 actual new model files**:42 validation/outer fits and3 inner-stopping selectors. The33 new outer models replay natively on every saved row; max serialized-score error4.35e-8. Stage4 replays3 actual saved native validation models and uses immutable previously verified outer anchor scores.
- All **32 new cost/window/stage ledgers** complete and independently reconcile (maximum wealth error3.56e-15).512 actual trade selections/weights/membership checks pass;128 period-return products independently reconstruct terminal wealth.
- 264 new artifacts and1,456 prior/frozen files verify bySHA256. Source raw workbooks/staging and all old model/results remain unchanged. Common membership, feature eligibility and accounting are preserved. No synthetic performance or source substitution.
- The source has provisional adjustment/share-unit conventions and identities, some missing training outcomes, repeated history and few independent months. Unknown outcomes remain explicit and never remove prediction candidates. Existing S&P exit blockers are not bypassed.
- One review assertion initially used rounded CSV scores to reconstruct an exact native-float threshold; replaying native validation models corrected the review. Thresholds and chosen policies, all fits and economic results stayed unchanged. See `debug_attempts.md`.

## Conclusion and next justified action

The four paths produced evidence, not a combined winner. The exponential-gain reference remains a useful learned-return comparator; nested stopping is a useful lower-drawdown alternative. Ten grades have unstable performance, relative features fail economically here, and the trust policy often selects momentum. These findings do not justify stacking the four changes or claiming a model improvement from momentum fallback.

Keep the frozen original study and these candidates identifiable. The strongest next validation is a precommitted comparison of the exponential-gain reference and the nested-stopping model on later, reconciled observations, with net return and drawdown both declared. Do not tune away the weak cases or claim these inspected windows supply independent confirmation. New data/label-integrity evidence can support future development without inventing missing histories.

## Reproduce

From the repository root:

```sh
.venv/bin/python -m lab.lambdamart_paths
.venv/bin/python -m lab.lambdamart_paths_review
.venv/bin/python -m unittest discover -s tests -v
```

The first command writes a fresh timestamped four-stage run with its registered source snapshot, package versions, configurations and all actual fits/choices. The review intentionally targets the preserved registered run above. It recreates native replays, selection/period checks, common comparisons, first cases, reliability strata and figures without fitting. Exact inputs, hashes, schedules, prices' source lineage, models, curves, portfolios, costs and failures are retained.

XGBoost early stopping behavior is checked against the installed3.4.1 implementation and [official estimator documentation](https://xgboost.readthedocs.io/en/stable/python/sklearn_estimator.html#early-stopping). Native best_iteration+1 chooses the refit count; selector models with patience trees are not deployed. Online stable versions may differ from installed software.
