# Frozen Nasdaq signal effectiveness — 2026-10-16

83 matured earlier monthly cross-sections (2017–November2023); December2023 is explicitly boundary_unmatured and excluded from fitting-history summaries,24 final decision months (Jan2024–Dec2025; holdings end2026-02-02). Same frozen features and future stock-minus-SPX execution-close target. No sign flips. Observed labels only: missing terminal outcomes are omitted from IC, never from prediction eligibility.

| period | feature | mean_ic | median_ic | ic_std | ic_ir | positive_ic_rate | negative_ic_rate | months | ci_low | ci_high |
|---|---|---|---|---|---|---|---|---|---|---|
| earlier | beta126 | 0.029 | 0.03239 | 0.26942 | 0.10763 | 0.54217 | 0.45783 | 83 | -0.02474 | 0.07683 |
| earlier | downside63 | -0.01853 | -0.03584 | 0.23058 | -0.08038 | 0.46988 | 0.53012 | 83 | -0.06219 | 0.01925 |
| earlier | drawdown252 | -0.00432 | -0.01872 | 0.23615 | -0.01831 | 0.43373 | 0.56627 | 83 | -0.04784 | 0.0382 |
| earlier | idio126 | -0.03235 | -0.05032 | 0.20437 | -0.1583 | 0.40964 | 0.59036 | 83 | -0.07136 | 0.00327 |
| earlier | mom1 | -0.01243 | 0.01971 | 0.19227 | -0.06465 | 0.55422 | 0.44578 | 83 | -0.04452 | 0.01678 |
| earlier | mom12_1 | 0.01381 | 0.04914 | 0.22799 | 0.06058 | 0.57831 | 0.42169 | 83 | -0.02072 | 0.05041 |
| earlier | mom6 | 0.01883 | 0.06858 | 0.19793 | 0.09515 | 0.61446 | 0.38554 | 83 | -0.007 | 0.04586 |
| earlier | vol63 | -0.02129 | -0.03697 | 0.2358 | -0.0903 | 0.48193 | 0.51807 | 83 | -0.06706 | 0.01807 |
| test | beta126 | 0.03981 | 0.02685 | 0.31455 | 0.12656 | 0.54167 | 0.45833 | 24 | -0.06346 | 0.15199 |
| test | downside63 | 0.014 | 0.04455 | 0.21259 | 0.06584 | 0.58333 | 0.41667 | 24 | -0.05894 | 0.11046 |
| test | drawdown252 | 0.0211 | 0.01028 | 0.18492 | 0.11413 | 0.54167 | 0.45833 | 24 | -0.05709 | 0.10598 |
| test | idio126 | 0.00946 | 0.03572 | 0.1828 | 0.05178 | 0.58333 | 0.41667 | 24 | -0.06029 | 0.08356 |
| test | mom1 | 0.05541 | 0.04464 | 0.15556 | 0.35622 | 0.66667 | 0.33333 | 24 | 0.01957 | 0.09266 |
| test | mom12_1 | 0.02441 | 0.00922 | 0.23256 | 0.10497 | 0.5 | 0.5 | 24 | -0.02758 | 0.07881 |
| test | mom6 | 0.01173 | 0.03042 | 0.22179 | 0.05289 | 0.58333 | 0.41667 | 24 | -0.06155 | 0.09585 |
| test | vol63 | 0.02616 | 0.06548 | 0.23956 | 0.10919 | 0.625 | 0.375 | 24 | -0.05474 | 0.11672 |

IC IR is unannualized mean/SD.95% intervals use fixed6-month circular block bootstrap,2000 draws. They are descriptive, not multiple-testing-adjusted significance claims. Conditional mean intervals use within-state sequences; contrast intervals preserve chronological state labels and are the appropriate uncertainty evidence for state differences. No independent-stock t-test is used. Cumulative IC is a sum of rank correlations, not a portfolio return.

## Momentum history

