# Phase7A reproduction

Integration parent: `ad607b0`. Use the existing repository and local `.venv`; no credentials, downloads or new fits are required. This is read-only presentation of already executed research, not a rerun of their models.

```sh
cd '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab'
.venv/bin/python -m lab.evidence_inventory
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest tests.test_evidence_catalog tests.test_evidence_ui -v
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests -v
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.evidence_ui_review
.venv/bin/python -m streamlit run app.py --server.port 8502 --server.headless true
```

Open `http://localhost:8502/` → sidebar **Research evidence library**. Select a saved study; read universe, period, return convention and status first. **Results & comparisons** selects a matched saved scope (10bps where available). **Risk & explanations** shows that scope's exact saved daily ledger if unambiguous; a blocked prefix has its own warning and no full-period annualisation. **Sources & reproduction** downloads verified original reports/configurations/manifest/table data. **Return to portfolio workspace** restores the existing study context. Existing fixed-sample Research also has an entry button; historical UI source is preserved because a prior study pins it byte-for-byte.

The inventory generator uses explicitly reviewed source paths. It does not scan for highest returns or promote a new default. Report revision commits are distinct from original execution provenance. Its seal detects accidental inventory changes; file hashes detect source changes. Neither is a digital authenticity certificate. If expected artifacts are unavailable on another machine, restore the correct archived files; do not repoint the generator to a more successful run or regenerate hashes merely to bypass an integrity warning. Prior model-run reproduction commands are in the downloaded original records and may train/fetch if executed; **the library itself never invokes them**.

`study_inventory.json` and `.manifest.json` are the machine-readable inventory/seal. `application_inspection.json` records actual AppTest page rendering/navigation and unchanged selections for S&P, Nasdaq and fixed-sample workspaces. `verification.json` pins application/test/catalog source and counts unique verified resources and unchanged Phase6C inputs. `baseline_tests.log` records314 tests before changes; the final suite should record331 tests (17 new). The first full run and its two failures are preserved in `full_tests_attempt_1.log`; the audit explains both corrections without changing historical manifests or economic gates. `inventory_attempt_1.log` records an initial missing-report path, corrected to the actual saved report. Final logs, not attempts, determine completion status.

Live Streamlit health was checked on dedicated port8502, leaving any existing8501 instance alone. Browser screenshots are unavailable: in-app attachment timed out and computer inventory reported a locked Mac. Programmatic inspection is provided instead, with no claim of completed visual/mobile/accessibility QA.

Known economic/data limitations are intentionally unresolved. No new validated future returns, model accuracy, SHAP, confidence probabilities or prospective outcomes were generated. Next development should obtain the bounded exports listed in Phase6C and visually inspect the library when the device is unlocked, rather than start another historical strategy search.

The virtual environment contains Streamlit as an importable module but has no `.venv/bin/streamlit` wrapper. Use the Python module command above; no dependency installation was needed. The first wrapper launch was unavailable, then the module server was actually launched and its HTTP200 health body saved in `runtime_health.json`.
