# Portfolio-payoff forecast and allocation experiment (2026-11-03)

From the existing repository root/virtual environment with the supplied LSEG data:

```sh
.venv/bin/python -m lab.portfolio_payoff
.venv/bin/python -m lab.portfolio_payoff_review artifacts/portfolio_payoff/20261103T030600862817Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The runner creates a new timestamped run; pass its printed path to the reviewer for a new execution. The saved checkpoint path above reviews the completed run without training or fetching data. Fifteen matched holdings July1,2025–Oct1,2026 follow explicitly excluded training warm-up; do not mix with the original35period metrics. 185tests pass,84native pipeline replays and52complete accounting ledgers. All frozen rankers/earlier results remain. Results/figures/repairs: `reports/portfolio_payoff/RESULTS.md`; all attempts/statuses/source/report/environment hashes: `REPRODUCIBILITY.json` in that folder. First attempt is invalid for saved-model reproduction and remains preserved; final run repairs filenames deterministically with no financial change. No new app default or live/contribution strategy.

# Learned downside and individual-feature audit (2026-11-03)

Run from this repository root with the existing virtual environment and supplied LSEG snapshot. The first command creates a new timestamped artifact directory; use its printed path with the reviewer for a new execution. The path below reviews the saved completed checkpoint without training or fetching data.

```sh
.venv/bin/python -m lab.learned_downside
.venv/bin/python -m lab.learned_downside_review artifacts/learned_downside/20261103T014217276267Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

177tests pass;16complete cash/stock ledgers reconcile. Frozen rankers and original portfolios unchanged. Full report/figures, all eight individual-feature/year ranks, probability/calibration diagnostics and missed-gain evidence: `reports/learned_downside/RESULTS.md`. Source/run/report/environment hashes: `REPRODUCIBILITY.json` in that report folder. User-authorized pause means simulated sales into zero-yield cash with later restoration; monthly decisions only, no live trades or news integration. No default promotion. Results remain exploratory PriceClose evidence with unresolved source/identity/unknown-outcome limitations.

# Frozen S&P portfolio-risk controls (2026-11-03)

Registered plan/results and verification: `reports/portfolio_risk/`. Run from this repository root with the supplied data and existing virtual environment. Fetch/run commands create new timestamped outputs; use their printed paths in review/report commands for new executions. The paths below verify the saved completed checkpoint without network access or model fitting.

```sh
.venv/bin/python -m lab.portfolio_risk_prices
.venv/bin/python -m lab.portfolio_risk_prices --actions
.venv/bin/python -m lab.portfolio_risk
.venv/bin/python -m lab.portfolio_risk_review artifacts/portfolio_risk/20261103T010639129033Z artifacts/portfolio_risk_prices/20261103T010510864394Z
.venv/bin/python -m lab.portfolio_risk_report artifacts/portfolio_risk/20261103T010639129033Z artifacts/portfolio_risk_prices/20261103T010510864394Z artifacts/portfolio_risk_actions/20261103T010815237043Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

171 tests pass; all 24 portfolio ledgers complete and reconcile. Models/selection streams and prior results are preserved. No default UI changes. Source audit coverage is partial; outputs remain exploratory PriceClose evidence. Original nested completion manifests are preserved and validated; future writes use the standard status schema. See `reports/portfolio_risk/REPRODUCIBILITY.json` for all final code/report and immutable run hashes.

# S&P 500 frozen LambdaMART transfer (2026-11-02)

Run from the project root with the existing virtual environment and supplied LSEG snapshot. The runner creates a new timestamped artifact directory. Use its printed path with the reviewer for a new execution; the path below verifies the completed checkpoint.

```sh
.venv/bin/python -m lab.sp500_transfer
.venv/bin/python -m lab.sp500_transfer_review artifacts/sp500_transfer/20261102T091258362359Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

