# FINANCIAL-INFO-1: executed exploratory comparisons

Run `artifacts/financial_information/20261112T052330989321Z`. Registered cohort only, 35 holdings, Nov 1 2023–Oct 1 2026. Percent columns below; PriceClose/event returns, not total returns. Incomplete strategies are absent from this full-period table and listed immediately below. No untouched holdout.

| market | strategy | total | cagr | max_drawdown | annual_vol | sharpe_zero_rf | mean_half_l1_including_cash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | ridge_A_price | 100.3816 | 26.9184 | -21.2326 | 22.8712 | 1.1622 | 0.1478 |
| sp500 | ridge_A_availability | 89.6280 | 24.5400 | -20.6847 | 22.3764 | 1.0978 | 0.1582 |
| sp500 | ridge_B_combined | 110.6519 | 29.1128 | -17.1891 | 21.0855 | 1.3236 | 0.1771 |
| sp500 | lambdamart_A_price | 84.8899 | 23.4639 | -17.6344 | 20.6108 | 1.1312 | 0.2920 |
| sp500 | lambdamart_A_availability | 96.1632 | 25.9956 | -17.1427 | 19.7561 | 1.2748 | 0.3262 |
| sp500 | lambdamart_C0_availability | 79.1067 | 22.1256 | -18.3733 | 16.5686 | 1.2959 | 0.1544 |
| sp500 | native_index | 80.7231 | 22.5025 | -18.9022 | 15.0185 | 1.4337 | 0.0286 |
| ndx | ridge_A_price | 117.8273 | 30.6045 | -17.0455 | 21.5451 | 1.3535 | 0.3598 |
| ndx | ridge_A_availability | 133.3723 | 33.7289 | -19.3572 | 20.8532 | 1.5053 | 0.3786 |
| ndx | ridge_B_combined | 124.0246 | 31.8672 | -18.5435 | 20.7348 | 1.4447 | 0.3605 |
| ndx | ridge_C_financial | 127.4868 | 32.5626 | -22.5228 | 21.2557 | 1.4394 | 0.0965 |
| ndx | ridge_C0_availability | 150.2861 | 36.9768 | -22.5066 | 21.4829 | 1.5799 | 0.0887 |
| ndx | lambdamart_A_price | 98.6155 | 26.5336 | -17.0918 | 20.6339 | 1.2496 | 0.3815 |
| ndx | lambdamart_A_availability | 113.0860 | 29.6225 | -20.9170 | 22.3159 | 1.2800 | 0.3512 |
| ndx | lambdamart_B_combined | 105.6744 | 28.0583 | -23.8354 | 21.3362 | 1.2717 | 0.3725 |
| ndx | lambdamart_C_financial | 143.7765 | 35.7444 | -23.1987 | 20.3975 | 1.6085 | 0.1417 |
| ndx | lambdamart_C0_availability | 178.9603 | 42.1681 | -21.3412 | 21.5776 | 1.7475 | 0.0724 |
| ndx | momentum | 134.8224 | 34.0133 | -21.3185 | 21.4161 | 1.4816 | 0.1845 |
| ndx | equal_cohort | 109.3257 | 28.8334 | -19.1797 | 17.9646 | 1.5075 | 0.0615 |
| ndx | native_index | 107.7824 | 28.5069 | -22.9315 | 20.5517 | 1.3294 | 0.0286 |

## Blocked financial paths

| market | strategy | error |
| --- | --- | --- |
| sp500 | ridge_C_financial | 2025-08-28 missing held/execution price: ['WBA.OQ^H25'] |
| sp500 | ridge_C0_availability | 2026-08-05 missing held/execution price: ['EA.OQ^H26'] |
| sp500 | lambdamart_B_combined | 2025-08-28 missing held/execution price: ['WBA.OQ^H25'] |
| sp500 | lambdamart_C_financial | 2025-08-28 missing held/execution price: ['WBA.OQ^H25'] |
| sp500 | momentum | 2026-08-05 missing held/execution price: ['EA.OQ^H26'] |
| sp500 | equal_cohort | 2025-08-28 missing held/execution price: ['WBA.OQ^H25'] |

## Ranking metrics (all 35 decision groups)

