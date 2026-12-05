"""Separate source audit of predeclared profit/drawdown contributors."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
from pathlib import Path
import pandas as pd
import numpy as np
import requests
from .price_verification import parse_history,required_cells
from .price_verification_actions import parse_splits
from .lambdamart_paths import sha,write,seal
from .portfolio_risk import SOURCE,OUT,load_schedule
from .exit_replay import RUN

RICS=['MU.OQ','SNDK.OQ','STX.OQ','WDC.OQ','PLTR.OQ','NVDA.OQ','FIX.N','GEV.N',
      'INTC.OQ','TER.OQ','COHR.N','LITE.OQ','SMCI.OQ','AMD.OQ','MCHP.OQ','KLAC.OQ',
      'MRNA.OQ','DXCM.OQ','MPWR.OQ','ENPH.OQ','ALB.N']


def fetch(root,ric):
    symbol,exchange=ric.rsplit('.',1);market={'OQ':'nasdaq','N':'nyse'}[exchange]
    info=dict(ric=ric,symbol=symbol,exchange=market,retrieved=str(pd.Timestamp.now(tz='UTC')))
    for kind,suffix in [('prices',''),('splits','splits/')]:
        url=f'https://chartexchange.com/symbol/{market}-{symbol.lower()}/historical/{suffix}'
        record=dict(url=url)
        try:
            response=requests.get(url,timeout=35);record.update(http_status=response.status_code,final_url=response.url)
            path=root/'responses'/f'{symbol}_{kind}.html';path.write_bytes(response.content)
            record.update(path=str(path),sha256=sha(path));response.raise_for_status()
            if kind=='prices':
                q=parse_history(response.text,symbol);q.to_csv(root/'tables'/f'{symbol}.csv',index=False)
                record.update(status='COMPLETE',rows=len(q),first=str(q.date.min()),last=str(q.date.max()),events_disclosed=q.attrs.get('events_column_disclosed',False))
            else:record.update(status='COMPLETE',events=parse_splits(response.text,symbol))
        except Exception as exc:record.update(status='UNRESOLVED',error=repr(exc))
        info[kind]=record
    return info


def run():
    root=Path('artifacts/portfolio_risk_prices')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    root.mkdir(parents=True);(root/'responses').mkdir();(root/'tables').mkdir()
    write(root/'scope.json',dict(rics=RICS,source=str(SOURCE),purpose='validation only; no source substitution'))
    (root/'PLAN.md').write_bytes((OUT/'PLAN.md').read_bytes());(root/'runner_source.py').write_bytes(Path(__file__).read_bytes())
    with ThreadPoolExecutor(max_workers=4) as pool:downloads=list(pool.map(lambda r:fetch(root,r),RICS))
    write(root/'downloads.json',downloads)
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    cells=set()
    for strategy in ['momentum','SP500_L0']:
        cells.update(required_cells(prices,load_schedule(SOURCE/strategy/'schedule.json')))
    comparisons=[];coverage=[];moves=[];actions=[]
    for item in downloads:
        ric=item['ric'];required=sorted(d for r,d in cells if r==ric)
        series=None
        if item['prices']['status']=='COMPLETE':
            q=pd.read_csv(root/'tables'/f'{item["symbol"]}.csv',parse_dates=['date']);series=q.set_index('date').Close
        matched=0;material=0;maxerror=0
        for date in required:
            available=series is not None and date in series.index
            external=float(series.loc[date]) if available else np.nan
            supplied=float(prices.at[date,ric]);error=abs(external-supplied) if available else np.nan
            rel=error/supplied if available else np.nan
            if available:matched+=1;maxerror=max(maxerror,rel);material+=int(rel>.01)
            comparisons.append(dict(ric=ric,date=date,lseg=supplied,external=external,
                available=available,absolute_error=error,relative_error=rel,material=bool(available and rel>.01)))
        coverage.append(dict(ric=ric,required=len(required),matched=matched,missing=len(required)-matched,
            material_differences=material,max_relative_error=maxerror,download_status=item['prices']['status'],
            split_status=item['splits']['status']))
        r=prices[ric].pct_change(fill_method=None)
        for date in required:
            if abs(r.loc[date])>.15:
                pos=prices.index.get_loc(date);prev=prices.index[pos-1]
                er=float(series.loc[date]/series.loc[prev]-1) if series is not None and date in series.index and prev in series.index else np.nan
                moves.append(dict(ric=ric,date=date,lseg_return=float(r.loc[date]),external_return=er,
                    source_agrees=bool(np.isfinite(er) and abs(er-r.loc[date])<.001)))
        for event in item['splits'].get('events',[]):
            date=pd.Timestamp(event['Ex-Date']);pos=prices.index.searchsorted(date)
            if 0<pos<len(prices):
                before=prices.index[pos-1];after=prices.index[pos]
                actions.append(dict(ric=ric,ex_date=date,ratio=event['Ratio'],
                    held_before_and_after=(ric,before) in cells and (ric,after) in cells,
                    lseg_price_ratio=prices.at[after,ric]/prices.at[before,ric],
                    external_price_ratio=float(series.loc[after]/series.loc[before]) if series is not None and before in series.index and after in series.index else np.nan))
    pd.DataFrame(comparisons).to_csv(root/'price_checks.csv',index=False)
    pd.DataFrame(coverage).to_csv(root/'coverage.csv',index=False)
    pd.DataFrame(moves).to_csv(root/'large_moves.csv',index=False)
    pd.DataFrame(actions).to_csv(root/'split_checks.csv',index=False)
    # Primary exchange/issuer evidence: WDC spin-off (not held by either portfolio at distribution).
    urls=[('WDC_distribution','https://m.nasdaqtrader.com/TraderNews.aspx?id=ECA2025-38'),
          ('WDC_issuer','https://investor.wdc.com/node/26681'),
          ('SNDK_future_split','https://investor.sandisk.com/static-files/adc41ac6-9db7-4e6a-a29f-f73c1a0123e4')]
    sources=[]
    for name,url in urls:
        row=dict(id=name,url=url,retrieved=str(pd.Timestamp.now(tz='UTC')))
        try:
            response=requests.get(url,timeout=30);path=root/'responses'/f'{name}.html';path.write_bytes(response.content)
            row.update(http_status=response.status_code,path=str(path),sha256=sha(path));response.raise_for_status();row['status']='RETRIEVED_REQUIRES_REVIEW'
        except Exception as exc:row.update(status='UNRESOLVED',error=repr(exc))
        sources.append(row)
    write(root/'primary_sources.json',sources)
    seal(root,'AUDIT_COMPLETE_WITH_EXPLICIT_COVERAGE',audited_securities=len(RICS))
    print(root,flush=True);print(pd.DataFrame(coverage).to_string(index=False),flush=True)
    return root


def primary_evidence():
    """Issuer/exchange follow-up; preserve failures and do not adjust prices."""
    root=Path('artifacts/portfolio_risk_actions')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    root.mkdir(parents=True)
    records=[
        dict(id='NVDA',url='https://investor.nvidia.com/files/doc_downloads/2024/06/nvidia-2024-stock-split_faq_investors.pdf',finding='Issuer FAQ: ten-for-one; split-adjusted trading June 10, 2024.'),
        dict(id='SMCI',url='https://s204.q4cdn.com/707617056/files/doc_financials/2024/ar/8e6783e2-86ea-429d-90cc-46b2afae5e0d.pdf',finding='Issuer filing: ten-for-one; split-adjusted trading October 1, 2024.'),
        dict(id='KLAC',url='https://ir.kla.com/sec-filings/all-sec-filings/content/0001193125-26-212093/d116682dex991.htm',finding='Issuer: ten-for-one; split-adjusted trading June 12, 2026.'),
        dict(id='MCHP',url='https://ir.microchip.com/stock-data/stock-split-history',finding='Issuer history lists one 2021 two-for-one effective October 13, not three separate splits.'),
    ]
    def fetch_record(record):
        record=dict(record,retrieved=str(pd.Timestamp.now(tz='UTC')))
        try:
            response=requests.get(record['url'],timeout=30)
            path=root/(record['id']+('.pdf' if '.pdf' in record['url'] else '.html'))
            path.write_bytes(response.content);record.update(path=str(path),sha256=sha(path),http_status=response.status_code)
            response.raise_for_status();record['status']='RETRIEVED'
        except Exception as exc:record.update(status='UNRESOLVED_DOWNLOAD',error=repr(exc))
        return record
    with ThreadPoolExecutor(max_workers=4) as pool:records=list(pool.map(fetch_record,records))
    write(root/'primary_evidence.json',records)
    (root/'runner_source.py').write_bytes(Path(__file__).read_bytes())
    seal(root,'PRIMARY_SOURCE_FOLLOWUP',sources=len(records))
    print(root);return root


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--actions',action='store_true');args=parser.parse_args()
    primary_evidence() if args.actions else run()
