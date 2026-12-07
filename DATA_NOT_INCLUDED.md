# Data not included

This repository holds the source code, tests, notebooks, reports and figures of the Final Year Project
"Developing a Regime Aware Machine Learning System for Large Capitalization Stock Ranking and Portfolio Decisions"
(Wong Shi Hong, TP071359, Asia Pacific University).

The market data come from LSEG Workspace under the university's licence, which does not allow redistribution.
The raw workbooks, the parsed tables, the per-stock panels and the model caches are therefore **not** in this
repository, and neither are the Alpaca paper-trading keys (`.env`; see `.env.example`).
The figures and result tables in `reports/` are aggregates. The data can be shown on request.

How the data were extracted and processed is described in `reports/fyp_final/` and the notebooks in `notebooks/fyp_lseg/`.
The FYP unit tests run without the data: `python -m unittest tests.test_fyp_pipeline tests.test_fyp_explain tests.test_fyp_shap tests.test_fyp_live tests.test_fyp_update tests.test_benchmark_eval tests.test_regime tests.test_sleeve` (94 tests). Older provenance tests from earlier project phases need the local artifacts and are expected to fail here.
