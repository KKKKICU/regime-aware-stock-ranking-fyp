### 5.2.4 Diagnostics: Why the Models Did Not Beat the Index

The research questions establish what happened. Three further diagnostics, specified in advance as amendment A1 to the protocol, explain why. They analyse return series that had already been computed, so they add no new variants.

#### Market exposure: the high-beta tilt

A CAPM regression of each portfolio's monthly excess return on the index's excess return separates market exposure (β) from return not explained by the market (α). Table 5.6 and Figure 5.5 report the results.

| Portfolio | β | α per year (t) | Volatility drag | Sharpe ± standard error | Information ratio vs index |
|---|---:|---:|---:|---:|---:|
| S&P 500 TR | 1.00 | — | 1.5% | 0.82 ± 0.40 | — |
| Equal-weight members | 1.02 | −3.4% (−1.2) | 1.8% | 0.58 ± 0.40 | −0.43 |
| MOMRISK top-10 | 0.59 | −4.2% (−1.1) | 1.0% | 0.28 ± 0.37 | −0.80 |
| Ridge top-10 | 1.52 | −12.1% (−1.9) | 4.7% | 0.30 ± 0.39 | −0.26 |
| LambdaMART top-10 | 2.01 | −7.3% (−1.0) | 8.4% | 0.50 ± 0.37 | +0.24 |
| MLP top-10 | 1.77 | −1.4% (−0.3) | 6.4% | 0.65 ± 0.36 | +0.40 |
| Ensemble top-10 | 1.61 | −2.2% (−0.4) | 5.4% | 0.62 ± 0.34 | +0.30 |
| Momentum top-10 | 1.27 | +6.1% (+0.8) | 5.0% | 0.76 ± 0.37 | +0.42 |
| S&P 500 TR + R1 | 0.73 | +0.5% (+0.3) | 0.9% | 0.81 ± 0.39 | −0.52 |

Table: CAPM attribution, volatility drag and Sharpe ratio uncertainty

![Beta against annual alpha with 90% confidence intervals](../figures/report/fig5_07_beta_vs_alpha.png)

The results point to three conclusions:

- **No skill.** No portfolio has a statistically significant α. Every machine-learning portfolio has a negative point estimate of α.
- **High beta.** All the machine-learning portfolios have betas between 1.25 and 2.0: they behave like leveraged versions of the market. From 2019 to 2026 the index earned about 14% a year more than Treasury bills, so a portfolio with β = 1.6 should have earned roughly 8% a year more than the index from beta alone. The models' raw excess returns over the index are more than fully explained by their beta. This fits the finding of Kelly et al. (2021) that past-return characteristics predict future betas: a model trained on such characteristics can easily learn to select high-beta stocks.
- **MOMRISK and R1.** MOMRISK lags mainly because its β was 0.59: it held low-risk stocks in a strongly rising market. The R1 overlay's α is close to zero, which shows that it reduces risk rather than timing the market.

**Betas were unstable.** Momentum's β rose from 1.05 in the first half of the test period to 1.81 in the second, and the ensemble's fell from 1.73 to 1.31. A strategy whose risk changes this much is hard to use in practice.

#### Volatility drag

A portfolio's long-run growth rate is approximately its average return minus half its variance. This "volatility drag" explains why the high-beta portfolios grew less than their average returns suggest. LambdaMART's top-10 portfolio had an average arithmetic return 6.7 percentage points a year above the index's, but its drag was 8.4% against the index's 1.5%. That extra drag cancelled 7.0 points of the lead, leaving its compound growth slightly below the index's. Risk is not free: a riskier portfolio needs a higher average return just to grow at the same rate.

#### Multiple testing: the deflated Sharpe ratio

By the time of this diagnostic, 58 strategy variants had been tried. Under the null hypothesis that none has any skill, the best of 58 would be expected to show an information ratio of about 0.85 against the index by chance alone. The best observed information ratio was 0.42, for momentum. Its deflated Sharpe ratio is 0.11, with a range of 0.02 to 0.27 under alternative assumptions about the variance of trials. There is therefore only about an 11% probability that its true information ratio is positive once the number of trials is taken into account. No strategy exceeds the index's Sharpe ratio. The standard errors of the Sharpe ratios, about 0.37, are larger than most of the differences between strategies in Table 5.6, a direct consequence of the short sample (Lo, 2002).

#### Summary of the diagnostics

The negative answer to RQ1 holds after adjusting for market exposure, compounding and the number of trials. What the models learned, from fundamentals, analyst data and prices alike, was mainly a tilt towards high-beta stocks. That tilt paid off in the strongly rising 2019–2026 market, but it is market exposure an investor could obtain more cheaply by holding the index, not stock-selection skill. Figure 5.6 shows the consequence. The ensemble ended the period with more money than the index ($39,354 against $31,905 from $10,000), but it took much larger drawdowns along the way. LambdaMART's worst fall was −56%.

![Growth of $10,000 and drawdowns of the ensemble, LambdaMART and momentum-risk portfolios against the index, after costs](../figures/report/fig5_03_growth_and_drawdown.png)

