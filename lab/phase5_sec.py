"""Bounded SEC annual facts with accession/publication provenance; partial coverage only."""
from pathlib import Path
import argparse,gzip,hashlib,json,re,time
import numpy as np
import pandas as pd
import requests
from .data import sessions
from .lambdamart_paths import write,sha

OUT=Path('reports/phase5');SNAP=Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2')
TAGS={'revenue':['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet'],
      'income':['NetIncomeLoss'],'cfo':['NetCashProvidedByUsedInOperatingActivities'],
      'assets':['Assets'],'liabilities':['Liabilities']}
FEATURES=['annual_revenue_growth','annual_net_margin','annual_cfo_assets','annual_leverage']

def normalized_name(name):
    drop={'ORD','COMMON','STOCK','INC','CORP','CORPORATION','PLC','LTD','LIMITED','CO','COMPANY','THE','CLASS','A','B','C','CL','ADR','SHS','GROUP','HOLDINGS','HOLDING','NEW'}
    return set(re.findall('[A-Z0-9]+',str(name).upper()))-drop

def name_match(a,b):
    x,y=normalized_name(a),normalized_name(b)
    return bool(x and y and len(x&y)/max(len(x),len(y))>=.8)

def fetch(url,path,records):
    path=Path(path)
    if path.exists():raise ValueError('refuse acquisition overwrite '+str(path))
    record=dict(url=url,path=str(path),retrieved=str(pd.Timestamp.now(tz='UTC')))
    try:
        r=requests.get(url,headers={'User-Agent':'stock_relationship_lab academic research feasibility audit','Accept':'application/json'},timeout=20)
        path.write_bytes(r.content);record.update(http_status=r.status_code,bytes=len(r.content),sha256=sha(path))
        result=r.json() if r.ok else None
    except (requests.RequestException,ValueError) as exc:record['error']=repr(exc);result=None
    records.append(record);write(path.parent.parent/'downloads.partial.json',records);time.sleep(.5)
    return result

def select_sample():
    frame=pd.read_csv(SNAP/'membership_snapshots.csv');rows=[]
    for market in ('sp500','ndx'):
        q=frame.loc[frame.market.eq(market)];q=q.loc[q.date.eq(q.date.min())].drop_duplicates('ric')
        q=q.assign(selection_hash=q.ric.map(lambda s:hashlib.sha256(('phase5-sec-v1|'+market+'|'+s).encode()).hexdigest())).sort_values('selection_hash').head(32)
        rows.extend(q.to_dict('records'))
    return pd.DataFrame(rows)

def acquire():
    root=Path('data/phase5_sec')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');(root/'raw').mkdir(parents=True)
    sample=select_sample();sample.to_csv(root/'registered_sample.csv',index=False)
    write(root/'registration.json',dict(parent='8fb0624',plan_sha256=sha(OUT/'SEC_SAMPLE_PLAN.md'),sample_sha256=sha(root/'registered_sample.csv'),not_investment_universe=True))
    records=[];mapping=fetch('https://www.sec.gov/files/company_tickers.json',root/'raw/tickers.json',records)
    if not mapping:
        write(root/'gate.json',dict(status='BLOCKED_MAPPING_ACCESS'));write(root/'downloads.json',records);print(root,flush=True);return root
    by={r['ticker']:r for r in mapping.values()};matches=[];issuers={}
    for row in sample.itertuples():
        # Candidate lookup only; source company name must independently match.
        ticker=row.ric.split('.')[0] if '^' not in row.ric else None;candidate=by.get(ticker)
        accepted=bool(candidate and name_match(row.name,candidate['title']))
        item=dict(market=row.market,ric=row.ric,snapshot_name=row.name,proposed_cik=candidate['cik_str'] if candidate else None,
            sec_title=candidate['title'] if candidate else '',accepted=accepted,status='NAME_SUPPORTED_RESEARCH_MAPPING' if accepted else 'UNMAPPED_OR_NAME_MISMATCH')
        matches.append(item)
        if accepted:issuers[int(candidate['cik_str'])]=candidate['title']
    pd.DataFrame(matches).to_csv(root/'identity_mapping.csv',index=False)
    for cik in sorted(issuers):
        stem=f'CIK{cik:010d}';subs=fetch(f'https://data.sec.gov/submissions/{stem}.json',root/'raw'/(stem+'_submissions.json'),records)
        facts=fetch(f'https://data.sec.gov/api/xbrl/companyfacts/{stem}.json',root/'raw'/(stem+'_facts.json'),records)
        if subs:
            for i,file in enumerate(subs.get('filings',{}).get('files',[])[:3]):
                if file['filingTo']<'2009-01-01':continue
                fetch('https://data.sec.gov/submissions/'+file['name'],root/'raw'/file['name'],records)
        write(root/'downloads.json',records);print('SEC',cik,'facts',bool(facts),'submissions',bool(subs),flush=True)
    write(root/'downloads.json',records);print(root,flush=True);return root

