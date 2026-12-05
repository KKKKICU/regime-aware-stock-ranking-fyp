"""Read-only synthesis of the registered exploration; no candidate selection for trading."""
import json,hashlib,subprocess
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .experiment_lab import get_run,REPORT,FROZEN_A,FROZEN_B,RUN,COSTS,add_state_features
from .eda import table
from .research import diagnostics
from .exit_replay import schedules
from .forensic import interval,wealth_periods

FIG=Path('reports/figures/experiments')
def load_result(c,out,bps=10):
    f=out/c['id']
    if c['kind']=='control':
        root=FROZEN_B if c['name']=='availability_B' else FROZEN_A;prefix='B' if c['name']=='availability_B' else c['name'];path=root/f"{c['market']}/{prefix}_{bps}bps_daily.csv"
    else:path=f/f'{bps}bps_daily.csv'
    return pd.read_csv(path,index_col=0,parse_dates=True) if path.exists() else None

def holding_analysis(out,configs):
    """Assign boundary-day price P&L to old holdings and costs to new holdings."""
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    panel=pd.read_csv(RUN/'ndx/monthly_feature_panel.csv.gz',parse_dates=['decision','label_end'])
    panel=add_state_features(panel,prices)
    states=panel.drop_duplicates('decision').set_index('decision')
    counts=[]
    for label,frame in [('earlier_matured',panel[panel.label_end.lt('2024-01-31')]),('test',panel[panel.decision.ge('2024-01-31')])]:
        for key in ['market_trend','market_volstate','market_drawstate']:
            for value,g in frame.drop_duplicates('decision').groupby(key):counts.append(dict(period=label,state=key,value=value,distinct_months=len(g)))
    pd.DataFrame(counts).to_csv(REPORT/'state_month_counts.csv',index=False)
    rows=[]
    for c in configs:
        if c['kind']=='control' or c['market']!='ndx':continue
        daily=load_result(c,out)
        if daily is None:continue
        schedule=json.loads((out/c['id']/'schedule.json').read_text());executions=np.array([np.datetime64(x['execution']) for x in schedule]);periods=wealth_periods(daily,executions).groupby('period').contribution.sum()
        costs=daily.contrib_COST.fillna(0)*daily.equity.shift(1).fillna(1)
        returns=[]
        for i,x in enumerate(schedule[:-1]):
            date=pd.Timestamp(x['decision']);execution=pd.Timestamp(x['execution']);opening=1. if i==0 else daily.at[execution,'equity']-costs.loc[execution];profit=float(periods.get(i,0));r=profit/opening;returns.append(r)
            rows.append(dict(experiment_id=c['id'],family=c['family'],name=c['name'],decision=date,execution=execution,end=executions[i+1],wealth_contribution=profit,opening_equity=opening,holding_return=r,**{key:states.at[date,key] for key in ['market_trend','market_volstate','market_drawstate']}))
        np.testing.assert_allclose(np.prod(1+np.array(returns)),daily.equity.iloc[-1],rtol=0,atol=1e-9)
    periods=pd.DataFrame(rows);periods.to_csv(REPORT/'holding_period_returns.csv',index=False)
    rows=[]
    for (cid,name),g in periods.groupby(['experiment_id','name']):
        g=g.sort_values('decision');r=g.holding_return
        rows.append(dict(experiment_id=cid,name=name,first_12_holding_return=np.prod(1+r.iloc[:12])-1,last_12_holding_return=np.prod(1+r.iloc[-12:])-1,omit_first3_holding_path_return=np.prod(1+r.iloc[3:])-1,omit_last3_holding_path_return=np.prod(1+r.iloc[:-3])-1,top5_period_net_gain_share=g.wealth_contribution.nlargest(5).sum()/g.wealth_contribution.sum()))
    pd.DataFrame(rows).to_csv(REPORT/'holding_period_robustness.csv',index=False)
    return periods

