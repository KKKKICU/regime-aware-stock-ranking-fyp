# Application,software and reproducibility audit

## Current implemented product

`app.py` keeps the S&P historical default when its pointer exists,transparent heuristic,10bps and latest saved decision. Nasdaq and fixed-sample datasets stay separate. `lab/lseg_ui.py` uses the older `data/lseg/latest_price_study.json`;the optional Phase7A library does not replace it with a recent high-return study. Fixed-sample runs match snapshot and raw/processed hashes through `lab/ui_data.py`.

Primary pages:Overview,Portfolio,Stocks,Performance,Risk,Strategies,Research. Portfolio contains changes/historical universe;methodology/settings are secondary;Simple/Investor/Research depth changes presentation. Existing explanations include saved reasons,linear contributions and available research evidence. There is no universal stock-level SHAP/confidence output for every recent model,and no live news/trading/data-update service.

Phase7A exposes23 study groups,744 unambiguous saved paths and852 unique pinned resources. This audit independently hashes all852;none changed. Path containment,symlink rejection,per-read integrity and missing-file states are implemented in `evidence_catalog.py:20–63`. A hash is not a truth or licensing certificate;assessment labels are curated metadata. Economic ranking/return validity is distinguished from complete stored-unit calculations. Diagnostic/archive tables do not all have the scope enforcement of normalised portfolio comparison tables;the generic comparison caption should not imply they do.

## Fresh executed application checks

`lab/independent_application_audit.py` runs actual `app.py` under AppTest for all three datasets,opens four representative library types and returns. Default dataset/model/cost/date selections remain unchanged and no exceptions occur. Warning text separates predictive skill from numerical agreement. The 335-test full suite passes,including all23library entries,blocked paths,integrity failures and legacy pages;the test count does not establish economic validity or complete coverage. `application_and_training_checks.json` is new audit evidence,not copied Phase7A verification.

Computer inventory again reports a locked Mac. Visual/mobile/keyboard/accessibility inspection remains **unverified**. No screenshots are claimed. Programmatic rendering and a server health response do not establish usability. A local-only launch command is provided in reproduction;the application is not a hardened public multiuser service.

## Confirmed engineering weaknesses

1. **Dependency floor mismatch:**`requirements-ml.txt` permits scikit-learn1.4,and base requirements permit1.5,yet Phase2MLP calls fit(sample_weight=...),added in1.7([official API reference](https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPRegressor.html)). Installed1.9.1works,but a permitted older installation can fail. `requirements-tested.txt` is an older Linux reference,not the current macOS exact lock. Record current versions and require feature-compatible constraints in a separately validated dependency change;no installed packages were changed.
2. **Fragmented provenance/workflows:**many phase-specific scripts embed dated artifact paths,schemas and imports into prior campaigns. This aids preservation but complicates clean-machine reproduction and creates accidental wrong-run risks. A successful entry-point name alone is insufficient. The new utilities explicitly select/report sources;they never invoke old report-writing reviewers that overwrite earlier verification records.
3. **Terminology drift:**`engine.py`/`accounting.py` module descriptions and older UI labels use adjusted/total-return-unit wording even when reused for LSEG PriceClose. Current library warnings qualify this,but shared code naming is not a source convention certificate. Preserve archived results;improve future output contracts explicitly.
4. **Publication/privacy boundary:**no end-user authentication or field-level redistribution policy is implemented. Library downloads can expose research/vendor-derived tables,manifests and local paths. Personal/institutional data access is not public redistribution permission. Bind local interfaces to127.0.0.1and review licence/source-path redaction before sharing externally. No breach or public deployment is established here.
5. **No CI workflow found:**local tests are substantial,but live-provider contracts,licensing,external identity evidence and visual QA are not automatically covered. Add bounded schema/error mocks and a locked environment before general ingestion.

## Secrets and operational scope

A bounded tracked-text scan found zero matches for selected private-key/high-entropy credential patterns;provider credential-name checks found none in the checked environment/project dotenv scope. This is not proof the entire computer/repository/history contains no secrets. No secret values were logged. SEC acquisition declares a genuine configured contact and rate limits in code;new financial requests did not use invented contact details.

Actual installed versions are in `application_and_training_checks.json`:Python3.14.6,scikit-learn1.9.1,XGBoost3.4.1 and current dependency versions. Selected model inference reproduced despite the older tested-reference versions;this does not guarantee refit determinism across versions. Serial jobs with two BLAS threads were used. The bounded app/training audit process peaked around430MB RSS (the recorded final run may vary) on macOS;full broad retraining was not benchmarked on an8GBmachine. Existing artifacts/data occupy approximately1.6GB/1.1GB on disk. Avoid parallel full-panel jobs and unbounded model grids.

No app,model,old source,configuration or ledger was modified. Changes consist of independent probe/check utilities,audit reports and a raw-response ignore rule. Remaining software recommendations are recorded,not silently applied across historical workflows.

A local-only Streamlit process was actually launched on127.0.0.1:8503 and returned HTTP200 `ok`;see `runtime_health.json`. Baseline 331 tests and four new audit-calculator regressions give 335 passing tests. The tests cover invalid/missing audit inputs,initial-capital drawdown and constant-scale invariance;they do not replace the executed real-data samples.

Loss of Workspace access does not itself settle retention/reuse rights for previously exported LSEG data. The actual university/vendor licence was not supplied;confirm retention and publication rights rather than assuming either permission or a prohibition. This audit preserved local evidence and did not redistribute raw vendor or candidate-provider datasets.
