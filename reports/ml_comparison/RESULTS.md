# ML model comparison with Phase A/B data: results (run1, 2026-11-28)

**Design:** `PROTOCOL.md` (pre-registered before any model run).

**Notebooks:** `notebooks/fyp_lseg/01_eda` → `02_preprocessing` → `03_modelling` → `04_tuning_and_comparison`.
Sources are in `notebooks/fyp_lseg/src/*.py`; `tools/build_notebooks.py` converts and executes them.

**Code:**
- `lab/lseg_ingest.py` (workbooks → tidy tables);
- `lab/fyp_features.py` (point-in-time panel);
- `lab/fyp_models.py` (walk-forward, evaluation);
- `tools/run_ml_comparison.py` (run once per stage). Default stage: 245 s; tuned stage: 964 s.

**Tests:** `tests/test_fyp_pipeline.py`, 15 tests, all passing:
- announcement-day exclusion and stale-statement rules;
- TTM with gaps and semi-annual reporters;
- future-price corruption, the dividend total-return index and the 12-1 momentum skip;
- grid lag/sibling fallback and the share estimate;
- walk-forward purge, tuning inside the training window, and the IC metric.

**Status:** exploratory, point-in-time S&P 500; not the IR's fixed-survivor design.

**Universe and test window:**
- 92 test decisions, 2019-01-31 → 2026-08-31, about 503 members a month including later-delisted stocks.
- **Total returns** on both sides (labels and `.SPXTR`), net of 10 bps.

## Data pipeline checks
- **Labels rebuild the index:** a cap-weighted portfolio of member labels tracks `.SPXTR` with corr **0.998** and
  TE **1.0%/yr**.
- **Total return vs price return:** the label equals the earlier price-only label in non-dividend months and is never
  below it.
- **Same-day double dividends are summed.** Summing matches LSEG's own monthly total return in 80% of affected
  stock-months; keeping only one payment matches in 18–21%.
- **Leaks found and handled:**
  - *Short interest* is missing for 100% of later-delisted stocks, so it was excluded.
  - *Market cap* is missing for 27.5% of later-delisted stock-months: LSEG has no cap for codes delisted before about
    2021. It was repaired with price × (net income ÷ EPS) shares, with a median error of 8%; the gap is now 6.1% vs 1.0%.
  - *GICS* is missing for 47% of delisted stock-months, so TRBC is used instead.
  - Missing rows' next-month return rank is 0.49 (|t| < 1.3), and model IC changes by ≤ 0.002 when later-delisted codes
    are excluded.
- **97 first-coverage consensus rows dated after their month were blanked** at ingestion (look-ahead).

## Decision rules
| Rule | Result | Evidence |
|---|---|---|
| H1 F (38 features) improves on P (12 price features) | **FAIL** | Mean IC gain over 5 models +0.003, NW t 0.33; F better in 46% of months |
| H2 ENS_F top-50 beats S&P 500 TR | **FAIL** | −4.8%/yr, Sharpe 0.54 vs 0.98 |
| H3 non-linear beats ridge | **FAIL** | Best (MLP_F, chosen after the fact) +0.007, t 1.04 |
| H4 regime variables help XGB | **FAIL** | +0.008, t 1.06 (+ in 2019–21, − in 2022–26) |
| H5 tuning helps | **FAIL** | ENS IC 0.002 → 0.001, t −0.74; 4 of 5 models got worse |
| Signal rule (IC ≥ 0.02, t ≥ 2, both halves) | **No variant** | Best mean IC 0.009 (LMART_F_T, t 0.49) |

## Signals (monthly rank IC, 92 months)
- All 20 variants have mean IC between −0.006 and +0.009 and |NW t| < 0.6.
- **Sign flip between halves:**
  - Every ML model has a positive IC in 2019–2021 (+0.01 to +0.04) and a negative IC in 2022–2026.
  - MOM is the mirror image: −0.038, then +0.032.
- **Decile spreads are flat.** Top-minus-bottom is +0.24% to +0.26%/month, t ≈ 0.5, with no monotone pattern.
- Full table: `run1/ic_all.csv`.

## Portfolios (top-50 equal weight, net 10 bps, total return)
| Strategy | CAGR | Vol | Sharpe | Max DD | Excess vs SPX TR /yr | NW t | vs EW members /yr | Turnover/month |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **S&P 500 TR** | 16.3% | 17.0% | **0.98** | −24% | — | — | — | — |
| EW all members | 12.4% | 18.8% | 0.72 | −31% | −3.9% | −1.29 | — | — |
| MOM (12-1) | 17.1% | 20.4% | 0.88 | −25% | +0.7% | 0.34 | +4.6% | 63% |
| ENS_P (price models) | 10.1% | 30.7% | 0.47 | −48% | −6.3% | −0.44 | −2.4% | 131% |
| **ENS_F (primary)** | 11.5% | 27.1% | 0.54 | −39% | −4.8% | −0.58 | −0.9% | 98% |
| ENS_T (tuned) | 12.2% | 26.4% | 0.57 | −35% | −4.2% | −0.46 | −0.3% | 98% |
| LMART_F_T (best single) | 18.8% | 33.9% | 0.69 | −50% | +2.4% | 1.02 | +6.3% | 72% |

