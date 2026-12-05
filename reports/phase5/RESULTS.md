# Phase 5 — autonomous exploratory research,2026-11-11

## Status and scope

Seven distinct registered hypotheses executed;two fundamental-model hypotheses remain
BLOCKED_BEFORE_FIT. Main108financial cost cases and24stress cases complete. No model,
source history,app default orofficialIR replaced. Sources/primary literature/candidates
were reviewed before outcomes;allsettings registered. No finalmodel/architecture is
selected. All stock history remains exploratory and repeatedly inspected.

## New source information,not a fabricated feature experiment

Actual SEC endpoints returned200for Apple facts andSplunk/Alphabet/Signature submissions.
Annual parser inspected240Apple,122Splunk,141Alphabet selected fact rows;Signature has
zero usable annual facts in these responses. These are facts acrossfields/accessions,
not thatmany fiscalyears. Example asof2020-12-31:Apple annual revenuegrowth5.51%,margin20.91%;
Splunk revenuegrowth30.83%but no accepted NetIncomeLoss margin underour strict tag rule.
Missing is not evidence ofzero profitability. Alphabet issuerhistory starts2016here;
no invented Google-toAlphabet permanentidentity mapping isbackfilled.

The public bulk ticker/CIK mapping request returned403. It was not retried via proxies,
host substitutions orscraping current survivors. The64record first-snapshot sample
(including dead/renamed cases) was registered before mapping success. Its mapping gate
failed;therefore no broad SEC stock-month panel andNO fundamental ML improvement claim.
FRED vintage endpoints returned400requiring anAPIkey;no current revisedmacro history
was substituted. Two new providerfamilies only. Data/API availability is not the same
as a usable historical security-level dataset. See DATA_FEASIBILITY.md andsourcearchives.

## Main learning comparisons

Nov1,2023–Oct1,2026,35holdings,equalTop10,nextclose,10bps. Return/CAGR/vol/DD columns are
percentages. LSEGPriceClose+canonical events;dividends omitted,share adjustment basis
provisional. These are not certified totalreturns orcomparison with aninvestable fund.

| market | scope | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | sum_gross_turnover |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | financial | relations | 113.1807 | 29.6423 | 39.9920 | -38.1093 | 0.8521 | 39.0921 |
| sp500 | financial | centered | 107.6069 | 28.4696 | 42.2663 | -44.0453 | 0.8069 | 34.0270 |
| sp500 | financial | frozen_L0 | 94.8762 | 25.7115 | 36.9738 | -33.4985 | 0.8066 | 42.4725 |
| sp500 | financial | P2_RIDGE | 165.9761 | 39.8631 | 37.9479 | -31.9827 | 1.0786 | 38.1945 |
| sp500 | financial | momentum | 273.8005 | 57.1778 | 42.3542 | -36.7501 | 1.2862 | 22.9879 |
| ndx | financial | relations | 201.4529 | 45.9997 | 42.3481 | -40.9250 | 1.1102 | 34.6767 |
| ndx | financial | centered | 170.1031 | 40.6036 | 44.6444 | -38.9588 | 0.9905 | 28.9707 |
| ndx | financial | native | 151.2581 | 37.1590 | 43.5208 | -37.6838 | 0.9468 | 31.6074 |
| ndx | financial | frozen_L0 | 168.8903 | 40.3867 | 40.9654 | -40.7768 | 1.0374 | 43.9221 |
| ndx | financial | P2_RIDGE | 157.4404 | 38.3072 | 43.3349 | -40.9954 | 0.9687 | 34.9625 |
| ndx | financial | momentum | 256.8981 | 54.7032 | 43.4450 | -39.1749 | 1.2275 | 20.4259 |
| ndx | financial | transfer | 85.6446 | 23.6365 | 37.9002 | -39.3919 | 0.7515 | 34.8637 |

Relationfeatures raise Nasdaq Ridge CAGR38.31→46.00%,but reduceS&P39.86→29.64%.
They do not beat momentum57.18%S&P/54.70%Nasdaq. PCA describes common variation,not
causal business peers ornew fundamental information. The numerical relationship panel
is useful;actionable/durable predictive relationships are not established.

Centering the target gives28.47%S&P/40.60%Nasdaq;nativeNDX-relative regression37.16%
versus SPX-relative38.31%. Changing the benchmark doesnot improve ordering by definition:
five andten relevance grades are EXACTLY invariant onall116supported Nasdaq groups.
Thus fitting a differently named LambdaMART onidentical grades would be a duplicate
experiment. A common month shift can change a pooled regression,so its test isdistinct.

