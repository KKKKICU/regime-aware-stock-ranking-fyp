"""Frozen-ranker downside forecasts and a registered monthly cash-allocation rule."""
from __future__ import annotations
import json
import warnings
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score,average_precision_score,log_loss
from .six_models import build_model,equal_month_weights
from .research import COMPACT,split_history,summarize
from .exit_replay import RUN,load_events,reconcile_events
from .engine import simulate
from .lambdamart_paths import sha,write,seal
from .portfolio_risk import load_schedule
from .operational_research import membership
from .sp500_transfer import research_frozen_hashes

SOURCE=Path('artifacts/sp500_transfer/20261102T091258362359Z')
CONTROL=Path('artifacts/portfolio_risk/20261103T010639129033Z')
OUT=Path('reports/learned_downside')
MARKET=['market_return63','market_vol63','market_drawdown252','breadth200']
HEADS={'H0':COMPACT,'H1':COMPACT+MARKET}
FEATURES={**HEADS,**{'single_'+f:[f] for f in COMPACT}}
FIRST=pd.Timestamp('2023-10-31')


def absolute_labels(table,prices):
    q=table.copy();r=np.full(len(q),np.nan)
    known=q.target.notna()
    x=q.loc[known];start=prices.index.get_indexer(x.execution);end=prices.index.get_indexer(x.label_end)
    col=prices.columns.get_indexer(x.ticker);assert min(start.min(),end.min(),col.min())>=0
    raw=prices.to_numpy();returns=raw[end,col]/raw[start,col]-1
    benchmark=prices['.SPX'];expected=x.target.to_numpy()+benchmark.reindex(x.label_end).to_numpy()/benchmark.reindex(x.execution).to_numpy()-1
    np.testing.assert_allclose(returns,expected,rtol=0,atol=1e-10)
    r[known.to_numpy()]=returns
    q['absolute_return']=r;q['loss_label']=np.where(np.isfinite(r),(r<-.10).astype(float),np.nan)
    return q


def market_features(prices,dates,members):
    rows=[]
    for date in dates:
        history=prices.loc[:date];bench=history['.SPX'].tail(253)
        if len(bench)!=253 or not np.isfinite(bench).all():raise ValueError('missing benchmark history')
        names=members.members(date);available=sorted(names&set(prices.columns))
        window=history[available].tail(200)
        if len(window)!=200:raise ValueError('insufficient breadth history')
        good=window.notna().all()&window.gt(0).all()
        qualified=window.loc[:,good]
        if qualified.empty:raise ValueError('no observed breadth denominator')
        rows.append(dict(decision=date,market_return63=float(bench.iloc[-1]/bench.iloc[-64]-1),
            market_vol63=float(bench.tail(64).pct_change(fill_method=None).iloc[1:].std()*np.sqrt(252)),
            market_drawdown252=float(-(bench/bench.cummax()-1).min()),
            breadth200=float((qualified.iloc[-1]>qualified.mean()).mean()),
            membership_count=len(names),breadth_observed=len(qualified.columns),breadth_missing=len(names)-len(qualified.columns),
            history_end=str(history.index[-1]),breadth_start=str(window.index[0])))
    return pd.DataFrame(rows)


def fit_head(train,cutoff,features,path,head,tag):
    if not (train.label_end<pd.Timestamp(cutoff)).all():raise ValueError('unmatured training target')
    if not np.isfinite(train[features+['loss_label']]).all().all():raise ValueError('unknown training input/outcome')
    if train.loss_label.nunique()!=2:raise ValueError('both loss classes required')
    weights=equal_month_weights(train);model=build_model({'family':'risk'})
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        model.fit(train[features],train.loss_label,scale__sample_weight=weights,logistic__sample_weight=weights)
    if caught:raise ValueError([str(w.message) for w in caught])
    joblib.dump(model,path)
    columns=['decision','ticker','label_end','loss_label']+features
    digest=__import__('hashlib').sha256(pd.util.hash_pandas_object(train[columns],index=False).to_numpy().tobytes()).hexdigest()
    prior=float(np.average(train.loss_label,weights=weights))
    record=dict(head=head,tag=tag,path=str(path),model_sha256=sha(path),cutoff=str(cutoff),
        max_label_end=str(train.label_end.max()),rows=len(train),groups=train.decision.nunique(),
        features=features,prior=prior,training_sha256=digest,coefficients=model['logistic'].coef_[0].tolist(),
        intercept=model['logistic'].intercept_.tolist(),scaler_mean=model['scale'].mean_.tolist(),
        scaler_scale=model['scale'].scale_.tolist())
    return model,record


def predict(model,record,frame):
    values=model.predict_proba(frame[record['features']])[:,1]
    # Targets are never inference inputs.
    q=frame[['decision','ticker','execution','label_end','loss_label','absolute_return','target']].copy()
    q['head']=record['head'];q['tag']=record['tag'];q['probability']=values;q['prior']=record['prior']
    return q


