# Protocol 2: answering IR RQ1–RQ3 with exploration and one confirmation (pre-registered 2026-11-29)

Written before any run described here.

**Supersedes nothing.** `reports/ml_comparison/PROTOCOL.md` (run1) and its results stand as they are.

**Any change after a run is an amendment.** Amendments are recorded in §9, dated, and are never applied silently.
Original results are always kept.

## 0. Purpose and relation to the IR
The approved Investigation Report (IR, pp. 15–16) asks three questions:
- **RQ1:** how a transparent momentum-risk heuristic, Elastic Net and XGBoost LambdaMART compare in out-of-sample
  monthly ranking.
- **RQ2:** whether regime-dependent equity exposure improves risk-adjusted outcomes and drawdowns versus an otherwise
  identical fully invested portfolio.
- **RQ3:** whether model agreement, rank margin, ranking stability and data quality distinguish stable from fragile
  recommendations.

This protocol answers them on the point-in-time, total-return S&P 500 data. The deviations from the IR are listed in
§8 for the report.

**Two samples, two roles:**

| Sample | Decisions | Status | Role |
|---|---|---|---|
| **Development** | 2015-12 → 2026-08 (test months 2019-01 → 2026-08) | Already seen (run1 and earlier phases) | Answer RQ1–RQ3; explore |
| **Confirmation** | 2006-12 → 2015-11 (Phase C, rebuilt membership) | **Untouched.** Data-quality checks only so far | Confirm, once, the claims listed in §6 |

## 1. Shared definitions
- **Universe:** point-in-time S&P 500 members at each month-end decision.
  - Development: `historical_coverage/run3`.
  - Confirmation: `reports/lseg_data_request/sp500_membership_rebuilt_2005_2015.csv`, extended with the Phase C
    extra file.
- **Label:** total return from the close of the session after decision *t* to the close of the session after decision
  *t+1*, from a daily price + dividend index. LSEG monthly total return is the fallback where daily prices are
  missing; delisted stocks use their last close (`terminal`).
- **Benchmark:** `.SPXTR` over the same window.
- **Cash:** 3-month T-bill (FRED DTB3, `data/external/dtb3.csv`), accrued daily over the holding window.
- **Features (development, "F2"):** the 38 run1 features, with **one bug fix**, the fiscal-year roll in analyst
  revisions.
  - Detection: the revision is a roll if |FY1ₜ − FY2ₜ₋₃| < |FY1ₜ − FY1ₜ₋₃|. All three inputs are known at *t*, so
    there is no look-ahead.
  - On a roll: `rev3_eps` = (FY1ₜ − FY2ₜ₋₃)/price and `rev3_rev` = FY1 revenue ₜ / FY2 revenue ₜ₋₃ − 1. Otherwise the
    run1 definitions apply.
  - Measured before this protocol: 29.5% of 3-month revisions, and 64% of the largest 10%, were roll artefacts.
- **Features (confirmation, "F_C"):** F2 minus the five that Phase C did not extract (`fy2_g`, `rec_mean`,
  `rec_chg3`, `tp_up`, `ltg`), leaving 33. The confirmation therefore tests the **procedure**, not identical
  feature weights.
- **Portfolios (IR):**
  - **Top-10 equal weight, primary; top-5 for robustness.** Top-50 is an extension only.
  - Monthly rebalance.
  - **One share class per company:** the highest-scored line per PermID. In run1 the top-50 held two classes of one
    company in 37% of months.
  - Costs: 10 bps one-way on traded weight; 5/25 bps sensitivity.
- **Walk-forward:** expanding window, refit each January. Training rows have `exit_date` before the year's first test
  decision.
  - Development: first test year 2019 (36 months of training).
  - Confirmation: first test year 2010, training from 2006-12 (also 36 months).
- **Statistics:**
  - Newey-West t of monthly series (3 lags).
  - Circular block bootstrap of months (block 6, 5,000 draws, seed 0) for Sharpe, Sortino and drawdown differences.

