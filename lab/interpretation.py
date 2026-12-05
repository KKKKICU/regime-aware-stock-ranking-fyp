"""Saved-model diagnostics only: cohort, query, profit and recommendation mechanisms."""
from pathlib import Path
import json,hashlib,warnings
import numpy as np,pandas as pd,joblib,xgboost as xgb
from .financial_experiment import predict
from .financial_features import FEATURES
from .research import COMPACT,grade_targets
from .exit_replay import RUN
from .lambdamart_paths import sha,write,seal,metrics
from .phase3_review import monthly_returns
from .lseg import attribution_from_ledger
from .financial_report import interval

OUT=Path('reports/integrity_generalisation')
PARENT=Path('artifacts/reliability_followup/20261112T073324916000Z')
ORIGINAL=Path('artifacts/financial_information/20261112T052330989321Z')
DATA=Path('data/reliability_followup/20261112T072634Z')
OLD_DATA=Path('data/financial_information/20261112T045125Z')

def read(p):
    q=pd.read_csv(p,float_precision='round_trip')
    for key in ('decision','execution','label_end','date','max_available'):
        if key in q:q[key]=pd.to_datetime(q[key])
    return q

def schedule(p):
    q=json.loads(Path(p).read_text())
    for r in q:
        for k in ('decision','execution'):r[k]=pd.Timestamp(r[k])
    return q

def shortlist(q,score='prediction'):
    return q.sort_values([score,'ticker'],ascending=[False,True]).head(10)

def selected_mean(q):
    z=shortlist(q)
    return float(z.target.mean()) if len(z)==10 and z.target.notna().all() else np.nan

def model_payload(rec):
    if rec['family']=='ridge':return joblib.load(rec['path'])
    m=xgb.XGBRanker();m.load_model(rec['path']);return dict(family='lambdamart',model=m,features=rec['features'])

def fingerprint_rows(q):return hashlib.sha256(q[['decision','ticker']].to_csv(index=False).encode()).hexdigest()

def financial_refresh_counts(g,feature):
    g=g.sort_values('decision');current=g[feature].notna();prior=g[feature].shift().notna();consecutive=(g.decision.dt.year*12+g.decision.dt.month).diff().eq(1);pairs=current&prior&consecutive
    return dict(adjacent_observed_pairs=int(pairs.sum()),unchanged=int((pairs&g[feature].eq(g[feature].shift())).sum()))

