# Robustness and multiple testing

All results are **exploratory**, not untouched confirmation. Values are decimal fractions; costs10bps unless stated. Missing ledgers never become full-period returns. New matched variants use the original complete-feature PIT cross-section; frozen B retains its separately registered availability policy. Prices are LSEG PriceClose plus reviewed event terms, not certified total returns.

Registered80 strategy/universe entries; completed58, blocked22. Cost scenarios are repeated comparisons, not independent observations. Model fits cached:130; cumulative fitting/check time:31.0s. Candidate space is fully enumerated in matrix.json; no failed configuration was discarded.

| market | name | mean_monthly_excess | ci_low | ci_high | benchmark_win_rate | first_12_months_return | last_12_months_return |
|---|---|---|---|---|---|---|---|
| ndx | mom12_1_high | 0.00535 | -0.00764 | 0.01886 | 0.48 | 0.32141 | 0.43844 |
| ndx | mom12_1_low | -0.00688 | -0.01846 | 0.00409 | 0.4 | 0.0416 | 0.14752 |
| ndx | mom6_high | 0.00159 | -0.01771 | 0.02327 | 0.52 | 0.0021 | 0.64012 |
| ndx | mom6_low | -0.01291 | -0.03009 | 0.00385 | 0.4 | 0.18517 | -0.10991 |
| ndx | mom1_high | 0.00368 | -0.01175 | 0.0189 | 0.52 | 0.18359 | 0.43139 |
| ndx | mom1_low | -0.01596 | -0.02577 | -0.00457 | 0.24 | -0.09024 | 0.06017 |
| ndx | vol63_high | 0.0027 | -0.00968 | 0.01785 | 0.48 | 0.2019 | 0.43675 |
| ndx | downside63_high | -0.00349 | -0.02122 | 0.0175 | 0.44 | 0.06478 | 0.34199 |
| ndx | drawdown252_high | -0.00648 | -0.03121 | 0.01717 | 0.44 | -2e-05 | 0.22477 |
| ndx | beta126_high | 0.00729 | -0.01385 | 0.02998 | 0.48 | 0.10681 | 0.63325 |
| ndx | beta126_low | -0.01061 | -0.02728 | 0.00271 | 0.4 | 0.1129 | -0.0382 |
| ndx | idio126_high | -0.00016 | -0.01751 | 0.01966 | 0.44 | 0.05999 | 0.48364 |
| ndx | idio126_low | -0.01541 | -0.02819 | -0.00392 | 0.24 | 0.02034 | -0.02253 |
| ndx | mom_lowidio | -0.01519 | -0.02785 | -0.00505 | 0.36 | 0.05254 | -0.05288 |
| ndx | mom_highbeta | 0.01094 | -0.01417 | 0.0357 | 0.56 | 0.12014 | 0.8964 |
| ndx | multi_momentum | 0.00921 | -0.00553 | 0.02585 | 0.6 | 0.22525 | 0.63252 |
| ndx | risk_adjusted_mom | -0.00171 | -0.01397 | 0.01123 | 0.48 | 0.17226 | 0.30329 |
| sp500 | mom12_1_high | 0.00958 | -0.00521 | 0.02239 | 0.51351 | 0.24875 | 0.46102 |
| sp500 | mom6_high | 0.0047 | -0.01398 | 0.02471 | 0.54054 | 0.13497 | 0.53191 |
| sp500 | mom1_high | 0.00287 | -0.01733 | 0.0204 | 0.51351 | 0.04583 | 0.60812 |
| sp500 | drawdown252_low | -0.00724 | -0.0174 | 0.00206 | 0.40541 | 0.08625 | -0.05617 |
| sp500 | beta126_low | -0.00968 | -0.02188 | 0.00143 | 0.32432 | -0.04238 | 0.04309 |
| sp500 | idio126_low | -0.00798 | -0.01292 | -0.00348 | 0.35135 | 0.08354 | 0.03153 |
| sp500 | z_composite | -0.00652 | -0.0173 | 0.00358 | 0.37838 | 0.04 | -0.04961 |
| sp500 | mom_lowvol | -0.00815 | -0.01703 | 0.00017 | 0.45946 | 0.03318 | -0.02278 |
| sp500 | mom_lowdownside | -0.01007 | -0.01908 | -0.00185 | 0.43243 | -0.06644 | 0.0098 |
| sp500 | mom_lowidio | -0.0094 | -0.01786 | -0.00088 | 0.40541 | -0.01179 | 0.10553 |
| sp500 | mom_highbeta | 0.01385 | -0.00163 | 0.02862 | 0.54054 | 0.26374 | 0.70799 |
| sp500 | multi_momentum | 0.00304 | -0.01131 | 0.01615 | 0.54054 | 0.02481 | 0.39496 |
| ndx | c0 | -0.01418 | -0.02628 | -0.00179 | 0.36 | 0.08727 | 0.02173 |
| ndx | c1 | -0.01026 | -0.02368 | 0.00436 | 0.4 | 0.05809 | 0.21428 |
| ndx | c2 | -0.01485 | -0.02185 | -0.00787 | 0.2 | 0.06042 | 0.01281 |
| ndx | c3 | -0.01221 | -0.02223 | -0.00335 | 0.32 | 0.0946 | 0.0679 |
| ndx | c4 | -0.01743 | -0.02953 | -0.0044 | 0.36 | 0.06732 | -0.07264 |
| ndx | c5 | -0.01347 | -0.02466 | -0.00396 | 0.32 | 0.11948 | 0.02145 |
| ndx | c3_seed7 | -0.00782 | -0.01662 | 0.00203 | 0.48 | 0.13306 | 0.11928 |
| ndx | validation_selected | -0.01221 | -0.02223 | -0.00335 | 0.32 | 0.0946 | 0.0679 |
| ndx | momentum | -0.01787 | -0.03458 | 0.00167 | 0.32 | 0.04306 | -0.033 |
| ndx | risk | -0.01295 | -0.02548 | 0.0011 | 0.48 | -0.01221 | 0.1909 |
| ndx | mom_vol_down | -0.02512 | -0.03773 | -0.01415 | 0.08 | -0.0012 | -0.15934 |
| ndx | mom_beta_idio | -0.01402 | -0.02166 | -0.006 | 0.36 | -0.01302 | 0.14965 |
| ndx | all_eight | -0.01418 | -0.02628 | -0.00179 | 0.36 | 0.08727 | 0.02173 |
| ndx | state_features | -0.01648 | -0.0244 | -0.00967 | 0.16 | 0.09512 | -0.04189 |
| ndx | state_interactions | -0.016 | -0.02518 | -0.00655 | 0.28 | 0.09709 | -0.04582 |
| ndx | momentum_inverse_vol | -0.00081 | -0.0136 | 0.01252 | 0.48 | 0.33455 | 0.25281 |
| ndx | momentum_minimum_variance | -0.00682 | -0.02301 | 0.00902 | 0.48 | 0.31141 | 0.11316 |
| ndx | momentum_buffer15 | 0.00029 | -0.01448 | 0.01462 | 0.4 | 0.19652 | 0.39339 |
| ndx | momentum_rank_gap5 | 0.00681 | -0.0094 | 0.02145 | 0.44 | 0.27783 | 0.46806 |
| ndx | frozen_A_inverse_vol | -0.00736 | -0.02259 | 0.01006 | 0.44 | 0.02114 | 0.31536 |
| ndx | frozen_A_minimum_variance | -0.0033 | -0.02173 | 0.02115 | 0.44 | 0.00243 | 0.46891 |
| ndx | frozen_A_buffer15 | -0.01212 | -0.02554 | 0.00181 | 0.36 | 0.02992 | 0.19522 |
| ndx | frozen_A_rank_gap5 | -0.00938 | -0.02422 | 0.00658 | 0.4 | 0.05987 | 0.24013 |
| ndx | benchmark | 0.0 | 0.0 | 0.0 | 0.0 | 0.23707 | 0.23243 |
| ndx | momentum_matched | 0.00535 | -0.00764 | 0.01886 | 0.48 | 0.32141 | 0.43844 |
| ndx | fixed | -0.00876 | -0.02386 | 0.00647 | 0.4 | -0.00851 | 0.19033 |
| ndx | adaptive | -0.00898 | -0.02318 | 0.00578 | 0.4 | -0.02312 | 0.19033 |
| ndx | lambdamart | -0.01026 | -0.02368 | 0.00436 | 0.4 | 0.05809 | 0.21428 |
| ndx | availability_B | -0.01596 | -0.02726 | -0.00538 | 0.36 | 0.00407 | 0.1008 |

Intervals use fixed6-month circular blocks,2000 draws,seed42, on monthly benchmark-relative returns. They are descriptive and not multiplicity-adjusted; a winner chosen among dozens of strategies has additional selection bias. No nominal selected-winner p-value is presented. Calendar-month endpoints may be partial. Start/end sensitivities omit first/last3 calendar bins from the existing wealth path; they are not fresh executions or retraining. No untouched holdout exists.

All completed ledgers and available prefixes independently reconcile. Prefix results are excluded from complete comparison tables. Membership reconciliation, historical identity, price adjustment and missing-target bias remain unresolved data limitations.
