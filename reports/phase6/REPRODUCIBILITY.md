# Reproducing PHASE6-IDENTITY-1

Starting verified clean HEAD: c33c34c. No model fits or financial backtests. The final content-addressed data version is selected by `reports/phase6/latest.json`; it is independent of every older experiment/app pointer.

```sh
cd '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab'
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.identity_dataset --verify-rebuild
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.identity_review
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.identity_report
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests -v
```

The existing environment is sufficient; no package installation, credential invention or new download is needed to rebuild. Licensed vendor workbooks and `staging.sqlite` remain local, under the original snapshot. Three new public SEC documents were downloaded with the existing properly identified, serial client; raw bytes, URL, retrieval time, HTTP200 and hashes are in `evidence/`. Existing submissions, facts and original evidence are reused. Raw identity/security names are not treated as permanently valid entity histories.

`lab.identity_dataset` hashes actual dependencies, explicit policy and generator/core code to derive a new version. It never overwrites a different data version. `--verify-rebuild` executes the complete generation a second time in a temporary directory and checks all 44 processed files byte-for-byte, including manifests. Final version: `data/historical_security/v1/3d26b58ab056199bc30e`. `identity_review` checks hashes, exact source/registration preservation, observed membership against the previous reconstruction, exact price-feature/target subsets and SEC availability/financial-value invariance. Full tests:277; checkpoint baseline:256;21 new regression tests.

The policy is a human-reviewed, evidence-scoped source-key decision. Its approval is deliberately limited: it does not certify LSEG share units or enable an event conversion. `source_hashes.json` includes the locally licensed staging database and source files; the dataset manifest seals every generated output. The reproducibility record separately hashes reviewer/reporter/tests/docs and dependencies. Its read-only checker is:

```sh
.venv/bin/python reports/phase6/verify_archive.py
```

The exact original raw-RIC panels are retained alongside proposed and admitted views. Historical corrections are retrospective reconciliation evidence, not proof of announcement-time vendor delivery. Outcome continuity flags may be used only when forming matured training labels, never as a future-outcome candidate filter. Approved old-JCI ratios are limited to issuer53669 before September6,2016. LiLAC financials remain missing; no acquirer/whole-issuer fallback.

Execution failures and superseded intermediate outputs are explicitly quarantined under `artifacts/phase6_attempts/`; they are not data options to search for a better return. The first build stopped on missing exact LILA prices, leading to a per-case quarantine rather than aborting all independent data work. A test initially selected the wrong CSV date-column header and was corrected. The second rebuild was interrupted after its first output while reviewing the newly bounded old-JCI facts, then superseded by an explicit new version. Another completed version lacked the final dated-relationship/action inventory and is retained as superseded. No old research inputs or results changed during these repairs.

All277 tests and the independent review passed. The failed Nasdaq breadth gate is retained; the reconciled dead-security mapping criterion also fails there. Overall ML permission stays blocked for source/identity/accounting limits. No historical return result is reported as corrected. Do not run the old financial experiment entry points against these files by manually replacing their frozen source paths.

The application remains unchanged and can be launched with:

```sh
.venv/bin/streamlit run app.py
```
