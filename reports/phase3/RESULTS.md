# Phase 3 executive research report — 2026-11-08

## Executive finding

Twelve primary hypotheses and one bounded stress-transfer follow-up were executed.
Stock prediction remains difficult: none of the new predictive definitions beats the
strong momentum controls on the common recent period. The strongest new positive
finding is DOWNSIDE-SEMIVARIANCE SIZING of unchanged LambdaMART selections,not a new
ranking model. It improves the observed LambdaMART return/drawdown tradeoff in BOTH
markets. It does not similarly improve momentum and is not independently confirmed.

Broad-market risk filters do not prevent the recent momentum portfolio's worst loss.
They react to market conditions,which need not identify concentrated stock-basket
deterioration. In2022,constant lower exposure is a strong control; learned market-loss
gates do not activate and their supposed ML protection is exactly a trend fallback.
No universal winning strategy or reliable crash predictor is established.

All new evidence is exploratory LSEG PriceClose plus documented economic events,
not total returns,an investable fund comparison or independent confirmation. Existing
LambdaMART/Ridge/momentum definitions and application defaults remain unchanged.

## What ran and why

PLAN.md records12 hypotheses before outcomes: robust linear loss;four trailing path
features;decision-known-risk-normalized target;earlier-gated Ridge/Lambda ensemble;
equal-capital correlation clusters;downside semivariance allocation;monthly/daily
market trend;breadth hysteresis;market drawdown hysteresis;trend/breadth agreement;
earlier-gated market-loss logistic. FOLLOWUP_PLAN records the sole second round.
No new boosting library,deep sequence search,news API,paid data or leverage was added.
Previously completed experiments were reviewed rather than renamed and repeated.
Execution was CPU-only with BLAS/OpenMP limited to two threads on the existing8GB
Mac environment. There are96stock and28market saved fits;28stock fits were recovered
from checkpoints,not repeated. Phase3 peak process RSS was not instrumented and is
not claimed from Phase2's separate memory measurement. Installed versions and
per-stock-fit timings are preserved in registration and model_inventory.json.

## Matched stock selection,10bps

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

## Recent defensive exposure comparison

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

## 2022–23 market stress: actual supported replay

![Recent S&P momentum risk controls](figures/sp500_recent_momentum.png)

Frozen stock LambdaMART is NOT executable in2022 under its unchanged nested history.
No later model is backcast. Native indexes,observed membership/breadth,transparent
monthly momentum and the newly declared36+12month market head can be tested.
The market head has one observation permonth,not hundreds of independent stock copies.

Jan3,2022–Jan2,2024 native-index outcomes:

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ndx | native_agreement_daily | 6.0736 | 2.9983 | 13.2156 | -22.2335 | 0.2900 | 50.3984 |
| ndx | native_breadth_daily | 21.7480 | 10.3618 | 12.9363 | -12.9401 | 0.8283 | 50.7968 |
| ndx | native_drawdown_daily | 5.7978 | 2.8640 | 16.1924 | -24.2265 | 0.2556 | 31.3125 |
| ndx | native_fixed50 | 1.6672 | 0.8319 | 13.0741 | -18.8837 | 0.1287 | 50.1342 |
| ndx | native_full | 0.1554 | 0.0778 | 26.4019 | -35.3483 | 0.1348 | 0.0000 |
| ndx | native_learned_monthly | 21.4336 | 10.2189 | 13.3574 | -15.2265 | 0.7965 | 50.0000 |
| ndx | native_trend_daily | 6.0736 | 2.9983 | 13.2156 | -22.2335 | 0.2900 | 50.3984 |
| ndx | native_trend_monthly | 21.4336 | 10.2189 | 13.3574 | -15.2265 | 0.7965 | 50.0000 |
| sp500 | native_agreement_daily | -17.8916 | -9.4047 | 9.4664 | -24.6639 | -0.9978 | 51.5936 |
| sp500 | native_breadth_daily | -8.7304 | -4.4739 | 8.8146 | -12.4539 | -0.4762 | 64.1434 |
| sp500 | native_drawdown_daily | -2.9022 | -1.4648 | 14.2107 | -21.0672 | -0.0330 | 24.2420 |
| sp500 | native_fixed50 | 0.2009 | 0.1006 | 9.6611 | -13.3174 | 0.0587 | 50.1008 |
| sp500 | native_full | -1.2190 | -0.6126 | 19.4544 | -25.4996 | 0.0655 | 0.0000 |
| sp500 | native_learned_monthly | -18.9757 | -10.0060 | 11.8186 | -28.4417 | -0.8344 | 42.2311 |
| sp500 | native_trend_daily | -13.5712 | -7.0468 | 9.9055 | -24.6639 | -0.6895 | 47.2112 |
| sp500 | native_trend_monthly | -18.9757 | -10.0060 | 11.8186 | -28.4417 | -0.8344 | 42.2311 |

