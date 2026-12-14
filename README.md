# Regime-Aware Machine Learning System for Large-Cap Stock Ranking

Source code for the Final Year Project *Developing a Regime Aware Machine Learning System for Large Capitalization
Stock Ranking and Portfolio Decisions* (Wong Shi Hong, TP071359, Asia Pacific University, BSc Computer Science
with a specialism in Data Analytics).

The system ranks the point-in-time members of the S&P 500 once a month, builds a top-10 portfolio, can reduce
market exposure with a trend or volatility rule, and reports how reliable each month's recommendation is. Every
model is evaluated out of sample with an expanding walk-forward test (2019–2026) and confirmed once on an earlier
sample (2006–2015). Results are shown in a Streamlit dashboard and, for a live demonstration, sent to an Alpaca
**paper** trading account.

This is research software, not investment advice.

## Repository layout

```
fyp_app.py                  Streamlit dashboard (4 chapters: results, method, this month's picks, monthly update)
lab/                        Core library
  lseg_ingest.py              parse the LSEG Workspace workbooks into tidy tables
  fyp_features.py             point-in-time feature panel and labels (no look-ahead)
  fyp_models.py               walk-forward models: Elastic Net, Ridge, random forest, XGBoost, LambdaMART, MLP
  fyp_rq.py                   regime rules (R1 trend, R2 volatility), reliability indicators, block bootstrap
  regime.py                   regime detection and exposure overlays
  benchmark_eval.py           portfolio accounting, transaction costs, Newey-West t-statistics
  fyp_explain.py, fyp_shap.py explanations: model importances, linear surrogate, SHAP values
  phase_c.py                  2006–2015 confirmation sample
  fyp_live.py, alpaca_paper.py live scoring and the paper-trading client (paper endpoint only)
  fyp_update.py               monthly data update used by the dashboard
  fyp_site.py                 builds the public results website
tools/                      Command-line entry points (see "Running" below)
notebooks/fyp_lseg/         Notebooks 01–11: EDA, pre-processing, modelling, tuning, RQ1–RQ3, diagnostics,
                            explorations and the regime-aware system. src/ holds their plain-Python sources.
tests/                      Unit tests (unittest)
reports/fyp_final/          Pre-registered protocol, results, exploration log, report figures, Phase C tables
reports/ml_comparison/      Protocol and results of the first model comparison, data dictionary
reports/lseg_data_request/  Builders for the LSEG extraction workbooks and the field coverage tests
```

## Setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env        # only needed for paper trading; add Alpaca PAPER keys
```

## Running

**Tests** (no data needed):

```bash
.venv/bin/python -m unittest tests.test_benchmark_eval tests.test_fyp_pipeline tests.test_fyp_explain \
  tests.test_fyp_shap tests.test_fyp_live tests.test_fyp_update tests.test_fyp_site tests.test_regime tests.test_phase_c
```

98 tests; 2 are skipped when the licensed data are absent. `tests/test_benchmark_eval.py` includes the
future-corruption test: it changes every price after a decision date and checks that the features at that date
do not change.

The remaining steps need the licensed LSEG data (see `DATA_NOT_INCLUDED.md`).

| Step | Command |
|---|---|
| Build and execute the notebooks | `.venv/bin/python tools/build_notebooks.py [01 02 ...]` |
| First model comparison (notebooks 03–04) | `.venv/bin/python tools/run_ml_comparison.py default\|tuned` |
| Final walk-forward run (RQ1) | `.venv/bin/python tools/run_fyp_final.py rq1` |
| Phase C confirmation, 2006–2015 | `.venv/bin/python tools/run_phase_c.py build\|quality\|confirm` |
| Dashboard data | `tools/export_fyp_dashboard.py`, `tools/export_fyp_explain.py`, `tools/export_fyp_shap.py` |
| Report figures | `.venv/bin/python tools/export_report_figures.py` |
| Dashboard | `.venv/bin/python -m streamlit run fyp_app.py` |
| Paper trading | `.venv/bin/python tools/paper_trade.py check\|score\|plan\|submit\|status` |

Every strategy was pre-registered in `reports/fyp_final/PROTOCOL.md` before it was run, and every variant tried is
counted in `reports/fyp_final/EXPLORATION_LOG.md`. The main findings are in `reports/fyp_final/RESULTS.md`.

## Data

Market data come from LSEG Workspace under the university's licence and are not included. See
`DATA_NOT_INCLUDED.md`.
