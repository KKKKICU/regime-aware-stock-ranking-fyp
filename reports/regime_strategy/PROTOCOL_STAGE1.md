# Stage 1 protocol — regime + exposure on the S&P 500 index (fixed before running)

Implements SPEC.md §3 Layers 2–3 and §6 Stage 1. Written 2026-11-24 before any result.

## Data
- P&L: SPY daily total return (Yahoo `Adj Close`, already net of SPY's expense ratio → the SPEC's
  separate 0.09% charge is **dropped** to avoid double counting). 1993-01-29 →.
- Regime features: `^GSPC` daily price returns minus the daily T-bill rate (DTB3/100/252, forward-filled),
  1970 → (needed for a 3,000-session training window before 1993). `^GSPC` = LSEG `.SPX` (corr 1.00000).
- Cash: DTB3. Borrowing (risk-matched only): DTB3 + 1%/yr.

## Jump model (Shu, Yu & Mulvey 2024, as read from arXiv v3)
- Features on excess returns R: log downside deviation (EWM half-life 10; DD = sqrt(EWM[R²·1{R<0}]));
  Sortino ratio half-life 20 and 60 (EWM mean R / DD at the same half-life). Paper's exact use of a log
  transform on DD was not verifiable from the text read; log is used here.
- Standardised with the training window's mean and std. K = 2, loss ½‖x−θ‖², jump penalty λ.
- Fit: coordinate descent (DP for states, means for centroids), 10 k-means++ initialisations
  (seeds 0–9), ≤ 20 iterations, keep the lowest objective.
- Training window: trailing 3,000 sessions; refit every 6 months (Jan/Jul) as in the paper (the SPEC's
  "monthly" is changed to the paper's frequency to keep runtime sane; recorded deviation).
- Online state: with parameters fixed, forward DP from the window start through day t; state at t =
  argmin of the forward cost (no future data).
- Bull = the state with higher cumulative excess return in the training fit.
- λ grid {0, 5, 15, 35, 50, 70, 150}; chosen **once** as the highest Sharpe of the 0/1 strategy
  (S4) over the validation period 1993-02-01 → 2007-12-31, then frozen. (Paper re-selects monthly over
  8-year windows; fixed λ is a SPEC choice that removes one tuning loop.)

## Execution
- Signal at close t → traded at close t+1 → first affects the return of day t+2 (one-day delay).
- Costs: 10 bps × |Δexposure| (5/25 bps sensitivity).
- Vol forecast σ̂: EWMA (half-life 21) of SPY daily returns, annualised.
- No-trade band: vol-scaling changes are executed only if |Δe| ≥ 0.10; regime switches always execute.

## Strategies (out of sample 2008-01-02 → last common date)
S1 SPY buy-and-hold · S2 10-month MA of ^GSPC month-end closes (in = SPY, out = T-bills, checked at month-end)
· S3 e = min(1, 16%/σ̂) · S4 JM 0/1 · S5 JM × min(1, 16%/σ̂) · S6 JM × min(1.5, σ_SPY,3y/σ̂).

## Stress windows (S&P 500 peak → trough; also peak → trough + 126 sessions to include recovery)
GFC 2008-01-02→2009-03-09 · 2011 2011-04-29→2011-10-03 · 2015-16 2015-05-21→2016-02-11 ·
2018Q4 2018-09-20→2018-12-24 · COVID 2020-02-19→2020-03-23 · 2022 2022-01-03→2022-10-12 ·
2025 tariff 2025-02-19→2025-04-08.

## Awareness tests (market state)
- Next-21-session realised vol and max drawdown of SPY, bear vs bull days; difference tested with a
  circular block bootstrap (block 21 days, 5,000 draws).
- False alarms: bear entries followed by SPY > +5% over the next 21 sessions.
- Detection lag: for each test-period drawdown ≥ 15%, sessions from peak to first bear signal.

## Success (from SPEC §6): S5 vs S1 — Sharpe higher, max DD ≤ 0.8×, CAGR ≥ S1 − 2%. JM justified only if
S4/S5 beat S2 on Sharpe and max drawdown. Sharpe-difference p-value: stationary block bootstrap on monthly
returns (mean block 3, 10,000 draws).
