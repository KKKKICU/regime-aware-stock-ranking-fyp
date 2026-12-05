"""Bounded primary-source capture; cached bytes reused; no access-control retries."""
from pathlib import Path
import json,time
from urllib.parse import urlparse
import requests
import pandas as pd
from lab.financial_data import SECClient
from lab.lambdamart_paths import sha,write
ROOT=Path('reports/phase6b/evidence')
SOURCES={
'liberty_cost_basis.html':'https://www.libertyglobal.com/investors/share-information/share-cost-basis/',
'liberty_announcement_20171212.pdf':'https://www.libertyglobal.com/pdf/press-release/12-12-LiLAC-Split-Off-Press-Release-FINAL.pdf',
'lseg_corporate_adjustments.html':'https://community.developers.lseg.com/discussion/19679',
'lseg_cash_dividend_scope.html':'https://community.developers.lseg.com/discussion/comment/29040/',
'lseg_adjusted_parameters.html':'https://community.developers.lseg.com/discussion/121346/query-prices-adjustes-and-unadjusted-for-time-series/p1',
'nasdaq_return_versions.pdf':'https://indexes.nasdaq.com/docs/NDX%20Versions.pdf',
'sp_dividend_points_faq.pdf':'https://www.spglobal.com/spdji/en/documents/additional-material/faq-sp-500-dividend-points-index.pdf?force_download=true'}

def run():
    c=SECClient(ROOT);records=[];blocked=set()
    previous=json.loads((ROOT/'downloads.json').read_text()) if (ROOT/'downloads.json').exists() else []
    for name,url in SOURCES.items():
        path=ROOT/'raw'/name;host=urlparse(url).netloc
        if path.exists():
            r=next(x for x in previous if x['path']==str(path));assert sha(path)==r['sha256'];records.append(r);continue
        if host in blocked:records.append(dict(path=str(path),url=url,status='NOT_REQUESTED_AFTER_ACCESS_BLOCK'));continue
        time.sleep(1);row=dict(path=str(path),url=url,retrieved_at=pd.Timestamp.now(tz='UTC').isoformat())
        try:
            response=requests.get(url,headers={'User-Agent':c.ua},timeout=35);path.write_bytes(response.content)
            row.update(http_status=response.status_code,sha256=sha(path),bytes=len(response.content),final_url=response.url,content_type=response.headers.get('Content-Type'))
            if response.status_code in (403,429):blocked.add(host)
        except requests.RequestException as exc:row['error']=repr(exc)
        records.append(row);write(ROOT/'downloads.json',records)
    write(ROOT/'downloads.json',records);print([(Path(r['path']).name,r.get('http_status',r.get('status'))) for r in records])

if __name__=='__main__':run()