def control_diagnostics(c):
    if c['name']=='benchmark':return {'ranking_status':'not applicable: index benchmark','coverage':'supplied index price history','unresolved_event_exposure':0}
    name=c['name']
    if name=='availability_B':
        pred=pd.read_csv(FROZEN_B/'ndx/predictions.csv.gz');schedule=json.loads((FROZEN_B/'ndx/schedule.json').read_text())
    else:
        schedule=schedules(RUN/'ndx')[name][0]
        if name in ['fixed','adaptive','lambdamart']:
            pred=pd.read_csv(RUN/'ndx'/('lambdamart' if name=='lambdamart' else 'elastic')/'predictions.csv');pred=pred[pred.model.eq(name)].copy()
        elif name=='momentum_matched':
            pred=pd.read_csv(RUN/'ndx/monthly_feature_panel.csv.gz');pred=pred[pd.to_datetime(pred.decision).ge(schedule[0]['decision'])].copy();pred['prediction']=pred.mom12_1
        else:return {'ranking_status':'blocked control; see frozen diagnostics','coverage':'PIT observed membership; provisional prices/identity','unresolved_event_exposure':1}
    pred['model']='control';di=diagnostics(pred)
    return dict(rank_ic=di.rank_ic.mean(),ndcg10=di.ndcg10.mean(),average_eligible=pred.groupby('decision').size().mean(),average_top10_persistence=np.mean([len(set(a['top'])&set(b['top'])) for a,b in zip(schedule[:-2],schedule[1:-1])]),coverage='Frozen availability-aware policy' if name=='availability_B' else 'PIT observed membership; provisional prices/identity',ranking_status='frozen predictions diagnostic only',unresolved_event_exposure=0)

