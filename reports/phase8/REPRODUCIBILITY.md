# Reproduce Phase 8

Starting source: `77a0b73`. Use the available local virtual environment; no new dependency installation, provider account, model fit or LSEG session is required for these checks.

```sh
cd '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab'
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.baseline_readiness
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest tests.test_phase8 -v
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase8_verify
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8504 --server.headless true
```

The readiness command writes only `reports/phase8/DATASET_GATE_RESULTS.json`, `yahoo_source_checks.csv` and its own stdout when redirected. It checks known local roots for the two original filenames/notebook, verifies the old Yahoo source snapshot, and reports typed gate failures. It does not guess data, download prices, select cohorts, fit models or overwrite prior results. A search miss is bounded by recorded roots/depth, not a statement about every filesystem or cloud drive. If new source paths are supplied, inspect and register them explicitly before changing a gate; do not set booleans true merely to enable fitting.

Kaggle metadata request actually executed once:

`https://www.kaggle.com/api/v1/datasets/view/darkmatternet/s-and-p-500-stocks-25-years-of-data-updated-daily`

Its original response, HTTP status, UTC time and hash are retained. It identifies current version 227, not the original IR snapshot. The original PDF's Table 15 supplied the expected raw-file hashes; the PDF itself was inspected read-only using the existing bundled Python/pypdf runtime. No current Kaggle dataset was downloaded or mixed into the project.

`BASELINE_PROTOCOL.md` is the pre-result methodological reference, not a claim of source-gate passage. There is intentionally no command here that produces a new training or portfolio result. Existing archived software studies may still be reproduced under their old declared scope; that is not a new baseline recovery.

Tests and verification records distinguish edited presentation files from preserved numerical and historical source files. Do not rerun older report-writing reviewers to “refresh” their hashes: that would rewrite prior evidence. `PHASE8_MANIFEST.json` records new source/report hashes, current versions and preservation checks. The Phase 8 issue register is a new triage view; the original independent-audit register is unchanged.

The current app keeps its original defaults. Open the optional research library to inspect archive notices and the Phase 3 E2 qualifier. The shared source disclaimer appears on historical and fixed-sample routes. Read/display transformations preserve numerical source values and original scenario identifiers; raw downloads retain their archived content.

`lab.phase8_verify` writes only this phase’s verification record and checks852old catalogue resources,199frozen inputs and48prior audit files without refreshing their manifests. Start the local server first if reproducing its optional health check. `environment.lock.txt` records observed installed versions without installing them or claiming fresh-machine validation.
