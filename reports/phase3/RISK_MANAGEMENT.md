# Phase3 risk management


| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ndx | frozen_L0_agreement_daily | 129.0056 | 32.8654 | 36.8890 | -33.1128 | 0.9596 | 7.9343 |
| ndx | frozen_L0_breadth_daily | 43.0407 | 13.0618 | 35.5152 | -35.2062 | 0.5261 | 12.3119 |
| ndx | frozen_L0_drawdown_daily | 129.4624 | 32.9563 | 39.3974 | -40.8064 | 0.9249 | 1.7609 |
| ndx | frozen_L0_fixed50 | 71.7099 | 20.3718 | 20.6300 | -22.0958 | 1.0068 | 49.3625 |
| ndx | frozen_L0_full | 168.8903 | 40.3867 | 40.9654 | -40.7768 | 1.0374 | 0.0000 |
| ndx | frozen_L0_learned_monthly | 134.1172 | 33.8752 | 38.0284 | -35.2062 | 0.9623 | 5.7456 |
| ndx | frozen_L0_trend_daily | 129.0056 | 32.8654 | 36.8890 | -33.1128 | 0.9596 | 7.9343 |
| ndx | frozen_L0_trend_monthly | 78.7641 | 22.0454 | 37.6115 | -35.2062 | 0.7213 | 8.6183 |
| ndx | momentum_agreement_daily | 160.9919 | 38.9586 | 40.1525 | -39.1749 | 1.0250 | 7.9484 |
| ndx | momentum_breadth_daily | 77.6021 | 21.7728 | 39.3546 | -39.1749 | 0.7005 | 12.3260 |
| ndx | momentum_drawdown_daily | 208.3905 | 47.1435 | 42.6348 | -39.1749 | 1.1248 | 1.7812 |
| ndx | momentum_fixed50 | 99.0308 | 26.6243 | 21.5640 | -20.8116 | 1.2087 | 49.4014 |
| ndx | momentum_full | 256.8981 | 54.7032 | 43.4450 | -39.1749 | 1.2275 | 0.1514 |
| ndx | momentum_learned_monthly | 193.5653 | 44.6782 | 41.8586 | -39.1749 | 1.0970 | 5.8970 |
| ndx | momentum_trend_daily | 160.9919 | 38.9586 | 40.1525 | -39.1749 | 1.0250 | 7.9484 |
| ndx | momentum_trend_monthly | 118.2957 | 30.7008 | 41.3253 | -39.1749 | 0.8584 | 8.7697 |
| sp500 | frozen_L0_agreement_daily | 51.6320 | 15.3463 | 33.1247 | -28.1479 | 0.5990 | 8.6183 |
| sp500 | frozen_L0_breadth_daily | 38.0188 | 11.6845 | 32.7030 | -29.3885 | 0.5033 | 13.8167 |
| sp500 | frozen_L0_drawdown_daily | 72.7451 | 20.6202 | 35.4762 | -32.1115 | 0.7088 | 1.6670 |
| sp500 | frozen_L0_fixed50 | 43.6893 | 13.2374 | 18.6085 | -17.9652 | 0.7645 | 49.5366 |
| sp500 | frozen_L0_full | 94.8762 | 25.7115 | 36.9738 | -33.4985 | 0.8066 | 0.0000 |
| sp500 | frozen_L0_learned_monthly | 50.1089 | 14.9476 | 33.5075 | -25.8881 | 0.5856 | 8.6183 |
| sp500 | frozen_L0_trend_daily | 46.3725 | 13.9582 | 33.1580 | -28.1479 | 0.5621 | 8.0711 |
| sp500 | frozen_L0_trend_monthly | 26.9923 | 8.5404 | 32.8970 | -25.8881 | 0.4150 | 11.4911 |
| sp500 | momentum_agreement_daily | 142.2764 | 35.4573 | 38.8049 | -36.7501 | 0.9811 | 8.3447 |
| sp500 | momentum_breadth_daily | 173.1146 | 41.1393 | 39.5736 | -36.7501 | 1.0740 | 13.8167 |
| sp500 | momentum_drawdown_daily | 230.1097 | 50.6183 | 41.4411 | -36.7501 | 1.2022 | 1.6503 |
| sp500 | momentum_fixed50 | 103.2844 | 27.5459 | 21.0817 | -19.4702 | 1.2661 | 49.3352 |
| sp500 | momentum_full | 273.8005 | 57.1778 | 42.3542 | -36.7501 | 1.2862 | 0.0000 |
| sp500 | momentum_learned_monthly | 189.8886 | 44.0541 | 40.1434 | -36.7501 | 1.1157 | 8.6183 |
| sp500 | momentum_trend_daily | 150.6741 | 37.0496 | 38.8399 | -36.7501 | 1.0108 | 7.7975 |
| sp500 | momentum_trend_monthly | 112.1464 | 29.4262 | 39.4533 | -36.7501 | 0.8552 | 11.4911 |

Full andfixed50 are controls,not discoveries. Allriskchanges use after-close
information and next-close actual share/cash/cost accounting,with daily interventions
proportional to existing holdings and no daily reranking. Cash restoration checks
membership,termination and quotes; unavailable exit values are never invented.

Every tested market-filter variant leaves momentum's recent worst drawdown unchanged
(36.75%S&P,39.17%Nasdaq). Cutting exposure at other dates loses upside without addressing
that concentrated episode. LambdaMART receives some drawdown relief with materially
lower returns. Fixed50 remains a transparent strong risk control; lower exposure is
not learned timing. Previous executed20%volatility controls are preserved separately
in prior_volatility_controls.csv: they use basket risk rather than only broad-market
state and provide a relevant existing comparator,not another newly fitted strategy.
Before the July2026 losses,the June30 observations show both native indexes ABOVE
their200-close averages,breadth60.44%S&P/59.41%Nasdaq,and native off-peak declines of
only1.45%/1.25%. The declared market thresholds therefore did not request protection.
This mechanically explains the unchanged momentum drawdown; it does not explain the
economic causes of the subsequent individual stock losses.
