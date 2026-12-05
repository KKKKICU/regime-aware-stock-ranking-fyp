# MOMENTUM-ANCHOR-1 — registration before training and outcome evaluation

Registered 2026-11-01. The user authorizes building and executing a genuine learned model following the first-decision investigation. The earlier frozen LambdaMART A, paper-transfer study, 80-entry lab and score blends remain separate historical controls. This is one bounded new learning formulation; no parameter search, final-return optimization or new indicator.

## Hypothesis and single change

Does fitting LambdaMART as a correction to a contemporaneous momentum starting score retain useful momentum structure better than learning the entire ranking from a constant starting score? This differs from previous 50/50 post-fit score blends: the momentum prior enters the ranking loss **during fitting**. XGBoost's documented `base_margin` supports supplying an initial score during both fitting and prediction: https://xgboost.readthedocs.io/en/stable/prediction.html#base-margin .

M0 original-config control uses existing `research.fit_ranker` with depth3, 100 trees, learning rate0.05, seed42, hist CPU/two threads, linear five relevance grades and original topk pair sampling. Depth3 is the saved Nasdaq A depth for both 2024 and 2025; carry it forward into 2026, without choosing a new configuration from returns. M1 uses **identical model parameters, features, labels, sample groups, fitting dates and accounting**, but supplies the base margin `(rank(mom12_1, average ties) - (N+1)/2) / N` within the full eligible monthly cross-section. The range is approximately [-0.5,0.5], with mean zero and fixed scale chosen here, before evaluation. Compute margins on all eligible candidates before excluding missing training labels; no future return, final winner flag or survivor filter enters this prior. The fitted trees can strengthen, weaken or reverse this prior using observed past labels. No hand-picked securities or later-outcome rule.

## Source and time boundaries

Use original unfilled LSEG snapshot `66d5c0c2d8af723b0ad2`, prices `artifacts/lseg_runs/20261008T045750866811Z/price_close_panel.csv.gz`, observed Nasdaq membership and reviewed exit terms. Existing verified membership support ends 2026-10-01; prices end 2026-10-06. Rebuild features/labels with existing `engine.decisions` and `research.model_table`, keeping original SPX-relative labels and eight original features. Verify all overlapping rows against the frozen monthly panel. Membership, feature completeness, observed outcome and price/trading availability remain separate.

Earlier 12-month chronological validation at each year-start uses the existing preferred60+12 `split_history`, strict label-end purging and fixed parameters. No validation result changes configuration. Quarterly outer refits follow original first decision/April/July/October dates and include only labels ending strictly before each fitting cutoff. Monthly cross-sections stay intact.

## Evaluation windows and fixed controls

1. Reproduction/exploration: January2024–December2025 decisions, holdings2024-02-01–2026-02-02. M0 must reproduce saved A scores/ranks/wealth to numerical tolerance. This extensively inspected history is not fresh confirmation.
2. Later extension: **January–August2026 decisions**, holdings2026-02-02–2026-10-01. These are all additional completed monthly periods supported by current source bounds. Use all eight, including losses and missing outcomes; do not choose endpoints from performance. Earlier daily monitoring examined some 2026 prices, so this is new ranking evaluation, **not a claim of pristine untouched data**, and is too short to establish durable skill. Report cumulative return first; annualized values are secondary mechanically calculated figures.

Each window compares M0, M1, simple12–1 momentum and the native NDX price benchmark, equal Top10 weights, next-session-close execution, no leverage, existing cash/event treatment, costs0/5/10/25bps. Reuse exact accounting and independently reconcile shares/cash/costs/events. A missing held or execution price blocks that portfolio; never carry prices, invent proceeds, replace a stock or summarize a successful prefix as a full return. Ranking diagnostics report missing labels. Save all failures. The final September2026 decision may be scored as a pending-outcome case, with no performance claim.

## Evidence and authenticity checks

Save actual XGBRanker JSONs, full candidate features/margins/tree corrections/SHAP contributions/predictions, training rows and label fingerprints, model parameters, cutoffs, rankings, selections, trade and daily ledgers, cost/risk/concentration metrics, validation and monthly RankIC/NDCG10, later best-ten capture counts as hindsight diagnostics, input/output hashes, versions and commands. Replay saved models; verify contribution sums and required margins. Confirm prediction is unchanged when target/outcome columns are altered, features match an independently truncated price panel, future-only rows cannot enter fitting, and original outputs remain hash-identical. Include actual first later case and the latest source-supported pending case. Unit fixtures may be synthetic but all portfolio/model-result claims use supplied real LSEG observations.

Interpretation: keep M1 only as an experimental comparator if learned corrections show plausible, stable evidence. Never select margin strength, parameters, features, cost or portfolio size from this run. If it loses or blocks, preserve the result and investigate concrete data/code defects before making any further hypothesis.
