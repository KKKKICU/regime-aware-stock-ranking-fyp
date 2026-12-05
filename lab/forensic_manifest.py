"""Record frozen forensic provenance and verify original artifact hashes."""
import json,hashlib,subprocess,importlib.metadata
from pathlib import Path
import pandas as pd
from .forensic import OUT,RUN,A,hashes

def run():
    verified=0
    for root in [RUN,A,Path('artifacts/availability_runs/20261014T195257593706Z')]:
        m=json.loads((root/'manifest.json').read_text())
        for name,digest in m['artifacts_sha256'].items():
            assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,(root,name);verified+=1
    paths=[p for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json']+list(Path('reports/figures/diagnostics').glob('*'))+list(Path('lab').glob('forensic*.py'))+[Path('tests/test_forensic.py')]
    inputs=list(RUN.rglob('*'))+list(A.rglob('*'))+list(Path('artifacts/availability_runs/20261014T195257593706Z').rglob('*'))+[Path('data/processed/security_exit_terms.json')]
    obj=dict(experiment='PIT-FORENSIC-1',timestamp=str(pd.Timestamp.now(tz='UTC')),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),working_tree=subprocess.check_output(['git','status','--short'],text=True),frozen_manifest_verified_files=verified,input_sha256=hashes(inputs),artifact_sha256=hashes(paths),packages={x:importlib.metadata.version(x) for x in ['numpy','pandas','scipy','xgboost','matplotlib']},thresholds={'trend63':0,'vol63':.20,'worst_drawdown253':.10},bootstrap={'block_months':6,'draws':2000,'seed':42},training=False,return_convention='unchanged PriceClose labels; reviewed events only for economic held returns',history='83 mature months; December2023 boundary excluded from history summaries',test='24 decision months Jan2024–Dec2025, last holding ends2026-02-02')
    (OUT/'manifest.json').write_text(json.dumps(obj,indent=2));print('Verified frozen files',verified,'diagnostic artifacts',len(paths))
if __name__=='__main__':run()
