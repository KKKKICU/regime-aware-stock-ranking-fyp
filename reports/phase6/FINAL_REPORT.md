# Phase6 — historical-security reconciliation and data integrity

Parent verified `c33c34c`; new dataset **`data/historical_security/v1/3d26b58ab056199bc30e`**. This is exploratory data-foundation work. No FYP finalisation, model selection, original IR/app-default change, previous-result replacement, model fit or financial backtest.

## What was fixed

Registered source rows now resolve by **market + original RIC + exact company name + snapshot date + workbook/sheet/row** before feature histories are selected. Raw vendor identifiers, local historical-security IDs, issuer CIKs, class descriptions, date-bounded relationships, evidence and approval status are distinct. Local `hs1:` IDs are explicitly vendor-key research scopes, not fabricated PermIDs. Different classes sharing a CIK retain separate security/price keys.

The policy independently reviews every inherited correction; it does not assume old canonical mappings are economically complete. Approved dated-key routing means only a bounded source-key interpretation. Unresolved counterpart collisions, old-DD lineage, duplicate HST exchange rows, missing LILA prices and LUMN exchange continuity are quarantined in the global strict view. Some of those cases are outside the registered 96 intentions. No root matching, fuzzy issuer approval, current-ticker fallback, successor-price substitution or price-history concatenation is allowed.

`raw`, `proposed` and `admitted` panels remain separate. The exact original96 source intentions are retained, without replacing failed names or choosing different hash winners. The original32-per-market raw panels reproduce their old price/target rows exactly. Full-index membership remains observed/provisional; later snapshot resets apply only on their own date. Effective membership is not proof of announcement-time data delivery.

## Bounded JCI resolution

