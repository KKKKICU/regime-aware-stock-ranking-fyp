# Execution and provenance notes — 2026-10-17

The matrix and immutable configs were registered before new performance evaluation. Run: `artifacts/experiment_lab/20261016T162232871937Z` (UTC identifier; local work date October 17). The previous frozen checkpoint is `96358d1`. No main UI, old model, feature engine, original prediction, raw snapshot or original result was changed.

80 entries comprise 72 new strategy/universe configurations and 8 frozen Nasdaq comparators. There are 52 complete new entries, 6 complete imported controls and 22 blocked entries. All four costs were attempted: 232 complete ledgers and 88 verified prefixes. The model budget is exactly 130 unique cached fits, not 130 distinct independent hypotheses. C0/D-all-eight and C3/validation-selected are exact aliases on this run; C1 reproduces frozen A. Configuration IDs encode settings; `(run, experiment_id)` identifies a distinct execution.

Phases A, B, C, D, E, F and CONTROL each have a completion marker and frozen-hash verification. Completion means the registered attempts and checks finished, not that blocked economic exits were solved. The reporting audit separately checks every stored configuration/result hash, 1,246 frozen files, strict label maturity, 48 feasible covariance allocations (zero equal-weight fallbacks), shared eligible cross-sections and control/alias equality. Full/prefix wealth reconstruction maximum error is 7.55e-15. Full test suite: 108 passed, preserving the original 96 tests.

## Development corrections, without tuning

An initial registration attempt failed on duplicate `kind` keywords before strategies ran. Its directory remains preserved. Before successful A execution, a benchmark-state `trend` name collided with the existing stock `trend`; market state names were namespaced. Neither fix changed the registered scientific matrix.

The control-prefix adapter initially passed the saved `eligible` schedule key where the accounting engine expects `universe`; the adapter was corrected and controls rerun. Frozen failures and prefix wealth are reproduced exactly. Reporting initially encountered duplicate `market` keys when combining frozen failure records; the merge was corrected. No model parameters or final results were changed to repair these adapters.

The runner at A–D execution is preserved as `runner_before_control_prefix.py`; subsequent runner edits add frozen-control prefix recording, new-run support and multi-run registry preservation. They do not change scoring, training, selection or accounting for the new strategies. Registration source hashes describe registration-time code; final source hashes and the committed implementation describe the finished reproducible runner. The base Git commit alone is not a claim that newly written code already existed in that commit.

## Reporting choices

Full-period results never substitute a prefix. All blocked errors and exact prefix endpoints are in `failures.csv`; no missing price is forward-filled. S&P blockers include SIVB, SBNY, FRC, BIIB, WBA and SW; Nasdaq blockers involve AZN.N. Historical event/share-unit and missing-label uncertainties remain.

The preregistered endpoint check is provided in `holding_period_robustness.csv`: exact first/last 12 holding-period returns and omission of first/last three holding periods. `robustness.csv` additionally provides explicitly labelled calendar-bin wealth-path slices and a fixed six-month circular-block bootstrap. Neither slice is a freshly executed strategy. `holding_period_returns.csv` reconciles period profit to total wealth and compounded holding returns to terminal equity, assigning boundary price profit to old holdings and new rebalance costs to new holdings.

State tables count distinct decision months, not rows of stocks. They include 83 matured earlier months and 24 test months. All 24 test months have deep trailing worst drawdown, precluding a shallow/deep test contrast. Frozen B retains its own availability-aware policy; it is not silently relabelled as identical to the original candidate universe.

Official XGBoost ranking semantics: https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html . Local installed version 3.4.1, `rank:ndcg`, linear gains, monthly groups, and explicit topk/mean pair settings are recorded per fitted model. No early stopping or final-return tuning was introduced.

All findings are exploratory. Descriptive uncertainty intervals are not multiplicity-adjusted confidence in a selected winner. No untouched confirmation exists. PriceClose plus reviewed event consideration is not certified total return.
