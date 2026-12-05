"""Phase5 registered discovery: target, relationships, transfer, risk and expert capital."""
from pathlib import Path
import argparse,hashlib,json,subprocess,time,resource,traceback
import joblib
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.covariance import LedoitWolf
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from .phase2 import inputs,mature,COMPACT,SP,ND,RUN
from .six_models import equal_month_weights
from .research import split_history,prediction_schedule
from .operational_research import membership
from .exit_replay import load_events
from .phase3 import save_case
from .phase3_review import monthly_returns
from .allocation import minimum_variance
from .lambdamart_paths import sha,write,seal,metrics,grades

OUT=Path('reports/phase5');P2=Path('artifacts/phase2/20261108T123253044687Z');COSTS=(0,10,25)
REL=['common_variance3','latent_residual_mom63','latent_residual_vol63','peer_correlation126']

def relationship_values(prices,names,date):
    p=prices.loc[:date,names].tail(127).to_numpy()
    if len(p)!=127 or not np.isfinite(p).all() or (p<=0).any():raise ValueError('missing relationship history')
    r=np.diff(np.log(p),axis=0);x=r-r.mean(axis=0);sd=x.std(axis=0,ddof=1)
    if (sd<=0).any():raise ValueError('constant relationship candidate')
    z=x/sd;u,s,v=np.linalg.svd(z,full_matrices=False);f=(u[:,:3]*s[:3])@v[:3];res=(z-f)*sd
    corr=z.T@z/125
    values=np.column_stack([np.sum(f*f,axis=0)/np.sum(z*z,axis=0),np.expm1(res[-63:].sum(axis=0)),res[-63:].std(axis=0,ddof=1)*np.sqrt(252),(corr.sum(axis=0)-1)/(len(names)-1)])
    assert np.isfinite(values).all() and (values[:,0]>=-1e-10).all() and (values[:,0]<=1+1e-10).all()
    return values,dict(explained_variance3=float(np.sum(s[:3]**2)/np.sum(s*s)),names=names,history_start=str(prices.loc[:date].tail(127).index[0]),history_end=str(date))

def build_relationships(prices,table):
    frames=[];evidence=[]
    for date,g in table.groupby('decision'):
        names=sorted(g.ticker);v,info=relationship_values(prices,names,date)
        frames.append(pd.DataFrame(v,columns=REL).assign(ticker=names,decision=date));evidence.append(dict(decision=date,**info))
    return table.merge(pd.concat(frames),on=['decision','ticker'],validate='one_to_one'),evidence

def target_frame(table,prices,mode):
    q=table.copy();q['fit_target']=q.target
    if mode=='native':
        a=prices['.SPX'].reindex(pd.DatetimeIndex(q.execution)).to_numpy();b=prices['.SPX'].reindex(pd.DatetimeIndex(q.label_end)).to_numpy()
        x=prices['.NDX'].reindex(pd.DatetimeIndex(q.execution)).to_numpy();y=prices['.NDX'].reindex(pd.DatetimeIndex(q.label_end)).to_numpy()
        q['fit_target']=q.target+b/a-y/x
        assert np.array_equal(q.target.isna(),q.fit_target.isna())
    elif mode=='centered':q['fit_target']=q.target-q.groupby('decision').target.transform('mean')
    elif mode!='original':raise ValueError(mode)
    return q

def training_rows(table,cutoff):
    q=table.loc[table.label_end.lt(cutoff)&table.fit_target.notna()].sort_values(['decision','ticker']).copy()
    assert q.label_end.max()<cutoff
    return q

def fingerprint(q,features):
    return hashlib.sha256(q[['decision','ticker','label_end','fit_target',*features]].to_csv(index=False).encode()).hexdigest()

