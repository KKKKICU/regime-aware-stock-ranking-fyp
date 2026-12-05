"""Configuration-driven exploratory lab using existing features and accounting."""
import argparse,hashlib,json,subprocess,time,re,resource
from pathlib import Path
import numpy as np
import pandas as pd
from .research import COMPACT,split_history,grade_targets,diagnostics,summarize
from .engine import simulate,EvaluationError
from .exit_replay import RUN,load_events,reconcile_events,schedules
from .lseg import Membership,attribution_from_ledger,verify_snapshot
from .allocation import trailing_covariance,minimum_variance
from .forensic import states,hashes

REPORT=Path('reports/experiments');POINTER=Path('data/processed/latest_experiment_lab.json')
FROZEN_A=Path('artifacts/exit_runs/20261014T195055331137Z');FROZEN_B=Path('artifacts/availability_runs/20261014T195257593706Z')
COSTS=[0,5,10,25]
BASE=dict(objective='rank:ndcg',n_estimators=100,learning_rate=.05,tree_method='hist',n_jobs=2,random_state=42,subsample=1.,colsample_bytree=1.,reg_alpha=0.,reg_lambda=1.,min_child_weight=1.,lambdarank_pair_method='topk',lambdarank_num_pair_per_sample=10,ndcg_exp_gain=False,max_depth=2)
GRID=[{},dict(max_depth=3),dict(n_estimators=200,learning_rate=.025),dict(min_child_weight=10,subsample=.8,colsample_bytree=.8,reg_alpha=.1,reg_lambda=5),dict(max_depth=3,subsample=.8,colsample_bytree=.8,reg_lambda=5,lambdarank_pair_method='mean',lambdarank_num_pair_per_sample=5),dict(max_depth=1,learning_rate=.1)]
STATE_FEATURES=['market_return63','market_vol63','market_drawdown253'];INTERACTIONS=['momentum_x_trend','volatility_x_highvol']
def dump(path,obj):Path(path).write_text(json.dumps(obj,indent=2,default=str))
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,default=str).encode()).hexdigest()
def get_run():return Path(json.loads(POINTER.read_text())['path'])
def matrix():
    entries=[]
    def add(market,family,name,**kw):
        c=dict(market=market,family=family,name=name,kind='score',weighting='equal',features=COMPACT,costs=COSTS,top_n=10,execution='next_session_close',rebalance='monthly',seed=42,return_convention='PriceClose plus reviewed event consideration; not certified total return',event_mode='reviewed observed terms; provisional price basis',data_id='66d5c0c2d8af723b0ad2',evaluation='exploratory inspected historical period',split='existing 60+12 purged annual tuning / quarterly refit')|kw
        c['seed']=c.get('params',{}).get('random_state',42)
        c['id']=market+'_'+family+'_'+name+'_'+digest(c)[:8];entries.append(c)
    for market in ['ndx','sp500']:
        for f in COMPACT:
            for direction in [1,-1]:add(market,'A',f+('_high' if direction==1 else '_low'),signal=f,direction=direction)
        for name in ['z_composite','mom_lowvol','mom_lowdownside','mom_lowidio','mom_lowdrawdown','mom_highbeta','multi_momentum','risk_adjusted_mom']:add(market,'B',name,signal=name)
    for i,g in enumerate(GRID):add('ndx','C',f'c{i}',**dict(kind='ml',params=BASE|g))
    add('ndx','C','c3_seed7',**dict(kind='ml',params=BASE|GRID[3]|{'random_state':7}))
    add('ndx','C','validation_selected',**dict(kind='ml',selector=True,params=BASE))
    for name,features in [('momentum',COMPACT[:3]),('risk',COMPACT[3:]),('mom_vol_down',COMPACT[:3]+['vol63','downside63']),('mom_beta_idio',COMPACT[:3]+['beta126','idio126']),('all_eight',COMPACT)]:add('ndx','D',name,**dict(kind='ml',features=features,params=BASE))
    add('ndx','E','conditional_weights',signal='conditional')
    add('ndx','E','state_features',**dict(kind='ml',features=COMPACT+STATE_FEATURES,params=BASE))
    add('ndx','E','state_interactions',**dict(kind='ml',features=COMPACT+STATE_FEATURES+INTERACTIONS,params=BASE))
    for source in ['momentum','frozen_A']:
        for weighting in ['inverse_vol','minimum_variance','buffer15','rank_gap5']:add('ndx','F',source+'_'+weighting,**dict(kind='saved_ranks',ranking_source=source,weighting=weighting))
    for name in ['benchmark','universe_matched','momentum_matched','heuristic_matched','fixed','adaptive','lambdamart','availability_B']:add('ndx','CONTROL',name,**dict(kind='control'))
    return entries

