# Frozen LambdaMART PIT replay

S&P intended period 2023-02-01–2026-02-02 remains incomplete at SBNY on 2023-03-13. Nasdaq 2024-02-01–2026-02-02 completes (502 sessions). These are PriceClose/event-accounting results, not certified total returns.

| market | strategy | terminal_wealth | cagr | annual_vol | max_drawdown | sum_gross_turnover | total_cost | beta | tracking_error | information_ratio |
|---|---|---|---|---|---|---|---|---|---|---|
| sp500 | fixed | 1.03163 | 0.01042 | 0.20765 | -0.29425 | 15.62842 | 0.01624 | 0.93006 | 0.15506 | -1.00054 |
| sp500 | adaptive | 1.06178 | 0.02016 | 0.21089 | -0.27091 | 16.62309 | 0.01738 | 0.95164 | 0.15634 | -0.92634 |
| sp500 | momentum_matched | 2.23874 | 0.30778 | 0.31299 | -0.33054 | 25.96116 | 0.03478 | 1.60711 | 0.22104 | 0.59635 |
| sp500 | heuristic_matched | 1.27753 | 0.08497 | 0.14918 | -0.13716 | 42.91358 | 0.04573 | 0.622 | 0.12978 | -0.72395 |
| sp500 | allocation | 1.0439 | 0.01441 | 0.18355 | -0.1952 | 19.96859 | 0.01975 | 0.72937 | 0.15335 | -1.0163 |
| sp500 | exposure | 1.06322 | 0.02062 | 0.15198 | -0.23233 | 11.01291 | 0.01159 | 0.75037 | 0.10952 | -1.41574 |
| sp500 | benchmark | 1.69194 | 0.19136 | 0.14892 | -0.18902 | 0.999 | 0.001 | 1.0 | 0.0 | 0.0 |
| ndx | fixed | 1.18638 | 0.08902 | 0.25385 | -0.23696 | 17.22035 | 0.01608 | 1.01757 | 0.13717 | -0.74109 |
| ndx | adaptive | 1.17564 | 0.08409 | 0.26338 | -0.22192 | 16.32175 | 0.01531 | 1.05071 | 0.1443 | -0.71873 |
| ndx | lambdamart | 1.12781 | 0.06185 | 0.28862 | -0.36071 | 35.6893 | 0.03593 | 1.14178 | 0.16348 | -0.72183 |
| ndx | momentum_matched | 1.61136 | 0.26877 | 0.36043 | -0.36839 | 13.32705 | 0.01571 | 1.46232 | 0.21232 | 0.40079 |
| ndx | allocation | 0.97792 | -0.01108 | 0.22149 | -0.20988 | 20.1538 | 0.01924 | 0.7586 | 0.16205 | -1.2726 |
| ndx | exposure | 1.08474 | 0.04142 | 0.17326 | -0.19399 | 10.23686 | 0.00977 | 0.71945 | 0.10331 | -1.58556 |
| ndx | benchmark | 1.48246 | 0.21707 | 0.20994 | -0.22931 | 0.999 | 0.001 | 1.0 | 0.0 | 0.0 |

| market | experiment | months | rank_ic | ndcg10 |
|---|---|---|---|---|
| sp500 | A | 36 | 0.024158 | 0.476413 |
| sp500 | B | 36 | -0.013079 | 0.471099 |
| ndx | A | 24 | 0.006929 | 0.470878 |
| ndx | B | 24 | -0.013097 | 0.447351 |

Ranking metrics use observed matured labels, including months whose portfolio cannot be valued; they do not establish ledger completion. Top-10 hit rate was not defined in the frozen code and has not been introduced after observing results.

## Attribution

| market | strategy | top | contribution | positive_profit_share | net_gain_share | experiment |
|---|---|---|---|---|---|---|
| ndx | lambdamart | 1 | 0.081367 | 0.122605 | 0.636625 | A |
| ndx | lambdamart | 5 | 0.250246 | 0.377076 | 1.957958 | A |
| ndx | lambdamart | 10 | 0.369152 | 0.556247 | 2.888298 | A |
| ndx | unavailable | 1 | unavailable | 0.095558 | -4.067844 | B |
| ndx | unavailable | 5 | unavailable | 0.361331 | -15.381691 | B |
| ndx | unavailable | 10 | unavailable | 0.569804 | -24.256265 | B |

A Nasdaq top 1/5/10 represent 12.26%/37.71%/55.62% of positive security profit; 63.66%/195.80%/288.83% of net gain. Ratios above 100% reflect offsetting losing securities and costs. B has a net loss: negative net-gain ratios are arithmetic ratios, not meaningful profit shares. Old fixed-sample shares were 12.98%/51.14%/76.14% positive and 14.32%/56.41%/83.99% net. Old full-sample dates differ.

Yearly security contributions and same-decision market-cap terciles are saved in comparison/. Market-cap levels/units are unverified; buckets are descriptive within-date ranks only, unknown quotes remain unknown. Undated sectors cannot support valid PIT sector attribution, so none is fabricated.

The previous strong advantage disappears in the completed Nasdaq comparison: A CAGR 6.19%, momentum 26.88%, NDX 21.71%, fixed EN 8.90%. S&P remains inconclusive. This is not a causal universe-only comparison because source, training coverage and return conventions also differ.