def fit(table,cutoff,features,path):
    q=training_rows(table,cutoff);w=equal_month_weights(q);scale=StandardScaler().fit(q[features],sample_weight=w)
    y=q.fit_target.to_numpy();mean=float(np.average(y,weights=w));sd=float(np.sqrt(np.average((y-mean)**2,weights=w)))
    if sd<=0:raise ValueError('constant target')
    model=Ridge(alpha=10.,solver='svd');start=time.perf_counter();model.fit(scale.transform(q[features]),(y-mean)/sd,sample_weight=w)
    payload=dict(model=model,scale=scale,features=features,mean=mean,sd=sd)
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():raise ValueError('refuse model overwrite')
    joblib.dump(payload,path)
    record=dict(path=str(path),sha256=sha(path),features=features,cutoff=str(cutoff),max_label_end=str(q.label_end.max()),
        groups=q.decision.nunique(),rows=len(q),train_hash=fingerprint(q,features),seconds=time.perf_counter()-start,
        params=model.get_params(),peak_process_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return payload,record

def score(payload,g,record,name):
    x=payload['scale'].transform(g[payload['features']]);native=payload['model'].predict(x)
    np.testing.assert_allclose(native,x@payload['model'].coef_+payload['model'].intercept_,atol=1e-10,rtol=1e-10)
    q=g.copy();q['prediction']=native*payload['sd']+payload['mean'];q['model']=name;q['model_id']=record['path']
    return q

def train(root,market,name,table,base,features,source_table=None):
    folder=root/market/'learning'/name;folder.mkdir(parents=True);source=table if source_table is None else source_table
    test=table.loc[table.decision.isin([d['decision'] for d in base[:-1]])];outer=[];validation=[];fits=[]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff=block.decision.min();tr,valid,_=split_history(source,cutoff)
        p,r=fit(tr,valid.decision.min(),features,folder/'models'/f'validation_{year}.joblib');r['kind']='validation';fits.append(r)
        # Same held-out target-population months for transfer diagnosis; never select a setting.
        vg=table.loc[table.decision.isin(valid.decision.unique())&table.label_end.lt(cutoff)]
        if len(vg):validation.append(score(p,vg,r,name).assign(validation_year=year))
        for date,g in block.groupby('decision'):
            if date==test.decision.min() or date.month in (1,4,7,10):
                p,r=fit(source,date,features,folder/'models'/f'outer_{date.date()}.joblib');r['kind']='outer';fits.append(r)
            outer.append(score(p,g,r,name))
    pred=pd.concat(outer,ignore_index=True);pred.to_csv(folder/'predictions.csv.gz',index=False)
    pd.concat(validation,ignore_index=True).to_csv(folder/'validation_predictions.csv.gz',index=False);write(folder/'fit_records.json',fits)
    metrics(pred).to_csv(folder/'ranking_metrics.csv',index=False);return pred

def bounded_simplex(w,minimum=.01,cap=.2):
    w=np.asarray(w,float);lo=float(w.min()-cap);hi=float(w.max()-minimum)
    for _ in range(100):
        mid=(lo+hi)/2
        if np.clip(w-mid,minimum,cap).sum()>1:lo=mid
        else:hi=mid
    return np.clip(w-(lo+hi)/2,minimum,cap)

def allocation_weights(r,method):
    lw=LedoitWolf().fit(r).covariance_;q=lw/np.trace(lw);n=len(q)
    if method=='capped_erc':
        objective=lambda x:float(.5*x@q@x-np.log(x).mean())
        gradient=lambda x:q@x-1/(n*x)
        opt=minimize(objective,np.ones(n),jac=gradient,bounds=[(1e-6,None)]*n,method='L-BFGS-B',options=dict(ftol=1e-15,gtol=1e-9,maxiter=1000))
        assert opt.success and np.max(np.abs(gradient(opt.x)))<1e-5
        raw=opt.x/opt.x.sum();w=bounded_simplex(raw);cov=lw
        shares=raw*(cov@raw)/(raw@cov@raw);assert np.max(np.abs(shares-1/n))<1e-5
        info=dict(uncapped_weights=raw.tolist(),uncapped_max_risk_deviation=float(np.max(np.abs(shares-1/n))),gradient_error=float(np.max(np.abs(gradient(opt.x)))))
    else:
        if method=='factor3':
            x=r-r.mean(axis=0);u,s,v=np.linalg.svd(x,full_matrices=False);f=(u[:,:3]*s[:3])@v[:3];res=x-f
            cov=f.T@f/(len(x)-1)+np.diag(np.sum(res*res,axis=0)/(len(x)-1))
            cov+=np.eye(n)*1e-8*np.trace(cov)/n
        elif method=='full_lw':cov=lw
        else:raise ValueError(method)
        w,meta=minimum_variance(cov);info=dict(solver_evidence=meta)
    shares=w*(cov@w)/(w@cov@w)
    assert abs(w.sum()-1)<1e-9 and w.min()>=.01-1e-9 and w.max()<=.2+1e-9
    return w,dict(info,estimated_covariance=cov.tolist(),weights=w.tolist(),variance_shares=shares.tolist(),forecast_vol=float(np.sqrt(w@cov@w)*np.sqrt(252)),hhi=float(w@w))

def allocated(prices,base,method):
    result=[];evidence=[]
    for row in base[:-1]:
        h=prices.loc[:row['decision'],row['top']].tail(253)
        if len(h)!=253 or h.isna().any().any():raise ValueError('missing allocation history')
        w,info=allocation_weights(h.pct_change(fill_method=None).iloc[1:].to_numpy(),method)
        result.append(dict(row,variant_weights=dict(zip(row['top'],w))));evidence.append(dict(decision=row['decision'],names=row['top'],**info))
    result.append(dict(base[-1],variant_weights={'CASH':1.}));return result,evidence

def expert_budget(feedback,date,experts):
    known=feedback.loc[feedback.end.lt(date)]
    if known.groupby('expert').size().reindex(experts,fill_value=0).min()<12:return None
    recent=[known.loc[known.expert.eq(x)].sort_values('end').tail(12) for x in experts]
    scores=np.array([np.log1p(q.net_return).sum() for q in recent]);w=np.exp(scores-scores.max());w/=w.sum()
    return w,scores,max(q.end.max() for q in recent)

def online_schedules(prices,market,base):
    experts=('frozen_L0','P2_RIDGE','momentum');schedules={};feedback=[]
    for expert in experts:
        folder=P2/market/expert;s=json.loads((folder/'schedule.json').read_text())
        schedules[expert]={pd.Timestamp(x['decision']):x['top'] for x in s[:-1]}
        d=pd.read_csv(folder/'10bps_daily.csv',index_col=0,parse_dates=True);t=pd.read_csv(folder/'10bps_trades.csv',parse_dates=['date'])
        q=pd.DataFrame(monthly_returns(d,t,base));q['expert']=expert;feedback.append(q)
    feedback=pd.concat(feedback);out={x:[] for x in ('static_mix','online_mix',*experts,'momentum_fixed50')};evidence=[]
    for row in base[:-1]:
        date=row['decision'];budget=expert_budget(feedback,date,experts)
        if budget is None:continue
        ew,scores,maxend=budget
        evidence.append(dict(decision=date,max_feedback_end=str(maxend),experts=list(experts),expert_weights=ew.tolist(),scores=scores.tolist(),feedback_count=12))
        for method in out:
            if method in experts:target={s:.1 for s in schedules[method][date]}
            elif method=='momentum_fixed50':target={s:.05 for s in schedules['momentum'][date]};target['CASH']=.5
            else:
                capital=ew if method=='online_mix' else np.full(3,1/3);target={}
                for j,x in enumerate(experts):
                    for s in schedules[x][date]:target[s]=target.get(s,0)+capital[j]/10
            out[method].append(dict(row,top=[s for s in target if s!='CASH'],variant_weights=target))
    for method in out:out[method].append(dict(base[-1],variant_weights={'CASH':1.}))
    return out,evidence,feedback

def run():
    root=Path('artifacts/phase5')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);print(root,flush=True)
    frozen={str(p):sha(p) for source in (P2,SP,ND,RUN) for p in source.rglob('*') if p.is_file() and p.name!='.DS_Store'}
    for p in [Path('data/processed/security_exit_terms.json'),Path('reports/phase5/PLAN.md')]:frozen[str(p)]=sha(p)
    write(root/'frozen_hashes.json',frozen);write(root/'registration.json',dict(parent_git=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        plan_sha256=sha(OUT/'PLAN.md'),runner_sha256=sha(__file__),costs=COSTS,independent_holdout=False,source_gate='SEC mapping403;FRED key missing;A1/A2 blocked'))
    (root/'registered_plan.md').write_bytes((OUT/'PLAN.md').read_bytes());(root/'runner_source.py').write_bytes(Path(__file__).read_bytes())
    try:
        prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events();results=[];failures=[];tables={};bases={}
        # Price-only relationship panel; source observations are immutable and no cross-date PCA fit is used.
        for market in ('sp500','ndx'):
            table,base,_=inputs(market);tables[market]=target_frame(table,prices,'original');bases[market]=base
            mr=root/market;mr.mkdir();related,info=build_relationships(prices,tables[market]);related.to_csv(mr/'relationship_panel.csv.gz',index=False);write(mr/'relationship_evidence.json',info);write(mr/'base_schedule.json',base)
            members=membership(market,prices)
            for name,mode,features in [('relations','original',COMPACT+REL),('centered','centered',COMPACT),('native','native',COMPACT)] if market=='ndx' else [('relations','original',COMPACT+REL),('centered','centered',COMPACT)]:
                frame=target_frame(related,prices,mode);frame.to_csv(mr/(name+'_training_panel.csv.gz'),index=False)
                pred=train(root,market,name,frame,base,features);schedule=prediction_schedule(base,pred,name)
                a,b=save_case(root,market,'financial',name,schedule,prices,members,events,costs=COSTS);results+=a;failures+=b;print('LEARNED',market,name,flush=True)
            # Matched control reuses saved predictions, not another identical training run.
            for selector in ('frozen_L0','P2_RIDGE','momentum'):
                pred=pd.read_csv(P2/market/selector/'predictions.csv.gz',parse_dates=['decision','execution','label_end']);pred['model']=selector
                schedule=prediction_schedule(base,pred,selector);a,b=save_case(root,market,'financial',selector,schedule,prices,members,events,costs=COSTS);results+=a;failures+=b
                for method in ('capped_erc','factor3','full_lw') if selector!='P2_RIDGE' else ():
                    alloc,evidence=allocated(prices,schedule,method);name=selector+'_'+method
                    a,b=save_case(root,market,'allocation',name,alloc,prices,members,events,kind='variant',costs=COSTS);results+=a;failures+=b;write(root/market/'allocation'/name/'weight_evidence.json',evidence)
            online,evidence,feedback=online_schedules(prices,market,base);write(mr/'online_evidence.json',evidence);feedback.to_csv(mr/'expert_feedback.csv',index=False)
            for name,schedule in online.items():
                a,b=save_case(root,market,'online',name,schedule,prices,members,events,kind='variant',costs=COSTS);results+=a;failures+=b
            print('FINISHED',market,flush=True)
        ndmembers=membership('ndx',prices);source=tables['sp500'];keep=[]
        for date,g in source.groupby('decision'):
            if date<ndmembers.start:continue
            keep.append(g.loc[~g.ticker.isin(ndmembers.members(date))])
        source=pd.concat(keep,ignore_index=True);source.to_csv(root/'ndx/transfer_training_panel.csv.gz',index=False)
        pred=train(root,'ndx','transfer',tables['ndx'],bases['ndx'],COMPACT,source)
        schedule=prediction_schedule(bases['ndx'],pred,'transfer');a,b=save_case(root,'ndx','financial','transfer',schedule,prices,ndmembers,events,costs=COSTS);results+=a;failures+=b
        invariance=[]
        for date,g in target_frame(tables['ndx'],prices,'native').dropna(subset=['target','fit_target']).groupby('decision'):
            for n in (5,10):
                assert np.array_equal(grades(g.target,n),grades(g.fit_target,n));invariance.append(dict(decision=date,grades=n,rows=len(g),status='IDENTICAL'))
        pd.DataFrame(invariance).to_csv(root/'benchmark_grade_invariance.csv',index=False)
        pd.DataFrame(results).to_csv(root/'comparison.csv',index=False);write(root/'failures.json',failures)
        assert all(sha(p)==h for p,h in frozen.items());seal(root,'EXECUTED_PENDING_REVIEW',complete_ledgers=len(results),blocked_cases=len(failures))
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc());seal(root,'FAILED',error=repr(exc));raise
    return root

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['run']);a=p.parse_args();run()
