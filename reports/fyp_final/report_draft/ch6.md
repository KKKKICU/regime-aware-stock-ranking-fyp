# CHAPTER 6: CONCLUSION

This chapter evaluates the project as a whole:

- **Section 6.1** critically evaluates what was achieved against each objective, the contribution of the project, and its strengths.
- **Section 6.2** discusses the limitations in detail.
- **Section 6.3** recommends future work, one recommendation for each limitation.

## 6.1 Critical Evaluation

### 6.1.1 Achievement of the Objectives

The project set out to develop and evaluate a regime-aware machine-learning system that ranks large United States stocks monthly, controls exposure with a transparent market rule and communicates the reliability of its recommendations. Table 6.1 evaluates each objective against its measurable criterion.

The distinction between an objective being achieved and a hypothesis being supported matters here. The objectives were to build and test. All four were achieved even though the hypotheses they tested were not supported.

| Objective | Criterion | Result | Achieved? |
|---|---|---|---|
| 1. Point-in-time dataset | ≥ 500 members at every decision; index reconstruction correlation ≥ 0.99; leakage test passes | 501–506 members at all 130 decisions; correlation 0.998; future-corruption test passes | Achieved, beyond the IR plan (point-in-time instead of survivor) |
| 2. Ranking comparison (RQ1) | Paired NDCG@10 and rank IC differences, Newey-West t ≥ 2 | Comparison completed over 92 months; methods not distinguishable; no method better than chance | Achieved; hypothesis that machine learning ranks better not supported |
| 3. Regime exposure (RQ2) | ΔSharpe, ΔSortino and Δ drawdown all improve; ΔSharpe interval excludes 0 | All six combinations "no improvement"; drawdowns smaller by 3.6–8.3 points | Achieved; hypothesis not supported in the development sample; in 2006–2015, including 2008, a directional but not significant improvement |
| 4. Reliability and delivery (RQ3) | Composite t ≥ 2 and interval excluding 0; dashboard; deployment | Indicators not informative; dashboard with global and per-pick explanations (surrogate and SHAP) and a monthly-picks view; paper-trading pipeline delivered | Achieved; hypothesis that the indicators identify reliable months not supported |

Table: Achievement of the objectives

**Objective 1** was achieved beyond the IR's plan:

- the dataset is point-in-time rather than survivor-only;
- it includes fundamental and analyst information with documented publication timing;
- its correctness is supported by an independent check (the index reconstruction) and by automated tests rather than by assertion.

**Objectives 2 and 3** were achieved as designed. The answers to RQ1 and RQ2 are negative, but they are clear, they were reached under rules fixed in advance, and the diagnostics explain them.

**Objective 4** was achieved:

- the reliability indicators were built and tested;
- the dashboard presents every result in plain language, explains which features each model relies on and why each stock was picked, and shows the current month's ranked picks with their reliability state, data date and model version;
- the paper-trading pipeline turns new data into orders.

The explanation and monthly-picks views were the last parts built, after the other results were final. They follow the IR's commitment, but their value is limited by the RQ1 finding: an explanation of why a stock ranked tenth describes the model's behaviour, not a source of skill. The dashboard says so next to every explanation.

### 6.1.2 Contribution

The research gap identified in Chapter 2 was not the absence of an algorithm. It was the absence of an integrated, honest test, on point-in-time large-capitalization stocks and after costs, of whether machine-learning ranking, regime exposure and reliability indicators each add value. The project contributes such a test, and three findings that are useful beyond it.

1. **A ranking metric that rewards risk.** NDCG with exponential gain favours volatile stocks. In this project, choosing the highest-beta stocks scored higher on NDCG@10 than any model. Learning-to-rank studies in finance often report NDCG as their main metric, so this is a practical warning: NDCG should always be read alongside rank correlation and risk-adjusted portfolio results.
2. **Agreement is not reliability.** The natural assumption that a recommendation is more reliable when several models agree was not supported. If anything, agreement went with worse outcomes, plausibly because it marks a shared bet on one factor. Any system that presents model consensus as confidence should test this rather than assume it.
3. **Where the models' returns came from.** The diagnostics showed that the machine-learning portfolios' apparent outperformance in raw returns came from market beta, not selection skill. An investor shown only the growth chart in Figure 5.6 would have concluded that the ensemble beat the index. The CAPM attribution, the volatility drag and the deflated Sharpe ratio together show why that conclusion would be wrong.

