"""Twelve registered hypotheses; separate learning, allocation and defensive clocks."""
import argparse,json,subprocess,time,traceback,importlib.metadata
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.cluster import AgglomerativeClustering
from .phase2 import inputs,SP,ND,RUN
from .phase3_models import NEW,path_features,train,ensemble
from .phase3_risk import market_states,loss_head,market_predictions,plan_orders,POLICIES
from .engine import simulate,decisions,EvaluationError
from .exit_replay import load_events,reconcile_events
from .research import prediction_schedule,summarize
from .operational_research import membership
from .allocation import minimum_variance
from .lambdamart_paths import seal,sha,write,metrics

OUT=Path('reports/phase3');P2=Path('artifacts/phase2/20261108T123253044687Z');COSTS=(0,10,25)

def capped_weights(raw,cap=.2):
    raw=np.asarray(raw,float);w=np.zeros(len(raw));free=np.ones(len(raw),bool);remaining=1.
    while free.any():
        trial=raw[free]/raw[free].sum()*remaining;hit=trial>cap
        if not hit.any():w[free]=trial;break
        indices=np.where(free)[0][hit];w[indices]=cap;free[indices]=False;remaining=1-w.sum()
    assert abs(w.sum()-1)<1e-10 and w.min()>=.01-1e-10 and w.max()<=cap+1e-10
    return w

def allocated(prices,base,method):
    result=[];evidence=[]
    for row in base[:-1]:
        names=row['top'];h=prices.loc[:row['decision'],names].tail(253)
        if len(h)!=253 or h.isna().any().any():raise EvaluationError('incomplete allocation history')
        r=h.pct_change(fill_method=None).iloc[1:]
        if method=='E1_cluster':
            dist=(1-r.corr()).clip(lower=0);labels=AgglomerativeClustering(n_clusters=3,metric='precomputed',linkage='average').fit_predict(dist)
            raw=np.array([1/(3*np.sum(labels==x)) for x in labels]);w=capped_weights(raw)
            info=dict(clusters=dict(zip(names,labels.tolist())))
        else:
            neg=np.minimum(r.to_numpy(),0);cov=neg.T@neg/len(neg);w,info=minimum_variance(cov)
        result.append(dict(row,variant_weights=dict(zip(names,w.tolist()))))
        evidence.append(dict(decision=row['decision'],weights=dict(zip(names,w.tolist())),**info))
    result.append(dict(base[-1],variant_weights={'CASH':1.}));return result,evidence

def extra_metrics(daily,trades):
    r=daily.net_return;wealth=pd.concat([pd.Series([1.],index=[daily.index[0]-pd.Timedelta(days=1)]),daily.equity]);dd=wealth/wealth.cummax()-1
    tail=r.nsmallest(max(1,int(np.ceil(.05*len(r)))));down=float(np.sqrt(np.mean(np.minimum(r,0)**2))*np.sqrt(252))
    monthly=r.groupby(r.index.to_period('M')).apply(lambda x:(1+x).prod()-1)
    years=(daily.index[-1]-daily.index[0]).days/365.25;cagr=float(daily.equity.iloc[-1]**(1/years)-1)
    duration=0;longest=0
    for value in dd:
        duration=duration+1 if value<0 else 0;longest=max(longest,duration)
    trough=dd.idxmin();peak=wealth.loc[:trough].idxmax();recover=wealth.loc[trough:];recover=recover[recover>=wealth.loc[peak]]
    return dict(downside_deviation=down,sortino_zero_rf=float(r.mean()*252/down) if down else None,
        calmar=float(cagr/abs(dd.min())) if dd.min()<0 else None,expected_shortfall95=float(tail.mean()),tail_sessions=len(tail),
        worst_calendar_month=float(monthly.min()),worst_3calendar_months=float(((1+monthly).rolling(3).apply(np.prod,raw=True)-1).min()),
        longest_underwater_sessions=longest,drawdown_peak=str(peak.date()),drawdown_trough=str(trough.date()),
        recovery_date=str(recover.index[0].date()) if len(recover) else None,
        exceptional_orders=int(trades.get('reason',pd.Series(dtype=str)).eq('risk').sum()),
        mean_cash_fraction=float((daily.cash/daily.equity).mean()))

