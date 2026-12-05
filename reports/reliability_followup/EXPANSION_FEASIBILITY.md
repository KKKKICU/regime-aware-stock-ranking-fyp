# Historical financial-data expansion feasibility

## Registered selection and preserved failures

The extension uses the original Phase5 first-snapshot selection rule:source-order deduplicate RICs,then SHA256`phase5-sec-v1|market|ric`;take positions33–48 in each market. There is no selection on subsequent returns,current survivors,price coverage or successful mapping. All32additional market-security records are retained alongside the original64. Combined:96market-security records,95distinct RICs and91approved financial associations across89distinct issuers. EA appears in both markets;Discovery share classes share an issuer. These counts are not interchangeable.

The first registration implementation exposed duplicate JCI rows and omitted Phase5's original source-order deduplication. It was corrected **before extensionissuer acquisition,coverage or new model outcomes**,with the firstregistration/sample preserved. The corrected16distinct S&P names include Altria rather than counting JCI twice. A regression verifies the exact original deduplicated hash rule. No candidate was replaced because its data or performance was poor.

Candidate-only fuzzy matching proposed Majesco for Masco and Live Ventures for Liberty Ventures. Those were rejected using dated company/class evidence. All32dated filing extracts were reviewed. FourteennewS&P andthirteennewNasdaq records support full-study annual-ratio joins. Fiveunsuccessful records stay in candidate panels with missing financials:

| RIC | Unresolved issue |
|---|---|
| JCI.N |Same2015dated vendor snapshot uses one RIC for Johnson Controls and Tyco;predecessor/current issuer chain not established. |
| DIS.N |Dated initial Disney association exists,but the oldCIK's current legal name is TWDCEnterprises18;the later parent/CIK continuity is not established for a full-history join. No guessed effective date or current-parent backfill. |
| LILAK.OQ |Historical LiLAC tracking group and later standalone issuer require dated group/issuer lineage. Whole-LibertyGlobal ratios are not accepted as LiLAC-specific accounts. |
| QVCGA.OQ^D26 |LibertyInteractive's dated filing distinguishes QVC and LibertyVentures tracking claims;whole-issuer ratios do not isolate the claim or establish later transitions. |
| LVNTA.OQ^C18 |LibertyVentures trackingstock,not LiveVentures. Group financial context/transition remains unresolved. |

This exposes a genuine architectural limit:a one-RIC/one-CIK rule is not sufficient for every historical security. The expanded audit keys associations by market/RIC,so cross-market duplicate symbols no longer collide;future multi-issuer interval mapping remains necessary. Current metadata alone does not establish a dated reorganisation.

## Source and preprocessing feasibility

115newSEC requests returnedHTTP200,180,117,700response bytes;twoNasdaq evidence responses were separately archived.266unchanged original raw SEC files were reused,not refreshed. Requests were identified,serial andrate-limited;noaccessbypass,retries orproxy substitution. Source-era indexes and actual accession-linked filings anchor approvals;no issuer CIK is derived from an accession's filing-agent prefix.

The existing fiveannual characteristics,tag lists,currency rules,fiscal-year checks,330–400day flows,amendment handling,publication+twoUSsessions and550daystaleness rule are unchanged. Unsuccessful mappings,missing standard tags and unknown targets remain explicit.19,773market-associated acceptedfact records are saved;this count includes shared-issuer/class/market associations and is not a count of independent issuer-years. Alloriginal price features/targets are exactly preserved.

Newcohort source gates were registered separately from combined-cohort coverage:

| Gate | NewS&P16 | NewNasdaq16 |
|---|---:|---:|
| Approved associations |14|13|
| Inactive approved / total |3/3|2/4|
| Minimum additional eligible candidates |12|7|
| Minimum combined eligible candidates |33|25|
| Earlier financially supported months |93|81|
| Minimum evaluated-year any-financial fraction |83.33%|100%|
| Minimum evaluated-year three-feature fraction |83.33%|100%|
| Overall extension gate |PASS|BLOCKED:7<8additional candidates|

The Nasdaq failure is specifically a **registered breadth gate**,not failed SEC access or an absence of usable financial statements. Historical membership attrition in a first-snapshot cohort leaves only sevenadditional eligible names in some months. No threshold was lowered. The combinedNasdaq panel and allcoverage audits are preserved,but no enlargedNasdaq model was trained. This prevents a new cross-market generalisation claim.

## Bounded executed S&P comparison

OnlyS&Ppassed. Tenconfigurations(twofrozenfamilies×fiveinformationarms),160fits,same35holdingdates/targets/Top10/0–10–25bps accounting. No larger feature/hyperparameter grid. All1,199evaluatedcandidate rows are identical across informationarms. Unapproved identities remain eligible on existing price/member criteria with financial values missing;the missingness controls remain.

At10bps,expandedprice-onlyLambdaMART:CAGR24.26%,DD−18.16%;cohortmomentum21.94%,DD−18.95%;SPXprice22.50%,DD−18.90%. This modest return difference is not an untouched-test or financial-feature result.

Primary combined-financial Ridge/LambdaMART paths remain blocked byWBA. Under the **right-writeoff sensitivity only**,combinedRidge24.37%CAGR versusavailability-matchedpriceRidge18.25%;combinedLambdaMART22.54% versusavailability-matchedpriceLambdaMART24.61%. The lattercontrol also requires the sensitivity. Financial-onlyRidge22.59% andLambdaMART17.28% both trail their flags-only controls25.56%/26.13%. Thus a conditionalS&P Ridge benefit repeats under one conservative scenario,but financial information does not consistently improve both learners. Do not rank sensitivity curves as primary recovered outcomes.

Changing the candidate population changes training groups,relevance grades,stock opportunities and portfolio breadth. Differences from the initial32-name results are **cohort effects**,not causal financial-feature improvements. Compare B versus A+availability and C versus C0within each cohort,not the best curve across cohorts.

## Computation and limits

Annual extraction/panel construction took70.91seconds in the recorded run;fit-only timings are in actual fit records. The local source directory isabout601MiB including hard-linked reused bytes;this is not incrementalnetwork traffic or peakRAM. No GPU,new dependencies or bulkarchive sweep was needed. Exact cached-source rebuild and native model checks provide reproducibility evidence;timings are not a full-machine benchmark.

Systematic taxonomy/industry missingness,trackingclaims,unmapped issuer intervals,missingdelisting labels,provisionaladjustment/dividend units and first-snapshot attrition remain. No filing is moved before publication and no future amendment is backfilled. Broadening a first-snapshot sample alone is not equivalent to representing laterindexentrants. The next defensible source expansion would predeclare entry-cohort coverage and dated issuer intervals,with failed/acquired cases retained—not enlarge the model grid.

Unresolved mappings are reconstruction failures assessed today,not proof that a firm lacked public accounts historically. Their all-history missingness flags can encode retrospective identity/coverage artifacts. Common candidates andavailability controls limit—but do not eliminate—this ascertainment bias. No claim is made that these flags reproduce a live historical identifier feed.
