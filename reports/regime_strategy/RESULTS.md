# Regime-aware strategy — results (2026-11-24)

Spec: `SPEC.md`. Protocols, fixed before each run: `PROTOCOL_STAGE1.md`, `PROTOCOL_STAGE2.md`.
Code: `lab/regime.py`, `lab/sleeve.py`, `lab/perf.py`; runners `tools/run_regime_stage{1,2}.py`;
data `tools/fetch_external_data.py` (manifest with hashes in `data/external/manifest.json`).
Tests: `tests/test_regime.py`, `tests/test_sleeve.py` (10 pass: no-look-ahead for features and regimes,
execution delay, cost timing, borrow cost, buffer, weight cap, attribution reconciliation).
Dashboard: `regime_app.py` (port 8503). **Variants tried in this project so far: 22.** Research only.

## Verdict in one paragraph
The strategy **did not beat the S&P 500**, and the full strategy (momentum stocks + regime + volatility
control) failed its main pre-registered test. What *did* work, robustly: the risk-control layers roughly
halved drawdowns, and the regime signal reliably identified riskier periods. The single best result was the
simplest overlay, volatility-targeted index exposure. Momentum stock-picking added volatility more
reliably than return.

## Stage 1 — regime and exposure on SPY, out of sample 2008-01-02 → 2026-11-23
λ = 150 chosen on 1993–2007 validation only, then frozen. Total returns, T-bill cash, 10 bps costs, 1-day delay.

| Strategy | CAGR | Vol | Sharpe | Max DD | vs SPY /yr | Avg invested | p(Sharpe > SPY) |
|---|---:|---:|---:|---:|---:|---:|---:|
| S1 SPY buy-and-hold | 10.8% | 19.8% | 0.55 | −51.9% | — | 100% | — |
| S2 10-month moving average | 8.2% | 12.5% | 0.57 | −26.5% | −2.7% | 78% | 0.47 |
| **S3 volatility target only** | **9.6%** | 13.6% | **0.64** | −27.4% | −1.2% | 85% | 0.21 |
| S4 jump model 0/1 | 7.9% | 14.8% | 0.49 | −33.7% | −2.9% | 80% | 0.64 |
| S5 jump model + vol target | 8.1% | 12.3% | 0.58 | **−21.1%** | −2.7% | 75% | 0.46 |
| S6 S5 risk-matched (≤1.5×) | 9.7% | 16.3% | 0.56 | −28.5% | −1.2% | 98% | 0.53 |

- **Aim 1 (S5 vs SPY): FAIL, narrowly.** Sharpe higher (0.58 vs 0.55, not significant), max drawdown
  0.41× SPY's (pass), but CAGR 2.7%/yr lower (limit was 2.0%).
- **Is the jump model worth its complexity?** Mixed. The protocol's test passes only through S5
  (S5 beats the moving-average rule on Sharpe 0.58 vs 0.57 and drawdown −21% vs −27%); S4 alone does not.
  Against plain volatility targeting (S3), adding the jump model *lowered* Sharpe and CAGR and bought
  6 points less drawdown.
- **Penalty choice is fragile.** Validation picked λ = 150, the edge of the grid. Test-period Sharpe of S4
  across λ ranged from 0.16 to 0.59 (`lambda_test_robustness.csv`). Smaller penalties would have done
  better here, which we only know in hindsight and must not use.

## Stage 2 — full strategy on point-in-time S&P 500 stocks, 2019-02-01 → 2026-10-06

| Strategy | CAGR | Vol | Sharpe | Max DD | vs SPY TR /yr | Avg invested |
|---|---:|---:|---:|---:|---:|---:|
| T1 SPY total return | 16.6% | 19.2% | 0.75 | −33.7% | — | 100% |
| T1p SPY price only | 14.8% | 19.3% | 0.67 | −34.1% | −1.7% | 100% |
| T2 equal-weight all members | 10.4% | 20.0% | 0.46 | −40.0% | −6.2% | 100% |
| T3 momentum sleeve, fully invested | 17.6% | 27.8% | 0.62 | −38.9% | +1.0% | 100% |
| **T4 full strategy** | 9.0% | 15.4% | 0.46 | −23.3% | −7.6% | 58% |
| T5 risk-matched | 9.0% | 18.3% | 0.41 | −24.2% | −7.6% | 67% |
| T6 SPY + same overlay | 10.4% | 13.2% | 0.61 | −21.1% | −6.1% | — |

Stock returns are price-only. Against SPY *price* return (like-for-like), the sleeve is +2.7%/yr; the
truth lies between +1.0% and +2.7%.

