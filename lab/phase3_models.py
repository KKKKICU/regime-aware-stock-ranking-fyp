"""Three fixed hypotheses and a saved-score validation-gated ensemble."""
import json,time,warnings
from pathlib import Path
import numpy as np,pandas as pd,joblib
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge,HuberRegressor
from .phase2 import COMPACT,mature,inputs
from .six_models import equal_month_weights
from .lambdamart_paths import write,sha,metrics
from .research import split_history
from .six_candidates import frozen_validation

NEW=('B1_huber','C1_path_ridge','C2_risk_target')
EXTRA=['positive126','acceleration63','log_slope126','daily_mean_sd63']

def path_features(prices,table):
    q=table.copy();p=prices;r=p.pct_change(fill_method=None);log=np.log(p.where(p>0));t=np.arange(len(p))
    weighted=log.mul(t,axis=0).rolling(126).sum();sums=log.rolling(126).sum()
    slope=(weighted-sums.mul(t-62.5,axis=0))/(np.sum((np.arange(126)-62.5)**2))*126
    fields=dict(positive126=r.gt(0).where(r.notna()).rolling(126).mean(),
        acceleration63=p/p.shift(63)-p.shift(63)/p.shift(126),log_slope126=slope,
        daily_mean_sd63=r.rolling(63).mean()/r.rolling(63).std())
    ii=p.index.get_indexer(pd.DatetimeIndex(q.decision));jj=p.columns.get_indexer(q.ticker)
    assert (ii>=0).all() and (jj>=0).all()
    for name,field in fields.items():q[name]=field.to_numpy()[ii,jj]
    if not np.isfinite(q[EXTRA]).all().all():raise ValueError('undefined new trailing predictor; no fill')
    return q

def train_hash(q,features):
    import hashlib
    return hashlib.sha256(q[['decision','ticker','label_end','target',*features]].to_csv(index=False).encode()).hexdigest()

def fit(q,cutoff,name,path,cached=None):
    tr=mature(q,cutoff);features=COMPACT+EXTRA if name=='C1_path_ridge' else COMPACT
    w=equal_month_weights(tr);scale=StandardScaler().fit(tr[features],sample_weight=w)
    y=tr.target.to_numpy()
    if name=='C2_risk_target':y=y/np.maximum(tr.vol63.to_numpy(),.05)
    mean=float(np.average(y,weights=w));sd=float(np.sqrt(np.average((y-mean)**2,weights=w)))
    model=HuberRegressor(epsilon=1.35,alpha=10.,max_iter=500,tol=1e-5) if name=='B1_huber' else Ridge(alpha=10.,solver='svd')
    start=time.perf_counter();caught=[];reused=None
    if cached and cached.exists() and name!='B1_huber':
        old=joblib.load(cached)
        np.testing.assert_allclose(old['scale'].mean_,scale.mean_,atol=1e-12,rtol=1e-12)
        np.testing.assert_allclose(old['scale'].var_,scale.var_,atol=1e-12,rtol=1e-12)
        assert old['features']==features and abs(old['mean']-mean)<1e-12 and abs(old['sd']-sd)<1e-12
        x=scale.transform(tr[features]);yy=(y-mean)/sd
        xc=x-np.average(x,axis=0,weights=w);yc=yy-np.average(yy,weights=w)
        coef=np.linalg.solve(xc.T@(w[:,None]*xc)+10*np.eye(len(features)),xc.T@(w*yc))
        np.testing.assert_allclose(coef,old['model'].coef_,atol=1e-10,rtol=1e-10)
        model=old['model'];reused=dict(path=str(cached),sha256=sha(cached),verification='weighted ridge normal equations and scaler/target moments')
    else:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always');model.fit(scale.transform(tr[features]),(y-mean)/sd,sample_weight=w)
    if path.exists():raise ValueError('refuse model overwrite')
    path.parent.mkdir(parents=True,exist_ok=True);payload=dict(model=model,scale=scale,features=features,mean=mean,sd=sd,name=name)
    joblib.dump(payload,path)
    return payload,dict(path=str(path),sha256=sha(path),cutoff=str(cutoff),max_label_end=str(tr.label_end.max()),
        rows=len(tr),groups=tr.decision.nunique(),train_hash=train_hash(tr,features),features=features,
        params=model.get_params(),seconds=time.perf_counter()-start,warnings=[str(x.message) for x in caught],reused_from=reused)

def predict(payload,q,manual=False):
    x=payload['scale'].transform(q[payload['features']]);m=payload['model']
    return (x@m.coef_+m.intercept_ if manual else m.predict(x))*payload['sd']+payload['mean']

