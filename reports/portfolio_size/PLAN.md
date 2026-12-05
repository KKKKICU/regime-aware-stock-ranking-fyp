# PORTFOLIO-SIZE-1 — saved-ranking concentration sensitivity

Registered 2026-10-29 before evaluating enlarged portfolios. This is exploratory because the 2024–2026 Nasdaq and 2023–2026 S&P periods have already been inspected. It cannot validate a new investment rule or repair ranking accuracy.

## Question and frozen inputs

Does selecting more names from the **same saved monthly ordering** change realized wealth, risk, concentration and turnover? Keep LSEG snapshot `66d5c0c2d8af723b0ad2`, frozen original LambdaMART A predictions, the existing 12–1 momentum scores, point-in-time eligible set, next-session-close execution, equal weights, monthly rebalance, 10 bps per traded dollar, reviewed security events, zero cash interest and final mark-to-market endpoint unchanged. No model fit, feature, label, ranking score, calendar, source price or event term changes.

Evaluate Nasdaq Top 10 and Top 20 for LambdaMART A and simple momentum. Evaluate S&P 500 Top 10, Top 20 and Top 50 for both. Top 50 is approximately a decile of the S&P candidate set, but approximately half of the Nasdaq set; no Nasdaq Top 50 experiment is registered here. Use each market's frozen LambdaMART test calendar so strategies are paired. Benchmark is the native price index (.NDX or .SPX), separately labelled and not an investable total-return ETF.

The primary result is the 10-bps complete-period self-financing ledger, if available. A missing held or execution price stops that portfolio; no survivor filtering, last-price carry, fictitious sale, zero recovery or altered security event is allowed. Report first failure and number of remaining decision periods rather than a full-period CAGR for a blocked case. Retain every original artifact unchanged. Reconcile completed daily wealth, events, trades and costs independently; verify frozen Top-10 controls; verify every selection belongs to that day's saved eligible set and includes the Top-10 prefix. Record selection count and eligible-universe distribution.

Interpretation: portfolio size changes the mapping from rankings to positions and therefore realized return variability. It does not change Rank IC or the saved ranking. Results on this inspected interval are descriptive and must not be used to select a new default portfolio size without a fresh prospective evaluation.
