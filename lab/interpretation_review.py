"""Independent arithmetic, frozen-input, cohort and uncertainty checks."""
from pathlib import Path
import json
import numpy as np,pandas as pd
from scipy.stats import rankdata
from .interpretation import OUT,read,coverage_and_age,RUN,DATA
from .lambdamart_paths import write,sha,seal

def correlation_interval(x,y,block=6):
    z=np.column_stack([x,y]);z=z[np.isfinite(z).all(axis=1)];n=len(z)
    if n<5 or min(np.ptp(z[:,0]),np.ptp(z[:,1]))==0:return dict(n=n,estimate=None,low=None,high=None)
    a=rankdata(z,axis=0);estimate=float(np.corrcoef(a.T)[0,1]);rng=np.random.default_rng(42);idx=np.empty((2000,n),int);idx[:,0]=rng.integers(0,n,2000)
    for j in range(1,n):idx[:,j]=np.where(rng.random(2000)<1/block,rng.integers(0,n,2000),(idx[:,j-1]+1)%n)
    xx=rankdata(z[:,0][idx],axis=1);yy=rankdata(z[:,1][idx],axis=1);xx-=xx.mean(axis=1)[:,None];yy-=yy.mean(axis=1)[:,None];den=np.sqrt((xx*xx).sum(axis=1)*(yy*yy).sum(axis=1));valid=den>0;b=(xx[valid]*yy[valid]).sum(axis=1)/den[valid]
    return dict(n=n,estimate=estimate,low=float(np.quantile(b,.025)),high=float(np.quantile(b,.975)))

def extended_coverage(root):
    from .interpretation import OLD_DATA,PARENT
    from .research import grade_targets
    sample=pd.read_csv(DATA/'registered_sample.csv');missing=[]
    for m in ('sp500','ndx'):
        interval=pd.read_csv(RUN/m/'observed_membership_intervals.csv');panel=pd.read_csv(DATA/f'{m}_panel.csv.gz')
        for ric in sample.loc[sample.market.eq(m),'ric']:
            if ric not in set(interval.ric) or ric not in set(panel.ticker):missing.append(dict(market=m,ric=ric,in_intervals=ric in set(interval.ric),stock_month_rows=int(panel.ticker.eq(ric).sum())))
    pd.DataFrame(missing).to_csv(root/'registered_coverage_failures.csv',index=False)
    a=pd.read_csv(OLD_DATA/'sp500_panel.csv.gz',parse_dates=['decision','label_end']);b=pd.read_csv(DATA/'sp500_panel.csv.gz',parse_dates=['decision','label_end']);records=json.loads((PARENT/'expanded/sp500/learning/lambdamart_A_price/fit_records.json').read_text());rows=[]
    for rec in records:
        if rec['kind']!='outer':continue
        cutoff=pd.Timestamp(rec['cutoff']);qq=[]
        for q in (a,b):
            z=q.loc[q.label_end.lt(cutoff)&q.target.notna()].copy();z['grade']=z.groupby('decision').target.transform(grade_targets);qq.append(z.set_index(['decision','ticker']))
        common=qq[0].index.intersection(qq[1].index);x=qq[0].loc[common];y=qq[1].loc[common];pd.testing.assert_series_equal(x.target,y.target);assert y.label_end.max()<cutoff;rows.append(dict(cutoff=rec['cutoff'],common_training_rows=len(common),changed=int(x.grade.ne(y.grade).sum()),changed_fraction=float(x.grade.ne(y.grade).mean()),max_training_label_end=str(y.label_end.max())))
    pd.DataFrame(rows).to_csv(root/'training_grade_changes.csv',index=False)
    q=pd.read_csv(root/'cohort_score_cells.csv');q=q.dropna(subset=['OO_selected_known_target_mean','OE_selected_known_target_mean','EE_selected_known_target_mean']);q.groupby('family').agg(months=('decision','size'),opportunity=('opportunity_effect','mean'),refit=('refit_effect_at_expanded_candidates','mean'),total=('total_difference','mean')).to_csv(root/'path_decomposition_triple.csv')


