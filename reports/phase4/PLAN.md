# PHASE4-1 — registered 2026-11-09 before new portfolio outcomes

Parent fe311e0; Phase3 primary135314297444Z,followup140215672528Z. Inspect actual
source/manifests/weights/trades and preserve all previous artifacts/defaults. No new
ranker,hyperparameter search or independent-holdout claim. All stock history inspected.

## Important objective distinction

Original E2 Q=mean(min(R,0)'min(R,0)),objective w'Qw. This is the second moment of
weighted negative INDIVIDUAL returns,a lower-partial-comoment surrogate. It is not
mean(min(Rw,0)^2),the actual basket downside second moment: positive stock returns
can offset negatives before the portfolio's loss is determined. Preserve E2 and its
economic results;clarify terminology rather than silently changing past implementation.

## Bounded stock experiments,unchanged Top10 and next-close economics

Both markets, frozen LambdaMART and momentum35monthly holdings Nov2023–Oct2026.
Costs0/10/25bps,zero-interestcash,no leverage,no final liquidation,canonical exits.
Reproduce all old E2/equal paths at those costs and independently reconcile them.

1. E2 sensitivity: only126return lookback versus252; only15%cap versus20%,minimum1%.
2. Exact objective: minimize mean(min(Rw,0)^2),same252returns/1–20%bounds. Convex
   differentiable squared-hinge objective,analytic gradient;verify feasible/KKT and
   no worse objective than equal. No setting chosen by final return.
3. Ex-ante risk matching: compare EW and E2,each scaled DOWN only to the smaller of
   their two decision-known252return sample-vol estimates. No leverage. This matches
   a trailing forecast proxy,not realized future volatility. Rebalance monthly.
4. Portfolio-specific MONTHLY risk: EW baskets,vol20% control,downsideRMS target
   20%/sqrt(2),and observed252return ES95 daily-loss budget2%. Exposure=min(1,budget/risk).
   These three share frequency. Downside uses63returns;ES252 uses13tail samples.
   Do not confuse empirical tailmeans with calibrated forecasts or compare frequency
   changes as if they isolated risk metric. Earlier dailyvol20 remains context only.
5. One integrated hypothesis: fixed E2 weights PLUS the declaredES2%monthly budget
   on LambdaMART,not a post-result selection of whichever Phase4 rule wins. Isolate
   weighting/exposure first and report both controls. No market gate is added.

For every old E2/EW decision,record vol/downside/ES,correlation,HHI,beta,negative-
comoment risk shares and portfolio-tail contributions. Study actual drifted holdings
daily before losses,using only prices through thatclose;diagnostics are not new daily
trades. Contribution shares need not be positive for true portfolio-tail attribution.
Use observed future losses only as retrospective labels;do not label every loss predictable.

Attribution: decompose actual period gross return difference as sum((wE2-wEW)*r),
separate costs/compounding,andreport names/period concentration. Report terminal
positive/net-gain contribution denominators separately;no counterfactual omission of
stocks,months or costs. Parameter trials remain sensitivity,not a new winner search.

## Defensive-data gate and separate ETF-only comparison

One bounded Yahoo chart request each succeeded forSGOV,SHY,IEF,GLD,XLU,SPY:
2021-01-04–2026-11-06,USD,prices/adjustedclose/dividend/split records archived.
Audit every session,no fills,positive/unique closes,adjustment-factor changes against
dividends and splits. Inspect issuer metadata and cross-check SGOVlatestclose against
official issuer. Archive source URLs/hashes/access failures. An issuer spot check is
not full historical certification. Skip any symbol failing the gate;do not substitute.

If gate passes,execute ETF-ONLY50%SPY+50%defensive (SGOV,SHY,IEF,GLD,XLU),50%SPY+cash,
and100%SPY controls,monthly0/10/25bps,Jan2022–Jan2023 andNov2023–Oct2026 endpoints.
All use SAME provider-adjusted return units,distribution reinvestment implicit,not
added twice;costs on actual return-unit traded value,zero reinvestment commission,
no taxes. Fund expense effects are already in reported prices;do not subtract twice.
Market-close adjusted units approximate DRIP,not settlement/tax/share-count execution.
No new tactical ETF selector,defensive asset optimization,orhistorical cash-yield
invented from Treasury yield quotes. Treasury rates are yields,not realized returns.

Crucially DO NOT join adjusted ETF returns to unverified LSEG stock total returns or
declare E2 beats an investable total-return fund. ETF-only findings and new benchmark
availability do not repair the stock return convention. No ETF choice from results.
The downloaded Nov outcomes are NOT an untouched confirmation of models developed
using inspected history;pending stock outcomes lack updated membership/actions/stock
returns. Archive only;no fabricated extension. Prospective policy specification can
be frozen now,but no backdated predictions or automatic recurring job/live trades.

## Deliverables and stopping

144new financial cases if all gates pass:36allocation+24riskmatch+36monthlyrisk+
6integrated+42ETF. These are bounded rules/cost/universe repetitions,not144independent
discoveries. Reuse covariance/ledger utilities,CPU2threads,no installs. Save separate
artifacts/phase4/<UTC>,allconfig/sources/datahashes/failures. Independently replay all
complete ledgers,new weight objectives and known-data boundaries;full tests at baseline
and completion. Report recovery/vol/Sharpe/DD/tail/concentration/cost/annual variation,
original E2 effects,missed upside,weaknesses,defensive feasibility andacademic limits.
No further selection/tuning after these cases. Preserve all negative results. Update
status/register and commit. No app default change.

Sources: official issuer SGOV/SPY/GLD pages;Yahoo history adjustment-field description;
Treasury daily-bill-rate methodology. Consulted2026-11-09. URLs/evidence in source audit.