Native S&P trend protection is not robust: monthly MA200 loses18.98% with28.44%maxDD,
versus full-1.22%/25.50%DD; it misses recovery. Nasdaq monthly trend gains21.43% with
15.23%DD versus full+0.16%/35.35%DD. Breadth's better Nasdaq behavior is a descriptive
context-dependent result,not a universal crash-warning rule. Daily intervention is
not consistently better than monthly. Both learned stress gates fail earlier validation
for2021/22/23,so learned_monthly EXACTLY uses the MA200fallback,not learned protection.

Longer stock-rule context:

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ndx | multi_momentum | -10.8944 | -5.6155 | 22.5085 | -28.8686 | -0.1446 | 0.0000 |
| sp500 | momentum | 27.4152 | 12.9065 | 30.3905 | -24.3124 | 0.5530 | 0.0000 |
| sp500 | multi_momentum | -18.1157 | -9.5287 | 26.9250 | -38.1894 | -0.2374 | 0.2924 |

Nasdaq simple momentum2022–23 stopsJun9,2023 on BIIB's missing close at ALL costs.
Three independently reconciled prefixes are saved; there is no full-period return,
last-price fill,stock deletion or restart after the gap. Other older SBNY/FRC/SIVB,
ESRX and identity/action limitations remain; a completed selected path does not resolve
all possible constituent histories.

## One fixed-rule follow-up on actual2022 momentum baskets

![Nasdaq native-index stress paths](figures/ndx_stress2022_native.png)

The question was transfer from native-market signals to stock decisions,not another
threshold search. Jan3,2022–Jan3,2023 is the predeclared2022monthly holding-year,
with a next-January endpoint; it is not exactly a Jan1–Dec31total-return statistic.
Both markets use identical dates,cash assumptions and unchanged policies. No new fits.

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | momentum_full | 1.6862 | 1.6874 | 37.6140 | -24.3124 | 0.2334 | 0.0000 |
| sp500 | momentum_fixed50 | 2.0651 | 2.0665 | 18.6931 | -12.5518 | 0.2029 | 50.1306 |
| sp500 | momentum_trend_monthly | -17.7474 | -17.7584 | 19.0867 | -20.7169 | -0.9276 | 67.8571 |
| sp500 | momentum_trend_daily | -22.4838 | -22.4974 | 12.0720 | -24.4787 | -2.0480 | 84.5238 |
| sp500 | momentum_breadth_daily | -17.0581 | -17.0687 | 13.2348 | -20.0524 | -1.3461 | 82.9365 |
| sp500 | momentum_learned_monthly | -17.7474 | -17.7584 | 19.0867 | -20.7169 | -0.9276 | 67.8571 |
| ndx | momentum_full | -35.6017 | -35.6211 | 33.8176 | -37.9662 | -1.1309 | 0.0000 |
| ndx | momentum_fixed50 | -18.9774 | -18.9890 | 16.4505 | -20.4994 | -1.1966 | 50.7011 |
| ndx | momentum_trend_monthly | -15.8579 | -15.8679 | 13.4828 | -23.5211 | -1.2121 | 92.0635 |
| ndx | momentum_trend_daily | -22.9895 | -23.0032 | 11.8234 | -22.9895 | -2.1478 | 93.2540 |
| ndx | momentum_breadth_daily | -16.9302 | -16.9407 | 10.2026 | -17.5590 | -1.7652 | 94.4444 |
| ndx | momentum_learned_monthly | -15.8579 | -15.8679 | 13.4828 | -23.5211 | -1.2121 | 92.0635 |

