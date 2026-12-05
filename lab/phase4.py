"""Frozen-selection allocation audits and bounded risk/defensive comparisons."""
import argparse,json,subprocess,traceback
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import minimize,linprog
from .allocation import minimum_variance
from .engine import simulate,check_calendar
from .exit_replay import RUN,load_events,reconcile_events
from .phase2 import inputs
from .phase3 import save_case
from .lambdamart_paths import sha,write,seal

SOURCE=Path('artifacts/phase3/20261108T135314297444Z');P2=Path('artifacts/phase2/20261108T123253044687Z')
OUT=Path('reports/phase4');COSTS=(0,10,25)

def history(prices,names,date,n=252):
    p=prices.loc[:date,names].tail(n+1)
    if len(p)!=n+1 or not np.isfinite(p.to_numpy()).all() or (p<=0).any().any():raise ValueError('missing trailing allocation/risk history')
    return p.to_numpy()[1:]/p.to_numpy()[:-1]-1

def risks(r,w):
    w=np.asarray(w,float);basket=r@w;negative=np.minimum(basket,0);cov=np.cov(r,rowvar=False,ddof=1)
    tail=basket<=np.sort(basket)[int(np.ceil(.05*len(basket)))-1]
    es=max(0.,float(-basket[tail].mean()));sigma=float(np.sqrt(w@cov@w)*np.sqrt(252))
    down=float(np.sqrt(np.mean(negative[-63:]**2))*np.sqrt(252))
    neg=np.minimum(r,0);q=neg.T@neg/len(r);proxy=float(w@q@w);actual=float(np.mean(negative**2))
    corr=np.corrcoef(r,rowvar=False);v=float(w@cov@w)
    variance_shares=w*(cov@w)/v if v>0 else np.zeros(len(w))
    tail_contrib=-w*r[tail].mean(axis=0)
    return dict(vol=sigma,downside63=down,es95=es,tail_observations=int(tail.sum()),
        mean_correlation=float(np.nanmean(corr[np.triu_indices(len(w),1)])),hhi=float(w@w),
        proxy_negative_moment=proxy,actual_downside_moment=actual,max_variance_share=float(variance_shares.max()),
        variance_shares=variance_shares.tolist(),tail_contributions=tail_contrib.tolist())

def exact_weights(r,minimum=.01,cap=.2):
    n=r.shape[1];equal=np.full(n,1/n);scale=float(np.mean(r**2))
    if scale<=0:raise ValueError('degenerate risk objective')
    objective=lambda w:float(np.mean(np.minimum(r@w,0)**2)/scale)
    gradient=lambda w:2*r.T@np.minimum(r@w,0)/len(r)/scale
    opt=minimize(objective,equal,jac=gradient,bounds=[(minimum,cap)]*n,
        constraints=[dict(type='eq',fun=lambda w:w.sum()-1,jac=lambda w:np.ones(n))],
        method='SLSQP',options=dict(ftol=1e-12,maxiter=1000))
    if not opt.success:raise ValueError('exact downside optimizer: '+opt.message)
    w=opt.x;assert abs(w.sum()-1)<1e-9 and w.min()>=minimum-1e-9 and w.max()<=cap+1e-9
    linear=linprog(gradient(w),A_eq=np.ones((1,n)),b_eq=[1],bounds=[(minimum,cap)]*n,method='highs')
    gap=float(gradient(w)@(w-linear.x));assert linear.success and gap<2e-6
    assert objective(w)<=objective(equal)+1e-10
    return w,dict(objective=objective(w),equal_objective=objective(equal),stationarity_gap=gap)

