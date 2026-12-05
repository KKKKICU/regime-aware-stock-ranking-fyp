# ML model comparison with Phase A/B data: protocol (pre-registered 2026-11-28, before any model run)

**Status: exploratory, user-authorised.** This is the point-in-time S&P 500 design (2015-12 → 2026-08), not the IR's
fixed-survivor 2014–2023 design.

Every choice below was fixed before the first model was fitted. Any later change is recorded in `RESULTS.md` as a
deviation, and the original result is kept.

- **What had been seen before this protocol:**
  - data-quality EDA over the whole period (`notebooks/fyp_lseg/01_eda.ipynb`);
  - a single-feature IC screen on **pre-test decisions only** (2015-12 → 2018-11, `02_preprocessing.ipynb` §7);
  - the earlier price-only results of `reports/benchmark_eval` and `reports/signal_comparison`, which cover the same
    2019–2026 window. This familiarity cannot be removed and is stated as a limitation.

## 1. Question
The earlier 25 variants used price features only, and none beat the S&P 500. Phases A/B add fundamentals, analyst
data and total returns.
1. **Information:** do fundamental + analyst features improve out-of-sample prediction of which large caps outperform
   next month?
2. **Portfolio:** does that improvement translate into beating the S&P 500 *total-return* index after costs?
3. **Complexity:** do non-linear models (forests, boosting, ranking, neural network) beat a regularised linear model on
   the same inputs?
4. **Regime:** does giving a tree model market-regime variables (so it can learn regime-dependent effects) help?

## 2. Data
- **Panel:** `data/lseg/phase_abd/model_panel.parquet`, built by `lab/fyp_features.py` and run in notebook 02
  (local, licensed).
- **Rows:** one per point-in-time S&P 500 member per month-end decision.
- **Label:** total return from the close of the session after the decision to the close of the session after the next
  decision.
- **Benchmark:** `.SPXTR` over the identical window.
- **Delisted stocks:** valued at their last close (`terminal`).
- **Training target:** cross-sectional percentile rank of the label (`target_rank`).
- **Test window:** decisions 2019-01-31 → 2026-08-31 (92 months). Training data start at 2015-12-31.

## 3. Feature sets (rank-transformed per month; missing → 0.5)
| Set | Features | Count |
|---|---|---|
| **P** (price only, as earlier runs) | mom12_1, mom6_1, mom1, vol63, down63, mdd252, beta126, idio126, hi52, logcap, logdvol, max21 | 12 |
| **F** (full) | P + bm, ep, sp, cfp, roa, roe, gpa, opm, accruals, agr, sgr, lev, capex_ta, cash_ta, curr, eps_chg + fy1_ep, rev3_eps, rev3_rev, disp, log_nest, fy2_g, rec_mean, rec_chg3, tp_up, ltg | 38 |
| **FR** (full + regime) | F + spx_trend, mkt_vol63 (raw, same for all stocks in a month) | 40 |

Short interest is excluded: its missingness reveals future delisting (notebook 01 §7).

## 4. Models and fixed default hyper-parameters (notebook 03)
| Name | Model | Settings |
|---|---|---|
| RIDGE | `sklearn.linear_model.Ridge` on target_rank | alpha = 1.0 |
| RF | `RandomForestRegressor` | 300 trees, max_depth 6, min_samples_leaf 200, max_features 0.33, seed 0 |
| XGB | `XGBRegressor` (squared error) | 300 trees, depth 3, lr 0.05, subsample 0.8, colsample 0.8, min_child_weight 50, seed 0 |
| LMART | `XGBRanker` rank:ndcg, quintile grades per month | as XGB (same as benchmark_eval run1) |
| MLP | `MLPRegressor` | layers (32, 16), alpha 1e-3, lr 1e-3, early stopping (10% internal validation), max 200 epochs; **mean of seeds 0, 1, 2** |
| ENS | mean of the monthly cross-sectional ranks of RIDGE, RF, XGB, LMART, MLP | — |

- **Variants:** each model is run on **P** and **F**; ENS_P and ENS_F; plus **XGB_FR**.
- **Baselines (not new variants):**
  - MOM (12-1 momentum rank);
  - S&P 500 TR;
  - equal-weight all members.
- **Walk-forward:**
  - Refit every January 2019 … 2026 on all rows whose `exit_date` precedes that year's first test decision (expanding
    window, purged).
  - Score that year's decisions.

