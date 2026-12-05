from pathlib import Path
import json,pandas as pd
from lab.financial_data import ROOT,OUT,SAMPLE
from lab.phase2 import inputs
from lab.exit_replay import RUN
from lab.lambdamart_paths import sha,write
ident=pd.read_csv(ROOT/'dated_identity_decisions.csv');terms=json.loads(Path('data/processed/security_exit_terms.json').read_text());rows=[]
for m in ('sp500','ndx'):
 intervals=pd.read_csv(RUN/m/'observed_membership_intervals.csv')
 for r in ident.loc[ident.market.eq(m)].itertuples():
  episodes=intervals.loc[intervals.ric.eq(r.ric)]
  event=[x for x in terms if x.get('ric')==r.ric]
  meta=json.loads((ROOT/f'raw/CIK{int(r.cik):010d}_submissions.json').read_text())
  rows.append(dict(market=m,ric=r.ric,cik=r.cik,snapshot_name=r.snapshot_name,dated_sec_name=r.index_name,snapshot_date=r.snapshot_date,filing_date=r.index_date,accession=r.accession,acceptance=r.filing_acceptance,valid_from=r.valid_from,valid_to=r.valid_to,join_approved=r.feature_join_approved,status=r.status,source_url=r.document_url,source_sha256=r.document_sha256,security_evidence=r.security_evidence,review=r.identity_review,episodes=json.dumps(episodes.to_dict('records')),former_names_metadata=json.dumps(meta.get('formerNames',[])),current_metadata_not_historical_ticker_evidence=json.dumps(meta.get('tickers',[])),inherited_exit_terms=json.dumps(event),unresolved='Not a permanent-ID or complete effective-dated ticker/exchange/unit master; issuer facts only. Exit terms and financial joins are separate.'))
pd.DataFrame(rows).to_csv(OUT/'dated_identity_audit.csv',index=False)
files=[SAMPLE,RUN/'price_close_panel.csv.gz',Path('data/processed/security_exit_terms.json'),Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2/manifest.json'),Path('artifacts/sp500_transfer/20261102T091258362359Z/monthly_feature_panel.csv.gz'),Path('artifacts/momentum_anchor/20261101T100324115767Z/monthly_feature_panel.csv.gz'),Path('artifacts/objective_alignment/20261101T121544054497Z/fit_records.json')]
files += [RUN/m/'observed_membership_intervals.csv' for m in ('sp500','ndx')]
files += [p for p in ROOT.rglob('*') if p.is_file()]
write(OUT/'source_hashes.json',{str(p):sha(p) for p in files});print('SOURCE LINEAGE',len(files),'files',flush=True)
