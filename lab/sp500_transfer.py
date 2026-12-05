"""Frozen ten-grade/stopping procedure, retrained on historical S&P cohorts."""
from __future__ import annotations
import importlib.metadata
import json
from pathlib import Path
import subprocess
import traceback

import numpy as np
import pandas as pd

from .engine import decisions,ranking,simulate
from .exit_replay import RUN,load_events,reconcile_events
from .experiment_lab import evaluate
from .grade_stop import select_ten_rounds
from .lambdamart_paths import fit_fixed,score,seal,sha,validation_row,metrics,write,grades
from .lseg import verify_snapshot
from .momentum_anchor import momentum_prior
from .operational_research import membership
from .research import model_table,prediction_schedule,split_history,summarize

REFERENCE=Path('artifacts/six_candidates/20261102T082222695054Z')
PLAN=Path('reports/sp500_transfer/PLAN.md')
SPEC=dict(id='SP500_L0',grades=10,representation='raw')
FIRST=pd.Timestamp('2023-10-31')


def research_frozen_hashes(mapping):
    """Finder view metadata is not a research input; all other files remain strict."""
    return {p:h for p,h in mapping.items() if Path(p).name!='.DS_Store'}


def validate_overlap(rebuilt,previous):
    columns=list(previous.columns)
    current=rebuilt.loc[rebuilt.decision.le(previous.decision.max()),columns].copy()
    old=previous.copy()
    for q in (current,old):
        if 'reason' in q:q['reason']=q.reason.fillna('')
    keys=['decision','ticker']
    if current.duplicated(keys).any() or old.duplicated(keys).any():
        raise ValueError('duplicate historical feature row')
    pd.testing.assert_frame_equal(current.sort_values(keys).reset_index(drop=True),
        old.sort_values(keys).reset_index(drop=True),check_dtype=False,rtol=1e-10,atol=1e-12)
    return len(old)


def build_panel(prices,members,folder):
    schedule=decisions(prices,start=str(members.start.date()),end=str(members.end.date()),
                       membership=members,benchmark='.SPX')
    table=model_table(prices,schedule,members,'.SPX',allow_missing_labels=True)
    old=pd.read_csv(RUN/'sp500/monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end'])
    unchanged=validate_overlap(table,old)
    # Shared mature_rows validates this helper column; it is never a model input/base margin.
    table['momentum_margin']=momentum_prior(table)
    table.to_csv(folder/'monthly_feature_panel.csv.gz',index=False)
    write(folder/'full_decision_schedule.json',schedule)
    audit=dict(original_rows_verified=unchanged,total_rows=len(table),new_rows=len(table)-unchanged,
        cohorts=table.decision.nunique(),first=str(table.decision.min()),last=str(table.decision.max()),
        missing_targets=int(table.target.isna().sum()),model_inputs='original eight only; no base margin')
    write(folder/'panel_audit.json',audit)
    return table,schedule


def train_predictions(root,table,schedule,prices,members):
    models=root/'models';models.mkdir()
    test=table.loc[table.decision.ge(FIRST)]
    records=[];validation=[];val_predictions=[];choices={};curves={};predictions=[];grade_audit=[]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff=block.decision.min();train,valid,_=split_history(table,cutoff)
        rounds,choice,curve=select_ten_rounds(train,valid.decision.min(),models,year)
        choices[str(year)]=choice;curves[str(year)]=curve
        model,record=fit_fixed(train,valid.decision.min(),models,f'validation_{year}',SPEC,rounds)
        records.append(record)
        full_valid=table.loc[table.decision.isin(valid.decision)]
        assert full_valid.label_end.lt(cutoff).all()
        q=score(model,full_valid,record)
        val_predictions.append(q.assign(validation_year=year))
        validation.append(validation_row(q,year,record,full_valid,cutoff))
        for date,g in train.groupby('decision'):
            y=grades(g.target,10)
            grade_audit.append(dict(outer_year=int(year),decision=date,known_rows=len(g),
                highest_grade_size=int((y==9).sum()),grade_count=10))
    pd.concat(val_predictions).to_csv(root/'validation_predictions.csv.gz',index=False)
    pd.DataFrame(validation).to_csv(root/'validation.csv',index=False)
    write(root/'annual_rounds.json',choices);write(root/'inner_curves.json',curves)
    pd.DataFrame(grade_audit).to_csv(root/'training_grade_audit.csv',index=False)
    # All independent earlier-validation evidence is saved before outer inference.
    for date,group in test.groupby('decision',sort=True):
        if date==test.decision.min() or date.month in (1,4,7,10):
            model,record=fit_fixed(table,date,models,f'outer_{date.year}_{date.month:02d}',SPEC,
                                   choices[str(date.year)]['selected_rounds'])
            records.append(record)
        predictions.append(score(model,group,record))
    pred=pd.concat(predictions,ignore_index=True)
    pred['rank']=pred.groupby('decision').prediction.rank(method='first',ascending=False).astype(int)
    pred['selected']=pred['rank'].le(10)
    pred.to_csv(root/'predictions.csv.gz',index=False)
    metrics(pred).to_csv(root/'ranking_metrics.csv',index=False)
    write(root/'fit_records.json',records)
    pending_date=schedule[-1]['decision']
    pending=ranking(prices.loc[:pending_date],pending_date,members,'.SPX').reset_index()
    pending['decision']=pending_date
    values=score(model,pending,record)
    np.testing.assert_array_equal(values.prediction,score(model,
        pending.assign(target=999999.,label_end=pd.Timestamp('2099-01-01')),record).prediction)
    values.assign(outcome_status='PENDING_INCOMPLETE_HOLDING_PERIOD').to_csv(root/'pending_predictions.csv',index=False)
    return pred