For the target user, the contribution is a tool that answers the question a stock screener cannot: would this approach have worked, honestly tested? For the large-cap monthly setting examined, the answer is no. A system that says so, rather than presenting a confident ranking every month, protects its user from acting on noise. For the wider community, the reusable point-in-time pipeline, its leakage tests and its pre-registration practice support Sustainable Development Goal 9 (Target 9.5) by strengthening the research capability that others can build on.

### 6.1.3 Strengths

The main strength of the project is the credibility of its evidence, which rests on controls that are often missing from student and published backtests alike:

- **Point-in-time universe:** includes 104 companies from the December 2015 index that later left it, with their final returns.
- **Publication timing:** every fundamental and analyst input is used only after its publication, and this is verified by an automated test that corrupts future data.
- **Pre-registration:** every experiment's success criteria were written and committed before it ran, and the original results were kept whenever later amendments were made.
- **Variant counting:** all 64 variants are counted, and the deflated Sharpe ratio adjusts the best result for that count.
- **Fair comparisons:** every strategy is compared with both the index and an equal-weighted control, after costs, with sub-period and cost sensitivity.
- **Explained results:** the CAPM attribution, volatility drag and deflated Sharpe ratio explain why the results came out as they did.
- **A deployed system:** the evaluated system is the system deployed, as verified by reproducing the stored scores to 4 × 10⁻¹⁶.

A further strength is that the project changed course when the evidence required it. When the IR's data turned out to support only a survivor sample, the project moved to a better source instead of proceeding with a known bias. When the first LSEG run found the analyst fiscal-year roll, the feature was corrected and both versions were reported. When Elastic Net degenerated, the pre-registered substitute was used and the degeneration was reported as a finding.

On reflection, one decision cost time. About six weeks in October and November 2026 went into building audit and provenance tooling around the original data source before it was replaced. Those checks were what exposed the source's weakness, so the effort was not wasted, but the switch to LSEG would ideally have happened earlier.

## 6.2 Limitation

**1. A short test period with one kind of market.** The development test covers 92 months, 2019 to 2026, a period dominated by a strongly rising market interrupted by fast, V-shaped crashes. With about eight years of monthly data, the standard error of a Sharpe ratio is about 0.37, larger than most differences between strategies. The smallest excess return that the tests could reliably detect is roughly 8–10% a year. A real but modest edge, say 2% a year, could not be distinguished from zero. The 2006–2015 confirmation sample adds one slow, prolonged bear market (2008), in which the regime rules did help, but a single such episode is too little to estimate how much protection they give.

**2. Data construction.** Two details of the data construction introduce small imprecisions:

- total returns are rebuilt from split-adjusted prices and dividend records rather than taken from a vendor total-return series;
- in 59 of 65,443 stock-months, a same-day tie between two financial statements was broken by sort order, so a few fundamental features are one quarter stale.

The index reconstruction (correlation 0.998) shows that the combined effect is small, but it is not zero.

**3. Large stocks only.** The universe is restricted to S&P 500 members. These are the most heavily analysed and efficiently priced stocks in the world, which is precisely where the literature finds machine-learning gains weakest. The negative result should not be generalized to small stocks, other countries or other asset classes.

**4. Multiple testing.** Even with pre-registration, 64 variants were tried across the project, including 25 in earlier development stages on data later replaced. This lowers the power of any single test, and it means that even the best result would need a very high t-statistic to count as a discovery.

**5. A limited model search.** The models used fixed default settings, a one-month horizon and a squared-error or NDCG objective. Tuning was tested and did not help, but the search was deliberately small. Larger networks, other objectives (for example, one that penalizes beta) and longer horizons were not explored.

**6. A short live record and a manual refit.** The paper-trading demonstration covers only one or two monthly decisions before the submission deadline. It shows that the system works end to end, but provides no evidence about performance. The monthly update still needs a person at an LSEG terminal, and the yearly January refit is not yet part of it, so months from January 2027 cannot be scored until the refit is added.

**7. Licensed data.** The LSEG data cannot be redistributed, so others cannot reproduce the exact results without their own LSEG access, even though all the code is available.

