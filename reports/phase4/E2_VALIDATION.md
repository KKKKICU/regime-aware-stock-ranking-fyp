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