def run():
    root=Path('artifacts/interpretation')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);print(root,flush=True);write(OUT/'latest.json',dict(path=str(root),parent='731ba54',assessment_date='2026-11-13',model_fit=False))
    sources={str(p):sha(p) for folder in (ORIGINAL,PARENT,DATA,OLD_DATA) for p in folder.rglob('*') if p.is_file()};write(root/'frozen_hashes.json',sources);write(root/'registration.json',dict(plan_sha256=sha(OUT/'PLAN.md'),model_fit=False,cohort='original32_vs_expanded48_SP_only',prospective=False));cached={};cells=[];grades=[];updates=[];correlation=[];concentrations=[];attribute=[];wealthgaps=[];periodrows=[];information=[]
    for family in ('ridge','lambdamart'):
        name=family+'_A_price';old=read(ORIGINAL/'sp500/learning'/name/'predictions.csv.gz');new=read(PARENT/'expanded/sp500/learning'/name/'predictions.csv.gz');oldrec=json.loads((ORIGINAL/'sp500/learning'/name/'fit_records.json').read_text());newrec=json.loads((PARENT/'expanded/sp500/learning'/name/'fit_records.json').read_text());by={r['path']:r for r in oldrec+newrec}
        for date,e in new.groupby('decision'):
            o=old.loc[old.decision.eq(date)].copy();assert set(o.ticker)<=set(e.ticker);ro=by[o.model_id.iloc[0]];re=by[e.model_id.iloc[0]];assert ro['cutoff']==re['cutoff'] and ro['params']==re['params']
            for rec in (ro,re):
                assert sha(rec['path'])==rec['sha256'] and pd.Timestamp(rec['max_label_end'])<pd.Timestamp(rec['cutoff'])<=date
                if rec['path'] not in cached:cached[rec['path']]=model_payload(rec)
            both=e.copy();both['old_score']=predict(cached[ro['path']],both);common=both.loc[both.ticker.isin(o.ticker)].copy();common['prediction']=common.old_score
            observed=o.set_index('ticker').prediction.sort_index();rep=common.set_index('ticker').prediction.sort_index()
            if family=='lambdamart':np.testing.assert_array_equal(observed.to_numpy(dtype=np.float32),rep.to_numpy(dtype=np.float32))
            else:np.testing.assert_allclose(observed,rep,rtol=1e-12,atol=1e-12)
            oo=o;oe=both.assign(prediction=both.old_score);eo=e.loc[e.ticker.isin(o.ticker)];ee=e
            means={k:selected_mean(v) for k,v in [('OO',oo),('OE',oe),('EO',eo),('EE',ee)]};selected={k:set(shortlist(v).ticker) for k,v in [('OO',oo),('OE',oe),('EO',eo),('EE',ee)]}
            row=dict(family=family,decision=date,original_candidates=len(o),expanded_candidates=len(e),same_parameters=True,**{k+'_selected_known_target_mean':v for k,v in means.items()},opportunity_effect=means['OE']-means['OO'],refit_effect_at_expanded_candidates=means['EE']-means['OE'],refit_effect_at_common_candidates=means['EO']-means['OO'],total_difference=means['EE']-means['OO'],common_refit_top10_overlap=len(selected['OO']&selected['EO']),actual_cohort_top10_overlap=len(selected['OO']&selected['EE']),new_names_in_actual=int(len(selected['EE']-set(o.ticker))),unknown_selected_OE=int(shortlist(oe).target.isna().sum()),unknown_selected_EO=int(shortlist(eo).target.isna().sum()),status='KNOWN_RAW_TARGET_DIAGNOSTIC_NOT_NET_WEALTH' if all(np.isfinite(v) for v in means.values()) else 'UNAVAILABLE_SELECTED_TARGETS;NO_SUBSTITUTION')
            if all(np.isfinite(means[k]) for k in ('OO','OE','EE')):assert abs(row['opportunity_effect']+row['refit_effect_at_expanded_candidates']-row['total_difference'])<1e-12
            cells.append(row)
            known_o=o.dropna(subset=['target']).set_index('ticker');known_e=e.dropna(subset=['target']).set_index('ticker');go=grade_targets(known_o.target);ge=grade_targets(known_e.target).reindex(known_o.index);grades.append(dict(family=family,decision=date,common_observed=len(go),changed_grades=int((go!=ge).sum()),changed_fraction=float((go!=ge).mean())))
    for cohort,run,financial in [('original',ORIGINAL,PARENT/'primary'),('expanded',PARENT/'expanded',PARENT/'expanded')]:
        names=['ridge_A_price','lambdamart_A_price','momentum']
        for name in names:
            predpath=run/'sp500/learning'/name/'predictions.csv.gz' if name!='momentum' else (run/'sp500/momentum_predictions.csv.gz');p=read(predpath);p['model']=name
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',RuntimeWarning);m=metrics(p).set_index('decision')
            folder=financial/'sp500/portfolios'/name;d=pd.read_csv(folder/'10bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');t=read(folder/'10bps_trades.csv');base=schedule(folder/'10bps_schedule.json');period=pd.DataFrame(monthly_returns(d,t,base));capital=t.set_index('date').pre_equity;period['capital']=period.start.map(capital);period['wealth_profit']=period.net_return*period.capital;assert abs(period.wealth_profit.sum()-(d.equity.iloc[-1]-1))<1e-9;periodrows+=period.assign(cohort=cohort,strategy=name).to_dict('records')
            att,summary=attribution_from_ledger(d);stock=att.drop(index=['COST','CASH'],errors='ignore').wealth_contribution;positive=stock[stock>0];posperiod=period.loc[period.wealth_profit.gt(0)].sort_values('wealth_profit',ascending=False)
            for n in (1,5,10):concentrations.append(dict(cohort=cohort,strategy=name,top=n,security_positive_profit_share=float(positive.head(n).sum()/positive.sum()),security_net_gain_share=float(positive.head(n).sum()/summary['net_gain']),positive_period_profit_share=float(posperiod.head(n).wealth_profit.sum()/posperiod.wealth_profit.sum()),securities=';'.join(positive.head(n).index)))
            attribute+=att.reset_index().assign(cohort=cohort,strategy=name).to_dict('records');joined=period.set_index('decision').join(m[['rank_ic','linear_ndcg10','later_best10_capture']]);native=read(folder/'metrics.csv');z=native.loc[native.bps.eq(10)].iloc[0]
            correlation.append(dict(cohort=cohort,strategy=name,groups=len(joined),rankic_vs_netreturn=float(joined.rank_ic.corr(joined.net_return,method='spearman')),ndcg_vs_netreturn=float(joined.linear_ndcg10.corr(joined.net_return,method='spearman')),mean_best10_capture=float(joined.later_best10_capture.mean()),mean_candidates=float(p.groupby('decision').size().mean()),random_best10_capture=float(np.mean(100/p.groupby('decision').size())),beta=z.beta,max_drawdown=z.max_drawdown,mean_stock_only_half_l1=z.mean_half_l1_stock_only,mean_equity_exposure=z.mean_equity_exposure))
            if name=='momentum':continue
            records=json.loads((run/'sp500/learning'/name/'fit_records.json').read_text());outer=sorted([r for r in records if r['kind']=='outer'],key=lambda r:r['cutoff']);by={r['path']:r for r in outer};dates=sorted(p.decision.unique())
            for date,g in p.groupby('decision'):
                current=by[g.model_id.iloc[0]];prior=[r for r in outer if r['cutoff']<current['cutoff']];nextg=p.loc[p.decision.gt(date)];future=np.nan if nextg.empty else len(set(shortlist(g).ticker)&set(shortlist(nextg.loc[nextg.decision.eq(nextg.decision.min())]).ticker))/10
                overlap=np.nan;rankcorr=np.nan
                if prior:
                    rec=prior[-1];assert pd.Timestamp(rec['max_label_end'])<pd.Timestamp(rec['cutoff'])<date
                    if rec['path'] not in cached:cached[rec['path']]=model_payload(rec)
                    v=g.copy();v['prior_prediction']=predict(cached[rec['path']],g);overlap=len(set(shortlist(v,'prior_prediction').ticker)&set(shortlist(v).ticker))/10;rankcorr=float(v.prior_prediction.corr(v.prediction,method='spearman'))
                updates.append(dict(cohort=cohort,family=name,decision=date,update_top10_overlap=overlap,update_rank_spearman=rankcorr,next_recommendation_overlap=future,net_return=float(joined.at[date,'net_return'])))
        for p in (run/'sp500/learning').glob('*/forecast_metrics.csv'):
            q=read(p);information.append(dict(cohort=cohort,strategy=p.parent.name,mean_rank_ic=float(q.rank_ic.mean()),mean_ndcg=float(q.linear_ndcg10.mean()),mean_mse=float(q.mse.mean()) if 'mse' in q else None,mean_prior_mse=float(q.prior_mse.mean()) if 'prior_mse' in q else None))
    att=pd.DataFrame(attribute);periods=pd.DataFrame(periodrows)
    for name,g in att.groupby('strategy'):
        a=g.loc[g.cohort.eq('original')].set_index('security').wealth_contribution;b=g.loc[g.cohort.eq('expanded')].set_index('security').wealth_contribution;delta=b.sub(a,fill_value=0);original_names=set(read(OLD_DATA/'sp500_panel.csv.gz').ticker)
        for security,v in delta.items():wealthgaps.append(dict(strategy=name,security=security,wealth_contribution_difference=v,bucket='COST_OR_CASH' if security in ('CASH','COST') else 'ORIGINAL_COHORT_SECURITY' if security in original_names else 'NEW_COHORT_SECURITY'))
        expected=b.sum()-a.sum();assert abs(delta.sum()-expected)<1e-10
    pd.DataFrame(cells).to_csv(root/'cohort_score_cells.csv',index=False);pd.DataFrame(grades).to_csv(root/'query_grade_changes.csv',index=False);pd.DataFrame(concentrations).to_csv(root/'concentration.csv',index=False);att.to_csv(root/'security_attribution.csv',index=False);periods.to_csv(root/'period_attribution.csv',index=False);pd.DataFrame(wealthgaps).to_csv(root/'cohort_wealth_gap.csv',index=False);pd.DataFrame(correlation).to_csv(root/'ranking_and_risk.csv',index=False);pd.DataFrame(information).to_csv(root/'existing_information_metrics.csv',index=False);up=pd.DataFrame(updates);up.to_csv(root/'refit_stability.csv',index=False)
    relation=[]
    for (c,f),g in up.groupby(['cohort','family']):
        for outcome in ['next_recommendation_overlap','net_return']:
            z=g[['update_top10_overlap',outcome]].dropna();relation.append(dict(cohort=c,family=f,outcome=outcome,n=len(z),spearman=float(z.iloc[:,0].corr(z.iloc[:,1],method='spearman')),mean_update_overlap=float(z.iloc[:,0].mean())))
    pd.DataFrame(relation).to_csv(root/'refit_associations.csv',index=False)
    coverage_and_age(root)
    assert all(sha(p)==h for p,h in sources.items());(root/'runner.py').write_bytes(Path(__file__).read_bytes());seal(root,'EXECUTED_DIAGNOSTICS_PENDING_REVIEW',new_model_fits=0);print('DIAGNOSTICS',len(cells),'cohort cells',len(up),'refit observations',flush=True);return root

