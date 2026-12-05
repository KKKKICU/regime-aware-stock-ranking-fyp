# Pre-index-entry history audit — 2026-10-15

## Observed implementation

`lab.engine.ranking` uses current decision-date membership to choose candidates; `feature_frame` then reads the complete price panel through that date. It does not cut price history at index entry. `lab.lseg.run_price_study` retains full supplied price histories for membership RICs. Membership eligibility and feature availability are already separate.

Frozen input: `artifacts/lseg_runs/20261008T045750866811Z`, monthly_eligibility.csv.gz and observed_membership_intervals.csv for each market, plus price_close_panel.csv.gz.

## Executed coverage diagnostic

Counts are stock-month records across the entire saved schedule, **including its final valuation-endpoint decision**, not unique companies and not only the learned-model test window. This explains why rankable totals exceed the training-panel row counts. Each member-month was matched to exactly one active [join,leave) interval.

| Measure | S&P | Nasdaq |
|---|---:|---:|
| Index member-months | 61,041 | 11,171 |
| Rankable under existing A | 60,027 | 11,089 |
| Excluded under existing A | 1,014 | 82 |
| Already rankable using history before current membership spell | 7,338 | 2,079 |
| Newly recovered by changing entry-only logic | **0** | **0** |
| Fewer than 253 observed valid prices, among RICs present in panel | 745 | 46 |
| Member-months whose RIC is absent from price panel | 228 | 12 |

The pre-entry count is a counterfactual comparison against a deliberately restricted entry-only history: existing rankability is true, but fewer than 253 valid prices lie inside the current membership spell. It is not a claim that the old system excluded these records.

The remaining 41 S&P and 24 Nasdaq excluded records have a panel RIC and at least 253 historical valid observations but fail the strict complete trailing history/feature gate. Cumulative observation count alone does not establish consecutive usable trailing history.

## Interpretation and limits

No frozen feature formula or eligibility rule was changed. The task's proposed pre-entry-history correction is already implemented. The correct number newly recovered is zero.

**True newcomer counts are not established.** First observed provider price is not a verified IPO/listing date. The 745/46 short-observed-history member-months cannot all be labelled genuine IPOs; missing provider history, re-identification, new share classes and spin-offs require separate evidence. Missing-RIC cases are data gaps, not automatically newcomers.

Outstanding requested work: reusable per-row feature-specific counts; IPO/spin-off/provider-gap classification; model-period monthly funnel; separate B coverage after Experiment A. These are not claimed complete by this preliminary audit.
