"""Maximum defensible timeline for the frozen four-cell learning procedure."""
from __future__ import annotations
import importlib.metadata
import json
from pathlib import Path
import traceback

import numpy as np
import pandas as pd

from .engine import simulate
from .exit_replay import RUN,load_events,reconcile_events
from .experiment_lab import evaluate
from .grade_stop import select_ten_rounds
from .lambdamart_paths import (ANCHOR,REFERENCE,fit_fixed,score,select_rounds,
    split_history,stopping_split,validation_row,metrics,seal,sha,write)
from .operational_research import membership
from .research import prediction_schedule,summarize

PATHS=Path('artifacts/lambdamart_paths/20261101T154216847642Z')
COMBINED=Path('artifacts/grade_stop/20261101T164219057761Z')
PLAN=Path('reports/full_timeline/PLAN.md')
CELLS=(dict(id='five_fixed',grades=5,representation='raw',stopping=False,source=REFERENCE,old_id='G1_exponential'),
       dict(id='ten_fixed',grades=10,representation='raw',stopping=False,source=PATHS/'S1_deciles',old_id='S1_deciles'),
       dict(id='five_stopping',grades=5,representation='raw',stopping=True,source=PATHS/'S2_early_stop',old_id='S2_early_stop'),
       dict(id='ten_stopping',grades=10,representation='raw',stopping=True,source=COMBINED,old_id='S5_deciles_early_stop'))


def eligibility(table):
    """Determine warmup by chronology/counts only; never by investment performance."""
    rows=[]
    for date in sorted(table.decision.unique()):
        row=dict(decision=pd.Timestamp(date),feasible=False)
        try:
            train,valid,_=split_history(table,date)
            inner,stop=stopping_split(train,valid.decision.min())
            row.update(feasible=True,training_groups=train.decision.nunique(),
                inner_groups=inner.decision.nunique(),stopping_groups=stop.decision.nunique(),
                validation_groups=valid.decision.nunique(),reason='chronology and history requirements satisfied')
        except ValueError as exc:
            row['reason']=str(exc)
        rows.append(row)
    result=pd.DataFrame(rows)
    if not result.feasible.any():
        raise ValueError('no evaluable date without relaxing frozen warmup')
    first=result.loc[result.feasible,'decision'].min()
    if not result.loc[result.decision.ge(first),'feasible'].all():
        raise ValueError('noncontinuous feasible history; do not skip a failed month')
    return result,first


def extend_cell(root,spec,table,first):
    folder=root/spec['id'];folder.mkdir();(folder/'models').mkdir()
    old=pd.read_csv(spec['source']/'predictions.csv.gz',parse_dates=['decision','execution','label_end'])
    old=old.loc[old.model.eq(spec['old_id'])].copy()
    old['source_model']=old.model;old['model']=spec['id']
    assert old.decision.min()==pd.Timestamp('2024-01-31')
    early=table.loc[table.decision.ge(first)&table.decision.lt(old.decision.min())]
    train,valid,_=split_history(table,first)
    rounds=100
    choices={}
    if spec['stopping']:
        selector=select_ten_rounds if spec['grades']==10 else select_rounds
        rounds,choice,curves=selector(train,valid.decision.min(),folder/'models',first.year)
        write(folder/'initial_stopping_curves.json',curves)
        choices[str(first.year)]=choice
        choices.update(json.loads((spec['source']/'annual_rounds.json').read_text()))
    else:
        choices={str(y):dict(selected_rounds=100,selection='original fixed rule') for y in range(first.year,2027)}
    model,validation_record=fit_fixed(train,valid.decision.min(),folder/'models',
        f'validation_{first.year}',spec,rounds)
    full_valid=table.loc[table.decision.isin(valid.decision)]
    scored_validation=score(model,full_valid,validation_record)
    scored_validation.to_csv(folder/'initial_validation_predictions.csv.gz',index=False)
    write(folder/'initial_validation.json',validation_row(scored_validation,first.year,validation_record,full_valid,first))
    # First feasible date is October: one new quarterly model covers Oct/Nov/Dec2023.
    assert first.month==10 and early.decision.dt.year.eq(first.year).all()
    model,record=fit_fixed(table,first,folder/'models',f'outer_{first.year}_{first.month:02d}',spec,rounds)
    new=score(model,early,record)
    new['source_model']=spec['id']
    pred=pd.concat([new,old],ignore_index=True).sort_values(['decision','ticker']).reset_index(drop=True)
    assert not pred.duplicated(['decision','ticker']).any()
    pred['rank']=pred.groupby('decision').prediction.rank(method='first',ascending=False).astype(int)
    pred['selected']=pred['rank'].le(10)
    pred.to_csv(folder/'predictions.csv.gz',index=False)
    metrics(pred).to_csv(folder/'ranking_metrics.csv',index=False)
    records=[dict(validation_record,reused=False),dict(record,reused=False)]
    old_records=json.loads((spec['source']/'fit_records.json').read_text())
    for r in old_records:
        if r['model']!=spec['old_id'] or not r['tag'].startswith('outer_'):
            continue
        normalized=dict(r,model=spec['id'],reused=True,path=r.get('path',r.get('model_path')),
                        representation='raw',grade_count=spec['grades'])
        normalized['selected_rounds']=r.get('selected_rounds',100)
        records.append(normalized)
    write(folder/'fit_records.json',records)
    write(folder/'annual_rounds.json',choices)
    return pred


