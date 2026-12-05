# Final experimental insights — 2026-10-17

All results are **exploratory**, not untouched confirmation. Values are decimal fractions; costs10bps unless stated. Missing ledgers never become full-period returns. New matched variants use the original complete-feature PIT cross-section; frozen B retains its separately registered availability policy. Prices are LSEG PriceClose plus reviewed event terms, not certified total returns.

**58/80 registered entries have complete matched-period portfolios;22 remain blocked.** New candidates and frozen controls are explicitly distinguished.

## Highest-return exploratory candidates (not a deployment selection)

| market | name | status | terminal_wealth | cagr | annual_vol | max_drawdown | beta | total_cost | sum_gross_turnover | rank_ic | ndcg10 | average_top10_persistence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ndx | multi_momentum | COMPLETE | 1.80993 | 0.34452 | 0.30456 | -0.32523 | 1.1642 | 0.02819 | 23.87468 | 0.03728 | 0.5554 | 5.04348 |
| ndx | mom_highbeta | COMPLETE | 1.78794 | 0.33634 | 0.41176 | -0.40338 | 1.73261 | 0.0126 | 11.26864 | 0.04142 | 0.55567 | 8.08696 |
| ndx | momentum_rank_gap5 | COMPLETE | 1.67674 | 0.2942 | 0.36118 | -0.34248 | 1.46179 | 0.01274 | 10.83009 | 0.02441 | 0.54283 | 8.17391 |
| ndx | beta126_high | COMPLETE | 1.66667 | 0.29032 | 0.41092 | -0.39275 | 1.78679 | 0.01241 | 10.61053 | 0.03981 | 0.50924 | 8.30435 |
| ndx | mom12_1_high | COMPLETE | 1.61136 | 0.26877 | 0.36043 | -0.36839 | 1.46232 | 0.01571 | 13.32705 | 0.02441 | 0.54283 | 7.6087 |
| ndx | momentum_matched | COMPLETE | 1.61136 | 0.26877 | 0.36043 | -0.36839 | 1.46232 | 0.01571 | 13.32705 | 0.02441 | 0.54283 | 7.6087 |
| ndx | mom1_high | COMPLETE | 1.5955 | 0.26252 | 0.23897 | -0.19802 | 0.83535 | 0.04773 | 40.18948 | 0.05541 | 0.52105 | 1.47826 |
| ndx | vol63_high | COMPLETE | 1.48585 | 0.21846 | 0.37446 | -0.41847 | 1.57147 | 0.01913 | 16.93677 | 0.02616 | 0.51795 | 6.91304 |

## Low-return counterexamples

| market | name | status | terminal_wealth | cagr | annual_vol | max_drawdown | beta | total_cost | sum_gross_turnover | rank_ic | ndcg10 | average_top10_persistence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ndx | mom_vol_down | COMPLETE | 0.78928 | -0.11137 | 0.22879 | -0.30761 | 0.88989 | 0.0347 | 37.81427 | -0.05365 | 0.45967 | 2.13043 |
| ndx | momentum | COMPLETE | 0.91611 | -0.04278 | 0.31491 | -0.41858 | 1.2739 | 0.03362 | 35.60605 | -0.01495 | 0.45763 | 2.65217 |
| ndx | c4 | COMPLETE | 0.95769 | -0.02134 | 0.22011 | -0.23452 | 0.87648 | 0.03199 | 31.60736 | -0.02034 | 0.45203 | 3.43478 |
| ndx | availability_B | COMPLETE | 0.98788 | -0.00607 | 0.25722 | -0.30862 | 1.00148 | 0.03121 | 32.99433 | -0.0131 | 0.44735 | 3.17391 |
| ndx | state_features | COMPLETE | 0.9885 | -0.00576 | 0.23152 | -0.24333 | 0.95324 | 0.02667 | 26.29524 | -0.04158 | 0.46333 | 4.6087 |

## Supported implementation findings

Same accounting/eligibility framework successfully executes the registered matrix, preserving every frozen artifact. High/low pairs share cross-sections. Ranking, weighting and selection-buffer effects are separate. Completed accounting/prefix checks:320, maximum wealth error 7.549516567451064e-15.

## Suggestive findings

