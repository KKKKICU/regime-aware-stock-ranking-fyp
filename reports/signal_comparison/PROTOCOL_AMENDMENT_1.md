# Amendment 1 — corrected residual momentum (written 2026-11-25, after run1, before this run)

**Why.** Run1's RESMOM definition was mathematically degenerate. Residuals were summed over days
t−251 … t−21 of an OLS fit estimated on t−251 … t. OLS residuals sum to zero over the fit window, so
the score equalled minus the last month's residual return: a one-month reversal signal (rank
correlation −0.90 with 1-month return). This amendment replaces the definition with the published
construction. It is declared **post-hoc**: it was written after seeing run1, and it is reported
alongside run1, which stays unchanged.

**Scope.** One new signal only, **RESMOM2**. LMART2 is **not** re-run, even though it used the faulty
score as one of 13 features: its run1 conclusion (R1/R2 failure) comes from its label, and re-running
it would add a variant without changing the question. MOM, LMART, the controls, both universes, the
test window, P1/P2 construction, costs, metrics and bootstrap settings are all exactly as in
`PROTOCOL.md`.

## RESMOM2 definition (market-only version of Blitz, Huij & Martens 2011)
At decision month-end *T*, using closes ≤ *T* only:
1. Monthly closes are the last valid close of each calendar month, for the stock and for the
   universe's index (`.SPX` or `.NDX`). Monthly returns run over the 36 months ending at *T*
   (month 36 = the month ending at *T*).
2. Fit OLS with intercept: stock monthly return on index monthly return, over all available
   months of the 36.
3. Formation residuals = residuals of months 25 … 35 (t−12 … t−2). The most recent month (36) is
   excluded, the standard skip-month.
4. Score = sum of the 11 formation residuals ÷ their standard deviation (ddof = 1).
5. Eligibility: at least 24 valid monthly returns in the 36, and all 11 formation months present.
   Otherwise the score is NaN and the stock cannot be selected by RESMOM2. (Recent listings are
   excluded. This differs from MOM's universe, and the excluded share is reported.)

The estimation window (36 months) is longer than the formation window (11), so the zero-sum
identity no longer forces the score. A unit test checks the score is not simply the negative of the
last month's return.

## Decision rules (from protocol §6, applied to RESMOM2)
- **R3':** RESMOM2 replaces MOM if its P1 Sharpe ≥ MOM's in both universes **and** its max drawdown
  is no worse in both.
- **R4':** RESMOM2 "beats SPX" if its P1 excess CAGR vs SPX > 0 in both universes and its Newey-West
  t > 2 in at least one.
- Bootstrap one-sided p-values vs SPX and vs MOM are reported (5,000 draws, mean block 3, seed 0).

## Variant count
24 + RESMOM2 = **25**. Run once into `reports/signal_comparison/amendment1/`.
