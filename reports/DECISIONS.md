# Decision and tool register

| Item and source type | Problem and requirements | Adoption and reason |
|---|---|---|
| [yfinance PriceHistory API](https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html), official package documentation | Daily Yahoo data, explicit adjustment, corporate events and missing rows; free personal research use subject to underlying terms; network required | Adopted as first provider. The environment returned HTTP 429, so no dataset was certified. |
| [exchange_calendars](https://github.com/gerrymanoim/exchange_calendars), project documentation | Correct XNYS sessions for absent rows; open source, small memory footprint for this panel | Adopted. Calendar reindexing prevents two-session changes from becoming one-day returns. |
| [Stooq free historical market data](https://stooq.com/db/h/), provider page | Possible alternative daily history; adjustment and distribution comparability to Yahoo need verification | Investigated, deferred. Direct CSV request timed out and the retrieved page did not establish a compatible adjusted total-return convention. No series were spliced. |
| [TradingView Correlation Heatmap](https://www.tradingview.com/script/Y3PnzG2q-Correlation-Heatmap/), vendor product page | Existing multi-symbol comparison | Competitor reference. Automatic scanning or a graph alone is not a novelty claim. |
| Temporal block bootstrap, predeclared local method | Repeated evaluation boundaries are dependent; 1,000 circular block samples of two boundaries, seed 42 | Implemented for exploratory uncertainty. Under 20 periods, label preliminary. |

No paid tool or LLM API was used. The numerical pipeline uses one process and no worker pool. Company business evidence and same-sector controls are deferred without verified source and date. No research paper was added merely to decorate the prototype.