Training on earlier S&P-ex-Nasdaq rows transfers poorly:Nasdaq CAGR23.64%versus38.31%
native-trained Ridge. Historical issuer overlap is documented,so this is not an
unseen-company orindependent-market claim. Market-level changes and residual feature
relationships neednot transfer. More data froma different population is not automatically
better. Modelmetrics all use common original labels;native target isnever silently
substituted into older results.

| market | strategy | rank_ic | linear_ndcg10 | exponential_ndcg10 | later_best10_capture | monthly_groups | unknown_outcomes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | relations | 0.0152 | 0.5295 | 0.4486 | 0.8857 | 35 | 16 |
| sp500 | centered | 0.0333 | 0.5053 | 0.4248 | 0.9429 | 35 | 16 |
| sp500 | P2_RIDGE | 0.0164 | 0.5350 | 0.4485 | 1.0000 | 35 | 16 |
| sp500 | frozen_L0 | 0.0326 | 0.5027 | 0.4141 | 1.0857 | 35 | 16 |
| sp500 | momentum | 0.0337 | 0.5870 | 0.5021 | 1.0286 | 35 | 16 |
| ndx | relations | 0.0154 | 0.5556 | 0.4458 | 1.7429 | 35 | 5 |
| ndx | centered | 0.0300 | 0.5439 | 0.4327 | 1.7714 | 35 | 5 |
| ndx | native | 0.0197 | 0.5299 | 0.4169 | 1.6000 | 35 | 5 |
| ndx | transfer | -0.0116 | 0.4733 | 0.3628 | 1.8571 | 35 | 5 |
| ndx | P2_RIDGE | 0.0160 | 0.5349 | 0.4251 | 1.5714 | 35 | 5 |
| ndx | frozen_L0 | 0.0187 | 0.5305 | 0.4226 | 2.0000 | 35 | 5 |
| ndx | momentum | 0.0427 | 0.5703 | 0.4667 | 2.0000 | 35 | 5 |

## Portfolio risk and2022 transfer

| market | scope | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | sum_gross_turnover |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | allocation | frozen_L0_capped_erc | 86.6274 | 23.8606 | 34.7962 | -34.8510 | 0.7917 | 43.9215 |
| sp500 | allocation | frozen_L0_factor3 | 79.1988 | 22.1471 | 33.4222 | -33.1786 | 0.7685 | 49.3506 |
| sp500 | allocation | frozen_L0_full_lw | 81.7976 | 22.7518 | 33.1974 | -33.6809 | 0.7862 | 48.5467 |
| sp500 | allocation | momentum_capped_erc | 248.2392 | 53.4056 | 39.6628 | -35.6115 | 1.2839 | 26.0170 |
| sp500 | allocation | momentum_factor3 | 221.0338 | 49.1851 | 36.9801 | -32.5264 | 1.2733 | 32.7030 |
| sp500 | allocation | momentum_full_lw | 219.4104 | 48.9260 | 36.7035 | -32.5155 | 1.2754 | 31.6312 |
| ndx | allocation | frozen_L0_capped_erc | 169.6429 | 40.5214 | 39.3789 | -38.1791 | 1.0656 | 45.1999 |
| ndx | allocation | frozen_L0_factor3 | 202.8952 | 46.2389 | 37.6922 | -28.6463 | 1.2023 | 51.2546 |
| ndx | allocation | frozen_L0_full_lw | 190.2419 | 44.1143 | 37.6228 | -28.7998 | 1.1647 | 50.2955 |
| ndx | allocation | momentum_capped_erc | 179.4489 | 42.2535 | 40.1836 | -37.8987 | 1.0833 | 23.5068 |
| ndx | allocation | momentum_factor3 | 138.2136 | 34.6739 | 38.0968 | -35.3421 | 0.9765 | 29.9233 |
| ndx | allocation | momentum_full_lw | 116.5349 | 30.3383 | 37.6946 | -36.3877 | 0.8957 | 28.8856 |
| sp500 | stress2022 | momentum_equal | 1.6862 | 1.6874 | 37.6140 | -24.3124 | 0.2334 | 7.8699 |
| sp500 | stress2022 | momentum_capped_erc | 0.1055 | 0.1056 | 34.8185 | -22.3788 | 0.1778 | 9.6893 |
| sp500 | stress2022 | momentum_factor3 | -3.3755 | -3.3778 | 32.7026 | -23.4983 | 0.0589 | 11.8379 |
| sp500 | stress2022 | momentum_full_lw | -6.8217 | -6.8262 | 32.8837 | -25.0772 | -0.0500 | 11.4196 |
| ndx | stress2022 | momentum_equal | -35.6017 | -35.6211 | 33.8176 | -37.9662 | -1.1309 | 9.9773 |
| ndx | stress2022 | momentum_capped_erc | -29.5922 | -29.6091 | 28.8037 | -33.4979 | -1.0731 | 10.8615 |
| ndx | stress2022 | momentum_factor3 | -26.0932 | -26.1085 | 26.7250 | -31.7359 | -0.9968 | 12.1069 |
| ndx | stress2022 | momentum_full_lw | -25.7478 | -25.7629 | 26.7791 | -31.4380 | -0.9769 | 11.8873 |

