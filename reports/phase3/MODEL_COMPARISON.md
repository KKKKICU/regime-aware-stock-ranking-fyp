# Phase3 model and allocation comparison


Recentwindow Nov1,2023–Oct1,2026;35monthlyholdingperiods,original PIT candidates,
Top10 equal weights,next close,costs0/10/25bps. Figures below are percent,except
Sharpe. C1 alone adds four past path features; C2 alone changes the learning target.
The linear Huber is distinct from the earlier boosted pseudo-Huber experiment.

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ndx | B1_huber | 138.1461 | 34.6609 | 36.4591 | -33.2627 | 1.0025 | 0.0841 |
| ndx | B2_gated_blend | 141.5190 | 35.3119 | 42.5580 | -39.5907 | 0.9270 | 0.0000 |
| ndx | C1_path_ridge | 125.4100 | 32.1463 | 41.4531 | -40.1555 | 0.8830 | 0.0000 |
| ndx | C2_risk_target | 163.8347 | 39.4759 | 44.0519 | -39.1101 | 0.9790 | 0.0000 |
| sp500 | B1_huber | 123.4485 | 31.7508 | 32.1505 | -28.9897 | 1.0223 | 0.0000 |
| sp500 | B2_gated_blend | 82.4271 | 22.8974 | 36.6431 | -37.7468 | 0.7483 | 0.0000 |
| sp500 | C1_path_ridge | 98.8821 | 26.5918 | 34.9724 | -32.4341 | 0.8519 | 0.0000 |
| sp500 | C2_risk_target | 136.5935 | 34.3591 | 43.6110 | -37.5950 | 0.8987 | 0.0000 |
| sp500 | P2_RIDGE | 165.9761 | 39.8631 | 37.9479 | -31.9827 | 1.0786 | 0.0000 |
| sp500 | momentum | 273.8005 | 57.1778 | 42.3542 | -36.7501 | 1.2862 | 0.0000 |
| sp500 | multi_momentum | 221.1873 | 49.2096 | 36.0678 | -40.7787 | 1.2965 | 0.0000 |
| sp500 | frozen_L0 | 94.8762 | 25.7115 | 36.9738 | -33.4985 | 0.8066 | 0.0000 |
| sp500 | benchmark | 80.7231 | 22.5025 | 15.0185 | -18.9022 | 1.4337 | 0.0000 |
| ndx | P2_RIDGE | 157.4404 | 38.3072 | 43.3349 | -40.9954 | 0.9687 | 0.0000 |
| ndx | momentum | 256.8981 | 54.7032 | 43.4450 | -39.1749 | 1.2275 | 0.1514 |
| ndx | multi_momentum | 255.2520 | 54.4581 | 38.9769 | -41.4533 | 1.3165 | 0.0000 |
| ndx | frozen_L0 | 168.8903 | 40.3867 | 40.9654 | -40.7768 | 1.0374 | 0.0000 |
| ndx | benchmark | 107.7824 | 28.5069 | 20.5517 | -22.9315 | 1.3294 | 0.0000 |

Huber lowers drawdown versus ordinary Ridge in both markets but sacrifices return;
it is a useful risk/return comparator,not a return winner. Added path information
does not improve Ridge here. Normalizing the target by known volatility does not
guarantee a lower-risk portfolio; S&P C2 drawdown is37.60%. The earlier-gated blend
does not improve frozen LambdaMART's full-window return in either market. Gate
decisions and ranking metrics remain visible,including inactive fallback periods.

Ranking quality is evaluated separately in ranking.csv,with common five-grade linear
and exponential NDCG10,RankIC and observed later-best10 capture. Relevance scores and
risk-normalized outputs are not calibrated percentage-return forecasts. Existing
Phase2 Ridge remains a stronger new S&P stock-return comparator than these variants;
the original momentum controls still lead observed return. No test-period winner
was used to select new parameters.

