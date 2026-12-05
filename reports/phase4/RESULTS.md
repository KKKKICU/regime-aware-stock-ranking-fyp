# Phase 4: portfolio risk, defensive assets and validation — 2026-11-09

## Scope and evidence status

Existing rankings/models/defaults are unchanged. No model was trained or tuned.
Phase3 artifacts were hash-verified; independent financial recomputation focuses
on E2/EW,not a claim that every original model fit was retrained. New prescribed
sensitivities,exact-objective,risk-matched,monthly risk-budget and ETF-only cases
were executed. All historical stock outcomes remain exploratory and inspected.

## Main findings from the executed evidence

At 10bps, original E2 raises frozen LambdaMART CAGR from25.71%to29.59% in S&P
and40.39%to48.18% in Nasdaq. It lowers forecast volatility,beta and tail loss,
but INCREASES weight HHI (S&P .100→.163;Nasdaq .100→.165) and maximum individual
variance contribution. This is a different covariance/risk exposure,not improved
stock ranking or improved diversification by concentration measures.

The benefit is not invariant. With126returns,S&P LambdaMART CAGR falls to23.19%;
the15%cap gives32.88%,but that is sensitivity evidence,not a selected replacement.
The exact PORTFOLIO downside objective gives25.55%S&P and48.26%Nasdaq:the S&P
advantage vanishes relative to equal25.71%,while Nasdaq remains similar to original
E2. The surrogate-versus-basket distinction is economically material.

After ex-ante volatility matching,E2 still has higher LambdaMART return in both
markets. Yet S&P matched EW has smaller realized drawdown29.50%than E2's31.83%.
There is no uniform risk superiority. Momentum's E2 underperformance is partly
lower ex-ante risk,but persists in Nasdaq even after matching. Costs erode E2's
relative period returns in all four contexts;they do not explain the sign reversal.

E2's LambdaMART relative gains are positive in22/35S&P and19/35Nasdaq periods;
top5absolute period differences account for37.2%/38.5%. Contributions are spread
beyond one month,but still concentrated and regime-dependent. In S&P,MRNA/AMD/VST
are large positive contributors to the E2–EW wealth gap;SMCI/SNDK/MU are large
negative ones. Nasdaq positive names includeAMAT/AVGO/INTC;negativeMU/SNDK/LRCX.
These are retrospective contribution identities,not causal explanations or signals.

Monthly ES controls reduce LambdaMART drawdown to19.75%S&P/20.07%Nasdaq,but CAGR
falls to8.49%/14.55%. Combining E2+ES gives20.61%/18.00%drawdown and13.39%/19.38%CAGR.
That trade-off must be compared with the simpler fixed50control,not presented as
learned loss anticipation. The warnings frequently stay on:all34monthly S&P E2
snapshots alarm under each threshold,onlyone precedes the defined next21-session
loss. High recall here is low specificity,not a demonstrated crash-warning system.

In separate ETF-only2022holding-year tests,50SPY/50SGOV loses8.90%versus9.57%
with zero-interestcash;50IEF loses16.08%. In recent history,gold performs strongly,
but its2022drawdown18.20%is larger than cash12.79%. Defensive assets do not provide
a universal safety improvement,and recent gold strength is not an asset-selection rule.

## Verified mathematical interpretation of E2

Original E2 minimizes mean((sum_i w_i min(r_i,0))^2),a negative-stock-comoment
surrogate. Actual portfolio downside minimizes mean(min(sum_i w_i r_i,0)^2).
For long-only weights the former upper-bounds the latter;they are not equivalent.
Opposing+10%/-10%stock returns can produce zero portfolio loss while the surrogate
still penalizes negative components. This is a terminology/objective distinction,
not evidence that the saved accounting results were false. Original E2 is preserved.

Raw return matrices,box feasibility and first-order optimality were independently
checked. Direct sum((wE2-wEW)*economic_stock_return) reproduces every zero-cost
period return difference,including documented cash exits. Net cost effects and
additive wealth differences are separate,not percentages improperly summed into CAGR.