## 2. RQ1: ranking comparison
- **Models:**

  | Name | Specification |
  |---|---|
  | **MOMRISK** (IR heuristic) | (r_mom12_1 + r_mom6_1 + r_hi52 − r_vol63)/4, as `lab/benchmark_eval.py` |
  | **ENET** (IR) | `ElasticNetCV`, l1_ratio ∈ {0.1, 0.5, 0.9}, year-blocked GroupKFold inside the training window, as run1 of `benchmark_eval` |
  | **LMART** (IR) | `XGBRanker` rank:ndcg, 5 grades per month, run1 default settings |
  | **RIDGE** (substitute) | α = 1, as run1. Reported as the working substitute *if* ENET is degenerate (all-zero coefficients). Both are reported. |
  | RF, XGB, MLP, ENS (extended) | run1 default settings on F2; needed for RQ3 agreement |

- **Metrics** (IR Table 11), over the 92 development test months:
  - **NDCG@5 and NDCG@10:** relevance = within-month return quintile 0–4, gain 2^g − 1.
  - **IC:** Pearson correlation of score percentile with return.
  - **Rank IC:** Spearman.
  - **Top-10 hit rate:** share of picks beating `.SPXTR` over the same window.
  - **Net top-10 return.**
- **Decision rule:** model A ranks better than model B if the monthly paired difference in NDCG@10 *and* in rank IC
  are both > 0 with NW t ≥ 2. Otherwise they are "not distinguishable". RQ1 asks for a comparison, not a winner.
- **If ENET is degenerate** (all-zero coefficients in any refit year):
  - it is reported as degenerate, with no portfolio;
  - the IR's three-way comparison uses RIDGE in its place, labelled as the substitute.
- **Bug-fix accounting:** F2 results are reported **next to** run1 (F) results. Neither replaces the other.

## 3. RQ2: regime-controlled exposure
- **Base portfolios (fully invested):**
  - `.SPXTR` (the index itself);
  - MOMRISK top-10;
  - LMART-F2 top-10.
