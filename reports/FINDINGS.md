# Findings as executed on 2026-09-29

## Status

- **Software:** Local acquisition, auditing, immutable snapshot promotion, correlation discovery, persistence experiment, fixed ranking, daily portfolio accounting and Streamlit views implemented. A synthetic 40-name integration fixture exercised 12 strategy/cost paths. These are software checks, not investment findings.
- **Data:** No usable 40-stock real-data snapshot. Maximum-history AAPL and NVDA requests returned Yahoo HTTP 429. Full initial acquisition returned 429 for AAPL and MSFT, then suspended; 39 symbols including SPY were not requested. Actual returned dates, rows, fields and corporate events are therefore unavailable. Stooq's one CSV request timed out. `data/last_attempt.json` records the batch.
- **Models:** Fixed heuristic coded and tested on synthetic fixtures; Elastic Net, XGBoost regression and LambdaMART not trained. No learned-model fold or final holdout outcome.
- **Statistical evidence:** No real-data relationship discovery, market-adjustment impact, persistence difference or uncertainty result.
- **Investment evidence:** No real-data portfolio, SPY comparison or return claim.
- **Workflow benefit:** Functional automatic search tested with controlled data, but no participant comparison; RQ5 remains unvalidated.

The best next step is one authorised complete adjusted daily panel for the frozen 40 names and SPY. Run the included acquisition on a network that permits it, or import permissible labelled CSVs; inspect the audit before evaluation. Do not alter weights or date boundaries based on the eventual result.

## Data gate

| Attempt | Requested | Actual outcome |
|---|---|---|
| AAPL maximum daily history | `period=max`, explicit unadjusted response | HTTP 429, zero usable rows |
| NVDA maximum daily history | Same | HTTP 429, zero usable rows |
| Full daily batch from 2010-01-01 | 40 fixed names + SPY | AAPL and MSFT returned 429; batch stopped; no snapshot |
| Stooq alternative, AAPL CSV sample | Public daily URL | Timed out; adjustment convention not established |

No source was substituted or merged. Nothing here establishes that Yahoo is generally unavailable on the user's Mac; only this execution environment was tested.

## What the controlled integration showed

One clearly synthetic 40-name, 757-XNYS-session fixture produced 22 monthly trades and 463 daily marked rows for the top-ten strategy at 10 bp. The same run exercised gross, 5, 10 and 25 bp paths for top-ten, SPY and eligible-universe comparators. It took 14.11 seconds and peaked at approximately 121.3 MB RSS in this environment. These timings exclude network acquisition and do not establish Mac performance. No synthetic return numbers are presented as market evidence.

The app was launched and its no-data and populated states were checked using Streamlit's framework test. The populated table's heuristic score matched the analytical engine. Browser visual access to this local server was unavailable across tool processes; no screenshot or visual QA claim is made.
