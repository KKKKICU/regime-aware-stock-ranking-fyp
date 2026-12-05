"""Pure, chronological calculations. Input prices are adjusted close on XNYS sessions."""
from __future__ import annotations
import hashlib
import numpy as np
import pandas as pd
from .data import sessions
from .accounting import execute

class EvaluationError(RuntimeError): pass

def returns(prices):
    return prices.pct_change(fill_method=None).replace([np.inf,-np.inf],np.nan)

def residuals(x,m):
    aligned=pd.concat([x,m],axis=1).dropna(); out=pd.Series(np.nan,index=x.index,dtype=float)
    if len(aligned)<3 or aligned.iloc[:,1].var()<=1e-20:return out
    beta=aligned.iloc[:,0].cov(aligned.iloc[:,1])/aligned.iloc[:,1].var()
    alpha=aligned.iloc[:,0].mean()-beta*aligned.iloc[:,1].mean()
    out.loc[aligned.index]=aligned.iloc[:,0]-alpha-beta*aligned.iloc[:,1]
    return out

def discover(r, selected, asof=None, window=126, market='SPY'):
    if window not in (63,126,252):raise ValueError('unsupported window')
    x=r.loc[:pd.Timestamp(asof)].tail(window) if asof is not None else r.tail(window)
    if len(x)<window or selected not in x or market not in x:return pd.DataFrame()
    minimum=int(np.ceil(.9*window)); rows=[]
    for c in x.columns:
        if c in (selected,market):continue
        pair=x[[selected,c]].dropna()
        if len(pair)<minimum or min(pair.std())<1e-12:continue
        triple=x[[selected,c,market]].dropna()
        adj=np.nan
        if len(triple)>=minimum and triple[market].std()>1e-12:
            a=residuals(triple[selected],triple[market]);b=residuals(triple[c],triple[market])
            if min(a.std(),b.std())>1e-12:adj=a.corr(b)
        rows.append(dict(ticker=c,pearson=pair.iloc[:,0].corr(pair.iloc[:,1]),
                         spearman=pair.iloc[:,0].corr(pair.iloc[:,1],method='spearman'),
                         market_adjusted=adj,pair_n=len(pair),market_n=len(triple),
                         coverage=len(pair)/window,start=x.index[0],end=x.index[-1]))
    return pd.DataFrame(rows).sort_values(['pearson','ticker'],ascending=[False,True]).reset_index(drop=True) if rows else pd.DataFrame()

def rolling_pair(r,a,b,window=126,step=21):
    rows=[]
    for stop in range(window,len(r)+1,step):
        sub=discover(r.iloc[:stop][[a,b,'SPY']],a,window=window)
        rows.append(dict(date=r.index[stop-1],raw=sub.iloc[0].pearson if len(sub) else np.nan,
                         adjusted=sub.iloc[0].market_adjusted if len(sub) else np.nan,
                         pair_n=sub.iloc[0].pair_n if len(sub) else 0))
    return pd.DataFrame(rows)

def _features_one(p,spy,ticker):
    x=p[ticker].iloc[-253:];m=spy.iloc[-253:]
    if len(x)!=253 or not np.isfinite(x).all() or not np.isfinite(m).all() or (x<=0).any():return None
    r=x.pct_change(fill_method=None).iloc[1:]; mr=m.pct_change(fill_method=None).iloc[1:]
    if r.isna().any() or mr.isna().any():return None
    v=mr.iloc[-126:].var()
    if v<=1e-20:return None
    beta=r.iloc[-126:].cov(mr.iloc[-126:])/v
    resid=residuals(r.iloc[-126:],mr.iloc[-126:]).dropna()
    return dict(ticker=ticker,mom1=x.iloc[-1]/x.iloc[-22]-1,mom3=x.iloc[-1]/x.iloc[-64]-1,
        mom6=x.iloc[-1]/x.iloc[-127]-1,mom12_1=x.iloc[-22]/x.iloc[0]-1,
        ma50=x.iloc[-1]/x.iloc[-50:].mean()-1,ma200=x.iloc[-1]/x.iloc[-200:].mean()-1,
        vol63=r.iloc[-63:].std()*np.sqrt(252),vol252=r.std()*np.sqrt(252),
        downside63=np.sqrt(np.mean(np.minimum(r.iloc[-63:],0)**2))*np.sqrt(252),
        drawdown252=-(x/x.cummax()-1).min(),beta126=beta,idio126=resid.std()*np.sqrt(252))

