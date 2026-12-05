"""Incremental cohort audit and unchanged annual features; failures stay eligible."""
from pathlib import Path
import json,re,time
import numpy as np,pandas as pd
from .followup_data import ROOT,OUT,OLD
from .financial_data import document_text,filings
from .financial_features import observations,asof,FEATURES
from .phase2 import inputs
from .lambdamart_paths import sha,write

REJECT={'JCI.N':'UNRESOLVED_SAME_RIC_TWO_ISSUERS:dated LSEG snapshot contains Johnson Controls and Tyco under JCI.N;current/predecessor CIK continuity not established.',
'DIS.N':'DATED_INITIAL_ISSUER_ONLY:2015 Walt Disney CIK1001039 now TWDC Enterprises18;later parent reorganisation/CIK chain not established for full study. Preserve proposed association but no full-history ratio join.',
'LILAK.OQ':'TRACKING_STOCK_AND_SPINOFF:dated Liberty Global LiLAC classC is a tracking group;whole-issuer facts do not isolate the tracked business or establish later standalone issuer lineage.',
'QVCGA.OQ^D26':'TRACKING_STOCK:dated Liberty Interactive filing separately tracks QVC Group and Liberty Ventures;whole-issuer ratios not accepted as tracked-stock financials without dated segment/transition evidence.',
'LVNTA.OQ^C18':'TRACKING_STOCK:Liberty Ventures SeriesA within Liberty Interactive,not Live Ventures;whole-issuer financials do not isolate tracking claims.'}
NOTES={'UHS.N':'Dated classA/B/C/D common shares;LSEG explicitly ClassB.', 'DISCK.OQ^D22':'Dated Discovery SeriesA/B/C;LSEG explicitly SeriesC;shares issuer financials with SeriesA without fusing prices.', 'UAA.N':'2015 Under Armour ClassA/B evidence;vendor UAA backlabel is not a2015 ticker claim.', 'WMT.OQ':'Dated Wal-Mart common stock;vendor current exchange suffix not back-projected.', 'ADT.N^E16':'Old ADT Corporation1546640,not current ADT Inc.', 'MOS.N':'Common stock and A/B disclosed;LSEG ordinary common;issuer ratios only.'}

def approve():
    q=pd.read_csv(ROOT/'identity_candidates.csv');sample=pd.read_csv(ROOT/'extension_sample.csv');ex={r['ric']:r for r in json.loads((ROOT/'extension_review_extracts.json').read_text())};downloads=json.loads((ROOT/'downloads.json').read_text());urls={r['path']:r['url'] for r in downloads if r.get('http_status')==200};rows=[]
    for r in sample.itertuples():
        z=q.loc[q.ric.eq(r.ric)&q.candidate_rank.eq(0)]
        row=dict(market=r.market,ric=r.ric,snapshot_name=r.name,snapshot_date=r.date,cik=np.nan,feature_join_approved=False,status='UNRESOLVED',valid_from=r.date,valid_to='',identity_review='No defensible candidate')
        if len(z):
            c=z.iloc[0];cik=int(c.cik);path=ROOT/f'raw/CIK{cik:010d}_extension_identity.response';acc=Path(c.evidence_path).stem;history=filings(ROOT,cik);match=history.loc[history.accessionNumber.eq(acc)&history.filingDate.eq(c.evidence_date)]
            row.update(cik=cik,index_name=c.historical_name,index_date=c.evidence_date,index_form=c.evidence_form,index_path=c.evidence_path,accession=acc,metadata_linked=bool(len(match)),document_path=str(path),document_sha256=sha(path),document_url=urls.get(str(path),''),filing_acceptance=match.iloc[0].acceptanceDateTime if len(match) else '',security_evidence=ex[r.ric]['share'],valid_from=max(pd.Timestamp(r.date),pd.Timestamp(c.evidence_date)).strftime('%Y-%m-%d'))
            assert ex[r.ric]['share'] and len(match) and row['document_url'],r.ric
            row.update(feature_join_approved=r.ric not in REJECT,status='DATED_ISSUER_AND_SECURITY' if r.ric not in REJECT else 'UNRESOLVED_FINANCIAL_JOIN',identity_review=REJECT.get(r.ric,NOTES.get(r.ric,'Manually reviewed dated SEC registrant/common-equity evidence matches LSEG snapshot;issuer-level annual ratios only.')))
        rows.append(row)
    new=pd.DataFrame(rows);new.to_csv(ROOT/'extension_identity_decisions.csv',index=False);old=pd.read_csv(OLD/'dated_identity_decisions.csv');ident=pd.concat([old,new],ignore_index=True);assert len(ident)==96 and not ident.duplicated(['market','ric']).any();ident.to_csv(ROOT/'dated_identity_decisions.csv',index=False);print(new.groupby(['market','feature_join_approved']).size().to_string(),flush=True)

