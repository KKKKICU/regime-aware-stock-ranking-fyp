"""External-price audit; frozen holdings only, never model selection or source replacement."""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
import json
from pathlib import Path
import sqlite3
import traceback

import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup

from .engine import simulate
from .exit_replay import RUN, load_events, reconcile_events
from .grade_stop import SPEC
from .lambdamart_paths import seal,sha,write
from .operational_research import membership
from .research import summarize

SOURCE=Path('artifacts/grade_stop/20261101T164219057761Z')
PLAN=Path('reports/price_verification/PLAN.md')


def parse_history(html, symbol):
    title=BeautifulSoup(html,'html.parser').title
    if title is None or not title.get_text().startswith(symbol+' Historical Prices'):
        raise ValueError('unverified provider symbol/title')
    tables=pd.read_html(StringIO(html))
    found=[t for t in tables if {'Date (EST)','Open','High','Low','Close'}<=set(t.columns)]
    if len(found)!=1:
        raise ValueError('ambiguous or missing OHLC table')
    table=found[0].rename(columns={'Date (EST)':'date'}).copy()
    disclosed='Events' in table
    if not disclosed:
        table['Events']=pd.NA
    table.attrs['events_column_disclosed']=disclosed
    table['date']=pd.to_datetime(table.date,errors='raise')
    if table.date.duplicated().any():
        raise ValueError('duplicate provider dates')
    for c in ('Open','High','Low','Close'):
        table[c]=pd.to_numeric(table[c].astype(str).str.replace(',',''),errors='raise')
        if not (np.isfinite(table[c]).all() and table[c].gt(0).all()):
            raise ValueError('nonpositive/nonfinite provider price')
    if not (table.Low.le(table.Close+1e-8)&table.High.ge(table.Close-1e-8)).all():
        raise ValueError('close outside OHLC range')
    return table.sort_values('date').reset_index(drop=True)


def required_cells(prices, schedule):
    required=set()
    for a,b in zip(schedule[:-1],schedule[1:]):
        for date in prices.loc[a['execution']:b['execution']].index:
            required.update((ric,date) for ric in a['top'])
    return sorted(required)


def checked_prices(prices, tables, required):
    panel=prices.copy()
    rics=sorted({r for r,_ in required})
    panel.loc[:,rics]=np.nan  # Explicitly remove ALL LSEG stock values in the shadow panel.
    for ric,table in tables.items():
        series=table.set_index('date').Close
        common=panel.index.intersection(series.index)
        panel.loc[common,ric]=series.loc[common].to_numpy()
    missing=[dict(ric=r,date=str(d.date())) for r,d in required
             if not np.isfinite(panel.at[d,r]) or panel.at[d,r]<=0]
    return panel,missing


def fetch(root,ric,cached=None):
    symbol=ric.removesuffix('.OQ')
    url=f'https://chartexchange.com/symbol/nasdaq-{symbol.lower()}/historical/'
    info=dict(ric=ric,symbol=symbol,url=url,retrieved_at=str(pd.Timestamp.now(tz='UTC')))
    try:
        path=root/'responses'/f'{symbol}.html'
        if cached:
            prior=next(r for r in json.loads((cached/'downloads.json').read_text()) if r['ric']==ric)
            original=cached/'responses'/f'{symbol}.html'
            assert sha(original)==prior['response_sha256']
            info.update(retrieved_at=prior['retrieved_at'],http_status=prior['http_status'],
                final_url=prior['final_url'],reparsed_from=str(original))
            path.write_bytes(original.read_bytes())
        else:
            response=requests.get(url,timeout=40)
            info.update(http_status=response.status_code,final_url=response.url)
            response.raise_for_status()
            path.write_text(response.text)
        info['response_sha256']=sha(path)
        table=parse_history(path.read_text(),symbol)
        table.to_csv(root/'tables'/f'{symbol}.csv',index=False)
        info.update(status='COMPLETE',rows=len(table),first=str(table.date.min()),last=str(table.date.max()),
            events_column_disclosed=table.attrs['events_column_disclosed'])
    except Exception as exc:
        info.update(status='FAILED',error=repr(exc))
    return info