def save_case(root,market,scope,name,base,prices,members,events,kind='top',policy=None,states=None,learned=None,
              delay=1,ma=200,costs=COSTS):
    folder=root/market/scope/name;folder.mkdir(parents=True,exist_ok=False);rows=[];checks=[];failures=[]
    write(folder/'base_schedule.json',base)
    native='.SPX' if market=='sp500' else '.NDX'
    for bps in costs:
        started=time.perf_counter();schedule=base;signals=None
        try:
            if policy:
                schedule,signals,preview=plan_orders(prices,base,states,policy,bps,members,events,learned,delay,ma)
                signals.to_csv(folder/f'{bps}bps_signals.csv',index=False);kind='variant'
            write(folder/f'{bps}bps_schedule.json',schedule)
            journal=[];daily,trades=simulate(prices,schedule,bps,kind,benchmark=native,exit_events=events,exit_journal=journal)
            if policy:np.testing.assert_allclose(preview[['equity','cash']],daily[['equity','cash']],atol=1e-10,rtol=1e-10)
            check=reconcile_events(prices,daily,trades,bps,events,journal)
            bench,_=simulate(prices,base,bps,'spy',benchmark=native)
            if not daily.index.equals(bench.index):raise AssertionError('unmatched financial interval')
            if policy:
                reason={x['execution']:x['reason'] for x in schedule[:-1]};trades['reason']=trades.date.map(reason)
            rows.append(dict(market=market,scope=scope,strategy=name,status='COMPLETE',
                start=str(daily.index[0].date()),end=str(daily.index[-1].date()),**summarize(daily,trades,bench,bps),
                **extra_metrics(daily,trades),seconds=time.perf_counter()-started))
            checks.append(dict(bps=bps,**check));daily.to_csv(folder/f'{bps}bps_daily.csv');trades.to_csv(folder/f'{bps}bps_trades.csv',index=False)
            write(folder/f'{bps}bps_events.json',journal)
        except (EvaluationError,ValueError,KeyError) as exc:
            failures.append(dict(market=market,scope=scope,strategy=name,bps=bps,status='BLOCKED',error=str(exc),type=type(exc).__name__))
            (folder/f'{bps}bps_failure.txt').write_text(traceback.format_exc())
            # Recover only a real prefix ending before the actual failing session.
            import re
            found=re.search(r'\d{4}-\d{2}-\d{2}',str(exc))
            if found and (not policy or signals is not None):
                prefix=prices.loc[prices.index<pd.Timestamp(found.group())]
                try:
                    j=[];d,t=simulate(prefix,schedule,bps,kind,benchmark=native,exit_events=events,exit_journal=j)
                    if len(d):
                        checks.append(dict(bps=bps,prefix=True,**reconcile_events(prices,d,t,bps,events,j)))
                        d.to_csv(folder/f'prefix_{bps}bps_daily.csv');t.to_csv(folder/f'prefix_{bps}bps_trades.csv',index=False);write(folder/f'prefix_{bps}bps_events.json',j)
                except Exception as prefix_exc:
                    (folder/f'{bps}bps_prefix_failure.txt').write_text(str(prefix_exc))
    if rows:pd.DataFrame(rows).to_csv(folder/'metrics.csv',index=False)
    write(folder/'checks.json',checks);write(folder/'failures.json',failures)
    print('CASE',market,scope,name,'complete',len(rows),'blocked',len(failures),flush=True)
    return rows,failures