def register(new_run=False):
    if POINTER.exists() and not new_run:raise ValueError('Existing lab pointer: use phases to resume; explicitly archive pointer before registering another study')
    verify_snapshot(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2'))
    checked=0
    for root in [RUN,FROZEN_A,FROZEN_B]:
        for f,h in json.loads((root/'manifest.json').read_text())['artifacts_sha256'].items():assert hashlib.sha256((root/f).read_bytes()).hexdigest()==h;checked+=1
    out=Path('artifacts/experiment_lab')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);(out/'models').mkdir();configs=matrix();assert len(configs)==80
    frozen=hashes(list(RUN.rglob('*'))+list(FROZEN_A.rglob('*'))+list(FROZEN_B.rglob('*')));dump(out/'frozen_hashes.json',frozen)
    for c in configs:
        f=out/c['id'];f.mkdir();dump(f/'config.json',c)
    dump(out/'matrix.json',configs);dump(out/'registration.json',dict(git=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),frozen_verified=checked,plan_sha256=hashlib.sha256((REPORT/'EXPERIMENT_PLAN.md').read_bytes()).hexdigest(),registered_before_execution=True,source_hashes=hashes(list(Path('lab').glob('*.py')))))
    dump(POINTER,{'path':str(out)});update_registry(out);print(out,flush=True)

def update_registry(out):
    entries=[]
    for c in json.loads((out/'matrix.json').read_text()):
        f=out/c['id'];s=json.loads((f/'status.json').read_text()) if (f/'status.json').exists() else {'status':'REGISTERED'}
        entries.append(dict(experiment_id=c['id'],run=str(out),market=c['market'],family=c['family'],name=c['name'],status=s['status'],config=str(f/'config.json'),config_sha256=hashlib.sha256((f/'config.json').read_bytes()).hexdigest(),**{k:v for k,v in s.items() if k!='status'}))
    registry=REPORT/'EXPERIMENT_REGISTER.csv'
    current=pd.DataFrame(entries)
    if registry.exists():
        previous=pd.read_csv(registry);current=pd.concat([previous[previous.run.ne(str(out))],current],ignore_index=True)
    current.to_csv(registry,index=False)

def add_state_features(panel,prices):
    panel=panel.copy();st=pd.DataFrame([dict(decision=d,**states(prices['.NDX'],d)) for d in sorted(panel.decision.unique())]);st=st.rename(columns={'trend':'market_trend','volatility':'market_volstate','drawdown':'market_drawstate'});panel=panel.merge(st,on='decision',validate='many_to_one')
    panel['market_return63']=panel.benchmark_return_63;panel['market_vol63']=panel.benchmark_vol63;panel['market_drawdown253']=panel.benchmark_drawdown252
    panel['momentum_x_trend']=panel.groupby('decision').mom12_1.rank(pct=True)*panel.market_trend.eq('positive');panel['volatility_x_highvol']=panel.groupby('decision').vol63.rank(pct=True)*panel.market_volstate.eq('high')
    return panel

def score(g,c):
    signal=c['signal'];r=g[COMPACT].rank(pct=True,method='average')
    if signal in COMPACT:return g[signal]*c['direction']
    if signal=='z_composite':
        z=(g[COMPACT]-g[COMPACT].mean())/g[COMPACT].std().replace(0,np.nan);z=z.fillna(0);return (z[COMPACT[:3]].sum(axis=1)-z[COMPACT[3:]].sum(axis=1))/8
    pairs={'mom_lowvol':('vol63',-1),'mom_lowdownside':('downside63',-1),'mom_lowidio':('idio126',-1),'mom_lowdrawdown':('drawdown252',-1),'mom_highbeta':('beta126',1)}
    if signal in pairs:
        f,sign=pairs[signal];return (r.mom12_1+sign*r[f])/2
    if signal=='multi_momentum':return r[COMPACT[:3]].mean(axis=1)
    if signal=='risk_adjusted_mom':
        if not g.vol63.gt(0).all():raise ValueError('risk-adjusted score requires positive volatility')
        return g.mom12_1/g.vol63
    if signal=='conditional':
        w=.75 if g.market_trend.iloc[0]=='positive' else .25;return w*r.mom12_1-(1-w)*r.vol63
    raise ValueError(signal)