- **Aim 1 (T4): FAIL.** Sharpe 0.46 vs 0.75; drawdown passes (0.69× SPY's); CAGR −7.6%/yr.
- **Aim 3 (T5, "beat the market at equal risk"): FAIL.** The 1.5× cap never bound: the momentum sleeve
  (28% vol) is *more* volatile than SPY, so risk-matching cut exposure instead of levering it.
- **Main cause of the failure.** A 16% volatility target applied to a 28%-volatility sleeve holds only
  ~58% in stocks, so it gives up most of the sleeve's return. The 2020 COVID rebound was missed because the
  jump model turned bearish after the trough (T4 2020: −10.4% vs SPY +18.3%).
- **Stock selection.** T3 vs SPY: +1.0%/yr with a lower Sharpe (p = 0.73). It lagged in 2019–2021 and 2023,
  then won big in 2022, 2024 and 2026 (2026 to Oct: +50%). Turnover was 47%/month even with the buffer; at
  25 bps the edge vanishes (+0.0%).

## Aim 2 — bad markets (peak → trough; and peak → trough + 6 months to include the recovery)
| Window | SPY | S5 (index overlay) | T4 (full) |
|---|---:|---:|---:|
| GFC 2008–09 | −52.3% / −27.6% | −3.4% / −3.3% | — |
| 2011 | −18.4% / +6.0% | −10.3% / −7.2% | — |
| 2015–16 | −12.7% / +5.4% | −10.3% / −3.4% | — |
| 2018 Q4 | −18.7% / +1.7% | −15.8% / −8.4% | — |
| COVID 2020 | −33.4% / −1.5% | −20.1% / −19.9% | −21.8% / −21.3% |
| 2022 | −24.1% / −11.4% | −19.4% / −9.7% | −1.2% / +0.4% |
| 2025 tariffs | −18.6% / +11.0% | −8.2% / +0.1% | −10.3% / +2.2% |

**Pass on the way down** (S5 beat SPY in 7/7 declines). **Fail including the recovery** (2/7): the
strategy steps aside late and comes back late, so it often misses the rebound. This is the central
trade-off of the design, now measured.

## Aim 4 — awareness
- **Market state: PASS.** Bear-state days were followed by higher 21-day volatility (23.1% vs 14.5%;
  95% CI of the difference +4.1 to +13.7 points) and deeper 21-day drawdowns (−5.6% vs −3.7%; CI −3.5 to
  −0.4 points). But it is **slow**: 7 bear entries, 3 false alarms; it signalled after the trough in 2018
  and 2020, and did not flag 2022 at all. The dashboard therefore shows it next to faster indicators
  (trend, VIX, volatility, breadth, drawdown) and warns when they disagree, as they do right now.
- **Strategy health monitor: NOT predictive → descriptive only.** It flagged 85 of 114 months (thresholds
  too loose, beta especially), and flagged months had *better* next-3-month excess (+0.1%) than green months
  (−2.0%). Not re-tuned, to avoid fitting to the test.
- **Explanation: PASS.** The exposure, selection, financing and cost components reconcile to the realised
  difference vs SPY every day (max residual 1.4e-17). The dashboard states them in plain English monthly.

## What this means for the FYP
1. A defensible, honest thesis: *"Risk-aware overlays cut S&P 500 drawdowns by 40–60% and correctly mark
   higher-risk periods, but in 2008–2026 they cost return, mostly by re-entering late; momentum stock
   selection in large caps added volatility and regime-dependent, not reliable, excess return."*
2. The most useful practical finding is S3. Plain volatility targeting of the index matched SPY's
   risk-adjusted return or beat it (Sharpe 0.64 vs 0.55), roughly halved the drawdown and cost 1.2%/yr.
   It was a control, not the pre-registered primary, so present it as such.
3. If you run one more pre-registered variant (label it as designed after seeing these results):
   apply the overlay to a core-satellite portfolio (e.g. 70% SPY + 30% sleeve), or set the volatility
   target relative to each asset's own long-run volatility. Test it on data not yet used: the Nasdaq-100 and
   the live paper record from December 2026. Don't re-test on 2019–2026; that window is now heavily inspected.

## Caveats
Yahoo (SPY, ^GSPC) is an unofficial source, cross-checked against LSEG `.SPX` (correlation 1.0000 for
^GSPC, 0.997 for SPY). LSEG stock prices lack dividends. Delistings are valued at the last close. Costs are
flat bps without market impact. The jump-model feature set follows the paper as far as it could be read
(log transform of downside deviation unverified). 22 variants have been tried, so any single p-value
overstates the evidence.
