"""Independent native replay, trade checks and reliability review for four paths."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xgboost as xgb

from .exit_replay import RUN
from .forensic import wealth_periods
from .lambdamart_paths import (ANCHOR,COMPACT,POLICIES,REFERENCE,STAGES,
                               apply_trust,fit_trust_policy)
from .momentum_anchor import sha,write
from .objective_alignment import metrics


ROOT = Path('artifacts/lambdamart_paths/20261101T154216847642Z')
OUT = Path('reports/lambdamart_paths')
NAMES = [s['id'] for s in STAGES]+['S4_correction_trust']
COLORS = {'C_reference_G1':'#0f766e','S1_deciles':'#7c3aed','S2_early_stop':'#2563eb',
          'S3_relative_features':'#db2777','S4_correction_trust':'#0891b2',
          'momentum':'#d97706','benchmark':'#64748b'}


def features(frame,representation):
    if representation=='relative':
        return pd.DataFrame(frame[['relative_'+f for f in COMPACT]].to_numpy(),
                            columns=COMPACT,index=frame.index)
    return frame[COMPACT]


def periods_from_ledger(path):
    daily=pd.read_csv(path/'10bps_daily.csv',index_col=0,parse_dates=True)
    trades=pd.read_csv(path/'10bps_trades.csv',parse_dates=['decision','date'])
    schedule=json.loads((path/'schedule.json').read_text())
    dates=np.array([np.datetime64(pd.Timestamp(row['execution'])) for row in schedule])
    attribution=wealth_periods(daily,dates).groupby('period').contribution.sum()
    rows=[]
    for i,trade in trades.iterrows():
        rows.append(dict(decision=trade.decision,start=trade.date,end=dates[i+1],
                         net_holding_return=float(attribution.get(i,0.)/trade.pre_equity)))
    assert abs(np.prod(1+np.array([r['net_holding_return'] for r in rows]))-daily.equity.iloc[-1])<1e-9
    return rows


def run():
    (OUT/'figures').mkdir(parents=True,exist_ok=True)
    manifest=json.loads((ROOT/'manifest.json').read_text())
    assert manifest['status']=='COMPLETE'
    for name,expected in manifest['artifacts_sha256'].items():
        assert sha(ROOT/name)==expected,name
    frozen=json.loads((ROOT/'frozen_hashes.json').read_text())
    assert all(sha(path)==h for path,h in frozen.items())
    table=pd.read_csv(ROOT/'processed_panel.csv.gz',parse_dates=['decision','execution','label_end'])
    original=pd.read_csv(ANCHOR/'monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end'])
    pd.testing.assert_frame_equal(table[original.columns],original,check_dtype=False,rtol=1e-10,atol=1e-12)
    ranked=original.groupby('decision')[COMPACT].rank(method='average',pct=True)
    np.testing.assert_allclose(table[['relative_'+f for f in COMPACT]],ranked,rtol=0,atol=1e-12)
    intervals=pd.read_csv(RUN/'ndx/observed_membership_intervals.csv',parse_dates=['join','leave'])
    replay,checks,period_rows,metrics_rows,first_cases=[],[],[],[],[]
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    for name in NAMES:
        folder=ROOT/name
        pred=pd.read_csv(folder/'predictions.csv.gz',
            parse_dates=['decision','execution','label_end','fit_cutoff','max_training_label_end'])
        if name!='S4_correction_trust':
            records=json.loads((folder/'fit_records.json').read_text())
            for record in records:
                assert pd.Timestamp(record['max_label_end'])<pd.Timestamp(record['cutoff'])
                model=xgb.XGBRanker()
                model.load_model(record['path'])
                assert model.get_booster().num_boosted_rounds()==record['selected_rounds']
                group=pred.loc[pred.model_id.eq(record['tag'])]
                if group.empty:
                    continue
                assert group.max_training_label_end.lt(group.fit_cutoff).all()
                assert group.fit_cutoff.le(group.decision).all()
                x=features(group,record['representation'])
                scores=model.predict(x)
                error=float(np.max(np.abs(scores-group.prediction)))
                assert error<1e-7
                polluted=group.assign(target=99999.,later_winner=True)
                np.testing.assert_array_equal(scores,model.predict(features(polluted,record['representation'])))
                replay.append(dict(model=name,tag=record['tag'],rows=len(group),max_score_error=error,
                    native_trees=model.get_booster().num_boosted_rounds(),
                    representation=record['representation'],grade_count=record['grade_count']))
            if name=='S2_early_stop':
                selected=json.loads((folder/'annual_rounds.json').read_text())
                curves=json.loads((folder/'inner_learning_curves.json').read_text())
                fig,axes=plt.subplots(1,3,figsize=(12,3.8),sharey=True)
                for ax,(year,info) in zip(axes,selected.items()):
                    history=curves[year]
                    stopping=history['validation_1']['ndcg@10']
                    assert info['selected_rounds']==int(np.argmax(stopping))+1
                    assert pd.Timestamp(info['inner_max_label_end'])<pd.Timestamp(info['stopping_start'])
                    assert pd.Timestamp(info['stopping_max_label_end'])<pd.Timestamp(info['outer_validation_start'])
                    assert info['inner_groups']>=60 and info['stopping_groups']==6
                    for key,label,color in [('validation_0','Inner training','#64748b'),
                                            ('validation_1','Inner stopping','#2563eb')]:
                        ax.plot(np.arange(1,len(history[key]['ndcg@10'])+1),
                                history[key]['ndcg@10'],label=label,color=color)
                    ax.axvline(info['selected_rounds'],color='#b91c1c',linestyle='--',
                               label=f"Selected {info['selected_rounds']} tree" +
                                     ('s' if info['selected_rounds']!=1 else ''))
                    ax.set_title(f'{year}: earlier six-month stopping block')
                    ax.set_xlabel('Boosting round')
                    ax.grid(alpha=.2)
                    ax.legend(fontsize=7)
                axes[0].set_ylabel('Native exponential NDCG@10')
                fig.tight_layout()
                fig.savefig(OUT/'figures/inner_stopping_curves.png',dpi=170)
                plt.close(fig)
        else:
            source=pd.read_csv(ANCHOR/'predictions.csv.gz',
                parse_dates=['decision','execution','label_end'])
            source=source.loc[source.model.eq('M1_momentum_anchor')]
            policies=json.loads((folder/'annual_trust_policies.json').read_text())
            validation=pd.read_csv(folder/'validation_predictions.csv.gz',
                parse_dates=['decision','execution','label_end'])
            for year,info in policies.items():
                saved_validation=validation.loc[validation.validation_year.eq(int(year))]
                val=original.loc[original.decision.isin(saved_validation.decision)].copy()
                source_records=json.loads((ANCHOR/'fit_records.json').read_text())
                source_record=next(r for r in source_records if r['mode']=='M1_momentum_anchor'
                                   and r['tag']==f'validation_{year}')
                native=xgb.XGBRanker()
                native.load_model(source_record['model_path'])
                margin=val.momentum_margin.to_numpy()
                val['prediction']=native.predict(val[COMPACT],base_margin=margin)
                val['base_margin']=margin
                val['learned_correction']=val.prediction-val.base_margin
                reproduced=fit_trust_policy(val,info['outer_cutoff'])
                assert reproduced['policy']==info['policy']
                assert abs(reproduced['threshold']-info['threshold'])<1e-12
                for a,b in zip(reproduced['attempts'],info['attempts']):
                    assert a['policy']==b['policy']
                    assert abs(a['exponential_ndcg10']-b['exponential_ndcg10'])<1e-12
                raw=source.loc[source.decision.dt.year.eq(int(year))]
                actual=apply_trust(raw,info['policy'],info['threshold']).sort_values(['decision','ticker'])
                expected=pred.loc[pred.decision.dt.year.eq(int(year))].sort_values(['decision','ticker'])
                np.testing.assert_allclose(actual.prediction,expected.prediction,rtol=0,atol=1e-12)
                polluted=apply_trust(raw.assign(target=-99999.),info['policy'],info['threshold'])
                np.testing.assert_array_equal(actual.prediction.to_numpy(),
                    polluted.sort_values(['decision','ticker']).prediction.to_numpy())
            if policies['2026']['policy']=='prior_only':
                for bps in (0,5,10,25):
                    actual=pd.read_csv(folder/f'later_{name}/{bps}bps_daily.csv')
                    expected=pd.read_csv(ANCHOR/f'later/momentum/{bps}bps_daily.csv')
                    np.testing.assert_allclose(actual.equity,expected.equity,rtol=0,atol=1e-10)
        for window in ('legacy','later'):
            path=folder/(window+'_'+name)
            for bps in (0,5,10,25):
                trades=pd.read_csv(path/f'{bps}bps_trades.csv',parse_dates=['decision'])
                for trade in trades.itertuples():
                    q=pred.loc[pred.decision.eq(trade.decision)]
                    expected=set(q.sort_values(['prediction','ticker'],ascending=[False,True]).head(10).ticker)
                    weights=json.loads(trade.target_weights)
                    active=set(intervals.loc[intervals['join'].le(trade.decision)&
                        (intervals.leave.isna()|intervals.leave.gt(trade.decision)),'ric'])
                    assert set(weights)==expected and expected<=active
                    assert all(abs(v-.1)<1e-12 for v in weights.values())
                    checks.append(dict(model=name,window=window,bps=bps,decision=trade.decision))
            period_rows.extend([dict(window=window,model=name,**r) for r in periods_from_ledger(path)])
        metrics_rows.append(pd.read_csv(folder/'metrics.csv'))
        case=pd.read_csv(folder/'first_later_case.csv',parse_dates=['decision','execution','label_end'])
        a,b=case.execution.iloc[0],case.label_end.iloc[0]
        case['future_price_close_return']=case.target+(prices.at[b,'.SPX']/prices.at[a,'.SPX']-1)
        expected=prices.loc[b,case.ticker].to_numpy()/prices.loc[a,case.ticker].to_numpy()-1
        np.testing.assert_allclose(expected,case.future_price_close_return,rtol=0,atol=1e-10)
        first_cases.append(case)
    pd.concat(first_cases,ignore_index=True).to_csv(OUT/'first_real_cases.csv',index=False)
    pd.DataFrame(replay).to_csv(OUT/'native_model_replay.csv',index=False)
    pd.DataFrame(checks).to_csv(OUT/'trade_selection_checks.csv',index=False)
    pd.DataFrame(period_rows).to_csv(OUT/'monthly_net_returns.csv',index=False)
    combined=pd.concat(metrics_rows,ignore_index=True)
    control=pd.read_csv(REFERENCE/'metrics.csv')
    control=control.loc[control.model.eq('G1_exponential')].assign(model='C_reference_G1')
    imported=pd.read_csv(ANCHOR/'metrics.csv')
    imported=imported.loc[imported.model.isin(['momentum','benchmark'])]
    pd.concat([combined,control,imported],ignore_index=True).to_csv(OUT/'comparison.csv',index=False)
    fig,axes=plt.subplots(1,2,figsize=(12,4.8),sharey=True)
    for ax,window in zip(axes,('legacy','later')):
        for name,color in COLORS.items():
            path=(REFERENCE/f'{window}_G1_exponential' if name=='C_reference_G1' else
                  ANCHOR/window/name if name in ('momentum','benchmark') else
                  ROOT/name/(window+'_'+name))
            daily=pd.read_csv(path/'10bps_daily.csv',index_col=0,parse_dates=True)
            ax.plot(daily.index,daily.equity,label=name.replace('_',' '),color=color,
                    linewidth=2. if name=='S4_correction_trust' else 1.4,
                    zorder=5 if name=='S4_correction_trust' else 2,
                    linestyle='--' if name=='S4_correction_trust' else '-')
        ax.set_title('Original 24 holding periods' if window=='legacy' else 'Later eight holding periods (inspected)')
        ax.set_ylabel('Wealth from 1 unit, costs 10 bps')
        ax.tick_params(axis='x',labelrotation=25)
        ax.grid(alpha=.2)
    axes[0].legend(fontsize=6.5,ncol=2)
    fig.tight_layout()
    fig.savefig(OUT/'figures/wealth_comparison.png',dpi=170)
    plt.close(fig)
    reliability=pd.read_csv(ROOT/'S4_correction_trust/reliability_by_decision.csv',parse_dates=['decision'])
    anchor_periods=[]
    for window in ('legacy','later'):
        anchor_periods.extend([dict(window=window,**r)
            for r in periods_from_ledger(ANCHOR/window/'M1_momentum_anchor')])
    reliability=reliability.merge(pd.DataFrame(anchor_periods),on='decision',validate='one_to_one')
    reliability.to_csv(OUT/'reliability_with_outcomes.csv',index=False)
    strata=reliability.groupby(['window','high_margin']).agg(
        months=('decision','size'),mean_ndcg=('full_anchor_exponential_ndcg10','mean'),
        mean_rank_ic=('full_anchor_rank_ic','mean'),mean_net_month=('net_holding_return','mean'))
    strata.to_csv(OUT/'reliability_strata.csv')
    write(OUT/'verification.json',dict(saved_artifacts_verified=len(manifest['artifacts_sha256']),
        frozen_files_unchanged=len(frozen),native_new_outer_models_replayed=len(replay),
        max_native_score_error=max(r['max_score_error'] for r in replay),
        actual_trade_selection_checks=len(checks),period_returns_reconstructed=len(period_rows),
        later_prior_only_policy_equals_momentum=True))
    print((OUT/'verification.json').read_text())


if __name__=='__main__':
    run()
