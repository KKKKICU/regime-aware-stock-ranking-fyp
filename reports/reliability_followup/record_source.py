from pathlib import Path
import json,subprocess
import pandas as pd
from lab.followup_data import ROOT,OUT
from lab.lambdamart_paths import write,sha,seal
r=Path(json.loads((OUT/'events_run.json').read_text())['path'])
p=Path('PROJECT_STATUS.md');text=p.read_text();header='''# Corporate-action / financial-generalisation / RQ3 follow-up — 2026-11-12

Completed CA-GENERALISATION-RQ3-1 following9e5e571. No app/default/IR/modelsetting/feature/target/portfolio/cost changes. Primary event overlay verifies EA210USD/commonshare,afterAug4,2026trading;existingcashconversionengine,no fabricatedtrade/fee. Sixoriginalcostcases recover;all60oldcompletecurves exactlyunchanged. WBA11.45cash+oneunvaluednontransferableDAPright isconfirmed,butprimarytotalpaths remainblocked. Separatepermanent-right-writeoffsensitivities omitcontingentbenefits,not a primaryvaluation/terminalwealthbound. Canonicalevents unchanged.

Originalcohort replay66primarycomplete/12WBAblocked;expandedS&P21primarycomplete/18WBAblocked;30sensitivitycostcasescomplete. Total147attemptedfinancialscenarios=117completescenarios+30primaryprefixes. At10bps,originalsmallcohortS&PmomentumafterEA33.21%CAGR/DD−16.32%;newexpandedpriceLambdaMART24.26%/−18.16%,momentum21.94%/−18.95%,SPX22.50%/−18.90%. ExpandedcombinedRidge24.37%vs18.25%availabilitymatchedcontrol ONLYunderDAPwriteoffsensitivity;combinedLambdaMART22.54%vs24.61%control,bothwriteoff. No consistentfinancialvalueorprimarycombinedperformanceclaim.

Sourceextension:next16distinctRICspermarket inoriginalPhase5deduplicatedSHA256order,allfailuresretained.96marketsecurityrecords/95RICs;91approvedassociations/89issuers. NewS&P14/16approved;Nasdaq13/16. JCI/DIS/LILAK/QVCGA/LVNTAfullhistoryfinancialjoins unresolved;unavailablefinancialsremainmissing,pricecandidatesstay. S&Pgatepasses;Nasdaqfailsregisteredbreadth7<8additionaleligiblemembers despitegoodfinancialcoverage. NoNasdaqextensionmodelsforced.10newS&Pconfigs/160fits,originalfamilies/settings/informationarms,same1,199testcandidaterowsacrossarms.115newSECrequests200,266rawfilesreused;noaccessbypass. Datafiscal/publication/amendment/unitrulesunchanged. Sourcecoverageflagscanencodeexpostreconstructionartifacts;not a livehistoricalidentifierfeed.

RQ3:70frozenoriginalcohortprice-modeldecisions across35calendar months,sixdiagnostics+momentum/volcontrols/constantHHI. Earlierthresholds,prequentialupdatewarmup,fullnativeprediction/indicator/cutoffchecks. S&Pagreementmeansmorestableshortlistsbutnotbetterreturns;Nasdaqdoesnotreplicateagreementstability. Marginsdonotrobustlypredictbetteroutcomes;updatestabilityhasmodestNasdaqstabilityassociationwithblock-methodsensitivity. Healthsigns/HHIdonotsplitwithinmarkets. Noindicatornetreturndifferencestationary6intervalexcludeszero;no calibratedprobability,abstentionpolicy orallocationeffect. IRp106reviewed;untouchedconfirmation/mandatorygateformalRQ3remainincomplete. Initialcircular3andaddendumstationary3/6/12allretained.

243tests(233old+10new);sevenbyte-exactsource-derivedrebuilds. Independent160model/28,910predictionreplays,maxRidgeequation5.607e-15;630indicator+630thresholdchecks;147full-or-prefixledgers,maxwealth<8e-15;60oldcurvesexact. Sourcehashes/code/registrations/reproduction/logs/negativefindings retained. Samplededup/testexpectation/reviewerimport repairs didnotmodifyresearchoutcomes. PriceClose/events,notcertifiedtotalreturns;repeatedhistory,identity/adjustment/dividend/missinglabel/membertransition/settlementlimitationsremain.

Source`data/reliability_followup/20261112T072634Z`;run`artifacts/reliability_followup/20261112T073324916000Z`. Entry`reports/reliability_followup/FINAL_RESEARCH_ASSESSMENT.md`;corporateaction/expansion/RQ3/results/caseregister/commands/figures/entitlementsbesideit. NextobtainDAPeconomicoutcomeevidenceanddatedmultiissuer/trackinglineage;predeclareentry-cohortexpansionandprospectivewarnings,no thresholdorwinnerretuning. NofinalFYPdirection/modelselected.

---

''';assert not text.startswith('# Corporate-action / financial-generalisation');p.write_text(header+text)
p=Path('reports/EXPERIMENT_REGISTER.md');p.write_text(p.read_text()+'''

## CA-GENERALISATION-RQ3-1 — primary exits, bounded source extension, frozen ranking reliability (2026-11-12)

Parent9e5e571;planandIRmeasurementaddendum inreports/reliability_followup/. NewEAoverlay210cashafterAug4,2026recovers6oldcostcases;60oldcompletecurvesexact. WBA11.45cash+unvaluedDAPrightprimaryblocked;knowncash/rightunitsseparate. Original66complete/12blockedprimary;expanded21complete/18blockedprimary;30writeoff-sensitivitycasescomplete.147financialattempts,117scenarioresults/30primaryprefixes;not147independentdiscoveries. Noapp/canonicalevent/default/IR/model/target/costchange,no fictionalquote/sale/rightpayout/discount.

Next16permarket inoriginaldeduplicatedhashorder:96marketrecords/95RICs,91approvedassociations/89issuers;allfiveunresolvedidentities retained. S&P14/16newapprovals,minimum12newmembers;gatePASS. Nasdaq13/16approvalsbut7<8newmemberbreadthgate:BLOCKED_BEFORE_FIT. No thresholdlowering.115SEC200responses/266cachedrawreuses,datedfilings/class/groupchecks,originalannualrules.10newS&Pinformationconfigurations/160fits,notlargergrid;Bvsprice+flags/Cvsflagscontrols. Retrospectivemappingmissingness mayproxyissuer/reconstructionartifacts.

10bps35holdings Nov1,2023–Oct1,2026:originalcohortmomentum33.21%CAGR/DD−16.32%afterEA. ExpandedpriceLambdaMART24.26%,momentum21.94%,SPX22.50%;cohorteffectsseparate. ExpandedB-Ridge24.37%vsA+flags18.25%ONLYwriteoffsensitivity;B-LambdaMART22.54%vsA+flags24.61%(bothwriteoff). PrimaryfinancialBpathsblocked;no consistentfinancialvaluesuccess/noNasdaqextensionreplication. PriceClose/events,notcertifiedtotalreturn.

Frozenoriginalprice-modelRQ3:70market-months/35calendar months,sixindicators+simplecontrols,630thresholdchecks. S&Pagreementstabilityassociationnotreturnbenefit;Nasdaqnotreplicate. Margin/reliabilityreturnsuncertain,update-stabilityassociationblock-sensitive,healthsign/HHIstrataconstant. Earlierthresholds/prequentialwarmup/matchedcoveragecontrols/circular3+stationary3/6/12,no thresholdchoice/calibration/holdings/exposurechange. IRuntouched-monthconfirmationnotcomplete.

243tests,sevenexactrebuilds,160fit/28,910predictionreplays,630baseindicatorchecks,147ledgerreconciliations(maxerror<8e-15),60oldcurvesexact. Allsource/model/hash/logs/failurespreserved. Source data/reliability_followup/20261112T072634Z;run artifacts/reliability_followup/20261112T073324916000Z. reports/reliability_followup/EXPERIMENT_REGISTER.csv listsALL147costcases;expansion_gate.csv includesNasdaqnonexecution. KEEP exploratory,no promotion. Nextcontingentoutcomes/datedissuerintervals/entrycohorts/newmonths,notfinalwindowtuning.
''')
# Preserve exact current experiment code alongside prior executable copies.
code=r/'final_sources';code.mkdir()
for p in list(Path('lab').glob('followup*.py'))+[Path('lab/recommendation_reliability.py'),Path('tests/test_reliability_followup.py')]:
 (code/p.name).write_bytes(p.read_bytes())