def schedule_for(prices,base,e2,method):
    e2_by={pd.Timestamp(r['decision']):r for r in e2[:-1]};result=[];evidence=[]
    for row in base[:-1]:
        names=row['top'];n=len(names);equal=np.full(n,1/n);r=history(prices,names,row['decision'])
        original=e2_by[row['decision']]['variant_weights'];ew=np.array([original[s] for s in names]);exposure=1.;meta={}
        if method=='short126':
            rr=r[-126:];z=np.minimum(rr,0);w,meta=minimum_variance(z.T@z/len(z))
        elif method=='cap15':
            z=np.minimum(r,0);w,meta=minimum_variance(z.T@z/len(z),cap=.15)
        elif method=='exact_portfolio':w,meta=exact_weights(r)
        elif method in ('ew_riskmatch','e2_riskmatch'):
            a=risks(r,equal)['vol'];b=risks(r,ew)['vol'];target=min(a,b)
            w=equal if method=='ew_riskmatch' else ew;exposure=target/(a if method=='ew_riskmatch' else b)
            meta=dict(common_trailing_vol=target)
        else:
            w=ew if method=='e2_es2' else equal;values=risks(r,w)
            if method=='vol20':exposure=min(1.,.20/values['vol']) if values['vol'] else 1.
            elif method=='downside14':exposure=min(1.,(.20/np.sqrt(2))/values['downside63']) if values['downside63'] else 1.
            elif method in ('es2','e2_es2'):exposure=min(1.,.02/values['es95']) if values['es95'] else 1.
            else:raise ValueError(method)
        target=dict(zip(names,(w*exposure).tolist()));target['CASH']=1-exposure
        result.append(dict(row,variant_weights=target))
        evidence.append(dict(decision=row['decision'],names=names,conditional_weights=w.tolist(),exposure=exposure,
            history_end=str(row['decision']),history_returns=len(r),**risks(r,w),solver_evidence=meta))
    result.append(dict(base[-1],variant_weights={'CASH':1.}));return result,evidence

def load_schedule(path):
    rows=json.loads(Path(path).read_text())
    for r in rows:
        for key in ('decision','execution'):r[key]=pd.Timestamp(r[key])
    return rows

def etf_panel(folder):
    frames=[];audit=[]
    for ticker in ('SGOV','SHY','IEF','GLD','XLU','SPY'):
        path=folder/(ticker+'.json');data=json.loads(path.read_text())['chart']['result'][0]
        meta=data['meta'];assert meta['currency']=='USD'
        index=pd.to_datetime(data['timestamp'],unit='s',utc=True).tz_convert(meta['exchangeTimezoneName']).normalize().tz_localize(None)
        close=pd.Series(data['indicators']['quote'][0]['close'],index=index)
        adj=pd.Series(data['indicators']['adjclose'][0]['adjclose'],index=index)
        if index.has_duplicates or not index.is_monotonic_increasing or close.isna().any() or adj.isna().any() or (close<=0).any() or (adj<=0).any():raise ValueError('ETF quote gate '+ticker)
        div=pd.Series(0.,index=index)
        for event in data.get('events',{}).get('dividends',{}).values():
            date=pd.Timestamp(event['date'],unit='s',tz='UTC').tz_convert(meta['exchangeTimezoneName']).normalize().tz_localize(None)
            div.loc[date]=event['amount']
        factor=adj/close;error=(factor/factor.shift(1)-1/(1-div/close.shift(1))).abs().max()
        if error>1e-5:raise ValueError('ETF adjustment mismatch '+ticker)
        audit.append(dict(ticker=ticker,rows=len(index),first=str(index[0].date()),last=str(index[-1].date()),currency='USD',
            dividend_events=int(div.ne(0).sum()),split_events=len(data.get('events',{}).get('splits',{})),
            max_adjustment_error=float(error),last_close=float(close.iloc[-1]),sha256=sha(path),
            convention='provider distribution-adjusted return units; not physical share accounting'))
        frames.append(adj.rename(ticker))
    panel=pd.concat(frames,axis=1);check_calendar(panel)
    # One authoritative issuer spot check, not certification of complete history.
    sgov=next(r for r in audit if r['ticker']=='SGOV');assert abs(sgov['last_close']-100.49)<.005
    return panel,audit

