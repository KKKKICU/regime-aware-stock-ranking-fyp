# PHASE3-1 registered before outcomes — 2026-11-08

Parent db84673; read Phase3 authorization, Phase2 results/configs, original register,
full timeline, S&P transfer, six candidates, forensic gap, volatility controls,
learned downside and portfolio payoff evidence. No AGENTS.md found. All history is
exploratory. No default promotion, paid source, invented price, leverage or shorting.

## Inventory, feasible history and boundaries

191 tests recorded at parent; rerun before fits. Original eight-input rankers and
fixed/equal costs remain controls. Existing Ridge/EN/ExtraTrees/forest/MLP/logit,
boosting/pairwise/grade/stopping/relative/state/recency/blend and exposure experiments
are not repeated. New experiments isolate a distinct hypothesis below. LambdaMART
remains central frozen comparator, not silently retuned.

No SHY/IEF/TLT/GLD/XLU/XLP/XLV/SPY columns exist in the integrated LSEG panel.
The old fixed-sample Yahoo snapshot is different coverage/convention and is not
silently joined. ETF and Treasury defensive allocations are DATA BLOCKED; no fresh
network acquisition of unverified assets. Cash earns explicitly zero. No dated
fundamental/macro/news histories or PIT sectors: these feature directions are blocked.
Historical correlation is descriptive; clustering value tested only by allocation.

Frozen nested stock LambdaMART first feasible Oct2023; no valid2022 backcast under
unchanged warmup. For2022 use observed native indexes, dated breadth/trend and actual
monthly momentum rules. Attempt full2022–23 stock ledgers; preserve missing-price
failures. A new low-dimensional MARKET-loss model may use its separately specified
36+12-month history; do not present it as the frozen stock ranker in2022.

## Twelve primary pilot hypotheses (not twelve hundred configurations)

| ID | Change / rationale | Fixed inputs and control |
|---|---|---|
| B1 | Huber linear return model limits sensitivity to exceptional outcomes | Original8, continuous relative target; Ridge control |
| C1 | Ridge plus past path consistency/acceleration | Same Ridge alpha10, add4 declared trailing features; isolate added information |
| C2 | Ridge predicts return per decision-known stock volatility | Original8; target / vol63 floored .05; rank normalized forecasts, no future-risk labels |
| B2 | Validation-gated equal percentile blend of Ridge and LambdaMART | Reuse both frozen scores/native earlier validation; active only if earlier mean expNDCG10 improves AND RankIC nonworse; else L0 |
| E1 | Three return-correlation groups receive equal risk capital | Frozen momentum/L0 Top10; three agglomerative clusters, average distance1-correlation, equal group then within-group, cap20%, lower1% |
| E2 | Downside semivariance weighting emphasizes joint negative returns | Same selected10, last252returns, covariance of min(r,0) uncentered; existing constrained minimum_variance solver/bounds |
| D1 | Monthly native-index MA200 trend filter | Fully invested if close>=past200close mean, otherwise cash |
| D2 | Daily same MA200 filter versus D1 | Same rule, after-close signal/next-close execution; captures timing/cost tradeoff |
| D3 | Daily breadth hysteresis | Below40% members aboveMA200 -> cash; above60% -> equity; otherwise retain previous state |
| D4 | Daily native-market drawdown hysteresis | Trailing252close DD<=-15% ->50%equity; DD>=-5% ->100%; otherwise retain state |
| D5 | Daily trend AND breadth agreement | Equity only when native close>=MA200 AND PITbreadth>=40%; elsecash |
| D6 | Earlier-gated monthly market-loss logistic | Four past market features; compare to D1 and earlier class prior, not stock-loser count |

No unrestricted second-round tuning. Evaluate all pilots including failures. Stage4
only adds the already-declared delay/MA sensitivities below; do not choose new parameters
from observed performance. LSTM/GRU/CNN and new boosting libraries deferred: Phase2
small-MLP failure/limited independent months do not support expanding capacity merely
for novelty. No classifier retraining to chase past returns.

## Exact predictive settings / chronology

