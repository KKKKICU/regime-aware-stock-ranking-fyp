"""Full-history acquisition, strict audit, and immutable snapshot promotion."""
from __future__ import annotations
import hashlib,json,os,platform,sys,time,uuid
from datetime import datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import exchange_calendars as xc
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1];DATA=Path(os.environ.get('STOCKLAB_DATA_ROOT',ROOT/'data'))
SYMBOLS=pd.read_csv(ROOT/'config/universe.csv').ticker.tolist()+['SPY']

def sessions(start,end):
    return xc.get_calendar('XNYS').sessions_in_range(pd.Timestamp(start),pd.Timestamp(end)).tz_localize(None)

def completed_session(now=None):
    now=now or datetime.now(ZoneInfo('America/New_York'))
    ny=now.astimezone(ZoneInfo('America/New_York'))
    eligible=pd.Timestamp(ny.date() if ny.hour>=18 else ny.date()-timedelta(days=1))
    return sessions(eligible-pd.Timedelta(days=14),eligible)[-1]

def normalize(raw,cutoff):
    if raw.empty:raise ValueError('empty response')
    x=raw.copy();x.index=pd.to_datetime(x.index).tz_localize(None).normalize();x=x.sort_index()
    if x.index.has_duplicates:raise ValueError('duplicate date')
    x=x.loc[x.index<=cutoff]
    if 'Adj Close' not in x:raise ValueError('Adj Close unavailable; no silent convention change')
    if x['Adj Close'].dropna().empty:raise ValueError('no adjusted closes')
    if (x['Adj Close'].dropna()<=0).any() or (~np.isfinite(x['Adj Close'].dropna())).any():raise ValueError('invalid adjusted close')
    if 'Volume' in x and (x.Volume.dropna()<0).any():raise ValueError('negative volume')
    if set(['Open','High','Low','Close']).issubset(x):
        o=x[['Open','High','Low','Close']]
        bad=(o.dropna()<=0).any(axis=1)|(o.Low>o.High)|(o.Open<o.Low)|(o.Open>o.High)|(o.Close<o.Low)|(o.Close>o.High)
        if bad.any():raise ValueError(f'invalid OHLC ordering/price: {int(bad.sum())} rows')
    cal=sessions(x.index.min(),x.index.max())
    if len(x.index.difference(cal)):raise ValueError('unexpected XNYS session')
    return x

def audit(ticker,raw,cutoff,meta,source='Yahoo via yfinance'):
    x=normalize(raw,cutoff);cal=sessions(x.index.min(),cutoff)
    warnings=[]
    if not raw.index.is_monotonic_increasing:warnings.append('provider dates not ascending; sorted in processing')
    if set(['Open','High','Low','Close']).issubset(x):
        bad=(x.Low>x.High)|(x.Open<x.Low)|(x.Open>x.High)|(x.Close<x.Low)|(x.Close>x.High)
        if bad.any():warnings.append(f'OHLC ordering: {int(bad.sum())} rows')
    factor=x['Adj Close']/x.Close if 'Close' in x else pd.Series(dtype=float)
    if not factor.empty and (factor.pct_change(fill_method=None).abs()>.1).any():warnings.append('adjustment factor change >10%; review events')
    r=x['Adj Close'].pct_change(fill_method=None)
    still=(x['Adj Close'].diff().abs()<1e-12)
    if still.rolling(5).sum().ge(5).any():warnings.append('five or more unchanged price sessions')
    if (r.abs()>.25).any():warnings.append(f'|adjusted return| >25%: {int((r.abs()>.25).sum())}')
    if x.index.max()<cutoff: warnings.append(f'stale last date {x.index.max().date()} vs completed {cutoff.date()}')
    return dict(ticker=ticker,source=source,first=str(x.index.min().date()),last=str(x.index.max().date()),rows=len(x),
                columns={c:str(t) for c,t in x.dtypes.items()},missing_values={c:int(n) for c,n in x.isna().sum().items()},
                duplicate_dates=0,unexpected_sessions=0,missing_sessions=int(len(cal.difference(x.index))),
                valid_adjusted_close=int(x['Adj Close'].notna().sum()),currency=meta.get('currency'),
                exchange=meta.get('exchangeName'),timezone=meta.get('exchangeTimezoneName'),
                company=meta.get('shortName'),
                dividends=int((x.get('Dividends',pd.Series(dtype=float)).fillna(0)!=0).sum()),
                splits=int((x.get('Stock Splits',pd.Series(dtype=float)).fillna(0)!=0).sum()),warnings=warnings)

