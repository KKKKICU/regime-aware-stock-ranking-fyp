# Stock Relationships Research Lab

Local research prototype, frozen fixed universe on 2026-09-29. The 40 symbols are exactly those in `config/universe.csv`; SPY is the ETF benchmark. They are a convenient current-name sample, **not** historical S&P 500 constituents. Sector hints are approximate current labels, only displayed as such.

The 2026-10-01 extension adds editable hypothetical holdings (one to 20 stocks and optional cash), Ledoit–Wolf and sample covariance risk contributions, concentration and downside analysis, historical stress replays, explicit funding for proposed changes, return and cost attribution, exact heuristic score contributions, and a predefined top-ten inverse-volatility weighting variant. Current risk, replay of entered holdings, and monthly signal-driven strategy evaluation are distinct views. See `reports/METHODOLOGY.md`.

## Historical-universe integration

The supplied LSEG historical membership and price-close workbooks are integrated into the existing ranking, accounting and interface. S&P and Nasdaq price-return studies have executed; failures caused by missing exit prices are preserved. See [current status](PROJECT_STATUS.md), [reproduction](REPRODUCE.md), and [the study report](reports/pit/verified_20261008T045750866811Z_20261008T092325143539Z/REPORT.md). Membership and return conventions remain provisional; the original fixed-sample evidence stays separately accessible.

## Current verified workspace

Use [REPRODUCE.md](REPRODUCE.md) for the current Python 3.14 environment, frozen snapshot and executed research workflow. [PROJECT_STATUS.md](PROJECT_STATUS.md) records the verified state. The interface now follows [PRODUCT.md](PRODUCT.md): seven question-led navigation destinations, saved portfolio explanations, common-period strategy evidence, risk, methodology and three view depths. Dark mode is the default; light mode is available in Settings. Historical evidence remains exploratory and no live portfolio is represented.

## Original macOS setup

Python 3.11 or 3.12 and an 8 GB MacBook:

```bash
cd stock_relationship_lab
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python cli.py probe-max
python cli.py acquire
python cli.py audit
python cli.py evaluate
python -m unittest discover -s tests -v
python -m streamlit run app.py
```

`python cli.py update` repeats the full-history acquisition and promotes a new immutable snapshot only after validation. It is an explicit command; no job is scheduled. If the laptop is off, it cannot update. `python cli.py import-csv /path/to/folder` accepts `AAPL.csv`, `SPY.csv`, etc., each with `Date` and `Adj Close` headers; supply at least 30 of the fixed 40 stocks and SPY. Imported files retain their distinct source attribution. A CSV containing only unadjusted Close is rejected. The chosen source and adjustment convention require independent verification before empirical interpretation. The raw user files are read without provider relabelling. `requirements-tested.txt` pins the direct versions used in this Linux verification; macOS wheels and transitive dependencies still need validation on the student's laptop.

The 2026-10-01 attempt again received Yahoo HTTP 429 on AAPL and MSFT and stopped the batch. No complete snapshot or market-wide empirical analysis could run here. The app opens in an honest no-data state. Screenshots reported by the user from a different Mac environment were not accessible files. See `reports/DATA_AUDIT.md`, `reports/EVALUATION.md`, and `reports/TEST_REPORT.md`.

## Methods

Initial request begins 2010-01-01; `exchange_calendars` XNYS sessions define the reference grid through the last completed session after a conservative 18:00 New York availability delay. The Yahoo request explicitly sets `auto_adjust=False`, `actions=True`, `repair=False`, `keepna=True`, `prepost=False`, daily interval, timeout eight seconds and end-exclusive date. Raw OHLCV, `Adj Close` and corporate-event columns are retained where returned. The adjusted close is the primary research price; dividends are not added again. Yahoo's `Close` is not certified original as-traded data. Missing sessions are reindexed to NaN, and the following daily return remains NaN rather than spanning a gap.

The relationship engine computes matched-date Pearson and Spearman on 63, 126 or 252 sessions with at least `ceil(.90 × window)` pairs. SPY-adjusted correlation fits a separate intercept and SPY slope for each stock on common stock–stock–SPY observations inside that window, then correlates residuals. This only removes a fitted linear SPY component. Rolling values advance 21 sessions. An as-of cutoff applies before discovery. Positive and negative candidates are displayed separately.

Persistence uses trailing 126-session discovery and following 63-session evaluation at 63-session steps by default. It chooses five positive candidates; negative candidates are analysed separately. One hundred five-name random sets are drawn with seed 42 from remaining eligible names. All candidates are a descriptive reference. The displayed interval bootstraps whole evaluation-boundary means in circular blocks of two periods, 1,000 resamples. Overlapping windows, cross-stock dependence, limited periods and selected-pair multiplicity remain important limitations. Current sector hints are insufficiently verified for a same-sector control and are not used.

The ranking heuristic uses exactly 253 complete adjusted closes at an XNYS month-end decision. Its twelve features are defined in `reports/DATA_DICTIONARY.md`. The five component percentile ranks are weighted 50% momentum, 20% trend, 15% lower downside deviation, 10% lower volatility, and 5% shallower drawdown. Ties use average percentile rank; final scores tie by ticker. The weights are assumptions, not fitted parameters.

Signals formed at a month-end close enter at the next session close. Daily share holdings drift to the next monthly entry close. Cost is 0, 5, 10 or 25 basis points per dollar of **buy or sell notional**, with a bounded self-financing post-cost equal-weight solution. SPY and the contemporaneously eligible equal-weight universe use the same schedule and cost convention. The final endpoint is marked to market without liquidation cost. A missing held price raises an evaluation error; a future endpoint never decides comparator membership. Initial equity 1 is included in drawdown, CAGR uses elapsed days, and volatility uses daily observations.

The user-visible models are currently the fixed heuristic only. Elastic Net, XGBoost regression and LambdaMART are deferred because the real-data gate is blocked; no model was trained. The specified fold calendar and planned hyperparameters are recorded in `reports/MODELS.md`. No code claims a completed 2024–2025 final holdout.

## Snapshot and audit

`data/snapshots/<content-hash>/raw` contains per-ticker full provider responses. `processed/adjusted_close.csv` contains the XNYS-aligned panel. A manifest records source, timestamps, requested and actual range, schema, events, missingness, warnings, package versions, code hash, exclusions and processed hash. `data/current.json` is the single atomic pointer to an immutable snapshot. An interrupted staging write or a failed benchmark/universe gate leaves the old pointer intact. A repeated identical input gives the same analytical snapshot ID; operational attempt timestamps may differ. The package contains only a failed attempt log, not redistributed market prices.

The provider documentation confirms the history options and exclusive end date: [yfinance PriceHistory](https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html). Its [project page](https://ranaroussi.github.io/yfinance/) directs users to Yahoo terms and cautions that the API is intended for personal use. Do not put Yahoo or LSEG data in a public repository without confirming rights. [TradingView's correlation heatmap](https://www.tradingview.com/script/Y3PnzG2q-Correlation-Heatmap/) already compares multiple symbols. The proposed research contribution must be tested as a reproducible as-of discovery and persistence workflow, not claimed as a unique correlation search.
