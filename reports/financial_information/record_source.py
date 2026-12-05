from pathlib import Path
import json
from lab.lambdamart_paths import write,sha,seal
from lab.financial_data import ROOT,OUT
root=Path('artifacts/financial_information/20261112T052330989321Z')
old=Path('PROJECT_STATUS.md');text=old.read_text();new='''# Historical financial-information sprint completed — 2026-11-12

FINANCIAL-INFO-1 continues Phase5 parent `1e6fcc0`. SEC access succeeds with a properly identified, serial, rate-limited client. Exact earlier403cause remains unproven. Same64registered RICs retained;32/32dated issuer/security associations in each market, including15inactive names. Actual dated filings and class/rename/ADS evidence support annual issuer-ratio joins; this is not a complete permanent-security/ticker master. No acquirer/predecessor stitching, proxy bypass or current-ticker backfill.

13,732annual fact observations;13,347USD/385CNY. Twenty KLA filing-date conflicts quarantined. Five registered annual ratios with accession/acceptance, two-session delay, amendments, units, stale/missing handling. Both cohort gates pass; panels3,184S&P/2,442Nasdaq rows. Test population21–24/18–19eligible names per month, not full indexes. All arms retain identical candidates and original price features/targets. Seven cached-source processed outputs reproduce byte-for-byte.

Executed20learned configurations (Ridge/fixedG1LambdaMART × five information arms × two markets),320actual saved fits. No tuning, new defaults, IR rewrite or final model selection. At10bps, S&P Ridge combined29.11%CAGR vs24.54%price+availability;Nasdaq31.87%vs33.73%. Nasdaq combinedLambdaMART28.06%vs29.62%;financial-only35.74%vs availability-only42.17%and cohortmomentum34.01%. Improvements are mixed and do not establish robust incremental financial-value benefit. S&P combinedLambdaMART and cohortmomentum full returns remain unavailable; do not rank incomplete prefixes against full curves. Previously inspected35holdings Nov1,2023–Oct1,2026;PriceClose/events,not certified totalreturn;no pristineholdout.

78attempted cost cases:60complete plus18blocked (sixS&Pstrategies × threecosts). Walgreens Aug28,2025:cash+contingentright disabled/unverified;EA Aug5,2026:no enabled exit. Existing membership leaves match terminal dates, but already-held positions require defensible economic exits. No proceeds fabricated, no failed names dropped. Nasdaq C0profit is concentrated:Micron39.22%ofpositiveprofit,topfive86.14%;C0is a missingness/issuer-style diagnostic,not a promoted strategy.

233tests pass (220old+13new). Independent320fit reloads/34,150predictions,78complete-or-prefix reconciliations/2,568orders;maxweightedRidgeequation error7.064e-15,maxwealtherror7.994e-15. Allcoreinputhashes unchanged. Initial pre-fit directory failure and reviewer binary32/CSV precision repair retained; no historical result/model changed. Post-execution cache/contact hardening changes only intake validation,withregressions. NoFREDkeyfound;optionalmacro skipped.

Source `data/financial_information/20261112T045125Z`;successfulrun `artifacts/financial_information/20261112T052330989321Z`;firstfailedprefitattempt `20261112T052309931806Z`. Entry point `reports/financial_information/FINAL_RESEARCH_ASSESSMENT.md`;source/identity/coverage/results/negativefindings/register/figures/commands andhashes beside it. Existing app remains on its prior defaults.

Next justified action:resolve Walgreens contingent-right/EA exit-unit evidence for complete S&P comparisons,then a predeclared coverage-driven expansion/primary-filing taxonomy audit if warranted. Preserveavailabilitycontrols andinspecteddatelabels;no final-window model/feature grid or performance-based promotion. Full-index identity,adjustment/dividend/missing-target/member-transition limitations remain.

---

'''
assert not text.startswith('# Historical financial-information sprint');old.write_text(new+text)
p=Path('reports/EXPERIMENT_REGISTER.md');p.write_text(p.read_text()+'''

## FINANCIAL-INFO-1 — dated annual information and availability-controlled ranking (2026-11-12)

Parent1e6fcc0; registered access/identity/experiment plans in `reports/financial_information/`. Original64first-snapshot RICs retained,15inactive. Dated index+actual filing/name/class approvals64/64;not a permanent-security master. SEC identified serial access succeeds;exact earlier403cause unproven. No proxy,acquirer-stitch or currentticker-only approval.13,732annualfacts,20dateconflictsquarantined;bothcohortcoveragegatespass. Five annualratios,publication+2sessions,amendments/currencies/missingness retained. Sameoriginalpricefeatures/target/cohort for all arms.

20learning configs:twofamilies (existingRidgealpha10/fixedG1ranker100trees,fivegrades) × fiveinformationsets × twomarkets.320savedfits;quartermaturedrefits,annualpurgedvalidationdiagnostics,no tuning. Controls price,price+availability,combined,fundamental-only,availability-only;cohortmomentum/equal/nativeindex.35holdings Nov1,2023–Oct1,2026;Top10of21–24/18–19candidates;not full-index comparison.0/10/25bps actualnotionalfees,originalexitengine/cash0/no terminal liquidation.26portfolioconfigs/78costcases:60complete,18blocked. WBA4strategies/12cases;EA2strategies/6cases. Actualprefixes retained,notcomplete-performance substitutes. Canonicalexit/source/defaults unchanged.

10bps S&PRidgecombined29.11%CAGR vs24.54%availability-matchedprice,DD−17.19%vs−20.68%;Nasdaq31.87%vs33.73%. NasdaqcombinedLambdaMART28.06%vs29.62%;C35.74%vsC042.17%andmomentum34.01%. Incrementalvalues improve somerankingmetrics butnotrobustwealth acrossmarkets/models. S&Pcombinedranker/momentum fullfinancialcomparisons blocked;no inventedreturn. NasdaqC0Micron39.22%positiveprofit/topfive86.14%;availability/style/concentration effects explicit. Repeated-history intervals descriptive;no untouchedholdout,totalreturn or causalityclaim.

233tests;320nativefit/34,150predictionreplays;78full-or-prefixledger/2,568orderchecks;sevenexactprocessedrebuilds;64identity+261intakehashes. Maxequation7.064e-15/wealth7.994e-15. NoFREDkey;macro skipped. KEEP exploratory,do notpromote. Source `data/financial_information/20261112T045125Z`;run `artifacts/financial_information/20261112T052330989321Z`. Fullcase register `reports/financial_information/EXPERIMENT_REGISTER.csv` includesALLblockedcases. Finalassessment/source-lineage/datedidentity/coverage/results/reproducibility/figures there. Initialprefitfailure preserved. Nextresolveactualexitsandbroaderdateddataquality,not tune finalhistory.
''')
# Preserve executed source and separately record later intake guard changes.
(root/'financial_review.py').write_bytes(Path('lab/financial_review.py').read_bytes())
(root/'financial_data_hardened.py').write_bytes(Path('lab/financial_data.py').read_bytes())
write(root/'post_execution_hardening.json',dict(module='lab/financial_data.py',executed_archive_sha256=sha(root/'financial_data.py'),current_sha256=sha('lab/financial_data.py'),reason='After model execution: cached response hash check and declared-contact validation. No preprocessing,feature,model,prediction or portfolio change;three extra regression tests. Original execution module retained.'))
write(OUT/'latest.json',dict(study='FINANCIAL-INFO-1',source=str(ROOT),run=str(root),status='VERIFIED_EXPLORATORY_WITH_EXIT_BLOCKS',complete_ledgers=60,blocked_ledgers=18,tests=233,assessment=str(OUT/'FINAL_RESEARCH_ASSESSMENT.md')))
# Freeze current report/code evidence separately from original execution sources.
write(OUT/'reproducibility_record.json',dict(parent='1e6fcc0',run=str(root),source=str(ROOT),tests=233,report_hashes={str(p):sha(p) for p in OUT.glob('*.md')},module_hashes={str(p):sha(p) for p in Path('lab').glob('financial*.py')},test_sha256=sha('tests/test_financial_information.py'),review=json.loads((root/'review_checks.json').read_text()),source_rebuild=json.loads((ROOT/'rebuild_verification.json').read_text())))
seal(root,'VERIFIED_EXPLORATORY_WITH_EXIT_BLOCKS',complete_ledgers=60,blocked_ledgers=18,reloaded_fits=320)
seal(ROOT,'VERIFIED_COHORT_FINANCIAL_SNAPSHOT',registered_issuers=64,permanent_security_master=False)
print('RECORDED')
