"""Analyse persisted probes and bounded documented public samples;no data promotion."""
from pathlib import Path
import json,hashlib,csv,io
from datetime import datetime,timezone
import numpy as np,pandas as pd,requests
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/independent_audit'

def run():
    q=pd.read_csv(OUT/'PROVIDER_LIVE_TESTS.csv').fillna('');location=ROOT/json.loads((OUT/'provider_run.json').read_text())['run']
    for i,row in q.iterrows():
        if row.provider=='Stooq':
            q.loc[i,['requested_start','requested_end']]=['2020-01-01','2026-10-06']
            if 'verify your browser' in row.error:q.loc[i,'classification']='Technical failure'
        if row.provider=='NasdaqDataLink' and 'valid API key' in row.error:q.loc[i,'classification']='Authentication or user registration required'
        if row.provider=='AlphaVantage':q.loc[i,['requested_start','requested_end']]=['NOT SPECIFIED;compact default','NOT SPECIFIED;compact default']
        if row.provider=='Alpaca':q.loc[i,['requested_start','requested_end']]=['2020-08-24','2020-09-05']
        if row.provider=='NasdaqDataLink':q.loc[i,['requested_start','requested_end']]=['2020-08-24','2020-09-04']
    # Provider-documented public AAPL-only key,not a credential or an access bypass.
    url='https://api.sharadar.com/v1.0/data/stocks';params={'api_key':'test-api-key','ticker':'AAPL','from':'2020-01-01','to':'2026-10-06','limit':2000}
    try:
        p=location/'sharadar_public_AAPL_corrected.response'
        cached=q.loc[q.provider.eq('SharadarPublicSample') & q.response_path.eq(str(p.relative_to(ROOT)))]
        if p.exists() and len(cached):
            if hashlib.sha256(p.read_bytes()).hexdigest()!=cached.iloc[0].response_sha256:raise ValueError('Changed cached public sample')
            from types import SimpleNamespace
            r=SimpleNamespace(content=p.read_bytes(),text=p.read_text(),status_code=int(cached.iloc[0].http_status))
        else:
            r=requests.get(url,params=params,timeout=15,headers={'User-Agent':'StockRelationshipLab-EducationalAudit/1.0'});p.write_bytes(r.content)
        data=list(csv.DictReader(io.StringIO(r.text))) if r.text.startswith('ticker,date,') else []
        row=dict(provider='SharadarPublicSample',symbol='AAPL',url=url,parameters=json.dumps(params),timestamp_utc=cached.iloc[0].timestamp_utc if len(cached) else datetime.now(timezone.utc).isoformat(),http_status=r.status_code,observations=len(data),classification='Public access verified' if isinstance(data,list) and len(data) else 'Insufficient data' if r.status_code==200 else 'Technical failure',response_path=str(p.relative_to(ROOT)),response_sha256=hashlib.sha256(r.content).hexdigest(),requested_start='2020-01-01',requested_end='2026-10-06',error='' if data else r.text[:300],first_date=min(x['date'] for x in data) if data else '',last_date=max(x['date'] for x in data) if data else '')
    except requests.RequestException as exc:row=dict(provider='SharadarPublicSample',symbol='AAPL',url=url,observations=0,classification='Technical failure',error=str(exc),timestamp_utc=datetime.now(timezone.utc).isoformat())
    initial=q.provider.eq('SharadarPublicSample')&q.parameters.astype(str).str.contains('date_gte')
    for i,old in q[initial].iterrows():
        olddata=list(csv.DictReader((ROOT/old.response_path).open()));q.loc[i,'provider']='SharadarInitialIncorrectQuery';q.loc[i,'observations']=len(olddata);q.loc[i,'classification']='Public access verified';q.loc[i,'error']='Audit query correction:CSV response initially misparsed;unsupported date_gte/date_lte ignored;returned recent dates,not requested window.'
        q.loc[i,'first_date']=min(x['date'] for x in olddata);q.loc[i,'last_date']=max(x['date'] for x in olddata)
    q=pd.concat([q.loc[q.provider.ne('SharadarPublicSample')],pd.DataFrame([row])],ignore_index=True);q.to_csv(OUT/'PROVIDER_LIVE_TESTS.csv',index=False)
    coverage=[];overlap=[];summaries=[];discrepancies=[]
    prices=pd.read_csv(ROOT/'artifacts/lseg_runs/20261008T045750866811Z/price_close_panel.csv.gz',index_col=0,parse_dates=True)
    for row in q.loc[q.provider.eq('Yahoo')&pd.to_numeric(q.observations).gt(0)].itertuples():
        g=json.loads((ROOT/row.response_path).read_text())['chart']['result'][0];meta=g['meta'];ts=pd.to_datetime(g['timestamp'],unit='s',utc=True).tz_convert(meta['exchangeTimezoneName']).tz_localize(None).normalize();quote=g['indicators']['quote'][0];f=pd.DataFrame(quote,index=ts);f['adjclose']=g['indicators']['adjclose'][0]['adjclose']
        for year in [2020,2022,2023,2024,2025,2026]:
            a=f[f.index.year==year];coverage.append(dict(provider='Yahoo',symbol=row.symbol,year=year,valid_close=int(a.close.notna().sum()),duplicate_dates=int(a.index.duplicated().sum()),missing_ohlcv=int(a[['open','high','low','close','volume']].isna().any(axis=1).sum()),invalid_ohlc_order=int(((a.high<a[['open','close','low']].max(axis=1))|(a.low>a[['open','close','high']].min(axis=1))).sum()),negative_volume=int(a.volume.lt(0).sum()),currency=meta.get('currency'),identity=meta.get('longName'),type=meta.get('instrumentType')))
        # Only original AAPL/MSFT common-claim comparisons. Not LSEG unit certification.
        if row.symbol in ('AAPL','MSFT'):
            ric=row.symbol+'.OQ';a=f[['close','adjclose']].join(prices[ric].rename('lseg')).dropna();a=a.loc[a.index>='2020-01-01'];ratio=a.close/a.lseg
            overlap.append(dict(symbol=row.symbol,rows=len(a),first=str(a.index.min().date()),last=str(a.index.max().date()),median_close_ratio=float(ratio.median()),max_absolute_relative_close_difference=float((ratio-1).abs().max()),max_close_return_difference=float((a.close.pct_change()-a.lseg.pct_change()).abs().max()),max_adjusted_return_difference=float((a.adjclose.pct_change()-a.lseg.pct_change()).abs().max()),currency_gate='Yahoo metadata USD;LSEG export-specific currency/unit certificate absent'))
        if row.symbol in ('AAPL','MSFT'):
            dates={pd.Timestamp(v['date'],unit='s',tz='UTC').tz_convert(meta['exchangeTimezoneName']).tz_localize(None).normalize() for v in g.get('events',{}).get('dividends',{}).values()}
            for metric,diff in [('close_relative_difference',a.close/a.lseg-1),('adjusted_vs_lseg_daily_return',a.adjclose.pct_change()-a.lseg.pct_change())]:
                for day in diff.abs().nlargest(3).index:discrepancies.append(dict(symbol=row.symbol,metric=metric,date=str(day.date()),difference=diff.at[day],reported_dividend_on_date=day in dates,interpretation='Dividend-convention difference' if day in dates else 'Pricing/rounding/adjustment-basis difference;not resolved by averaging'))
        summaries.append(dict(symbol=row.symbol,name=meta.get('longName'),type=meta.get('instrumentType'),currency=meta.get('currency'),events={k:len(v) for k,v in g.get('events',{}).items()},first_trade=meta.get('firstTradeDate')))
    if 'data' in locals() and data:
        a=pd.DataFrame(data);a['date']=pd.to_datetime(a.date);a=a.set_index('date');a=a.apply(pd.to_numeric,errors='coerce')
        yrow=q[q.provider.eq('Yahoo')&q.symbol.eq('AAPL')].iloc[0];yg=json.loads((ROOT/yrow.response_path).read_text())['chart']['result'][0]
        yy=pd.DataFrame({'close':yg['indicators']['quote'][0]['close'],'adjclose':yg['indicators']['adjclose'][0]['adjclose']},index=pd.to_datetime(yg['timestamp'],unit='s',utc=True).tz_convert(yg['meta']['exchangeTimezoneName']).tz_localize(None).normalize());a=a.join(yy,rsuffix='_yahoo').dropna(subset=['close','closeadj','close_yahoo','adjclose'])
        overlap.append(dict(symbol='AAPL_SHARADAR_VS_YAHOO',rows=len(a),first=str(a.index.min().date()),last=str(a.index.max().date()),median_close_ratio=float((a.close/a.close_yahoo).median()),max_absolute_relative_close_difference=float((a.close/a.close_yahoo-1).abs().max()),max_close_return_difference=float((a.close.pct_change()-a.close_yahoo.pct_change()).abs().max()),max_adjusted_return_difference=float((a.closeadj.pct_change()-a.adjclose.pct_change()).abs().max()),currency_gate='Sharadar documented USD/share;Yahoo metadata USD;independence of upstream feeds not established'))
        for year in [2020,2022,2023,2024,2025,2026]:
            part=a[a.index.year==year];coverage.append(dict(provider='SharadarPublicSample',symbol='AAPL',year=year,valid_close=len(part),duplicate_dates=int(part.index.duplicated().sum()),currency='USD (documented)',identity='AAPL public sample',type='EQUITY (sample,not historical ID certificate)'))
    pd.DataFrame(coverage).to_csv(OUT/'provider_coverage.csv',index=False);pd.DataFrame(overlap).to_csv(OUT/'provider_overlap.csv',index=False);(OUT/'provider_identity.json').write_text(json.dumps(summaries,indent=2))
    pd.DataFrame(discrepancies).to_csv(OUT/'discrepancy_cases.csv',index=False)
    print(q[['provider','symbol','http_status','observations','classification']].to_string(index=False));print('OVERLAP',overlap)

if __name__=='__main__':run()
