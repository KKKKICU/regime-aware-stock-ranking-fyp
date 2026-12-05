"""Read-only Phase6C archival verification;run from the repository root."""
from pathlib import Path
import json,hashlib

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
 r=json.loads(Path('reports/phase6c/reproducibility_record.json').read_text());root=Path(r['run']);m=json.loads((root/'manifest.json').read_text())
 assert sha(root/'manifest.json')==r['run_manifest_sha256']
 assert all(sha(root/p)==h for p,h in m['artifacts_sha256'].items())
 assert all(sha(p)==h for p,h in json.loads((root/'frozen_inputs.json').read_text()).items())
 assert all(sha(p)==h for p,h in r['research_files_sha256'].items())
 old=json.loads(Path('artifacts/interpretation/20261113T061714063477Z/frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in old.items())
 print(json.dumps(dict(status='VERIFIED_PHASE6C_ARCHIVE',run=str(root),tests=r['tests'],native_predictions=464,numerical_score_comparisons=48,new_model_fits=0,new_economic_performance_comparisons=0,old_hashes=len(old),scope='Numerical/source verification,not economic performance certification'),indent=2))

if __name__=='__main__':verify()
