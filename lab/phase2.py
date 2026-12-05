"""Registered bounded stock-learning pilot; frozen controls, no outcome selection."""
from __future__ import annotations
import argparse, hashlib, importlib.metadata, json, resource, subprocess, time, traceback, warnings
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, roc_auc_score, brier_score_loss, log_loss
from .research import COMPACT, split_history, prediction_schedule
from .six_models import equal_month_weights
from .exit_replay import RUN, load_events, reconcile_events
from .experiment_lab import evaluate
from .operational_research import membership
from .lambdamart_paths import seal, sha, write, metrics
from .sp500_transfer import benchmark

REPORT=Path('reports/phase2')
SP=Path('artifacts/sp500_transfer/20261102T091258362359Z')
ND=Path('artifacts/full_timeline/20261102T071827859828Z')
ND_PANEL=Path('artifacts/momentum_anchor/20261101T100324115767Z/monthly_feature_panel.csv.gz')
IDS=('P2_RIDGE','P2_LOGIT','P2_RF','P2_MLP')

def estimator(name):
    if name=='P2_RIDGE':return Ridge(alpha=10.,solver='svd')
    if name=='P2_LOGIT':return LogisticRegression(C=1.,solver='lbfgs',l1_ratio=0.,max_iter=2000,random_state=42)
    if name=='P2_RF':return RandomForestRegressor(n_estimators=100,max_depth=5,min_samples_leaf=50,max_features=.75,bootstrap=True,random_state=42,n_jobs=2)
    if name=='P2_MLP':return MLPRegressor(hidden_layer_sizes=(16,),activation='tanh',solver='adam',alpha=.1,batch_size=256,learning_rate_init=.001,max_iter=100,shuffle=False,early_stopping=False,tol=0.,n_iter_no_change=101,random_state=42)
    raise ValueError(name)

def mature(table,cutoff):
    if table.duplicated(['decision','ticker']).any():raise ValueError('duplicate candidate')
    q=table.loc[table.label_end.lt(pd.Timestamp(cutoff)) & table.target.notna()].sort_values(['decision','ticker']).copy()
    if q.empty or not np.isfinite(q[COMPACT+['target']]).all().all():raise ValueError('invalid training data')
    assert q.label_end.max()<pd.Timestamp(cutoff)
    return q

def fingerprint(q):
    return hashlib.sha256(q[['decision','ticker','label_end',*COMPACT,'target']].to_csv(index=False).encode()).hexdigest()