for p in OUT.glob('*.md'):(code/p.name).write_bytes(p.read_bytes())
write(OUT/'reproducibility_record.json',dict(parent='9e5e571',run=str(r),source=str(ROOT),tests=243,original_event_verification=json.loads((r/'verification.json').read_text()),followup_verification=json.loads((r/'followup_verification.json').read_text()),source_rebuild=json.loads((OUT/'source_rebuild_checks.json').read_text()),module_hashes={str(p):sha(p) for p in list(Path('lab').glob('followup*.py'))+[Path('lab/recommendation_reliability.py')]},report_hashes={str(p):sha(p) for p in OUT.glob('*.md')},old_implementation_modified=False))
write(OUT/'source_hashes.json',{str(p):sha(p) for p in ROOT.rglob('*') if p.is_file()})
seal(ROOT,'VERIFIED_EXPLORATORY_SOURCE_WITH_UNRESOLVED_IDENTITIES',registered_market_security_records=96,approved_associations=91,nasdaq_extension_gate='BLOCKED_BREADTH_7_LT_8')
seal(r,'VERIFIED_EXPLORATORY_WITH_WBA_AND_NASDAQ_BREADTH_BLOCKS',primary_complete=87,primary_blocked=30,sensitivity_complete=30,new_fits=160,tests=243)
print('RECORDED',r)
