"""LSEG workbook ingestion and auditable, fail-closed point-in-time membership.

RIC strings are opaque instrument keys. No ticker stripping, guessed aliases,
forward-filling, dividend fabrication or backward membership extrapolation.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, shutil, sqlite3
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from .data import ROOT, sessions, _digest

FILES = {
    'sp500_membership': 'S&P 500 package.xlsx',
    'ndx_membership': 'NASDAQ-100 package.xlsx',
    'sp500_prices': 'S&P500_PRICE.xlsx',
    'ndx_prices': 'NDX_PRICE.xlsx',
    'sp500_reference': 'S&P500 Action & Identity 1.xlsx',
    'ndx_reference': 'NDX_Sector & Action & Identity.xlsx',
    'benchmark': 'Benchmark.xlsx',
}


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, default=str, allow_nan=False))


def clean(value):
    if value is None or (isinstance(value, str) and value.strip() in ('', 'NULL', '#N/A', 'N/A')):
        return None
    return value


def number(value):
    value = clean(value)
    return float(value) if isinstance(value, (float, int)) and not isinstance(value, bool) and np.isfinite(value) else None


def date_value(value):
    return pd.Timestamp(value).strftime('%Y-%m-%d') if isinstance(value, (datetime, pd.Timestamp)) else None


def formula_dates(formula):
    return {k: v for k, v in re.findall(r'(SDate|EDate)=(\d{4}-\d{2}-\d{2})', str(formula))}


def workbook_meta(path):
    book = load_workbook(path, read_only=True, data_only=False)
    result = {}
    for sheet in book:
        first = next(sheet.values, ())
        result[sheet.title] = dict(rows=sheet.max_row, columns=sheet.max_column,
            formulas={str(i): v for i, v in enumerate(first) if isinstance(v, str) and v.startswith('=')})
    book.close()
    return result


def import_workbooks(source, destination=None):
    source = Path(source)
    hashes = {name: _digest(source / name) for name in FILES.values()}
    dataset_id = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:20]
    root = Path(destination) if destination else ROOT / 'data' / 'lseg' / 'snapshots'
    out = root / dataset_id
    if (out / 'manifest.json').exists():
        meta = json.loads((out / 'manifest.json').read_text())
        if meta.get('status') == 'IMPORTED':
            required={**{'raw/'+f:h for f,h in meta['raw_sha256'].items()},**meta['processed_sha256']}
            missing=[f for f in required if not (out/f).exists()]
            if missing:
                # Rehydrate Git-ignored local files without replacing any extant evidence.
                rebuilt=import_workbooks(source,root/('_rehydrate_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')))
                for f in missing:
                    if _digest(rebuilt/f)!=required[f]:raise ValueError(f'Rebuilt hash differs for {f}; both snapshots preserved')
                for f in missing:
                    (out/f).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(rebuilt/f,out/f)
            verify_snapshot(out)
            return out
        raise ValueError(f'Incomplete import preserved at {out}; inspect before retrying')
    out.mkdir(parents=True, exist_ok=False)
    (out / 'raw').mkdir()
    meta = dict(dataset_id=dataset_id, status='IMPORTING', source=str(source),
        imported_utc=datetime.now(timezone.utc).isoformat(), raw_sha256=hashes, sheets={})
    dump(out / 'manifest.json', meta)
    db = sqlite3.connect(out / 'staging.sqlite')
    db.execute('CREATE TABLE prices (market TEXT, ric TEXT, date TEXT, close REAL, volume REAL, capitalization REAL, file TEXT, sheet TEXT, row INTEGER, block INTEGER, in_requested_range INTEGER)')
    db.execute('CREATE TABLE reference (market TEXT, kind TEXT, ric TEXT, value1 TEXT, value2 TEXT, value3 TEXT, file TEXT, sheet TEXT, row INTEGER)')
    db.execute('CREATE TABLE benchmark (ric TEXT, date TEXT, field TEXT, value REAL, sheet TEXT, row INTEGER)')
    members=[]; events=[]; blanks=[]
    for role, name in FILES.items():
        print('Importing', name, flush=True)
        target=out/'raw'/name; shutil.copy2(source/name, target)
        if _digest(target)!=hashes[name]:raise ValueError('source changed during import')
        details=workbook_meta(target);meta['sheets'][name]=details
        book=load_workbook(target, read_only=True, data_only=True)
        market='sp500' if role.startswith('sp500') else 'ndx'
        for sheet in book:
            metadata=details[sheet.title];formulas=metadata['formulas']
            rows=sheet.iter_rows(values_only=True);header=next(rows, ())
            if role.endswith('membership'):
                dates=formula_dates(formulas.get('0',''))
                if 'SDate' not in dates:raise ValueError('Membership export lacks a dated query')
                is_event='CHANGES' in sheet.title
                seen=0
                for n,row in enumerate(rows,2):
                    if n<4:continue
                    ric=clean(row[2] if is_event else row[1])
                    if ric is None:continue
                    seen+=1
                    common=dict(market=market,ric=str(ric),file=name,sheet=sheet.title,row=n)
                    if is_event:
                        date=date_value(row[1]);change=clean(row[4])
                        if not date or change not in ('Joiner','Leaver'):raise ValueError(f'Invalid event {common}')
                        events.append(dict(common,date=date,change=change,name=clean(row[3])))
                    else:members.append(dict(common,date=dates['SDate'],name=clean(row[2])))
                if seen==0:blanks.append(dict(file=name,sheet=sheet.title,query=dates))
            elif role.endswith('prices') and sheet.title.isdigit():
                blocks=[i-1 for i,v in enumerate(header) if v=='Price Close']
                if not blocks:raise ValueError('Price sheet without recognised blocks')
                ranges={i:formula_dates(formulas.get(str(i),'')) for i in blocks}
                batch=[]
                for n,row in enumerate(rows,2):
                    for i in blocks:
                        ric=clean(row[i])
                        if ric is None:continue
                        date=date_value(row[i+2]);bounds=ranges[i]
                        inside=bool(date and bounds.get('SDate','')<=date<=bounds.get('EDate','9999'))
                        batch.append((market,str(ric),date,number(row[i+1]),number(row[i+3]),number(row[i+4]),name,sheet.title,n,i,int(inside)))
                    if len(batch)>=10000:
                        db.executemany('INSERT INTO prices VALUES (?,?,?,?,?,?,?,?,?,?,?)',batch);batch=[]
                db.executemany('INSERT INTO prices VALUES (?,?,?,?,?,?,?,?,?,?,?)',batch);db.commit()
            elif role.endswith('reference') and header and len(header)>1:
                kind={'Company Common Name':'identity','Corporate Change Event Type':'action','GICS Sector Name':'sector'}.get(header[1])
                if not kind:continue
                batch=[]
                for n,row in enumerate(rows,2):
                    ric=clean(row[0])
                    if ric is None:continue
                    values=[clean(v) for v in row[1:4]]
                    values += [None]*(3-len(values))
                    batch.append((market,kind,str(ric),*[str(v) if v is not None else None for v in values],name,sheet.title,n))
                    if len(batch)>=10000:
                        db.executemany('INSERT INTO reference VALUES (?,?,?,?,?,?,?,?,?)',batch);batch=[]
                db.executemany('INSERT INTO reference VALUES (?,?,?,?,?,?,?,?,?)',batch);db.commit()
            elif role=='benchmark':
                batch=[]
                for n,row in enumerate(rows,2):
                    if clean(row[0]) is not None:batch.append((row[0],date_value(row[1]),header[2],number(row[2]),sheet.title,n))
                db.executemany('INSERT INTO benchmark VALUES (?,?,?,?,?,?)',batch);db.commit()
        book.close()
    db.execute('CREATE INDEX price_key ON prices(market,ric,date)');db.commit();db.close()
    pd.DataFrame(members).to_csv(out/'membership_snapshots.csv',index=False)
    pd.DataFrame(events).to_csv(out/'membership_events.csv',index=False)
    meta.update(status='IMPORTED',empty_membership_exports=blanks,
        processed_sha256={f:_digest(out/f) for f in ['staging.sqlite','membership_snapshots.csv','membership_events.csv']})
    dump(out/'manifest.json',meta)
    return out


def verify_snapshot(path):
    path=Path(path);m=json.loads((path/'manifest.json').read_text())
    for f,h in m['raw_sha256'].items():
        if _digest(path/'raw'/f)!=h:raise ValueError(f'Raw input hash mismatch: {f}')
    for f,h in m['processed_sha256'].items():
        if _digest(path/f)!=h:raise ValueError(f'Processed hash mismatch: {f}')
    return m


class Membership:
    """Half-open intervals [join, leave); events effective on their stated date.

    Events describe historical effective membership, not announcement-time knowledge.
    Ambiguous event sequences are reported, never repaired using later snapshots.
    """
    def __init__(self, intervals, start, end, issues=None):
        self.intervals=intervals.copy();self.start=pd.Timestamp(start);self.end=pd.Timestamp(end)
        self.issues=issues or []
        for col in ['join','leave']:self.intervals[col]=pd.to_datetime(self.intervals[col])

    def members(self,date):
        date=pd.Timestamp(date)
        if not self.start<=date<=self.end:raise ValueError('Date outside supported membership history')
        t=self.intervals
        return set(t.loc[(t['join']<=date)&(t.leave.isna()|(date<t.leave)),'ric'])

    def require_valid(self):
        if self.issues:raise ValueError(f'Unreconciled membership: {len(self.issues)} issues')
        return self


def reconstruct_membership(snapshots,events,end):
    snapshots=snapshots.copy();events=events.copy()
    snapshots['date']=pd.to_datetime(snapshots.date);events['date']=pd.to_datetime(events.date)
    start=snapshots.date.min();base=snapshots.loc[snapshots.date==start]
    active={ric:start for ric in base.ric};intervals=[];issues=[]
    for _,r in snapshots[snapshots.duplicated(['date','ric'],keep=False)].iterrows():
        issues.append(dict(type='duplicate_snapshot_member',date=str(r.date),ric=r.ric))
    duplicate=events.duplicated(['date','ric','change'],keep=False)
    for _,r in events[duplicate].iterrows():issues.append(dict(type='duplicate_event',date=str(r.date),ric=r.ric,change=r.change))
    events=events.drop_duplicates(['date','ric','change'])
    for (date,ric),g in events.groupby(['date','ric']):
        if g.change.nunique()>1:issues.append(dict(type='conflicting_same_date_events',date=str(date),ric=ric))
    for date,g in events[(events.date>start)&(events.date<=pd.Timestamp(end))].sort_values(['date','ric','change']).groupby('date'):
        for r in g.itertuples():
            if r.change=='Joiner':
                if r.ric in active:issues.append(dict(type='join_while_active',date=str(date),ric=r.ric))
                else:active[r.ric]=date
            elif r.change=='Leaver':
                if r.ric not in active:issues.append(dict(type='leave_while_inactive',date=str(date),ric=r.ric))
                else:intervals.append(dict(ric=r.ric,join=active.pop(r.ric),leave=date))
            else:raise ValueError('Unknown membership event')
    intervals.extend(dict(ric=ric,join=date,leave=pd.NaT) for ric,date in active.items())
    result=Membership(pd.DataFrame(intervals),start,end,issues)
    checkpoints=[]
    for date,g in snapshots.groupby('date'):
        expected=set(g.ric);actual=result.members(date)
        checkpoints.append(dict(date=str(date),reported=len(expected),reconstructed=len(actual),
            missing=sorted(expected-actual),extra=sorted(actual-expected)))
        if expected!=actual:issues.append(dict(type='checkpoint_mismatch',**checkpoints[-1]))
    return result,checkpoints


def normalized_prices(db,market):
    """Identical duplicate observations collapse. Conflicting close values quarantine the key."""
    query='SELECT ric,date,MIN(close) AS low,MAX(close) AS high,COUNT(*) AS rows,\n       SUM(close IS NULL OR close<=0) AS invalid FROM prices\n       WHERE market=? AND date IS NOT NULL AND in_requested_range=1 GROUP BY ric,date'
    records=pd.read_sql_query(query,db,params=(market,))
    records['valid']=(records.low==records.high)&(records.low>0)&(records.invalid==0)
    good=records[records.valid]
    matrix=good.pivot(index='date',columns='ric',values='low')
    matrix.index=pd.to_datetime(matrix.index)
    return matrix.sort_index(),records


def audit_dataset(snapshot,out):
    """Execute the data gate and retain diagnostics even when research is blocked."""
    snapshot=Path(snapshot);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    meta=verify_snapshot(snapshot)
    db=sqlite3.connect(f'file:{snapshot / "staging.sqlite"}?mode=ro',uri=True)
    snapshots=pd.read_csv(snapshot/'membership_snapshots.csv')
    events=pd.read_csv(snapshot/'membership_events.csv')
    benchmark=pd.read_sql_query('SELECT * FROM benchmark',db)
    benchmark.to_csv(out/'benchmark_observations.csv.gz',index=False)
    summary=dict(dataset_id=meta['dataset_id'],markets={},benchmark={})
    for (ric,field),g in benchmark.groupby(['ric','field']):
        summary['benchmark'][ric+' '+field]=dict(rows=len(g),numeric=int(g.value.notna().sum()),first=g.date.min(),last=g.date.max())
    for market,ric in [('sp500','.SPX'),('ndx','.NDX')]:
        folder=out/market;folder.mkdir(exist_ok=True)
        ss=snapshots[snapshots.market==market];ee=events[events.market==market]
        membership,checkpoints=reconstruct_membership(ss,ee,'2026-10-01')
        membership.intervals.to_csv(folder/'membership_intervals.csv',index=False)
        dump(folder/'membership_issues.json',membership.issues);dump(folder/'checkpoints.json',checkpoints)
        prices,keys=normalized_prices(db,market)
        keys.loc[(~keys.valid)|(keys.rows>1)].to_csv(folder/'duplicate_or_invalid_price_keys.csv.gz',index=False)
        all_dates=sessions(prices.index.min(),prices.index.max())
        off_session=prices.loc[~prices.index.isin(all_dates)]
        off_session.dropna(how='all').to_csv(folder/'off_session_observations.csv.gz')
        prices=prices.reindex(all_dates)
        prices.to_csv(folder/'unverified_price_close.csv.gz')
        refs=pd.read_sql_query('SELECT * FROM reference WHERE market=?',db,params=(market,))
        for kind,g in refs.groupby('kind'):g.to_csv(folder/f'{kind}.csv.gz',index=False)
        identity=refs[refs.kind=='identity'].drop_duplicates(['ric','value1','value2','value3'])
        alias=identity[identity.value2.notna() & identity.duplicated('value2',keep=False)]
        alias.to_csv(folder/'ambiguous_ticker_aliases.csv',index=False)
        member_rics=set(ss.ric)|set(ee.ric)
        coverage=[]
        for s in sorted(member_rics):
            series=prices[s] if s in prices else pd.Series(dtype=float)
            good=series.dropna()
            coverage.append(dict(ric=s,dead_ric='^' in s,has_identity=s in set(identity.ric),
                observations=len(good),first=str(good.index.min()) if len(good) else None,
                last=str(good.index.max()) if len(good) else None,
                interior_missing=int(series.loc[good.index.min():good.index.max()].isna().sum()) if len(good) else None))
        pd.DataFrame(coverage).to_csv(folder/'security_coverage.csv',index=False)
        b=benchmark[(benchmark.ric==ric)&(benchmark.field=='Price Close')].dropna(subset=['value'])
        benchmark_keys=b.groupby('date').value.agg(['min','max','count'])
        benchmark_keys.to_csv(folder/'benchmark_key_audit.csv')
        benchmark_conflicts=int((benchmark_keys['min']!=benchmark_keys['max']).sum())
        benchmark_keys=benchmark_keys[benchmark_keys['min']==benchmark_keys['max']]
        b=pd.Series(benchmark_keys['min'].to_numpy(),index=pd.to_datetime(benchmark_keys.index)).reindex(all_dates)
        prices[ric]=b
        # Diagnostics only: these price-close features are never promoted as total-return inputs.
        from .engine import feature_frame
        states=[];frames=[]
        for d in prices.groupby(prices.index.to_period('M')).tail(1).index:
            if not membership.start<=d<=membership.end:continue
            if d!=sessions(d.to_period('M').start_time,d.to_period('M').end_time.normalize())[-1]:continue
            names=membership.members(d)
            f=feature_frame(prices,d,benchmark=ric,candidates=names)
            if not f.empty:
                f['decision']=d;f['input_status']='UNVERIFIED_PRICE_CLOSE_DIAGNOSTIC';frames.append(f.reset_index())
            hist=prices.loc[:d].tail(253)
            for s in sorted(member_rics):
                present=s in names;available=s in prices and pd.notna(prices.at[d,s])
                states.append(dict(decision=d,ric=s,index_member=present,price_available=bool(available),
                    feature_history_complete=bool(s in hist and len(hist)==253 and hist[s].notna().all()),
                    feature_calculable=bool(s in f.index),identity_available=s in set(identity.ric),
                    tradeability='UNVERIFIED',research_eligible=False,
                    reason='return convention and membership reconciliation gate not passed'))
        pd.DataFrame(states).to_csv(folder/'monthly_eligibility.csv.gz',index=False)
        panel=pd.concat(frames,ignore_index=True) if frames else pd.DataFrame()
        panel.to_csv(folder/'diagnostic_feature_panel.csv.gz',index=False)
        r=prices.pct_change(fill_method=None)
        extreme=r.stack();extreme=extreme[extreme.abs()>.40].rename('price_close_return').reset_index()
        extreme.to_csv(folder/'extreme_price_returns.csv',index=False)
        counts=db.execute('SELECT COUNT(*),SUM(in_requested_range=0),SUM(date IS NULL),SUM(close IS NULL) FROM prices WHERE market=?',(market,)).fetchone()
        actions=refs[refs.kind=='action']
        blockers=['TR.PriceClose export has no verified total-return convention or dividend cash-flow history',
            'Benchmark total-return export has no usable values; price index is not SPY/QQQ total return',
            'No dated permanent security identifiers, RIC succession or merger/delisting proceeds mapping',
            'Corporate-action descriptions do not provide a complete auditable return adjustment ledger']
        if membership.issues:blockers.append(f'Membership reconstruction has {len(membership.issues)} unresolved event/checkpoint issues')
        missing=sorted(member_rics-set(prices.columns))
        if missing:blockers.append(f'{len(missing)} membership RICs have no valid in-range price observations')
        if (~keys.valid).any():blockers.append(f'{int((~keys.valid).sum())} invalid or conflicting date/RIC price keys quarantined')
        coverage_frame=pd.DataFrame(coverage)
        report=dict(status='BLOCKED',start=str(membership.start.date()),end=str(membership.end.date()),
            membership_rics=len(member_rics),price_rics=len(prices.columns)-1,price_rows=int(counts[0]),
            out_of_requested_range_rows=int(counts[1]),null_date_rows=int(counts[2]),null_close_rows=int(counts[3]),
            duplicate_price_keys=int((keys.rows>1).sum()),invalid_price_keys=int((~keys.valid).sum()),
            identity_rics=int(identity.ric.nunique()),missing_identity_rics=sorted(member_rics-set(identity.ric)),
            dead_membership_rics=sum('^' in s for s in member_rics),missing_price_rics=missing,
            securities_with_interior_gaps=int((coverage_frame.interior_missing.fillna(0)>0).sum()),
            action_rows=len(actions),action_rows_with_ex_date=int(actions.value3.notna().sum()),
            sector_rows=int((refs.kind=='sector').sum()),sector_status='Undated labels only; not PIT sectors',
            benchmark_missing_sessions=int(b.isna().sum()),benchmark_conflicting_keys=benchmark_conflicts,diagnostic_feature_rows=len(panel),
            membership_issues=len(membership.issues),extreme_price_returns=len(extreme),blockers=blockers)
        dump(folder/'audit.json',report);summary['markets'][market]=report
        print(market,json.dumps(report),flush=True)
    db.close();dump(out/'audit.json',summary)
    return summary


def attribution_from_ledger(daily):
    """Additive wealth-unit attribution, including costs; not summed percentage returns."""
    columns=[c for c in daily if c.startswith('contrib_')]
    previous=daily.equity.shift(1).fillna(1.)
    dollars=daily[columns].fillna(0).mul(previous,axis=0)
    np.testing.assert_allclose(dollars.sum(axis=1),daily.equity-previous,rtol=0,atol=1e-9)
    totals=dollars.sum().rename('wealth_contribution').to_frame()
    totals.index=totals.index.str.removeprefix('contrib_');totals.index.name='security'
    totals=totals.sort_values('wealth_contribution',ascending=False)
    stocks=totals.drop(index=['COST','CASH'],errors='ignore').wealth_contribution
    positive=stocks[stocks>0];denom=float(positive.sum())
    summary=dict(terminal_wealth=float(daily.equity.iloc[-1]),net_gain=float(daily.equity.iloc[-1]-1),
        attribution_sum=float(totals.wealth_contribution.sum()),positive_contributors=int((stocks>0).sum()),
        negative_contributors=int((stocks<0).sum()),unique_contributors=len(stocks),
        top_one_share_positive_profit=float(positive.head(1).sum()/denom) if denom else None,
        top_five_share_positive_profit=float(positive.head(5).sum()/denom) if denom else None,
        interpretation='Realized additive profit concentration in the original wealth path; not a counterfactual exclusion backtest')
    return totals,summary


def require_research_ready(audit,market):
    report=audit['markets'][market]
    if report['status']!='PASS' or report['blockers']:
        raise ValueError('; '.join(report['blockers']))


def run_pipeline(source):
    """Integrated research entry point: ingest, audit, verify gates, record every requested stage."""
    from .research import source_hash
    import subprocess,sys
    snapshot=import_workbooks(source)
    out=ROOT/'artifacts'/'lseg_runs'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False)
    meta=dict(status='RUNNING',dataset_id=snapshot.name,source_sha256=source_hash(),
        git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        command=' '.join(sys.argv),snapshot=str(snapshot.relative_to(ROOT)),
        configuration=dict(top=10,cost_bps=[0,5,10,25],features='unchanged compact eight',
            minimum_purged_training_months=60,validation_months=12,
            membership_interval='[join,leave)',membership_before_anchor='unsupported',
            price_conflict_policy='quarantine',missing_price_policy='no fill, no future-survival filtering'))
    dump(out/'manifest.json',meta)
    try:
        audit=audit_dataset(snapshot,out)
        stages=[]
        for market in ['sp500','ndx']:
            for stage in ['benchmark','equal_weight','momentum','heuristic','elastic_fixed','elastic_adaptive','lambdamart','allocation','exposure']:
                try:require_research_ready(audit,market)
                except ValueError as exc:stages.append(dict(market=market,stage=stage,status='BLOCKED',reason=str(exc)))
        pd.DataFrame(stages).to_csv(out/'stage_status.csv',index=False)
        # Fixed-sample comparison remains a distinct data source, never substituted for new results.
        from .ui_data import runs_for_snapshot
        from .data import load
        _,old=load();runs=runs_for_snapshot(ROOT,old)
        old_results=[]
        for stage in ['elastic','lambdamart','allocation','exposure']:
            parent=runs[stage]['path'];metrics=pd.read_csv(parent/'metrics.csv',index_col=0)
            for key,row in metrics[metrics.index.str.endswith('_10bps')].iterrows():
                old_results.append(dict(experiment='old_fixed_sample',stage=stage,strategy=key,**row.to_dict()))
        pd.DataFrame(old_results).to_csv(out/'old_fixed_sample_metrics.csv',index=False)
        daily=pd.read_csv(runs['lambdamart']['path']/'lambdamart_10bps_daily.csv',index_col=0,parse_dates=True)
        totals,concentration=attribution_from_ledger(daily)
        totals.to_csv(out/'old_lambdamart_attribution.csv');dump(out/'old_lambdamart_concentration.json',concentration)
        lines=['# LSEG historical-universe integration','',f'Dataset: `{snapshot.name}`.',
            '', 'Stage 0 executed. Both historical-universe research branches are BLOCKED. No new validated model performance is reported.',
            'Raw price-close feature panels are diagnostics, not certified total-return features. No data source was substituted.','']
        for market,r in audit['markets'].items():
            lines += [f'## {market}',f"Membership RICs: {r['membership_rics']}; imported price RICs: {r['price_rics']}; diagnostic feature rows: {r['diagnostic_feature_rows']}.",
                f"Membership issues: {r['membership_issues']}; missing price RICs: {len(r['missing_price_rics'])}; dead membership RICs: {r['dead_membership_rics']}.",'']
            lines += ['- '+reason for reason in r['blockers']]+['']
        lines += ['## Old versus new',
            'The original fixed-sample results remain in their original run directories; their metrics are copied here with explicit old_fixed_sample labels.',
            'S&P 500 PIT: no validated result. Nasdaq-100 PIT: no validated result. Whether LambdaMART retains its advantage is unresolved, not negative or positive evidence.',
            '', '## Prior LambdaMART profit concentration',
            f"Old terminal wealth: {concentration['terminal_wealth']:.6f}. Top one and top five shares of positive additive profit: {concentration['top_one_share_positive_profit']:.2%}, {concentration['top_five_share_positive_profit']:.2%}.",
            'This measures the realized old wealth path; removing winners would require a separate registered counterfactual. It is not evidence from the new historical universe.',
            '', '## Required data corrections',
            'Export dated permanent instrument/share-class IDs and RIC predecessor/successor mappings; resolve duplicated CB.N/JCI.N/DD.N in the 2015 S&P snapshot and reconcile checkpoint differences.',
            'Supply verified total-return histories or a complete dividend/split/distribution/merger/delisting ledger with currency and adjustment conventions, including departed members; supply a compatible total-return benchmark.',
            'Provide explicit membership effective dates and clarify whether source timestamps are effective dates or announcements. Sector labels without observation/effective dates remain descriptive only.',
            'Earlier history is required to reproduce the old 2018 training start; otherwise the unchanged 60+12-month requirement must move the test start forward and old results must be matched to that period.']
        (out/'REPORT.md').write_text('\n'.join(lines)+'\n')
        meta.update(status='AUDITED_BLOCKED',audit_sha256=_digest(out/'audit.json'),stages=stages,
            artifacts_sha256={str(f.relative_to(out)):_digest(f) for f in sorted(out.rglob('*')) if f.is_file() and f.name!='manifest.json'})
        dump(ROOT/'data'/'lseg'/'latest_audit.json',dict(path=str(out.relative_to(ROOT)),dataset_id=snapshot.name))
    except Exception as exc:
        import traceback
        meta.update(status='FAILED',error=repr(exc));(out/'failure.txt').write_text(traceback.format_exc());raise
    finally:
        meta['finished_utc']=datetime.now(timezone.utc).isoformat();dump(out/'manifest.json',meta)
    print(out,flush=True)
    return out


def observed_membership(snapshot,market,out):
    """Use only a snapshot or event dated on/before the decision.

    Snapshot resets are explicit evidence updates, never backdated. Source-name
    corrections below distinguish known predecessor rows from successor RICs.
    Unexplained missing join/leave events remain an acknowledged coverage limit.
    """
    ss=pd.read_csv(Path(snapshot)/'membership_snapshots.csv');ss=ss[ss.market==market].copy()
    ev=pd.read_csv(Path(snapshot)/'membership_events.csv');ev=ev[ev.market==market].copy()
    corrections=[]
    fixes={('sp500','2015-12-31','CB.N','CHUBB ORD'):'CB.N^A16',
        ('sp500','2015-12-31','JCI.N','JOHNSON CONTROLS ORD'):'JCI.N^I16',
        ('sp500','2015-12-31','DD.N','DOW CHEMICAL ORD'):'DOW.N^I17',
        ('sp500','2015-12-31','DD.N','EI D P DE NEMOUR ORD'):'DD.N^I17',
        ('sp500','2015-12-31','FTI.N','FMC TECHNOLOGIES ORD'):'FTI.N^A17',
        ('ndx','2016-12-31','LILA.OQ','LIBERTY GLOBAL'):'LILA.OQ^A18',
        ('ndx','2016-12-31','LILAK.OQ','LIBERTY GLOBAL LILAC CL C ORD WI'):'LILAK.OQ^A18',
        ('ndx','2017-12-31','LILA.OQ','LIBERTY GLOBAL'):'LILA.OQ^A18',
        ('ndx','2017-12-31','LILAK.OQ','LIBERTY GLOBAL LILAC CL C ORD WI'):'LILAK.OQ^A18'}
    for i,r in ss.iterrows():
        key=(market,r.date,r.ric,r['name'])
        if key in fixes:
            replacement=fixes[key]
            if replacement not in set(ev.ric):raise ValueError('Correction not supported by event RIC')
            corrections.append(dict(type='predecessor_name_reconciliation',date=r.date,old=r.ric,new=replacement,
                source_sheet=r.sheet,source_row=int(r.row),name=r['name'],basis='snapshot company name and historical leaver RIC; provisional without permanent ID'))
            ss.at[i,'ric']=replacement
    # HST appears twice under identical company name in the first snapshot.
    dup=ss[(ss.date=='2015-12-31')&(ss.ric=='HST.N')]
    if market=='sp500' and len(dup) and ((ss.date=='2015-12-31')&(ss.ric=='HST.OQ')).any():
        ss=ss.drop(dup.index);corrections.append(dict(type='duplicate_company_snapshot',date='2015-12-31',old='HST.N',new='HST.OQ',basis='identical snapshot name; retain Nasdaq RIC also listed on same dated snapshot'))
    ss['date']=pd.to_datetime(ss.date);ev['date']=pd.to_datetime(ev.date)
    start=ss.date.min();end=pd.Timestamp('2026-10-01');active={};intervals=[];changes=[]
    for date in sorted(set(ss.date)|set(ev.loc[ev.date>=start,'date'])):
        if date>end:continue
        # Same-day temporary join+leave has no closing membership; process join then leave.
        for row in ev[ev.date==date].sort_values(['ric','change']).itertuples():
            ric=row.ric
            if row.change=='Joiner':
                if ric not in active:active[ric]=date
                else:changes.append(dict(date=str(date),type='redundant_join',ric=ric))
            else:
                if ric not in active:
                    # Only an exchange-suffix change with an identical root and no dead suffix.
                    matches=[x for x in active if '^' not in ric and '^' not in x and x.split('.')[0]==ric.split('.')[0]]
                    if len(matches)==1:
                        ric=matches[0];changes.append(dict(date=str(date),type='exchange_alias_leave',ric=ric,event_ric=row.ric))
                if ric in active:
                    joined=active.pop(ric)
                    if joined<date:intervals.append(dict(ric=ric,join=joined,leave=date))
                else:changes.append(dict(date=str(date),type='unmatched_leave',ric=row.ric))
        if (ss.date==date).any():
            expected=set(ss.loc[ss.date==date,'ric'])
            for ric in sorted(set(active)-expected):
                joined=active.pop(ric)
                if joined<date:intervals.append(dict(ric=ric,join=joined,leave=date))
                changes.append(dict(date=str(date),type='dated_snapshot_removal',ric=ric))
            for ric in sorted(expected-set(active)):
                active[ric]=date
                if date!=start:changes.append(dict(date=str(date),type='dated_snapshot_addition',ric=ric))
    intervals.extend(dict(ric=s,join=d,leave=pd.NaT) for s,d in active.items())
    m=Membership(pd.DataFrame(intervals),start,end)
    # Validate the reconstruction mechanically against every supplied dated observation.
    for date,g in ss.groupby('date'):
        if m.members(date)!=set(g.ric):raise ValueError('Snapshot evidence mismatch after reconstruction')
    Path(out).mkdir(exist_ok=True,parents=True)
    m.intervals.to_csv(Path(out)/'observed_membership_intervals.csv',index=False)
    dump(Path(out)/'membership_reconciliation.json',dict(corrections=corrections,updates=changes,
        status='PROVISIONAL_OBSERVED_HISTORY',limitation='Unknown event gaps between dated snapshots cannot be reconstructed exactly; snapshot updates are not backdated'))
    return m


def run_price_study(source,audit_path=None):
    """User-authorized price-close study, separate from prior total-return experiments."""
    from . import research as research
    from .engine import decisions,ranking,simulate,metrics
    from .data import load
    from .ui_data import runs_for_snapshot
    import traceback,sys
    snapshot=import_workbooks(source)
    out=ROOT/'artifacts'/'lseg_runs'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    meta=dict(status='RUNNING',dataset_id=snapshot.name,source_sha256=research.source_hash(),command=' '.join(sys.argv),
        return_convention='LSEG TR.PriceClose changes only; no dividends added; adjustment conventions unverified',
        membership_status='PROVISIONAL_OBSERVED_HISTORY',configuration=dict(top=10,costs=[0,5,10,25],training_groups_min=60,validation_groups=12,
        end='2026-01-31',benchmark='.SPX price index; .NDX price index additionally for Nasdaq',
        features='unchanged formulas; price-close inputs and .SPX price proxy replace adjusted stocks/SPY',
        missing_labels='exclude only from matured training and diagnostic outcomes; never exclude future-missing candidates from prediction',
        snapshot_updates='effective on snapshot date only, never backdated'))
    dump(out/'manifest.json',meta)
    try:
        if audit_path:
            audit_path=Path(audit_path)
            audit=json.loads((audit_path/'audit.json').read_text())
            if audit['dataset_id']!=snapshot.name:raise ValueError('Audit dataset mismatch')
            meta['audit_source']=str(audit_path);meta['audit_sha256']=_digest(audit_path/'audit.json')
            meta['reused_price_lineage']=verify_audit_prices(snapshot,audit_path)
        else:
            audit_path=out/'audit';audit=audit_dataset(snapshot,audit_path)
        panels={m:pd.read_csv(audit_path/m/'unverified_price_close.csv.gz',index_col=0,parse_dates=True) for m in ['sp500','ndx']}
        a,b=panels['sp500'],panels['ndx'];common=a.columns.intersection(b.columns)
        overlap=a[common].notna()&b[common].notna();conflicts=overlap & ~np.isclose(a[common],b[common],rtol=1e-10,atol=1e-10,equal_nan=True)
        pooled=a.combine_first(b)
        conflict_rows=[]
        for s in common:
            for d in conflicts.index[conflicts[s]]:
                conflict_rows.append(dict(date=d,ric=s,sp500=a.at[d,s],ndx=b.at[d,s]));pooled.at[d,s]=np.nan
        pd.DataFrame(conflict_rows,columns=['date','ric','sp500','ndx']).to_csv(out/'cross_export_price_conflicts.csv',index=False)
        bench=pd.read_csv(audit_path/'benchmark_observations.csv.gz',parse_dates=['date'])
        for ric in ['.SPX','.NDX']:
            g=bench[(bench.ric==ric)&(bench.field=='Price Close')].groupby('date').value.agg(['min','max'])
            pooled[ric]=g['min'].where(g['min']==g['max']).reindex(pooled.index)
        pooled.to_csv(out/'price_close_panel.csv.gz')
        stage_records=[];comparison=[];checks={}
        for market in ['sp500','ndx']:
            folder=out/market;folder.mkdir()
            membership=observed_membership(snapshot,market,folder)
            names=set(membership.intervals.ric)
            p=pooled[[s for s in pooled if s in names or s=='.SPX']].copy()
            schedule=decisions(p,start=str(membership.start.date()),end='2026-01-31',membership=membership,benchmark='.SPX')
            # Full monthly feature and outcome panel: prediction candidates include unknown future returns.
            panel=research.model_table(p,schedule,membership,'.SPX',allow_missing_labels=True)
            panel.to_csv(folder/'monthly_feature_panel.csv.gz',index=False)
            dump(folder/'schedule.json',schedule)
            states=[]
            for d in schedule:
                raw=membership.members(d['decision']);features=set(d['eligible']);hist=p.loc[:d['decision']].tail(253)
                for s in sorted(names):
                    states.append(dict(decision=d['decision'],ric=s,index_member=s in raw,
                        price_available=s in p and pd.notna(p.at[d['decision'],s]),
                        feature_history_complete=s in hist and len(hist)==253 and hist[s].notna().all(),
                        ranking_eligible=s in features,execution_price_available=s in p and pd.notna(p.at[d['execution'],s]),
                        tradeability='price observation only; no independent halt/volume certification'))
            pd.DataFrame(states).to_csv(folder/'monthly_eligibility.csv.gz',index=False)
            # Earliest complete annual test block with the same registered history requirement.
            first_year=None
            for year in range(2018,2026):
                block=panel[panel.decision.dt.year==year]
                if block.empty:continue
                try:research.split_history(panel,block.decision.min())
                except ValueError:continue
                first_year=year;break
            if first_year is None:raise ValueError(f'{market}: no year has 60 purged training plus 12 validation groups')
            dump(folder/'configuration.json',dict(test_start_year=first_year,test_end_year=2025,benchmark='.SPX',
                missing_targets=int(panel.target.isna().sum()),panel_rows=len(panel),return_convention=meta['return_convention']))
            print(market,'first test year',first_year,'rows',len(panel),'missing targets',int(panel.target.isna().sum()),flush=True)
            # Baselines on full supported history and model-comparison window, independently attempted.
            for label,base in [('baselines_full',schedule),('baselines_matched',[d for d in schedule if d['decision'].year>=first_year])]:
                dest=folder/label;dest.mkdir()
                momentum=[dict(d,top=ranking(p,d['decision'],membership,'.SPX').sort_values(['mom12_1','ticker'],ascending=[False,True]).index[:10].tolist()) for d in base]
                result=research.portfolios(p,dict(spy=base,universe=base,momentum=momentum,heuristic=base),dest,membership,'.SPX',True)
                dump(dest/'manifest.json',dict(status='COMPLETE_WITH_RECORDED_FAILURES',results=result,stage=label))
                stage_records.append(dict(market=market,stage=label,status='EXECUTED',successful_portfolios=len(result)))
            for stage in ['elastic','lambdamart','allocation','exposure']:
                dest=folder/stage;dest.mkdir();result=None
                try:
                    kwargs=dict(membership=membership,benchmark='.SPX',test_start=first_year,end='2026-01-31',allow_failures=True)
                    if stage=='elastic':kwargs.update(start=str(membership.start.date()),test_end=2025)
                    else:kwargs['parent']=folder/'elastic'
                    result=getattr(research,stage)(p,dest,**kwargs)
                    status='COMPLETE_WITH_RECORDED_FAILURES' if (dest/'portfolio_failures.json').exists() else 'COMPLETE'
                    dump(dest/'manifest.json',dict(status=status,stage=stage,result=result,dataset_id=snapshot.name,price_sha256=_digest(out/'price_close_panel.csv.gz')))
                except Exception as exc:
                    status='FAILED';(dest/'failure.txt').write_text(traceback.format_exc())
                    dump(dest/'manifest.json',dict(status=status,stage=stage,error=str(exc)))
                    print(market,stage,'FAILED',str(exc),flush=True)
                stage_records.append(dict(market=market,stage=stage,status=status))
            # Independently verify all successful ledgers, predictions and membership at decision dates.
            for dest in folder.iterdir():
                if not dest.is_dir():continue
                for f in dest.glob('*_daily.csv'):
                    key=f.name.removesuffix('_daily.csv');bps=int(key.rsplit('_',1)[1].removesuffix('bps'))
                    daily=pd.read_csv(f,index_col=0,parse_dates=True);trades=pd.read_csv(dest/(key+'_trades.csv'),parse_dates=['decision','date'])
                    for t in trades.itertuples():
                        held=set(json.loads(t.target_weights))-{'CASH','.SPX'}
                        if not held<=membership.members(t.decision):raise ValueError('Nonmember trade found')
                    checks[f'{market}/{dest.name}/{key}']=research.reconcile(p,daily,trades,bps)
                    if bps==10:
                        comparison.append(dict(dataset=market,stage=dest.name,strategy=key,start=str(daily.index[0].date()),end=str(daily.index[-1].date()),**metrics(daily),terminal_wealth=float(daily.equity.iloc[-1])))
                        totals,concentration=attribution_from_ledger(daily);totals.to_csv(dest/f'{key}_attribution.csv');dump(dest/f'{key}_concentration.json',concentration)
                predfile=dest/'predictions.csv'
                if predfile.exists():
                    pred=pd.read_csv(predfile,parse_dates=['decision']);max_error=0.
                    for date,g in pred.groupby('decision'):
                        if not set(g.ticker)<=membership.members(date):raise ValueError('Nonmember prediction')
                    for fit in json.loads((dest/'fits.json').read_text()):
                        g=pred[pred.model_id==fit['model_id']]
                        assert pd.Timestamp(fit['max_label_end'])<pd.Timestamp(fit['cutoff'])<=g.decision.min()
                        if dest.name=='elastic':v=((g[research.COMPACT].to_numpy()-fit['scaler_mean'])/fit['scaler_scale'])@np.array(fit['coef'])+fit['intercept']
                        else:
                            from xgboost import XGBRanker
                            model=XGBRanker();model.load_model(dest/(fit['model_id']+'.json'));v=model.predict(g[research.COMPACT])
                        max_error=max(max_error,float(abs(v-g.prediction).max()))
                    if max_error>1e-6:raise ValueError('Saved prediction reproduction failure')
                    dump(dest/'independent_model_check.json',dict(max_prediction_error=max_error,temporal_checks='PASS',membership_checks='PASS'))
            if market=='ndx':
                base=[d for d in schedule if d['decision'].year>=first_year]
                q=pooled[['.NDX']].copy()
                for bps in research.COSTS:
                    daily,trades=simulate(q,base,bps,'spy',benchmark='.NDX')
                    daily.to_csv(folder/f'ndx_{bps}bps_daily.csv');trades.to_csv(folder/f'ndx_{bps}bps_trades.csv',index=False)
                    checks[f'ndx/native_benchmark/{bps}']=research.reconcile(q,daily,trades,bps)
        # Match OLD wealth paths to each new model window; retain old total-return convention.
        _,old=load();old_runs=runs_for_snapshot(ROOT,old)
        for market in ['sp500','ndx']:
            year=json.loads((out/market/'configuration.json').read_text())['test_start_year']
            start=sessions(f'{year}-02-01',f'{year}-02-10')[0];end=pd.Timestamp('2026-02-02')
            for stage in ['elastic','lambdamart','allocation','exposure']:
                for f in old_runs[stage]['path'].glob('*_10bps_daily.csv'):
                    d=pd.read_csv(f,index_col=0,parse_dates=True).loc[start:end].copy()
                    if d.empty:continue
                    # Rebase the saved strategy path; no artificial fresh entry charge or reranking.
                    prior=d.equity.iloc[0]/(1+d.net_return.iloc[0]);d['equity']/=prior
                    comparison.append(dict(dataset=f'old_fixed_sample_matched_{market}',stage=stage,strategy=f.name.removesuffix('_daily.csv'),
                        start=str(d.index[0].date()),end=str(d.index[-1].date()),**metrics(d),terminal_wealth=float(d.equity.iloc[-1])))
        pd.DataFrame(comparison).to_csv(out/'comparison.csv',index=False);pd.DataFrame(stage_records).to_csv(out/'stage_status.csv',index=False)
        dump(out/'independent_ledger_checks.json',checks)
        meta.update(status='EXECUTED_WITH_LIMITATIONS',portfolios_reconciled=len(checks),max_wealth_error=max(c['max_wealth_error'] for c in checks.values()),
            artifacts_sha256={str(f.relative_to(out)):_digest(f) for f in out.rglob('*') if f.is_file() and f.name!='manifest.json'})
        dump(ROOT/'data/lseg/latest_price_study.json',dict(path=str(out.relative_to(ROOT)),dataset_id=snapshot.name))
    except Exception as exc:
        meta.update(status='FAILED',error=str(exc));(out/'failure.txt').write_text(traceback.format_exc());raise
    finally:dump(out/'manifest.json',meta)
    print(out,flush=True);return out


def verify_audit_prices(snapshot,audit_path):
    """Check reused processed prices against immutable staging, not just a dataset label."""
    db=sqlite3.connect(f'file:{Path(snapshot)/"staging.sqlite"}?mode=ro',uri=True)
    checks={}
    try:
        for market in ['sp500','ndx']:
            expected,_=normalized_prices(db,market)
            expected=expected.reindex(sessions(expected.index.min(),expected.index.max()))
            actual=pd.read_csv(Path(audit_path)/market/'unverified_price_close.csv.gz',index_col=0,parse_dates=True)
            if not expected.index.equals(actual.index) or list(expected.columns)!=list(actual.columns):raise ValueError('Audit price axes disagree with staged inputs')
            np.testing.assert_allclose(expected,actual,rtol=1e-12,atol=1e-12,equal_nan=True)
            checks[market]=dict(sessions=len(actual),rics=len(actual.columns),status='PASS')
    finally:db.close()
    return checks
