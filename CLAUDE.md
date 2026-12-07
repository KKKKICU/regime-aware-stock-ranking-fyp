# CLAUDE.md — stock_relationship_lab (FYP: regime-aware ML stock ranking)

Monthly, explainable S&P 500 / Nasdaq-100 stock-ranking research system with a
Streamlit dashboard. Research, not trading advice. Student FYP: the Investigation
Report (IR) is the academic contract.

## Read first
- `reports/ml_comparison/RESULTS.md`: newest (2026-11-28). Phase A/B/D data, notebooks `notebooks/fyp_lseg/01–04`
  (sources in `src/*.py`, run with `tools/build_notebooks.py`). All 5 pre-registered rules failed. **44 variants tried.**
- `reports/regime_strategy/RESULTS.md` — current direction (regime + vol overlay + momentum), start here;
  design in `SPEC.md`, fixed protocols `PROTOCOL_STAGE1.md` / `PROTOCOL_STAGE2.md`. 22 variants tried so far.
- `reports/benchmark_eval/RESULTS.md` — run1: ML rankers vs momentum vs the index.
- `reports/benchmark_eval/PROTOCOL.md` — the pre-registered evaluation design.
- `PROJECT_STATUS.md` — long history of earlier phases (newest first; skim, don't reread all).
- `AGENTS.md` — the Codex builder/reviewer contract. Use its heavy process only when
  touching frozen artifacts, defaults or the IR — not for new, separately-pathed research.

## Commands (run from repo root)
- Python: always `.venv/bin/python` (3.14). No pytest installed: tests are unittest.
- Fast tests for the current research: `.venv/bin/python -m unittest tests.test_benchmark_eval`
- Full suite (slow): `.venv/bin/python -m unittest discover tests`
- Benchmark evaluation (~20 s, caches `dataset.parquet`): `.venv/bin/python tools/run_benchmark_eval.py reports/benchmark_eval/<new_run>`
- Dashboard: `.venv/bin/python -m streamlit run app.py --server.port 8502 --server.headless true`
- Regime strategy: `tools/fetch_external_data.py` → `tools/run_regime_stage1.py <dir>` (~80 s) →
  `tools/run_regime_stage2.py <dir>` (~30 s); dashboard `streamlit run regime_app.py --server.port 8503`.
  Tests: `.venv/bin/python -m unittest tests.test_regime tests.test_sleeve tests.test_benchmark_eval`
- Live paper trading (Alpaca paper, monthly): `tools/paper_trade.py check|roundtrip|score|plan|submit|status`;
  guide `reports/fyp_final/live/README.md`, tests `tests.test_fyp_live`. The user runs `submit`; keys live in `.env`.
- Monthly data update: `fyp_app.py` tab "Update the data" (engine `lab/fyp_update.py`, tests `tests.test_fyp_update`):
  builds one LSEG workbook for every missing month-end, scores an uploaded one, reruns the dashboard exports.

## Data facts (verified 2026-11-24)
- Source: `data/lseg/snapshots/66d5c0c2d8af723b0ad2/staging.sqlite` (tables `prices`, `benchmark`, `reference`).
  Raw workbooks in `~/Downloads/data/` and `raw/` are gitignored and licensed.
- `prices` has exact duplicate rows → `drop_duplicates(["ric","date"])`.
- `PriceClose` is **split-adjusted, not dividend-adjusted** (AAPL 2020-08-28 = 499.23/4). Returns are price returns.
- `.SPX`/`.NDX` "Total Return" fields are empty; use Price Close → like-for-like price-return comparison.
- Point-in-time membership: `reports/historical_coverage/run3/security_month_eligibility.csv`
  (`observed_member & !membership_uncertain`), ~504 S&P members/month, 2015-12 → 2026-09.
- Cap-weighted reconstruction tracks `.SPX` (corr 0.997, TE 1.2%/yr) — the panel is fit for research.
- Prices end 2026-10-06.

## Rules
- Never modify the IR, raw workbooks, frozen artifacts under `artifacts/`, or old run folders. New work gets a new path.
- Never upload/paste LSEG workbook contents to remote services (licence unverified). Aggregates are fine.
- Pre-register before running: write/extend a PROTOCOL.md with every choice, then run once.
  Post-hoc variants must be labelled post-hoc. Report failures, not just winners.
- Every strategy comparison includes: SPX, equal-weight all members, costs (10 bps; 5/25 sensitivity),
  sub-periods, Newey-West t of monthly excess, and a note on how many variants were tried.
- No look-ahead: features use closes ≤ decision; execution starts the next session. Keep the
  future-corruption test in `tests/test_benchmark_eval.py` passing.
- The exploratory point-in-time 2016–2026 design differs from the IR's fixed-survivor 2014–2023
  design. Don't call it the approved primary result without supervisor confirmation.
- Prefer finishing research questions over more certification/audit layers: the project has
  ~100 modules of provenance tooling and stalled on gates; add evidence only where it changes a conclusion.
