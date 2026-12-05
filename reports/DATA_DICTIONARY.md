# Data dictionary and eligibility

| Name | Definition | Availability |
|---|---|---|
| `Adj Close` | Yahoo adjusted close with `auto_adjust=False`, or user CSV explicitly labelled adjusted | Daily after completed session |
| `return` | `Adj Close[t]/Adj Close[t-1] − 1`, no fill | Two consecutive XNYS sessions |
| `mom1`, `mom3`, `mom6` | `P[t]/P[t−21/63/126] − 1` | Month-end |
| `mom12_1` | `P[t−21]/P[t−252] − 1` | Month-end |
| `ma50`, `ma200` | `P[t]/mean(last 50/200 prices) − 1` | Month-end |
| `vol63`, `vol252` | Sample SD of last 63/252 daily returns × sqrt(252) | Month-end |
| `downside63` | Root mean square of negative parts of all last 63 returns × sqrt(252) | Month-end |
| `drawdown252` | Positive magnitude of worst price peak-to-trough decline in 253 closes | Month-end |
| `beta126` | Covariance of stock and SPY returns divided by SPY variance | Month-end |
| `idio126` | Sample SD of stock residuals after same-window SPY regression × sqrt(252) | Month-end |
| `target` | Stock adjusted return from next execution close to following execution close, minus SPY over identical dates | Label endpoint only |
| `score` | Weighted cross-sectional percentile component ranks | Month-end |
| `traded_over_pre_equity` | Sum of absolute dollar buys and sells / pretrade equity | Execution close |
| `half_l1` | Half of absolute difference between target weights and drifted pretrade weights | Execution close |

Every feature uses a complete 253-price XNYS session lookback and valid SPY observations. Missing endpoints or any internal missing price exclude that ticker-month. Exclusions are visible through absent ranks but per-month reason counts are a known reporting gap. Current company names, exchange, currency and sector fields may be unavailable from history metadata; `null` is reported rather than guessed.
