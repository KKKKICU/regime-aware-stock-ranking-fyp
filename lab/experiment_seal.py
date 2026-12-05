"""Archive one completed lab report bundle without overwriting a sealed run."""
import hashlib,importlib.metadata,json,platform,shutil,subprocess
from pathlib import Path
from .experiment_lab import get_run,REPORT,dump
from .forensic import hashes
from .lseg import verify_snapshot

def run():
    out=get_run()
    if (out/'manifest.json').exists():raise ValueError('Run already sealed; verify it or register a separate new run')
    verify_snapshot(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2'))
    assert (out/'verification.json').exists()
    for family in ['A','B','C','D','E','F','CONTROL']:assert (out/f'phase_{family}_verified.json').exists()
    bundle=out/'report_bundle';bundle.mkdir(exist_ok=True)
    shutil.copytree(REPORT,bundle/'reports',dirs_exist_ok=True)
    shutil.copytree('reports/figures/experiments',bundle/'figures',dirs_exist_ok=True)
    shutil.copy2('notebooks/02_strategy_experimentation.ipynb',bundle/'02_strategy_experimentation.ipynb')
    for file in ['PROJECT_STATUS.md','REPRODUCE.md','reports/EXPERIMENT_REGISTER.md']:shutil.copy2(file,bundle/Path(file).name)
    source=out/'source_snapshot';source.mkdir(exist_ok=True)
    for p in [*Path('lab').glob('experiment_*.py'),Path('tests/test_experiment_lab.py')]:shutil.copy2(p,source/p.name)
    notebook=json.loads(Path('notebooks/02_strategy_experimentation.ipynb').read_text());cells=[c for c in notebook['cells'] if c['cell_type']=='code'];assert all(c.get('execution_count') is not None for c in cells);assert not any(o.get('output_type')=='error' for c in cells for o in c['outputs'])
    manifest=dict(stage='PIT-EXPERIMENT-LAB-1',status='EXECUTED_WITH_DOCUMENTED_BLOCKERS',git_base=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),source_hashes=hashes([*Path('lab').glob('*.py'),*Path('tests').glob('*.py')]),python=platform.python_version(),packages={p:importlib.metadata.version(p) for p in ['numpy','pandas','scipy','scikit-learn','xgboost','matplotlib','nbconvert','nbformat']},raw_snapshot='66d5c0c2d8af723b0ad2',raw_manifest_sha256=hashlib.sha256(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2/manifest.json').read_bytes()).hexdigest(),notebook_executed_cells=len(cells),verification=json.loads((out/'verification.json').read_text()),return_convention='PriceClose plus reviewed event terms; not certified total return',confirmation='none; repeatedly inspected exploratory test',artifacts_sha256=hashes(list(out.rglob('*'))))
    dump(out/'manifest.json',manifest);print('SEALED',out,len(manifest['artifacts_sha256']),'artifacts')
if __name__=='__main__':run()