Family tables show historical differences in directions, combinations, model settings and portfolio rules. Read them with validation gaps, beta, drawdown, costs and concentration rather than CAGR alone. Rankings of candidates on this inspected period are exploratory.

## Inconclusive findings

No strategy is independently confirmed. Two annual validation folds and a repeatedly examined short final period cannot establish stable superiority or robust regimes. A trained configuration with better final wealth but worse earlier validation is not evidence that final-return selection is legitimate. S&P missing exits/entries prevent many complete comparisons.

## Limitations and fresh confirmation

PriceClose/share-unit adjustment uncertainty, missing labels, PIT transition ambiguities and undated identity/sector fields persist. Do not drop failed securities, fabricate proceeds, extend a successful prefix, or choose state thresholds from these outcomes. Any apparent winner requires precommitted future or independent data evaluation. No Streamlit changes or deployment were made.

### multi_momentum

Top5 positive-profit share 40.79%; net-gain share 56.52%; contributors NVDA.OQ;MU.OQ;AVGO.OQ;PLTR.OQ;STX.OQ. Benchmark-winning calendar months 60.0%; mean excess CI [-0.00553, 0.02585]. Mean overlap with momentum 5.08/10; selected beta 1.62.

### mom_highbeta

Top5 positive-profit share 49.93%; net-gain share 69.29%; contributors WBD.OQ;AVGO.OQ;NVDA.OQ;MU.OQ;STX.OQ. Benchmark-winning calendar months 56.0%; mean excess CI [-0.01417, 0.0357]. Mean overlap with momentum 7.17/10; selected beta 2.21.

### momentum_rank_gap5

Top5 positive-profit share 42.6%; net-gain share 63.3%; contributors MU.OQ;AVGO.OQ;PLTR.OQ;STX.OQ;APP.OQ. Benchmark-winning calendar months 44.0%; mean excess CI [-0.0094, 0.02145]. Mean overlap with momentum 9.29/10; selected beta 1.86.

### beta126_high

Top5 positive-profit share 63.52%; net-gain share 90.99%; contributors MU.OQ;TSLA.OQ;APP.OQ;NVDA.OQ;AMD.OQ. Benchmark-winning calendar months 48.0%; mean excess CI [-0.01385, 0.02998]. Mean overlap with momentum 4.5/10; selected beta 2.41.

### mom12_1_high

Top5 positive-profit share 41.32%; net-gain share 68.54%; contributors AVGO.OQ;MU.OQ;PLTR.OQ;STX.OQ;APP.OQ. Benchmark-winning calendar months 48.0%; mean excess CI [-0.00764, 0.01886]. Mean overlap with momentum 10.0/10; selected beta 1.87.

### momentum_matched

Top5 positive-profit share 41.32%; net-gain share 68.54%; contributors AVGO.OQ;MU.OQ;PLTR.OQ;STX.OQ;APP.OQ. Benchmark-winning calendar months 48.0%; mean excess CI [-0.00764, 0.01886]. 

### mom1_high

Top5 positive-profit share 32.95%; net-gain share 56.61%; contributors MU.OQ;INTC.OQ;APP.OQ;NVDA.OQ;GOOGL.OQ. Benchmark-winning calendar months 52.0%; mean excess CI [-0.01175, 0.0189]. Mean overlap with momentum 1.83/10; selected beta 1.39.

### vol63_high

Top5 positive-profit share 49.88%; net-gain share 98.29%; contributors TSLA.OQ;MU.OQ;PLTR.OQ;INTC.OQ;STX.OQ. Benchmark-winning calendar months 48.0%; mean excess CI [-0.00968, 0.01785]. Mean overlap with momentum 4.0/10; selected beta 1.99.


<!-- quantitative-synthesis -->
## Quantitative family findings

## Interpretation from the executed results

High beta has CAGR 29.03% (beta 1.79, volatility 41.09%, maximum drawdown -39.28%), versus low beta 7.05%. High mom12_1 26.88%, mom6 21.70% and mom1 26.25% exceed their respective low directions 10.43%, 2.73% and -0.35% on this period. High idiosyncratic volatility 18.17% versus low 0.81% also favors risk exposure historically. This is not a universal preference or proof of alpha. Low vol/downside/drawdown portfolios are blocked at AZN.N, so their missing full-period returns cannot be ranked against high variants. Earlier monthly IC and contributor diagnostics are needed alongside these short portfolio outcomes.
## Interpretation from the executed results

