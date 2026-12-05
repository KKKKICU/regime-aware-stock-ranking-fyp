# SPEC — Regime-aware momentum strategy with risk control and self-monitoring

Written 2026-11-24 from a structured interview with the student. This is the build
contract for the final month of the FYP. Status: exploratory design; needs a short
supervisor check (it refines IR RQ2/RQ3 and uses the point-in-time S&P 500, not the
IR's fixed-survivor sample).

## 1. Objective
Build a monthly, explainable long-only strategy that aims to **beat the S&P 500 at
equal or lower risk**, and that is **aware**: it detects deteriorating markets,
notices when its own stock-selection is failing, and explains each month's
decision and result.

Ranked aims (pre-registered; outcomes reported whatever they are):
1. Better risk-adjusted performance than SPY total return: higher Sharpe and a
   smaller maximum drawdown, while trailing CAGR by no more than 2%/yr.
2. Outperform in bad markets (2008, 2020, 2022-type episodes).
3. "Beat the market at the same risk": the risk-matched variant earns a higher
   CAGR than SPY with volatility ≤ SPY's.
4. Awareness signals that measurably anticipate trouble, plus explanations that
   reconcile exactly to returns.

An honest null result on 1–3 with a passing 4 is still a complete FYP.

## 2. Evidence this design rests on
- run1 (`reports/benchmark_eval/RESULTS.md`): over 2019–2026, nothing beat SPX with
  credibility. Momentum was the only signal with weak support; ML rankers had ~0 rank
  IC; Elastic Net selected all-zero coefficients; equal weighting cost 4.4%/yr vs cap weighting.
- Poh et al. 2020 (LambdaMART Sharpe 2.16): long-short, ~all NYSE stocks incl. small
  caps, 1980–2019, gross of costs → does not transfer to long-only large caps. ML ranking dropped as the engine.
- Shu, Yu & Mulvey 2024 (J. Asset Mgmt): statistical jump model (JM) 0/1 regime
  strategy cut volatility and drawdown and raised Sharpe vs HMM and buy-and-hold on
  US/DE/JP indices 1990–2023, with costs and delays.
- Harvey et al. 2018: volatility targeting raises equity Sharpe and cuts tail events.
  Cederburg et al. 2020: regression-fitted "vol-managed" factors fail out of sample →
  use plain targeting, no fitted coefficients.
- Barroso & Santa-Clara 2015; Daniel & Moskowitz 2016: momentum crashes in rebounds;
  volatility scaling mitigates them.

## 3. What it does (decision rules, all parameters fixed here)
Three layers, combined into one target portfolio.

**Layer 1 — Stock sleeve (monthly, last session of the month).**
- Universe: point-in-time S&P 500 members (`security_month_eligibility.csv`,
  `observed_member & !membership_uncertain`), ≥ 200 valid closes in the last 253 sessions.
- Score: 12-1 momentum (close t−21 / close t−252 − 1).
- Selection with buffer: hold 25 names. A current holding stays while it ranks in the top 50;
  free slots are filled by the highest-ranked non-holdings.
- Weights: inverse 63-day volatility, capped at 8% per name, renormalised.

**Layer 2 — Regime (daily signal, traded next session).**
- Two-state statistical jump model on SPY daily excess returns (over the T-bill rate), using the
  feature set of Shu et al. 2024 (EWM returns, log downside deviation and Sortino ratios at their
  half-lives; record the exact set from the paper and any deviation).
- Fit on an expanding window, refit monthly, labels inferred online (no smoothing with future data).
- Jump penalty: chosen **once**, by validation Sharpe on 1993–2007 only, then frozen.
- Bull state → invested. Bear state → T-bills for the whole equity allocation.

**Layer 3 — Exposure (daily, traded next session).**
- Forecast vol σ̂ = EWMA (half-life 21 sessions) of daily strategy returns (SPY returns in stage 1).
- Exposure e = regime(0/1) × min(cap, 16% / σ̂). No-trade band: change exposure only if |Δe| ≥ 0.10.
- Main variant: cap = 1.0 (never levered). Risk-matched variant: cap = 1.5, target = SPY's
  trailing 3-year realised vol; borrowing at T-bill + 1%/yr.
- Uninvested money earns the 3-month T-bill rate (FRED DTB3).

**Costs:** 10 bps one-way on all traded notional (stocks and exposure changes); 5 and 25 bps
sensitivities. SPY core / index exposure charged a 0.09%/yr expense ratio.

## 4. Awareness (what it shows, and how each part is tested)
| Component | Output | Built from | Test (pre-registered) |
|---|---|---|---|
| Market state | Bull / Bear and a stress dashboard | JM state; plus descriptive indicators: SPY vs 10-month average, 21d vs 252d realised vol, VIX level, breadth (% members above their 200-day average), drawdown | Bear days have higher next-21-day realised vol and worse next-21-day max drawdown than bull days (block-bootstrap test); report false alarms (bear calls followed by a > +5% month) and lag to peak drawdown |
| Strategy health | Green/amber/red per check | Rolling 6-month excess vs SPY vs its backtest distribution; rolling 6-month momentum rank IC; sleeve drawdown vs its historical range; beta drift; turnover spike; momentum-crash condition (bear market of the past 24 months + high market volatility) | Does an amber/red month predict worse next-3-month excess return? Report hit rates. If not predictive, label the monitor descriptive |
| Explanation | Monthly plain-English note | Return attribution: exposure effect, selection effect (sleeve − SPY) × exposure, cash/T-bill, costs, leverage cost; top 3 contributors/detractors; which indicators changed state | Components sum to the realised return within 1e-10 every month (unit test) |

## 5. Data
| Data | Source | Status |
|---|---|---|
| PIT S&P 500 membership, split-adjusted daily closes, volume, cap | Local LSEG staging SQLite | Verified (cap-weighted rebuild ≈ .SPX, corr 0.997) |
| SPY daily OHLC, close and adjusted close (total return), 1993-01-29→ | Yahoo via yfinance (unofficial; cite and cache) | Reachable 2026-11-24 |
| 3-month T-bill DTB3, 1954→ | FRED | Reachable |
| VIX VIXCLS, 1990→ | FRED | Reachable (descriptive indicator only) |

Cache every download under `data/external/<series>_<date>.csv` with URL, timestamp and sha256.
Cross-check: SPY price returns vs LSEG `.SPX` returns over 2015–2026 (expect corr > 0.99).
Stock returns remain price-only (LSEG has no dividends); state this bias next to every stock-level result.

## 6. How it is tested
**Stage 1 — regime + exposure on SPY, 1993–2026** (many crises).
Training/penalty selection 1993–2007; out-of-sample **2008-01 → 2026-10**.
Strategies: (S1) SPY buy-and-hold (total return); (S2) 10-month moving-average trend rule (the simple
baseline the JM must beat to justify itself); (S3) vol-target only; (S4) JM 0/1; (S5) JM + vol target,
unlevered; (S6) S5 risk-matched.

**Stage 2 — full strategy on PIT S&P 500 stocks, 2019-01 → 2026-09** (models trained on earlier data).
Strategies: (T1) SPY total return; (T2) equal-weight all members; (T3) momentum sleeve fully invested;
(T4) full strategy unlevered; (T5) full strategy risk-matched; (T6) SPY with the identical Layer 2+3
overlay (control isolating stock-selection value).

**Metrics:** CAGR, volatility, Sharpe and Sortino ratios (excess over T-bills), maximum drawdown,
Calmar ratio, CVaR 5% (monthly), upside/downside capture, excess return vs SPY, tracking error, information
ratio, Newey-West t, turnover, total costs paid. Sharpe difference vs SPY: stationary block bootstrap
(block of about 3 months, 10,000 draws). Sub-periods: each crisis window and each calendar year.

**Success criteria (fixed now):**
- Aim 1 passes if T4 Sharpe > T1 Sharpe and T4 max drawdown ≤ 0.8 × T1's and T4 CAGR ≥ T1 CAGR − 2%,
  and S5 meets the same test vs S1 over 2008–2026.
- Aim 2 passes if T4/S5 beat SPY in the majority of the pre-listed stress windows (2008-09, 2011,
  2015-16, 2018Q4, 2020Q1, 2022, 2025 tariff drawdown).
- Aim 3 passes if T5 CAGR > T1 CAGR with volatility ≤ T1's. Significance is reported separately
  (bootstrap p for the Sharpe difference); a pass without significance is described as such.
- The JM complexity is justified only if S4/S5 beat S2 on Sharpe and drawdown.

**Variant count:** 12 new variants (6 + 6) plus 12 valid variants from run1 = **24 tried so far**.
State this beside every headline number.

**Prospective check:** from December 2026, record each monthly decision with a timestamp before the
outcome is known (`reports/regime_strategy/live/`). Report whatever accumulates by submission.

## 7. Dashboard (Streamlit, existing `app.py`, new page; existing defaults untouched)
Opens on **This month's decision**: regime state and stress indicators; % invested (and leverage in the
risk-matched view); the 25 holdings with weights and why each qualified; health checks
(green/amber/red); a plain-English explanation of last month's result from the attribution.
Second tab: performance vs SPY (equity curve, drawdowns, rolling Sharpe, crisis windows) for both stages.

## 8. Build order (4 weeks)
1. Data download + cache + cross-checks; JM implementation with unit tests (no-look-ahead test:
   corrupting future data must not change past states); Stage 1 run. *Check whether the `jumpmodels`
   PyPI package by the paper's author exists and matches the paper; otherwise implement (coordinate
   descent + dynamic programming).*
2. Stock sleeve with buffer and inverse-vol weights; Stage 2 run; attribution with reconciliation test.
3. Health monitor + awareness tests; dashboard page.
4. Report writing, supervisor check, prospective log.
Every run follows the `strategy-eval` skill: protocol before results, new output folder, all variants reported.

## 9. Out of scope (deliberately)
ML rankers as the engine (kept as run1 evidence); fundamentals; Nasdaq-100 stage-2 replication
(do it only if week 3 finishes early); intraday trading; any real trading or investment advice.

## 10. Expected outcome (honest prior)
Most likely: clearly lower drawdowns and volatility, CAGR at or a little below SPY, and a better Sharpe in
stage 1 over 2008–2026. Stage 2 adds momentum, which may help or hurt by ±several %/yr, with weak
significance. The risk-matched variant is the realistic route to "beat the market", and only if the
Sharpe improvement is real. None of this is guaranteed.
