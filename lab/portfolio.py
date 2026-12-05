"""Hypothetical portfolio analysis. All weights are fractions, all prices adjusted closes."""
from __future__ import annotations
from dataclasses import dataclass
import math
import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf
from .engine import returns,EvaluationError,residuals
from .data import sessions

from .accounting import CASH, WEIGHT_TOL as TOL, canonical_weights, execute
EXAMPLE={'AAPL':.2,'MSFT':.2,'NVDA':.2,'JPM':.2,'JNJ':.2}

def validate_weights(rows,universe):
    """Accept [(ticker, fraction), ...]. Duplicate entries fail explicitly."""
    out={}
    for ticker,weight in rows:
        ticker=str(ticker).upper().strip()
        if ticker in out:raise ValueError(f'duplicate ticker {ticker}; merge explicitly')
        if ticker not in set(universe)|{CASH}:raise ValueError(f'unknown ticker {ticker}')
        try:w=float(weight)
        except (TypeError,ValueError):raise ValueError(f'non-numeric weight for {ticker}') from None
        if not np.isfinite(w) or w<0:raise ValueError(f'invalid weight for {ticker}')
        out[ticker]=w
    stocks={s:w for s,w in out.items() if s!=CASH and w>0}
    if not 1<=len(stocks)<=20:raise ValueError('portfolio needs 1–20 positive stock holdings')
    if abs(sum(out.values())-1)>TOL:raise ValueError(f'weights sum to {sum(out.values()):.8f}, expected 1; use explicit normalise action')
    return canonical_weights(out)

def normalise_weights(rows):
    total=sum(float(w) for _,w in rows)
    if not np.isfinite(total) or total<=0:raise ValueError('cannot normalise nonpositive/nonfinite total')
    return [(s,float(w)/total) for s,w in rows]

def change_weights(before,action,ticker=None,amount=None,method=None,source=None,replacement=None):
    """Explicit funding/destination. Works in fractions; validate result separately."""
    b=dict(before);a=dict(b);cash=a.get(CASH,0.)
    if action=='add':
        if ticker in a and a[ticker]>0:raise ValueError('ticker already held; use reweight')
        if amount is None or not 0<float(amount)<=1:raise ValueError('invalid added weight')
        amount=float(amount)
        if method=='proportional':
            stocks=[s for s,w in a.items() if s!=CASH and w>0];total=sum(a[s] for s in stocks)
            if amount>total+1e-12:raise ValueError('insufficient stock allocation')
            for s in stocks:a[s]-=amount*a[s]/total
        elif method=='one_holding':
            if source==ticker or source not in a or source==CASH or a[source]<amount:raise ValueError('invalid/insufficient funding holding')
            a[source]-=amount
        elif method=='cash':
            if cash<amount:raise ValueError('insufficient cash')
            a[CASH]=cash-amount
        else:raise ValueError('select proportional, one_holding or cash funding')
        a[ticker]=amount
    elif action=='remove':
        if ticker not in a or ticker==CASH:raise ValueError('holding not present')
        freed=a.pop(ticker)
        if method=='cash':a[CASH]=cash+freed
        elif method=='proportional':
            stocks=[s for s,w in a.items() if s!=CASH and w>0];total=sum(a[s] for s in stocks)
            if not stocks:raise ValueError('cannot remove last stock into proportional allocation')
            for s in stocks:a[s]+=freed*a[s]/total
        else:raise ValueError('select cash or proportional destination')
    elif action=='replace':
        if ticker not in a or ticker==CASH or replacement in a:raise ValueError('invalid replacement')
        a[replacement]=a.pop(ticker)
    elif action=='reweight':
        if ticker not in a or amount is None:raise ValueError('ticker/target weight required')
        if not np.isfinite(float(amount)) or not 0<=float(amount)<=1:raise ValueError('target weight must be between zero and one')
        if method!='cash' and method!='one_holding':raise ValueError('select funding/destination')
        delta=float(amount)-a[ticker]
        funding=CASH if method=='cash' else source
        if funding==CASH:a.setdefault(CASH,0.)
        if funding is None or funding==ticker or funding not in a:raise ValueError('funding holding unavailable')
        if a[funding]<delta-1e-12:raise ValueError('insufficient allocation')
        a[funding]-=delta;a[ticker]=float(amount)
    else:raise ValueError('unknown action')
    result={s:max(0.,w) for s,w in a.items() if w>1e-12}
    if abs(sum(result.values())-sum(b.values()))>1e-10:raise AssertionError('allocation not conserved')
    return result

