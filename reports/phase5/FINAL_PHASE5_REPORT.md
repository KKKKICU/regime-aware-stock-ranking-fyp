# Phase 5 — discovery findings, 11 November 2026

Phase 5 is complete as a bounded exploratory campaign. It **does not select a final model, freeze the architecture, or recommend rewriting the official FYP**. Seven distinct hypotheses were executed; two proposed fundamentals-model comparisons were blocked before fitting. There are 132 complete financial ledgers across costs, markets and windows, not 132 independent discoveries.

## 1. What genuinely new information was found?

Authentic SEC annual financial facts were retrieved and processed for Apple, acquired Splunk and Alphabet. They contain information different from stock momentum: revenue growth, profitability where the selected taxonomy supports it, operating cash flow relative to assets, and liabilities relative to assets. Values are joined to actual filing accessions and public-availability metadata. Later amendments are not available to earlier decisions.

For example, the information available by 31 December 2020 gives Apple annual revenue growth of 5.51% and net margin of 20.91%. Splunk has 30.83% revenue growth, but its margin is missing under the strict selected NetIncomeLoss rule. Missing margin must not be described as zero profit. These are source-case observations, not stock-selection results or evidence of a business growth ceiling.

The annual parser produced 240 Apple, 122 Splunk and 141 Alphabet field/accession records. These are not counts of distinct fiscal years. No usable annual facts were obtained for the Signature Bank case. Source coverage differs across issuers, including failed banks.

## 2. Which data sources proved feasible?

**SEC issuer-level acquisition and preprocessing worked. Full-universe integration did not pass its gate.** The official bulk ticker/CIK mapping URL returned HTTP 403. Its response was archived, not bypassed through a proxy or replaced with a current-survivor investment sample. A 64-record sample from the first historical index snapshots had already been selected by deterministic hashes, retaining dead and renamed RICs. Historical identity and usable stock-month coverage could therefore not be established for that sample.

The four issuer cases are separately declared source audits. They do not replace that sample. Their acquisition responses, access failures and exact processing code are retained.

**FRED/ALFRED vintage acquisition was blocked.** Both tested endpoints returned HTTP 400 requiring an API key. No revised present-day macro history was substituted. No paid services or new accounts were introduced. University entitlement to additional LSEG financial statements remains unverified. Only these two new provider families were investigated for integration.

Annual source processing uses USD values, annual 330–400-day flow periods, matched balance-sheet year ends, 10-K/10-K/A forms, and actual accession metadata. Availability is the later of filing day and acceptance day plus two complete later XNYS sessions. This is a conservative daily convention, not a claim of exact intraday timestamp calibration. Records without required acceptance evidence are excluded; quarterly flows and non-USD values are not silently combined.

## 3. Did new features improve existing ML approaches?

**Fundamentals: not determined.** No fundamentals model was trained because the identity/sample gate failed. The source audit cannot support a claim that financial statements improve or fail to improve predictions.

**Price-derived relationship features: mixed results.** Four rotation-invariant descriptors were computed from three principal components of the preceding 126 daily log returns of each month's current rankable universe. They measure common variance, residual momentum, residual volatility and average peer correlation. They contain no future prices or outcome-based peer selection.

At 10 bps, on the same 35 holdings from 1 November 2023 to 1 October 2026:

| Ridge inputs/target | S&P CAGR | Nasdaq CAGR |
|---|---:|---:|
| Existing eight inputs, original relative target | 39.86% | 38.31% |
| Existing inputs plus relationship descriptors | 29.64% | 46.00% |
| Existing inputs, within-month centered target | 28.47% | 40.60% |
| Existing inputs, native NDX-relative target | Not a distinct S&P change | 37.16% |
| Earlier S&P-ex-Nasdaq training, scored on Nasdaq | Not applicable | 23.64% |
| Frozen simple momentum control | 57.18% | 54.70% |

All are exploratory LSEG PriceClose/event outcomes, not certified total returns. Relationship inputs improve Nasdaq top-ranking NDCG from 0.4251 to 0.4458, but do not establish consistent whole-ranking or cross-market improvement. S&P NDCG is nearly unchanged while economic returns decline. Adding a representation is not the same as adding independent economic information. Equal-month forecast MSE remains close to the earlier training-mean baseline; target-specific error tables are saved separately, and MSE against centered or native targets is not presented as a common-target accuracy comparison.

## 4. Were different learning objectives more suitable?

No uniformly superior target emerged. Centering the training target improves mean whole-ranking Rank IC in both markets but reduces S&P Top-10 return and NDCG. Target suitability depends on the decision and evaluation metric; an improved global ordering statistic does not automatically improve the purchased ten stocks.

The Nasdaq benchmark question has an exact answer for monthly grades: subtracting a different **common** index return preserves within-month ordering. Five- and ten-grade labels were identical for all 116 supported Nasdaq monthly groups. A separately named LambdaMART fitted to these same grades would duplicate training, not test a meaningful new ranking target.