FEATURES=['mom1','mom3','mom6','mom12_1','ma50','ma200','vol63','vol252','downside63','drawdown252','beta126','idio126']
def feature_frame(p,asof,benchmark='SPY',candidates=None):
    """Vectorized unchanged trailing features; no observations after asof."""
    x=p.loc[:pd.Timestamp(asof)].tail(253)
    if benchmark not in x or len(x)<253:return pd.DataFrame()
    names=[s for s in x if s!=benchmark and (candidates is None or s in candidates)]
    m=x[benchmark]
    if not np.isfinite(m).all() or (m<=0).any():return pd.DataFrame()
    x=x[names];x=x.loc[:,np.isfinite(x).all() & (x>0).all()]
    if x.empty:return pd.DataFrame()
    r=x.pct_change(fill_method=None).iloc[1:];mr=m.pct_change(fill_method=None).iloc[1:]
    v=mr.iloc[-126:].var()
    if v<=1e-20:return pd.DataFrame()
    rr=r.iloc[-126:];mm=mr.iloc[-126:]
    beta=rr.sub(rr.mean()).mul(mm-mm.mean(),axis=0).sum()/(125*v)
    resid=rr.sub(rr.mean()).sub(pd.DataFrame(np.outer(mm-mm.mean(),beta),index=rr.index,columns=rr.columns))
    out=pd.DataFrame(dict(mom1=x.iloc[-1]/x.iloc[-22]-1,mom3=x.iloc[-1]/x.iloc[-64]-1,
        mom6=x.iloc[-1]/x.iloc[-127]-1,mom12_1=x.iloc[-22]/x.iloc[0]-1,
        ma50=x.iloc[-1]/x.iloc[-50:].mean()-1,ma200=x.iloc[-1]/x.iloc[-200:].mean()-1,
        vol63=r.iloc[-63:].std()*np.sqrt(252),vol252=r.std()*np.sqrt(252),
        downside63=np.sqrt(np.minimum(r.iloc[-63:],0).pow(2).mean())*np.sqrt(252),
        drawdown252=-(x/x.cummax()-1).min(),beta126=beta,idio126=resid.std()*np.sqrt(252)))
    out.index.name='ticker'
    return out.sort_index()


def ranking(p,asof,membership=None,benchmark='SPY'):
    candidates=None
    if membership is not None:
        membership.require_valid();candidates=membership.members(asof)
    out=feature_frame(p,asof,benchmark,candidates)
    if out.empty:return out
    q=lambda c,reverse=False: (-out[c] if reverse else out[c]).rank(pct=True,method='average')
    out['momentum']=sum(q(c) for c in ['mom3','mom6','mom12_1'])/3
    out['trend']=(q('ma50')+q('ma200'))/2
    out['downside']=q('downside63',True);out['volatility']=q('vol63',True);out['drawdown']=q('drawdown252',True)
    out['score']=sum(out[c]*w for c,w in [('momentum',.50),('trend',.20),('downside',.15),('volatility',.10),('drawdown',.05)])
    return out.sort_values(['score','ticker'],ascending=[False,True])

def check_calendar(p):
    if p.empty or not p.index.is_monotonic_increasing or p.index.has_duplicates:
        raise EvaluationError('price panel must have unique ascending exchange sessions')
    if not p.index.equals(sessions(p.index[0],p.index[-1])):
        raise EvaluationError('missing or unexpected exchange session; no execution substitution')

def decisions(p,start=None,end=None,top=10,membership=None,benchmark='SPY'):
    check_calendar(p)
    dates=[d for d in p.groupby(p.index.to_period('M')).tail(1).index
           if d==sessions(d.to_period('M').start_time,d.to_period('M').end_time.normalize())[-1]]
    out=[];started=False
    for d in dates:
        if start is not None and d<pd.Timestamp(start):continue
        if end is not None and d>pd.Timestamp(end):continue
        i=p.index.get_loc(d)
        if i+1==len(p):continue
        if membership is not None and not membership.start<=d<=membership.end:continue
        rank=ranking(p,d,membership,benchmark)
        if len(rank)<top:
            if started:raise EvaluationError(f'{d.date()} insufficient ranking candidates after evaluation began')
            continue
        out.append(dict(decision=d,execution=p.index[i+1],top=rank.index[:top].tolist(),eligible=rank.index.tolist(),
                        **({'index_members':sorted(membership.members(d))} if membership is not None else {})))
        started=True
    return out

def monthly_labels(p,schedule,benchmark='SPY'):
    """Observed stock minus SPY return, execution close to next execution close."""
    rows=[]
    for d,nxt in zip(schedule[:-1],schedule[1:]):
        a,b=d['execution'],nxt['execution']
        interval=p.loc[a:b]
        if interval[benchmark].isna().any():raise EvaluationError(f'{a.date()} to {b.date()}: missing SPY')
        benchmark_return=interval[benchmark].iloc[-1]/interval[benchmark].iloc[0]-1
        for s in d['eligible']:
            if interval[s].isna().any():
                rows.append(dict(decision=d['decision'],execution=a,label_end=b,ticker=s,target=np.nan,reason='missing held price'))
            else:
                value=interval[s].iloc[-1]/interval[s].iloc[0]-1-benchmark_return
                rows.append(dict(decision=d['decision'],execution=a,label_end=b,ticker=s,target=value,reason=''))
    return pd.DataFrame(rows)