def submission_rows(raw,cik):
    stem=f'CIK{cik:010d}';p=raw/(stem+'_submissions.json');rows=[]
    if not p.exists():return pd.DataFrame()
    try:d=json.loads(p.read_text())
    except ValueError:return pd.DataFrame()
    if 'filings' not in d:return pd.DataFrame()
    objects=[d['filings']['recent']]
    for f in d['filings'].get('files',[])[:3]:
        p=raw/f['name']
        if p.exists():
            try:objects.append(json.loads(p.read_text()))
            except ValueError:pass
    for obj in objects:
        if 'accessionNumber' not in obj:continue
        for i,acc in enumerate(obj['accessionNumber']):
            if obj['form'][i] not in ('10-K','10-K/A'):continue
            filed=pd.Timestamp(obj['filingDate'][i])
            if filed<pd.Timestamp('2009-01-01'):continue
            accpt=obj.get('acceptanceDateTime',['']*len(obj['form']))[i]
            # Historical files can lack acceptance timestamps: keep explicit missing evidence.
            if not accpt:continue
            day=max(filed,pd.Timestamp(str(accpt)[:10]));calendar=sessions(day,day+pd.Timedelta(days=10))
            available=calendar[calendar>day][1]  # two complete later exchange sessions
            rows.append(dict(accn=acc,filed=str(filed.date()),acceptance=accpt,available=available,form=obj['form'][i]))
    if not rows:return pd.DataFrame()
    q=pd.DataFrame(rows);bad=q.groupby('accn').available.nunique();assert bad.max()==1
    return q.drop_duplicates('accn').set_index('accn')

def annual_facts(raw,cik):
    filings=submission_rows(raw,cik);rows=[];issues=[]
    if filings.empty:return pd.DataFrame(),issues
    p=raw/f'CIK{cik:010d}_facts.json'
    if not p.exists():return pd.DataFrame(),issues
    try:obj=json.loads(p.read_text()).get('facts',{}).get('us-gaap',{})
    except ValueError:return pd.DataFrame(),issues
    for field,tags in TAGS.items():
        for priority,tag in enumerate(tags):
            for fact in obj.get(tag,{}).get('units',{}).get('USD',[]):
                acc=fact.get('accn');end=fact.get('end')
                if acc not in filings.index or not end or fact.get('form') not in ('10-K','10-K/A'):continue
                if not np.isfinite(fact.get('val',np.nan)):continue
                if field not in ('assets','liabilities'):
                    if not fact.get('start'):continue
                    duration=(pd.Timestamp(end)-pd.Timestamp(fact['start'])).days
                    if not 330<=duration<=400:continue
                else:duration=0
                meta=filings.loc[acc]
                if fact.get('filed')!=meta.filed:issues.append(dict(cik=cik,kind='fact_submission_date_mismatch',accn=acc,tag=tag));continue
                rows.append(dict(cik=cik,field=field,tag=tag,priority=priority,end=pd.Timestamp(end),start=fact.get('start',''),
                    value=float(fact['val']),accn=acc,available=meta.available,acceptance=meta.acceptance,filed=meta.filed,unit='USD',duration=duration))
    if not rows:return pd.DataFrame(),issues
    q=pd.DataFrame(rows);keys=['accn','tag','end','start'];conf=q.groupby(keys).value.nunique();bad=set(conf[conf>1].index)
    q=q.loc[[tuple(r) not in bad for r in q[keys].itertuples(index=False,name=None)]].drop_duplicates(keys)
    issues.extend(dict(cik=cik,kind='conflicting_fact_quarantined',key=str(x)) for x in bad)
    return q,issues

def at_date(facts,date):
    result={x:np.nan for x in FEATURES};evidence={}
    q=facts.loc[facts.available.le(date)&facts.end.le(date)].sort_values(['end','field','available','priority','accn'])
    if q.empty:return result,evidence
    # Prefer a semantic tag at each annual end, then latest earlier revision of that tag.
    q=q.sort_values(['end','field','priority','available','accn'],ascending=[True,True,False,True,True]).drop_duplicates(['end','field'],keep='last')
    revenue=q.loc[q.field.eq('revenue')]
    if revenue.empty:return result,evidence
    current=revenue.sort_values('end').iloc[-1];end=current.end
    if (pd.Timestamp(date)-end).days>550:return result,dict(status='STALE_ANNUAL')
    same=q.loc[q.end.eq(end)].set_index('field');rev=current.value
    previous=revenue.loc[(end-revenue.end).dt.days.between(300,430)&revenue.tag.eq(current.tag)].sort_values('end')
    used=[current]
    if len(previous) and previous.iloc[-1].value>0:
        prior=previous.iloc[-1];result['annual_revenue_growth']=rev/prior.value-1;used.append(prior)
    for output,numerator,denominator in [('annual_net_margin','income','revenue'),('annual_cfo_assets','cfo','assets'),('annual_leverage','liabilities','assets')]:
        if numerator in same.index and denominator in same.index and same.loc[denominator,'value']>0:
            result[output]=same.loc[numerator,'value']/same.loc[denominator,'value'];used.extend([same.loc[numerator],same.loc[denominator]])
    evidence=dict(annual_end=str(end),max_available=str(max(x.available for x in used)),accessions=';'.join(sorted({x.accn for x in used})),
        max_filed=max(x.filed for x in used),status='AS_OF_ANNUAL_PARTIAL_FEATURES')
    assert pd.Timestamp(evidence['max_available'])<=pd.Timestamp(date)
    return result,evidence

