"""Independent portfolio targets, regression, gate, utility and ledger replay."""
import argparse
import hashlib
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .portfolio_payoff import SOURCE,LOSS_SOURCE,OUT,X,Y,CONFIG,POLICIES
from .portfolio_risk import load_schedule,episodes
from .exit_replay import RUN,load_events,reconcile_events
from .operational_research import membership
from .lambdamart_paths import sha,write


def read(path):
    return pd.read_csv(path,parse_dates=['decision','execution','label_end'],float_precision='round_trip')


def period_rows(daily,trades,base):
    """Partition at pretrade execution-close capital, without double-counting marks."""
    orders={pd.Timestamp(r.date):r for r in trades.itertuples()};rows=[]
    for a,b in zip(base[:-1],base[1:]):
        before=float(orders[a['execution']].pre_equity)
        next_order=orders.get(b['execution'])
        end=float(next_order.pre_equity) if next_order is not None else daily.at[b['execution'],'equity']
        rows.append(dict(decision=a['decision'],start=a['execution'],end=b['execution'],net_return=end/before-1))
    initial=float(orders[base[0]['execution']].pre_equity)
    assert abs(np.prod([1+r['net_return'] for r in rows])-daily.equity.iloc[-1]/initial)<1e-10
    return rows


def review(root):
    m=json.loads((root/'manifest.json').read_text());assert m['status']=='COMPLETE'
    assert all(sha(root/p)==h for p,h in m['artifacts_sha256'].items())
    frozen=json.loads((root/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in frozen.items())
    assert json.loads((root/'config.json').read_text())==CONFIG
    table=read(root/'portfolio_panel.csv');pred=read(root/'predictions.csv');validation=pd.read_csv(root/'validation.csv',parse_dates=['outer_cutoff','decision','label_end'],float_precision='round_trip')
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);members=membership('sp500',prices);_,events=load_events()
    target_checks=[]
    for strategy,g in table.groupby('strategy'):
        base=load_schedule(SOURCE/strategy/'schedule.json');schedule={r['decision']:r for r in base[:-1]}
        original=pd.read_csv(SOURCE/strategy/'0bps_daily.csv',index_col=0,parse_dates=True)
        for row in g.itertuples():
            names=schedule[row.decision]['top'];assert set(names)<=members.members(row.decision)
            p=prices.loc[row.execution:row.label_end,names].to_numpy();path=np.mean(p/p[0],axis=1);r=path[-1]-1
            np.testing.assert_allclose([max(r,0),max(-r,0),max(-r,0)**2],[row.upside,row.downside,row.downside_square],rtol=0,atol=1e-12)
            assert abs(original.at[row.label_end,'equity']/original.at[row.execution,'equity']-1-r)<1e-10
            assert abs(row.adverse_excursion-max(0,1-path.min()))<1e-12
            assert abs(row.within_period_drawdown+(path/np.maximum.accumulate(path)-1).min())<1e-12
            history=prices.loc[:row.decision];returns=history[names].tail(64).pct_change(fill_method=None).iloc[1:].to_numpy()
            vol=np.sqrt(np.mean(returns,axis=1).var(ddof=1)*252);assert abs(vol-row.basket_vol63)<1e-12
            bench=history['.SPX'];assert abs(bench.iloc[-1]/bench.iloc[-64]-1-row.market_return63)<1e-12
            all_names=sorted(members.members(row.decision)&set(prices.columns));h=history[all_names].tail(200).to_numpy()
            qualified=np.isfinite(h).all(axis=0)&(h>0).all(axis=0)
            breadth=np.mean(h[-1,qualified]>h[:,qualified].mean(axis=0));assert abs(breadth-row.breadth200)<1e-12
            target_checks.append(dict(strategy=strategy,decision=row.decision,portfolio_return=float(r),adverse_excursion=row.adverse_excursion,within_drawdown=row.within_period_drawdown))
    records=json.loads((root/'fit_records.json').read_text());replay=[]
    for record in records:
        g=table[table.strategy.eq(record['strategy'])];cutoff=pd.Timestamp(record['cutoff'])
        train=g[g.label_end.lt(cutoff)].sort_values('decision').reset_index(drop=True)
        assert len(train)==record['n'] and len(train)>=12 and str(train.label_end.max())==record['max_label_end']
        digest=hashlib.sha256(pd.util.hash_pandas_object(train[['decision','label_end']+X+Y],index=False).to_numpy().tobytes()).hexdigest()
        assert digest==record['training_sha256'];assert sha(record['path'])==record['model_sha256']
        model=joblib.load(record['path']);scaler=model['standardscaler'];ridge=model['ridge']
        assert ridge.alpha==10 and ridge.solver=='svd'
        np.testing.assert_allclose(scaler.mean_,train[X].mean(),rtol=0,atol=1e-12)
        np.testing.assert_allclose(scaler.var_,train[X].var(ddof=0),rtol=0,atol=1e-12)
        z=(train[X].to_numpy()-scaler.mean_)/scaler.scale_;response=train[Y].to_numpy();center=response-response.mean(axis=0)
        coefficients=np.linalg.solve(z.T@z+10*np.eye(len(X)),z.T@center).T
        np.testing.assert_allclose(coefficients,ridge.coef_,rtol=0,atol=1e-12)
        np.testing.assert_allclose(ridge.coef_,record['coefficients'],rtol=0,atol=0)
        if record['tag'].startswith('inner_'):
            rows=validation[validation.strategy.eq(record['strategy'])&validation.tag.eq(record['tag'])]
        else:rows=pred[pred.strategy.eq(record['strategy'])&pred.tag.eq(record['tag'])]
        features=rows[['decision']].merge(g[['decision']+X],on='decision',validate='one_to_one')
        raw=model.predict(features[X]);recorded=rows[['raw_'+y for y in Y]].to_numpy()
        error=float(np.max(abs(raw-recorded)));assert error<1e-12
        polluted=features.assign(upside=999.,downside=999.,label_end=pd.Timestamp('2099-01-01'))
        np.testing.assert_array_equal(raw,model.predict(polluted[X]))
        forecast=np.maximum(raw,0);forecast[:,2]=np.maximum(forecast[:,2],forecast[:,1]**2)
        np.testing.assert_allclose(forecast,rows[['pred_'+y for y in Y]],rtol=0,atol=1e-12)
        expected_mean=response.mean(axis=0);expected_mean[2]=max(expected_mean[2],expected_mean[1]**2)
        np.testing.assert_allclose(rows[['mean_'+y for y in Y]],np.tile(expected_mean,(len(rows),1)),rtol=0,atol=1e-12)
        replay.append(dict(strategy=record['strategy'],tag=record['tag'],n=len(train),score_rows=len(rows),error=error))
    gates=json.loads((root/'gates.json').read_text());gate_checks=[]
    for gate in gates:
        cutoff=pd.Timestamp(gate['cutoff']);g=table[table.strategy.eq(gate['strategy'])];mature=g[g.label_end<cutoff].sort_values('decision').tail(6)
        v=validation[validation.strategy.eq(gate['strategy'])&validation.outer_cutoff.eq(cutoff)]
        assert list(mature.decision)==list(v.decision) and v.label_end.max()<cutoff
        conditions={}
        for y in Y:
            a=float(np.sum((v['pred_'+y]-v[y])**2));b=float(np.sum((v['mean_'+y]-v[y])**2))
            assert abs(a-gate['evidence'][y]['model_sse'])<1e-12 and abs(b-gate['evidence'][y]['mean_sse'])<1e-12
            conditions[y]=(b>0 and a<b) if y!='downside_square' else a<=b
        assert conditions==gate['conditions'] and all(conditions.values())==gate['active']
        gate_checks.append(dict(strategy=gate['strategy'],cutoff=cutoff,active=gate['active'],**conditions))
    bases=json.loads((root/'matched_bases.json').read_text())
    for rows in bases.values():
        for r in rows:
            r['decision']=pd.Timestamp(r['decision']);r['execution']=pd.Timestamp(r['execution'])
    decisions=pd.read_csv(root/'utility_decisions.csv',parse_dates=['decision','execution'],float_precision='round_trip')
    utility_checks=[];ledger_checks=[];annual=[];opportunities=[];drawdowns=[];combined=[];periods=[]
    for strategy,base in bases.items():
        forecasts=pred[pred.strategy.eq(strategy)].set_index('decision')
        for policy in POLICIES:
            folder=root/f'{strategy}_{policy}'
            for bps in CONFIG['costs']:
                schedule=load_schedule(folder/f'{bps}bps_schedule.json');daily=pd.read_csv(folder/f'{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip')
                trades=pd.read_csv(folder/f'{bps}bps_trades.csv',parse_dates=['decision','date'],float_precision='round_trip')
                journal=json.loads((folder/f'{bps}bps_events.json').read_text());ch=reconcile_events(prices,daily,trades,bps,events,journal)
                ledger_checks.append(dict(strategy=strategy,policy=policy,bps=bps,**ch));assert not journal
                assert daily.index[0]==base[0]['execution'] and daily.index[-1]==base[-1]['execution']
                assert (daily.cash>=-1e-12).all() and (daily.cash<=daily.equity+1e-12).all()
                orders={r.date:r for r in trades.itertuples()};units={};cash=1.
                for date in prices.loc[base[0]['decision']:base[-1]['execution']].index:
                    if date in orders:
                        order=orders[date];new=json.loads(order.post_stock_values);units={s:v/prices.at[date,s] for s,v in new.items()};cash=order.post_cash
                    if policy not in ['payoff_mean','payoff_conditional']:continue
                    signal=decisions[decisions.strategy.eq(strategy)&decisions.policy.eq(policy)&decisions.bps.eq(bps)&decisions.decision.eq(date)]
                    if signal.empty:continue
                    signal=signal.iloc[0];f=forecasts.loc[date];prefix='pred_' if policy=='payoff_conditional' and f.gate_active else 'mean_'
                    moment=np.array([f[prefix+y] for y in Y]);np.testing.assert_allclose(moment,json.loads(signal.moment),rtol=0,atol=1e-12)
                    old={s:n*prices.at[date,s] for s,n in units.items()};pre=cash+sum(old.values());weights={s:v/pre for s,v in old.items()}
                    recorded=json.loads(signal.old_weights);assert set(recorded)==set(weights)
                    for s in weights:assert abs(weights[s]-recorded[s])<1e-12
                    names=next(r['top'] for r in base if r['decision']==date)
                    candidates=[]
                    for e in [0,.25,.5,.75,1]:
                        turnover=sum(abs(e/10-weights.get(s,0)) for s in names)+sum(v for s,v in weights.items() if s not in names)
                        score=e*(moment[0]-moment[1])-2.5*e*e*moment[2]-bps/10000*turnover
                        candidates.append((float(score),float(turnover),e))
                    maximum=max(v[0] for v in candidates);best=min((v for v in candidates if abs(v[0]-maximum)<=1e-12),key=lambda v:(v[1],v[2]))
                    assert best[2]==signal.exposure and abs(best[0]-signal.utility)<1e-12
                    row=next(r for r in schedule if r['decision']==date)
                    assert row['top']==names and row['execution']==signal.execution
                    assert set(names)<=members.members(date)
                    assert abs(row['variant_weights']['CASH']-(1-best[2]))<1e-12
                    for s in names:assert abs(row['variant_weights'][s]-best[2]/10)<1e-12
                    utility_checks.append(dict(strategy=strategy,policy=policy,bps=bps,decision=date,exposure=best[2],utility=best[0]))
                if policy=='full':
                    expected=next(r for r in table[table.strategy.eq(strategy)].itertuples() if r.decision==base[0]['decision'])
                    if bps==0:assert abs(daily.at[expected.label_end,'equity']/daily.at[expected.execution,'equity']-1-expected.portfolio_return)<1e-12
                if bps==10:
                    combined.append(daily[['equity']].assign(strategy=strategy,policy=policy))
                    previous=daily.equity.shift().fillna(1.)
                    for year,g in daily.groupby(daily.index.year):annual.append(dict(strategy=strategy,policy=policy,year=year,net_return=float(g.equity.iloc[-1]/previous.loc[g.index[0]]-1)))
                    drawdowns.append(dict(strategy=strategy,policy=policy,**episodes(daily)))
                    for row in period_rows(daily,trades,base):periods.append(dict(strategy=strategy,policy=policy,**row))
                    if policy!='vol20':
                        for a,b in zip(schedule[:-1],schedule[1:]):
                            r=float((prices.loc[b['execution'],a['top']]/prices.loc[a['execution'],a['top']]-1).mean());e=1-a['variant_weights']['CASH']
                            opportunities.append(dict(strategy=strategy,policy=policy,decision=a['decision'],exposure=e,full_gross_return=r,
                                avoided_loss=max((e-1)*r,0),missed_upside=max((1-e)*r,0)))
    for bps in CONFIG['costs']:
        daily=pd.read_csv(root/'benchmark'/f'{bps}bps_daily.csv',index_col=0,parse_dates=True);trades=pd.read_csv(root/'benchmark'/f'{bps}bps_trades.csv')
        ch=reconcile_events(prices,daily,trades,bps,[],[]);ledger_checks.append(dict(strategy='benchmark',policy='benchmark',bps=bps,**ch))
    metric_rows=[]
    for strategy,g in pred.groupby('strategy'):
        for y in Y:
            mse=float(np.mean((g['pred_'+y]-g[y])**2));mean=float(np.mean((g['mean_'+y]-g[y])**2))
            metric_rows.append(dict(strategy=strategy,target=y,n=len(g),model_mse=mse,mean_mse=mean,skill=1-mse/mean if mean else None,
                model_mae=float(np.mean(abs(g['pred_'+y]-g[y]))),mean_mae=float(np.mean(abs(g['mean_'+y]-g[y]))),
                predicted=float(g['pred_'+y].mean()),observed=float(g[y].mean())))
    OUT.mkdir(exist_ok=True);pd.DataFrame(target_checks).to_csv(OUT/'portfolio_target_checks.csv',index=False)
    pd.DataFrame(replay).to_csv(OUT/'native_replays.csv',index=False);pd.DataFrame(gate_checks).to_csv(OUT/'gate_checks.csv',index=False)
    pd.DataFrame(utility_checks).to_csv(OUT/'utility_checks.csv',index=False);pd.DataFrame(metric_rows).to_csv(OUT/'forecast_metrics.csv',index=False)
    pd.DataFrame(annual).to_csv(OUT/'annual_returns.csv',index=False);pd.DataFrame(drawdowns).to_csv(OUT/'drawdowns.csv',index=False)
    pd.DataFrame(periods).to_csv(OUT/'period_returns.csv',index=False);pd.DataFrame(opportunities).to_csv(OUT/'opportunities.csv',index=False)
    comparison=pd.read_csv(root/'comparison.csv');comparison.to_csv(OUT/'comparison.csv',index=False)
    # If paths equal, make the fallback/nonaction explicit rather than reporting extra successes.
    equality=[]
    for strategy in bases:
        full=pd.read_csv(root/f'{strategy}_full'/'10bps_daily.csv',index_col=0)
        for policy in ['payoff_mean','payoff_conditional']:
            d=pd.read_csv(root/f'{strategy}_{policy}'/'10bps_daily.csv',index_col=0)
            equality.append(dict(strategy=strategy,policy=policy,equals_full=bool(np.array_equal(full.equity.to_numpy(),d.equity.to_numpy())),max_wealth_difference=float(np.max(abs(full.equity-d.equity)))))
    write(OUT/'path_equality.json',equality)
    summary=dict(run=str(root),portfolio_target_checks=len(target_checks),native_replays=len(replay),gate_checks=len(gate_checks),
        utility_decision_checks=len(utility_checks),complete_ledgers=len(ledger_checks),
        frozen_files_verified=len(frozen),max_score_error=max(r['error'] for r in replay),
        max_wealth_error=max(r['max_wealth_error'] for r in ledger_checks),held_out_months=int(pred.decision.nunique()))
    write(OUT/'verification.json',summary)
    (OUT/'figures').mkdir(exist_ok=True);fig,axes=plt.subplots(2,2,figsize=(14,8),sharex='col')
    for col,strategy in enumerate(bases):
        for policy in ['full','fixed50','vol20','stock_loss','payoff_conditional']:
            d=pd.read_csv(root/f'{strategy}_{policy}'/'10bps_daily.csv',index_col=0,parse_dates=True)
            axes[0,col].plot(d.index,d.equity,label=policy,lw=1.5)
            w=pd.concat([pd.Series([1.],index=[d.index[0]-pd.Timedelta(days=1)]),d.equity]);axes[1,col].plot(w.index,100*(w/w.cummax()-1),lw=1.5)
        axes[0,col].set_title(strategy);axes[0,col].set_ylabel('Fresh wealth from 1; 10 bps');axes[0,col].legend(fontsize=8)
        axes[1,col].set_ylabel('Drawdown (%)')
        for ax in axes[:,col]:ax.grid(alpha=.2)
    fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'figures/wealth_drawdown.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(13,7),sharex='col')
    for col,strategy in enumerate(bases):
        g=pred[pred.strategy.eq(strategy)]
        for row,target in enumerate(['upside','downside']):
            ax=axes[row,col];ax.plot(g.decision,100*g[target],label='Observed',color='black')
            ax.plot(g.decision,100*g['pred_'+target],label='Conditional forecast');ax.plot(g.decision,100*g['mean_'+target],label='Earlier mean',ls='--')
            ax.set_ylabel(target+' payoff (%)');ax.grid(alpha=.2)
            if row==0:ax.set_title(strategy);ax.legend(fontsize=8)
    fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'figures/payoff_forecasts.png',dpi=150);plt.close(fig)
    print(json.dumps(summary,indent=2));print(pd.DataFrame(metric_rows).to_string(index=False));print(json.dumps(equality,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args();review(a.run)
