"""Read-only archival hash check; run from the repository root."""
from pathlib import Path
import hashlib
import json

ROOT = Path('artifacts/interpretation/20261113T061714063477Z')

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def verify():
    counts = {}
    for name in ('frozen_hashes.json', 'additional_actual_inputs_sha256.json'):
        items = json.loads((ROOT/name).read_text())
        for path, expected in items.items():
            assert digest(path) == expected, f'Changed input: {path}'
        counts[name] = len(items)
    record = json.loads((ROOT/'reproducibility_record.json').read_text())
    for path, expected in record['research_files_sha256'].items():
        assert digest(path) == expected, f'Changed research file: {path}'
    counts['research_files'] = len(record['research_files_sha256'])
    manifest = json.loads((ROOT/'manifest.json').read_text())
    for path, expected in manifest['artifacts_sha256'].items():
        assert digest(ROOT/path) == expected, f'Changed run artifact: {path}'
    counts['run_artifacts'] = len(manifest['artifacts_sha256'])
    assert record['new_model_fits'] == record['new_financial_backtests'] == 0
    print(json.dumps(dict(status='VERIFIED_ARCHIVE_HASHES', checks=counts,
                         caveat='Hash verification is not economic source certification.'), indent=2))

if __name__ == '__main__':
    verify()
