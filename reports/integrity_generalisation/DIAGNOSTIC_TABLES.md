# Executed diagnostic tables

No fitting or financial backtest was added. Every historical result remains exploratory. Source-key conflicts qualify expanded-cohort interpretation.

## path decomposition triple

| family | months | opportunity | refit | total |
| --- | --- | --- | --- | --- |
| lambdamart | 35 | -0.0020 | 0.0025 | 0.0005 |
| ridge | 35 | -0.0028 | 0.0005 | -0.0023 |

## paired cohort decomposition

| family | total_months | complete_diagnostic_months | incomplete | opportunity_effect | refit_effect_at_expanded_candidates | refit_effect_at_common_candidates | total_difference | common_refit_top10_overlap | actual_cohort_top10_overlap | new_names_in_actual |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lambdamart | 35 | 34 | 1 | -0.0016 | 0.0028 | 0.0039 | 0.0012 | 7.5588 | 6.4412 | 2.3235 |
| ridge | 35 | 35 | 0 | -0.0028 | 0.0005 | -0.0001 | -0.0023 | 9.1714 | 7.1714 | 2.6571 |

## training grade changes

| cutoff | common_training_rows | changed | changed_fraction | max_training_label_end |
| --- | --- | --- | --- | --- |
| 2023-10-31 00:00:00 | 2377 | 429 | 0.1805 | 2023-10-02 00:00:00 |
| 2024-01-31 00:00:00 | 2449 | 440 | 0.1797 | 2024-01-02 00:00:00 |
| 2024-04-30 00:00:00 | 2521 | 452 | 0.1793 | 2024-04-01 00:00:00 |
| 2024-07-31 00:00:00 | 2593 | 465 | 0.1793 | 2024-07-01 00:00:00 |
| 2024-10-31 00:00:00 | 2662 | 479 | 0.1799 | 2024-10-01 00:00:00 |
| 2025-01-31 00:00:00 | 2729 | 487 | 0.1785 | 2025-01-02 00:00:00 |
| 2025-04-30 00:00:00 | 2795 | 496 | 0.1775 | 2025-04-01 00:00:00 |
| 2025-07-31 00:00:00 | 2861 | 506 | 0.1769 | 2025-07-01 00:00:00 |
| 2025-10-31 00:00:00 | 2925 | 513 | 0.1754 | 2025-10-01 00:00:00 |
| 2026-01-30 00:00:00 | 2988 | 523 | 0.1750 | 2026-01-02 00:00:00 |
| 2026-04-30 00:00:00 | 3051 | 540 | 0.1770 | 2026-04-01 00:00:00 |
| 2026-07-31 00:00:00 | 3114 | 555 | 0.1782 | 2026-07-01 00:00:00 |

## concentration

