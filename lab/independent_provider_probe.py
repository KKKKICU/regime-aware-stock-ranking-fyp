"""Bounded read-only feasibility probes. Never inserts observations into project data."""
from pathlib import Path
import csv,hashlib,json,os,time,urllib.parse
from datetime import datetime,timezone
import requests
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'reports/independent_audit'
SYMBOLS=['AAPL','MSFT','META','FB','SPY','QQQ','SPLK','WBA','EA','JCI','LILAK']
KEYS=['APCA_API_KEY_ID','APCA_API_SECRET_KEY','ALPACA_API_KEY','ALPACA_SECRET_KEY','ALPHA_VANTAGE_API_KEY','ALPHAVANTAGE_API_KEY','NASDAQ_DATA_LINK_API_KEY','QUANDL_API_KEY','SHARADAR_API_KEY']


def credentials():
    values={k:os.environ[k] for k in KEYS if os.environ.get(k)}
    for name in ['.env','.env.local']:
        p=ROOT/name
        if p.is_file():
            for line in p.read_text().splitlines():
                key,sep,val=line.removeprefix('export ').partition('=')
                if sep and key.strip() in KEYS and val.strip():values.setdefault(key.strip(),val.strip().strip('\"\''))
    return values


def run():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');out=ROOT/'artifacts/independent_audit/providers'/stamp;out.mkdir(parents=True,exist_ok=False)
    keys=credentials();rows=[];session=requests.Session();session.headers['User-Agent']='StockRelationshipLab-EducationalAudit/1.0'
    def safe(x):
        x=str(x)
        for secret in keys.values():x=x.replace(secret,'[REDACTED]')
        return x
    def request(provider,symbol,url,params=None,headers=None,parser=None,classification=None):
        started=datetime.now(timezone.utc).isoformat();index=len(rows);rec=dict(provider=provider,symbol=symbol,requested_start='2020-01-01',requested_end='2026-10-07',timestamp_utc=started,url=url,parameters=safe(json.dumps({k:('[REDACTED]' if k.lower() in ('apikey','api_key') and v!='demo' else v) for k,v in (params or {}).items()})),authenticated=bool(headers or any(k.lower() in ('apikey','api_key') and v!='demo' for k,v in (params or {}).items())),http_status='',classification='Technical failure',observations=0,first_date='',last_date='',response_sha256='',response_path='',error='',rate_limit='',events=0)
        try:
            response=session.get(url,params=params,headers=headers,timeout=12)
            body=response.content;rec['http_status']=response.status_code;rec['response_sha256']=hashlib.sha256(body).hexdigest();rec['rate_limit']=json.dumps({k:v for k,v in response.headers.items() if 'ratelimit' in k.lower() or 'retry-after' in k.lower()})
            path=out/f'{index:03d}_{provider}_{symbol}.response';path.write_text(safe(response.text));rec['response_path']=str(path.relative_to(ROOT))
            if response.status_code==200:
                try:count,first,last,events=parser(response) if parser else (0,'','',0)
                except Exception as exc:count,first,last,events=0,'','',0;rec['error']=safe(type(exc).__name__+': '+str(exc))
                rec.update(observations=count,first_date=first,last_date=last,events=events)
                rec['classification']=('Authenticated access verified' if rec['authenticated'] else 'Public access verified') if count else 'Insufficient data'
                if not count:rec['error']=safe(response.text[:350])
            else:
                rec['error']=safe(response.text[:350]);rec['classification']='Authentication or user registration required' if response.status_code==401 else 'Free-tier limitation' if response.status_code==429 else 'Technical failure'
            if classification and not rec['observations']:rec['classification']=classification
        except requests.RequestException as exc:rec['error']=safe(type(exc).__name__+': '+str(exc))
        rows.append(rec);time.sleep(.25);return rec
    def yahoo(r):
        o=r.json()['chart'];g=o.get('result')
        if not g:return 0,'','',0
        g=g[0];p=g['indicators']['quote'][0]['close'];ts=g.get('timestamp',[]);valid=[t for t,v in zip(ts,p) if v is not None]
        dates=[datetime.fromtimestamp(t,timezone.utc).date().isoformat() for t in valid];events=sum(len(v) for v in g.get('events',{}).values())
        return len(dates),min(dates) if dates else '',max(dates) if dates else '',events
    import io
    def stooq(r):
        q=list(csv.DictReader(io.StringIO(r.text)));q=[x for x in q if x.get('Date') and x.get('Close') not in (None,'','N/D')]
        return len(q),min(x['Date'] for x in q) if q else '',max(x['Date'] for x in q) if q else '',0
    for symbol in SYMBOLS:
        result=request('Yahoo',symbol,f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}',dict(period1=1577836800,period2=1791331200,interval='1d',events='div,splits',includeAdjustedClose='true'),parser=yahoo)
        if result['http_status'] in (401,403,429) or result['http_status']=='':break
    for symbol in SYMBOLS:
        result=request('Stooq',symbol,'https://stooq.com/q/d/l/',dict(s=symbol.lower()+'.us',d1='20200101',d2='20261006',i='d'),parser=stooq)
        if result['http_status'] in (401,403,429) or result['http_status']=='':break
    aid=keys.get('APCA_API_KEY_ID',keys.get('ALPACA_API_KEY'));asecret=keys.get('APCA_API_SECRET_KEY',keys.get('ALPACA_SECRET_KEY'))
    def alpaca(r):
        q=r.json().get('bars') or [];return len(q),q[0]['t'] if q else '',q[-1]['t'] if q else '',0
    request('Alpaca','AAPL','https://data.alpaca.markets/v2/stocks/AAPL/bars',dict(timeframe='1Day',start='2020-08-24T00:00:00Z',end='2020-09-05T00:00:00Z',feed='iex',adjustment='raw',limit=100),headers={'APCA-API-KEY-ID':aid,'APCA-API-SECRET-KEY':asecret} if aid and asecret else None,parser=alpaca)
    av=keys.get('ALPHA_VANTAGE_API_KEY',keys.get('ALPHAVANTAGE_API_KEY','demo'))
    def alpha(r):
        o=r.json();q=o.get('Time Series (Daily)',{});return len(q),min(q) if q else '',max(q) if q else '',0
    for symbol in ['IBM','AAPL']:
        request('AlphaVantage',symbol,'https://www.alphavantage.co/query',dict(function='TIME_SERIES_DAILY',symbol=symbol,apikey=av),parser=alpha)
    qkey=keys.get('NASDAQ_DATA_LINK_API_KEY',keys.get('QUANDL_API_KEY'));params={'ticker':'AAPL','date.gte':'2020-08-24','date.lte':'2020-09-04'}
    if qkey:params['api_key']=qkey
    def nasdaq(r):
        q=r.json().get('datatable',{}).get('data',[]);return len(q),'','',0
    request('NasdaqDataLink','AAPL','https://data.nasdaq.com/api/v3/datatables/SHARADAR/SEP.json',params,parser=nasdaq)
    # Exercise installed wrapper independently of direct endpoint accessibility.
    import yfinance as yf
    for symbol in ['AAPL','MSFT']:
        start=datetime.now(timezone.utc).isoformat();rec=dict(provider='yfinance',symbol=symbol,timestamp_utc=start,url='yfinance.Ticker.history',requested_start='2020-08-24',requested_end='2020-09-05',classification='Technical failure',http_status='NOT_EXPOSED_BY_WRAPPER',observations=0,error='')
        try:
            q=yf.Ticker(symbol).history(start='2020-08-24',end='2020-09-05',auto_adjust=False,actions=True,raise_errors=True,timeout=12)
            rec.update(observations=len(q),first_date=str(q.index.min()),last_date=str(q.index.max()),classification='Public access verified' if len(q) else 'Insufficient data')
            p=out/f'yfinance_{symbol}.csv';q.to_csv(p);rec.update(response_path=str(p.relative_to(ROOT)),response_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        except Exception as exc:rec['error']=safe(type(exc).__name__+': '+str(exc))
        rows.append(rec)
        if rec['observations']==0:break
    cols=list(dict.fromkeys(k for row in rows for k in row));REPORT.mkdir(parents=True,exist_ok=True)
    with (REPORT/'PROVIDER_LIVE_TESTS.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=cols);writer.writeheader();writer.writerows(rows)
    manifest=dict(run=str(out.relative_to(ROOT)),started_utc=stamp,credential_names_present=sorted(keys),secret_values_recorded=False,sample_rule='security/data-case types independent of outcomes',unattempted_cases='Same-provider auth/rate-limit/connection failures stop further repeated requests. Wrapper HTTP statuses are not fabricated.',rows=len(rows),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (REPORT/'provider_run.json').write_text(json.dumps(manifest,indent=2))
    for r in rows:print(r['provider'],r['symbol'],r.get('http_status'),r['classification'],r['observations'])

if __name__=='__main__':run()
