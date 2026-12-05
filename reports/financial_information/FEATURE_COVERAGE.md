# Annual-information coverage and preprocessing

The identity and coverage gates were registered before new predictive results in `EXPERIMENT_PLAN.md`. **Both markets pass for the registered cohort only.** There is no complete-case candidate screen and no removal of unsuccessful historical issuers.

| Gate / population | S&P cohort | Nasdaq cohort |
|---|---:|---:|
| Registered / approved mappings |32/32|32/32|
| Inactive RIC mappings |8/8|7/7|
| Processed stock-months |3,184|2,442|
| Monthly groups |128|116|
| Panel dates |Jan2016–Aug2026|Jan2017–Aug2026|
| Earlier groups with financial information |93|81|
| Evaluation groups |35|35|
| Evaluation stock-months |779|632|
| Price-qualified candidates per test month |21–24|18–19|
| Minimum evaluated-year any-financial coverage |100%|100%|
| Minimum evaluated-year three-of-five coverage |95.29%|100%|

The gates required24/32dated mappings, at least half the inactive sample mapped, at least15candidates in every test group,60earlier financially supported months,60%any-feature and40%three-feature coverage in every evaluated year. They were not lowered after coverage/results were inspected. A pass permits a small pilot; it does not establish a representative500/100-security panel.

## Actual financial inputs

13,732accepted observations cover64issuers:13,347USD and385CNY records. Forms:13,040 fact records from 10-K, 454 from 20-F, 216 from 10-K/A and 22 from 20-F/A. These are fact observations across accessions, fiscal periods, concepts and amendments, not13,732independent issuer-years. Source accessions/acceptance, filing dates, fiscal periods, namespace/tag priority, currency/unit, duration and values remain in `annual_observations.csv.gz`. CNY is used only for dated, source-supported JD/Baidu ratios. No FX or per-share conversion.

Five predetermined annual characteristics:

- Revenue growth:current annual revenue divided by prior same-concept/currency annual revenue, minus1; prior fiscal end300–430days earlier.
- Net margin:annual net income divided by same-fiscal-end annual revenue.
- Operating cash flow/assets:annual CFO divided by year-end assets.
- Financial leverage:total liabilities divided by year-end assets; this is not a pure debt ratio.
- Capital expenditure/assets:annual PPE purchase cash outflow divided by year-end assets.

The explicit US-GAAP/IFRS tag lists are in `lab/financial_features.py`. Missing standard tags are not silently replaced with custom concepts, net-income-to-common, current-quarter values, zero expenditure, or liabilities inferred by a balancing identity. No revenue is manufactured for banks/REITs. Missing revenue does not suppress independently available balance-sheet/CFO ratios.

Annual flows require330–400days; annual fiscal-end alignment allows14days around the filing's fiscal anniversary for52/53-week reporting. Balance observations must share the relevant fiscal end. Facts are linked to actual annual submissions and acceptance metadata; facts with conflicting dates or values are quarantined. Latest known revisions can change a historical fiscal-period value **only after that revision becomes available**. Availability is the later filing/acceptance calendar day plus two full subsequent XNYS sessions. Financials older550days are missing. No current ratio or revised annual value is backfilled into earlier decisions.

## Actual gaps and sanity checks

| Test stock-month feature coverage | S&P | Nasdaq |
|---|---:|---:|
| Revenue growth |95.51%|94.46%|
| Net margin |80.36%|83.07%|
| CFO/assets |100%|100%|
| Liabilities/assets |88.06%|66.77%|
| PPE capex/assets |59.31%|87.82%|

These uneven gaps can encode issuer/industry/accounting taxonomy. Availability controls are therefore essential, even with100%any-feature coverage. Detailed per-issuer counts, every decision's coverage and year breakdown are saved. An issuer with zero fully complete rows is not necessarily an issuer with no useful financial information.

Twenty fact records from KLA accession`0000319201-20-000047` have companyfacts filed2020-08-10 versus submissions filing/acceptance2020-08-07. They were excluded; no date was chosen to maximize coverage. The largest revenue growth, RoyalCaribbean's477.01% at2023-02-28, was traced to8.84054bn/1.532133bn−1 in the known2022annual filing. It is a real low-base/recovery observation in this extraction, not automatically an error or proof of sustainable growth. It was neither clipped nor chosen as an extra predictor.

Across both panels5,619stock-months have documented financial-value provenance; seven have no derived values. All nonmissing feature references satisfy publication<=decision and identity validity. Full outer targets retain two unknown S&P outcomes (Walgreens and EA) and zero unknown Nasdaq outcomes. Earlier training also contains missing raw labels; only genuinely observed matured targets enter fitting. This missing-outcome mechanism may be nonrandom and is not repaired by adding financial features.

## Processing and control integrity

Original price features, targets, dates and candidates match the upstream panels exactly. Source financial missingness remains NaN. Ridge uses training-only medians, zero only for wholly missing training columns, weighted scaling and the original target normalization. LambdaMART uses native missing values. Five explicit availability flags are added only in the registered information arms. No resampling, label-based imputation, future financial completeness selection, test-selected tag choice or final-return-selected transformation.

A separate cached-source rebuild reproduced all seven processed outputs byte-for-byte. Thirteen new regression tests plus220existing tests pass; the new tests cover annual versus quarter filtering, issuer mismatch, acceptance delay, later amendments, fiscal calendars, currency, stale/missing features, no future-imputation leakage, retained candidates, real ranker reload, binary32 CSV representation, cache integrity and declared SEC contact. Full native-fit, chronological and financial replay results are recorded separately.