Three-factor covariance helps Nasdaq L0:46.24%CAGR/28.65%DD versus equal40.39%/40.78%,
but S&P22.15%/33.18%versus25.71%/33.50%. Nasdaq fullLW44.11%/28.80%shows muchofthe
improvement is allocation itself,not uniquely a latent-factor discovery. OriginalE2
Nasdaq48.18%/30.70%remains a separate comparator,not replaced. Neither dominates all
risk/return dimensions. CappedERC isexact parity only BEFORE projection;postcap budgets
andindividual riskshares are saved. No statement thatweightconcentration mustfall.

In2022Nasdaq,factor sizing reducesloss35.60→26.09%,but fixed50loses18.98%. InS&P,
fullmomentum+1.69%becomes−3.38%factor/−6.82%fullLW;ERC+0.11%. Lower maximumloss isnot
learned crash prediction. New riskestimators are not perfectly matched onfuturevolatility;
fixed50andoldcontrols help expose return/exposure trade-offs,not prove causalalpha.

| market | scope | strategy | total | cagr | annual_vol | max_drawdown |
| --- | --- | --- | --- | --- | --- | --- |
| sp500 | recent | momentum_fixed50 | 103.2844 | 27.5459 | 21.0817 | -19.4702 |
| sp500 | recent | frozen_L0_fixed50 | 43.6893 | 13.2374 | 18.6085 | -17.9652 |
| ndx | recent | momentum_fixed50 | 99.0308 | 26.6243 | 21.5640 | -20.8116 |
| ndx | recent | frozen_L0_fixed50 | 71.7099 | 20.3718 | 20.6300 | -22.0958 |
| sp500 | followup2022 | momentum_fixed50 | 2.0651 | 2.0665 | 18.6931 | -12.5518 |
| ndx | followup2022 | momentum_fixed50 | -18.9774 | -18.9890 | 16.4505 | -20.4994 |

Broad-market gates can miss concentrated stock-specific losses:the marketindexand
actualselectedbasket aredifferent exposures. Thisphase records relationship common-
variance share andselectedportfolio riskbudgets;it doesnot infer that the nextloss was
predictable. Phase4persistent alarms,ES costs andmissedrecoveries remain relevant;
we didnot repeat those grids orcall a different allocation a crashforecast.

## Earlier-only adaptive strategy capital

| market | scope | strategy | total | cagr | annual_vol | max_drawdown | sharpe_zero_rf | sum_gross_turnover |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sp500 | online | static_mix | 91.2230 | 42.5414 | 40.2741 | -32.1595 | 1.0853 | 19.2340 |
| sp500 | online | online_mix | 90.7128 | 42.3333 | 40.7862 | -32.0420 | 1.0732 | 18.8245 |
| sp500 | online | frozen_L0 | 56.4316 | 27.7183 | 39.9824 | -32.5384 | 0.8138 | 26.4910 |
| sp500 | online | P2_RIDGE | 82.8180 | 39.0808 | 42.2340 | -31.9827 | 0.9956 | 24.0337 |
| sp500 | online | momentum | 131.4712 | 58.2341 | 48.3412 | -36.7501 | 1.1960 | 13.2840 |
| sp500 | online | momentum_fixed50 | 57.4205 | 28.1591 | 24.0401 | -19.4702 | 1.1570 | 6.7323 |
| ndx | online | static_mix | 121.7547 | 54.5670 | 46.9518 | -36.4223 | 1.1662 | 18.1818 |
| ndx | online | online_mix | 119.5267 | 53.7159 | 47.0116 | -36.5787 | 1.1535 | 17.8007 |
| ndx | online | frozen_L0 | 114.8735 | 51.9257 | 46.3049 | -36.1948 | 1.1382 | 28.8955 |
| ndx | online | P2_RIDGE | 118.7578 | 53.4213 | 50.0242 | -40.9954 | 1.1087 | 19.6483 |
| ndx | online | momentum | 124.6948 | 55.6842 | 49.9537 | -39.1749 | 1.1399 | 12.2731 |
| ndx | online | momentum_fixed50 | 56.1016 | 27.5709 | 24.7355 | -20.8116 | 1.1125 | 6.2248 |

