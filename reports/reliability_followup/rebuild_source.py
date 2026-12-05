from pathlib import Path
import tempfile,shutil
from lab.followup_data import ROOT,OUT
from lab.followup_features import build
from lab.lambdamart_paths import sha,write
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/'raw').symlink_to((ROOT/'raw').resolve(),target_is_directory=True)
 for name in ['dated_identity_decisions.csv','registered_sample.csv','extension_sample.csv']:shutil.copyfile(ROOT/name,p/name)
 build(p);names=['sp500_panel.csv.gz','ndx_panel.csv.gz','annual_observations.csv.gz','feature_evidence.csv.gz','feature_coverage.csv','feature_issues.json','coverage_gate.json'];checks={n:sha(p/n)==sha(ROOT/n) for n in names};assert all(checks.values());write(OUT/'source_rebuild_checks.json',checks);print('EXACT SOURCE REBUILD',checks)
