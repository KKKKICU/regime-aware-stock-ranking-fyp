# Protocol 2 results (development sample, 2019-01 → 2026-08, 92 test months)

**Protocol:** `PROTOCOL.md` (2026-11-29, written before these runs).

**Notebooks:** `notebooks/fyp_lseg/05_rq1_ranking` (RQ1), `06_rq2_regime` (RQ2), `07_rq3_reliability` (RQ3),
`08_diagnostics` (§9 A1 diagnostics), `09_explorations_risk` (§9 A2 explorations),
`10_explorations_model_risk` (§9 A3 explorations), `11_regime_system` (§9 A4, the regime rule on the ensemble).

**Variant count:** 44 before Protocol 2; 51 after RQ1 (+7); 57 after RQ2 (+6); 58 after RQ3 (+1); 61 after
explorations E7–E9 (+3); 64 after E10, E11, E3 (+3); **66** after E12, E13 (+2, post-hoc, 2026-12-08). All 8
exploration slots are used.

## RQ1: ranking comparison (`dev/scores_rq1.parquet`, run once 2026-11-29, 186 s)
- **Bug fix (F → F2):** fiscal-year-roll contamination affected 30.1% of revisions and 57% of the largest decile on
  the member panel.
  - The fix raised rank IC by +0.003 on average (t ≈ 1).
  - The corrected and contaminated revision features have the same single-feature IC (0.009).
  - Run1's H1 failure was not caused by the bug.
- **Elastic Net is degenerate** (zero coefficients, all 8 years; CV α 0.014–0.038). Ridge is the labelled substitute.

| Model | NDCG@10 | Rank IC (t) | Top-10 hit | Top-10 Sharpe | Top-10 excess/yr |
|---|---:|---:|---:|---:|---:|
| Random (20 draws) | 0.346 ± 0.013 | 0 | 0.470 | — | — |
| MOMRISK (IR heuristic) | 0.318 | −0.004 (−0.17) | 0.451 | 0.47 | −10.5% |
| RIDGE (ENET substitute) | 0.358 | +0.001 (0.08) | 0.474 | 0.39 | −9.5% |
| LMART (IR) | 0.412 | +0.009 (0.52) | 0.496 | 0.57 | −0.5% |
| MLP (extended) | 0.403 | +0.011 (0.75) | 0.505 | 0.73 | +5.3% |
| MOM (baseline) | 0.435 | +0.004 (0.22) | 0.510 | 0.84 | +7.6% |
| S&P 500 TR | — | — | — | **0.98** | — |

**Pre-registered comparisons:** LMART − MOMRISK, LMART − RIDGE and RIDGE − MOMRISK are all **not distinguishable**.
LMART leads on NDCG@10 (t 2.6, 2.3) but not on rank IC (t 0.35, 0.50).

**Methodological finding: NDCG@10 with gain 2^g − 1 rewards volatility.**
- Picking the highest-beta stocks scores 0.444 and the most volatile 0.427, beating every model. The least volatile
  scores 0.303.
- Correlation of score with the volatility rank: LMART +0.58, MOMRISK −0.57.
- The NDCG gap between the IR models is largely their opposite volatility tilts. Requiring rank IC agreement
  prevented a false "LambdaMART wins" conclusion.

**Answer:** the three IR methods are statistically indistinguishable, and none ranks better than chance on rank IC.

## RQ2: regime-controlled exposure (notebook 06, run 2026-11-29)
- **Setup:**
  - R1 = 10-month average rule (50% below the average); R2 = volatility target of 16% (EWMA, half-life 21).
  - Decided at the decision close and held for the month. Cash earns T-bills (2.8%/yr over the period).
  - 10 bps costs. One share class per company for the stock bases.
- **Variants:** +6 (2 rules × 3 bases), bringing the project to **57**.