These22matched holdings startafter12MATUREDexpertfeedback periods;freshcapital1for
ALLarms. They are not the35period results. Onlinemix42.33%S&P/53.72%Nasdaq CAGR trails
staticmix42.54%/54.57%. All decisions useearlier10bps expertreturns;the actualportfolio
pays its owncosts onaggregate nettrades. Mixedportfolios canhold upto30stocks;this is
capitalallocation,not a claim animprovedTop10ranker. No exposure/crashprediction layer.
Staticdiversification,not learned timing,accounts forany improvement overindividual
weaker experts. The strongest isolatedmomentum remains competitive orbetter onreturn.

## Concentration,uncertainty andnegative findings

Alltop1/5/10positive andnet-gain contribution shares,names,pairedmonthly comparisons,
calendar variation,costs,drawdown recovery andriskcontributions are saved. Net-gain
shares canexceed100%whenotherpositions lose;no counterfactualstock deletion orcompounding
error. Paired1000resample circularblock intervals(length3,seed42)are descriptive,not
selection-adjusted orindependentconfirmation. Only35recent/12stress/22adaptiveperiods,
relatedstocks,sharedmarkets andmany previous experimentslimitstrongconclusions.

No missing stock price was filled,new sourceyield invented,missingexit priced atzero,
price universefiltered forfutureoutcomes,orfailedperiod skipped. The existing BIIB
longer2022–23 valuation block isnot repaired. No L0stress backcast isfabricated. Source
403/400,strict taxonomy gaps andpartialidentity coverage remain explicit. New historical
filings do not create anuntouched evaluationwindow. Passingtests/replays supports
implementation correctness,not investment skill.

## Validation andresources

{
  "run": "artifacts/phase5/20261111T094838716260Z",
  "stress_run": "artifacts/phase5_stress/20261111T095111375779Z",
  "model_equations": 96,
  "prediction_groups": 96,
  "pca_decisions": 244,
  "weight_checks": 492,
  "complete_ledgers": 132,
  "order_checks": 3600,
  "online_decisions": 44,
  "stress_control_matches": 6,
  "max_score_error": 0.0,
  "max_wealth_error": 7.993605777301127e-15
}

All96saved fits independently reproduce weightednormal-equation coefficients and
trainingfingerprints;all96predictiongroups reproduce. PCA usesrunnerSVD andindependent
Gram eigenreview.492allocationchecks includePSD,bounds andoptimality.132share/cash/cost/
eventledgers and3600orderchecks reconcile;44expertbudgets respect strictmaturity.
All6stress equalweight controls match prior savedpaths. Originalupstream hashes pass.
Latestfullsuite count/log:tests.log. TwoCPUthreads,no installed packages;actualfitRSS,
fitseconds andparameter/modelhashes remain in fitrecords. ModelpeakRSS isprocess-level,
not whole-machine measurement. Sourcecases/rawresponses are~14MB,not a newfullmarketdata
warehouse. Report-import,calendar-range andNaN-metadata export attempts are preserved;
allwere sourceaudit/reporting issues,not unexplained financial outcome replacements.

## Research opportunities,not finalisation

Mostworthwhile:obtain a dated historical issuer mapping for the registered source sample;
then test annual information with matched missingness-only controls using thesame model.
A newdata sourcewould address anunansweredinformation hypothesis,not guarantee return.
Relationship/covariance studies merit frozen tracking acrossnewreconciled outcomes,
with transfer instability andcosts retained. Keep targetbenchmark invariance as a
methodological finding;avoid duplicate rankertraining underconstantmonthly targetshifts.

Do not repeat largerTopK,buffer/regime/ES grids,deepmodels orhyperparameter hunts to
chase inspectedreturns. Do notselect a finalmodel orrewrite officialobjectives here.
The evidence keeps comparative ranking/risk decision-support research feasible,while
leaving a fundamentals extension anopen,data-dependent opportunity. A majorpivot is
neither mandated norruledout;its feasibility must beassessed onactualnewdata andscope,
not whetherthisphase's bestbacktestlooks attractive. IR deviations(PCA,ERC,onlineunion
portfolio,newtargets,andfuturefundamentals)mustremain documented proposals until the
finalacademicdesign isagreed.

## Reproduction

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_sec audit-cases data/phase5_sec_cases/20261111_source_audit
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5 run
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_stress
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_review MAIN_RUN STRESS_RUN
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_report MAIN_RUN STRESS_RUN
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_diagnostics MAIN_RUN STRESS_RUN
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests
.venv/bin/python -m streamlit run app.py
```

Runners create new isolated paths. ReplaceMAIN_RUN/STRESS_RUN with printed paths.
Currentverified paths:artifacts/phase5/20261111T094838716260Z and artifacts/phase5_stress/20261111T095111375779Z. Sourceacquisition isoptional;
`phase5_sec acquire` archives anew boundedofficialrequest andmayremain403blocked.
No credentials,livefeeds,scheduledautomation orrealmoneytrading areintroduced.
