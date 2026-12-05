"""Separate B predictor-availability experiment; frozen A definitions untouched."""
import json,subprocess,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from .engine import feature_frame,simulate,EvaluationError
from .research import COMPACT,split_history,grade_targets,diagnostics,summarize
from .exit_replay import RUN,load_events,reconcile_events
from .lseg import Membership,attribution_from_ledger

COUNTS={'mom12_1':253,'mom6':127,'mom1':22,'vol63':64,'downside63':64,'drawdown252':253,'beta126':127,'idio126':127}
INDICATORS=['has_'+f for f in COMPACT]+['available_history_days','days_since_first_price']

def partial_features(p,date,names,benchmark='.SPX'):
    hist=p.loc[:date];x=hist.reindex(columns=names);valid=np.isfinite(x)&x.gt(0);x=x.where(valid)
    out=pd.DataFrame(index=pd.Index(names,name='ticker'));out['available_history_days']=valid.sum()
    first={s:hist.index[np.flatnonzero(valid[s])[0]] if valid[s].any() else pd.NaT for s in names}
    out['first_price_date']=pd.Series(first);out['days_since_first_price']=[(pd.Timestamp(date)-first[s]).days if pd.notna(first[s]) else np.nan for s in names]
    r=x.pct_change(fill_method=None);m=hist[benchmark];mr=m.pct_change(fill_method=None)
    for f,n in COUNTS.items():
        out['history_count_'+f]=valid.tail(n).sum();ok=out['history_count_'+f].eq(n)&(len(x)>=n)
        if f in ['beta126','idio126']:ok &= len(m)>=n and bool(np.isfinite(m.tail(n)).all() and m.tail(n).gt(0).all())
        if len(x)<n:out[f]=np.nan;continue
        if f=='mom12_1':value=x.iloc[-22]/x.iloc[-253]-1
        elif f in ['mom6','mom1']:value=x.iloc[-1]/x.iloc[-n]-1
        elif f=='vol63':value=r.tail(63).std()*np.sqrt(252)
        elif f=='downside63':value=np.sqrt(np.minimum(r.tail(63),0).pow(2).mean())*np.sqrt(252)
        elif f=='drawdown252':value=-(x.tail(253)/x.tail(253).cummax()-1).min()
        else:
            rr=r.tail(126);mm=mr.tail(126);v=mm.var()
            beta=rr.sub(rr.mean()).mul(mm-mm.mean(),axis=0).sum()/(125*v) if v>1e-20 else pd.Series(np.nan,index=names)
            value=beta if f=='beta126' else rr.sub(rr.mean()).sub(pd.DataFrame(np.outer(mm-mm.mean(),beta),index=rr.index,columns=rr.columns)).std()*np.sqrt(252)
        out[f]=value.where(ok)
    # A's exact implementation is authoritative for complete cases.
    exact=feature_frame(p,date,benchmark,names)
    if not exact.empty:
        np.testing.assert_allclose(out.loc[exact.index,COMPACT],exact[COMPACT],rtol=1e-10,atol=1e-10)
        out.loc[exact.index,COMPACT]=exact[COMPACT]
    out['rankable_A']=out.index.isin(exact.index)
    out['price_available']=valid.iloc[-1]
    out['rankable_B']=out.price_available & out.mom1.notna()
    for f in COMPACT:out['has_'+f]=out[f].notna().astype(int)
    return out

def build_panel(p,folder,out):
    base=json.loads((folder/'schedule.json').read_text());intervals=pd.read_csv(folder/'observed_membership_intervals.csv',parse_dates=['join','leave'])
    table=[];coverage=[]
    for d,nxt in zip(base,base[1:]):
        date=pd.Timestamp(d['decision']);start,end=pd.Timestamp(d['execution']),pd.Timestamp(nxt['execution'])
        spells=intervals[(intervals['join']<=date)&(intervals.leave.isna()|(date<intervals.leave))].set_index('ric');assert spells.index.is_unique
        f=partial_features(p,date,list(spells.index));f['index_membership_start']=spells['join'];f['index_membership_end']=spells.leave
        f['decision']=date;f['execution']=start;f['label_end']=end
        period=p.loc[start:end].reindex(columns=f.index);good=np.isfinite(period).all()&period.gt(0).all()
        b=p.loc[start:end,'.SPX'];assert b.notna().all()
        f['target']=(period.iloc[-1]/period.iloc[0]-1-(b.iloc[-1]/b.iloc[0]-1)).where(good)
        f['short_observed_history']=f.available_history_days.lt(253);f['history_cause']='unverified: first provider price is not IPO/listing evidence'
        coverage.append(dict(decision=date,members=len(f),any_history=int(f.available_history_days.gt(0).sum()),current_price=int(f.price_available.sum()),**{f'at_least_{n}_observations':int(f.available_history_days.ge(n).sum()) for n in [21,63,126,252,253]},complete_eight=int(f[COMPACT].notna().all(axis=1).sum()),rankable_A=int(f.rankable_A.sum()),rankable_B=int(f.rankable_B.sum()),short_observed_history=int(f.short_observed_history.sum()),confirmed_true_newcomers=None))
        table.append(f.reset_index())
    panel=pd.concat(table,ignore_index=True);panel.to_csv(out/'availability_panel.csv.gz',index=False);pd.DataFrame(coverage).to_csv(out/'coverage.csv',index=False)
    old=pd.read_csv(folder/'monthly_feature_panel.csv.gz',parse_dates=['decision'])
    a=panel[panel.rankable_A].set_index(['decision','ticker']).sort_index();o=old.set_index(['decision','ticker']).sort_index()
    assert a.index.equals(o.index);np.testing.assert_allclose(a[COMPACT],o[COMPACT],rtol=1e-12,atol=1e-12)
    np.testing.assert_allclose(a.target,o.target,rtol=1e-12,atol=1e-12,equal_nan=True)
    return panel,base