def measure(g,values):
    q=g.copy();q['prediction']=values;q['model']='diagnostic';d=diagnostics(q);return dict(rank_ic=float(d.rank_ic.mean()),ndcg10=float(d.ndcg10.mean()),months=len(d))

def fit_configured(out,train,features,params,cutoff):
    import xgboost as xgb
    t=train.dropna(subset=['target']).sort_values(['decision','ticker']);assert t.label_end.max()<pd.Timestamp(cutoff);assert t[features].notna().all().all()
    key=digest(dict(features=features,params=params,cutoff=str(cutoff),rows_sha256=hashlib.sha256(pd.util.hash_pandas_object(t[['decision','ticker','target']+features],index=False).values.tobytes()).hexdigest()))[:24];path=out/'models'/f'{key}.json';meta=out/'models'/f'{key}_metadata.json'
    model=xgb.XGBRanker(**params)
    if path.exists():model.load_model(path);return model,json.loads(meta.read_text())
    start=time.perf_counter();groups=t.groupby('decision',sort=True).size().to_numpy();grades=t.groupby('decision').target.transform(grade_targets).to_numpy();model.fit(t[features],grades,group=groups);model.save_model(path)
    v=model.predict(t[features]);reloaded=xgb.XGBRanker();reloaded.load_model(path);np.testing.assert_allclose(v,reloaded.predict(t[features]),rtol=0,atol=1e-7)
    info=dict(model_id=key,features=features,params=params,cutoff=str(cutoff),max_label_end=str(t.label_end.max()),groups=len(groups),rows=len(t),seconds=time.perf_counter()-start,xgboost=xgb.__version__,training=measure(t,v),model_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),peak_process_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    dump(meta,info);return model,info

def ml_predictions(out,c,panel):
    preds=[];validation=[];fits=[];selected=[];test=panel[panel.decision.dt.year.between(2024,2025)]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff=block.decision.min();train,valid,available=split_history(panel,cutoff);candidates=[BASE|g for g in GRID] if c.get('selector') else [c['params']];scores=[]
        for i,params in enumerate(candidates):
            model,info=fit_configured(out,train,c['features'],params,valid.decision.min());vm=measure(valid,model.predict(valid[c['features']]));validation.append(dict(year=int(year),candidate=i,params=json.dumps(params,sort_keys=True),train_rank_ic=info['training']['rank_ic'],train_ndcg10=info['training']['ndcg10'],validation_rank_ic=vm['rank_ic'],validation_ndcg10=vm['ndcg10'],gap=info['training']['ndcg10']-vm['ndcg10'],train_groups=info['groups'],validation_groups=valid.decision.nunique(),train_max_label=info['max_label_end'],validation_start=str(valid.decision.min()),validation_max_label=str(valid.label_end.max()),outer_cutoff=str(cutoff),seconds=info['seconds'],model_id=info['model_id']));scores.append(vm['ndcg10'])
        chosen=int(np.argmax(scores));params=candidates[chosen];selected.append(dict(year=int(year),candidate=chosen,params=params,selection='validation NDCG10 only; fixed candidate when not selector'))
        for date,g in block.groupby('decision',sort=True):
            if date==cutoff or date.month in [4,7,10]:
                mature=panel[panel.label_end.lt(date)&panel.target.notna()];model,info=fit_configured(out,mature,c['features'],params,date);fits.append(info)
            q=g.copy();q['prediction']=model.predict(g[c['features']]);q['model_id']=info['model_id'];preds.append(q)
    return pd.concat(preds,ignore_index=True),validation,fits,selected

def choose_buffer(ranked,previous,method):
    rank={r:i+1 for i,r in enumerate(ranked)};kept=[r for r in previous if r in rank]
    if method=='buffer15':kept=[r for r in kept if rank[r]<=15]
    for r in ranked:
        if r in kept:continue
        if len(kept)<10:kept.append(r)
        elif method=='rank_gap5':
            worst=max(kept,key=lambda x:rank[x])
            if rank[worst]-rank[r]>=5:kept.remove(worst);kept.append(r)
    return sorted(kept,key=rank.get)[:10]

