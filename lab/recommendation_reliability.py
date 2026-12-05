"""RQ3 decision-known diagnostics on frozen selectors; no trading or calibration rule."""
from pathlib import Path
import json,warnings
import numpy as np,pandas as pd,xgboost as xgb
from .followup_data import OUT
from .followup_events import OLD,read_schedule
from .financial_features import FEATURES
from .research import COMPACT
from .exit_replay import RUN
from .lambdamart_paths import sha,write,metrics,seal
from .phase3_review import monthly_returns

INDICATORS={'agreement':1,'margin':1,'update_stability':1,'validation_health':1,'financial_availability':1,'risk_concentration':-1,'momentum_strength':1,'market_volatility':-1,'equal_weight_hhi':1}

def top(q,column='prediction'):
    return q.sort_values([column,'ticker'],ascending=[False,True]).ticker.head(10).tolist()

def decision_indicators(rank,ridge,prices,native):
    date=pd.Timestamp(rank.decision.iloc[0]);a=top(rank);b=top(ridge);c=top(rank,'mom12_1');sets=[set(x) for x in (a,b,c)];scores=np.sort(rank.prediction.to_numpy())[::-1];iqr=float(np.subtract(*np.percentile(scores,[75,25])));margin=float((scores[9]-scores[10])/iqr) if iqr>1e-12 else 0.
    agreement=float(np.mean([len(sets[i]&sets[j])/10 for i,j in [(0,1),(0,2),(1,2)]]));hist=prices.loc[:date,a].tail(127);risk=np.nan
    if len(hist)==127 and hist.notna().all().all():
        r=hist.pct_change(fill_method=None).iloc[1:].to_numpy();cov=np.cov(r,rowvar=False);w=np.ones(10)/10;var=w@cov@w
        if var>0:risk=float(np.max(w*(cov@w)/var))
    p=prices.loc[:date,native].tail(64);vol=float(p.pct_change(fill_method=None).iloc[1:].std()*np.sqrt(252)) if len(p)==64 and p.notna().all() else np.nan
    return dict(agreement=agreement,margin=margin,financial_availability=float(rank.set_index('ticker').loc[a,FEATURES].notna().mean().mean()),risk_concentration=risk,momentum_strength=float(rank.set_index('ticker').loc[a,'mom12_1'].mean()),market_volatility=vol,equal_weight_hhi=.1),a

def past_median(history,indicator,date):
    q=history.loc[history.label_end.lt(pd.Timestamp(date))&history.decision.lt(pd.Timestamp(date))].dropna(subset=[indicator])
    if len(q)<6:return np.nan,None,0
    return float(q[indicator].median()),q.label_end.max(),len(q)

