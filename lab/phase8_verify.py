"""Read-only Phase8 verification;writes only new phase evidence,no old reviewers."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,importlib.metadata as md,urllib.request
from streamlit.testing.v1 import AppTest
from .research_labels import RETURN_QUALIFICATION,E2_QUALIFICATION,ARCHIVE_QUALIFICATION
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/phase8'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run():
    # Old audit/study/raw-source outputs,not just newly generated summaries.
    catalog=json.loads((ROOT/'reports/phase7a/study_inventory.json').read_text());assets={a['path']:a['sha256'] for s in catalog['studies'] for a in s['resources']+s['comparisons']+list(s['curves'].values())}
    frozen=json.loads((ROOT/'artifacts/phase6c/20261113T112952258758Z/frozen_inputs.json').read_text())
    oldaudit=json.loads((ROOT/'reports/independent_audit/AUDIT_MANIFEST.json').read_text())['hashes']
    for group in (assets,frozen,oldaudit):
        for p,h in group.items():
            if sha(ROOT/p)!=h:raise ValueError('Prior evidence changed: '+p)
    pages=[]
    for dataset in ['S&P 500 historical','Nasdaq-100 historical','Fixed sample (exploratory)']:
        a=AppTest.from_file(str(ROOT/'app.py'));a.session_state['dataset']=dataset;a.run(timeout=60)
        assert not a.exception and any(c.value==RETURN_QUALIFICATION for c in a.caption)
        keys=['dataset','lseg_strategy','lseg_bps','lseg_decision','strategy','bps','decision','mode','appearance'];before={k:str(a.session_state[k]) for k in keys if k in a.session_state};metrics=[m.value for m in a.metric]
        next(b for b in a.button if b.key=='open_evidence').click().run(timeout=60)
        for study in ['PHASE3','LEGACY-FIXED','LEARNED-DOWNSIDE']:
            a.session_state['evidence_study']=study;a.run(timeout=60);assert not a.exception
            expected=E2_QUALIFICATION if study=='PHASE3' else ARCHIVE_QUALIFICATION;assert any(i.value==expected for i in a.info)
        next(b for b in a.button if b.label=='Return to portfolio workspace').click().run(timeout=60);assert not a.exception
        assert before=={k:str(a.session_state[k]) for k in before} and metrics==[m.value for m in a.metric]
        pages.append(dict(dataset=dataset,before=before,default_metric_values=metrics,context_and_metrics_unchanged=True,proxy_qualifier_verified=True,archive_notice_verified=True))
    health={}
    try:
        with urllib.request.urlopen('http://127.0.0.1:8504/_stcore/health',timeout=5) as response:health=dict(url='http://127.0.0.1:8504/_stcore/health',status=response.status,body=response.read().decode())
    except OSError as exc:health=dict(status='UNAVAILABLE',reason=str(exc))
    gate=json.loads((OUT/'DATASET_GATE_RESULTS.json').read_text());assert not gate['baseline_executed'] and not any(c['ranking_enabled'] for c in gate['candidates'].values())
    result=dict(status='PASS_FOR_REMEDIATION_AND_READINESS_INSPECTION',checked_utc=datetime.now(timezone.utc).isoformat(),parent_git='77a0b73',prior_catalog_resources_unchanged=len(assets),prior_frozen_inputs_unchanged=len(frozen),prior_independent_audit_files_unchanged=len(oldaudit),application=pages,runtime_health=health,model_fits=0,new_baseline_results=0,new_baseline_status='BLOCKED_AT_DATA_GATE',visual_qa='UNAVAILABLE:Mac locked;AppTestand mechanical detector are not screenshot/keyboard/mobile certification',versions={d.metadata['Name']:d.version for d in md.distributions()})
    (OUT/'verification.json').write_text(json.dumps(result,indent=2));print('PASS',len(assets),'catalog resources;',len(frozen),'frozen inputs;',len(oldaudit),'prior audit files;3 unchanged default contexts;no baseline fitting')

if __name__=='__main__':run()
