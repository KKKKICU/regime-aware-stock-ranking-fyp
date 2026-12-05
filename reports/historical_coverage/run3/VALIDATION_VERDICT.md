# Historical membership and ML coverage verdict

**Numerical coverage validation completed. Economically certified ranking comparisons remain BLOCKED.**

This is the exploratory changing-index LSEG population, not the approved fixed-survivor/SPY IR population. No training, predictions, backtests, downloads or source edits were performed.

## Source-supported periods

| Market | Source anchor | Monthly decisions | Months | Change-query cutoff |
|---|---|---|---:|---|
|sp500|2015-12-31|2015-12-31 through 2026-09-30|130|2026-10-01|
|ndx|2016-12-31|2017-01-31 through 2026-09-30|117|2026-10-01|

S&P starts at its2015-12-31 snapshot; the2015 prices are feature history, not a full2015 membership history. Nasdaq has no usable2015 snapshot; its2016-12-31 anchor is after the2016-12-30 trading month end, so its first supported monthly decision is January2017. No October2026 month-end decision is invented. Prices end2026-10-06; the last monthly label needs later prices and remains unavailable.

Complete checkpoints reconcile to exact mapped source rows. Between them, reconstruction is conditional on source event completeness. Known contradiction windows are flagged; undiscovered gaps and provider announcement/delivery timing remain unknown. No entire monthly population is certified complete. A snapshot reset is not an inferred historical transition date.

## Coverage of observed reconstructed candidates

| Market | Observed key-months | Eight features | Conditional candidates | Mechanically eligible labels | Economic labels | Months with >=15 conditional candidates |
|---|---:|---:|---:|---:|---:|---:|
|ndx|11984|11895 (99.26%)|11874|11761|0|117/117|
|sp500|65590|64035 (97.63%)|63851|63247|0|129/130|

The denominator is membership-driven, never selected by prices or returns. Possible extra members are separate uncertainty rows; NULL named source slots are non-additive and are not fabricated securities. Conditional candidates require observed membership not in a known uncertainty window, an acceptable dated vendor-key scope and all eight production features; they are not economically verified recommendations. The15-candidate diagnostic is the existing Phase6C comparison floor, not proof of full-universe coverage.

## Former and current exact-key coverage

| Market | Retrospective stratum | Key-months | Feature coverage | Label price-path coverage |
|---|---|---:|---:|---:|
|ndx|CURRENT_STATUS_UNKNOWN_PARTIAL_SNAPSHOT|118|100.00%|95.76%|
|ndx|FORMER_OR_NONCURRENT_EXACT_KEY|3930|98.42%|99.24%|
|ndx|LATEST_OBSERVED_CONSTITUENT_KEY|7936|99.66%|98.78%|
|sp500|FORMER_OR_NONCURRENT_EXACT_KEY|11157|93.68%|95.17%|
|sp500|LATEST_OBSERVED_CONSTITUENT_KEY|54433|98.44%|98.60%|

ndx: former/noncurrent exact-key feature coverage is lower in 50/116 comparable months; mean within-month difference -1.16% and median +0.00%. This is a descriptive availability imbalance, not a performance or causal estimate.

sp500: former/noncurrent exact-key feature coverage is lower in 125/129 comparable months; mean within-month difference -4.18% and median -4.05%. This is a descriptive availability imbalance, not a performance or causal estimate.

These strata concern exact vendor keys at the source cutoff, not whether a company is alive. Exchange aliases, renamed issuers and multiple classes can cross strata. Current status of unconfirmed keys at a partial checkpoint is UNKNOWN. Dead-style suffixes are a separate column. The comparison is retrospective descriptive coverage; it is not used to choose candidates. Year/month counts are available for checking calendar composition. Lower former-key coverage demonstrates data-availability imbalance, not a causal estimate of its performance effect. Survivorship and selection bias are reduced by enumeration but not eliminated by deleting missing rows.

## Membership and identity exceptions

The five named NULL Nasdaq rows are retained as unresolved source slots, each with its company name and original worksheet row in membership_exceptions.csv and security_month_eligibility.csv. The partial2026-09-30 snapshot contributes its known positives but does not remove absent keys from reconstruction. Their name-to-RIC correspondence is not guessed. Empty2015, unmatched leavers, snapshot-only transitions, source collisions and quarantined predecessor/share-class rules remain in the exception/evidence files. Existing quarantined LUMN exchange continuity is not silently activated.

Raw names/RICs are not permanent instrument IDs. Identity flags distinguish approved dated rules, ordinary dated snapshot/event keys and explicit quarantine. source_row_rule_admitted refers only to the reviewed rule on that source row; it is not global or historical-cohort admission. A rule blocked solely by missing prices is reported separately from the price flag; old experiment admission is unchanged. Corporate-action count columns count source reference rows, possibly duplicated across exports, not certified distinct economic events. No price splice or same-issuer/share-class inference is made.

## Labels, frozen comparisons and external evidence

75008 conditional labels have a complete positive stock/SPX daily path, known next-execution-close endpoints and no known registered transition inside the label. **0 labels are certified economically interpretable under the available full source evidence.** This does not prove all price changes are wrong; it means supplied PriceClose conventions, complete adjustment factors, quote currency/legal share units and same-claim outcomes are not certified. Source prices are not labelled total returns. No sample target return was manufactured.

Frozen comparison audit: 240 saved model-month groups, 184 with identical conditional candidate populations; 0 enabled economic comparisons. Candidate differences are listed separately from the economic block. Existing models are not refit. A matching population alone does not certify their training or evaluation labels.

Still required: targeted dated membership/identity evidence for the listed exceptions; exact missing historical quote keys and interior gaps where needed; same-vintage adjusted/unadjusted price pairs and complete applicable action-factor/currency metadata; defensible legal-share and exit outcomes where labels/portfolios cross those events. Existing benchmark price levels and many former-security histories already exist—do not request everything again. WBA rights and financial-issuer gates are separate from an earlier otherwise-valid price-only label.

**Single most useful next action:** obtain and validate the already specified bounded11-security LSEG price-unit/factor evidence through the existing Phase6C validator. It is the common economic-label blocker; further algorithm searches cannot resolve it. Full-index membership ambiguities must still be resolved before claiming full-universe confirmation.

## Interpretation and reproduction

All eight availability flags mean the unchanged feature_frame actually emitted a finite value; its253-positive-session complete-case gate is preserved. Individual shorter horizons do not override it. Label availability is checked independently of feature availability, using every daily session and exact execution-close endpoints. Future missing outcomes never remove an observed member from the coverage table. Permanent IDs, tradeability and decision-time delivery are not certified by this audit.

Source hashes/field metadata, raw/staging lineage, scalar feature checks and actual command receipts are separate evidence. Read verification.json, snapshot_reconciliation.csv, event_reconciliation.csv, membership_exceptions.csv and frozen_comparison_prerequisites.csv. security_month_eligibility.csv contains reasons and source-row references; former_current_coverage.csv provides yearly strata. The source workbooks remain local; no licensed workbook was attached to a remote review context.

Run from repository root using the existing task runner and a new output directory:

```sh
.venv/bin/python -B tools/run_review_task.py .codex/tasks/historical-coverage-001.json reports/historical_coverage/reproduction-unique
```

The receipt records exact commands, statuses, code diff and hashes. Passing tests establish mechanics, not economic conventions or academic scope approval. Independent review is recorded separately.