def fit(table,features,params,cutoff):
    import xgboost as xgb
    assert table.label_end.max()<pd.Timestamp(cutoff)
    t=table.sort_values(['decision','ticker']);groups=t.groupby('decision',sort=True).size().to_numpy()
    grades=t.groupby('decision').target.transform(grade_targets).to_numpy()
    model=xgb.XGBRanker(objective='rank:ndcg',n_estimators=100,learning_rate=.05,tree_method='hist',n_jobs=2,random_state=42,subsample=1.,colsample_bytree=1.,reg_lambda=1.,min_child_weight=1.,lambdarank_pair_method='topk',lambdarank_num_pair_per_sample=10,ndcg_exp_gain=False,**params)
    model.fit(t[features],grades,group=groups)
    return model

def run():
    import xgboost as xgb
    assert Path('data/processed/latest_exit_replay.json').exists(),'Record A replay before B'
    out=Path('artifacts/availability_runs')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    p=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);terms,events=load_events();allmetrics=[];failures=[];checks=[];validation=[];concentration=[]
    for market in ['sp500','ndx']:
        f=out/market;f.mkdir();panel,base=build_panel(p,RUN/market,f)
        table=panel[panel.rankable_B].copy();cfg=json.loads((RUN/market/'configuration.json').read_text());test=table[table.decision.dt.year.between(cfg['test_start_year'],2025)]
        saved=json.loads((RUN/market/'lambdamart/fits.json').read_text());depths={pd.Timestamp(x['cutoff']).year:x['params']['max_depth'] for x in saved};preds=[];fits=[]
        for year,block in test.groupby(test.decision.dt.year):
            cutoff=block.decision.min();train,valid,available=split_history(table,cutoff);params={'max_depth':depths[year]}
            # All validation uses only labels before this outer cutoff. No test-driven mode choice.
            for mode,features in [('complete_case',COMPACT),('native_missing',COMPACT),('native_missing_availability',COMPACT+INDICATORS)]:
                tr=train[train.rankable_A] if mode=='complete_case' else train
                va=valid[valid.rankable_A] if mode=='complete_case' else valid
                model=fit(tr,features,params,valid.decision.min());v=va.copy();v['prediction']=model.predict(v[features]);v['model']=mode;di=diagnostics(v)
                validation.append(dict(market=market,year=int(year),mode=mode,rows=len(va),train_max_label=str(tr.label_end.max()),validation_first=str(valid.decision.min()),outer_cutoff=str(cutoff),rank_ic=float(di.rank_ic.mean()),ndcg10=float(di.ndcg10.mean()),note='descriptive earlier-validation comparison; primary B fixed in advance; complete-case uses smaller groups'))
            for date,g in block.groupby('decision',sort=True):
                if date==cutoff or date.month in [4,7,10]:
                    matured=table[(table.label_end<date)&table.target.notna()];model=fit(matured,COMPACT+INDICATORS,params,date);mid=f'B_{year}_{date.month:02d}';model.save_model(f/(mid+'.json'))
                    dump=model.get_booster().get_dump(dump_format='json');(f/(mid+'_trees.json')).write_text(json.dumps([json.loads(x) for x in dump]))
                    fits.append(dict(model_id=mid,cutoff=str(date),max_label_end=str(matured.label_end.max()),depth=depths[year],features=COMPACT+INDICATORS,group_count=matured.decision.nunique()))
                g=g.copy();g['prediction']=model.predict(g[COMPACT+INDICATORS]);g['model']='availability';g['model_id']=mid;g=g.sort_values(['prediction','ticker'],ascending=[False,True]);g['rank']=np.arange(1,len(g)+1);g['selected']=g['rank']<=10;preds.append(g)
            print(market,year,'B fitted',flush=True)
        predictions=pd.concat(preds,ignore_index=True);predictions.to_csv(f/'predictions.csv.gz',index=False);diagnostics(predictions).to_csv(f/'ranking_diagnostics.csv',index=False);(f/'fits.json').write_text(json.dumps(fits,indent=2))
        schedule=[]
        for date,g in predictions.groupby('decision',sort=True):
            d=next(x for x in base if pd.Timestamp(x['decision'])==date);schedule.append(dict(decision=date,execution=pd.Timestamp(d['execution']),top=g.sort_values('rank').ticker.head(10).tolist(),eligible=g.ticker.tolist()))
        last=base[-1];schedule.append(dict(decision=pd.Timestamp(last['decision']),execution=pd.Timestamp(last['execution']),top=[],eligible=[]))
        (f/'schedule.json').write_text(json.dumps(schedule,indent=2,default=str))
        # Source membership is also enforced at portfolio entry, independent of feature lookback.
        ints=pd.read_csv(RUN/market/'observed_membership_intervals.csv');membership=Membership(ints,p.index[0],p.index[-1])
        for bps in [0,5,10,25]:
            j=[]
            try:d,t=simulate(p,schedule,bps,membership=membership,benchmark='.SPX',exit_events=events,exit_journal=j)
            except EvaluationError as exc:failures.append(dict(market=market,bps=bps,error=str(exc),last_verified_equity=getattr(exc,'last_verified_equity',None),last_marked_capital=getattr(exc,'last_marked_capital',{})));continue
            bench,_=simulate(p,schedule,bps,'spy',benchmark='.SPX' if market=='sp500' else '.NDX');check=reconcile_events(p,d,t,bps,events,j);checks.append(dict(market=market,bps=bps,**check));allmetrics.append(dict(market=market,**summarize(d,t,bench,bps)))
            d.to_csv(f/f'B_{bps}bps_daily.csv');t.to_csv(f/f'B_{bps}bps_trades.csv',index=False);pd.DataFrame(j).to_csv(f/f'B_{bps}bps_events.csv',index=False)
            if bps==10:
                attr,sm=attribution_from_ledger(d);attr.to_csv(f/'B_10bps_attribution.csv');v=attr.drop(index=['CASH','COST'],errors='ignore').wealth_contribution;v=v[v>0].sort_values(ascending=False)
                for n in [1,5,10]:concentration.append(dict(market=market,top=n,positive_profit_share=float(v.head(n).sum()/v.sum()),net_gain_share=float(v.head(n).sum()/sm['net_gain'])))
        first=panel.groupby('ticker').first()[['decision','available_history_days','history_cause']].rename(columns={'decision':'first_membership_observed_decision','available_history_days':'history_at_first_membership'})
        for key in ['A','B']:first['first_rankable_'+key]=panel[panel['rankable_'+key]].groupby('ticker').decision.min()
        selected=predictions[predictions.selected].sort_values('decision').groupby('ticker').first();first['first_B_selected']=selected.decision;first['future_excess_return_after_first_selection']=selected.target
        first.to_csv(f/'newcomer_tracking.csv');predictions.groupby('decision').apply(lambda g:pd.Series({'selected_short_history':int((g.selected&g.short_observed_history).sum()),'selected':int(g.selected.sum())})).to_csv(f/'selected_coverage.csv')
    pd.DataFrame(allmetrics).to_csv(out/'metrics.csv',index=False);pd.DataFrame(validation).to_csv(out/'validation_modes.csv',index=False);pd.DataFrame(concentration).to_csv(out/'concentration.csv',index=False)
    for name,obj in [('failures.json',failures),('reconciliation.json',checks)]: (out/name).write_text(json.dumps(obj,indent=2))
    manifest=dict(experiment='B_AVAILABILITY_AWARE_LAMBDAMART',git=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),frozen_run=str(RUN),xgboost=xgb.__version__,seed=42,features=COMPACT+INDICATORS,model_config='same A settings; annual depth reused from saved A; no new test selection',return_convention='LSEG PriceClose; no dividends; adjustment basis provisional',event_mode='same reviewed observed events as A',availability_mode='native NaN + explicit availability; current member and full mom1 window',costs=[0,5,10,25],artifacts_sha256={str(z.relative_to(out)):hashlib.sha256(z.read_bytes()).hexdigest() for z in out.rglob('*') if z.is_file()})
    manifest['inputs_sha256']={str(z):hashlib.sha256(z.read_bytes()).hexdigest() for z in [RUN/'manifest.json',Path('data/processed/security_exit_terms.json'),Path('reports/robustness/availability_design.md'),Path(__file__)]}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));Path('data/processed/latest_availability_run.json').write_text(json.dumps({'path':str(out)},indent=2));print(out)

if __name__=='__main__':run()
