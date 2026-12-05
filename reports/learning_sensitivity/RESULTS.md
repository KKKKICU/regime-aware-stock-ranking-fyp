# Previous-close learning sensitivity and model-result EDA

Executed 2026-10-29. Registered design: `reports/learning_sensitivity/PLAN.md`. Hypothetical portfolio run: `artifacts/learning_carry/20261029T060753148732Z`. Executed explanatory notebook: `notebooks/03_frozen_model_results_and_correlation.ipynb`. The already executed source preprocessing notebook remains `notebooks/01_lseg_data_preprocessing_and_eda.ipynb`; the separate strategy laboratory notebook remains `notebooks/02_strategy_experimentation.ipynb`. No original data, label, fit, score, primary portfolio result, or model definition was replaced.

## Which files are the actual preprocessed data?

The **original, unfilled** LSEG PriceClose panel is `artifacts/lseg_runs/20261008T045750866811Z/price_close_panel.csv.gz`. The full point-in-time monthly feature panels are `.../ndx/monthly_feature_panel.csv.gz` (10,988 security-month rows) and `.../sp500/monthly_feature_panel.csv.gz` (59,529 rows). Each contains the historical RIC, decision/execution/label dates, eight frozen model features, later-observed target and missing-reason field. `reports/learning_sensitivity/ndx_processed_preview.csv` is a 100-row, easy-to-open preview only. The original processing/EDA outputs and 16 figure pairs are in `artifacts/eda_runs/20261014T201742042257Z` and `reports/figures/eda`.

The **separate hypothetical** carried-price panel is `artifacts/learning_carry/20261029T060753148732Z/price_close_panel_HYPOTHETICAL_STALE.csv.gz`. It is deliberately labelled and must never be mistaken for observed provider data or used to train a model. The broad stock-only carry fills 213,222 absent stock/session cells across 169 RICs after their first observed close; many are old terminal tails irrelevant to these portfolios. Across all *intended* scenario holding intervals, the audit lists 266 scenario-specific stale cells (eight distinct RICs, 95 dates), including duplicated RIC/dates across portfolio-size variants. This large difference illustrates why a general carry rule is unsuitable as primary preprocessing. Benchmarks and leading stock gaps remain unfilled; no future close is used.

## Hypothetical accounting result at 10 bps

| Market | Frozen ranking | Holdings | Hypothetical CAGR | Status |
|---|---|---:|---:|---|
| Nasdaq-100 | LambdaMART A | 10 | 6.19% | Complete; same as observed-event ledger |
| Nasdaq-100 | LambdaMART A | 20 | 6.11% | Complete; same as unfilled size sensitivity |
| Nasdaq-100 | Momentum | 10 | 26.88% | Complete; same as observed-event ledger |
| Nasdaq-100 | Momentum | 20 | 18.02% | Complete; same as unfilled size sensitivity |
| S&P 500 | LambdaMART A | 10 | **-7.61%** | **HYPOTHETICAL STALE-PRICE ONLY** |
| S&P 500 | LambdaMART A | 20 | **3.39%** | **HYPOTHETICAL STALE-PRICE ONLY** |
| S&P 500 | LambdaMART A | 50 | — | Blocked by missing successor `SW.N` quote on 2024-07-05 |
| S&P 500 | Momentum | 10 | 30.78% | Complete; same as original unfilled ledger |
| S&P 500 | Momentum | 20/50 | — | Blocked by missing successor `SW.N` quote on 2024-07-05 |

The S&P index price benchmark is 19.14% CAGR on the matched period. **The -7.61% and 3.39% figures are not empirical S&P LambdaMART performance.** They assume that missing bank and other old-security closes could be marked and sometimes traded at the last seen close, including long stale spans. That may be optimistic or otherwise economically wrong; it is not a lower bound. The original primary S&P LambdaMART remains blocked. The frozen Nasdaq result and model rankings are unchanged.

The Top-50 case cannot be made complete by carrying the previous `SW.N` price: there was **no `SW.N` quote before 2024-07-05** in the supplied panel; the first supplied quote is 2024-07-08. The existing reviewed WestRock event specifies $5 cash and one `SW.N` share per predecessor share, but its effective-date mark requires a successor quote under the current accounting rule. Deferring the mark or assigning a substitute value would be a separate event-timing/accounting decision requiring evidence. No conversion term was silently changed.

