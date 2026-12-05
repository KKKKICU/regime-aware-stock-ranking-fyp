# Out-of-sample benchmark evaluation — results (run1, 2026-11-24)

Design: `PROTOCOL.md` (pre-registered before running). Code: `lab/benchmark_eval.py`,
`tools/run_benchmark_eval.py`, tests `tests/test_benchmark_eval.py` (6 pass, incl. a
future-price-corruption look-ahead test). Raw outputs: `run1/` (summary, sub-periods,
sensitivities, rank IC, monthly returns, fitted-model metadata). Status: **exploratory**,
point-in-time S&P 500, not the IR's fixed-survivor design.

**Test window:** 92 monthly decisions, 2019-01-31 → 2026-08-31 (last outcome 2026-10-01),
~496 point-in-time members per month including later-removed stocks. All returns are
**price returns** (dividends excluded on both sides — see caveats).

## Data validation
- `PriceClose` is split-adjusted, not dividend-adjusted (AAPL 2020-08-28 = 499.23/4 exactly; 2016-01-04 = 105.35/4).
- Reconstructing a cap-weighted index from the membership file + prices tracks `.SPX`:
  correlation **0.997**, tracking error **1.2%/yr** over 128 months. The panel is fit for this research.
- Missing next-month return: 0.02% of rows; terminal exits (price stops mid-month): 0.11%.

## Headline results (net of 10 bps one-way costs)

| Strategy | CAGR | Vol | Sharpe | Max DD | Excess vs SPX /yr | TE | IR | NW t |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **SPX (benchmark)** | 14.5% | 17.0% | 0.89 | −24% | — | — | — | — |
| Equal-weight all members | 10.2% | 18.8% | 0.61 | −32% | −4.4% | 7.1% | −0.50 | −1.49 |
| MOM top 10 (12-1 momentum) | **22.9%** | 31.4% | 0.82 | −34% | **+8.3%** | 23.3% | 0.45 | 1.26 |
| MOM top 50 | 16.1% | 20.6% | 0.83 | −26% | +1.6% | 11.4% | 0.18 | 0.54 |
| MOMRISK top 10 (heuristic) | 4.8% | 14.4% | 0.40 | −23% | −9.8% | 12.5% | −0.75 | −2.30 |
| MOMRISK top 50 | 7.2% | 14.9% | 0.54 | −26% | −7.4% | 10.2% | −0.69 | −2.27 |
| LambdaMART top 10 | 13.5% | 49.0% | 0.52 | −67% | −1.0% | 36.4% | 0.28 | 0.97 |
| LambdaMART top 50 | 13.7% | 34.4% | 0.55 | −52% | −0.9% | 20.8% | 0.19 | 0.60 |
| Ensemble top 10 | 15.0% | 27.1% | 0.66 | −30% | +0.4% | 20.4% | 0.13 | 0.39 |
| Ensemble top 50 | 12.9% | 20.5% | 0.70 | −26% | −1.6% | 10.4% | −0.08 | −0.22 |
| SPX with regime overlay | 11.6% | 13.1% | 0.91 | −22% | −3.0% | 6.4% | — | −1.99 |
| MOM top 50 + regime | 11.4% | 16.1% | 0.75 | −23% | −3.2% | 11.6% | −0.26 | −0.87 |
| Ensemble top 50 + regime | 8.8% | 16.0% | 0.61 | −22% | −5.7% | 10.9% | −0.49 | −1.59 |

**Elastic Net is degenerate:** its in-sample cross-validation chose all-zero coefficients in all 8
walk-forward years (alpha ≈ 0.013–0.034). It predicts a constant, so its "top-k" is an
alphabetical tie-break; those rows (in `run1/summary.csv`) are **not valid portfolios** and are
excluded above (deviation from protocol, recorded here). In the ensemble, the constant ENET
rank contributes nothing, so ENSEMBLE ≈ average of MOMRISK and LambdaMART.

Rank IC (Spearman, score vs next-month return, mean over 92 months): MOM 0.009 (t 0.41),
MOMRISK −0.001, LambdaMART −0.001, Ensemble 0.002. **None of the scores has a detectable
cross-sectional predictive relationship** in this window.

## Robustness
- **Sub-periods.** MOM top 10: −13.5%/yr vs SPX in 2019–2021, +23.9%/yr in 2022–2026 (t 1.99).
  Its full-period edge comes almost entirely from 2023–2026 (2026 Jan–Aug alone: +63.8%).
  Every strategy flips sign between the two halves except MOMRISK (negative in both).
- **Costs.** MOM top 10 excess: +8.9% (5 bps), +6.8% (25 bps). MOM top 50 goes to +0.3% at 25 bps.
  Ensemble top 10 turns negative at 25 bps (turnover 131%/month).
- **Delisting haircut (−30% on terminal exits):** MOM top 10 unchanged (+8.3%); MOM top 50 +0.8%; Ensemble top 10 −1.8%.
- **Regime overlay (RQ2):** cutting to 50% below the 10-month average lowered drawdowns slightly
  (SPX −24% → −22%) but cost ~3%/yr of return in this window, for both SPX and the stock
  portfolios. Cash earns 0% here (no T-bill series), which overstates the cost by roughly
  the T-bill rate × time spent at 50% — small, but non-zero in 2022–2026.

## What this means
1. **Nothing beats the index with statistical credibility.** The best variant (MOM top 10, +8.3%/yr)
   has t = 1.26 as a single test, and it was the best of ~12 valid variants. After a
   multiple-testing adjustment it is clearly not significant. It is also concentrated (10 stocks,
   31% vol, 23% tracking error) and regime-dependent.
2. **The equal-weight headwind is big.** Equal-weighting all members lost 4.4%/yr to cap-weighted
   SPX in this mega-cap-led period. Any top-k equal-weight portfolio starts from that hole; relative
   to equal-weight, MOM top 50 is +5.9%/yr. A fair test of *stock-selection skill* should compare
   to equal-weight (or cap-weight the selection), and a fair test of *beating an index fund* to SPX.
3. **Added complexity did not earn its place.** Elastic Net found no linear signal; LambdaMART
   produced ~zero rank IC and chose high-volatility stocks (49% vol, −67% drawdown). With ~500
   stocks × 92 months and 12 standard price features, the signal-to-noise is too low for ML to
   find structure that plain momentum doesn't already capture. This matches Gu-Kelly-Xiu's point
   that ML gains come mostly from small/illiquid stocks and rich feature sets, not large caps with price features only.
4. **The low-risk tilt hurt.** Penalising volatility (MOMRISK) underperformed in both halves —
   2019–2026 rewarded high-beta growth.

## Caveats (what is not verified)
- Price returns only. SPX dividend yield was ~1.3–2% in this window; low-yield momentum/growth
  portfolios are favoured by a price-only comparison, plausibly by ~0.5–1%/yr. Not corrected.
- Terminal exits use the last available close; actual cash/deal terms were not checked per event.
- Execution at next-session close, no market-impact model beyond flat bps.
- 2019–2026 overlaps windows previously inspected in this project's earlier phases, so it is not
  a pristine hold-out. The protocol was fixed before this run, but researcher familiarity with
  the period cannot be removed.
- Nasdaq-100 not run in this pass.