def forecast_metrics(frame):
    q=frame.dropna(subset=['loss_label'])
    if q.empty:return dict(n=0)
    y=q.loss_label.to_numpy();p=q.probability.to_numpy();b=q.prior.to_numpy()
    result=dict(n=len(q),losses=int(y.sum()),groups=q.decision.nunique(),
        brier=float(np.mean((p-y)**2)),prior_brier=float(np.mean((b-y)**2)),
        log_loss=float(log_loss(y,p,labels=[0,1])),prior_log_loss=float(log_loss(y,b,labels=[0,1])),
        mean_probability=float(p.mean()),observed_fraction=float(y.mean()))
    result['brier_skill']=1-result['brier']/result['prior_brier'] if result['prior_brier'] else None
    if len(np.unique(y))==2:result.update(auc=float(roc_auc_score(y,p)),average_precision=float(average_precision_score(y,p)))
    else:result.update(auc=None,average_precision=None)
    return result


def allocation_exposure(probability,prior):
    if not np.isfinite(probability) or not 0<=probability<=1 or not 0<prior<1:
        raise ValueError('finite probability and nondegenerate prior required')
    return float(np.clip(2-probability/prior,0,1))


def selected_rows(frame,selection):
    result=frame.merge(selection,on=['decision','ticker'],validate='many_to_one')
    assert result.groupby(['head','tag','decision']).size().eq(10).all()
    return result


def choose_head(validation):
    evidence={h:forecast_metrics(validation.loc[validation['head'].eq(h)]) for h in HEADS}
    gates={}
    for h,v in evidence.items():
        gates[h]=dict(coverage=v['n']>=60 and v.get('groups',0)>=6,
            classes=v.get('losses',0)>=5 and v['n']-v.get('losses',0)>=5,
            brier_improves=v.get('brier',np.inf)<v.get('prior_brier',-np.inf),
            log_loss_nonworse=v.get('log_loss',np.inf)<=v.get('prior_log_loss',-np.inf))
    eligible={h:all(g.values()) for h,g in gates.items()}
    use='H0' if eligible['H0'] else None
    if eligible['H1'] and evidence['H1']['brier']<evidence['H0']['brier'] and evidence['H1']['log_loss']<evidence['H0']['log_loss']:use='H1'
    chosen=validation.loc[validation['head'].eq(use)] if use else validation.iloc[:0]
    exposures=[allocation_exposure(g.probability.mean(),g.prior.iloc[0]) for _,g in chosen.groupby('decision')]
    return dict(head=use,active=use is not None,metrics=evidence,gates=gates,
        fixed_exposure=float(np.mean(exposures)) if exposures else 1.)


def selections(table,validation_scores,base,strategy):
    if strategy=='SP500_L0':
        q=validation_scores.sort_values(['validation_year','decision','prediction','ticker'],ascending=[True,True,False,True])
        val=q.groupby(['validation_year','decision']).head(10)[['validation_year','decision','ticker']]
    else:
        pieces=[]
        for year,group in validation_scores.groupby('validation_year'):
            dates=group.decision.unique();q=table[table.decision.isin(dates)].sort_values(['decision','mom12_1','ticker'],ascending=[True,False,True])
            pieces.append(q.groupby('decision').head(10)[['decision','ticker']].assign(validation_year=year))
        val=pd.concat(pieces)
    outer=pd.DataFrame([dict(decision=r['decision'],ticker=s) for r in base[:-1] for s in r['top']])
    return val,outer