A pooled regression can change because the month-level target component changes. The native-relative Ridge test was therefore executed; its 37.16% CAGR does not improve the 38.31% SPX-relative control. Older labels and results remain unchanged.

## 5. Did a new approach add value beyond momentum?

No new predictive learner demonstrated a consistent return advantage over momentum. The strongest new relationship result is market-specific. Transferring earlier S&P-only training rows to Nasdaq lowers return and produces negative mean Rank IC. Historical issuer overlap is explicitly recorded: the transfer study is not an unseen-company or independent-market test.

Some allocation approaches improve selected risk outcomes, but that is not improved stock ranking or proof of alpha. Positive mean-return comparison intervals generally include zero. Paired uncertainty intervals use 1,000 circular-block resamples with block length three and seed 42. They are descriptive and not adjusted for the wider history of model development.

## 6. Did unsupervised analysis reveal actionable relationships?

It revealed reproducible common and residual return structure. A separate time-Gram eigendecomposition independently reproduces all 244 monthly PCA calculations. Future-price and security-order isolation tests pass.

The relationship portfolio's top five securities contribute 49.20% of net gain in S&P and 60.00% in Nasdaq; the corresponding existing Ridge shares are 53.66% and 69.50%. Gains remain concentrated despite that difference. Earlier-data feature correlations, calendar returns, period profit decomposition and state slices are saved. The negative-trend slices have only six S&P and eight Nasdaq months; they are descriptive, not a fitted switching rule.

That establishes a working representation, not stable business peer groups or causal factors. Its inconsistent predictive transfer prevents calling the relationships reliably actionable. PCA factors can capture statistical co-movement without identifying industries, news explanations or business mechanisms.

## 7. Did adaptive strategies add value after costs?

No improvement over the matched static mixture was established. Three frozen experts—LambdaMART, Ridge and momentum—receive capital either equally or through a fixed multiplicative weighting rule using the latest 12 **matured** expert holding-period outcomes. All feedback endpoints precede the decision date.

The adaptive and static portfolios start with fresh identical capital on the same 22 later holdings. CAGR is 42.33% versus 42.54% in S&P, and 53.72% versus 54.57% in Nasdaq. These must not be mixed with 35-period results. The portfolios can contain up to 30 names because they combine expert holdings, rather than pretending to be a new Top-10 ranker. Actual costs apply to net aggregate stock trades; isolated sleeve fees are not added again. The earlier expert feedback stays at the declared 10-bps convention across fee sensitivities, isolating the cost of executing a fixed signal rule.

## 8. Which techniques improved downside-risk outcomes?

A fixed three-factor covariance estimator improves Nasdaq LambdaMART allocation relative to equal weighting: CAGR 46.24% versus 40.39%, maximum drawdown 28.65% versus 40.78%. However, the full Ledoit–Wolf covariance control already gives 44.11% and 28.80%. Much of the gain is allocation itself, rather than uniquely discovering three factors. S&P factor allocation gives 22.15% CAGR versus 25.71% equal weight, with only a small drawdown difference.

Original E2 remains a distinct comparison: Nasdaq 48.18% CAGR and 30.70% drawdown. E2 and the new factor method do not dominate each other on both measures. None replaces the original portfolio.

Capped equal-risk-contribution allocation was also tested. Exact equal risk holds before the 1–20% weight projection; after projection, it is explicitly a capped approximation. Risk shares and constraint effects are saved, rather than claiming perfect parity.

In the 2022 Nasdaq momentum transfer, equal weight loses 35.60%; factor allocation loses 26.09%; fixed 50% exposure loses 18.98%. In S&P, equal-weight momentum gains 1.69%, while factor allocation loses 3.38% and full covariance loses 6.82%. Protection is contextual, and reduced exposure remains a strong simple control. These comparisons do not establish crash prediction or perfectly matched future risk.

Broad-market measures can miss losses in a concentrated basket because index and selected-stock exposures differ. This phase measures relationships and risk budgets; it does not assert that a particular loss was foreseeable. Phase 4's persistent alarms and missed recoveries remain relevant negative evidence.

## 9. What failed, and what does it teach us?

- The SEC mapping request failed even though company-facts requests succeeded: endpoint access and historical integration are different gates.
- Signature's annual fact coverage failed: free source coverage cannot be assumed for every former security.
- Strict taxonomy leaves some concepts missing: a plausible financial label is not permission to substitute another accounting measure.
- Macro access required a credential: current revised data are not an acceptable silent replacement.
- Relationship features failed to improve both markets: latent co-movement is not automatically portable predictive information.
- Native benchmark and centered-target changes did not provide a general cure.
- More training data from a different universe did not generalize better.
- Online weighting did not beat its static control.
- Risk improvements were not universal and did not dominate simple lower exposure.

Three source-audit implementation issues were corrected: a temporary-script import path, pre-2009 metadata outside the local exchange-calendar range, and NaN serialization in JSON evidence. Failed logs were preserved. Regression tests cover old metadata and annual/unit filtering. Financial experiment outcomes were not replaced to hide these failures.

