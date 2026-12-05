# Reproduce the independent audit

Parent096cae2. Run from the existing repository with the existing `.venv`. No credentials are required for offline checks. Raw vendor files/model artifacts referenced by hashes must already be present. Do not rerun original research runners or reviewers merely to audit them;many write their own phase reports.

```sh
cd '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab'
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.independent_system_audit
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.independent_extended_checks
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.independent_application_audit
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.independent_provider_analysis
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503 --server.headless true
```

Provider analysis reuses the hash-checked corrected Sharadar sample when present;other original responses are local under the versioned run recorded in `provider_run.json`. The original live probe can be deliberately repeated with:

```sh
.venv/bin/python -m lab.independent_provider_probe
.venv/bin/python -m lab.independent_provider_analysis
```

A probe creates a new UTCdirectory and rewrites **this audit's** request summary;archive that summary/provider_run.json first if repeating. It does not replace original project data or prior research. Live responses can differ;HTTP200HTML/info/error/empty data is not successful access. The first Sharadar query correction remains explicitly recorded. Credentials,if configured,are taken only from the listed provider environment variables/project dotenv files and redacted from recorded parameters/errors. No new account/payment/access-control action is performed. Confirm your own entitlement before using a configured subscription. Raw responses are intentionally not committed;reported URLs,UTCtimes and SHA256 values permit verification of the retained local run. Offline code checks cannot reproduce unavailable external responses from their hashes alone.

The initial raw-feature audit attempt selected a non-existent `WMT.N` key in a ten-name PCA diagnostic;it failed loudly. The corrected diagnostic uses explicitly declared `PG.N`;no study population or old prediction was altered. `independent_attempt_1.log` is preserved. The Sharadar sample initially returned CSV while the draft audit parser expected JSON and unsupported date filters;the mistake was investigated and corrected,not treated as provider failure. A later analysis-column missingness correction prevents an all-NaN ticker-conversion column from discarding otherwise valid overlap rows.

`independent_checks.json`,`extended_checks.json`,`application_and_training_checks.json` record sample sizes,numerical errors and limits. Numerical checks deliberately do not call fit or change model parameters. `full_tests.log`records 335 passing tests;no line-coverage certification is claimed. The independent audit does not invoke Phase7A's reviewer because it would rewrite that prior evidence.

For the approved-report review,the project environment lacked pypdf. The bundled read-only Python runtime at `/Users/shihongwong/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3` was used to extract relevant pages;no project package was installed. No PDF was modified. Mac lock prevents visual verification;AppTest is programmatic evidence only.

The raw panel/secret-pattern summary and initial source inventory are saved with their explicit bounded scopes. Source/report hashes and the final manifest identify the exact audit version. Normal stochastic/market-data changes are not silently overwritten into old financial studies.

Inventory/register CSVs are curated audit deliverables,not generated model outputs. `MODEL_CONFIGURATION_SNAPSHOT.json` copies declared settings from explicitly linked original registration/fit records;`environment_packages.json` records installed package versions without secrets. Do not regenerate prior experiment source manifests to fit this environment.
