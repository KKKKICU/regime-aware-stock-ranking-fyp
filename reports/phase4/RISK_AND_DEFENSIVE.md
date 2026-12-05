## Portfolio-specific risk and integrated decisions

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | frozen_L0_vol20 | 42.5971 | 12.9415 | 22.2275 | -24.2122 | 0.6614 | 37.3622 |
| sp500 | frozen_L0_downside14 | 26.8198 | 8.4898 | 19.2936 | -22.1991 | 0.5210 | 44.3179 |
| sp500 | frozen_L0_es2 | 26.8320 | 8.4934 | 16.2907 | -19.7481 | 0.5844 | 53.7757 |
| sp500 | frozen_L0_e2_es2 | 44.2684 | 13.3937 | 17.2664 | -20.6079 | 0.8181 | 46.5081 |
| sp500 | momentum_vol20 | 118.3831 | 30.7187 | 23.9903 | -24.5657 | 1.2431 | 36.6771 |
| sp500 | momentum_downside14 | 120.5249 | 31.1570 | 24.8849 | -19.9154 | 1.2208 | 31.1439 |
| sp500 | momentum_es2 | 87.1526 | 23.9800 | 18.9327 | -18.0137 | 1.2364 | 48.7618 |
| ndx | frozen_L0_vol20 | 66.9836 | 19.2251 | 21.3391 | -25.2163 | 0.9353 | 43.0909 |
| ndx | frozen_L0_downside14 | 63.8352 | 18.4493 | 21.1772 | -25.1772 | 0.9100 | 41.4473 |
| ndx | frozen_L0_es2 | 48.5828 | 14.5455 | 16.0874 | -20.0731 | 0.9292 | 57.1377 |
| ndx | frozen_L0_e2_es2 | 67.6331 | 19.3840 | 17.3774 | -18.0038 | 1.1121 | 51.3164 |
| ndx | momentum_vol20 | 121.1298 | 31.2803 | 23.1059 | -21.8872 | 1.3001 | 40.7913 |
| ndx | momentum_downside14 | 128.8411 | 32.8327 | 24.8543 | -19.7074 | 1.2733 | 34.1905 |
| ndx | momentum_es2 | 89.3674 | 24.4813 | 17.9085 | -16.5621 | 1.3192 | 53.7534 |
| sp500 | momentum_fixed50 | 103.2844 | 27.5459 | 21.0817 | -19.4702 | 1.2661 | 49.3352 |
| sp500 | frozen_L0_fixed50 | 43.6893 | 13.2374 | 18.6085 | -17.9652 | 0.7645 | 49.5366 |
| ndx | momentum_fixed50 | 99.0308 | 26.6243 | 21.5640 | -20.8116 | 1.2087 | 49.4014 |
| ndx | frozen_L0_fixed50 | 71.7099 | 20.3718 | 20.6300 | -22.0958 | 1.0068 | 49.3625 |

These new controllers rebalance MONTHLY,sharing frequency and selections. Vol20 is
the transparent comparator;downside targets20%/sqrt2 and empiricalES95 budget2%of
daily loss. The ES estimate has about13tail observations,not a calibrated tail forecast.
Daily monitoring is diagnostic only;it does not secretly add intra-month trades.
E2_ES2 is the sole predeclared integrated allocation/exposure test,not a combination
chosen after finding the best Phase4 components. No market gate or ranking change
is added. Full/fixed50 and prior daily-vol policies remain distinct controls.

| market | strategy | longest_underwater_sessions | drawdown_trough | recovery_date |
| --- | --- | --- | --- | --- |
| sp500 | frozen_L0_es2 | 599 | 2025-04-08 | 2026-05-26 |
| sp500 | frozen_L0_e2_es2 | 506 | 2025-04-08 | 2026-01-09 |
| ndx | frozen_L0_es2 | 444 | 2025-04-04 | 2026-04-20 |
| ndx | frozen_L0_e2_es2 | 314 | 2024-08-05 | 2025-09-22 |
| sp500 | frozen_L0_full | 387 | 2025-04-08 | 2025-07-22 |
| sp500 | frozen_L0_fixed50 | 281 | 2025-04-08 | 2025-07-17 |
| ndx | frozen_L0_full | 321 | 2025-04-04 | 2025-10-21 |
| ndx | frozen_L0_fixed50 | 310 | 2025-04-04 | 2025-10-06 |
| sp500 | frozen_L0_E2_semivariance | 281 | 2025-04-08 | 2025-08-15 |
| ndx | frozen_L0_E2_semivariance | 146 | 2025-04-04 | 2025-07-17 |