B1 HuberRegressor(epsilon1.35,alpha10,max_iter500,tol1e-5); training-only input/target
scaling and equal-month weights as Phase2. C1 Ridgealpha10/svd with original8 plus:
positive-return fraction last126sessions; recent63return minus preceding nonoverlap63;
OLS slope of log-price last126 sessions times126; last63 mean return / sampleSD.
Require all253 positive historical prices; no fills. C2 standard Ridgealpha10/svd;
divide training relative return by max(vol63,.05), preserving unknown labels. No
outer parameter selection. All3 annual12month diagnostic validation and quarterly
strictly matured refits; same35-period S&P/NDX candidates, Top10 equal, nextclose,
0/10/25bps. Native persisted scalers/models/fingerprints and coefficients replay.
B2 uses saved annual validation only, .5/.5 percentile scores, no blend search.

## Market states and D6

Native-index return63,vol63,drawdown252,member breadth above200mean; prices physically
truncated at decision. Breadth denominator only members with complete200close history;
save coverage. Training target native-index execution-to-next-execution return<0.
One example permonth, no pseudoreplication over stocks. StandardScaler+Logistic C1,
lbfgs,max_iter2000,seed42,no class weights. At each initial/annual cutoff require
36purged train groups plus last12validation groups. Gate Brier < earlier-prior Brier
AND logloss<=prior; otherwise D1monthly fallback. If active predict lossprob>.5 ->cash,
elseequity. Refit full matured earlier groups; no daily use of a monthly head.

## Common financial design / budgets

Recentwindow Nov1,2023–Oct1,2026 on bothmarkets; exposure pilots use frozen momentum
and L0 baskets. Allocation pilots same baskets. New predictive/ensemble use original
matching candidates. Full and fixed50 are required controls, not new discoveries.
0/10/25bps; same self-financing actual stock shares, zero cash yield and event engine.
Daily changes are proportional, never daily reranking. Reentry uses the last monthly
basket's relative drift when completely cash, only if still members, not terminated
and quoted; otherwise blocked until monthly refresh. Held departed members may be sold,
never increased. Unanticipated terminated/missing execution fails, not skips.

Stresswindow: Dec31,2021 decision through Dec29,2023 endpoint decision, executions
Jan3,2022–Jan2,2024. Run native-index risk policies allcosts and full/simple/multi stock
rules if executable. No claim 2022 untouched. Also summarize2025decline/2026momentum
drawdown from already executed recentwindow, with peak/trough/recovery dates.
Predeclared sensitivities at10bps: D2 two-session execution delay on recent S&P L0/mom;
MA150 andMA250 variations of D2 only on2022native benchmark, not selected as new rule.

At most96new stock fits plus modest marketheads; reuse native frozen models. CPU2threads,
one market/model in memory; no heavyweight dependencies. Save each case incrementally.
Blocked cases get failure records and reconciled prefix where possible, never a
full-period metric. Baselines/cost variants/universe replications are not separate
independent algorithm searches. Explicitly count hypotheses, fits and ledgers.

## Evaluation / independent checks

Return,CAGR,vol,zero-RFSharpe,DD/recovery/duration,downside/Sortino,Calmar,95%daily
tailmean (descriptive, few tail events),worstmonth/rolling3months,beta,cost/turnover,
exposure,interventions and missed upside. Ranking IC/common five-grade NDCG and
selected-return metrics separately. Save losses avoided AND profitable periods missed
against the identical full stream; no total-return/causal/crash-prediction claims.
Plot actual wealth/DD/exposure/states. Compare dynamic policies to fixed50 and full;
lower DD alone is not learned timing. No optimized mean-exposure-matched primary
policy selected from finaltest; report observed exposure differences.

Verify raw future truncation/state isolation, fit maturity/native replay and future
label isolation, allocation bounds/cluster maps, decision-date membership and dates,
exact next-session/delay assumption, all actual cash/share/cost/event identities.
Retain failures, warnings and registration source/data hashes. Hash frozen upstream
artifacts and rerun fulltests. Update status/register and commit clean completed work.

## Sources checked before implementation

Official sklearn Huber documentation (linear robust residual loss) and AQR authors'
trend-following evidence motivate distinct simple controls; neither is evidence that
this particular universe/long-only cash rule will succeed. No claim to reproduce their
diversified futures results. Links: https://scikit-learn.org/stable/modules/linear_model.html#huber-regression
and https://www.aqr.com/-/media/AQR/Documents/Insights/Journal-Article/AQR-JPM-Fall-2017.pdf
