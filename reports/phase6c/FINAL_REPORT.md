# Phase6C — price units,ranking eligibility and bounded progress

Starting verified clean HEAD 6977895. No IR/default/model choice change. No model fits,new stock-price downloads,performance-metric comparison or portfolio backtest. New artifact run `artifacts/phase6c/20261113T112952258758Z`. Source evidence and numerical diagnostics are distinct from economic performance certification.

## What was newly learned

The [newly retrieved LSEG corporate-actions guide](https://developers.lseg.com/en/article-catalog/article/workspace-corporate-actions-content-set-guide) distinguishes full event-factor history from its latest-split legacy field and separates capital-change versus pricing-only factors. The [quote-currency example](https://community.developers.lseg.com/discussion/104228/tr-closeprice-currency-conversion-does-not-work) documents the price-specific currency companion. These primary documents improve the acquisition specification;they do not supply new observations for our securities.

**A pricing-only adjustment need not change legal share quantity.** Consequently,a reciprocal price factor is not automatically a legal-share certificate. Phase6B's strict adapter already requires independent unit evidence;no false certificate was issued. The new paired-price validator explicitly returns no certified legal quantity,even when price reconstruction matches. It rejects missing/duplicate events,mixed vintage/currency and unconfirmed/rescinded applied-history rows. Its tested fixtures are algebra/schema cases,not invented market data.

No new LSEG adjusted/unadjusted pairs or complete applied-factor histories were found locally. Existing seven exports and their original formulas lack these requested paired fields/factor records. WBA was not researched again. Phase6B's separate ClassC legal correction remains disabled;no price or corporate-action accounting output was fabricated. LiLAC's known19.89→13.6651 boundary cannot be cured by selecting a convenient ratio. A vendor market/exdate and legal-distribution date can differ without either being wrong.

## What actually ran without retraining

We replayed the saved Phase 2 Ridge (alpha 10) and frozen L0 LambdaMART (ten grades and earlier-validation stopping) at four existing 2026 decisions in both markets. This is NOT a rerun of the smaller financial 32/48-cohort models and NOT a new economic ranking comparison. Frozen parameters/weights and eight features remain unchanged. The independent cached universe was originally selected by a prior LambdaMART holdings audit:it is ex-post/model-selected,not an unbiased opportunity sample.

| market | decision | cached_overlap | qualified | minimum_comparison | status |
| --- | --- | --- | --- | --- | --- |
| sp500 | 2026-05-29 | 25 | 25 | 15 | NUMERICAL_DIAGNOSTIC_ONLY |
| sp500 | 2026-06-30 | 26 | 26 | 15 | NUMERICAL_DIAGNOSTIC_ONLY |
| sp500 | 2026-07-31 | 26 | 26 | 15 | NUMERICAL_DIAGNOSTIC_ONLY |
| sp500 | 2026-08-31 | 26 | 26 | 15 | NUMERICAL_DIAGNOSTIC_ONLY |
| ndx | 2026-05-29 | 30 | 30 | 15 | NUMERICAL_DIAGNOSTIC_ONLY |
| ndx | 2026-06-30 | 33 | 33 | 15 | NUMERICAL_DIAGNOSTIC_ONLY |
| ndx | 2026-07-31 | 33 | 33 | 15 | NUMERICAL_DIAGNOSTIC_ONLY |
| ndx | 2026-08-31 | 33 | 33 | 15 | NUMERICAL_DIAGNOSTIC_ONLY |

Every admitted numerical diagnostic row has253 complete positive trailing source and cached publisher quotes,all within display-cent tolerance. Source features match saved features,model hashes verify,and training labels ended before each model cutoff≤decision. Native Ridge and LambdaMART predictions reproduce exactly across 464 rows in 8 market-month groups. The benchmark input remains the original source SPX;publishers may share feeds. No target values were read into this driver or written to diagnostic outputs.

We then recomputed inputs using the cached publisher's rounding and an independent constant scaling(stock×7,index×0.125). These are temporary diagnostic matrices,not new default data. Because these features use returns/ratios,a constant unit scaling should cancel. It did:largest feature difference 3.11e-15. There are 48 method/input group comparisons,not that many independent model discoveries.

| family | comparison | groups | minimum_top10_overlap | minimum_score_order_agreement | maximum_score_difference |
| --- | --- | --- | --- | --- | --- |
| lambdamart | constant_rescaled | 8 | 10 | 1.0000 | 0.0000 |
| lambdamart | publisher_rounded | 8 | 10 | 1.0000 | 0.0000 |
| momentum | constant_rescaled | 8 | 10 | 1.0000 | 0.0000 |
| momentum | publisher_rounded | 8 | 10 | 1.0000 | 0.0001 |
| ridge | constant_rescaled | 8 | 10 | 1.0000 | 0.0000 |
| ridge | publisher_rounded | 8 | 10 | 1.0000 | 0.0000 |

Every Top10 within the matched restricted candidate set remained unchanged in these tested groups;this is not a claim about the original full-opportunity portfolio Top10;LambdaMART scores were identical even with publisher rounding. Thus those two numerical effects do not explain weak ranking behavior in these groups. This does NOT rule out event-dependent rebasing,wrong labels,training issues or poor predictive information. No RankIC,NDCG,forecast-error or investment-return table was generated without the economic-label gate. Ranking stability is not accuracy,recommendation confidence or a calibrated probability.

## Paired observations:available versus missing

| provider | ticker | rows | first | last | cash_dividend_rows | max_dividend_factor_identity_error | note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| YAHOO_LEGACY_AUXILIARY_NOT_LSEG | MSFT | 2953 | 2015-01-02 | 2026-09-30 | 47 | 0.0000 | Close may already be split-adjusted;not a raw legal-share certificate;no data inserted into LSEG |
| YAHOO_LEGACY_AUXILIARY_NOT_LSEG | SPY | 2953 | 2015-01-02 | 2026-09-30 | 47 | 0.0000 | Close may already be split-adjusted;not a raw legal-share certificate;no data inserted into LSEG |

The existing legacy Yahoo cache genuinely contains both Close and AdjClose,and 94 cash-dividend observations across these two instruments. Their daily adjustment-ratio identities were checked,not injected into LSEG. Yahoo Close may itself already be split-adjusted;calling it certified as-traded is unsupported. This is a labelled other-provider convention diagnostic only,not a substitute source or a repaired LSEG dataset. Its limited pair evidence does not certify terminal cash conversion or all corporate actions.

For LSEG cases,the unadjusted/adjusted paired status remains NOT_AVAILABLE. Original PriceClose,exports requested corporate descriptions/exdates,and primary legal terms are not a complete applied-factor table. See the unresolved inventory and separate acquisition CSVs. Absolute unit uncertainty does not necessarily affect within-segment return features(as the scale test shows),but unknown event-dependent changes can affect labels and terminal cash/share accounting.

## Ranking versus portfolio eligibility

| study | requirements | status | reason |
| --- | --- | --- | --- |
| Frozen model/input reproducibility | Identity/quotes/features/hash/chronology;no future outcome metric | VALID_WITHIN_NUMERICAL_SCOPE | 8matchedgroups,constant scale/publisher precision checks;not economic skill |
| Legacy Yahoo MSFT/SPY pair diagnostic | Existing separate-provider Close/AdjClose/dividend fields | VALID_WITHIN_PROVIDER_CONVENTION_SCOPE | Paired observations already present;not LSEG or as-traded legal shares |
| Original32 financial pilot ranking comparison | A plus unchanged15candidate/Top10 gate | BLOCKED_SOURCE_COVERAGE | Only1S&P/3Nasdaq keys overlap cached independent histories;do not lower minimum |
| Restricted cached35 predictive ranking comparison | Full A:identity/membership/inputs/economically supported labels/chronology | BLOCKED_ECONOMIC_LABEL_GATE | No complete per-event convention evidence;no RankIC/NDCG/error/return computed |
| Original32 ranking comparison after university export | Same frozen scores/common valid labels/A and coverage | AWAITING_SOURCE_EVIDENCE | Label-specific exclusions independent of returns;later liquidation outside interval not blanket block |
| Reconciled expanded48 S&P trained-model comparison | A/corrected training cohort and fixed protocol | AWAITING_SOURCE_EVIDENCE_AND_REFIT_JUSTIFICATION | Old currentJCI scope changed;do not call old weights retrained/corrected |
| Any complete WBA-dependent portfolio comparison | B supported marks/legal quantities/residual asset valuation | BLOCKED | No contingent-right value or zero-writeoff primary substitute |
| Other portfolio evaluation | B per-path execution/share/cash/action/mark/cost support | CONDITIONAL_OR_BLOCKED_BY_OWN_EVENTS | Not automatically blocked by unrelated WBA;need own complete evidence |
| Financial-information comparison | A plus C approved dated issuer/availability/missingness controls | CONDITIONAL_PENDING_REQUIRED_SOURCES | Unresolved tracking joins staymissing;C not required forprice-only |
| New prospective decisions | D fresh reconciled data/frozen configs/pre-outcome timestamps | BLOCKED_MISSING_FRESH_INPUTS | No packet/trade/outcome fabricated |

A later unresolved liquidation is not required to score a separately valid earlier label. The new row gate tests this explicitly;an unresolved transition within a target interval still blocks unsupported outcomes. A requires exact identity,membership,available features,interpretable same-claim labels,quote support and chronology. B independently requires execution/marks,legal quantities/actions/cashflows/costs. C applies only when financial information is used. D requires fresh inputs and real pre-outcome timestamps. No gate was waived or converted from conditional toPASS merely to obtain a result.

The original 32 financial cohorts overlap the independent cache by only 1 S&P / 3 Nasdaq keys. We did not lower the registered 15-candidate minimum,buy fewer stocks or declare a 3-name comparison meaningful forTop10. The broader frozen-model numerical check was independently justified by source reproducibility,not by returns. Neither full-index generalisation nor a corrected48cohort performance claim follows from it. Refitting old weights on the corrected48cohort remains a separate future decision after source gates.

## Other useful work and stopping boundary

The source-derived entry inventory remains a data-feasibility list,not a newly admitted training cohort:

| market | cohort | unregistered_keys | dead_ric_keys | admitted_for_new_learning |
| --- | --- | --- | --- | --- |
| ndx | INITIAL_UNREGISTERED | 59 | 11 | 0 |
| ndx | LATER_OBSERVED_ENTRY | 87 | 4 | 0 |
| sp500 | INITIAL_UNREGISTERED | 456 | 92 | 0 |
| sp500 | LATER_OBSERVED_ENTRY | 258 | 29 | 0 |

Failed/inactive identities stay visible;no Nasdaq breadth threshold was lowered. IR/UI gap assessment is in `IR_UI_RESEARCH_GAPS.csv`:the implementation objectives have substantial existing evidence,but economic-return and untouched/prospective validation remain incomplete. Prior negative RQ3 findings are unchanged. No dashboard changes were necessary for validation,so defaults and screens were preserved.

Prospective evaluation remains NOT_STARTED_INPUT_DATA_MISSING,with no packet/trade/outcome created. The prior snapshot endsOctober 6 prices / October 1 membership;the existing earliest protocol remainsNovember 30 decision / December 1 execution. No verified authenticated LSEG session was available in this execution context;this is not a claim that the university lacks an entitlement. No login bypass or authenticated price-API call was attempted.

## Exact next task

**Stop repeating unit searches now.** Use `LSEG_ACQUISITION_CHECKLIST.md`,`exact_field_requests.csv` and the 11-RIC,date-bounded request table through university access. Preserve actual outputs,missing responses and adjustment vintage. The key full-factor request differs materially from the legacy field;the checklist also separates prices,dividends,legal shares and organisation versus instrument identities.

To unlock a useful frozen ranking comparison after the bounded check,an optional unchanged 32-security S&P export list is supplied. Existing models need no identity-driven refit for that original cohort. First validate common labels with source-based exclusions and originalbreadth/Top10 assumptions;an unresolved WBA terminal interval need not block earlier or unrelated valid labels. Do not exclude a security/date because its return is poor. Report source-selection bias and unknown-label coverage. A portfolio comparison remains separately gated;do not omit its failing equal-cohort control to force completion.

If university exports cannot supply the required evidence,the defensible result is the completed numerical/source assessment and explicit evaluation boundary—not invented continuity or another settings search. No final FYP/model selection is made. Reproduction,tests,old hash checks and source records are retained beside this report.
