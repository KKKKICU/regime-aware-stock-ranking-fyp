"""Policy-compliant SEC intake and dated identity evidence; no model selection."""
from pathlib import Path
from io import StringIO
import os,subprocess,re,json,time,hashlib
import requests
import numpy as np,pandas as pd
from bs4 import BeautifulSoup
from .lambdamart_paths import sha,write

ROOT=Path('data/financial_information/20261112T045125Z')
SAMPLE=Path('data/phase5_sec/20261111T094206482254Z/registered_sample.csv')
OUT=Path('reports/financial_information')

class SECClient:
    def __init__(self,root):
        self.root=Path(root);self.records=json.loads((self.root/'downloads.json').read_text()) if (self.root/'downloads.json').exists() else []
        declared=os.environ.get('SEC_USER_AGENT')
        declared_emails=re.findall(r'[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+',declared or '')
        contact=os.environ.get('SEC_CONTACT_EMAIL') or (declared_emails[0] if declared_emails else subprocess.check_output(['git','config','user.email'],text=True).strip())
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',contact) or any(x in contact.lower() for x in ['example','noreply','localhost','codex','openai']):raise ValueError('Configure a genuine SEC contact;do not invent one')
        self.ua=declared or f'stock_relationship_lab academic research {contact}'
        if contact not in self.ua:raise ValueError('Declared SEC User-Agent must include the configured genuine contact')
        self.blocked=set();self.last=0.
    def get(self,url,name):
        host=__import__('urllib.parse',fromlist=['urlparse']).urlparse(url).netloc
        if host not in ('www.sec.gov','data.sec.gov'):raise ValueError('Unapproved SEC source host')
        path=self.root/'raw'/Path(name).name
        if path.exists():
            previous=[r for r in self.records if r.get('path')==str(path)]
            if previous and previous[-1].get('http_status')==200:
                if sha(path)!=previous[-1]['sha256']:raise ValueError('Cached SEC response hash mismatch')
                return path.read_bytes()
            return None
        if host in self.blocked:return None
        time.sleep(max(0.,1-(time.monotonic()-self.last)));row=dict(url=url,path=str(path),retrieved=str(pd.Timestamp.now(tz='UTC')),declared_contact='configured project contact;value redacted')
        try:
            r=requests.get(url,headers={'User-Agent':self.ua,'Accept-Encoding':'gzip, deflate'},timeout=30);self.last=time.monotonic();path.write_bytes(r.content)
            row.update(http_status=r.status_code,bytes=len(r.content),sha256=sha(path),content_type=r.headers.get('Content-Type'),final_url=r.url)
            if r.status_code in (403,429):self.blocked.add(host)
            value=r.content if r.status_code==200 else None
        except requests.RequestException as e:row['error']=repr(e);value=None;self.last=time.monotonic()
        self.records.append(row);write(self.root/'downloads.json',self.records);return value
    def json(self,url,name):
        value=self.get(url,name)
        if value is None:return None
        try:return json.loads(value)
        except ValueError:return None

def index_table(path):
    text=Path(path).read_text(errors='replace');start=text.index('CIK|Company Name|Form Type|Date Filed|Filename')
    q=pd.read_csv(StringIO(text[start:]),sep='|',skiprows=[1],dtype={'CIK':str})
    return q.loc[q['Form Type'].isin(['10-K','10-Q','20-F','40-F','6-K','8-K'])].copy()

def filings(root,cik):
    raw=Path(root)/'raw';stem=f'CIK{int(cik):010d}';path=raw/(stem+'_submissions.json')
    if not path.exists():return pd.DataFrame()
    try:d=json.loads(path.read_text())
    except ValueError:return pd.DataFrame()
    if 'filings' not in d:return pd.DataFrame()
    objects=[d['filings']['recent']]
    for f in d['filings'].get('files',[]):
        path=raw/f['name']
        if path.exists():
            try:objects.append(json.loads(path.read_text()))
            except ValueError:pass
    rows=[]
    for obj in objects:
        for i,acc in enumerate(obj.get('accessionNumber',[])):
            rows.append({k:obj[k][i] if k in obj and len(obj[k])>i else '' for k in ['accessionNumber','filingDate','reportDate','acceptanceDateTime','form','primaryDocument']})
    q=pd.DataFrame(rows)
    if len(q):q=q.drop_duplicates('accessionNumber').sort_values('filingDate')
    return q

