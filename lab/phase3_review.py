"""Replay registered Phase3 native models, decisions and financial ledgers."""
import json
from pathlib import Path
import numpy as np,pandas as pd,joblib
from scipy.special import expit
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .phase3 import OUT,P2,NEW,extra_metrics
from .phase3_models import predict,train_hash,EXTRA
from .phase3_risk import STATE,market_states
from .phase2 import mature,COMPACT
from .six_models import equal_month_weights
from .exit_replay import RUN,load_events,reconcile_events
from .operational_research import membership
from .lambdamart_paths import sha,write,metrics

def read(path):
    q=pd.read_csv(path,float_precision='round_trip')
    for c in ('decision','execution','label_end','date'):
        if c in q:q[c]=pd.to_datetime(q[c])
    return q

def monthly_returns(daily,trades,base):
    orders={r.date:r for r in trades.itertuples()};values=[]
    for a,b in zip(base[:-1],base[1:]):
        x=a['execution'];y=b['execution']
        start=float(orders[x].pre_equity) if x in orders else float(daily.at[x,'equity'])
        end=float(orders[y].pre_equity) if y in orders else float(daily.at[y,'equity'])
        values.append(dict(decision=a['decision'],start=x,end=y,net_return=end/start-1))
    assert abs(np.prod([1+r['net_return'] for r in values])-daily.equity.iloc[-1])<1e-9
    return values

