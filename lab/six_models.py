"""Bounded new learners; input features and maturity rules remain shared."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import warnings

import joblib
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
import xgboost as xgb

from .lambdamart_paths import COMPACT,grouped_labels,parameters,stopping_split,sha
from .momentum_anchor import mature_rows

SPECS=(dict(id='C1_robust_regression',family='robust'),
       dict(id='C2_extra_trees',family='forest'),
       dict(id='C3_regularized_ranker',family='rank',reg_lambda=5.,recency=False),
       dict(id='C4_recency_ranker',family='rank',reg_lambda=1.,recency=True),
       dict(id='C5_complementary_blend',family='blend'),
       dict(id='C6_downside_blend',family='risk'))


def equal_month_weights(frame):
    sizes=frame.groupby('decision').decision.transform('size')
    weights=len(frame)/(frame.decision.nunique()*sizes.to_numpy(dtype=float))
    assert abs(weights.mean()-1)<1e-12
    return weights


def query_weights(frame,cutoff):
    dates=pd.DatetimeIndex(sorted(frame.decision.unique()))
    if not (dates<pd.Timestamp(cutoff)).all():
        raise ValueError('query dates must precede fit cutoff')
    age=(pd.Timestamp(cutoff).year*12+pd.Timestamp(cutoff).month)-(dates.year*12+dates.month)
    values=np.exp2(-np.asarray(age,dtype=float)/24.)
    values/=values.mean()
    return pd.DataFrame(dict(decision=dates,query_weight=values))


def loss_labels(frame,prices):
    """Labels only. Unknown stock outcomes must never become negative-class examples."""
    benchmark=prices['.SPX']
    start=benchmark.reindex(pd.DatetimeIndex(frame.execution)).to_numpy()
    end=benchmark.reindex(pd.DatetimeIndex(frame.label_end)).to_numpy()
    absolute=frame.target.to_numpy()+end/start-1
    labels=np.where(np.isfinite(absolute),(absolute<-.10).astype(float),np.nan)
    return labels


def build_model(spec,rounds=100,selector=False):
    family=spec['family']
    if family=='rank':
        params=parameters(300 if selector else rounds)|dict(reg_lambda=spec['reg_lambda'])
        if selector:params.update(early_stopping_rounds=25,eval_metric='ndcg@10')
        return xgb.XGBRanker(**params)
    if family=='robust':
        params={k:v for k,v in parameters(100).items()
                if not k.startswith('lambdarank_') and k!='ndcg_exp_gain'}
        params.update(objective='reg:pseudohubererror',huber_slope=.10,base_score=0.)
        return xgb.XGBRegressor(**params)
    if family=='forest':
        return ExtraTreesRegressor(n_estimators=300,max_depth=5,min_samples_leaf=50,
            max_features=1.,bootstrap=False,random_state=42,n_jobs=2)
    if family=='risk':
        return Pipeline([('scale',StandardScaler()),('logistic',LogisticRegression(
            C=1.,l1_ratio=0.,solver='lbfgs',max_iter=2000,random_state=42))])
    raise ValueError('not a fitted learner')


def select_rank_rounds(train,validation_start,folder,year,spec):
    inner,stop=stopping_split(train,validation_start)
    tg,ty=grouped_labels(inner,10);vg,vy=grouped_labels(stop,10)
    model=build_model(spec,selector=True)
    kwargs=dict(group=tg,eval_set=[(inner[COMPACT],ty),(stop[COMPACT],vy)],
                eval_group=[tg,vg],verbose=False)
    weights=query_weights(inner,validation_start)
    if spec['recency']:
        kwargs.update(sample_weight=weights.query_weight.to_numpy(),
            sample_weight_eval_set=[weights.query_weight.to_numpy(),np.ones(len(vg))])
    else:
        weights['query_weight']=1.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');model.fit(inner[COMPACT],ty,**kwargs)
    if caught:raise ValueError([str(w.message) for w in caught])
    curves=model.evals_result()
    selected=int(model.best_iteration)+1
    assert selected==int(np.argmax(curves['validation_1']['ndcg@10']))+1
    path=folder/f'inner_{year}.json';model.save_model(path)
    weights.to_csv(folder/f'inner_{year}_query_weights.csv',index=False)
    info=dict(year=int(year),selected_rounds=selected,actual_built_rounds=model.get_booster().num_boosted_rounds(),
        path=str(path),model_sha256=sha(path),inner_groups=len(tg),stopping_groups=len(vg),
        inner_max_label_end=str(inner.label_end.max()),stopping_start=str(stop.decision.min()),
        stopping_max_label_end=str(stop.label_end.max()),validation_start=str(pd.Timestamp(validation_start)),
        cap=300,patience=25,stopping_weights='unit query weights',grade_count=10,
        recency=spec['recency'],reg_lambda=spec['reg_lambda'])
    return selected,info,curves


def fit_learner(table,cutoff,folder,tag,spec,prices,rounds=100):
    train=mature_rows(table,cutoff)
    x=train[COMPACT]
    family=spec['family']
    model=build_model(spec,rounds)
    kwargs={}
    weights=None
    if family=='rank':
        groups,y=grouped_labels(train,10)
        kwargs['group']=groups
        weight_frame=query_weights(train,cutoff)
        if spec['recency']:
            weights=weight_frame.query_weight.to_numpy();kwargs['sample_weight']=weights
        else:
            weight_frame['query_weight']=1.
        weight_frame.to_csv(folder/f'{tag}_query_weights.csv',index=False)
    else:
        weights=equal_month_weights(train)
        y=loss_labels(train,prices) if family=='risk' else train.target.to_numpy()
        if not np.isfinite(y).all():raise ValueError('unknown label in fitted data')
        if family=='risk':
            if len(np.unique(y))!=2:raise ValueError('risk learner requires both classes')
            kwargs.update(scale__sample_weight=weights,logistic__sample_weight=weights)
        else:kwargs['sample_weight']=weights
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');model.fit(x,y,**kwargs)
    if caught:raise ValueError([str(w.message) for w in caught])
    path=folder/(tag+('.json' if family in ('rank','robust') else '.joblib'))
    if family in ('rank','robust'):model.save_model(path)
    else:joblib.dump(model,path)
    fingerprint=train[['decision','ticker','label_end','target']+COMPACT].copy()
    fingerprint['fitted_label']=y
    if family=='rank':
        mapping=weight_frame.set_index('decision').query_weight
        fingerprint['fit_weight']=train.decision.map(mapping).to_numpy()
    else:fingerprint['fit_weight']=weights
    record=dict(model=spec['id'],family=family,tag=tag,path=str(path),model_sha256=sha(path),
        cutoff=str(pd.Timestamp(cutoff)),max_label_end=str(train.label_end.max()),rows=len(train),
        groups=train.decision.nunique(),rounds=int(rounds) if family=='rank' else 100 if family=='robust' else 300 if family=='forest' else None,
        training_sha256=hashlib.sha256(pd.util.hash_pandas_object(fingerprint,index=False).to_numpy().tobytes()).hexdigest(),
        spec=spec,weighting='24month query half-life,mean1' if spec.get('recency') else 'unit query' if family=='rank' else 'equal total weight per month',
        warnings=[])
    if family in ('rank','robust'):
        record['native_objective']=json.loads(model.get_booster().save_config())['learner']['objective']
        record['actual_trees']=model.get_booster().num_boosted_rounds()
    if family=='forest':record['feature_importances']=dict(zip(COMPACT,model.feature_importances_.tolist()))
    if family=='risk':
        record.update(class_rate=float(np.mean(y)),coef=model.named_steps['logistic'].coef_[0].tolist(),
            intercept=float(model.named_steps['logistic'].intercept_[0]),
            scaler_mean=model.named_steps['scale'].mean_.tolist(),scaler_scale=model.named_steps['scale'].scale_.tolist())
    return model,record


def load_model(record):
    family=record['family']
    if family=='rank':model=xgb.XGBRanker()
    elif family=='robust':model=xgb.XGBRegressor()
    else:return joblib.load(record['path'])
    model.load_model(record['path']);return model


def raw_predict(model,frame,family):
    if family=='forest':
        # sklearn's parallel sum can vary in its last bits with thread scheduling.
        # Fixed tree-order averaging is the same estimator with reproducible reduction.
        x=frame[COMPACT].to_numpy(dtype=np.float32)
        return np.mean([tree.predict(x) for tree in model.estimators_],axis=0)
    return model.predict_proba(frame[COMPACT])[:,1] if family=='risk' else model.predict(frame[COMPACT])


def score_learner(model,frame,record):
    q=frame.copy();x=q[COMPACT]
    if not np.isfinite(x).all().all():raise ValueError('nonfinite inference features')
    values=raw_predict(model,q,record['family'])
    np.testing.assert_array_equal(values,raw_predict(load_model(record),q,record['family']))
    if record['family'] in ('rank','robust'):
        pieces=model.get_booster().predict(xgb.DMatrix(x),pred_contribs=True)
        np.testing.assert_allclose(pieces.sum(axis=1),values,rtol=0,atol=4e-6)
        q['bias']=pieces[:,-1]
        for i,f in enumerate(COMPACT):q['contribution_'+f]=pieces[:,i]
    elif record['family']=='risk':
        pieces=model.named_steps['scale'].transform(x)*model.named_steps['logistic'].coef_[0]
        logits=pieces.sum(axis=1)+model.named_steps['logistic'].intercept_[0]
        np.testing.assert_allclose(expit(logits),values,rtol=0,atol=1e-12)
        q['risk_logit']=logits
        for i,f in enumerate(COMPACT):q['risk_logit_contribution_'+f]=pieces[:,i]
    else:
        per_tree=np.array([t.predict(x.to_numpy(dtype=np.float32)) for t in model.estimators_])
        np.testing.assert_allclose(per_tree.mean(axis=0),values,rtol=0,atol=1e-12)
        np.testing.assert_allclose(model.predict(x),values,rtol=0,atol=1e-12)
        q['tree_prediction_std']=per_tree.std(axis=0)
    q['prediction']=values;q['model']=record['model'];q['model_id']=record['tag']
    q['fit_cutoff']=record['cutoff'];q['max_training_label_end']=record['max_label_end']
    return q
