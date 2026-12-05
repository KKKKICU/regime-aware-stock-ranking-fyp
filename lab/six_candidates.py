"""Six preregistered exploratory candidates with earlier-only hybrid decisions."""
from __future__ import annotations
import importlib.metadata
import json
from pathlib import Path
import subprocess
import traceback

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
import xgboost as xgb

from .engine import ranking
from .exit_replay import RUN,load_events
from .full_timeline import evaluate_strategy
from .grade_stop import PREVIOUS as FOUR_PATHS
from .lambdamart_paths import ANCHOR,COMPACT,metrics,seal,sha,split_history,validation_row,write
from .lseg import verify_snapshot
from .operational_research import membership
from .six_models import (SPECS,fit_learner,score_learner,select_rank_rounds,loss_labels)

CONTROL=Path('artifacts/full_timeline/20261102T071827859828Z')
COMBINED=Path('artifacts/grade_stop/20261101T164219057761Z')
PLAN=Path('reports/six_candidates/PLAN.md')


def summary_scores(frame):
    d=metrics(frame)
    ic=float(d.rank_ic.mean())
    return dict(exponential_ndcg10=float(d.exponential_ndcg10.mean()),
        rank_ic=ic if np.isfinite(ic) else None,linear_ndcg10=float(d.linear_ndcg10.mean()),
        missing_outcomes=int(d.missing_outcomes.sum()),groups=len(d))


def frozen_validation(year,frame):
    source=CONTROL/'ten_stopping' if year==2023 else COMBINED
    record=next(r for r in json.loads((source/'fit_records.json').read_text()) if r['tag']==f'validation_{year}')
    assert sha(record['path'])==record['model_sha256']
    model=xgb.XGBRanker();model.load_model(record['path'])
    q=frame.copy();q['prediction']=model.predict(q[COMPACT]);q['model']='L0'
    q['model_id']=record['tag'];q['fit_cutoff']=record['cutoff'];q['max_training_label_end']=record['max_label_end']
    return q,record


def blend_scores(base,aux,mode,active):
    if base.duplicated(['decision','ticker']).any() or aux.duplicated(['decision','ticker']).any():
        raise ValueError('duplicate hybrid candidate')
    keys=['decision','ticker']
    if set(map(tuple,base[keys].to_numpy()))!=set(map(tuple,aux[keys].to_numpy())):
        raise ValueError('hybrid must retain full identical cohort')
    right=aux[keys+['prediction','model_id','fit_cutoff','max_training_label_end']].rename(columns={
        'prediction':'auxiliary_score','model_id':'auxiliary_model_id','fit_cutoff':'auxiliary_fit_cutoff',
        'max_training_label_end':'auxiliary_max_label_end'})
    q=base.merge(right,on=keys,validate='one_to_one',sort=False)
    q['control_score']=q.prediction
    # Native control SHAP explains the control score, never a percentile blend.
    q=q.rename(columns={c:'control_'+c for c in q if c=='bias' or c.startswith('contribution_')})
    base_rank=q.groupby('decision').control_score.rank(method='average',pct=True)
    signal=q.auxiliary_score if mode=='C5_complementary_blend' else 1-q.auxiliary_score
    aux_rank=signal.groupby(q.decision).rank(method='average',pct=True)
    weight=.5 if mode=='C5_complementary_blend' else .25
    q['control_percentile']=base_rank;q['auxiliary_percentile']=aux_rank
    q['candidate_control_component']=(1-weight)*base_rank
    q['candidate_auxiliary_component']=weight*aux_rank
    q['candidate_prediction']=q.candidate_control_component+q.candidate_auxiliary_component
    q['prediction']=q.candidate_prediction if active else q.control_score
    q['hybrid_active']=bool(active);q['model']=mode
    q['effective_score_source']='blend' if active else 'frozen_control'
    if mode=='C6_downside_blend':q['risk_probability']=q.auxiliary_score
    return q


