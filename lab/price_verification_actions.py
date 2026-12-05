"""Separate split-history/issuer-evidence audit; never modifies an experiment."""
from concurrent.futures import ThreadPoolExecutor
import argparse
from io import StringIO
import json
from pathlib import Path

from bs4 import BeautifulSoup
import pandas as pd
import requests

from .lambdamart_paths import sha,seal,write
from .grade_stop import RUN

SOURCE=Path('artifacts/price_verification/20261101T173925667047Z')
ISSUERS=[
 dict(id='KLAC_split',ric='KLAC.OQ',url='https://ir.kla.com/sec-filings/all-sec-filings/content/0001193125-26-212093/d116682dex991.htm',
      finding='10-for-1 split; ex-date2026-06-12; not held on ex-date in this portfolio'),
 dict(id='CRWD_split',ric='CRWD.OQ',url='https://ir.crowdstrike.com/static-files/f774ef12-cf94-48bf-ace2-c7f3dcf8ec97',
      finding='4-for-1 split; ex-date2026-07-02; announced2026-06-03; not held on ex-date in this portfolio'),
 dict(id='CRWD_filing',ric='CRWD.OQ',url='https://www.sec.gov/Archives/edgar/data/1535527/000153552726000029/crwd-20260826xex991.htm',
      finding='Issuer filing confirms split effected after close2026-07-01'),
 dict(id='SNDK_future_split',ric='SNDK.OQ',url='https://investor.sandisk.com/static-files/adc41ac6-9db7-4e6a-a29f-f73c1a0123e4',
      finding='8-for-1 split announced2026-10-29; effective after close2026-11-19, outside evaluated period'),
 dict(id='MU_dividend',ric='MU.OQ',url='https://investors.micron.com/news/press-release/2026/Micron-Technology-Inc--Reports-Results-for-the-Second-Quarter-of-Fiscal-2026-03-18-2026/default.aspx',
      finding='2026-03-18 declaration; dividend0.15 payable2026-04-15, record2026-03-30; not added to price-return ledger'),
 dict(id='MRVL_dividend',ric='MRVL.OQ',url='https://investor.marvell.com/news-events/press-releases/detail/1018/marvell-technology-inc-declares-quarterly-dividend-payment',
      finding='Dividend0.06 payable2026-04-30, record2026-04-10; excluded from price-return ledger'),
 dict(id='AMAT_dividend',ric='AMAT.OQ',url='https://ir.appliedmaterials.com/stock-information/dividend-history',
      finding='Dividend0.53 ex2026-05-21/pay2026-06-11; excluded from price-return ledger')]


def parse_splits(html,symbol):
    soup=BeautifulSoup(html,'html.parser')
    if not soup.title or not soup.title.get_text().startswith(symbol+' Splits'):
        raise ValueError('wrong symbol/title')
    if 'no stock splits on record for this symbol.' in soup.get_text(' ',strip=True).lower():
        return []
    tables=pd.read_html(StringIO(html),flavor='lxml')
    tables=[t for t in tables if {'Ex-Date','Ratio'}<=set(t.columns)]
    if len(tables)!=1:
        raise ValueError('missing/ambiguous split history without explicit empty marker')
    return tables[0].to_dict('records')


def run(cached_source=None):
    root=Path('artifacts/price_verification_actions')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    root.mkdir(parents=True)
    frozen={str(p):sha(p) for p in SOURCE.rglob('*') if p.is_file()}
    if cached_source:
        manifest=json.loads((cached_source/'manifest.json').read_text())
        assert all(sha(cached_source/p)==h for p,h in manifest['artifacts_sha256'].items())
        frozen.update({str(p):sha(p) for p in cached_source.rglob('*') if p.is_file()})
    write(root/'frozen_hashes.json',frozen)
    (root/'runner_source.py').write_text(Path(__file__).read_text())
    held=pd.read_csv('reports/grade_stop/held_price_checks.csv',parse_dates=['start','end']).query("window=='later'")
    rics=sorted(held.ticker.unique())
    def fetch(ric):
        symbol=ric.removesuffix('.OQ')
        url=f'https://chartexchange.com/symbol/nasdaq-{symbol.lower()}/historical/splits/'
        info=dict(ric=ric,url=url,retrieved_at=str(pd.Timestamp.now(tz='UTC')))
        try:
            path=root/f'{symbol}_splits.html'
            if cached_source:
                prior=next(r for r in json.loads((cached_source/'split_downloads.json').read_text()) if r['ric']==ric)
                original=cached_source/f'{symbol}_splits.html'
                assert sha(original)==prior['sha256']
                path.write_bytes(original.read_bytes())
                info.update(http_status=prior['http_status'],retrieved_at=prior['retrieved_at'],reparsed_from=str(original))
            else:
                response=requests.get(url,timeout=30)
                info['http_status']=response.status_code
                response.raise_for_status()
                path.write_text(response.text)
            info['sha256']=sha(path)
            splits=parse_splits(path.read_text(),symbol)
            relevant=[]
            for row in splits:
                date=pd.Timestamp(row['Ex-Date'])
                if pd.Timestamp('2026-02-02')<=date<=pd.Timestamp('2026-10-01'):
                    intervals=held.loc[held.ticker.eq(ric)]
                    owned=bool(((intervals.start<date)&intervals.end.ge(date)).any())
                    relevant.append(dict(ric=ric,ex_date=str(date.date()),ratio=row['Ratio'],held_across_split=owned))
            info.update(status='COMPLETE',listed_splits=len(splits),relevant_splits=relevant)
        except Exception as exc:
            info.update(status='FAILED',error=repr(exc))
        return info
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(fetch,rics))
    write(root/'split_downloads.json',results)
    rows=[r for item in results for r in item.get('relevant_splits',[])]
    pd.DataFrame(rows,columns=['ric','ex_date','ratio','held_across_split']).to_csv(root/'period_splits.csv',index=False)
    # Findings are identified from read issuer documents, not inferred from empty action sheets.
    pd.DataFrame(ISSUERS).to_csv(root/'issuer_evidence.csv',index=False)
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    before=float(prices.at[pd.Timestamp('2026-07-01'),'CRWD.OQ'])
    after=float(prices.at[pd.Timestamp('2026-07-02'),'CRWD.OQ'])
    crwd=dict(ric='CRWD.OQ',date_before='2026-07-01',date_after='2026-07-02',
        observed_before=before,observed_after=after,four_times_before=4*before,
        stored_return=after/before-1,
        as_traded_return_with_fourfold_share_count=(4*after)/(4*before)-1,
        finding='Continuous split-adjusted price units; multiplying shares again would double count the split',
        caveat='Evidence for this security/event only; not a full adjustment certification')
    write(root/'CRWD_unit_check.json',crwd)
    assert abs(crwd['stored_return']-crwd['as_traded_return_with_fourfold_share_count'])<1e-12
    assert all(sha(p)==h for p,h in frozen.items())
    summary=dict(downloads=len(results),complete=sum(r['status']=='COMPLETE' for r in results),
        relevant_splits=rows,issuer_evidence_items=len(ISSUERS),crwd=crwd)
    write(root/'summary.json',summary)
    seal(root,'COMPLETE' if summary['complete']==len(results) else 'PARTIAL_SPLIT_COVERAGE',summary=summary)
    print(json.dumps(summary,indent=2),flush=True)
    print(root,flush=True)
    return root


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cached-source',type=Path)
    run(parser.parse_args().cached_source)
