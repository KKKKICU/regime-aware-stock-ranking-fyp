"""Native, temporal and financial replay plus descriptive pilot reporting; no fits."""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .phase2 import IDS,REPORT,COMPACT,SP,ND,RUN,sha,write,mature,fingerprint,predict,diagnostic
from .six_models import equal_month_weights
from .exit_replay import load_events,reconcile_events
from .operational_research import membership
from .portfolio_payoff_review import period_rows

def read(path):
    q=pd.read_csv(path,float_precision='round_trip')
    for c in ('decision','execution','label_end','date'):
        if c in q:q[c]=pd.to_datetime(q[c])
    return q

def block_interval(values):
    values=np.asarray(values);rng=np.random.default_rng(42);n=len(values)
    if n!=35:raise ValueError('bootstrap requires complete common 35 periods')
    starts=rng.integers(0,n,size=(1000,6));indices=(starts[:,:,None]+np.arange(6))%n
    draws=values[indices.reshape(1000,-1)[:,:n]].mean(axis=1)
    return np.quantile(draws,[.025,.975])

def review(root):
    manifest=json.loads((root/'manifest.json').read_text())
    assert manifest['status'] in ('EXECUTED_PENDING_REVIEW','COMPLETE_REVIEWED','COMPLETE_REVIEWED_WITH_BLOCKED')
    assert all(sha(root/p)==h for p,h in manifest['artifacts_sha256'].items())
    frozen=json.loads((root/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in frozen.items())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    _,events=load_events();replays=[];checks=[];periods=[];ranking=[];forecast=[];annual=[];exposure=[];concentration=[];gaps=[]
    curves={};control_checks=[];trade_count=0;selection=[];fit_diagnostics=[]
    for market in ('sp500','ndx'):
        mr=root/market;table=read(mr/'panel.csv.gz');members=membership(market,prices)
        base=json.loads((mr/'base_schedule.json').read_text())
        for row in base:
            for k in ('decision','execution'):row[k]=pd.Timestamp(row[k])
        expected=table.loc[table.decision.isin([r['decision'] for r in base[:-1]])]
        for name in IDS:
            folder=mr/name;pred=read(folder/'predictions.csv.gz');valid=read(folder/'validation_predictions.csv.gz')
            rows=json.loads((folder/'fit_records.json').read_text())
            for r in rows:
                assert sha(r['path'])==r['sha256'];payload=joblib.load(r['path']);tr=mature(table,r['cutoff'])
                assert len(tr)==r['rows'] and fingerprint(tr)==r['train_hash']
                w=equal_month_weights(tr);mean=np.average(tr[COMPACT],axis=0,weights=w)
                np.testing.assert_allclose(mean,payload['scale'].mean_,atol=1e-12,rtol=1e-12)
                variance=np.average((tr[COMPACT]-mean)**2,axis=0,weights=w)
                np.testing.assert_allclose(variance,payload['scale'].var_,atol=1e-12,rtol=1e-12)
                q=(valid if r['kind']=='validation' else pred)
                q=q.loc[q.model_id.eq(r['path'])]
                assert len(q)>0 and tr.label_end.max()<q.decision.min()
                native=predict(payload,q);manual=predict(payload,q,True)
                error=float(np.max(np.abs(native-q.prediction)))
                np.testing.assert_allclose(native,q.prediction,atol=1e-10,rtol=1e-10)
                np.testing.assert_allclose(manual,native,atol=1e-10,rtol=1e-10)
                poison=q.copy();poison['target']=1e9;poison['label_end']=pd.Timestamp('2099-01-01')
                np.testing.assert_array_equal(payload['scale'].transform(poison[COMPACT]),payload['scale'].transform(q[COMPACT]))
                # Forest native prediction sums parallel tree outputs in varying order.
                # Ordered analytical inference gives an exact target-isolation check.
                np.testing.assert_array_equal(predict(payload,poison,True),manual)
                # Ridge coefficients checked against independent weighted normal equations.
                if name=='P2_RIDGE':
                    x=payload['scale'].transform(tr[COMPACT]);y=(tr.target-payload['mean'])/payload['sd']
                    xc=x-np.average(x,axis=0,weights=w);yc=y-np.average(y,weights=w)
                    coef=np.linalg.solve(xc.T@(w[:,None]*xc)+10*np.eye(8),xc.T@(w*yc))
                    np.testing.assert_allclose(coef,payload['model'].coef_,atol=1e-10,rtol=1e-10)
                if r['kind']=='validation':
                    training=tr.assign(model=name,prediction=predict(payload,tr))
                    for label,frame in [('training_in_sample',training),('earlier_validation',q)]:
                        fit_diagnostics.append(dict(market=market,strategy=name,cutoff=r['cutoff'],
                            split=label,**diagnostic(frame,payload)))
                replays.append(dict(market=market,strategy=name,path=r['path'],kind=r['kind'],rows=r['rows'],
                    cutoff=r['cutoff'],max_label_end=r['max_label_end'],score_error=error,warnings='; '.join(r['warnings'])))
            forecast.extend(read(folder/'forecast_metrics.csv').assign(market=market,strategy=name).to_dict('records'))
        market_periods={}
        for folder in sorted(mr.iterdir()):
            if not folder.is_dir() or not (folder/'metrics.csv').exists() and not (folder/'failures.json').exists():continue
            name='benchmark' if folder.name in ('benchmark','native_benchmark') else folder.name
            is_benchmark=name=='benchmark'
            pred=None if is_benchmark else read(folder/'predictions.csv.gz')
            if pred is not None:
                assert set(zip(pred.decision,pred.ticker))==set(zip(expected.decision,expected.ticker))
                ranking.append(dict(market=market,strategy=name,**diagnostic(pred)))
                for control in ('momentum','multi_momentum'):
                    other=read(mr/control/'predictions.csv.gz')
                    for date,g in pred.groupby('decision'):
                        h=other.loc[other.decision.eq(date)]
                        a=g.sort_values(['prediction','ticker'],ascending=[False,True]).head(10)
                        b=h.sort_values(['prediction','ticker'],ascending=[False,True]).head(10)
                        merged=g[['ticker','prediction']].merge(h[['ticker','prediction']],on='ticker',suffixes=('_model','_control'),validate='one_to_one')
                        only_a=g.loc[g.ticker.isin(set(a.ticker)-set(b.ticker))]
                        only_b=h.loc[h.ticker.isin(set(b.ticker)-set(a.ticker))]
                        selection.append(dict(market=market,strategy=name,control=control,decision=date,
                            overlap=len(set(a.ticker)&set(b.ticker)),
                            score_correlation=merged.prediction_model.corr(merged.prediction_control,method='spearman'),
                            model_only_observed_mean=only_a.target.mean(),control_only_observed_mean=only_b.target.mean(),
                            model_only_unknown=int(only_a.target.isna().sum()),control_only_unknown=int(only_b.target.isna().sum())))
            if (folder/'concentration.json').exists():
                concentration.extend([dict(market=market,strategy=name,**r) for r in json.loads((folder/'concentration.json').read_text())])
            for bps in (0,5,10,25):
                file=folder/f'{bps}bps_daily.csv';prefix=False
                if not file.exists():file=folder/f'prefix_{bps}bps_daily.csv';prefix=True
                if not file.exists():continue
                daily=pd.read_csv(file,index_col=0,parse_dates=True,float_precision='round_trip')
                trades=read(folder/(f'prefix_{bps}bps_trades.csv' if prefix else f'{bps}bps_trades.csv'))
                journal=[] if is_benchmark else json.loads((folder/f'{bps}bps_events.json').read_text()) if not prefix else []
                if prefix:
                    # Generic evaluator saves prefix shares/trades but not its event journal.
                    # Regenerate that journal without filling prices; reconcile SAVED ledger independently.
                    from .engine import simulate
                    schedule=json.loads((folder/'schedule.json').read_text())
                    for row in schedule:
                        for k in ('decision','execution'):row[k]=pd.Timestamp(row[k])
                    replay,_=simulate(prices.loc[:daily.index[-1]],schedule,bps,'top',members,
                                      '.SPX' if market=='sp500' else '.NDX',events,journal)
                    np.testing.assert_allclose(replay.equity,daily.equity,atol=1e-10,rtol=1e-10)
                ch=reconcile_events(prices,daily,trades,bps,[] if is_benchmark else events,journal)
                checks.append(dict(market=market,strategy=name,bps=bps,prefix=prefix,**ch))
                for t in trades.itertuples():
                    if is_benchmark:continue
                    g=pred.loc[pred.decision.eq(t.decision)]
                    selected=g.sort_values(['prediction','ticker'],ascending=[False,True]).head(10).ticker
                    weights=json.loads(t.target_weights)
                    assert set(weights)==set(selected) and set(weights)<=members.members(t.decision)
                    assert all(abs(v-.1)<1e-12 for v in weights.values());trade_count+=1
                if prefix:continue
                assert len(daily)==731 and len(trades)==35
                if is_benchmark:
                    assert trades.gross_traded_notional.iloc[0]>0
                    assert trades.gross_traded_notional.iloc[1:].abs().max()<1e-12
                if name in ('frozen_L0','momentum','benchmark'):
                    original=(SP/('SP500_L0' if name=='frozen_L0' else name) if market=='sp500' else ND/('matched_ten_stopping' if name=='frozen_L0' else 'matched_'+name))
                    old=pd.read_csv(original/f'{bps}bps_daily.csv',index_col=0,parse_dates=True)
                    np.testing.assert_allclose(daily.equity,old.equity,rtol=1e-10,atol=1e-10)
                    control_checks.append(dict(market=market,strategy=name,bps=bps,max_error=float(np.max(np.abs(daily.equity-old.equity)))))
                if bps==10:
                    pr=pd.DataFrame(period_rows(daily,trades,base));market_periods[name]=pr
                    periods.extend(pr.assign(market=market,strategy=name).to_dict('records'))
                    previous=daily.equity.shift(1).fillna(1.)
                    annual.extend(dict(market=market,strategy=name,year=int(y),net_return=float(g.equity.iloc[-1]/previous.loc[g.index[0]]-1)) for y,g in daily.groupby(daily.index.year))
                    curves[(market,name)]=daily
            # Failed cost cases remain in the root register, never full returns.
        for name,pr in market_periods.items():
            for control in ('momentum','multi_momentum'):
                if control not in market_periods:continue
                diff=pr.net_return.to_numpy()-market_periods[control].net_return.to_numpy();lo,hi=block_interval(diff)
                gaps.append(dict(market=market,strategy=name,control=control,mean_monthly_excess=float(diff.mean()),
                    ci_low=float(lo),ci_high=float(hi),winning_months=int((diff>0).sum()),months=35))
            if name!='benchmark':
                d=curves[(market,name)];m=curves[(market,'momentum')]
                r=d.net_return;other=m.net_return;beta=float(r.cov(other)/other.var())
                exposure.append(dict(market=market,strategy=name,momentum_beta=beta,
                    return_correlation=float(r.corr(other)),beta_adjusted_daily_mean=float((r-beta*other).mean()),
                    interpretation='descriptive zero-intercept-risk comparison; not causal alpha or a traded portfolio'))
        print('REVIEWED',market,flush=True)
    for name,rows in [('native_replays',replays),('accounting_checks',checks),('ranking',ranking),('forecast_metrics',forecast),
                      ('period_returns',periods),('annual_returns',annual),('concentration',concentration),('paired_uncertainty',gaps),('exposure_diagnostics',exposure),('control_checks',control_checks),('selection_differences',selection),('fit_diagnostics',fit_diagnostics)]:
        pd.DataFrame(rows).to_csv(REPORT/f'{name}.csv',index=False)
    comparison=pd.read_csv(root/'comparison.csv');comparison.to_csv(REPORT/'comparison.csv',index=False)
    for market in ('sp500','ndx'):
        fig,axes=plt.subplots(2,1,figsize=(11,8),sharex=True)
        for (mk,name),d in curves.items():
            if mk!=market:continue
            axes[0].plot(d.index,d.equity,label=name,lw=1.4)
            axes[1].plot(d.index,d.equity/d.equity.cummax().clip(lower=1)-1,lw=1.2)
        axes[0].set_title(f'{market}: exploratory PriceClose wealth, 10bps; matched 35 periods')
        axes[0].set_ylabel('Wealth, initial 1');axes[1].set_ylabel('Drawdown');axes[0].legend(fontsize=8,ncol=2)
        fig.tight_layout();(REPORT/'figures').mkdir(exist_ok=True);fig.savefig(REPORT/'figures'/f'{market}.png',dpi=140);plt.close(fig)
    verification=dict(run=str(root),native_replays=len(replays),complete_ledgers=sum(not x['prefix'] for x in checks),
        reconciled_prefixes=sum(x['prefix'] for x in checks),actual_selection_checks=trade_count,
        frozen_files_verified=len(frozen),artifact_hashes_verified=len(manifest['artifacts_sha256']),
        max_score_error=max(r['score_error'] for r in replays),
        max_wealth_error=max(r['max_wealth_error'] for r in checks),frozen_control_checks=len(control_checks))
    write(REPORT/'verification.json',verification)
    registry=[]
    for market in ('sp500','ndx'):
        for name in (*IDS,'momentum','multi_momentum','frozen_L0'):
            status=json.loads((root/market/name/'status.json').read_text())
            registry.append(dict(experiment_id='PHASE2-PILOT-1',run=str(root),market=market,strategy=name,
                status=status['status'],complete_costs=status['complete_costs'],role='new learner' if name in IDS else 'control',
                interpretation='exploratory, inspected history; no promotion'))
        registry.append(dict(experiment_id='PHASE2-PILOT-1',run=str(root),market=market,strategy='benchmark',
            status='COMPLETE',complete_costs=4,role='price-index control',
            interpretation='exploratory price index; not ETF total return'))
    pd.DataFrame(registry).to_csv(REPORT/'EXPERIMENT_REGISTER.csv',index=False)
    print(json.dumps(verification,indent=2));return verification
