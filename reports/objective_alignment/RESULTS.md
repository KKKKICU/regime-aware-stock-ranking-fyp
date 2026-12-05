# LambdaMART objective alignment: a genuine controlled improvement, with limits

**Implemented, executed on supplied real LSEG observations and independently reconciled.** Registered plan: `PLAN.md`. Run: `artifacts/objective_alignment/20261101T121544054497Z`. One native training parameter changed; original models and results remain frozen.

## What the approved project requires

The approved Investigation Report, PDF pp15-16, defines the core question as comparing the heuristic, Elastic Net and XGBoost LambdaMART in monthly out-of-sample ranking. Its scope table explicitly states: **“No deep model search or assumption that LambdaMART wins.”** RQ2 concerns exposure/risk; RQ3 concerns recommendation fragility. This supports a technically sound comparative LambdaMART study without requiring fabricated superiority. A separate assessment rubric was not found in the inspected project/report directories, so this is not a claim about grading requirements or guaranteed marks.

Source: `/Users/shihongwong/FPY/Final Year Project Investigation Report (Wong Shi Hong TP071359).pdf`, SHA256 `dd0acbe6deafbe98e0efc3b627f733f91290c62c2016f85668f3c9dfb3664f75`. Relevant objectives and DCG pages were extracted and visually checked against the PDF. Existing full fidelity audit remains `reports/methodology/lambdamart_report_vs_code_audit.md`; this is not a restart of it.

## Target/objective audit and the change tested

The target is next execution-close stock PriceClose return minus SPX PriceClose return. Subtracting another common monthly benchmark return cannot change the within-month ordering; all32 evaluated monthly groups pass that numerical check. It does not follow that changing the benchmark used in beta/residual-volatility features would be equivalent; that would be a separate feature change.

The original model already uses monthly groups, rank:ndcg and topk10 pair construction. Its native `ndcg_exp_gain=False` applies gains0,1,2,3,4. Approved report Equation9, p65, uses2^grade−1, or0,1,3,7,15, giving high grades more influence. **G1 changes only that flag toTrue**. G0/G1 share identical training fingerprints, five grades, eight features,100trees,depth3,0.05 rate,seed42, quarterly refits, PIT candidates, execution/weights and costs. No momentum prior or additional tuning.

