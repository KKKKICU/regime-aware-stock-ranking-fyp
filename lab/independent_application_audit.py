"""Fresh application and software inspection,writing only this audit's records."""
from pathlib import Path
import json,hashlib,subprocess,importlib.metadata as md,resource
from datetime import datetime,timezone
from streamlit.testing.v1 import AppTest
import pandas as pd,numpy as np,joblib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/independent_audit'

def run():
    from .independent_system_audit import sha
    from .research import COMPACT
    # Independently reconstruct the first Ridge fit's weighted normal equations.
    folder=ROOT/'artifacts/phase2/20261108T123253044687Z/sp500/P2_RIDGE';records=json.loads((folder/'fit_records.json').read_text());rec=next(r for r in records if r['kind']=='outer');model=joblib.load(ROOT/rec['path']);q=pd.read_csv(ROOT/'artifacts/sp500_transfer/20261102T091258362359Z/monthly_feature_panel.csv.gz',parse_dates=['decision','label_end']);q=q[q.label_end.lt(pd.Timestamp(rec['cutoff']))&q.target.notna()].sort_values(['decision','ticker']);size=q.groupby('decision').decision.transform('size').to_numpy();w=len(q)/(q.decision.nunique()*size);x=q[COMPACT].to_numpy();mean=np.average(x,axis=0,weights=w);var=np.average((x-mean)**2,axis=0,weights=w);y=q.target.to_numpy();ym=np.average(y,weights=w);ys=np.sqrt(np.average((y-ym)**2,weights=w));z=np.column_stack([np.ones(len(x)),(x-mean)/np.sqrt(var)]);pen=np.diag([0]+[10]*8);coef=np.linalg.solve(z.T@(w[:,None]*z)+pen,z.T@(w*((y-ym)/ys)));actual=np.r_[model['model'].intercept_,model['model'].coef_];error=float(abs(coef-actual).max());assert error<1e-9;assert abs(mean-model['scale'].mean_).max()<1e-11
    scaler=dict(rows=len(q),groups=q.decision.nunique(),cutoff=rec['cutoff'],maximum_training_label_end=str(q.label_end.max()),maximum_weighted_normal_equation_error=error,maximum_scaler_mean_error=float(abs(mean-model['scale'].mean_).max()))
    # Price-source diagnostic of E2 proxy vs actual portfolio downside on real first holdings.
    p=pd.read_csv(ROOT/'artifacts/lseg_runs/20261008T045750866811Z/price_close_panel.csv.gz',index_col=0,parse_dates=True);base=json.loads((ROOT/'artifacts/sp500_transfer/20261102T091258362359Z/matched_base_schedule.json').read_text());r0=base[0];names=r0['top'];x=p.loc[:r0['decision'],names].tail(253).to_numpy();r=x[1:]/x[:-1]-1;weights=np.full(len(names),1/len(names));proxy=float(np.mean((np.minimum(r,0)@weights)**2));exact=float(np.mean(np.minimum(r@weights,0)**2));assert proxy>=exact-1e-15
    ui=[]
    for dataset in ['S&P 500 historical','Nasdaq-100 historical','Fixed sample (exploratory)']:
        a=AppTest.from_file(str(ROOT/'app.py'));a.session_state['dataset']=dataset;a.run(timeout=60);assert not a.exception
        before={k:str(a.session_state[k]) for k in ['dataset','lseg_strategy','lseg_bps','lseg_decision','strategy','bps','decision'] if k in a.session_state};title=[x.value for x in a.title]
        next(b for b in a.button if b.key=='open_evidence').click().run(timeout=60)
        for study in ['PHASE2','PHASE6C','FINANCIAL-ORIGINAL','PROSPECTIVE']:
            a.session_state['evidence_study']=study;a.run(timeout=60);assert not a.exception;assert any('predictive skill' in w.value for w in a.warning)
        next(b for b in a.button if b.label=='Return to portfolio workspace').click().run(timeout=60);assert not a.exception
        after={k:str(a.session_state[k]) for k in before};assert before==after;ui.append(dict(dataset=dataset,default_titles=title,unchanged_context=before,library_cases=4))
    # Preserve,do not execute,earlier reviewers that would rewrite their own reports.
    frozen=json.loads((ROOT/'artifacts/phase6c/20261113T112952258758Z/frozen_inputs.json').read_text());assert all(sha(ROOT/k)==v for k,v in frozen.items())
    versions={k:md.version(k) for k in ['numpy','pandas','scipy','scikit-learn','xgboost','yfinance','streamlit','joblib','openpyxl']}
    summary=dict(at_utc=datetime.now(timezone.utc).isoformat(),ridge_training_independent=scaler,e2_real_source=dict(decision=r0['decision'],proxy_negative_moment=proxy,actual_portfolio_downside_moment=exact,ratio=proxy/exact),application=ui,prior_frozen_inputs_unchanged=len(frozen),versions=versions,process_peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,visual_qa='UNAVAILABLE:computer inventory reports locked Mac;programmatic rendering is not visual QA',model_fits=0,old_artifacts_modified=0)
    import re
    changes=p.pct_change(fill_method=None)
    stats=dict(shape=list(p.shape),first=str(p.index.min()),last=str(p.index.max()),missing_cells=int(p.isna().sum().sum()),nonpositive_finite_cells=int((p<=0).sum().sum()),abs_daily_changes_above50pct=int((changes.abs()>.5).sum().sum()),duplicate_dates=int(p.index.duplicated().sum()),warning='Extremes/missingness are flags,not automatic bad quotes;dead and prehistory columns remain')
    pattern=re.compile(r'(?:AKIA[0-9A-Z]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:sk_live_|ghp_)[A-Za-z0-9]{20,})');hits=[]
    for name in subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines():
        file=ROOT/name
        if not file.is_file() or file.stat().st_size>2000000 or file.suffix.lower() not in ('.py','.md','.json','.toml','.txt','.yml','.yaml','.env'):continue
        for no,line in enumerate(file.read_text(errors='replace').splitlines(),1):
            if pattern.search(line):hits.append(dict(path=name,line=no,type='Potential credential shape;value withheld'))
    stats['bounded_secret_scan']=dict(potential_matches=hits,scope='Tracked selected text under2MB;selected common key/private-key shapes;not a comprehensive secrets audit')
    (OUT/'software_and_panel_checks.json').write_text(json.dumps(stats,indent=2))
    (OUT/'application_and_training_checks.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))

if __name__=='__main__':run()