### 5.2.5 Pre-registered Explorations: Can the Risk Be Reduced?

The diagnostics suggested a natural follow-up: if the models' main problem is excess risk, can that risk be removed without losing return? Six explorations were pre-registered in two amendments, each committed to version control before it was run, and each run once. All six count as variants, bringing the total to 64. An exploration could be promoted to the confirmation sample only if it at least directionally improved on the index.

| Exploration | Definition | CAGR | Volatility | Sharpe | Max drawdown | β | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| S&P 500 TR (benchmark) | — | 16.3% | 17.0% | 0.82 | −23.8% | 1.00 | — |
| E7 Low volatility | Ten lowest-volatility members | 7.8% | 12.6% | 0.44 | −16.1% | 0.43 | Lower risk, lower Sharpe |
| E8 Beta-capped ensemble | Ensemble top-10 among stocks with β ≤ 1 | 10.0% | 21.5% | 0.43 | −26.3% | 1.03 | No improvement |
| E9 Diversified ensemble | Ensemble top-50 | 12.2% | 27.5% | 0.46 | −39.2% | 1.49 | No improvement |
| Ensemble top-10 (base) | — | 19.6% | 32.7% | 0.62 | −36.5% | 1.61 | — |
| E10 Inverse-volatility weights | Base's ten stocks weighted by 1/volatility | 21.0% | 30.1% | 0.69 | −33.6% | 1.51 | Directional vs base |
| E11 Sized to index risk | Base held at exposure matching the index's volatility; rest in T-bills | 14.4% | 18.7% | 0.66 | −20.4% | 0.93 | Directional vs base |
| E3 Volatility-forecast screen | Base's top-20, keep the 10 with the lowest forecast volatility | 14.4% | 22.9% | 0.58 | −34.9% | 1.16 | Lower risk, lower Sharpe |

Table: Pre-registered risk-reduction explorations

**E7 (low volatility).** E7 achieved genuine risk reduction (12.6% volatility, −16% drawdown), but its α was close to zero. There was no low-volatility premium in this period:

- it beat the index's Sharpe ratio in the first half of the period (0.76 against 0.66);
- it collapsed in the 2023–2026 rally (0.04 against 1.12).

**E8 (beta-capped ensemble).** E8 removed the high-beta tilt and, with it, the models' returns. With beta capped, no stock-selection skill remained. Its realized β was still 1.03, because trailing beta does not persist well for the stocks the ensemble chose.

**E9 (diversified ensemble).** E9 diversified across 50 stocks, but volatility fell only to 27.5%. It revealed the most negative α measured in the project (−8.1% a year, t = −2.8), although this is just short of the |t| ≥ 3 threshold.

**E10 and E11 (risk control on the base).** Applied to the ensemble's own picks, E10 and E11 improved its Sharpe ratio in every sub-period and under both alternative cost assumptions:

- E10 raised both return and Sharpe ratio, which suggests that the most volatile picks were the costly ones.
- E11 reached index-like risk (18.7% volatility, β = 0.93) with a smaller worst drawdown than the index (−20.4% against −23.8%).

Neither beat the index's Sharpe ratio, so neither was promoted.

**E3 (volatility-forecast screen).** The volatility forecast itself was good: its monthly Spearman correlation with realized volatility was 0.67, against 0.65 for past volatility alone. But screening on it replaced 60% of the picks and cut return more than risk.

Figure 5.7 places every strategy on one map of volatility against Sharpe ratio. No strategy lies above the index's line.