def run():
    root=Path('artifacts/learned_downside')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);(root/'models').mkdir()
    frozen=json.loads((SOURCE/'frozen_hashes.json').read_text())
    for folder in [SOURCE,CONTROL]:frozen.update({str(p):sha(p) for p in folder.rglob('*') if p.is_file()})
    frozen=research_frozen_hashes(frozen);assert all(sha(p)==h for p,h in frozen.items())
    write(root/'frozen_hashes.json',frozen);(root/'PLAN.md').write_bytes((OUT/'PLAN.md').read_bytes());(root/'runner_source.py').write_bytes(Path(__file__).read_bytes())
    write(root/'config.json',dict(features=FEATURES,label='execution-to-next-execution stock PriceClose return < -0.10',
        exposure='clip(2 - mean_selected_probability / fitted_prior, 0, 1)',policy='monthly sales/restoration into zero-yield cash',seed=42,costs=[0,5,10,25]))
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);members=membership('sp500',prices)
    table=pd.read_csv(SOURCE/'monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip')
    table=absolute_labels(table,prices);states=market_features(prices,sorted(table.decision.unique()),members)
    table=table.merge(states,on='decision',validate='many_to_one');table.to_csv(root/'panel.csv.gz',index=False);states.to_csv(root/'market_states.csv',index=False)
    val_scores=pd.read_csv(SOURCE/'validation_predictions.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip')
    validation=[];outer=[];records=[]
    test=table[table.decision.ge(FIRST)]
    for year,block in test.groupby(test.decision.dt.year):
        train,valid,_=split_history(table,block.decision.min());boundary=valid.decision.min()
        full_valid=table[table.decision.isin(valid.decision)]
        for head,features in FEATURES.items():
            model,record=fit_head(train,boundary,features,root/'models'/f'validation_{year}_{head}.joblib',head,f'validation_{year}')
            records.append(record);validation.append(predict(model,record,full_valid).assign(validation_year=year))
        print('VALIDATED',year,flush=True)
    val=pd.concat(validation,ignore_index=True);val.to_csv(root/'validation_predictions.csv.gz',index=False)
    bases={s:load_schedule(SOURCE/s/'schedule.json') for s in ['SP500_L0','momentum']};gates={};selected_val=[]
    for strategy,base in bases.items():
        chosen,_=selections(table,val_scores,base,strategy)
        v=val.merge(chosen,on=['validation_year','decision','ticker'],validate='many_to_one').assign(strategy=strategy)
        selected_val.append(v);gates[strategy]={str(year):choose_head(g[g['head'].isin(HEADS)]) for year,g in v.groupby('validation_year')}
    write(root/'annual_gates.json',gates);pd.concat(selected_val).to_csv(root/'selected_validation.csv.gz',index=False)
    # All annual gate decisions are recorded before outer fitting/scoring.
    models={};fit_records={}
    for date,group in test.groupby('decision',sort=True):
        if date==test.decision.min() or date.month in [1,4,7,10]:
            train=table[table.label_end.lt(date)&table.loss_label.notna()].sort_values(['decision','ticker']).reset_index(drop=True)
            for head,features in FEATURES.items():
                model,record=fit_head(train,date,features,root/'models'/f'outer_{date.year}_{date.month:02d}_{head}.joblib',head,f'outer_{date.year}_{date.month:02d}')
                records.append(record);models[head]=model;fit_records[head]=record
        for head,model in models.items():outer.append(predict(model,fit_records[head],group))
    predictions=pd.concat(outer,ignore_index=True);predictions.to_csv(root/'predictions.csv.gz',index=False);write(root/'fit_records.json',records)
    _,events=load_events();results=[];checks=[];allocation_rows=[];selected_outer=[]
    for strategy,base in bases.items():
        _,choice=selections(table,val_scores,base,strategy)
        selected=selected_rows(predictions,choice).assign(strategy=strategy);selected_outer.append(selected)
        for policy in ['learned','earlier_fixed']:
            schedule=[]
            for row in base[:-1]:
                d=row['decision'];gate=gates[strategy][str(d.year)]
                if gate['active']:
                    q=selected[selected.decision.eq(d)&selected['head'].eq(gate['head'])];assert len(q)==10
                    risk=float(q.probability.mean());prior=float(q.prior.iloc[0]);exposure=allocation_exposure(risk,prior) if policy=='learned' else gate['fixed_exposure']
                else:risk=None;prior=None;exposure=1.
                weights={s:exposure/10 for s in row['top']};weights['CASH']=1-exposure
                schedule.append(dict(row,variant_weights=weights))
                allocation_rows.append(dict(strategy=strategy,policy=policy,decision=d,head=gate['head'],active=gate['active'],score=risk,prior=prior,exposure=exposure))
            schedule.append(dict(base[-1],variant_weights={'CASH':1.}))
            folder=root/f'{strategy}_{policy}';folder.mkdir();write(folder/'schedule.json',schedule)
            for bps in [0,5,10,25]:
                journal=[];daily,trades=simulate(prices,schedule,bps,'variant',members,'.SPX',events,journal)
                ch=reconcile_events(prices,daily,trades,bps,events,journal);checks.append(dict(strategy=strategy,policy=policy,bps=bps,**ch))
                benchmark=pd.read_csv(SOURCE/'benchmark'/f'{bps}bps_daily.csv',index_col=0,parse_dates=True)
                values=summarize(daily,trades,benchmark,bps);results.append(dict(strategy=strategy,policy=policy,**values))
                daily.to_csv(folder/f'{bps}bps_daily.csv');trades.to_csv(folder/f'{bps}bps_trades.csv',index=False);write(folder/f'{bps}bps_events.json',journal)
                print(strategy,policy,bps,values['total'],values['max_drawdown'],flush=True)
    pd.concat(selected_outer).to_csv(root/'selected_predictions.csv.gz',index=False)
    pd.DataFrame(allocation_rows).to_csv(root/'allocation_decisions.csv',index=False)
    pd.DataFrame(results).to_csv(root/'comparison.csv',index=False);write(root/'reconciliation.json',checks)
    assert all(sha(p)==h for p,h in frozen.items())
    seal(root,'COMPLETE',native_logistic_fits=len(records),complete_ledgers=len(checks),frozen_files_unchanged=len(frozen))
    print('RUN',root,flush=True);return root


if __name__=='__main__':run()
