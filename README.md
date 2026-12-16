# Regime-Aware Machine Learning System for Large-Cap Stock Ranking

Source code for the Final Year Project *Developing a Regime Aware Machine Learning System for Large Capitalization
Stock Ranking and Portfolio Decisions*.

- **Student:** Wong Shi Hong, TP071359, APD3F2605CS(DA)
- **Programme:** BSc Computer Science with a specialism in Data Analytics, Asia Pacific University
- **Supervisor:** Ts. Mohammad Namazee Bin Mohd Nizam
- **Second marker:** Ms. Hairul Aysa Binti Abdul Halim Sithiq

## Links

| What | Where |
|---|---|
| Source code (this repository) | https://github.com/KKKKICU/regime-aware-stock-ranking-fyp |
| Public results website | https://kkkkicu.github.io/regime-aware-stock-ranking-fyp/ |
| Executed notebooks, readable in the browser | https://github.com/KKKKICU/regime-aware-stock-ranking-fyp/tree/main/notebooks/fyp_lseg |

## What the system does

The system ranks the point-in-time members of the S&P 500 once a month, builds a top-10 portfolio, can reduce
market exposure with a trend or volatility rule, and reports how reliable each month's recommendation is. Every
model is evaluated out of sample with an expanding walk-forward test (2019–2026) and confirmed once on an earlier
sample (2006–2015). Results are shown in a Streamlit dashboard and a public website. For a live demonstration, the
picks are sent to an Alpaca **paper** trading account.

This is research software, not investment advice.

## What you can run, with and without the data

The market data come from LSEG Workspace under the university's licence, so they are not in this repository (see
`DATA_NOT_INCLUDED.md`).

| Without the licensed data | Needs the licensed LSEG data |
|---|---|
| Install the project and run the unit tests | Parse the LSEG workbooks and build the modelling panel |
| Read the executed notebooks 01–11 with all their tables and charts (on GitHub, or locally in Jupyter) | Re-execute the notebooks and rerun the walk-forward models |
| Visit the public results website | Run the Streamlit dashboard (it reads the exports built from the data) |
| Read the protocols and results write-ups in `reports/` | Score a new month and paper trade |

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
tools/                      Command-line entry points (see "Running the full pipeline" below)
notebooks/fyp_lseg/         Notebooks 01–11: EDA, pre-processing, modelling, tuning, RQ1–RQ3, diagnostics,
                            explorations and the regime-aware system. src/ holds their plain-Python sources.
tests/                      Unit tests (unittest)
reports/fyp_final/          Pre-registered protocol, results, exploration log, report figures, Phase C tables
reports/ml_comparison/      Protocol and results of the first model comparison, data dictionary
reports/lseg_data_request/  Builders for the LSEG extraction workbooks and the field coverage tests
```

## Setup (step by step)

### 1. Install the requirements

- **Python 3** (tested with Python 3.14 on macOS). Check it with `python3 --version`.
- **Git** (optional; you can also download the repository as a ZIP from GitHub).

### 2. Get the code

```bash
git clone https://github.com/KKKKICU/regime-aware-stock-ranking-fyp.git
cd regime-aware-stock-ranking-fyp
```

If you have the ZIP instead, unzip it and open a terminal in the unzipped folder.

### 3. Create a virtual environment and install the packages

macOS or Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

Windows (Command Prompt or PowerShell):

```bat
py -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
```

On Windows, write `.venv\Scripts\python` wherever this README says `.venv/bin/python`.

### 4. Run the unit tests (no data needed)

```bash
.venv/bin/python -m unittest tests.test_benchmark_eval tests.test_fyp_pipeline tests.test_fyp_explain \
  tests.test_fyp_shap tests.test_fyp_live tests.test_fyp_update tests.test_fyp_site tests.test_regime tests.test_phase_c