def review(root):
    m=json.loads((root/'manifest.json').read_text());assert m['status'] in ('EXECUTED_PENDING_REVIEW','COMPLETE_REVIEWED','COMPLETE_REVIEWED_WITH_BLOCKED')
    assert all(sha(root/p)==h for p,h in m['artifacts_sha256'].items())
    frozen=json.loads((root/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in frozen.items())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events()
    native=[];ranking=[];market_checks=[];state_checks=[];allocation_checks=[];ledgers=[];periods=[];annual=[];concentration=[];controls=[];decisions=[]
    for market in ('sp500','ndx'):
        mr=root/market;table=read(mr/'feature_panel.csv.gz');members=membership(market,prices);instrument='.SPX' if market=='sp500' else '.NDX'
        states=pd.read_csv(mr/'market_states.csv',index_col=0,parse_dates=True,float_precision='round_trip')
        for date in pd.to_datetime(['2021-12-31','2022-06-30','2023-10-31','2026-06-30']):
            # Independent one-date raw calculation avoids rebuilding every earlier state.
            x=prices.loc[:date,instrument].tail(253);r=x.pct_change(fill_method=None).iloc[1:]
            names=sorted(set(members.members(date))&set(prices.columns));h=prices.loc[:date,names].tail(200)
            have=h.columns[h.notna().all()]
            expected=dict(return63=x.iloc[-1]/x.iloc[-64]-1,vol63=r.tail(63).std()*np.sqrt(252),
                drawdown252=x.iloc[-1]/x.max()-1,breadth200=float((h[have].iloc[-1]>=h[have].mean()).mean()),
                members=len(names),breadth_observed=len(have),close=x.iloc[-1],
                ma150=x.tail(150).mean(),ma200=x.tail(200).mean(),ma250=x.tail(250).mean())
            for key,value in expected.items():np.testing.assert_allclose(value,states.at[date,key],atol=1e-10,rtol=1e-10)
            state_checks.append(dict(market=market,date=date))
        for name in NEW:
            folder=mr/name;pred=read(folder/'predictions.csv.gz');valid=read(folder/'validation_predictions.csv.gz')
            ranking.append(dict(market=market,strategy=name,**metrics(pred).select_dtypes('number').mean().to_dict()))
            for rec in json.loads((folder/'fits.json').read_text()):
                assert sha(rec['path'])==rec['sha256'];d=joblib.load(rec['path']);tr=mature(table,rec['cutoff']);w=equal_month_weights(tr)
                assert train_hash(tr,d['features'])==rec['train_hash'];assert tr.label_end.max()<pd.Timestamp(rec['cutoff'])
                np.testing.assert_allclose(d['scale'].mean_,np.average(tr[d['features']],axis=0,weights=w),atol=1e-12,rtol=1e-12)
                q=(valid if rec['kind']=='validation' else pred);q=q.loc[q.model_id.eq(rec['path'])]
                assert len(q)>0 and tr.label_end.max()<q.decision.min()
                p=predict(d,q);manual=predict(d,q,True);error=float(np.max(np.abs(p-q.prediction)))
                np.testing.assert_allclose(p,q.prediction,atol=1e-10,rtol=1e-10);np.testing.assert_allclose(manual,p,atol=1e-10,rtol=1e-10)
                z=q.assign(target=1e9,label_end=pd.Timestamp('2099-01-01'));np.testing.assert_array_equal(predict(d,z,True),manual)
                native.append(dict(market=market,strategy=name,kind=rec['kind'],path=rec['path'],error=error,
                    warnings='; '.join(rec['warnings']),reused=bool(rec.get('reused_from')) or (folder/'reused.json').exists()))
        folder=mr/'B2_gated_blend';pred=read(folder/'predictions.csv.gz');vp=read(folder/'validation_predictions.csv.gz')
        for gate in json.loads((folder/'gates.json').read_text()):
            va=vp.loc[vp.validation_year.eq(gate['year'])];assert va.label_end.max()<pd.Timestamp(gate['cutoff'])
            ref=metrics(va.assign(prediction=va.lambda_score,model='ref'));cand=metrics(va.assign(prediction=va.candidate_score,model='cand'))
            active=bool(cand.exponential_ndcg10.mean()>ref.exponential_ndcg10.mean() and cand.rank_ic.mean()>=ref.rank_ic.mean());assert active==gate['active']
            q=pred.loc[pred.decision.dt.year.eq(gate['year'])]
            expected=.5*q.groupby('decision').lambda_score.rank(pct=True)+.5*q.groupby('decision').ridge_score.rank(pct=True)
            np.testing.assert_allclose(q.prediction,expected if active else q.lambda_score,atol=1e-12)
            decisions.append(dict(market=market,kind='ensemble_gate',**gate))
        ranking.append(dict(market=market,strategy='B2_gated_blend',**metrics(pred).select_dtypes('number').mean().to_dict()))
        examples=read(mr/'market_model/monthly_examples.csv').set_index('decision')
        for folder in mr.glob('market_model_*'):
            pred=read(folder/'predictions.csv')
            gates=json.loads((folder/'gates.json').read_text())
            for rec in json.loads((folder/'fits.json').read_text()):
                assert sha(rec['path'])==rec['sha256'];d=joblib.load(rec['path'])
                train=examples.loc[pd.to_datetime(rec['training_decisions'])]
                assert train.label_end.max()<pd.Timestamp(rec['cutoff']);assert str(train.label_end.max())==rec['max_label_end']
                np.testing.assert_allclose(d['scaler'].mean_,train[STATE].mean(),atol=1e-12,rtol=1e-12)
                score_dates=pd.to_datetime(rec['score_decisions']);x=d['scaler'].transform(states.loc[score_dates,STATE]);prob=expit(x@d['model'].coef_[0]+d['model'].intercept_[0])
                np.testing.assert_allclose(prob,d['model'].predict_proba(x)[:,1],atol=1e-12)
                year=int(Path(rec['path']).stem.split('_')[1]);gate=next(g for g in gates if g['year']==year)
                if rec['kind']=='validation':
                    y=examples.loc[score_dates,'loss'].to_numpy();prior=float(train.loss.mean());eps=1e-12
                    ll=lambda z:float(-np.mean(y*np.log(np.clip(z,eps,1-eps))+(1-y)*np.log(np.clip(1-z,eps,1-eps))))
                    brier=float(np.mean((prob-y)**2));pb=float(np.mean((prior-y)**2))
                    assert abs(brier-gate['brier'])<1e-12 and abs(pb-gate['prior_brier'])<1e-12
                    assert bool(brier<pb and ll(prob)<=ll(np.full(len(y),prior)))==gate['active']
                if rec['kind']=='outer':
                    q=pred.loc[pred.year.eq(score_dates[0].year)]
                    np.testing.assert_allclose(prob,q.probability,atol=1e-12)
                    target=(prob<=.5).astype(float) if gate['active'] else (states.loc[score_dates,'close']>=states.loc[score_dates,'ma200']).astype(float)
                    np.testing.assert_array_equal(q.desired.to_numpy(),np.asarray(target))
                market_checks.append(dict(market=market,scope=folder.name,**rec))
            decisions.extend(dict(market=market,kind='market_gate',scope=folder.name,**g) for g in json.loads((folder/'gates.json').read_text()))
        print('MODELS_REVIEWED',market,flush=True)
    curves={};case_rows=[]
    for file in sorted(root.glob('*/*/*/metrics.csv')):
        folder=file.parent;market,scope,name=folder.parts[-3:];members=membership(market,prices)
        base=json.loads((folder/'base_schedule.json').read_text())
        for row in base:
            for k in ('decision','execution'):row[k]=pd.Timestamp(row[k])
        rows=read(file);case_rows.extend(rows.to_dict('records'))
        for row in rows.itertuples():
            bps=int(row.bps);daily=pd.read_csv(folder/f'{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');trades=read(folder/f'{bps}bps_trades.csv')
            # Every cost ledger has already used independent reconcile_events at execution.
            # Reviewer repeats it on ALL costs, including corporate actions.
            journal=json.loads((folder/f'{bps}bps_events.json').read_text());check=reconcile_events(prices,daily,trades,bps,events,journal)
            ledgers.append(dict(market=market,scope=scope,strategy=name,bps=bps,prefix=False,**check))
            if scope=='recent' and name.endswith('_full'):
                selector=name.removesuffix('_full');old=pd.read_csv(P2/market/selector/f'{bps}bps_daily.csv',index_col=0,parse_dates=True)
                np.testing.assert_allclose(daily.equity,old.equity,atol=1e-10,rtol=1e-10)
                controls.append(dict(market=market,selector=selector,bps=bps,max_error=float(np.max(np.abs(daily.equity-old.equity)))))
            if bps!=10:continue
            schedule=json.loads((folder/f'{bps}bps_schedule.json').read_text());orders={pd.Timestamp(r['execution']):r for r in schedule[:-1]}
            for t in trades.itertuples():
                r=orders[t.date];weights=json.loads(t.target_weights);assert abs(sum(weights.values())-1)<1e-10
                info=pd.Timestamp(r.get('information_decision',r['decision']))
                assert info<=pd.Timestamp(r['decision'])<t.date
                if not name.startswith('native'):
                    old=json.loads(t.pre_stock_values);post=json.loads(t.post_stock_values)
                    increases={s for s,v in post.items() if v>old.get(s,0)+1e-9}
                    # All monthly new selections and midmonth increases must be members.
                    assert increases<=members.members(info), (name,info,increases-members.members(info))
                allocation_checks.append(dict(market=market,scope=scope,strategy=name,date=t.date))
            pr=pd.DataFrame(monthly_returns(daily,trades,base));periods.extend(pr.assign(market=market,scope=scope,strategy=name).to_dict('records'))
            previous=daily.equity.shift(1).fillna(1.)
            annual.extend(dict(market=market,scope=scope,strategy=name,year=int(y),net_return=float(g.equity.iloc[-1]/previous.loc[g.index[0]]-1)) for y,g in daily.groupby(daily.index.year))
            from .lseg import attribution_from_ledger
            att,sm=attribution_from_ledger(daily);v=att.drop(['CASH','COST'],errors='ignore').wealth_contribution;positive=v[v>0].sort_values(ascending=False)
            for top in (1,5,10):concentration.append(dict(market=market,scope=scope,strategy=name,top=top,names=';'.join(positive.head(top).index),
                positive_share=float(positive.head(top).sum()/positive.sum()) if positive.sum() else None,
                net_share=float(positive.head(top).sum()/sm['net_gain']) if sm['net_gain'] else None))
            curves[(market,scope,name)]=daily
        print('LEDGER_REVIEWED',market,scope,name,flush=True)
    for file in sorted(root.glob('*/*/*/prefix_*bps_daily.csv')):
        folder=file.parent;market,scope,name=folder.parts[-3:];bps=int(file.name.split('_')[1].removesuffix('bps'))
        d=pd.read_csv(file,index_col=0,parse_dates=True,float_precision='round_trip')
        t=read(folder/f'prefix_{bps}bps_trades.csv');j=json.loads((folder/f'prefix_{bps}bps_events.json').read_text())
        check=reconcile_events(prices,d,t,bps,events,j)
        ledgers.append(dict(market=market,scope=scope,strategy=name,bps=bps,prefix=True,**check))
    for name,records in [('native_replay',native),('market_model_replay',market_checks),('state_checks',state_checks),('allocation_order_checks',allocation_checks),
                         ('accounting_checks',ledgers),('period_returns',periods),('annual_returns',annual),('concentration',concentration),('gates',decisions),('ranking',ranking),('control_checks',controls)]:
        pd.DataFrame(records).to_csv(OUT/f'{name}.csv',index=False)
    pd.DataFrame(case_rows).to_csv(OUT/'comparison.csv',index=False)
    opp=[];per=pd.DataFrame(periods)
    for (market,scope,name),g in per.groupby(['market','scope','strategy']):
        if scope not in ('recent','stress2022'):continue
        selector=name.rsplit('_',2)[0] if name.startswith('frozen_L0') else name.split('_')[0]
        if name.startswith('frozen_L0'):selector='frozen_L0'
        ref=per.loc[per.market.eq(market)&per.scope.eq(scope)&per.strategy.eq(selector+'_full')]
        if len(ref)!=len(g):continue
        a=g.merge(ref[['decision','net_return']],on='decision',suffixes=('_policy','_full'),validate='one_to_one')
        opp.append(dict(market=market,scope=scope,strategy=name,full_loss_months=int(a.net_return_full.lt(0).sum()),
            loss_months_improved=int((a.net_return_full.lt(0)&a.net_return_policy.gt(a.net_return_full)).sum()),
            profitable_months_missed=int((a.net_return_full.gt(0)&a.net_return_policy.lt(a.net_return_full)).sum()),
            mean_return_difference=float((a.net_return_policy-a.net_return_full).mean())))
    pd.DataFrame(opp).to_csv(OUT/'opportunity_cost.csv',index=False)
    (OUT/'figures').mkdir(exist_ok=True)
    for market in ('sp500','ndx'):
        for scope,selector in [('recent','momentum'),('recent','frozen_L0'),('stress2022','native')]:
            fig,axes=plt.subplots(3,1,figsize=(11,9),sharex=True)
            for policy in ('full','fixed50','trend_monthly','trend_daily','breadth_daily','drawdown_daily','learned_monthly'):
                name=selector+'_'+policy;d=curves.get((market,scope,name))
                if d is None:continue
                axes[0].plot(d.index,d.equity,label=policy,lw=1.3)
                axes[1].plot(d.index,d.equity/d.equity.cummax().clip(lower=1)-1,lw=1.)
                axes[2].plot(d.index,1-d.cash/d.equity,lw=1.)
            axes[0].set_title(f'{market} {scope} {selector}: PriceClose,10bps,zero-interest cash')
            axes[0].set_ylabel('Wealth');axes[1].set_ylabel('Drawdown');axes[2].set_ylabel('Equity fraction');axes[0].legend(ncol=3,fontsize=8)
            fig.tight_layout();fig.savefig(OUT/'figures'/f'{market}_{scope}_{selector}.png',dpi=140);plt.close(fig)
    summary=dict(run=str(root),stock_model_replays=len(native),market_model_replays=len(market_checks),state_checks=len(state_checks),
        complete_ledgers=sum(not r['prefix'] for r in ledgers),reconciled_prefixes=sum(r['prefix'] for r in ledgers),order_checks=len(allocation_checks),frozen_control_matches=len(controls),
        frozen_files_verified=len(frozen),artifact_hashes_verified=len(m['artifacts_sha256']),
        max_score_error=max(r['error'] for r in native),max_wealth_error=max(r['max_wealth_error'] for r in ledgers))
    write(OUT/'verification.json',summary);print(json.dumps(summary,indent=2));return summary
