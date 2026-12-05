# PHASE5-1 — bounded exploratory campaign, registered 2026-11-11

Parent8fb0624;209baseline tests passed. Existing app,IR,models,predictions and economic
assumptions remain preserved. Source discovery/read-only reassessment and Phase3/4
review precede registration. No independent holdout. Source access failures are real,
not justification for historical survivor filtering or API restriction bypass.

## Candidate inventory and selection

A1 annual fundamentals/Ridge and A2 annual fundamentals/LambdaMART: PROMISING BUT
BLOCKED_BY_IDENTITY_SAMPLE_GATE (official SEC ticker map403). Actual issuer facts and
acceptance/submission records are audited;source-level access is not universe-level
readiness. FRED/ALFRED vintage macro:BLOCKED_KEY. No paid services,new accounts orsecret
requests. Existing technical-model grids,buffer15/rankgap5,TopK,correlation clustering,
market gates and ES/drawdown controllers:ALREADY_TESTED;not repeated. Deep sequences,
RL and graphnets:WEAKLY_JUSTIFIED given market-month sample/resource budget. News and
historical GICS:DEPENDENT_ON_MISSING_TIMESTAMPED_IDENTITY_DATA;not imported.

Seven distinct executable hypotheses below;two deferred fundamental hypotheses stay
explicit in register. All settings fixed now. No follow-up chosen by final return.
S&P and Nasdaq existing35holdings Nov1,2023–Oct1,2026,Top10,next-session-close,existing
canonical exits,cost0/10/25bps,cash0yield,no leverage/final liquidation. Core Ridge and
L0/momentum controls reuse Phase2 saved predictions;new learners use same alpha10,
weighted scaler and target normalization as Phase2,no searches. Refits quarterly as
then-mature labels permit;annual12month purged validation retained for diagnosis only.

B1 native-index target: Nasdaq same eight inputs,Ridge trained on stock-minusNDX
instead of stock-minusSPX. All common candidates/outcome missingness unchanged. Also
verify five/ten relevance grades invariant to monthly benchmark shifts;do not fit
a supposedly different LambdaMART to identical labels. Evaluate every model against
common original raw-price labels AND native-relative diagnostics,clearly labelled.

B2 cross-section-centered target: both universes,Ridge trained on stock-minusSPX
minus that month's observed-candidate mean target. This removes shared month return
from the regression target;prediction never uses future cross-sectional returns.
Evaluate against common original labels andeconomic ledgers,not changed metrics.

C1 latent relationships as predictors: both universes,add four trailing features to
same Ridge:three-PC standardized-log-return communal variance share,residual63-session
log-return accumulation,residual63vol,andmean correlation toother current rankable
candidates. FitPCA ONLY on126 past returns ofthat decision's original complete-case
candidate universe. No current/future holdings/outcomes guide factor construction.
Use rotation/sign-invariant features rather than unstable individual PC signloadings.
All original candidates retained. Exact candidate order,history and explained variance
saved. This is distinct from prior clustering ofTop10 forallocation.

C2 universe transfer: Nasdaq forecast using same Ridge/eight inputs but trained on
S&P rows that were NOT Nasdaq members at each historical observation date. Drop S&P
history before Nasdaq membership coverage begins;do NOT use future-ever membership.
Same SPX target as native-trained control. Record historical/test issuer overlap;
this is source-population transfer,not a claim unseen-company/independent-market test.

E1 risk budgets: unchanged L0 andmomentum selections,bothmarkets. Solve positive convex
ERC objective 0.5*x'Q*x-mean(logx),Q=LedoitWolf252return covariance normalized bytrace.
Verify gradient and equal variance-risk shares before normalizing. Project normalized
weights to1–20%bounded simplex;label CAPPED_ERC andrecord postcap deviation fromequal
risk. A bounded portfolio neednot retain exactparity. Compare EW and priorE2 controls.

E2 statistical-factor covariance: same selections,history,bounds/minvariance optimizer.
Compare FULL_LW against FACTOR3 covariance:raw centered252returns,top3SVD components+
residual diagonal,positive diagonal floor1e-8*mean variance for numericalPSD. Three is
fixed a priori,not chosen fromoutcomes. Compare forecast/realized risk andconcentration.
This isolates risk estimator rather than changing ranker or exposure.

D1 earlier-only expert capital allocation:three frozen experts(L0,Ridge,momentum).
Static1/3mix versus multiplicative trailing12MATUREDholding-period logwealth weights,
eta1,no grid. Expert feedback is saved10bps net periodreturn with label/end strictly
before current decision. Wait until12feedback periods;all arms start withfresh1
capital onidentical later dates. Use independent2 or3experts onlyif originalrecord
exists,never silentlyomit experts. Combine expert Top10 targetweights directly:
up to30names,not a newTop10ranker. Costs apply to actual NET aggregate stock trades,
not sum ofisolated sleeve fees. Equalmix andeach individual expert/fixed50 onthe SAME
shorter interval are controls. Exposure remains100%except legal-event cash;no learned
crash prediction. The learning rule is multiplicative expert weighting inspired by
online portfolio work,not exact Cover universalportfolio/EG replication or guarantee.

## Verification/deliverables

Archive all raw/source/config/model/prediction/decision/ledger hashes anderrors. Verify
new model coefficients against independent weighted normal equations,training cutoffs,
PCA covariance/features frompast matrices,schedule membership,self-financing account,
risk bounds/optimality andexpertfeedback dates. Check modelinput future-isolation and
source publication/amendment tests. Retain all blocked cases,negative results and
finite-prefix evidence if failures arise. No stop/drop/fill for disappearing prices.
Figures:coverage,new predictor distributions,ranking,wealth/DD,allocationrisk andmix.
No primary model/architecture selected. Research recommendations are opportunities,
not instructions torewrite officialFYP. Update status/register andcommit completedwork.

## Primary methodological sources consulted

SEC API https://www.sec.gov/search-filings/edgar-application-programming-interfaces
ALFRED https://fred.stlouisfed.org/docs/api/fred/realtime_period.html
Gu,Kelly,Xiu https://www.nber.org/papers/w25398 (characteristic/context motivation,
not a result promised forour smallprice-onlystudy).
Statistical risk factors https://www.nber.org/system/files/working_papers/w6098/w6098.pdf
Risk budgeting convex formulation https://docs.mosek.com/portfolio-cookbook/risk_parity.html
Spinu https://optimization-online.org/wp-content/uploads/2013/10/4089.pdf
Helmbold etal https://www.schapire.net/papers/HelmboldScSiWa98.pdf
Cover https://isl.stanford.edu/~cover/papers/universal_portfolios.pdf
Literature algorithms motivate hypotheses;project adaptations/limits are explicit.
