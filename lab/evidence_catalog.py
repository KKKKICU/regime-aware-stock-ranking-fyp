"""Read-only, hash-pinned study metadata and deliberately scoped comparisons."""
from pathlib import Path
import hashlib,json,re
import numpy as np
import pandas as pd

CATALOG='reports/phase7a/study_inventory.json'
SEAL='reports/phase7a/study_inventory.manifest.json'
AXES=('numerical','ranking','ledger','economic','scope','prospective')
ALLOWED={
'numerical':{'Reproduced','Reconciled','Audited','Not assessed'},
'ranking':{'Conditional','Blocked','Not evaluated','Not applicable'},
'ledger':{'Saved complete scenarios','Complete scenarios and incomplete prefixes','Not evaluated'},
'economic':{'Conditional units','Blocked','Not evaluated'},
'scope':{'Exploratory','Restricted exploratory','Data / numerical verification'},
'prospective':{'Not started; no outcomes'}}
PERFORMANCE=('total','cagr','annual_vol','max_drawdown','sharpe_zero_rf','beta','total_cost','sum_gross_turnover','terminal_wealth','mean_equity_exposure','rank_ic','ndcg10')


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def within(root,relative):
    base=Path(root).resolve();p=Path(relative)
    if p.is_absolute() or '..' in p.parts:raise ValueError('Evidence path must be repository-relative')
    result=(base/p).resolve()
    if result!=base and base not in result.parents:raise ValueError('Evidence path escapes repository')
    return result


def load_catalog(root):
    path=within(root,CATALOG);seal=json.loads(within(root,SEAL).read_text())
    if digest(path)!=seal['inventory_sha256']:raise ValueError('Study inventory hash mismatch')
    obj=json.loads(path.read_text());validate_catalog(obj);return obj


def validate_catalog(obj):
    if obj.get('schema')!='research-evidence-v1':raise ValueError('Unsupported catalog schema')
    studies=obj.get('studies',[]);ids=[s['id'] for s in studies]
    if not studies or len(set(ids))!=len(ids):raise ValueError('Missing/duplicate study identifier')
    for s in studies:
        for k in ('title','universe','period','return_basis','data_versions','models','assumptions','limitations','resources','assessment'):
            if not s.get(k):raise ValueError('Study metadata missing '+k)
        if not re.fullmatch('[0-9a-f]{40}',s['source_commit']):raise ValueError('Unverified source commit')
        if set(s['assessment'])!=set(AXES):raise ValueError('Incomplete validation axes')
        for a,v in s['assessment'].items():
            if v not in ALLOWED[a]:raise ValueError('Unsupported validation label')
        if s.get('certified_total_return') is not False:raise ValueError('No total-return certificate registered')
        for asset in s['resources']+s.get('comparisons',[])+list(s.get('curves',{}).values()):
            if Path(asset['path']).is_absolute() or '..' in Path(asset['path']).parts:raise ValueError('Unsafe resource path')
            if not re.fullmatch('[0-9a-f]{64}',asset['sha256']):raise ValueError('Unpinned resource')
    return True


def resource_bytes(root,asset):
    path=within(root,asset['path'])
    if not path.is_file():raise FileNotFoundError('Saved evidence is unavailable: '+asset['path'])
    content=path.read_bytes()
    if hashlib.sha256(content).hexdigest()!=asset['sha256']:raise ValueError('Saved evidence has changed: '+asset['path'])
    return content


def read_frame(root,asset):
    from io import BytesIO
    return pd.read_csv(BytesIO(resource_bytes(root,asset)),float_precision='round_trip',compression='gzip' if asset['path'].endswith('.gz') else None)


def scenario_key(row):
    return '|'.join(str(row.get(k,'')) for k in ('market','scope','name','bps','start','end'))


def comparison_frame(root,study,asset):
    q=read_frame(root,asset)
    for key,value in asset.get('filters',{}).items():
        if key not in q:raise ValueError('Comparison filter column missing')
        q=q.loc[q[key].eq(value)]
    q=q.copy()
    if asset.get('kind')!='portfolio':return q
    if 'market' not in q:q['market']='fixed_sample'
    if 'scope' not in q:q['scope']='declared_cohort'
    q['scope']=q.scope.fillna('Not recorded')
    labels=pd.Series(index=q.index,dtype=object)
    for col in ('name','strategy','model','experiment_id'):
        if col in q:labels=labels.fillna(q[col])
    if labels.isna().any():raise ValueError('Scenario identity missing')
    q['name']=labels
    if 'bps' not in q:raise ValueError('Portfolio cost context missing')
    if 'status' not in q:raise ValueError('Portfolio completion status missing')
    for col in ('start','end'):
        if col not in q:q[col]=None
    q['scenario_key']=q.apply(scenario_key,axis=1)
    q['calculation_status']=np.where(q.status.eq('COMPLETE'),'Complete stored-unit calculation','Incomplete / blocked')
    # Context for unknown prefix boundaries is declared,not fabricated realised coverage.
    q['period_context']=[str(a)+' → '+str(b) if status=='COMPLETE' and pd.notna(a) and pd.notna(b) else study['declared_calendar'] for a,b,status in zip(q.start,q.end,q.status)]
    for col in PERFORMANCE:
        if col in q:q.loc[~q.status.eq('COMPLETE'),col]=np.nan
    q['comparison_context']=q.apply(lambda r:' · '.join([study['id'],str(r.market),str(r.scope),r.period_context,str(int(r.bps))+' bps',study['return_basis']]),axis=1)
    return q


def comparable(study_a,context_a,study_b,context_b):
    return study_a['id']==study_b['id'] and context_a==context_b


def curve_frame(root,study,key):
    if key not in study.get('curves',{}):return None
    q=read_frame(root,study['curves'][key]);date='date' if 'date' in q else q.columns[0]
    if 'equity' not in q:raise ValueError('No saved equity observations')
    q['date']=pd.to_datetime(q[date]);q=q.set_index('date').sort_index().copy()
    if q.index.has_duplicates or not np.isfinite(q.equity).all() or not q.equity.gt(0).all():raise ValueError('Invalid saved wealth observations')
    q['display_drawdown']=q.equity/q.equity.cummax().clip(lower=1.)-1
    return q