| market | strategy | groups | rank_ic | linear_ndcg10 | exponential_ndcg10 | best10_capture | unknown_targets | rows | mean_unique_scores | mse | prior_mse |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | ridge_A_price | 35 | 0.0538 | 0.5724 | 0.5227 | 4.8286 | 2 | 779 | 22.2571 | 0.0074 | 0.0074 |
| sp500 | ridge_A_availability | 35 | 0.0380 | 0.5659 | 0.5089 | 4.6857 | 2 | 779 | 22.2571 | 0.0074 | 0.0074 |
| sp500 | ridge_B_combined | 35 | 0.0628 | 0.5782 | 0.5212 | 4.9429 | 2 | 779 | 22.2571 | 0.0074 | 0.0074 |
| sp500 | ridge_C_financial | 35 | 0.0300 | 0.5593 | 0.4646 | 4.4286 | 2 | 779 | 22.2571 | 0.0074 | 0.0074 |
| sp500 | ridge_C0_availability | 35 | 0.0177 | 0.5534 | 0.4557 | 4.4286 | 2 | 779 | 6.0000 | 0.0074 | 0.0074 |
| sp500 | lambdamart_A_price | 35 | 0.0516 | 0.5845 | 0.5061 | 4.8286 | 2 | 779 | 21.6857 | unavailable | unavailable |
| sp500 | lambdamart_A_availability | 35 | 0.0574 | 0.5876 | 0.5041 | 4.8286 | 2 | 779 | 21.7143 | unavailable | unavailable |
| sp500 | lambdamart_B_combined | 35 | 0.0184 | 0.5628 | 0.4925 | 4.6286 | 2 | 779 | 22.2286 | unavailable | unavailable |
| sp500 | lambdamart_C_financial | 35 | 0.0389 | 0.5739 | 0.5014 | 4.7429 | 2 | 779 | 22.1714 | unavailable | unavailable |
| sp500 | lambdamart_C0_availability | 35 | -0.0310 | 0.5417 | 0.4416 | 4.4286 | 2 | 779 | 6.0000 | unavailable | unavailable |
| sp500 | momentum | 35 | 0.0720 | 0.6022 | 0.5260 | 4.7429 | 2 | 779 | 22.2571 | unavailable | unavailable |
| ndx | ridge_A_price | 35 | 0.0403 | 0.6003 | 0.5239 | 5.4571 | 0 | 632 | 18.0571 | 0.0100 | 0.0101 |
| ndx | ridge_A_availability | 35 | 0.0448 | 0.6032 | 0.5300 | 5.5429 | 0 | 632 | 18.0571 | 0.0101 | 0.0101 |
| ndx | ridge_B_combined | 35 | 0.0393 | 0.6027 | 0.5283 | 5.4857 | 0 | 632 | 18.0571 | 0.0101 | 0.0101 |
| ndx | ridge_C_financial | 35 | 0.0410 | 0.5903 | 0.4958 | 5.5143 | 0 | 632 | 18.0571 | 0.0100 | 0.0101 |
| ndx | ridge_C0_availability | 35 | 0.0155 | 0.5882 | 0.4967 | 5.5429 | 0 | 632 | 7.0000 | 0.0100 | 0.0101 |
| ndx | lambdamart_A_price | 35 | -0.0746 | 0.5474 | 0.4802 | 5.1714 | 0 | 632 | 17.9429 | unavailable | unavailable |
| ndx | lambdamart_A_availability | 35 | -0.0463 | 0.5596 | 0.4971 | 5.2286 | 0 | 632 | 18.0000 | unavailable | unavailable |
| ndx | lambdamart_B_combined | 35 | 0.0108 | 0.5759 | 0.5079 | 5.3429 | 0 | 632 | 18.0571 | unavailable | unavailable |
| ndx | lambdamart_C_financial | 35 | 0.0683 | 0.6115 | 0.5261 | 5.7143 | 0 | 632 | 18.0571 | unavailable | unavailable |
| ndx | lambdamart_C0_availability | 35 | 0.0302 | 0.5839 | 0.4969 | 5.5714 | 0 | 632 | 7.0000 | unavailable | unavailable |
| ndx | momentum | 35 | 0.0425 | 0.5856 | 0.4915 | 5.2571 | 0 | 632 | 18.0571 | unavailable | unavailable |

## Paired uncertainty