def _covariance(sample,estimator):
    if estimator=='Ledoit-Wolf':return LedoitWolf(store_precision=False,assume_centered=False).fit(sample).covariance_
    if estimator=='sample':return np.cov(sample,rowvar=False,ddof=1).reshape((sample.shape[1],sample.shape[1]))
    raise ValueError('estimator must be Ledoit-Wolf or sample')

def risk_from_covariance(cov,weights):
    w=np.asarray(weights,dtype=float);cov=np.asarray(cov,dtype=float)
    v=float(w@cov@w)
    if v<0 and abs(v)<1e-16:v=0
    if v<0:raise ValueError('negative portfolio variance')
    volatility=math.sqrt(252*v)
    components=252*w*(cov@w)/volatility if volatility>1e-15 else np.zeros_like(w)
    shares=components/volatility if volatility>1e-15 else np.zeros_like(w)
    if abs(components.sum()-volatility)>1e-10:raise AssertionError('risk contributions do not reconcile')
    return volatility,components,shares

def risk_estimate(prices,weights,asof,window=252,estimator='Ledoit-Wolf',union=None):
    if window not in (126,252):raise ValueError('window must be 126 or 252')
    securities=sorted(set(union or [])|{s for s,w in weights.items() if s!=CASH and w>0})
    if not securities:raise ValueError('no stocks')
    # Tail of an exchange-session aligned panel; common complete rows across union.
    p=prices.loc[:pd.Timestamp(asof)]
    if len(p)<window+1:raise EvaluationError('insufficient exchange sessions for complete daily returns')
    x=returns(p[securities]).tail(window)
    sample=x.dropna()
    minimum=math.ceil(.9*window)
    if len(sample)<minimum:raise EvaluationError(f'common observations {len(sample)}/{window}; required {minimum}')
    cov=_covariance(sample.to_numpy(),estimator)
    w=np.array([weights.get(s,0.) for s in securities])
    vol,component,share=risk_from_covariance(cov,w)
    return dict(securities=securities,weights=w,covariance=cov,volatility=vol,components=component,
                shares=share,n=len(sample),excluded_dates=window-len(sample),window_start=x.index[0],
                window_end=x.index[-1],sample_dates=sample.index,estimator=estimator,window=window)

def market_checks(prices,tickers,asof,window=126):
    x=returns(prices.loc[:pd.Timestamp(asof),list(dict.fromkeys([*tickers,'SPY']))]).tail(window)
    rows=[]
    for ticker in tickers:
        sample=x[[ticker,'SPY']].dropna();n=len(sample)
        if n<math.ceil(.9*window):
            rows.append(dict(ticker=ticker,n=n,status='insufficient aligned observations'));continue
        stock=sample[ticker].to_numpy();market=sample.SPY.to_numpy()
        if sample.SPY.var()<=1e-20:
            rows.append(dict(ticker=ticker,n=n,status='SPY variance insufficient'));continue
        design=np.column_stack([np.ones(n),market])
        alpha_ref,beta_ref=np.linalg.lstsq(design,stock,rcond=None)[0]
        beta=sample[ticker].cov(sample.SPY)/sample.SPY.var()
        alpha=sample[ticker].mean()-beta*sample.SPY.mean()
        residual=stock-alpha-beta*market
        residual_ref=stock-design@np.array([alpha_ref,beta_ref])
        rows.append(dict(ticker=ticker,status='available',start=str(sample.index[0].date()),
                         end=str(sample.index[-1].date()),n=n,beta=beta,intercept=alpha,
                         residual_sd=float(np.std(residual,ddof=1)),
                         beta_reference=beta_ref,intercept_reference=alpha_ref,
                         max_difference=float(max(abs(beta-beta_ref),abs(alpha-alpha_ref),
                                                  np.max(abs(residual-residual_ref))))))
    return pd.DataFrame(rows)

def concentration(weights,sectors=None):
    stocks=sorted((w for s,w in weights.items() if s!=CASH and w>0),reverse=True)
    hhi=sum(w*w for w in weights.values()) # includes cash as one allocation bucket
    groups={}
    if sectors:
        for s,w in weights.items():
            if s!=CASH:groups[sectors.get(s,'Unverified')]=groups.get(sectors.get(s,'Unverified'),0)+w
    return dict(largest=stocks[0] if stocks else 0,top_three=sum(stocks[:3]),cash=weights.get(CASH,0.),
                hhi=hhi,effective_count=1/hhi if hhi else np.nan,sector_weights=groups)