The multi-momentum composite returns 34.45% (beta 1.16, volatility 30.46%, maximum drawdown -32.52%), compared with original momentum 26.88%. Momentum/high-beta returns 33.63% (beta 1.73, volatility 41.18%, maximum drawdown -40.34%); high standalone beta returns 29.03%. These outcomes suggest distinct momentum-combination and risk-exposure mechanisms, not proven incremental skill. Momentum/low-idiosyncratic-risk returns only 0.96%; risk-adjusted momentum 17.53%. Four Nasdaq combinations are blocked by AZN.N, including the static low-vol comparator. The missing cases must not be silently excluded when describing the family.
## Interpretation from the executed results

All six fixed configurations complete. Their CAGR range is -2.13% to 6.19%, below original momentum 26.88% and the price benchmark 21.71%. Configuration c1 reproduces frozen A's 6.19% CAGR; it is a control match, not a new discovery. Validation selects c3 in both years and its final CAGR is 4.61%. c3 seed42 gives 4.61% versus seed7 10.10%; the seed was not selected by final return.

Training-minus-validation NDCG10 gaps range from 0.0482 to 0.2222. c3 validation Rank IC changes from 0.0186 to -0.0108. Two folds are insufficient to establish stability. Neither tuning nor the validation-only selector rescues the original strong-performance claim.
## Interpretation from the executed results

Momentum-only LambdaMART returns -4.28%; risk-only 3.53%; momentum+vol/downside -11.14%; momentum+beta/idiosyncratic risk 2.03%; all-eight 1.95%. There is no consistent improvement from dropping feature families. In particular, a learned momentum-only ranker need not reproduce transparent long-momentum ranking: it learns nonlinear signs/interactions from earlier labels. Poor results do not justify choosing another subset on this final sample.
## Interpretation from the executed results

Market-state features produce -0.58%, and adding the two fixed interactions produces -0.55%, compared with the matched unconditional c0 1.95%. These are feature extensions of c0, not changes to frozen A. The transparent conditional-weights variant is blocked by AZN.N, as is static mom/low-vol, so no full-period claim is possible for their relative return. Shared state variables provide one state observation per month, irrespective of the number of stocks. They are pooled exploratory fits, not credible independent regime models.

| period | state | value | distinct_months |
|---|---|---|---|
| earlier_matured | market_trend | negative | 23 |
| earlier_matured | market_trend | positive | 60 |
| earlier_matured | market_volstate | high | 38 |
| earlier_matured | market_volstate | low | 45 |
| earlier_matured | market_drawstate | deep | 70 |
| earlier_matured | market_drawstate | shallow | 13 |
| test | market_trend | negative | 3 |
| test | market_trend | positive | 21 |
| test | market_volstate | high | 7 |
| test | market_volstate | low | 17 |
| test | market_drawstate | deep | 24 |
## Paired implementation changes

momentum equal-weight CAGR 26.88%, turnover 13.33. inverse_vol: CAGR 17.98%, turnover 16.21, beta 1.31; minimum_variance: CAGR 9.63%, turnover 18.62, beta 1.12; buffer15: CAGR 19.22%, turnover 10.69, beta 1.45; rank_gap5: CAGR 29.42%, turnover 10.83, beta 1.46; 

frozen_A equal-weight CAGR 6.19%, turnover 35.69. inverse_vol: CAGR 10.57%, turnover 35.93, beta 1.01; minimum_variance: CAGR 15.85%, turnover 37.19, beta 0.94; buffer15: CAGR 3.84%, turnover 30.45, beta 1.18; rank_gap5: CAGR 7.29%, turnover 32.76, beta 1.13; 

These are changes to weights or holding retention from identical score streams, not model improvements. Dollar trading costs also depend on the size of the wealth path; compare gross/net paired returns to isolate the specified cost effect.

## Costs and turnover

Annualized gross-to-10bps return drag ranges from 0.06 to 2.56 percentage points. Selected comparisons:

