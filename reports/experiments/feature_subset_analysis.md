# Feature Subset Analysis

All results are **exploratory**, not untouched confirmation. Values are decimal fractions; costs10bps unless stated. Missing ledgers never become full-period returns. New matched variants use the original complete-feature PIT cross-section; frozen B retains its separately registered availability policy. Prices are LSEG PriceClose plus reviewed event terms, not certified total returns.

| market | name | status | terminal_wealth | cagr | annual_vol | max_drawdown | beta | total_cost | sum_gross_turnover | rank_ic | ndcg10 | average_top10_persistence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ndx | momentum | COMPLETE | 0.91611 | -0.04278 | 0.31491 | -0.41858 | 1.2739 | 0.03362 | 35.60605 | -0.01495 | 0.45763 | 2.65217 |
| ndx | risk | COMPLETE | 1.07191 | 0.03526 | 0.23889 | -0.33147 | 0.97795 | 0.0226 | 23.46063 | -0.00478 | 0.47491 | 5.21739 |
| ndx | mom_vol_down | COMPLETE | 0.78928 | -0.11137 | 0.22879 | -0.30761 | 0.88989 | 0.0347 | 37.81427 | -0.05365 | 0.45967 | 2.13043 |
| ndx | mom_beta_idio | COMPLETE | 1.04111 | 0.02031 | 0.25565 | -0.34372 | 1.02994 | 0.02815 | 29.11745 | -0.03234 | 0.4614 | 4.04348 |
| ndx | all_eight | COMPLETE | 1.03946 | 0.0195 | 0.23499 | -0.26766 | 0.93082 | 0.02968 | 29.94944 | -0.00747 | 0.46961 | 3.78261 |

## Chronological validation

| market | name | year | candidate | train_ndcg10 | validation_ndcg10 | gap | validation_rank_ic | validation_groups |
|---|---|---|---|---|---|---|---|---|
| ndx | momentum | 2024 | 0.0 | 0.60234 | 0.4461 | 0.15625 | 0.04201 | 12 |
| ndx | momentum | 2025 | 0.0 | 0.58072 | 0.46981 | 0.11091 | -0.0166 | 12 |
| ndx | risk | 2024 | 0.0 | 0.5957 | 0.51378 | 0.08191 | 0.04616 | 12 |
| ndx | risk | 2025 | 0.0 | 0.59473 | 0.48828 | 0.10645 | 0.01475 | 12 |
| ndx | mom_vol_down | 2024 | 0.0 | 0.60504 | 0.4495 | 0.15553 | 0.00931 | 12 |
| ndx | mom_vol_down | 2025 | 0.0 | 0.58839 | 0.46298 | 0.1254 | -0.00685 | 12 |
| ndx | mom_beta_idio | 2024 | 0.0 | 0.61553 | 0.49766 | 0.11787 | 0.037 | 12 |
| ndx | mom_beta_idio | 2025 | 0.0 | 0.61948 | 0.49707 | 0.12241 | 0.00398 | 12 |
| ndx | all_eight | 2024 | 0.0 | 0.63298 | 0.44374 | 0.18925 | 0.02643 | 12 |
| ndx | all_eight | 2025 | 0.0 | 0.62062 | 0.49472 | 0.1259 | 0.00752 | 12 |

All subsets use fixed c0 parameters and identical splits. all_eight reuses the c0 fitted-model cache, so it is an alias control rather than an independent success. Removing a feature family after observing these returns would require fresh confirmation.


<!-- quantitative-synthesis -->
## Interpretation from the executed results

Momentum-only LambdaMART returns -4.28%; risk-only 3.53%; momentum+vol/downside -11.14%; momentum+beta/idiosyncratic risk 2.03%; all-eight 1.95%. There is no consistent improvement from dropping feature families. In particular, a learned momentum-only ranker need not reproduce transparent long-momentum ranking: it learns nonlinear signs/interactions from earlier labels. Poor results do not justify choosing another subset on this final sample.

