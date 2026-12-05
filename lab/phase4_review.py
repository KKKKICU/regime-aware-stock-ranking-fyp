"""Independent old-E2 attribution and new portfolio/ETF ledger verification."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import linprog
from .phase4 import OUT,SOURCE,P2,RUN,history,risks,exact_weights,etf_panel,load_schedule
from .lambdamart_paths import sha,write,seal
from .exit_replay import load_events,reconcile_events
from .engine import simulate
from .exit_accounting import ExitBook
from .operational_research import membership
from .phase3_review import read,monthly_returns
from .lseg import attribution_from_ledger

def verify_ledgers(root,prices,events,etf):
    rows=[];orders=[]
    comparison=read(root/'comparison.csv')
    for (market,scope,name),records in comparison.groupby(['market','scope','strategy'],sort=True):
        folder=root/market/scope/name;p=etf if market=='etf' else prices
        for row in records.itertuples():
            bps=int(row.bps);d=pd.read_csv(folder/f'{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');t=read(folder/f'{bps}bps_trades.csv')
            j=[] if market=='etf' else json.loads((folder/f'{bps}bps_events.json').read_text())
            result=reconcile_events(p,d,t,bps,[] if market=='etf' else events,j);rows.append(dict(market=market,strategy=name,bps=bps,**result))
            if bps==10:
                schedule=load_schedule(folder/('schedule.json' if market=='etf' else '10bps_schedule.json'))
                by={r['execution']:r for r in schedule[:-1]};members=None if market=='etf' else membership(market,prices)
                for trade in t.itertuples():
                    target=json.loads(trade.target_weights);expected=by[trade.date]
                    assert abs(sum(target.values())-1)<1e-10
                    assert pd.Timestamp(expected['decision'])<trade.date
                    for s,w in target.items():assert abs(w-expected['variant_weights'].get(s,0))<1e-12
                    if members is not None:assert set(target)-{'CASH'}<=members.members(trade.decision)
                    orders.append(dict(market=market,strategy=name,date=trade.date))
    pd.DataFrame(rows).to_csv(OUT/'new_accounting_checks.csv',index=False);pd.DataFrame(orders).to_csv(OUT/'new_order_checks.csv',index=False)
    assert len(rows)==len(comparison)
    return rows,orders

def economic_return(prices,native,a,b,ric,events):
    path=prices.loc[a:b,ric]
    action=any(e.ric==ric and pd.Timestamp(e.effective_date)>=a and pd.Timestamp(e.effective_date)<=b for e in events)
    if path.notna().all() and not action:return float(path.iloc[-1]/path.iloc[0]-1)
    decision=prices.index[prices.index.get_loc(a)-1];lastdecision=prices.index[prices.index.get_loc(b)-1]
    schedule=[dict(decision=decision,execution=a,top=[ric],eligible=[ric]),dict(decision=lastdecision,execution=b,top=[],eligible=[])]
    daily,_=simulate(prices,schedule,0,'top',benchmark=native,exit_events=events)
    return float(daily.equity.iloc[-1]-1)

def old_audit(prices,events):
    weights=[];checks=[];stock=[];periods=[];annual=[];concentration=[];cache={}
    for market in ('sp500','ndx'):
        native='.SPX' if market=='sp500' else '.NDX'
        for selector in ('frozen_L0','momentum'):
            old=SOURCE/market/'allocation'/(selector+'_E2_semivariance');equal=SOURCE/market/'recent'/(selector+'_full')
            base=load_schedule(old/'base_schedule.json');schedule=load_schedule(old/'10bps_schedule.json');ew0=None;e20=None;ew10=None;e210=None
            for name,folder in [('E2',old),('EW',equal)]:
                for bps in (0,10,25):
                    d=pd.read_csv(folder/f'{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');t=read(folder/f'{bps}bps_trades.csv')
                    j=json.loads((folder/f'{bps}bps_events.json').read_text());checks.append(dict(market=market,selector=selector,allocation=name,bps=bps,**reconcile_events(prices,d,t,bps,events,j)))
                    if bps==0:
                        if name=='E2':e20=pd.DataFrame(monthly_returns(d,t,base))
                        else:ew0=pd.DataFrame(monthly_returns(d,t,base))
                    if bps==10:
                        pr=pd.DataFrame(monthly_returns(d,t,base));order={r.date:r for r in t.itertuples()}
                        pr['capital']=[order[r['execution']].pre_equity for r in base[:-1]]
                        pr['profit']=pr.capital*pr.net_return
                        if name=='E2':e210=pr
                        else:ew10=pr
                        previous=d.equity.shift(1).fillna(1.)
                        annual.extend(dict(market=market,selector=selector,allocation=name,year=int(y),net_return=float(g.equity.iloc[-1]/previous.loc[g.index[0]]-1)) for y,g in d.groupby(d.index.year))
                        att,sm=attribution_from_ledger(d);pos=att.drop(['CASH','COST'],errors='ignore').wealth_contribution;pos=pos[pos>0].sort_values(ascending=False)
                        for n in (1,5,10):concentration.append(dict(market=market,selector=selector,allocation=name,top=n,names=';'.join(pos.head(n).index),
                            positive_profit_share=float(pos.head(n).sum()/pos.sum()),net_gain_share=float(pos.head(n).sum()/sm['net_gain'])))
            for i,row in enumerate(base[:-1]):
                names=row['top'];r=history(prices,names,row['decision']);target=schedule[i]['variant_weights'];w=np.array([target[s] for s in names]);equalw=np.full(10,.1)
                z=np.minimum(r,0);q=z.T@z/len(z);gradient=2*q@w/np.trace(q)
                lp=linprog(gradient,A_eq=np.ones((1,10)),b_eq=[1],bounds=[(.01,.2)]*10,method='highs')
                assert lp.success and float(gradient@(w-lp.x))<2e-6
                assert w.min()>=.01-1e-9 and w.max()<=.2+1e-9 and abs(w.sum()-1)<1e-9
                a=row['execution'];b=base[i+1]['execution'];returns=[]
                for ric in names:
                    key=(a,b,ric)
                    if key not in cache:cache[key]=economic_return(prices,native,a,b,ric,events)
                    returns.append(cache[key])
                direct=float((w-equalw)@np.array(returns));observed=float(e20.net_return.iloc[i]-ew0.net_return.iloc[i]);assert abs(direct-observed)<1e-10
                assert risks(r,w)['proxy_negative_moment']>=risks(r,w)['actual_downside_moment']-1e-14
                for ric,dw,ret in zip(names,w-equalw,returns):stock.append(dict(market=market,selector=selector,decision=row['decision'],ric=ric,weight_difference=dw,economic_return=ret,gross_return_difference=dw*ret))
                for allocation,ww in [('E2',w),('EW',equalw)]:
                    values=risks(r,ww);bm=prices.loc[:row['decision'],native].tail(253).pct_change(fill_method=None).iloc[1:].to_numpy()
                    beta=float(np.cov(r@ww,bm,ddof=1)[0,1]/np.var(bm,ddof=1))
                    weights.append(dict(market=market,selector=selector,allocation=allocation,decision=row['decision'],beta252_native=beta,**values))
                periods.append(dict(market=market,selector=selector,decision=row['decision'],gross_difference=direct,
                    net_difference=e210.net_return.iloc[i]-ew10.net_return.iloc[i],
                    relative_cost_effect=(e210.net_return.iloc[i]-ew10.net_return.iloc[i])-direct,
                    wealth_profit_difference=e210.profit.iloc[i]-ew10.profit.iloc[i]))
    for name,rows in [('phase3_accounting',checks),('phase3_weight_risks',weights),('stock_weight_effects',stock),('period_weight_effects',periods),('phase3_annual',annual),('phase3_concentration',concentration)]:
        pd.DataFrame(rows).to_csv(OUT/f'{name}.csv',index=False)
    return checks,weights

def daily_diagnostics(prices,events):
    all_rows=[];monthly=[]
    for market in ('sp500','ndx'):
        for selector in ('frozen_L0','momentum'):
            for allocation,folder in [('E2',SOURCE/market/'allocation'/(selector+'_E2_semivariance')),('EW',SOURCE/market/'recent'/(selector+'_full'))]:
                daily=pd.read_csv(folder/'10bps_daily.csv',index_col=0,parse_dates=True);trades=read(folder/'10bps_trades.csv');orders={t.date:t for t in trades.itertuples()}
                shares={};cash=1.;book=ExitBook(events);prev=None;rows=[]
                for date,d in daily.iterrows():
                    shares,cash,_,_=book.apply(date,prev,shares,cash,prices)
                    if date in orders:
                        t=orders[date];cash=t.post_cash;shares={s:v/prices.at[date,s] for s,v in json.loads(t.post_stock_values).items()}
                    values={s:n*prices.at[date,s] for s,n in shares.items()};total=sum(values.values());assert abs(total+cash-d.equity)<1e-9
                    names=sorted(shares);w=np.array([values[s]/total for s in names]);r=history(prices,names,date);e=total/d.equity;v=risks(r,w)
                    rows.append(dict(market=market,selector=selector,allocation=allocation,date=date,equity_exposure=e,
                        actual_vol=e*v['vol'],actual_downside=e*v['downside63'],actual_es=e*v['es95'],hhi=v['hhi'],correlation=v['mean_correlation'],max_variance_share=v['max_variance_share']))
                    prev=date
                q=pd.DataFrame(rows).set_index('date');q['forward21_actual_return']=daily.equity.shift(-21)/daily.equity-1
                q['warn_vol']=q.actual_vol>.20;q['warn_downside']=q.actual_downside>.20/np.sqrt(2);q['warn_es']=q.actual_es>.02
                all_rows.extend(q.reset_index().to_dict('records'))
                base=load_schedule(folder/'base_schedule.json');dates=[r['decision'] for r in base[:-1] if r['decision'] in q.index]
                for kind in ('vol','downside','es'):
                    sample=q.loc[dates].dropna(subset=['forward21_actual_return']);alarm=sample['warn_'+kind];loss=sample.forward21_actual_return<-.10
                    monthly.append(dict(market=market,selector=selector,allocation=allocation,risk=kind,observed_months=len(sample),alarms=int(alarm.sum()),losses=int(loss.sum()),true_alarms=int((alarm&loss).sum()),
                        false_alarms=int((alarm&~loss).sum()),missed_losses=int((~alarm&loss).sum()),
                        precision=float((alarm&loss).sum()/alarm.sum()) if alarm.sum() else None,
                        recall=float((alarm&loss).sum()/loss.sum()) if loss.sum() else None))
    pd.DataFrame(all_rows).to_csv(OUT/'daily_portfolio_risk.csv',index=False);pd.DataFrame(monthly).to_csv(OUT/'warning_diagnostics.csv',index=False)
    return len(all_rows)

def review(root):
    m=json.loads((root/'manifest.json').read_text());assert m['status'] in ('EXECUTED_PENDING_REVIEW','COMPLETE_REVIEWED')
    assert all(sha(root/p)==h for p,h in m['artifacts_sha256'].items());frozen=json.loads((root/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in frozen.items())
    # All saved Phase3 artifacts are checked; financial recomputation is focused on E2/EW.
    old=json.loads((SOURCE/'manifest.json').read_text());assert all(sha(SOURCE/p)==h for p,h in old['artifacts_sha256'].items())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events();etf,audit=etf_panel(OUT/'source_feasibility')
    old_checks,weights=old_audit(prices,events);print('OLD_E2_AUDIT_PASS',flush=True)
    rows,orders=verify_ledgers(root,prices,events,etf);print('NEW_LEDGERS_PASS',len(rows),flush=True)
    count=daily_diagnostics(prices,events);print('DAILY_RISK_DIAGNOSTICS',count,flush=True)
    pd.read_csv(root/'comparison.csv').to_csv(OUT/'comparison.csv',index=False);pd.DataFrame(audit).to_csv(OUT/'etf_audit.csv',index=False)
    summary=dict(run=str(root),phase3_artifact_hashes_verified=len(old['artifacts_sha256']),phase3_E2_EW_ledgers=len(old_checks),phase3_weight_risk_checks=len(weights),
        new_complete_ledgers=len(rows),new_order_checks=len(orders),daily_portfolio_observations=count,frozen_files_verified=len(frozen),
        max_wealth_error=max(r['max_wealth_error'] for r in rows+old_checks))
    write(OUT/'verification.json',summary)
    from .phase4_report import report
    report(root,summary)
    print(json.dumps(summary,indent=2));return summary