| period | feature | decile_spread | quintile_spread | hit_rate |
|---|---|---|---|---|
| earlier | mom1 | -0.00096 | -0.00424 | 0.48983 |
| earlier | mom12_1 | 0.0049 | 0.00167 | 0.50338 |
| earlier | mom6 | 0.01401 | 0.00483 | 0.51941 |
| test | mom1 | 0.02097 | 0.01546 | 0.50278 |
| test | mom12_1 | 0.01272 | 0.01252 | 0.46667 |
| test | mom6 | 0.01638 | 0.01035 | 0.43981 |

The deployed simple momentum strategy uses mom12_1 only. Its mean IC is similar earlier versus test; its test decile hit rate falls below50%. Strong portfolio performance therefore is not broad evidence of consistently improved cross-sectional momentum. Positive tail spread is compatible with a minority of large winners. mom1 shows stronger test IC (.055, interval .020–.093), but switching to it now would be post-test strategy selection and was not done.

## Market states

Fixed63-session trend sign,20% annual volatility,10% worst253-close drawdown magnitude. No thresholds estimated from test data.

| period | feature | state | difference | ci_low | ci_high | n_first | n_second |
|---|---|---|---|---|---|---|---|
| earlier | beta126 | trend | -0.0231 | -0.23934 | 0.10495 | 60 | 23 |
| earlier | beta126 | volatility | 0.02101 | -0.08491 | 0.13136 | 38 | 45 |
| earlier | beta126 | drawdown | -0.05026 | -0.20748 | 0.03096 | 70 | 13 |
| earlier | downside63 | trend | -0.07211 | -0.22733 | 0.03738 | 60 | 23 |
| earlier | downside63 | volatility | 0.04661 | -0.04552 | 0.13881 | 38 | 45 |
| earlier | downside63 | drawdown | -0.01708 | -0.09607 | 0.04306 | 70 | 13 |
| earlier | drawdown252 | trend | -0.03852 | -0.20562 | 0.07889 | 60 | 23 |
| earlier | drawdown252 | volatility | 0.01821 | -0.0739 | 0.10314 | 38 | 45 |
| earlier | drawdown252 | drawdown | 0.01495 | -0.05275 | 0.13825 | 70 | 13 |
| earlier | idio126 | trend | -0.04901 | -0.17979 | 0.03802 | 60 | 23 |
| earlier | idio126 | volatility | 0.01427 | -0.06676 | 0.10197 | 38 | 45 |
| earlier | idio126 | drawdown | -0.02199 | -0.08726 | 0.04276 | 70 | 13 |
| earlier | mom1 | trend | 0.08902 | 0.01152 | 0.16965 | 60 | 23 |
| earlier | mom1 | volatility | -0.0394 | -0.11032 | 0.03252 | 38 | 45 |
| earlier | mom1 | drawdown | -0.01735 | -0.12294 | 0.09913 | 70 | 13 |
| earlier | mom12_1 | trend | 0.02373 | -0.0806 | 0.14168 | 60 | 23 |
| earlier | mom12_1 | volatility | 0.04002 | -0.02501 | 0.11571 | 38 | 45 |
| earlier | mom12_1 | drawdown | -0.06068 | -0.21726 | 0.03337 | 70 | 13 |
| earlier | mom6 | trend | 0.00324 | -0.09588 | 0.08949 | 60 | 23 |
| earlier | mom6 | volatility | 0.01997 | -0.04407 | 0.09611 | 38 | 45 |
| earlier | mom6 | drawdown | -0.03428 | -0.13951 | 0.03458 | 70 | 13 |
| earlier | vol63 | trend | -0.05753 | -0.22173 | 0.05131 | 60 | 23 |
| earlier | vol63 | volatility | 0.04059 | -0.05191 | 0.13607 | 38 | 45 |
| earlier | vol63 | drawdown | -0.03311 | -0.11002 | 0.035 | 70 | 13 |
| test | beta126 | trend | -0.34575 | -0.50552 | -0.09075 | 21 | 3 |
| test | beta126 | volatility | 0.2738 | 0.04341 | 0.5058 | 7 | 17 |
| test | beta126 | drawdown | unavailable | unavailable | unavailable | 24 | 0 |
| test | downside63 | trend | -0.23745 | -0.3829 | -0.01304 | 21 | 3 |
| test | downside63 | volatility | 0.23474 | 0.06955 | 0.37855 | 7 | 17 |
| test | downside63 | drawdown | unavailable | unavailable | unavailable | 24 | 0 |
| test | drawdown252 | trend | -0.05411 | -0.22569 | 0.23145 | 21 | 3 |
| test | drawdown252 | volatility | 0.19844 | 0.04855 | 0.31693 | 7 | 17 |
| test | drawdown252 | drawdown | unavailable | unavailable | unavailable | 24 | 0 |
| test | idio126 | trend | -0.15369 | -0.24606 | 0.02104 | 21 | 3 |
| test | idio126 | volatility | 0.20153 | 0.08648 | 0.29867 | 7 | 17 |
| test | idio126 | drawdown | unavailable | unavailable | unavailable | 24 | 0 |
| test | mom1 | trend | 0.02216 | -0.06737 | 0.11596 | 21 | 3 |
| test | mom1 | volatility | 0.06362 | -0.04977 | 0.19124 | 7 | 17 |
| test | mom1 | drawdown | unavailable | unavailable | unavailable | 24 | 0 |
| test | mom12_1 | trend | -0.15193 | -0.26388 | -0.03111 | 21 | 3 |
| test | mom12_1 | volatility | -0.04094 | -0.17208 | 0.10676 | 7 | 17 |
| test | mom12_1 | drawdown | unavailable | unavailable | unavailable | 24 | 0 |
| test | mom6 | trend | -0.13103 | -0.33662 | 0.0631 | 21 | 3 |
| test | mom6 | volatility | -0.01387 | -0.20567 | 0.16413 | 7 | 17 |
| test | mom6 | drawdown | unavailable | unavailable | unavailable | 24 | 0 |
| test | vol63 | trend | -0.26104 | -0.39065 | -0.06131 | 21 | 3 |
| test | vol63 | volatility | 0.26568 | 0.09216 | 0.42388 | 7 | 17 |
| test | vol63 | drawdown | unavailable | unavailable | unavailable | 24 | 0 |