def collect():
    out=get_run();configs=json.loads((out/'matrix.json').read_text());rows=[];validations=[];failures=[];accounting=[];concentrations=[];diag=[];robust=[];monthly=[];overlap=[];state_rows=[]
    for c in configs:
        folder=out/c['id'];status=json.loads((folder/'status.json').read_text()) if (folder/'status.json').exists() else {'status':'REGISTERED'}
        mp=folder/'metrics.csv';metrics=pd.read_csv(mp) if mp.exists() else pd.DataFrame();vp=folder/'validation.csv'
        v=pd.read_csv(vp) if vp.exists() and vp.stat().st_size>1 else pd.DataFrame()
        if not v.empty:v['experiment_id']=c['id'];v['family']=c['family'];v['name']=c['name'];v['market']=c['market'];validations.append(v)
        if (folder/'reconciliation.json').exists():
            for x in json.loads((folder/'reconciliation.json').read_text()):accounting.append(dict(experiment_id=c['id'],**x))
        if (folder/'failures.json').exists():
            for x in json.loads((folder/'failures.json').read_text()):failures.append(dict(experiment_id=c['id'],family=c['family'],market=c['market'],name=c['name'])|x)
        vs=v
        if c.get('selector') and len(v):
            selected=json.loads((folder/'selected_configs.json').read_text());vs=v.merge(pd.DataFrame([{'year':x['year'],'candidate':x['candidate']} for x in selected]),on=['year','candidate'],validate='one_to_one')
        control_info=control_diagnostics(c) if c['kind']=='control' else {}
        for bps in COSTS:
            m=metrics[metrics.bps.eq(bps)] if not metrics.empty else pd.DataFrame();row=dict(experiment_id=c['id'],family=c['family'],name=c['name'],market=c['market'],bps=bps,status='COMPLETE' if len(m) else status['status'],configuration=json.dumps(c,sort_keys=True),config_sha256=hashlib.sha256((folder/'config.json').read_bytes()).hexdigest(),return_convention=c['return_convention'],validation_mean_ndcg=float(vs.validation_ndcg10.mean()) if len(vs) else None,validation_sd_ndcg=float(vs.validation_ndcg10.std()) if len(vs)>1 else None)
            if len(m):row.update(m.iloc[0].to_dict());row['status']='COMPLETE'
            row.update(control_info);row['unresolved_event_exposure']=1 if row['status']=='BLOCKED' else row.get('unresolved_event_exposure',0);rows.append(row)
        if not metrics.empty:
            daily=load_result(c,out,10);bench=pd.read_csv(FROZEN_A/f"{c['market']}/benchmark_10bps_daily.csv",index_col=0,parse_dates=True);assert daily.index.equals(bench.index)
            mr=daily.net_return.groupby(daily.index.to_period('M')).apply(lambda x:(1+x).prod()-1);br=bench.net_return.groupby(bench.index.to_period('M')).apply(lambda x:(1+x).prod()-1);excess=mr-br;lo,hi=interval(excess)
            robust.append(dict(experiment_id=c['id'],family=c['family'],name=c['name'],market=c['market'],calendar_months=len(mr),mean_monthly_excess=excess.mean(),ci_low=lo,ci_high=hi,benchmark_win_rate=excess.gt(0).mean(),first_12_months_return=float((1+mr.iloc[:12]).prod()-1),last_12_months_return=float((1+mr.iloc[-12:]).prod()-1),omit_first3_path_return=float((1+mr.iloc[3:]).prod()-1),omit_last3_path_return=float((1+mr.iloc[:-3]).prod()-1),note='Calendar slices include endpoint partial months; existing wealth-path slices, not fresh execution or untouched tests.'))
            for date,value in mr.items():monthly.append(dict(experiment_id=c['id'],market=c['market'],family=c['family'],name=c['name'],month=str(date),return_net=value,benchmark_return=br.loc[date],excess_return=excess.loc[date]))
            if c['kind']=='control':
                root=FROZEN_B if c['name']=='availability_B' else FROZEN_A;prefix='B' if c['name']=='availability_B' else c['name'];at=pd.read_csv(root/f"{c['market']}/{prefix}_10bps_attribution.csv",index_col=0) if (root/f"{c['market']}/{prefix}_10bps_attribution.csv").exists() else None
            else:at=pd.read_csv(folder/'security_contributions.csv',index_col=0)
            if at is not None:
                x=at.drop(['CASH','COST'],errors='ignore').wealth_contribution;x=x[x>0].sort_values(ascending=False)
                for n in [1,5,10]:concentrations.append(dict(experiment_id=c['id'],family=c['family'],market=c['market'],name=c['name'],top=n,positive_profit_share=float(x.head(n).sum()/x.sum()),net_gain_share=float(x.head(n).sum()/(daily.equity.iloc[-1]-1)) if daily.equity.iloc[-1]!=1 else None,names=';'.join(x.head(n).index),wealth_contribution=x.head(n).sum()))
        pp=folder/'predictions.csv.gz'
        if pp.exists():
            pred=pd.read_csv(pp,parse_dates=['decision']);base=pd.read_csv(RUN/c['market']/'monthly_feature_panel.csv.gz',parse_dates=['decision']);sched=json.loads((folder/'schedule.json').read_text());by={str(pd.Timestamp(s['decision']).date()):s for s in sched[:-1]}
            for date,g in pred.groupby('decision'):
                og=base[base.decision.eq(date)];assert set(g.ticker)==set(og.ticker);mt=og.sort_values(['mom12_1','ticker'],ascending=[False,True]).ticker.head(10);selected=by[str(date.date())]['top'];v=g.set_index('ticker').loc[selected]
                overlap.append(dict(experiment_id=c['id'],family=c['family'],market=c['market'],name=c['name'],decision=date,overlap_momentum=len(set(selected)&set(mt)),rank_correlation_momentum=g.prediction.corr(g.mom12_1,method='spearman'),selected_beta=v.beta126.mean(),selected_vol=v.vol63.mean(),eligible=len(g)))
                for key in ['market_trend','market_volstate','market_drawstate']:
                    if key in g:state_rows.append(dict(experiment_id=c['id'],decision=date,state=key,value=g[key].iloc[0],selected_beta=v.beta126.mean(),selected_vol=v.vol63.mean()))
    summary=pd.DataFrame(rows);summary.to_csv(REPORT/'results.csv',index=False)
    for name,data in [('validation_results',pd.concat(validations,ignore_index=True) if validations else pd.DataFrame()),('failures',pd.DataFrame(failures)),('accounting_checks',pd.DataFrame(accounting)),('concentration',pd.DataFrame(concentrations)),('robustness',pd.DataFrame(robust)),('monthly_returns',pd.DataFrame(monthly)),('selection_overlap',pd.DataFrame(overlap)),('state_selection',pd.DataFrame(state_rows))]:data.to_csv(REPORT/f'{name}.csv',index=False)
    return out,configs,summary