This is a controlled alternative closer to the approved gain definition, not a retrospective rewrite or a claim that the registered linear-gain choice was an accidental bug. Other documented differences from the report, including prices, execution and universe, remain. Simply changing an evaluation metric name would not be equivalent to changing the training gain; native model configuration and different fitted trees confirm an actual objective change. Technical source: [XGBoost ranking parameters](https://xgboost.readthedocs.io/en/stable/parameter.html#parameters-for-learning-to-rank-rank-ndcg-rank-map-rank-pairwise).

The audit also finds a remaining resolution limit: **19–20 stocks share the highest grade while only10 are selected**. A typical20-name top grade has190 internal pairs with equal labels; those pairs provide no target ordering to the rank loss. Their realized return spread averages26.6percentage points in2024,27.5 in2025 and40.2 in2026. This motivates a separate label-resolution test, but does not establish that quantization caused the weak original performance. Exponential gain cannot restore ordering inside one grade or directly optimize return magnitude, turnover or risk.

## Earlier validation, computed before new outer predictions

Both models use the **same** exponential NDCG@10 evaluation; secondary linear NDCG and RankIC are retained.

| Outer year | G0 exponential NDCG10 | G1 exponential NDCG10 | Difference | G0 RankIC | G1 RankIC |
|---|---:|---:|---:|---:|---:|
| 2024 | 0.3376 | 0.3640 | +0.0264 | 0.0462 | 0.0099 |
| 2025 | 0.3500 | 0.3706 | +0.0206 | 0.0049 | −0.0016 |
| 2026 | 0.3869 | 0.4219 | +0.0350 | 0.0154 | 0.0354 |

The top-focused primary validation metric improves in **all3 folds**, mean+0.02733. However, mean validation RankIC falls by0.00759. The predeclared advancement screen therefore **FAILS its nonlower-RankIC condition**, despite passing its primary-metric conditions. The criterion was not relaxed after seeing higher backtest returns. These overlapping historical folds do not establish statistical significance or independence from prior development.

![Common primary metric on earlier validation](figures/earlier_validation.png)

## Fixed historical tests, net of10bps

| Strategy | 2024-02-01–2026-02-02 CAGR | Same window max drawdown | 2026-02-02–2026-10-01 cumulative return | Later max drawdown |
|---|---:|---:|---:|---:|
| G0 original linear-gain LambdaMART | 6.19% | −36.07% | 22.03% | −19.04% |
| G1 exponential-gain LambdaMART | **19.71%** | −39.91% | **38.14%** | −20.63% |
| Simple momentum | 26.88% | −36.84% | 67.03% | −39.17% |
| NDX price benchmark | 21.71% | −22.93% | 18.39% | −11.31% |

The last return column is **eight-period cumulative return, not CAGR**. Both windows have already been inspected in development; neither is an untouched holdout. Imported momentum/benchmark controls were SHA256-verified from the previous complete same-window/cost study. G0 saved rankings and all8 window/cost wealth curves reproduce the original-config controls.

G1 improves on G0 in both fixed windows, but still trails momentum. Old-window volatility rises28.86%→36.53%, beta1.14→1.54; later volatility39.49%→43.15%, beta1.15→1.59. Higher observed returns therefore cannot be attributed entirely to cleaner stock-selection skill.

![Actual complete wealth ledgers](figures/wealth_comparison.png)

Old-window mean common exponential NDCG10 rises0.3207→0.3821; common linear NDCG10 rises0.4709→0.4911, and observed later-best10 capture rises1.04→1.83names/month. Momentum is0.4356 exponential NDCG and1.83capture. Later G1 exponential NDCG is0.4680 versus G0's0.3806 and momentum's0.5451; later capture1.63 versus1.50/2.25. Broad RankIC remains lower for G1 than G0 in each outer window. Thus shortlist retrieval and whole-list ordering give different evidence.

G1's top1/5/10 positive-profit shares are10.06%/41.23%/67.90% in the old window and15.53%/49.81%/76.06% later. The later top five MU/MRVL/SNDK/KLAC/STX contribute95.77% of net gain. Gains remain concentrated.

## Real first later case and verification

The first later decision remains fixed at **2026-01-30**, holding2026-02-02–2026-03-02. G1 uses107 matured monthly groups, with latest training-label endpoint2026-01-02. It selects PLTR,CEG,APP,INTC,SHOP,CHTR,AVGO,MRVL,TEAM,QCOM. Actual net return is **−4.34%** versus G0−3.91%. TEAM later ranks101/101; CEG ranks2/101. This losing case is retained rather than replaced with a favorable example. `first_real_case.csv` contains all101 candidates and verified endpoint price returns.

- **134 tests pass**, including independent linear/exponential DCG arithmetic, proof of the single native objective change, invariance to altered future labels and the complete3-fold screen.
- All28 trained model artifacts are saved;22 outer models replay directly from native JSON on all evaluated rows with max score error2.98e-8, consistent with float32/CSV precision.
- Every label endpoint precedes fitting cutoff. Predictions read only eight decision-time features. Polluting outcome columns does not affect scores.
- All16 new portfolio ledgers complete and independently reconcile (maxwealth error3.56e-15). All256 actual trade selections match saved ranks, equal10% weights and contemporaneous raw membership intervals.64 period-return products independently reconstruct terminal wealth.
- 125 completed-run artifacts and1,330 prior/frozen files verify bySHA256. No raw input, prior model, source price, historical artifact, cost or portfolio size changed. No price fill, invented proceeds, synthetic performance or final-return selection.
- Missing raw outcomes remain explicit and are not used to filter prediction candidates. Pending September30,2026 scores have no complete subsequent outcome in the supplied snapshot. Source adjustment conventions, provisional membership/identities and S&P exit blockers remain unresolved.

## Comment on this path

**This is a justified, measurable direction for LambdaMART development.** It tests a specific report/code objective difference and produces consistent primary validation improvement plus stronger observed returns. It does not justify saying that the model is solved: broader ranking worsens, risk increases, profit concentration persists and the full screen fails. Retain G1 as a useful experimental candidate; do not replace frozen A or select new settings from these return curves.

**Decision: KEEP — useful experimental comparator.** The full advancement screen failed; this label preserves the comparison and is not model promotion.

The most focused next modeling test is label resolution: isolate five versus ten grades in this same original-feature rank:ndcg setup, with common evaluation gains and fixed parameters. It tests the measured top-bin ambiguity directly. The broader ranked recommendations and their limits are in `RECOMMENDED_PATHS.md`.

## Reproduce

From the repository root:

```sh
.venv/bin/python -m lab.objective_alignment
.venv/bin/python -m lab.objective_alignment_review
.venv/bin/python -m unittest discover -s tests -v
```

Training writes a new timestamped run. Review deliberately targets the preserved registered run above; it does not silently choose a winning run. The run contains all configurations, native objective flags, model JSONs, training fingerprints/cutoffs, full validation predictions, complete outer predictions, metrics, target audit, schedules, daily/trade/event ledgers, attribution, reconciliation, source snapshot and hashes. No runtime or fit defect required repair; one plot-label spacing change was presentation only.