Only earlier mom1 trend contrast excludes zero among these unadjusted earlier-history contrasts; all other earlier contrasts include zero. Many apparently strong test contrasts rely on3 negative-trend months or7 high-volatility months. Those cells cannot justify robust regime claims. Repeated comparisons and correlated signals further weaken discovery strength. The historical availability of state variables is verified, not their predictive usefulness.

## Actual effectiveness versus reliance

| feature | relative_abs_shap | gain_importance | feature_shap_spearman | rank_ic | direction_ic_alignment |
|---|---|---|---|---|---|
| beta126 | 0.29329 | 0.216 | 0.62906 | 0.03981 | 0.0067 |
| downside63 | 0.07946 | 0.08924 | -0.66855 | 0.014 | -0.01388 |
| drawdown252 | 0.0414 | 0.06338 | 0.45478 | 0.0211 | 0.00346 |
| idio126 | 0.18386 | 0.15211 | -0.74836 | 0.00946 | 0.0028 |
| mom1 | 0.18414 | 0.22081 | -0.41866 | 0.05541 | -0.01853 |
| mom12_1 | 0.07345 | 0.08349 | 0.6266 | 0.02441 | 0.01112 |
| mom6 | 0.07826 | 0.09078 | 0.51054 | 0.01173 | 0.00345 |
| vol63 | 0.06614 | 0.0842 | -0.39972 | 0.02616 | -0.0288 |

