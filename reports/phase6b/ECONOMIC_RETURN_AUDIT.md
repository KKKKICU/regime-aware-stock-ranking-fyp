# Economic return audit — Phase6B

Parent verified **b08fd68**, clean tree. New economic evidence version: `data/economic_returns/v1/56d095d229b8219425b2`. This is exploratory verification,not a final FYP/model decision. Old prices,features,targets,models,ledgers,canonical events,IR and application defaults remain unchanged. No fits or new strategy backtests.

## Main conclusion

**The small reconciled-S&P comparison is not yet executable under its registered gates.** This conclusion does not depend on unresolved SEC mappings alone: price-only arms do not require financial issuer coverage. The equal-cohort control still encounters WBA's unvalued residual right; forced cash/stock events require conversion between stored price units and legal shares. Dataset-wide label/action conventions remain incompletely certified. A financially incomplete path has not been made complete by the new identity layer.

## 1. What the price field means

The [LSEG developer answer](https://community.developers.lseg.com/discussion/19679) describes PriceClose as corporate-action adjusted. [Further provider guidance](https://community.developers.lseg.com/discussion/comment/29040/) says treatment depends on market and regular cash dividends are generally excluded. [The parameter guidance](https://community.developers.lseg.com/discussion/121346/query-prices-adjustes-and-unadjusted-for-time-series/p1) distinguishes PriceClose from ClosePrice's Adjusted option. These are provider guidance,not a batch-level adjustment certificate. We do not change fields or request a different source silently.

The stored exports request `TR.PriceClose`,not a total-return index or a dated applied-factor table. CRWD/KLAC provide concrete split-adjusted observations. Therefore **uniformly unadjusted literal closes is disproved**. Exact full-history split/dividend/rights/demerger factors and currency/share-unit metadata remain unavailable. It would also be unsupported to call every security a dividend-adjusted series,or to infer a mixture of raw/dividend-adjusted returns merely from different price scales. The defensible classification is corporate-action-adjusted price histories with event-specific unit uncertainty;ordinary cash dividends are not assumed reinvested.

| ric | observations | first_valid | last_valid | return_classification |
| --- | --- | --- | --- | --- |
| MU.OQ | 2957 | 2015-01-02 | 2026-10-06 | PROVIDER_CORPORATE_ACTION_ADJUSTED;FULL_EVENT_FACTORS_UNKNOWN |
| AMAT.OQ | 2957 | 2015-01-02 | 2026-10-06 | PROVIDER_CORPORATE_ACTION_ADJUSTED;FULL_EVENT_FACTORS_UNKNOWN |
| GOOG.OQ | 2957 | 2015-01-02 | 2026-10-06 | PROVIDER_CORPORATE_ACTION_ADJUSTED;FULL_EVENT_FACTORS_UNKNOWN |
| CRWD.OQ | 1840 | 2019-06-12 | 2026-10-06 | SPLIT_ADJUSTED_AT_AUDITED_EVENT;NOT_FULL_HISTORY_CERTIFICATION |
| KLAC.OQ | 2957 | 2015-01-02 | 2026-10-06 | SPLIT_ADJUSTED_AT_AUDITED_EVENT;NOT_FULL_HISTORY_CERTIFICATION |
| JCI.N^I16 | 422 | 2015-01-02 | 2016-09-02 | PROVIDER_CORPORATE_ACTION_ADJUSTED;FULL_EVENT_FACTORS_UNKNOWN |
| LILAK.OQ^A18 | 632 | 2015-06-23 | 2017-12-29 | PROVIDER_CORPORATE_ACTION_ADJUSTED;FULL_EVENT_FACTORS_UNKNOWN |
| LILA.OQ^A18 | 0 | unavailable | unavailable | MISSING_EXACT_HISTORY |
| EA.OQ^H26 | 2913 | 2015-01-02 | 2026-08-04 | PROVIDER_CORPORATE_ACTION_ADJUSTED;FULL_EVENT_FACTORS_UNKNOWN |
| WBA.OQ^H25 | 2679 | 2015-01-02 | 2025-08-27 | PROVIDER_CORPORATE_ACTION_ADJUSTED;FULL_EVENT_FACTORS_UNKNOWN |

## 2. Why double counting matters

Let k be **stored ledger units per legal share**. A legal share is worth k×stored price. For cash C and legal stock ratio r,the equivalent stored-unit event is cash C/k_pre and successor ratio r×k_successor/k_pre. Existing normalized-share ledger arithmetic does not establish either k automatically.

For a four-for-one split already represented by continuous prices,k_pre/k_post=4 and the stored-unit share ratio is1—not4. Applying another multiplication creates an artificial gain. This audit executes invariant/unit tests and checks the real stored boundaries without adding a split event.

| ric | date_before | date_after | legal_split_ratio | stored_pre | stored_post | stored_price_return | wrong_extra_share_multiplication_return | previous_evidence | absolute_legal_factor_unverified |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CRWD.OQ | 2026-07-01 | 2026-07-02 | 4 | 193.1850 | 193.9800 | 0.0041 | 3.0165 | Observed continuous split-adjusted series;extra multiplication would double count | True |
| KLAC.OQ | 2026-06-11 | 2026-06-12 | 10 | 241.1640 | 254.5400 | 0.0555 | 9.5546 | Observed continuous split-adjusted series;extra multiplication would double count | True |

Dividends raise the same unit issue: a per-legal-share cash dividend cannot automatically be credited per normalized unit. Existing issuer dividend evidence and nine old held-event annotations are retained. Optional empty publisher event cells do not prove absence. No dividend was inserted or silently discarded from a claimed total-return series: these remain explicitly PriceClose/event studies. No ex-dividend close move is treated as proof of a particular cash adjustment because market movements also affect it.

## 3. LiLAC: legal contradiction corrected,execution still blocked

The supplied December 12 announcement is forward-looking;its full two pages were inspected. The independently archived SEC annual/plan filings and the [issuer cost-basis history](https://www.libertyglobal.com/investors/share-information/share-cost-basis/) corroborate completion/distribution December 29,2017 afterclose,one corresponding-class share,and first post-distribution trading January 2,2018. Class C holders receive Class C successor shares. Old deferred shares were transferred away;this is not a permission to retain both old and new economic claims.

The versioned correction explicitly replaces the vendor Class A description for Class C in legal-terms evidence only. January 2 can be a valid market/ex-date rather than the legal distribution date;the date difference alone is not classified as a source error. Raw source row and all old ledgers are preserved. The successor price column exists,but its first stored mark is13.665065 versus19.89 for the predecessor's final mark. Naive1:1 conversion produces−31.30%. That is **not a verified economic loss**,nor a reason to fit an adjustment factor to eliminate it. The later standalone rights action is a plausible source of historical rebasing,but its full applied factor sequence is not established. Identical tickers/one-for-one legal terms do not prove equal stored-unit scales.

| predecessor | successor | predecessor_last | stored_pre | successor_first | stored_post | contractual_ratio | contractual_cash | naive_unverified_k1_mark_change | warning | predecessor_k | successor_k | conversion_enabled |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LILAK.OQ^A18 | LILAK.OQ | 2017-12-29 | 19.8900 | 2018-01-02 | 13.6651 | 1.0000 | 0.0000 | -0.3130 | Arithmetic discrepancy diagnostic only;not realised economic return or a calibrated adjustment factor | unavailable | unavailable | False |
| JCI.N^I16 | JCI.N | 2016-09-02 | 45.5900 | 2016-09-06 | 43.7619 | 0.8357 | 5.7293 | -0.0721 | Arithmetic discrepancy diagnostic only;not realised economic return or a calibrated adjustment factor | unavailable | unavailable | False |

The new strict adapter refuses actual LiLAC activation because unit certificates are missing. It cannot default either factor to1,select a later convenient price,fill a missing quote,substitute Class A or splice the two histories. Legal conversion/delivery timing remains distinct from a simulated mark. No tracking-stock whole-issuer financial join was added. LILA Class A exact-price history remains unavailable in the reconciled panel.

## 4. Other material issues,prioritised

1. **Material terminal-unit events:** LiLAC and JCI expose different predecessor/successor scales. Old-JCI's legal cash/stock terms are supported,but using current stored successor marks without scale evidence gives another unverified boundary (about −7.21%). This is diagnostic arithmetic,not a measured loss. EA's cash consideration is supported,but applying per legal share cash to normalized positions also needs the old price-unit basis.
2. **WBA:**11.45USD cash plus one DAPright per legal share is established. No new payment lead was supplied,so no repeated search was undertaken. Prior recorded normalized units/cash/right quantities remain unchanged;the new review explicitly does not certify their absolute legal-share scaling. Rights have no fabricated value or future payment. Earlier permanent-writeoff sensitivities remain sensitivities.
3. **Splits/ordinary distributions:** sampled continuous split prices must not receive duplicate share multiplication. No cash-dividend reinvestment is claimed. Evidence is scoped to dates/securities,not exhaustive event coverage.
4. **Predecessor/exchange gaps:** DD/HST/LUMN and missing LILA remain Phase6 limitations. They affect different candidate,feature,identity or accounting stages;they are not interchangeable with CIK missingness.

The issue-priority inventory counts actual saved 10bps paths containing each security,not just intended holdings. LiLAC and old JCI are historical/predecessor-label problems;they are not asserted to be held in the recent reconciled S&P test. WBA in the equal-cohort control is an immediate comparison blocker.

## 5. Existing paths and benchmarks

All 147 previous cost cases are inventoried:117 saved scenario-complete calculations and30 blocked primary prefixes. The 117include separately labelled right-writeoff sensitivities;they are not 117economically certified portfolios or independent discoveries. Six existing original/expanded S&P price-model/momentum10bps ledgers were independently reconciled again;maximum wealth discrepancy 7.11e-15. This verifies arithmetic under their stored-unit assumptions,not legal-share correctness. Actual split exposures are separately recorded from saved orders;no new corrected-cohort selections are inferred.

Five cached public histories provide840matching-date checks within displayed-cent tolerance over the earlier audit window. Publishers may share feeds. No new stock-price download or data replacement occurred. Previous independent35-security/action manifests are also hash checked in the review. Endpoints and costs are not magically certified by source-price agreement.

| index | source_aligned_dates | max_source_difference | return_type | tradability | total_return_comparable |
| --- | --- | --- | --- | --- | --- |
| .SPX | 2957 | 0.0000 | PRICE_INDEX;regular_cash_dividends_not_reinvested | Index level proxy,not a directly executable security | False |
| .NDX | 2706 | 0.0000 | PRICE_INDEX;regular_cash_dividends_not_reinvested | Index level proxy,not a directly executable security | False |

NDX's provider methodology distinguishes price NDX from dividend-reinvesting XNDX. SPX is a price-index source here;the S&P primary FAQ was found through indexed evidence,but direct retrieval returned403 and was not bypassed. An index level is a benchmark proxy,not an actual tradeable ETF fill. Neither series makes a PriceClose/event strategy a certified total-return backtest.

## 6. Study-specific gates

A=ranking-data identity/membership/features/label convention/temporal integrity. B=execution prices,share units,corporate actions,valuation/cash flows. C=issuer scope,dated release-aware financial facts and missingness. D=fresh sources,frozen inputs/predictions and real pre-outcome timestamps. Benchmark and numeric coverage checks remain explicit. NOT_REQUIRED is different from PASS.

| study | required_gates | A | B | C | D | benchmark | coverage | terms | status | reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Stored SPX/NDX source-observation comparison | benchmark | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | PASS | NOT_REQUIRED | NOT_REQUIRED | VALID_WITHIN_DECLARED_SCOPE | Source index levels aligned exactly;not executable index trades or total returns |
| Reconciled historical source/feature diagnostics | A | CONDITIONAL | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | CONDITIONAL | Dated source-key/membership checks pass;full source/return-event convention not certified |
| Prior eight-period external-price corroboration | A,B,benchmark | CONDITIONAL | CONDITIONAL | NOT_REQUIRED | NOT_REQUIRED | PASS | NOT_REQUIRED | NOT_REQUIRED | CONDITIONAL | Saved quote/ledger corroboration within scoped price proxy;not full economic or skill certification |
| Reconciled expanded S&P price-only matched comparison | A,B,benchmark | CONDITIONAL | BLOCKED | NOT_REQUIRED | NOT_REQUIRED | PASS | NOT_REQUIRED | NOT_REQUIRED | BLOCKED | WBA equal-cohort residual right and legal-share action factors;C issuer gate not required |
| Reconciled S&P financial-value versus availability controls | A,B,C,benchmark | CONDITIONAL | BLOCKED | CONDITIONAL | NOT_REQUIRED | PASS | NOT_REQUIRED | NOT_REQUIRED | BLOCKED | Approved as-of joins plus explicit missingness can be studied conditionally;accounting blocks complete comparison |
| Whole-issuer financials for LiLAC tracking claim | C | NOT_REQUIRED | NOT_REQUIRED | BLOCKED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | BLOCKED | Whole-Liberty-Global ratios not approved for the tracked economic claim |
| Reconciled Nasdaq extension | A,B,C,coverage | CONDITIONAL | AWAITING_EVIDENCE | CONDITIONAL | NOT_REQUIRED | NOT_REQUIRED | BLOCKED | NOT_REQUIRED | BLOCKED | Original breadth7<8 and dead-issuer mapping2/5 remain failed;no fit |
| LiLAC contractual-class correction | terms | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | PASS | VALID_WITHIN_DECLARED_SCOPE | Class C→Class C1:1 legal terms only,with dated corroboration;no executable conversion |
| LiLAC economic conversion | B | NOT_REQUIRED | BLOCKED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | BLOCKED | Predecessor/successor share-unit factors unverified;naive price boundary is not a verified loss |
| WBA primary total-path valuation | B | NOT_REQUIRED | BLOCKED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | BLOCKED | Known11.45USD+one unvalued DAPright per legal share;portfolio legal-unit quantity and residual value unresolved |
| New prospective investment decisions | A,B,D | CONDITIONAL | BLOCKED | NOT_REQUIRED | AWAITING_EVIDENCE | NOT_REQUIRED | NOT_REQUIRED | NOT_REQUIRED | BLOCKED | Fresh reconciled prices/membership/actions and pre-outcome decision packets absent |

A non-required C failure cannot block an otherwise valid price-only study. Conversely,a valid source/member row cannot pass B. Financial arms can retain unapproved issuers with missing facts under matched availability controls;that is not permission to assign whole-issuer ratios to a tracking claim. All gates required by a study must pass before execution. No gate was lowered to produce new results.

## 7. Prospective status and next concrete task

Prospective status remains **NOT_STARTED_INPUT_DATA_MISSING**. Current local vendor exports still match their original hashes;stock data endOctober 6 and supported membership endsOctober 1. The existing earliest protocol date remainsNovember 30 decision/December 1 execution. No new prediction packet,trade or prospective outcome was created.

The next useful development input is a **bounded same-vintage unit reconciliation export**: paired as-traded/unadjusted ClosePrice and the stored PriceClose basis,all dated applied corporate-action factors (including rights/demergers),quote currencies and price/share-unit metadata. Start with old/new LiLAC and old/new JCI around the transitions and subsequent rebasing events;EA cash-unit basis and WBA rights remain separate. Use CRWD/KLAC as split controls. Provider guidance names ClosePrice(Adjusted=0) and adjustment-factor fields,but a last returned factor is not a complete ledger. We have not assumed such an export/API credential exists. If the original adjustment vintage cannot be reproduced,preserve both versions and document an observed bridge;an EDate cutoff alone does not prove an earlier adjustment vintage.

Then create independently evidenced unit certificates and test a narrow event conversion before considering the frozen matched price-only cohort comparison. If the required evidence cannot be obtained,the honest outcome remains blocked economic comparisons plus conditional price-proxy research. Do not remove inconvenient securities,force a fixed-factor guess,retune models or use observed returns to choose a mapping.

## Reproduction and preservation

See `REPRODUCIBILITY.md`,`verification.json`,the immutable data version manifest and test/review logs. The declaration preceded new quote/accounting diagnostics. One source-helper import needed PYTHONPATH;the project environment lacked pypdf,so the bundled runtime supplied extraction without modifying dependencies. The first inventory's sensitivity directory mapping and dividend annotation abbreviation were corrected before final validation;superseded outputs remain labelled. The strict unit layer is opt-in for new work;legacy engine/defaults and all old results remain intact.