Completed: `artifacts/sp500_transfer/20261102T091258362359Z`; report `reports/sp500_transfer/RESULTS.md`; source/environment/report hashes `reports/sp500_transfer/REPRODUCIBILITY.json`. All 164 tests pass; 12 complete ledgers reconcile. No price filling, dividend fabrication or model tuning. Existing app default remains unchanged. Older S&P exit-blocked histories remain separate. Review excludes only exact `.DS_Store` filenames from research provenance and records the excluded desktop metadata separately.

# Six bounded model configurations (2026-11-02)

Plan/results: `reports/six_candidates/PLAN.md` and `RESULTS.md`. Completed run `artifacts/six_candidates/20261102T082222695054Z`;first execution preserved at `20261102T080738131004Z`.

```sh
.venv/bin/python -m lab.six_candidates
.venv/bin/python -m lab.six_candidates_review artifacts/six_candidates/20261102T082222695054Z --previous-run artifacts/six_candidates/20261102T080738131004Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

Run creates a NEWtimestamped run of exactly six registered portfolio procedures,using supplied LSEG inputs andearlier-only training/selection. Review replays saved models/weights/training hashes/gates/trades/ledgers andtwo temporary deterministic verification refits;the optional previous-run argument additionally verifies all88model hashes,score values andwealth curves across the metadata-only repair.159tests passed. Data remains price-close/reviewed-event based;new models are exploratory,noUI/default promotion. Separate study register `reports/six_candidates/EXPERIMENT_REGISTER.csv`;source/report/environment hashes `REPRODUCIBILITY.json`.

# Maximum defensible full-timeline evaluation (2026-11-02)

Plan/results: `reports/full_timeline/PLAN.md` and `RESULTS.md`; checkpoint `artifacts/full_timeline/20261102T071827859828Z`.

```sh
.venv/bin/python -m lab.full_timeline
.venv/bin/python -m lab.full_timeline_review
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

Run creates a new timestamped artifact set,uses the fixed history-derived start,reuses all44 existing2024–26 outer models and fits only the initial2023 extension. Review is pinned explicitly to the completed checkpoint and verifies its native models,overlap values,trades,wealth,annual periods and hashes. Complete35-period matched ledgers retain capital across calendar/window boundaries. Full2017-onward momentum remains blocked onESRX;its saved prefix must not be reported as a full result. No filling,shorter warmup,parameter change or UI default promotion.153 tests passed;final evidence/code hashes in `reports/full_timeline/REPRODUCIBILITY.json`.

# External price verification (2026-11-02)

Full findings: `reports/price_verification/RESULTS.md`. Price/valuation checkpoint `artifacts/price_verification/20261101T173925667047Z`; split/issuer checkpoint `artifacts/price_verification_actions/20261102T065210140354Z`.

```sh
.venv/bin/python -m lab.price_verification --replay artifacts/price_verification/20261101T173925667047Z
.venv/bin/python -m lab.price_verification_review
.venv/bin/python -m lab.price_verification_actions --cached-source artifacts/price_verification_actions/20261102T065210140354Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

Saved responses permit network-free price replay/review; the action command reparses saved responses into a new timestamped audit. `.venv/bin/python -m lab.price_verification` instead fetches current public pages into a new separate run, which may differ after later adjustments. Do not substitute new histories into the original price panel or silently label these results total returns. No model fitting is performed by these commands. Original/default UI launch remains unchanged. Final source/report/test hashes and versions: `reports/price_verification/REPRODUCIBILITY.json`.

# Controlled ten-grade / stopping combination (2026-11-02)

Registered plan: `reports/grade_stop/PLAN.md`; completed result: `reports/grade_stop/RESULTS.md`; immutable run: `artifacts/grade_stop/20261101T164219057761Z`.

```sh
.venv/bin/python -m lab.grade_stop
.venv/bin/python -m lab.grade_stop_review artifacts/grade_stop/20261101T164219057761Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