Absolute SHAP measures score reliance, not directional skill. Feature–SHAP rank correlation supplies descriptive direction; its product with raw IC is only an alignment diagnostic, not a causal performance attribution. mom1 is often treated as reversal despite positive test continuation IC; vol/downside/idio tend to receive negative score association despite weakly positive test IC. Beta is positively associated with both model score and realized returns. Do not describe all risk features as harmful.

## Distribution shift

| period | feature | mean | median | std | q05 | q95 | mean_cross_section_sd | mean_abs_shap | shap_context |
|---|---|---|---|---|---|---|---|---|---|
| earlier | mom12_1 | 0.17219 | 0.12083 | 0.46713 | -0.35304 | 0.79127 | 0.37604 | 0.0383 | first saved model on earlier inputs; in-sample |
| test | mom12_1 | 0.21244 | 0.12645 | 0.53482 | -0.29978 | 0.90171 | 0.50158 | 0.04301 | actual sequential saved test models |
| earlier | mom6 | 0.08193 | 0.06441 | 0.26597 | -0.29372 | 0.48126 | 0.22907 | 0.12025 | first saved model on earlier inputs; in-sample |
| test | mom6 | 0.09272 | 0.05261 | 0.30208 | -0.27065 | 0.55686 | 0.28078 | 0.04534 | actual sequential saved test models |
| earlier | mom1 | 0.01165 | 0.01189 | 0.10016 | -0.14449 | 0.1677 | 0.08214 | 0.08142 | first saved model on earlier inputs; in-sample |
| test | mom1 | 0.01032 | 0.00663 | 0.09918 | -0.136 | 0.16538 | 0.09278 | 0.10382 | actual sequential saved test models |
| earlier | vol63 | 0.33921 | 0.29627 | 0.16706 | 0.15472 | 0.67615 | 0.12614 | 0.0482 | first saved model on earlier inputs; in-sample |
| test | vol63 | 0.34444 | 0.30685 | 0.16212 | 0.16367 | 0.65736 | 0.15004 | 0.03773 | actual sequential saved test models |
| earlier | downside63 | 0.23083 | 0.20202 | 0.12167 | 0.09439 | 0.47976 | 0.09287 | 0.01739 | first saved model on earlier inputs; in-sample |
| test | downside63 | 0.23388 | 0.20452 | 0.11845 | 0.10176 | 0.45101 | 0.10991 | 0.04565 | actual sequential saved test models |
| earlier | drawdown252 | 0.27946 | 0.24733 | 0.14019 | 0.10739 | 0.54606 | 0.11549 | 0.08052 | first saved model on earlier inputs; in-sample |
| test | drawdown252 | 0.27499 | 0.25213 | 0.1285 | 0.10663 | 0.5387 | 0.12285 | 0.02388 | actual sequential saved test models |
| earlier | beta126 | 1.15231 | 1.11252 | 0.44753 | 0.48557 | 1.93413 | 0.42678 | 0.11996 | first saved model on earlier inputs; in-sample |
| test | beta126 | 1.12069 | 1.03898 | 0.68169 | 0.10919 | 2.38802 | 0.67615 | 0.16718 | actual sequential saved test models |
| earlier | idio126 | 0.27484 | 0.24592 | 0.12429 | 0.1378 | 0.50786 | 0.11366 | 0.12094 | first saved model on earlier inputs; in-sample |
| test | idio126 | 0.29215 | 0.26088 | 0.12425 | 0.15231 | 0.53015 | 0.12158 | 0.10384 | actual sequential saved test models |

Earlier SHAP uses the first saved model on earlier candidate features and is predominantly in-sample descriptive; candidates with missing mature labels were not fitted. It is not historical out-of-sample evidence. Sequential test models are genuinely the frozen models used then. Differences combine input and model changes and cannot isolate parameter drift. Label availability, price adjustments, missing identity/sector evidence and short test duration remain limitations.