def fetch_yahoo(ticker,start,end,maximum=False):
    import yfinance as yf
    obj=yf.Ticker(ticker)
    kwargs=dict(interval='1d',auto_adjust=False,actions=True,repair=False,keepna=True,
                prepost=False,raise_errors=True,timeout=8)
    for attempt in range(2):
        try:
            raw=obj.history(period='max',**kwargs) if maximum else obj.history(start=start,end=end,**kwargs)
            return raw,obj.get_history_metadata()
        except Exception as exc:
            if '429' in str(exc) or 'RateLimit' in type(exc).__name__:raise
            if attempt:raise
            time.sleep(2**attempt)

def _digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def current(root=None):
    root=Path(root or DATA)
    pointer=Path(root)/'current.json'
    if not pointer.exists():return None
    return Path(root)/'snapshots'/json.loads(pointer.read_text())['snapshot_id']

def load(root=None):
    root=Path(root or DATA)
    directory=current(root)
    if directory is None:return None,None
    manifest=json.loads((directory/'manifest.json').read_text())
    prices=pd.read_csv(directory/'processed'/'adjusted_close.csv',index_col=0,parse_dates=True)
    if _digest(directory/'processed'/'adjusted_close.csv')!=manifest['processed_sha256']:
        raise ValueError('snapshot hash mismatch')
    raw_digest=hashlib.sha256(''.join(f'{p.name}:{_digest(p)}' for p in sorted((directory/'raw').iterdir())).encode()).hexdigest()
    if raw_digest!=manifest['raw_sha256']:raise ValueError('raw snapshot hash mismatch')
    return prices,manifest