def trade(pre_equity,old_stock_values,target,bps):
    """Post-cost targets include cash; cost applies to stocks only."""
    return execute(pre_equity,old_stock_values,target,bps)

def replay(prices,weights,start,end,bps=10,value=10000):
    """Current-holdings historical replay, one entry close, no later trades, cash earns 0%."""
    if not np.isfinite(value) or value<=0:raise ValueError('positive finite illustrative value required')
    stocks=[s for s in weights if s!=CASH and weights[s]>0]
    panel=prices.loc[pd.Timestamp(start):pd.Timestamp(end),stocks]
    if len(panel)<2:raise EvaluationError('at least two actual sessions required')
    if panel.isna().any().any() or (panel<=0).any().any():raise EvaluationError('missing held price in replay; no invented exit')
    entry=panel.iloc[0]
    order=trade(1.,{},weights,bps)
    shares={s:order['stock_values'][s]/entry[s] for s in stocks}
    cash=order['cash'];wealth=order['post'];rows=[];contributions=[];previous=entry
    rows.append(dict(date=panel.index[0],equity=wealth,cash=cash,cost=order['cost']))
    contributions.append({'date':panel.index[0],**{s:0. for s in stocks},CASH:0.,'COST':-order['cost'],'net':-order['cost']})
    for date,row in panel.iloc[1:].iterrows():
        pnl={s:shares[s]*(row[s]-previous[s]) for s in stocks}
        net=sum(pnl.values())/wealth
        attribution={s:pnl[s]/wealth for s in stocks}
        attribution.update({CASH:0.,'COST':0.,'net':net,'date':date})
        next_wealth=wealth+sum(pnl.values())
        if abs(sum(attribution[s] for s in stocks)+attribution['COST']-net)>1e-12:raise AssertionError('daily attribution mismatch')
        rows.append(dict(date=date,equity=next_wealth,cash=cash,cost=0.))
        contributions.append(attribution)
        wealth=next_wealth;previous=row
    daily=pd.DataFrame(rows).set_index('date');attribution=pd.DataFrame(contributions).set_index('date')
    # Currency P&L divided by initial wealth gives exact total-period additive contribution.
    period={s:shares[s]*(panel.iloc[-1][s]-entry[s]) for s in stocks}
    period={s:v for s,v in period.items()}|{CASH:0.,'COST':-order['cost']}
    if abs(sum(period.values())-(wealth-1))>1e-12:raise AssertionError('period attribution mismatch')
    return dict(daily=daily,attribution=attribution,period_attribution=period,trade=order,
                shares=shares,first=panel.index[0],last=panel.index[-1],value=value)

def monthly_attribution(replay_result):
    daily=replay_result['daily'];fraction=replay_result['attribution']
    previous=daily.equity.shift(1).fillna(1.)
    pnl=fraction.drop(columns=['net']).mul(previous,axis=0)
    rows=[]
    for period,group in pnl.groupby(pnl.index.to_period('M')):
        first=group.index[0];last=group.index[-1]
        start_wealth=previous.loc[first];finish=daily.equity.loc[last]
        parts=(group.sum()/start_wealth).to_dict()
        if abs(sum(parts.values())-(finish/start_wealth-1))>1e-11:
            raise AssertionError('monthly linked P&L attribution mismatch')
        rows.append(dict(month=str(period),start=first,end=last,return_net=finish/start_wealth-1,**parts))
    return pd.DataFrame(rows).set_index('month')

def strategy_monthly_attribution(daily):
    """Link strategy daily currency P&L, including trading costs, by calendar month."""
    cols=[c for c in daily if c.startswith('contrib_')]
    fractions=daily[cols].fillna(0).rename(columns=lambda s:s.removeprefix('contrib_'))
    fractions['net']=daily.net_return
    return monthly_attribution(dict(daily=daily,attribution=fractions))

