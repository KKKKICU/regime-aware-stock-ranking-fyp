# FINANCIAL-INFO-1 — conditional controlled pilot,registered before outcomes

Do nottrain unless the identity/coverage gate below passes. All64originalsource records
stay in audit; no replacement or future-availability screening. Gates use source and
feature coverage only,not portfolio results. No new algorithms/hyperparameter search.

## Population and interpretation

Fixed first-snapshot registered32RICs permarket;historical membership and original
price-feature eligibility still apply eachmonth. No futureindexadditions are silently
added. The surviving eligible population is21–24S&P/18–19Nasdaq inexisting35testgroups.
This is a small COHORT-CONDITIONAL discovery experiment,not a full-index PIT result.
Ten-stock portfolios thereforehold roughly half ofthis cohort;report limited ranking
resolution. All arms share theidentical originalprice-qualified monthlycandidates,
including unmapped/missing-fundamental issuers. Inactive names remain in earlier data
and unavailable observations remain explicit. No financial-completeness cohort filter.

## Gate

>=24/32dated issuer/security mappings permarket;>=half ofsample dead-RIC cases mapped;
>=15eligible candidates inEVERY evaluated monthlygroup;>=60earlier monthlygroups with
some available financialinformation. In each evaluatedcalendar year,>=60%ofeligible
cohort stock-months haveatleastone verified financialfeature,and>=40% haveatleastthree.
Require provenance/publication/no-future tests andmanualreview ofambiguous continuity.
Reject mappings/periods that cannotbeestablished;do notlower thresholds after seeing
coverage/results. If gatefails,no supervised comparison;complete the audit/limitations.

## Arms and models if gatepasses

A price8;A+availability price8+fivefinancialmissing flags;B price8+fivefinancialratios+
flags;C financialratios+flags;C0flags only. Compare BwithA+availability toisolatenew
values fromcoverage. Compare CwithC0,notjustwithA. Missing features stayNaN insource;
Ridge uses training-only medians(zero onlyif entiretrainingcolumnmissing)andweighted
StandardScaler. LambdaMART usesnativeNaNs andsameexplicitflags;no tree normalization.

Ridgealpha10,svd,existingequal-month trainingweights andtargetnormalization. Ranker:
existingfixedG1family XGBRanker rank:ndcg,100trees,depth3,learningrate.05,hist,2CPUthreads,
seed42,no subsampling,reglambda1,topk10,exponentialgain,5monthlytraininggrades. Fixed
settings forEVERY arm;no attempt tochoose differentsettings byfinalCAGR. This compares
information sets,notchanges to savedL0orA. Chronology:existingmin60training+12purged
validation,annualdiagnosticvalidation thenquarterlyrefits ononlymaturedlabels. Validation
records arediagnostic,notfeature/hyperparameter selection. The original stock-minusSPX
next-execution-close target isunchanged in BOTHmarkets;no extra targetexperiment.

Four normalized annualfeatures fromPhase5 plusPPEcapex/assets. CNY permitted forJD/Baidu
onlywithsourcecurrency evidence;USDotherwise,no currencyconversion. No per-share ratios,
marketcap valuation,earnings estimates,news orrevisedmacrodata. No rawmissingness fill
beforetraining;no financialstatement accepted beforepublication. Source taxonomy or
currency gaps staymissing evenifanotherplausiblemeasure exists.

PortfolioequalTop10,nextXNYSclose,0/10/25bps peractualtraded dollar,existing canonical
exitengine,no leverage,cash0yield,nofinal liquidation. Same35holdings Nov1,2023–Oct1,2026
wheregatepermits. Cohortmomentum,eligiblecohort equalweight andnativepriceindex controls;
full-universe olderresults arecontext only,notmatchedcontrols. No default/IR changes.
Max20learningconfigurations(2markets*2families*5informationarms),not aparamgrid;plus
matchedcontrols. Save actualmodels/predictions/lineage. Do notforce Cifcoveragefails.

## Evaluation

Common5-gradeRankIC,NDCG10/Top10capture;Ridgeown/commontargetMSE vsprior;costs,wealth,
CAGR,vol,Sharpe0RF,Sortino,DD/recovery,ES,beta,turnover/concentration andattribution.
Report missingness,datedmappingstatus,former/current evidence,sourcebias and peryear
coverage. Pairedblock intervals/descriptivecalendar variation;noholdoutclaim. No arm
promoted fromrepeatedlyinspectedhistory. No finalmodel/architecture orofficialobjectives
selected. Source/unit/identity gatefailures remain avalidresearch result.