def run(reuse=None):
    root=Path('artifacts/phase3')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);print(root,flush=True)
    frozen={str(p):sha(p) for source in (P2,RUN,SP,ND) for p in source.rglob('*') if p.is_file() and p.name!='.DS_Store'}
    frozen['data/processed/security_exit_terms.json']=sha('data/processed/security_exit_terms.json')
    if reuse:
        frozen.update({str(p):sha(p) for p in Path(reuse).rglob('*') if p.is_file()})
    write(root/'frozen_hashes.json',frozen);write(root/'registration.json',dict(study='PHASE3-1',pilot_hypotheses=12,
        git_head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),plan_sha256=sha(OUT/'PLAN.md'),
        source_hashes={str(p):sha(p) for p in Path('lab').glob('phase3*.py')},costs=COSTS,
        versions={p:importlib.metadata.version(p) for p in ['numpy','pandas','scikit-learn','xgboost']},independent_holdout=False))
    (root/'registered_plan.md').write_bytes((OUT/'PLAN.md').read_bytes());rows=[];failures=[]
    for source in Path('lab').glob('phase3*.py'):(root/source.name).write_bytes(source.read_bytes())
    try:
        prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events()
        for market in ('sp500','ndx'):
            table,base,_=inputs(market);mr=root/market;mr.mkdir();members=membership(market,prices);native='.SPX' if market=='sp500' else '.NDX'
            states=market_states(prices,members,native);states.to_csv(mr/'market_states.csv')
            table=path_features(prices,table);table.to_csv(mr/'feature_panel.csv.gz',index=False)
            full=decisions(prices,start=str(members.start.date()),end=str(members.end.date()),membership=members,benchmark='.SPX')
            examples=loss_head(states,full,prices,native,mr/'market_model')
            for name in (*NEW,'B2_gated_blend'):
                previous=Path(reuse)/market/name if reuse else None
                if previous and (previous/'fits.json').exists():
                    import shutil
                    for rec in json.loads((previous/'fits.json').read_text()):
                        assert sha(rec['path'])==rec['sha256']
                        from .phase3_models import train_hash
                        from .phase2 import mature
                        assert train_hash(mature(table,rec['cutoff']),rec['features'])==rec['train_hash']
                    shutil.copytree(previous,root/market/name)
                    write(root/market/name/'reused.json',dict(source=str(previous),reason='completed fits reused after result-serialization repair'))
                    pred=pd.read_csv(previous/'predictions.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip')
                else:pred=train(root,market,name,table,base,previous) if name in NEW else ensemble(root,market,table,base,P2)
                schedule=prediction_schedule(base,pred,name)
                a,b=save_case(root,market,'selection',name,schedule,prices,members,events);rows+=a;failures+=b
            for selector in ('momentum','frozen_L0'):
                selected=json.loads((P2/market/selector/'schedule.json').read_text())
                for row in selected:
                    for key in ('decision','execution'):row[key]=pd.Timestamp(row[key])
                for allocation in ('E1_cluster','E2_semivariance'):
                    schedule,evidence=allocated(prices,selected,allocation)
                    a,b=save_case(root,market,'allocation',selector+'_'+allocation,schedule,prices,members,events,kind='variant');rows+=a;failures+=b
                    write(root/market/'allocation'/(selector+'_'+allocation)/'allocation_evidence.json',evidence)
            for scope,scheduled in [('recent',base),('stress2022',[r for r in full if pd.Timestamp('2021-12-31')<=r['decision']<=pd.Timestamp('2023-12-29')])]:
                if scope=='stress2022':
                    assert scheduled[0]['execution']==pd.Timestamp('2022-01-03') and scheduled[-1]['execution']==pd.Timestamp('2024-01-02')
                forecasts=market_predictions(examples,states,[r['decision'] for r in scheduled[:-1]],mr/('market_model_'+scope))
                selectors=('momentum','frozen_L0') if scope=='recent' else ('native',)
                for selector in selectors:
                    if selector=='native':chosen=[dict(r,top=[native],eligible=[native]) for r in scheduled]
                    else:
                        chosen=json.loads((P2/market/selector/'schedule.json').read_text())
                        for r in chosen:
                            for k in ('decision','execution'):r[k]=pd.Timestamp(r[k])
                    for policy in POLICIES:
                        a,b=save_case(root,market,scope,selector+'_'+policy,chosen,prices,members,events,policy=policy,states=states,learned=forecasts);rows+=a;failures+=b
                    if scope=='recent' and market=='sp500':
                        a,b=save_case(root,market,'delay',selector+'_trend_daily_delay2',chosen,prices,members,events,policy='trend_daily',states=states,delay=2,costs=(10,));rows+=a;failures+=b
                    if scope=='stress2022':
                        for ma in (150,250):
                            a,b=save_case(root,market,'sensitivity',f'native_MA{ma}',chosen,prices,members,events,policy='trend_daily',states=states,ma=ma,costs=(10,));rows+=a;failures+=b
                if scope=='stress2022':
                    for rule in ('momentum','multi_momentum'):
                        q=table.loc[table.decision.isin([r['decision'] for r in scheduled[:-1]])].copy();q['model']=rule
                        q['prediction']=q.mom12_1 if rule=='momentum' else q.groupby('decision')[['mom1','mom6','mom12_1']].rank(pct=True).mean(axis=1)
                        chosen=prediction_schedule(scheduled,q,rule)
                        a,b=save_case(root,market,'stress_stocks',rule,chosen,prices,members,events);rows+=a;failures+=b
            # Save incrementally at the market boundary as well as per case.
            pd.DataFrame(rows).to_csv(root/'comparison.csv',index=False);write(root/'failures.json',failures)
        assert all(sha(p)==h for p,h in frozen.items())
        seal(root,'EXECUTED_PENDING_REVIEW',complete_ledgers=len(rows),blocked_cost_cases=len(failures),frozen_files_unchanged=len(frozen))
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc());seal(root,'FAILED',error=repr(exc));raise
    return root

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['run','review']);p.add_argument('path',nargs='?');a=p.parse_args()
    if a.command=='run':run(a.path)
    else:
        from .phase3_review import review
        review(Path(a.path))