| market | strategy | rank_ic | linear_ndcg10 | exponential_ndcg10 |
| --- | --- | --- | --- | --- |
| sp500 | B1_huber | 0.0035 | 0.5164 | 0.4086 |
| sp500 | C1_path_ridge | 0.0173 | 0.5239 | 0.4369 |
| sp500 | C2_risk_target | 0.0333 | 0.5355 | 0.4529 |
| sp500 | B2_gated_blend | 0.0252 | 0.5010 | 0.4136 |
| ndx | B1_huber | 0.0089 | 0.5377 | 0.3842 |
| ndx | C1_path_ridge | 0.0216 | 0.5272 | 0.4100 |
| ndx | C2_risk_target | 0.0312 | 0.5392 | 0.4260 |
| ndx | B2_gated_blend | 0.0084 | 0.5201 | 0.4203 |
| sp500 | P2_RIDGE | 0.0164 | 0.5350 | 0.4485 |
| sp500 | frozen_L0 | 0.0326 | 0.5027 | 0.4141 |
| sp500 | momentum | 0.0337 | 0.5870 | 0.5021 |
| sp500 | multi_momentum | 0.0280 | 0.5552 | 0.4500 |
| ndx | P2_RIDGE | 0.0160 | 0.5349 | 0.4251 |
| ndx | frozen_L0 | 0.0187 | 0.5305 | 0.4226 |
| ndx | momentum | 0.0427 | 0.5703 | 0.4667 |
| ndx | multi_momentum | 0.0470 | 0.5552 | 0.4408 |

Simple momentum leads common top-focused NDCG in both markets; Nasdaq multi-momentum
has higher broad RankIC. Among the new primary definitions,C2 improves RankIC and NDCG
relative to ordinary Ridge,but its S&P drawdown is worse and return lower. Better rank
diagnostics therefore do not establish a better economic decision or reliable risk cap.

## Unchanged rankings, different allocation

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ndx | frozen_L0_E1_cluster | 112.4143 | 29.4822 | 40.1387 | -39.1834 | 0.8474 | 0.0000 |
| ndx | frozen_L0_E2_semivariance | 214.7394 | 48.1754 | 38.3678 | -30.7034 | 1.2225 | 0.0000 |
| ndx | momentum_E1_cluster | 181.9464 | 42.6882 | 42.0580 | -40.7622 | 1.0603 | 0.3035 |
| ndx | momentum_E2_semivariance | 149.6204 | 36.8517 | 37.9683 | -36.3083 | 1.0211 | 0.3020 |
| sp500 | frozen_L0_E1_cluster | 75.0056 | 21.1592 | 35.8591 | -35.5571 | 0.7167 | 0.0000 |
| sp500 | frozen_L0_E2_semivariance | 112.9078 | 29.5853 | 33.9632 | -31.8296 | 0.9365 | 0.0000 |
| sp500 | momentum_E1_cluster | 210.5129 | 47.4900 | 40.3972 | -35.6366 | 1.1699 | 0.0000 |
| sp500 | momentum_E2_semivariance | 217.8420 | 48.6748 | 36.2903 | -32.8126 | 1.2809 | 0.0000 |

E2 uses the past252 uncentered negative-return second moment and the existing bounded
minimum-variance solver (1%–20%). S&P LambdaMART CAGR improves25.71%→29.59%,drawdown
33.50%→31.83%;Nasdaq40.39%→48.18%,drawdown40.78%→30.70%. Its rankings and Top10 are
unchanged. This is portfolio construction evidence,not evidence of better predictive
accuracy. Nasdaq E2 Sharpe is about1.22,close to momentum1.23 and below native index1.33.

Momentum E2 sacrifices return in both markets; clustering E1 also fails to establish
a consistent improvement. E1 allocates equal CAPITAL to three correlation groups,
with a20%stock cap; it is not risk parity. The descriptive cluster is only useful if
its downstream allocation works,and these outcomes do not show generic value.
RETAIN PROVISIONALLY E2 on frozen LambdaMART as a research comparator; no default promotion.
Paired six-month-block monthly excess intervals include zero for E2 in both markets:
approximately[-0.90,+1.41]percentage points in S&P and[-1.28,+1.62]inNasdaq. This is
descriptive uncertainty from35inspected months,not independent confirmation or an
adjusted significance test. Full comparisons against the correct unchanged controls
are in paired_uncertainty.csv. Independent raw negative-second-moment calculations
and1%–20%bounds are checked for all280allocation decisions in allocation_sanity.csv.
Concentration persists: E2 top1/5/10 securities explain21.50%/64.99%/100.57%of S&P net
gain and16.49%/65.16%/101.55%of Nasdaq netgain. Values above100% reflect offsets from
losers/costs,not weights. S&P's largest profit share increases despite lower drawdown.
Position caps therefore do not establish diversified realized profits.

![S&P allocation and rolling risk](figures/sp500_allocation.png)
![Nasdaq allocation and rolling risk](figures/ndx_allocation.png)
