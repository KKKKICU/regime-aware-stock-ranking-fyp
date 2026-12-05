# Signal comparison — results (run1, 2026-11-25)

Protocol: `PROTOCOL.md` (written before the run). Code: `lab/signals.py`,
`tools/run_signal_comparison.py`. Tests: `tests/test_signals.py` (5 pass: residual-momentum
no-look-ahead, manual-definition check, label removes the market, P1 weights and costs). Run once
into `run1/`; runtime 308 s.
- **Reproduction:** LMART reproduces run1 exactly (max |diff| 0.0).
- **Data:** NDX and SPX holding dates match in all 92 months. Coverage: S&P 63,447 rows; NDX 11,815
  rows (about 102 members/month).

**Variants tried: 25** (24 in run1 + 1 in Amendment 1). All returns are price-only, net of 10 bps, test window 2019-01 → 2026-08
(92 months).

## Verdict
**All four pre-registered decision rules failed.**
- **Nothing beat the S&P 500 on risk-adjusted terms**, in either universe or either portfolio
  construction.
- **The risk-adjusted label (LMART2) removed the ranker's excess risk, and with it all of its return.**
  The ranker had no stock-specific skill to uncover.
- **Momentum remains the best-behaved stock signal,** but it is not significant and trails the index's
  Sharpe ratio.
- **Simply holding the Nasdaq-100 index beat every strategy here.** That is a hindsight observation
  about 2019–2026, not a strategy.

**Specification error (found after the run; reported, not hidden).** RESMOM as written in the
protocol fits the market regression over the same 252 days it then sums residuals over, minus the
last 21. OLS residuals sum to zero over the fitting window, so the score equals *minus the last
month's residual return*. It is a one-month reversal signal, not residual momentum: rank
correlation −0.90 with 1-month return, 0.26 with 12-1 momentum, and 182% monthly turnover. The unit
test checked that the code matched the definition. The definition itself was wrong. **The RESMOM rows
therefore do not test residual momentum.** LMART2 also took this score as a feature. Blitz, Huij &
Martens avoid the problem by estimating over 36 months and summing residuals over months t−12 to t−2.

## P1 (primary): buffer selection + capped inverse-vol weights
| Universe | Signal | CAGR | Average /yr | Vol | Sharpe | Max DD | Excess vs SPX /yr | NW t | Turnover /month | p(Sharpe > SPX) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S&P 500 | SPX | 14.5% | | 17.0% | 0.89 | −24% | — | | | |
| | EW members | 10.2% | | 18.8% | 0.61 | −32% | −4.4% | −1.49 | | |
| | MOM | 17.0% | 18.4% | 22.9% | 0.80 | −28% | +2.4% | 0.68 | 46% | 0.60 |
| | RESMOM* | 8.0% | 10.2% | 21.8% | 0.47 | −35% | −6.5% | −1.31 | 182% | 0.97 |
| | LMART | 18.8% | 25.4% | 39.7% | 0.64 | −56% | +4.3% | 1.23 | 49% | 0.87 |
| | LMART2 | 4.9% | 6.0% | 15.5% | 0.39 | −23% | −9.6% | −2.01 | 95% | 0.93 |
| Nasdaq-100 | NDX index | 21.4% | | 21.6% | 1.01 | −34% | +6.9% | 2.09 | | |
| | EW members | 14.9% | | 19.6% | 0.81 | −28% | +0.3% | 0.30 | | |
| | MOM | 16.5% | 19.3% | 28.3% | 0.68 | −40% | +1.9% | 0.56 | 43% | 0.72 |
| | RESMOM* | 15.5% | 16.9% | 22.5% | 0.75 | −22% | +0.9% | 0.37 | 167% | 0.67 |
| | LMART | 22.7% | 28.0% | 39.7% | 0.71 | −55% | +8.1% | 1.23 | 42% | 0.69 |
| | LMART2 | 6.8% | 7.9% | 16.2% | 0.49 | −22% | −7.7% | −1.76 | 74% | 0.90 |

\* RESMOM is actually a one-month reversal signal (see the specification error above).
Bootstrap p-values are one-sided, for "Sharpe greater than the benchmark"; high values mean no
evidence. Against MOM, p(Sharpe > MOM) was ≥ 0.42 for every signal in both universes.

**P2 (equal-weight top-k, continuity with run1).** The best was MOM top 10: S&P 22.9% CAGR, Sharpe
0.82; NDX 25.3%, Sharpe 0.86, at 31–32% vol. None beat its index's Sharpe ratio. LMART2 top 25 in NDX
reached Sharpe 0.81 at 17% vol, but CAGR was 13.1%. All rows are in `run1/summary.csv`.