Run creates a new timestamped artifact folder, verifies frozen sources and trains only the registered missing2×2 cell. Review checks the supplied run path; use the new printed path when replaying a new execution. Outputs are saved separately; existing models and application defaults are preserved. Review traces large supplied price moves through staging and workbook cells; it does not certify return adjustment or independent market correctness. Both windows remain exploratory. Full suite143 tests; review counts/source hashes in `reports/grade_stop/verification.json`. Research models/ledgers are sealed by run manifests; final code/report hashes are in `reports/grade_stop/REPRODUCIBILITY.json` and Git.

# Reproduction

Work in `/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab`.
The original Downloads project is preserved. Initial imported checkpoint: `cc950a4`.

## Four LambdaMART development paths (2026-11-01)

`.venv/bin/python -m lab.lambdamart_paths` executes the registered label-resolution, nested stopping, relative-input and correction-trust stages sequentially on real local LSEG data, saving a fresh timestamped run. `.venv/bin/python -m lab.lambdamart_paths_review` independently replays the preserved run `artifacts/lambdamart_paths/20261101T154216847642Z`, verifies native models/selected tree counts/trust choices/trades/period returns and regenerates comparisons/figures. Full suite: `.venv/bin/python -m unittest discover -s tests -v` (141 tests). See `reports/lambdamart_paths/RESULTS.md`. In2026 the trust policy selects prior-only and reproduces momentum exactly; its return must not be attributed to learned corrections.

## LambdaMART objective alignment (2026-11-01)

`.venv/bin/python -m lab.objective_alignment` executes the preregistered validation-first linear-versus-exponential gain ablation on the real local PIT panel and saves a new timestamped run. `.venv/bin/python -m lab.objective_alignment_review` independently verifies the preserved registered run `artifacts/objective_alignment/20261101T121544054497Z`, native model flags/scores, actual trade selections, membership and period returns, and regenerates figures. Full suite: `.venv/bin/python -m unittest discover -s tests -v` (134 tests). See `reports/objective_alignment/RESULTS.md` and `RECOMMENDED_PATHS.md`. The primary validation metric improves, but the full preregistered advancement screen fails its RankIC condition; neither final window is untouched confirmation.

## Latest learned momentum-correction comparison (2026-11-01)

From this directory, `.venv/bin/python -m lab.momentum_anchor` trains both actual rankers on the local LSEG snapshot and writes a fresh timestamped run, including the original-window reproduction and all eight additional completed2026 holding periods. `.venv/bin/python -m lab.momentum_anchor_review` independently replays native models, verifies prices against the staged and raw workbooks, checks selections/period returns, and renders figures for registered run `artifacts/momentum_anchor/20261101T100324115767Z`. The review deliberately targets that preserved result; it does not silently pick the latest run or best return. Run `.venv/bin/python -m unittest discover -s tests -v` for the full130-test suite.

Plan, real-case outputs and interpretation: `reports/momentum_anchor/RESULTS.md`. Additional-window percentages are cumulative over eight periods, not annual returns. The September30,2026 ranking has an incomplete subsequent holding period and is saved as pending. These commands do not download prices or require a live feed. The older commands below reproduce their separate studies.

The local `.venv` uses Python 3.14.6. Existing verified packages were copied from the original environment into a newly created environment; XGBoost 3.4.1 was then installed. Exact installed versions are in `requirements-research.lock.txt` and every run manifest. On a fresh compatible machine:

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-research.lock.txt
```

The price data are already local. No download is required. Keep `data/current.json` and the immutable snapshots. The default current snapshot is `7571ebb85860a5903431`. Never replace it with synthetic fixtures. Tests use temporary, explicitly synthetic datasets.

Run these commands from the project directory:

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python research.py audit
.venv/bin/python research.py baselines
.venv/bin/python research.py elastic
.venv/bin/python research.py lambdamart
.venv/bin/python research.py allocation
.venv/bin/python research.py exposure
.venv/bin/python research.py verify
.venv/bin/python research.py report
.venv/bin/python -m streamlit run app.py
```