def build(root):
    from .phase2 import inputs
    root=Path(root);mapping=pd.read_csv(root/'identity_mapping.csv');facts={};issues=[]
    for cik in sorted(mapping.loc[mapping.accepted,'proposed_cik'].dropna().astype(int).unique()):
        q,bad=annual_facts(root/'raw',cik);issues+=bad
        if not q.empty:facts[cik]=q
    if facts:pd.concat(facts.values(),ignore_index=True).to_csv(root/'annual_facts.csv.gz',index=False)
    output=[];coverage=[];checks=[]
    for market in ('sp500','ndx'):
        table,_,_=inputs(market);lookup=mapping.loc[mapping.accepted].drop_duplicates('ric').set_index('ric').proposed_cik.to_dict();rows=[]
        for date,g in table.groupby('decision'):
            cache={}
            for ric in g.ticker:
                cik=int(lookup[ric]) if ric in lookup else None
                if cik in facts:
                    if cik not in cache:cache[cik]=at_date(facts[cik],date)
                    values,evidence=cache[cik]
                    checks.append(dict(market=market,ric=ric,decision=date,cik=cik,**evidence))
                else:values={f:np.nan for f in FEATURES};evidence={}
                rows.append(dict(decision=date,ticker=ric,**values))
        panel=table.merge(pd.DataFrame(rows),on=['decision','ticker'],validate='one_to_one');panel.to_csv(root/f'{market}_feature_panel.csv.gz',index=False)
        for date,g in panel.groupby('decision'):
            coverage.append(dict(market=market,decision=date,candidates=len(g),any_fundamental=int(g[FEATURES].notna().any(axis=1).sum()),complete_fundamental=int(g[FEATURES].notna().all(axis=1).sum()),**{f:int(g[f].notna().sum()) for f in FEATURES}))
        output.append(panel)
    pd.DataFrame(checks).to_csv(root/'availability_evidence.csv.gz',index=False);pd.DataFrame(coverage).to_csv(root/'coverage.csv',index=False);write(root/'issues.json',issues)
    covered=set();groups=0
    for q in output:
        usable=q[FEATURES].notna().any(axis=1);covered.update(q.loc[usable,'ticker']);groups=max(groups,q.loc[usable,'decision'].nunique())
    gate=dict(status='PASS_PARTIAL_COVERAGE' if len(covered)>=10 and groups>=60 else 'BLOCKED_INSUFFICIENT_COVERAGE',covered_rics=len(covered),monthly_groups=groups,
        facts_issuers=len(facts),mapping_limit='name-supported current ticker proposals,not permanent historical identity certification',coverage_selection='registered first-snapshot hash sample; all original candidates retained')
    write(root/'gate.json',gate);print(gate,flush=True);return gate

def preserve_frame(path,frame):
    path=Path(path);expected=frame.to_csv(index=False).encode()
    if path.exists():
        if gzip.decompress(path.read_bytes())!=expected:raise ValueError('derived source changed; preserve old version and use a new source run')
    else:path.write_bytes(gzip.compress(expected,mtime=0))

def audit_cases(root):
    root=Path(root);summary=[]
    for cik,name in [(320193,'apple'),(1353283,'splunk'),(1288784,'signature'),(1652044,'alphabet')]:
        q,issues=annual_facts(root/'raw',cik)
        row=dict(cik=cik,name=name,annual_fact_rows=len(q),issues=issues)
        if not q.empty:
            preserve_frame(root/f'{name}_annual_facts.csv.gz',q)
            v,e=at_date(q,pd.Timestamp('2020-12-31'))
            row.update(first_available=str(q.available.min()),last_available=str(q.available.max()),
                features_2020={k:float(x) if np.isfinite(x) else None for k,x in v.items()},evidence_2020=e)
        summary.append(row)
    if (root/'case_audit.json').exists():assert json.loads((root/'case_audit.json').read_text())==summary
    else:write(root/'case_audit.json',summary)
    provenance=dict(raw_sha256={str(p.relative_to(root)):sha(p) for p in (root/'raw').iterdir()},
        preflight_source='reports/phase5/sources/access.json',scope='four predeclared issuer cases,not investment-universe sample',
        parser_source_sha256=sha(__file__),history_floor='2009-01-01',missing_acceptance='excluded;not synthesized',mapping_gate='still blocked')
    if (root/'source_provenance.json').exists():
        old=json.loads((root/'source_provenance.json').read_text());assert old['raw_sha256']==provenance['raw_sha256']
    else:write(root/'source_provenance.json',provenance)
    print(summary,flush=True);return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['acquire','build','audit-cases']);p.add_argument('path',nargs='?');a=p.parse_args()
    if a.command=='acquire':acquire()
    elif a.command=='build':build(a.path)
    else:audit_cases(a.path)