def promote(frames,metadata,root=None,cutoff=None,inject_failure=False):
    root=root or DATA
    root=Path(root);(root/'snapshots').mkdir(parents=True,exist_ok=True)
    cutoff=pd.Timestamp(cutoff or completed_session())
    reports={};failed=[]
    for ticker in SYMBOLS:
        if ticker not in frames:
            failed.append(dict(ticker=ticker,error='not provided'));continue
        try:
            meta=metadata.get(ticker,{})
            if meta.get('currency') not in (None,'USD'):raise ValueError(f'currency {meta["currency"]} is not USD')
            report=audit(ticker,frames[ticker],cutoff,meta,meta.get('source','Yahoo via yfinance'))
            if len(sessions(report['last'],cutoff))>5:raise ValueError(f'stale last observation {report["last"]}')
            reports[ticker]=report
        except Exception as exc:failed.append(dict(ticker=ticker,error=repr(exc)))
    passing=[s for s in SYMBOLS if s!='SPY' and s in reports]
    if 'SPY' not in reports or len(passing)<30:
        raise ValueError(f'promotion gate: SPY={"SPY" in reports}, stocks={len(passing)}; failures={failed[:4]}')
    cal=sessions('2010-01-01',cutoff)
    panel=pd.DataFrame(index=cal)
    for s in passing+['SPY']:
        x=normalize(frames[s],cutoff)
        panel[s]=x['Adj Close'].reindex(cal)
    if panel.SPY.dropna().empty:raise ValueError('no benchmark data')
    stage=root/'snapshots'/('.stage-'+uuid.uuid4().hex);(stage/'raw').mkdir(parents=True);(stage/'processed').mkdir()
    try:
        for s in passing+['SPY']:
            frames[s].to_csv(stage/'raw'/f'{s}.csv',float_format='%.12g',date_format='%Y-%m-%d')
        raw_digest=hashlib.sha256(''.join(f'{p.name}:{_digest(p)}' for p in sorted((stage/'raw').iterdir())).encode()).hexdigest()
        processed=stage/'processed'/'adjusted_close.csv'
        panel.to_csv(processed,float_format='%.12g',date_format='%Y-%m-%d')
        digest=_digest(processed);code_hash=_digest(Path(__file__))
        snapshot_id=hashlib.sha256((digest+raw_digest+code_hash).encode()).hexdigest()[:20]
        manifest=dict(snapshot_id=snapshot_id,processed_sha256=digest,raw_sha256=raw_digest,source='Yahoo via yfinance or declared CSV import',
            requested_start='2010-01-01',completed_session=str(cutoff.date()),passing=passing,excluded=failed,
            reports=reports,metadata=metadata,adjustment='Adj Close / preceding Adj Close - 1, no added dividend',
            calendar='exchange_calendars XNYS',versions={'python':sys.version.split()[0],'pandas':pd.__version__,
             'exchange_calendars':xc.__version__},code_sha256=code_hash)
        (stage/'manifest.json').write_text(json.dumps(manifest,indent=2,default=str))
        if _digest(processed)!=digest:raise RuntimeError('staging integrity failed')
        if inject_failure:raise RuntimeError('injected before-pointer failure')
        dest=root/'snapshots'/snapshot_id
        if dest.exists():
            import shutil;shutil.rmtree(stage)
            manifest=json.loads((dest/'manifest.json').read_text())
        else:os.replace(stage,dest)
        pointer_tmp=root/('.current-'+uuid.uuid4().hex)
        pointer_tmp.write_text(json.dumps({'snapshot_id':snapshot_id}))
        os.replace(pointer_tmp,root/'current.json')
        return manifest
    finally:
        if stage.exists():
            import shutil;shutil.rmtree(stage)

def acquire(root=None,fetcher=fetch_yahoo,now=None,symbols=SYMBOLS,pause=1.0):
    root=root or DATA
    import yfinance as yf
    cutoff=completed_session(now);end=str((cutoff+pd.Timedelta(days=1)).date())
    frames={};metadata={};failures=[];rate_limits=0
    for i,s in enumerate(symbols):
        if i:time.sleep(pause)
        try:
            raw,meta=fetcher(s,'2010-01-01',end,False)
            frames[s]=raw;metadata[s]=dict(meta or {},source='Yahoo via yfinance',yfinance_version=yf.__version__,requested_start='2010-01-01',
                end_exclusive=end,download_utc=datetime.now(ZoneInfo('UTC')).isoformat())
        except Exception as exc:
            failures.append(dict(ticker=s,error=repr(exc)))
            if '429' in str(exc) or 'RateLimit' in type(exc).__name__:
                rate_limits+=1
                if rate_limits>=2:break
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    (root/'last_attempt.json').write_text(json.dumps(dict(cutoff=str(cutoff.date()),failures=failures,
       attempted=list(metadata)+[x['ticker'] for x in failures],not_attempted=[s for s in symbols if s not in frames and s not in [x['ticker'] for x in failures]]),indent=2))
    return promote(frames,metadata,root,cutoff)

def import_csv(folder,root=None,cutoff=None):
    root=root or DATA
    """One {ticker}.csv per symbol; Date and Adj Close mandatory, optional Yahoo-style columns."""
    frames={};metadata={};folder=Path(folder)
    for s in SYMBOLS:
        path=folder/f'{s}.csv'
        if not path.exists():continue
        x=pd.read_csv(path,parse_dates=['Date']).set_index('Date')
        frames[s]=x;metadata[s]=dict(source=f'user CSV: {path.name}',currency=None,
                                   imported_utc=datetime.now(ZoneInfo('UTC')).isoformat())
    return promote(frames,metadata,root,cutoff)