def fit_partner_gate(base,partners,cutoff):
    assert base.label_end.lt(pd.Timestamp(cutoff)).all()
    results={name:summary_scores(q) for name,q in partners.items()}
    order=['C1_robust_regression','C2_extra_trees']
    partner=max(order,key=lambda k:results[k]['exponential_ndcg10'])
    candidate=blend_scores(base,partners[partner],'C5_complementary_blend',True)
    correlation=[]
    for _,g in candidate.groupby('decision'):
        value=g.control_score.corr(g.auxiliary_score,method='spearman')
        correlation.append(float(value) if np.isfinite(value) else 1.)
    reference=summary_scores(base);blend=summary_scores(candidate)
    ic=results[partner]['rank_ic'];bi=blend['rank_ic'];ri=reference['rank_ic']
    conditions=dict(partner_positive_ic=ic is not None and ic>0,
        distinct_scores=float(np.mean(correlation))<.95,
        ndcg_gain=blend['exponential_ndcg10']>reference['exponential_ndcg10'],
        nonlower_ic=bi is not None and ri is not None and bi>=ri)
    return dict(partner=partner,active=all(conditions.values()),conditions=conditions,
        partner_metrics=results,control_metrics=reference,candidate_metrics=blend,
        mean_score_correlation=float(np.mean(correlation)),cutoff=str(cutoff),
        max_selection_label_end=str(base.label_end.max()))


def fit_downside_gate(base,risk,prices,cutoff):
    assert base.label_end.lt(pd.Timestamp(cutoff)).all()
    candidate=blend_scores(base,risk,'C6_downside_blend',True)
    labels=loss_labels(candidate,prices)
    q=candidate.assign(loss_label=labels)
    aucs=[]
    for date,group in q.groupby('decision'):
        observed=group.dropna(subset=['loss_label'])
        if observed.loss_label.nunique()==2:
            aucs.append(dict(decision=str(date),auc=float(roc_auc_score(observed.loss_label,observed.risk_probability))))
    mean_auc=float(np.mean([r['auc'] for r in aucs])) if aucs else None
    reference=summary_scores(base);blend=summary_scores(candidate)
    conditions=dict(auc_month_coverage=len(aucs)>=6,
        auc_above_chance=mean_auc is not None and mean_auc>.5,
        ndcg_gain=blend['exponential_ndcg10']>reference['exponential_ndcg10'],
        nonlower_ic=blend['rank_ic'] is not None and reference['rank_ic'] is not None and blend['rank_ic']>=reference['rank_ic'])
    return dict(active=all(conditions.values()),conditions=conditions,monthly_auc=aucs,
        mean_auc=mean_auc,control_metrics=reference,candidate_metrics=blend,cutoff=str(cutoff),
        max_selection_label_end=str(base.label_end.max()),missing_loss_labels=int(np.isnan(labels).sum()))


def fit_predictions(root,spec,table,test,prices):
    folder=root/spec['id'];folder.mkdir();(folder/'models').mkdir()
    records=[];validations=[];validation_predictions=[];choices={};curves={};outer=[]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff=block.decision.min();train,valid,_=split_history(table,cutoff)
        full_valid=table.loc[table.decision.isin(valid.decision)]
        assert full_valid.label_end.lt(cutoff).all()
        rounds=100
        if spec['family']=='rank':
            rounds,info,curve=select_rank_rounds(train,valid.decision.min(),folder/'models',year,spec)
            choices[str(year)]=info;curves[str(year)]=curve
        else:choices[str(year)]=dict(rounds=100 if spec['family']=='robust' else 300 if spec['family']=='forest' else None)
        model,record=fit_learner(train,valid.decision.min(),folder/'models',f'validation_{year}',spec,prices,rounds)
        records.append(record)
        scored=score_learner(model,full_valid,record).assign(validation_year=year)
        validation_predictions.append(scored)
        if spec['family']!='risk':
            # Shared validation_row reads the same original five evaluation grades.
            validations.append(validation_row(scored,year,record,full_valid,cutoff))
    pd.concat(validation_predictions).to_csv(folder/'validation_predictions.csv.gz',index=False)
    if validations:pd.DataFrame(validations).to_csv(folder/'validation.csv',index=False)
    write(folder/'annual_choices.json',choices)
    if curves:write(folder/'inner_curves.json',curves)
    for date,group in test.groupby('decision',sort=True):
        if date==test.decision.min() or date.month in (1,4,7,10):
            rounds=choices[str(date.year)].get('selected_rounds',100)
            model,record=fit_learner(table,date,folder/'models',f'outer_{date.year}_{date.month:02d}',spec,prices,rounds)
            records.append(record)
        outer.append(score_learner(model,group,record))
    pred=pd.concat(outer,ignore_index=True)
    pred.to_csv(folder/'predictions.csv.gz',index=False)
    write(folder/'fit_records.json',records)
    return pred


