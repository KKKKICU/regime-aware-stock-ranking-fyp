# Conditional Factor Results

All results are **exploratory**, not untouched confirmation. Values are decimal fractions; costs10bps unless stated. Missing ledgers never become full-period returns. New matched variants use the original complete-feature PIT cross-section; frozen B retains its separately registered availability policy. Prices are LSEG PriceClose plus reviewed event terms, not certified total returns.

| market | name | status | terminal_wealth | cagr | annual_vol | max_drawdown | beta | total_cost | sum_gross_turnover | rank_ic | ndcg10 | average_top10_persistence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ndx | conditional_weights | BLOCKED | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |
| ndx | state_features | COMPLETE | 0.9885 | -0.00576 | 0.23152 | -0.24333 | 0.95324 | 0.02667 | 26.29524 | -0.04158 | 0.46333 | 4.6087 |
| ndx | state_interactions | COMPLETE | 0.9891 | -0.00545 | 0.24007 | -0.24042 | 1.00589 | 0.02818 | 27.55475 | -0.0332 | 0.47129 | 4.30435 |

## Chronological validation

| market | name | year | candidate | train_ndcg10 | validation_ndcg10 | gap | validation_rank_ic | validation_groups |
|---|---|---|---|---|---|---|---|---|
| ndx | conditional_weights | 2024 | unavailable | unavailable | 0.41139 | unavailable | -0.06771 | 12 |
| ndx | conditional_weights | 2025 | unavailable | unavailable | 0.56718 | unavailable | 0.061 | 12 |
| ndx | state_features | 2024 | 0.0 | 0.63335 | 0.47291 | 0.16044 | 0.01922 | 12 |
| ndx | state_features | 2025 | 0.0 | 0.62511 | 0.50058 | 0.12453 | 0.02528 | 12 |
| ndx | state_interactions | 2024 | 0.0 | 0.62683 | 0.44539 | 0.18144 | -0.03601 | 12 |
| ndx | state_interactions | 2025 | 0.0 | 0.61753 | 0.51212 | 0.10541 | -0.006 | 12 |

E1 reference: A mom12_1_high. E2 reference: B mom_lowvol. E3 is the fixed75/25 versus25/75 trend rule. E4/E5 are pooled models, not separately fitted regimes. Regime evidence counts independent months; the test contains only3 negative-trend and7 high-volatility months. Thresholds0 trend /20% vol /10% worst drawdown were not optimized. Small samples and previously inspected outcomes prevent a credible confirmation claim.


<!-- quantitative-synthesis -->
## Interpretation from the executed results

Market-state features produce -0.58%, and adding the two fixed interactions produces -0.55%, compared with the matched unconditional c0 1.95%. These are feature extensions of c0, not changes to frozen A. The transparent conditional-weights variant is blocked by AZN.N, as is static mom/low-vol, so no full-period claim is possible for their relative return. Shared state variables provide one state observation per month, irrespective of the number of stocks. They are pooled exploratory fits, not credible independent regime models.

| period | state | value | distinct_months |
|---|---|---|---|
| earlier_matured | market_trend | negative | 23 |
| earlier_matured | market_trend | positive | 60 |
| earlier_matured | market_volstate | high | 38 |
| earlier_matured | market_volstate | low | 45 |
| earlier_matured | market_drawstate | deep | 70 |
| earlier_matured | market_drawstate | shallow | 13 |
| test | market_trend | negative | 3 |
| test | market_trend | positive | 21 |
| test | market_volstate | high | 7 |
| test | market_volstate | low | 17 |
| test | market_drawstate | deep | 24 |