| Base | Exposure | CAGR | Vol | Sharpe (xs T-bill) | Sortino | Max DD | ΔSharpe [90% CI] | Verdict |
|---|---|---:|---:|---:|---:|---:|---|---|
| S&P 500 TR | fully invested | 16.3% | 17.0% | 0.82 | 1.28 | −23.8% | — | — |
| | R1 | 13.2% | 13.1% | 0.81 | 1.27 | −20.2% | −0.01 [−0.22, +0.18] | no improvement |
| | R2 | 13.0% | 13.8% | 0.77 | 1.16 | −19.9% | −0.05 [−0.25, +0.11] | no improvement |
| MOMRISK top-10 | fully invested | 5.9% | 14.4% | 0.28 | 0.40 | −25.4% | — | — |
| | R1 | 4.8% | 11.6% | 0.22 | 0.32 | −17.3% | −0.05 [−0.21, +0.09] | no improvement |
| | R2 | 4.6% | 12.6% | 0.20 | 0.29 | −21.9% | −0.08 [−0.24, +0.05] | no improvement |
| LMART top-10 | fully invested | 15.8% | 41.0% | 0.50 | 0.82 | −56.4% | — | — |
| | R1 | 12.3% | 32.2% | 0.43 | 0.72 | −48.1% | −0.07 [−0.26, +0.07] | no improvement |
| | R2 | 11.1% | 33.4% | 0.40 | 0.63 | −48.1% | −0.10 [−0.27, +0.03] | no improvement |

- **Drawdowns:** smaller in all six cases (by 3.6–8.3 points; intervals include 0).
- **Flagged months were riskier:** R1's below-average months had next-month volatility of 8.2% vs 3.7%.
- **But they also rebounded harder:** mean return +3.0% vs +1.0%.
- **By episode:** R1 helped in COVID (−14% vs −24% drawdown) and was whipsawed in 2022–23. Cost sensitivity
  (5/25 bps) does not change the verdicts.

**Answer (development):** regime exposure reduced volatility and drawdowns but did not improve risk-adjusted returns
in 2019–2026. That period had only fast, V-shaped crashes. The earlier Stage 1 result (vol target beats buy-and-hold
over 2008–2026, Sharpe 0.64 vs 0.55) came from a period that includes the slow 2008 decline. Phase C (2006–2015) is
the decisive untouched test for the stock-portfolio versions (claim C2).

## RQ3: recommendation reliability (notebook 07, run 2026-11-29)
- **Indicators** for the ENS-F2 top-10: agreement (5-model top-10 Jaccard), margin, stability and data quality.
  - Each becomes an expanding percentile, and the composite is their average.
  - States come from earlier months' terciles after a 24-month burn-in.
  - That leaves 67 evaluation months (2021-02 → 2026-08).
- **Variants:** +1 (abstention policy), bringing the project to **58**.

| Test (pre-registered) | Result |
|---|---|
| 1. Composite vs next-month excess over SPX TR | ρ −0.03, NW t −0.24 |
| 2. Coverage vs performance | All months −0.3%/m; normal or cautious −0.2%/m; normal only −0.4%/m |
| 3. Normal − other months | −0.16%/m, 90% CI [−2.0%, +2.1%] |
| 4. Abstention (index in 22 "no strong" months) | Sharpe 0.33 → 0.40, max DD −32% → −26%; **random 22-month abstention: median 0.37, 41% of draws ≥ 0.40** |

**Verdict: reliability is not informative.** The abstention gain is mechanical (replacing an underperforming
portfolio with the index), not evidence of skill.

**Recorded, not claimed:**
- Model agreement correlates *negatively* with outcomes (ρ −0.27 vs rank IC, t −2.4; −0.23 vs excess over EW,
  t −2.7). These are 2 of 15 correlations, and the sign was not pre-specified.
- A plausible reading is that agreement marks a crowded single factor bet.

**Answer (development):** the indicators do not separate stable from fragile months. There is no underlying ranking
skill for them to detect, so the system's honest default output is "no strong recommendation".

## Diagnostics (§9 A1, notebook 08, run 2026-11-29; 0 new variants, count stays 58)
Pre-specified checks of the RQ1/RQ2 return series (92 months, 10 bps), prompted by a review of Paolucci's Quant
Guild lectures. Methods: CAPM with Newey-West t; ½σ² volatility drag; Mertens/Lo Sharpe standard errors; deflated
Sharpe ratio (Bailey & López de Prado 2014).