| market | strategy | control | metric | periods | mean_difference | low | high | block | seed | interpretation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | ridge_B_combined | ridge_A_availability | rank_ic | 35 | 0.0248 | -0.0132 | 0.0579 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_B_combined | ridge_A_availability | linear_ndcg10 | 35 | 0.0122 | -0.0143 | 0.0339 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_B_combined | ridge_A_availability | exponential_ndcg10 | 35 | 0.0123 | -0.0149 | 0.0356 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_B_combined | ridge_A_availability | monthly_net_return_10bps | 35 | 0.0030 | -0.0033 | 0.0085 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_B_combined | ridge_A_price | rank_ic | 35 | 0.0090 | -0.0390 | 0.0497 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_B_combined | ridge_A_price | linear_ndcg10 | 35 | 0.0058 | -0.0195 | 0.0275 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_B_combined | ridge_A_price | exponential_ndcg10 | 35 | -0.0015 | -0.0306 | 0.0251 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_B_combined | ridge_A_price | monthly_net_return_10bps | 35 | 0.0013 | -0.0053 | 0.0070 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_C_financial | ridge_C0_availability | rank_ic | 35 | 0.0123 | -0.0506 | 0.0729 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_C_financial | ridge_C0_availability | linear_ndcg10 | 35 | 0.0059 | -0.0314 | 0.0427 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | ridge_C_financial | ridge_C0_availability | exponential_ndcg10 | 35 | 0.0089 | -0.0395 | 0.0567 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | lambdamart_B_combined | lambdamart_A_availability | rank_ic | 35 | -0.0390 | -0.0909 | 0.0162 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | lambdamart_B_combined | lambdamart_A_availability | linear_ndcg10 | 35 | -0.0248 | -0.0494 | -0.0003 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | lambdamart_B_combined | lambdamart_A_availability | exponential_ndcg10 | 35 | -0.0116 | -0.0400 | 0.0166 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | lambdamart_B_combined | lambdamart_A_price | rank_ic | 35 | -0.0332 | -0.0868 | 0.0235 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | lambdamart_B_combined | lambdamart_A_price | linear_ndcg10 | 35 | -0.0217 | -0.0457 | 0.0024 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | lambdamart_B_combined | lambdamart_A_price | exponential_ndcg10 | 35 | -0.0136 | -0.0444 | 0.0180 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | lambdamart_C_financial | lambdamart_C0_availability | rank_ic | 35 | 0.0699 | 0.0083 | 0.1225 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | lambdamart_C_financial | lambdamart_C0_availability | linear_ndcg10 | 35 | 0.0322 | -0.0016 | 0.0660 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| sp500 | lambdamart_C_financial | lambdamart_C0_availability | exponential_ndcg10 | 35 | 0.0598 | 0.0176 | 0.1038 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_B_combined | ridge_A_availability | rank_ic | 35 | -0.0055 | -0.0380 | 0.0299 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_B_combined | ridge_A_availability | linear_ndcg10 | 35 | -0.0004 | -0.0231 | 0.0224 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_B_combined | ridge_A_availability | exponential_ndcg10 | 35 | -0.0018 | -0.0269 | 0.0242 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_B_combined | ridge_A_availability | monthly_net_return_10bps | 35 | -0.0012 | -0.0048 | 0.0021 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_B_combined | ridge_A_price | rank_ic | 35 | -0.0009 | -0.0522 | 0.0524 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_B_combined | ridge_A_price | linear_ndcg10 | 35 | 0.0024 | -0.0215 | 0.0241 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_B_combined | ridge_A_price | exponential_ndcg10 | 35 | 0.0044 | -0.0220 | 0.0301 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_B_combined | ridge_A_price | monthly_net_return_10bps | 35 | 0.0008 | -0.0040 | 0.0063 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_C_financial | ridge_C0_availability | rank_ic | 35 | 0.0255 | -0.0572 | 0.1073 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_C_financial | ridge_C0_availability | linear_ndcg10 | 35 | 0.0022 | -0.0467 | 0.0457 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_C_financial | ridge_C0_availability | exponential_ndcg10 | 35 | -0.0009 | -0.0590 | 0.0518 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | ridge_C_financial | ridge_C0_availability | monthly_net_return_10bps | 35 | -0.0030 | -0.0107 | 0.0038 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_B_combined | lambdamart_A_availability | rank_ic | 35 | 0.0570 | -0.0168 | 0.1320 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_B_combined | lambdamart_A_availability | linear_ndcg10 | 35 | 0.0163 | -0.0217 | 0.0520 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_B_combined | lambdamart_A_availability | exponential_ndcg10 | 35 | 0.0108 | -0.0320 | 0.0520 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_B_combined | lambdamart_A_availability | monthly_net_return_10bps | 35 | -0.0011 | -0.0077 | 0.0051 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_B_combined | lambdamart_A_price | rank_ic | 35 | 0.0854 | 0.0026 | 0.1731 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_B_combined | lambdamart_A_price | linear_ndcg10 | 35 | 0.0284 | -0.0159 | 0.0766 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_B_combined | lambdamart_A_price | exponential_ndcg10 | 35 | 0.0278 | -0.0326 | 0.0885 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_B_combined | lambdamart_A_price | monthly_net_return_10bps | 35 | 0.0008 | -0.0052 | 0.0073 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_C_financial | lambdamart_C0_availability | rank_ic | 35 | 0.0381 | -0.0533 | 0.1411 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_C_financial | lambdamart_C0_availability | linear_ndcg10 | 35 | 0.0275 | -0.0108 | 0.0725 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_C_financial | lambdamart_C0_availability | exponential_ndcg10 | 35 | 0.0292 | -0.0169 | 0.0865 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |
| ndx | lambdamart_C_financial | lambdamart_C0_availability | monthly_net_return_10bps | 35 | -0.0040 | -0.0112 | 0.0041 | 3 | 42 | Exploratory paired repeated-history interval;not selection-adjusted |

Intervals are circular three-month block bootstrap summaries (2,000 draws, seed42), descriptive and unadjusted for the many previously inspected experiments. Overlapping validation blocks are diagnostics only. Ranking metrics omit unknown realized targets but predictions and holdings do not. Ridge MSE is measured in unchanged stock-minus-SPX return units; native ranker scores are not calibrated return forecasts, so their MSE is not meaningful.