| market | selector | wealth_gap | positive_periods | negative_periods | top5_absolute_period_share | mean_gross_period_difference | mean_relative_cost_effect |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ndx | frozen_L0 | 0.4585 | 19 | 16 | 0.3851 | 0.0037 | -0.0001 |
| ndx | momentum | -1.0728 | 14 | 21 | 0.5038 | -0.0114 | -0.0002 |
| sp500 | frozen_L0 | 0.1803 | 22 | 13 | 0.3716 | 0.0021 | -0.0002 |
| sp500 | momentum | -0.5596 | 13 | 22 | 0.4409 | -0.0050 | -0.0003 |

This table's wealth gap is E2 terminal wealth minus EW,from initial capital1.
Top-five absolute-period share measures concentration of absolute differences,
not a counterfactual deletion experiment. Negative values are preserved for momentum.
Actual security wealth differences including COST sum to the total wealth gap.

| market | selector | largest_positive | largest_negative |
| --- | --- | --- | --- |
| sp500 | frozen_L0 | MRNA.OQ;AMD.OQ;VST.N;COIN.OQ;KLAC.OQ | SMCI.OQ;SNDK.OQ;MU.OQ;COHR.N;LITE.OQ |
| sp500 | momentum | STX.OQ;HOOD.OQ;SMCI.OQ;FIX.N;TSLA.OQ | SNDK.OQ;WDC.OQ;PLTR.OQ;MU.OQ;NVDA.OQ |
| ndx | frozen_L0 | AMAT.OQ;AVGO.OQ;INTC.OQ;MRVL.OQ;ALAB.OQ | MU.OQ;SNDK.OQ;LRCX.OQ;DDOG.OQ;WDC.OQ |
| ndx | momentum | NFLX.OQ;ALAB.OQ;META.OQ;ZS.OQ;MSTR.OQ | MU.OQ;WDC.OQ;SNDK.OQ;STX.OQ;PLTR.OQ |

## Why weighting changes outcomes

| market | selector | allocation | vol | downside63 | es95 | hhi | beta252_native | max_variance_share | proxy_negative_moment | actual_downside_moment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ndx | frozen_L0 | E2 | 0.3360 | 0.2508 | 0.0446 | 0.1651 | 1.4103 | 0.2311 | 0.0002 | 0.0002 |
| ndx | frozen_L0 | EW | 0.3737 | 0.2763 | 0.0509 | 0.1000 | 1.6082 | 0.1479 | 0.0003 | 0.0003 |
| ndx | momentum | E2 | 0.3006 | 0.1979 | 0.0379 | 0.1709 | 1.2163 | 0.2351 | 0.0002 | 0.0001 |
| ndx | momentum | EW | 0.3641 | 0.2468 | 0.0476 | 0.1000 | 1.5372 | 0.1617 | 0.0003 | 0.0002 |
| sp500 | frozen_L0 | E2 | 0.2927 | 0.2483 | 0.0402 | 0.1633 | 1.4205 | 0.2400 | 0.0002 | 0.0002 |
| sp500 | frozen_L0 | EW | 0.3399 | 0.2770 | 0.0467 | 0.1000 | 1.7344 | 0.1860 | 0.0003 | 0.0002 |
| sp500 | momentum | E2 | 0.2897 | 0.1925 | 0.0358 | 0.1729 | 1.4211 | 0.2336 | 0.0002 | 0.0001 |
| sp500 | momentum | EW | 0.3484 | 0.2380 | 0.0455 | 0.1000 | 1.7913 | 0.1800 | 0.0002 | 0.0002 |

HHI,vol,beta,risk-share and tail changes distinguish concentration from covariance
exposure. The underlying names and unweighted correlations do not change at a given
decision;the weights do. Lower realized loss does not establish less concentration
or predictive skill. The stock_weight_effects and wealth_gap_attribution tables
identify overweight/underweight winners and losers without erasing difficult periods.
phase3_annual and concentration tables retain calendar variation and top1/5/10 shares.
They describe mechanisms in this sample,not economic causes or future advantage.

## Parameter,objective and cost sensitivity

