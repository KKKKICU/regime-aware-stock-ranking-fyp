# CHAPTER 5: RESULTS AND DISCUSSIONS

## 5.1 Introduction

This chapter reports the results of the CRISP-DM evaluation and deployment phases. Every result is judged against the decision rules fixed in Chapter 3 (Section 3.4) before the experiments were run.

- **Section 5.2** evaluates the models:
  - the ranking comparison (RQ1);
  - regime exposure (RQ2);
  - reliability indicators (RQ3);
  - diagnostics explaining the results;
  - pre-registered explorations aimed at reducing risk;
  - the confirmation on the untouched 2006–2015 sample;
  - a comparison with similar published work;
  - the testing and verification evidence.
- **Section 5.3** describes the deployed dashboard and the paper-trading pipeline.

All results are out of sample. They cover the 92 test months from January 2019 to August 2026, after 10 basis points of transaction costs, unless stated otherwise. The S&P 500 Total Return index (S&P 500 TR) is the primary benchmark. Over the test period it grew at 16.3% a year, with 17.0% volatility, a Sharpe ratio of 0.82 (excess over Treasury bills) and a worst drawdown of −23.8%. An equal-weighted portfolio of all members, the second control, grew at 12.4% a year with a Sharpe ratio of 0.58. Sharpe ratios in this chapter are computed on returns in excess of 3-month Treasury bills.

## 5.2 Model Evaluations and Discussions

### 5.2.1 RQ1: Ranking Comparison

#### Evaluation of each model

Table 5.1 reports the ranking metrics and top-10 portfolio results for every method:

- **Ranking metrics:** NDCG@10, the rank information coefficient (IC) with its Newey-West t-statistic, and the top-10 hit rate.
- **Portfolio results:** the compound annual growth rate (CAGR), the Sharpe ratio and the CAGR difference with the S&P 500 TR, for the top-10 portfolio with one share class per company.

A random selection of ten stocks, simulated 20 times, gives the reference for NDCG@10 (0.346 ± 0.013) and for the hit rate (0.470). Random selection has an expected rank IC of zero.

| Model | NDCG@10 | Rank IC (t) | Top-10 hit rate | Top-10 CAGR | Top-10 Sharpe | CAGR vs index |
|---|---:|---:|---:|---:|---:|---:|
| Random (20 draws) | 0.346 | 0 | 0.470 | — | — | — |
| MOMRISK (IR heuristic) | 0.318 | −0.004 (−0.17) | 0.451 | 5.9% | 0.28 | −10.5% |
| Elastic Net (IR) | — | degenerate | — | — | — | — |
| Ridge (Elastic Net substitute) | 0.358 | +0.001 (0.08) | 0.474 | 6.8% | 0.30 | −9.5% |
| LambdaMART (IR) | 0.412 | +0.009 (0.52) | 0.496 | 15.8% | 0.50 | −0.5% |
| Random Forest | 0.379 | +0.005 (0.28) | 0.479 | 15.4% | 0.58 | −1.0% |
| XGBoost | 0.411 | −0.000 (−0.02) | 0.494 | 21.1% | 0.63 | +4.8% |
| MLP | 0.403 | +0.011 (0.75) | 0.505 | 21.6% | 0.65 | +5.3% |
| Ensemble (ENS-F2) | 0.401 | +0.005 (0.29) | 0.499 | 19.6% | 0.62 | +3.2% |
| Momentum 12-1 (reference) | 0.435 | +0.004 (0.22) | 0.510 | 23.9% | 0.76 | +7.6% |
| S&P 500 TR | — | — | — | 16.3% | 0.82 | — |
| Equal-weight members | — | — | — | 12.4% | 0.58 | −3.9% |

Table: RQ1 ranking and top-10 portfolio results, January 2019 – August 2026, net of 10 basis points

**Elastic Net.** Elastic Net, the IR's linear comparator, shrank every coefficient to zero in all eight training years (Section 4.5.3). It produced a constant prediction and therefore no ranking, so it has no metrics in the table. As pre-registered, Ridge takes its place in the comparison. That the strongest-regularized linear model chose to predict nothing is itself informative: in a linear form, no combination of the 38 features carried a signal strong enough to survive cross-validation.