def train(root,market,name,table,base,reuse_folder=None):
    folder=root/market/name;folder.mkdir(parents=True);outer=[];validation=[];records=[]
    test=table.loc[table.decision.isin([x['decision'] for x in base[:-1]])]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff=block.decision.min();tr,va,_=split_history(table,cutoff)
        filename=f'validation_{year}.joblib'
        payload,record=fit(tr,va.decision.min(),name,folder/'models'/filename,reuse_folder/'models'/filename if reuse_folder else None);records.append(record|dict(kind='validation'))
        write(folder/'fits.partial.json',records)
        full=table.loc[table.decision.isin(va.decision)].copy();full['prediction']=predict(payload,full);full['model']=name;full['model_id']=record['path'];validation.append(full)
        for date,g in block.groupby('decision'):
            if date==test.decision.min() or date.month in (1,4,7,10):
                filename=f'outer_{date.date()}.joblib'
                payload,record=fit(table,date,name,folder/'models'/filename,reuse_folder/'models'/filename if reuse_folder else None);records.append(record|dict(kind='outer'))
                write(folder/'fits.partial.json',records)
            q=g.copy();q['prediction']=predict(payload,q);q['model']=name;q['model_id']=record['path'];outer.append(q)
    pred=pd.concat(outer,ignore_index=True);pred.to_csv(folder/'predictions.csv.gz',index=False)
    pd.concat(validation,ignore_index=True).to_csv(folder/'validation_predictions.csv.gz',index=False)
    metrics(pred).to_csv(folder/'ranking_metrics.csv',index=False);write(folder/'fits.json',records)
    return pred

def blended(left,right,active):
    q=left.copy().merge(right[['decision','ticker','prediction']].rename(columns={'prediction':'ridge_score'}),on=['decision','ticker'],validate='one_to_one')
    q['lambda_score']=q.prediction
    q['candidate_score']=.5*q.groupby('decision').lambda_score.rank(pct=True)+.5*q.groupby('decision').ridge_score.rank(pct=True)
    q['prediction']=q.candidate_score if active else q.lambda_score;q['model']='B2_gated_blend';q['active']=active
    return q

def ensemble(root,market,table,base,phase2):
    folder=root/market/'B2_gated_blend';folder.mkdir(parents=True)
    source=phase2/market
    lm=pd.read_csv(source/'frozen_L0/predictions.csv.gz',parse_dates=['decision','label_end','execution'],float_precision='round_trip')
    ridge=pd.read_csv(source/'P2_RIDGE/predictions.csv.gz',parse_dates=['decision','label_end','execution'],float_precision='round_trip')
    rv=pd.read_csv(source/'P2_RIDGE/validation_predictions.csv.gz',parse_dates=['decision','label_end','execution'],float_precision='round_trip')
    out=[];gates=[];validations=[]
    for year,block in lm.groupby(lm.decision.dt.year):
        cutoff=block.decision.min();_,va,_=split_history(table,cutoff);full=table.loc[table.decision.isin(va.decision)]
        if market=='ndx':lv,_=frozen_validation(year,full)
        else:
            lv=pd.read_csv('artifacts/sp500_transfer/20261102T091258362359Z/validation_predictions.csv.gz',parse_dates=['decision','label_end','execution'],float_precision='round_trip')
            lv=lv.loc[lv.validation_year.eq(year)].copy()
        partner=rv.loc[rv.model_id.str.contains(f'validation_{year}.joblib',regex=False)]
        candidate=blended(lv,partner,True);reference=metrics(lv.assign(model='reference'));cm=metrics(candidate)
        active=bool(cm.exponential_ndcg10.mean()>reference.exponential_ndcg10.mean() and cm.rank_ic.mean()>=reference.rank_ic.mean())
        assert full.label_end.max()<cutoff
        gates.append(dict(year=int(year),cutoff=str(cutoff),active=active,max_label_end=str(full.label_end.max()),
            reference_ndcg=float(reference.exponential_ndcg10.mean()),candidate_ndcg=float(cm.exponential_ndcg10.mean()),
            reference_ic=float(reference.rank_ic.mean()),candidate_ic=float(cm.rank_ic.mean())))
        out.append(blended(block,ridge.loc[ridge.decision.isin(block.decision)],active));validations.append(candidate.assign(validation_year=year))
    pred=pd.concat(out,ignore_index=True);pred.to_csv(folder/'predictions.csv.gz',index=False)
    pd.concat(validations,ignore_index=True).to_csv(folder/'validation_predictions.csv.gz',index=False)
    write(folder/'gates.json',gates);metrics(pred).to_csv(folder/'ranking_metrics.csv',index=False);return pred
