# RQ3: recommendation stability and outcome reliability

The original IR(page106,Table44)asks whether agreement,margin,stability anddata quality distinguish stable versus fragile recommendations. Its intended evaluation uses untouched months and past-fitted thresholds;it does not justify a probability of investment success. The source page and full relevant section were inspected. This follow-up is an **exploratory,partial RQ3 evaluation**:all35months per market were previously inspected. It does not complete the IR's confirmatory untouched-period/mandatory-abstention specification.

## Actually executed

Frozen original64cohort **price-only** LambdaMART,Ridge andmomentum predictions were used,not the best financial-information arm. No model was trained for reliability,no holdings/exposure changed,and no confidence threshold was chosen by later returns.70market-month decisions share only35calendar months,not70independent market regimes.

Sixdiagnostics andsimple controls were evaluated:

| Indicator | Decision-known definition | High-indicator stratum |
|---|---|---|
| Agreement |Mean ofthreepairwise Top10overlaps,divided by10 |At least earlier12validation-decision median |
| Boundary margin |LambdaMART10/11scoregap divided bycurrent-scoreIQR;zero ifIQRconstant |At least earlier median |
| Model-update stability |Top10overlap between current andpreceding quarterly model,scoring identical currentcandidates/features |At least median ofminimumsixstrictlymatured earlierouter observations |
| Validation health |Latestfullymature annualvalidation meanRankIC |Fixed nonnegative boundary |
| Financial availability |Fraction ofselectedstocks'fiveannual values observed |At least earlier median |
| Risk concentration |Largestsingle-name variance contribution at equalweights,using126trailing dailyreturns |No greater than earlier median |
| Momentum/market-vol controls |Selectedmean12–1momentum/native63dayvolatility |Earlier median,highermomentum/lowervol direction fixed |
| EqualweightHHI control |.1byconstruction |Constant;cannot discriminate |

Financial availability is an ancillary coverage proxy,not proof of identity/corporate-action quality andnot an input to these price-only models. Unknown global LSEG adjustment/identity limitations remain even when every required number is present. This study does not invent an executable abstention decision from future failures.

Annual thresholds come from the relevant earlier12validation decisions,with alloutcome endpoints before the current outercutoff. Update-stability warmup remains unclassified untilsixmatured earlierobservations;there aretenunclassified months permarket for that stratum. No future model is loaded as the historical comparison. Sixhundredthirtythreshold/cutoff checks and630independent indicator checks pass.

Later outcomes:monthlyRankIC,NDCG10,actualfrozenportfolio netreturn andnextmonth Top10overlap. The latter is strictly an outcome;lastmonth remains missing. Current selections still eligible nextmonth are recorded to distinguish membership/availability attrition from changed preferences. Stable rankings are not automatically better investments.

The firstregistered circular3month interval remains. After inspecting the IR definition,before inspecting reliabilityoutcomes,an addendum added stationarybootstrap meanblocks3/6/12 andexplicit next-shortlist stability. Allvariants are retained;none chosen as the best interval. Originalexecuted artifacts remain in`reliability/`;the completed measurement is in`reliability_v2/`. Matchedcoverage random-month controls are descriptive reference distributions,not investable policies or valid causal p-values.

## Results

| Market / diagnostic | High vs low next-shortlist overlap | High vs low mean monthly net return |
|---|---:|---:|
| S&P agreement |78.26%vs70.00%|1.32%vs3.07%|
| Nasdaq agreement |66.30%vs67.14%|2.05%vs2.46%|
| S&P boundary margin |74.00%vs77.86%|1.92%vs1.80%|
| Nasdaq boundary margin |66.00%vs66.84%|2.70%vs1.70%|
| S&P model-update stability |78.42%vs76.00%|1.63%vs0.98%|
| Nasdaq model-update stability |70.00%vs65.00%|2.32%vs1.84%|

S&Pagreement is associated with more stable shortlists,but not higherreturns. Its stability difference is+8.26percentagepoints,withstationary6interval[+1.17,+16.31]points;the originallyregistered circular3interval[−.75,+18.84]includeszero. Nasdaq shows no corresponding agreement benefit. This is a useful stability association,not robust proof of investment reliability.

Nasdaq model-update stability has a+5pointshortlist-overlap difference:stationary6[+.71,+9.38],circular3[−.15,+10.07]. Return differences remain uncertain. The S&P update group has onlyfivelow-indicator months afterwarmup,so estimates are fragile. Neither result justifies a trading threshold or performance guarantee.

Margin's conditional return differences are+0.12points/month S&P and+.99Nasdaq;stationary6intervals[−2.07,+2.28]and[−1.79,+3.96]includezero. Bigger gaps are not established as better realized outcomes. Allassessed indicator/control net-return differences with sufficient high/low observations have stationary6intervals coveringzero.

More financial completeness is associated with **less** S&P shortlist stability(71.00%vs82.14%). This cautions against equating numerical completeness with investment confidence;issuer/taxonomy/style confounding is plausible,not demonstrated causation. No new threshold or feature was chosen to exploit it.

Validation-health signs never split within either market:allS&Pmonths are nonnegative andallNasdaqmonths negative. The fixedsign rule therefore cannot be assessed as a within-market discriminator here. EqualweightHHI is similarly constant. Sparse/constant/missing results are retained as unavailable comparisons,not zero effects.

## Coverage and interpretation

Agreementhigh covers24/35S&P and28/35Nasdaq months;marginhigh21/35 and15/35. Update-stabilityhigh20/35 and13/35,withtenwarmupunclassified months. Next-overlap summaries omit the lastunobservedfuture recommendation;their denominators differ transparently. Fulltables include classificationcoverage,omittedpositiveperiods,negative-period allocation,continuous associations andrandommatchedcoverage ranges.

High/low conditional return averages do not form a self-financing portfolio. We did not stitch selected months together,impute cash returns for omitted months,sell holdings,or claim missed-recovery control. There is no calibrated success probability,validated mandatory hard-gate layer,fullranking-drift test or bootstrap model-refit study. Multiple indicators,block choices,small strata,overlapping annualvalidation andshared market shocks prevent confirmatory significance claims.

The practical research finding is that **algorithmic stability and investment performance are different targets**. Decision-known stability diagnostics may support warnings and explanations,while their ability to improve allocation or predict losses remains unproven. Prospectively frozen observation is the next evaluation step;retrospective threshold search is not justified.