def run(replay=None,cached_source=None):
    if replay:
        root=Path(replay)
        manifest=json.loads((root/'manifest.json').read_text())
        assert all(sha(root/p)==h for p,h in manifest['artifacts_sha256'].items())
    else:
        root=Path('artifacts/price_verification')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
        root.mkdir(parents=True)
        (root/'responses').mkdir()
        (root/'tables').mkdir()
        frozen=json.loads((SOURCE/'frozen_hashes.json').read_text())
        frozen.update({str(p):sha(p) for p in SOURCE.rglob('*') if p.is_file()})
        if cached_source:
            cached_source=Path(cached_source)
            manifest=json.loads((cached_source/'manifest.json').read_text())
            assert all(sha(cached_source/p)==h for p,h in manifest['artifacts_sha256'].items())
            frozen.update({str(p):sha(p) for p in cached_source.rglob('*') if p.is_file()})
        write(root/'frozen_hashes.json',frozen)
        write(root/'config.json',dict(study='PRICE-VERIFY-1',source=str(SOURCE),
            scope='frozen later holdings; external price-close valuation only',costs=[0,5,10,25],
            warning='No retraining; benchmark remains LSEG; public histories may share upstream suppliers',
            registration_sha256=sha(PLAN),runner_sha256=sha(Path(__file__))))
        (root/'runner_source.py').write_text(Path(__file__).read_text())
    try:
        original=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
        schedule=json.loads((SOURCE/f'later_{SPEC["id"]}/schedule.json').read_text())
        for row in schedule:
            for key in ('decision','execution'):
                row[key]=pd.Timestamp(row[key])
        required=required_cells(original,schedule)
        rics=sorted({r for r,_ in required})
        if not replay:
            # Two concurrent read-only requests; every failure retained, no alternate-source filling.
            with ThreadPoolExecutor(max_workers=2) as pool:
                downloads=list(pool.map(lambda r:fetch(root,r,cached_source),rics))
            write(root/'downloads.json',downloads)
        downloads=json.loads((root/'downloads.json').read_text())
        tables={r['ric']:pd.read_csv(root/'tables'/f'{r["symbol"]}.csv',parse_dates=['date'])
                for r in downloads if r['status']=='COMPLETE'}
        panel,missing=checked_prices(original,tables,required)
        write(root/'missing_required_cells.json',missing)
        comparison=[]
        for ric,date in required:
            a,b=original.at[date,ric],panel.at[date,ric]
            comparison.append(dict(ric=ric,date=date,lseg_close=a,external_close=b,
                difference=b-a,relative_difference=b/a-1,matched_to_cent=bool(abs(b-a)<=.00500001)))
        audit=pd.DataFrame(comparison)
        audit.to_csv(root/'held_price_comparison.csv',index=False)
        endpoint=[]
        moves=[]
        events=[]
        for a,b in zip(schedule[:-1],schedule[1:]):
            for ric in a['top']:
                x,y=a['execution'],b['execution']
                aa,bb=original.at[y,ric]/original.at[x,ric]-1,panel.at[y,ric]/panel.at[x,ric]-1
                endpoint.append(dict(decision=a['decision'],ric=ric,start=x,end=y,
                    lseg_start=original.at[x,ric],lseg_end=original.at[y,ric],
                    external_start=panel.at[x,ric],external_end=panel.at[y,ric],
                    lseg_return=aa,external_return=bb,return_difference=bb-aa))
                if ric in tables:
                    block=tables[ric].set_index('date').loc[x:y]
                    for date,row in block.iterrows():
                        if pd.notna(row.Events) and str(row.Events).strip():
                            events.append(dict(ric=ric,date=date,event=str(row.Events),decision=a['decision']))
                    raw=original.loc[x:y,ric].pct_change(fill_method=None)
                    for date,value in raw.items():
                        if abs(value)>.15:
                            prior=original.index[original.index.get_loc(date)-1]
                            moves.append(dict(ric=ric,date=date,previous=prior,lseg_return=value,
                                external_return=panel.at[date,ric]/panel.at[prior,ric]-1))
        pd.DataFrame(endpoint).to_csv(root/'endpoint_comparison.csv',index=False)
        pd.DataFrame(moves).to_csv(root/'daily_moves_over15pct.csv',index=False)
        pd.DataFrame(events,columns=['ric','date','event','decision']).to_csv(root/'held_events.csv',index=False)
        db=sqlite3.connect(f'file:data/lseg/snapshots/66d5c0c2d8af723b0ad2/staging.sqlite?mode=ro',uri=True)
        placeholders=','.join('?' for _ in rics)
        refs=pd.read_sql_query('SELECT * FROM reference WHERE ric IN ('+placeholders+')',db,params=rics)
        db.close()
        refs.to_csv(root/'supplied_reference_evidence.csv',index=False)
        identities=refs.loc[refs.kind.eq('identity')]
        assert set(rics)<=set(identities.ric)
        for ric in rics:
            rows=identities.loc[identities.ric.eq(ric)]
            assert ric.removesuffix('.OQ') in set(rows.value2)
        material_events=[r for r in events if any(word in r['event'].lower() for word in ('split','merger','spin','convert'))]
        checks=[]
        values=[]
        if not missing and not material_events:
            members=membership('ndx',original)
            _,reviewed=load_events()
            for bps in (0,5,10,25):
                journal=[]
                daily,trades=simulate(panel,schedule,bps,'top',members,'.NDX',reviewed,journal)
                check=reconcile_events(panel,daily,trades,bps,reviewed,journal)
                checks.append(dict(bps=bps,**check))
                benchmark,_=simulate(original,schedule,bps,'spy',benchmark='.NDX')
                values.append(summarize(daily,trades,benchmark,bps))
                daily.to_csv(root/f'{bps}bps_shadow_daily.csv')
                trades.to_csv(root/f'{bps}bps_shadow_trades.csv',index=False)
                primary=pd.read_csv(SOURCE/f'later_{SPEC["id"]}/{bps}bps_daily.csv',index_col=0,parse_dates=True)
                pd.DataFrame(dict(primary=primary.equity,external_shadow=daily.equity)).to_csv(root/f'{bps}bps_wealth_comparison.csv')
        pd.DataFrame(values).to_csv(root/'shadow_metrics.csv',index=False)
        write(root/'reconciliation.json',checks)
        summary=dict(status='BLOCKED_SHADOW' if missing or material_events else 'COMPLETE',
            securities=len(rics),required_cells=len(required),available_cells=len(required)-len(missing),
            downloaded=len(tables),missing_required_cells=len(missing),
            exact_cent_matches=int(audit.matched_to_cent.sum()),
            differences_over_one_percent=int(audit.relative_difference.abs().gt(.01).sum()),
            max_relative_difference=float(audit.relative_difference.abs().max()),
            held_material_events=material_events,complete_shadow_ledgers=len(checks),
            max_wealth_error=max((r['max_wealth_error'] for r in checks),default=None),
            outcome='Independent-provider corroboration, not certification of return adjustments or skill')
        write(root/'summary.json',summary)
        frozen=json.loads((root/'frozen_hashes.json').read_text())
        assert all(sha(p)==h for p,h in frozen.items())
        seal(root,summary['status'],summary=summary,frozen_files_unchanged=len(frozen))
        print(json.dumps(summary,indent=2),flush=True)
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc())
        seal(root,'FAILED',error=repr(exc))
        raise
    finally:
        print(root,flush=True)
    return root


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--replay',type=Path)
    parser.add_argument('--cached-source',type=Path)
    args=parser.parse_args()
    run(args.replay,args.cached_source)