![Volatility against Sharpe ratio for every strategy, 2019–2026, with the index's Sharpe ratio as a dashed line](../figures/report/fig5_05_risk_reward_map.png)

**Interpretation.** Risk control can make the model's portfolio safer at no cost to its Sharpe ratio (E10, E11), but it cannot create the skill the model lacks. For an investor whose aim is lower risk, simply holding less of the index (R1: 13.1% volatility at a Sharpe ratio of 0.81) was far more efficient than any stock-selection approach (E7: 12.6% volatility at 0.44). Combining E10 and E11 was not pre-registered and was not run.

### 5.2.6 Confirmation on the Untouched 2006–2015 Sample

The protocol specifies one confirmation run on decisions from December 2006 to November 2015, a period never used in development and including the 2008 financial crisis. The rule-based strategies (MOMRISK, MOM, R1 and R2) are tested on all 108 decisions. The machine-learning models are trained from December 2006 and tested on the 71 months from January 2010, so that the first refit has three years of training data, as in development. Three claims are tested:

- **C1:** the RQ1 ordering. Does LambdaMART again differ from MOMRISK and Ridge in the same direction, on both NDCG@10 and rank IC?
- **C2:** the RQ2 rules on the MOMRISK and LambdaMART portfolios: ΔSharpe, ΔSortino and Δ drawdown.
- **C3:** the RQ3 relationship between the composite indicator and the following month's outcome.

A claim is "confirmed" only if it has the same sign as in development **and** meets the research question's own significance rule in the confirmation sample. No exploration met the bar for promotion (Section 5.2.5), so no fourth claim was tested. The confirmation replicates existing strategies, so it adds no variant to the count of 64.

The confirmation sample has two differences from development. Its feature set has 33 features instead of 38, because the five analyst features based on FY2 forecasts, recommendations, price targets and long-term growth were not available for 2006–2013. For the same reason, the fiscal-year-roll correction of the revision features can be applied only from 2014; before then they use the uncorrected definition. The confirmation therefore tests the procedure, not identical models.

**Data usability.** The bar was checked before any strategy result was computed:

| Check | Bar | Result |
|---|---|---|
| Member-months with a return label | ≥ 95% | 99.8% |
| Member-months with complete price features | ≥ 90% | 96.1% |
| Cap-weighted reconstruction vs S&P 500 total return | correlation ≥ 0.99 | 0.9996 (tracking error 0.6% a year) |

Table: Phase C data usability

The panel has 54,045 member-months, about 500 members at every decision, and includes the companies that failed or were taken over in the crisis, such as Lehman Brothers, Washington Mutual, Fannie Mae, Bear Stearns, Wachovia and Merrill Lynch. Lehman's last holding month, for example, records a loss of 77%. The bar was passed comfortably.

**C1: the RQ1 ordering.** Elastic Net again shrank to all-zero coefficients in every refit, so Ridge was again the linear model.

| Comparison | NDCG@10 difference (t) | Rank IC difference (t) | Verdict | Development verdict |
|---|---|---|---|---|
| LambdaMART − MOMRISK | +0.079 (2.63) | −0.032 (−0.80) | Not distinguishable | Not distinguishable |
| LambdaMART − Ridge | +0.054 (2.10) | −0.014 (−0.84) | Not distinguishable | Not distinguishable |
| Ridge − MOMRISK | +0.024 (0.81) | −0.018 (−0.65) | Not distinguishable | Not distinguishable |

Table: C1, paired ranking differences, January 2010 – November 2015 (71 months)

The ordering is not confirmed: the rank IC differences changed sign and none is significant. What repeats is the answer to RQ1: under the pre-registered rule, no method ranks better than another. The NDCG trap of Section 5.2.1 also repeats. LambdaMART again leads on NDCG@10 with a t-statistic above 2 while trailing on rank IC, which is what a metric that rewards volatile picks would produce. The best single rank IC was XGBoost's, 0.024 with t = 2.26, but as the best of eight methods in one sample it falls short of the |t| ≥ 3 required for a best-of-many claim (Section 3.4).

**C2: the regime rules.**

| Base portfolio | Rule | Months | ΔSharpe [90% CI] | ΔSortino | Δ drawdown (points) | Verdict |
|---|---|---|---|---|---|---|
| S&P 500 TR (not counted) | R1 | 108 | +0.13 [−0.12, +0.32] | +0.21 | +21.1 | Directional improvement |
| S&P 500 TR (not counted) | R2 | 108 | +0.15 [−0.11, +0.37] | +0.22 | +21.9 | Directional improvement |
| MOMRISK top-10 | R1 | 108 | +0.21 [−0.07, +0.39] | +0.32 | +20.0 | Directional improvement |
| MOMRISK top-10 | R2 | 108 | +0.19 [−0.08, +0.43] | +0.29 | +18.6 | Directional improvement |
| LambdaMART top-10 | R1 | 71 | −0.11 [−0.24, −0.00] | −0.33 | +3.3 | No improvement |
| LambdaMART top-10 | R2 | 71 | −0.05 [−0.12, +0.02] | −0.19 | +3.4 | No improvement |

Table: C2, regime rules against the same portfolio fully invested

The index rows are reported for completeness only: the rules had already been examined on the index over 2008–2026 in the regime stage of the project, so they are not counted as confirmation. On the MOMRISK portfolio, over the decade that includes 2008, both rules improved every measure and cut the worst fall by about 20 percentage points. The intervals include zero, so the verdict is "directional improvement", not the significant improvement the decision rule requires, and the development result ("no improvement") is not confirmed. On the LambdaMART portfolio, whose test window starts in 2010 and so contains no slow bear market, the rules again did not help.

**C3: reliability.** After the 24-month burn-in, 46 months could be evaluated (February 2012 to November 2015). The composite's correlation with the following month's excess return was ρ = −0.12 (t = −0.88), and the difference between "normal" and other months was −0.03% a month, with a 90% interval of [−1.3%, +1.3%]. The indicators are again not informative, with the same sign as in development. Abstaining in "no strong recommendation" months lowered the Sharpe ratio from 0.62 to 0.52.

**Comparison with the index.** Over 2010–2015, the S&P 500 total return had a Sharpe ratio of 0.92. The ensemble reached 0.71, with a beta of 1.33 and no significant alpha (−2.5% a year, t = −0.70), so the high-beta pattern of Section 5.2.4 repeats. LambdaMART reached 0.83 (beta 1.28) and MOMRISK 0.94. The strongest single result was Random Forest's (Sharpe 1.11, excess return 7.5% a year, t = 2.35), but it was the best of six models in one sample, it did not beat the index in development, and it was inconsistent within the period (0.66 in 2010–2012, 1.91 in 2013–2015). No strategy met the protocol's rule for a "better than the benchmark" claim, which requires the result in both samples. Over the full 2006–2015 window the index's Sharpe ratio was 0.38, with a 53% drawdown; MOMRISK's was 0.16, damaged by the momentum reversal of 2009.

Two robustness checks are worth noting. Trading costs of 5 or 25 basis points change no conclusion. Treating every stock that left the index during a holding month as a 30% or 100% loss leaves the machine-learning portfolios unchanged, but turns MOMRISK's Sharpe ratio negative. All 21 of MOMRISK's exits were takeovers paid at about the last price (for example Anheuser-Busch, Wrigley and Heinz), so this is a worst-case stress test rather than the expected result. It also reveals a feature of the heuristic: favouring calm stocks near their 52-week highs draws it towards companies with an announced takeover.

**Interpretation.** None of the three claims was confirmed as a positive finding, but the negative conclusions of the project held in an untouched decade that includes the 2008 crisis: no model ranked better than another, the reliability indicators carried no information, and the machine-learning portfolios took more market risk without earning alpha. The one difference concerns RQ2, and it answers the question raised in Section 5.2.2. The trend and volatility rules did help in a sample with a slow, prolonged decline, as the literature suggests (Faber, 2007; Moreira & Muir, 2017), cutting the worst fall by about a fifth of the portfolio's value, although not by enough to be statistically significant. In samples with only fast, V-shaped crashes they cost more than they saved. The rules are best understood as insurance whose value depends on the kind of crisis.

### 5.2.7 Comparison with Similar Works

Table 5.11 compares the main findings with the comparator studies reviewed in Section 2.3. Direct numerical comparison is not meaningful, because the studies differ in universe, period, target and portfolio design. What can be compared is the direction of the evidence.

| Study | Setting | Their finding | This project | Consistent? |
|---|---|---|---|---|
| Gu et al. (2020) | All United States stocks, 1957–2016 | Machine learning, especially trees and neural networks, predicts returns; gains largest in small stocks | No predictive skill among S&P 500 members, 2019–2026 | Yes: the gains in broad universes are not expected among the largest stocks |
| Avramov et al. (2023) | United States, with economic restrictions | Profitability shrinks sharply excluding microcaps and distressed stocks, and after costs | Large caps only, after costs: no skill | Yes |
| Leung et al. (2021) | United States | Statistical gains of machine learning do not translate fully into economic gains | Models with higher NDCG did not deliver higher Sharpe ratios | Yes |
| Poh et al. (2021) | United States, learning to rank | Learning to rank improves ranking metrics over regression | LambdaMART led on NDCG but not on rank IC or Sharpe | Partly: the NDCG advantage appears here too, but is explained by volatility |
| Krauss et al. (2017) | S&P 500, daily, 1992–2015 | Strong returns before costs, declining in later years | No skill at monthly horizon in 2019–2026 | Consistent with the decline |
| Murray et al. (2024) | United States, price-history forecasts | Predictive even among the largest 500 stocks | Price features did not produce skill here | Not consistent: different models, features and period |
| Blitz et al. (2023) | Equities, several horizons | Longer horizons work better net of costs | One-month horizon showed no skill | Consistent: supports testing longer horizons |
| Faber (2007); Harvey et al. (2018) | Long samples including slow bear markets | Trend and volatility rules improve risk-adjusted returns | Rules cut drawdowns but not Sharpe with only V-shaped crashes (2019–2026); in 2006–2015, including 2008, they improved Sharpe and cut drawdowns by about 20 points, but not significantly | Partly: depends on the type of crisis |

Table: Comparison of findings with similar works

The comparison places this project's negative result within the literature rather than against it:

- **Where gains concentrate.** The published gains from machine-learning stock selection concentrate in broad universes, longer samples and settings with small stocks. Studies that impose large-cap, after-cost conditions find them much reduced.
- **What this project adds.** It adds two specific lessons:
  - a ranking metric can mislead by rewarding volatility;
  - agreement between models is not a measure of reliability.
- **One study points the other way.** Murray et al. (2024) find price-history forecasts that remain predictive among the largest stocks. The difference may lie in their image-based and sequence features, their longer sample or their period, and it is a direction for future work.

### 5.2.8 Testing and Verification

The guideline requires proof that the implementation is correct. The project's evidence is a suite of automated unit tests together with end-to-end reproduction checks. Table 5.12 lists the main tests, all of which pass. In total, 70 tests cover the final pipeline:

- 40 in `test_fyp_pipeline.py`;
- 11 in `test_fyp_live.py`;
- 13 in `test_fyp_update.py`;
- 6 in `test_benchmark_eval.py`.

| Test ID | Unit tested | Test | Expected result | Actual | Status |
|---|---|---|---|---|---|
| T1 | Leakage | `test_features_ignore_future_prices`: corrupt all prices after a date and rebuild | Features and scores up to that date unchanged | Unchanged | Pass |
| T2 | Fundamentals timing | `test_filing_on_decision_day_not_used` | A statement announced on the decision day is not used | Not used | Pass |
| T3 | Fundamentals timing | `test_stale_statement_not_used` | A statement older than the staleness limit is ignored | Ignored | Pass |
| T4 | Trailing twelve months | `test_quarterly_sums_last_four`, `test_semiannual_sums_last_two`, `test_gap_gives_nan` | Correct sums; a gap gives missing | Correct | Pass |
| T5 | Total-return index | `test_total_return_index_adds_dividend_on_ex_date` | Dividend added on its ex-date | Added | Pass |
| T6 | Momentum | `test_twelve_minus_one_skips_latest_month` | 12-1 momentum excludes the latest month | Excluded | Pass |
| T7 | Analyst revisions | `test_fiscal_year_roll_uses_old_fy2` | Revision after a roll compares with the old FY2 | Correct | Pass |
| T8 | Walk-forward | `test_training_ends_before_each_test_year` | No training row's holding period overlaps the test year | No overlap | Pass |
| T9 | Tuning | `test_tuning_validates_inside_training_window` | Validation months lie inside the training window | Inside | Pass |
| T10 | Metrics | `test_ndcg_perfect_and_reversed`, `test_ic_detects_signal` | NDCG = 1 for a perfect order; IC detects a planted signal | Correct | Pass |
| T11 | Portfolio | `test_one_share_class_per_company`, `test_costs_and_equal_weight` | One class per company; costs equal turnover × rate | Correct | Pass |
| T12 | Delisting | `test_terminal_exit_uses_last_close` | A delisted stock exits at its last close | Correct | Pass |
| T13 | Regime rules | `test_rules_ignore_future_data`, `test_rule_values` | Exposure uses only past data and correct thresholds | Correct | Pass |
| T14 | Reliability | `test_expanding_percentile_ignores_future`, `test_states_use_only_earlier_months` | States depend only on earlier months | Correct | Pass |
| T15 | Statistics | `test_newey_west_matches_simple_t_without_autocorr`, `test_capm_recovers_alpha_and_beta`, `test_expected_max_sharpe_matches_simulation` | Match known values or simulation | Match | Pass |
| T16 | Paper trading | `test_refuses_live_endpoint`, `test_requests_go_to_paper_url` | Only the paper-trading address is ever contacted | Refuses live | Pass |
| T17 | Order planning | `test_never_spends_more_than_equity`, `test_moves_to_equal_weight_sells_first` | Sells before buys; never exceeds equity | Correct | Pass |
| T18 | Explanations | `test_recovers_a_linear_score_exactly`, `test_uses_no_label_columns`, `test_missing_raw_value_has_no_percentile` | The surrogate recovers a planted linear score; contributions ignore returns; missing values are labelled as missing | Correct | Pass |
| T19 | Phase C build | `test_f_c_is_f2_minus_the_five_unextracted`, `test_development_rows_win_on_overlap_…`, `test_bar_passes_on_clean_data_and_fails_without_labels` | 33 confirmation features; development data win where the samples overlap; the usability bar fails when labels are missing | Correct | Pass |
| T20 | Monthly update | `test_workbook_run_before_month_end_is_refused`, `test_unfinished_price_sheets_are_refused`, `test_months_without_a_fit_are_blocked_in_order`, `test_month_not_final_until_next_working_day` | A workbook run before the month closed, or with unfinished price sheets, is refused; a month is offered only from the first working day after it ends; months without a January fit are never scored | Correct | Pass |

Table: Key unit tests (all passing)

Four end-to-end checks were also run before the first live decision:

1. **Feature reproduction.** The live code path rebuilt the features for 31 August 2026, and they were identical to the research panel.
2. **Model reproduction.** The refitted 2026 models reproduced the stored backtest scores, with a maximum absolute difference of 4 × 10⁻¹⁶ (Random Forest) and exactly zero for the other models.
3. **Pick reproduction.** The resulting top-10 matched the backtest's top-10 for that month. The dashboard's export also checks that its picks equal the backtest holdings in all 92 test months, and that its reliability indicators reproduce the RQ3 values.
4. **Format round trip.** A workbook written in LSEG's exact layout parsed back to identical features and the same ten picks.
5. **Multi-month update.** A workbook in the same layout covering July, August and September 2026 was scored by the monthly update (Section 5.3.2). In all three months its top 10 equalled the backtest's top 10, and the dashboard exports ran on a new month without error.

These checks show that the deployed system is the same system that was evaluated.

## 5.3 Model Deployment

### 5.3.1 The Results Dashboard

The results are deployed in a Streamlit dashboard (`fyp_app.py`) designed for the target user: a financially literate non-specialist. Ten of its tabs read only precomputed result files containing portfolio-level aggregates. They perform no training and retrieve no data, so the dashboard loads in seconds and exposes no licensed data. The eleventh tab updates the dashboard with new months of LSEG data (Section 5.3.2). Each tab answers one question in plain language. Table 5.13 maps each tab to its purpose and to the IR's functional requirements.

| Tab | Question it answers | Main content | Requirement |
|---|---|---|---|
| The answer | Can the model pick better S&P 500 stocks? | System status strip (latest decision and data date, market weather, confidence, system checks); headline result, summary figures, growth of $10,000, four-line summary | FR9 |
| This month's picks | What does the system recommend now, and how confident is it? | The newest decision's top 10 with score, lead over 11th place, model agreement and main reasons; the four reliability indicators and the state; the portfolio as a whole (sectors, average beta, stocks vs cash under the market-weather rule, changes and trading cost); data date, model version and data fingerprint | FR6, FR7, FR9 |
| How it works | What does the model do each month? | The monthly pipeline in steps; how the test was made fair; the five models | FR3, FR4 |
| Why these picks? | Which clues does the model use, and why was each stock picked? | Ridge coefficients and tree importance by refit year; global SHAP summaries with their stability; reasons for and against each pick in any month, with the outcome where known; for one pick: the surrogate's contributions, each model's rank, its SHAP values in four models and its 12-month history | FR8 |
| Your money over time | What would have happened to an investment? | Interactive growth chart for selected strategies; year-by-year returns | FR6, FR9 |
| Risk vs reward | Which strategy gives the best return for its risk? | Risk–return map of all strategies; scorecard table | FR6 |
| Why it didn't win | Why did the models not beat the index? | High-beta tilt, alpha after adjusting for beta, volatility drag | FR8 (global) |
| Making it safer | Can the risk be reduced? | Explorations E7–E11; month-by-month exposure of the risk-matched portfolio | FR5, FR6 |
| Can you trust a pick? | Does the system know when its advice is weak? | Reliability states and their (lack of) relationship to results; rank correlation between models and past-only model health (display only) | FR7 |
| Was it a fair test? | Can these results be believed? | Bias controls, variant count, the 2006–2015 confirmation (Sharpe ratio of each strategy in both periods), limitations, not-advice statement | FR10 |
| Update the data | How does the dashboard receive new months? | Months already scored and months waiting; a generated LSEG workbook for every missing month-end; upload, checks, scoring and refresh of all tabs | FR1, FR3, FR9 |

Table: Dashboard structure and requirements

![Dashboard tab "The answer"](../figures/report/dashboard/tab01.png)

The opening tab gives the headline answer first. A status strip shows the latest decision and data date, the market-weather state, the confidence level and whether the model checks passed. Below it, four summary cards compare the ensemble with the S&P 500 on growth, worst fall, yearly swing and reward per unit of risk, followed by the growth of $10,000. A non-specialist can read the conclusion here without opening any other tab.

![Dashboard tab "This month's picks"](../figures/report/dashboard/tab02.png)

This tab shows the newest decision as the system would present it each month. The confidence level is stated in words, with the warning that it did not predict good or bad months in testing. Four tiles report the reliability indicators and their percentiles among past months, and the table lists the ten picks with their main reasons, the main reason against, the score and the lead over eleventh place. Further down, the portfolio as a whole (sectors, average beta, stocks versus cash, changes and trading cost) and the model version and data fingerprint are shown.

![Dashboard tab "How it works"](../figures/report/dashboard/tab03.png)

This tab explains the monthly process in four steps and how the test was made fair, then describes the five models in one line each. It is written for readers without a finance or machine-learning background, such as a supervisor or an investor seeing the system for the first time.

![Dashboard tab "Why these picks?"](../figures/report/dashboard/tab04.png)

This tab delivers the explanation requirement (FR8). The first part shows which clues each model relies on, as Ridge weights or tree importance by refit year, and the global SHAP summary with its year-to-year stability. The second part explains the picks of any month with reasons for and against; a detail view adds each model's rank, the SHAP values and the pick's 12-month history. A note warns that the reasons describe how the model ranked a stock, not why its price moved.

![Dashboard tab "Your money over time"](../figures/report/dashboard/tab05.png)

An interactive chart shows what any amount invested in February 2019 would have become under the selected strategies, with the year-by-year returns. It lets the user see the size and timing of gains and losses, including the 2020 crash, rather than only a final number.

![Dashboard tab "Risk vs reward"](../figures/report/dashboard/tab06.png)

Every strategy is placed on one map of yearly swing against yearly return, with the line through the index that marks equal reward per unit of risk. Strategies above the line would have beaten the index once risk is counted; none is clearly above it. A scorecard table gives the exact figures.

![Dashboard tab "Why it didn't win"](../figures/report/dashboard/tab07.png)

This tab presents the diagnostics behind the main result. The first chart shows each portfolio's beta: the ensemble moved 1.6 times as much as the market. The second shows the return left after allowing for that beta, with its uncertainty range; every range crosses zero. Together they explain that the models' extra return came from extra market risk, not skill.

![Dashboard tab "Making it safer"](../figures/report/dashboard/tab08.png)

The pre-registered risk explorations are shown here: steadier weights, a risk-matched version, the market-weather rule and the calmest stocks, each against the model and the index. A month-by-month chart shows how much the risk-matched version kept in stocks. It shows which ways of reducing risk worked and that none beat the index per unit of risk.

![Dashboard tab "Can you trust a pick?"](../figures/report/dashboard/tab09.png)

This tab tests the confidence level itself. It compares how often the picks beat the index in high-, medium- and low-confidence months, and the answer is no better than a coin flip in each. It also shows the two further indicators from the IR, the rank correlation between models and a past-only model-health check, labelled as display only.

![Dashboard tab "Was it a fair test?"](../figures/report/dashboard/tab10.png)

The tenth tab lists the six fairness checks (no look-ahead, unseen test years, failed companies included, costs, rules written first, every attempt counted), the 2006–2015 confirmation result, the limitations and the statement that the dashboard is research, not investment advice. It supports a reader's judgement of whether the results can be believed.

Two tabs deliver the IR's commitments on explanation and the monthly decision view.

**This month's picks.** This tab shows the newest decision as the system would present it to a user. At the time of writing that is the decision of 30 September 2026, held through October, which is scored by the January 2026 fit (Section 4.5.13). It shows:

- **The confidence state** in plain words. For September 2026 it is "no strong recommendation": the composite of the four indicators was in the lowest third of earlier months. Next to it the tab states that, in testing, this state did not predict better or worse months (Section 5.2.3), so it should be read as a description, not a forecast.
- **The four indicators,** each with its value and its percentile among earlier months: the five models' top-10 lists overlapped by 11% on average, 4 of the 10 picks were kept from August, and 97% of the inputs were available.
- **The ranked top 10,** with each pick's score, how many of the five models placed it in their own top 10, its two main reasons and its main reason against.
- **The portfolio as a whole:** the sector mix, the picks' average beta translated into plain words ("if the S&P 500 fell 10%, expect roughly −12%" for September 2026, average beta 1.22), the share in stocks and cash under the market-weather rule (100% in stocks, because the index was 6.3% above its 10-month average), the names that entered and left since August (6 of 10) and the estimated cost of those trades. This is the IR's portfolio view (§3.5.11) and, given the diagnostics in Section 5.2.4, the most decision-relevant explanation the system offers.
- **Provenance:** the decision and data dates, the model version (the January 2026 refit on 60,403 stock-months, which reproduces the stored scores to within 5 × 10⁻¹⁶), the code version, a fingerprint of the data snapshot, and the not-advice statement.

The table makes one weakness of the ensemble visible. Several picks were in the top 10 of none of the five models: they reach the ensemble's top 10 only because they score fairly well on all five, which is a further sign that the models do not agree on what predicts returns.

**Why these picks?** The first half shows global explanations for any of the four models with importance measures. The linear model puts 56% of its weight on the 12 price features, which are 32% of the inputs, and 26% on the six risk features. This is consistent with the beta tilt found in Section 5.2.4. The tree models spread their importance more evenly. A heat map shows that the leading features stay much the same from year to year. The second half explains the picks of any month from January 2019 to September 2026: one card per pick with its reasons for and against, and, for past months, its return in the following month compared with the index. A detail view for a selected pick shows the ten largest surrogate contributions, how each of the five models ranked the stock, its lead over the best stock that missed the list, its SHAP values in the four models that have them, and the 12-month history of its score and its three main reasons, which together cover the IR's stock-detail view. A SHAP section above it shows each model's global SHAP summary, its year-to-year stability and its agreement with the surrogate (Table 4.7). The tab closes with a caution that the reasons describe how the model ranked a stock, not why its price moved afterwards.

The first tab also opens with the system status the IR placed on the home page: the latest decision and data date, the current market weather, the confidence state and whether the model checks passed. With these tabs, FR8 and FR9 are met, and the dashboard covers every view promised in the IR: the ranked list with its reliability state, stock explanations, portfolios, validation, provenance, limitations and the disclaimer.

### 5.3.2 Monthly Data Update

The dashboard was first built to present results. A deployed ranking system must also take in each new month, and the user who does this is not the developer: it is an analyst or investor with LSEG access who does not know which fields, stocks or dates the model needs. The last tab, "Update the data", closes this gap. It runs the same code as the research pipeline through one module (`lab/fyp_update.py`), and it needs no command line.

![Dashboard tab "Update the data"](../figures/report/dashboard/tab11.png)

**Which months are needed.** The tab compares the newest month in the dashboard with today's date. A month-end is offered once its data are final, from the first United States working day after it. For example, 31 December 2026 is offered from 4 January 2027. At the time of writing the dashboard ended at 30 September 2026, so the tab listed 31 October and 30 November 2026 as waiting.

**One workbook for every missing month.** The tab writes one Excel workbook that covers all the waiting months. Its formulas request every input of the 38 features with the full lookback of the earliest month, and its README sheet lists the sheets in order with the last stock code each one should return. The user runs it at the LSEG terminal and saves it. If several months were missed, one session is still enough, because each workbook is complete in itself and does not depend on earlier files.

**Upload and scoring.** When the saved workbook is uploaded, the update runs without further input:

1. The workbook is read once, and the list of index members is brought up to date with the joiners and leavers it contains.
2. Each month is checked before it is scored (Table 5.14).
3. The 38 features are built for each month with the research code, and each month is scored with the January fit of its year. Months are scored oldest first, so the record has no gaps.
4. The picks, the explanations and the SHAP values are recomputed, and every tab shows the newest month.

| Check | Rule | If it fails |
|---|---|---|
| Right workbook | The file was generated by the tab and starts at the first missing month | Upload refused, with the reason |
| Workbook was run | The index sheet and the price, consensus and statement sheets can be read | Update stops; incomplete statement batches are listed and skipped |
| Data are final | The S&P 500 total-return index reaches within four days of each month-end | That month and later months are not scored |
| Prices complete | At least 90% of members have a price in the month's last week | That month and later months are not scored; between 90% and 99% only a warning is shown |
| Model exists | The decision's year has a January walk-forward fit | Shown as waiting for the yearly refit; never scored |

Table: Checks applied to an uploaded update workbook

A month that fails a check stops the update at that month, so a later month is never scored while an earlier one is missing. The parsed data stay on the user's computer, and no orders are sent from the dashboard; trading the new picks remains the separate step in Section 5.3.3.

**Limitation.** The models are refitted every January (Section 4.5.13). The refit itself is not yet part of the update, so months from January 2027 onward are shown as waiting and are not scored until it is added (Section 6.3).

### 5.3.3 Live Paper-Trading Deployment

The IR excluded paper trading from scope (Section 1.5.2). It was added late in the project as a deployment demonstration. It shows that the full system, from new data to orders, runs on months the model has never seen. This is something a backtest alone cannot show.

**Why no real-time data is needed.** The model makes one decision a month, at the month-end close, and all its inputs are month-end values. "Live" therefore means scoring the newest month-end, which the model has never seen. It does not mean reacting to prices second by second, which would not change a single pick.

**Pipeline.** Each month the pipeline runs these steps:

1. The update workbook from the dashboard (Section 5.3.2) is run at the LSEG terminal after the month ends. It requests the index changes since the last known membership and every input needed for the 38 features, with enough history for the longest lookback.
2. The upload in the dashboard, or the same engine from the command line (`tools/paper_trade.py score`), parses the workbook and updates the member list with the index changes. It then checks the new data against the old, so that a stock split, for example, shows up as a price discontinuity. Finally it builds the features with exactly the research code.
3. The pipeline scores every member with the five January-2026 models, averages their ranks, and selects the top-10 companies (one share class each) at 10% each.
4. `plan` compares the target portfolio with the account's current positions and produces the orders: sells first, then buys, with trades under $1 skipped.
5. `submit` sends the orders to an Alpaca paper-trading account, a simulated account with no real money (Alpaca, 2026). The user runs this step personally. The code refuses any address other than the paper-trading one, and the API keys are kept in a local file that is never committed.
6. `status` records the account value against SPY.

![Live paper-trading pipeline](../figures/report/diagram_live_paper_trading_pipeline.png)

[[USER: draft diagram. The briefing says AI-drawn diagrams score 0: open reports/fyp_final/figures/diagrams/live_paper_trading_pipeline.drawio in draw.io, adjust it in your own style, export a PNG and replace this figure.]]

Only stock symbols and order sizes are sent to the broker. The licensed data never leave the laptop.

**First live decision.** [[LIVE: Report the 30 November 2026 decision: the date the workbook was run; any index joiners or leavers; the ten picks (symbols and sectors); the date and time the orders were submitted; the fill prices; and the account value against SPY on the last date before submission. Insert screenshots of the picks file and the Alpaca dashboard.]]

This demonstration is not evidence of performance. One or two monthly decisions say nothing about skill, and the 92-month walk-forward test remains the evaluation. Its value is to show that the system can be operated as designed, and to start a genuinely out-of-sample record.

## 5.4 Summary

This chapter evaluated the system against rules fixed before the experiments.

- **RQ1:** the three IR ranking methods were statistically indistinguishable, and none ranked point-in-time S&P 500 members better than chance on rank IC. LambdaMART's lead on NDCG@10 was an artefact of the metric rewarding volatile stocks.
- **RQ2:** trend and volatility rules reduced drawdowns but did not improve risk-adjusted returns in a period dominated by fast V-shaped crashes.
- **RQ3:** the reliability indicators did not separate stronger from weaker months, and the apparent benefit of abstaining was no better than random.
- **Diagnostics:** the models' raw returns came from a high-beta tilt, not skill. After adjusting for beta, compounding and 64 trials, no strategy beat the index.
- **Explorations:** pre-registered risk controls made the model safer but could not create the missing skill.
- **Comparison with similar works:** the published evidence agrees that machine-learning gains are weakest among large stocks after costs.
- **Testing:** 70 passing unit tests and the reproduction checks verify the implementation.
- **Deployment:** the system is delivered as a plain-language dashboard that a user with LSEG access can update each month from one generated workbook, and a working paper-trading pipeline.

- **Confirmation:** a single run on the untouched 2006–2015 sample, which includes the 2008 crisis, repeated every negative conclusion. It confirmed no positive claim, and it showed that the regime rules help, though not significantly, when the sample contains a slow bear market.

Chapter 6 evaluates the project as a whole.