def build_schedule(pred,base,c,prices):
    result=[];previous=[];allocation=[]
    for d in base[:-1]:
        g=pred[pred.decision.eq(d['decision'])].sort_values(['prediction','ticker'],ascending=[False,True]);assert set(g.ticker)==set(d['eligible']);ranked=g.ticker.tolist();top=choose_buffer(ranked,previous,c['weighting']) if c['weighting'] in ['buffer15','rank_gap5'] else ranked[:10];row=dict(d,top=top)
        if c['weighting']=='inverse_vol':
            v=1/g.set_index('ticker').loc[top,'vol63'];w=v/v.sum();row['variant_weights']=w.to_dict();allocation.append(dict(decision=str(d['decision']),weights=w.to_dict(),method='inverse_vol63'))
        if c['weighting']=='minimum_variance':
            cov,meta=trailing_covariance(prices,top,d['decision']);w,info=minimum_variance(cov);row['variant_weights']=dict(zip(top,w));allocation.append(dict(decision=str(d['decision']),**meta,**info,weights=row['variant_weights']))
        result.append(row);previous=top
    result.append(dict(base[-1],top=[],eligible=[]));return result,allocation

def frozen_control(c,out,prices,events):
    folder=out/c['id'];name=c['name'];root=FROZEN_B if name=='availability_B' else FROZEN_A;prefix='B' if name=='availability_B' else name;metrics=pd.read_csv(root/'metrics.csv');metrics=metrics[metrics.market.eq('ndx')];metrics=metrics if name=='availability_B' else metrics[metrics.strategy.eq(name)];checks=[]
    for bps in COSTS:
        f=root/f'ndx/{prefix}_{bps}bps_daily.csv'
        if f.exists():
            d=pd.read_csv(f,index_col=0,parse_dates=True);t=pd.read_csv(root/f'ndx/{prefix}_{bps}bps_trades.csv');ep=root/f'ndx/{prefix}_{bps}bps_events.csv';j=pd.read_csv(ep).fillna('').to_dict('records') if ep.stat().st_size>1 else [];checks.append(dict(bps=bps,**reconcile_events(prices,d,t,bps,events,j)))
    metrics.assign(experiment_id=c['id'],family='CONTROL',status='COMPLETE',source=str(root),imported_frozen=True).to_csv(folder/'metrics.csv',index=False);dump(folder/'reconciliation.json',checks)
    if len(metrics):dump(folder/'status.json',dict(status='IMPORTED_VERIFIED',complete_costs=len(metrics),source=str(root)))
    else:
        fails=[x.copy() for x in json.loads((root/'failures.json').read_text()) if x['market']=='ndx' and x.get('strategy')==name]
        schedule,key=schedules(RUN/'ndx')[name];kind='universe' if key=='eligible' else 'top'
        ints=pd.read_csv(RUN/'ndx/observed_membership_intervals.csv');membership=Membership(ints,pd.to_datetime(ints['join']).min(),prices.index[-1])
        for failure in fails:
            match=re.search(r'\d{4}-\d{2}-\d{2}',failure['error'])
            if not match:continue
            bps=failure['bps'];prefix=prices[prices.index<pd.Timestamp(match.group())];j=[];d,t=simulate(prefix,schedule,bps,kind,membership,'.NDX',events,j)
            assert abs(d.equity.iloc[-1]-failure['last_verified_equity'])<1e-9
            checks.append(dict(bps=bps,prefix=True,**reconcile_events(prices,d,t,bps,events,j)))
            d.to_csv(folder/f'prefix_{bps}bps_daily.csv');t.to_csv(folder/f'prefix_{bps}bps_trades.csv',index=False);dump(folder/f'prefix_{bps}bps_events.json',j)
            failure.update(prefix_end=str(d.index[-1]),prefix_sessions=len(d),prefix_terminal_equity=float(d.equity.iloc[-1]))
        dump(folder/'reconciliation.json',checks);dump(folder/'failures.json',fails);dump(folder/'status.json',dict(status='BLOCKED',complete_costs=0,prefixes=len(checks),source=str(root)))
    dump(folder/'manifest.json',dict(config=c,source_root=str(root),source_manifest_hash=hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest(),artifact_sha256=hashes(list(folder.glob('*')))))

