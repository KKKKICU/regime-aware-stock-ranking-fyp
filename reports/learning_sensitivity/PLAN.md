# LEARNING-CARRY-1 — previous-close demonstration and model-result EDA

Registered 2026-10-29 before the sensitivity run. The user requested previous-date filling for learning and a runnable explanation of the model's weak result. The frozen PIT run, raw LSEG workbooks, processed original price panel, features, labels, rankings, models and primary accounting remain unchanged.

## Separate hypothetical sensitivity

Starting only from the immutable LSEG PriceClose panel, forward-fill each stock's missing closes from its last strictly earlier observed close. Never backfill before the first observed close, fill a benchmark, infer a corporate-action conversion, create cash proceeds, change membership or use later information. Persist a cell-level flag and the last genuine observation date. This is a **hypothetical stale-mark scenario**, not a recovered price or certified economic exit. Use it only in a separate copy of the portfolio backtest, reusing the saved monthly LambdaMART A and momentum rankings and reviewed documented events, at 10 bps. The S&P Top10 and Top50 and Nasdaq Top10 controls are of interest; include all registered sizes from PORTFOLIO-SIZE-1 for paired interpretation. A scheduled order at a stale price is explicitly identified as hypothetical, not executable. If the event engine rejects a terminated security or any other condition, leave the run blocked.

Save observed-versus-filled lineage, every hypothetical result and first failure, exact filled cells used within intended holding intervals, wealth/cost checks, input hashes and a comparison against unchanged primary results. Do not promote these results to the main experiment register's validated model ranking or UI default. No model refit: missing stock closes caused portfolio valuation failures; the original models already trained and produced scores.

## Explanatory notebook

Use original preprocessed monthly panels and frozen saved predictions to display model-result tables, feature-feature Spearman correlation, monthly feature-to-next-return Spearman IC (earlier versus inspected test), LambdaMART versus momentum rank diagnostics, selection overlap/persistence, turnover, contribution concentration and saved wealth curves. Show the carry-forward sensitivity only as a separately labelled scenario. Preserve the executed preprocessing notebook and existing EDA artifacts; add a companion notebook rather than rewriting their historical outputs. All charts and tables must be generated from saved files with no synthetic rows or test-period hyperparameter selection.