| cohort | strategy | top | security_positive_profit_share | security_net_gain_share | positive_period_profit_share | securities |
| --- | --- | --- | --- | --- | --- | --- |
| original | ridge_A_price | 1 | 0.2612 | 0.3028 | 0.0997 | LRCX.OQ |
| original | ridge_A_price | 5 | 0.7436 | 0.8620 | 0.4148 | LRCX.OQ;RCL.N;VLO.N;FCX.N;RL.N |
| original | ridge_A_price | 10 | 0.9399 | 1.0896 | 0.6940 | LRCX.OQ;RCL.N;VLO.N;FCX.N;RL.N;WAT.N;NTRS.OQ;SLB.N;PM.N;TEL.N |
| original | lambdamart_A_price | 1 | 0.1797 | 0.2223 | 0.1113 | LRCX.OQ |
| original | lambdamart_A_price | 5 | 0.6196 | 0.7668 | 0.4268 | LRCX.OQ;RCL.N;VLO.N;FCX.N;RL.N |
| original | lambdamart_A_price | 10 | 0.9118 | 1.1283 | 0.7068 | LRCX.OQ;RCL.N;VLO.N;FCX.N;RL.N;NTRS.OQ;NRG.N;CME.OQ;BBWI.N;EA.OQ^H26 |
| original | momentum | 1 | 0.2267 | 0.2488 | 0.0894 | LRCX.OQ |
| original | momentum | 5 | 0.6771 | 0.7429 | 0.3711 | LRCX.OQ;NRG.N;RL.N;RCL.N;VLO.N |
| original | momentum | 10 | 0.9336 | 1.0244 | 0.6215 | LRCX.OQ;NRG.N;RL.N;RCL.N;VLO.N;CSCO.OQ;NTRS.OQ;PNR.N;PM.N;AIZ.N |
| expanded | ridge_A_price | 1 | 0.2391 | 0.2973 | 0.0925 | LRCX.OQ |
| expanded | ridge_A_price | 5 | 0.7004 | 0.8711 | 0.3901 | LRCX.OQ;WAT.N;RCL.N;FCX.N;VLO.N |
| expanded | ridge_A_price | 10 | 0.9128 | 1.1353 | 0.6718 | LRCX.OQ;WAT.N;RCL.N;FCX.N;VLO.N;RL.N;BMY.N;UHS.N;NRG.N;NTRS.OQ |
| expanded | lambdamart_A_price | 1 | 0.1733 | 0.2151 | 0.0999 | LRCX.OQ |
| expanded | lambdamart_A_price | 5 | 0.5941 | 0.7374 | 0.3764 | LRCX.OQ;FCX.N;RCL.N;VLO.N;JCI.N |
| expanded | lambdamart_A_price | 10 | 0.8202 | 1.0180 | 0.6599 | LRCX.OQ;FCX.N;RCL.N;VLO.N;JCI.N;RL.N;EA.OQ^H26;BMY.N;NRG.N;WMT.OQ |
| expanded | momentum | 1 | 0.1648 | 0.2281 | 0.1144 | LRCX.OQ |
| expanded | momentum | 5 | 0.6838 | 0.9470 | 0.4030 | LRCX.OQ;RCL.N;NRG.N;RL.N;VLO.N |
| expanded | momentum | 10 | 0.8962 | 1.2411 | 0.6705 | LRCX.OQ;RCL.N;NRG.N;RL.N;VLO.N;JCI.N;WMT.OQ;PNR.N;PM.N;WAT.N |

## ranking and risk

| cohort | strategy | groups | rankic_vs_netreturn | ndcg_vs_netreturn | mean_best10_capture | mean_candidates | random_best10_capture | beta | max_drawdown | mean_stock_only_half_l1 | mean_equity_exposure |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| original | ridge_A_price | 35 | 0.7958 | 0.5541 | 4.8286 | 22.2571 | 4.5043 | 1.1912 | -0.2123 | 0.1335 | 1.0000 |
| original | lambdamart_A_price | 35 | 0.5759 | 0.5415 | 4.8286 | 22.2571 | 4.5043 | 1.0704 | -0.1763 | 0.2777 | 1.0000 |
| original | momentum | 35 | 0.4644 | 0.5003 | 4.7429 | 22.2571 | 4.5043 | 0.9336 | -0.1632 | 0.1900 | 0.9975 |
| expanded | ridge_A_price | 35 | 0.7523 | 0.5535 | 3.6000 | 34.2571 | 2.9222 | 1.1198 | -0.2296 | 0.1949 | 1.0000 |
| expanded | lambdamart_A_price | 35 | 0.0852 | 0.1095 | 3.6857 | 34.2571 | 2.9222 | 0.9538 | -0.1816 | 0.3351 | 1.0000 |
| expanded | momentum | 35 | 0.3854 | 0.5611 | 3.2000 | 34.2571 | 2.9222 | 0.9668 | -0.1895 | 0.2489 | 0.9975 |

## refit uncertainty