- **Rules,** decided at the decision close with data ≤ *t* and held for the month (monthly version of Stage 1, so
  exposure matches the monthly portfolio):
  - **R1 (primary, the IR's "transparent market risk rule"):** e = 1 if SPX TR ≥ its 10-month average of month-end
    levels, else 0.5. The rest is in T-bills.
  - **R2 (secondary, best in Stage 1):** e = min(1, 16% ÷ σ̂). σ̂ is the EWMA (half-life 21) annualised volatility of
    daily SPX TR returns at *t*.
- **Costs:** 10 bps × |Δe|, plus the stock-turnover cost on the risky part.
- **Metrics:**
  - CAGR, volatility, Sharpe and Sortino (excess over T-bill);
  - max drawdown, Calmar, average exposure;
  - return by regime state;
  - ΔSharpe, ΔSortino and ΔMDD versus the same base fully invested, with 90% bootstrap intervals.
- **Decision rule:**
  - "**Improves risk-adjusted outcomes**" requires ΔSharpe > 0, ΔSortino > 0 and smaller drawdown, with the 90%
    bootstrap interval of ΔSharpe excluding 0.
  - "**Directional improvement**" if the three point estimates agree but the interval includes 0.
  - Otherwise "**no improvement**".

## 4. RQ3: recommendation reliability
- **Indicators,** computed each month at the decision from information available then, for the ENS-F2 top-10:
  - **Agreement:** mean pairwise top-10 overlap (Jaccard) among RIDGE, RF, XGB, LMART and MLP.
  - **Margin:** mean ENS score of ranks 1–10 minus mean of ranks 11–20, divided by the cross-sectional std of ENS
    scores.
  - **Stability:** top-10 overlap with the previous month's top-10.
  - **Data quality:** 1 − the mean share of missing features among the top-10.
- **Composite:** the mean of the four indicators' **expanding percentiles**. Each month is ranked only against
  earlier months; the first 24 test months are burn-in.
- **States:**
  - normal: composite ≥ its expanding 2/3 quantile;
  - no strong recommendation: ≤ the 1/3 quantile;
  - cautious: in between.
- **Outcomes:**
  - next-month top-10 excess over `.SPXTR` and over equal-weight members;
  - the top-10's realised rank IC.
- **Tests:**
  1. Spearman correlation of the composite with the next-month top-10 excess (NW t).
  2. Coverage vs performance: mean excess when acting only in months above the 0, 1/3 and 2/3 thresholds.
  3. Normal minus non-normal mean excess, with a 90% bootstrap interval.
  4. An **abstention policy**: hold `.SPXTR` in "no strong recommendation" months.
- **Decision rule:** "**reliability is informative**" if test 1 has NW t ≥ 2 and test 3's interval excludes 0.
  Indicators are never presented as probabilities.

## 5. Exploration (development sample only; logged, counted)
- **The search:** looking for an aspect that is genuinely better than the benchmark is allowed **only** as logged
  exploration. Every idea is recorded in `reports/fyp_final/EXPLORATION_LOG.md` (idea, date, settings, result) and
  counts as a variant.
- **Budget:** at most **8** explorations.
- **Pre-declared candidates:**
  - **E1** rolling 36-month training window (the adaptation-speed question);
  - **E2** regime-conditional use: the model's top-10 only when SPX TR < its 10-month average, `.SPXTR` otherwise.
    **Motivated by a result already seen** (run1 downtrend IC +0.074, t ≈ 1.3), so it counts as evidence only if
    confirmed on Phase C.
  - **E3** next-month stock volatility prediction, used to remove the riskiest names from a ranking;
  - **E4** a 3-month horizon label;
  - **E5** sector-neutral ranking;
  - **E6** a top-tail objective (classifying the top return decile).
- **Promotion:** at most **two** explorations may be promoted to confirmation. Each is frozen first (code commit hash
  + every parameter) in a dated §9 amendment, **before any Phase C strategy output is computed.**

## 6. Confirmation on Phase C (one run)
- **Data usability bar** (checked blind to strategy results):
  - ≥ 95% of rebuilt S&P member-months have a label;
  - ≥ 90% have complete price features;
  - a cap-weighted reconstruction tracks `.SPXTR` with corr ≥ 0.99.
  - Below the bar, the run still happens but is labelled "below bar, weaker evidence".
- **Delisting:**
  - market cap estimated by net income ÷ EPS where LSEG has none (as development);
  - terminal-exit haircut sensitivity at −30% and −100%.
- **Windows:**
  - rule-based strategies (MOMRISK, MOM, R1, R2): decisions 2006-12 → 2015-11 (108);
  - ML: test 2010-01 → 2015-11 (71), trained from 2006-12.
- **Claims confirmed** (fixed now):
  - **C1:** RQ1 ordering, i.e. the sign of LMART − MOMRISK and LMART − ENET/RIDGE in NDCG@10 and rank IC.
  - **C2:** RQ2 R1 and R2 on the three base portfolios (ΔSharpe, ΔSortino, ΔMDD).
    - **Caveat:** R1/R2 applied to the *index* over 2008–2015 were already seen in Stage 1 (SPY). Only the
      stock-portfolio bases are untouched there.
    - The index-base rows are reported for completeness, not counted as confirmation.
  - **C3:** the RQ3 composite–outcome relationship.
  - **C4:** up to two promoted explorations.
- **Confirmed** means the same sign as development **and** the RQ's own significance rule on the confirmation sample.
- **A headline "better than the benchmark" claim** requires Sharpe > `.SPXTR` Sharpe and (excess > 0 with NW t ≥ 2 or
  ΔSharpe interval > 0) **in both samples**.

## 7. Variant accounting
- **New variants this protocol can add:**
  - RQ1: ENET-F2, RIDGE-F2, RF-F2, XGB-F2, LMART-F2, MLP-F2, ENS-F2 (7);
  - RQ2: 2 rules × 3 bases (6);
  - RQ3: 1 abstention policy;
  - exploration: ≤ 8.
- That is ≤ **22**, bringing the project to **at most 66**.
- Confirmation runs are replications, not new variants.
- Robustness rows (top-5, costs, haircuts) are reported but not counted.
- A best-of-many claim within the development sample needs |t| ≥ 3.

## 8. Deviations from the IR (for the report)
| IR | Here | Reason |
|---|---|---|
| Fixed survivor sample (DarkMatterNet), 306 candidates | Point-in-time S&P 500 incl. later-delisted stocks | Removes survivorship bias. The fixed source became unavailable. |
| Decisions 2014–2023, first test 2018 | Development 2016–2026 (test 2019–2026) + confirmation 2006–2015 | LSEG data coverage; adds an untouched sample |
| Return relative to SPY | Total return vs `.SPXTR` (rank order identical) | LSEG index is total return |
| 8 core features | 38 (F2) / 33 (F_C) | Phase A/B data; each feature has a cited hypothesis |
| Elastic Net | Elastic Net as specified + ridge substitute | Elastic Net collapsed to zero in earlier runs |
| — | Extended models (RF, XGB, MLP, ensemble) | Needed for RQ3 agreement; reported as extensions |

## 9. Amendments

### A1 (2026-11-29): return-attribution and multiple-testing diagnostics (written before computing them)
**Why.** A review of external teaching material (Paolucci, Quant Guild) and the papers behind it raised three
questions the RQ tables do not answer: is any excess return just market beta, how much of the gap to the index is
volatility drag, and does the best Sharpe survive the number of variants tried. These are **diagnostics of series
already computed**. They create no new strategy and select nothing, so they add **0 variants** (count stays 58).

**Series (fixed list, development sample, 92 months 2019-01 → 2026-08, 10 bps costs, as in §2–§3):**
- controls: S&P 500 TR, equal-weight all members;
- RQ1 top-10 (one share class per company): MOMRISK, RIDGE-F2, RF-F2, XGB-F2, LMART-F2, MLP-F2, ENS-F2, MOM
  (ENET-F2 is degenerate and excluded);
- RQ2: R1 and R2 on the S&P 500 TR, MOMRISK top-10 and LMART top-10 (6).

**D1. CAPM attribution.** OLS of (r − T-bill) on (S&P 500 TR − T-bill) per series. Report β, annualised α (12 ×
monthly), α's Newey-West t (Bartlett, 3 lags, HAC covariance of the OLS coefficients), R², residual volatility and
the appraisal ratio (α / residual vol). Also β and α on the two halves (first and last 46 months). Reading: α is
evidence of selection skill only if NW t ≥ 2 for a pre-registered IR model (MOMRISK, RIDGE, LMART) and t ≥ 3 for
any other series (best-of-many rule, §7).

**D2. Volatility drag.** Arithmetic return 12·mean(r); drag ½σ² with σ² = 12·var(r); predicted log growth =
arithmetic − drag; actual log growth 12·mean(ln(1 + r)); CAGR = exp(actual) − 1. The shortfall of each series
against the S&P 500 TR is split into the arithmetic gap and the drag gap.

**D3. Sharpe inference.**
- Sharpe of monthly excess over T-bills and information ratio (IR) of monthly excess over the S&P 500 TR.
- Standard error of a monthly Sharpe ŜR (Mertens 2002; Lo 2002 under normality):
  √[(1 − γ₃ŜR + (γ₄ − 1)/4 · ŜR²)/(T − 1)], γ₃ skewness, γ₄ (non-excess) kurtosis; annualised × √12.
  Lo's (2002) autocorrelation-adjusted annual Sharpe (q = 12) alongside.
- Probabilistic Sharpe ratio PSR(0) = Φ[ŜR·√(T − 1) / √(1 − γ₃ŜR + (γ₄ − 1)/4 · ŜR²)].
- **Deflated Sharpe ratio** (Bailey & López de Prado 2014): PSR(SR*), with
  SR* = √V · [(1 − γ)Φ⁻¹(1 − 1/N) + γΦ⁻¹(1 − 1/(N·e))], γ = 0.5772.
  - **Primary:** the series with the highest IR vs the S&P 500 TR (the stock-selection question), N = 58,
    V = 1/(T − 1) (sampling variance of a monthly Sharpe estimate if every trial had zero true skill).
  - **Sensitivity:** N = 14 (Protocol 2 strategies only); V = cross-sectional variance of the monthly IRs of the
    non-control series above. The same calculation for the highest Sharpe vs T-bills.
  - Reading: DSR ≥ 0.95 means the best result survives the multiple-testing adjustment.

Results go in notebook `08_diagnostics` and `RESULTS.md`. Nothing in A1 changes §2–§7.

### A2 (2026-11-29): three risk-focused explorations, E7–E9 (written before any of them was computed)
**Why.** The A1 diagnostics showed that the ML top-10 portfolios have β 1.25–2.0 and α ≤ 0, and that their residual
(unpaid) volatility is 16–23% a year. The user's aim includes **lower risk**, not only higher return. Without alpha,
an exposure overlay cannot beat the index's Sharpe (RQ2). So these explorations target two other routes: a
documented low-risk effect, and removing unpaid risk. They are new §5 candidates. Each counts as one variant, which
brings the project to **61**. The pre-declared E1–E6 remain available, with 5 of the 8 slots left after these.

**Common settings** (as §1–§3): development sample, decisions 2019-01 → 2026-08 (92 months), point-in-time members,
one share class per company, equal weight, monthly rebalance, 10 bps costs, T-bill cash. Scores use only features
known at the decision close.

| # | Name | Rule | Literature | Question |
|---|---|---|---|---|
| **E7** | Low volatility | Top-10 by **lowest** `vol63` (std of daily returns over 63 sessions); stocks without `vol63` excluded | Ang et al. (2006); Baker, Bradley & Wurgler (2011) | Does predicting *risk* instead of return beat the index on a risk-adjusted basis? |
| **E8** | Beta-capped ML | ENS-F2 top-10 chosen **only among stocks with `beta126` ≤ 1.0** (beta to S&P 500 TR, 126 sessions); missing beta excluded | Frazzini & Pedersen (2014); A1 D1 | Is there selection skill once the high-beta tilt is removed? |
| **E9** | Diversified ML | ENS-F2 **top-50** (instead of top-10) | Standard diversification; A1 residual vol | How much risk is unpaid concentration, and does removing it help? |

**Verdict for each** (vs the S&P 500 TR fully invested, same months):
- **"improves"**: Sharpe (excess over T-bills) higher **and** max drawdown smaller, **and** the 90% circular-block
  bootstrap interval of ΔSharpe above 0 (block 6, 5,000 draws, seed 0);
- **"directional"**: both point estimates better, interval includes 0;
- **"lower risk, lower Sharpe"**: volatility and max drawdown smaller but Sharpe not higher;
- **"no improvement"**: otherwise.

**Also reported** (not part of the verdict):
- CAGR, volatility, Sortino, β and α (NW t), and IR vs the index;
- the same metrics against equal-weight members;
- the two halves (first and last 46 months);
- costs at 5 and 25 bps;
- top-5 robustness rows (not counted);
- **deflated Sharpe ratio** with N = 61 (A1 method).

For E8, α with NW t ≥ 3 (best-of-many rule) would be the first evidence of selection skill net of beta. t between 2
and 3 is reported as suggestive only.

**Promotion to Phase C.** An exploration rated "directional" or better may be promoted, at most two. If more than two
qualify, the highest development Sharpe goes first. Promotion is a later dated amendment that freezes the commit hash,
**before** any Phase C strategy output. The Phase C test applies the same rule in 2010–2015 (ML) or 2006–2015
(E7, which needs no training).

**Run once:** notebook `09_explorations_risk`, outputs `dev/expl_*.csv`, a row each in `EXPLORATION_LOG.md`. Nothing
in A2 changes §2–§7 or the RQ answers.

### A3 (2026-11-29): three explorations that lower the risk of the existing ML portfolio, E10, E11, E3 (written before any of them was computed)
**Why.** A1 showed the ensemble top-10 (Sharpe 0.62, β 1.61) loses 3.9 points a year to extra volatility drag, and
A2 showed that removing its beta (E8) or diluting it (E9) removed the return as well. Moving money to cash alone
cannot raise Sharpe (RQ2). These three keep the model's picks and target only risk that is not paid for: how the
picks are weighted (E10), how much of the portfolio is held (E11), and dropping picks forecast to be the most volatile
(E3, pre-declared in §5). Each counts as one variant, which brings the project to **64**; 2 of the 8 slots remain.

**Common settings** (as A2): development sample, decisions 2019-01 → 2026-08 (92 months), point-in-time members,
one share class per company, monthly rebalance, 10 bps on the change in every weight (exposure changes included),
T-bill cash. **Base** = ENS-F2 top-10, equal weight, fully invested (the RQ1/A2 reference). Everything a rule uses
is known at the decision close.

| # | Name | Rule | Literature |
|---|---|---|---|
| **E10** | Inverse-volatility weights | The base's 10 stocks, weight ∝ 1 / `vol63`, normalised to 1. A holding without `vol63` uses the median `vol63` of the other holdings. | Maillard, Roncalli & Teïletche (2010); Kirby & Ostdiek (2012) |
| **E11** | Sized to the index's risk | The base's 10 stocks at equal weight, held at exposure e = min(1, σ̂_SPX / σ̂_port); the rest in T-bills. σ̂_port = std of the daily returns of an equal-weight portfolio of the current 10 holdings over the 126 sessions ending at the decision close (a day's return is the mean over holdings with a price that day; split-adjusted closes, same-company codes stitched as in the features). σ̂_SPX = std of `.SPXTR` daily returns over the same sessions. | Barroso & Santa-Clara (2015); Moreira & Muir (2017) |
| **E3** | ML volatility forecast screen | A linear regression (OLS) predicts each stock's log realised volatility over its holding window from log `vol63`, log `down63`, log `idio126`, `max21`, `beta126`, `logcap` and log `mkt_vol63` (Corsi 2009 style: volatility is persistent). Realised volatility = std of the daily close-to-close returns from the entry session to the exit session (at least 10 returns). Refit each January on rows whose exit date is before that year's first test decision (`fyp_models.train_rows`), as the return models. Rule: among the ENS-F2 top-20 of stocks with a forecast, hold the 10 with the lowest forecast, equal weight. | §5 candidate E3; Corsi (2009) |

**Two verdicts for each.**
- **vs the base (does it improve our model?):** "**improves the model**" = Sharpe higher, volatility lower and max
  drawdown smaller, with the 90% circular-block bootstrap interval of ΔSharpe above 0 (block 6, 5,000 draws, seed 0);
  "**directional**" = the three point estimates agree, interval includes 0; "**lower risk, lower Sharpe**" =
  volatility and drawdown smaller but Sharpe not higher; otherwise "**no improvement**".
- **vs the S&P 500 TR:** the A2 rule (`fyp_rq.a2_verdict`) unchanged.

**Also reported** (not part of the verdicts): CAGR, volatility, Sortino, β and α (NW t), IR vs the index, the same
against equal-weight members, the two halves (46/46 months), costs at 5 and 25 bps, average exposure (E11), and the
deflated Sharpe ratio with N = 64. For E3, the out-of-sample forecast quality: the mean monthly Spearman correlation of
forecast and realised volatility, next to the same for `vol63` alone (a diagnostic, not a variant).

**Promotion to Phase C.** As A2: "directional" or better **vs the S&P 500 TR**, at most two promotions in total under
§5 (none used so far), highest development Sharpe first, frozen in a dated amendment before any Phase C output.
Improving the base without beating the index is reported as a development finding about risk control only.

**Run once:** notebook `10_explorations_model_risk`, outputs `dev/expl_a3_*.csv`, a row each in `EXPLORATION_LOG.md`.
Nothing in A3 changes §2–§7, the RQ answers or the A2 results.

### A4 (2026-12-08): the regime rule on the ensemble, i.e. the whole regime-aware system, E12 and E13 (written before either was computed)
**Why.** The title promises a regime-aware ML *system*: the ranker chooses the stocks and a regime rule sets how much
is held (IR §1.3 and §2.2.5: the regime layer is a risk-control decision after ranking, not an input to the ranker).
RQ2 (§3) tested R1 and R2 on the index, the MOMRISK top-10 and the LMART top-10, the IR's named bases. The ensemble
top-10 became the project's main model later (RQ1 extension, §8), so the two layers were never tested together.
**This was added after the RQ2, A2 and A3 results were seen** (prompted by the student's question, not by a result),
so both rows are labelled post-hoc explorations. They use the last 2 of the 8 exploration slots in §5, bringing the
project to **66**, the §7 maximum.

**Common settings** (as RQ2 and A3): development sample, decisions 2019-01 → 2026-08 (92 months), point-in-time
members, one share class per company, monthly rebalance, equal weight, T-bill cash, 10 bps on the change in every
stock weight (exposure changes included; `fyp_rq.overlay_portfolio`, the function RQ2 used for its stock bases).
**Base** = ENS-F2 top-10, fully invested (the RQ1/A2/A3 reference). The exposure series are RQ2's, unchanged:

| # | Name | Rule |
|---|---|---|
| **E12** | **Regime-aware system** (ENS-F2 top-10 + R1) | e = 1 if SPX TR ≥ its 10-month average of month-end levels at the decision, else 0.5 (`fyp_rq.r1_exposure`) |
| **E13** | ENS-F2 top-10 + R2 | e = min(1, 16% ÷ EWMA (half-life 21) annualised volatility of daily SPX TR returns at the decision) (`fyp_rq.r2_exposure`) |

**Two verdicts for each.**
- **vs the base (does the regime layer improve our model?):** the RQ2 rule (`fyp_rq.rq2_verdict`, §3): "improves
  risk-adjusted outcomes" = ΔSharpe > 0, ΔSortino > 0 and smaller max drawdown with the 90% circular-block bootstrap
  interval of ΔSharpe above 0 (block 6, 5,000 draws, seed 0); "directional improvement" = the three point estimates
  agree, interval includes 0; otherwise "no improvement".
- **vs the S&P 500 TR:** the A2 rule (`fyp_rq.a2_verdict`) unchanged.

**Also reported** (not part of the verdicts): CAGR, volatility, Sharpe, Sortino, max drawdown, Calmar, average
exposure; β and α (NW t, 3 lags) and IR vs the index; excess vs equal-weight members (NW t); the two halves (46/46
months); costs at 5 and 25 bps; next-month return of base and system by R1/R2 state; the COVID (2020) and 2022
drawdowns; the deflated Sharpe ratio with N = 66.

**Presentation is fixed now, whatever the result:** E12 is "the regime-aware system" in the dashboard, the website and
the report, shown next to the ensemble fully invested and the index, with its verdicts and the post-hoc label. It is
not promoted over, nor hidden behind, the fully invested ensemble because of how it turns out.

**No Phase C run.** The §6 confirmation ran once on 2026-11-30 and is not repeated, so E12/E13 are development-only
evidence; the report states this as a limitation. Nothing in A4 changes §2–§7, the RQ answers or the A2/A3 results.

**Run once:** notebook `11_regime_system`, outputs `dev/expl_a4_*.csv`, a row each in `EXPLORATION_LOG.md`.