def fit(table,cutoff,name,path):
    q=mature(table,cutoff);w=equal_month_weights(q)
    scale=StandardScaler().fit(q[COMPACT],sample_weight=w);x=scale.transform(q[COMPACT])
    target=q.target.to_numpy();mean=float(np.average(target,weights=w));sd=float(np.sqrt(np.average((target-mean)**2,weights=w)))
    if sd<=0:raise ValueError('constant regression target')
    y=(target>0).astype(int) if name=='P2_LOGIT' else (target-mean)/sd
    if name=='P2_LOGIT' and len(np.unique(y))<2:raise ValueError('classification needs both classes')
    model=estimator(name);start=time.perf_counter()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');model.fit(x,y,sample_weight=w)
    payload=dict(name=name,scale=scale,model=model,mean=mean,sd=sd,
                 prior=float(np.average(target>0,weights=w)))
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():raise ValueError('refuse saved-model reuse')
    joblib.dump(payload,path)
    record=dict(name=name,cutoff=str(cutoff),path=str(path),sha256=sha(path),train_hash=fingerprint(q),
        rows=len(q),groups=q.decision.nunique(),max_label_end=str(q.label_end.max()),
        params=model.get_params(),seconds=time.perf_counter()-start,warnings=[str(a.message) for a in caught],
        iterations=np.asarray(getattr(model,'n_iter_',[])).tolist(),loss_curve=getattr(model,'loss_curve_',[]),
        peak_process_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return payload,record

def predict(payload,frame,analytical=False):
    x=payload['scale'].transform(frame[COMPACT]);m=payload['model'];name=payload['name']
    if analytical:
        if name=='P2_LOGIT':return expit(x@m.coef_[0]+m.intercept_[0])
        if name=='P2_RIDGE':v=x@m.coef_+m.intercept_
        elif name=='P2_RF':v=np.mean([tree.predict(x) for tree in m.estimators_],axis=0)
        else:
            v=x
            for i,(coef,bias) in enumerate(zip(m.coefs_,m.intercepts_)):
                v=v@coef+bias
                if i<len(m.coefs_)-1:v=np.tanh(v)
            v=v.ravel()
    else:
        if name=='P2_LOGIT':return m.predict_proba(x)[:,1]
        v=m.predict(x)
    return v*payload['sd']+payload['mean']

def score(payload,frame,record):
    q=frame.copy();q['prediction']=predict(payload,q);q['model']=payload['name'];q['model_id']=record['path']
    return q

def diagnostic(q,payload=None):
    d=metrics(q);observed=q.dropna(subset=['target']);result=dict(
        rank_ic=float(d.rank_ic.mean()),ndcg10=float(d.linear_ndcg10.mean()),
        exponential_ndcg10=float(d.exponential_ndcg10.mean()),groups=len(d),
        unknown=int(q.target.isna().sum()),observed=len(observed),
        selected_mean_relative_return=float(q.groupby('decision').apply(
            lambda g:g.sort_values(['prediction','ticker'],ascending=[False,True]).head(10).target.mean(),include_groups=False).mean()))
    if payload is not None:
        if payload['name']=='P2_LOGIT':
            y=observed.target.gt(0).astype(int);p=observed.prediction.to_numpy()
            result.update(auc=float(roc_auc_score(y,p)),brier=float(brier_score_loss(y,p)),
                log_loss=float(log_loss(y,p)),prior_brier=float(np.mean((y-payload['prior'])**2)))
        else:result.update(mse=float(mean_squared_error(observed.target,observed.prediction)),
            prior_mse=float(mean_squared_error(observed.target,np.full(len(observed),payload['mean']))))
    return result

def inputs(market):
    source=SP if market=='sp500' else ND
    panel=SP/'monthly_feature_panel.csv.gz' if market=='sp500' else ND_PANEL
    table=pd.read_csv(panel,parse_dates=['decision','execution','label_end'],float_precision='round_trip')
    base=json.loads((source/'matched_base_schedule.json').read_text())
    for row in base:
        for k in ('decision','execution'):row[k]=pd.Timestamp(row[k])
    control=SP/'predictions.csv.gz' if market=='sp500' else ND/'ten_stopping/predictions.csv.gz'
    return table,base,control

def train(root,market,table,base,name):
    folder=root/market/name;folder.mkdir(parents=True)
    test=table.loc[table.decision.isin([r['decision'] for r in base[:-1]])]
    records=[];validations=[];valid_scores=[];outer=[];all_diagnostics=[]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff=block.decision.min();tr,va,_=split_history(table,cutoff)
        payload,record=fit(tr,va.decision.min(),name,folder/'models'/f'validation_{year}.joblib')
        record['kind']='validation';records.append(record)
        full=table.loc[table.decision.isin(va.decision)]
        assert full.label_end.max()<cutoff
        q=score(payload,full,record);valid_scores.append(q)
        validations.append(dict(year=int(year),outer_cutoff=str(cutoff),**diagnostic(q,payload)))
        for date,g in block.groupby('decision'):
            if date==test.decision.min() or date.month in (1,4,7,10):
                payload,record=fit(table,date,name,folder/'models'/f'outer_{date.date()}.joblib')
                record['kind']='outer';records.append(record)
            q=score(payload,g,record);outer.append(q)
            all_diagnostics.append(dict(decision=str(date),**diagnostic(q,payload)))
    pred=pd.concat(outer,ignore_index=True)
    pred.to_csv(folder/'predictions.csv.gz',index=False)
    pd.concat(valid_scores,ignore_index=True).to_csv(folder/'validation_predictions.csv.gz',index=False)
    pd.DataFrame(validations).to_csv(folder/'validation.csv',index=False)
    pd.DataFrame(all_diagnostics).to_csv(folder/'forecast_metrics.csv',index=False)
    metrics(pred).to_csv(folder/'ranking_metrics.csv',index=False)
    write(folder/'fit_records.json',records)
    return pred

def run():
    root=Path('artifacts/phase2')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True)
    print(root,flush=True)
    frozen={str(p):sha(p) for source in (RUN,SP,ND) for p in source.rglob('*') if p.is_file() and p.name!='.DS_Store'}
    # Include canonical event sources and terms: these are inputs, not fetched anew.
    FROZEN=Path('artifacts/exit_runs/20261014T195055331137Z')
    for p in FROZEN.rglob('*'):
        if p.is_file() and p.name!='.DS_Store':frozen[str(p)]=sha(p)
    for p in (ND_PANEL,Path('data/processed/security_exit_terms.json')):frozen[str(p)]=sha(p)
    write(root/'frozen_hashes.json',frozen)
    write(root/'registration.json',dict(study='PHASE2-PILOT-1',registered_utc=str(pd.Timestamp.now(tz='UTC')),
        git_head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        plan_sha256=sha(REPORT/'PLAN.md'),source_sha256=sha(Path(__file__)),
        configs={n:estimator(n).get_params() for n in IDS},
        versions={n:importlib.metadata.version(n) for n in ['numpy','pandas','scikit-learn','xgboost','joblib']},
        independent_holdout=False,costs=[0,5,10,25],features=COMPACT))
    (root/'runner_source.py').write_text(Path(__file__).read_text())
    try:
        prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
        _,events=load_events();summary=[];failures=[]
        for market in ('sp500','ndx'):
            table,base,control=inputs(market);members=membership(market,prices)
            mr=root/market;mr.mkdir();table.to_csv(mr/'panel.csv.gz',index=False);write(mr/'base_schedule.json',base)
            test=table.loc[table.decision.isin([r['decision'] for r in base[:-1]])]
            for name in (*IDS,'momentum','multi_momentum','frozen_L0'):
                if name in IDS:pred=train(root,market,table,base,name)
                else:
                    folder=mr/name;folder.mkdir()
                    if name=='frozen_L0':
                        pred=pd.read_csv(control,parse_dates=['decision','execution','label_end'],float_precision='round_trip')
                        pred=pred.loc[pred.decision.isin(test.decision.unique())].copy()
                    else:
                        pred=test.copy()
                        pred['prediction']=pred.mom12_1 if name=='momentum' else pred.groupby('decision')[['mom1','mom6','mom12_1']].rank(method='average',pct=True).mean(axis=1)
                    pred['model']=name;pred.to_csv(folder/'predictions.csv.gz',index=False)
                    metrics(pred).to_csv(folder/'ranking_metrics.csv',index=False)
                pred['model']=name
                # Exact cohort equality includes missing labels, never survivor filtering.
                assert set(zip(pred.decision,pred.ticker))==set(zip(test.decision,test.ticker))
                schedule=prediction_schedule(base,pred,name);folder=mr/name;write(folder/'schedule.json',schedule)
                config=dict(id=name,name=name,family='PHASE2',market=market,weighting='equal')
                evaluate(mr,config,pred,schedule,prices,members,events)
                if (folder/'metrics.csv').exists():summary.append(pd.read_csv(folder/'metrics.csv').assign(strategy=name))
                failures.extend([dict(market=market,strategy=name,**r) for r in json.loads((folder/'failures.json').read_text())])
                print('FINISHED',market,name,json.loads((folder/'status.json').read_text()),flush=True)
            # Existing helper explicitly takes benchmark column .SPX; Nasdaq needs .NDX.
            if market=='sp500':bp=benchmark(mr,base,prices,members)
            else:
                from .full_timeline import evaluate_benchmark
                bp=evaluate_benchmark(mr,'native',base,prices,members)
            summary.append(pd.read_csv(bp/'metrics.csv').assign(market=market,strategy='benchmark'))
        pd.concat(summary,ignore_index=True).to_csv(root/'comparison.csv',index=False)
        write(root/'failures.json',failures)
        assert all(sha(p)==h for p,h in frozen.items())
        seal(root,'EXECUTED_PENDING_REVIEW',failed_cost_cases=len(failures),frozen_files_unchanged=len(frozen))
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc());seal(root,'FAILED',error=repr(exc));raise
    return root

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['run','review']);parser.add_argument('path',nargs='?');args=parser.parse_args()
    if args.command=='run':run()
    else:
        from .phase2_review import review
        review(Path(args.path))