| cohort | family | outcome | block_mean | n | estimate | low | high |
| --- | --- | --- | --- | --- | --- | --- | --- |
| expanded | lambdamart_A_price | next_recommendation_overlap | 6 | 31 | -0.0059 | -0.4459 | 0.3579 |
| expanded | lambdamart_A_price | net_return | 6 | 32 | 0.2614 | -0.0384 | 0.5972 |
| expanded | ridge_A_price | next_recommendation_overlap | 6 | 31 | 0.4975 | 0.2650 | 0.7010 |
| expanded | ridge_A_price | net_return | 6 | 32 | 0.2832 | 0.0224 | 0.5628 |
| original | lambdamart_A_price | next_recommendation_overlap | 6 | 31 | 0.4018 | -0.0010 | 0.6942 |
| original | lambdamart_A_price | net_return | 6 | 32 | 0.2474 | -0.0495 | 0.5056 |
| original | ridge_A_price | next_recommendation_overlap | 6 | 31 | 0.1223 | -0.2949 | 0.4078 |
| original | ridge_A_price | net_return | 6 | 32 | 0.0318 | -0.2820 | 0.3505 |

## annual alignment summary

| market | stock_months | median_publication_age | median_target_absolute | financial_fully_observed_fraction |
| --- | --- | --- | --- | --- |
| sp500 | 4875 | 177.0000 | 0.0434 | 0.3930 |
| ndx | 3778 | 181.0000 | 0.0439 | 0.3814 |

## annual carry summary

| market | adjacent_observed_pairs | unchanged | unchanged_fraction |
| --- | --- | --- | --- |
| ndx | 15428 | 14116 | 0.9150 |
| sp500 | 18685 | 17101 | 0.9152 |

## entry cohort summary

| market | cohort | distinct_rics | registered | mapped | members_at_august2026 | former_members_at_august2026 | dead_ric_suffix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ndx | 2017 | 10 | 0 | 0 | 7 | 3 | 0 |
| ndx | 2018 | 8 | 0 | 0 | 3 | 5 | 0 |
| ndx | 2019 | 9 | 0 | 0 | 2 | 7 | 3 |
| ndx | 2020 | 12 | 0 | 0 | 5 | 7 | 0 |
| ndx | 2021 | 8 | 0 | 0 | 6 | 2 | 0 |
| ndx | 2022 | 8 | 0 | 0 | 4 | 4 | 1 |
| ndx | 2023 | 7 | 0 | 0 | 4 | 3 | 0 |
| ndx | 2024 | 7 | 0 | 0 | 6 | 1 | 0 |
| ndx | 2025 | 7 | 0 | 0 | 5 | 2 | 0 |
| ndx | 2026 | 11 | 0 | 0 | 10 | 1 | 0 |
| ndx | FIRST_OBSERVED_SNAPSHOT | 107 | 47 | 45 | 50 | 57 | 23 |
| sp500 | 2016 | 39 | 0 | 0 | 20 | 19 | 7 |
| sp500 | 2017 | 34 | 0 | 0 | 21 | 13 | 6 |
| sp500 | 2018 | 29 | 0 | 0 | 14 | 15 | 8 |
| sp500 | 2019 | 24 | 0 | 0 | 19 | 5 | 2 |
| sp500 | 2020 | 17 | 0 | 0 | 10 | 7 | 2 |
| sp500 | 2021 | 24 | 0 | 0 | 10 | 14 | 2 |
| sp500 | 2022 | 15 | 0 | 0 | 11 | 4 | 1 |
| sp500 | 2023 | 18 | 0 | 0 | 15 | 3 | 1 |
| sp500 | 2024 | 17 | 0 | 0 | 15 | 2 | 0 |
| sp500 | 2025 | 21 | 0 | 0 | 18 | 3 | 0 |
| sp500 | 2026 | 20 | 0 | 0 | 13 | 7 | 0 |
| sp500 | FIRST_OBSERVED_SNAPSHOT | 504 | 48 | 46 | 337 | 167 | 104 |

## registered coverage failures

| market | ric | in_intervals | stock_month_rows |
| --- | --- | --- | --- |
| ndx | LILAK.OQ | False | 0 |

## cohort identity scope conflicts