The research entry point limits BLAS/OpenMP to one thread by default; LambdaMART uses two CPU threads. No GPUs or parameter search beyond the register. Each run writes `artifacts/runs/<UTC timestamp>_<stage>/`; failures retain `manifest.json` and `failure.txt`. Later stages consume the latest completed required stage and record its manifest hash. Use the frozen data pointer and the sequence above. Full run manifests record source hash, Git HEAD, Python/package versions, seed, configuration and timestamps. Historical runs with older source hashes remain evidence from that code state.

`research.py verify` independently reconstructs every saved daily ledger from persisted pre/post holdings and source prices, including cash and costs, checks cost monotonicity, reloads prediction models, and verifies fitting cutoffs. `research.py report` produces a Markdown report and paired 12-month-block descriptive uncertainty intervals. This command generates reports from saved results without retuning models.

`cli.py evaluate` remains available for the legacy heuristic/inverse-volatility experiment and now writes unique run directories instead of overwriting previous evidence. Inverse volatility is not covariance minimum variance. `cli.py audit` prints the provider's stored audit; use `research.py audit` for current hash, price and accounting reconciliation. The interface retains its existing exploratory research scope; the model comparisons are computed offline and displayed from saved artifacts, with no deployed recommendation model.

See `reports/EXPERIMENT_REGISTER.md` for frozen hypotheses, controls, features, tuning, allocation, cost and failure policies. `PROJECT_STATUS.md` records current results and remaining limitations. All historical performance remains exploratory; no prospective paper portfolio has been backdated or claimed.

## Product interface
Start `.venv/bin/python -m streamlit run app.py` and open http://localhost:8501. Primary navigation: Overview, Portfolio, Stocks, Performance, Risk, Strategies and Research. Portfolio includes a Changes view. Data & Methodology and Settings are secondary sidebar destinations. The sidebar selects an executed strategy, cost scenario, saved decision and Simple/Investor/Research depth; Settings also selects dark/light appearance for the app session. All depths share the same evidence. The displayed portfolio is dated research, not live holdings.

The interface accepts only completed runs matching the current snapshot and raw/processed hashes. Missing or mismatched evidence produces an explicit empty state rather than substitute data. See PRODUCT.md, DESIGN.md and reports/UI_VALIDATION_20261008.md.

## LSEG historical-universe price-return study (2026-10-08)

Install the pinned `openpyxl==3.1.5` and `et_xmlfile==2.0.0` added to the requirements. The supplied seven workbooks are in `/Users/shihongwong/Downloads/data`; the importer copies them without modification to `data/lseg/snapshots/66d5c0c2d8af723b0ad2/raw/`. Raw workbooks and the staging database are local and Git-ignored; manifests/hashes, normalized membership and experiment artifacts are tracked. Rebuild staging from the original workbook directory using the command below. The old `data/current.json` pointer is preserved.

```sh
.venv/bin/python -m pip install openpyxl==3.1.5 et_xmlfile==2.0.0
.venv/bin/python research.py lseg-price --source /Users/shihongwong/Downloads/data
.venv/bin/python research.py lseg-report --run artifacts/lseg_runs/<new_run_id>
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m streamlit run app.py
```

For the already executed run, the exact verification command is:

```sh
.venv/bin/python research.py lseg-report --run artifacts/lseg_runs/20261008T045750866811Z
```

Every invocation creates new results; failed attempts remain. Import reuses only a hash-verified immutable snapshot. The completed audit can be reused with `--audit-path reports/pit/audit_rerun` for the exact supplied dataset. Without it, audit is recomputed. `research.py lseg --source /Users/shihongwong/Downloads/data` is the stricter total-return data gate, which remains blocked; the authorized research entry point is **lseg-price**.

