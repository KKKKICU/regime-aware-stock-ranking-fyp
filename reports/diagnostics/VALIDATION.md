# Forensic diagnostic validation — 2026-10-16

96 tests pass (88 existing +8 forensic). New checks cover future-price isolation in states, fixed thresholds, natural negative IC direction, intact monthly horizons, no fitting API calls, boundary-aware additive wealth attribution, prediction-file hash tampering detection and SPX-relative execution-endpoint label reconstruction.

Actual-run checks: all8 saved Nasdaq A models reproduce predictions; native SHAP sums reproduce model scores, interaction rows sum to SHAP; raw targets reproduce from frozen endpoint prices (maximum error1.11e-16). Full wealth-gap attribution reconciles to momentum terminal wealth minus A within7.67e-15. Both strategies' net holding-period return products reproduce saved final wealth.1,246 frozen input files match before/after hashes;1,215 original manifest-listed artifact hashes independently verify. Counts differ because the latter omit some manifests and later supplemental files.

108 monthly cross-sections ×8 features;98–106 observed labels per cross-section. Earlier fitting-history summaries use83 matured groups; December2023 is retained as boundary_unmatured, never silently included as first-fit training information.24 final-test decisions. Raw-label missingness is retained; economic selected-stock returns use explicit reviewed exits without rewriting labels.

Ten diagnostic figures rendered and visually inspected. Tables distinguish net percentage returns from additive wealth contributions and decision dates from holding periods. All states use decision-time historical prices. No model fitting, threshold tuning, sector fabrication or Experiment C implementation occurred.

Limitations: earlier model explanations are predominantly in-sample candidate explanations, not a historical OOS record; native SHAP and raw IC are descriptive/noncausal; conditional mean bootstrap intervals on within-state sequences are secondary to chronological state-contrast intervals. Confidence intervals are exploratory and not multiplicity-adjusted. Price-adjustment and missing-outcome limitations inherited from the original study remain.
