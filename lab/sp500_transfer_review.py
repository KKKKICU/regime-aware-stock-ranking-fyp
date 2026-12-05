"""Independent S&P source/feature/model/selection and share/cash return review."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from .engine import _features_one,FEATURES
from .exit_replay import RUN
from .forensic import wealth_periods
from .lambdamart_paths import COMPACT,sha,write,metrics
from .momentum_anchor import mature_rows
from .sp500_transfer import SPEC,validate_overlap,research_frozen_hashes

OUT=Path('reports/sp500_transfer')


def read_panel(path):
    # Rebuilt float64 features must survive CSV reload bit for bit for fingerprint replay.
    return pd.read_csv(path,parse_dates=['decision','execution','label_end'],float_precision='round_trip')


def review(root):
    manifest=json.loads((root/'manifest.json').read_text())
    assert manifest['status'] in ('COMPLETE','COMPLETE_WITH_BLOCKED_PORTFOLIOS')
    assert all(sha(root/p)==h for p,h in manifest['artifacts_sha256'].items())
    all_frozen=json.loads((root/'frozen_hashes.json').read_text())
    frozen=research_frozen_hashes(all_frozen)
    ignored=[dict(path=p,recorded_sha256=h,current_sha256=sha(p) if Path(p).exists() else None,
        reason='macOS Finder folder metadata; not a research input') for p,h in all_frozen.items() if p not in frozen]
    write(OUT/'excluded_desktop_metadata.json',ignored)
    assert all(sha(p)==h for p,h in frozen.items())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    table=read_panel(root/'monthly_feature_panel.csv.gz')
    old=pd.read_csv(RUN/'sp500/monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end'])
    old_count=validate_overlap(table,old)
    assert not table.duplicated(['decision','ticker']).any()
    # Independent raw-endpoint checks of all observed target values. Unknowns stay unknown.
    known=table.loc[table.target.notna()]
    raw=prices.to_numpy();a=prices.index.get_indexer(known.execution);b=prices.index.get_indexer(known.label_end)
    c=prices.columns.get_indexer(known.ticker);benchmark=prices.columns.get_loc('.SPX')
    assert min(a.min(),b.min(),c.min())>=0
    direct=raw[b,c]/raw[a,c]-raw[b,benchmark]/raw[a,benchmark]
    np.testing.assert_allclose(direct,known.target,rtol=0,atol=1e-10)
    feature_checks=[]
    for date in pd.to_datetime(['2023-10-31','2024-06-28','2025-06-30','2026-08-31']):
        frame=table.loc[table.decision.eq(date)]
        for row in frame.iloc[[0,len(frame)//2,-1]].itertuples():
            independent=_features_one(prices.loc[:date],prices.loc[:date,'.SPX'],row.ticker)
            for f in FEATURES:
                error=abs(independent[f]-getattr(row,f))
                assert error<1e-10
                feature_checks.append(dict(decision=date,ticker=row.ticker,feature=f,error=error))
    pred=read_panel(root/'predictions.csv.gz')
    val=read_panel(root/'validation_predictions.csv.gz')
    records=json.loads((root/'fit_records.json').read_text())
    replay=[];native_outer=[]
    for record in records:
        train=mature_rows(table,record['cutoff'])
        assert len(train)==record['rows'] and train.decision.nunique()==record['groups']
        assert str(train.label_end.max())==record['max_label_end']
        assert train.label_end.max()<pd.Timestamp(record['cutoff'])
        fingerprint=train[['decision','ticker','label_end','target']+COMPACT]
        digest=hashlib.sha256(pd.util.hash_pandas_object(fingerprint,index=False).to_numpy().tobytes()).hexdigest()
        assert digest==record['training_sha256']
        model=xgb.XGBRanker();model.load_model(record['path'])
        assert sha(record['path'])==record['model_sha256']
        assert model.get_booster().num_boosted_rounds()==record['selected_rounds']
        assert model.get_booster().feature_names==COMPACT
        objective=json.loads(model.get_booster().save_config())['learner']['objective']
        assert objective['name']=='rank:ndcg' and objective['lambdarank_param']['ndcg_exp_gain']=='1'
        group=(val if record['tag'].startswith('validation_') else pred)
        group=group.loc[group.model_id.eq(record['tag'])].copy()
        assert len(group)
        assert pd.to_datetime(group.max_training_label_end).lt(pd.to_datetime(group.fit_cutoff)).all()
        assert pd.to_datetime(group.fit_cutoff).le(group.decision).all()
        values=model.predict(group[COMPACT]);error=float(np.max(np.abs(values-group.prediction)))
        assert error<1e-7
        polluted=group.assign(target=999999.,label_end=pd.Timestamp('2099-01-01'))
        np.testing.assert_array_equal(values,model.predict(polluted[COMPACT]))
        np.testing.assert_allclose(group[['bias']+['contribution_'+f for f in COMPACT]].sum(axis=1),values,rtol=0,atol=3e-6)
        if record['tag'].startswith('outer_'):
            group['prediction']=values;native_outer.append(group)
        replay.append(dict(tag=record['tag'],trees=record['selected_rounds'],rows=len(group),max_score_error=error,
                           training_fingerprint_reproduced=True))
    computed=metrics(pd.concat(native_outer)).sort_values('decision').reset_index(drop=True)
    saved=pd.read_csv(root/'ranking_metrics.csv',parse_dates=['decision']).sort_values('decision').reset_index(drop=True)
    for column in ['rank_ic','exponential_ndcg10','linear_ndcg10','later_best10_capture']:
        np.testing.assert_allclose(computed[column],saved[column],rtol=0,atol=1e-12)
    choices=json.loads((root/'annual_rounds.json').read_text());curves=json.loads((root/'inner_curves.json').read_text())
    for year,info in choices.items():
        model=xgb.XGBRanker();model.load_model(info['path'])
        assert sha(info['path'])==info['model_sha256']
        assert model.best_iteration+1==info['selected_rounds']==1+int(np.argmax(curves[year]['validation_1']['ndcg@10']))
        assert model.get_booster().num_boosted_rounds()==info['actual_built_rounds']
        assert info['inner_groups']>=60 and info['stopping_groups']==6
        assert pd.Timestamp(info['inner_max_label_end'])<pd.Timestamp(info['stopping_start'])
        assert pd.Timestamp(info['stopping_max_label_end'])<pd.Timestamp(info['outer_validation_start'])
    intervals=pd.read_csv(RUN/'sp500/observed_membership_intervals.csv',parse_dates=['join','leave'])
    annual=[];periods=[];trade_checks=[];endpoint_checks=[];reconciliation=[];concentration=[]
    schedule=json.loads((root/'matched_base_schedule.json').read_text())
    dates=np.array([np.datetime64(pd.Timestamp(row['execution'])) for row in schedule])
    for name in [SPEC['id'],'momentum','benchmark']:
        folder=root/name
        q=pred if name==SPEC['id'] else table.loc[table.decision.isin(pred.decision)].assign(prediction=lambda x:x.mom12_1)
        reconciliation.extend([dict(strategy=name,**r) for r in json.loads((folder/'reconciliation.json').read_text())])
        if (folder/'concentration.json').exists():
            concentration.extend([dict(strategy=name,**r) for r in json.loads((folder/'concentration.json').read_text())])
        for bps in (0,5,10,25):
            file=folder/f'{bps}bps_daily.csv'
            if not file.exists():continue  # Failure JSON/prefix remains explicit, never a complete result.
            daily=pd.read_csv(file,index_col=0,parse_dates=True)
            trades=pd.read_csv(folder/f'{bps}bps_trades.csv',parse_dates=['decision','date'])
            assert abs(trades.pre_equity.iloc[0]-1)<1e-12
            if name!='benchmark':
                assert len(trades)==35
                for trade in trades.itertuples():
                    group=q.loc[q.decision.eq(trade.decision)]
                    expected=set(group.sort_values(['prediction','ticker'],ascending=[False,True]).head(10).ticker)
                    weights=json.loads(trade.target_weights)
                    active=set(intervals.loc[intervals['join'].le(trade.decision)&
                        (intervals.leave.isna()|intervals.leave.gt(trade.decision)),'ric'])
                    assert set(weights)==expected and expected<=active
                    assert all(abs(v-.1)<1e-12 for v in weights.values())
                    trade_checks.append(dict(strategy=name,bps=bps,decision=trade.decision))
            attribution=wealth_periods(daily,dates).groupby('period').contribution.sum()
            rows=[]
            for i in range(len(schedule)-1):
                start,end=pd.Timestamp(dates[i]),pd.Timestamp(dates[i+1])
                trade=trades.loc[trades.date.eq(start)]
                if len(trade):
                    t=trade.iloc[0];capital=float(t.pre_equity)
                    weights=json.loads(t.target_weights);ratio=float(t.post_equity/t.pre_equity)
                else:capital=float(daily.at[start,'equity']);weights={'.SPX':1.};ratio=1.
                net=float(attribution.get(i,0.)/capital)
                rows.append(dict(strategy=name,bps=bps,period=i,decision=schedule[i]['decision'],
                    start=start,end=end,net_return=net,wealth_contribution=float(attribution.get(i,0.))))
                # All actual selected paths in this completed run have no economic exit events.
                gross=sum(w*(prices.at[end,ticker]/prices.at[start,ticker]-1) for ticker,w in weights.items())
                independent=ratio*(1+gross)-1
                assert abs(independent-net)<1e-12
                endpoint_checks.append(dict(strategy=name,bps=bps,period=i,independent_net_return=independent,
                                            ledger_net_return=net,error=abs(independent-net)))
            assert abs(np.prod([1+r['net_return'] for r in rows])-daily.equity.iloc[-1])<1e-9
            periods.extend(rows)
            for year,g in daily.groupby(daily.index.year):
                annual.append(dict(strategy=name,bps=bps,year=int(year),start=g.index[0],end=g.index[-1],
                    net_return=float((1+g.net_return).prod()-1),partial_year=bool(year in (2023,2026))))
    pd.DataFrame(replay).to_csv(OUT/'native_replay.csv',index=False)
    pd.DataFrame(feature_checks).to_csv(OUT/'scalar_feature_checks.csv',index=False)
    pd.DataFrame(trade_checks).to_csv(OUT/'trade_selection_checks.csv',index=False)
    pd.DataFrame(endpoint_checks).to_csv(OUT/'independent_endpoint_checks.csv',index=False)
    pd.DataFrame(periods).to_csv(OUT/'monthly_returns.csv',index=False)
    pd.DataFrame(annual).to_csv(OUT/'annual_returns.csv',index=False)
    pd.DataFrame(concentration).to_csv(OUT/'concentration.csv',index=False)
    first=pred.loc[pred.decision.eq(pred.decision.min())].copy()
    first['later_observed_rank']=first.target.rank(method='first',ascending=False)
    first.to_csv(OUT/'first_real_case.csv',index=False)
    comparison=pd.read_csv(root/'comparison.csv');comparison.to_csv(OUT/'comparison.csv',index=False)
    (OUT/'figures').mkdir(exist_ok=True)
    fig,axes=plt.subplots(1,2,figsize=(12,4.5))
    labels={SPEC['id']:'LambdaMART on S&P stocks','momentum':'Momentum on S&P stocks','benchmark':'S&P 500 price benchmark'}
    for name,color in [(SPEC['id'],'#2563eb'),('momentum','#d97706'),('benchmark','#475569')]:
        file=root/name/'10bps_daily.csv'
        if file.exists():
            d=pd.read_csv(file,index_col=0,parse_dates=True)
            axes[0].plot(d.index,d.equity,label=labels[name],color=color,linewidth=1.8)
            axes[1].plot(d.index,d.equity/np.maximum.accumulate(np.r_[1.,d.equity.to_numpy()])[1:]-1,color=color)
    axes[0].set_title('S&P constituent test: Nov2023–Oct2026');axes[0].set_ylabel('Wealth from 1; costs10bps')
    axes[0].legend(fontsize=7);axes[1].set_title('Drawdown from prior peak');axes[1].set_ylabel('Drawdown')
    for ax in axes:ax.grid(alpha=.2);ax.tick_params(axis='x',labelrotation=25)
    fig.tight_layout();fig.savefig(OUT/'figures/sp500_wealth.png',dpi=170);plt.close(fig)
    result=dict(run=str(root),artifacts_verified=len(manifest['artifacts_sha256']),frozen_files_unchanged=len(frozen),
        excluded_desktop_metadata_files=len(ignored),old_panel_rows_verified=old_count,new_panel_rows=len(table)-old_count,observed_targets_recomputed=len(known),
        scalar_feature_checks=len(feature_checks),native_models_replayed=len(replay),inner_selectors_verified=len(choices),
        training_fingerprints_reproduced=len(replay),max_score_error=max(r['max_score_error'] for r in replay),
        actual_trade_checks=len(trade_checks),period_returns_reconstructed=len(periods),
        independent_endpoint_checks=len(endpoint_checks),complete_ledgers=sum(not r.get('prefix',False) for r in reconciliation),
        blocked_prefixes=sum(r.get('prefix',False) for r in reconciliation),max_wealth_error=max(r['max_wealth_error'] for r in reconciliation))
    write(OUT/'verification.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('run',type=Path)
    review(parser.parse_args().run)