Percent columns:total,CAGR,volatility,drawdown,cash fraction. Sharpe uses zero RF.
Stock rows use Nov1,2023–Oct1,2026,35holdings,unchanged Top10,next-close,zero cash yield.

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | frozen_L0_short126 | 83.6910 | 23.1887 | 34.1437 | -36.4286 | 0.7840 | 0.0000 |
| sp500 | frozen_L0_cap15 | 129.0881 | 32.8819 | 33.8886 | -29.7139 | 1.0125 | 0.0000 |
| sp500 | frozen_L0_exact_portfolio | 94.1392 | 25.5482 | 33.8782 | -33.1288 | 0.8441 | 0.0000 |
| sp500 | momentum_short126 | 220.0821 | 49.0333 | 36.7574 | -34.2256 | 1.2760 | 0.0000 |
| sp500 | momentum_cap15 | 258.2507 | 54.9040 | 38.6364 | -33.1987 | 1.3328 | 0.0000 |
| sp500 | momentum_exact_portfolio | 211.4227 | 47.6381 | 36.1635 | -32.0211 | 1.2647 | 0.0000 |
| ndx | frozen_L0_short126 | 220.9088 | 49.1652 | 38.3287 | -30.0684 | 1.2406 | 0.0000 |
| ndx | frozen_L0_cap15 | 237.7664 | 51.8075 | 38.9861 | -34.0830 | 1.2718 | 0.0000 |
| ndx | frozen_L0_exact_portfolio | 215.2517 | 48.2581 | 38.0802 | -31.0928 | 1.2303 | 0.0000 |
| ndx | momentum_short126 | 120.5679 | 31.1658 | 38.0122 | -34.9504 | 0.9078 | 0.3058 |
| ndx | momentum_cap15 | 185.1032 | 43.2341 | 39.7986 | -37.0227 | 1.1072 | 0.2295 |
| ndx | momentum_exact_portfolio | 158.3339 | 38.4716 | 37.8695 | -36.3188 | 1.0542 | 0.3022 |
| sp500 | momentum_full | 273.8005 | 57.1778 | 42.3542 | -36.7501 | 1.2862 | 0.0000 |
| sp500 | frozen_L0_full | 94.8762 | 25.7115 | 36.9738 | -33.4985 | 0.8066 | 0.0000 |
| ndx | momentum_full | 256.8981 | 54.7032 | 43.4450 | -39.1749 | 1.2275 | 0.1514 |
| ndx | frozen_L0_full | 168.8903 | 40.3867 | 40.9654 | -40.7768 | 1.0374 | 0.0000 |
| sp500 | momentum_E2_semivariance | 217.8420 | 48.6748 | 36.2903 | -32.8126 | 1.2809 | 0.0000 |
| sp500 | frozen_L0_E2_semivariance | 112.9078 | 29.5853 | 33.9632 | -31.8296 | 0.9365 | 0.0000 |
| ndx | momentum_E2_semivariance | 149.6204 | 36.8517 | 37.9683 | -36.3083 | 1.0211 | 0.3020 |
| ndx | frozen_L0_E2_semivariance | 214.7394 | 48.1754 | 38.3678 | -30.7034 | 1.2225 | 0.0000 |

All0/10/25bps cases are in all_comparisons.csv. Short126 and cap15 are prescribed
sensitivity checks,not new parameters selected from final profit. Exact_portfolio
tests the actual basket downside objective under the same bounds. No favorable
variant replaces original E2. Across0/10/25bps,the original E2 minus EW CAGR
advantage stays positive for LambdaMART (S&P4.28/3.87/3.29percentage points;
Nasdaq8.14/7.79/7.28),and negative for momentum(S&P−8.11/−8.50/−9.07;
Nasdaq−17.64/−17.85/−18.17). The sign is cost-robust within these settings,
not parameter-robust or independently confirmed. Results beyond this window are NOT established.

## Matching a known risk proxy

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | frozen_L0_ew_riskmatch | 74.6296 | 21.0699 | 32.1667 | -29.5035 | 0.7581 | 14.3651 |
| sp500 | frozen_L0_e2_riskmatch | 112.3116 | 29.4608 | 33.9302 | -31.8296 | 0.9343 | 0.0529 |
| sp500 | momentum_ew_riskmatch | 212.6263 | 47.8335 | 35.5535 | -33.3825 | 1.2841 | 17.9171 |
| sp500 | momentum_e2_riskmatch | 217.8420 | 48.6748 | 36.2903 | -32.8126 | 1.2809 | 0.0000 |
| ndx | frozen_L0_ew_riskmatch | 144.9371 | 35.9657 | 36.8645 | -36.9842 | 1.0224 | 9.5938 |
| ndx | frozen_L0_e2_riskmatch | 214.6737 | 48.1648 | 38.3659 | -30.7034 | 1.2224 | 0.0256 |
| ndx | momentum_ew_riskmatch | 166.8102 | 40.0133 | 37.1342 | -36.8144 | 1.0973 | 17.8516 |
| ndx | momentum_e2_riskmatch | 149.6204 | 36.8517 | 37.9683 | -36.3083 | 1.0211 | 0.3020 |