Recovery_date is recovery of that strategy's own maximum-drawdown peak;longest
underwater_sessions may belong to a different episode. S&P ES cuts the maximum
loss but extends its longest underwater spell to599sessions versus387EW/281E2.
Nasdaq ES444versus321EW/146E2. Lower maximum loss does not imply faster recovery,
and these do not measure recovery of the same dollar peak across strategies.

warning_diagnostics.csv evaluates threshold alarms at monthly decision snapshots
against subsequent21-session actual strategy losses below10%. Daily overlapping
observations are not independent trials. Frequent alarms before a loss are not useful
prediction if they also occur before many gains. Undefined precision/recall remain
missing. The actual daily held units,cash,events,conditional concentrations and risk
shares are reconstructed in daily_portfolio_risk.csv using trailing prices only.
Historical sectors/industries are still unavailable with valid effective dates.

## Defensive feasibility and ETF-only comparisons

Six authentic Yahoo chart snapshots succeeded,2021-01-04–2026-11-06,USD,all required
exchange sessions present. Observed distribution records reconcile with adjustment
factor changes within1e-5;GLD has no distributions in this snapshot. SGOV's latest
close agrees with the official issuer's100.49 quote. This spot check and internal
consistency are not full independent historical certification.

All ETF results use provider distribution-adjusted RETURN UNITS. Dividends are implicit,
never added twice. Explicit cash-flow ratio versus provider-adjustment diagnostics
are saved in ETF_reinvestment_conventions.csv;back-adjustment is not an exact physical
DRIP/tax/settlement simulator. Split units follow the provider;no duplicate split
multiplier. Funds' expense effects are already in prices. Taxes and reinvestment
commissions are excluded. Asset-level2022returns were viewed during feasibility;
all five defensive assets were retained,not picked by subsequent portfolio performance.

| scope | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| recent | SPY_CASH | 37.6427 | 11.5800 | 7.5629 | -9.6828 | 1.4943 | 49.7509 |
| recent | SPY_SGOV | 46.6013 | 14.0193 | 7.5582 | -9.4252 | 1.7829 | 0.0000 |
| recent | SPY_SHY | 45.3456 | 13.6834 | 7.6603 | -9.0742 | 1.7214 | 0.0000 |
| recent | SPY_IEF | 44.3206 | 13.4078 | 8.4240 | -8.7186 | 1.5437 | 0.0000 |
| recent | SPY_GLD | 100.4565 | 26.9346 | 14.4862 | -13.1895 | 1.7281 | 0.0000 |
| recent | SPY_XLU | 65.8927 | 18.9574 | 12.6764 | -13.7963 | 1.4402 | 0.0000 |
| recent | SPY_FULL_SPY | 87.2425 | 24.0004 | 15.3120 | -18.7552 | 1.4888 | 0.0000 |
| stress2022 | SPY_CASH | -9.5680 | -9.5742 | 11.9839 | -12.7896 | -0.7794 | 50.3468 |
| stress2022 | SPY_SGOV | -8.9003 | -8.9061 | 11.9721 | -12.5147 | -0.7188 | 0.0000 |
| stress2022 | SPY_SHY | -11.3243 | -11.3316 | 12.3757 | -14.8173 | -0.9093 | 0.0000 |
| stress2022 | SPY_IEF | -16.0844 | -16.0945 | 13.9607 | -20.1334 | -1.1862 | 0.0000 |
| stress2022 | SPY_GLD | -8.7289 | -8.7346 | 15.4559 | -18.2046 | -0.5139 | 0.0000 |
| stress2022 | SPY_XLU | -8.7260 | -8.7317 | 20.4373 | -19.1268 | -0.3449 | 0.0000 |
| stress2022 | SPY_FULL_SPY | -19.0698 | -19.0816 | 24.1884 | -24.5718 | -0.7538 | 0.0000 |

SPY_FULL_SPY is100%SPY;other rows are50%SPY plus50%named asset or zero-interest cash,
monthly rebalanced. Stress holding-year endpoints Jan3,2022–Jan3,2023 are not exactly
Jan1–Dec31. Recent endpoints match the stock study but RETURN CONVENTIONS DO NOT.
The cash-fraction column measures literal CASH only;bond/gold ETF sleeves are not
equity exposure despite a zero CASH entry. These ETF-only comparisons cannot show that LSEG price-only stocks beat an investable
total-return fund. Bonds,gold and defensive equities are not assumed safe havens.
Treasury yield quotes are not realized cash returns;no yield was invented as interest.