def describe(market,indicator,g):
    rows=[];direction=INDICATORS[indicator]
    for outcome in ('rank_ic','linear_ndcg10','net_return','next_recommendation_overlap'):
        z=g.dropna(subset=[indicator,outcome]);corr=float(z[indicator].corr(z[outcome],method='spearman')) if z[indicator].nunique()>1 and z[outcome].nunique()>1 else np.nan;rows.append(dict(market=market,indicator=indicator,outcome=outcome,statistic='continuous_spearman',n=len(z),estimate=corr,low=np.nan,high=np.nan))
        z=g.loc[g.high.notna()].dropna(subset=[outcome]);high=z.high.astype(bool).to_numpy();y=z[outcome].to_numpy();n=len(z);k=int(high.sum());low=n-k
        record=dict(market=market,indicator=indicator,outcome=outcome,statistic='high_minus_low',n=n,high_months=k,low_months=low,coverage=k/len(g) if len(g) else np.nan,unclassified=len(g)-n,estimate=np.nan,low=np.nan,high=np.nan)
        if k>=3 and low>=3:
            record.update(estimate=float(y[high].mean()-y[~high].mean()),high_mean=float(y[high].mean()),low_mean=float(y[~high].mean()));rng=np.random.default_rng(42);starts=rng.integers(0,n,size=(2000,int(np.ceil(n/3))));idx=((starts[:,:,None]+np.arange(3))%n).reshape(2000,-1)[:,:n];boot=[]
            for ix in idx:
                h=high[ix];v=y[ix]
                if h.any() and (~h).any():boot.append(v[h].mean()-v[~h].mean())
            record.update(low=float(np.quantile(boot,.025)),high=float(np.quantile(boot,.975)))
            random=np.array([np.mean(y[rng.choice(n,k,replace=False)]) for _ in range(2000)]);record.update(random_matched_coverage_mean=float(random.mean()),random_low=float(np.quantile(random,.025)),random_high=float(np.quantile(random,.975)),high_negative_fraction=float(np.mean(y[high]<0)))
            if outcome=='net_return':record.update(negative_period_fraction_in_high=float(np.sum(high&(y<0))/max(1,np.sum(y<0))),positive_period_fraction_omitted=float(np.sum((~high)&(y>0))/max(1,np.sum(y>0))))
        rows.append(record)
        if k>=3 and low>=3:
            for block in (3,6,12):
                rng=np.random.default_rng(42);idx=np.zeros((2000,n),int);idx[:,0]=rng.integers(0,n,2000)
                for j in range(1,n):idx[:,j]=np.where(rng.random(2000)<1/block,rng.integers(0,n,2000),(idx[:,j-1]+1)%n)
                boot=[]
                for ix in idx:
                    h=high[ix];v=y[ix]
                    if h.any() and (~h).any():boot.append(v[h].mean()-v[~h].mean())
                rows.append(dict(record,statistic=f'high_minus_low_stationary{block}',low=float(np.quantile(boot,.025)),high=float(np.quantile(boot,.975))))
    return rows