| Series | β | α/yr (NW t) | Arithmetic gap vs index | Extra drag | Growth gap | Sharpe ± SE | IR vs index |
|---|---:|---:|---:|---:|---:|---:|---:|
| S&P 500 TR | 1 | — | — | — | — | 0.82 ± 0.40 | — |
| EW members | 1.02 | −3.4% (−1.2) | −3.1 | −0.3 | −3.4 | 0.58 ± 0.40 | −0.43 |
| MOMRISK top-10 | 0.59 | −4.2% (−1.1) | −9.9 | +0.4 | −9.4 | 0.28 ± 0.37 | −0.80 |
| RIDGE top-10 | 1.52 | −12.1% (−1.9) | −4.9 | −3.2 | −8.5 | 0.30 ± 0.39 | −0.26 |
| LMART top-10 | 2.01 | −7.3% (−1.0) | +6.7 | −7.0 | −0.4 | 0.50 ± 0.37 | +0.24 |
| MLP top-10 | 1.77 | −1.4% (−0.3) | +9.3 | −4.9 | +4.5 | 0.65 ± 0.36 | +0.40 |
| ENS top-10 | 1.61 | −2.2% (−0.4) | +6.3 | −3.9 | +2.7 | 0.62 ± 0.34 | +0.30 |
| MOM top-10 | 1.27 | +6.1% (+0.8) | +9.8 | −3.5 | +6.3 | 0.76 ± 0.37 | +0.42 |
| S&P 500 TR + R1 | 0.73 | +0.5% (+0.3) | −3.3 | +0.6 | −2.7 | 0.81 ± 0.39 | −0.52 |

(RF, XGB and the other overlays are in `dev/diag_*.csv`. Gaps are in points per year; growth gap is in log terms.)

- **D1, beta:** no series has significant α. All six ML portfolios have β 1.25–2.0 and α < 0. Their raw excess
  over the index is more than explained by (β − 1) × the 14%/yr index premium. MOMRISK lags mainly because β = 0.59.
  The regime overlays have α ≈ 0: they de-risk rather than time. Betas shift a lot between halves (MOM 1.05 → 1.81).
- **D2, drag:** LambdaMART was 6.7 points/yr ahead on arithmetic return, and drag (8.4% vs 1.5%) took 7.0 back.
- **D3, multiple testing:** the best IR (MOM, 0.42) is below the expected best of 58 skill-less trials (0.85):
  **DSR 0.11** (0.02–0.27 in sensitivities). No strategy beats the index's Sharpe, and Sharpe SEs (~0.37) exceed
  most gaps in the tables.
- **Reading:** the negative RQ1 answer holds after adjusting for beta, compounding and the number of trials. What the
  models learned is a high-beta tilt, which paid in the 2019–2026 market.

## Explorations E7–E9: lower risk (§9 A2, notebook 09, run once 2026-11-29; +3 variants → 61)
Pre-registered in commit `80e7785` before the run.

| Series | CAGR | Vol | Sharpe | Max DD | β | α/yr (t) | ΔSharpe vs index [90% CI] | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|---|
| S&P 500 TR | 16.3% | 17.0% | 0.82 | −23.8% | 1 | — | — | — |
| E7 low volatility, top-10 | 7.8% | 12.6% | 0.44 | −16.1% | 0.43 | −0.4% (−0.1) | −0.38 [−0.96, +0.11] | lower risk, lower Sharpe |
| E8 ensemble top-10, β ≤ 1 | 10.0% | 21.5% | 0.43 | −26.3% | 1.03 | −5.1% (−1.1) | −0.39 [−0.91, −0.01] | no improvement |
| E9 ensemble top-50 | 12.2% | 27.5% | 0.46 | −39.2% | 1.49 | −8.1% (−2.8) | −0.36 [−0.62, −0.17] | no improvement |

