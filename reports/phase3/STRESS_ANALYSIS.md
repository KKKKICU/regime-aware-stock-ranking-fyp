# Phase3 stress and recovery evidence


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