Open http://localhost:8501 and select **S&P 500 historical**, **Nasdaq-100 historical**, or **Fixed sample (exploratory)**. Portfolio → Historical universe exposes separate membership, close, feature-history, ranking eligibility and observed execution availability. Stocks exposes saved scores/contributions even when a portfolio ledger fails. A failure never becomes a silently substituted strategy or a fabricated current holding. The experiment dates are saved research dates, not live positions.

The new study uses TR.PriceClose changes and .SPX price-index excess targets, with a separate .NDX benchmark for Nasdaq. It adds no dividends and does not certify split, merger or delisting adjustments. Permanent IDs, many S&P identities and PIT sectors are absent. Membership checkpoint corrections apply only when observed; unreported transition dates between checkpoints remain uncertain. Consequently the new study is provisional and the comparison with the old total-return study is descriptive. Missing held prices stop affected ledgers; this prevents complete LambdaMART and equal-universe wealth comparisons. Do not repair them with future survivor filtering, zero recovery or last-price forward fills.


## Frozen security-exit audit

```sh
cd "/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab"
.venv/bin/python -m lab.security_exits --run artifacts/lseg_runs/20261008T045750866811Z
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m streamlit run app.py
```

This reads saved predictions and original schedules, verifies hashes, audits every required held/execution observation, and writes `reports/pit/security_exit_resolution.md` and `.csv`, plus a new timestamped evidence archive. It does not retrain, skip missing prices, or synthesize exit proceeds. `evidence.json.gz` is a compressed JSON source-row register. Complete PIT LambdaMART results remain blocked pending defensible exits and FRC entry execution evidence; do not invoke model training to address missing accounting data.

## Approved-report fidelity, event replay and availability robustness (2026-10-15)

The original fixed-sample and LSEG study artifacts are preserved. New commands write separate timestamped directories. A uses saved predictions, not refits. B is a separately declared extension and may take several minutes. Original raw workbooks/staging must be present locally; they are not in Git. Existing `.venv` uses XGBoost3.4.1; `requirements-eda.lock.txt` captures the executed environment including notebook dependencies.

```sh
cd "/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab"
.venv/bin/python -m lab.exit_replay
.venv/bin/python -m lab.exit_sensitivity
.venv/bin/python -m lab.availability
.venv/bin/python -m lab.continuation_report
.venv/bin/python -m lab.continuation_figures
.venv/bin/python -m ipykernel install --prefix .venv --name stocklab --display-name 'Stock Lab Python'
JUPYTER_PATH="$PWD/.venv/share/jupyter" .venv/bin/python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 notebooks/01_lseg_data_preprocessing_and_eda.ipynb
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m streamlit run app.py
```

For inspection without retraining, run only `lab.continuation_report`, `lab.continuation_figures`, notebook execution and tests against the existing latest-run pointers. Event terms are reviewed manually in `data/processed/security_exit_terms.json`; changing them creates a different accounting experiment and must be documented. `security_exit_master.csv` counts isolated affected periods, not complete strategies. The Streamlit application remains the existing original-study interface; new A/B evidence is in reports/notebook and is not presented as an updated live portfolio.

Audit/run manifests record the pre-existing commit plus exact input/source hashes because execution occurred with working-tree additions. The final continuation bundle manifest links these artifacts to the committed source tree; timestamps/working-tree snapshots are provenance, not altered historical results.

## Frozen Nasdaq forensic diagnostics (2026-10-16)

```sh
cd "/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab"
.venv/bin/python -m lab.forensic
.venv/bin/python -m lab.forensic_report
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m lab.forensic_manifest
```

Uses existing frozen LSEG panel/models, A event replay and reviewed terms. No training/tuning calls. Output: reports/diagnostics/ and reports/figures/diagnostics/. The registered thresholds and bootstrap choices are in DESIGN.md. Re-execution regenerates only diagnostic reports; A/B/momentum artifacts are read-only and checked before/after. Decision-month labels are not calendar-return months. Earlier-history comparisons exclude the unmatured December2023 boundary label. All existing data limitations remain; this study does not implement Experiment C.


