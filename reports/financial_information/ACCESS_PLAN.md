# Historical financial-information sprint — 2026-11-12

Parent1e6fcc0;preserve existing artifacts/defaults/IR. Use the exact Phase5 sample.
Review official SEC fair-access/submissions/index/bulk/XBRL documentation first.
Identify requests using configured real project-contact email (environment SEC_USER_AGENT
or SEC_CONTACT_EMAIL preferred;otherwise non-placeholder git user.email). Do not publish
contact values or credentials in logs. Rate <=1request/second,serial,20sec timeout,
no retries/proxies/user-agent rotation. If www.sec.gov returns rate/access403,stop
that host;do not route its protected resource through another host/tool. The official
data.sec.gov submissions/companyfacts APIs are distinct resources,not a mirror bypass.
Preserve HTTPstatus,response hashes,URL,date andsuccess/failure. Do not infer exact
403cause from response wording alone;prior genericUserAgent lacked contact metadata.
No large bulk archive download;HEADmetadata/smallquarterlyindex only when permitted.

Identity gate: candidateCIKs from currentmetadata/local primaryreferences/indexes do
not become historical mappings without dated issuer/security evidence. Retain every
registered RIC andallmembership episodes. Dated name/ticker/shareclass/corporatecontinuity
must be explicit. Do not infer predecessor continuity fromtickerroot oracquirerCIK.
Every annual fact must have a linked accession andpublication cutoff;no currentratios
backfilled. Fix andtest evidencehandling weaknesses before modelwork. Register the
final feasible comparison andcoverage thresholds BEFORE new predictive results.

OptionalFRED: inspect configured-key PRESENCE only,not secretvalues. Nonefound atstart;
no credential invention/account signup;main SEC research continues.