S&P momentum itself gains1.69% despite the bear market; monthly/daily trend versions
lose17.75%/22.48%. The broad market's weakness does not imply selling the selected
stocks helps. Nasdaq momentum loses35.60%;fixed50 loses18.98%,monthly trend15.86%,
breadth16.93%. Breadth sits about94%cash; reduced losses cannot be credited solely
to superior prediction. Monthly trend still has23.52%DD versus fixed50's20.50%.
Learned policies again equal trend fallback. First defensive execution dates,actual
nonzero orders and cash opportunity costs are saved,not interpreted as foresight.
This calendar replay does not erase the separate incomplete2022–23 Nasdaq chain.

![S&P actual momentum2022 replay](figures/sp500_followup2022.png)
![Nasdaq actual momentum2022 replay](figures/ndx_followup2022.png)

## Diagnoses, missed upside and robustness

Momentum leads via persistent winners,market exposure,selection and lower turnover;
their causal contributions cannot be uniquely separated. Previous forensic analysis
concerns original A on its older24-period window,not automatically the later L0.
Phase2 showed different Ridge/Lambda holdings and weak prediction MSE gains. This
campaign adds evidence that loss function,extra path features and risk normalization
do not automatically fix generalization. Extra indicators remain derived from the
same prices; feature-correlation files document redundancy,not causal selection.

Market breadth and correlation snapshots in stress_correlations.csv use only members
and observed trailing prices. Constituents can change between dates; these summaries
do not establish a causal explanation or a predictive sector rotation signal. Dated
sector/fundamental/news histories are missing,so such explanations remain unavailable.
Observed mean cross-stock63-session correlation rises from0.279 to0.474 in S&P and
0.259 to0.529 in Nasdaq betweenDec2021 andJun2022. The2026June/July snapshots are
much lower. These are contemporaneous changing-universe diagnostics,not proof that
correlation could have forecast either loss before it occurred.

Opportunity_cost.csv reports losing full-investment months improved AND profitable
months missed. Annual tables include complete2024/25 and partial2023/26; drawdown
peak/trough/recovery,underwater duration,Sortino/Calmar and daily95%tailmean are in
all_comparisons.csv. Tailmeans are descriptive small-sample quantities,not reliable
tail-risk forecasts. Risk filters can miss recoveries,incur false alarms or react too
late. Signal plots show observable reactive decisions,not hindsight-labelled crises.

Delay2 and MA150/250 perturbations were specified before primary outcomes and are
saved in scopes delay/sensitivity. They are sensitivity evidence,not replacement
settings chosen from this report. Higher costs and different exposures are disclosed;
there is no final-test optimized exposure matching or claim of causal alpha.

| market | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | mean_cash_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ndx | native_MA150 | 10.6246 | 5.1892 | 13.1213 | -16.2962 | 0.4518 | 50.3984 |
| ndx | native_MA250 | -7.5477 | -3.8557 | 12.8561 | -30.0354 | -0.2420 | 52.3904 |
| sp500 | frozen_L0_trend_daily_delay2 | 47.6611 | 14.3013 | 32.5915 | -29.4537 | 0.5755 | 8.2079 |
| sp500 | momentum_trend_daily_delay2 | 156.5497 | 38.1429 | 38.8753 | -36.9779 | 1.0308 | 7.9343 |
| sp500 | native_MA150 | -12.7106 | -6.5843 | 10.3326 | -23.5411 | -0.6087 | 44.8207 |
| sp500 | native_MA250 | -13.5650 | -7.0435 | 10.0891 | -23.9384 | -0.6748 | 47.8088 |

Nasdaq native MA150/200/250 stress cumulative returns differ materially,+10.62%/+6.07%/
-7.55%; MA250 changes the sign. Two-session delay changes return and worsens drawdown
in the tested recent S&P cases. These do not justify choosing the best delay/MA after
the fact. Market stress recovery and execution assumptions matter.

