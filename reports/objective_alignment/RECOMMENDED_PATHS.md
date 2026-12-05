# Recommended paths for stronger LambdaMART performance

The ranking below is my engineering/research judgement based on executed project evidence and data availability. It is not a forecast of higher returns. The aim is one interpretable change per experiment, actual model fits, earlier chronological selection, unchanged accounting and explicit losses.

## Comment on the path just executed

The objective-alignment path deserves priority because it addresses a verified specification difference. G1 exponential gain improved common earlier-validation Top10 NDCG in3/3 folds and old-window CAGR6.19%→19.71%, later8-period cumulative22.03%→38.14%. It also increased risk, lowered broad RankIC and failed the full predeclared advancement screen. This supports retaining a genuine candidate, not declaring success or loosening the gate after results. Momentum remains stronger on both inspected windows.

The approved report makes LambdaMART central to the comparison without assuming it wins (PDF pp15-16). This gives room to investigate real weaknesses rather than requiring a favorable chart. I did not locate a separate marking rubric in the inspected directories; do not infer assessment marks from this statement.

## Ranked next modeling paths

| Priority | Path | Why it is justified here | What to hold fixed / evidence needed | Main risk |
|---:|---|---|---|---|
| 1 | **Resolve upper-tail label compression**: five versus ten within-month grades in original-eight-feature rank:ndcg | The audit measures19–20 names with the same highest label competing for10 places; stronger weighting does not distinguish them. | Same G1 parameters/features/candidates/costs, common five-grade and continuous-target diagnostics, earlier-fold selection. Keep five-grade primary as control. | Finer grades can fit noisy outcomes and increase gradient extremes. Better resolution is a hypothesis, not proven cause or promised gain. |
| 2 | **Bounded early stopping/learning-curve study** | Approved report p103 specifies earlier-validation stopping; existing original and G1 fits fix100trees. Prior six-configuration searches did not test this isolated mechanism. | Predeclare maximum rounds and patience, use purged validation only, freeze selected rounds for later refits; retain100-tree control. Inspect train/validation curves before attributing problems to under/overfitting. | Repeated validation can overfit. A larger search is not justified by the current results. |
| 3 | **Relative feature representation** | The task is cross-sectional ranking, but current trees learn raw momentum/risk thresholds whose distributions change across time. Relative within-month ranks may make that relationship more stable. | Same eight economic quantities and labels, transform contemporaneous eligible features only, no future or outcome scaling. Compare against raw features at fixed model settings. | Trees do not generally need standardized inputs; this tests economic representation, not a generic scaling cure. It can discard useful magnitude. |
| 4 | **Learn when corrections/recommendations are reliable** | The previous momentum-initialized ranker improved return over A but hurt its momentum prior overall; validation is mixed. Approved RQ3 already asks about agreement, margin and fragility. | Use only earlier out-of-sample evidence for thresholds or shrinkage; evaluate coverage, outcomes and turnover. Keep pure LambdaMART and momentum visible. | Small numbers of independent months and regime cells. A gate may simply select momentum or cash, which is a different effect from improved ranking. |
| 5 | **Add genuinely complementary, dated information** | Current predictors are overlapping price/risk signals. Richer inputs might help distinguish stocks with similar price histories. | First reconcile economic exits/adjustment units; audit supplied volume/capitalization conventions. Fundamentals/earnings require historical publication dates and values, kept as a separate extension. | Data availability and scope, much greater leakage risk. Present-day fundamentals or undated news are unsuitable historical inputs. |

Priority1 is the most direct continuation of the measured target limitation. Priority2 is also grounded in the approved specification. Run these sequentially, with one fixed comparator and complete results, rather than opening five simultaneous branches.

## What I would not prioritize now

- **Another arbitrary larger hyperparameter sweep:** six bounded configurations, feature subsets and other variants already exist. First isolate the target/representation issue and inspect learning curves.
- **Repeating the existing static blends, momentum subsets or paper22-feature recipe:** already executed; their outcomes and losses remain evidence. The paper's pairwise22-feature ten-grade variant is not the same as a clean five-versus-ten grade ablation in the original rank:ndcg model.
- **A fresh regime classifier without more evidence:** earlier state-feature variants did not improve their control, and some states contained only3 or7 test months. Exposure/risk rules can be compared separately, but their gains should not be labelled better stock ranking.
- **News API, FinBERT, deep networks or reinforcement learning as an immediate fix:** these require substantial new dated data, complexity and, for several items, a change to the report's explicit exclusions. They are not supported as the next step by the present diagnostics.
- **Changing portfolio size, costs, dates or excluding difficult securities to improve the headline:** this would obscure whether LambdaMART learned a better ranking. Existing Top20/Top50 and hypothetical-price sensitivities already demonstrate these issues.

## Define “better” before each run

Use the declared Top10 ranking metric together with net return, downside, turnover and concentration. Compare risk exposures: G1's higher return came with higher beta/volatility, and momentum's later67.03% came with39.17% drawdown. A risk-managed comparator may be useful, but it answers an exposure question and cannot establish improved rank learning.

An actual modeling improvement should have a reason visible in earlier data, survive a fixed later evaluation, and remain identifiable after accounting/source checks. These historical periods are already inspected, so results remain exploratory. No new path here is guaranteed to beat momentum, and no proposed path has been silently merged into the frozen study.

Technical grounding: the [official XGBoost ranking guide](https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html) explains objective matching, effective unequal-label pairs and the small-data tradeoff; [ranking parameters](https://xgboost.readthedocs.io/en/stable/parameter.html#parameters-for-learning-to-rank-rank-ndcg-rank-map-rank-pairwise) document exponential gain and topk truncation. Online stable documentation can differ from installed3.4.1; native saved configurations and executed tests determine the actual implementation.