## 5. Tuning (notebook 04)
- **Scope:** only the **F** models are tuned, by **inner time-ordered validation inside each training window**.
- **Inner split:**
  - Validation = the last 12 decisions of the training window.
  - Inner-train = rows whose `exit_date` precedes the first validation decision.
- **Selection criterion:** mean monthly rank IC on the validation block.
- **Refit:** the chosen configuration is refitted on the full training window.
- **No test-period information is used.**

| Model | Grid |
|---|---|
| RIDGE | alpha ∈ {0.1, 1, 10, 100, 1000} |
| RF | max_depth ∈ {4, 6, 8} × min_samples_leaf ∈ {100, 500} (300 trees, max_features 0.33) |
| XGB | max_depth ∈ {2, 3, 4} × learning_rate ∈ {0.02, 0.05} × n_estimators ∈ {200, 500} |
| LMART | same grid as XGB |
| MLP | hidden ∈ {(16,), (32, 16), (64, 32)} × alpha ∈ {1e-4, 1e-2} (seeds 0, 1, 2 averaged) |

Tuned variants: RIDGE_T, RF_T, XGB_T, LMART_T, MLP_T, ENS_T.

## 6. Portfolios and metrics
- **Portfolios:**
  - **Primary:** top-50 equal weight, monthly rebalance.
  - **Secondary:** top-10 equal weight (the IR's size).
  - Long-only.
- **Costs:**
  - 10 bps one-way on traded weight; 5/25 bps sensitivity.
  - Terminal exits at the last close; −30% haircut sensitivity.
  - Same accounting as `lab/benchmark_eval.backtest`.
- **Signal metrics:**
  - Monthly rank IC (Spearman, score vs label): mean, Newey-West t (3 lags), share of months positive.
  - Top-minus-bottom decile spread: mean and NW t.
- **Portfolio metrics:** CAGR, volatility, Sharpe (0 rf), max drawdown, excess vs SPX TR per year, tracking error,
  information ratio, NW t of monthly excess, hit rate, turnover.
- **Controls in every table:** SPX TR and equal-weight all members.
- **Sub-periods:** 2019–2021 and 2022–2026.

## 7. Decision rules (fixed now)
| # | Hypothesis | Pass if |
|---|---|---|
| H1 | F improves on P | The monthly IC difference (F − P), averaged over the five models, has mean > 0 and NW t ≥ 2 |
| H2 | Primary strategy beats the index | **ENS_F top-50** (net 10 bps) has Sharpe > SPX TR Sharpe **and** excess > 0 with NW t ≥ 2 |
| H3 | Non-linear beats linear | Mean IC of the best non-linear F model minus RIDGE_F, NW t ≥ 2 (descriptive, since the "best" is chosen after the fact) |
| H4 | Regime variables help | IC(XGB_FR) − IC(XGB_F) mean > 0 with NW t ≥ 2 |
| H5 | Tuning helps | IC(ENS_T) − IC(ENS_F) mean > 0 with NW t ≥ 2 |
| S | A signal is "reliable" | Mean IC ≥ 0.02, NW t ≥ 2, same sign in both sub-periods |

**Multiple testing.**
- This protocol adds **19 variants**: 10 model × set, ENS_P, ENS_F, XGB_FR and the 6 tuned ones. The project total
  becomes **44**.
- A claim about the *best* of these needs |t| ≥ 3.0 (Bonferroni, 5% two-sided over 19 tests). A t-stat near 2 for the
  best variant is not evidence.

## 8. Robustness and diagnostics (pre-specified, not decision rules)
- **Leak check from the model side:** ENS_F IC recomputed on still-trading codes only (excluding later-delisted
  codes). A large change would signal that missingness patterns drive the result.
- **Explain vs predict:** average in-sample cross-sectional R² of a same-month OLS on F features (hindsight) vs
  out-of-sample IC/R².
- **Interpretability:** ridge coefficients and XGB gain importances, averaged over yearly refits; IC by feature family.
- **Regime breakdown:** IC and excess return when the S&P 500 TR is above vs below its 10-month average at the decision.

## 9. Known limitations
- About 92 test months; the minimum detectable excess return at this length is large (≈2 × TE / √years).
- The 2019–2026 window was studied in earlier phases.
- The Nasdaq-100 is not run in this pass.
- Sectors are current, not historical.
- 1.3% of market caps are estimated from net income / EPS (notebook 02 §4.2).