def evaluate_strategy(root,scope,name,pred,base,prices,members,events):
    chosen=prediction_schedule(base,pred,name)
    config=dict(id=scope+'_'+name,family='FULL_TIMELINE',name=name,market='ndx',weighting='equal')
    folder=root/config['id'];folder.mkdir()
    write(folder/'schedule.json',chosen)
    evaluate(root,config,pred,chosen,prices,members,events)
    return folder


def evaluate_benchmark(root,scope,base,prices,members):
    folder=root/(scope+'_benchmark');folder.mkdir()
    write(folder/'schedule.json',base)
    values=[];checks=[]
    for bps in (0,5,10,25):
        journal=[]
        daily,trades=simulate(prices,base,bps,'spy',members,'.NDX',exit_journal=journal)
        check=reconcile_events(prices,daily,trades,bps,[],journal)
        checks.append(dict(bps=bps,**check))
        values.append(dict(model='benchmark',status='COMPLETE',start=str(daily.index[0].date()),
            end=str(daily.index[-1].date()),**summarize(daily,trades,daily,bps)))
        daily.to_csv(folder/f'{bps}bps_daily.csv');trades.to_csv(folder/f'{bps}bps_trades.csv',index=False)
    pd.DataFrame(values).to_csv(folder/'metrics.csv',index=False)
    write(folder/'reconciliation.json',checks);write(folder/'failures.json',[])
    return folder


def run():
    root=Path('artifacts/full_timeline')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    root.mkdir(parents=True)
    frozen=json.loads((COMBINED/'frozen_hashes.json').read_text())
    frozen.update({str(p):sha(p) for p in COMBINED.rglob('*') if p.is_file()})
    write(root/'frozen_hashes.json',frozen)
    write(root/'config.json',dict(study='FULL-TIMELINE-1',cells=CELLS,costs=[0,5,10,25],
        plan_sha256=sha(PLAN),runner_sha256=sha(Path(__file__)),
        return_convention='PriceClose/reviewed events; not certified total return',
        versions={n:importlib.metadata.version(n) for n in ('xgboost','pandas','numpy')}))
    (root/'runner_source.py').write_text(Path(__file__).read_text())
    try:
        prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
        table=pd.read_csv(ANCHOR/'monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end'])
        schedule=json.loads((ANCHOR/'decision_schedule.json').read_text())
        for row in schedule:
            for key in ('decision','execution'):row[key]=pd.Timestamp(row[key])
        coverage,first=eligibility(table)
        coverage.to_csv(root/'warmup_coverage.csv',index=False)
        assert first==pd.Timestamp('2023-10-31')
        matched=[r for r in schedule if r['decision']>=first]
        write(root/'matched_base_schedule.json',matched)
        write(root/'full_base_schedule.json',schedule)
        members=membership('ndx',prices);_,events=load_events()
        folders=[]
        for spec in CELLS:
            print('BEGIN',spec['id'],flush=True)
            pred=extend_cell(root,spec,table,first)
            folders.append(evaluate_strategy(root,'matched',spec['id'],pred,matched,prices,members,events))
            print('COMPLETE',spec['id'],flush=True)
        momentum=table.assign(model='momentum',prediction=table.mom12_1)
        for scope,base in [('matched',matched),('full_baselines',schedule)]:
            q=momentum.loc[momentum.decision.isin([r['decision'] for r in base[:-1]])]
            folders.append(evaluate_strategy(root,scope,'momentum',q,base,prices,members,events))
            folders.append(evaluate_benchmark(root,scope,base,prices,members))
        summary=[];failures=[]
        for path in folders:
            scope='full_baselines' if path.name.startswith('full_baselines') else 'matched'
            if (path/'metrics.csv').exists():
                q=pd.read_csv(path/'metrics.csv')
                q['scope']=scope;q['strategy']=path.name.removeprefix(scope+'_')
                summary.append(q)
            failures.extend([dict(path=str(path),**r) for r in json.loads((path/'failures.json').read_text())])
        pd.concat(summary,ignore_index=True).to_csv(root/'comparison.csv',index=False)
        write(root/'failures.json',failures)
        assert all(sha(p)==h for p,h in frozen.items())
        seal(root,'COMPLETE_WITH_BLOCKED_PORTFOLIOS' if failures else 'COMPLETE',
            first_feasible_decision=str(first),matched_holding_periods=len(matched)-1,
            full_baseline_periods=len(schedule)-1,failed_cost_cases=len(failures),
            frozen_files_unchanged=len(frozen))
        print(pd.read_csv(root/'comparison.csv').query('bps==10')[
            ['scope','strategy','start','end','total','cagr','max_drawdown']].to_string(index=False),flush=True)
        print('FAILURES',json.dumps(failures),flush=True)
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc());seal(root,'FAILED',error=repr(exc));raise
    finally:
        print(root,flush=True)
    return root


if __name__=='__main__':
    run()