**Momentum-risk heuristic.** MOMRISK had the lowest NDCG (0.318, below random) and a rank IC indistinguishable from zero. Its top-10 portfolio grew at only 5.9% a year. As the diagnostics show (Section 5.2.4), its main characteristic was low risk: penalizing volatility selected stocks with a beta of 0.59, which lagged badly in a strongly rising market.

**Ridge.** Ridge also ranked at chance level (IC +0.001). Its portfolio grew at 6.8% a year.

**LambdaMART.** LambdaMART had the highest NDCG of the three IR methods (0.412) and a positive but statistically insignificant IC (+0.009, t = 0.52). Its top-10 portfolio grew at 15.8% a year, close to the index, but with very high volatility (41%) and a worst drawdown of −56%.

**Extension models.** The tree, neural and ensemble models all had rank ICs between −0.000 and +0.011, with no t-statistic above 0.75. Their top-10 portfolios earned more than the index in CAGR terms (+3% to +5% a year), but with roughly twice the index's volatility, so their Sharpe ratios (0.58 to 0.65) remained below the index's 0.82.

**Momentum reference.** The simple 12-month momentum reference produced the best portfolio (23.9% a year, Sharpe 0.76), but still with a lower Sharpe ratio than the index.

#### Pre-registered comparisons

Table 5.2 shows the three paired comparisons between the IR methods that the protocol specified.

| Comparison | NDCG@10 difference (t) | Rank IC difference (t) | Verdict |
|---|---:|---:|---|
| LambdaMART − MOMRISK | +0.094 (2.59) | +0.013 (0.35) | Not distinguishable |
| LambdaMART − Ridge | +0.054 (2.25) | +0.008 (0.50) | Not distinguishable |
| Ridge − MOMRISK | +0.040 (1.48) | +0.005 (0.17) | Not distinguishable |

Table: RQ1 pre-registered paired comparisons (Newey-West t, 3 lags)

LambdaMART leads on NDCG@10 with t-statistics above 2, but it does not lead on rank IC. Under the pre-registered rule, which requires both metrics to agree, none of the three methods can be said to rank better than another.

#### Why NDCG and rank IC disagree

The disagreement between the two metrics is the most important methodological finding of RQ1. NDCG@10 uses the gain 2^grade − 1, so a stock in the top return quintile (grade 4) contributes 15 points, against 7 for grade 3. The metric therefore rewards placing extreme winners at the top. Volatile stocks produce more extreme winners, and more extreme losers. A model that simply prefers volatile stocks will place more top-quintile stocks in its top ten and score well on NDCG, even if it has no skill at telling good stocks from bad ones.

The data confirm this:

- Simply choosing the ten highest-beta stocks each month gives an NDCG@10 of 0.444, and choosing the ten most volatile gives 0.427. Both are higher than every model.
- Choosing the ten least volatile stocks gives 0.303.
- Figure 5.1 plots each model's NDCG@10 against the average correlation of its scores with volatility. The relationship is strong (r = 0.60):
  - LambdaMART's scores correlate +0.58 with volatility;
  - MOMRISK's correlate −0.57.
- Rank IC, which weights every position equally, shows no such pattern.