def downside(daily):
    eq=daily.equity
    baseline=pd.Series([1.],index=[eq.index[0]-pd.Timedelta(days=1)])
    wealth=pd.concat([baseline,eq]);ret=wealth.pct_change(fill_method=None).dropna()
    if ret.empty:raise EvaluationError('no returns')
    k=math.ceil(.05*len(ret));es=float(np.sort(ret.to_numpy())[:k].mean())
    peak=wealth.cummax();drawdown=wealth/peak-1
    months=[]
    for month,group in eq.groupby(eq.index.to_period('M')):
        expected=sessions(month.start_time,month.end_time.normalize())
        if not group.index.equals(expected):continue  # only complete XNYS months
        if group.index[0]!=eq.index[0]:
            before=eq.loc[:group.index[0]].iloc[-2]
        else:before=1.
        months.append((month,group.iloc[-1]/before-1))
    episodes=[];active=None;peak_date=wealth.index[0]
    for date,dd in drawdown.iloc[1:].items():
        if dd<0:
            if active is None:active=dict(peak_date=peak_date,trough_date=date,depth=dd)
            elif dd<active['depth']:active.update(trough_date=date,depth=dd)
        elif active is not None:
            active.update(recovery_date=date,recovered=True,
                          underwater_sessions=int((drawdown.loc[active['peak_date']:date]<0).sum()),
                          calendar_days=(date-active['peak_date']).days)
            episodes.append(active);active=None
        if dd==0:peak_date=date
    if active is not None:
        active.update(recovery_date=None,recovered=False,
                      underwater_sessions=int((drawdown.loc[active['peak_date']:]<0).sum()),
                      calendar_days=(wealth.index[-1]-active['peak_date']).days)
        episodes.append(active)
    ordered=sorted(episodes,key=lambda x:x['depth'])[:5]
    years=(eq.index[-1]-eq.index[0]).days/365.25
    return dict(total=float(eq.iloc[-1]-1),annualised=float(eq.iloc[-1]**(1/years)-1) if years>0 else np.nan,
                annual_vol=float(ret.std()*np.sqrt(252)),max_drawdown=float(drawdown.min()),
                worst_daily=float(ret.min()),worst_month=float(min((v for _,v in months),default=np.nan)),
                current_drawdown=float(drawdown.iloc[-1]),expected_shortfall_signed=es,es_n=len(ret),es_k=k,
                longest_underwater_sessions=max((e['underwater_sessions'] for e in episodes),default=0),
                drawdown=drawdown.iloc[1:],episodes=ordered,monthly=pd.Series(dict(months)))

def compare(prices,before,after,asof,window=252,bps=10,value=10000,estimator='Ledoit-Wolf'):
    union=sorted((set(before)|set(after))-{CASH})
    a=risk_estimate(prices,before,asof,window,estimator,union)
    b=risk_estimate(prices,after,asof,window,estimator,union)
    if not a['sample_dates'].equals(b['sample_dates']):raise AssertionError('before/after sample mismatch')
    first,last=a['sample_dates'][0],a['sample_dates'][-1]
    if prices.loc[first:last,union].isna().any().any():
        raise EvaluationError('risk estimate available, but replay requires every held session in the shared window')
    old=replay(prices,before,first,last,bps=0,value=value)
    new=replay(prices,after,first,last,bps=0,value=value)
    old_down=downside(old['daily']);new_down=downside(new['daily'])
    old_value={s:before.get(s,0)*value for s in union}
    hypothetical=trade(value,old_value,after,bps)
    return dict(before=a,after=b,before_concentration=concentration(before),after_concentration=concentration(after),
                before_downside=old_down,after_downside=new_down,before_replay=old,after_replay=new,
                trades=hypothetical,asof=pd.Timestamp(asof),window=window)

def inverse_vol_weights(prices,selected,decision,cap=.2,window=126):
    x=returns(prices.loc[:pd.Timestamp(decision),selected]).tail(window)
    if len(x)!=window:raise EvaluationError('insufficient inverse-volatility history')
    std={s:x[s].dropna().std() for s in selected if x[s].notna().sum()>=math.ceil(.9*window)}
    if len(std)!=len(selected) or any(not np.isfinite(v) or v<=1e-12 for v in std.values()):
        raise EvaluationError('invalid selected stock volatility; no replacement')
    if cap*len(selected)<1-1e-12:raise ValueError('weight cap infeasible')
    strength={s:1/v for s,v in std.items()};remaining=set(selected);weights={};left=1.
    while remaining:
        total=sum(strength[s] for s in remaining)
        capped={s for s in remaining if left*strength[s]/total>cap+1e-14}
        if not capped:
            for s in remaining:weights[s]=left*strength[s]/total
            break
        for s in capped:weights[s]=cap;left-=cap
        remaining-=capped
    return weights
