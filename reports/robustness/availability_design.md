# B_AVAILABILITY_AWARE_LAMBDAMART — predeclared design

Declared 2026-10-15 before generating B features, fitting B or viewing B final-test results. A and saved predictions remain unchanged. After A replay is recorded, B may proceed even if A's S&P ledger remains explicitly blocked.

Primary B uses the unchanged eight economic formulas wherever each feature's full required window is available, native NaNs otherwise, plus eight `has_*` indicators, available_history_days (count of observed valid sessions), and days_since_first_price (calendar age of supplied history). First observed price is NOT verified IPO age. No zero/mean imputation.

Feature classification: eight economic features are direct existing-family definitions, not new signals; ten added history/availability variables are availability indicators. Candidate5/21/63-day returns,20/63-day vol,since-first return,relative since-first return,dollar volume andmarket cap were considered. No new economic feature is added: mom1/vol63 already cover short history; arbitrary since-first windows and unverified volume/cap conventions would confound this missingness test. This is the smallest declared extension.

Rankability requires current membership, a positive observed current price and a complete22-price mom1 window. A remains strict253-price complete case. No unseen future outcome or exit availability screens candidates. Missing matured targets remain excluded, as in A; label bias is disclosed. Benchmark remains .SPX. All complete A rows must reproduce eight values exactly within numerical tolerance.

Same annual/quarterly folds and registered XGBoost settings. Use the saved A selected depth for each year; do not select new depths from final-test returns. Compare original complete-case and native-only versus native+availability on earlier purged validation only. Primary B is native+availability fixed in advance; the validation comparison is descriptive and does not choose the winner. Only primary B produces final-test portfolios. Native-only validation results do not become another test-selected model.

Both A and B use the same reviewed event rules,top10,next-session close,costs0/5/10/25. Event corrections never change features; NaN handling never creates exit proceeds. No claim that B resolves bank failures or missing purchase prices. Provider-short histories are distinguished from confirmed IPOs; lacking dated listing evidence, cause is labelled unknown.