**Top-10 (secondary):** MOM +7.6%/yr (t 1.18, 32% vol); ENS_F +3.6% (t 0.91, 33% vol). Neither beats the index's
Sharpe.

**Robustness (ENS_F / MOM excess per year):**

| Test | ENS_F | MOM |
|---|---:|---:|
| 2019–2021 | −0.7% | −8.2% (t −2.2) |
| 2022–2026 | −7.3% | +6.5% |
| 25 bps costs | −6.8% | −0.6% |
| −30% haircut on delisting exits | −5.2% | 0.0% |

## Diagnostics
- **Explain vs predict:**
  - The same-month (hindsight) cross-sectional R² on the 38 features is **31%**, against 7.8% at chance (shuffled
    returns).
  - Out-of-sample IC is 0.002 (R² ≈ 0).
- **Importance:**
  - Ridge's largest weights are negative on 12-1 momentum and volatility, and positive on downside deviation and beta.
    Correlated features offset each other, so the individual signs mislead.
  - XGB gain is spread almost evenly (2.3–3.0% per feature).
  - Fundamental + analyst features take 41% of ridge's weight and 68% of XGB's gain.
- **What the scores are made of** (post-hoc, notebook 03 §8.1): one bet shared by all five model types, "buy recent
  losers among profitable, high-beta growth stocks with analyst target upside".
  - Score vs last month's return: −0.36 on average across the five models (ensemble −0.45). Vs 12-1 momentum −0.20;
    vs 52-week high −0.28; vs book-to-market −0.20.
  - Positive on cash/assets, target upside, gross profitability and beta (+0.20 to +0.28).
  - The ENS_F top-50 sits at about the 68th beta percentile and is 42% Technology (universe 17.5%). It is **not
    defensive**.
  - Its momentum correlation was −0.55 in 2022. Ridge's momentum weight shrank from −0.087 (2019) to −0.029 (2026).
  - A linear sum of features reproduces about 79% of the ensemble ranking; five price features alone about 42%.
- **Tuning stability:**
  - The chosen settings jump across the grid year to year (ridge α 0.1 ↔ 1000).
  - Validation ICs of the best and worst configurations differ by only 0.01–0.03.
- **Regime breakdown** (pre-specified diagnostic):
  - The ensembles' IC is **+0.074** in the 18 months with SPX TR below its 10-month average, and −0.015 in the 74
    uptrend months.
  - t ≈ 1.2–1.3. This is a hypothesis, not a finding.
- **Power:** the minimum detectable excess is 2 × TE / √7.7 years ≈ 8–10%/yr.

## Interpretation
1. **Month-ahead S&P 500 returns are close to unpredictable from public characteristics in 2019–2026.** This holds
   even with fundamentals, analyst data, five model families and tuning. It agrees with the earlier price-only runs and
   with Gu, Kelly & Xiu (2020): ML gains come mainly from small and illiquid stocks.
2. **Explaining past winners ≠ predicting them.** The characteristics separate winners from losers with hindsight,
   because a stock's beta, size and valuation determine how it reacts to each month's market. Which reaction is
   rewarded is not knowable in advance.
3. **Patterns are regime-dependent and reverse.** The models learned a dip-buying (short-term reversal,
   anti-momentum) bet. It ranked well in the months after market declines, which were often rebounds, and slightly
   wrongly in steady uptrends where winners kept winning.

   *Correction, 2026-11-28:* an earlier draft called the learned pattern "defensive / low-risk". The exposure analysis
   shows the picks are high-beta, so that description was wrong.
4. **The approach has reached its practical limit for monthly ranking with this feature set.** Further model variants
   would mainly increase the multiple-testing count.

**Variants tried in this project: 44** (25 earlier + 19 here). The best of them (LMART_F_T, t 1.02) is far below the
pre-registered |t| ≥ 3 threshold for a best-of-many claim.

## What would justify continuing
- **Test the downtrend hypothesis on independent data.**
  - Use the 2006–2015 Phase C history; the extra workbook of pre-2016 members is pending.
  - Pre-register "model ranking only when SPX TR < 10-month average, index otherwise", then run it once.
  - Pass would require the same direction with t ≥ 2 on years never used.
- **Test a longer horizon.** Quarterly or 12-month labels, where fundamental and revision effects are better documented.

Both are single, pre-registerable tests, not more complexity.

## Deviations from protocol
None in the runs.

One data-preparation change was made **before** the protocol was written and before any model run: the market-cap
repair in notebook 02 §4.2.

## Limitations
- The 2019–2026 window was studied in earlier phases.
- 92 months of data.
- The Nasdaq-100 was not run.
- Sectors are current, not historical.
- 1.3% of market caps are estimated.
- 0.7% of labels use LSEG's monthly total return (no 1-day lag) where daily prices are missing.