def purge_labels(labels,boundary):
    """Strictly earlier endpoint only, including for training a model at a boundary."""
    return labels.loc[labels.label_end<pd.Timestamp(boundary)].copy()

def self_financing(pre_equity,old_value,target,bps):
    """Solve E = pre_equity - rate * sum(abs(target_i*E-old_i))."""
    if 'CASH' in target:raise ValueError('stock-only wrapper does not accept CASH')
    result=execute(pre_equity,old_value,target,bps)
    return result['post'],result['cost'],result['buys']+result['sells'],result['stock_values']

def simulate(p,schedule,bps=10,kind='top',membership=None,benchmark='SPY',exit_events=None,exit_journal=None):
    """Daily share ledger. Missing held prices stop evaluation; returns no skipped months."""
    check_calendar(p)
    from .exit_accounting import ExitBook
    exit_book=ExitBook(exit_events or [])
    if kind not in ('top','universe','variant','spy'):raise ValueError('unknown portfolio kind')
    if len(schedule)<2:return pd.DataFrame(),pd.DataFrame()
    for d in schedule:
        if membership is not None:
            membership.require_valid()
            allowed=membership.members(d['decision'])
            requested=set(d['eligible'])|set(d['top'])| (set(d.get('variant_weights',{}))-{'CASH'})
            if not requested<=allowed:raise EvaluationError('nonmember in ranking or allocation schedule')
        expected=sessions(d['decision'],d['decision']+pd.Timedelta(days=10))[1]
        if d['execution']!=expected:raise EvaluationError('execution must be next exchange session close')
    if any(a['execution']>=b['execution'] for a,b in zip(schedule,schedule[1:])):
        raise EvaluationError('schedule must be strictly chronological')
    # Last execution is the mark-to-market endpoint for the prior month; no final liquidation.
    orders={d['execution']:d for d in schedule[:-1]}; shares={};cash=1.;equity=1.;rows=[];trades=[];previous_date=None
    first=schedule[0]['execution']
    last=schedule[-1]['execution']
    for date in p.loc[first:last].index:
        prior_shares=dict(shares);event_pnl={};consumed=set()
        try:
            shares,cash,event_pnl,consumed=exit_book.apply(date,previous_date,shares,cash,p)
        except ValueError as exc:
            error=EvaluationError(str(exc));error.last_verified_equity=equity;raise error from exc
        if exit_journal is not None:
            exit_journal[:]=exit_book.journal
        needed=set(shares)
        if date in orders:
            d=orders[date]
            wanted=(d['top'] if kind=='top' else d['eligible'] if kind=='universe' else
                    list(d['variant_weights']) if kind=='variant' else [benchmark])
            terminated=[s for s in wanted if exit_book.terminated(s,date)]
            if terminated:
                error=EvaluationError(f'{date.date()} scheduled purchase of terminated security: {terminated}')
                error.last_verified_equity=equity;error.blocked_securities=terminated;error.failure_date=str(date.date())
                raise error
            needed.update(s for s in wanted if s!='CASH')
        missing=[s for s in needed if s not in p or not np.isfinite(p.at[date,s]) or p.at[date,s]<=0]
        if missing:
            error=EvaluationError(f'{date.date()} missing held/execution price: {missing}')
            error.last_verified_equity=equity;error.blocked_securities=sorted(missing);error.failure_date=str(date.date())
            error.last_marked_capital={s:prior_shares.get(s,0.)*float(p.at[previous_date,s]) if previous_date is not None and s in prior_shares else 0. for s in missing}
            raise error
        start_equity=equity
        pnl={s:units*(p.at[date,s]-p.at[previous_date,s]) for s,units in prior_shares.items() if s not in consumed} if previous_date is not None else {}
        for s,value in event_pnl.items():pnl[s]=pnl.get(s,0.)+value
        pre=cash+sum(shares[s]*p.at[date,s] for s in shares)
        cost=0.
        if date in orders:
            d=orders[date];chosen=d['top'] if kind=='top' else d['eligible'] if kind=='universe' else list(d['variant_weights']) if kind=='variant' else [benchmark]
            target=d['variant_weights'] if kind=='variant' else {s:1/len(chosen) for s in chosen}
            old={s:shares[s]*p.at[date,s] for s in shares}
            order=execute(pre,old,target,bps)
            post,cost,traded,allocated=order['post'],order['cost'],order['buys']+order['sells'],order['stock_values']
            pre_cash=cash;cash=order['cash']
            shares={s:v/p.at[date,s] for s,v in allocated.items()}
            preweights={s:v/pre for s,v in old.items()}
            half_l1=order['half_l1']
            trades.append(dict(decision=d['decision'],date=date,pre_equity=pre,post_equity=post,cost=cost,
                               gross_traded_notional=traded,traded_over_pre_equity=traded/pre,half_l1=half_l1,
                               max_target_weight=max(target.values()),holdings=','.join(chosen),
                               half_l1_including_cash=order['half_l1_including_cash'],pre_cash=pre_cash,post_cash=cash,
                               target_weights=__import__('json').dumps(target,sort_keys=True),
                               pre_stock_values=__import__('json').dumps(old,sort_keys=True),
                               post_stock_values=__import__('json').dumps(allocated,sort_keys=True)))
            equity=post
        else:equity=pre
        contribution={f'contrib_{s}':float(v/start_equity) for s,v in pnl.items()}
        contribution['contrib_COST']=-cost/start_equity
        contribution['contrib_CASH']=0.
        contribution['net_return']=equity/start_equity-1
        if abs(sum(contribution[k] for k in contribution if k.startswith('contrib_'))-contribution['net_return'])>1e-10:
            raise EvaluationError('daily return attribution does not reconcile')
        rows.append(dict(date=date,equity=equity,cash=cash,**contribution))
        previous_date=date
    return pd.DataFrame(rows).set_index('date'),pd.DataFrame(trades)