- **Nothing promoted.** The DSR (N = 61) is 0.13–0.14 for all three.
- **E7:** real risk reduction, but α ≈ 0, so there was no low-volatility premium in 2019–2026. It beat the index's
  Sharpe in the first half (0.76 vs 0.66) and collapsed in the 2023–26 rally (0.04 vs 1.12).
- **E8:** with the beta tilt capped there is no skill left. Realised β stayed at 1.03 because trailing beta does not
  persist for the stocks the ensemble picks.
- **E9:** widening to 50 stocks cut volatility only to 27.5% and exposed the most negative α measured (t −2.8, below
  the |t| ≥ 3 bar).
- **For a lower-risk aim, holding less of the index was more efficient than stock selection.** The R1 overlay had
  13% volatility at Sharpe 0.81, against E7's 12.6% at 0.44.

## Explorations E10, E11, E3: lowering the risk of the ML portfolio (§9 A3, notebook 10, run once 2026-11-29; +3 variants → 64)
Pre-registered in commit `bb8a516` (tag `pre-a3-2026-11-29`) before the run. Base = ENS-F2 top-10, equal weight.

| Series | CAGR | Vol | Sharpe | Max DD | β | α/yr (t) | ΔSharpe vs base [90% CI] | vs base | vs index |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| S&P 500 TR | 16.3% | 17.0% | 0.82 | −23.8% | 1 | — | — | — | — |
| Ensemble top-10 (base) | 19.6% | 32.7% | 0.62 | −36.5% | 1.61 | −2.2% (−0.4) | — | — | — |
| E10 inverse-vol weights | 21.0% | 30.1% | 0.69 | −33.6% | 1.51 | −0.3% (−0.1) | +0.07 [−0.01, +0.17] | directional | no improvement |
| E11 sized to index risk | 14.4% | 18.7% | 0.66 | −20.4% | 0.93 | −0.5% (−0.2) | +0.04 [−0.04, +0.13] | directional | no improvement |
| E3 vol-forecast screen | 14.4% | 22.9% | 0.58 | −34.9% | 1.16 | −2.9% (−0.6) | −0.04 [−0.41, +0.34] | lower risk, lower Sharpe | no improvement |

- **Nothing promoted** (promotion needs "directional" vs the index). DSR (N = 64) 0.21–0.30.
- **E10 and E11 improve the model in the same direction everywhere** (both halves, 5 and 25 bps), though neither
  interval excludes 0. E10 raised CAGR as well as Sharpe: the most volatile picks were the costly ones.
- **E11 reached index-like risk (18.7% vol, β 0.93) with a smaller worst drawdown than the index (−20% vs −24%)**, but
  a lower Sharpe (0.66 vs 0.82). It beat the index in the first half (0.75 vs 0.66) and lagged in 2023–26 (0.57 vs 1.12).
- **E3:** the volatility forecast is good (monthly Spearman 0.67, vs 0.65 for 63-day vol alone), but screening the
  top-20 on it replaced 60% of the picks and cut return more than risk.
- **Reading:** risk control makes the model safer at no cost in Sharpe, but cannot create the alpha it lacks (A1).
  Combining E10 and E11 was not pre-registered and was not run.

## Explorations E12, E13: the regime rule on the ensemble, i.e. the whole regime-aware system (§9 A4, notebook 11, run once 2026-12-08; +2 variants → 66)
Pre-registered in commit `9f49865` (tag `pre-a4-2026-12-08`) before the run. **Post-hoc:** added after the RQ2, A2 and
A3 results were seen (the student asked why the regime rule was never applied to the main model). Base = ENS-F2
top-10, equal weight, fully invested; R1 and R2 are RQ2's exposure series, unchanged. Development sample only (the
Phase C confirmation is not repeated).