def coverage_and_age(root):
    sample=read(DATA/'registered_sample.csv');old=read(OLD_DATA/'dated_identity_decisions.csv');identity=read(DATA/'dated_identity_decisions.csv');counts=[];members=[];annual=[];age=[];refresh=[]
    evidence=read(DATA/'feature_evidence.csv.gz');evidence['publication_age_days']=(evidence.decision-evidence.max_available).dt.days
    for market in ('sp500','ndx'):
        intervals=read(RUN/market/'observed_membership_intervals.csv');intervals['join']=pd.to_datetime(intervals['join']);intervals['leave']=pd.to_datetime(intervals['leave']);first=intervals['join'].min();source=read(DATA/f'{market}_panel.csv.gz');names=set(sample.loc[sample.market.eq(market),'ric']);mapped=set(identity.loc[identity.market.eq(market)&identity.feature_join_approved,'ric']);full,_base,_=__import__('lab.phase2',fromlist=['inputs']).inputs(market)
        for r in intervals.itertuples():members.append(dict(market=market,ric=r.ric,join=r.join,leave=r.leave,formation='FIRST_SNAPSHOT' if r.join==first else str(r.join.year),dead_ric='^' in r.ric,registered=r.ric in names,financial_join_approved=r.ric in mapped))
        for date,g in full.groupby('decision'):
            live=set(intervals.loc[intervals['join'].le(date)&(intervals.leave.isna()|intervals.leave.gt(date)),'ric']);rankable=set(g.ticker);counts.append(dict(market=market,decision=date,index_members=len(live),price_feature_eligible=len(rankable),registered_members=len(live&names),registered_rankable=len(rankable&names),mapped_rankable=len(rankable&mapped),rankable_outside_registered=len(rankable-names)))
        for ticker,g in source.sort_values(['ticker','decision']).groupby('ticker'):
            for f in FEATURES:
                refresh.append(dict(market=market,ric=ticker,feature=f,**financial_refresh_counts(g,f)))
        q=source.merge(evidence.loc[evidence.market.eq(market),['ric','decision','publication_age_days']],left_on=['ticker','decision'],right_on=['ric','decision'],validate='one_to_one');q['age_bin']=pd.cut(q.publication_age_days,[-1,90,180,365,np.inf],labels=['0-90','91-180','181-365','366+'])
        for (date,bin_),g in q.groupby(['decision','age_bin'],observed=True):
            for f in FEATURES:
                z=g[[f,'target']].dropna()
                if len(z)>=5 and z[f].nunique()>1:age.append(dict(market=market,decision=date,age_bin=str(bin_),feature=f,n=len(z),rank_ic=float(z[f].corr(z.target,method='spearman'))))
        annual.append(dict(market=market,stock_months=len(q),median_publication_age=float(q.publication_age_days.median()),median_target_absolute=float(q.target.abs().median()),financial_fully_observed_fraction=float(q[FEATURES].notna().all(axis=1).mean())))
    pd.DataFrame(members).to_csv(root/'entry_cohorts.csv',index=False);pd.DataFrame(counts).to_csv(root/'universe_coverage.csv',index=False);pd.DataFrame(refresh).to_csv(root/'annual_feature_refresh.csv',index=False);pd.DataFrame(age).to_csv(root/'age_rank_ic.csv',index=False);pd.DataFrame(annual).to_csv(root/'annual_alignment_summary.csv',index=False)

if __name__=='__main__':run()
