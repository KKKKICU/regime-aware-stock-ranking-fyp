"""Independent Phase6 dependency, temporal join and unchanged-row verification."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from .identity_dataset import OUT,SNAP,RUN,SOURCE,PARENT
from .phase2 import inputs
from .historical_identity import active_members,issuer_at,label_within_security
from .financial_features import FEATURES
from .lambdamart_paths import sha,write


def read(path):
    q=pd.read_csv(path,float_precision='round_trip')
    for c in ('decision','execution','label_end','join','leave','max_available'):
        if c in q:q[c]=pd.to_datetime(q[c])
    return q


def review():
    root=Path(json.loads((OUT/'latest.json').read_text())['dataset']);manifest=json.loads((root/'manifest.json').read_text())
    for p,h in json.loads((root/'source_hashes.json').read_text()).items():assert sha(p)==h,p
    for p,h in manifest['artifacts_sha256'].items():assert sha(root/p)==h,p
    prior=json.loads((PARENT/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in prior.items())
    imported=json.loads((SNAP/'manifest.json').read_text())
    for p,h in imported['processed_sha256'].items():assert sha(SNAP/p)==h,p
    for p,h in imported['raw_sha256'].items():assert sha(SNAP/'raw'/p)==h,p
    ss=read(SNAP/'membership_snapshots.csv');mapped=read(root/'source_identity_map.csv');assert len(mapped)==len(ss)
    pd.testing.assert_frame_equal(mapped[ss.columns],ss,check_exact=True)
    assert not mapped.source_record_id.duplicated().any()
    reg=read(root/'cohort_old_to_new.csv');original=read(SOURCE/'registered_sample.csv')
    pd.testing.assert_frame_equal(reg[original.columns],original,check_exact=True)
    assert len(reg)==96 and not reg.duplicated(['market','source_record_id']).any()
    assoc=read(root/'issuer_associations.csv');rows=[];financial=[];gatechecks=[];coverage=[];memberchecks=0;featurechecks=0;maxdifference=0.
    proof=read(root/'financial_join_evidence.csv.gz')
    assert proof.max_available.dropna().le(proof.loc[proof.max_available.notna(),'decision']).all()
    for market in ('sp500','ndx'):
        member=read(root/f'{market}_observed_membership.csv');previous=read(RUN/market/'observed_membership_intervals.csv')
        pd.testing.assert_frame_equal(member.sort_values(['ric','join']).reset_index(drop=True),previous.sort_values(['ric','join']).reset_index(drop=True),check_exact=True)
        for day,g in mapped.loc[mapped.market.eq(market)].groupby('date'):
            assert set(g.proposed_key)==active_members(member,day);memberchecks+=1
        full,base,_=inputs(market);a=assoc.loc[assoc.market.eq(market)].set_index('historical_key');qreg=reg.loc[reg.market.eq(market)]
        for scope in ('original','combined'):
            for layer in ('raw','proposed','admitted'):
                q=read(root/f'{market}_{scope}_{layer}_price_panel.csv.gz')
                assert not q.duplicated(['decision','ticker']).any()
                expected=full.set_index(['decision','ticker']).loc[pd.MultiIndex.from_frame(q[['decision','ticker']])].reset_index()
                pd.testing.assert_frame_equal(q[full.columns].reset_index(drop=True),expected[full.columns].reset_index(drop=True),check_exact=True);featurechecks+=len(q)
                if layer!='raw':
                    for day,g in q.groupby('decision'):assert set(g.ticker)<=active_members(member,day)
                # Original raw view must reproduce the prior financial cohort's price rows.
                if layer=='raw':
                    old=read((Path('data/financial_information/20261112T045125Z') if scope=='original' else SOURCE)/f'{market}_panel.csv.gz')
                    pd.testing.assert_frame_equal(q[full.columns].reset_index(drop=True),old[full.columns].reset_index(drop=True),check_exact=True)
        q=read(root/f'{market}_combined_admitted_financial_panel.csv.gz');old=read(SOURCE/f'{market}_panel.csv.gz')
        common=q.merge(old[['decision','ticker']+FEATURES],on=['decision','ticker'],suffixes=('_new','_old'),validate='one_to_one')
        for f in FEATURES:
            error=np.abs(common[f+'_new']-common[f+'_old']);assert common[f+'_new'].isna().equals(common[f+'_old'].isna()),f
            if len(error.dropna()):maxdifference=max(maxdifference,float(error.max()))
            np.testing.assert_allclose(common[f+'_new'],common[f+'_old'],atol=1e-12,rtol=1e-12,equal_nan=True)
        for r in q.itertuples():
            metadata=a.loc[r.ticker].to_dict();metadata['valid_to']='' if pd.isna(metadata['valid_to']) else metadata['valid_to'];cik=issuer_at(metadata,r.decision)
            assert bool(r.issuer_join_approved)==(cik is not None)
            if cik is None:assert pd.isna([getattr(r,f) for f in FEATURES]).all()
            if r.ticker=='JCI.N^I16':assert r.decision<pd.Timestamp('2016-09-06') and cik==53669
            if r.ticker=='LILAK.OQ^A18':assert cik is None and r.decision<pd.Timestamp('2018-01-02')
        financial.append(dict(market=market,rows=len(q),approved_at_decision=int(q.issuer_join_approved.sum()),any_financial=int(q[FEATURES].notna().any(axis=1).sum()),common_old_rows=len(common)))
        for r in qreg.itertuples():
            raw=full.loc[full.ticker.eq(r.ric)];new=full.loc[full.ticker.eq(r.proposed_key)]
            rows.append(dict(market=market,source_record_id=r.source_record_id,raw_ric=r.ric,snapshot_name=r.name,snapshot_date=r.date,historical_key=r.proposed_key,status=r.status,admitted=bool(r.admitted),raw_feature_rows=len(raw),proposed_feature_rows=len(new),raw_recent_rows=int(raw.decision.between('2023-10-31','2026-08-31').sum()),proposed_recent_rows=int(new.decision.between('2023-10-31','2026-08-31').sum()),any_financial_rows=int(q.loc[q.ticker.eq(r.proposed_key),FEATURES].notna().any(axis=1).sum())))
        dates=pd.DatetimeIndex([r['decision'] for r in base[:-1]]);extra=qreg.loc[qreg.cohort.eq('extension')];extraassoc=assoc.loc[assoc.market.eq(market)&assoc.source_record_id.isin(extra.source_record_id)]
        z=q.loc[q.ticker.isin(set(extra.proposed_key))].copy();z['any']=z[FEATURES].notna().any(axis=1);z['three']=z[FEATURES].notna().sum(axis=1).ge(3)
        test=z.loc[z.decision.isin(dates)];monthly=test.groupby('decision').size().reindex(dates,fill_value=0);combined=q.loc[q.decision.isin(dates)].groupby('decision').size().reindex(dates,fill_value=0)
        annual=test.groupby(test.decision.dt.year).agg(candidates=('ticker','size'),any=('any','sum'),three=('three','sum'))
        anymin=float((annual['any']/annual.candidates).min());threemin=float((annual.three/annual.candidates).min());dead=extraassoc.historical_key.str.contains('\\^');deadapproved=int(extraassoc.loc[dead,'approved'].sum());deadtotal=int(dead.sum())
        previous=int(z.loc[z.decision.lt(dates.min())&z['any']].decision.nunique());approved=int(extraassoc.approved.sum())
        flags=dict(approved_at_least12=approved>=12,half_dead_approved=deadapproved>=int(np.ceil(deadtotal/2)),new_candidates_at_least8=int(monthly.min())>=8,combined_at_least15=int(combined.min())>=15,prior_financial_months_at_least60=previous>=60,annual_any_at_least60pct=anymin>=.6,annual_three_at_least40pct=threemin>=.4)
        gatechecks.append(dict(market=market,new_approved=approved,new_dead=deadtotal,new_dead_approved=deadapproved,minimum_new=int(monthly.min()),minimum_combined=int(combined.min()),prior_financial_months=previous,minimum_year_any=anymin,minimum_year_three=threemin,**flags,coverage_gate='PASS_CONDITIONAL' if all(flags.values()) else 'BLOCKED',ml_gate='BLOCKED_SOURCE_IDENTITY_ACCOUNTING_LIMITATIONS'))
    save=pd.DataFrame(rows);save.to_csv(OUT/'before_after_registered_rows.csv',index=False)
    pd.DataFrame(gatechecks).to_csv(OUT/'reconciled_coverage_gates.csv',index=False)
    result=dict(dataset=str(root),old_input_hashes_verified=len(prior),vendor_workbook_hashes_verified=7,source_registration_rows_preserved=len(reg),mapped_source_rows=len(mapped),snapshots_reconciled=memberchecks,exact_feature_row_checks=featurechecks,max_common_financial_feature_difference=maxdifference,financial_coverage=financial,new_fits=0,new_backtests=0,prior_artifacts_modified=False,limitation='Mechanical and dated-source validation; not permanent-ID/share-unit/complete economic accounting certification.')
    write(OUT/'verification.json',result);print(json.dumps(result,indent=2),flush=True);return result

if __name__=='__main__':review()