All seven complete hypothetical ledgers independently reconcile cash, shares, events, cost and wealth (maximum wealth error 5.78e-15). Three remain blocked. The source panel, reviewed events, frozen models and both prior experiment runs retain their hashes.

## What the model-result EDA shows

The notebook generates the cited tables and figures from the frozen processed panels and saved scores. Core evidence:

It also reloads the actual first Nasdaq XGBoost LambdaMART fit and scores all **100** January 2024 candidates again. Maximum absolute difference from the frozen saved scores is **9.37e-17**; the first Top-10 table shows rank, RIC, score and later-observed target. This confirms the displayed ranking is a model execution, not an illustrative mock-up. The saved combined prediction file contains an adaptive Elastic Net control as well; the notebook filters `model == 'lambdamart'` before replay.

| Diagnostic | LambdaMART A | Simple momentum | Meaning |
|---|---:|---:|---|
| Nasdaq mean monthly Rank IC, 24 test months | 0.0069 | 0.0244 | Both weak broad rank signals; LambdaMART weaker here |
| Nasdaq mean NDCG@10 | 0.4709 | 0.5428 | Momentum orders the top ten better on observed outcomes |
| Nasdaq mean NDCG@20 | 0.4705 | 0.5320 | Gap persists at wider cutoff |
| Nasdaq Top-10 CAGR, 10 bps | 6.19% | 26.88% | Same PIT candidates, dates and accounting |
| Nasdaq gross turnover sum | 35.69 | 13.33 | LambdaMART replaces holdings more often |

The two Nasdaq Top-10 portfolios overlap **1.46 names out of ten on average**. Momentum retains **7.61** names between adjacent rebalances versus LambdaMART **2.57**. The five largest holding-period advantages explain **106.45% of the net momentum-minus-LambdaMART wealth gap**, with opposite months offsetting some gains. Momentum's top five securities account for **68.54% of its net gain**; its strong return is not broad uniform evidence of predictive accuracy.

On the observed Nasdaq test panel, Spearman feature correlation is **0.900** for `vol63` versus `downside63`, **0.869** for `vol63` versus `idio126`, and **0.634** for `mom12_1` versus `mom6`. These inputs carry overlapping information. Their correlation does **not** prove that any one caused a bad tree split or should be deleted. Monthly feature-to-future-target Rank IC also shifts: `mom1` averages **-0.012** in 83 matured earlier months but **+0.055** in the 24 test months; `vol63` moves from **-0.021** to **+0.026**. The model's saved `mom1` SHAP association with score is negative in the test while observed `mom1` IC is positive; this is a descriptive mismatch, not causal proof. Only 24 test decisions and missing matured outcomes limit these interpretations.

The most defensible explanation for the low result is **weak observed ranking plus different selections and more turnover on this period**, amplified by a few momentum winners/periods. The EDA does not isolate a single cause. Simply adding more correlated price indicators, tuning after these test results, or feeding daily news into the same inspected interval would not establish improvement.

## What would make the data more useful

1. **Return and exit integrity first:** verify adjusted/total-return conventions and unit basis; obtain dated successor/terminal quotes and cash/share consideration, especially SBNY, SIVB, FRC and `SW.N` event timing. This can change target and backtest validity directly.
2. **Observed-outcome coverage:** reconcile missing matured stock returns without survivor filtering. Current IC/NDCG omit those rows, so the reported ranking quality may itself be biased.
3. **Point-in-time identity and feature history:** dated permanent security IDs and historical fundamentals with publication dates would add information beyond highly overlapping price/risk features. They require a separate registered experiment, not a retroactive change to frozen A.
4. **Fresh evaluation:** precommit a small candidate set and test on later independent data. This is required to tell whether any new data or feature improves the research objective.

## Reproduce

```sh
cd "/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab"
.venv/bin/python -m lab.learning_carry
.venv/bin/python -m jupyter nbconvert --to notebook --execute --inplace notebooks/03_frozen_model_results_and_correlation.ipynb
.venv/bin/python -m unittest discover -s tests -v
```

The carry command creates a new timestamped hypothetical directory. The notebook currently points to the saved verified run `20261029T060753148732Z` so re-execution compares the same evidence; change that path explicitly only when reviewing a new sensitivity run. All notebook cells executed without error. A viewable HTML export is `reports/learning_sensitivity/model_result_eda.html`; output figures and correlation tables are in `reports/learning_sensitivity/figures`. The full automated suite passed **122/122 tests**, including three new past-only carry regression tests; all original and new run artifact hashes were verified.