def evaluate_candidate(root,spec,pred,schedule,prices,members,events):
    q=pred.copy();q['model']=spec['id']
    q['rank']=q.groupby('decision').prediction.rank(method='first',ascending=False).astype(int)
    q['selected']=q['rank'].le(10)
    folder=root/spec['id']
    q.to_csv(folder/'effective_predictions.csv.gz',index=False)
    metrics(q).to_csv(folder/'ranking_metrics.csv',index=False)
    path=evaluate_strategy(root,'matched',spec['id'],q,schedule,prices,members,events)
    failures=json.loads((path/'failures.json').read_text())
    seal(folder,'BLOCKED_PORTFOLIO' if failures else 'COMPLETE',spec=spec,failed_cost_cases=len(failures))
    print('EXECUTED',spec['id'],'blocked cases',len(failures),flush=True)
    return path


def run():
    root=Path('artifacts/six_candidates')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    root.mkdir(parents=True)
    frozen=json.loads((CONTROL/'frozen_hashes.json').read_text())
    frozen.update({str(p):sha(p) for p in CONTROL.rglob('*') if p.is_file()})
    write(root/'frozen_hashes.json',frozen)
    write(root/'config.json',dict(study='SIX-CANDIDATES-1',specs=SPECS,control=str(CONTROL),
        plan_sha256=sha(PLAN),source_sha256={p:sha(p) for p in ['lab/six_models.py',__file__]},
        code_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        return_convention='PriceClose/reviewed exits; not certified total return',costs=[0,5,10,25],
        versions={n:importlib.metadata.version(n) for n in ['xgboost','scikit-learn','numpy','pandas','joblib']}))
    for file in ('six_models.py','six_candidates.py'):(root/file).write_text((Path('lab')/file).read_text())
    stages=[];evaluation_paths=[]
    try:
        assert all(sha(p)==h for p,h in frozen.items())
        verify_snapshot(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2'))
        table=pd.read_csv(ANCHOR/'monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end'])
        test=table.loc[table.decision.ge(pd.Timestamp('2023-10-31'))]
        schedule=json.loads((CONTROL/'matched_base_schedule.json').read_text())
        for row in schedule:
            for key in ('decision','execution'):row[key]=pd.Timestamp(row[key])
        prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
        members=membership('ndx',prices);_,events=load_events()
        base_outer=pd.read_csv(CONTROL/'ten_stopping/predictions.csv.gz',parse_dates=['decision','execution','label_end'])
        # Execute four standalone candidates in declared order, then construct both hybrids.
        for spec in SPECS[:4]:
            print('BEGIN',spec['id'],flush=True)
            pred=fit_predictions(root,spec,table,test,prices)
            evaluation_paths.append(evaluate_candidate(root,spec,pred,schedule,prices,members,events))
            assert all(sha(p)==h for p,h in frozen.items())
            stages.append(dict(model=spec['id'],status='EXECUTED',path=str(evaluation_paths[-1])))
            pd.DataFrame(stages).to_csv(root/'stage_status.csv',index=False)
        # C5 earlier-only partner/gate decisions, followed by C6's independently fitted loss head.
        c5=SPECS[4];folder=root/c5['id'];folder.mkdir()
        choices={};validation_rows=[];effective=[];sources=[]
        partners={s['id']:pd.read_csv(root/s['id']/'validation_predictions.csv.gz',
            parse_dates=['decision','execution','label_end']) for s in SPECS[:2]}
        for year,block in test.groupby(test.decision.dt.year):
            cutoff=block.decision.min();_,valid,_=split_history(table,cutoff)
            frame=table.loc[table.decision.isin(valid.decision)]
            base,record=frozen_validation(year,frame);sources.append(dict(year=int(year),**record))
            qs={name:q.loc[q.validation_year.eq(year)] for name,q in partners.items()}
            choice=fit_partner_gate(base,qs,cutoff);choices[str(year)]=choice
            validation_rows.append(blend_scores(base,qs[choice['partner']],c5['id'],choice['active']).assign(validation_year=year))
            aux=pd.read_csv(root/choice['partner']/'predictions.csv.gz',parse_dates=['decision','execution','label_end'])
            effective.append(blend_scores(base_outer.loc[base_outer.decision.dt.year.eq(year)],
                aux.loc[aux.decision.dt.year.eq(year)],c5['id'],choice['active']))
        pd.concat(validation_rows).to_csv(folder/'validation_predictions.csv.gz',index=False)
        write(folder/'annual_gates.json',choices);write(folder/'frozen_validation_sources.json',sources)
        evaluation_paths.append(evaluate_candidate(root,c5,pd.concat(effective),schedule,prices,members,events))
        stages.append(dict(model=c5['id'],status='EXECUTED',path=str(evaluation_paths[-1])))
        pd.DataFrame(stages).to_csv(root/'stage_status.csv',index=False)
        c6=SPECS[5]
        print('BEGIN',c6['id'],'loss head',flush=True)
        risk_outer=fit_predictions(root,c6,table,test,prices)
        folder=root/c6['id'];risk_valid=pd.read_csv(folder/'validation_predictions.csv.gz',parse_dates=['decision','execution','label_end'])
        choices={};effective=[];validation_rows=[];sources=[]
        for year,block in test.groupby(test.decision.dt.year):
            cutoff=block.decision.min();_,valid,_=split_history(table,cutoff)
            frame=table.loc[table.decision.isin(valid.decision)]
            base,record=frozen_validation(year,frame);sources.append(dict(year=int(year),**record))
            aux=risk_valid.loc[risk_valid.validation_year.eq(year)]
            choice=fit_downside_gate(base,aux,prices,cutoff);choices[str(year)]=choice
            validation_rows.append(blend_scores(base,aux,c6['id'],choice['active']).assign(validation_year=year))
            effective.append(blend_scores(base_outer.loc[base_outer.decision.dt.year.eq(year)],
                risk_outer.loc[risk_outer.decision.dt.year.eq(year)],c6['id'],choice['active']))
        pd.concat(validation_rows).to_csv(folder/'hybrid_validation_predictions.csv.gz',index=False)
        write(folder/'annual_gates.json',choices);write(folder/'frozen_validation_sources.json',sources)
        evaluation_paths.append(evaluate_candidate(root,c6,pd.concat(effective),schedule,prices,members,events))
        stages.append(dict(model=c6['id'],status='EXECUTED',path=str(evaluation_paths[-1])))
        pd.DataFrame(stages).to_csv(root/'stage_status.csv',index=False)
        rows=[];failures=[]
        for path in evaluation_paths:
            if (path/'metrics.csv').exists():
                rows.append(pd.read_csv(path/'metrics.csv').assign(strategy=path.name.removeprefix('matched_'),source='NEW_CANDIDATE'))
            failures.extend([dict(strategy=path.name,**r) for r in json.loads((path/'failures.json').read_text())])
        controls=pd.read_csv(CONTROL/'comparison.csv').query("scope=='matched' and strategy in ['ten_stopping','momentum','benchmark']").assign(source='FROZEN_CONTROL')
        pd.concat(rows+[controls],ignore_index=True).to_csv(root/'comparison.csv',index=False)
        write(root/'failures.json',failures)
        assert all(sha(p)==h for p,h in frozen.items())
        seal(root,'COMPLETE_WITH_BLOCKED_PORTFOLIOS' if failures else 'COMPLETE',
             frozen_files_unchanged=len(frozen),candidate_configurations=6,failed_cost_cases=len(failures))
        print(pd.read_csv(root/'comparison.csv').query('bps==10')[['strategy','total','cagr','max_drawdown']].to_string(index=False),flush=True)
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc());seal(root,'FAILED',error=repr(exc),stages=stages);raise
    finally:
        print(root,flush=True)
    return root


if __name__=='__main__':
    run()
