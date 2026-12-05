# Stage 2 protocol — full strategy on point-in-time S&P 500 stocks (fixed before running)

Written 2026-11-24 after Stage 1 ran and **before** any Stage 2 result. Nothing from Stage 1 is
re-tuned: λ = 150 (chosen on 1993–2007 validation), vol target 16%, band 0.10, 1-day delay, costs.

## Stock sleeve (SPEC §3 Layer 1)
- Decisions: month-end sessions from 2016-01-29 (first with 252 sessions of LSEG prices); the sleeve
  runs from 2016 so the overlay has a volatility history before evaluation starts.
- Universe: `observed_member & !membership_uncertain`, ≥ 200 valid closes in the last 253 sessions,
  close available at the decision.
- Score: 12-1 momentum. Hold 25; keep holdings ranked ≤ 50; fill with best-ranked non-holdings.
- Weights: inverse 63-session volatility, cap 8%, renormalised (iterated until no weight exceeds the cap).
- Traded at the close of the first session after the decision; weights drift daily until the next rebalance.
  A stock whose prices stop is held as cash at 0% until the next rebalance.
- Cost: 10 bps × sleeve turnover on the rebalance day (charged at full sleeve size: slightly
  conservative when the overlay holds < 100%).
- Stock returns are LSEG price returns (no dividends).

## Overlay (SPEC §3 Layers 2–3)
Same JM bear signal as Stage 1 (λ = 150). σ̂ = EWMA (half-life 21) of the sleeve's daily returns.
T4 exposure = (1 − bear) × min(1, 16%/σ̂); T5 = (1 − bear) × min(1.5, σ_SPY,3y/σ̂). Same band, delay,
T-bill cash, borrowing at T-bill + 1%.

## Strategies, evaluation window 2019-02-01 → 2026-10-06
T1 SPY total return · T1p SPY price only (like-for-like with stock price returns) · T2 equal-weight all
eligible members (monthly rebalanced, price) · T3 sleeve fully invested · T4 full strategy · T5 risk-matched ·
T6 SPY total return with the S5 overlay (isolates what stock selection adds).
Success criteria: SPEC §6 (vs T1). Because stock returns exclude dividends (~1.3–1.8%/yr for the
index), results are also shown against T1p; the truth lies between the two comparisons.

## Attribution (explanation) — daily, summed by month, must reconcile exactly
r − r_SPY = (e − 1)(r_SPY − rf) [exposure] + e(r_sleeve − r_SPY) [selection]
+ financing spread on leverage + costs (overlay trades; sleeve costs sit inside r_sleeve).

## Health monitor (monthly, information ≤ decision date; rules fixed here, not fitted)
1. Sleeve 6-month excess vs SPY: < 10th pct of its own history → red; < 25th → amber.
2. Momentum rank IC (score vs next-month return) averaged over the last 6 completed months: < −0.05 red; < 0 amber.
3. Sleeve drawdown worse than 90% of its past daily drawdowns → red.
4. Sleeve 63-day beta to SPY > 1.4 or < 0.7 → amber.
5. Turnover > 2× its trailing-12-month mean → amber.
6. Momentum-crash condition (Daniel–Moskowitz): SPY 24-month return < 0 and SPY 21-day vol > 25% → red.
Status = worst flag. Test: next-3-month sleeve excess vs SPY for green vs amber/red months (2017→),
mean difference, hit rates, and Spearman of flag count vs next-3-month excess. If not predictive → "descriptive".

## Variants added: T3, T4, T5, T6 (4) → running total 12 (run1) + 6 (Stage 1) + 4 = 22.
