"""Registered exposure-only experiment on frozen selections; no model training."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

from .accounting import execute
from .engine import simulate, metrics
from .exit_replay import RUN, load_events, reconcile_events
from .lambdamart_paths import sha, write, seal
from .operational_research import membership
from .research import summarize
from .sp500_transfer import research_frozen_hashes

SOURCE=Path('artifacts/sp500_transfer/20261102T091258362359Z')
OUT=Path('reports/portfolio_risk')
CONFIG=dict(study='PORTFOLIO-RISK-1',target_vol=.20,lookback=63,trigger=.10,
            policies=['original','fixed50','vol20'],costs=[0,5,10,25],cash_yield=0,
            leverage=False,execution='next exchange-session close',source=str(SOURCE))


def risk_estimate(prices, decision, weights, lookback=63):
    """Decision-known current basket/weights; no fill or future rows."""
    w=pd.Series(weights,dtype=float)
    if w.empty or not np.isfinite(w).all() or (w<0).any() or abs(w.sum()-1)>1e-10:
        raise ValueError('normalized nonnegative equity weights required')
    window=prices.loc[:decision,w.index].tail(lookback+1)
    if len(window)!=lookback+1 or not np.isfinite(window.to_numpy()).all() or (window<=0).any().any():
        raise ValueError('missing risk history; no filling permitted')
    returns=window.pct_change(fill_method=None).iloc[1:]
    basket=returns.dot(w)
    vol=float(basket.std(ddof=1)*np.sqrt(252))
    exposure=min(1.,CONFIG['target_vol']/vol) if vol>0 else 1.
    corr=returns.corr().to_numpy();n=len(w)
    correlation=float(corr[np.triu_indices(n,1)].mean()) if n>1 else 1.
    return dict(vol=vol,desired=exposure,history_start=str(window.index[0]),
                history_end=str(window.index[-1]),observations=len(returns),
                mean_pairwise_correlation=correlation,weights=weights)


def load_schedule(path):
    rows=json.loads(Path(path).read_text())
    for r in rows:
        for key in ('decision','execution'):r[key]=pd.Timestamp(r[key])
    return rows


def build_schedule(prices, base, policy, bps, members=None):
    """Plan after-close signals and value proportional orders at execution close.

    This small planning ledger is replayed by the existing engine and independently
    reconciled. Execution weights value a precommitted proportional share order;
    execution quotes never enter its desired exposure or trigger decision.
    """
    if policy not in CONFIG['policies']:raise ValueError('unregistered policy')
    monthly={r['execution']:r for r in base[:-1]}
    decisions={r['decision']:r for r in base[:-1]}
    first=base[0]['decision'];last=base[-1]['execution']
    dates=prices.loc[first:last].index
    shares={};cash=1.;pending=None;schedule=[];signals=[];preview=[]
    for date in dates:
        if date==last:pending=None  # Valuation endpoint, never a terminal risk trade.
        old={s:n*prices.at[date,s] for s,n in shares.items()}
        if any(not np.isfinite(v) or v<=0 for v in old.values()):raise ValueError('missing held price')
        pre=cash+sum(old.values());action=None
        if date in monthly:
            if pending is None or pending['reason']!='monthly':raise AssertionError('missing monthly signal')
            names=monthly[date]['top']
            if members is not None and not set(names)<=members.members(pending['decision']):
                raise ValueError('nonmember monthly purchase')
            relative={s:1/len(names) for s in names}
            action=dict(pending)
        elif pending is not None:
            if not old:raise ValueError('proportional order without equity holdings')
            relative={s:v/sum(old.values()) for s,v in old.items()}
            action=dict(pending)
        if action is not None:
            exposure=action['exposure']
            target={s:w*exposure for s,w in relative.items()};target['CASH']=1-exposure
            order=execute(pre,old,target,bps)
            cash=order['cash'];shares={s:v/prices.at[date,s] for s,v in order['stock_values'].items()}
            schedule.append(dict(decision=action['decision'],execution=date,top=list(relative),
                eligible=list(relative),variant_weights=target,reason=action['reason'],
                signal_vol=action['vol'],signal_exposure=exposure))
            pre=order['post']
        if date>=base[0]['execution']:preview.append(dict(date=date,equity=pre,cash=cash))
        pending=None
        if date==last:continue
        is_monthly=date in decisions
        if is_monthly:
            names=decisions[date]['top'];weights={s:1/len(names) for s in names}
        elif shares:
            values={s:n*prices.at[date,s] for s,n in shares.items()};total=sum(values.values())
            weights={s:v/total for s,v in values.items()}
        else:continue
        estimate=risk_estimate(prices,date,weights,CONFIG['lookback'])
        actual=sum(n*prices.at[date,s] for s,n in shares.items())/pre if shares else 0.
        desired=1. if policy=='original' else .5 if policy=='fixed50' else estimate['desired']
        nonmembers=sorted(set(weights)-members.members(date)) if members is not None else []
        triggered=policy=='vol20' and abs(desired-actual)>=CONFIG['trigger']
        blocked_increase=bool(nonmembers and desired>actual and not is_monthly)
        trade=is_monthly or (triggered and not blocked_increase)
        signals.append(dict(decision=date,policy=policy,actual_exposure=actual,desired_exposure=desired,
            triggered=triggered,monthly=is_monthly,trade=trade,blocked_increase=blocked_increase,
            nonmembers=';'.join(nonmembers),**estimate))
        if trade:pending=dict(decision=date,exposure=desired,vol=estimate['vol'],
                             reason='monthly' if is_monthly else 'volatility_adjustment')
    schedule.append(dict(base[-1],variant_weights={'CASH':1.},reason='endpoint'))
    return schedule,pd.DataFrame(signals),pd.DataFrame(preview).set_index('date')


def episodes(daily):
    wealth=pd.concat([pd.Series([1.],index=[daily.index[0]-pd.Timedelta(days=1)]),daily.equity])
    peak=wealth.cummax();dd=wealth/peak-1;trough=dd.idxmin();before=wealth.loc[:trough]
    peak_date=before.idxmax();recovered=wealth.loc[trough:];recovered=recovered[recovered>=peak.loc[trough]]
    return dict(peak=str(peak_date.date()),trough=str(trough.date()),
        recovery=str(recovered.index[0].date()) if len(recovered) else None,
        max_drawdown=float(dd.min()),recovery_gain_required=float(1/(1+dd.min())-1))


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    root=Path('artifacts/portfolio_risk')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    root.mkdir(parents=True)
    frozen=json.loads((SOURCE/'frozen_hashes.json').read_text())
    frozen.update({str(p):sha(p) for p in SOURCE.rglob('*') if p.is_file()})
    frozen=research_frozen_hashes(frozen)
    assert all(sha(p)==h for p,h in frozen.items())
    write(root/'frozen_hashes.json',frozen);write(root/'config.json',CONFIG)
    (root/'PLAN.md').write_bytes((OUT/'PLAN.md').read_bytes())
    (root/'runner_source.py').write_bytes(Path(__file__).read_bytes())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    members=membership('sp500',prices);_,events=load_events();results=[];checks=[];episode_rows=[]
    for strategy in ['SP500_L0','momentum']:
        base=load_schedule(SOURCE/strategy/'schedule.json')
        for policy in CONFIG['policies']:
            folder=root/f'{strategy}_{policy}';folder.mkdir()
            for bps in CONFIG['costs']:
                schedule,signals,preview=build_schedule(prices,base,policy,bps,members)
                write(folder/f'{bps}bps_schedule.json',schedule)
                signals.assign(weights=signals.weights.map(lambda w:json.dumps(w,sort_keys=True))).to_csv(folder/f'{bps}bps_signals.csv',index=False)
                journal=[]
                daily,trades=simulate(prices,schedule,bps,'variant',benchmark='.SPX',exit_events=events,exit_journal=journal)
                np.testing.assert_allclose(preview[['equity','cash']],daily[['equity','cash']],rtol=0,atol=1e-10)
                check=reconcile_events(prices,daily,trades,bps,events,journal)
                assert not journal,'exit event needs explicit planning support'
                if policy=='original':
                    old=pd.read_csv(SOURCE/strategy/f'{bps}bps_daily.csv',index_col=0,parse_dates=True)
                    np.testing.assert_allclose(old.equity,daily.equity,rtol=0,atol=1e-10)
                benchmark=pd.read_csv(SOURCE/'benchmark'/f'{bps}bps_daily.csv',index_col=0,parse_dates=True)
                values=summarize(daily,trades,benchmark,bps)
                results.append(dict(strategy=strategy,policy=policy,orders=len(trades),
                    exceptional_orders=sum(r.get('reason')=='volatility_adjustment' for r in schedule),**values))
                checks.append(dict(strategy=strategy,policy=policy,bps=bps,**check))
                daily.to_csv(folder/f'{bps}bps_daily.csv');trades.to_csv(folder/f'{bps}bps_trades.csv',index=False)
                write(folder/f'{bps}bps_events.json',journal)
                episode_rows.append(dict(strategy=strategy,policy=policy,bps=bps,**episodes(daily)))
                print(strategy,policy,bps,values['total'],values['max_drawdown'],flush=True)
    pd.DataFrame(results).to_csv(root/'comparison.csv',index=False)
    pd.DataFrame(episode_rows).to_csv(root/'drawdowns.csv',index=False);write(root/'reconciliation.json',checks)
    assert all(sha(p)==h for p,h in frozen.items())
    seal(root,'COMPLETE',frozen_files_unchanged=len(frozen),complete_ledgers=len(checks))
    print('RUN',root,flush=True)
    return root


if __name__=='__main__':run()