def evaluate_strategy(root,name,pred,base,prices,members,events):
    chosen=prediction_schedule(base,pred,name)
    config=dict(id=name,family='SP500_TRANSFER',name=name,market='sp500',weighting='equal')
    folder=root/name;folder.mkdir()
    write(folder/'schedule.json',chosen)
    evaluate(root,config,pred,chosen,prices,members,events)
    return folder


def benchmark(root,schedule,prices,members):
    folder=root/'benchmark';folder.mkdir();write(folder/'schedule.json',schedule)
    rows=[];checks=[]
    for bps in (0,5,10,25):
        journal=[]
        d,t=simulate(prices,schedule,bps,'spy',members,'.SPX',exit_journal=journal)
        checks.append(dict(bps=bps,**reconcile_events(prices,d,t,bps,[],journal)))
        rows.append(dict(strategy='benchmark',start=str(d.index[0].date()),end=str(d.index[-1].date()),
            status='COMPLETE',**summarize(d,t,d,bps)))
        d.to_csv(folder/f'{bps}bps_daily.csv');t.to_csv(folder/f'{bps}bps_trades.csv',index=False)
    pd.DataFrame(rows).to_csv(folder/'metrics.csv',index=False)
    write(folder/'reconciliation.json',checks);write(folder/'failures.json',[])
    return folder


def run():
    root=Path('artifacts/sp500_transfer')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    root.mkdir(parents=True)
    frozen=research_frozen_hashes(json.loads((REFERENCE/'frozen_hashes.json').read_text()))
    frozen.update({str(p):sha(p) for p in REFERENCE.rglob('*') if p.is_file() and p.name!='.DS_Store'})
    write(root/'frozen_hashes.json',frozen)
    write(root/'config.json',dict(study='SP500-TRANSFER-1',spec=SPEC,market='sp500',
        first_decision=str(FIRST),last_decision='2026-08-31',terminal_execution='2026-10-01',
        costs=[0,5,10,25],plan_sha256=sha(PLAN),runner_sha256=sha(Path(__file__)),
        code_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        versions={n:importlib.metadata.version(n) for n in ['xgboost','numpy','pandas','scikit-learn']},
        interpretation='Retrain frozen procedure on earlier S&P data; exploratory PriceClose/event returns'))
    (root/'runner_source.py').write_text(Path(__file__).read_text())
    try:
        assert all(sha(p)==h for p,h in frozen.items())
        verify_snapshot(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2'))
        prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
        members=membership('sp500',prices);_,events=load_events()
        table,schedule=build_panel(prices,members,root)
        base=[r for r in schedule if r['decision']>=FIRST]
        assert len(base)==36 and base[-1]['execution']==pd.Timestamp('2026-10-01')
        write(root/'matched_base_schedule.json',base)
        print('PANEL',json.dumps(json.loads((root/'panel_audit.json').read_text())),flush=True)
        pred=train_predictions(root,table,schedule,prices,members)
        paths=[evaluate_strategy(root,SPEC['id'],pred,base,prices,members,events)]
        momentum=table.loc[table.decision.isin([r['decision'] for r in base[:-1]])].assign(model='momentum')
        momentum['prediction']=momentum.mom12_1
        paths.append(evaluate_strategy(root,'momentum',momentum,base,prices,members,events))
        paths.append(benchmark(root,base,prices,members))
        rows=[];failures=[]
        for path in paths:
            if (path/'metrics.csv').exists():rows.append(pd.read_csv(path/'metrics.csv').assign(strategy=path.name))
            failures.extend([dict(strategy=path.name,**r) for r in json.loads((path/'failures.json').read_text())])
        pd.concat(rows,ignore_index=True).to_csv(root/'comparison.csv',index=False)
        write(root/'failures.json',failures)
        assert all(sha(p)==h for p,h in frozen.items())
        seal(root,'COMPLETE_WITH_BLOCKED_PORTFOLIOS' if failures else 'COMPLETE',
             frozen_files_unchanged=len(frozen),failed_cost_cases=len(failures),holding_periods=35)
        print(pd.read_csv(root/'comparison.csv').query('bps==10')[['strategy','total','cagr','max_drawdown']].to_string(index=False),flush=True)
        print('FAILURES',json.dumps(failures),flush=True)
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc());seal(root,'FAILED',error=repr(exc));raise
    finally:
        print(root,flush=True)
    return root


if __name__=='__main__':run()
