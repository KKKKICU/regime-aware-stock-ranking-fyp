"""Registered information-set comparison; no tuning, cohort removal, or default changes."""
from pathlib import Path
import argparse,hashlib,json,subprocess,time,traceback,warnings,importlib.metadata
import joblib,numpy as np,pandas as pd,xgboost as xgb
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from .financial_data import ROOT,OUT,SAMPLE
from .financial_features import FEATURES
from .phase2 import inputs
from .research import COMPACT,split_history,prediction_schedule
from .six_models import equal_month_weights
from .lambdamart_paths import parameters,grouped_labels,metrics,write,sha,seal
from .exit_replay import RUN,load_events
from .operational_research import membership
from .phase3 import save_case

ARMS=('A_price','A_availability','B_combined','C_financial','C0_availability')
FAMILIES=('ridge','lambdamart')
FLAGS=['missing_'+f for f in FEATURES]

def columns(arm):
    return {'A_price':COMPACT,'A_availability':COMPACT+FLAGS,'B_combined':COMPACT+FEATURES+FLAGS,'C_financial':FEATURES+FLAGS,'C0_availability':FLAGS}[arm]

def prepare(q):
    q=q.copy()
    for f in FEATURES:q['missing_'+f]=q[f].isna().astype(float)
    if np.isinf(q[COMPACT+FEATURES+FLAGS].to_numpy()).any():raise ValueError('Infinite source features')
    return q

def mature(q,cutoff):
    if q.duplicated(['decision','ticker']).any():raise ValueError('duplicate candidate')
    q=q.loc[q.label_end.lt(pd.Timestamp(cutoff))&q.target.notna()].sort_values(['decision','ticker']).copy()
    if q.empty or not np.isfinite(q[COMPACT+['target']]).all().all():raise ValueError('invalid source training target/price features')
    return q

def fingerprint(q,cols):
    return hashlib.sha256(q[['decision','ticker','label_end','target',*cols]].to_csv(index=False).encode()).hexdigest()

def fit(q,cutoff,family,arm,path):
    q=mature(q,cutoff);cols=columns(arm);x=q[cols];start=time.perf_counter();path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():raise ValueError('refuse model overwrite')
    w=equal_month_weights(q);mean=float(np.average(q.target,weights=w));sd=float(np.sqrt(np.average((q.target-mean)**2,weights=w)))
    if sd<=0:raise ValueError('constant target')
    payload=dict(family=family,arm=arm,features=cols,mean=mean,sd=sd)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        if family=='ridge':
            med=x.median().fillna(0.);z=x.fillna(med);scale=StandardScaler().fit(z,sample_weight=w);z=scale.transform(z)
            model=Ridge(alpha=10.,solver='svd').fit(z,(q.target-mean)/sd,sample_weight=w)
            payload.update(model=model,medians=med,scale=scale);joblib.dump(payload,path)
        elif family=='lambdamart':
            groups,y=grouped_labels(q,5);model=xgb.XGBRanker(**parameters(100));model.fit(x,y,group=groups);model.save_model(path);payload['model']=model
        else:raise ValueError('unknown family')
    if caught:raise ValueError([str(e.message) for e in caught])
    params={k:('NaN (native missing sentinel)' if isinstance(v,float) and np.isnan(v) else v) for k,v in model.get_params().items()}
    rec=dict(family=family,arm=arm,path=str(path),sha256=sha(path),cutoff=str(cutoff),max_label_end=str(q.label_end.max()),rows=len(q),groups=q.decision.nunique(),train_hash=fingerprint(q,cols),features=cols,seconds=time.perf_counter()-start,params=params,entirely_missing_columns=x.columns[x.isna().all()].tolist())
    if family=='lambdamart':rec['native_objective']=json.loads(model.get_booster().save_config())['learner']['objective']
    return payload,rec

