# Ten-grade LambdaMART with nested early stopping

**GRADE-STOP-1: implemented and executed on the existing real LSEG point-in-time Nasdaq panel.** This completes the missing cell in the five/ten training grades × fixed100/nested stopping comparison. It does not merge previous variants or select a new default. Run: `artifacts/grade_stop/20261101T164219057761Z`. Registration: `PLAN.md`. All upstream data, configurations and results remain unchanged.

## Result: a large later gain, without consistent superiority

All figures below include10bps transaction costs. The first window covers2024-02-01–2026-02-02 (24 holding periods); the later window covers2026-02-02–2026-10-01 (8 holding periods). **The later returns are cumulative, not annualized.** These are PriceClose/event-accounting backtests, not certified total returns.

| Training labels / trees | Original-window CAGR | Original max drawdown | Later cumulative return | Later max drawdown |
|---|---:|---:|---:|---:|
| Five / fixed100 |19.71%|−39.91%|38.14%|−20.63%|
| Ten / fixed100 |9.29%|−35.81%|63.04%|−37.40%|
| Five / nested stopping |16.13%|−31.77%|32.43%|−14.14%|
| **Ten / nested stopping (new)** |**6.89%**|**−40.78%**|**89.54%**|**−29.07%**|
| Simple momentum |26.88%|−36.84%|67.03%|−39.17%|
| NDX price benchmark |21.71%|−22.93%|18.39%|−11.31%|

The new ranker exceeds momentum by22.51 percentage points of later cumulative return with a smaller later drawdown, but substantially underperforms momentum and every other cell by original-window CAGR. It also has the worst original-window drawdown of these comparators. It is inaccurate to conclude that the combination solves LambdaMART's generalization problem.

Stopping changes five-grade returns by−3.58pp original CAGR/−5.71pp later cumulative; with ten grades it changes them by−2.41pp/+26.49pp. The descriptive difference of differences is+1.18pp/+32.21pp respectively. These nonlinear portfolio contrasts show strong window dependence, not a causal interaction estimate or statistical significance. Neither window is an untouched holdout.

![Matched complete wealth curves](figures/four_cell_wealth.png)

## Exactly what was combined

The original eight raw economic features, continuous stock-minus-SPX next-execution-close target, exponential-gain `XGBRanker(rank:ndcg)`, depth3, learning rate0.05, seed42, native regularization and topk10 pair construction remain the reference settings. Training uses ten tie-preserving monthly grades; evaluation uses the SAME five grades for all cells. Monthly equal-weight Top10, next-session-close execution, quarterly refits, prices, membership, reviewed events and all four costs remain unchanged. There is no momentum initialization, percentile-feature transform or trust gate in this ranker.

Each year's existing earlier training is split again: its last six matured monthly groups stop training, with at least60 earlier purged fitting groups. Max300 trees and patience25 match the previously registered five-grade stopping procedure. Outer12-month validation does not select stopping iterations. Then complete earlier training is refitted at the selected count for validation; outer quarterly refits use all then-matured observations with the same annual count. Selector models are never deployed.

| Outer year | Inner fitting groups | Stopping groups | Selected/deployed trees | Selector trees including patience |
|---|---:|---:|---:|---:|
|2024|63|6|8|33|
|2025|75|6|3|28|
|2026|87|6|26|51|

All14 validation/outer refits contain exactly their selected tree counts; three selector models retain their full stopping histories. No second search, changed patience or hand-selected number of trees followed inspection of returns. Small stopping blocks give noisy estimates. Native stopping curves use ten-grade gains and must not be compared numerically with five-grade curves as evidence of improved accuracy.

![Actual ten-grade inner learning curves](figures/stopping_curves.png)

## Earlier validation, kept separate from stopping

Common five-grade exponential NDCG10 changes against ten/fixed100:2024+0.01607,2025+0.02194,2026−0.00160; mean+0.01214. Mean RankIC improves+0.00940. The unchanged descriptive advancement screen **PASSES**.

Against five/stopping, NDCG changes+0.03063,+0.01030,−0.02623; mean+0.00490. Mean RankIC falls−0.02869, so that same screen **FAILS**. This mixed evidence is retained rather than selecting whichever comparison favors the new model. Screens are not tests of statistical significance and do not establish profitability.

## Investigating the later return

The first later case,2026-01-30 selection/execution2026-02-02, **loses3.45% net**, capturing1/10 observed later winners. Every eligible candidate and its actual native SHAP/score remains in `first_later_case.csv`. Later mean observed-winner capture is2.75/10; mean score RankIC0.06535. These are descriptive, observed-outcome diagnostics with missing-label limitations.

