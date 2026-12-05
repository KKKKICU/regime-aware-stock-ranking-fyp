"""Consolidated exploratory accounting, source coverage and RQ3 reports."""
from pathlib import Path
import json,platform
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .followup_data import ROOT,OUT,OLD as OLD_DATA
from .followup_events import OLD
from .phase2_report import markdown
from .lambdamart_paths import write,sha,seal
from .financial_features import FEATURES
from .phase3_review import monthly_returns
from .followup_events import read_schedule
from .financial_report import interval

def report():
    root=Path(json.loads((OUT/'events_run.json').read_text())['path']);(OUT/'figures').mkdir(exist_ok=True);original=pd.read_csv(root/'primary_comparison.csv');sens=pd.read_csv(root/'sensitivity_comparison.csv');expanded=pd.read_csv(root/'expanded/comparison.csv');exsens=pd.read_csv(root/'expanded/sensitivity_comparison.csv');rr=pd.read_csv(root/'reliability_v2/reliability_results.csv');ident=pd.read_csv(ROOT/'dated_identity_decisions.csv');sample=pd.read_csv(ROOT/'registered_sample.csv');gate=pd.DataFrame(json.loads((ROOT/'coverage_gate.json').read_text()))
    records=[]
    for scope,folder,complete in [('original_primary',root,original),('expanded_primary',root/'expanded',expanded),('original_right_writeoff_sensitivity',root,sens),('expanded_right_writeoff_sensitivity',root/'expanded',exsens)]:
        q=complete.copy();q['evidence_scope']=scope;q['case_id']=q.apply(lambda r:f'{scope}/{r.market}/{r.strategy}/{int(r.bps)}',axis=1);records.append(q)
        if scope.endswith('_primary'):
            failures=json.loads((folder/('primary_failures.json' if scope.startswith('original') else 'failures.json')).read_text());f=pd.DataFrame(failures);f['evidence_scope']=scope;f['case_id']=f.apply(lambda r:f'{scope}/{r.market}/{r.strategy}/{int(r.bps)}',axis=1);records.append(f)
    register=pd.concat(records,ignore_index=True);assert not register.case_id.duplicated().any();register['decision']='KEEP exploratory;no promotion';register['return_convention']='LSEG PriceClose + explicit events;not certified totalreturn';register.to_csv(OUT/'EXPERIMENT_REGISTER.csv',index=False)
    q=register.loc[register.bps.eq(10)].copy()
    for c in ('total','cagr','max_drawdown','annual_vol'):q[c]*=100
    q.to_csv(OUT/'comparison_10bps.csv',index=False);gate.to_csv(OUT/'expansion_gate.csv',index=False);ident.to_csv(OUT/'dated_identity_audit.csv',index=False);rr.to_csv(OUT/'ranking_reliability_results.csv',index=False)
    coverage=pd.read_csv(ROOT/'feature_coverage.csv',parse_dates=['decision']);coverage.to_csv(OUT/'stock_month_coverage.csv',index=False);perissuer=[];peryear=[]
    extra=pd.read_csv(ROOT/'extension_sample.csv')
    for market in ('sp500','ndx'):
        panel=pd.read_csv(ROOT/f'{market}_panel.csv.gz',parse_dates=['decision','label_end'],float_precision='round_trip');names=set(extra.loc[extra.market.eq(market),'ric'])
        for ric,g in panel.groupby('ticker'):perissuer.append(dict(market=market,ric=ric,cohort='extension' if ric in names else 'original',rows=len(g),known_targets=int(g.target.notna().sum()),any_financial=int(g[FEATURES].notna().any(axis=1).sum()),**{f:int(g[f].notna().sum()) for f in FEATURES}))
        for scope,n in [('extension',names),('combined',set(panel.ticker))]:
            p=panel.loc[panel.ticker.isin(n)&panel.decision.between('2023-10-31','2026-08-31')]
            for year,g in p.groupby(p.decision.dt.year):peryear.append(dict(market=market,scope=scope,year=int(year),rows=len(g),any_financial=float(g[FEATURES].notna().any(axis=1).mean()),three_financial=float(g[FEATURES].notna().sum(axis=1).ge(3).mean()),**{f:float(g[f].notna().mean()) for f in FEATURES}))
    pd.DataFrame(perissuer).to_csv(OUT/'issuer_feature_coverage.csv',index=False);pd.DataFrame(peryear).to_csv(OUT/'year_feature_coverage.csv',index=False)
    forecast=[];paired=[]
    for p in (root/'expanded').glob('*/learning/*/forecast_metrics.csv'):
        z=pd.read_csv(p);forecast.append(dict(market=p.parent.parent.parent.name,strategy=p.parent.name,**{c:float(z[c].mean()) for c in ('mse','prior_mse') if c in z}))
    pd.DataFrame(forecast).to_csv(OUT/'expanded_predictive_errors.csv',index=False)
    # Availability-controlled financial comparisons: primary only if both executable.
    def locate(name):
        p=root/'expanded/sp500/portfolios'/name
        if (p/'10bps_daily.csv').exists():return p,'PRIMARY_EXECUTABLE'
        return root/'expanded/wba_cash_only_right_writeoff/sp500/portfolios'/name,'RIGHT_WRITEOFF_SENSITIVITY'
    for family in ('ridge','lambdamart'):
        for a,b in [('B_combined','A_availability'),('C_financial','C0_availability')]:
            aa=family+'_'+a;bb=family+'_'+b;pa,sa=locate(aa);pb,sb=locate(bb);series=[]
            for p in (pa,pb):
                d=pd.read_csv(p/'10bps_daily.csv',index_col=0,parse_dates=True);t=pd.read_csv(p/'10bps_trades.csv',parse_dates=['date']);series.append(pd.DataFrame(monthly_returns(d,t,read_schedule(p/'10bps_schedule.json'))).set_index('end').net_return)
            s=series[0]-series[1];v=interval('sp500',aa,bb,'monthly_net_return_10bps',s.to_numpy());v['interpretation']='SENSITIVITY ONLY:some paths omit DAP right;not primary complete-consideration evidence';paired.append(v)
    pd.DataFrame(paired).to_csv(OUT/'expanded_paired_sensitivity.csv',index=False)
    for market in ('sp500','ndx'):
        data=rr.loc[rr.market.eq(market)&rr.statistic.eq('high_minus_low_stationary6')&rr.outcome.isin(['net_return','next_recommendation_overlap'])];fig,axs=plt.subplots(1,2,figsize=(12,5))
        for ax,outcome,title in zip(axs,['net_return','next_recommendation_overlap'],['Monthly return: high indicator minus low','Next shortlist overlap: high minus low']):
            z=data.loc[data.outcome.eq(outcome)&data.estimate.notna()];y=np.arange(len(z));ax.errorbar(z.estimate*100,y,xerr=np.vstack([(z.estimate-z.low)*100,(z.high-z.estimate)*100]),fmt='o',capsize=3,color='#387f91');ax.set_yticks(y,z.indicator,fontsize=8);ax.axvline(0,color='#777777',lw=1);ax.set_title(title,fontsize=10);ax.set_xlabel('Percentage-point difference; descriptive 95% interval')
        fig.suptitle(f'{market}: frozen original-cohort LambdaMART; stationary blocks mean6\nNo calibrated confidence, model selection or abstention backtest',fontsize=11);fig.tight_layout();fig.savefig(OUT/'figures'/f'{market}_reliability.png',dpi=150);plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,5));colors={'ridge_A_availability':'#8b9aa6','ridge_B_combined':'#c08b42','lambdamart_A_availability':'#6475a0','lambdamart_B_combined':'#358e87','momentum':'#4d4d4d'}
    for name,color in colors.items():
        p,scope=locate(name);d=pd.read_csv(p/'10bps_daily.csv',index_col=0,parse_dates=True);ax.plot(d.index,d.equity,color=color,ls='--' if scope!='PRIMARY_EXECUTABLE' else '-',label=name+(' [right writeoff]' if scope!='PRIMARY_EXECUTABLE' else ''))
    ax.set_title('Expanded S&P cohort: 10bps wealth\nDashed curves permanently omit WBA DAP rights;not primary total outcomes');ax.set_ylabel('Wealth from1');ax.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'figures/expanded_sp500_sensitivity.png',dpi=150);plt.close(fig)
    cases=[]
    for scope,t in [('original_primary',original),('expanded_primary',expanded),('original_right_writeoff',sens),('expanded_right_writeoff',exsens)]:
        p=t.loc[t.bps.eq(10),['market','strategy','total','cagr','max_drawdown']].copy();p['scope']=scope
        for c in ('total','cagr','max_drawdown'):p[c]*=100
        cases.append(p)
    (OUT/'RESULTS.md').write_text('# Executed follow-up results\n\nAll percent columns,10bps peractualtraded dollar;35holdings Nov2023–Oct2026. Separate scopes must not be mixed. PriceClose/events,not certified totalreturn;inspectedhistory.\n\n'+markdown(pd.concat(cases,ignore_index=True))+'\n\n## Still-blocked primary paths\n\n'+markdown(register.loc[register.bps.eq(10)&register.status.eq('BLOCKED'),['evidence_scope','market','strategy','error']])+'\n\n## Source expansion gates\n\n'+markdown(gate)+'\n\n## Expanded ranking diagnostics (all35groups)\n\n'+markdown(pd.read_csv(root/'expanded/ranking_comparison.csv'))+'\n\n## Reliability: high-minus-low stationary6 summaries\n\n'+markdown(rr.loc[rr.statistic.eq('high_minus_low_stationary6')&rr.outcome.isin(['net_return','next_recommendation_overlap'])])+'\n\nThese conditional return averages are not selective wealth curves. High indicator strata are not calibrated probabilities or certified high-reliability recommendations. All block3/circular3/stationary3/6/12 results and matchedcoverage random controls are saved;no bestinterval selected. Missing/constant strata remain explicit.\n')
    downloads=json.loads((ROOT/'downloads.json').read_text());reused=json.loads((ROOT/'reused_source_hashes.json').read_text());write(OUT/'source_summary.json',dict(new_sec_requests=len(downloads),http_status_counts=pd.Series([r.get('http_status') for r in downloads]).value_counts().to_dict(),new_sec_response_bytes=sum(r.get('bytes',0) for r in downloads),reused_raw_files=len(reused),registered_market_securities=len(sample),unique_rics=sample.ric.nunique(),approved_market_securities=int(ident.feature_join_approved.sum()),approved_unique_issuers=ident.loc[ident.feature_join_approved,'cik'].nunique(),new_model_configs=10,platform=platform.platform(),gates=gate.to_dict('records')))
    (root/'report_source.py').write_bytes(Path(__file__).read_bytes());print('REPORT',len(register),'financial cases',flush=True)

if __name__=='__main__':report()