## Decision rules (protocol §6)
| Rule | Result | Why |
|---|---|---|
| R1: the label was the problem (LMART2 higher Sharpe **and** lower vol than LMART, both universes) | **FAIL** | Vol fell from 40% to 16%, but Sharpe fell too (0.64 → 0.39 S&P; 0.71 → 0.49 NDX) |
| R2: ML earns its place | **FAIL** | LMART2 had the lowest Sharpe of the four signals |
| R3: RESMOM replaces MOM | **FAIL** (and invalid: wrong signal) | |
| R4: any signal beats SPX (positive excess in both, NW t > 2 in one) | **FAIL** for all four | Best t = 1.23 (LMART) |

## What we learned
1. **The ranker's return was market exposure, not stock selection.** Its raw-label score correlates
   +0.65 with volatility and +0.44 with beta. With beta and volatility removed from the label, mean IC
   becomes −0.019 (t −1.5) in S&P and −0.014 in NDX. The pattern holds in a second universe, so the
   run1 diagnosis replicates: there was no hidden skill for a better objective to unlock.
2. **LambdaMART's return comes from leverage-like risk.** With inverse-vol weights it reached 18.8%
   (S&P) and 22.7% (NDX) CAGR, but at about 40% vol and −55% drawdowns. A levered index position
   would give similar return at similar risk, more simply.
3. **Momentum is the only signal with a positive IC in both universes** (0.009 S&P, 0.018 NDX), and
   its top decile beat the universe average (+0.5%/month S&P, +1.1%/month NDX). It is still not
   significant (t < 0.8). Its edge is concentrated: in NDX the 5 best names contributed more than its
   entire excess return (0.62 vs 0.36), so the rest net out negative (`run1/concentration.csv`).
4. **Inverse-vol weights with a buffer (P1) cut momentum's return more than its risk** compared with
   equal-weight top 10. S&P: 17.0% vs 22.9% CAGR, Sharpe 0.80 vs 0.82.
5. **The Nasdaq-100 index (t 2.09 vs SPX) beat every stock-picking rule.** This reflects the
   2019–2026 mega-cap tech era and is known only in hindsight; it is not a testable strategy here.

## Caveats
- Price-only returns throughout.
- The 2019–2026 window has been inspected before.
- NDX ML models were trained on S&P cross-sections.
- Sub-period and cost tables are in `run1/`.
- RESMOM's error is corrected and re-tested in Amendment 1 below.

## Amendment 1 — corrected residual momentum (post-hoc, `PROTOCOL_AMENDMENT_1.md`)
RESMOM2 is the market-only version of Blitz, Huij & Martens:
- 36-month market regression on monthly returns.
- Score = sum of the residuals for months t−12 … t−2, divided by their standard deviation.

The amendment was written after seeing run1 and before this run, and was run once into
`amendment1/`. Runtime 40 s. Tests: 8 pass, including a check that run1's defective score correlates
below −0.6 with last-month return and RESMOM2 does not.

**The signal now behaves as intended:**
- Rank correlation +0.77 with 12-1 momentum and −0.09 with 1-month return.
- 98–99% of members are scored; recent listings are excluded.

| Universe | Signal (P1) | CAGR | Vol | Sharpe | Max DD | Excess vs SPX /yr | NW t | Turnover /month | p(Sharpe > SPX) | p(Sharpe > MOM) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S&P 500 | SPX | 14.5% | 17.0% | 0.89 | −24% | — | | | | |
| | MOM | 17.0% | 22.9% | 0.80 | −28% | +2.4% | 0.68 | 46% | 0.60 | |
| | **RESMOM2** | 10.6% | 17.9% | 0.66 | −30% | −4.0% | −0.97 | 63% | 0.89 | 0.82 |
| Nasdaq-100 | NDX index | 21.4% | 21.6% | 1.01 | −34% | +6.9% | 2.09 | | | |
| | MOM | 16.5% | 28.3% | 0.68 | −40% | +1.9% | 0.56 | 43% | 0.72 | |
| | **RESMOM2** | 20.5% | 22.5% | 0.94 | −21% | +5.9% | 1.06 | 55% | 0.39 | **0.09** |

**Rules:** R3' (replace MOM) **FAIL**: it wins in NDX but loses in S&P. R4' (beat SPX) **FAIL**:
t = 1.06.

**Reading:**
- **The results disagree across the two universes,** so there is no reliable conclusion.
- **In Nasdaq-100, RESMOM2 is the best stock rule tested so far.** It came close to the index's
  return (20.5% vs 21.4%) with a much smaller drawdown (−21% vs −34%). It beat MOM's Sharpe with
  p = 0.09. It beat SPX in 2022–2026 (+10.5%/yr) and roughly matched it in 2019–2021 (−1.3%/yr). It
  holds up at 25 bps costs (+4.7%/yr).
- **In S&P 500 it was worse than momentum and the index in both sub-periods.**
- One universe passing and one failing, after 25 variants, is what chance alone would often produce.
  The Nasdaq result is a hypothesis worth tracking forward, not evidence of an edge.
- Its top-5 contributors are again the 2023–2026 semiconductor and storage names (MU, STX, LRCX,
  INTC), plus TSLA.
