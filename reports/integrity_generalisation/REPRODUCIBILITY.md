# Reproducing INTERPRETATION-1

Assessment date: 2026-11-13. Starting clean HEAD: `731ba54`. Run commands from the existing repository with its existing virtual environment and local licensed data. No new dependency or credential is required. Raw LSEG workbooks are not redistributed. This continuation uses saved estimators for inference, never calls fit, and does not execute a new financial strategy.

```sh
cd '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab'
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.interpretation
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.interpretation_review
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.cohort_identity_audit
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.interpretation_report
.venv/bin/python -m lab.prospective_guard
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests -v
```

The first command creates a **new** timestamped diagnostic directory and updates only this continuation's latest pointer. Subsequent commands use that pointer. Old experiments and ledgers remain unchanged. Scores reconstructed from saved XGBoost models must agree at native float32 precision; Ridge scores agree within 1e-12. Neither scoring new candidate rows nor computing arithmetic selection-target diagnostics constitutes a new financial backtest. EO missing selected outcomes stay missing; the OO→OE→EE path has 35 complete months, whereas the four-cell LambdaMART comparison has 34.

The executed run is `artifacts/interpretation/20261113T061714063477Z`. `initial_runner.py` preserves the initially executed code; `runner.py` and `final_sources/` preserve later calendar-adjacency/report corrections and final source. `annual_feature_refresh_before_calendar_check.csv` preserves the superseded diagnostic. Failed reviewer logs remain alongside successful review logs. No previous price, feature, label, fit, trade or ledger was repaired to pass this review.

`frozen_hashes.json` records the 2,695 original financial/follow-up source and artifact dependencies frozen at registration. `additional_actual_inputs_sha256.json` is an **explicitly later** audit inventory of the membership histories, reconciliation, full-universe panels and existing independent price-verification manifests actually reviewed; it is not misrepresented as a pre-analysis registration. `reproducibility_record.json` records versions, source hashes and verification scope. The artifact manifest seals this run. The report verifier below checks current reports, additional inputs, original frozen inputs and the sealed run without performing new inference:

```sh
.venv/bin/python reports/integrity_generalisation/verify_research.py
```

This verifier checks preserved report bytes. Re-executing the diagnostic sequence legitimately changes timestamps, some figure metadata and the latest pointer. Verify the committed record **before** rerunning; a fresh run needs its own archival record rather than overwriting the old manifest to hide differences.

The WBA assessment is a bounded human source review; it is not an automated crawler. Source URLs, primary-versus-secondary status, the unsuccessful direct HTTP403 retrieval and the absent closing/net-proceeds/payment link are retained in `wba_evidence_assessment.csv` and `wba_search_scope.json`. No access-control bypass, invented source, valuation or payout was used. The seven local workbook hashes were checked against the original import and were unchanged; file modification times are not publication evidence.

The prospective module's CLI only writes readiness status. It does **not** generate predictions or a prospective performance result. Its public registration function uses the actual UTC clock, requires a future next-session-close execution and validates the supplied verification bindings. Test fixtures are artificial workflow fixtures, not investment outcomes. Do not register a real packet until reconciled current inputs and economic-unit checks pass.

Launch the preserved application with:

```sh
.venv/bin/streamlit run app.py
```

Its PIT default still uses the older October study. This diagnostic campaign does not promote a model or replace app results.
