"""Reproducible research runs; no downloads, no overwrites, no performance-based promotion."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, platform, subprocess, sys, traceback, warnings
import importlib.metadata
import numpy as np
import pandas as pd
from .data import ROOT, load, current, sessions, normalize, _digest
from .engine import decisions, ranking, simulate, metrics, monthly_labels, check_calendar
from .portfolio import downside

COMPACT=['mom12_1','mom6','mom1','vol63','downside63','drawdown252','beta126','idio126']
COSTS=[0,5,10,25]

def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,default=str,allow_nan=False))

def source_hash():
    paths=sorted([*ROOT.glob('*.py'),*ROOT.glob('lab/*.py'),*ROOT.glob('tests/*.py'),*ROOT.glob('config/*')])
    return hashlib.sha256(''.join(str(p.relative_to(ROOT))+':'+_digest(p) for p in paths).encode()).hexdigest()

def new_run(stage):
    path=ROOT/'artifacts'/'runs'/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'_'+stage)
    path.mkdir(parents=True,exist_ok=False)
    p,m=load()
    meta=dict(stage=stage,status='RUNNING',timestamp_utc=datetime.now(timezone.utc).isoformat(),
        command=' '.join(sys.argv),source_sha256=source_hash(),git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        snapshot_id=m['snapshot_id'],processed_sha256=m['processed_sha256'],raw_sha256=m['raw_sha256'],
        python=platform.python_version(),packages={d.metadata['Name']:d.version for d in importlib.metadata.distributions()},
        seed=42,limitations=['Fixed retrospectively selected sample, not PIT S&P 500','Previously inspected history; no untouched holdout claim',
        'Yahoo total-return-unit convention, no added dividends; corporate identities and exit completeness not independently certified'],
        configuration=dict(top=10,cost_bps=COSTS,initial_wealth=1,execution='next XNYS session close',cash_return=0,final_liquidation=False,
        turnover='gross actual stock notional / pre wealth; half-L1 separately stock-only and cash-inclusive'))
    write_json(path/'manifest.json',meta)
    return path,p,m,meta

def audit(p,m,out):
    check_calendar(p)
    snapshots=[]
    for d in sorted((ROOT/'data'/'snapshots').iterdir()):
        if not (d/'manifest.json').exists():continue
        mm=json.loads((d/'manifest.json').read_text())
        raw_hash=hashlib.sha256(''.join(f'{f.name}:{_digest(f)}' for f in sorted((d/'raw').iterdir())).encode()).hexdigest()
        assert raw_hash==mm['raw_sha256']
        assert _digest(d/'processed'/'adjusted_close.csv')==mm['processed_sha256']
        snapshots.append(dict(id=d.name,raw_sha256=raw_hash,processed_sha256=mm['processed_sha256']))
    rows=[];events=[];extremes=[]
    for s in p:
        raw=pd.read_csv(current()/'raw'/f'{s}.csv',index_col=0,parse_dates=True)
        normalize(raw,p.index[-1])
        np.testing.assert_allclose(raw['Adj Close'],p[s].reindex(raw.index),rtol=0,atol=1e-10)
        interior=int(p.loc[p[s].first_valid_index():,s].isna().sum());assert interior==0
        factor=raw['Adj Close']/raw.Close
        error=(factor/factor.shift(1)-1/(1-raw.Dividends/raw.Close.shift(1))).abs()
        assert error.max()<1e-4,(s,error.max())
        for date,row in raw[(raw.Dividends!=0)|(raw['Stock Splits']!=0)].iterrows():
            events.append(dict(ticker=s,date=date,dividend=row.Dividends,split=row['Stock Splits'],factor_error=error.loc[date]))
        r=p[s].pct_change(fill_method=None)
        for date,value in r[r.abs()>.25].items():
            extremes.append(dict(ticker=s,date=date,adjusted_return=value,close_return=raw.Close.pct_change(fill_method=None).loc[date],
                                 factor_error=error.loc[date],action=raw.loc[date,'Stock Splits']))
        rows.append(dict(ticker=s,first=raw.index[0],last=raw.index[-1],rows=len(raw),leading_missing=p[s].isna().sum(),
                         interior_missing=interior,max_factor_error=error.max(),splits=int((raw['Stock Splits']!=0).sum()),dividends=int((raw.Dividends!=0).sum())))
    pd.DataFrame(rows).to_csv(out/'data_audit.csv',index=False)
    pd.DataFrame(events).to_csv(out/'corporate_actions.csv',index=False)
    pd.DataFrame(extremes).to_csv(out/'extreme_returns.csv',index=False)
    legacy=[]
    schedule=decisions(p,start='2011-01-01',end='2026-01-31')
    for kind in ['top','universe','spy']:
        daily,trades=simulate(p,schedule,10,kind)
        saved=pd.read_csv(ROOT/'artifacts'/m['snapshot_id']/f'{kind}_10bps_daily.csv',index_col=0,parse_dates=True)
        np.testing.assert_allclose(daily.equity,saved.equity,rtol=1e-10,atol=1e-10)
        check=reconcile(p,daily,trades,10)
        old=json.loads((ROOT/'artifacts'/m['snapshot_id']/'evaluation.json').read_text())['costs'][f'{kind}_10bps']
        legacy.append(dict(kind=kind,terminal_wealth=float(daily.equity.iloc[-1]),old_vol=old['annual_vol'],corrected_vol=metrics(daily)['annual_vol'],**check))
    return dict(snapshots=snapshots,rows=len(p),securities=len(p.columns),first=str(p.index[0]),last=str(p.index[-1]),
        extreme_count=len(extremes),action_events=len(events),legacy_reconciliation=legacy,
        status='PASS for internal accounting and provider-consistent exploratory sample; not independent corporate-action certification',
        decision='KEEP — required infrastructure')

def reconcile(p,daily,trades,bps):
    """Independently reconstruct units and wealth from persisted trade values and prices."""
    units={};cash=1.;previous=1.;maxerr=0.;maxtrade=0.;maxcost=0.
    by_date=trades.set_index('date')
    for date,row in daily.iterrows():
        wealth=cash+sum(u*p.at[date,s] for s,u in units.items())
        if date in by_date.index:
            t=by_date.loc[date];old=json.loads(t.pre_stock_values);new=json.loads(t.post_stock_values)
            actual={s:u*p.at[date,s] for s,u in units.items()}
            assert set(old)==set(actual)
            if old:np.testing.assert_allclose(list(old.values()),[actual[s] for s in old],rtol=1e-10,atol=1e-10)
            notional=sum(abs(new.get(s,0)-old.get(s,0)) for s in set(old)|set(new))
            maxtrade=max(maxtrade,abs(notional-t.gross_traded_notional))
            maxcost=max(maxcost,abs(notional*bps/10000-t.cost))
            assert abs(wealth-t.pre_equity)<1e-9
            post_cash=float(t.get('post_cash',0.))
            assert abs(sum(new.values())+post_cash+t.cost-wealth)<1e-9
            assert abs(cash+sum(old.get(s,0)-new.get(s,0) for s in set(old)|set(new))-t.cost-post_cash)<1e-9
            cash=post_cash;units={s:v/p.at[date,s] for s,v in new.items()};wealth=cash+sum(new.values())
        maxerr=max(maxerr,abs(wealth-row.equity))
        assert abs(row.net_return-(wealth/previous-1))<1e-10
        previous=wealth
    assert max(maxerr,maxtrade,maxcost)<1e-9
    assert abs((1+daily.net_return).prod()-daily.equity.iloc[-1])<1e-9
    return dict(max_wealth_error=maxerr,max_notional_error=maxtrade,max_cost_error=maxcost)

def summarize(daily,trades,benchmark,bps):
    r=daily.net_return;b=benchmark.net_return
    assert r.index.equals(b.index)
    excess=r-b;sd=r.std();te=excess.std();var=b.var()
    result=metrics(daily)|dict(terminal_wealth=float(daily.equity.iloc[-1]),excess_terminal_wealth=float(daily.equity.iloc[-1]-benchmark.equity.iloc[-1]),
        sharpe_zero_rf=float(r.mean()/sd*np.sqrt(252)) if sd else 0.,tracking_error=float(te*np.sqrt(252)),
        information_ratio=float(excess.mean()/te*np.sqrt(252)) if te>1e-15 else 0.,beta=float(r.cov(b)/var),
        total_cost=float(trades.cost.sum()),sum_gross_turnover=float(trades.traded_over_pre_equity.sum()),
        mean_half_l1_stock_only=float(trades.half_l1.mean()),mean_half_l1_including_cash=float(trades.half_l1_including_cash.mean()),
        mean_target_hhi=float(trades.target_weights.map(lambda x:sum(v*v for v in json.loads(x).values())).mean()),
        mean_max_weight=float(trades.max_target_weight.mean()),mean_equity_exposure=float((1-daily.get('cash',pd.Series(0.,index=daily.index))/daily.equity).mean()),bps=bps)
    return result

def portfolios(p,schedules,out,membership=None,benchmark='SPY',allow_failures=False):
    results={};checks={};failures=[]
    for bps in COSTS:
        bench,bt=simulate(p,next(iter(schedules.values())),bps,'spy',membership=membership,benchmark=benchmark)
        for name,schedule in schedules.items():
            kind='spy' if name=='spy' else 'universe' if name=='universe' else 'variant' if name.startswith(('allocation_','exposure_')) else 'top'
            try:daily,trades=simulate(p,schedule,bps,kind,membership=membership,benchmark=benchmark)
            except Exception as exc:
                if not allow_failures:raise
                failures.append(dict(strategy=name,bps=bps,status='FAILED_NO_SUBSTITUTION',error=str(exc)))
                write_json(out/'portfolio_failures.json',failures)
                continue
            key=f'{name}_{bps}bps';checks[key]=reconcile(p,daily,trades,bps)
            results[key]=summarize(daily,trades,bench,bps)
            daily.to_csv(out/f'{key}_daily.csv');trades.to_csv(out/f'{key}_trades.csv',index=False)
            previous=daily.equity.shift(1).fillna(1.)
            annual=[dict(year=int(year),net_return=float(g.equity.iloc[-1]/previous.loc[g.index[0]]-1)) for year,g in daily.groupby(daily.index.year)]
            pd.DataFrame(annual).to_csv(out/f'{key}_annual.csv',index=False)
            rolling=pd.DataFrame({'return_252':daily.equity/daily.equity.shift(252)-1,'vol_252':daily.net_return.rolling(252).std()*np.sqrt(252)})
            rolling.to_csv(out/f'{key}_rolling.csv')
            dd=downside(daily);pd.DataFrame(dd['episodes']).to_csv(out/f'{key}_drawdowns.csv',index=False)
            daily.nsmallest(10,'net_return').to_csv(out/f'{key}_worst_sessions.csv')
    pd.DataFrame(results).T.to_csv(out/'metrics.csv')
    write_json(out/'reconciliation.json',checks)
    return results

def baselines(p,out):
    sched=decisions(p,start='2011-01-01',end='2026-01-31')
    momentum=[];features=[]
    for d in sched:
        rank=ranking(p,d['decision']);rank['decision']=d['decision'];features.append(rank.reset_index())
        momentum.append(dict(d,top=rank.sort_values(['mom12_1','ticker'],ascending=[False,True]).index[:10].tolist()))
    pd.concat(features).to_csv(out/'features.csv',index=False)
    results=portfolios(p,dict(spy=sched,universe=sched,momentum=momentum,heuristic=sched),out)
    return dict(results=results,decision='KEEP — useful experimental comparator',status='executed on real exploratory data; independently reconciled')

def run(stage):
    out,p,m,meta=new_run(stage)
    print(out,flush=True)
    try:
        result={'audit':audit,'baselines':lambda p,m,o:baselines(p,o),'elastic':lambda p,m,o:elastic(p,o),'lambdamart':lambda p,m,o:lambdamart(p,o),'allocation':lambda p,m,o:allocation(p,o),'exposure':lambda p,m,o:exposure(p,o),'verify':lambda p,m,o:verify_all(p,o),'report':lambda p,m,o:report_all(p,o)}[stage](p,m,out)
        meta.update(status='COMPLETE',result=result)
    except Exception as exc:
        meta.update(status='FAILED',error=repr(exc));(out/'failure.txt').write_text(traceback.format_exc());raise
    finally:
        meta['finished_utc']=datetime.now(timezone.utc).isoformat();write_json(out/'manifest.json',meta)
    print(json.dumps(result,default=str),flush=True)
    return out

def model_table(p,schedule,membership=None,benchmark='SPY',allow_missing_labels=False):
    frames=[]
    for d in schedule[:-1]:
        f=ranking(p,d['decision'],membership,benchmark).reset_index();f['decision']=d['decision'];frames.append(f)
    table=pd.concat(frames,ignore_index=True).merge(monthly_labels(p,schedule,benchmark),on=['decision','ticker'],validate='one_to_one')
    if not np.isfinite(table[COMPACT].to_numpy()).all() or (not allow_missing_labels and not np.isfinite(table.target).all()):
        raise ValueError('incomplete features/labels; no silent training exclusion')
    return table.sort_values(['decision','ticker']).reset_index(drop=True)

def split_history(table,cutoff):
    available=table.loc[(table.label_end<pd.Timestamp(cutoff)) & table.target.notna()]
    groups=sorted(available.decision.unique())
    if len(groups)<73:raise ValueError('insufficient matured groups for preferred training and validation')
    validation_groups=groups[-12:];first=pd.Timestamp(validation_groups[0])
    train=available.loc[(available.decision<first)&(available.label_end<first)]
    valid=available.loc[available.decision.isin(validation_groups)]
    if train.decision.nunique()<60:raise ValueError('fewer than 60 purged training groups')
    assert train.label_end.max()<valid.decision.min()
    assert valid.label_end.max()<pd.Timestamp(cutoff)
    return train,valid,available

def fit_en(train,params,cutoff):
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import ElasticNet
    from sklearn.pipeline import make_pipeline
    assert train.label_end.max()<pd.Timestamp(cutoff)
    pipe=make_pipeline(StandardScaler(),ElasticNet(**params,max_iter=20000,tol=1e-7,selection='cyclic',random_state=42))
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter('always');pipe.fit(train[COMPACT],train.target)
    return pipe,[str(w.message) for w in seen]

def en_evidence(pipe,train,cutoff,params,model_id):
    scaler,model=pipe.steps[0][1],pipe.steps[1][1]
    return dict(model_id=model_id,cutoff=str(cutoff),max_label_end=str(train.label_end.max()),
        rows=len(train),monthly_groups=train.decision.nunique(),features=COMPACT,params=params,
        scaler_mean=scaler.mean_.tolist(),scaler_scale=scaler.scale_.tolist(),coef=model.coef_.tolist(),
        intercept=float(model.intercept_),iterations=int(model.n_iter_),dual_gap=float(model.dual_gap_))

def grade_targets(values):
    # Equal outcomes receive equal grades, so ties may yield unequal bin sizes.
    return np.minimum(4,np.floor((values.rank(method='average')-1)*5/len(values))).astype(int)

def diagnostics(predictions):
    from sklearn.metrics import ndcg_score
    result=[]
    for (name,date),g in predictions.groupby(['model','decision']):
        g=g.dropna(subset=['target'])
        if len(g)<2:continue
        grades=grade_targets(g.target)
        ic=g.prediction.corr(g.target,method='spearman') if g.prediction.std()>1e-15 and g.target.std()>1e-15 else None
        ndcg=float(ndcg_score([grades.to_numpy()],[g.prediction.to_numpy()],k=10,ignore_ties=False))
        result.append(dict(model=name,decision=date,rank_ic=ic,ndcg10=ndcg,n=len(g)))
    return pd.DataFrame(result)

def prediction_schedule(base,predictions,name):
    out=[]
    for d in base[:-1]:
        g=predictions.loc[(predictions.model==name)&(predictions.decision==d['decision'])]
        assert set(g.ticker)==set(d['eligible'])
        chosen=g.sort_values(['prediction','ticker'],ascending=[False,True]).ticker.iloc[:10].tolist()
        out.append(dict(d,top=chosen))
    out.append(base[-1]);return out

def elastic(p,out,membership=None,benchmark='SPY',start='2011-01-01',end='2026-01-31',test_start=2018,test_end=2025,allow_failures=False):
    from sklearn.metrics import mean_squared_error
    schedule=decisions(p,start=start,end=end,membership=membership,benchmark=benchmark)
    table=model_table(p,schedule,membership,benchmark,allow_missing_labels=allow_failures);table.to_csv(out/'model_table.csv',index=False)
    test=table.loc[table.decision.dt.year.between(test_start,test_end)]
    all_predictions=[];attempts=[];fits=[];all_warnings=[]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff=block.decision.min();train,valid,available=split_history(table,cutoff)
        candidates=[]
        for alpha in [.0001,.001,.01]:
            for ratio in [.2,.8]:
                params=dict(alpha=alpha,l1_ratio=ratio)
                pipe,seen=fit_en(train,params,valid.decision.min())
                mse=float(mean_squared_error(valid.target,pipe.predict(valid[COMPACT])))
                attempts.append(dict(year=int(year),params=params,mse=mse,warnings=seen,train_groups=train.decision.nunique(),
                    max_training_label_end=str(train.label_end.max()),validation_first=str(valid.decision.min()),
                    validation_last=str(valid.decision.max()),max_validation_label_end=str(valid.label_end.max()),outer_cutoff=str(cutoff)))
                candidates.append((mse,len(candidates),params));all_warnings.extend(seen)
        params=min(candidates,key=lambda x:(x[0],x[1]))[2]
        fixed,seen=fit_en(available,params,cutoff);all_warnings.extend(seen);adaptive=fixed
        fixed_id=f'en_{year}_initial';adaptive_id=fixed_id
        fits.append(en_evidence(fixed,available,cutoff,params,fixed_id))
        for date,g in block.groupby('decision',sort=True):
            if date.month in [4,7,10]:
                matured=table.loc[(table.label_end<date)&table.target.notna()]
                adaptive,seen=fit_en(matured,params,date);all_warnings.extend(seen)
                adaptive_id=f'en_{year}_{date.month:02d}';fits.append(en_evidence(adaptive,matured,date,params,adaptive_id))
            for name,pipe,model_id in [('fixed',fixed,fixed_id),('adaptive',adaptive,adaptive_id)]:
                pred=pipe.predict(g[COMPACT]);scaled=pipe.steps[0][1].transform(g[COMPACT]);coef=pipe.steps[1][1].coef_
                contributions=scaled*coef;intercept=pipe.steps[1][1].intercept_
                np.testing.assert_allclose(pred,contributions.sum(axis=1)+intercept,rtol=0,atol=1e-12)
                row=g[['decision','execution','label_end','ticker','target']+COMPACT].copy()
                row['prediction']=pred;row['model']=name;row['model_id']=model_id;row['intercept']=intercept
                for j,f in enumerate(COMPACT):row['contribution_'+f]=contributions[:,j]
                row['rank']=row.prediction.rank(method='first',ascending=False).astype(int);row['selected']=row['rank']<=10
                all_predictions.append(row)
        write_json(out/'tuning_attempts.json',attempts);write_json(out/'fits.json',fits)
        print(f'Elastic Net {year}: {params}, {len(block)} test rows',flush=True)
    predictions=pd.concat(all_predictions,ignore_index=True);predictions.to_csv(out/'predictions.csv',index=False)
    diag=diagnostics(predictions);diag.to_csv(out/'ranking_diagnostics.csv',index=False)
    write_json(out/'warnings.json',all_warnings)
    if all_warnings:raise ValueError('training warnings require investigation before comparing')
    base=[d for d in schedule if d['decision']>=pd.Timestamp(f'{test_start}-01-01')]
    schedules={name:prediction_schedule(base,predictions,name) for name in ['fixed','adaptive']}
    momentum=[dict(d,top=ranking(p,d['decision'],membership,benchmark).sort_values(['mom12_1','ticker'],ascending=[False,True]).index[:10].tolist()) for d in base]
    schedules.update(spy=base,universe=base,heuristic=base,momentum=momentum)
    results=portfolios(p,schedules,out,membership,benchmark,allow_failures)
    diagnostic_means=diag.groupby('model')[['rank_ic','ndcg10']].mean().to_dict('index')
    return dict(results=results,diagnostic_means=diagnostic_means,fit_count=len(fits),tuning_attempts=len(attempts),warnings=all_warnings,
        prediction_rows=len(predictions),first_test=str(test.decision.min()),last_test=str(test.decision.max()),
        status='executed on real exploratory data; temporal and prediction reconciliation passed',
        decision='KEEP — useful experimental comparator')

def latest_complete(stage):
    candidates=[]
    for d in sorted((ROOT/'artifacts'/'runs').glob('*_'+stage)):
        m=json.loads((d/'manifest.json').read_text())
        if m['status']=='COMPLETE':candidates.append(d)
    if not candidates:raise ValueError(f'no completed prerequisite {stage}')
    return candidates[-1]

def fit_ranker(train,params,cutoff):
    from xgboost import XGBRanker
    assert train.label_end.max()<pd.Timestamp(cutoff)
    train=train.sort_values(['decision','ticker'])
    grades=train.groupby('decision').target.transform(grade_targets).to_numpy()
    groups=train.groupby('decision',sort=True).size().to_numpy()
    assert groups.sum()==len(train)
    model=XGBRanker(objective='rank:ndcg',n_estimators=100,learning_rate=.05,tree_method='hist',
        n_jobs=2,random_state=42,subsample=1.,colsample_bytree=1.,reg_lambda=1.,min_child_weight=1.,
        lambdarank_pair_method='topk',lambdarank_num_pair_per_sample=10,ndcg_exp_gain=False,**params)
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter('always');model.fit(train[COMPACT],grades,group=groups)
    return model,[str(w.message) for w in seen]

def lambdamart(p,out,membership=None,benchmark='SPY',parent=None,test_start=2018,test_end=2025,end='2026-01-31',allow_failures=False):
    import xgboost as xgb
    if parent is None:
        parent=latest_complete('elastic');parent_meta=json.loads((parent/'manifest.json').read_text())
        assert parent_meta['processed_sha256']==load()[1]['processed_sha256']
    table=pd.read_csv(parent/'model_table.csv',parse_dates=['decision','execution','label_end'])
    test=table.loc[table.decision.dt.year.between(test_start,test_end)]
    predictions=[];fits=[];attempts=[];all_warnings=[]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff=block.decision.min();train,valid,available=split_history(table,cutoff);candidates=[]
        for depth in [2,3]:
            params=dict(max_depth=depth);model,seen=fit_ranker(train,params,valid.decision.min());all_warnings.extend(seen)
            v=valid.copy();v['model']='validation';v['prediction']=model.predict(v[COMPACT])
            score=float(diagnostics(v).ndcg10.mean());candidates.append((-score,depth,params))
            attempts.append(dict(year=int(year),params=params,ndcg10=score,warnings=seen,
                max_training_label_end=str(train.label_end.max()),first_validation=str(valid.decision.min()),
                max_validation_label_end=str(valid.label_end.max()),outer_cutoff=str(cutoff)))
        params=min(candidates,key=lambda x:(x[0],x[1]))[2]
        for date,g in block.groupby('decision',sort=True):
            if date==cutoff or date.month in [4,7,10]:
                matured=table.loc[(table.label_end<date)&table.target.notna()];model,seen=fit_ranker(matured,params,date);all_warnings.extend(seen)
                mid=f'lambdamart_{year}_{date.month:02d}';model.save_model(out/f'{mid}.json')
                fits.append(dict(model_id=mid,cutoff=str(date),max_label_end=str(matured.label_end.max()),
                    rows=len(matured),monthly_groups=matured.decision.nunique(),params={k:('NaN (library missing-value sentinel)' if isinstance(v,float) and np.isnan(v) else v) for k,v in model.get_params().items()},features=COMPACT))
            pred=model.predict(g[COMPACT]);dm=xgb.DMatrix(g[COMPACT])
            pieces=model.get_booster().predict(dm,pred_contribs=True)
            np.testing.assert_allclose(pred,pieces.sum(axis=1),rtol=0,atol=2e-6)
            row=g[['decision','execution','label_end','ticker','target']+COMPACT].copy()
            row['model']='lambdamart';row['model_id']=mid;row['prediction']=pred;row['intercept']=pieces[:,-1]
            for j,f in enumerate(COMPACT):row['contribution_'+f]=pieces[:,j]
            row['rank']=row.prediction.rank(method='first',ascending=False).astype(int);row['selected']=row['rank']<=10
            predictions.append(row)
        print(f'LambdaMART {year}: {params}',flush=True)
        write_json(out/'fits.json',fits);write_json(out/'tuning_attempts.json',attempts)
    predictions=pd.concat(predictions,ignore_index=True)
    control=pd.read_csv(parent/'predictions.csv',parse_dates=['decision','execution','label_end'])
    control=control.loc[control.model=='adaptive']
    assert set(zip(control.decision,control.ticker))==set(zip(predictions.decision,predictions.ticker))
    pd.testing.assert_frame_equal(control[['decision','ticker','target']].reset_index(drop=True),predictions[['decision','ticker','target']].reset_index(drop=True),check_exact=False)
    combined=pd.concat([predictions,control],ignore_index=True);combined.to_csv(out/'predictions.csv',index=False)
    diag=diagnostics(combined);diag.to_csv(out/'ranking_diagnostics.csv',index=False)
    write_json(out/'warnings.json',all_warnings)
    if all_warnings:raise ValueError('ranking fit warnings require investigation')
    base=decisions(p,start=f'{test_start}-01-01',end=end,membership=membership,benchmark=benchmark)
    schedules={n:prediction_schedule(base,combined,n) for n in ['lambdamart','adaptive']};schedules['spy']=base
    results=portfolios(p,schedules,out,membership,benchmark,allow_failures)
    # Comparator must reproduce prior stage exactly, rather than drift silently.
    for bps in COSTS:
        if allow_failures and (not (out/f'adaptive_{bps}bps_daily.csv').exists() or not (parent/f'adaptive_{bps}bps_daily.csv').exists()):continue
        a=pd.read_csv(out/f'adaptive_{bps}bps_daily.csv');b=pd.read_csv(parent/f'adaptive_{bps}bps_daily.csv')
        np.testing.assert_allclose(a.equity,b.equity,rtol=0,atol=1e-12)
    return dict(results=results,diagnostic_means=diag.groupby('model')[['rank_ic','ndcg10']].mean().to_dict('index'),
        prerequisite=str(parent.relative_to(ROOT)),prerequisite_manifest_sha256=_digest(parent/'manifest.json'),
        fits=len(fits),tuning_attempts=len(attempts),warnings=all_warnings,
        status='executed on real exploratory data; grouped temporal, prediction and portfolio checks passed',
        decision='KEEP — useful experimental comparator')

def allocation(p,out,membership=None,benchmark='SPY',parent=None,test_start=2018,end='2026-01-31',allow_failures=False):
    from .allocation import trailing_covariance,minimum_variance
    parent=parent or latest_complete('elastic');pred=pd.read_csv(parent/'predictions.csv',parse_dates=['decision','execution','label_end'])
    base=prediction_schedule(decisions(p,start=f'{test_start}-01-01',end=end,membership=membership,benchmark=benchmark),pred,'adaptive')
    optimized=[];evidence=[]
    for d in base[:-1]:
        cov,sample=trailing_covariance(p,d['top'],d['decision']);w,check=minimum_variance(cov)
        optimized.append(dict(d,variant_weights=dict(zip(d['top'],w))))
        evidence.append(dict(decision=str(d['decision']),selected=d['top'],weights=w.tolist(),covariance=cov.tolist(),**sample,**check))
    optimized.append(base[-1]);write_json(out/'allocation_evidence.json',evidence)
    results=portfolios(p,dict(equal=base,allocation_minimum_variance=optimized,spy=base),out,membership,benchmark,allow_failures)
    for bps in COSTS:
        if allow_failures and (not (out/f'equal_{bps}bps_daily.csv').exists() or not (parent/f'adaptive_{bps}bps_daily.csv').exists()):continue
        np.testing.assert_allclose(pd.read_csv(out/f'equal_{bps}bps_daily.csv').equity,
                                   pd.read_csv(parent/f'adaptive_{bps}bps_daily.csv').equity,rtol=0,atol=1e-12)
    return dict(results=results,fallbacks=sum(e['fallback_equal_weight'] for e in evidence),
        maximum_optimality_gap=max(e['optimality_gap'] for e in evidence),
        prerequisite=str(parent.relative_to(ROOT)),prerequisite_manifest_sha256=_digest(parent/'manifest.json'),
        status='executed on real exploratory data; covariance, feasibility, optimum and accounting checks passed',
        decision='KEEP — useful experimental comparator')

def exposure(p,out,membership=None,benchmark='SPY',parent=None,test_start=2018,end='2026-01-31',allow_failures=False):
    from .allocation import trailing_covariance,exposure_weight
    parent=parent or latest_complete('elastic');pred=pd.read_csv(parent/'predictions.csv',parse_dates=['decision','execution','label_end'])
    base=prediction_schedule(decisions(p,start=f'{test_start}-01-01',end=end,membership=membership,benchmark=benchmark),pred,'adaptive')
    adapted=[];evidence=[]
    for d in base[:-1]:
        cov,sample=trailing_covariance(p,d['top'],d['decision']);conditional=np.full(len(d['top']),1/len(d['top']))
        amount,vol=exposure_weight(cov,conditional,.15)
        weights={s:amount*w for s,w in zip(d['top'],conditional)};weights['CASH']=1-amount
        adapted.append(dict(d,variant_weights=weights))
        evidence.append(dict(decision=str(d['decision']),selected=d['top'],conditional_weights=conditional.tolist(),
                             exposure=amount,target_vol=.15,estimated_vol=vol,weights=weights,covariance=cov.tolist(),**sample))
    adapted.append(base[-1]);write_json(out/'exposure_evidence.json',evidence)
    results=portfolios(p,dict(full=base,exposure_target15=adapted,spy=base),out,membership,benchmark,allow_failures)
    for bps in COSTS:
        if allow_failures and (not (out/f'full_{bps}bps_daily.csv').exists() or not (parent/f'adaptive_{bps}bps_daily.csv').exists()):continue
        np.testing.assert_allclose(pd.read_csv(out/f'full_{bps}bps_daily.csv').equity,
                                   pd.read_csv(parent/f'adaptive_{bps}bps_daily.csv').equity,rtol=0,atol=1e-12)
    return dict(results=results,mean_target_exposure=float(np.mean([e['exposure'] for e in evidence])),
        prerequisite=str(parent.relative_to(ROOT)),prerequisite_manifest_sha256=_digest(parent/'manifest.json'),
        status='executed on real exploratory data; exposure, cash, timing and trade reconciliation passed',
        decision='KEEP — useful experimental comparator')

def verify_all(p,out):
    from xgboost import XGBRanker
    checks={};fit_checks={}
    for stage in ['baselines','elastic','lambdamart','allocation','exposure']:
        parent=latest_complete(stage);meta=json.loads((parent/'manifest.json').read_text())
        assert meta['processed_sha256']==load()[1]['processed_sha256']
        for f in parent.glob('*_daily.csv'):
            key=f.name.removesuffix('_daily.csv');bps=int(key.rsplit('_',1)[1].removesuffix('bps'))
            daily=pd.read_csv(f,index_col=0,parse_dates=True)
            trades=pd.read_csv(parent/(key+'_trades.csv'),parse_dates=['date','decision'])
            checks[f'{stage}/{key}']=reconcile(p,daily,trades,bps)
        if stage in ['elastic','lambdamart']:
            pred=pd.read_csv(parent/'predictions.csv',parse_dates=['decision'])
            fits=json.loads((parent/'fits.json').read_text());largest=0.
            for model in fits:
                g=pred[pred.model_id==model['model_id']]
                assert pd.Timestamp(model['max_label_end'])<pd.Timestamp(model['cutoff'])<=g.decision.min()
                if stage=='elastic':
                    v=((g[COMPACT].to_numpy()-model['scaler_mean'])/model['scaler_scale'])@np.array(model['coef'])+model['intercept']
                else:
                    loaded=XGBRanker();loaded.load_model(parent/(model['model_id']+'.json'));v=loaded.predict(g[COMPACT])
                largest=max(largest,float(abs(v-g.prediction).max()))
            assert largest<1e-6
            fit_checks[stage]=dict(models=len(fits),max_prediction_error=largest)
        # Larger costs cannot improve these identical deterministic no-leverage allocations.
        names={f.name.removesuffix('_0bps_daily.csv') for f in parent.glob('*_0bps_daily.csv')}
        for name in names:
            wealth=[pd.read_csv(parent/f'{name}_{bps}bps_daily.csv').equity.iloc[-1] for bps in COSTS]
            assert all(a>=b-1e-10 for a,b in zip(wealth,wealth[1:]))
    write_json(out/'all_ledger_checks.json',checks);write_json(out/'all_model_checks.json',fit_checks)
    # Independently reconstruct SPY from two source observations and its sole entry charge.
    for stage in ['baselines','elastic']:
        daily=pd.read_csv(latest_complete(stage)/'spy_10bps_daily.csv',index_col=0,parse_dates=True)
        expected=p.at[daily.index[-1],'SPY']/p.at[daily.index[0],'SPY']/1.001
        assert abs(expected-daily.equity.iloc[-1])<1e-10
    return dict(portfolios_reconciled=len(checks),model_checks=fit_checks,
                max_wealth_error=max(v['max_wealth_error'] for v in checks.values()),
                benchmark_endpoint_checks='passed',cost_monotonicity='passed',decision='KEEP — required infrastructure')

def paired_uncertainty(a,b,seed=42):
    # Calendar months common to both; discard partial beginning/end months.
    rows=[]
    for month,g in a.groupby(a.index.to_period('M')):
        expected=sessions(month.start_time,month.end_time.normalize())
        if g.index.equals(expected):
            h=b.loc[g.index];rows.append(float(np.log1p(g.net_return).sum()-np.log1p(h.net_return).sum()))
    x=np.array(rows);rng=np.random.default_rng(seed);samples=[]
    for _ in range(2000):
        starts=rng.integers(0,len(x),size=int(np.ceil(len(x)/12)))
        draw=np.concatenate([x[np.arange(s,s+12)%len(x)] for s in starts])[:len(x)]
        samples.append(float(draw.mean()*12))
    return dict(complete_months=len(x),annualized_mean_log_return_difference=float(x.mean()*12),
                block_months=12,replicates=2000,seed=seed,interval_95=np.quantile(samples,[.025,.975]).tolist(),
                limitation='Descriptive paired circular block bootstrap; does not correct sample selection, research reuse or multiple testing')

def report_all(p,out):
    rows=['# Executed research results — 2026-10-03','',
      'Dataset: 7571ebb85860a5903431. Fixed retrospectively selected 40-stock sample plus SPY. All performance is exploratory, in adjusted-price total-return units, net of assumed 10 bps per traded stock dollar. Initial wealth 1; no forced liquidation. Cash earns zero. This is not a survivorship-bias-free S&P 500 reconstruction.','',
      'Stage 0 checks raw/processed hashes, calendar coverage, action-factor consistency and independent accounting. Corporate identities, spin-offs and delisted exit outcomes still require external reconciliation.','']
    all_results={}
    for stage in ['baselines','elastic','lambdamart','allocation','exposure']:
        parent=latest_complete(stage);t=pd.read_csv(parent/'metrics.csv',index_col=0);t=t[t.index.str.endswith('_10bps')]
        rows.extend([f'## {stage}', '', f'Artifacts: `{parent.relative_to(ROOT)}`. Baselines: 2011-02-01–2026-02-02. Other stages: 2018-02-01–2026-02-02.','',
                     '| Portfolio | Terminal wealth | CAGR | Volatility | Max drawdown | Cost (initial wealth units) |',
                     '|---|---:|---:|---:|---:|---:|'])
        for name,r in t.iterrows():
            rows.append(f'| {name} | {r.terminal_wealth:.4f} | {r.cagr:.2%} | {r.annual_vol:.2%} | {r.max_drawdown:.2%} | {r.total_cost:.4f} |')
        rows.append('');all_results[stage]=t.to_dict('index')
    uncertainty={}
    for stage,a,b in [('elastic','adaptive','fixed'),('lambdamart','lambdamart','adaptive'),
                      ('allocation','allocation_minimum_variance','equal'),('exposure','exposure_target15','full')]:
        parent=latest_complete(stage)
        da=pd.read_csv(parent/f'{a}_10bps_daily.csv',index_col=0,parse_dates=True);db=pd.read_csv(parent/f'{b}_10bps_daily.csv',index_col=0,parse_dates=True)
        uncertainty[stage]=paired_uncertainty(da,db)
    write_json(out/'paired_uncertainty.json',uncertainty)
    # Retain ranking diagnostics for simple comparators as well as learned models.
    model_data=pd.read_csv(latest_complete('elastic')/'model_table.csv',parse_dates=['decision'])
    baseline_predictions=[]
    for name,col in [('heuristic','score'),('momentum','mom12_1')]:
        g=model_data[['decision','ticker','target',col]].copy().rename(columns={col:'prediction'})
        g['model']=name;baseline_predictions.append(g)
    baseline_predictions=pd.concat(baseline_predictions,ignore_index=True)
    baseline_predictions.to_csv(out/'baseline_all_stock_scores.csv',index=False)
    diagnostics(baseline_predictions).to_csv(out/'baseline_ranking_diagnostics.csv',index=False)
    diagnostics(baseline_predictions.loc[baseline_predictions.decision.dt.year>=2018]).to_csv(out/'common_period_baseline_diagnostics.csv',index=False)
    rows.extend(['## Interpretation and limits','',
      '- The heuristic trails the eligible-universe control over the long baseline window. Simple momentum is a necessary strong comparator.',
      '- Quarterly Elastic Net refitting does not improve terminal wealth here. Fixed/adaptive scores are constant in 36/30 months; alphabetical tie allocation is arbitrary, not learned preference.',
      '- LambdaMART is provisionally interesting on this sample, not proven investment skill. It also differs in ranking loss, relevance grading and validation objective; the comparison does not isolate functional form alone. Mean Rank IC remains modest.',
      '- Covariance allocation and exposure are evaluated on fixed adaptive-EN selections, without choosing a selector from final historical performance.',
      '- Annual tables include partial 2018/2026 (2011/2026 for baselines). Rolling tables and worst-session/drawdown tables accompany every cost scenario. Sharpe assumes zero risk-free return; beta/IR/tracking error use aligned net SPY.',
      '- Half-L1 has separate stock-only and cash-inclusive fields. HHI and maximum target weight include cash where present; average equity exposure uses actual drifted holdings. Costs are assumptions, not measured execution costs.',
      '- Paired uncertainty uses 12-month blocks and 2,000 resamples on complete common calendar months. These intervals do not fix sample selection, repeated research or multiple testing.',
      '- Partial LSEG exports are inventoried in reports/local_membership_inventory.json. No verified PIT fundamentals/filing-availability table or complete security-identity/exit-price history is available in the inspected project/data files. Stage 6 is blocked.',
      '- SHAP-style additive contributions explain predictions only, never causality, confidence, or portfolio sizing.',
      '', '## Reproduction', '', 'See `REPRODUCE.md`. `research.py verify` independently rereads saved ledgers and model artifacts. Each command writes a new run directory; failed runs are retained.'])
    (out/'REPORT.md').write_text('\n'.join(rows)+'\n')
    return dict(report=str((out/'REPORT.md').relative_to(ROOT)),uncertainty=uncertainty,decision='KEEP — required infrastructure')
