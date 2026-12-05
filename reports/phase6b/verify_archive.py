"""Read-only committed Phase6B hash verification; run from repository root."""
from pathlib import Path
import hashlib,json

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
    r=json.loads(Path('reports/phase6b/reproducibility_record.json').read_text());root=Path(r['data_version'])
    assert sha(root/'manifest.json')==r['data_manifest_sha256']
    m=json.loads((root/'manifest.json').read_text());assert all(sha(root/p)==h for p,h in m['artifacts_sha256'].items())
    sources=json.loads((root/'source_hashes.json').read_text());assert all(sha(p)==h for p,h in sources.items())
    assert all(sha(p)==h for p,h in r['research_files_sha256'].items())
    old=json.loads(Path('artifacts/interpretation/20261113T061714063477Z/frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in old.items())
    for attempt in json.loads(Path('reports/phase6b/attempts.json').read_text()):
        assert all(sha(Path(attempt['archived_path'])/p)==h for p,h in attempt['preserved_files_sha256'].items())
    print(json.dumps(dict(status='VERIFIED_PHASE6B_ARCHIVE',data_version=str(root),source_dependencies=len(sources),old_hashes=len(old),tests=r['tests'],new_model_fits=0,new_financial_backtests=0,scope='Diagnostic/unit-algebra verification,not complete economic portfolio certification.'),indent=2))

if __name__=='__main__':verify()
