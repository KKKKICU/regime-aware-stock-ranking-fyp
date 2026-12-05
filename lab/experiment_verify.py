"""Verify stored exploration and frozen controls without fitting."""
import json,hashlib,pandas as pd,numpy as np
from pathlib import Path
from lab.experiment_lab import get_run,FROZEN_A,RUN
from lab.forensic import hashes
def run():
    r=get_run();cs=json.loads((r/'matrix.json').read_text());frozen=json.loads((r/'frozen_hashes.json').read_text());assert hashes([Path(x) for x in frozen])==frozen
    checks=[]
    for c in cs:
     p=r/c['id'];status=json.loads((p/'status.json').read_text());assert status['status'] in ['COMPLETE','BLOCKED','IMPORTED_VERIFIED']
     manifest=json.loads((p/'manifest.json').read_text());saved=manifest.get('artifacts_sha256',manifest.get('artifact_sha256'))
     for file,h in saved.items():assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==h,(c['id'],file)
     checks+=json.loads((p/'reconciliation.json').read_text())
     if c['kind']!='control':
      pred=pd.read_csv(p/'predictions.csv.gz');schedule=json.loads((p/'schedule.json').read_text())
      for date,g in pred.groupby('decision'):
       d=next(s for s in schedule if pd.Timestamp(s['decision'])==pd.Timestamp(date));assert set(g.ticker)==set(d['eligible']);assert len(d['top'])==10
      if (p/'metrics.csv').exists():assert pd.read_csv(p/'metrics.csv').sort_values('bps').terminal_wealth.diff().dropna().le(1e-10).all()
    models=list((r/'models').glob('*_metadata.json'));assert len(models)<=130
    for p in models:
     m=json.loads(p.read_text());assert pd.Timestamp(m['max_label_end'])<pd.Timestamp(m['cutoff']);assert hashlib.sha256((r/'models'/f"{m['model_id']}.json").read_bytes()).hexdigest()==m['model_sha256']
    def daily(name,family):
     c=next(c for c in cs if c['market']=='ndx' and c['name']==name and c['family']==family);return pd.read_csv(r/c['id']/'10bps_daily.csv',index_col=0).equity
    for new,frozen_name in [('mom12_1_high','momentum_matched'),('c1','lambdamart')]:np.testing.assert_allclose(daily(new,'A' if new.startswith('mom') else 'C'),pd.read_csv(FROZEN_A/f'ndx/{frozen_name}_10bps_daily.csv',index_col=0).equity,rtol=0,atol=1e-12)
    np.testing.assert_array_equal(daily('c0','C'),daily('all_eight','D'));np.testing.assert_array_equal(daily('c3','C'),daily('validation_selected','C'))
    alloc=[]
    for p in r.glob('*minimum_variance*/allocation.json'):
     for x in json.loads(p.read_text()):
      assert x['feasible'];assert pd.Timestamp(x['last_return'])<=pd.Timestamp(x['decision']);assert abs(sum(x['weights'].values())-1)<1e-9;alloc.append(x)
    result=dict(frozen_files_unchanged=len(frozen),registered=len(cs),models=len(models),accounting_checks=len(checks),prefix_checks=sum(x.get('prefix',False) for x in checks),max_wealth_error=max(x['max_wealth_error'] for x in checks),allocation_decisions=len(alloc),allocation_fallbacks=sum(x['fallback_equal_weight'] for x in alloc),momentum_and_c1_frozen_equity_max_tolerance=1e-12,aliases_exact=True,all_configuration_and_result_hashes_verified=True)
    if (r/'manifest.json').exists():
        manifest=json.loads((r/'manifest.json').read_text())
        for file,h in manifest['artifacts_sha256'].items():assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==h,file
        assert json.loads((r/'verification.json').read_text())==result
    else:(r/'verification.json').write_text(json.dumps(result,indent=2))
    print(result)

if __name__=="__main__":run()