def figure(name,title,caption):
    fig=plt.gcf();fig.suptitle(title,fontsize=12);fig.tight_layout(rect=(0,.09,1,.94));fig.text(.015,.02,caption,fontsize=8);fig.savefig(FIG/f'{name}.png',dpi=170);fig.savefig(FIG/f'{name}.svg');plt.close(fig)

def render():
    out,configs,results=collect();holding=holding_analysis(out,configs);FIG.mkdir(parents=True,exist_ok=True);ten=results[results.bps.eq(10)];complete=ten[ten.status.eq('COMPLETE')];valid=pd.read_csv(REPORT/'validation_results.csv');rob=pd.read_csv(REPORT/'robustness.csv');conc=pd.read_csv(REPORT/'concentration.csv');overlap=pd.read_csv(REPORT/'selection_overlap.csv');fail=pd.read_csv(REPORT/'failures.csv');checks=pd.read_csv(REPORT/'accounting_checks.csv');mon=pd.read_csv(REPORT/'monthly_returns.csv')
    display=['market','name','status','terminal_wealth','cagr','annual_vol','max_drawdown','beta','total_cost','sum_gross_turnover','rank_ic','ndcg10','average_top10_persistence']
    common='\n\nAll results are **exploratory**, not untouched confirmation. Values are decimal fractions; costs10bps unless stated. Missing ledgers never become full-period returns. New matched variants use the original complete-feature PIT cross-section; frozen B retains its separately registered availability policy. Prices are LSEG PriceClose plus reviewed event terms, not certified total returns.\n\n'
    names={'A':'single_factor_results','B':'multifactor_results','C':'lambdamart_tuning','D':'feature_subset_analysis','E':'conditional_factor_results','F':'portfolio_construction_results'}
    for family,name in names.items():
        q=ten[ten.family.eq(family)];body='# '+name.replace('_',' ').title()+common+table(q.reindex(columns=display).round(5))
        vv=valid[valid.family.eq(family)]
        if len(vv):body+='\n\n## Chronological validation\n\n'+table(vv.reindex(columns=['market','name','year','candidate','train_ndcg10','validation_ndcg10','gap','validation_rank_ic','validation_groups']).round(5))
        if family=='A':
            direction=q.copy();direction['feature']=direction.name.str.replace('_high$|_low$','',regex=True);direction['direction']=np.where(direction.name.str.endswith('_high'),'high','low');pair=direction.pivot(index=['market','feature'],columns='direction',values='cagr').reset_index();pair['high_minus_low_cagr']=pair.high-pair.low;pair.to_csv(REPORT/'high_vs_low.csv',index=False);body+='\n\n## Paired directions\n\n'+table(pair.round(5))+'\n\nBoth directions rank the same stock-months; only sign changes. A higher CAGR does not establish a universally preferable factor direction. Missing target outcomes bias IC; missing held prices stop portfolios.'
        if family=='B':body+='\n\nScores and signs were fixed before execution. mom12_1/vol63 differs from averaging percentile ranks; z_composite favors high three momenta and low five risk measures. No subset search. Comparison against strongest single signal is post-hoc exploratory, not an independent hypothesis test.'
        if family=='C':body+='\n\nSix configurations plus one predeclared seed repeat and a validation-selected stream. The selector chooses c0–c5 only by earlier validation NDCG10 each year; it never sees final portfolio returns. Large train/validation gaps are warning signs, not proof of a uniquely identified overfitting mechanism. c3_seed7 is sensitivity only. All attempted candidates are retained. Selected annual configs live beside each immutable experiment config. Two outer folds provide limited stability evidence.'
        if family=='D':body+='\n\nAll subsets use fixed c0 parameters and identical splits. all_eight reuses the c0 fitted-model cache, so it is an alias control rather than an independent success. Removing a feature family after observing these returns would require fresh confirmation.'
        if family=='E':body+='\n\nE1 reference: A mom12_1_high. E2 reference: B mom_lowvol. E3 is the fixed75/25 versus25/75 trend rule. E4/E5 are pooled models, not separately fitted regimes. Regime evidence counts independent months; the test contains only3 negative-trend and7 high-volatility months. Thresholds0 trend /20% vol /10% worst drawdown were not optimized. Small samples and previously inspected outcomes prevent a credible confirmation claim.'
        if family=='F':body+='\n\nF uses exactly saved momentum or frozen-A ranking streams. Inverse-volatility/minimum-variance change weights, not ranking scores. Buffer15/rank-gap5 change the translation of ranks into holdings and still rebalance weights monthly, so drift trades remain. Exposure is not independently targeted. Attribute any improvement to the named portfolio rule, never to a better-trained ranker. Covariance fit uses only253 trailing closes; solver fallback/optimality evidence is saved per decision.'
        (REPORT/f'{name}.md').write_text(body+'\n')
    n=len(configs);done=int(ten.status.eq('COMPLETE').sum());blocked=int(ten.status.eq('BLOCKED').sum());model_files=list((out/'models').glob('*_metadata.json'));seconds=sum(json.loads(p.read_text())['seconds'] for p in model_files)
    (REPORT/'robustness_and_multiple_testing.md').write_text('# Robustness and multiple testing'+common+f'Registered{n} strategy/universe entries; completed{done}, blocked{blocked}. Cost scenarios are repeated comparisons, not independent observations. Model fits cached:{len(model_files)}; cumulative fitting/check time:{seconds:.1f}s. Candidate space is fully enumerated in matrix.json; no failed configuration was discarded.\n\n'+table(rob[['market','name','mean_monthly_excess','ci_low','ci_high','benchmark_win_rate','first_12_months_return','last_12_months_return']].round(5))+'\n\nIntervals use fixed6-month circular blocks,2000 draws,seed42, on monthly benchmark-relative returns. They are descriptive and not multiplicity-adjusted; a winner chosen among dozens of strategies has additional selection bias. No nominal selected-winner p-value is presented. Calendar-month endpoints may be partial. Start/end sensitivities omit first/last3 calendar bins from the existing wealth path; they are not fresh executions or retraining. No untouched holdout exists.\n\nAll completed ledgers and available prefixes independently reconcile. Prefix results are excluded from complete comparison tables. Membership reconciliation, historical identity, price adjustment and missing-target bias remain unresolved data limitations.\n')
    top=complete[complete.market.eq('ndx')].nlargest(8,'cagr');bottom=complete[complete.market.eq('ndx')].nsmallest(5,'cagr');insights='# Final experimental insights — 2026-10-17'+common+f'**{done}/{n} registered entries have complete matched-period portfolios;{blocked} remain blocked.** New candidates and frozen controls are explicitly distinguished.\n\n## Highest-return exploratory candidates (not a deployment selection)\n\n'+table(top.reindex(columns=display).round(5))+'\n\n## Low-return counterexamples\n\n'+table(bottom.reindex(columns=display).round(5))+'\n\n## Supported implementation findings\n\nSame accounting/eligibility framework successfully executes the registered matrix, preserving every frozen artifact. High/low pairs share cross-sections. Ranking, weighting and selection-buffer effects are separate. Completed accounting/prefix checks:'+str(len(checks))+', maximum wealth error '+str(checks.max_wealth_error.max())+'.\n\n## Suggestive findings\n\nFamily tables show historical differences in directions, combinations, model settings and portfolio rules. Read them with validation gaps, beta, drawdown, costs and concentration rather than CAGR alone. Rankings of candidates on this inspected period are exploratory.\n\n## Inconclusive findings\n\nNo strategy is independently confirmed. Two annual validation folds and a repeatedly examined short final period cannot establish stable superiority or robust regimes. A trained configuration with better final wealth but worse earlier validation is not evidence that final-return selection is legitimate. S&P missing exits/entries prevent many complete comparisons.\n\n## Limitations and fresh confirmation\n\nPriceClose/share-unit adjustment uncertainty, missing labels, PIT transition ambiguities and undated identity/sector fields persist. Do not drop failed securities, fabricate proceeds, extend a successful prefix, or choose state thresholds from these outcomes. Any apparent winner requires precommitted future or independent data evaluation. No Streamlit changes or deployment were made.\n'
    for _,r in top.iterrows():
        co=conc[(conc.experiment_id==r.experiment_id)&conc.top.eq(5)];rr=rob[rob.experiment_id==r.experiment_id];ov=overlap[overlap.experiment_id==r.experiment_id];insights+='\n### '+r['name']+'\n\n'+('Top5 positive-profit share '+str(round(co.positive_profit_share.iloc[0]*100,2))+'%; net-gain share '+str(round(co.net_gain_share.iloc[0]*100,2))+'%; contributors '+co.names.iloc[0]+'. ' if len(co) else '')+('Benchmark-winning calendar months '+str(round(rr.benchmark_win_rate.iloc[0]*100,1))+'%; mean excess CI ['+str(round(rr.ci_low.iloc[0],5))+', '+str(round(rr.ci_high.iloc[0],5))+']. ' if len(rr) else '')+('Mean overlap with momentum '+str(round(ov.overlap_momentum.mean(),2))+'/10; selected beta '+str(round(ov.selected_beta.mean(),2))+'.' if len(ov) else '')+'\n'
    (REPORT/'FINAL_EXPERIMENTAL_INSIGHTS.md').write_text(insights)
    # Figures contain complete ledgers only; blocked cases stay in report tables.
    for family,name,title in [('A','individual_factors','Single-factor net CAGR'),('B','multifactor','Transparent combinations'),('D','feature_subsets','Controlled feature subsets'),('E','conditional','Conditional exploratory strategies'),('F','portfolio_rules','Saved rankings with different portfolio rules')]:
        q=complete[(complete.family==family)&complete.market.eq('ndx')];fig,ax=plt.subplots(figsize=(11,5));ax.barh(q.name,q.cagr);ax.axvline(0,color='gray',lw=.7);ax.set_xlabel('CAGR');figure(name,title,'Nasdaq,10bps. Blocked strategies excluded from bars, retained in tables. Exploratory, not confirmation.')
    pair=pd.read_csv(REPORT/'high_vs_low.csv').query("market=='ndx'").set_index('feature');fig,ax=plt.subplots(figsize=(10,5));pair[['high','low']].plot.bar(ax=ax);ax.set_ylabel('CAGR')
    for i,(_,row) in enumerate(pair.iterrows()):
        if pd.isna(row['low']):ax.annotate('blocked',(i+.13,.005),rotation=90,fontsize=8,color='darkred')
    figure('high_low','High versus low feature directions','Identical eligible cross-sections. Three low-risk directions blocked by AZN.N; missing bars are not zero returns.')
    cv=valid[valid.family.eq('C')&valid.name.ne('validation_selected')];fig,ax=plt.subplots(figsize=(11,5));cv.pivot(index='name',columns='year',values='validation_ndcg10').plot.bar(ax=ax);ax.set_ylabel('Earlier validation NDCG10');figure('tuning_validation','Bounded model validation','Parameters selected only using earlier chronological folds; both years shown.')
    q=results[(results.status=='COMPLETE')&results.market.eq('ndx')];fig,ax=plt.subplots(figsize=(12,6));wide=q.pivot(index='name',columns='bps',values='cagr')[[0,10,25]];fig.set_size_inches(10,14)
    for bps in wide:ax.scatter(wide[bps],np.arange(len(wide)),label=f'{bps}bps',s=18)
    ax.set_yticks(np.arange(len(wide)),wide.index,fontsize=8);ax.set_xlabel('CAGR');ax.legend();figure('gross_net','Gross versus transaction-cost scenarios','Same ranks and weights;0bps diagnostic,10bps primary,25bps sensitivity. No cost tuning.')
    q=complete[complete.market.eq('ndx')];fig,ax=plt.subplots(figsize=(9,5))
    for fam,g in q.groupby('family'):ax.scatter(g.sum_gross_turnover,g.cagr,label=fam)
    ax.legend();ax.set(xlabel='Cumulative gross turnover',ylabel='CAGR');figure('turnover','Turnover and exploratory performance','Association across strategies is not a causal cost estimate; gross/net pairs isolate modeled costs.')
    fig,axs=plt.subplots(2,1,figsize=(11,7));ids=top.experiment_id.head(5).tolist();controls=[c['id'] for c in configs if c['kind']=='control' and c['name'] in ['benchmark','momentum_matched','lambdamart']]
    for cid in dict.fromkeys(ids+controls):
        c=next(c for c in configs if c['id']==cid);d=load_result(c,out);axs[0].plot(d.index,d.equity,label=c['name']);peak=d.equity.cummax().clip(lower=1);axs[1].plot(d.index,d.equity/peak-1)
    axs[0].legend(fontsize=7,ncol=2);axs[0].set_ylabel('Wealth');axs[1].set_ylabel('Drawdown');figure('wealth_drawdown','Selected exploratory candidates and frozen controls','Top-return candidates displayed post hoc for explanation, not selected for deployment.')
    q=overlap[overlap.market.eq('ndx')].groupby('name').overlap_momentum.mean();fig,ax=plt.subplots(figsize=(10,14));q.plot.barh(ax=ax);ax.tick_params(axis='y',labelsize=8);ax.set_xlabel('Mean overlap out of 10');figure('overlap','Selection overlap with simple momentum','Weighting variants preserve selections; retention variants change portfolio translation.')
    q=conc[(conc.market=='ndx')&conc.top.eq(5)];fig,ax=plt.subplots(figsize=(10,14));ax.barh(q.name,q.positive_profit_share);ax.tick_params(axis='y',labelsize=8);ax.set_xlabel('Top 5 share of positive profit');figure('concentration','Contribution concentration','Positive-profit denominator excludes losses/costs; net-gain shares are separately reported.')
    history=[]
    for c in configs:
        fp=out/c['id']/'all_history_ranking_metrics.csv'
        if c['market']=='ndx' and c['family']=='A' and c['direction']==1 and fp.exists():history.append(pd.read_csv(fp).assign(feature=c['signal']))
    h=pd.concat(history);h.to_csv(REPORT/'single_factor_monthly_ic.csv',index=False);fig,axs=plt.subplots(4,2,figsize=(12,10))
    for ax,(f,g) in zip(axs.flat,h.groupby('feature')):ax.plot(pd.to_datetime(g.decision),g.rank_ic.rolling(12).mean());ax.axhline(0,color='gray');ax.set_title(f)
    figure('factor_ic','Rolling12-month raw factor Rank IC','Natural feature signs. Missing target outcomes excluded only from diagnostics.')
    sr=holding[holding.family.eq('A')].groupby(['name','market_trend']).agg(mean_return=('holding_return','mean'),months=('decision','count')).reset_index();sr.to_csv(REPORT/'factor_state_returns.csv',index=False)
    fig,ax=plt.subplots(figsize=(11,5));sr.pivot(index='name',columns='market_trend',values='mean_return').plot.bar(ax=ax);ax.set_ylabel('Mean holding-period return');figure('state_returns','Factor portfolio returns by decision-date trend state','Exact execution boundaries: ending-day price P&L belongs to old holdings; new trade costs to new holdings.')
    print('REPORTS',done,'complete',blocked,'blocked',len(model_files),'fits',len(checks),'accounting checks',flush=True)
if __name__=='__main__':render()
