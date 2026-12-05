"""Finalize primary/follow-up evidence; no learning, search or price substitution."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .phase3 import OUT,P2,RUN,extra_metrics
from .phase3_review import read,monthly_returns
from .phase2_report import markdown
from .exit_replay import load_events,reconcile_events
from .operational_research import membership
from .lambdamart_paths import sha,write,seal

def followup_review(root):
    m=json.loads((root/'manifest.json').read_text());assert all(sha(root/p)==h for p,h in m['artifacts_sha256'].items())
    inputs=json.loads((root/'input_hashes.json').read_text());assert all(sha(p)==h for p,h in inputs.items())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events()
    checks=[];periods=[];actions=[];curves={};orders=0
    for file in sorted(root.glob('*/*/*/metrics.csv')):
        folder=file.parent;market,scope,name=folder.parts[-3:];members=membership(market,prices)
        base=json.loads((folder/'base_schedule.json').read_text())
        for r in base:
            for k in ('decision','execution'):r[k]=pd.Timestamp(r[k])
        for row in read(file).itertuples():
            bps=int(row.bps);d=pd.read_csv(folder/f'{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');t=read(folder/f'{bps}bps_trades.csv')
            assert d.index[0]==pd.Timestamp('2022-01-03') and d.index[-1]==pd.Timestamp('2023-01-03')
            j=json.loads((folder/f'{bps}bps_events.json').read_text());checks.append(dict(market=market,strategy=name,bps=bps,**reconcile_events(prices,d,t,bps,events,j)))
            ss=json.loads((folder/f'{bps}bps_schedule.json').read_text());by={pd.Timestamp(r['execution']):r for r in ss[:-1]}
            for trade in t.itertuples():
                r=by[trade.date];info=pd.Timestamp(r.get('information_decision',r['decision']))
                old=json.loads(trade.pre_stock_values);post=json.loads(trade.post_stock_values)
                assert {s for s,v in post.items() if v>old.get(s,0)+1e-9}<=members.members(info)
                orders+=1
            if bps==10:
                curves[(market,name)]=d;pr=monthly_returns(d,t,base);periods.extend(dict(market=market,strategy=name,**r) for r in pr)
                reduced=t.loc[t.target_weights.map(lambda s:json.loads(s).get('CASH',0)>0)]
                nonzero=t.loc[t.gross_traded_notional.gt(1e-12)]
                actions.append(dict(market=market,strategy=name,first_defensive_execution=str(reduced.date.iloc[0].date()) if len(reduced) else None,
                    nonzero_trade_dates=len(nonzero),mean_cash_fraction=float((d.cash/d.equity).mean())))
    pd.DataFrame(checks).to_csv(OUT/'followup_accounting.csv',index=False);pd.DataFrame(periods).to_csv(OUT/'followup_periods.csv',index=False);pd.DataFrame(actions).to_csv(OUT/'followup_actions.csv',index=False)
    pd.read_csv(root/'comparison.csv').to_csv(OUT/'followup_comparison.csv',index=False)
    for market in ('sp500','ndx'):
        fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True)
        for (mk,name),d in curves.items():
            if mk==market:
                axes[0].plot(d.index,d.equity,label=name.removeprefix('momentum_'))
                axes[1].plot(d.index,1-d.cash/d.equity)
        axes[0].set_title(f'{market}: 2022 momentum holding-year; zero-interest cash,10bps')
        axes[0].set_ylabel('Wealth');axes[1].set_ylabel('Equity fraction');axes[0].legend(fontsize=8,ncol=2)
        fig.tight_layout();fig.savefig(OUT/'figures'/f'{market}_followup2022.png',dpi=140);plt.close(fig)
    summary=dict(run=str(root),complete_ledgers=len(checks),actual_order_checks=orders,input_hashes_verified=len(inputs),max_wealth_error=max(r['max_wealth_error'] for r in checks),new_fits=0)
    write(OUT/'followup_verification.json',summary);return summary

def report(primary,followup):
    v=json.loads((OUT/'verification.json').read_text());assert v['run']==str(primary)
    fv=followup_review(followup)
    p=pd.read_csv(OUT/'comparison.csv');f=pd.read_csv(OUT/'followup_comparison.csv')
    combined=pd.concat([p.assign(run=str(primary)),f.assign(run=str(followup))],ignore_index=True);combined.to_csv(OUT/'all_comparisons.csv',index=False)
    rows=combined.loc[combined.bps.eq(10)].copy()
    for c in ('total','cagr','annual_vol','max_drawdown','mean_cash_fraction','expected_shortfall95'):rows[c]*=100
    cols=['market','strategy','total','cagr','annual_vol','max_drawdown','sharpe_zero_rf','mean_cash_fraction']
    selection=rows.loc[rows.scope.eq('selection'),cols]
    p2=pd.read_csv(P2/'comparison.csv');old=p2.loc[p2.bps.eq(10)&p2.strategy.isin(['P2_RIDGE','frozen_L0','momentum','multi_momentum','benchmark'])].copy()
    for c in ('total','cagr','annual_vol','max_drawdown'):old[c]*=100
    old['mean_cash_fraction']=100*(1-old.mean_equity_exposure)
    selected=pd.concat([selection,old[cols]],ignore_index=True);selected.to_csv(OUT/'selection_comparison_10bps.csv',index=False)
    new_ranks=pd.read_csv(OUT/'ranking.csv')
    old_ranks=pd.read_csv('reports/phase2/ranking.csv').rename(columns={'ndcg10':'linear_ndcg10'})
    old_ranks=old_ranks.loc[old_ranks.strategy.isin(['P2_RIDGE','frozen_L0','momentum','multi_momentum'])]
    rank_cols=['market','strategy','rank_ic','linear_ndcg10','exponential_ndcg10']
    rank_table=pd.concat([new_ranks[rank_cols],old_ranks[rank_cols]],ignore_index=True)
    rank_table.to_csv(OUT/'ranking_comparison.csv',index=False)
    risk=rows.loc[rows.scope.eq('recent'),cols];stress=rows.loc[rows.scope.eq('stress2022'),cols];transfer=rows.loc[rows.scope.eq('followup2022'),cols]
    # Earlier volatility-target controls are genuine saved matched S&P comparisons.
    prior=pd.read_csv('reports/portfolio_risk/comparison.csv');prior=prior.loc[prior.bps.isin([0,10,25])&prior.policy.eq('vol20')]
    prior.assign(source='previous_executed_PORTFOLIO_RISK_1').to_csv(OUT/'prior_volatility_controls.csv',index=False)
    stocks=rows.loc[rows.scope.eq('stress_stocks'),cols]
    registry=[]
    for r in combined.to_dict('records'):
        name=r['strategy'];family='selection' if r['scope']=='selection' else 'allocation' if r['scope']=='allocation' else 'risk/control'
        hypothesis=next((k for pattern,k in [('B1_huber','B1'),('C1_path_ridge','C1'),('C2_risk_target','C2'),('B2_gated_blend','B2'),('E1_cluster','E1'),('E2_semivariance','E2'),('trend_monthly','D1'),('trend_daily','D2'),('breadth_daily','D3'),('drawdown_daily','D4'),('agreement_daily','D5'),('learned_monthly','D6')] if pattern in name),'CONTROL')
        if r['scope']=='followup2022':hypothesis='F1/'+hypothesis
        target='continuous stock-minus-SPX next-execution return' if hypothesis in ('B1','C1') else 'relative return / max(decision vol63,.05)' if hypothesis=='C2' else 'native next-month loss probability' if 'D6' in hypothesis else 'no new prediction; saved ranks or fixed allocation/exposure'
        registry.append(dict(case_id=f"P3/{r['market']}/{r['scope']}/{name}/{int(r['bps'])}",market=r['market'],scope=r['scope'],strategy=name,
            cost_bps=r['bps'],status='COMPLETE',run=r['run'],family=family,hypothesis_id=hypothesis,features='original8; C1 adds4; market risk4; allocation trailing252',
            target=target,configuration_evidence=str(primary/'registered_plan.md'),
            validation='strict earlier label maturity; annual12month diagnostics/gates; no outer tuning',
            start=r['start'],end=r['end'],seed='42 for market logistic; deterministic stock linear/allocations',
            assumptions='Top10 monthly,next-close,PriceClose,event terms,zero-interestcash,no leverage',
            primary_plan_sha256=sha(OUT/'PLAN.md'),baseline='frozen L0/Ridge,momentum,multi,native; risk full/fixed50',
            reproduction='python -m lab.phase3 run; python -m lab.phase3_followup PRIMARY',decision='KEEP exploratory comparator; no promotion'))
    failures=json.loads((primary/'failures.json').read_text())+json.loads((followup/'failures.json').read_text())
    for r in failures:registry.append(dict(case_id=f"P3/{r['market']}/{r['scope']}/{r['strategy']}/{r['bps']}",**r,run=str(primary),decision='BLOCKED; no substituted price or complete return'))
    pd.DataFrame(registry).to_csv(OUT/'EXPERIMENT_REGISTER.csv',index=False);write(OUT/'failures.json',failures)
    from .phase2_review import block_interval
    per=pd.read_csv(OUT/'period_returns.csv');uncertainty=[]
    p2_periods=Path('reports/phase2/period_returns.csv')
    prior_repro=json.loads(Path('reports/phase2/REPRODUCIBILITY.json').read_text())
    assert sha(p2_periods)==prior_repro['report_hashes'][str(p2_periods)]
    old_periods=pd.read_csv(p2_periods)
    for (market,scope,name),g in per.groupby(['market','scope','strategy']):
        if scope not in ('selection','allocation'):continue
        selector='P2_RIDGE' if scope=='selection' and name!='B2_gated_blend' else 'frozen_L0' if 'frozen_L0' in name or scope=='selection' else 'momentum'
        reference=old_periods.loc[old_periods.market.eq(market)&old_periods.strategy.eq(selector)] if selector=='P2_RIDGE' else per.loc[per.market.eq(market)&per.scope.eq('recent')&per.strategy.eq(selector+'_full')]
        a=g.merge(reference[['decision','net_return']],on='decision',suffixes=('_candidate','_control'),validate='one_to_one')
        if len(a)==35:
            delta=a.net_return_candidate-a.net_return_control;lo,hi=block_interval(delta)
            uncertainty.append(dict(market=market,scope=scope,strategy=name,control=selector,months=35,
                mean_monthly_difference=float(delta.mean()),ci_low=float(lo),ci_high=float(hi),
                interpretation='six-month circular blocks,1000 draws,seed42; descriptive inspected history,not adjusted significance'))
    pd.DataFrame(uncertainty).to_csv(OUT/'paired_uncertainty.csv',index=False)
    gates=pd.read_csv(OUT/'gates.csv');gates.to_csv(OUT/'decision_gate_inventory.csv',index=False)
    # Descriptive selloff correlation: current PIT members, observed64close histories.
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);corr=[]
    allocation_sanity=[]
    for file in primary.glob('*/allocation/*/10bps_trades.csv'):
        market=file.parts[-4];name=file.parent.name;trades=read(file)
        base=json.loads((file.parent/'base_schedule.json').read_text());by={pd.Timestamp(r['decision']):r for r in base[:-1]}
        for trade in trades.itertuples():
            target=json.loads(trade.target_weights);names=list(target);w=np.array([target[s] for s in names])
            assert len(names)==10 and set(names)==set(by[trade.decision]['top'])
            assert w.min()>=.01-1e-9 and w.max()<=.2+1e-9 and abs(w.sum()-1)<1e-9
            history=prices.loc[:trade.decision,names].tail(253);assert len(history)==253 and history.notna().all().all()
            r=history.to_numpy()[1:]/history.to_numpy()[:-1]-1;negative=np.minimum(r,0);cov=negative.T@negative/252
            actual=float(w@cov@w);equal=float(np.full(10,.1)@cov@np.full(10,.1))
            if 'semivariance' in name:assert actual<=equal+1e-12
            allocation_sanity.append(dict(market=market,strategy=name,decision=trade.decision,
                min_weight=w.min(),max_weight=w.max(),negative_second_moment=actual,equal_negative_second_moment=equal))
    pd.DataFrame(allocation_sanity).to_csv(OUT/'allocation_sanity.csv',index=False)
    for market in ('sp500','ndx'):
        members=membership(market,prices)
        for date in pd.to_datetime(['2021-12-31','2022-06-30','2022-12-30','2026-06-30','2026-07-31']):
            names=sorted(set(members.members(date))&set(prices.columns));h=prices.loc[:date,names].tail(64);h=h.loc[:,h.notna().all()]
            rr=h.pct_change(fill_method=None).iloc[1:];c=rr.corr().to_numpy();n=len(c)
            corr.append(dict(market=market,date=date,stocks=n,mean_pairwise63=float(c[np.triu_indices(n,1)].mean()),
                interpretation='descriptive changing PIT cross-section; not a causal stress forecast'))
        table=read(primary/market/'feature_panel.csv.gz');earlier=table.loc[table.label_end.lt(pd.Timestamp('2023-10-31'))]
        earlier[[*__import__('lab.phase2',fromlist=['COMPACT']).COMPACT,'positive126','acceleration63','log_slope126','daily_mean_sd63']].corr().to_csv(OUT/f'{market}_feature_correlation.csv')
    pd.DataFrame(corr).to_csv(OUT/'stress_correlations.csv',index=False)
    for market in ('sp500','ndx'):
        fig,axes=plt.subplots(3,1,figsize=(11,9),sharex=True)
        paths=[('LambdaMART equal',primary/market/'recent/frozen_L0_full/10bps_daily.csv'),
               ('LambdaMART downside sizing',primary/market/'allocation/frozen_L0_E2_semivariance/10bps_daily.csv'),
               ('LambdaMART clusters',primary/market/'allocation/frozen_L0_E1_cluster/10bps_daily.csv'),
               ('Momentum equal',primary/market/'recent/momentum_full/10bps_daily.csv'),
               ('Native price index',P2/market/('benchmark' if market=='sp500' else 'native_benchmark')/'10bps_daily.csv')]
        for label,path in paths:
            d=pd.read_csv(path,index_col=0,parse_dates=True)
            axes[0].plot(d.index,d.equity,label=label)
            axes[1].plot(d.index,d.equity/d.equity.cummax().clip(lower=1)-1)
            axes[2].plot(d.index,d.net_return.rolling(63).std()*np.sqrt(252))
        axes[0].set_title(f'{market}: unchanged selections vs allocation,10bps PriceClose')
        axes[0].set_ylabel('Wealth');axes[1].set_ylabel('Drawdown');axes[2].set_ylabel('Observed63-session vol')
        axes[0].legend(fontsize=8,ncol=2);fig.tight_layout();fig.savefig(OUT/'figures'/f'{market}_allocation.png',dpi=140);plt.close(fig)
    model_records=[]
    for market in ('sp500','ndx'):
        for folder in (primary/market).iterdir():
            if (folder/'fits.json').exists():
                for r in json.loads((folder/'fits.json').read_text()):model_records.append(dict(market=market,component=folder.name,**r))
    stock_records=[r for r in model_records if not r['component'].startswith('market_model')]
    reused=sum(bool(r.get('reused_from')) or (primary/r['market']/r['component']/'reused.json').exists() for r in stock_records)
    write(OUT/'model_inventory.json',dict(stock_native_models=len(stock_records),market_native_models=len(model_records)-len(stock_records),reused_stock_models=reused,
        primary_hypotheses=12,followup_hypotheses=1,new_defensive_assets=0,independent_holdout=False,records=model_records))
    text='''# Phase 3 executive research report — 2026-11-08

## Executive finding

Twelve primary hypotheses and one bounded stress-transfer follow-up were executed.
Stock prediction remains difficult: none of the new predictive definitions beats the
strong momentum controls on the common recent period. The strongest new positive
finding is DOWNSIDE-SEMIVARIANCE SIZING of unchanged LambdaMART selections,not a new
ranking model. It improves the observed LambdaMART return/drawdown tradeoff in BOTH
markets. It does not similarly improve momentum and is not independently confirmed.

Broad-market risk filters do not prevent the recent momentum portfolio's worst loss.
They react to market conditions,which need not identify concentrated stock-basket
deterioration. In2022,constant lower exposure is a strong control; learned market-loss
gates do not activate and their supposed ML protection is exactly a trend fallback.
No universal winning strategy or reliable crash predictor is established.

All new evidence is exploratory LSEG PriceClose plus documented economic events,
not total returns,an investable fund comparison or independent confirmation. Existing
LambdaMART/Ridge/momentum definitions and application defaults remain unchanged.

## What ran and why

PLAN.md records12 hypotheses before outcomes: robust linear loss;four trailing path
features;decision-known-risk-normalized target;earlier-gated Ridge/Lambda ensemble;
equal-capital correlation clusters;downside semivariance allocation;monthly/daily
market trend;breadth hysteresis;market drawdown hysteresis;trend/breadth agreement;
earlier-gated market-loss logistic. FOLLOWUP_PLAN records the sole second round.
No new boosting library,deep sequence search,news API,paid data or leverage was added.
Previously completed experiments were reviewed rather than renamed and repeated.
Execution was CPU-only with BLAS/OpenMP limited to two threads on the existing8GB
Mac environment. There are96stock and28market saved fits;28stock fits were recovered
from checkpoints,not repeated. Phase3 peak process RSS was not instrumented and is
not claimed from Phase2's separate memory measurement. Installed versions and
per-stock-fit timings are preserved in registration and model_inventory.json.

## Matched stock selection,10bps

Recentwindow Nov1,2023–Oct1,2026;35monthlyholdingperiods,original PIT candidates,
Top10 equal weights,next close,costs0/10/25bps. Figures below are percent,except
Sharpe. C1 alone adds four past path features; C2 alone changes the learning target.
The linear Huber is distinct from the earlier boosted pseudo-Huber experiment.

'''+markdown(selected)+'''

Huber lowers drawdown versus ordinary Ridge in both markets but sacrifices return;
it is a useful risk/return comparator,not a return winner. Added path information
does not improve Ridge here. Normalizing the target by known volatility does not
guarantee a lower-risk portfolio; S&P C2 drawdown is37.60%. The earlier-gated blend
does not improve frozen LambdaMART's full-window return in either market. Gate
decisions and ranking metrics remain visible,including inactive fallback periods.

Ranking quality is evaluated separately in ranking.csv,with common five-grade linear
and exponential NDCG10,RankIC and observed later-best10 capture. Relevance scores and
risk-normalized outputs are not calibrated percentage-return forecasts. Existing
Phase2 Ridge remains a stronger new S&P stock-return comparator than these variants;
the original momentum controls still lead observed return. No test-period winner
was used to select new parameters.

'''+markdown(rank_table)+'''

Simple momentum leads common top-focused NDCG in both markets; Nasdaq multi-momentum
has higher broad RankIC. Among the new primary definitions,C2 improves RankIC and NDCG
relative to ordinary Ridge,but its S&P drawdown is worse and return lower. Better rank
diagnostics therefore do not establish a better economic decision or reliable risk cap.

## Unchanged rankings, different allocation

'''+markdown(rows.loc[rows.scope.eq('allocation'),cols])+'''

E2 uses the past252 uncentered negative-return second moment and the existing bounded
minimum-variance solver (1%–20%). S&P LambdaMART CAGR improves25.71%→29.59%,drawdown
33.50%→31.83%;Nasdaq40.39%→48.18%,drawdown40.78%→30.70%. Its rankings and Top10 are
unchanged. This is portfolio construction evidence,not evidence of better predictive
accuracy. Nasdaq E2 Sharpe is about1.22,close to momentum1.23 and below native index1.33.

Momentum E2 sacrifices return in both markets; clustering E1 also fails to establish
a consistent improvement. E1 allocates equal CAPITAL to three correlation groups,
with a20%stock cap; it is not risk parity. The descriptive cluster is only useful if
its downstream allocation works,and these outcomes do not show generic value.
RETAIN PROVISIONALLY E2 on frozen LambdaMART as a research comparator; no default promotion.
Paired six-month-block monthly excess intervals include zero for E2 in both markets:
approximately[-0.90,+1.41]percentage points in S&P and[-1.28,+1.62]inNasdaq. This is
descriptive uncertainty from35inspected months,not independent confirmation or an
adjusted significance test. Full comparisons against the correct unchanged controls
are in paired_uncertainty.csv. Independent raw negative-second-moment calculations
and1%–20%bounds are checked for all280allocation decisions in allocation_sanity.csv.
Concentration persists: E2 top1/5/10 securities explain21.50%/64.99%/100.57%of S&P net
gain and16.49%/65.16%/101.55%of Nasdaq netgain. Values above100% reflect offsets from
losers/costs,not weights. S&P's largest profit share increases despite lower drawdown.
Position caps therefore do not establish diversified realized profits.

![S&P allocation and rolling risk](figures/sp500_allocation.png)
![Nasdaq allocation and rolling risk](figures/ndx_allocation.png)

## Recent defensive exposure comparison

'''+markdown(risk)+'''

Full andfixed50 are controls,not discoveries. Allriskchanges use after-close
information and next-close actual share/cash/cost accounting,with daily interventions
proportional to existing holdings and no daily reranking. Cash restoration checks
membership,termination and quotes; unavailable exit values are never invented.

Every tested market-filter variant leaves momentum's recent worst drawdown unchanged
(36.75%S&P,39.17%Nasdaq). Cutting exposure at other dates loses upside without addressing
that concentrated episode. LambdaMART receives some drawdown relief with materially
lower returns. Fixed50 remains a transparent strong risk control; lower exposure is
not learned timing. Previous executed20%volatility controls are preserved separately
in prior_volatility_controls.csv: they use basket risk rather than only broad-market
state and provide a relevant existing comparator,not another newly fitted strategy.
Before the July2026 losses,the June30 observations show both native indexes ABOVE
their200-close averages,breadth60.44%S&P/59.41%Nasdaq,and native off-peak declines of
only1.45%/1.25%. The declared market thresholds therefore did not request protection.
This mechanically explains the unchanged momentum drawdown; it does not explain the
economic causes of the subsequent individual stock losses.

## 2022–23 market stress: actual supported replay

![Recent S&P momentum risk controls](figures/sp500_recent_momentum.png)

Frozen stock LambdaMART is NOT executable in2022 under its unchanged nested history.
No later model is backcast. Native indexes,observed membership/breadth,transparent
monthly momentum and the newly declared36+12month market head can be tested.
The market head has one observation permonth,not hundreds of independent stock copies.

Jan3,2022–Jan2,2024 native-index outcomes:

'''+markdown(stress)+'''

Native S&P trend protection is not robust: monthly MA200 loses18.98% with28.44%maxDD,
versus full-1.22%/25.50%DD; it misses recovery. Nasdaq monthly trend gains21.43% with
15.23%DD versus full+0.16%/35.35%DD. Breadth's better Nasdaq behavior is a descriptive
context-dependent result,not a universal crash-warning rule. Daily intervention is
not consistently better than monthly. Both learned stress gates fail earlier validation
for2021/22/23,so learned_monthly EXACTLY uses the MA200fallback,not learned protection.

Longer stock-rule context:

'''+markdown(stocks)+'''

Nasdaq simple momentum2022–23 stopsJun9,2023 on BIIB's missing close at ALL costs.
Three independently reconciled prefixes are saved; there is no full-period return,
last-price fill,stock deletion or restart after the gap. Other older SBNY/FRC/SIVB,
ESRX and identity/action limitations remain; a completed selected path does not resolve
all possible constituent histories.

## One fixed-rule follow-up on actual2022 momentum baskets

![Nasdaq native-index stress paths](figures/ndx_stress2022_native.png)

The question was transfer from native-market signals to stock decisions,not another
threshold search. Jan3,2022–Jan3,2023 is the predeclared2022monthly holding-year,
with a next-January endpoint; it is not exactly a Jan1–Dec31total-return statistic.
Both markets use identical dates,cash assumptions and unchanged policies. No new fits.

'''+markdown(transfer)+'''

S&P momentum itself gains1.69% despite the bear market; monthly/daily trend versions
lose17.75%/22.48%. The broad market's weakness does not imply selling the selected
stocks helps. Nasdaq momentum loses35.60%;fixed50 loses18.98%,monthly trend15.86%,
breadth16.93%. Breadth sits about94%cash; reduced losses cannot be credited solely
to superior prediction. Monthly trend still has23.52%DD versus fixed50's20.50%.
Learned policies again equal trend fallback. First defensive execution dates,actual
nonzero orders and cash opportunity costs are saved,not interpreted as foresight.
This calendar replay does not erase the separate incomplete2022–23 Nasdaq chain.

![S&P actual momentum2022 replay](figures/sp500_followup2022.png)
![Nasdaq actual momentum2022 replay](figures/ndx_followup2022.png)

## Diagnoses, missed upside and robustness

Momentum leads via persistent winners,market exposure,selection and lower turnover;
their causal contributions cannot be uniquely separated. Previous forensic analysis
concerns original A on its older24-period window,not automatically the later L0.
Phase2 showed different Ridge/Lambda holdings and weak prediction MSE gains. This
campaign adds evidence that loss function,extra path features and risk normalization
do not automatically fix generalization. Extra indicators remain derived from the
same prices; feature-correlation files document redundancy,not causal selection.

Market breadth and correlation snapshots in stress_correlations.csv use only members
and observed trailing prices. Constituents can change between dates; these summaries
do not establish a causal explanation or a predictive sector rotation signal. Dated
sector/fundamental/news histories are missing,so such explanations remain unavailable.
Observed mean cross-stock63-session correlation rises from0.279 to0.474 in S&P and
0.259 to0.529 in Nasdaq betweenDec2021 andJun2022. The2026June/July snapshots are
much lower. These are contemporaneous changing-universe diagnostics,not proof that
correlation could have forecast either loss before it occurred.

Opportunity_cost.csv reports losing full-investment months improved AND profitable
months missed. Annual tables include complete2024/25 and partial2023/26; drawdown
peak/trough/recovery,underwater duration,Sortino/Calmar and daily95%tailmean are in
all_comparisons.csv. Tailmeans are descriptive small-sample quantities,not reliable
tail-risk forecasts. Risk filters can miss recoveries,incur false alarms or react too
late. Signal plots show observable reactive decisions,not hindsight-labelled crises.

Delay2 and MA150/250 perturbations were specified before primary outcomes and are
saved in scopes delay/sensitivity. They are sensitivity evidence,not replacement
settings chosen from this report. Higher costs and different exposures are disclosed;
there is no final-test optimized exposure matching or claim of causal alpha.

'''+markdown(rows.loc[rows.scope.isin(['delay','sensitivity']),cols])+'''

Nasdaq native MA150/200/250 stress cumulative returns differ materially,+10.62%/+6.07%/
-7.55%; MA250 changes the sign. Two-session delay changes return and worsens drawdown
in the tested recent S&P cases. These do not justify choosing the best delay/MA after
the fact. Market stress recovery and execution assumptions matter.

## Verification and limitations

Primary verification:

'''+json.dumps(v,indent=2)+'''

Follow-up verification:

'''+json.dumps(fv,indent=2)+'''

203tests pass (191baseline+12new),including next-close cash sale/restoration,member
departure blocks,static merger-cash preservation,delay common start,past-only path/
state calculations,native model/target isolation,and algebraic cached Ridge recovery.
All96stock and28market native models replay;207primary and36followup complete ledgers,
plus3blocked prefixes,reconcile. Frozen full-control paths match at all three costs.
No price source,approved ranker,original data or prior valid artifact was changed.

Failed/interrupted attempts and corrections are described in DESIGN_CLARIFICATIONS:
duplicate result-field serialization;static-control merger cash;checkpointed fit reuse.
A slow review was interrupted and replaced with direct independent one-date raw-state
calculations; the trace remains. None of these selects a better return or hides a data
failure. All primary results were independently reviewed after fixes.
An allocation figure initially referenced the S&P benchmark folder name in Nasdaq;
the export path was corrected to native_benchmark. Its failed report trace is retained,
with no model,ledger or financial result change.

No usable untouched holdout is identified. Existing history is exploratory. PriceClose
adjustment/dividend/share-unit conventions,dated identity,missing labels and membership
transitions remain provisional. Missing labels may exclude troubled securities from
ranking diagnostics even where economic exits complete. Future publication-aware
fundamentals/news,defensive ETF histories and historical cash rates were not invented.
Legacy SPY adjusted-price files exist but are not silently joined to LSEG price-only
stocks;no matched ETF-total-return superiority claim follows.

## Integration decisions / next evidence

- Best observed recent return remains simple momentum; risk and concentration remain high.
- No new ranking model uniformly beats the existing strong controls.
- E2 LambdaMART sizing is the strongest new allocation comparator,with useful observed
  risk/return improvements in both markets; independent confirmation remains missing.
- Fixed lower exposure is a strong transparent downside control; market timing is
  instrument- and period-sensitive. No market-loss ML crash-warning skill is established.
- No best integrated strategy is declared: the best-looking allocation and exposure
  components were NOT stacked after inspecting outcomes. No app default changed.
- Preserve all negatives;do not expand parameter searches. The next strong evidence is
  frozen prospective/new reconciled outcomes,plus missing terminal/identity/return data.
  Approved LambdaMART remains central; successful comparison and honest negative results
  advance the FYP without claiming a reliable production investment system.

## Reproduce

From repository root with existing environment:

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 .venv/bin/python -m lab.phase3 run
.venv/bin/python -m lab.phase3 review PRIMARY_RUN
.venv/bin/python -m lab.phase3_followup PRIMARY_RUN
.venv/bin/python -m lab.phase3_report PRIMARY_RUN FOLLOWUP_RUN
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The runners print fresh paths. Optional existing interrupted-run argument to phase3run
reuses only verified completed models;no need to restart completed research. Review and
report never train. A writable MPLCONFIGDIR avoids harmless font-cache warnings.
Primary `'''+str(primary)+'''`;follow-up `'''+str(followup)+'''`.
Exact sources/configurations/package versions/input hashes,case register,costs,failures,
saved models/decisions,figures and commands are preserved. Official sources motivating
Huber/trend controls are linked in PLAN; they do not validate these particular outcomes.
'''
    (OUT/'RESULTS.md').write_text(text)
    (OUT/'MODEL_COMPARISON.md').write_text(('# Phase3 model and allocation comparison\n\n'+text.split('## Matched stock selection,10bps\n',1)[1].split('## Recent defensive exposure comparison',1)[0]).rstrip()+'\n')
    (OUT/'RISK_MANAGEMENT.md').write_text(('# Phase3 risk management\n\n'+text.split('## Recent defensive exposure comparison\n',1)[1].split('## 2022–23 market stress',1)[0]).rstrip()+'\n')
    (OUT/'STRESS_ANALYSIS.md').write_text(('# Phase3 stress and recovery evidence\n\n'+text.split('## 2022–23 market stress: actual supported replay\n',1)[1].split('## Verification and limitations',1)[0]).rstrip()+'\n')
    for root,verification in [(primary,v),(followup,fv)]:
        if not (root/'execution_manifest.json').exists():(root/'execution_manifest.json').write_bytes((root/'manifest.json').read_bytes())
        write(root/'review_verification.json',verification)
        failures_here=json.loads((root/'failures.json').read_text())
        seal(root,'COMPLETE_REVIEWED_WITH_BLOCKED' if failures_here else 'COMPLETE_REVIEWED',verification=verification,blocked_cost_cases=len(failures_here))
    repro=dict(primary=str(primary),followup=str(followup),parent_git='db84673',tests=203,independent_holdout=False,
        primary_verification=v,followup_verification=fv,
        manifests={str(r/'manifest.json'):sha(r/'manifest.json') for r in [primary,followup]},
        sources={str(p):sha(p) for p in [*Path('lab').glob('phase3*.py'),Path('tests/test_phase3.py')]},
        status_files={str(p):sha(p) for p in [Path('PROJECT_STATUS.md'),Path('reports/EXPERIMENT_REGISTER.md')]},
        reports={str(p):sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='REPRODUCIBILITY.json'},
        attempts={'134743649997Z':'FAILED serialization;16fits reused','134955370931Z':'INTERRUPTED control repair;12partial Ridge fits verified/reused','135314297444Z':'PRIMARY reviewed'})
    write(OUT/'REPRODUCIBILITY.json',repro)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('primary',type=Path);p.add_argument('followup',type=Path);a=p.parse_args();report(a.primary,a.followup)