## 10. What remains unreliable or unresolved?

Previously inspected history remains exploratory. There is no newly established untouched stock-model evaluation period. New historical filings do not create one.

LSEG price adjustment/share units, dividend omission, identity limitations, membership gaps and missing training outcomes remain unresolved. Reviewed portfolio exits do not automatically repair raw learning labels. The longer Nasdaq 2022–23 BIIB valuation blocker remains explicit; it was not filled or skipped. LambdaMART was not fabricated into 2022 without its required training history.

There are only 35 recent, 12 stress and 22 adaptive holdings in the respective comparisons. Stock, date and market dependence, model-selection history and concentration limit claims. Passing accounting tests does not prove investment skill. Factor methods were not fully matched on future realized risk; the simple controls expose trade-offs rather than identify causal alpha.

## 11. Does the evidence support maintaining the research direction?

Comparative ranking and risk-aware decision research remains feasible. The evidence does not require a guaranteed LambdaMART win, but neither does it justify abandoning LambdaMART solely because momentum remains strong. This phase does not finalize the primary model or research question.

## 12. Which alternative directions are more or less promising?

A genuinely availability-aware financial-information extension remains promising but data-dependent. Statistical relationships are useful for risk interpretation, with mixed predictive evidence. A new financial-data-quality/decision-reliability study could reuse the source gates and accounting infrastructure, but would require its own controlled design.

Broad deep-learning, graph or news expansion is less justified without a new usable representation and sufficient independent history. No alternative official FYP direction is selected here. Any later changes to objectives, population, targets or primary construction require an explicit methodological account and the appropriate academic discussion.

## 13. What experiments should be avoided?

Avoid another unbounded model/parameter search, repeating the existing Top-K/buffer/ES/regime grids without a new hypothesis, duplicate ranker fits under constant monthly benchmark shifts, and assembling the best historical components into a purported final winner. Do not discard acquisition/bank cases, infer missing prices or fill current fundamentals backward to make a source gate pass.

## 14. Most worthwhile next questions

1. Can a dated, auditable historical issuer mapping be obtained for the already registered source sample, including former securities?
2. With that gate passed, does a small annual-information family add value beyond the same model with price inputs and **availability-only** controls?
3. Do the relationship and covariance findings persist on new reconciled observations under the fixed procedures?
4. Can recommendation reliability be assessed with honest coverage-performance evidence rather than explanations alone?

These are opportunities, not a final architecture. Additional tuning of this phase's best-looking curve is not the next justified step.

## 15. Code, tests, artifacts and reproducibility

- Main: `artifacts/phase5/20261111T094838716260Z`, 108 complete cost cases.
- Stress: `artifacts/phase5_stress/20261111T095111375779Z`, 24 complete cost cases.
- Source archives: `data/phase5_sec/20261111T094206482254Z`, `data/phase5_sec_cases/20261111_source_audit`, and `reports/phase5/sources/`.
- Independent verification: 96 model equations, 96 prediction replay groups, 244 PCA decisions, 492 weight checks, 132 ledgers, 3,600 orders, 44 online budgets and six stress-control matches. Maximum score error is zero; maximum wealth error is approximately 7.99e-15.
- Fit records report 36.15 seconds of model fitting and peak process RSS 425.72 MiB. This is not total campaign runtime or whole-machine memory. Two CPU threads per execution process; no new model dependencies.
- **220 tests passed** in the final full suite: the 209-test baseline plus eleven new regression/helper cases. Source repairs include old-metadata calendar handling and annual/unit filtering.
- The per-case register includes all completed cases and the two source-blocked model hypotheses. Costs, configurations, cutoffs, source hashes, saved models, failures and scripts remain available.
- Exact replay, run, test and app commands are in `RESULTS.md`. The application default and official IR remain unchanged. Current commit status is reported with the final delivery. Cached SEC replay now preserves existing compressed source bytes and rejects changed derived facts; the exact original parser snapshot is archived with its hash.

## Supporting evidence

- [Research inventory and methodological sources](RESEARCH_EXPLORATION.md)
- [Detailed data gate](DATA_FEASIBILITY.md)
- [All financial comparisons](comparison.csv)
- [Common ranking metrics](ranking_comparison.csv)
- [Paired uncertainty](paired_uncertainty.csv)
- [Contribution concentration](concentration.csv)
- [Verification](verification.json)
- [Source/code/report hashes](REPRODUCIBILITY.json)

Primary references motivate hypotheses rather than guarantee results: [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), [ALFRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html), [Gu, Kelly and Xiu](https://www.nber.org/papers/w25398), [risk budgeting](https://docs.mosek.com/portfolio-cookbook/risk_parity.html), and [online portfolio learning](https://www.schapire.net/papers/HelmboldScSiWa98.pdf). Documentation and abstracts were consulted; no claim is made to have replicated every cited paper.
