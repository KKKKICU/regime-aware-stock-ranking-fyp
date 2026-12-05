# Benchmark evaluation protocol (pre-registered 2026-11-24, before any run)

Status: **exploratory**, user-authorised. Not supervisor-approved as the primary
IR design (the IR specifies a fixed-survivor 2014–2023 sample; this uses the
point-in-time S&P 500, 2016–2026). Every choice below was fixed before the first
run. Any later change must be recorded here as a deviation, with the original
result kept.

## Question
Can a model-ranked, monthly-rebalanced long-only portfolio of S&P 500 members
beat the S&P 500 index after costs, out of sample — and does each added layer of
complexity (multi-signal, linear ML, gradient boosted ranking, regime overlay)
add value over the layer below it?

## Data (local LSEG workbooks only)
- Universe: S&P 500 members observed at each month-end decision date, from
  `reports/historical_coverage/run3/security_month_eligibility.csv`
  (`observed_member & !membership_uncertain`). Former members included.
- Prices: `staging.sqlite` `PriceClose`, de-duplicated. Verified 2026-11-24:
  **split-adjusted, not dividend-adjusted** (AAPL 2020-08-28 = 499.23/4;
  2016-01-04 = 105.35/4). All returns are therefore *price* returns.
- Benchmark: `.SPX` Price Close (also a price index, so like-for-like). The LSEG
  total-return sheet is empty, so dividends are excluded on both sides; the
  bias this leaves (portfolio yield ≠ index yield) is reported, not corrected.
- Stocks need ≥ 200 valid closes in the trailing 253 sessions (past data only).

## Timing
- Decision t = month-end. Features use closes ≤ t.
- Execution: enter at close of the first session after t, exit at close of the
  first session after t+1 (one-day lag; no same-close trading).
- Stocks whose prices stop during the holding month are valued at their last
  available close (merger/delisting approximation). Sensitivity: an extra −30%
  on those terminal exits (Shumway 1997 performance-delisting magnitude).

## Features (12, cross-sectionally percentile-ranked each month)
IR core eight: mom12_1, mom6_1, mom1, vol63, down63, mdd252, beta126, idio126.
Added, each with a published basis: hi52 (George & Hwang 2004, 52-week-high),
logcap (size), logdvol (liquidity), max21 (Bali, Cakici & Whitelaw 2011, MAX).
Missing ranks → 0.5.

## Models (fixed hyper-parameters, no test-period tuning)
1. `MOM` — 12-1 momentum rank (Jegadeesh & Titman 1993).
2. `MOMRISK` — mean rank of mom12_1, mom6_1, hi52, minus vol63 rank (transparent heuristic).
3. `ENET` — ElasticNetCV (l1_ratio ∈ {0.1, 0.5, 0.9}, year-blocked GroupKFold
   inside the training window) on the percentile rank of next-month return.
4. `LMART` — XGBoost `rank:ndcg`, quintile grades per month, depth 3, 300 trees,
   lr 0.05, subsample 0.8, colsample 0.8, min_child_weight 50, seed 0.
5. `ENSEMBLE` — mean of the cross-sectional ranks of MOMRISK, ENET, LMART.

Walk-forward: retrain every January on all decisions whose exit date precedes
the current decision (expanding window, label-overlap purged). First test
decision 2019-01-31 (≥ 3 years training); last 2026-08-31.

## Portfolios
- Top 10 equal-weight (IR) and top 50 equal-weight (diversified). Monthly
  rebalance, 10 bps one-way cost on traded weight (5/25 bps sensitivity).
- Regime overlay (RQ2): 50% invested when SPX at t is below its 10-month moving
  average, else 100%. Cash earns 0 (no T-bill series available — conservative).
  The same overlay is applied to SPX itself as the "otherwise identical" control.
- Controls: SPX; equal-weight all members (separates model skill from the
  equal-weight/size tilt inherent in any top-k EW portfolio).

## Reported metrics
CAGR, volatility, Sharpe (0 rf), max drawdown, annualised excess vs SPX,
tracking error, information ratio, Newey-West (3 lags) t-stat of monthly excess,
monthly hit-rate, turnover; rank IC (Spearman) mean and t-stat per model;
sub-periods 2019–2021 and 2022–2026. 5 models × 2 sizes + overlays ≈ 14
variants are compared, so the best of them is expected to look good by chance:
a single-variant t-stat near 2 is **not** sufficient evidence (Bailey & López de
Prado 2014).

## Data-pipeline check
Cap-weighted return of the reconstructed membership vs `.SPX` monthly return
(correlation, tracking error). Large disagreement would invalidate the panel.
