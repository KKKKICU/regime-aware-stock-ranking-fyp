# Phase5 data feasibility — actual access versus documentation

Two providerfamilies:SEC EDGAR andFederalReserveFRED/ALFRED. Actualresponse URLs,status,
bytes,timestamps andhashes: sources/access.json anddata/phase5_sec*/downloads*.json.

SEC publiccompanyfacts/submissions succeed foridentifiedcases. Financialcoverage from
acceptedselectedannual facts:Apple2009–2026,Splunk2013–2023,Alphabet2016–2026;Signature
zero usableannualfacts. Differentfiscalyears,USDonly,annual330–400dayflows,no quarterly
synthesis;instantassets/liabilities matchyearend. Fourinformationfeatures derived only
from earliermatchedaccessions. Form10-K/A allowed;lateramendments excluded until known.
Availability ismax(filingday,acceptanceday)+two completeXNYSsessions,not assumedintraday
UTC/ETexactclock. Missingacceptance records areexcluded. Fact/submissiondate conflicts,
conflicting samekeyvalues andmissingtags arequarantined/missing,not silentlyfilled.

Theofficialticker-mapURL returned403,so the64record predefined first-snapshot sample
hasNOaccepted universe-level CIKjoin inthisrun. Sampleincludesdead/renamedRICs;nofilter
bycurrentticker success orfuturepriceavailability. Threeissuer cases are NOT a substitute
survivor investmentuniverse. Whole-universe usablefundamental stock-month coverage is
NOTESTABLISHED,notclaimedzeroactualsourcecoverage. No fundamentals modelwasfitted.
Name-supported mappings inreusablecode are research-only,not certifiedpermanent IDs;
fullsecurity/issuer/date reconciliation remains aprerequisite.

FRED vintage observations/vintagedates both returned400becauseAPIkeymissing. Key/terms
were notinvented,no paidservice oraccount setup,no revisedhistory substituted. Historical
LSEGfundamentals productaccess isDOCUMENTATIONONLY;suppliedsevenworkbooks contain no
annualfinancialstatementdata. No universityentitlement wasassumed. Treasuryyieldquotes
are not realizedcashreturns. No macrofeatures integrated.

SECdataarepubliclyaccessible withoutAPIkey,subject tofairaccess. That doesnotautomatically
license allunderlyingfilingcontent for unrestricted redistribution. ExistingLSEGexports
remain subject touniversity/providerpermissions. Source/rawarchives supportlocalacademic
audit;no publication/deployment oflicensedmarketdata performed. CPU2threads,smallserial
case downloads;the blocked fullsample avoids anunboundeduniverse crawl.

Sourcegate statuses:A1/A2BLOCKED_BEFORE_FIT;issuer-level annualpreprocessingEXECUTED;
FREDmacroBLOCKED_KEY. Pipeline/publication/identity/unit tests andsourcecases are real.
To proceed:valid dated issuer mapping for the preregistered sample,actual availability
coverage thenearlier-only source normalization/missingness controls,not currentratios
or newestcompany facts assignedbackward. Valuation/per-sharedata specificallydeferred
because historicalshare-unit/corporate-action conventions areunverified.
