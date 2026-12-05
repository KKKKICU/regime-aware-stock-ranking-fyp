# Reproduce FINANCIAL-INFO-1

Repository: `/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab`.

Original parent: `1e6fcc0`. Financial source snapshot: `data/financial_information/20261112T045125Z`. Reviewed run: `artifacts/financial_information/20261112T052330989321Z`. Failed, pre-fit directory attempt retained: `artifacts/financial_information/20261112T052309931806Z`.

The existing `.venv` was used; no dependencies were installed. Recorded versions: numpy2.5.3, pandas3.0.6, scikit-learn1.9.1, xgboost3.4.1. Models use two threads and seed42. `registration.json` and copied execution modules preserve exact settings, source hashes and parent; package versions are recorded, not proof of cross-platform binary determinism.

## Read and verify existing results, without training or network access

```bash
cd '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab'
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.financial_review preflight
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.financial_review review artifacts/financial_information/20261112T052330989321Z
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.financial_report artifacts/financial_information/20261112T052330989321Z
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests -v
```

The reviewer reproduces both validation/outer saved predictions, independently solves Ridge normal equations, verifies cutoffs/candidate equality/source hashes, and re-reconciles every saved full/prefix ledger and order. The reporting command regenerates the same sprint's reports and refreshes its manifest; it does not retrain or overwrite older studies.

## Independently rebuild processed financial data from cached bytes

```bash
OPENBLAS_NUM_THREADS=2 PYTHONPATH=. .venv/bin/python data/financial_information/20261112T045125Z/rebuild_source.py
```

This uses a temporary output directory, reads the immutable cached raw sources and approved dated identity decisions, and compares seven output hashes against the preserved processed snapshot. It does not fetch new SEC responses or overwrite the financial panels. The seven exact matches are recorded in `rebuild_verification.json` and `reports/financial_information/cached_rebuild.log`.

## Execute the same bounded model comparison into a NEW run directory

```bash
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.financial_experiment data/financial_information/20261112T045125Z
```

The command prints a fresh `artifacts/financial_information/<timestamp>` path. Substitute that actual printed path in the `review` and `financial_report` commands above. It refuses existing saved-model overwrite, verifies the data before training, and does not tune or choose an arm from resulting returns. Existing source snapshot and earlier experiment artifacts are preserved. Native ranker scores are binary32; CSV short-decimal round trips are checked at binary32 precision, while Ridge predictions are checked at binary64 precision.

Expected main execution with these cached inputs:20learning configurations,320fits,26portfolio configurations at0/10/25bps,60complete/18blocked cost cases. Expected blockers:Walgreens and EA in the explicitly recorded S&P paths. A run that reports78complete ledgers using these same inputs would warrant investigation.

## Source acquisition and identity review

Archived scripts preserve the actual probe, historical-index candidate generation, supplementary filings, review excerpts and manual approval decisions. The source client can replay its cached issuer intake:

```bash
.venv/bin/python -m lab.financial_data acquire data/financial_information/20261112T045125Z
```

No SEC call is needed when valid cached response hashes exist. New source snapshots require a genuinely identified User-Agent/contact, rate-policy compliance and fresh dated identity review; do not regenerate the approved registry against changed current metadata and assume it remains approved. Use `SEC_USER_AGENT` or `SEC_CONTACT_EMAIL` through the environment; a non-placeholder project git contact is the documented fallback. Never put secrets/contact values into committed logs. A cache hash mismatch raises an error. There are no proxies, automatic retries or access-control workarounds.

The archived approval script records actual reviewed decisions; it is not a general automatic RIC-to-CIK mapper. Expanding the sample or changing facts/tags requires a new registered snapshot/coverage gate and experiment ID.

## Existing application

No UI/default change was made. Continue to launch the existing application using its current entry point:

```bash
.venv/bin/streamlit run app.py
```

The new financial-information pilot is available through its reports and artifacts; this command does not silently switch the application to the pilot.

## Actual execution and failures retained

- `baseline_tests.log`:220preserved tests pass before implementation.
- `new_tests.log`:initial10new source/model tests pass.
- `full_tests.log`:230tests pass after the first full implementation.
- `final_tests.log`:233tests pass after three additional cache/contact/native-score regressions.
- `feature_build.log`, `preflight.log`, `source_sanity.log`, `cached_rebuild.log`:actual data gate and source/rebuild checks.
- `experiment_execution.log`:first output-directory failure before fitting.
- `experiment_rerun.log`:complete bounded execution, including explicit blocked cases.
- `independent_review.log`:initial precision mismatch; `independent_review_rerun.log`:successful native-precision and financial replay. No model or backtest was changed to pass it.
- `report_execution.log`, `lineage_execution.log`:actual report/source-hash generation.

Successful review:320fits,34,150predictions,78full-or-prefix ledgers,2,568orders; max Ridge equation discrepancy7.064e−15 and wealth discrepancy7.994e−15. Seven processed artifacts reproduce exactly. Fit-only timer sum29.12seconds is not total campaign runtime. No live feed, external credentials, macro data, pristine holdout, total-return reconstruction or model promotion is implied.