The largest monthly net gains are30.91% (Apr1–May1),30.82% (May1–Jun1) and19.48% (Sep1–Oct1). Independent equal-weight raw-price endpoint calculations, including actual starting trade costs, reproduce all32 holding-period net returns to numerical precision. All320 selected security-period histories have positive finite observed closes throughout their holdings;7,000 security/session observations were checked. No carrying forward or invented exit was needed for these selected portfolios.

Later annualized daily volatility is57.50%,beta2.22 versus NDX, despite a smaller drawdown than momentum. Returns remain concentrated in semiconductor-related names; this description follows the actual holdings and is not a causal news explanation.

| Window | Top1 positive name: net-gain share | Top5 net-gain share | Top10 net-gain share |
|---|---:|---:|---:|
|Original|CEG:80.44%|280.52%|386.27%|
|Later|MU:22.29%|76.61%|108.20%|

Later top5 are MU,MRVL,SNDK,INTC,AMAT. Their shares of **positive security profit**, as distinct from net profit after losing names/costs, are16.90%/58.10%/82.06% for top1/5/10. Shares above100% of net gain mean losses elsewhere offset those contributions. Original top5 are CEG,NVDA,WBD,AVGO,AMD. Full quantities/names are in `concentration.csv` and the saved security ledgers.

A notably large supplied observation is MU542.21→1035.50 from May1–Jun1 (+90.98% PriceClose). Large changes are traced back to imported observations and selected original workbook cells in the review. This verifies import fidelity; it **does not independently certify market prices, corporate-action adjustment, dividend treatment or share-unit consistency**. Do not interpret the large later gain as externally verified economic alpha. Raw workbook/source hashes and original prices remain unchanged.

Costs remain monotonic: original CAGR8.48%/7.68%/6.89%/4.55% at0/5/10/25bps; later cumulative91.41%/90.47%/89.54%/86.76%. Higher transaction costs do not explain away the window dependence. Full risk, turnover and cost metrics: `comparison.csv`.

## Validation, failures and limitations

Full suite: **143 tests passed**, including new regression coverage proving ten-grade labels reach BOTH native inner blocks, exact selected-count deployment, persisted exponential-gain configuration and invariance to later target pollution. The full test log includes existing expected bare-mode Streamlit warnings.

Independent review checks saved artifact/frozen hashes, unchanged processed inputs, native predictions and SHAP decomposition, model trees/cutoffs, actual Top10 choices/equal weights/membership, accounting, period products and direct raw-price endpoint returns. All517 unique endpoints match925 imported market records;8 original workbook cells for the four largest security-period gains match exactly. Evidence counts and source-cell checks are in `verification.json`; native models/selection checks/period returns/source traces remain separate CSVs. Eight cost/window ledgers complete, max independent wealth error2.89e-15. All1,721 upstream files remain unchanged.

Two review-only implementation errors were corrected and rerun: arbitrary sklearn kwargs are not restored on native model reload (check persisted native objective instead); one CSV decision column initially remained a string in an added endpoint check (parse it explicitly). Both failed traces are preserved. Neither error changed training, model files, choices, ledger results or the registered procedure. There was no failed research fit or blocked portfolio in the new run.

The original fixed-sample result, frozen A, S&P unresolved exits, previous80-entry lab, completed four-path runs and application defaults are preserved. This test is **Nasdaq only**; no new S&P performance claim or UI promotion is made. Membership/identity coverage, missing training/evaluation outcomes, uncertified adjustments, six-month stopping noise, repeated historical experimentation and absent prospective evidence remain material limits. Sep30 rankings have an incomplete holding period and are explicitly pending, not a live November recommendation.

## Decision and next action

**Retain the combination as an exploratory comparator. Do not promote a historical winner or add further components based on this later gain.** The 2×2 question is now answered: ten grades and stopping can interact strongly, but the benefit is not consistent across windows and earlier validation does not unanimously favor it. Five-grade stopping remains the lower-drawdown comparator; the new cell is a separate higher-risk, window-dependent candidate.

Next justified model evaluation is a fixed comparison of these existing candidates and momentum on newly available, reconciled outcomes after the current incomplete endpoint. Before attaching economic confidence to the later gain, verify unusual vendor price/adjustment observations independently. Preserve the predeclared configuration and actual negative cases rather than refitting to these inspected returns.

## Reproduction

From the repository root:

```sh
.venv/bin/python -m lab.grade_stop
.venv/bin/python -m lab.grade_stop_review artifacts/grade_stop/20261101T164219057761Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The first command creates a NEW timestamped run with identical registered rules and checks upstream hashes. Pass its printed path to the second command to review that new run; the path shown is the completed checkpoint. `reports/grade_stop` is the regenerable review location, while each run's models/ledgers/configuration/source/hashes remain immutable. UI launch is unchanged; no experimental method is silently made the default.