def etf_cases(root,prices):
    from .research import summarize
    from .phase3 import extra_metrics
    results=[];checks=[]
    for scope,start,end in [('recent','2023-10-31','2026-09-30'),('stress2022','2021-12-31','2022-12-30')]:
        from .engine import decisions
        # Explicit calendar schedule, no requirement that ETFs pass stock-feature gates.
        dates=prices.groupby(prices.index.to_period('M')).tail(1).index
        dates=dates[(dates>=pd.Timestamp(start))&(dates<=pd.Timestamp(end))]
        base=[dict(decision=d,execution=prices.index[prices.index.get_loc(d)+1],top=['SPY'],eligible=['SPY']) for d in dates]
        for defensive in ('CASH','SGOV','SHY','IEF','GLD','XLU','FULL_SPY'):
            name='SPY_'+defensive;folder=root/'etf'/scope/name;folder.mkdir(parents=True)
            schedule=[]
            for row in base:
                target={'SPY':1.} if defensive=='FULL_SPY' else {'SPY':.5,defensive:.5}
                schedule.append(dict(row,top=[s for s in target if s!='CASH'],eligible=[s for s in target if s!='CASH'],variant_weights=target))
            write(folder/'schedule.json',schedule)
            for bps in COSTS:
                d,t=simulate(prices,schedule,bps,'variant',benchmark='SPY');bench,_=simulate(prices,base,bps,'spy',benchmark='SPY')
                ch=reconcile_events(prices,d,t,bps,[],[]);checks.append(dict(scope=scope,strategy=name,bps=bps,**ch))
                results.append(dict(market='etf',scope=scope,strategy=name,status='COMPLETE',start=str(d.index[0].date()),end=str(d.index[-1].date()),
                    **summarize(d,t,bench,bps),**extra_metrics(d,t)))
                d.to_csv(folder/f'{bps}bps_daily.csv');t.to_csv(folder/f'{bps}bps_trades.csv',index=False)
    write(root/'etf_checks.json',checks);return results

def run():
    root=Path('artifacts/phase4')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);print(root,flush=True)
    frozen={str(p):sha(p) for source in (SOURCE,P2,RUN) for p in source.rglob('*') if p.is_file() and p.name!='.DS_Store'}
    frozen['data/processed/security_exit_terms.json']=sha('data/processed/security_exit_terms.json')
    source=OUT/'source_feasibility';frozen.update({str(p):sha(p) for p in source.iterdir() if p.is_file()})
    write(root/'frozen_hashes.json',frozen);write(root/'registration.json',dict(study='PHASE4-1',parent_git=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        plan_sha256=sha(OUT/'PLAN.md'),source_sha256=sha(Path(__file__)),costs=COSTS,model_training=False,independent_holdout=False))
    (root/'runner_source.py').write_bytes(Path(__file__).read_bytes());(root/'registered_plan.md').write_bytes((OUT/'PLAN.md').read_bytes())
    try:
        prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events();results=[];failures=[]
        from .operational_research import membership
        for market in ('sp500','ndx'):
            members=membership(market,prices)
            for selector in ('frozen_L0','momentum'):
                base=load_schedule(P2/market/selector/'schedule.json')
                e2=load_schedule(SOURCE/market/'allocation'/(selector+'_E2_semivariance')/'10bps_schedule.json')
                methods=['short126','cap15','exact_portfolio','ew_riskmatch','e2_riskmatch','vol20','downside14','es2']
                if selector=='frozen_L0':methods.append('e2_es2')
                for method in methods:
                    schedule,evidence=schedule_for(prices,base,e2,method)
                    a,b=save_case(root,market,'stock',selector+'_'+method,schedule,prices,members,events,kind='variant')
                    results+=a;failures+=b;write(root/market/'stock'/(selector+'_'+method)/'weight_evidence.json',evidence)
            print('FINISHED',market,flush=True)
        try:
            panel,audit=etf_panel(source);panel.to_csv(root/'etf_adjusted_units.csv.gz');pd.DataFrame(audit).to_csv(root/'etf_audit.csv',index=False)
            results+=etf_cases(root,panel)
        except (ValueError,AssertionError,KeyError) as exc:
            (root/'etf_failure.txt').write_text(traceback.format_exc());failures.append(dict(scope='etf',status='BLOCKED_SOURCE_GATE',error=str(exc)))
        pd.DataFrame(results).to_csv(root/'comparison.csv',index=False);write(root/'failures.json',failures)
        assert all(sha(p)==h for p,h in frozen.items())
        seal(root,'EXECUTED_PENDING_REVIEW',complete_ledgers=len(results),blocked_cases=len(failures))
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc());seal(root,'FAILED',error=repr(exc));raise
    return root

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['run','review']);p.add_argument('path',nargs='?');a=p.parse_args()
    if a.command=='run':run()
    else:
        from .phase4_review import review
        review(Path(a.path))
