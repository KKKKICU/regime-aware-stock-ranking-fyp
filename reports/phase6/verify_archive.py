"""Read-only Phase6 input/data/report seal verification; run from repository root."""
from pathlib import Path
import hashlib,json

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
    record=json.loads(Path('reports/phase6/reproducibility_record.json').read_text())
    root=Path(record['dataset']);manifest=json.loads((root/'manifest.json').read_text());sources=json.loads((root/'source_hashes.json').read_text())
    assert sha(root/'manifest.json')==record['dataset_manifest_sha256']
    for p,h in manifest['artifacts_sha256'].items():assert sha(root/p)==h,p
    for p,h in sources.items():assert sha(p)==h,p
    for p,h in record['research_files_sha256'].items():assert sha(p)==h,p
    old=json.loads(Path('artifacts/interpretation/20261113T061714063477Z/frozen_hashes.json').read_text())
    assert all(sha(p)==h for p,h in old.items())
    for attempt in json.loads(Path('reports/phase6/attempts.json').read_text()):
        for p,h in attempt['preserved_files_sha256'].items():assert sha(Path(attempt['archived_path'])/p)==h,p
    print(json.dumps(dict(status='VERIFIED_PHASE6_ARCHIVE',dataset=str(root),old_inputs=len(old),source_dependencies=len(sources),processed_artifacts=len(manifest['artifacts_sha256']),research_files=len(record['research_files_sha256']),tests=record['tests'],new_fits=0,new_backtests=0,scope='Reproducible conditional data reconciliation;not full economic certification.'),indent=2))

if __name__=='__main__':verify()