Both allocations are scaled down to the smaller contemporaneous252-return estimated
volatility;neither receives leverage. This matches the ex-ante estimator at each
decision,not realized future risk. Residual realized volatility,beta,turnover or
concentration differences remain. Do not claim causal alpha or perfectly matched risk.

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

## Data repair and validity boundaries

Biogen's official June9,2023 notice states Nasdaq halted trading. The archived Yahoo
record reports flat OHLC308.88,matching June8,with volume8100. That does not certify
a normally executable closing price. The LSEG gap must not be silently overwritten
with that vendor mark or a fabricated sale. Its longer2022–23 momentum path stays
blocked;no period is skipped. The issuer notice was readable through web access,
while direct archive download returned403;that failure is retained. No access bypass.

No stock dividends,total-return adjustment certification,dated identity or missing
terminal recovery is invented. New ETF availability does not repair the complete
stock universe or historical labels. Broader membership,return and exit limitations
remain. No pristine holdout was identified and the newly downloaded November ETF
observations are not independent stock-model validation. The prospective protocol is
frozen but NOT STARTED:updated stock/member/action data and timestamped future
predictions are needed before any prospective outcome can be reported.

## Verification

{
  "run": "artifacts/phase4/20261109T084436281497Z",
  "phase3_artifact_hashes_verified": 1486,
  "phase3_E2_EW_ledgers": 24,
  "phase3_weight_risk_checks": 280,
  "new_complete_ledgers": 144,
  "new_order_checks": 1519,
  "daily_portfolio_observations": 5848,
  "frozen_files_verified": 2953,
  "max_wealth_error": 9.769962616701378e-15,
  "phase3_actual_selection_target_checks": 840,
  "new_independent_weight_checks": 1190
}

All new ledgers and focused old E2/EW ledgers reconcile shares,cash,costs and events.
Future-price isolation,objective distinction,convex optimizer feasibility,tail
contribution sums and ETF distribution gates have regression tests. Test count and
execution logs are in tests.log. No model,source snapshot,prior artifact or application
default is changed. Passing tests supports implementation correctness,not investing skill.
The first review finished financial checks but stopped because the report module was
not yet present. Its trace is preserved;reporting resumed from verified artifacts
without repeating completed experiments or modifying returns.

## Academic claims and decision

Supported:descriptive within-window comparisons,verified objective/accounting mechanics,
observed sensitivity,contribution/risk changes,and provider-convention defensive
comparisons. Unsupported:optimal portfolios,causal explanations,certified stock total
returns,learned crash prediction,universal safe havens or independent confirmation.
Original E2 remains a comparator;no sensitivity or integrated winner is promoted.
Further work must prioritize new reconciled outcomes and return/identity/tradeability
evidence rather than another final-window search. The prospective protocol separates
ranking,weighting and exposure and forbids backdated predictions.

Sources supporting conventions/evidence,not strategy performance:
- [SGOV issuer facts and latestclose](https://www.ishares.com/us/products/314116/ishares-0-3-month-treasury-bond-etf-fund).
- [SPY issuer pricing and distributions](https://www.ssga.com/us/en/individual/etfs/state-street-spdr-sp-500-etf-trust-spy).
- [Treasury bill yield methodology](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_bill_rates).
- [Biogen June9 trading-halt notice](https://investors.biogen.com/node/26871/pdf).

## Reproduction

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase4 run
.venv/bin/python -m lab.phase4 review RUN_PATH
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests
.venv/bin/python -m streamlit run app.py
```

The runner reads the archived source snapshots;it does not redownload or silently
revise prices. It prints a fresh isolated path. The reviewer does not fit models.
Current run:`artifacts/phase4/20261109T084436281497Z`. Sources,configs,all outcomes/failures,data hashes,
figures and environment/provenance are preserved. Application defaults remain unchanged.
