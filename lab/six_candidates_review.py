"""Independent learner replay, two deterministic refits, gates and portfolio audit."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd
from scipy.special import expit
import xgboost as xgb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from .six_models import SPECS,load_model,raw_predict,fit_learner
from .six_candidates import (CONTROL,ANCHOR,COMPACT,blend_scores,fit_partner_gate,
    fit_downside_gate,frozen_validation,split_history,sha,write)
from .momentum_anchor import mature_rows
from .exit_replay import RUN
from .forensic import wealth_periods

OUT=Path('reports/six_candidates')


def audit(root,previous_run=None):
    manifest=json.loads((root/'manifest.json').read_text())
    assert manifest['status'] in ('COMPLETE','COMPLETE_WITH_BLOCKED_PORTFOLIOS')
    assert all(sha(root/p)==h for p,h in manifest['artifacts_sha256'].items())
    frozen=json.loads((root/'frozen_hashes.json').read_text())
    assert all(sha(p)==h for p,h in frozen.items())
    prior_files=0;unchanged_models=0
    if previous_run:
        prior_manifest=json.loads((previous_run/'manifest.json').read_text())
        assert all(sha(previous_run/p)==h for p,h in prior_manifest['artifacts_sha256'].items())
        prior_files=len(prior_manifest['artifacts_sha256'])+1
        for spec in SPECS:
            for path in (root/spec['id']/'models').glob('*'):
                if path.suffix in ('.json','.joblib'):
                    assert sha(path)==sha(previous_run/spec['id']/'models'/path.name)
                    unchanged_models+=1
            old=pd.read_csv(previous_run/spec['id']/'effective_predictions.csv.gz')
            new=pd.read_csv(root/spec['id']/'effective_predictions.csv.gz')
            np.testing.assert_array_equal(old.prediction,new.prediction)
            for bps in (0,5,10,25):
                a=pd.read_csv(previous_run/f'matched_{spec["id"]}/{bps}bps_daily.csv')
                b=pd.read_csv(root/f'matched_{spec["id"]}/{bps}bps_daily.csv')
                np.testing.assert_array_equal(a.equity,b.equity)
    table=pd.read_csv(ANCHOR/'monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end'])
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    intervals=pd.read_csv(RUN/'ndx/observed_membership_intervals.csv',parse_dates=['join','leave'])
    native_validation={};replays=[];selector_rows=[];refit_checks=[]
    for spec in [s for s in SPECS if s['family']!='blend']:
        folder=root/spec['id']
        records=json.loads((folder/'fit_records.json').read_text())
        outer=pd.read_csv(folder/'predictions.csv.gz',parse_dates=['decision','execution','label_end'])
        validation=pd.read_csv(folder/'validation_predictions.csv.gz',parse_dates=['decision','execution','label_end'])
        for record in records:
            assert sha(record['path'])==record['model_sha256']
            cutoff=pd.Timestamp(record['cutoff'])
            train=mature_rows(table,cutoff)
            assert len(train)==record['rows'] and train.decision.nunique()==record['groups']
            assert str(train.label_end.max())==record['max_label_end'] and train.label_end.max()<cutoff
            # Independently reconstruct fitted targets and the exact chronological weighting.
            sizes=train.groupby('decision').decision.transform('size').to_numpy(dtype=float)
            if spec['family']=='rank':
                ranks=train.groupby('decision').target.rank(method='average').to_numpy()
                y=np.minimum(9,np.floor((ranks-1)*10/sizes)).astype(int)
                dates=pd.DatetimeIndex(sorted(train.decision.unique()))
                if spec['recency']:
                    age=(cutoff.year*12+cutoff.month)-(dates.year*12+dates.month)
                    weights=np.exp2(-np.asarray(age,dtype=float)/24.);weights/=weights.mean()
                else:weights=np.ones(len(dates))
                mapping=pd.Series(weights,index=dates)
                fitted_weights=train.decision.map(mapping).to_numpy()
                saved=pd.read_csv(folder/'models'/f'{record["tag"]}_query_weights.csv',parse_dates=['decision'])
                np.testing.assert_allclose(saved.query_weight,weights,rtol=0,atol=1e-12)
                assert list(saved.decision)==list(dates)
            else:
                fitted_weights=len(train)/(train.decision.nunique()*sizes)
                y=train.target.to_numpy()
                if spec['family']=='risk':
                    starts=np.array([prices.at[d,t] for d,t in zip(train.execution,train.ticker)])
                    ends=np.array([prices.at[d,t] for d,t in zip(train.label_end,train.ticker)])
                    y=(ends/starts-1<-.10).astype(float)
            fingerprint=train[['decision','ticker','label_end','target']+COMPACT].copy()
            fingerprint['fitted_label']=y;fingerprint['fit_weight']=fitted_weights
            digest=hashlib.sha256(pd.util.hash_pandas_object(fingerprint,index=False).to_numpy().tobytes()).hexdigest()
            assert digest==record['training_sha256'],record['path']
            model=load_model(record)
            if spec['family'] in ('rank','robust'):
                assert model.get_booster().num_boosted_rounds()==record['actual_trees']
                objective=json.loads(model.get_booster().save_config())['learner']['objective']
                assert objective==record['native_objective']
            if spec['family']=='forest':
                assert len(model.estimators_)==300 and model.max_depth==5 and model.min_samples_leaf==50
            group=(validation if record['tag'].startswith('validation_') else outer)
            group=group.loc[group.model_id.eq(record['tag'])].copy()
            assert len(group)
            assert pd.to_datetime(group.max_training_label_end).lt(pd.to_datetime(group.fit_cutoff)).all()
            assert pd.to_datetime(group.fit_cutoff).le(group.decision).all()
            values=raw_predict(model,group,spec['family'])
            error=float(np.max(np.abs(values-group.prediction)))
            assert error<(1e-7 if spec['family'] in ('rank','robust') else 1e-12)
            np.testing.assert_array_equal(values,raw_predict(model,
                group.assign(target=999999.,label_end=pd.Timestamp('2099-01-01')),spec['family']))
            if spec['family']=='risk':
                z=(group[COMPACT].to_numpy()-np.array(record['scaler_mean']))/np.array(record['scaler_scale'])
                np.testing.assert_allclose(expit(z@np.array(record['coef'])+record['intercept']),values,rtol=0,atol=1e-12)
            if spec['family']=='forest':
                np.testing.assert_allclose(model.predict(group[COMPACT]),values,rtol=0,atol=1e-12)
            if record['tag'].startswith('validation_'):
                group['prediction']=values
                native_validation[(spec['id'],int(record['tag'][-4:]))]=group
            replays.append(dict(model=spec['id'],tag=record['tag'],rows=len(group),max_score_error=error,
                                training_hash_reproduced=True))
        if spec['family']=='rank':
            choices=json.loads((folder/'annual_choices.json').read_text())
            curves=json.loads((folder/'inner_curves.json').read_text())
            for year,info in choices.items():
                assert info['inner_groups']>=60 and info['stopping_groups']==6
                assert pd.Timestamp(info['inner_max_label_end'])<pd.Timestamp(info['stopping_start'])
                assert pd.Timestamp(info['stopping_max_label_end'])<pd.Timestamp(info['validation_start'])
                selector=xgb.XGBRanker();selector.load_model(info['path'])
                assert sha(info['path'])==info['model_sha256']
                assert selector.best_iteration+1==info['selected_rounds']==1+int(np.argmax(curves[year]['validation_1']['ndcg@10']))
                selector_rows.append(dict(model=spec['id'],year=year,**{k:info[k] for k in ['selected_rounds','actual_built_rounds','reg_lambda','recency']}))
            # Reload does not preserve booster training hyperparameters. Refit a representative
            # real model at registered settings and require identical saved trees/hash.
            record=next(r for r in records if r['tag']=='outer_2024_01')
            with tempfile.TemporaryDirectory() as temporary:
                fitted,check=fit_learner(table,record['cutoff'],Path(temporary),'audit',spec,prices,record['rounds'])
                assert check['model_sha256']==record['model_sha256']
                config=json.loads(fitted.get_booster().save_config())
                actual_lambda=float(config['learner']['gradient_booster']['tree_train_param']['lambda'])
                assert actual_lambda==spec['reg_lambda']
                refit_checks.append(dict(model=spec['id'],cutoff=record['cutoff'],identical_model_hash=True,
                    actual_reg_lambda=actual_lambda,actual_trees=fitted.get_booster().num_boosted_rounds()))
    # Hybrid decisions must reconstruct from native EARLIER validation outputs.
    base_outer=pd.read_csv(CONTROL/'ten_stopping/predictions.csv.gz',parse_dates=['decision','execution','label_end'])
    gates=[]
    for spec in SPECS[4:]:
        saved_gates=json.loads((root/spec['id']/'annual_gates.json').read_text())
        effective=pd.read_csv(root/spec['id']/'effective_predictions.csv.gz',parse_dates=['decision','execution','label_end'])
        assert 'bias' not in effective and not any(c.startswith('contribution_') for c in effective)
        assert 'control_bias' in effective and 'control_contribution_mom1' in effective
        np.testing.assert_allclose(effective.candidate_prediction,
            effective.candidate_control_component+effective.candidate_auxiliary_component,rtol=0,atol=1e-12)
        for year,choice in saved_gates.items():
            year=int(year);cutoff=base_outer.loc[base_outer.decision.dt.year.eq(year),'decision'].min()
            _,valid,_=split_history(table,cutoff)
            frame=table.loc[table.decision.isin(valid.decision)]
            base,_=frozen_validation(year,frame)
            if spec['family']=='blend':
                partners={s['id']:native_validation[(s['id'],year)] for s in SPECS[:2]}
                reconstructed=fit_partner_gate(base,partners,cutoff)
                assert reconstructed['partner']==choice['partner']
                aux=pd.read_csv(root/choice['partner']/'predictions.csv.gz',parse_dates=['decision','execution','label_end'])
            else:
                reconstructed=fit_downside_gate(base,native_validation[(spec['id'],year)],prices,cutoff)
                aux=pd.read_csv(root/spec['id']/'predictions.csv.gz',parse_dates=['decision','execution','label_end'])
            assert reconstructed['active']==choice['active'] and reconstructed['conditions']==choice['conditions']
            assert pd.Timestamp(choice['max_selection_label_end'])<cutoff
            expected=blend_scores(base_outer.loc[base_outer.decision.dt.year.eq(year)],
                aux.loc[aux.decision.dt.year.eq(year)],spec['id'],choice['active']).sort_values(['decision','ticker'])
            actual=effective.loc[effective.decision.dt.year.eq(year)].sort_values(['decision','ticker'])
            np.testing.assert_allclose(actual.prediction,expected.prediction,rtol=0,atol=1e-12)
            polluted=blend_scores(base_outer.loc[base_outer.decision.dt.year.eq(year)].assign(target=999999.),
                aux.loc[aux.decision.dt.year.eq(year)].assign(target=-999999.),spec['id'],choice['active']).sort_values(['decision','ticker'])
            np.testing.assert_array_equal(expected.prediction,polluted.prediction)
            gates.append(dict(model=spec['id'],year=year,active=choice['active'],partner=choice.get('partner'),
                active_decisions=int(actual.decision.nunique()) if choice['active'] else 0,native_validation_reproduced=True))
    annual=[];periods=[];checks=[];concentration=[];ledger_checks=[];first_cases=[]
    for spec in SPECS:
        folder=root/f'matched_{spec["id"]}'
        pred=pd.read_csv(root/spec['id']/'effective_predictions.csv.gz',parse_dates=['decision'])
        first_cases.append(pred.loc[pred.decision.eq(pred.decision.min())])
        schedule=json.loads((folder/'schedule.json').read_text())
        dates=np.array([np.datetime64(pd.Timestamp(r['execution'])) for r in schedule])
        failures=json.loads((folder/'failures.json').read_text())
        for bps in (0,5,10,25):
            file=folder/f'{bps}bps_daily.csv'
            if not file.exists():continue
            daily=pd.read_csv(file,index_col=0,parse_dates=True)
            trades=pd.read_csv(folder/f'{bps}bps_trades.csv',parse_dates=['decision','date'])
            assert len(trades)==35 and abs(trades.pre_equity.iloc[0]-1)<1e-12
            for trade in trades.itertuples():
                q=pred.loc[pred.decision.eq(trade.decision)]
                selected=set(q.sort_values(['prediction','ticker'],ascending=[False,True]).head(10).ticker)
                weights=json.loads(trade.target_weights)
                active=set(intervals.loc[intervals['join'].le(trade.decision)&(intervals.leave.isna()|intervals.leave.gt(trade.decision)),'ric'])
                assert set(weights)==selected and selected<=active and all(abs(v-.1)<1e-12 for v in weights.values())
                checks.append(dict(model=spec['id'],bps=bps,decision=trade.decision))
            attribution=wealth_periods(daily,dates).groupby('period').contribution.sum()
            rows=[]
            for i,trade in trades.iterrows():
                rows.append(dict(model=spec['id'],bps=bps,decision=trade.decision,start=trade.date,end=dates[i+1],
                    net_return=float(attribution.get(i,0.)/trade.pre_equity),wealth_contribution=float(attribution.get(i,0.))))
            assert abs(np.prod([1+r['net_return'] for r in rows])-daily.equity.iloc[-1])<1e-9
            periods.extend(rows)
            previous=daily.equity.shift(1).fillna(1.)
            for year,g in daily.groupby(daily.index.year):
                annual.append(dict(model=spec['id'],bps=bps,year=year,start=g.index[0],end=g.index[-1],
                    net_return=float((1+g.net_return).prod()-1),wealth_contribution=float((g.equity-previous.loc[g.index]).sum()),
                    partial_year=bool(year in (2023,2026))))
        concentration.extend([dict(model=spec['id'],**r) for r in json.loads((folder/'concentration.json').read_text())])
        ledger_checks.extend([dict(model=spec['id'],**r) for r in json.loads((folder/'reconciliation.json').read_text())])
    # An all-fallback C6 must match its frozen control at all costs.
    c6=json.loads((root/SPECS[5]['id']/'annual_gates.json').read_text())
    if not any(c['active'] for c in c6.values()):
        for bps in (0,5,10,25):
            a=pd.read_csv(root/f'matched_{SPECS[5]["id"]}/{bps}bps_daily.csv')
            b=pd.read_csv(CONTROL/f'matched_ten_stopping/{bps}bps_daily.csv')
            np.testing.assert_allclose(a.equity,b.equity,rtol=0,atol=1e-12)
    pd.DataFrame(replays).to_csv(OUT/'native_replay.csv',index=False)
    pd.DataFrame(selector_rows).to_csv(OUT/'selected_rounds.csv',index=False)
    write(OUT/'representative_refits.json',refit_checks)
    pd.DataFrame(gates).to_csv(OUT/'hybrid_gates.csv',index=False)
    pd.DataFrame(checks).to_csv(OUT/'trade_selection_checks.csv',index=False)
    pd.DataFrame(periods).to_csv(OUT/'monthly_returns.csv',index=False)
    pd.DataFrame(annual).to_csv(OUT/'annual_returns.csv',index=False)
    pd.concat(first_cases,ignore_index=True).to_csv(OUT/'first_real_cases.csv',index=False)
    pd.DataFrame(periods).query('bps==10').sort_values(['model','net_return']).groupby(
        'model').head(3).to_csv(OUT/'worst_holding_periods.csv',index=False)
    pd.DataFrame(concentration).to_csv(OUT/'concentration.csv',index=False)
    comparison=pd.read_csv(root/'comparison.csv');comparison.to_csv(OUT/'comparison.csv',index=False)
    p=pd.DataFrame(periods);segments=[]
    for (name,bps),group in p.groupby(['model','bps']):
        for label,start,end in [('initial3','2023-10-31','2023-12-29'),('original24','2024-01-31','2025-12-31'),('recent8','2026-01-30','2026-08-31')]:
            q=group.loc[group.decision.between(pd.Timestamp(start),pd.Timestamp(end))]
            segments.append(dict(model=name,bps=bps,segment=label,periods=len(q),
                cumulative=float((1+q.net_return).prod()-1),wealth_contribution=float(q.wealth_contribution.sum())))
    pd.DataFrame(segments).to_csv(OUT/'continuous_segments.csv',index=False)
    (OUT/'figures').mkdir(exist_ok=True)
    labels={'C1_robust_regression':'Robust regression','C2_extra_trees':'Extra Trees',
        'C3_regularized_ranker':'Regularized LambdaMART','C4_recency_ranker':'Recency-weighted LambdaMART',
        'C5_complementary_blend':'Conditional blend','C6_downside_blend':'Downside blend (fallback)',
        'ten_stopping':'Frozen LambdaMART','momentum':'Momentum','benchmark':'NDX price'}
    palette=['#b45309','#a16207','#0f766e','#be185d','#7c3aed','#64748b']
    fig,ax=plt.subplots(figsize=(11.5,5.2))
    for spec,color in zip(SPECS,palette):
        path=root/f'matched_{spec["id"]}/10bps_daily.csv'
        if path.exists():
            d=pd.read_csv(path,index_col=0,parse_dates=True)
            ax.plot(d.index,d.equity,label=labels[spec['id']],color=color,linewidth=1.2,
                linestyle='--' if spec['family']=='risk' else '-')
    for name,color in [('ten_stopping','#2563eb'),('momentum','#d97706'),('benchmark','#334155')]:
        d=pd.read_csv(CONTROL/f'matched_{name}/10bps_daily.csv',index_col=0,parse_dates=True)
        ax.plot(d.index,d.equity,label=labels[name],color=color,linewidth=2.)
    ax.set_title('Six registered candidates: full matched history, costs10bps')
    ax.set_ylabel('Wealth from1; PriceClose/reviewed exits')
    ax.legend(fontsize=7,ncol=3);ax.grid(alpha=.2)
    fig.tight_layout();fig.savefig(OUT/'figures/wealth.png',dpi=170);plt.close(fig)
    # Risk/return comparison makes return-only selection visibly incomplete.
    q=comparison.query('bps==10').sort_values('cagr').reset_index(drop=True)
    fig,axes=plt.subplots(1,2,figsize=(11.5,5.8),sharey=True)
    colors=['#2563eb' if n=='ten_stopping' else '#d97706' if n=='momentum' else '#64748b' for n in q.strategy]
    for ax,values,title in zip(axes,[100*q.cagr,-100*q.max_drawdown],['CAGR (%)','Maximum drawdown magnitude (%)']):
        bars=ax.barh(np.arange(len(q)),values,color=colors)
        ax.bar_label(bars,fmt='%.2f',padding=3,fontsize=8)
        ax.set_xlim(0,max(values)*1.15);ax.set_xlabel(title);ax.grid(axis='x',alpha=.2)
    axes[0].set_yticks(np.arange(len(q)),[labels[n] for n in q.strategy],fontsize=9)
    fig.suptitle('Full matched window: return and drawdown, costs 10 bps')
    fig.tight_layout();fig.savefig(OUT/'figures/risk_return.png',dpi=170);plt.close(fig)
    result=dict(run=str(root),artifacts_verified=len(manifest['artifacts_sha256']),frozen_files_unchanged=len(frozen),
        fitted_models_replayed=len(replays),max_score_error=max(r['max_score_error'] for r in replays),
        training_fingerprints_reproduced=len(replays),inner_selectors_verified=len(selector_rows),
        deterministic_real_refits_verified=len(refit_checks),native_hybrid_annual_decisions_reproduced=len(gates),
        actual_trade_checks=len(checks),period_return_reconstructions=len(periods),
        complete_ledgers=sum(not r.get('prefix',False) for r in ledger_checks),
        reconciled_prefixes=sum(r.get('prefix',False) for r in ledger_checks),
        max_wealth_error=max(r['max_wealth_error'] for r in ledger_checks),candidate_configurations=6)
    result.update(prior_run_files_unchanged=prior_files,model_hashes_identical_after_explanation_fix=unchanged_models)
    write(OUT/'verification.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('run',type=Path)
    parser.add_argument('--previous-run',type=Path)
    args=parser.parse_args();audit(args.run,args.previous_run)
