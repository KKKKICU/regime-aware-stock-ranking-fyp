"""Dated incremental source cohort; preserves original sources and every failed record."""
from pathlib import Path
import json,hashlib,difflib,re,time,os,requests
import numpy as np,pandas as pd
from .financial_data import SECClient,ROOT as OLD,SAMPLE,index_table,filings,document_text
from .lambdamart_paths import sha,write
OUT=Path('reports/reliability_followup')
ROOT=Path(json.loads((OUT/'working.json').read_text())['source'])


def norm(x):
    stop={'ORD','COMMON','STOCK','INC','CORP','CORPORATION','PLC','LTD','LIMITED','CO','COMPANY','THE','CLASS','A','B','C','CL','ADR','SHS','REIT','SRS','COM','REPRESENTING','2','WHEN','ISSUED'}
    return ' '.join(w for w in re.findall('[A-Z0-9]+',str(x).upper().replace('-T','').replace('&',' AND ')) if w not in stop)

def register():
    old=pd.read_csv(SAMPLE);source=Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2/membership_snapshots.csv');snap=pd.read_csv(source);rows=[]
    for m in ('sp500','ndx'):
        g=snap.loc[snap.market.eq(m)&snap.date.eq('2015-12-31' if m=='sp500' else '2016-12-31')].copy()
        # Exact original Phase5 source-order RIC deduplication before hash selection.
        g=g.drop_duplicates('ric');g['sample_hash']=g.ric.map(lambda ric:hashlib.sha256(f'phase5-sec-v1|{m}|{ric}'.encode()).hexdigest());g=g.sort_values(['sample_hash','ric']);assert set(g.iloc[:32].ric)==set(old.loc[old.market.eq(m),'ric']);z=g.iloc[32:48].copy();z['source_position']=np.arange(33,49);rows.append(z)
    new=pd.concat(rows,ignore_index=True);new.to_csv(ROOT/'extension_sample.csv',index=False);pd.concat([old.assign(source_position=0,cohort='original'),new.assign(cohort='extension')],ignore_index=True).to_csv(ROOT/'registered_sample.csv',index=False)
    write(ROOT/'registration.json',dict(parent='9e5e571',registered=str(pd.Timestamp.now(tz='UTC')),plan_sha256=sha(OUT/'PLAN.md'),rule='positions33-48 in unchanged phase5-sec-v1 SHA256 order per first dated snapshot',original_sample_sha256=sha(SAMPLE),new_sample_sha256=sha(ROOT/'extension_sample.csv'),snapshot_sha256=sha(source),return_selection=False));print(new[['market','ric','name']].to_string(index=False),flush=True)

def evidence():
    c=SECClient(ROOT);records=[]
    for name,url in [('ea_nasdaq','https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2026-545'),('wba_nasdaq','https://classic.nasdaqtrader.com/TraderNews.aspx?id=ECA2025-463')]:
        p=ROOT/'raw'/(name+'.html')
        if not p.exists():
            time.sleep(1);r=requests.get(url,headers={'User-Agent':c.ua},timeout=30);p.write_bytes(r.content);records.append(dict(id=name,url=url,http_status=r.status_code,path=str(p),sha256=sha(p),retrieved=str(pd.Timestamp.now(tz='UTC'))));assert r.status_code==200
    c.get('https://www.sec.gov/Archives/edgar/data/1618921/000119312525190603/d87240d8k.htm','wba_closing_8k.html');write(ROOT/'nasdaq_sources.json',records)
    for name in ('ea_nasdaq','wba_nasdaq','wba_closing_8k'):
        _,text,_=document_text(ROOT/'raw'/(name+'.html'));(ROOT/(name+'_text.txt')).write_text(text)
    print('CORPORATE SOURCES ARCHIVED',flush=True)

def candidates():
    # Reuse original bytes, not refreshed current metadata or a revised historical index.
    reused={}
    for p in (OLD/'raw').iterdir():
        target=ROOT/'raw'/p.name
        if not target.exists():os.link(p,target)
        reused[str(p)]=sha(p)
    write(ROOT/'reused_source_hashes.json',reused)
    sample=pd.read_csv(ROOT/'extension_sample.csv');indices={m:index_table(OLD/'raw'/f) for m,f in [('sp500','index_2015Q4.response'),('ndx','historical_index.response')]};rows=[]
    for r in sample.itertuples():
        q=indices[r.market];names=q.drop_duplicates('CIK');proposals=[]
        for x in names.itertuples(index=False,name=None):
            cik,name,form,date,path=x;n=norm(r.name);v=norm(name);score=max(len(set(n.split())&set(v.split()))/max(1,len(set(n.split())|set(v.split()))),difflib.SequenceMatcher(None,n,v).ratio())
            if score>=.55:proposals.append((score,str(cik),name))
        for rank,(score,cik,name) in enumerate(sorted(proposals,reverse=True)[:3]):
            z=q.loc[q.CIK.eq(cik)];pref=z.loc[z['Form Type'].isin(['10-K','10-Q','20-F','40-F'])];one=(pref if len(pref) else z).sort_values('Date Filed').iloc[-1];rows.append(dict(market=r.market,ric=r.ric,snapshot_name=r.name,snapshot_date=r.date,candidate_rank=rank,score=score,cik=int(cik),historical_name=name,evidence_form=one['Form Type'],evidence_date=one['Date Filed'],evidence_path=one['Filename']))
    pd.DataFrame(rows).to_csv(ROOT/'identity_candidates.csv',index=False);print(pd.DataFrame(rows).query('candidate_rank==0')[['market','ric','snapshot_name','historical_name','cik','score']].to_string(index=False),flush=True)

def acquire():
    sample=pd.read_csv(ROOT/'identity_candidates.csv');chosen=sample.loc[sample.candidate_rank.eq(0)];c=SECClient(ROOT)
    for r in chosen.itertuples():
        cik=int(r.cik);stem=f'CIK{cik:010d}';local=ROOT/'raw'/(stem+'_submissions.json');d=json.loads(local.read_text()) if local.exists() else c.json(f'https://data.sec.gov/submissions/{stem}.json',stem+'_submissions.json')
        if not (ROOT/'raw'/(stem+'_facts.json')).exists():c.json(f'https://data.sec.gov/api/xbrl/companyfacts/{stem}.json',stem+'_facts.json')
        if not d:print('BLOCKED',r.ric,flush=True);continue
        needed=[f for f in d.get('filings',{}).get('files',[]) if f['filingTo']>='2011-01-01' and f['filingFrom']<='2026-10-01'];assert len(needed)<=6
        for f in needed:
            assert re.fullmatch(r'CIK\d{10}-submissions-\d+\.json',f['name'])
            if not (ROOT/'raw'/f['name']).exists():c.get('https://data.sec.gov/submissions/'+f['name'],f['name'])
        h=filings(ROOT,cik);acc=Path(r.evidence_path).stem;z=h.loc[h.accessionNumber.eq(acc)];url=f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace("-","")}/{z.iloc[0].primaryDocument}' if len(z) and z.iloc[0].primaryDocument else 'https://www.sec.gov/Archives/'+r.evidence_path;c.get(url,stem+'_extension_identity.response');print('ACQUIRED',r.ric,cik,len(h),flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('command',choices=['register','evidence','candidates','acquire']);a=p.parse_args();globals()[a.command]()