def review():
    root=Path(json.loads((OUT/'latest.json').read_text())['path']);sources=json.loads((root/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in sources.items());cells=read(root/'cohort_score_cells.csv');valid=cells.dropna(subset=['opportunity_effect','refit_effect_at_expanded_candidates','total_difference']);np.testing.assert_allclose(valid.opportunity_effect+valid.refit_effect_at_expanded_candidates,valid.total_difference,rtol=0,atol=1e-12)
    summary=[]
    for family,g in cells.groupby('family'):
        q=g.dropna(subset=['OO_selected_known_target_mean','OE_selected_known_target_mean','EO_selected_known_target_mean','EE_selected_known_target_mean']);summary.append(dict(family=family,total_months=len(g),complete_diagnostic_months=len(q),incomplete=len(g)-len(q),**{c:float(q[c].mean()) for c in ['opportunity_effect','refit_effect_at_expanded_candidates','refit_effect_at_common_candidates','total_difference','common_refit_top10_overlap','actual_cohort_top10_overlap','new_names_in_actual']}))
    pd.DataFrame(summary).to_csv(root/'paired_cohort_decomposition.csv',index=False)
    att=read(root/'security_attribution.csv');period=read(root/'period_attribution.csv');checks=[]
    for (cohort,name),g in att.groupby(['cohort','strategy']):
        from .interpretation import PARENT
        f=PARENT/('primary' if cohort=='original' else 'expanded')/'sp500/portfolios'/name/'10bps_daily.csv';d=pd.read_csv(f,index_col=0,parse_dates=True);expected=float(d.equity.iloc[-1]-1);p=period.loc[period.cohort.eq(cohort)&period.strategy.eq(name)];error=max(abs(g.wealth_contribution.sum()-expected),abs(p.wealth_profit.sum()-expected));assert error<1e-9;checks.append(dict(cohort=cohort,strategy=name,wealth_attribution_error=error))
    membership=read(root/'entry_cohorts.csv');membership['join']=pd.to_datetime(membership['join']);first=membership.groupby(['market','ric'])['join'].transform('min');membership['first_observed_join']=first;membership['first_entry_cohort']=np.where(first==membership.groupby('market')['join'].transform('min'),'FIRST_OBSERVED_SNAPSHOT',first.dt.year.astype(str));membership.to_csv(root/'entry_cohorts.csv',index=False)
    table=[]
    for market,g in membership.groupby('market'):
        end=pd.Timestamp('2026-08-31');interval=pd.read_csv(RUN/market/'observed_membership_intervals.csv',parse_dates=['join','leave']);live=set(interval.loc[interval['join'].le(end)&(interval.leave.isna()|interval.leave.gt(end)),'ric']);unique=g.drop_duplicates('ric')
        for cohort,z in unique.groupby('first_entry_cohort'):table.append(dict(market=market,cohort=cohort,distinct_rics=len(z),registered=int(z.registered.sum()),mapped=int(z.financial_join_approved.sum()),members_at_august2026=int(z.ric.isin(live).sum()),former_members_at_august2026=int((~z.ric.isin(live)).sum()),dead_ric_suffix=int(z.dead_ric.sum())))
    pd.DataFrame(table).to_csv(root/'entry_cohort_summary.csv',index=False)
    refresh=read(root/'annual_feature_refresh.csv');r=refresh.groupby('market')[['adjacent_observed_pairs','unchanged']].sum();r['unchanged_fraction']=r.unchanged/r.adjacent_observed_pairs;r.to_csv(root/'annual_carry_summary.csv');assert (refresh.unchanged<=refresh.adjacent_observed_pairs).all()
    updates=read(root/'refit_stability.csv');intervals=[]
    for (cohort,family),g in updates.groupby(['cohort','family']):
        for outcome in ('next_recommendation_overlap','net_return'):intervals.append(dict(cohort=cohort,family=family,outcome=outcome,block_mean=6,**correlation_interval(g.update_top10_overlap,g[outcome])))
    pd.DataFrame(intervals).to_csv(root/'refit_uncertainty.csv',index=False)
    # Verify the scope of the existing price audit without re-downloading or rewriting it.
    external=[]
    for folder in [Path('artifacts/price_verification/20261101T173925667047Z'),Path('artifacts/price_verification_actions/20261102T065210140354Z')]:
        manifest=json.loads((folder/'manifest.json').read_text());hashes=manifest.get('artifacts_sha256',{});assert hashes
        assert all(sha(folder/n)==h for n,h in hashes.items());external.append(dict(path=str(folder),hashes_verified=len(hashes)))
    extended_coverage(root)
    write(root/'verification.json',dict(frozen_inputs=len(sources),model_fits=0,cohort_diagnostic_rows=len(cells),complete_decomposition_rows=len(valid),wealth_checks=checks,existing_external_audit_hash_checks=external,scope='New saved-output arithmetic/inference diagnostics;not prospective or complete-return certification'))
    (root/'reviewer.py').write_bytes(Path(__file__).read_bytes());seal(root,'VERIFIED_EXPLORATORY_DIAGNOSTICS');print(json.loads((root/'verification.json').read_text()),flush=True)

if __name__=='__main__':review()