**8. Approximate explanations, not tested with users.** The ensemble's per-pick explanations come from a linear surrogate. It captures 68–92% of each month's ranking, so part of every explanation is approximate, and features that move together, such as the two volatility measures, can share or offset credit in ways that are hard to read. Exact SHAP values exist for four of the five models, but they agree only moderately with the surrogate for the tree models (median Spearman 0.56–0.57) and weakly for LambdaMART (0.36), and LambdaMART's explanations change considerably between refit years. The explanations were also not evaluated with representative users, so it is not known whether they help an investor make better decisions or simply increase trust.

## 6.3 Recommendation

Each recommendation below addresses the limitation with the same number.

**1. Extend the evaluation in time:**

- extend the confirmation further back, for example to 2000–2002, to add a second slow bear market and test whether the regime rules' benefit in 2008 recurs;
- keep the paper-trading pipeline running monthly;
- treat each new month as genuinely out of sample, refitting in January as designed.

A live record of several years would be the strongest evidence the system can produce.

**2. Tighten data construction:**

- validate the rebuilt total returns against a vendor total-return series stock by stock;
- make the newer-statement-wins tie rule the default in the research pipeline;
- rerun the panel and report any differences.

**3. Test where the literature finds predictability.** Apply the same framework to mid- and small-capitalization stocks, for example the S&P 400 and 600 or the Russell 2000. Machine-learning gains have been documented there (Gu et al., 2020; Avramov et al., 2023). The point-in-time and leakage controls built here transfer directly.

**4. Commit to one strategy for the next period.** Rather than adding variants, pre-register a single strategy and its success criterion for the next two or three years and evaluate it once. This turns the multiple-testing problem into a single confirmatory test.

**5. Change the learning problem rather than the model.** The diagnostics show that the models learned beta. Two kinds of change would address this directly:

- **training objectives:** train on beta-adjusted or sector-neutral returns, or use a loss that penalizes the portfolio's volatility;
- **horizons:** test longer horizons such as 3 or 12 months, where fundamental and analyst signals are better documented and trading costs are lower (Blitz et al., 2023).

**6. Complete the update cycle.** The dashboard already generates the monthly workbook and scores it on upload (Section 5.3.2). The next steps are to add the January refit to the same tab, with its own pre-registered checks and a logged model version, so that the system continues into 2027; to replace the terminal session with LSEG's data API where the licence allows; and to add monitoring that alerts when live features drift away from their training distribution.

**7. Provide an open-data version.** Rebuild the pipeline on data that other researchers can access, such as CRSP and Compustat through WRDS, so that the results can be reproduced independently. Publish the code alongside it.

**8. Exact attributions and a user evaluation.** Extend SHAP to the MLP (a sampling approximation) and find a principled way to combine the five models' SHAP values through the rank average, so that the ensemble's explanations no longer rely on a surrogate (Lundberg & Lee, 2017). Propagating Shapley values through each step of a series of models, as Chen et al. (2022) do, is one starting point. Then evaluate the explanations with a small group of representative users: whether they understand a pick's reasons, and whether the explanations change their trust in a way the evidence supports, as the explainability literature recommends (Weber et al., 2024).

## 6.4 Concluding Remarks

This project asked whether machine learning can help a self-directed investor rank S&P 500 stocks each month, whether a simple market rule can make the resulting portfolio safer, and whether the system can tell when its own advice is weak. Built on point-in-time data and tested under rules fixed in advance, the answer for 2019 to 2026 was no on all three counts: no model ranked better than chance, the exposure rules reduced drawdowns without improving risk-adjusted returns, and the reliability indicators carried no information. The diagnostics showed that the models' raw gains came from taking more market risk. Holding the index, or less of it, was more efficient than any stock-selection approach tried. A single run on the untouched decade 2006–2015, which includes the 2008 crisis, reached the same conclusions. The only difference was that the market rules helped, though not significantly, when the sample contained a slow decline.

The value of the project lies in how that answer was reached. A system that would have looked successful on a growth chart was shown, by careful testing, to have no skill, and it was designed to say "no strong recommendation" rather than offer false confidence. The framework, the data pipeline and the deployed system are ready for the tests that could change the answer: a longer history, different stocks and a different learning objective.