def acquire(root=ROOT):
    root=Path(root);client=SECClient(root);candidates=pd.read_csv(root/'identity_candidates.csv',dtype={'cik':str});chosen=candidates.loc[candidates.candidate_rank.eq(0)]
    write(root/'intake_registration.json',dict(parent='1e6fcc0',plan_sha256=sha(OUT/'IDENTITY_PLAN.md'),sample_sha256=sha(SAMPLE),candidate_sha256=sha(root/'identity_candidates.csv'),source_sha256=sha(__file__)))
    (root/'intake_source.py').write_bytes(Path(__file__).read_bytes())
    for row in chosen.itertuples():
        cik=int(row.cik);stem=f'CIK{cik:010d}'
        d=client.json(f'https://data.sec.gov/submissions/{stem}.json',stem+'_submissions.json')
        client.json(f'https://data.sec.gov/api/xbrl/companyfacts/{stem}.json',stem+'_facts.json')
        if not d:print('NO_SUBMISSIONS',row.ric,flush=True);continue
        needed=[f for f in d.get('filings',{}).get('files',[]) if f['filingTo']>='2011-01-01' and f['filingFrom']<='2026-10-01']
        if len(needed)>6:needed=needed[:6]
        for f in needed:
            if not re.fullmatch(r'CIK\d{10}-submissions-\d+\.json',f['name']):raise ValueError('Unexpected metadata filename')
            client.json('https://data.sec.gov/submissions/'+f['name'],f['name'])
        history=filings(root,cik);acc=Path(row.evidence_path).stem;match=history.loc[history.accessionNumber.eq(acc)] if len(history) else pd.DataFrame()
        if len(match) and match.iloc[0].primaryDocument:
            doc=match.iloc[0].primaryDocument
            url=f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace("-","")}/{doc}'
        else:url='https://www.sec.gov/Archives/'+row.evidence_path
        client.get(url,f'{stem}_identity_filing.response')
        print('ACQUIRED',row.ric,cik,'history',len(history),'archives',len(needed),flush=True)
    return root

def document_text(path):
    raw=Path(path).read_text(errors='replace');soup=BeautifulSoup(raw,'html.parser');text=soup.get_text(' ',strip=True)
    # Inline values are useful evidence; they are not projected to earlier filings.
    symbols=[]
    for tag in soup.find_all(attrs={'name':re.compile(r'(^|:)TradingSymbol$',re.I)}):symbols.append(tag.get_text(' ',strip=True))
    return raw,text,sorted(set(symbols))

def audit_identities(root=ROOT):
    root=Path(root);sample=pd.read_csv(SAMPLE);candidates=pd.read_csv(root/'identity_candidates.csv',dtype={'cik':str});records=[];snippets=[]
    for row in sample.itertuples():
        c=candidates.loc[candidates.ric.eq(row.ric)&candidates.market.eq(row.market)&candidates.candidate_rank.eq(0)]
        result=dict(market=row.market,ric=row.ric,snapshot_name=row.name,snapshot_date=row.date,status='UNRESOLVED',reason='no historical candidate',cik=None)
        if c.empty:records.append(result);continue
        c=c.iloc[0];cik=int(c.cik);stem=f'CIK{cik:010d}';path=root/'raw'/(stem+'_identity_filing.response');history=filings(root,cik)
        result.update(cik=cik,index_name=c.historical_name,index_date=c.evidence_date,index_form=c.evidence_form,index_path=c.evidence_path,index_source='index_2015Q4.response' if row.market=='sp500' else 'historical_index.response')
        if not path.exists():result['reason']='identity document unavailable';records.append(result);continue
        raw,text,symbols=document_text(path);acc=Path(c.evidence_path).stem;filing=history.loc[history.accessionNumber.eq(acc)] if len(history) else pd.DataFrame()
        date=pd.Timestamp(c.evidence_date);proven_cik=bool(re.search(r'CENTRAL INDEX KEY\s*:\s*0*'+str(cik)+r'\b',raw,re.I))
        # HTML primary documents do not always contain CIK; accession-linked official directory and metadata establish it.
        official_linked=bool(len(filing) and filing.iloc[0].filingDate==c.evidence_date)
        result.update(document_sha256=sha(path),document_path=str(path),accession=acc,metadata_linked=official_linked,sgml_cik_verified=proven_cik,inline_symbols=';'.join(symbols),filing_acceptance=filing.iloc[0].acceptanceDateTime if len(filing) else '',valid_from=max(pd.Timestamp(row.date),date).strftime('%Y-%m-%d'))
        result['status']='DATED_ISSUER_DOCUMENT_AVAILABLE' if official_linked or proven_cik else 'UNRESOLVED'
        result['reason']='requires historical security/class review;not approved fromcurrent ticker'
        # Cover page is where registered securities and trading identifiers are ordinarily disclosed.
        header=text[:24000];snippets.append(dict(ric=row.ric,cik=cik,date=c.evidence_date,accession=acc,cover_text=header,document_path=str(path)))
        result['cover_trading_heading']=bool(re.search(r'trading symbol|trading market|ticker symbol|symbol|securities registered',header,re.I))
        result['ric_root_in_cover']=bool(re.search(r'\b'+re.escape(row.ric.split('.')[0])+r'\b',header,re.I))
        records.append(result)
    pd.DataFrame(records).to_csv(root/'identity_audit_draft.csv',index=False);write(root/'identity_cover_evidence.json',snippets)
    print(pd.DataFrame(records)[['ric','cik','status','cover_trading_heading','ric_root_in_cover']].to_string(index=False),flush=True);return records

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('command',choices=['acquire','audit']);p.add_argument('root',nargs='?',type=Path,default=ROOT);a=p.parse_args()
    acquire(a.root) if a.command=='acquire' else audit_identities(a.root)