def run(output=None):
    root=Path(output) if output else Path(json.loads((OUT/'events_run.json').read_text())['path'])/'reliability_v2';root.mkdir(parents=True);prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);allrows=[];strata=[];summary=[];sourcehash={};checks=[]
    for market in ('sp500','ndx'):
        folder=OLD/market/'learning';rp=folder/'lambdamart_A_price';rr=folder/'ridge_A_price'
        def read(p):return pd.read_csv(p,parse_dates=['decision','execution','label_end'],float_precision='round_trip')
        rank=read(rp/'predictions.csv.gz');ridge=read(rr/'predictions.csv.gz');vr=read(rp/'validation_predictions.csv.gz');vd=read(rr/'validation_predictions.csv.gz');fits=json.loads((rp/'fit_records.json').read_text());outer=sorted([r for r in fits if r['kind']=='outer'],key=lambda r:r['cutoff']);health=pd.read_csv(rp/'validation.csv').set_index('year');native='.SPX' if market=='sp500' else '.NDX';rows=[];validation=[]
        sourcehash.update({str(p):sha(p) for p in [rp/'predictions.csv.gz',rr/'predictions.csv.gz',rp/'validation_predictions.csv.gz',rr/'validation_predictions.csv.gz',rp/'fit_records.json',rp/'validation.csv']})
        for (year,date),g in vr.groupby(['validation_year','decision']):
            b=vd.loc[vd.validation_year.eq(year)&vd.decision.eq(date)];assert set(g.ticker)==set(b.ticker);v,_=decision_indicators(g,b,prices,native);validation.append(dict(year=int(year),decision=date,label_end=g.label_end.max(),**v))
        vv=pd.DataFrame(validation)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',RuntimeWarning);quality=metrics(rank).set_index('decision')
        pf=OLD/market/'portfolios/lambdamart_A_price';daily=pd.read_csv(pf/'10bps_daily.csv',index_col=0,parse_dates=True);trades=pd.read_csv(pf/'10bps_trades.csv',parse_dates=['date']);base=read_schedule(pf/'10bps_schedule.json');returns=pd.DataFrame(monthly_returns(daily,trades,base)).set_index('decision');loaded={}
        for date,g in rank.groupby('decision'):
            b=ridge.loc[ridge.decision.eq(date)];v,names=decision_indicators(g,b,prices,native);fit=next(r for r in outer if r['path']==g.model_id.iloc[0]);before=[r for r in outer if pd.Timestamp(r['cutoff'])<pd.Timestamp(fit['cutoff'])];v['update_stability']=np.nan;previous=None
            if before:
                previous=before[-1];assert pd.Timestamp(previous['max_label_end'])<pd.Timestamp(previous['cutoff'])<date
                if previous['path'] not in loaded:
                    m=xgb.XGBRanker();m.load_model(previous['path']);loaded[previous['path']]=m
                other=g.copy();other['prediction']=loaded[previous['path']].predict(g[COMPACT]);v['update_stability']=len(set(names)&set(top(other)))/10
            record=next(r for r in fits if r['kind']=='validation' and pd.Timestamp(r['outer_cutoff']).year==date.year);valid=vv.loc[vv.year.eq(date.year)];assert valid.label_end.max()<pd.Timestamp(record['outer_cutoff'])<=date
            later=rank.loc[rank.decision.gt(date)];overlap=np.nan;eligible_next=np.nan
            if len(later):
                later=later.loc[later.decision.eq(later.decision.min())];overlap=len(set(names)&set(top(later)))/10;eligible_next=len(set(names)&set(later.ticker))
            v['validation_health']=float(health.at[date.year,'rank_ic']);row=dict(market=market,decision=date,label_end=g.label_end.max(),**v,rank_ic=float(quality.at[date,'rank_ic']),linear_ndcg10=float(quality.at[date,'linear_ndcg10']),net_return=float(returns.at[date,'net_return']),next_recommendation_overlap=overlap,current_selections_eligible_next=eligible_next,model_id=fit['path'],previous_model=previous['path'] if previous else '',maximum_validation_label_end=valid.label_end.max());rows.append(row)
            history=pd.DataFrame(rows)
            for indicator,direction in INDICATORS.items():
                source='earlier12validation_decisions';end=valid.label_end.max();count=len(valid)
                if indicator=='validation_health':threshold=0.;source='fixed_zero_rank_ic'
                elif indicator=='update_stability':threshold,end,count=past_median(history,indicator,date);source='strictly_matured_prior_outer_updates_min6'
                else:threshold=float(valid[indicator].median())
                high=bool(direction*v[indicator]>=direction*threshold) if pd.notna(v[indicator]) and pd.notna(threshold) else None
                strata.append(dict(**row,indicator=indicator,threshold=threshold,threshold_source=source,threshold_latest_label_end=end,threshold_rows=count,high=high))
                if pd.notna(end):assert pd.Timestamp(end)<date
                checks.append(dict(market=market,decision=date,indicator=indicator,latest_threshold_label_end=end,future_free=True))
        allrows+=rows;vv.assign(market=market).to_csv(root/f'{market}_earlier_validation_indicators.csv',index=False)
    frame=pd.DataFrame(allrows);ss=pd.DataFrame(strata)
    for (market,indicator),g in ss.groupby(['market','indicator']):summary+=describe(market,indicator,g)
    frame.to_csv(root/'decision_indicators_and_outcomes.csv',index=False);ss.to_csv(root/'coverage_strata.csv',index=False);pd.DataFrame(summary).to_csv(root/'reliability_results.csv',index=False);pd.DataFrame(checks).to_csv(root/'cutoff_checks.csv',index=False);write(root/'source_hashes.json',sourcehash);write(root/'registration.json',dict(plan_sha256=sha(OUT/'PLAN.md'),frozen_run=str(OLD),model_training=False,portfolio_change=False,calibrated_probability=False,independent_holdout=False,indicators=INDICATORS,ir_pdf_sha256=sha('/Users/shihongwong/FPY/Final Year Project Investigation Report (Wong Shi Hong TP071359).pdf')));(root/'runner.py').write_bytes(Path(__file__).read_bytes());seal(root,'EXECUTED_EXPLORATORY_RQ3_PENDING_REVIEW');print('RELIABILITY',len(frame),'decisions',len(checks),'cutoffs',flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('output',nargs='?',type=Path);a=p.parse_args();run(a.output)
