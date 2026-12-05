# Data inventory and provenance — 2026-10-01

| Item | Observed state |
|---|---|
| Fixed selection | 40 ticker names in `config/universe.csv`, unchanged; SPY separately |
| Latest report/screenshot | User described a Mac snapshot ending 2026-09-28; underlying files were not attached here and could not be inspected |
| This workspace | No `data/current.json`, snapshot, raw daily price files, fitted model, or saved real-data evaluation |
| Current attempted provider | Yahoo via yfinance 1.7.0, `auto_adjust=False`, `repair=False`, `actions=True`, `keepna=True`, interval `1d`, end exclusive |
| Target cutoff at attempt | 2026-09-30, after 18:00 America/New_York completed-session rule |
| Attempted requests | AAPL and MSFT, each `YFRateLimitError('Too Many Requests. Rate limited. Try after a while.')` |
| Remaining requests | 39 symbols (including NVDA and SPY) intentionally not attempted after two rate limits |
| Usable stock/ETF rows | 0 / 0; no live first/last date, columns, missing-session, corporate-action or return counts can be asserted |
| Promotion result | Failed: `SPY=False, stocks=0`; no pointer or partial snapshot created |
| LSEG exports | Not attached in this workspace; no provider overlap comparison |

The request log `data/last_attempt.json` records the exact attempted and unattempted names. The selection is current-name, approximately sector-spanning and survivor-selected. The prior report's 2015–2025 membership and delisting issues cannot be resolved from files absent here. The test fixture makes entirely synthetic adjusted prices and cannot support a market finding.

The pipeline keeps raw downloaded responses and processed XNYS-grid adjusted closes in separate snapshot directories when data are available. Its audit records schema, first/last dates, rows, missing values/sessions, duplicate dates, currency, exchange/timezone metadata, dividends, splits, suspicious moves and staleness. It rejects duplicate dates and invalid adjusted close, preserves gaps as NaN, flags large returns without deleting them, and only changes `current.json` after complete validation. The current attempt did not reach this audit stage.