```

102 tests; 2 are skipped when the licensed data are absent. `tests/test_benchmark_eval.py` includes the future-corruption test: it changes every price after a
decision date and checks that the features at that date do not change.

### 5. Read the notebooks

The notebooks are stored with their outputs, so they can be read without running anything:

- **In the browser:** open them on GitHub (link above).
- **Locally in Jupyter:**
  ```bash
  .venv/bin/python -m pip install notebook
  .venv/bin/python -m notebook notebooks/fyp_lseg
  ```

| Notebook | Content |
|---|---|
| 01_eda | Exploratory data analysis: inventory, point-in-time universe, returns, fundamentals, the short-interest trap |
| 02_preprocessing | Timing rules, identity repair, labels, features, leakage checks, walk-forward design |
| 03_modelling | The five models and the ensemble: training checks, rank IC, deciles, portfolios, feature importance |
| 04_tuning_and_comparison | Hyper-parameter tuning and the final model comparison |
| 05–07 | Research questions RQ1 (ranking), RQ2 (regime exposure), RQ3 (reliability) |
| 08–11 | Diagnostics, explorations and the full regime-aware system |

## Running the full pipeline (needs the licensed LSEG data)

Run these from the project folder, in this order. The examiners can be shown the data on request.

| Step | What it does | Command |
|---|---|---|
| 1. Build the extraction workbooks | One Excel workbook per data phase, with the LSEG formulas (needs the point-in-time membership list, which is not included) | `.venv/bin/python reports/lseg_data_request/build_terminal_workbooks.py` |
| 2. Run them at an LSEG Workspace terminal | Refresh every sheet, save, and put the files in `~/Downloads` with the names listed in `lab/lseg_ingest.py` | (at the terminal) |
| 3. Parse the workbooks | Tidy tables in `data/lseg/phase_abd/` | `.venv/bin/python lab/lseg_ingest.py` |
| 4. EDA and pre-processing | Executes notebooks 01–02 and saves the modelling panel | `.venv/bin/python tools/build_notebooks.py 01 02` |
| 5. First model comparison | Default and tuned models (notebooks 03–04) | `.venv/bin/python tools/run_ml_comparison.py default` then `tuned` |
| 6. Final walk-forward run | All rankers, 2019–2026 (RQ1) | `.venv/bin/python tools/run_fyp_final.py rq1` |
| 7. Research-question notebooks | RQ1–RQ3, diagnostics, explorations | `.venv/bin/python tools/build_notebooks.py 03 04 05 06 07 08 09 10 11` |
| 8. Confirmation sample, 2006–2015 | Run once | `.venv/bin/python tools/run_phase_c.py build`, `quality`, `confirm` |
| 9. Dashboard data | Monthly series, explanations, SHAP values | `tools/export_fyp_dashboard.py`, `tools/export_fyp_explain.py`, `tools/export_fyp_shap.py` |
| 10. Report figures | Charts used in the report | `.venv/bin/python tools/export_report_figures.py` |
| 11. Dashboard | Opens at http://localhost:8501 | `.venv/bin/python -m streamlit run fyp_app.py` |
| 12. Public website | Rebuilds `reports/fyp_final/website/index.html` | `.venv/bin/python reports/fyp_final/website/build_site.py` |

Every strategy was pre-registered in `reports/fyp_final/PROTOCOL.md` before it was run, and every variant tried is
counted in `reports/fyp_final/EXPLORATION_LOG.md`. The main findings are in `reports/fyp_final/RESULTS.md`.

### The dashboard

`fyp_app.py` has four chapters:
1. Did it beat the index?
2. Why not?
3. Can you trust a pick?
4. Update the data.

Chapter 4 is the monthly pipeline. It lists the missing month-ends and builds one LSEG workbook for them. You run
that workbook at the terminal and upload it. Chapter 4 then checks and scores it, refreshes the dashboard, and can
republish the public website.

## Paper trading with Alpaca (step by step)

The live demonstration sends the model's monthly picks to an Alpaca **paper** account: simulated trading with
virtual money. The client in `lab/alpaca_paper.py` only talks to `https://paper-api.alpaca.markets` and refuses
any other address, so it cannot place a real trade. Only stock symbols and dollar amounts are sent to Alpaca; the
LSEG data never leave the computer.

### 1. One-off setup

