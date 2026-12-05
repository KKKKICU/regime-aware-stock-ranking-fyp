from pathlib import Path
import requests,json,hashlib,time
out=Path('reports/phase5/sources');out.mkdir(parents=True,exist_ok=True)
urls=[('sec_apple_facts','https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json'),('sec_splunk_submissions','https://data.sec.gov/submissions/CIK0001353283.json'),('sec_signature_submissions','https://data.sec.gov/submissions/CIK0001288784.json'),('sec_alphabet_submissions','https://data.sec.gov/submissions/CIK0001652044.json'),('fred_vintage_gate','https://api.stlouisfed.org/fred/series/observations?series_id=T10Y3M&file_type=json&realtime_start=2020-01-31&realtime_end=2020-01-31'),('alfred_download_gate','https://api.stlouisfed.org/fred/series/vintagedates?series_id=T10Y3M&file_type=json')]
records=[]
for name,url in urls:
 row=dict(id=name,url=url,retrieved=str(__import__('datetime').datetime.now(__import__('datetime').timezone.utc)))
 try:
  r=requests.get(url,headers={'User-Agent':'stock_relationship_lab academic research feasibility audit','Accept':'application/json'},timeout=20)
  path=out/(name+'.response');path.write_bytes(r.content)
  row.update(http_status=r.status_code,path=str(path),bytes=len(r.content),sha256=hashlib.sha256(r.content).hexdigest(),final_url=r.url)
  try:
   j=r.json();row['keys']=list(j)[:12]
   if name=='sec_apple_facts' and r.ok:
    facts=j.get('facts',{}).get('us-gaap',{});row['concepts']=len(facts);row['sample_revenue_concepts']=[k for k in facts if 'Revenue' in k][:12]
   if 'filings' in j:
    q=j['filings']['recent'];row['recent_filings']=len(q['accessionNumber']);row['columns']=list(q);row['historical_files']=j['filings'].get('files',[])[:3]
   if 'error_message' in j:row['provider_error']=j['error_message']
  except ValueError:row['parse_status']='NOT_JSON'
 except requests.RequestException as exc:row['error']=repr(exc)
 records.append(row);(out/'access.json').write_text(json.dumps(records,indent=2));print(name,row.get('http_status'),row.get('bytes'),row.get('concepts'),row.get('provider_error'),flush=True);time.sleep(.3)