| name | 0 | 5 | 10 | 25 | drag_0_to_10_pp | drag_0_to_25_pp |
|---|---|---|---|---|---|---|
| momentum_matched | 0.27724 | 0.273 | 0.26877 | 0.25618 | 0.8468 | 2.10636 |
| lambdamart | 0.08095 | 0.07136 | 0.06185 | 0.03385 | 1.9094 | 4.70995 |
| availability_B | 0.01045 | 0.00216 | -0.00607 | -0.03032 | 1.65116 | 4.07687 |
| multi_momentum | 0.36064 | 0.35256 | 0.34452 | 0.32068 | 1.61213 | 3.99641 |
| mom_highbeta | 0.34388 | 0.34011 | 0.33634 | 0.32512 | 0.75372 | 1.87624 |
| momentum_buffer15 | 0.19854 | 0.19535 | 0.19216 | 0.18266 | 0.6376 | 1.58762 |
| frozen_A_buffer15 | 0.05428 | 0.0463 | 0.03837 | 0.01497 | 1.59065 | 3.93143 |

## Contributors, periods and stability

Top-1/5/10 contribution tables use positive-profit and net-gain denominators separately. Shares of net gain can exceed 100% or become negative when the portfolio loses money; they are not portfolio weights.

### multi_momentum

beta 1.16, volatility 30.46%, maximum drawdown -32.52%. Top 1/5/10 positive-profit shares: 9.4%, 40.8%, 70.0%. Top five securities: NVDA.OQ;MU.OQ;AVGO.OQ;PLTR.OQ;STX.OQ. Benchmark win rate 60.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0055, 0.0258]. First/last 12 holding-period returns 22.14% / 48.19%; top five periods explain 82.9% of net gain. Largest profit periods (decision dates): 2025-12-31, 2025-08-29, 2025-04-30. Mean momentum overlap 5.08/10; mean score correlation with momentum 0.733. 

### momentum_rank_gap5

beta 1.46, volatility 36.12%, maximum drawdown -34.25%. Top 1/5/10 positive-profit shares: 9.6%, 42.6%, 74.3%. Top five securities: MU.OQ;AVGO.OQ;PLTR.OQ;STX.OQ;APP.OQ. Benchmark win rate 44.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0094, 0.0214]. First/last 12 holding-period returns 28.41% / 30.58%; top five periods explain 109.9% of net gain. Largest profit periods (decision dates): 2025-12-31, 2025-08-29, 2025-04-30. Mean momentum overlap 9.29/10; mean score correlation with momentum 1.000. 

### beta126_high

beta 1.79, volatility 41.09%, maximum drawdown -39.28%. Top 1/5/10 positive-profit shares: 24.7%, 63.5%, 86.9%. Top five securities: MU.OQ;TSLA.OQ;APP.OQ;NVDA.OQ;AMD.OQ. Benchmark win rate 48.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0139, 0.0300]. First/last 12 holding-period returns 9.64% / 52.01%; top five periods explain 128.5% of net gain. Largest profit periods (decision dates): 2025-08-29, 2025-09-30, 2025-04-30. Mean momentum overlap 4.50/10; mean score correlation with momentum 0.222. 

### momentum_matched

beta 1.46, volatility 36.04%, maximum drawdown -36.84%. Top 1/5/10 positive-profit shares: 9.5%, 41.3%, 70.6%. Top five securities: AVGO.OQ;MU.OQ;PLTR.OQ;STX.OQ;APP.OQ. Benchmark win rate 48.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0076, 0.0189]. 

### c3_seed7

beta 1.01, volatility 25.80%, maximum drawdown -25.89%. Top 1/5/10 positive-profit shares: 8.9%, 34.7%, 56.8%. Top five securities: ADI.OQ;MCHP.OQ;AAPL.OQ;MRVL.OQ;MU.OQ. Benchmark win rate 48.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0166, 0.0020]. First/last 12 holding-period returns 13.64% / 6.71%; top five periods explain 203.3% of net gain. Largest profit periods (decision dates): 2025-04-30, 2024-01-31, 2024-12-31. Mean momentum overlap 1.04/10; mean score correlation with momentum 0.275. 

### risk

beta 0.98, volatility 23.89%, maximum drawdown -33.15%. Top 1/5/10 positive-profit shares: 8.7%, 33.0%, 53.2%. Top five securities: AAPL.OQ;AMZN.OQ;APP.OQ;MAR.OQ;META.OQ. Benchmark win rate 48.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0255, 0.0011]. First/last 12 holding-period returns -1.59% / 8.92%; top five periods explain 381.6% of net gain. Largest profit periods (decision dates): 2025-04-30, 2024-01-31, 2025-10-31. Mean momentum overlap 0.62/10; mean score correlation with momentum 0.111. 