def evaluate(out,c,pred,schedule,prices,membership,events):
    folder=out/c['id'];results=[];failures=[];checks=[];concentration=[];kind='variant' if c['weighting'] in ['inverse_vol','minimum_variance'] else 'top';native='.NDX' if c['market']=='ndx' else '.SPX'
    for bps in COSTS:
        j=[];start=time.perf_counter()
        try:d,t=simulate(prices,schedule,bps,kind,membership,native,events,j)
        except EvaluationError as exc:
            date=getattr(exc,'failure_date',None);match=re.search(r'\d{4}-\d{2}-\d{2}',str(exc));date=date or (match.group() if match else None);failure=dict(bps=bps,error=str(exc),date=date,last_verified_equity=getattr(exc,'last_verified_equity',None),last_marked_capital=getattr(exc,'last_marked_capital',{}),blocked_securities=getattr(exc,'blocked_securities',[]),status='BLOCKED')
            if date:
                prefix=prices[prices.index<pd.Timestamp(date)]
                if len(prefix) and prefix.index[-1]>=schedule[0]['execution']:
                    pj=[];pdaily,pt=simulate(prefix,schedule,bps,kind,membership,native,events,pj);ch=reconcile_events(prices,pdaily,pt,bps,events,pj);assert abs(pdaily.equity.iloc[-1]-failure['last_verified_equity'])<1e-9;checks.append(dict(bps=bps,prefix=True,**ch));pdaily.to_csv(folder/f'prefix_{bps}bps_daily.csv');pt.to_csv(folder/f'prefix_{bps}bps_trades.csv',index=False);dump(folder/f'prefix_{bps}bps_events.json',pj);failure.update(prefix_end=str(pdaily.index[-1]),prefix_sessions=len(pdaily),prefix_terminal_equity=float(pdaily.equity.iloc[-1]))
            failures.append(failure);continue
        benchmark,_=simulate(prices,schedule,bps,'spy',benchmark=native);ch=reconcile_events(prices,d,t,bps,events,j);checks.append(dict(bps=bps,prefix=False,**ch));di=diagnostics(pred);persistence=np.mean([len(set(x['top'])&set(y['top'])) for x,y in zip(schedule[:-2],schedule[1:-1])]);values=summarize(d,t,benchmark,bps)
        results.append(dict(experiment_id=c['id'],family=c['family'],name=c['name'],market=c['market'],status='COMPLETE',start=str(d.index[0].date()),end=str(d.index[-1].date()),coverage='PIT observed membership; provisional prices/identity',**values,rank_ic=float(di.rank_ic.mean()),ndcg10=float(di.ndcg10.mean()),average_eligible=float(pred.groupby('decision').size().mean()),average_top10_persistence=float(persistence),positive_months=int(d.net_return.groupby(d.index.to_period('M')).apply(lambda x:(1+x).prod()-1).gt(0).sum()),negative_months=int(d.net_return.groupby(d.index.to_period('M')).apply(lambda x:(1+x).prod()-1).lt(0).sum()),runtime_seconds=time.perf_counter()-start,unresolved_event_exposure=0.))
        d.to_csv(folder/f'{bps}bps_daily.csv');t.to_csv(folder/f'{bps}bps_trades.csv',index=False);dump(folder/f'{bps}bps_events.json',j)
        if bps==10:
            at,sm=attribution_from_ledger(d);at.to_csv(folder/'security_contributions.csv');v=at.drop(['COST','CASH'],errors='ignore').wealth_contribution;v=v[v>0].sort_values(ascending=False)
            for n in [1,5,10]:concentration.append(dict(top=n,names=';'.join(v.head(n).index),contribution=float(v.head(n).sum()),positive_profit_share=float(v.head(n).sum()/v.sum()),net_gain_share=float(v.head(n).sum()/sm['net_gain']) if sm['net_gain'] else None))
            d.filter(like='contrib_').fillna(0).mul(d.equity.shift(1).fillna(1),axis=0).groupby(d.index.year).sum().to_csv(folder/'yearly_contributions.csv')
    if results:
        metrics=pd.DataFrame(results);assert metrics.sort_values('bps').terminal_wealth.diff().dropna().le(1e-10).all();metrics.to_csv(folder/'metrics.csv',index=False)
    dump(folder/'failures.json',failures);dump(folder/'reconciliation.json',checks);dump(folder/'concentration.json',concentration);dump(folder/'status.json',dict(status='COMPLETE' if len(results)==4 else 'BLOCKED',complete_costs=len(results),prefixes=sum(x.get('prefix',False) for x in checks)))


