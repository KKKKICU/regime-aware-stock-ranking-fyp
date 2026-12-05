# SEC bounded source sample — registered before issuer feature/results inspection

Select 32 RICs deterministically from each supplied FIRST dated membership snapshot:
S&P2015-12-31;Nasdaq2016-12-31 (2015Nasdaq export empty). Sort by SHA256 of
`phase5-sec-v1|market|ric`, take32; union may be smaller than64. Record entire sample,
including dead/unmapped/ambiguous names. Selection does not use future price coverage,
model outcomes, current membership or current ticker-map success.

Use current SEC ticker metadata only to propose CIKs. Validate the snapshot company
name against SEC issuer title/name (document mismatch and reject). No guessed merger,
RIC-root succession or share-class fusion. Security-to-issuer mapping remains a
limited name-supported research mapping,not a permanent-ID certification. Requested
CIK1288784 is an unverified Signature-name candidate;do not assign it to SBNY without
matching dated evidence. Acquired Splunk and former-name Alphabet are source cases,
not additions chosen for the investment sample.

Maximum64unique sampled issuers; serial <=2requests/sec,<=20sec/request. Fetch
companyfacts,submissions and declared historical submission files (max3/issuer).
Archive all response bytes/hashes and rejected mappings. No source substitution.
Features: annual10-K/10-K/A USD revenues/netincome/CFO/assets/liabilities only;
330–400day duration for annual flows; instant balance-sheet date must match year-end.
Four predictors:annual revenue growth (same concept,300–430day prior annual end),
net margin,CFO/assets,liabilities/assets. No share/valuation ratios,quarter/YTD
synthesis or current fundamentals assigned backwards. Select only actual accession
facts with matched acceptance/filing metadata. Availability=max(filingcalendar date,
acceptancecalendar date)+2XNYSsessions; conservative treatment avoids ambiguous
intraday timestamp clocks. Record explicit timestamps. Reject conflicting facts at
same accession/concept/unit/period. Use latest annual end known atdecision;latest
known revision for thatperiod. Annual end older550days ->missing. No identity/feature
coverage exclusion from original stock candidates. Missing predictors stayNaN until
training-only processing.

Gate permits a PARTIAL_COVERAGE exploratory information pilot only if >=10mapped
issuers have accepted annual records,>=60mature earlier monthly groups have usable
features, and future-filing isolation checks pass. Always publish stock-month coverage,
current/former coverage,missingness,staleness anddate/unit conflicts. All-candidate
price controls andavailability-only controls share exact monthly candidates. No claim
of full-universe fundamentals or solved identity/survivorship. If gate fails,A1/A2
stayblocked;other distinct existing-data pilots continue.