![NDCG@10 and rank IC against each model's volatility tilt](../figures/report/fig5_02_rq1_ndcg_rewards_volatility.png)

Much of the NDCG gap between LambdaMART and MOMRISK therefore reflects their opposite volatility tilts rather than ranking skill. Had the evaluation relied on NDCG alone, as many learning-to-rank studies do, it would have concluded that LambdaMART wins. Requiring agreement with rank IC, a rule fixed before the results were seen, prevented this false conclusion.

#### Consistency over time

Figure 5.2 shows the mean rank IC of the three IR methods in each test year. No method has a consistent sign:

- MOMRISK was positive in 2019 and 2022–2024 but negative in the other years.
- LambdaMART was strongly positive in 2020 and 2025–2026 but negative in 2021, 2022 and 2024.

The yearly values range between about −0.05 and +0.06. This pattern is what noise around zero looks like, not a signal that has decayed.

![Mean monthly rank IC of the three IR rankers by test year](../figures/report/fig5_01_rq1_rank_ic_by_year.png)

#### Robustness

- **Top-5 portfolios.** The top-5 portfolios gave the same picture. No top-5 portfolio had a higher Sharpe ratio than the index, and the MLP had the highest top-5 Sharpe ratio, 0.76 on raw returns.
- **Fiscal-year-roll correction.** Correcting the analyst fiscal-year roll (feature set F2 compared with the uncorrected F) raised the rank IC by an average of 0.003 across the five models (t ≈ 1). The fix was necessary for correctness, but it did not change the conclusion.

#### Answer to RQ1

The three IR methods (the momentum-risk heuristic, Elastic Net, which was degenerate and replaced by Ridge, and LambdaMART) are statistically indistinguishable in out-of-sample monthly ranking of point-in-time S&P 500 members. None ranks better than chance on rank IC. The extension models do not change this. LambdaMART's apparent advantage on NDCG@10 is largely an artefact of the metric rewarding volatile stocks.

### 5.2.2 RQ2: Regime-Controlled Exposure

#### Evaluation

The two exposure rules (R1, the 10-month trend rule, and R2, the 16% volatility target; Section 4.5.11) were applied to three base portfolios and compared with the same portfolios fully invested. Table 5.3 reports the results.

| Base | Exposure | CAGR | Volatility | Sharpe | Sortino | Max drawdown |
|---|---|---:|---:|---:|---:|---:|
| S&P 500 TR | Fully invested | 16.3% | 17.0% | 0.82 | 1.28 | −23.8% |
| | R1 | 13.2% | 13.1% | 0.81 | 1.27 | −20.2% |
| | R2 | 13.0% | 13.8% | 0.77 | 1.16 | −19.9% |
| MOMRISK top-10 | Fully invested | 5.9% | 14.4% | 0.28 | 0.40 | −25.4% |
| | R1 | 4.8% | 11.6% | 0.22 | 0.32 | −17.3% |
| | R2 | 4.6% | 12.6% | 0.20 | 0.29 | −21.9% |
| LambdaMART top-10 | Fully invested | 15.8% | 41.0% | 0.50 | 0.82 | −56.4% |
| | R1 | 12.3% | 32.2% | 0.43 | 0.72 | −48.1% |
| | R2 | 11.1% | 33.4% | 0.40 | 0.63 | −48.1% |

Table: RQ2 regime exposure results, January 2019 – August 2026

Table 5.4 applies the pre-registered decision rule.

| Base | Rule | ΔSharpe [90% CI] | ΔSortino | Δ max drawdown (points) | Verdict |
|---|---|---|---:|---:|---|
| S&P 500 TR | R1 | −0.01 [−0.22, +0.18] | −0.00 | +3.6 | No improvement |
| S&P 500 TR | R2 | −0.05 [−0.25, +0.11] | −0.12 | +3.9 | No improvement |
| MOMRISK top-10 | R1 | −0.05 [−0.21, +0.09] | −0.08 | +8.1 | No improvement |
| MOMRISK top-10 | R2 | −0.08 [−0.24, +0.05] | −0.11 | +3.6 | No improvement |
| LambdaMART top-10 | R1 | −0.07 [−0.26, +0.07] | −0.10 | +8.3 | No improvement |
| LambdaMART top-10 | R2 | −0.10 [−0.27, +0.03] | −0.20 | +8.3 | No improvement |

Table: RQ2 decision-rule results (block bootstrap, 6-month blocks, 5,000 draws)

All six rule–base combinations are classified as "no improvement":

- **Drawdowns:** in every case the maximum drawdown was smaller, by 3.6 to 8.3 percentage points. Even here the bootstrap intervals include zero.
- **Volatility:** fell in every case.
- **Risk-adjusted return:** the Sharpe and Sortino ratios fell slightly, because the return given up by holding cash was at least as large as the risk removed.

#### What happened in the flagged months

Figure 5.3 shows the S&P 500 TR's drawdown with and without R1, and R1's equity exposure month by month.

![Drawdown of the S&P 500 TR with and without the R1 trend rule, and R1's equity exposure](../figures/report/fig5_04_rq2_regime_exposure.png)

The rule did what it was designed to do. Months in which the index was below its 10-month average were genuinely riskier: the next month's volatility was 8.2%, against 3.7% in other months. But those months were also followed by the strongest rebounds, with a mean return of +3.0% against +1.0%. By holding half in cash during these months, R1 avoided some of the losses and also missed much of the recovery.

The two main episodes show this:

- **COVID-19 crash (2020):** R1 reduced the drawdown from −24% to −14%, because it moved to 50% exposure after the first fall.
- **2022–2023 bear market:** the market moved above and below its average several times. R1 was repeatedly whipsawed, selling after falls and buying back after rises.

Alternative cost assumptions (5 and 25 basis points) do not change any verdict.

#### Discussion

The result depends on the type of crisis in the sample. Between 2019 and 2026 the market suffered only fast, V-shaped crashes followed by quick recoveries. Trend and volatility rules help most in slow, prolonged declines, such as 2000–2002 and 2008, where they leave the market early and stay out for long enough to avoid most of the fall (Faber, 2007; Harvey et al., 2018). An earlier stage of this project, using a longer daily sample from 2008 to 2026, found that a volatility target did beat buy-and-hold (Sharpe 0.64 against 0.55). That sample included the slow 2008 decline. The untouched 2006–2015 confirmation sample, which also contains 2008, is therefore the decisive test for the stock-portfolio versions of the rules (Section 5.2.6).

#### Answer to RQ2

In the 2019–2026 development sample, regime-dependent equity exposure reduced volatility and drawdowns but did not improve risk-adjusted returns compared with the same portfolios fully invested. None of the six combinations met the pre-registered criterion for improvement.

### 5.2.3 RQ3: Recommendation Reliability

#### Evaluation

The four reliability indicators (agreement, margin, stability and data quality; Section 4.5.12) and their composite were computed for the ensemble's top-10 in each month. After the 24-month burn-in, the 67 evaluation months from February 2021 to August 2026 were classified as:

- normal (16 months);
- cautious (29 months);
- no strong recommendation (22 months).

Table 5.5 reports the four pre-registered tests.

| Test | Result | Criterion met? |
|---|---|---|
| 1. Spearman correlation of composite with next-month excess over S&P 500 TR | ρ = −0.03, Newey-West t = −0.24 | No (requires t ≥ 2) |
| 2. Coverage against performance: mean excess when acting only above each threshold | All months −0.3%/month; normal or cautious −0.2%/month; normal only −0.4%/month | No monotone improvement |
| 3. Mean excess, normal minus other months | −0.16%/month, 90% CI [−2.0%, +2.1%] | No (interval includes 0) |
| 4. Abstention: hold the index in the 22 "no strong recommendation" months | Sharpe 0.33 → 0.40; max drawdown −32% → −26%. Random 22-month abstention: median Sharpe 0.37, and 41% of random draws ≥ 0.40 | Gain no better than random |

Table: RQ3 pre-registered tests of reliability, February 2021 – August 2026

Figure 5.4 shows the ensemble's next-month excess return over the index in each month, grouped by reliability state. The three groups overlap almost completely, with means of −0.4%, −0.1% and −0.4% a month.

![Next-month excess return of the ensemble top-10 by reliability state](../figures/report/fig5_06_rq3_reliability_states.png)

The abstention policy did improve the portfolio's Sharpe ratio, from 0.33 to 0.40, and reduced its drawdown. At first sight this looks like evidence that the indicators work. The random-abstention control shows otherwise:

- **The control:** abstaining in any 22 randomly chosen months improves the Sharpe ratio to 0.37 on average, and 41% of random choices do at least as well as the indicator-based policy.
- **The reason:** the ensemble underperformed the index over this period. Replacing any of its months with the index tends to help, whichever months are replaced.

The improvement is therefore mechanical, not a sign that the indicators identified the weak months.

#### Recorded but not claimed

Among the 15 individual indicator–outcome correlations, model agreement correlated negatively with the following month's rank IC (ρ = −0.27, t = −2.4) and with excess return over the equal-weighted members (ρ = −0.22, t = −2.7). In other words, the system did worse when its models agreed most.

These are 2 of 15 correlations, and their sign was not predicted in advance, so they are recorded as a hypothesis rather than a finding. A plausible interpretation is that agreement marks months in which all models make the same concentrated bet on a single factor, for example high beta. When that bet fails, every model fails together.

#### Answer to RQ3

The indicators do not distinguish stable from fragile months. The underlying ranking has no detectable skill (RQ1), so the reliability layer has no skill to detect. Under these conditions the honest output of the system in every month is "no strong recommendation". The system is designed to report this rather than present a ranking as more reliable than the evidence supports.