def phase(family):
    out=get_run();matrix=json.loads((out/'matrix.json').read_text());prior={'B':['A'],'C':['A','B'],'D':['A','B','C'],'E':['A','B','C','D'],'F':['A','B','C','D','E']}
    for c in matrix:
        if c['family'] in prior.get(family,[]):assert (out/c['id']/'status.json').exists(),'Prior phase not completed'
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events();frozen=json.loads((out/'frozen_hashes.json').read_text());assert frozen==hashes([Path(p) for p in frozen])
    for c in [c for c in matrix if c['family']==family]:
        folder=out/c['id']
        if (folder/'status.json').exists():continue
        start=time.perf_counter();panel=pd.read_csv(RUN/c['market']/'monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end']);panel=add_state_features(panel,prices);ss=schedules(RUN/c['market']);base=ss['lambdamart'][0];cutoff=base[0]['decision'];test=panel[panel.decision.ge(cutoff)];validation=[];fits=[];selected=[]
        ints=pd.read_csv(RUN/c['market']/'observed_membership_intervals.csv');membership=Membership(ints,pd.to_datetime(ints['join']).min(),prices.index[-1])
        if c['kind']=='control':frozen_control(c,out,prices,events);update_registry(out);print(c['id'],'control verified',flush=True);continue
        if c['kind']=='ml':pred,validation,fits,selected=ml_predictions(out,c,panel)
        elif c['kind']=='saved_ranks':
            if c['ranking_source']=='frozen_A':pred=pd.read_csv(RUN/'ndx/lambdamart/predictions.csv',parse_dates=['decision','execution','label_end']);pred=pred[pred.model.eq('lambdamart')].copy()
            else:pred=test.copy();pred['prediction']=pred.mom12_1
        else:
            pred=panel.copy();pred['prediction']=np.nan
            for d,g in pred.groupby('decision'):pred.loc[g.index,'prediction']=score(g,c)
            pred['model']=c['id'];diagnostics(pred).to_csv(folder/'all_history_ranking_metrics.csv',index=False)
            for year,block in test.groupby(test.decision.dt.year):
                tr,va,av=split_history(panel,block.decision.min());v=pred[pred.decision.isin(va.decision)];q=diagnostics(v);validation.append(dict(year=int(year),validation_rank_ic=float(q.rank_ic.mean()),validation_ndcg10=float(q.ndcg10.mean()),validation_groups=va.decision.nunique(),validation_max_label=str(va.label_end.max()),outer_cutoff=str(block.decision.min())))
            pred=pred[pred.decision.ge(cutoff)].copy()
        pred['model']=c['id'];pred=pred.sort_values(['decision','prediction','ticker'],ascending=[True,False,True]);pred['rank']=pred.groupby('decision').cumcount()+1;pred.to_csv(folder/'predictions.csv.gz',index=False);diagnostics(pred).to_csv(folder/'ranking_metrics.csv',index=False)
        schedule,allocation=build_schedule(pred,base,c,prices);dump(folder/'schedule.json',schedule);dump(folder/'allocation.json',allocation);dump(folder/'fits.json',fits);dump(folder/'selected_configs.json',selected);pd.DataFrame(validation).to_csv(folder/'validation.csv',index=False)
        evaluate(out,c,pred,schedule,prices,membership,events)
        status=json.loads((folder/'status.json').read_text());dump(folder/'manifest.json',dict(config=c,git=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),data_manifest_sha256=hashlib.sha256((RUN/'manifest.json').read_bytes()).hexdigest(),event_terms_sha256=hashlib.sha256(Path('data/processed/security_exit_terms.json').read_bytes()).hexdigest(),feature_source_sha256=hashlib.sha256(Path('lab/engine.py').read_bytes()).hexdigest(),runtime_seconds=time.perf_counter()-start,artifacts_sha256=hashes(list(folder.glob('*')))))
        update_registry(out);print(c['id'],status,flush=True)
    assert frozen==hashes([Path(p) for p in frozen]);dump(out/f'phase_{family}_verified.json',dict(family=family,frozen_files_unchanged=len(frozen),completed=True));print('PHASE VERIFIED',family,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['register','A','B','C','D','E','F','CONTROL']);parser.add_argument('--new-run',action='store_true',help='Create a separate run, preserving old runs and registry rows');args=parser.parse_args();register(args.new_run) if args.action=='register' else phase(args.action)
