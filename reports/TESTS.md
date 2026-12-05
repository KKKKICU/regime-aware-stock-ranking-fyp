# Executed verification

The full log is `test_run.log`: **14 tests ran, 14 passed**, 35.666 seconds on the provided runtime. This count groups several required assertions into one named test; it is not a claim that all thirty prompt identifiers passed.

Test environment: Python 3.12.14, pandas 3.0.6, NumPy 2.5.3, yfinance 1.7.0, exchange_calendars 4.13.2, Streamlit 1.64.0 and Plotly 7.1.0. These were observed versions, not exact install pins for future machines.

| Requirement area | Executed evidence |
|---|---|
| Missing XNYS session, return gap, 90% coverage | Missing row inserted, next return NaN, 13/126 missing excludes pair |
| Correlation | Perfect positive/negative, constant exclusion, stock/SPY exclusion, symmetry, as-of isolation, common-market residual control |
| Ranking and chronology | Column-order determinism, complete lookback exclusion, next-session execution and exact relative label, strict endpoint purge |
| Portfolio | Full replacement nearly 200% notional at 10 bp; hand-computed drift rebalance, post-cost equity identity; initial-loss drawdown and elapsed-time CAGR; missing held/comparator price raises rather than omitting a period |
| Snapshot and provider | Idempotent analytical hash, injected before-pointer failure retains old version, SPY failure blocks promotion, full-history revision replaces early adjusted values, two HTTP 429s suspend batch and retain prior pointer |
| Interface | Honest no-data error; synthetic populated run with score equal to engine output, no Streamlit exceptions |

T15–T17 (training-only scaler, LambdaMART group validation and fitted-input leakage) are **not applicable yet** because learned models were deferred. The current tests do not verify actual provider response compatibility, historical identity continuity, real corporate-event accounting, network runtime, or visual layout. The synthetic integration summary is `SYNTHETIC_INTEGRATION.json`.

Manual review caught an issue after the first draft: the final scheduled month was being rebought at the evaluation endpoint. The simulator now treats that final execution close as a mark-to-market boundary with no final trade. A separate review also replaced a non-atomic per-file update with an immutable directory plus one atomic pointer.
