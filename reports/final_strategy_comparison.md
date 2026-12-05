# Final strategy comparison — 2026-10-15

All new values are price-close based, 10 bps, matched within market. A is frozen repository methodology with reviewed event accounting; material report/code differences remain disclosed. Percentages below are stored as decimal fractions.

## Table 1 — original frozen rankings and controls

| market | strategy | terminal_wealth | cagr | annual_vol | max_drawdown | sum_gross_turnover | total_cost | beta | tracking_error | information_ratio |
|---|---|---|---|---|---|---|---|---|---|---|
| sp500 | fixed | 1.03163 | 0.01042 | 0.20765 | -0.29425 | 15.62842 | 0.01624 | 0.93006 | 0.15506 | -1.00054 |
| sp500 | adaptive | 1.06178 | 0.02016 | 0.21089 | -0.27091 | 16.62309 | 0.01738 | 0.95164 | 0.15634 | -0.92634 |
| sp500 | momentum_matched | 2.23874 | 0.30778 | 0.31299 | -0.33054 | 25.96116 | 0.03478 | 1.60711 | 0.22104 | 0.59635 |
| sp500 | heuristic_matched | 1.27753 | 0.08497 | 0.14918 | -0.13716 | 42.91358 | 0.04573 | 0.622 | 0.12978 | -0.72395 |
| sp500 | allocation | 1.0439 | 0.01441 | 0.18355 | -0.1952 | 19.96859 | 0.01975 | 0.72937 | 0.15335 | -1.0163 |
| sp500 | exposure | 1.06322 | 0.02062 | 0.15198 | -0.23233 | 11.01291 | 0.01159 | 0.75037 | 0.10952 | -1.41574 |
| sp500 | benchmark | 1.69194 | 0.19136 | 0.14892 | -0.18902 | 0.999 | 0.001 | 1.0 | 0.0 | 0.0 |
| ndx | fixed | 1.18638 | 0.08902 | 0.25385 | -0.23696 | 17.22035 | 0.01608 | 1.01757 | 0.13717 | -0.74109 |
| ndx | adaptive | 1.17564 | 0.08409 | 0.26338 | -0.22192 | 16.32175 | 0.01531 | 1.05071 | 0.1443 | -0.71873 |
| ndx | lambdamart | 1.12781 | 0.06185 | 0.28862 | -0.36071 | 35.6893 | 0.03593 | 1.14178 | 0.16348 | -0.72183 |
| ndx | momentum_matched | 1.61136 | 0.26877 | 0.36043 | -0.36839 | 13.32705 | 0.01571 | 1.46232 | 0.21232 | 0.40079 |
| ndx | allocation | 0.97792 | -0.01108 | 0.22149 | -0.20988 | 20.1538 | 0.01924 | 0.7586 | 0.16205 | -1.2726 |
| ndx | exposure | 1.08474 | 0.04142 | 0.17326 | -0.19399 | 10.23686 | 0.00977 | 0.71945 | 0.10331 | -1.58556 |
| ndx | benchmark | 1.48246 | 0.21707 | 0.20994 | -0.22931 | 0.999 | 0.001 | 1.0 | 0.0 | 0.0 |

Incomplete controls (no terminal wealth):

| market | strategy | error |
|---|---|---|
| sp500 | lambdamart | 2023-03-13 missing held/execution price: ['SBNY.OQ^C23'] |
| sp500 | universe_matched | 2023-03-10 missing held/execution price: ['SIVB.OQ^C23'] |
| ndx | universe_matched | Missing successor price: AZN.N at 2026-02-02 |
| ndx | heuristic_matched | Missing successor price: AZN.N at 2026-02-02 |

Equal-weight universe uses eligible members and remains blocked, not omitted from the comparison. S&P heuristic completes; Nasdaq heuristic remains blocked at AZN. Allocation/exposure are preserved existing separate experiments, not substitutes for ranking or the report’s exact RQ2 regime.

## Table 2 — exit-accounting sensitivity

Original strict A: both LambdaMART ledgers incomplete (SBNY/SPLK). Reviewed event A: Nasdaq complete, S&P incomplete.

| market | mode | status | terminal_wealth | error |
|---|---|---|---|---|
| sp500 | empirical_nasdaq_55 | INCOMPLETE | unavailable | 2023-05-01 missing held/execution price: ['FRC.N^E23'] |
| ndx | empirical_nasdaq_55 | COMPLETE | 1.1278095127630983 |  |
| sp500 | conservative_zero | INCOMPLETE | unavailable | 2023-05-01 scheduled purchase of terminated security: ['FRC.N^E23'] |
| ndx | conservative_zero | COMPLETE | 1.1278095127630983 |  |

## Table 3 — newcomer robustness

| market | experiment | terminal_wealth | cagr | annual_vol | max_drawdown | sum_gross_turnover | total_cost | rank_ic | ndcg10 |
|---|---|---|---|---|---|---|---|---|---|
| ndx | A | 1.12781 | 0.061853 | 0.288618 | -0.360705 | 35.689299 | 0.03593 | 0.006929 | 0.470878 |
| ndx | B | 0.987881 | -0.006066 | 0.257221 | -0.308621 | 32.994331 | 0.031212 | -0.013097 | 0.447351 |

| market | members | A | B | additional_B | short_history_selected | total_selections |
|---|---|---|---|---|---|---|
| sp500 | 60538 | 59529 | 59856 | 327 | 2 | 360 |
| ndx | 11070 | 10988 | 11052 | 64 | 0 | 240 |

| market | strategy | top | contribution | positive_profit_share | net_gain_share | experiment |
|---|---|---|---|---|---|---|
| ndx | lambdamart | 1 | 0.081367 | 0.122605 | 0.636625 | A |
| ndx | lambdamart | 5 | 0.250246 | 0.377076 | 1.957958 | A |
| ndx | lambdamart | 10 | 0.369152 | 0.556247 | 2.888298 | A |
| ndx | unavailable | 1 | unavailable | 0.095558 | -4.067844 | B |
| ndx | unavailable | 5 | unavailable | 0.361331 | -15.381691 | B |
| ndx | unavailable | 10 | unavailable | 0.569804 | -24.256265 | B |

## Interpretation

The completed Nasdaq result does not retain LambdaMART’s prior advantage and is materially weaker than momentum, not merely similar. B is weaker still. S&P is unresolved. Old fixed-sample LambdaMART CAGR was 34.82% over its full 2018–2026 period; matched old S&P/NDX windows were 50.84%/47.59%. Legacy adjusted-price returns are separate exploratory evidence, not directly comparable certified total returns. Do not attribute the whole change causally to membership alone.

Full financial metrics, ranking metrics, coverage, attribution, cap buckets, first-failure capital and validation checks are machine-readable under artifacts/exit_runs/20261014T195055331137Z/comparison. No hit-rate definition was added post hoc. Sector attribution remains unavailable without dated valid sectors.