| Series | CAGR | Vol | Sharpe | Sortino | Max DD | Avg exposure | β | α/yr (t) | ΔSharpe vs base [90% CI] | vs base | vs index |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| S&P 500 TR | 16.3% | 17.0% | 0.82 | 1.27 | −23.8% | 1.00 | 1 | — | — | — | — |
| Ensemble top-10 (base) | 19.6% | 32.7% | 0.62 | 1.18 | −36.5% | 1.00 | 1.61 | −2.2% (−0.4) | — | — | — |
| **E12 regime-aware system (ENS + R1)** | 13.7% | 24.1% | 0.53 | 0.94 | −27.4% | 0.90 | 1.12 | −2.7% (−0.6) | −0.08 [−0.26, +0.06] | no improvement | no improvement |
| E13 ENS + R2 | 11.0% | 23.6% | 0.45 | 0.70 | −31.0% | 0.89 | 1.12 | −5.1% (−1.3) | −0.17 [−0.38, +0.01] | no improvement | no improvement |

- **Safer, but less return per unit of risk.** E12 cut volatility by 8.6 points and the worst drawdown by 9.1 points;
  COVID −23% vs −37% (index −24%), 2022 −26% vs −32%. Growth fell from 19.6% to 13.7% a year ($10,000 → $26,700 vs
  $39,400; index $31,900). vs the index: ΔSharpe −0.28 [−0.80, +0.07]; E13 −0.37 [−0.74, −0.12].
- **Why:** in R1's 18 below-average months the ensemble returned **+6.4%** a month on average (+0.8% in the other
  74), with volatility 16% vs 7%. The flagged months were mostly rebounds, and high-beta stocks rebound hardest (April
  2020 +47%, January 2023 +23%).
- **By half:** E12 led both the model and the index in 2019-01 → 2022-10 (Sharpe 0.73 vs 0.68 and 0.66) and lagged
  far in 2022-11 → 2026-08 (0.27 vs 0.56 and 1.12).
- 5 or 25 bps change no verdict. DSR (N = 66) 0.17 (E12), 0.13 (E13). Excess vs equal-weight members +2.1%/yr (t 0.4).
- **Reading:** the full system behaves as RQ2 found for the other bases: the regime layer is insurance, cutting
  drawdowns at a cost in return, and in a sample of fast V-shaped recoveries it cost more than it saved. It fits an
  investor whose main concern is the worst loss, not one maximising return per unit of risk. Whether it helps in a
  slow bear market (2008) on the ensemble is untested.

## Confirmation on Phase C, 2006–2015 (Protocol 2 §6, run once 2026-11-30)
Code: `lab/phase_c.py`, `tools/run_phase_c.py` (stages build → quality → confirm). Outputs: `phase_c/`. Confirmation
runs are replications: **0 new variants, the count stays 64.** Nothing was promoted from the explorations (C4 empty).

**Run log.** The first `confirm` attempt finished every calculation and wrote all result tables, then crashed while
writing `summary.json` (a dictionary keyed by tuples). No result had been printed or opened. The only change was that
line; the rerun's tables are byte-identical to the first attempt's (`phase_c/_attempt1/`), and the scores agree to
4e-16.

**Data usability (checked before any strategy output):** passes.
- 108 decisions (2006-12 → 2015-11), 54,045 member-months, about 500 members a month, including 275 codes of
  companies since delisted (Lehman, WaMu, Fannie Mae, Bear Stearns, Wachovia, Merrill…).
- Labels 99.8% (bar 95%); complete price features 96.1% (bar 90%); cap-weighted reconstruction vs `.SPXTR`: corr
  0.9996, tracking error 0.6%/yr (bar 0.99).
- Market cap estimated by net income ÷ EPS for 18.3% of member-months (old delisted codes), missing for 3.8%.
- **Feature caveats:** F_C = F2 minus the five unextracted analyst features (33). Phase C has no FY2 consensus, so
  the fiscal-year-roll correction of the revision features can only be applied from 2014; before that they use the
  uncorrected definition. Fundamentals need four quarters for TTM values, so the first decision (2006-12) has almost
  none.

**C1, RQ1 ordering (ML test 2010-01 → 2015-11, 71 months).** Elastic Net degenerated in all six refits again, so
Ridge is the linear model, as in development.

