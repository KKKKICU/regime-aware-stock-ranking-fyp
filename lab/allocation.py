"""Registered allocation/exposure policies, independent of future performance."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize,linprog
from sklearn.covariance import LedoitWolf
from .engine import returns,EvaluationError


def trailing_covariance(prices,selected,decision):
    history=prices.loc[:pd.Timestamp(decision),selected].tail(253)
    if len(history)!=253 or not np.isfinite(history.to_numpy()).all() or (history<=0).any().any():
        raise EvaluationError('allocation requires 253 complete historical prices')
    sample=returns(history).iloc[1:]
    fitted=LedoitWolf(store_precision=False).fit(sample)
    cov=fitted.covariance_
    # Independent matrix reconstruction from price ratios and saved shrinkage.
    raw=history.to_numpy()[1:]/history.to_numpy()[:-1]-1
    centered=raw-raw.mean(axis=0);empirical=centered.T@centered/len(raw)
    reconstructed=(1-fitted.shrinkage_)*empirical+fitted.shrinkage_*np.trace(empirical)/len(selected)*np.eye(len(selected))
    np.testing.assert_allclose(cov,reconstructed,rtol=0,atol=1e-14)
    if np.linalg.eigvalsh(cov).min() < -1e-12:raise EvaluationError('covariance not PSD')
    return cov,dict(first_return=str(sample.index[0]),last_return=str(sample.index[-1]),n=len(sample),shrinkage=float(fitted.shrinkage_))


def minimum_variance(cov,minimum=.01,cap=.2):
    cov=np.asarray(cov);n=len(cov);equal=np.full(n,1/n)
    if minimum*n>1 or cap*n<1:raise ValueError('infeasible bounds')
    scale=float(np.trace(cov))
    if scale<=0:raise ValueError('nonpositive covariance scale')
    c=cov/scale
    result=minimize(lambda w:float(w@c@w),equal,jac=lambda w:2*c@w,method='SLSQP',
                    bounds=[(minimum,cap)]*n,constraints=[dict(type='eq',fun=lambda w:w.sum()-1,jac=lambda w:np.ones(n))],
                    options=dict(ftol=1e-12,maxiter=1000))
    feasible=bool(abs(result.x.sum()-1)<1e-9 and result.x.min()>=minimum-1e-9 and result.x.max()<=cap+1e-9)
    fallback=not(result.success and feasible);w=equal if fallback else result.x
    linear=linprog(2*c@w,A_eq=np.ones((1,n)),b_eq=[1.],bounds=[(minimum,cap)]*n,method='highs')
    if not linear.success:raise EvaluationError('independent optimality check failed')
    gap=float((2*c@w)@(w-linear.x))
    if not fallback and gap>2e-6:raise EvaluationError(f'optimizer stationarity gap {gap}')
    if not fallback and w@cov@w>equal@cov@equal+1e-12:raise EvaluationError('minimum variance worse than feasible equal weight')
    return w,dict(solver_success=bool(result.success),solver_status=int(result.status),message=str(result.message),
        feasible=feasible,fallback_equal_weight=fallback,objective_variance=float(w@cov@w),
        equal_variance=float(equal@cov@equal),optimality_gap=gap,min_binding=int(np.isclose(w,minimum,atol=1e-7).sum()),
        cap_binding=int(np.isclose(w,cap,atol=1e-7).sum()),hhi=float(w@w),annual_vol=float(np.sqrt(252*w@cov@w)))


def exposure_weight(cov,conditional_weights,target=.15):
    w=np.asarray(conditional_weights,dtype=float)
    if not np.isfinite(target) or target<=0:raise ValueError('positive finite volatility target required')
    vol=float(np.sqrt(252*w@cov@w))
    return min(1.,target/vol) if vol>0 else 1.,vol
