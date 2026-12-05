# Portfolio Construction Results

All results are **exploratory**, not untouched confirmation. Values are decimal fractions; costs10bps unless stated. Missing ledgers never become full-period returns. New matched variants use the original complete-feature PIT cross-section; frozen B retains its separately registered availability policy. Prices are LSEG PriceClose plus reviewed event terms, not certified total returns.

| market | name | status | terminal_wealth | cagr | annual_vol | max_drawdown | beta | total_cost | sum_gross_turnover | rank_ic | ndcg10 | average_top10_persistence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ndx | momentum_inverse_vol | COMPLETE | 1.39295 | 0.17983 | 0.32995 | -0.36331 | 1.31013 | 0.0185 | 16.21448 | 0.02441 | 0.54283 | 7.6087 |
| ndx | momentum_minimum_variance | COMPLETE | 1.20231 | 0.09629 | 0.30597 | -0.36388 | 1.11868 | 0.02023 | 18.62473 | 0.02441 | 0.54283 | 7.6087 |
| ndx | momentum_buffer15 | COMPLETE | 1.42228 | 0.19216 | 0.35679 | -0.35292 | 1.44705 | 0.01166 | 10.68694 | 0.02441 | 0.54283 | 8.21739 |
| ndx | momentum_rank_gap5 | COMPLETE | 1.67674 | 0.2942 | 0.36118 | -0.34248 | 1.46179 | 0.01274 | 10.83009 | 0.02441 | 0.54283 | 8.17391 |
| ndx | frozen_A_inverse_vol | COMPLETE | 1.22297 | 0.10565 | 0.26258 | -0.31777 | 1.00814 | 0.03644 | 35.93421 | 0.00693 | 0.47088 | 2.56522 |
| ndx | frozen_A_minimum_variance | COMPLETE | 1.34283 | 0.15846 | 0.26104 | -0.31758 | 0.94261 | 0.03781 | 37.19005 | 0.00693 | 0.47088 | 2.56522 |
| ndx | frozen_A_buffer15 | COMPLETE | 1.07839 | 0.03837 | 0.29737 | -0.37129 | 1.17628 | 0.0301 | 30.44624 | 0.00693 | 0.47088 | 3.73913 |
| ndx | frozen_A_rank_gap5 | COMPLETE | 1.15145 | 0.0729 | 0.28607 | -0.36605 | 1.12932 | 0.03306 | 32.76243 | 0.00693 | 0.47088 | 3.21739 |

F uses exactly saved momentum or frozen-A ranking streams. Inverse-volatility/minimum-variance change weights, not ranking scores. Buffer15/rank-gap5 change the translation of ranks into holdings and still rebalance weights monthly, so drift trades remain. Exposure is not independently targeted. Attribute any improvement to the named portfolio rule, never to a better-trained ranker. Covariance fit uses only253 trailing closes; solver fallback/optimality evidence is saved per decision.


<!-- quantitative-synthesis -->
## Paired implementation changes

momentum equal-weight CAGR 26.88%, turnover 13.33. inverse_vol: CAGR 17.98%, turnover 16.21, beta 1.31; minimum_variance: CAGR 9.63%, turnover 18.62, beta 1.12; buffer15: CAGR 19.22%, turnover 10.69, beta 1.45; rank_gap5: CAGR 29.42%, turnover 10.83, beta 1.46; 

frozen_A equal-weight CAGR 6.19%, turnover 35.69. inverse_vol: CAGR 10.57%, turnover 35.93, beta 1.01; minimum_variance: CAGR 15.85%, turnover 37.19, beta 0.94; buffer15: CAGR 3.84%, turnover 30.45, beta 1.18; rank_gap5: CAGR 7.29%, turnover 32.76, beta 1.13; 

These are changes to weights or holding retention from identical score streams, not model improvements. Dollar trading costs also depend on the size of the wealth path; compare gross/net paired returns to isolate the specified cost effect.

