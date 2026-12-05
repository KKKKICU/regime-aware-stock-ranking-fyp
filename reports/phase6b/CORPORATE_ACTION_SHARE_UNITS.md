# Corporate actions and share-unit validation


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
