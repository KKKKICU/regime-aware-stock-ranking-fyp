# Phase5 research exploration

Candidate inventory andclassification follow;each executablehypothesis isregistered in
PLAN.md. Existingreassessment/IR andPhase2–4 evidence were inspected. Sevennewdistinct
questions wereexecuted,not anexhaustivemodelsearch;cost/universe/window replicas are not
independentdiscoveries. A1/A2remainblocked. No finalarchitecture/model isselected.

| id | candidate | classification | evidence |
| --- | --- | --- | --- |
| A1/A2 | Annual fundamentals | Promising but dependent on missing data | Actual three-issuer facts;sample mapping403;nofundamentals backtest |
| A_macro | Vintage macro | Promising but dependent on missing data | FREDAPI400 missingkey;no revisedseries substituted |
| B1 | Native benchmark regression | Executed | Same candidates/features;rankgrade invariance verified |
| B2 | Within-month centered target | Executed | Training labels only;not futureinput |
| C1 | Latent relationship predictors | Executed | Past126returns;rotation-invariant4features |
| C2 | Cross-universe training | Executed | Exclude contemporaneous Nasdaq rows fromSP training |
| D1 | Online capital among experts | Executed | 12maturedperiods;staticmix andindividualcontrols |
| E1 | Capped ERC | Executed | Convexriskbudget thenboundedprojection;notexactparityaftercap |
| E2 | Factor covariance | Executed | Fixed3factors;fullLW matchedriskestimatorcontrol |
| Prior | Buffers/TopK/ES/regime grids | Already adequately tested | Do notrepeat withoutnewhypothesis |
| Deep | Transformers/RL/graphnets | Weakly justified | Insufficientindependentperiods;no newrepresentation justification |
| News | Broad sentiment | Promising but dependent on missing data | No historicalidentity/timestamp/coveragepanel |
| A3 | Growth maturity | Partially feasible | As-ofannual trajectories only;no priceceiling/businesslimit inference |

## Literature interpretation

- [Gu,Kelly,Xiu](https://www.nber.org/papers/w25398):characteristic/context information
  motivates new inputs;their broadasset-pricing results are notperformancepromises here.
- [SECAPI](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
  and[ALFRED](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html):documented
  availability is distinct fromour actual mapping/key gates andpublic-release times.
- [Statisticalriskfactors](https://www.nber.org/system/files/working_papers/w6098/w6098.pdf):
  covariance structure canmatter evenwithoutreturnprediction;fixed3PCA isourspecified
  estimator,not an exactpaperreplication orassertion ofthreeeconomiccauses.
- [Spinu convexriskbudgeting](https://optimization-online.org/wp-content/uploads/2013/10/4089.pdf)
  and[MOSEK derivation](https://docs.mosek.com/portfolio-cookbook/risk_parity.html):motivate
  equalrisk budgets;ourboxprojection isexplicitlycappedERC,not exactconstrainedriskparity.
- [Helmboldetal](https://www.schapire.net/papers/HelmboldScSiWa98.pdf) and
  [Cover](https://isl.stanford.edu/~cover/papers/universal_portfolios.pdf):past-onlycapital
  adaptation motivatesD1,butrolling12expertlogwealthweights/aggregatecosts is aproject
  adaptation,not theiralgorithmor asymptoticguarantee transplanted to22observations.

Officialdocumentation/abstracts were consulted;no claim ofreading every fullpaper or
replicatingtheirpublishednumbers. Newhypotheses must have ownregisteredcontrols.
Returnclassification/downside/risknormalizedtargets andmomentumanchor corrections have
alreadybeen studied;they were not relabelled asnewPhase5models. New sequence/NLP/graph
complexity lacks botha justifiedinformationrepresentation andindependentperiod count.

## Learning formulations

Existingcontinuousrelative regression usesMSE;native/centeredlabel variants keepit while
altering commonmonthcomponent. Monthlyrankers useNDCGgrades andtheirbenchmark invariance
isverified. Prior probability-outperformance useslogloss/AUC/calibration;prior downside
labels andrisknormalizedtargets remaincomparators,not freshresults. PCAinputs change
representation,not loss;transferchanges trainingpopulation. E1/E2 usecovariance/risk
objectives,no stock-return prediction. D1 learnscapitalpreferences frommaturedexpert
returns,notfuturestates. Decisions andevaluations areseparateforranking,weights,exposure
anddefensiveassets. DefensiveETFstudy remainsPhase4;not repeated asnewinformation.
