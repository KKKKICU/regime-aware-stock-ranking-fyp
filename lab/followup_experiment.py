"""Frozen information-set experiment on only the independently gated extension."""
from pathlib import Path
import json,subprocess
import numpy as np,pandas as pd
from .followup_data import ROOT,OUT
from .followup_events import event_overlay,OLD
from .financial_experiment import prepare,train,cohort_base,ARMS,FAMILIES,diagnostic
from .financial_features import FEATURES
from .phase2 import inputs
from .research import prediction_schedule
from .exit_replay import RUN
from .phase3 import save_case
from .operational_research import membership
from .lambdamart_paths import sha,write,seal

def preflight():
    sample=pd.read_csv(ROOT/'registered_sample.csv');ident=pd.read_csv(ROOT/'dated_identity_decisions.csv');assert len(sample)==len(ident)==96;assert not sample.duplicated(['market','ric']).any();assert not ident.duplicated(['market','ric']).any()
    for row in ident.itertuples():
        if row.feature_join_approved:assert row.metadata_linked and row.security_evidence and sha(row.document_path)==row.document_sha256
    maps=ident.set_index(['market','ric'])
    for market in ('sp500','ndx'):
        q=pd.read_csv(ROOT/f'{market}_panel.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip');source,_,_=inputs(market);z=source.loc[source.ticker.isin(sample.loc[sample.market.eq(market),'ric'])].reset_index(drop=True);pd.testing.assert_frame_equal(q[z.columns],z,check_exact=True)
        for row in q.itertuples():
            if any(pd.notna(getattr(row,f)) for f in FEATURES):
                assert maps.at[(market,row.ticker),'feature_join_approved'];assert row.decision>=pd.Timestamp(maps.at[(market,row.ticker),'valid_from']);end=maps.at[(market,row.ticker),'valid_to'];assert pd.isna(end) or row.decision<pd.Timestamp(end)
    p=pd.read_csv(ROOT/'feature_evidence.csv.gz',parse_dates=['decision','max_available']);z=p.dropna(subset=['max_available']);assert (z.max_available<=z.decision).all()
    for path,h in json.loads((ROOT/'reused_source_hashes.json').read_text()).items():assert sha(path)==h and sha(ROOT/'raw'/Path(path).name)==h
    for r in json.loads((ROOT/'downloads.json').read_text()):
        if r.get('http_status')==200:assert sha(r['path'])==r['sha256']
    return dict(registered_market_securities=96,unique_rics=sample.ric.nunique(),approved_market_securities=int(ident.feature_join_approved.sum()),historical_features_targets_unchanged=True,unapproved_financials_remain_missing=True,availability_cutoffs_verified=True)

def run():
    check=preflight();gates=json.loads((ROOT/'coverage_gate.json').read_text());passed=[r['market'] for r in gates if r['status']=='PASS_COHORT_CONDITIONAL'];assert passed
    root=Path(json.loads((OUT/'events_run.json').read_text())['path'])/'expanded';root.mkdir();write(root/'registration.json',dict(parent=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),study='CA-GENERALISATION-RQ3-1_EXPANSION',data_root=str(ROOT),gate=gates,passed=passed,plan_sha256=sha(OUT/'PLAN.md'),independent_holdout=False));write(root/'preflight.json',check)
    frozen={str(p):sha(p) for p in ROOT.rglob('*') if p.is_file()};frozen.update({str(p):sha(p) for p in OLD.rglob('*') if p.is_file()});write(root/'frozen_hashes.json',frozen);write(root/'registered_plan.md.json',{'text':(OUT/'PLAN.md').read_text()});sample=pd.read_csv(ROOT/'registered_sample.csv');prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);events=event_overlay();rows=[];failures=[];rankings=[]
    for market in passed:
        (root/market).mkdir();q=prepare(pd.read_csv(ROOT/f'{market}_panel.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip'));_,original,_=inputs(market);test=q.loc[q.decision.isin([r['decision'] for r in original[:-1]])];base=cohort_base(original,test,sample.loc[sample.market.eq(market),'ric']);members=membership(market,prices);write(root/market/'cohort_schedule.json',base)
        for family in FAMILIES:
            for arm in ARMS:
                name=family+'_'+arm;pred=train(root,market,q,base,family,arm);assert set(zip(pred.decision,pred.ticker))==set(zip(test.decision,test.ticker));rankings.append(dict(market=market,strategy=name,**diagnostic(pred,family)));schedule=prediction_schedule(base,pred,name);a,b=save_case(root,market,'portfolios',name,schedule,prices,members,events);rows+=a;failures+=b
        for name in ('momentum','equal_cohort','native_index'):
            p=test.copy();p['model']=name;p['prediction']=p.mom12_1 if name=='momentum' else 0.;kind='top'
            if name=='momentum':schedule=prediction_schedule(base,p,name);rankings.append(dict(market=market,strategy=name,**diagnostic(p,'control')))
            elif name=='equal_cohort':kind='variant';schedule=[dict(r,variant_weights={s:1/len(r['eligible']) for s in r['eligible']}) for r in base[:-1]]+[dict(base[-1],variant_weights={'CASH':1.})]
            else:
                native='.SPX' if market=='sp500' else '.NDX';schedule=[dict(r,top=[native],eligible=[native]) for r in base]
            p.to_csv(root/market/(name+'_predictions.csv.gz'),index=False);a,b=save_case(root,market,'portfolios',name,schedule,prices,members,events,kind=kind);rows+=a;failures+=b
    pd.DataFrame(rows).to_csv(root/'comparison.csv',index=False);pd.DataFrame(rankings).to_csv(root/'ranking_comparison.csv',index=False);write(root/'failures.json',failures);assert all(sha(p)==h for p,h in frozen.items());(root/'runner.py').write_bytes(Path(__file__).read_bytes());seal(root,'EXECUTED_EXPLORATORY_PENDING_REVIEW',completed=len(rows),blocked=len(failures));print('EXPANSION',len(rows),'complete',len(failures),'blocked',passed,flush=True)

if __name__=='__main__':run()
