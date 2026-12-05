"""Frozen Nasdaq forensic diagnostics. No fitting API is used."""
import json,hashlib,subprocess
from pathlib import Path
import numpy as np
import pandas as pd
import xgboost as xgb
from .research import COMPACT
from .exit_replay import RUN,schedules,load_events
from .engine import simulate
from .lseg import attribution_from_ledger
from .eda import table
A=Path('artifacts/exit_runs/20261014T195055331137Z');OUT=Path('reports/diagnostics');CUT=pd.Timestamp('2024-01-31')

def hashes(paths):return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}
def states(prices,date):
    p=prices.loc[:date];r=p.pct_change(fill_method=None);v=r.tail(63).std()*np.sqrt(252) if len(p)>=64 and p.tail(64).notna().all() else np.nan
    out={f'benchmark_return_{n}':p.iloc[-1]/p.iloc[-n-1]-1 if len(p)>n and p.tail(n+1).notna().all() else np.nan for n in [21,63,252]}
    dd=-(p.tail(253)/p.tail(253).cummax()-1).min() if len(p)>=253 and p.tail(253).notna().all() else np.nan
    return dict(**out,benchmark_vol63=v,benchmark_drawdown252=dd,trend='positive' if out['benchmark_return_63']>=0 else ('negative' if np.isfinite(out['benchmark_return_63']) else None),volatility='high' if v>=.20 else ('low' if np.isfinite(v) else None),drawdown='deep' if dd>=.10 else ('shallow' if np.isfinite(dd) else None))
def monthly_ic(panel):
    rows=[]
    for date,g in panel.groupby('decision',sort=True):
        assert g.execution.nunique()==1 and g.label_end.nunique()==1
        assert g.execution.iloc[0]>date and g.label_end.iloc[0]>g.execution.iloc[0]
        for f in COMPACT:
            q=g[[f,'target']].dropna();rows.append(dict(month=date,feature=f,rank_ic=q[f].corr(q.target,method='spearman'),pearson_ic=q[f].corr(q.target),n_stocks=len(q),missing_labels=int(g.target.isna().sum()),execution=g.execution.iloc[0],label_end=g.label_end.iloc[0]))
    return pd.DataFrame(rows)
def verify_labels(panel,prices):
    errors=[]
    for _,g in panel.groupby('decision'):
        q=g[g.target.notna()];start,end=g.execution.iloc[0],g.label_end.iloc[0]
        expected=prices.loc[end,q.ticker].to_numpy()/prices.loc[start,q.ticker].to_numpy()-1-(prices.at[end,'.SPX']/prices.at[start,'.SPX']-1)
        np.testing.assert_allclose(expected,q.target.to_numpy(),rtol=0,atol=1e-12);errors.extend(abs(expected-q.target.to_numpy()))
    return max(errors,default=0.)
def interval(x):
    x=np.asarray(x,float);n=len(x)
    if n<6:return (np.nan,np.nan)
    rng=np.random.default_rng(42);starts=rng.integers(0,n,(2000,int(np.ceil(n/6))));ix=(starts[:,:,None]+np.arange(6))%n;means=np.nanmean(x[ix.reshape(2000,-1)[:,:n]],axis=1);return tuple(np.nanquantile(means,[.025,.975]))
def stats(x):
    x=pd.Series(x).dropna();lo,hi=interval(x);sd=x.std();return dict(mean_ic=x.mean(),median_ic=x.median(),ic_std=sd,ic_ir=x.mean()/sd if sd else np.nan,positive_ic_rate=x.gt(0).mean(),negative_ic_rate=x.lt(0).mean(),months=len(x),ci_low=lo,ci_high=hi)
def wealth_periods(daily,executions):
    """Ending-day stock P&L belongs to old period; rebalance cost to new."""
    dollars=daily.filter(like='contrib_').fillna(0).mul(daily.equity.shift(1).fillna(1),axis=0);rows=[]
    for date,row in dollars.iterrows():
        for col,value in row.items():
            if not value:continue
            side='right' if col=='contrib_COST' else 'left';i=int(np.searchsorted(executions,np.datetime64(date),side=side)-1);i=max(0,min(i,len(executions)-2));rows.append(dict(period=i,security=col[8:],contribution=value))
    out=pd.DataFrame(rows).groupby(['period','security'],as_index=False).contribution.sum();assert abs(out.contribution.sum()-(daily.equity.iloc[-1]-1))<1e-9;return out