## Exploratory experimentation lab — completed 2026-10-17

Run all commands from `/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab` using the existing `.venv`. No downloads or paid services. CPU only, two XGBoost threads; 130 cached fits in this matrix. UTC run ID: `20261016T162232871937Z`.

Read/verify the existing completed run (does not refit):

```sh
.venv/bin/python -m lab.experiment_verify
.venv/bin/python -m lab.experiment_reporting
.venv/bin/python -m lab.experiment_synthesis
.venv/bin/python -m unittest discover -s tests
JUPYTER_PATH="$PWD/.venv/share/jupyter" .venv/bin/python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 notebooks/02_strategy_experimentation.ipynb
```

To execute a separate reproducibility run, preserving all existing run directories and registry rows:

```sh
.venv/bin/python -m lab.experiment_lab register --new-run
.venv/bin/python -m lab.experiment_lab A
.venv/bin/python -m lab.experiment_lab B
.venv/bin/python -m lab.experiment_lab C
.venv/bin/python -m lab.experiment_lab D
.venv/bin/python -m lab.experiment_lab E
.venv/bin/python -m lab.experiment_lab F
.venv/bin/python -m lab.experiment_lab CONTROL
.venv/bin/python -m lab.experiment_verify
.venv/bin/python -m lab.experiment_reporting
.venv/bin/python -m lab.experiment_synthesis
```

After executing the notebook for a new run, archive its reports, figures, source snapshot and provenance with `.venv/bin/python -m lab.experiment_seal`. The seal refuses to overwrite an already sealed run.

Each phase resumes the active run and skips completed entries. `register` without `--new-run` refuses an existing pointer. Config IDs identify settings; run IDs distinguish executions. The central register preserves previous rows; latest convenience reports and notebook reflect the active pointer. Preserve a completed report/figure/notebook bundle in each run before regenerating a different run; the original completed run includes such a bundle and a sealed manifest. Previously frozen A/B/raw inputs remain immutable. Rendering metadata may vary on regenerated figures; substantive numeric results and model identities are checked separately. A deliberately blocked strategy remains blocked on reproduction.

The notebook is a presentation layer and does not train models. The final report distinguishes training/validation evidence, exploratory performance, data failures and absent independent confirmation. Existing Streamlit launch command is unchanged; this study intentionally does not integrate new experimental results into the app.
# Frozen LambdaMART / momentum hybrid study (2026-10-27)

The fixed 50/50 rank-blend design is `reports/hybrid/PLAN.md`, its result is `reports/hybrid/RESULTS.md`, and its separate run pointer is `data/processed/latest_hybrid_rank.json`. This study reuses saved models and local data; it does not retrain LambdaMART or replace the 80-entry strategy laboratory. From the repository root:

```sh
.venv/bin/python -m lab.hybrid_rank run
.venv/bin/python -m lab.hybrid_rank verify
.venv/bin/python -m unittest discover -s tests
```

`run` checks frozen input hashes and preserves the registered 50/50 scores, same period and all cost scenarios. `verify` checks output hashes, source hash, frozen input hashes and every independent accounting summary. The existing registration must be preserved; do not replace this inspected test with a newly tuned blend.

## Daily observation / separate portfolio schedule study (2026-10-27)

From the repository root, with the existing `.venv` and supplied local LSEG snapshot:

```sh
.venv/bin/python -m lab.operational_research run
.venv/bin/python -m lab.operational_research verify
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The active registered study is identified by `data/processed/latest_operational_research.json`. Its design, separate from the 80-entry model laboratory, is `reports/operations/PLAN.md`; results and validity limits are in `reports/operations/DAILY_OBSERVATION_RESULTS.md`. The run command checks the frozen input hashes and regenerates the historical output; it does not fetch a live feed. It uses only supported membership through 2026-10-01. To register an independent future study, preserve the present run/pointer first and explicitly preregister a new plan/configuration before using `lab.operational_research register`.