The old named Johnson Controls source row maps to `JCI.N^I16`, **not** the price history also associated with Tyco/current `JCI.N`. The 2015 primary filing establishes old issuer 53669/common stock. The [closing 8-K](https://www.sec.gov/Archives/edgar/data/53669/000110465916143072/a16-17944_18k.htm) independently establishes legal merger at 23:59 New York time on September 2, 2016, old-common delisting and new-company JCI trading September 6. The source leaver date isSeptember 6; predecessor prices endSeptember 2. These corroborate the bounded old-key route, not a continuous successor price series.

The old source intention now selects **8 historical feature rows rather than 128**, removing 35 recent test candidates that belonged to the different raw-key scope. A new limited financial association uses only old CIK 53669 through the half-open endSeptember 6,2016. Parsing cached company facts under unchanged annual rules yields 95 observations. This is not a full-history JCI issuer-chain approval. The closing filing was publishedSeptember 6; its later corroboration is retrospective audit evidence, not an earlier trading signal. The pre-merger financial join is supported separately by the 2015 filing.

## LiLAC resolution and a new action contradiction

The named Class C tracking-stock source row maps to `LILAK.OQ^A18`, restoring **12 historical feature rows** omitted by raw filtering. Exact old prices run throughDecember 29, 2017; standalone `LILAK.OQ` prices beginJanuary 2, 2018. [Liberty Global's primary annual filing](https://www.sec.gov/Archives/edgar/data/1570585/000157058518000065/lg201710-k.htm) confirms the December 29 split-off; the [plan filing](https://www.sec.gov/Archives/edgar/data/1570585/000157058518000257/a2017lg11-k.htm) confirms corresponding-class shares.

The vendor Class C action row describes **Class A** consideration and usesJanuary 2, whereas primary evidence gives a corresponding-Class C distribution afterDecember 29 close. This is a preserved contradiction, not silently corrected executable terms. Whole-Liberty-Global annual ratios remain unapproved for a LiLAC tracking claim. No whole-issuer substitution or new conversion was enabled. `LILA.OQ^A18` has event/reference evidence but is absent from the reconciled price panel; it remains quarantined with no successor replacement. The twelve recovered Class C months end 2017 and do not increase recent Nasdaq breadth.

## Before/after coverage

| market | scope | layer | registered_source_rows | admitted_source_rows | feature_rows | distinct_feature_keys | recent_feature_rows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | original | raw | 32 | 32 | 3184 | 32 | 779 |
| sp500 | original | proposed | 32 | 32 | 3184 | 32 | 779 |
| sp500 | original | admitted | 32 | 32 | 3184 | 32 | 779 |
| sp500 | combined | raw | 48 | 48 | 4875 | 48 | 1199 |
| sp500 | combined | proposed | 48 | 48 | 4755 | 48 | 1164 |
| sp500 | combined | admitted | 48 | 48 | 4755 | 48 | 1164 |
| ndx | original | raw | 32 | 32 | 2442 | 32 | 632 |
| ndx | original | proposed | 32 | 32 | 2442 | 32 | 632 |
| ndx | original | admitted | 32 | 32 | 2442 | 32 | 632 |
| ndx | combined | raw | 48 | 48 | 3778 | 47 | 974 |
| ndx | combined | proposed | 48 | 48 | 3790 | 48 | 974 |
| ndx | combined | admitted | 48 | 48 | 3790 | 48 | 974 |

The two registered routing changes are:

| market | ric | name | proposed_key | status | admitted |
| --- | --- | --- | --- | --- | --- |
| sp500 | JCI.N | JOHNSON CONTROLS ORD | JCI.N^I16 | APPROVED_DATED_KEY | True |
| ndx | LILAK.OQ | LIBERTY GLOBAL LILAC CL C ORD WI | LILAK.OQ^A18 | APPROVED_DATED_KEY | True |

The unchanged original32 cohorts are controls. Expanded S&P recent rows fall 1199→1164; expanded Nasdaq recent rows remain 974. Those counts describe stock-month rows, not separate stocks/models. The new historical-security cohort preserves source intentions; it is not a newly representative index sample. Raw-RIC deduplication before the original hash selection had already discarded some alternative economic intentions. We do not reconstruct a different, supposedly intended first 32 after seeing returns.

## Issuer joins, coverage gates and unresolved cases

| market | new_approved | new_dead | new_dead_approved | minimum_new | minimum_combined | prior_financial_months | minimum_year_any | minimum_year_three | approved_at_least12 | half_dead_approved | new_candidates_at_least8 | combined_at_least15 | prior_financial_months_at_least60 | annual_any_at_least60pct | annual_three_at_least40pct | coverage_gate | ml_gate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | 15 | 4 | 4 | 11 | 32 | 93 | 0.9091 | 0.9091 | True | True | True | True | True | True | True | PASS_CONDITIONAL | BLOCKED_SOURCE_IDENTITY_ACCOUNTING_LIMITATIONS |
| ndx | 13 | 5 | 2 | 7 | 25 | 81 | 1.0000 | 1.0000 | True | False | False | True | True | True | True | BLOCKED | BLOCKED_SOURCE_IDENTITY_ACCOUNTING_LIMITATIONS |

Every inherited primary document is hash/metadata/accession checked. A join requires its own approved issuer association, valid interval and publication date; otherwise all financial values stay missing. Candidate CIKs remain visible for review but never become fallback financial identities. Existing annual definitions, two-session fact availability, amendment handling, currencies and missingness are preserved. Values on retained comparable stock-months agree with the old panel within the stated verification tolerance.

Unresolved full financial joins remain DIS parent-chain, LiLAC tracking scope, QVC tracking scope and Liberty Ventures tracking scope. JCI has only the newly bounded old-issuer association. Generic same-RIC rename/backlabel histories (including WBD), undated reference names and shared-class issuers remain conditional inherited associations, not a permanent-security master. Name-change review inventory is a lead list, not an automatic merger detector. Original and new labels crossing known old-JCI/LiLAC security transitions are flagged for training; candidate eligibility is not filtered using later outcomes.

The Nasdaq gate remains failed, including its seven-name recent breadth below eight. It is not rescued by pre-2018 LiLAC rows. All original numeric criteria are recomputed, not lowered. The S&P coverage result alone does not pass source/identity/economic-accounting gates: WBA's contingent right, historical share/return units and other transition limitations remain unresolved. No financial/model comparison was forced.

## Historical-cohort feasibility

`coverage_feasibility_inventory.csv` lists unregistered first-observed and later-entry keys, including inactive/former names, in a documented source/hash order independent of returns. It fetches/adopts none. Former membership is not identical to company death. Multiple share classes remain separate; tracking claims require segment-specific economic evidence. Dated snapshots/events and existing raw financial sources support further bounded data work, but no whole-index dated CIK coverage is established. Missing identities/prices remain part of the denominator.

## Previous experiment impact and minimum future rerun

`previous_experiment_impact.csv` inventories 30 learned configurations, not 30 new experiments or hundreds of independent fits. The ten expanded S&P information configurations inherit the changed JCI training/candidate scope; their momentum/equal-weight controls also need the same reconciled population. Original 32 controls need not be refitted for this routing repair. Nasdaq extension was blocked before fitting and stays blocked. Broader PIT campaigns continue to carry the original provisional membership/unit limitations; their results were not recalculated or relabelled corrected.

After required gates pass, the smallest useful comparison is **one frozen expanded-S&P price-only Ridge/LambdaMART pair plus cohort momentum/equal/native benchmark at the existing 10bps**, followed by the same price+availability versus combined financial pair only if issuer/coverage/accounting gates support it. Use the same calendar and common outcomes, with sample-change versus model-change effects separated. No new settings grid or promotion from observed return. All reused dates remain exploratory. This is a recommendation, not an executed experiment.

## Executed validation and limits

Mechanical review: 96 registrations preserved; 3742 source rows; 13 dated snapshots; 42621 exact feature/target row comparisons; 2695 old input hashes; seven original workbook hashes. Common financial-value maximum difference: 0. Byte-exact rebuild count is recorded separately. Focused and full test logs are in this folder. No price/share/proceeds creation; prior event register remains byte-identical.

A source-scope approval, passing test, or byte-exact rebuild does not prove economic completeness. Complete permanent IDs, adjustment factors/dividends, historical issuer chains, announcement availability and terminal outcomes are still incomplete. Newly generated admitted panels are suitable for conditional coverage/identity research; they are **not certified total-return data or permission to present complete corrected strategy performance**.

## Primary retrieval evidence

- [jci_merger_2016.html](https://www.sec.gov/Archives/edgar/data/53669/000110465916143072/a16-17944_18k.htm): HTTP 200, SHA256 `5bf69a7b4bb80c22679ae256ce7207c7069905e8c8795e870871bf63f806ce67`.
- [liberty_2017_10k.html](https://www.sec.gov/Archives/edgar/data/1570585/000157058518000065/lg201710-k.htm): HTTP 200, SHA256 `03ef9c86c6b0afa34d5b3f8c2b3bda36d1ebb26a17dfc8e94e929bf5c632b4b3`.
- [liberty_2017_11k.html](https://www.sec.gov/Archives/edgar/data/1570585/000157058518000257/a2017lg11-k.htm): HTTP 200, SHA256 `954b496fa9f2809113a5656cf615b4dfaa02b021dff5475f9011125d92577148`.

Only three bounded primary documents were fetched with the existing properly identified SEC client; all returned 200. Previous source bytes, failed attempts, model artifacts and results were preserved. See `DEPENDENCY_MAP.md`, `REPRODUCIBILITY.md`, the dataset manifest and `verification.json` for exact inputs and execution.