def run():
    OUT.mkdir(exist_ok=True);frozen=list(RUN.rglob('*'))+list(A.rglob('*'))+list(Path('artifacts/availability_runs').rglob('*'));before=hashes(frozen)
    panel=pd.read_csv(RUN/'ndx/monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end']);p=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    label_error=verify_labels(panel,p);ic=monthly_ic(panel);ic['period']=np.where(ic.month>=CUT,'test',np.where(ic.label_end<CUT,'earlier','boundary_unmatured'));ic.to_csv(OUT/'monthly_feature_ic.csv',index=False)
    summary=pd.DataFrame([dict(period=period,feature=f,**stats(g.rank_ic)) for (period,f),g in ic[ic.period.ne('boundary_unmatured')].groupby(['period','feature'])]);summary.to_csv(OUT/'signal_summary.csv',index=False)
    roll=[]
    for f,g in ic.groupby('feature'):
        g=g.sort_values('month').copy()
        for n in [6,12,24]:g[f'mean_{n}']=g.rank_ic.rolling(n,min_periods=n).mean();g[f'positive_frequency_{n}']=g.rank_ic.gt(0).where(g.rank_ic.notna()).rolling(n,min_periods=n).mean()
        g['cumulative_ic']=g.rank_ic.cumsum();roll.append(g)
    pd.concat(roll).to_csv(OUT/'rolling_feature_ic.csv',index=False)
    state=pd.DataFrame([dict(month=d,**states(p['.NDX'],d)) for d in sorted(panel.decision.unique())]);state.to_csv(OUT/'market_states.csv',index=False);joined=ic.merge(state,on='month');conditional=[];contrasts=[]
    for (period,f),g in joined[joined.period.ne('boundary_unmatured')].groupby(['period','feature']):
        for key in ['trend','volatility','drawdown']:
            for level,q in g.groupby(key):conditional.append(dict(period=period,feature=f,market_state=key+'_'+level,observations=int(q.n_stocks.sum()),small_cell=len(q)<12,**stats(q.rank_ic)))
            levels={'trend':['positive','negative'],'volatility':['high','low'],'drawdown':['deep','shallow']}[key];valid=g[g[key].notna()].sort_values('month');v=valid.rank_ic.to_numpy();labels=valid[key].to_numpy();n=len(v);rng=np.random.default_rng(42);diffs=[]
            for k in range(2000):
                ix=((rng.integers(0,n,int(np.ceil(n/6)))[:,None]+np.arange(6))%n).ravel()[:n];x=v[ix];l=labels[ix]
                if all(np.any(l==z) for z in levels):diffs.append(np.nanmean(x[l==levels[0]])-np.nanmean(x[l==levels[1]]))
            contrasts.append(dict(period=period,feature=f,state=key,difference=valid.loc[valid[key].eq(levels[0]),'rank_ic'].mean()-valid.loc[valid[key].eq(levels[1]),'rank_ic'].mean(),ci_low=np.quantile(diffs,.025) if diffs else np.nan,ci_high=np.quantile(diffs,.975) if diffs else np.nan,n_first=int((labels==levels[0]).sum()),n_second=int((labels==levels[1]).sum())))
    pd.DataFrame(conditional).to_csv(OUT/'market_state_signal_ic.csv',index=False);pd.DataFrame(contrasts).to_csv(OUT/'state_contrasts.csv',index=False)
    spreads=[]
    for date,g in panel.groupby('decision'):
        for f in COMPACT[:3]:
            # Sort membership/features before outcome availability; missing labels never promote substitutes.
            q=g.sort_values([f,'ticker'],ascending=[False,True]);row=dict(month=date,feature=f,period=('test' if date>=CUT else ('earlier' if g.label_end.iloc[0]<CUT else 'boundary_unmatured')))
            for divisor,name in [(10,'decile'),(5,'quintile')]:
                n=max(1,len(q)//divisor);top=q.head(n).target;bottom=q.tail(n).target;row[name+'_spread']=top.mean()-bottom.mean();row[name+'_top_return']=top.mean();row[name+'_missing']=int(top.isna().sum()+bottom.isna().sum())
            row['hit_rate']=q.head(max(1,len(q)//10)).target.dropna().gt(0).mean();spreads.append(row)
    pd.DataFrame(spreads).to_csv(OUT/'momentum_spreads.csv',index=False)
    pred=pd.read_csv(RUN/'ndx/lambdamart/predictions.csv',parse_dates=['decision','execution','label_end']);pred=pred[pred.model.eq('lambdamart')].copy();reliance=[];interaction=[];reload=[]
    for mid,g in pred.groupby('model_id'):
        booster=xgb.Booster();booster.load_model(RUN/'ndx/lambdamart'/f'{mid}.json');dm=xgb.DMatrix(g[COMPACT]);scores=booster.predict(dm);sh=booster.predict(dm,pred_contribs=True);inter=booster.predict(dm,pred_interactions=True);assert np.max(abs(scores-g.prediction))<1e-6;np.testing.assert_allclose(sh.sum(1),scores,atol=1e-5);np.testing.assert_allclose(inter.sum(2),sh,atol=1e-5)
        gains=booster.get_score(importance_type='total_gain');splits=booster.get_score(importance_type='weight');reload.append(dict(model=mid,rows=len(g),prediction_error=float(np.max(abs(scores-g.prediction)))))
        for k,f in enumerate(COMPACT):pred.loc[g.index,'shap_'+f]=sh[:,k]
        for date,h in g.groupby('decision'):
            idx=np.flatnonzero(g.decision.eq(date).to_numpy());den=np.abs(sh[idx,:8]).mean(0).sum()
            for k,f in enumerate(COMPACT):reliance.append(dict(month=date,feature=f,model_id=mid,mean_abs_shap=float(np.abs(sh[idx,k]).mean()),relative_abs_shap=float(np.abs(sh[idx,k]).mean()/den),mean_shap=float(sh[idx,k].mean()),feature_shap_spearman=h[f].corr(pd.Series(sh[idx,k],index=h.index),method='spearman'),gain_importance=gains.get(f,0)/sum(gains.values()),split_share=splits.get(f,0)/sum(splits.values())))
            for i in range(8):
                for j in range(i+1,8):interaction.append(dict(month=date,model_id=mid,feature1=COMPACT[i],feature2=COMPACT[j],mean_abs_interaction=float(abs(inter[idx,i,j]).mean()),mean_signed_interaction=float(inter[idx,i,j].mean())))
    rel=pd.DataFrame(reliance).merge(ic[['month','feature','rank_ic']],on=['month','feature']);rel['direction_ic_alignment']=rel.feature_shap_spearman*rel.rank_ic;rel.to_csv(OUT/'lambdamart_feature_reliance.csv',index=False);pd.DataFrame(interaction).to_csv(OUT/'shap_interactions.csv',index=False)
    # Earlier features evaluated with first saved model: explicitly in-sample descriptive.
    first=xgb.Booster();first.load_model(RUN/'ndx/lambdamart/lambdamart_2024_01.json');history=panel[(panel.decision<CUT)&(panel.label_end<CUT)];hs=first.predict(xgb.DMatrix(history[COMPACT]),pred_contribs=True)
    shift=[]
    for k,f in enumerate(COMPACT):
        for label,g in [('earlier',history),('test',panel[panel.decision>=CUT])]:
            shift.append(dict(period=label,feature=f,mean=g[f].mean(),median=g[f].median(),std=g[f].std(),q05=g[f].quantile(.05),q95=g[f].quantile(.95),mean_cross_section_sd=g.groupby('decision')[f].std().mean(),mean_abs_shap=float(abs(hs[:,k]).mean()) if label=='earlier' else rel[rel.feature.eq(f)].mean_abs_shap.mean(),shap_context='first saved model on earlier inputs; in-sample' if label=='earlier' else 'actual sequential saved test models'))
    hi=first.predict(xgb.DMatrix(history[COMPACT]),pred_interactions=True);pd.DataFrame([dict(feature1=COMPACT[i],feature2=COMPACT[j],mean_abs_interaction=float(abs(hi[:,i,j]).mean()),mean_signed_interaction=float(hi[:,i,j].mean()),context='first saved model on earlier inputs, in-sample descriptive') for i in range(8) for j in range(i+1,8)]).to_csv(OUT/'historical_interactions.csv',index=False)
    pd.DataFrame(shift).to_csv(OUT/'distribution_shift.csv',index=False)
    ss={k:v[0] for k,v in schedules(RUN/'ndx').items()};mom=ss['momentum_matched'];lm=ss['lambdamart'];executions=np.array([np.datetime64(d['execution']) for d in lm]);_,events=load_events();monthly=[];rejected=[];attr=[];concentrations=[];yearly=[];periodparts={};dailies={}
    for name,prefix in [('momentum','momentum_matched'),('lambdamart','lambdamart')]:
        daily=pd.read_csv(A/f'ndx/{prefix}_10bps_daily.csv',index_col=0,parse_dates=True);dailies[name]=daily;parts=wealth_periods(daily,executions);parts['strategy']=name;attr.append(parts);periodparts[name]=parts.groupby('period').contribution.sum()
        at,sm=attribution_from_ledger(daily);at.to_csv(OUT/f'{name}_security_contributions.csv');v=at.drop(index=['CASH','COST'],errors='ignore').wealth_contribution;v=v[v>0].sort_values(ascending=False)
        for n in [1,5,10]:concentrations.append(dict(strategy=name,top=n,contribution=v.head(n).sum(),positive_profit_share=v.head(n).sum()/v.sum(),net_gain_share=v.head(n).sum()/sm['net_gain'],names=';'.join(v.head(n).index)))
        z=daily.filter(like='contrib_').fillna(0).mul(daily.equity.shift(1).fillna(1),axis=0).groupby(daily.index.year).sum();z['strategy']=name;yearly.append(z)
    for i,(m,l,nxt) in enumerate(zip(mom,lm,lm[1:])):
        date=l['decision'];g=pred[pred.decision.eq(date)].set_index('ticker');mr=panel[panel.decision.eq(date)].sort_values(['mom12_1','ticker'],ascending=[False,True]);ranks={r:j+1 for j,r in enumerate(mr.ticker)};mt,lt=set(m['top']),set(l['top']);economic={}
        for ric in mt|lt:
            one=[dict(decision=date,execution=l['execution'],top=[ric]),dict(decision=nxt['decision'],execution=nxt['execution'],top=[])];d,_=simulate(p,one,0,benchmark='.NDX',exit_events=events);economic[ric]=d.equity.iloc[-1]-1
        for side,names in [('momentum_only',mt-lt),('lambdamart_only',lt-mt)]:
            for ric in sorted(names):
                row=dict(month=date,side=side,ticker=ric,stock_return=economic[ric],raw_target=g.at[ric,'target'],lambdamart_rank=g.at[ric,'rank'],momentum_rank=ranks[ric],**g.loc[ric,COMPACT+['shap_'+f for f in COMPACT]].to_dict());row['risk_shap_sum']=sum(row['shap_'+f] for f in COMPACT[3:]);rejected.append(row)
        av=lambda names:np.mean([economic[x] for x in names]) if names else np.nan
        monthly.append(dict(month=date,execution=l['execution'],label_end=nxt['execution'],momentum_top10=';'.join(m['top']),lambdamart_top10=';'.join(l['top']),overlap_n=len(mt&lt),overlap_pct=len(mt&lt)/10,momentum_only_return=av(mt-lt),lambdamart_only_return=av(lt-mt),momentum_portfolio_return=av(mt),lambdamart_portfolio_return=av(lt),return_gap=av(mt)-av(lt),momentum_wealth_contribution=periodparts['momentum'].get(i,0),lambdamart_wealth_contribution=periodparts['lambdamart'].get(i,0),wealth_gap=periodparts['momentum'].get(i,0)-periodparts['lambdamart'].get(i,0),momentum_repeated=len(mt&set(mom[i-1]['top'])) if i else np.nan,lambdamart_repeated=len(lt&set(lm[i-1]['top'])) if i else np.nan,momentum_beta=g.loc[list(mt),'beta126'].mean(),lambdamart_beta=g.loc[list(lt),'beta126'].mean(),momentum_vol=g.loc[list(mt),'vol63'].mean(),lambdamart_vol=g.loc[list(lt),'vol63'].mean()))
    mon=pd.DataFrame(monthly)
    for name,prefix in [('momentum','momentum_matched'),('lambdamart','lambdamart')]:
        trades=pd.read_csv(A/f'ndx/{prefix}_10bps_trades.csv');mon[name+'_gross_equal_weight_return']=mon[name+'_portfolio_return'];mon[name+'_portfolio_return']=mon[name+'_wealth_contribution']/trades.pre_equity.iloc[:len(mon)].to_numpy();assert abs(np.prod(1+mon[name+'_portfolio_return'])-dailies[name].equity.iloc[-1])<1e-9
    mon['gross_selection_gap']=mon.return_gap;mon['return_gap']=mon.momentum_portfolio_return-mon.lambdamart_portfolio_return
    assert abs(mon.wealth_gap.sum()-(dailies['momentum'].equity.iloc[-1]-dailies['lambdamart'].equity.iloc[-1]))<1e-9;mon.to_csv(OUT/'momentum_vs_lambdamart_monthly.csv',index=False);pd.DataFrame(rejected).to_csv(OUT/'rejected_winners.csv',index=False);pd.concat(attr).to_csv(OUT/'monthly_security_contributions.csv',index=False);pd.DataFrame(concentrations).to_csv(OUT/'contributor_concentration.csv',index=False);pd.concat(yearly).to_csv(OUT/'yearly_contributions.csv')
    assert before==hashes(frozen);(OUT/'verification.json').write_text(json.dumps(dict(frozen_files_verified=len(before),models=reload,gap_error=float(mon.wealth_gap.sum()-(dailies['momentum'].equity.iloc[-1]-dailies['lambdamart'].equity.iloc[-1])),no_training=True,max_label_reconstruction_error=label_error),indent=2));print('diagnostics executed',OUT)
if __name__=='__main__':run()