def predict(payload,q):
    x=q[payload['features']]
    if payload['family']=='ridge':return payload['model'].predict(payload['scale'].transform(x.fillna(payload['medians'])))*payload['sd']+payload['mean']
    return payload['model'].predict(x)

def score(payload,q,rec):
    q=q.copy();q['prediction']=predict(payload,q);q['model']=payload['family']+'_'+payload['arm'];q['model_id']=rec['path'];q['fit_cutoff']=rec['cutoff'];q['max_training_label_end']=rec['max_label_end'];q['prior_mean']=payload['mean'];return q

def diagnostic(pred,family):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning);d=metrics(pred)
    for col in ('rank_ic','linear_ndcg10','exponential_ndcg10','later_best10_capture'):assert col in d,col
    result=dict(groups=len(d),rank_ic=float(d.rank_ic.mean()),linear_ndcg10=float(d.linear_ndcg10.mean()),exponential_ndcg10=float(d.exponential_ndcg10.mean()),best10_capture=float(d.later_best10_capture.mean()),unknown_targets=int(pred.target.isna().sum()),rows=len(pred),mean_unique_scores=float(pred.groupby('decision').prediction.nunique().mean()))
    if family=='ridge':
        q=pred.dropna(subset=['target']);result.update(mse=float(np.mean((q.prediction-q.target)**2)),prior_mse=float(np.mean((q.prior_mean-q.target)**2)))
    return result

