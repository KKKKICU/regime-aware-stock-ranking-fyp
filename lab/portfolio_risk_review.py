"""Independent signal/order/ledger audit and report tables for PORTFOLIO-RISK-1."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .exit_replay import RUN,load_events,reconcile_events
from .portfolio_risk import SOURCE,OUT,CONFIG,load_schedule,episodes
from .lambdamart_paths import sha,write
from .operational_research import membership
from .price_verification import parse_history
from .price_verification_actions import parse_splits


def completed_manifest(root,expected):
    value=json.loads((root/'manifest.json').read_text())
    # First checkpoint nested metadata under status; retain its immutable bytes.
    status=value['status'];status=status.get('status') if isinstance(status,dict) else status
    if status!=expected:raise ValueError('incomplete or unexpected experiment status')
    assert all(sha(root/p)==h for p,h in value['artifacts_sha256'].items())
    return value


def review(root,price_root):
    completed_manifest(root,'COMPLETE')
    completed_manifest(price_root,'AUDIT_COMPLETE_WITH_EXPLICIT_COVERAGE')
    frozen=json.loads((root/'frozen_hashes.json').read_text())
    assert all(sha(p)==h for p,h in frozen.items())
    assert json.loads((root/'config.json').read_text())==CONFIG
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    members=membership('sp500',prices);_,events=load_events()
    rows=[];annual=[];checks=[];order_checks=[];risk_checks=[];intervals=[]
    for strategy in ['SP500_L0','momentum']:
        base=load_schedule(SOURCE/strategy/'schedule.json');monthly={r['execution']:r for r in base[:-1]}
        monthly_decisions={r['decision']:r for r in base[:-1]}
        original=pd.read_csv(SOURCE/strategy/'10bps_daily.csv',index_col=0,parse_dates=True)
        worst=episodes(original);a=pd.Timestamp(worst['peak']);b=pd.Timestamp(worst['trough'])
        for policy in CONFIG['policies']:
            folder=root/f'{strategy}_{policy}'
            for bps in CONFIG['costs']:
                daily=pd.read_csv(folder/f'{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip')
                trades=pd.read_csv(folder/f'{bps}bps_trades.csv',parse_dates=['decision','date'],float_precision='round_trip')
                signals=pd.read_csv(folder/f'{bps}bps_signals.csv',parse_dates=['decision','history_start','history_end'],float_precision='round_trip').set_index('decision')
                plan=load_schedule(folder/f'{bps}bps_schedule.json');bydate={r['execution']:r for r in plan[:-1]}
                journal=json.loads((folder/f'{bps}bps_events.json').read_text())
                ch=reconcile_events(prices,daily,trades,bps,events,journal)
                checks.append(dict(strategy=strategy,policy=policy,bps=bps,**ch))
                units={};cash=1.;orders={r.date:r for r in trades.itertuples()}
                for date in prices.loc[base[0]['decision']:base[-1]['execution']].index:
                    if date in orders:
                        order=orders[date];row=bydate[date];signal=signals.loc[order.decision]
                        assert order.decision<date
                        assert prices.index.get_loc(date)==prices.index.get_loc(order.decision)+1
                        target=json.loads(order.target_weights);old=json.loads(order.pre_stock_values)
                        new=json.loads(order.post_stock_values);relative={s:w/(1-target.get('CASH',0)) for s,w in target.items() if s!='CASH'}
                        assert abs(1-target.get('CASH',0)-signal.desired_exposure)<1e-12
                        if date in monthly:
                            names=monthly[date]['top'];assert set(relative)==set(names)
                            assert set(names)<=members.members(order.decision)
                            assert max(abs(v-1/len(names)) for v in relative.values())<1e-12
                        else:
                            assert policy=='vol20' and signal.trade and signal.triggered and not signal.blocked_increase
                            assert set(relative)==set(old)
                            assert max(abs(relative[s]-old[s]/sum(old.values())) for s in relative)<1e-12
                        units={s:v/prices.at[date,s] for s,v in new.items()};cash=order.post_cash
                        order_checks.append(dict(strategy=strategy,policy=policy,bps=bps,date=date,monthly=date in monthly))
                    if date not in signals.index:continue
                    signal=signals.loc[date]
                    if date in monthly_decisions:
                        names=monthly_decisions[date]['top'];weights={s:1/len(names) for s in names}
                    else:
                        values={s:n*prices.at[date,s] for s,n in units.items()};weights={s:v/sum(values.values()) for s,v in values.items()}
                    saved=json.loads(signal.weights)
                    assert set(saved)==set(weights)
                    assert max(abs(saved[s]-weights[s]) for s in saved)<1e-12
                    # Independent covariance quadratic form, not the runner's basket.std().
                    history=prices.loc[:date,list(weights)].tail(64)
                    assert len(history)==64 and np.isfinite(history).all().all()
                    returns=history.to_numpy()[1:]/history.to_numpy()[:-1]-1
                    w=np.array(list(weights.values()));cov=np.cov(returns,rowvar=False,ddof=1)
                    vol=float(np.sqrt(w@cov@w*252))
                    assert abs(vol-signal.vol)<1e-12
                    assert signal.history_end==date and signal.history_start==history.index[0]
                    desired=1. if policy=='original' else .5 if policy=='fixed50' else min(1.,.2/vol) if vol>0 else 1.
                    assert abs(desired-signal.desired_exposure)<1e-12
                    actual=sum(n*prices.at[date,s] for s,n in units.items())
                    actual=actual/(actual+cash)
                    assert abs(actual-signal.actual_exposure)<1e-12
                    trigger=policy=='vol20' and abs(desired-actual)>=.1
                    nonmembers=set(weights)-members.members(date)
                    blocked=bool(nonmembers and desired>actual and date not in monthly_decisions)
                    should_trade=date in monthly_decisions or (trigger and not blocked)
                    assert bool(signal.triggered)==trigger and bool(signal.blocked_increase)==blocked
                    assert bool(signal.trade)==should_trade
                    next_date=prices.index[prices.index.get_loc(date)+1]
                    if next_date<base[-1]['execution']:assert (next_date in orders)==should_trade
                    risk_checks.append(dict(strategy=strategy,policy=policy,bps=bps,decision=date,error=abs(vol-signal.vol)))
                if policy=='original':
                    prior=pd.read_csv(SOURCE/strategy/f'{bps}bps_daily.csv',index_col=0,parse_dates=True)
                    np.testing.assert_allclose(prior.equity,daily.equity,rtol=0,atol=1e-10)
                assert (daily.cash>=-1e-12).all() and (daily.cash<=daily.equity+1e-12).all()
                if bps==10:
                    previous=daily.equity.shift().fillna(1.)
                    for year,g in daily.groupby(daily.index.year):
                        annual.append(dict(strategy=strategy,policy=policy,year=year,net_return=float(g.equity.iloc[-1]/previous.loc[g.index[0]]-1)))
                    intervals.append(dict(strategy=strategy,policy=policy,peak=a,trough=b,
                        return_during_original_drawdown=float(daily.at[b,'equity']/daily.at[a,'equity']-1)))
    # Reparse saved external evidence; never fetch or fill during the review.
    downloads=json.loads((price_root/'downloads.json').read_text());parsed=0
    for item in downloads:
        for kind in ['prices','splits']:
            record=item[kind]
            if record['status']!='COMPLETE':continue
            path=Path(record['path']);assert sha(path)==record['sha256']
            value=parse_history(path.read_text(),item['symbol']) if kind=='prices' else parse_splits(path.read_text(),item['symbol'])
            if kind=='prices':assert len(value)==record['rows']
            else:assert value==record['events']
            parsed+=1
    OUT.mkdir(exist_ok=True)
    comparison=pd.read_csv(root/'comparison.csv');comparison.to_csv(OUT/'comparison.csv',index=False)
    pd.DataFrame(annual).to_csv(OUT/'annual_returns.csv',index=False)
    pd.DataFrame(intervals).to_csv(OUT/'original_drawdown_intervals.csv',index=False)
    pd.DataFrame(order_checks).to_csv(OUT/'order_checks.csv',index=False)
    pd.DataFrame(risk_checks).to_csv(OUT/'risk_checks.csv',index=False)
    pd.read_csv(root/'drawdowns.csv').to_csv(OUT/'drawdowns.csv',index=False)
    fig,axes=plt.subplots(2,2,figsize=(14,8),sharex='col')
    for col,strategy in enumerate(['SP500_L0','momentum']):
        for policy,color in [('original','#a77415'),('fixed50','#718096'),('vol20','#2166db')]:
            daily=pd.read_csv(root/f'{strategy}_{policy}'/'10bps_daily.csv',index_col=0,parse_dates=True)
            axes[0,col].plot(daily.index,daily.equity,label=policy,color=color)
            wealth=pd.concat([pd.Series([1.],index=[daily.index[0]-pd.Timedelta(days=1)]),daily.equity])
            axes[1,col].plot(wealth.index,100*(wealth/wealth.cummax()-1),color=color)
        axes[0,col].set_title('LambdaMART' if strategy=='SP500_L0' else 'Momentum')
        axes[0,col].legend();axes[0,col].set_ylabel('Wealth from 1; 10 bps')
        axes[1,col].set_ylabel('Drawdown (%)')
        for ax in axes[:,col]:ax.grid(alpha=.2)
    fig.autofmt_xdate();fig.tight_layout();(OUT/'figures').mkdir(exist_ok=True)
    fig.savefig(OUT/'figures/wealth_drawdown.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(2,1,figsize=(12,7),sharex=True)
    for strategy,color in [('SP500_L0','#2166db'),('momentum','#a77415')]:
        daily=pd.read_csv(root/f'{strategy}_vol20'/'10bps_daily.csv',index_col=0,parse_dates=True)
        signals=pd.read_csv(root/f'{strategy}_vol20'/'10bps_signals.csv',parse_dates=['decision'])
        axes[0].plot(daily.index,100*(1-daily.cash/daily.equity),label=strategy,color=color)
        axes[1].plot(signals.decision,100*signals.vol,label=strategy,color=color)
    axes[0].set_ylabel('Actual equity exposure (%)');axes[0].axhline(50,color='gray',ls='--',label='Fixed 50% target')
    axes[1].set_ylabel('Forecast sleeve volatility (%)');axes[1].axhline(20,color='gray',ls='--',label='20% volatility target')
    for ax in axes:ax.legend();ax.grid(alpha=.2)
    fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'figures/exposure_risk.png',dpi=150);plt.close(fig)
    summary=dict(run=str(root),price_audit=str(price_root),complete_ledgers=len(checks),
        signal_checks=len(risk_checks),order_checks=len(order_checks),external_pages_reparsed=parsed,
        frozen_files_verified=len(frozen),max_wealth_error=max(r['max_wealth_error'] for r in checks),
        max_risk_error=max(r['error'] for r in risk_checks))
    write(OUT/'verification.json',summary)
    print(json.dumps(summary,indent=2));print(comparison.query('bps==10')[['strategy','policy','total','cagr','max_drawdown','annual_vol','mean_equity_exposure','exceptional_orders']].to_string(index=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('prices',type=Path);a=p.parse_args();review(a.run,a.prices)