### state_interactions

beta 1.01, volatility 24.01%, maximum drawdown -24.04%. Top 1/5/10 positive-profit shares: 8.9%, 32.8%, 53.6%. Top five securities: AAPL.OQ;WBD.OQ;ADI.OQ;APP.OQ;MRVL.OQ. Benchmark win rate 28.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0252, -0.0066]. First/last 12 holding-period returns 9.17% / -9.40%; top five periods explain -3318.6% of net gain. Largest profit periods (decision dates): 2025-04-30, 2024-05-31, 2024-12-31. Mean momentum overlap 1.17/10; mean score correlation with momentum 0.325. 

### mom_highbeta

beta 1.73, volatility 41.18%, maximum drawdown -40.34%. Top 1/5/10 positive-profit shares: 12.9%, 49.9%, 78.8%. Top five securities: WBD.OQ;AVGO.OQ;NVDA.OQ;MU.OQ;STX.OQ. Benchmark win rate 56.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0142, 0.0357]. First/last 12 holding-period returns 11.45% / 60.43%; top five periods explain 117.2% of net gain. Largest profit periods (decision dates): 2025-08-29, 2025-12-31, 2025-04-30. Mean momentum overlap 7.17/10; mean score correlation with momentum 0.762. 

### mom1_high

beta 0.84, volatility 23.90%, maximum drawdown -19.80%. Top 1/5/10 positive-profit shares: 9.6%, 33.0%, 53.5%. Top five securities: MU.OQ;INTC.OQ;APP.OQ;NVDA.OQ;GOOGL.OQ. Benchmark win rate 52.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0118, 0.0189]. First/last 12 holding-period returns 16.87% / 36.52%; top five periods explain 114.7% of net gain. Largest profit periods (decision dates): 2025-08-29, 2025-12-31, 2025-04-30. Mean momentum overlap 1.83/10; mean score correlation with momentum 0.060. 

### lambdamart

beta 1.14, volatility 28.86%, maximum drawdown -36.07%. Top 1/5/10 positive-profit shares: 12.3%, 37.7%, 55.6%. Top five securities: WBD.OQ;AMAT.OQ;PDD.OQ;META.OQ;AMZN.OQ. Benchmark win rate 40.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0237, 0.0044]. 

### availability_B

beta 1.00, volatility 25.72%, maximum drawdown -30.86%. Top 1/5/10 positive-profit shares: 9.6%, 36.1%, 57.0%. Top five securities: ADI.OQ;PDD.OQ;AMAT.OQ;META.OQ;CEG.OQ. Benchmark win rate 36.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0273, -0.0054]. 

### mom_vol_down

beta 0.89, volatility 22.88%, maximum drawdown -30.76%. Top 1/5/10 positive-profit shares: 9.6%, 37.1%, 55.5%. Top five securities: PDD.OQ;MRVL.OQ;DASH.OQ;NFLX.OQ;PLTR.OQ. Benchmark win rate 8.0% of calendar bins; block-bootstrap mean monthly excess interval [-0.0377, -0.0141]. First/last 12 holding-period returns -0.25% / -20.87%; top five periods explain -101.1% of net gain. Largest profit periods (decision dates): 2024-12-31, 2025-08-29, 2024-08-30. Mean momentum overlap 2.08/10; mean score correlation with momentum 0.392. 

## Failures and unresolved evidence