def train(root,market,q,base,family,arm):
    folder=root/market/'learning'/(family+'_'+arm);folder.mkdir(parents=True);test=q.loc[q.decision.isin([r['decision'] for r in base[:-1]])];records=[];valid=[];preds=[];vdiag=[];diag=[]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff=block.decision.min();tr,va,_=split_history(q,cutoff);ext='.joblib' if family=='ridge' else '.json'
        payload,rec=fit(tr,va.decision.min(),family,arm,folder/'models'/f'validation_{year}{ext}');records.append(dict(rec,kind='validation',outer_cutoff=str(cutoff)))
        full=q.loc[q.decision.isin(va.decision)];assert full.label_end.max()<cutoff
        v=score(payload,full,rec);valid.append(v.assign(validation_year=year));vdiag.append(dict(year=int(year),**diagnostic(v,family)))
        for date,g in block.groupby('decision'):
            if date==test.decision.min() or date.month in (1,4,7,10):
                payload,rec=fit(q,date,family,arm,folder/'models'/f'outer_{date.date()}{ext}');records.append(dict(rec,kind='outer'))
            p=score(payload,g,rec);preds.append(p);diag.append(dict(decision=str(date),**diagnostic(p,family)))
    pred=pd.concat(preds,ignore_index=True);pred.to_csv(folder/'predictions.csv.gz',index=False,compression={'method':'gzip','mtime':0});pd.concat(valid,ignore_index=True).to_csv(folder/'validation_predictions.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    pd.DataFrame(vdiag).to_csv(folder/'validation.csv',index=False);pd.DataFrame(diag).to_csv(folder/'forecast_metrics.csv',index=False);write(folder/'fit_records.json',records)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning);metrics(pred).to_csv(folder/'ranking_metrics.csv',index=False)
    return pred

def cohort_base(base,test,names):
    result=[]
    for row in base[:-1]:
        candidates=sorted(test.loc[test.decision.eq(row['decision']),'ticker'])
        assert set(candidates)==set(row['eligible'])&set(names)
        if len(candidates)<15:raise ValueError('coverage gate candidate mismatch')
        result.append(dict(row,eligible=candidates,top=candidates[:10]))
    result.append(dict(base[-1],eligible=sorted(set(base[-1]['eligible'])&set(names))))
    return result

def run(data_root=ROOT):
    data_root=Path(data_root);gate=json.loads((data_root/'coverage_gate.json').read_text());passed=[r['market'] for r in gate if r['status']=='PASS_COHORT_CONDITIONAL']
    if not passed:raise ValueError('No market passed registered source gate; no model experiment authorized')
    from .financial_review import preflight
    preflight(data_root)
    root=Path('artifacts/financial_information')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);print(root,flush=True)
    frozen={str(p):sha(p) for p in [RUN/'price_close_panel.csv.gz',Path('data/processed/security_exit_terms.json'),SAMPLE,*[data_root/(m+'_panel.csv.gz') for m in passed],data_root/'dated_identity_decisions.csv',data_root/'coverage_gate.json']}
    write(root/'frozen_hashes.json',frozen);write(root/'registration.json',dict(study='FINANCIAL-INFO-1',parent=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),registered=str(pd.Timestamp.now(tz='UTC')),data_root=str(data_root),gate=gate,plan_sha256=sha(OUT/'EXPERIMENT_PLAN.md'),arms={a:columns(a) for a in ARMS},families=FAMILIES,versions={p:importlib.metadata.version(p) for p in ['pandas','numpy','scikit-learn','xgboost']},independent_holdout=False,costs=[0,10,25]))
    for name in ('financial_experiment','financial_features','financial_data'):(root/(name+'.py')).write_bytes((Path('lab')/(name+'.py')).read_bytes())
    (root/'registered_plan.md').write_bytes((OUT/'EXPERIMENT_PLAN.md').read_bytes())
    rows=[];failures=[];rankings=[]
    try:
        prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events();sample=pd.read_csv(SAMPLE)
        for market in passed:
            (root/market).mkdir()
            q=prepare(pd.read_csv(data_root/f'{market}_panel.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip'));_,original,_=inputs(market)
            test=q.loc[q.decision.isin([r['decision'] for r in original[:-1]])];base=cohort_base(original,test,sample.loc[sample.market.eq(market),'ric']);members=membership(market,prices);write(root/market/'cohort_schedule.json',base)
            for family in FAMILIES:
                for arm in ARMS:
                    pred=train(root,market,q,base,family,arm);name=family+'_'+arm
                    assert set(zip(pred.decision,pred.ticker))==set(zip(test.decision,test.ticker))
                    schedule=prediction_schedule(base,pred,name);a,b=save_case(root,market,'portfolios',name,schedule,prices,members,events);rows+=a;failures+=b
                    rankings.append(dict(market=market,strategy=name,**diagnostic(pred,family)))
            for name in ('momentum','equal_cohort','native_index'):
                pred=test.copy();pred['model']=name;pred['prediction']=pred.mom12_1 if name=='momentum' else 0.
                if name=='momentum':schedule=prediction_schedule(base,pred,name);kind='top';rankings.append(dict(market=market,strategy=name,**diagnostic(pred,'control')))
                elif name=='equal_cohort':schedule=[dict(r,variant_weights={s:1/len(r['eligible']) for s in r['eligible']}) for r in base[:-1]]+[dict(base[-1],variant_weights={'CASH':1.})];kind='variant'
                else:
                    native='.SPX' if market=='sp500' else '.NDX';schedule=[dict(r,top=[native],eligible=[native]) for r in base];kind='top'
                pred.to_csv(root/market/(name+'_predictions.csv.gz'),index=False);a,b=save_case(root,market,'portfolios',name,schedule,prices,members,events,kind=kind);rows+=a;failures+=b
        pd.DataFrame(rows).to_csv(root/'comparison.csv',index=False);pd.DataFrame(rankings).to_csv(root/'ranking_comparison.csv',index=False);write(root/'failures.json',failures)
        assert all(sha(p)==h for p,h in frozen.items());seal(root,'EXECUTED_PENDING_REVIEW',complete_ledgers=len(rows),blocked_ledgers=len(failures),frozen_inputs_unchanged=len(frozen))
    except Exception as e:
        (root/'failure.txt').write_text(traceback.format_exc());seal(root,'FAILED',error=repr(e));raise
    return root

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('data_root',nargs='?',type=Path,default=ROOT);a=p.parse_args();run(a.data_root)
