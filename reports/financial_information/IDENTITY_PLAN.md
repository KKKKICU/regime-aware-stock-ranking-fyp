# Dated identity and annual-data plan — registered 2026-11-12

Use all64Phase5sample records,unchanged;no replacement/additions based onsource success.
CandidateCIKs maycome from historical2015Q4(S&P)/2016Q4(Nasdaq)master indexes andcurrent
SECticker metadata. Candidate rank is not identity approval. All64primary candidates
were manually inspected forcoherent names before acquisition;deadBroadcom1054374 is
not currentBroadcom1730168. Accession prefixes areNOTissuerCIKs.

For eachcandidate,retain datedindex name,CIK,form,date,accession;fetch officialsubmissions
metadata/historicalfiles andcompanyfacts. Fetch the actualindex-linked primary filing
(or bounded complete submission if historicalmetadata lacks primaryDocument). Parse
issuer CIK/name andhistoric trading symbols/securityclass from the dateddocument. Do
not treat currently reported symbols as historic proof. Document back-labelled RICs
(BBWI/LBrands,WBD/Discovery,BKNG/Priceline,AABA/Yahoo)as vendor instrument labels,not
symbols known then. A same-CIK rename doesnot imply identicalbusiness/returnunits;
merger/spinoff/legal changes areaudited separately. Neverassign predecessorfacts from
an acquirerCIK. Multipleclasses can shareissuer financials,but not prices/holdings.

Mapping levels:DATED_ISSUER_AND_SECURITY;DATED_ISSUER_ONLY;UNRESOLVED. A featurejoin
requires datedissuer evidence plus an unambiguous ordinaryshare/ADR association,or
a specifically reviewed class mapping. Initialevidence mustbe on/before sample date;
otherwise financialfeatures begin onlyafter first supported identity date. Mapping
ends at suppliedindexmembership leave for eligibility;dead securities remain audited.
Present-day security-to-issuer metadata alone cannot pass. Retain allaccess failures.

Source requests correctly identified,serial <=1/sec,contact redacted,<=30sectimeout,
no retries/accessbypass. Stop403/429 host. Fetch onlymetadatafiles overlapping2011–2026
andone identityfiling/issuer;no multiGBbulk download. Existing sample staysfixed.

Annual features:revenue growth,net income margin,CFO/assets,liabilities/assets,and
PPE capitalexpenditure/assets. 10-K/10-K-A plus20-F/40-F annual issuers where actual
standardtaxonomy/currency permit. USD default;CNY for JD/Baidu onlywhen annualsource
reports CNY consistently. Ratios require samecurrency andfiscalend;growth sameconcept
andcurrency with300–430day priorannualperiod. No per-share/valuation features orFX
fabrication. Preserve facts,units,namespace,accessions,amendments andacceptance dates.
Annualflows330–400days;instant fields exactannualend. LatestKNOWNrevision isapplied
onlyafter availability=max(filingday,acceptanceday)+two completeXNYSsessions. Facts
older550days aremissing. Missing revenue mustNOTsuppress validbalance-sheet features.
No averaging/conflict resolution without evidence;quarantine conflicts.
