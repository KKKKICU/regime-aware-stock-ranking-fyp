"""Reproduce Phase7A read-only application inspection; no model fitting or fetches."""
from pathlib import Path
import json,platform,subprocess
from datetime import datetime,timezone
from streamlit.testing.v1 import AppTest
import streamlit
from .evidence_catalog import load_catalog,resource_bytes,digest,comparison_frame
from .lambdamart_paths import write
ROOT=Path(__file__).resolve().parents[1]


def review():
    catalog=load_catalog(ROOT);out=ROOT/'reports/phase7a'
    hashes={a['path']:a['sha256'] for s in catalog['studies'] for a in s['resources']+s['comparisons']+list(s['curves'].values())}
    for path,sha in hashes.items():resource_bytes(ROOT,{'path':path,'sha256':sha})
    a=AppTest.from_file(str(ROOT/'app.py'));a.session_state['evidence_workspace']=True
    inspections=[]
    for s in catalog['studies']:
        a.session_state['evidence_study']=s['id'];a.run(timeout=60)
        if a.exception:raise AssertionError([e.message for e in a.exception])
        warnings=[w.value for w in a.warning]
        if not any('predictive skill' in w for w in warnings):raise AssertionError('Missing validation boundary')
        inspections.append(dict(study=s['id'],titles=[e.value for e in a.title],warnings=warnings,
            info=[e.value for e in a.info],captions=[e.value for e in a.caption],
            selections=[dict(label=e.label,value=e.value) for e in a.selectbox],
            plotly_charts=len(a.get('plotly_chart')),download_buttons=len(a.get('download_button')),
            source_expanders=[e.label for e in a.expander],exceptions=[]))
    preservation=[]
    keys=['dataset','strategy','bps','decision','lseg_strategy','lseg_bps','lseg_decision','mode','appearance']
    for dataset in ['S&P 500 historical','Nasdaq-100 historical','Fixed sample (exploratory)']:
        a=AppTest.from_file(str(ROOT/'app.py'));a.session_state['dataset']=dataset;a.run(timeout=60)
        if a.exception:raise AssertionError([e.message for e in a.exception])
        before={k:str(a.session_state[k]) for k in keys if k in a.session_state}
        next(b for b in a.button if b.key=='open_evidence').click().run(timeout=60)
        a.session_state['evidence_study']='PHASE2';a.run(timeout=60)
        next(b for b in a.button if b.label=='Return to portfolio workspace').click().run(timeout=60)
        after={k:str(a.session_state[k]) for k in keys if k in a.session_state}
        if before!=after or a.exception:raise AssertionError('Portfolio context changed')
        preservation.append(dict(dataset=dataset,before=before,after=after,unchanged=True))
    frozen=json.loads((ROOT/'artifacts/phase6c/20261113T112952258758Z/frozen_inputs.json').read_text())
    for path,sha in frozen.items():
        if digest(ROOT/path)!=sha:raise AssertionError('Frozen input changed: '+path)
    for path,sha in hashes.items():resource_bytes(ROOT,{'path':path,'sha256':sha})
    write(out/'application_inspection.json',dict(method='Streamlit AppTest executes actual app.py;not a visual screenshot or browser accessibility audit',pages=inspections,context_preservation=preservation))
    source_paths=['app.py','lab/evidence_catalog.py','lab/evidence_inventory.py','lab/evidence_ui.py','lab/evidence_ui_review.py','lab/lseg_ui.py','lab/product_ui.py','tests/test_evidence_catalog.py','tests/test_evidence_ui.py','reports/phase7a/study_inventory.json']
    write(out/'verification.json',dict(status='PASS',checked_at_utc=datetime.now(timezone.utc).isoformat(),integration_parent='ad607b0',source_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),studies=len(inspections),pinned_unique_resources=len(hashes),pinned_curves=sum(len(s['curves']) for s in catalog['studies']),phase6c_frozen_inputs_unchanged=len(frozen),portfolio_contexts_preserved=len(preservation),model_fits=0,network_data_downloads=0,python=platform.python_version(),streamlit=streamlit.__version__,source_hashes={p:digest(ROOT/p) for p in source_paths},browser_visual_verification='UNAVAILABLE:Mac locked;in-app browser failed to attach;AppTest inspection supplied instead'))
    print('PASS',len(inspections),'studies;',len(hashes),'unique pinned resources;3 preserved contexts;',len(frozen),'unchanged frozen inputs')

if __name__=='__main__':review()