| market | name | error | prefix_end | prefix_terminal_equity |
|---|---|---|---|---|
| ndx | vol63_low | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 0.9413665636734684 |
| ndx | downside63_low | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 1.0330673975363684 |
| ndx | drawdown252_low | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 1.101511876988781 |
| ndx | z_composite | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 1.135979038399696 |
| ndx | mom_lowvol | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 1.0531457516691376 |
| ndx | mom_lowdownside | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 1.1181670116566658 |
| ndx | mom_lowdrawdown | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 1.013306438907051 |
| sp500 | mom12_1_low | 2023-03-10 missing held/execution price: ['SIVB.OQ^C23'] | 2023-03-09 00:00:00 | 0.8107420533326378 |
| sp500 | mom6_low | 2023-03-13 missing held/execution price: ['SBNY.OQ^C23'] | 2023-03-10 00:00:00 | 0.783283382625663 |
| sp500 | mom1_low | 2023-05-01 missing held/execution price: ['FRC.N^E23'] | 2023-04-28 00:00:00 | 0.8351379877165355 |
| sp500 | vol63_high | 2023-03-10 missing held/execution price: ['SIVB.OQ^C23'] | 2023-03-09 00:00:00 | 0.8817061143770752 |
| sp500 | vol63_low | 2025-08-28 missing held/execution price: ['WBA.OQ^H25'] | 2025-08-27 00:00:00 | 1.2188232090589846 |
| sp500 | downside63_high | 2023-05-01 missing held/execution price: ['FRC.N^E23'] | 2023-04-28 00:00:00 | 0.7794502642658717 |
| sp500 | downside63_low | 2025-08-28 missing held/execution price: ['WBA.OQ^H25'] | 2025-08-27 00:00:00 | 1.1685453999739863 |
| sp500 | drawdown252_high | 2023-03-10 missing held/execution price: ['SIVB.OQ^C23'] | 2023-03-09 00:00:00 | 0.8588196042290244 |
| sp500 | beta126_high | 2023-03-13 missing held/execution price: ['SBNY.OQ^C23'] | 2023-03-10 00:00:00 | 0.8969630438404459 |
| sp500 | idio126_high | 2023-03-10 missing held/execution price: ['SIVB.OQ^C23'] | 2023-03-09 00:00:00 | 0.8571060699678876 |
| sp500 | mom_lowdrawdown | Missing successor price: SW.N at 2024-07-05 | 2024-07-03 00:00:00 | 1.2286760488417825 |
| sp500 | risk_adjusted_mom | 2023-06-09 missing held/execution price: ['BIIB.OQ'] | 2023-06-08 00:00:00 | 1.0243347197810104 |
| ndx | conditional_weights | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 1.093366016938513 |
| ndx | universe_matched | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 1.227823407689626 |
| ndx | heuristic_matched | Missing successor price: AZN.N at 2026-02-02 | 2026-01-30 00:00:00 | 1.128862623215576 |

Blocked full-period metrics remain missing. Verified prefix balances are actual last valid capital, not terminal estimates. S&P advanced ML/conditional/portfolio families were deliberately deferred, not silently declared completed.

## Next justified work

Resolve AZN.N successor execution evidence and the remaining S&P security evidence without inventing values; replay affected frozen schedules. Freeze a small mechanistically distinct set for genuinely fresh confirmation only after accounting/data requirements are met. Do not search further through this inspected Nasdaq interval to improve the conclusion. Preserve the weak model results and the full candidate registry.

## S&P secondary comparison

Twelve of 24 new S&P A/B entries complete. These use the separate February 2023–February 2026 period; never compare their returns directly with Nasdaq as matched replications. High momentum returns 30.78%, and momentum/high-beta 36.46%; the multi-momentum composite returns 21.72%. The fixed earlier comparator results are shown below as references outside the 80-entry matrix. S&P LambdaMART remains blocked; successful simple strategies do not resolve its exits.

| strategy | start | end | cagr | beta | max_drawdown |
|---|---|---|---|---|---|
| fixed | 2023-02-01 | 2026-02-02 | 0.01042 | 0.93006 | -0.29425 |
| adaptive | 2023-02-01 | 2026-02-02 | 0.02016 | 0.95164 | -0.27091 |
| momentum_matched | 2023-02-01 | 2026-02-02 | 0.30778 | 1.60711 | -0.33054 |
| heuristic_matched | 2023-02-01 | 2026-02-02 | 0.08497 | 0.622 | -0.13716 |
| benchmark | 2023-02-01 | 2026-02-02 | 0.19136 | 1.0 | -0.18902 |

The test has 3 negative-trend months and 7 high-volatility months. All 24 test decisions are in the deep trailing-drawdown state, so no test contrast against shallow drawdown is identifiable. Large returns after negative trend can reflect rebounds in three observations, not reliable regime prediction. Earlier matured history has 83 distinct months; one boundary month is excluded by label maturity.

