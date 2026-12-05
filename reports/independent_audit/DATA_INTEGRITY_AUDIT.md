# Data integrity,identity and feature audit

## What is independently established

All seven original LSEG workbook SHA256 values match the import manifest. The actual PriceClose panel is2957dates×815source keys,2015-01-02–2026-10-06. It has384334missing cells,zero nonpositive finite cells,no duplicate dates,and73absolute daily price changes above50%. Missingness includes prehistory,former constituents and unavailable responses;these counts are flags,not grounds for deleting poor performers. Source formulas/headers/response metadata remain in `data/lseg/snapshots/66d5c0c2d8af723b0ad2/manifest.json`;raw Excel and staging database are unchanged.

`lab/lseg.py:65–130` imports original cells with file/sheet/row/block/request-range lineage. The raw source formulas identify **TR.PriceClose**,not certified as-traded or dividend-adjusted prices. Snapshot hashing proves preserved bytes,not correct vendor semantics. No new LSEG exports were found or fabricated.

The independent audit re-read882 AAPL/MSFT2025–26 workbook records and the original benchmark sheet. The253-session trailing inputs reproduce the normalised panel exactly. Twenty-four feature values match separate NumPy/OLS formulas with maximum error4.44e-16;mutating all later prices leaves the past feature frame unchanged. See `feature_recomputation.csv`,`independent_checks.json`,and `lab/independent_system_audit.py`. This certifies sampled calculations on those source units,not all histories.

## Formula inspection

`lab/engine.py:51–91` uses253 finite positive prices ending at decision close. Define p[0]…p[252],r[t]=p[t]/p[t−1]−1 and benchmark b.

| Feature | Actual formula / convention |
|---|---|
| mom1,mom3,mom6 | p[252]/p[231,189,126]−1:21,63,126session returns |
| mom12_1 | p[231]/p[0]−1:skips the most recent21sessions |
| ma50,ma200 | Latest close divided by trailing50/200-close mean,minus1 |
| vol63,vol252 | Sample standard deviation(ddof1)of63/252daily returns ×sqrt252 |
| downside63 | sqrt(mean(min(r,0)^2))×sqrt252;all63days in denominator,not SD conditional on losing days |
| drawdown252 | Positive magnitude of worst peak-to-trough decline over253prices |
| beta126 | Last126return sample covariance with benchmark divided by benchmark variance |
| idio126 | Last126OLS residual sample SD(ddof1)×sqrt252;not an estimated-regression standard error |

Strict features require complete histories;pre-membership price history can warm up a later eligible stock. No primary feature forward fill was found in these paths. Separate earlier learning-carry/native-missing sensitivities are distinct studies,not permission to fill missing held prices. Standardisation belongs to training fits,not global raw-panel preprocessing.

Phase5's four relationship features use127prices→126logreturns,cross-sectional standardisation,top-three-factor reconstruction and residual momentum/volatility/peer correlation. An independent covariance-eigenvector projector matches the SVD implementation on ten securities to4.05e-15. It uses only trailing information;predictive usefulness and all historical memberships are not established by this one check.

Seven raw MSFT SEC fact entries match selected accession/tag/unit/end values;five annual ratios reproduce exactly:revenue growth,net margin,CFO/assets,liabilities/assets,capex/assets. `lab/financial_features.py:29–86` uses accession-linked acceptance/filing dates plus two later exchange sessions,annual-form/duration checks,amendment availability,semantic-tag priority,same-period ratios and550day staleness. The independent sample verifies raw values and ratio arithmetic. It does not independently certify every original filing timestamp,retrospective taxonomy correction or foreign-currency/class mapping. SEC API documentation is [here](https://www.sec.gov/search-filings/edgar-application-programming-interfaces).

## Historical identities and membership

Independent half-open interval filtering (`join <= decision < leave`) finds **zero nonmembers in17887S&P and3611Nasdaq candidate-date records** of the matched schedules. That establishes internal consistency with saved intervals,not independent completeness of vendor join/leave dates. `lab/historical_identity.py:63–119` applies checkpoints only on their own dates;source exceptions and dated aliases are explicit. Original raw Nasdaq2015 snapshot failure remains;no back-projection repairs that missing evidence.

Source RIC,security/share class,issuer CIK and legal share unit are different entities. Phase6 keeps source-record keys,reviewed dated corrections,quarantines and issuer approval scopes. `issuer_at` checks mapping validity,evidence availability and document verification. Reconciled identities did not retrain prior raw32/raw48 financial models. The Nasdaq extension'sbreadth/dead-issuer gate remains failed (`reports/phase6/reconciled_coverage_gates.csv`).

## JCI,LiLAC,WBA,EA

- **JCI:**2015 old Johnson Controls common maps to historical predecessor `JCI.N^I16`,with old CIK53669 bounded before2016conversion. The current ticker/issuer must not backfill the predecessor. Legal consideration and stored-share factors remain distinct from this dated identity correction.
- **LiLAC:**tracking claim and successor/class corrections do not justify whole-Liberty-Global issuer ratios or a naive price splice. Class continuity terms are not a verified economic return across unknown unit factors.
- **WBA:**the [closing8-K](https://www.sec.gov/Archives/edgar/data/1618921/000119312525190603/d87240d8k.htm) supports11.45USD plus a contingent right per legal share. Neither the right's value nor the stored-to-legal share quantity is established. Cash-only writeoff remains a sensitivity,not full proceeds.
- **EA:**the [Nasdaq closing notice](https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2026-545) supports210USD cash and completion after August4,2026trading. Converting old model-ledger units still needs a legal-share basis;live Yahoo's empty EA prices do not resolve it.

No future current-symbol lookup is admitted as historical identity evidence. The live `FB` ETF collision is direct evidence of why that rule matters. Source variants,new observations and later correction knowledge need both effective dates and retrieval/knowledge timestamps;historical replay remains retrospective.
