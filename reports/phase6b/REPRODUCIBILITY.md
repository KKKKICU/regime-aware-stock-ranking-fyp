# Reproducing PHASE6B-ECONOMIC-1

Parent verified clean HEAD: b08fd68. No fitting, parameter change, new stock-price download, strategy backtest or old data/ledger/default replacement.

From the existing project environment:

```sh
cd '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab'
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.economic_audit
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.economic_report
OPENBLAS_NUM_THREADS=2 .venv/bin/python -m lab.economic_review
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests -v
```

The audit uses cached evidence and the original licensed local staging database. It does not contact a price API or call a model's fit method. The existing virtual environment is sufficient for numerical diagnostics, reports and tests. Final version: `data/economic_returns/v1/56d095d229b8219425b2`. The final data version is selected by this continuation's `latest.json`, independently of all old experiment/app pointers. Its content address hashes code, declared plan, actual inputs, prior event evidence and saved primary documents. Existing sealed versions must pass hashes before reuse. No adjustment factor is fitted from an observed price jump.

`source_hashes.json` and the version manifest bind actual dependencies and outputs. `verification.json` records six existing-ledger reconciliations,840cached quote-date comparisons,147full/prefix cost-case inventory checks,old2,695input hashes,43Phase6artifact hashes and137existing independent-price/action artifact hashes. Twenty new regressions cover dimensional accounting, double-split application, class/identity/date/currency/evidence checks, unknown residual rights, first exchange-session marks, real LiLAC refusal and study-specific gates. Final suite:297tests (277baseline+20).

The strict new adapter returns no actual LiLAC event without independently approved unit evidence. Passing temporary fixtures are explicitly labelled synthetic workflow/algebra tests,not real market factor certificates or future outcomes. The old event engine and existing event overlays remain untouched. Do not manually enable the legal-terms correction or set unknown factors to1.

Seven bounded primary web requests captured sixHTTP200responses and oneS&P403. The403response is retained as failure evidence,not a valid downloaded PDF;no alternative route or repeated request was used to bypass it. Indexed primary source text located before that failed direct retrieval is distinguished from full-page verification. WBA was not searched again. Existing primary SEC completion filings were reused.

The source capture helper can reuse already recorded bytes without network traffic:

```sh
PYTHONPATH=. .venv/bin/python reports/phase6b/fetch_evidence.py
```

The supplied announcement and Nasdaq version PDFs were rendered and relevant pages visually checked. Project pypdf was unavailable; extraction used the existing bundled runtime without installing a package or modifying the project environment:

```sh
/Users/shihongwong/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 -c "from pypdf import PdfReader; print(len(PdfReader('reports/phase6b/evidence/raw/liberty_announcement_20171212.pdf').pages))"
pdftoppm -f 1 -l 2 -scale-to 1400 -png reports/phase6b/evidence/raw/liberty_announcement_20171212.pdf /tmp/phase6b_liberty
```

The raw PDFs, extracted text and inspected images are already preserved; a numerical reproduction does not need pypdf or a fresh download. Old helper import failure, initial inventory path/annotation repair, superseded versions and pre-hardening test logs remain preserved. They are not alternative strategy experiments.

The report regenerates a truthful current readiness timestamp. It creates no predictions, orders or future outcomes. Re-running it legitimately changes timestamped report hashes; verify the committed archive before regenerating evidence:

```sh
.venv/bin/python reports/phase6b/verify_archive.py
```

Application launch remains:

```sh
.venv/bin/streamlit run app.py
```

No new economic performance table or model winner exists for this continuation. Complete stored-unit arithmetic, legal consideration terms, legal-share quantity certification and total-return performance are different claims.
