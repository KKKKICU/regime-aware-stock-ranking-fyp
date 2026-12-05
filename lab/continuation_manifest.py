"""Seal and verify continuation evidence without changing experiment outputs."""
import hashlib,importlib.metadata,json,subprocess,platform
from pathlib import Path
import pandas as pd
from .continuation_report import pointer
from .exit_replay import RUN

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run():
    original=json.loads((RUN/'manifest.json').read_text());verified=0
    for name,expected in original['artifacts_sha256'].items():
        path=RUN/name
        assert digest(path)==expected,(str(path),'frozen artifact changed');verified+=1
    roots=[pointer('exit_replay'),pointer('availability_run'),pointer('eda_run'),Path('reports/robustness'),Path('reports/figures/eda'),Path('reports/figures/comparison')]
    files=[p for root in roots for p in root.rglob('*') if p.is_file()]
    files+=list(Path('lab').glob('*.py'))+list(Path('tests').glob('*.py'))
    files += [Path(x) for x in ['PROJECT_STATUS.md','REPRODUCE.md','reports/EXPERIMENT_REGISTER.md','requirements-eda.lock.txt','notebooks/01_lseg_data_preprocessing_and_eda.ipynb','reports/methodology/lambdamart_report_vs_code_audit.md','reports/methodology/method_to_literature_traceability.md','reports/methodology/continuation_validation.md','reports/methodology/final_tests_20261015.log','reports/pit/security_exit_methodology.md','reports/pit/unresolved_exit_cases.md','reports/pit/lambdamart_point_in_time_results.md','reports/final_strategy_comparison.md','reports/data_preprocessing_and_eda_summary.md','data/processed/security_exit_master.csv','data/processed/security_exit_terms.json']]
    pdf=Path('/Users/shihongwong/FPY/Final Year Project Investigation Report (Wong Shi Hong TP071359).pdf')
    manifest=dict(timestamp=str(pd.Timestamp.now(tz='UTC')),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),working_tree=subprocess.check_output(['git','status','--short'],text=True),python=platform.python_version(),packages={x:importlib.metadata.version(x) for x in ['xgboost','numpy','pandas','scikit-learn','nbconvert','nbclient','matplotlib']},approved_report={'path':str(pdf),'sha256':digest(pdf)},frozen_verified_files=verified,frozen_manifest_sha256=digest(RUN/'manifest.json'),dataset_id=original['dataset_id'],raw_workbook_sha256=json.loads(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2/manifest.json').read_text())['raw_sha256'],seed=42,experiment_A='saved frozen predictions; complete-case eight features; reviewed observed event terms',experiment_B='same eight economic formulas +10 availability/history indicators; native NaNs; original annual depths; same folds/top10/costs',configuration_A=original['configuration'],return_convention='PriceClose plus documented event consideration; dividends not invented; adjustment basis provisional',costs=[0,5,10,25],artifact_sha256={str(p):digest(p) for p in sorted(set(files))})
    Path('reports/methodology/continuation_bundle.json').write_text(json.dumps(manifest,indent=2));print('Frozen files verified:',verified,'Bundle files:',len(set(files)))
if __name__=='__main__':run()
