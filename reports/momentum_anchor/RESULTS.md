# A trained momentum-starting LambdaMART, executed on supplied LSEG data

**Implemented, executed on real supplied exploratory data, independently reconciled.** Run: `artifacts/momentum_anchor/20261101T100324115767Z`. This experiment builds a genuine new ranker and tests its learned corrections. It improves the original model's observed return, but does **not** beat simple momentum, and its higher return comes with more risk and concentrated gains.

## What was built and why

Previous work already tested momentum feature subsets, static post-fit score blends, bounded tree configurations and market-state features. Repeating those would add little. The [registered plan](PLAN.md), written before training and evaluating the later window, tests one different formulation: **start from the decision-time momentum ranking, then train LambdaMART to correct it**. The prior enters the ranking loss during training through XGBoost `base_margin`; it is also supplied during prediction. This supported mechanism is described in the [official XGBoost documentation](https://xgboost.readthedocs.io/en/stable/prediction.html#base-margin). Installed XGBoost is 3.4.1; the current online stable documentation may have advanced.

M0 calls the existing original ranker fitting function: eight original price/risk features, `rank:ndcg`, five linear grades, 100 trees, depth3, learning rate0.05, original topk pair sampling and seed42. M1 uses exactly those parameters and training rows, adding only a centered percentile of 12–1 momentum as its initial score. The percentile uses every eligible candidate in that decision group before missing training labels are removed. Margin scale is fixed in the plan, not selected from returns. The model learns actual tree splits and leaf weights from matured past outcomes; securities are selected by its resulting scores, not by a manually entered list.

The original feature definitions, SPX-relative holding-period target, full PIT candidate policy, quarterly refits, monthly Top10 equal weights, next-session-close execution and 0/5/10/25-bps accounting are preserved. Depth3 is the saved Nasdaq setting for 2024 and 2025, carried forward without new tuning. Source files, original A, old studies and all saved historical results remain unchanged.

## Results: original window and additional later cases

**Previously inspected window: 2024-02-01–2026-02-02, 24 decisions, 10 bps**

| Strategy | Cumulative return | CAGR | Annual volatility | Maximum drawdown | Gross turnover sum |
|---|---:|---:|---:|---:|---:|
| M0 original configuration | 12.78% | 6.19% | 28.86% | −36.07% | 35.69 |
| M1 learned momentum correction | 23.51% | 11.11% | 33.63% | −36.46% | 21.79 |
| Simple momentum | 61.14% | 26.88% | 36.04% | −36.84% | 13.33 |
| NDX price benchmark | 48.25% | 21.71% | 20.99% | −22.93% | 1.00 |

M0 reproduces the original frozen scores within **9.85e-17** and all four cost-level wealth curves within the registered tolerance. M1 therefore changes a real trained learning formulation on the same inputs rather than benefiting from a shifted control or accounting convention.

**Additional completed window: 2026-02-02–2026-10-01, eight decisions, 10 bps**

| Strategy | Eight-period cumulative return | Annualized daily volatility | Maximum drawdown | Beta | Gross turnover sum |
|---|---:|---:|---:|---:|---:|
| M0 original-config continuation | 22.03% | 39.49% | −19.04% | 1.15 | 11.94 |
| M1 learned momentum correction | 29.02% | 50.79% | −32.18% | 1.94 | 8.22 |
| Simple momentum | 67.03% | 64.62% | −39.17% | 2.44 | 4.74 |
| NDX price benchmark | 18.39% | 21.16% | −11.31% | 1.00 | 1.00 |

These are **eight-period cumulative returns**, not annual returns or the paper's 35.9% statistic. All eight available complete additional periods were included. The source bounds determine the endpoint; no ending date was chosen from wealth. Earlier monitoring inspected some 2026 prices, so this is a new ranking evaluation extension, not a pristine untouched confirmation sample. Eight months do not establish durable predictive skill.

![Actual wealth curves](figures/wealth_comparison.png)

M1's later selections overlap momentum by **7.00/10** names on average versus M0's **2.63/10**. It wins only **3/8** monthly return comparisons with M0; the April30 decision's holding period is its largest improvement. The M1 later top five contributors, MU/STX/WDC/SNDK/MCHP, explain **72.73% of positive stock profit** and **148.15% of net gain**, with losses elsewhere offsetting winners. This is not broadly distributed evidence of better selection.

## Did it rank future winners better?

| Window | Strategy | Mean NDCG@10 | Mean Rank IC | Mean observed later-best-ten capture |
|---|---|---:|---:|---:|
| Original 24 months | M0 | 0.4709 | 0.0069 | 1.04/10 |
| Original 24 months | M1 | 0.4702 | −0.0060 | 1.46/10 |
| Original 24 months | Momentum | 0.5428 | 0.0244 | 1.83/10 |
| Later eight months | M0 | 0.5017 | 0.0543 | 1.50/10 |
| Later eight months | M1 | 0.5135 | 0.0440 | 1.38/10 |
| Later eight months | Momentum | 0.6318 | 0.0617 | 2.25/10 |

The corrections do not consistently improve broad ranking quality. Earlier validation is mixed: M1/M0 NDCG10 is 0.4741/0.4758 before2024, 0.5160/0.5058 before2025 and 0.5054/0.5028 before2026. The corresponding M1 Rank IC is −0.0077, 0.0578 and 0.0011. No result changed the configuration.

Four raw outcomes remain missing among the 3,218 evaluated candidate-months: Splunk2024-02, ANSS2025-06, AZN2025-12 and EA2026-07. They remain candidates at prediction time; only missing matured targets are excluded from fitting and observed-outcome diagnostics. All selected portfolios complete with the reviewed economic exit engine. Unknown ranking outcomes are not silently treated as losses or successes; `missing_outcomes.csv` preserves them.

## A real case, including a losing decision

The **first** later decision was fixed in advance: January30,2026, with execution February2 and holding end March2. Its M1 model used **10,871 earlier security-months in 107 monthly groups**, with last label ending **January2,2026**. There are **101** eligible candidates; the fitted model contains **100 actual trees and 688 learned split nodes**.

M1 selected APP, EA, PLTR, INTU, WBD, LRCX, MU, INTC, WDC and STX in score order. It returned **−5.24% after costs** (−5.14% gross endpoint mean) and captured **zero** of the observed later best ten. M0 returned −3.91%, momentum −6.15% and benchmark −2.99%, using the same ledger-period boundary treatment. This case is retained because it is the first case, regardless of its result.

![Real model components and later losses](figures/first_real_case.png)

Reloading the actual native XGBRanker JSON and predicting directly from that case's features and recomputed prior reproduces its saved scores within **2.93e-8**, consistent with single-precision model inference and serialized feature precision. Permuting feature rows changes those scores materially. Scores are arbitrary ranking units, not predicted percentage returns. The saved native splits, feature inputs, momentum prior, learned correction, training cutoff, score, rank and later outcome are all inspectable in `first_later_case_all_candidates.csv` and the run's model files.

The model also scores the final supported September30,2026 decision on **95** eligible complete-history candidates, using its scheduled July31 fit. Those predictions are saved as **pending outcomes**. Prices end October6 and cannot establish the complete next holding-period result. This is not a live November forecast.

## Checks that address fabricated or leaked results

- Rebuilt the monthly panel with the existing engine. All **10,988** overlapping frozen rows/features/labels reproduce; the extension adds **807** candidate-months. No fill or substitute feed.
- The full test suite passes **130 tests**, including strict label maturity, full-candidate prior calculation despite missing outcomes, native model reload and invariance to changed future labels/outcome columns.
- Recorded **28** fitted model artifacts: 22 outer fits and six earlier-validation fits. Predictions use only eight decision-time features and the contemporaneous prior. Input features match calculations from prices physically truncated at January2024, January2026 and September2026 decision dates.
- All **32** full cost/window/strategy ledgers independently reconcile shares/cash/events/trades with max wealth error **3.56e-15**; costs reduce wealth monotonically.
- Independent period attribution reconstructs terminal wealth and checks actual10-bps trade selections and membership against saved scores and raw observed membership intervals.
- SHA256 verification confirms **157** saved run artifacts and **1,172** original/frozen files. No performance claim uses synthetic fixtures.
- The unusually strong later momentum result prompted a source audit: **506 staged observations across281RIC/date keys** and **nine actual cells in the immutable NDX workbook** match the panel exactly. Large examples include NBIS2026-08-12 (193.23→259.20) and MRVL2026-06-02 (219.43→290.79). Full held moves above15% and source coordinates are retained. This confirms ingestion/source lineage; it does **not** certify the provider's split/dividend/share-unit conventions or give a news explanation.

Known data limits remain: price-close/event-based research rather than certified total returns; provisional identity/membership evidence; missing raw outcomes; assumed10bps costs; a short and partly inspected later interval. The S&P frozen exit blockers were not bypassed to claim an additional model result.

## Decision and next model question

**KEEP — useful experimental comparator.** The model is real, trained and reproducible, but the evidence does not establish that its learned corrections add value to momentum. Higher return over M0 is accompanied by higher risk, concentrated profits and mixed ranking diagnostics. Do not select a margin strength or new tree parameters from these results.

The next model question is whether earlier chronological validation can identify when learned corrections should be trusted, rather than always applying them. That would require its own fixed rule and later evaluation; the current run supplies a working implementation and genuine cases, not a validated adaptive gate.

## Exact reproduction

From `/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab`:

```sh
.venv/bin/python -m lab.momentum_anchor
.venv/bin/python -m lab.momentum_anchor_review
.venv/bin/python -m unittest discover -s tests -v
```

The first command creates a new timestamped real-data training/backtest run. The review intentionally targets the completed registered run above, so it verifies the same saved evidence. Run outputs include the extended processed panel, full predictions, pending case, all model JSONs/cutoffs/parameters/fingerprints, validations, ranking diagnostics, schedules, ledgers, costs, contributions, reconciliation, source snapshot and SHA256 manifest. Review outputs include figures, monthly net returns, native first-case replay, raw/staged price checks and source coordinates. Failed execution/source snapshot are preserved separately; see `debug_attempts.md`.