def metrics(daily):
    if daily.empty:return {}
    equity=pd.concat([pd.Series([1.],index=[daily.index[0]-pd.Timedelta(days=1)]),daily.equity])
    r=daily['net_return'] if 'net_return' in daily else daily.equity/daily.equity.shift(1).fillna(1.)-1
    expected=daily.equity/daily.equity.shift(1).fillna(1.)-1
    if not np.allclose(r,expected,rtol=0,atol=1e-10):raise EvaluationError('return ledger disagrees with wealth')
    years=(daily.index[-1]-daily.index[0]).days/365.25
    return dict(total=float(daily.equity.iloc[-1]-1),cagr=float(daily.equity.iloc[-1]**(1/years)-1) if years>0 else np.nan,
                annual_vol=float(r.std()*np.sqrt(252)),max_drawdown=float((equity/equity.cummax()-1).min()),
                sessions=len(daily))

def persistence(r,selected,window=126,horizon=63,step=63,seed=42,mode='raw'):
    """Boundary-level experiment; 100 size-five random sets, fixed seed."""
    rng=np.random.default_rng(seed);rows=[]
    col='pearson' if mode=='raw' else 'market_adjusted';previous=None
    for stop in range(window,len(r)-horizon+1,step):
        found=discover(r.iloc[:stop],selected,window=window)
        if found.empty:continue
        found=found.dropna(subset=[col])
        top=found[found[col]>0].nlargest(5,col).ticker.tolist()
        negative=found[found[col]<0].nsmallest(5,col).ticker.tolist()
        if len(top)<5 or len(found)<10:continue
        rest=[s for s in found.ticker if s not in top]
        sets=[('top_positive',top),('top_negative',negative),('all',found.ticker.tolist())]
        sets.extend(('random',list(rng.choice(rest,size=5,replace=False))) for _ in range(100))
        future=discover(r.iloc[stop:stop+horizon],selected,window=63)
        future=future.set_index('ticker') if not future.empty else pd.DataFrame(index=pd.Index([],name='ticker'))
        current=found.set_index('ticker');boundary=r.index[stop-1]
        jac=np.nan if previous is None else len(set(top)&set(previous))/len(set(top)|set(previous));previous=top
        for rep,(group,names) in enumerate(sets):
            for ticker in names:
                later=future.at[ticker,col] if ticker in future.index else np.nan
                before=current.at[ticker,col]
                rows.append(dict(boundary=boundary,group=group,rep=rep,ticker=ticker,discovery=before,
                                 evaluation=later,change=later-before if pd.notna(later) else np.nan,
                                 sign_persisted=np.sign(later)==np.sign(before) if pd.notna(later) else np.nan,
                                 evaluation_n=future.at[ticker,'pair_n'] if ticker in future.index else 0,
                                 jaccard=jac if group=='top_positive' else np.nan))
    return pd.DataFrame(rows)

def block_interval(period_values,block=2,reps=1000,seed=42):
    x=np.asarray(period_values,dtype=float);x=x[np.isfinite(x)]
    if len(x)<2:return (np.nan,np.nan)
    rng=np.random.default_rng(seed);means=[]
    for _ in range(reps):
        starts=rng.integers(0,len(x),size=int(np.ceil(len(x)/block)))
        take=np.concatenate([x[np.arange(s,s+block)%len(x)] for s in starts])[:len(x)]
        means.append(take.mean())
    return tuple(np.quantile(means,[.025,.975]))