| Comparison | NDCG@10 diff (t) | Rank IC diff (t) | Verdict | Development |
|---|---|---|---|---|
| LMART − MOMRISK | +0.079 (2.63) | −0.032 (−0.80) | not distinguishable | +0.094 (2.59) / +0.013 (0.35), not distinguishable |
| LMART − RIDGE | +0.054 (2.10) | −0.014 (−0.84) | not distinguishable | +0.054 (2.25) / +0.008 (0.50), not distinguishable |
| RIDGE − MOMRISK | +0.024 (0.81) | −0.018 (−0.65) | not distinguishable | +0.040 (1.48) / +0.005 (0.17), not distinguishable |

- **Not confirmed** as an ordering: the rank-IC signs flip and nothing is significant. What repeats is the *answer*:
  no method ranks better than another under the pre-registered rule.
- **The NDCG trap repeats:** LambdaMART again leads on NDCG@10 (t > 2) while trailing on rank IC.
- Rank ICs: MOMRISK +0.021, Ridge +0.003, LMART −0.010, RF +0.015, XGB +0.024 (t 2.26), MLP +0.005, ENS +0.009,
  MOM +0.032 (t 1.66). XGB's t of 2.26 is the best of eight in one sample, below the |t| ≥ 3 best-of-many bar.

**C2, RQ2 regime rules.**

| Base | Rule | Months | ΔSharpe [90% CI] | ΔSortino | Δ max drawdown (pts) | Verdict | Development |
|---|---|---|---|---|---|---|---|
| S&P 500 TR* | R1 | 108 | +0.13 [−0.12, +0.32] | +0.21 | +21.1 | directional improvement | no improvement |
| S&P 500 TR* | R2 | 108 | +0.15 [−0.11, +0.37] | +0.22 | +21.9 | directional improvement | no improvement |
| MOMRISK top-10 | R1 | 108 | +0.21 [−0.07, +0.39] | +0.32 | +20.0 | directional improvement | no improvement |
| MOMRISK top-10 | R2 | 108 | +0.19 [−0.08, +0.43] | +0.29 | +18.6 | directional improvement | no improvement |
| LMART top-10 | R1 | 71 | −0.11 [−0.24, −0.00] | −0.33 | +3.3 | no improvement | no improvement |
| LMART top-10 | R2 | 71 | −0.05 [−0.12, +0.02] | −0.19 | +3.4 | no improvement | no improvement |

\* Index rows were already seen in Stage 1 (SPY 2008–2026): reported, not counted as confirmation.

- **Not confirmed** in the protocol's sense, but informative: over the decade that includes the slow 2008 decline,
  both rules point the right way on every measure and cut the worst fall by about 20 points (index: −53% → about
  −32%). The intervals include 0, so the improvement is directional, not significant.
- On the LambdaMART base (2010–2015, no slow bear market) the rules again did not help, as in development.
- **Reading:** the regime rules are insurance against slow, prolonged declines. In samples with only V-shaped crashes
  (2010–2015, 2019–2026) they cost more than they save.

**C3, RQ3 reliability.** 46 evaluation months (2012-02 → 2015-11, after the 24-month burn-in). Composite vs next-month
excess: ρ −0.12 (NW t −0.88); normal minus other months −0.03%/month, 90% CI [−1.3%, +1.3%]. **Not informative**, the
same sign as development (ρ −0.03). Abstention lowered the Sharpe (0.52 vs 0.62 always invested).

**Headline check (Sharpe excess over T-bills, 10 bps).**

| Strategy | Window | Sharpe | CAGR | Max DD | Excess vs SPX TR/yr (NW t) |
|---|---|---|---|---|---|
| S&P 500 TR | 2006-12 → 2015-11 | 0.38 | 6.2% | −53% | — |
| EW members | 2006-12 → 2015-11 | 0.44 | 8.5% | −57% | +3.0% (1.55) |
| MOMRISK | 2006-12 → 2015-11 | 0.16 | 2.0% | −50% | −5.0% (−1.34) |
| MOM | 2006-12 → 2015-11 | 0.11 | 0.1% | −69% | −4.4% (−0.76) |
| S&P 500 TR | 2010-01 → 2015-11 | 0.92 | 13.3% | −19% | — |
| MOMRISK | 2010-01 → 2015-11 | 0.94 | 11.0% | −12% | −2.4% (−0.73) |
| Ridge | 2010-01 → 2015-11 | 0.78 | 14.0% | −25% | +1.3% (0.38) |
| LambdaMART | 2010-01 → 2015-11 | 0.83 | 17.4% | −22% | +4.9% (1.09) |
| Random Forest | 2010-01 → 2015-11 | 1.11 | 21.2% | −30% | +7.5% (2.35) |
| XGBoost | 2010-01 → 2015-11 | 0.73 | 14.2% | −29% | +1.9% (0.44) |
| MLP | 2010-01 → 2015-11 | 0.84 | 15.4% | −22% | +2.5% (0.69) |
| Ensemble | 2010-01 → 2015-11 | 0.71 | 14.2% | −25% | +2.1% (0.47) |

