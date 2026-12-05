# Lambdamart Tuning

All results are **exploratory**, not untouched confirmation. Values are decimal fractions; costs10bps unless stated. Missing ledgers never become full-period returns. New matched variants use the original complete-feature PIT cross-section; frozen B retains its separately registered availability policy. Prices are LSEG PriceClose plus reviewed event terms, not certified total returns.

| market | name | status | terminal_wealth | cagr | annual_vol | max_drawdown | beta | total_cost | sum_gross_turnover | rank_ic | ndcg10 | average_top10_persistence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ndx | c0 | COMPLETE | 1.03946 | 0.0195 | 0.23499 | -0.26766 | 0.93082 | 0.02968 | 29.94944 | -0.00747 | 0.46961 | 3.78261 |
| ndx | c1 | COMPLETE | 1.12781 | 0.06185 | 0.28862 | -0.36071 | 1.14178 | 0.03593 | 35.6893 | 0.00693 | 0.47088 | 2.56522 |
| ndx | c2 | COMPLETE | 1.02052 | 0.01019 | 0.21931 | -0.32468 | 0.84504 | 0.0317 | 31.22922 | -0.01969 | 0.46409 | 3.52174 |
| ndx | c3 | COMPLETE | 1.09455 | 0.04611 | 0.23771 | -0.23317 | 0.95104 | 0.03234 | 31.77435 | -0.02516 | 0.48434 | 3.3913 |
| ndx | c4 | COMPLETE | 0.95769 | -0.02134 | 0.22011 | -0.23452 | 0.87648 | 0.03199 | 31.60736 | -0.02034 | 0.45203 | 3.43478 |
| ndx | c5 | COMPLETE | 1.06354 | 0.03121 | 0.16666 | -0.22672 | 0.67572 | 0.02546 | 24.75964 | 0.00622 | 0.50395 | 4.91304 |
| ndx | c3_seed7 | COMPLETE | 1.21273 | 0.10102 | 0.25798 | -0.25894 | 1.00826 | 0.03452 | 31.03783 | 0.00239 | 0.49113 | 3.56522 |
| ndx | validation_selected | COMPLETE | 1.09455 | 0.04611 | 0.23771 | -0.23317 | 0.95104 | 0.03234 | 31.77435 | -0.02516 | 0.48434 | 3.3913 |

## Chronological validation

| market | name | year | candidate | train_ndcg10 | validation_ndcg10 | gap | validation_rank_ic | validation_groups |
|---|---|---|---|---|---|---|---|---|
| ndx | c0 | 2024 | 0.0 | 0.63298 | 0.44374 | 0.18925 | 0.02643 | 12 |
| ndx | c0 | 2025 | 0.0 | 0.62062 | 0.49472 | 0.1259 | 0.00752 | 12 |
| ndx | c1 | 2024 | 0.0 | 0.66436 | 0.47575 | 0.18861 | 0.04621 | 12 |
| ndx | c1 | 2025 | 0.0 | 0.66229 | 0.50576 | 0.15653 | 0.00488 | 12 |
| ndx | c2 | 2024 | 0.0 | 0.62299 | 0.48549 | 0.1375 | 0.06114 | 12 |
| ndx | c2 | 2025 | 0.0 | 0.62042 | 0.47344 | 0.14698 | -0.0342 | 12 |
| ndx | c3 | 2024 | 0.0 | 0.6148 | 0.52732 | 0.08748 | 0.01861 | 12 |
| ndx | c3 | 2025 | 0.0 | 0.60656 | 0.54497 | 0.06159 | -0.01077 | 12 |
| ndx | c4 | 2024 | 0.0 | 0.67087 | 0.4487 | 0.22216 | -0.00594 | 12 |
| ndx | c4 | 2025 | 0.0 | 0.66243 | 0.47883 | 0.1836 | -3e-05 | 12 |
| ndx | c5 | 2024 | 0.0 | 0.58067 | 0.44428 | 0.13639 | -0.01465 | 12 |
| ndx | c5 | 2025 | 0.0 | 0.58428 | 0.53607 | 0.04821 | 0.02772 | 12 |
| ndx | c3_seed7 | 2024 | 0.0 | 0.61113 | 0.53577 | 0.07536 | 0.03891 | 12 |
| ndx | c3_seed7 | 2025 | 0.0 | 0.59378 | 0.51295 | 0.08083 | -0.01843 | 12 |
| ndx | validation_selected | 2024 | 0.0 | 0.63298 | 0.44374 | 0.18925 | 0.02643 | 12 |
| ndx | validation_selected | 2024 | 1.0 | 0.66436 | 0.47575 | 0.18861 | 0.04621 | 12 |
| ndx | validation_selected | 2024 | 2.0 | 0.62299 | 0.48549 | 0.1375 | 0.06114 | 12 |
| ndx | validation_selected | 2024 | 3.0 | 0.6148 | 0.52732 | 0.08748 | 0.01861 | 12 |
| ndx | validation_selected | 2024 | 4.0 | 0.67087 | 0.4487 | 0.22216 | -0.00594 | 12 |
| ndx | validation_selected | 2024 | 5.0 | 0.58067 | 0.44428 | 0.13639 | -0.01465 | 12 |
| ndx | validation_selected | 2025 | 0.0 | 0.62062 | 0.49472 | 0.1259 | 0.00752 | 12 |
| ndx | validation_selected | 2025 | 1.0 | 0.66229 | 0.50576 | 0.15653 | 0.00488 | 12 |
| ndx | validation_selected | 2025 | 2.0 | 0.62042 | 0.47344 | 0.14698 | -0.0342 | 12 |
| ndx | validation_selected | 2025 | 3.0 | 0.60656 | 0.54497 | 0.06159 | -0.01077 | 12 |
| ndx | validation_selected | 2025 | 4.0 | 0.66243 | 0.47883 | 0.1836 | -3e-05 | 12 |
| ndx | validation_selected | 2025 | 5.0 | 0.58428 | 0.53607 | 0.04821 | 0.02772 | 12 |

Six configurations plus one predeclared seed repeat and a validation-selected stream. The selector chooses c0–c5 only by earlier validation NDCG10 each year; it never sees final portfolio returns. Large train/validation gaps are warning signs, not proof of a uniquely identified overfitting mechanism. c3_seed7 is sensitivity only. All attempted candidates are retained. Selected annual configs live beside each immutable experiment config. Two outer folds provide limited stability evidence.


<!-- quantitative-synthesis -->
## Interpretation from the executed results

All six fixed configurations complete. Their CAGR range is -2.13% to 6.19%, below original momentum 26.88% and the price benchmark 21.71%. Configuration c1 reproduces frozen A's 6.19% CAGR; it is a control match, not a new discovery. Validation selects c3 in both years and its final CAGR is 4.61%. c3 seed42 gives 4.61% versus seed7 10.10%; the seed was not selected by final return.

Training-minus-validation NDCG10 gaps range from 0.0482 to 0.2222. c3 validation Rank IC changes from 0.0186 to -0.0108. Two folds are insufficient to establish stability. Neither tuning nor the validation-only selector rescues the original strong-performance claim.