def build(root=ROOT):
    root=Path(root)
    start=time.perf_counter();ident=pd.read_csv(root/'dated_identity_decisions.csv');sample=pd.read_csv(root/'registered_sample.csv');extra=pd.read_csv(root/'extension_sample.csv');cache={};facts={};issues=[];observed=[]
    for r in ident.loc[ident.feature_join_approved].itertuples():
        currency='CNY' if r.ric in ('JD.OQ','BIDU.OQ') else 'USD';key=(int(r.cik),currency)
        if key not in cache:cache[key]=observations(root,*key)
        q,bad=cache[key];issues+=bad
        if len(q):facts[r.market,r.ric]=q;observed.append(q.assign(market=r.market,ric=r.ric))
    pd.concat(observed,ignore_index=True).to_csv(root/'annual_observations.csv.gz',index=False,compression={'method':'gzip','mtime':0});maps=ident.set_index(['market','ric']);evidence=[];coverage=[];gates=[];panels={}
    for market in ('sp500','ndx'):
        original,base,_=inputs(market);table=original.loc[original.ticker.isin(sample.loc[sample.market.eq(market),'ric'])].copy();values=[]
        for row in table.itertuples():
            key=(market,row.ticker);v={f:np.nan for f in FEATURES};proof={}
            until=maps.at[key,'valid_to']
            if key in facts and row.decision>=pd.Timestamp(maps.at[key,'valid_from']) and (pd.isna(until) or row.decision<pd.Timestamp(until)):v,proof=asof(facts[key],row.decision)
            values.append(dict(decision=row.decision,ticker=row.ticker,**v));evidence.append(dict(market=market,ric=row.ticker,decision=row.decision,**proof))
        panel=table.merge(pd.DataFrame(values),on=['decision','ticker'],validate='one_to_one');pd.testing.assert_frame_equal(panel[table.columns].reset_index(drop=True),table.reset_index(drop=True),check_exact=True);panels[market]=panel;panel.to_csv(root/f'{market}_panel.csv.gz',index=False,compression={'method':'gzip','mtime':0})
        newnames=set(extra.loc[extra.market.eq(market),'ric'])
        for scope,names in [('combined',set(panel.ticker)),('extension',newnames)]:
            for date,g in panel.loc[panel.ticker.isin(names)].groupby('decision'):
                coverage.append(dict(market=market,scope=scope,decision=date,candidates=len(g),any_financial=int(g[FEATURES].notna().any(axis=1).sum()),three_financial=int(g[FEATURES].notna().sum(axis=1).ge(3).sum()),**{f:int(g[f].notna().sum()) for f in FEATURES}))
    cov=pd.DataFrame(coverage);cov.to_csv(root/'feature_coverage.csv',index=False)
    for market in ('sp500','ndx'):
        z=ident.loc[ident.market.eq(market)&ident.ric.isin(set(extra.loc[extra.market.eq(market),'ric']))];q=cov.loc[cov.market.eq(market)&cov.scope.eq('extension')];test=q.loc[q.decision.between('2023-10-31','2026-08-31')];annual=test.groupby(test.decision.dt.year)[['candidates','any_financial','three_financial']].sum();anymin=float((annual.any_financial/annual.candidates).min());threemin=float((annual.three_financial/annual.candidates).min());dead=z.ric.str.contains('\\^');prior=q.loc[q.decision.lt('2023-10-31')&q.any_financial.gt(0)].decision.nunique();combined=cov.loc[cov.market.eq(market)&cov.scope.eq('combined')&cov.decision.between('2023-10-31','2026-08-31')]
        passed=z.feature_join_approved.sum()>=12 and z.loc[dead,'feature_join_approved'].sum()>=np.ceil(dead.sum()/2) and test.candidates.min()>=8 and prior>=60 and anymin>=.6 and threemin>=.4 and combined.candidates.min()>=15
        gates.append(dict(market=market,status='PASS_COHORT_CONDITIONAL' if passed else 'BLOCKED_EXTENSION_GATE',new_registered=len(z),new_approved=int(z.feature_join_approved.sum()),new_dead=int(dead.sum()),new_dead_approved=int(z.loc[dead,'feature_join_approved'].sum()),minimum_new_candidates=int(test.candidates.min()),minimum_combined_candidates=int(combined.candidates.min()),earlier_financial_months=int(prior),minimum_year_any=anymin,minimum_year_three=threemin))
    pd.DataFrame(evidence).to_csv(root/'feature_evidence.csv.gz',index=False,compression={'method':'gzip','mtime':0});write(root/'feature_issues.json',issues);write(root/'coverage_gate.json',gates);write(root/'processing_resources.json',dict(seconds=time.perf_counter()-start,approved_market_securities=int(ident.feature_join_approved.sum()),distinct_fact_issuers=len(cache),annual_observations=sum(len(x) for x in observed),source_duplicates_retained_as_market_specific=True));print(gates,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('command',choices=['approve','build']);a=p.parse_args();globals()[a.command]()
