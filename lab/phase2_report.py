"""Consolidate reviewed pilot evidence without fitting or selecting new models."""
from pathlib import Path
import argparse,json
import joblib,numpy as np,pandas as pd
from .phase2 import REPORT,COMPACT,IDS,sha,write,inputs,mature

def markdown(frame):
    def value(x):
        if pd.isna(x):return 'unavailable'
        if isinstance(x,(float,np.floating)):return f'{x:.4f}'
        return str(x).replace('|','/')
    return '\n'.join(['| '+' | '.join(frame.columns)+' |','| '+' | '.join(['---']*len(frame.columns))+' |',
                       *['| '+' | '.join(value(x) for x in row)+' |' for row in frame.itertuples(index=False,name=None)]])

def report(root):
    verification=json.loads((REPORT/'verification.json').read_text());assert verification['run']==str(root)
    m=json.loads((root/'manifest.json').read_text())
    assert all(sha(root/p)==h for p,h in m['artifacts_sha256'].items())
    comparison=pd.read_csv(REPORT/'comparison.csv');cost10=comparison.loc[comparison.bps.eq(10)].copy()
    registry=pd.read_csv(REPORT/'EXPERIMENT_REGISTER.csv')
    extra=[]
    for market in ('sp500','ndx'):
        b=comparison.loc[comparison.market.eq(market)&comparison.strategy.eq('benchmark')]
        assert len(b)==4 and b.status.eq('COMPLETE').all()
        if not (registry.market.eq(market)&registry.strategy.eq('benchmark')).any():
            extra.append(dict(experiment_id='PHASE2-PILOT-1',run=str(root),market=market,strategy='benchmark',status='COMPLETE',complete_costs=4,role='price-index control',interpretation='exploratory price index; not ETF total return'))
    if extra:pd.concat([registry,pd.DataFrame(extra)],ignore_index=True).to_csv(REPORT/'EXPERIMENT_REGISTER.csv',index=False)
    for c in ('total','cagr','annual_vol','max_drawdown'):cost10[c]*=100
    ranking=pd.read_csv(REPORT/'ranking.csv');fit_diag=pd.read_csv(REPORT/'fit_diagnostics.csv')
    forecast=pd.read_csv(REPORT/'forecast_metrics.csv');paired=pd.read_csv(REPORT/'paired_uncertainty.csv')
    concentration=pd.read_csv(REPORT/'concentration.csv');selection=pd.read_csv(REPORT/'selection_differences.csv')
    records=[];features=[];correlations=[]
    for market in ('sp500','ndx'):
        table,base,_=inputs(market);tr=mature(table,base[0]['decision'])
        corr=tr[COMPACT].corr()
        corr.to_csv(REPORT/f'{market}_earlier_feature_correlation.csv')
        for i,a in enumerate(COMPACT):
            for b in COMPACT[i+1:]:correlations.append(dict(market=market,feature_a=a,feature_b=b,correlation=corr.at[a,b]))
        for name in IDS:
            for r in json.loads((root/market/name/'fit_records.json').read_text()):
                records.append(dict(market=market,strategy=name,**r))
                d=joblib.load(r['path']);model=d['model'];v=getattr(model,'feature_importances_',None);meaning='tree_impurity_importance'
                if hasattr(model,'coef_'):
                    v=model.coef_.ravel()*(1 if name=='P2_LOGIT' else d['sd'])
                    meaning='log_odds_per_training_SD' if name=='P2_LOGIT' else 'relative_return_per_training_SD'
                if v is not None:
                    features.extend(dict(market=market,strategy=name,cutoff=r['cutoff'],kind=r['kind'],feature=f,value=float(x),meaning=meaning) for f,x in zip(COMPACT,v))
    pd.DataFrame(features).to_csv(REPORT/'feature_evidence.csv',index=False)
    resources=pd.DataFrame([dict(market=mk,strategy=n,fits=len(g),fit_seconds=sum(r['seconds'] for r in g),
        warning_fits=sum(bool(r['warnings']) for r in g),max_process_rss_MB=max(r['peak_process_rss_bytes'] for r in g)/1024**2)
        for mk in ('sp500','ndx') for n in IDS if (g:=[r for r in records if r['market']==mk and r['strategy']==n])])
    resources.to_csv(REPORT/'resources.csv',index=False)
    annual=pd.read_csv(REPORT/'annual_returns.csv')
    fm=[]
    for (market,name),g in forecast.groupby(['market','strategy']):
        if name=='P2_LOGIT':fm.append(dict(market=market,strategy=name,metric='Brier improvement vs earlier prior',value=1-g.brier.mean()/g.prior_brier.mean(),mean_auc=g.auc.mean()))
        else:fm.append(dict(market=market,strategy=name,metric='MSE improvement vs earlier mean',value=1-g.mse.mean()/g.prior_mse.mean(),mean_auc=np.nan))
    fm=pd.DataFrame(fm);fm.to_csv(REPORT/'forecast_summary.csv',index=False)
    curves=['market','strategy','total','cagr','annual_vol','max_drawdown','sharpe_zero_rf','beta','sum_gross_turnover','total_cost']
    text='''# Phase 2 bounded ML campaign — completed exploratory evidence

## Finding

Four distinct new stock learners were executed on BOTH historical universes, with
frozen LambdaMART, simple momentum, multi-momentum and native price-index controls.
No new learner beats both momentum controls by full-window return in either market.
S&P Ridge substantially improves on frozen LambdaMART's return; that does not transfer
as an improvement over LambdaMART in Nasdaq. A simple learner is informative here;
more nonlinear capacity did not provide a demonstrated advantage in this fixed pilot.

All results use matched Nov1,2023–Oct1,2026,35 completed monthly holdings, eight original
features, equalTop10,next-close execution and actual-notional costs. All supplied history
has already been inspected. These are LSEG PriceClose/event results, not total returns,
independent confirmation, live performance or proof of beating an investable index fund.

## Financial comparisons,10bps

Return, CAGR, volatility and drawdown columns are percentages. Sharpe uses zero RF.
Gross turnover is cumulative actual stock notional divided by pretrade wealth;
total_cost is in initial-capital units, not an annual fee or direct CAGR drag.

'''+markdown(cost10[curves])+'''

Simple momentum has the largest cumulative return in both markets on this window.
Multi-momentum's earlier two-year advantage is not a general dominance claim: it trails
simple momentum on both new35-period return comparisons, while its volatility/Sharpe
tradeoff differs. Both momentum controls have substantial drawdown and concentrated
profits. The price benchmarks have higher zero-RF Sharpe than any new learner.

Among NEW learners Ridge has the highest return in both markets. Among all learned
controls/candidates, Ridge leads S&P return while frozen LambdaMART leads Nasdaq.
There is no universal best portfolio: the index has much smaller risk; momentum leads
return; neither ranking quality nor return alone determines superiority. No default
is replaced and no ensemble is selected from this table.

## Ranking quality, separate from portfolio utility

'''+markdown(ranking[['market','strategy','rank_ic','ndcg10','exponential_ndcg10','selected_mean_relative_return','unknown']])+'''

NDCG uses common FIVE evaluation grades for every learner, including the frozen
ten-training-grade control. Both gains are disclosed. Top-selected return uses the
actual chosen ten before omitting unavailable outcomes; unknown outcomes never cause
replacement by the eleventh stock. Diagnostics conditional on known outcomes remain
susceptible to missing-outcome bias. Stock scores from the classifier estimate a
SPX-outperformance ordering, not a certified probability of beating NDX.

The best observed ranker depends on metric. Simple momentum leads top-focused NDCG
among this campaign; broad RankIC can favor multi-momentum. S&P Ridge's economic
improvement over LambdaMART does not coincide with a higher broad RankIC. This is
evidence against treating a single ranking metric as equivalent to portfolio wealth.

## Forecast target evidence

Positive improvement favors the learner; values are fractions,not percentages.
Monthly means give each cohort equal evaluation weight. Classification AUC is the
mean within-month AUC. These do not certify calibrated probabilities.

'''+markdown(fm)+'''

The prior comparison is the training-only weighted mean or class prevalence at the
actual quarterly fit. Validation and in-sample diagnostics are separately saved in
fit_diagnostics.csv; outer financial outcomes never select configurations. Logistic
ignores payoff size, so correct winner probabilities need not maximize profits.
Ridge/RF/MLP share a continuous target; logistic changes target and loss and cannot
isolate architecture alone.

## Generalization, momentum and complementary information

See annual_returns.csv for complete2024/25 and partial2023/26 segments, period_returns.csv
for all35 holdings, and paired_uncertainty.csv for paired six-month circular-block
bootstrap intervals (1000draws,seed42). These are descriptive, correlated, inspected
samples; no multiple-testing correction or independent statistical discovery is claimed.
There are35 market months per universe,not independent trials equal to the stock rows.

Selection overlap, rank correlations and observed model-only/control-only returns are
saved in selection_differences.csv. Distinct selections show complementarity of holdings,
not incremental investment skill. Exposure_diagnostics gives daily correlation and beta
relative to momentum; its residual mean is descriptive,not causal alpha or an executed
risk-matched portfolio. No newly optimized combination or exposure strategy was tested.

Ridge overlaps simple momentum by only1.46/10 names in S&P and4.17/10 in Nasdaq;
its daily return correlations with momentum are0.734 and0.908 respectively. Model-only
stocks have lower observed subsequent mean relative returns than momentum-only stocks
in both markets. These descriptive comparisons retain negative cases.
S&P Ridge beta toSPX is1.71 versus frozen LambdaMART1.67; volatility is37.95% versus
36.97%. Its improvement is not a pure constant-risk architecture effect. Its lower
realized drawdown and higher Sharpe are useful observations,not independently proven
protection. Nasdaq Ridge has higher volatility and slightly worse drawdown than L0.

Ridge-minus-momentum mean monthly return differences are-1.20percentage points in S&P
and-0.99 in Nasdaq. Six-month block intervals are approximately[-3.51,+0.79] and
[-2.42,+0.66]percentage points. Both include zero; this small sample cannot resolve a
precise expected-return difference or demonstrate incremental skill.

## Calendar variation and concentration

2023 coversNov–Dec and2026 endsOct1; partial years are NOT annualized here.

'''+markdown(annual.loc[annual.strategy.isin(['P2_RIDGE','frozen_L0','momentum','multi_momentum'])])+'''

Ridge's complete2024 return is+7.96% in S&P versus L0-16.70%,but Nasdaq Ridge loses9.90%
while L0 gains2.69%. The benefit does not transfer uniformly across universes or years.
Strong2026 segments lift most full-period returns; no stable annual rate follows.

'''+markdown(concentration.loc[concentration.top.eq(5),['market','strategy','positive_profit_share','net_gain_share','names']])+'''

S&P Ridge top1/5/10 explain15.05%/53.66%/84.32% of net gain; Nasdaq23.32%/69.50%/99.26%.
Those profits remain concentrated. Full top1/5/10 tables include all strategies.

Top1/5/10 contributions, positive-profit and net-gain denominators are separate in
concentration.csv. Net-gain shares above100% mean losses/costs offset winners; they are
not portfolio weights. Calendar and contributor tables should accompany any headline
return. Current evidence does not justify claiming stable complementary alpha.

## Feature and family assessment

Earlier-only feature correlation matrices and feature_evidence.csv show redundancy and
fitted use of the same eight inputs. Linear values are effects per training input SD
(return units or log odds); forest values are impurity importances, not causal effects.
MLP has no fabricated SHAP/feature-importance explanation; its native weights, loss
curves and analytical forward replay are preserved.

Existing ElasticNet,ExtraTrees,boosted regression,pairwise ranking,state features,
clustering,relative representations and allocation experiments were reviewed rather
than renamed and repeated. Earlier EN results are not spliced into this35-period table.
Six-candidates results provide a matched Nasdaq ExtraTrees/robust-boosting comparator;
different settings do not support a causal family-wide ranking. Existing full_timeline
and sp500_transfer reports retain all original models and outcomes.

The small MLP is one fixed100epoch experiment. Every MLP fit reaches the budget with a
convergence warning; it is executable but not proven converged or a rejection of neural
networks generally. It was not retuned. Forest nonlinearity also fails to improve on
Ridge here; more capacity is not evidence of more useful information.

RandomForest mean in-sample versus earlier-validation RankIC is0.096/0.006 in S&P and
0.150/0.034 in Nasdaq; outer RankIC is approximately0.001/-0.001. This is consistent
with weak generalization,although periods differ and no causal diagnosis follows from
the gap alone. S&P MLP training/validation RankIC0.061/-0.027 similarly warns against
inferring useful learning from training performance. Ridge's outer MSE advantage over
its earlier mean is only0.16% S&P/0.04% Nasdaq; logistic monthly AUC is0.515/0.505.
Strong price-path compounding coexists with weak forecast accuracy. Feature diversity,
noise and target-to-portfolio mismatch remain plausible bottlenecks; this campaign
cannot uniquely identify their causal shares.

## Resources and executed model inventory

'''+markdown(resources)+'''

There are four new definitions,eight market/learner cases and128 temporal fitted models,
not128 independently searched strategies. Peak RSS is cumulative process maximum on
macOS,not incremental model memory. No packages,GPU,news API or new source substituted.

## Verification and repair record

'''+json.dumps(verification,indent=2)+'''

The full suite passes191tests (185baseline+sixnew). All new models reload; training
hashes, weighted scalers and label boundaries replay. Independent Ridge equations,
logistic dot products,ordered forest averaging and MLP forward passes reproduce native
scores. Actual Top10/member/equal-weight selections and all complete share/cash/event/
cost ledgers reconcile. Frozen LambdaMART,momentum and benchmark paths match prior
artifacts at every cost. All earlier research files checked by the run remain unchanged.

First review failed an overly strict bitwise native-forest prediction comparison:
parallel tree summation varied by at most2.78e-17 on repeated identical input. The
review now checks EXACT transformed-input equality and EXACT ordered analytical
prediction equality under target pollution,alongside tight native replay tolerance.
The failed trace is retained as review_attempt1_float_order.log. No model,score,
portfolio result or trading assumption was changed or retrained for this repair.
The second review incorrectly expected only one benchmark ledger record; the engine
records35 scheduled dates with zero later notionals. Corrected that review assumption
and explicitly verified all later benchmark notionals are zero. Trace preserved as
review_attempt2_benchmark_records.log. No economic repair was required.

## Limitations, decisions and supported follow-up

KEEP all four as useful exploratory comparators; no promotion. Ridge is the strongest
new return comparator and deserves frozen tracking,not a historical parameter search.
No candidate establishes durable superiority over both momentum controls. Independent
confirmation is missing. Existing identity,dividend,share-unit,membership gaps and
nonrandom unavailable labels remain; a completed selected path does not resolve older
SBNY/FRC/SIVB/AZN/ESRX cases or certify every newly selected price externally.

No StageD follow-up model is launched: this pilot supports simpler conditional mapping
as a comparator and exposes instability across markets,not a specific new configuration
whose independent benefit can presently be tested. New reconciled completed outcomes
for these frozen definitions are the strongest next evidence. Additional release-aware
features or a different portfolio-risk objective would be separately registered research,
not an automatic response to weaker returns. Approved LambdaMART remains central.

## Reproduction

From the repository root, with the existing environment and supplied files:

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 .venv/bin/python -m lab.phase2 run
.venv/bin/python -m lab.phase2 review RUN_PATH
.venv/bin/python -m lab.phase2_report RUN_PATH
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

Use the runner's printed new path for a new execution. Completed checkpoint: `'''+str(root)+'''`.
Review/report do not train models. MPLCONFIGDIR may be set to a writable temporary
directory if macOS font-cache warnings occur. Registration precedes fitting and records
configurations,plan/source hashes,parent commit and installed versions. Final review,
report/source hashes and logs are indexed by REPRODUCIBILITY.json.

Official API references and the reasons for candidate deferrals are in RESEARCH_ASSESSMENT.md.
The documentation supports implementation choices; it is not empirical performance evidence.
'''
    (REPORT/'RESULTS.md').write_text(text)
    # Preserve initial execution status before publishing the reviewed status.
    if not (root/'execution_manifest.json').exists():
        (root/'execution_manifest.json').write_text((root/'manifest.json').read_text())
    write(root/'review_verification.json',verification)
    from .lambdamart_paths import seal
    failures=json.loads((root/'failures.json').read_text())
    seal(root,'COMPLETE_REVIEWED' if not failures else 'COMPLETE_REVIEWED_WITH_BLOCKED',verification=verification,failed_cost_cases=len(failures))
    repro=dict(run=str(root),registration=json.loads((root/'registration.json').read_text()),verification=verification,
        dataset=json.loads(Path('data/lseg/latest_price_study.json').read_text()),
        reviewed_manifest_sha256=sha(root/'manifest.json'),
        sources={str(p):sha(p) for p in [Path('lab/phase2.py'),Path('lab/phase2_review.py'),Path(__file__),Path('tests/test_phase2.py')]},
        report_hashes={str(p):sha(p) for p in REPORT.rglob('*') if p.is_file() and p.name!='REPRODUCIBILITY.json'},
        failed_reviews=['review_attempt1_float_order.log','review_attempt2_benchmark_records.log'],model_definitions_changed_after_fitting=False,
        tests='191 passed; tests.log',status='EXECUTED_AND_REVIEWED_EXPLORATORY')
    write(REPORT/'REPRODUCIBILITY.json',repro)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);report(p.parse_args().run)
