"""Further independent saved-study,SEC fact and membership checks;no model fitting."""
from pathlib import Path
import json
import numpy as np,pandas as pd
from scipy.stats import rankdata
from .independent_system_audit import independent_metrics,sha
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/independent_audit'

def run():
    catalog=json.loads((ROOT/'reports/phase7a/study_inventory.json').read_text());checks=[];attributions=[]
    # Direct original CSVs,not the UI metric adapter. First declared 10bps complete case per market/campaign.
    campaigns=['SIX-CANDIDATES','PHASE2','PHASE3','PHASE4','PHASE5','FINANCIAL-ORIGINAL','EA-ORIGINAL','FINANCIAL-EXPANDED','WBA-SENSITIVITY-ORIGINAL','WBA-SENSITIVITY-EXPANDED']
    for study in catalog['studies']:
        if study['id'] not in campaigns:continue
        for a in study['comparisons']:
            if a['kind']!='portfolio':continue
            q=pd.read_csv(ROOT/a['path'])
            for k,v in a.get('filters',{}).items():q=q[q[k].eq(v)]
            for market,g in q[q.status.eq('COMPLETE')&q.bps.eq(10)].groupby('market',sort=True):
                for _,row in g.iterrows():
                    name=next(str(row[k]) for k in ['name','strategy','model','experiment_id'] if k in row and pd.notna(row[k]));scope=row.get('scope','declared_cohort');scope='Not recorded' if pd.isna(scope) else scope
                    key='|'.join(str(v) for v in [market,scope,name,row.bps,row.start,row.end]);curve=study['curves'].get(key)
                    if curve is None:continue
                    d=pd.read_csv(ROOT/curve['path'],index_col=0,parse_dates=True);calc=independent_metrics(d)
                    for k,v in calc.items():
                        if k in row and pd.notna(row[k]):checks.append(dict(study=study['id'],market=market,strategy=name,metric=k,independent=v,saved=row[k],absolute_error=abs(v-row[k]),path=curve['path']))
                    cols=[c for c in d if c.startswith('contrib_')]
                    if cols:
                        pnl=d[cols].fillna(0).mul(d.equity.shift(1).fillna(1.),axis=0).sum();net=float(d.equity.iloc[-1]-1);assert abs(pnl.sum()-net)<1e-9
                        stock=pnl.drop(index=['contrib_COST','contrib_CASH'],errors='ignore').sort_values(ascending=False);positive=stock[stock>0];profit=float(positive.sum())
                        attributions.append(dict(study=study['id'],market=market,strategy=name,net_gain=net,attribution_sum=float(pnl.sum()),top1_positive_profit_share=float(positive.head(1).sum()/profit) if profit else None,top5_positive_profit_share=float(positive.head(5).sum()/profit) if profit else None,top10_positive_profit_share=float(positive.head(10).sum()/profit) if profit else None,scope='Ex-post additive profit concentration,not counterfactual exclusions',path=curve['path']))
                    tradepath=ROOT/curve['path'].replace('_daily.csv','_trades.csv')
                    if tradepath.exists():
                        t=pd.read_csv(tradepath)
                        for key2,field in [('total_cost','cost'),('sum_gross_turnover','traded_over_pre_equity')]:
                            if field in t and key2 in row and pd.notna(row[key2]):checks.append(dict(study=study['id'],market=market,strategy=name,metric=key2,independent=float(t[field].sum()),saved=row[key2],absolute_error=abs(float(t[field].sum())-row[key2]),path=str(tradepath.relative_to(ROOT))))
                        if 'target_weights' in t:
                            targets=t.target_weights.map(json.loads)
                            for key2,v in [('mean_target_hhi',float(targets.map(lambda w:sum(float(x)**2 for x in w.values())).mean())),('mean_max_weight',float(targets.map(lambda w:max(w.values())).mean()))]:
                                if key2 in row and pd.notna(row[key2]):checks.append(dict(study=study['id'],market=market,strategy=name,metric=key2,independent=v,saved=row[key2],absolute_error=abs(v-row[key2]),path=str(tradepath.relative_to(ROOT))))
                    break
    # Legacy fixed-sample metrics stay separate from PIT;no calendar mixing.
    for folder,name in [('20261003T061009525678Z_elastic','fixed'),('20261003T061009525678Z_elastic','adaptive'),('20261003T061449762921Z_lambdamart','lambdamart')]:
        base=ROOT/'artifacts/runs'/folder;d=pd.read_csv(base/(name+'_10bps_daily.csv'),index_col=0,parse_dates=True);saved=pd.read_csv(base/'metrics.csv',index_col=0).loc[name+'_10bps']
        for key,value in independent_metrics(d).items():
            if key in saved:checks.append(dict(study='LEGACY-FIXED',market='fixed_survivor_sample',strategy=name,metric=key,independent=value,saved=saved[key],absolute_error=abs(value-saved[key]),path=str((base/(name+'_10bps_daily.csv')).relative_to(ROOT))))
    base=ROOT/'artifacts/runs/20261003T061009525678Z_elastic';fits={r['model_id']:r for r in json.loads((base/'fits.json').read_text())};pred=pd.read_csv(base/'predictions.csv');en=[]
    for name in ['fixed','adaptive']:
        g=pred[pred.model.eq(name)]
        if name=='adaptive':g=g[g.model_id.ne('en_2018_initial')]
        g=g[g.decision.eq(g.decision.min())];rec=fits[g.model_id.iloc[0]];x=(g[rec['features']].to_numpy()-rec['scaler_mean'])/rec['scaler_scale'];value=x@np.asarray(rec['coef'])+rec['intercept'];error=float(abs(value-g.prediction).max());assert error<1e-12;en.append(dict(model=name,rows=len(g),model_id=rec['model_id'],maximum_error=error,max_label_end=rec['max_label_end'],cutoff=rec['cutoff']))
    pd.DataFrame(en).to_csv(OUT/'elastic_net_prediction_checks.csv',index=False)
    pd.DataFrame(checks).to_csv(OUT/'campaign_metric_checks.csv',index=False)
    pd.DataFrame(attributions).to_csv(OUT/'attribution_checks.csv',index=False)
    # First saved monthly ranker group,NDCG tie expectation computed independently.
    from .lambdamart_paths import metrics
    folder=ROOT/'artifacts/full_timeline/20261102T071827859828Z/ten_stopping';pred=pd.read_csv(folder/'predictions.csv.gz',parse_dates=['decision']);g=pred[pred.decision.eq(pred.decision.min())].dropna(subset=['target']);n=len(g);y=np.minimum(4,np.floor((rankdata(g.target,method='average')-1)*5/n));order=np.argsort(-g.prediction.to_numpy(),kind='stable');discount=1/np.log2(np.arange(2,12));dcg=0.;sorted_scores=g.prediction.to_numpy()[order]
    for score in np.unique(sorted_scores):
        allpos=np.where(sorted_scores==score)[0];positions=allpos[allpos<10]
        if len(positions):dcg+=np.mean(y[order[allpos]])*discount[positions].sum()
    ndcg=dcg/(np.sort(y)[::-1][:10]*discount).sum();actual=metrics(g).iloc[0]
    # metrics uses five grades for diagnostics independently of the frozen ten-grade training.
    rankic=np.corrcoef(rankdata(g.target),rankdata(g.prediction))[0,1]
    rankcheck=dict(rows=n,manual_five_grade_ndcg=float(ndcg),saved_helper_ndcg=float(actual.linear_ndcg10),rank_ic=float(rankic),helper_rank_ic=float(actual.rank_ic),grade_definition='Five diagnostic grades,even for a ten-grade training model')
    assert abs(ndcg-actual.linear_ndcg10)<1e-12 and abs(rankic-actual.rank_ic)<1e-12
    # Cohort-grade dependence demonstrated on same real observations;not a new experiment.
    subset=g.sort_values('ticker').iloc[:32];ys=np.minimum(4,np.floor((rankdata(subset.target)-1)*5/len(subset)));full=pd.Series(y,index=g.index).reindex(subset.index)
    rankcheck['same_stocks_changed_grade_in_first32_subcohort']=int((ys!=full).sum());rankcheck['subcohort_rule']='Alphabetical first32 for diagnostic mathematics only;not selected by returns'
    # All eligible source keys are members under independently evaluated half-open intervals.
    membership=[]
    for market in ['sp500','ndx']:
        it=pd.read_csv(ROOT/f'artifacts/lseg_runs/20261008T045750866811Z/{market}/observed_membership_intervals.csv',parse_dates=['join','leave'])
        path=ROOT/('artifacts/sp500_transfer/20261102T091258362359Z' if market=='sp500' else 'artifacts/full_timeline/20261102T071827859828Z')/'matched_base_schedule.json'
        bad=[];total=0
        for row in json.loads(path.read_text()):
            date=pd.Timestamp(row['decision']);members=set(it[it['join'].le(date)&(it.leave.isna()|it.leave.gt(date))].ric);total+=len(row['eligible']);bad+=list(set(row['eligible'])-members)
        membership.append(dict(market=market,candidate_decisions=total,nonmember_rows=len(bad),scope='Observed-key intervals,not independent vendor effective-date certification'));assert not bad
    # Raw SEC fact values behind a representative as-of annual-ratio calculation.
    data=ROOT/'data/financial_information/20261112T045125Z';annual=pd.read_csv(data/'annual_observations.csv.gz',parse_dates=['available','end']);facts=annual[annual.ric.eq('MSFT.OQ')].copy();date=pd.Timestamp('2026-09-30');eligible=facts[facts.available.le(date)&facts.end.le(date)]
    selected=eligible.sort_values(['end','field','priority','available','accn'],ascending=[True,True,False,True,True]).drop_duplicates(['end','field'],keep='last');end=selected.loc[~selected.field.isin(['assets','liabilities'])].end.max();same=selected[selected.end.eq(end)].set_index('field');raw=json.loads((data/'raw/CIK0000789019_facts.json').read_text());verified=[]
    chosen=list(same.itertuples());current=same.loc['revenue'];prior=selected[selected.field.eq('revenue')&(end-selected.end).dt.days.between(300,430)&selected.tag.eq(current.tag)&selected.namespace.eq(current.namespace)&selected.currency.eq(current.currency)].sort_values('end').iloc[-1];chosen.append(prior)
    for r in chosen:
        unit=raw['facts'][r.namespace][r.tag]['units'][r.currency];matches=[x for x in unit if x.get('accn')==r.accn and x.get('end')==str(r.end.date()) and float(x.get('val',np.nan))==r.value]
        assert matches;verified.append(dict(field=getattr(r,'Index',getattr(r,'field','prior')),tag=r.tag,accn=r.accn,end=str(r.end.date()),value=r.value,available=str(r.available.date()),raw_match=True))
    expected=dict(annual_revenue_growth=current.value/prior.value-1,annual_net_margin=same.loc['income'].value/current.value,annual_cfo_assets=same.loc['cfo'].value/same.loc['assets'].value,annual_leverage=same.loc['liabilities'].value/same.loc['assets'].value,annual_capex_assets=same.loc['capex'].value/same.loc['assets'].value)
    from .financial_features import asof
    actual,_=asof(facts,date);error=max(abs(expected[k]-actual[k]) for k in expected);assert error<1e-12
    pd.DataFrame(verified).to_csv(OUT/'sec_raw_fact_checks.csv',index=False)
    summary=dict(campaign_metric_checks=len(checks),maximum_metric_difference=max(r['absolute_error'] for r in checks),ranking=rankcheck,membership=membership,sec=dict(issuer='MSFT',decision=str(date.date()),raw_facts_verified=len(verified),ratio_checks=5,maximum_error=error,source_sha256=sha(data/'raw/CIK0000789019_facts.json'),limitation='Availability selected from saved accession metadata;not a full independent filing-text/timezone audit'))
    assert summary['maximum_metric_difference']<1e-8
    (OUT/'extended_checks.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))

if __name__=='__main__':run()