## Verification and limitations

Primary verification:

{
  "run": "artifacts/phase3/20261108T135314297444Z",
  "stock_model_replays": 96,
  "market_model_replays": 28,
  "state_checks": 8,
  "complete_ledgers": 207,
  "reconciled_prefixes": 3,
  "order_checks": 2551,
  "frozen_control_matches": 12,
  "frozen_files_verified": 1791,
  "artifact_hashes_verified": 1484,
  "max_score_error": 0.0,
  "max_wealth_error": 8.43769498715119e-15
}

Follow-up verification:

{
  "run": "artifacts/phase3_followup/20261108T140215672528Z",
  "complete_ledgers": 36,
  "actual_order_checks": 501,
  "input_hashes_verified": 9,
  "max_wealth_error": 1.7763568394002505e-15,
  "new_fits": 0
}

203tests pass (191baseline+12new),including next-close cash sale/restoration,member
departure blocks,static merger-cash preservation,delay common start,past-only path/
state calculations,native model/target isolation,and algebraic cached Ridge recovery.
All96stock and28market native models replay;207primary and36followup complete ledgers,
plus3blocked prefixes,reconcile. Frozen full-control paths match at all three costs.
No price source,approved ranker,original data or prior valid artifact was changed.

Failed/interrupted attempts and corrections are described in DESIGN_CLARIFICATIONS:
duplicate result-field serialization;static-control merger cash;checkpointed fit reuse.
A slow review was interrupted and replaced with direct independent one-date raw-state
calculations; the trace remains. None of these selects a better return or hides a data
failure. All primary results were independently reviewed after fixes.
An allocation figure initially referenced the S&P benchmark folder name in Nasdaq;
the export path was corrected to native_benchmark. Its failed report trace is retained,
with no model,ledger or financial result change.

No usable untouched holdout is identified. Existing history is exploratory. PriceClose
adjustment/dividend/share-unit conventions,dated identity,missing labels and membership
transitions remain provisional. Missing labels may exclude troubled securities from
ranking diagnostics even where economic exits complete. Future publication-aware
fundamentals/news,defensive ETF histories and historical cash rates were not invented.
Legacy SPY adjusted-price files exist but are not silently joined to LSEG price-only
stocks;no matched ETF-total-return superiority claim follows.

## Integration decisions / next evidence

- Best observed recent return remains simple momentum; risk and concentration remain high.
- No new ranking model uniformly beats the existing strong controls.
- E2 LambdaMART sizing is the strongest new allocation comparator,with useful observed
  risk/return improvements in both markets; independent confirmation remains missing.
- Fixed lower exposure is a strong transparent downside control; market timing is
  instrument- and period-sensitive. No market-loss ML crash-warning skill is established.
- No best integrated strategy is declared: the best-looking allocation and exposure
  components were NOT stacked after inspecting outcomes. No app default changed.
- Preserve all negatives;do not expand parameter searches. The next strong evidence is
  frozen prospective/new reconciled outcomes,plus missing terminal/identity/return data.
  Approved LambdaMART remains central; successful comparison and honest negative results
  advance the FYP without claiming a reliable production investment system.

## Reproduce

From repository root with existing environment:

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 .venv/bin/python -m lab.phase3 run
.venv/bin/python -m lab.phase3 review PRIMARY_RUN
.venv/bin/python -m lab.phase3_followup PRIMARY_RUN
.venv/bin/python -m lab.phase3_report PRIMARY_RUN FOLLOWUP_RUN
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The runners print fresh paths. Optional existing interrupted-run argument to phase3run
reuses only verified completed models;no need to restart completed research. Review and
report never train. A writable MPLCONFIGDIR avoids harmless font-cache warnings.
Primary `artifacts/phase3/20261108T135314297444Z`;follow-up `artifacts/phase3_followup/20261108T140215672528Z`.
Exact sources/configurations/package versions/input hashes,case register,costs,failures,
saved models/decisions,figures and commands are preserved. Official sources motivating
Huber/trend controls are linked in PLAN; they do not validate these particular outcomes.