1. **Create an Alpaca account** at [alpaca.markets](https://alpaca.markets) (sign up with an email address; no
   funding is needed). Every account comes with a paper trading account holding $100,000 of virtual money.
2. **Generate paper API keys.** In the Alpaca dashboard, switch to the **Paper** account, open **API Keys** and
   click **Generate**. Copy the key ID and the secret; the secret is shown only once.
3. **Add the keys to `.env`.**
   ```bash
   cp .env.example .env
   ```
   Open `.env` and paste the two values after `APCA_API_KEY_ID=` and `APCA_API_SECRET_KEY=`. Leave
   `APCA_API_BASE_URL` as the paper address. `.env` is git-ignored; never commit it or share the keys.
4. **Test the connection** (read-only, places no orders):
   ```bash
   .venv/bin/python tools/paper_trade.py status
   ```
   A new account shows `paper equity $100,000.00` and no positions.
5. **Check the live code path** against the backtest (needs the licensed data, no broker):
   ```bash
   .venv/bin/python tools/paper_trade.py check
   ```
   It rebuilds one historical month with the live code and confirms that the features, the model scores and the
   top 10 are the same as in the research pipeline.

### 2. Every month

The model makes one decision a month, at the month-end close, and holds for a month. No real-time data are needed.

1. **Make the LSEG workbook.** After a month ends, open the dashboard's **Update the data** tab, which lists the
   month-ends not yet scored and downloads one workbook covering all of them. Without the dashboard:
   `.venv/bin/python reports/lseg_data_request/build_live_workbook.py <first month-end> <last month-end>`.
2. **Run it at an LSEG Workspace terminal** on or after the first working day after the month-end, so the month-end
   values are final, and save it. `reports/fyp_final/live/LSEG_LIVE_SESSION.md` explains each sheet.
3. **Score it.** Upload the saved workbook in the Update tab, or run
   ```bash
   .venv/bin/python tools/paper_trade.py score --workbook <saved file> --exports
   ```
   The workbook is checked first (every sheet read, data reaching each month-end, at least 90% of members priced).
   Each month is then scored oldest first with the five models from the January fit: their percentile ranks are
   averaged and the top 10 companies get 10% each. The picks go to `reports/fyp_final/live/<month-end>/picks.csv`.
4. **Preview the orders** (sends nothing):
   ```bash
   .venv/bin/python tools/paper_trade.py plan --decision <month-end, e.g. 2026-11-30>
   ```
   It reads the paper account and lists the orders that move the holdings to the new picks: sells first, then buys,
   as dollar-amount (fractional) market orders. Trades under $1 are skipped.
5. **Send the orders**, preferably while the US market is open (9:30–16:00 New York time):
   ```bash
   .venv/bin/python tools/paper_trade.py submit --decision <month-end> --confirm
   ```
   Orders sent outside market hours wait for the next open. Each order has an id made from the month-end, the symbol
   and the action, so running `submit` twice never places the same order twice.
6. **Track the result** against SPY:
   ```bash
   .venv/bin/python tools/paper_trade.py status
   ```
   This writes `reports/fyp_final/live/track.csv`: the account and SPY, both 1.0 at the close before the first fill.
7. **Update the public website** with the positions and the latest account value:
   ```bash
   .venv/bin/python tools/export_site_portfolio.py
   .venv/bin/python reports/fyp_final/website/build_site.py
   ```
   Then publish it from the dashboard's **Update the data** tab ("Rebuild and publish the website").

Notes:
- **Missed months** are not lost: the next workbook asks for every missing month-end, and they are scored in order.
  A month that fails its checks stops the update there, so no month is skipped.
- **Yearly refit:** the models are refitted each January. The refit is not automated yet, so month-ends from
  January 2027 on are shown as waiting and are not scored.
- The full rules of the demonstration are in `reports/fyp_final/live/PROTOCOL.md`. A few weeks of paper trading
  are a demonstration that the system runs, not evidence that it performs.

## Data

Market data come from LSEG Workspace under the university's licence and are not included. See
`DATA_NOT_INCLUDED.md`.
