"""Descriptive evidence tables and figures; never selects a model or repairs exits."""
from pathlib import Path
import argparse,json,warnings,platform,importlib.metadata
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .financial_data import ROOT,OUT,SAMPLE
from .financial_features import FEATURES
from .financial_experiment import ARMS,FAMILIES
from .research import COMPACT
from .phase3_review import monthly_returns
from .lseg import attribution_from_ledger
from .phase2_report import markdown
from .lambdamart_paths import write,sha,seal
from .exit_replay import RUN


def report(root):
    root=Path(root);OUT.mkdir(exist_ok=True);(OUT/'figures').mkdir(exist_ok=True)
    reg=json.loads((root/'registration.json').read_text());data=Path(reg['data_root']);ident=pd.read_csv(data/'dated_identity_decisions.csv');q=pd.read_csv(root/'comparison.csv');ranks=pd.read_csv(root/'ranking_comparison.csv');failures=pd.DataFrame(json.loads((root/'failures.json').read_text()));periods={};ann=[];contribution=[];coefs=[];forecast=[];prefix=[];availability=[];coverage=[];ics=[]
    register=pd.concat([q,failures],ignore_index=True);register['run']=str(root);register['case_id']=register.apply(lambda r:f"FI1/{r.market}/{r.strategy}/{int(r.bps)}",axis=1);assert len(register)==78 and not register.case_id.duplicated().any();register['decision']='KEEP exploratory;no default promotion';register['return_convention']='PriceClose + reviewed exits;not certified total return';register.to_csv(OUT/'EXPERIMENT_REGISTER.csv',index=False)
    q.to_csv(OUT/'comparison_all_costs.csv',index=False);ranks.to_csv(OUT/'ranking_comparison.csv',index=False);failures.to_csv(OUT/'blocked_portfolios.csv',index=False)
    random_reference=[]
    for market in ('sp500','ndx'):
        panel=pd.read_csv(data/f'{market}_panel.csv.gz',parse_dates=['decision','label_end'],float_precision='round_trip');earlier=panel.loc[panel.label_end.lt('2023-10-31')];test=panel.loc[panel.decision.between('2023-10-31','2026-08-31')]
        for ric,g in panel.groupby('ticker'):
            z=test.loc[test.ticker.eq(ric)];coverage.append(dict(market=market,ric=ric,all_stock_months=len(g),test_stock_months=len(z),any_financial=int(g[FEATURES].notna().any(axis=1).sum()),**{f:int(g[f].notna().sum()) for f in FEATURES}))
        for year,g in test.groupby(test.decision.dt.year):availability.append(dict(market=market,year=int(year),stock_months=len(g),any_fraction=float(g[FEATURES].notna().any(axis=1).mean()),three_fraction=float(g[FEATURES].notna().sum(axis=1).ge(3).mean()),**{f:float(g[f].notna().mean()) for f in FEATURES}))
        corr=earlier[COMPACT+FEATURES+['target']].corr(method='spearman');corr.to_csv(OUT/f'{market}_earlier_correlations.csv')
        for f in FEATURES:
            for date,g in earlier.groupby('decision'):
                z=g[[f,'target']].dropna()
                if len(z)>=10 and z[f].nunique()>1 and z.target.nunique()>1:ics.append(dict(market=market,feature=f,decision=date,n=len(z),rank_ic=float(z[f].corr(z.target,method='spearman'))))
        fig,ax=plt.subplots(figsize=(11,8));image=ax.imshow(corr,vmin=-1,vmax=1,cmap='RdBu_r');ax.set_xticks(range(len(corr)),corr.columns,rotation=65,ha='right',fontsize=8);ax.set_yticks(range(len(corr)),corr.index,fontsize=8);fig.colorbar(image,ax=ax,label='Pairwise Spearman correlation');ax.set_title(f'{market}: earlier matured rows only; pairwise missingness\nPooled correlations are descriptive, not feature selection');fig.tight_layout();fig.savefig(OUT/'figures'/f'{market}_earlier_correlations.png',dpi=150);plt.close(fig)
        for folder in sorted((root/market/'learning').glob('*')):
            predicted=pd.read_csv(folder/'predictions.csv.gz');expected=[]
            for _,g in predicted.groupby('decision'):expected.append(10*min(10,int(g.target.notna().sum()))/len(g))
            random_reference.append(dict(market=market,strategy=folder.name,expected_random_best10_overlap=float(np.mean(expected)),interpretation='Uniform random top10 vs observed best10 among all candidates;no return backtest or model selection'))
            d=pd.read_csv(folder/'forecast_metrics.csv');forecast.append(dict(market=market,strategy=folder.name,**{k:float(d[k].mean()) for k in ['mse','prior_mse'] if k in d}))
            for fit in json.loads((folder/'fit_records.json').read_text()):
                if fit['kind']!='outer':continue
                if fit['family']=='ridge':
                    import joblib
                    p=joblib.load(fit['path']);values=p['model'].coef_*p['sd'];kind='coefficient per training standard deviation;associational'
                else:
                    import xgboost as xgb
                    m=xgb.XGBRanker();m.load_model(fit['path']);values=m.feature_importances_;kind='normalized split gain;not causal or comparable scale to Ridge'
                coefs += [dict(market=market,strategy=folder.name,cutoff=fit['cutoff'],feature=f,value=float(v),kind=kind) for f,v in zip(fit['features'],values)]
        for folder in sorted((root/market/'portfolios').glob('*')):
            full=folder/'10bps_daily.csv';path=full if full.exists() else folder/'prefix_10bps_daily.csv'
            if not path.exists():continue
            daily=pd.read_csv(path,index_col=0,parse_dates=True,float_precision='round_trip');is_prefix=not full.exists();trades=pd.read_csv(folder/('prefix_10bps_trades.csv' if is_prefix else '10bps_trades.csv'),parse_dates=['date','decision']);base=json.loads((folder/'10bps_schedule.json').read_text())
            for row in base:
                for key in ('decision','execution'):row[key]=pd.Timestamp(row[key])
            if not is_prefix:
                pp=pd.DataFrame(monthly_returns(daily,trades,base));periods[market,folder.name]=pp.set_index('end').net_return;pp.assign(market=market,strategy=folder.name).to_csv(OUT/f'{market}_{folder.name}_periods.csv',index=False)
            else:prefix.append(dict(market=market,strategy=folder.name,start=str(daily.index[0].date()),last_verified_session=str(daily.index[-1].date()),prefix_total=float(daily.equity.iloc[-1]-1),status='INCOMPLETE_PREFIX_NOT_FULL_RETURN'))
            previous=daily.equity.shift(1).fillna(1.)
            for year,g in daily.groupby(daily.index.year):ann.append(dict(market=market,strategy=folder.name,year=int(year),prefix=is_prefix,start=str(g.index[0].date()),end=str(g.index[-1].date()),return_fraction=float(g.equity.iloc[-1]/previous.loc[g.index[0]]-1)))
            att,summ=attribution_from_ledger(daily);att.assign(market=market,strategy=folder.name,prefix=is_prefix).to_csv(OUT/f'{market}_{folder.name}_attribution.csv');positive=att.drop(index=['COST','CASH'],errors='ignore').wealth_contribution;positive=positive[positive>0]
            for n in (1,5,10):contribution.append(dict(market=market,strategy=folder.name,prefix=is_prefix,top=n,names=';'.join(positive.head(n).index),positive_profit_share=float(positive.head(n).sum()/positive.sum()),net_gain_share=float(positive.head(n).sum()/summ['net_gain']) if abs(summ['net_gain'])>1e-15 else None))
        fig,axs=plt.subplots(2,1,figsize=(11,8),sharex=True)
        styles={'ridge_A_price':'#6188a6','ridge_A_availability':'#9eabc0','ridge_B_combined':'#d58d36','lambdamart_A_availability':'#b49ba0','lambdamart_B_combined':'#348b83','momentum':'#424b5a','native_index':'#797979'}
        for name,color in styles.items():
            folder=root/market/'portfolios'/name;full=folder/'10bps_daily.csv';p=full if full.exists() else folder/'prefix_10bps_daily.csv'
            if not p.exists():continue
            d=pd.read_csv(p,index_col=0,parse_dates=True);label=name+(' [INCOMPLETE]' if not full.exists() else '');line='--' if not full.exists() else '-';wealth=pd.concat([pd.Series([1.],index=[d.index[0]-pd.Timedelta(days=1)]),d.equity]);axs[0].plot(wealth.index,wealth,color=color,ls=line,label=label);axs[1].plot(wealth.index,wealth/wealth.cummax()-1,color=color,ls=line)
        axs[0].set_ylabel('Wealth from 1');axs[1].set_ylabel('Drawdown');axs[0].legend(fontsize=7,ncol=2);axs[0].set_title(f'{market}: registered cohort, 10bps; PriceClose/events\nDashed paths stop at unresolved exits; no continuation implied');fig.tight_layout();fig.savefig(OUT/'figures'/f'{market}_wealth_drawdown.png',dpi=160);plt.close(fig)
    pd.DataFrame(random_reference).to_csv(OUT/'random_capture_reference.csv',index=False)
    pd.DataFrame(prefix).to_csv(OUT/'incomplete_prefixes.csv',index=False);pd.DataFrame(ann).to_csv(OUT/'annual_returns.csv',index=False);pd.DataFrame(contribution).to_csv(OUT/'profit_concentration.csv',index=False);pd.DataFrame(coefs).to_csv(OUT/'model_feature_evidence.csv',index=False);pd.DataFrame(forecast).to_csv(OUT/'predictive_errors.csv',index=False);pd.DataFrame(coverage).to_csv(OUT/'issuer_feature_coverage.csv',index=False);pd.DataFrame(availability).to_csv(OUT/'test_year_coverage.csv',index=False);pd.DataFrame(ics).to_csv(OUT/'earlier_monthly_feature_ic.csv',index=False)
    paired=[]
    for market in ('sp500','ndx'):
        for family in FAMILIES:
            for arm,control in [('B_combined','A_availability'),('B_combined','A_price'),('C_financial','C0_availability')]:
                a=family+'_'+arm;b=family+'_'+control
                for metric in ('rank_ic','linear_ndcg10','exponential_ndcg10'):
                    aa=pd.read_csv(root/market/'learning'/a/'ranking_metrics.csv',index_col='decision');bb=pd.read_csv(root/market/'learning'/b/'ranking_metrics.csv',index_col='decision');s=(aa[metric]-bb[metric]).dropna();paired.append(interval(market,a,b,metric,s.to_numpy()))
                if (market,a) in periods and (market,b) in periods:
                    s=periods[market,a]-periods[market,b];assert s.notna().all();paired.append(interval(market,a,b,'monthly_net_return_10bps',s.to_numpy()))
    pd.DataFrame(paired).to_csv(OUT/'paired_uncertainty.csv',index=False)
    # Distinct fixed cohort versus original full-universe outcomes: context only.
    old=pd.read_csv('artifacts/phase5/20261111T094838716260Z/comparison.csv');old=old.loc[old.bps.eq(10)&old.scope.eq('financial')&old.strategy.isin(['P2_RIDGE','frozen_L0','momentum'])];old.assign(interpretation='Different full-universe population;not a financial-feature causal comparison').to_csv(OUT/'upstream_context_not_matched.csv',index=False)
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);exitrows=[];terms=json.loads(Path('data/processed/security_exit_terms.json').read_text())
    if isinstance(terms,dict):terms=terms.get('events',terms.get('terms',[]))
    for ric in ('WBA.OQ^H25','EA.OQ^H26'):
        p=prices[ric].dropna();term=[x for x in terms if x.get('ric')==ric];intervals=pd.read_csv(RUN/'sp500/observed_membership_intervals.csv');membership=intervals.loc[intervals.ric.eq(ric)].to_dict('records');affected=failures.loc[failures.error.str.contains(ric,regex=False)&failures.bps.eq(10)]
        exitrows.append(dict(ric=ric,last_price_date=str(p.index[-1].date()),last_price=float(p.iloc[-1]),affected_strategies=';'.join(affected.strategy),affected_cost_cases=len(affected)*3,membership=str(membership),existing_terms=json.dumps(term),status='UNRESOLVED_EXISTING_EXIT_ACCOUNTING;no financial-feature remedy'))
    pd.DataFrame(exitrows).to_csv(OUT/'exit_blocker_audit.csv',index=False)
    records=[r for p in root.glob('*/learning/*/fit_records.json') for r in json.loads(p.read_text())];write(OUT/'execution_summary.json',dict(run=str(root),data=str(data),fits=len(records),fit_seconds=sum(r['seconds'] for r in records),learned_configurations=20,portfolio_configurations=26,complete_ledgers=len(q),blocked_ledgers=len(failures),test_groups_per_market=35,versions=reg['versions'],platform=platform.platform(),no_final_model_selected=True))
    view=q.loc[q.bps.eq(10),['market','strategy','total','cagr','max_drawdown','annual_vol','sharpe_zero_rf','mean_half_l1_including_cash']].copy()
    for col in ('total','cagr','max_drawdown','annual_vol'):view[col]*=100
    (OUT/'RESULTS.md').write_text('# FINANCIAL-INFO-1: executed exploratory comparisons\n\nRun `'+str(root)+'`. Registered cohort only, 35 holdings, Nov 1 2023–Oct 1 2026. Percent columns below; PriceClose/event returns, not total returns. Incomplete strategies are absent from this full-period table and listed immediately below. No untouched holdout.\n\n'+markdown(view)+'\n\n## Blocked financial paths\n\n'+markdown(failures.loc[failures.bps.eq(10),['market','strategy','error']])+'\n\n## Ranking metrics (all 35 decision groups)\n\n'+markdown(ranks)+'\n\n## Paired uncertainty\n\n'+markdown(pd.DataFrame(paired))+'\n\nIntervals are circular three-month block bootstrap summaries (2,000 draws, seed42), descriptive and unadjusted for the many previously inspected experiments. Overlapping validation blocks are diagnostics only. Ranking metrics omit unknown realized targets but predictions and holdings do not. Ridge MSE is measured in unchanged stock-minus-SPX return units; native ranker scores are not calibrated return forecasts, so their MSE is not meaningful.\n')
    (root/'financial_report.py').write_bytes(Path(__file__).read_bytes());seal(root,'VERIFIED_EXPLORATORY_WITH_EXIT_BLOCKS',complete_ledgers=len(q),blocked_ledgers=len(failures));print('REPORT',len(q),'complete',len(failures),'blocked',len(records),'fits',flush=True)

def interval(market,a,b,metric,delta):
    n=len(delta);rng=np.random.default_rng(42);k=int(np.ceil(n/3));starts=rng.integers(0,n,size=(2000,k));idx=((starts[:,:,None]+np.arange(3))%n).reshape(2000,-1)[:,:n];boot=delta[idx].mean(axis=1)
    return dict(market=market,strategy=a,control=b,metric=metric,periods=n,mean_difference=float(delta.mean()),low=float(np.quantile(boot,.025)),high=float(np.quantile(boot,.975)),block=3,seed=42,interpretation='Exploratory paired repeated-history interval;not selection-adjusted')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args();report(a.run)