- **No strategy is "better than the benchmark" in both samples** (the protocol's headline rule), so no such claim is
  made.
- **The beta finding repeats (descriptive):** ensemble β 1.33 (t 9.1), alpha −2.5%/yr (t −0.70); LambdaMART β 1.28.
  MOMRISK β 0.62.
- **Random Forest** had the best single result (Sharpe 1.11, excess t 2.35), but it is the best of six models in one
  sample, it did not beat the index in development, and it was inconsistent across sub-periods (0.66 in 2010–12,
  1.91 in 2013–15). It is not evidence of skill.
- **Crisis sub-period 2006-12 → 2009-12:** index Sharpe −0.20; MOMRISK −0.97 (it was caught by the 2009 momentum
  reversal).
- **Costs:** 5 or 25 bps change no conclusion. **Terminal-exit haircuts** leave LambdaMART and the ensemble unchanged
  (no exits held). MOMRISK falls to Sharpe −0.33 (−30%) or −1.02 (−100%), but all 21 of its terminal exits were
  takeovers (e.g. Anheuser-Busch, Wrigley, Heinz) paid at about the last price, so the haircut rows are a worst-case
  stress test, not the base case. MOMRISK's tilt towards low-volatility stocks near their highs draws it to
  announced takeover targets.

**Answer (confirmation):** none of C1–C3 is confirmed as a positive claim. The project's negative conclusions hold in
an untouched decade that includes 2008: no model ranks better than another, the reliability indicators carry no
information, the ML portfolios take more market risk without alpha, and no strategy beats the index risk-adjusted.
The one difference is RQ2: with a slow bear market in the sample, the regime rules helped in the expected direction,
though not significantly.

## Known data quirk (found 2026-11-29 while building the live pipeline)
- When two statements of one company become available on the same day (typically a spin-off filing an old quarter
  together with its newest one), `fundamental_rows` picks whichever row an unstable sort leaves last.
- In the panel it picked the older period in **59 of 65,443 rows (0.09%; 37 in the 2019–2026 test months)**, so a
  few fundamental features of those stock-months are one quarter stale or missing (missing → neutral rank 0.5).
- **Left unchanged:** fixing it would alter frozen results for a negligible share of rows. The live pipeline uses
  the deterministic rule (newer period wins) through the opt-in `newest_on_tie=True`.

## Live paper-trading demonstration
- Protocol: `live/PROTOCOL.md`. Deployment demonstration only, not evidence; no new variant (count stays 64).
- Pre-run checks passed (`live/check_results.json`):
  - the live code path rebuilds the panel's F2 features exactly;
  - the refitted 2026 models reproduce the stored scores (max difference 4e-16);
  - the top-10 for 2026-08-31 equals the backtest's;
  - a parser round-trip through a workbook in LSEG's layout reproduces every feature.
- Live decisions (2026-12-08): 2026-10-31 and 2026-11-30 scored from one LSEG workbook, no errors or warnings.
  2026-10-31 was not traded (superseded). 2026-11-30 is the first traded decision, entering six trading sessions late
  (orders submitted 2026-12-09 12:50 MYT, queued for the 2026-12-09 open, not 2026-12-01) because the workbook could only be run on 2026-12-08: a recorded deviation, see
  `live/2026-11-30/LOG.md`. With the 16 Dec deadline the record covers about a week; no performance claim is made.