| market | registered_ric | registered_name | snapshot_date | name_qualified_historical_ric | raw_ric_feature_months | historical_ric_feature_months | historical_intervals | raw_recent_feature_months | historical_recent_feature_months | status | basis | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | JCI.N | JOHNSON CONTROLS ORD | 2015-12-31 | JCI.N^I16 | 128 | 8 | [{"ric":"JCI.N^I16","join":"2015-12-31T00:00:00.000","leave":"2016-09-06T00:00:00.000"}] | 35 | 0 | COHORT_KEY_SCOPE_CONFLICT;NOT_AUTO_REPAIRED | Existing dated name-qualified predecessor correction;provisional permanent identity;not a financial-issuer approval | artifacts/lseg_runs/20261008T045750866811Z/sp500/membership_reconciliation.json |
| ndx | LILAK.OQ | LIBERTY GLOBAL LILAC CL C ORD WI | 2016-12-31 | LILAK.OQ^A18 | 0 | 12 | [{"ric":"LILAK.OQ^A18","join":"2016-12-31T00:00:00.000","leave":"2018-01-02T00:00:00.000"}] | 0 | 0 | COHORT_KEY_SCOPE_CONFLICT;NOT_AUTO_REPAIRED | Existing dated name-qualified predecessor correction;provisional permanent identity;not a financial-issuer approval | artifacts/lseg_runs/20261008T045750866811Z/ndx/membership_reconciliation.json |

## scope conflict selected months

| strategy | raw_ric | selected_months | unresolved_scope |
| --- | --- | --- | --- |
| ridge_C_financial | JCI.N | 0 | True |
| ridge_B_combined | JCI.N | 9 | True |
| ridge_A_availability | JCI.N | 8 | True |
| ridge_A_price | JCI.N | 6 | True |
| lambdamart_B_combined | JCI.N | 8 | True |
| lambdamart_A_price | JCI.N | 14 | True |
| lambdamart_C0_availability | JCI.N | 0 | True |
| lambdamart_C_financial | JCI.N | 3 | True |
| lambdamart_A_availability | JCI.N | 10 | True |
| ridge_C0_availability | JCI.N | 0 | True |
| momentum | JCI.N | 21 | True |

## existing information metrics

| cohort | strategy | mean_rank_ic | mean_ndcg | mean_mse | mean_prior_mse |
| --- | --- | --- | --- | --- | --- |
| original | ridge_C_financial | 0.0300 | 0.5593 | 0.0074 | 0.0074 |
| original | ridge_B_combined | 0.0628 | 0.5782 | 0.0074 | 0.0074 |
| original | ridge_A_availability | 0.0380 | 0.5659 | 0.0074 | 0.0074 |
| original | ridge_A_price | 0.0538 | 0.5724 | 0.0074 | 0.0074 |
| original | lambdamart_B_combined | 0.0184 | 0.5628 | unavailable | unavailable |
| original | lambdamart_A_price | 0.0516 | 0.5845 | unavailable | unavailable |
| original | lambdamart_C0_availability | -0.0310 | 0.5417 | unavailable | unavailable |
| original | lambdamart_C_financial | 0.0389 | 0.5739 | unavailable | unavailable |
| original | lambdamart_A_availability | 0.0574 | 0.5876 | unavailable | unavailable |
| original | ridge_C0_availability | 0.0177 | 0.5534 | 0.0074 | 0.0074 |
| expanded | ridge_C_financial | 0.0432 | 0.5267 | 0.0068 | 0.0068 |
| expanded | ridge_B_combined | 0.0218 | 0.5257 | 0.0069 | 0.0068 |
| expanded | ridge_A_availability | 0.0055 | 0.5150 | 0.0069 | 0.0068 |
| expanded | ridge_A_price | 0.0354 | 0.5328 | 0.0068 | 0.0068 |
| expanded | lambdamart_B_combined | 0.0226 | 0.5186 | unavailable | unavailable |
| expanded | lambdamart_A_price | 0.0430 | 0.5482 | unavailable | unavailable |
| expanded | lambdamart_C0_availability | -0.0015 | 0.5280 | unavailable | unavailable |
| expanded | lambdamart_C_financial | -0.0173 | 0.5086 | unavailable | unavailable |
| expanded | lambdamart_A_availability | 0.0244 | 0.5406 | unavailable | unavailable |
| expanded | ridge_C0_availability | 0.0276 | 0.5205 | 0.0068 | 0.0068 |
