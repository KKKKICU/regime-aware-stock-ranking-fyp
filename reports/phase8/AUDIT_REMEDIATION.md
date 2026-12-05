# Phase 8 audit remediation — 14 November 2026

Parent: `77a0b73`. The full 18-issue register and its supporting source, independent calculations, provider tests, model/source gates and application records were inspected. Not every uncertainty is a software defect. The updated register classifies numerical, economic, methodological, presentation and reproducibility consequences separately.

## Implemented and verified fixes

**I08 — E2 presentation corrected.** `lab/research_labels.py` identifies the old `E2_semivariance` identifier as the negative-part co-moment proxy and explicitly distinguishes the later exact portfolio-downside experiment. The library displays the corrected name and warning in tables and path selection. The original identifiers remain in source downloads and scenario keys. The helper copies display frames; it does not change numerical values, selected stocks, weights, optimisers, metrics or source files. Historical reports and their older wording remain archived, with this current correction. This fixes interpretation; it does not claim the original proxy calculation was a broken solver.

**I09 — dependency constraints corrected.** Both `requirements.txt` and `requirements-ml.txt` now require scikit-learn >=1.7. This is the minimum supporting the actual `MLPRegressor.fit(sample_weight=...)` call, as documented in the [official API](https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPRegressor.html). Regression tests reject 1.6.1 and accept 1.7.0; the installed method exposes the parameter. The current 1.9.1 environment passes the suite. No packages or model weights were changed. The new environment record supplements the older tested-version reference; it does not silently replace that historical record or promise refit equivalence across every allowed version.

**I10 — active return and superiority claims qualified.** Every active application route now shows a shared source-convention qualification: provider research units do not certify dividends, legal-share quantities or realised investment returns. Previously inspected performance is exploratory and does not establish a superior or deployed model. The library retains its economic/predictive validity warnings. Old “total return” phrases in immutable source/report archives are explicitly interpreted as provider convention, not independently verified economics. This is a presentation mitigation; the underlying economic issue remains open.

**I11 — archival comparability made explicit.** The library no longer says all tables enforce a common comparison scope. Normalised portfolio comparisons retain study/market/cohort/period/cost controls. Every raw archive/source table gets an explicit notice that its rows may mix those contexts and are not a matched leaderboard. Diagnostic ranking tables remain distinct from investment-performance results. No aggregate ranking or harmonised metric is invented.

## What was deliberately preserved

The original sources, models, configurations, raw workbooks, ledgers, reports, catalogue and study pointers are unchanged. The primary historical dataset, transparent heuristic, fee and saved-decision defaults remain. No existing experimental result was regenerated, corrected numerically or promoted. No training or new price acquisition occurred.

The old operational study pins `lab/lseg_ui.py` and other numerical sources byte-for-byte. A first regression caught proposed module-description edits that would violate the frozen-input record. Those edits were reverted; the old guard remains intact. Active application qualifications live in a new presentation module and `app.py`, rather than weakening that guard or changing archived source. `remediation_tests_attempt_1.log` preserves the failure; the corrected tests pass.

## Executed checks

- Full suite: **344 tests passed** (335 prior tests plus nine Phase 8 regressions).
- Focused tests cover source-frame/numerical immutability, distinct proxy/exact labels, dependency compatibility, gate behaviour, qualifiers on all three data routes, archival notices, actual Phase 3 proxy warnings and frozen source preservation.
- The readiness utility actually checks the local source archive, all 41 Yahoo raw files, adjustment identities and source hashes. It emits gate failures rather than a fabricated model result.
- Original IR source identity is compared to its stated hashes; public Kaggle metadata is recorded separately, not presented as the original download.
- Application inspection is programmatic. Screenshots and visual/keyboard/mobile acceptance remain unverified if the locked device prevents access. A mechanical UI detector does not certify Streamlit usability.

## Residual issues

The updated register contains a row for each original issue, its fixability, required evidence and remaining consequence. Economic labels/units, WBA rights, JCI/LiLAC continuity, former-constituent coverage, source-use scope, nonrandom missing outcomes and human research-selection bias are not solved by these fixes. Individual study rows remain conditional where appropriate.

The practical outcome is a clearer and reproducible computational foundation with a blocked primary-baseline protocol, not another model experiment. `DATASET_FEASIBILITY_DECISION.md` explains the three sources; `BASELINE_PROTOCOL.md` declares the one reference and its evaluation tiers before any future fitting. No dataset met every primary ranking gate, so no new end-to-end FYP result is claimed.
