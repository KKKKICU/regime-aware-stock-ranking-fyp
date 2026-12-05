# Method-to-literature traceability

Reviewed 2026-10-15. Literature supports principles and algorithms; the event hierarchy and availability experiment are project-specific operational choices. No claim of exact paper replication is made.

| Project decision | Primary reference | What the reference establishes | Project adaptation / fidelity |
|---|---|---|---|
| Tree learning to rank | [Burges (2010)](https://www.microsoft.com/en-us/research/publication/from-ranknet-to-lambdarank-to-lambdamart-an-overview/) | LambdaMART is the boosted-tree realization of LambdaRank-style ranking gradients | Actual XGBRanker rank:ndcg; monthly stocks replace document queries. Algorithm-family match, not exact implementation replication |
| Cross-sectional portfolio ranking | [Poh et al. (2020)](https://arxiv.org/abs/2012.07149) | Learning-to-rank can improve ranking and portfolio results in their cross-sectional momentum study | Motivates comparison to heuristic/regression; does not establish that this dataset, long-only Top-10, costs or folds will outperform |
| Missing delisting outcomes | [Shumway (1997), author copy](https://www.tylergshumway.org/Shumway-DelistingBiasCRSP-1997.pdf) | Missing delisting returns can materially bias historical stock returns | Project operationalizes bias control through a reviewed event register, explicit proceeds and hard stops; paper does not prescribe this exact hierarchy |
| Empirical Nasdaq sensitivity | [Shumway & Warther (1999), author copy](https://www.tylergshumway.org/Shumway-DelistingBiasCRSPs-1999.pdf) | Examines missing Nasdaq delisting returns and a −55% treatment for performance-related missing outcomes | Restricted hypothetical SBNY/SIVB first-missing-session sensitivity, not acquisition consideration, not NYSE FRC and not observed recovery. Timing/mapping is a project adaptation |
| Native missing predictors | [Chen & Guestrin (2016)](https://arxiv.org/abs/1603.02754), cited in approved report | Sparsity-aware tree learning provides learned missing-value routing | B keeps NaNs and records tree missing-child directions; installed-version tests verify behavior. Does not prove young-stock profitability or solve missing labels |
| ML portfolio context | Gu, Kelly & Xiu (2020), *Empirical Asset Pricing via Machine Learning*, cited in the approved report | Economic use of ML predictor relationships and out-of-sample asset-pricing evaluation | Context for ML comparison only. It is not asserted to prescribe this missing-history rule, indicator set or event accounting |
| Ranking API and groups | [XGBoost official ranking documentation](https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html) | rank:ndcg implements LambdaMART; observations belong to query groups and outputs are ranking scores | Sorted decision/ticker rows with group sizes; no expected-return/probability interpretation |
| Native NaNs | [XGBoost official FAQ](https://xgboost.readthedocs.io/en/stable/faq.html) | Tree boosters support missing values and learned default branches | Native NaN and explicit indicators are tested separately on earlier validation. Final-test performance never selects the primary B design |

The current stable online documentation reports version 3.4.2; the project uses **3.4.1**, verified locally and in artifacts. Do not substitute documentation defaults for inspected saved configuration. Author-hosted Shumway PDFs were consulted in the earlier literature investigation; later network retries timed out. URLs are retained and the empirical sensitivity remains labelled a literature-informed hypothetical, not newly observed data.

No dedicated finance missing-characteristics paper was located among the approved report's references. Chen–Guestrin supplies algorithmic support and Gu et al. supplies ML-finance context; neither validates this exact availability design. This is an explicit literature gap rather than an invented citation.

## Report → development → final implementation

| Investigation Report design | State before this continuation | Final state | Reason | Evidence type |
|---|---|---|---|---|
| Provisional fixed survivor sample | Broader LSEG historical membership, incomplete terminal outcomes | Same PIT universe; explicit reviewed event replay | Better historical data became available after the report identified the limitation | Source workbook hashes, membership reconciliation, fidelity audit |
| Incomplete former constituents | Former/dead RIC prices imported with gaps | Missing prices remain visible; 120 affected periods audited | Avoid survivor filtering or invented exits | Canonical register, isolated replay and first-failure records |
| Corporate-action data gate | Event engine checkpointed but no completed replay | 65 affected periods reconciled; 55 unresolved | Separate evidence-backed accounting from unknown proceeds | SEC/company sources, event journals, independent reconciliation |
| Complete-case ranking | Original eight predictors and frozen A predictions | A preserved; separate native-missing B | Test coverage robustness without replacing primary RQ1 | Predeclared design, validation-only ablations, saved models |
| Regime/reliability research | Volatility-target exposure extension; no full RQ3 | Preserved, not falsely relabelled as exact RQ2/RQ3 | User froze methodology; missing proposed components remain explicit | Report/code classification table |

The development stage improved the dataset after the Investigation Report identified these limitations. The approved document has not been rewritten retrospectively. Improvements do not erase the documented target, gain, feature, fold and reliability differences.
