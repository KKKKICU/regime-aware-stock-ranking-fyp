"""Independent input, fitted-equation, lineage and portfolio audit for FINANCIAL-INFO-1."""
from pathlib import Path
import argparse,json,warnings
import joblib,numpy as np,pandas as pd,xgboost as xgb
from .financial_data import ROOT,SAMPLE,filings
from .financial_features import FEATURES
from .financial_experiment import prepare,mature,fingerprint,predict,columns,ARMS,FAMILIES
from .phase2 import inputs
from .six_models import equal_month_weights
from .lambdamart_paths import sha,write,seal

def preflight(data=ROOT):
    data=Path(data);ident=pd.read_csv(data/'dated_identity_decisions.csv');sample=pd.read_csv(SAMPLE);assert len(ident)==len(sample)==64;assert not ident.duplicated(['market','ric']).any();assert set(ident.ric)==set(sample.ric)
    for r in ident.itertuples():
        assert sha(r.document_path)==r.document_sha256
        if r.feature_join_approved:
            assert r.metadata_linked and r.status=='DATED_ISSUER_AND_SECURITY' and r.security_evidence
            assert pd.Timestamp(r.index_date)<=pd.Timestamp(r.valid_from)
            f=filings(data,r.cik);assert len(f.loc[f.accessionNumber.eq(r.accession)&f.filingDate.eq(r.index_date)])==1
    evidence=pd.read_csv(data/'feature_evidence.csv.gz',parse_dates=['decision','max_available']);known=evidence.dropna(subset=['max_available']);assert (known.max_available<=known.decision).all()
    for m in ('sp500','ndx'):
        q=pd.read_csv(data/f'{m}_panel.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip');original,_,_=inputs(m);z=original.loc[original.ticker.isin(sample.loc[sample.market.eq(m),'ric'])].reset_index(drop=True)
        pd.testing.assert_frame_equal(q[z.columns].reset_index(drop=True),z,check_exact=True)
        by=ident.set_index('ric')
        for r in q.itertuples():
            if any(pd.notna(getattr(r,f)) for f in FEATURES):
                assert by.at[r.ticker,'feature_join_approved'] and r.decision>=pd.Timestamp(by.at[r.ticker,'valid_from'])
                end=by.at[r.ticker,'valid_to'];assert pd.isna(end) or r.decision<pd.Timestamp(end)
    records=json.loads((data/'downloads.json').read_text());assert all(sha(r['path'])==r['sha256'] for r in records if r.get('http_status')==200)
    result=dict(identity_rows=len(ident),approved=int(ident.feature_join_approved.sum()),source_downloads=len(records),source_bytes=sum(r.get('bytes',0) for r in records),evidenced_stock_months=len(known),original_price_features_targets_unchanged=True,availability_cutoffs_verified=True)
    write(data/'preflight_checks.json',result);print(result,flush=True);return result

def review(root):
    root=Path(root);reg=json.loads((root/'registration.json').read_text());data=Path(reg['data_root']);check=preflight(data);frozen=json.loads((root/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in frozen.items());models=0;predictions=0;maxridge=0.;cutoffs=[]
    for market in ('sp500','ndx'):
        if not (root/market).exists():continue
        source=prepare(pd.read_csv(data/f'{market}_panel.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip'));sets=[]
        for family in FAMILIES:
            for arm in ARMS:
                folder=root/market/'learning'/(family+'_'+arm);pred=pd.read_csv(folder/'predictions.csv.gz',parse_dates=['decision','execution','label_end','fit_cutoff','max_training_label_end'],float_precision='round_trip');valid=pd.read_csv(folder/'validation_predictions.csv.gz',parse_dates=['decision','execution','label_end','fit_cutoff','max_training_label_end'],float_precision='round_trip');sets.append(set(zip(pred.decision,pred.ticker)));records=json.loads((folder/'fit_records.json').read_text())
                assert (pred.max_training_label_end<pred.fit_cutoff).all() and (pred.fit_cutoff<=pred.decision).all()
                for rec in records:
                    assert sha(rec['path'])==rec['sha256'];q=mature(source,rec['cutoff']);cols=rec['features'];assert fingerprint(q,cols)==rec['train_hash'];assert q.label_end.max()<pd.Timestamp(rec['cutoff'])
                    if rec['kind']=='validation':assert valid.loc[valid.model_id.eq(rec['path']),'label_end'].max()<pd.Timestamp(rec['outer_cutoff'])
                    if family=='ridge':
                        payload=joblib.load(rec['path']);pd.testing.assert_series_equal(payload['medians'],q[cols].median().fillna(0.))
                        w=equal_month_weights(q);x=payload['scale'].transform(q[cols].fillna(payload['medians']));x=np.column_stack([np.ones(len(q)),x]);y=(q.target.to_numpy()-payload['mean'])/payload['sd'];pen=np.eye(x.shape[1])*10.;pen[0,0]=0.;coef=np.linalg.solve(x.T@(w[:,None]*x)+pen,x.T@(w*y));actual=np.r_[payload['model'].intercept_,payload['model'].coef_];err=float(abs(coef-actual).max());maxridge=max(maxridge,err);assert err<1e-8
                    else:
                        model=xgb.XGBRanker();model.load_model(rec['path']);payload=dict(family=family,features=cols,model=model);native=json.loads(model.get_booster().save_config())['learner']['objective'];assert native['name']=='rank:ndcg' and native['lambdarank_param']['ndcg_exp_gain']=='1';assert model.get_booster().num_boosted_rounds()==100
                    for saved in (pred,valid):
                        z=saved.loc[saved.model_id.eq(rec['path'])]
                        if len(z):
                            actual=predict(payload,z)
                            # XGBoost emits float32; pandas CSV preserves its short round-trip
                            # representation, not all binary32 digits as a binary64 decimal.
                            if family=='lambdamart':np.testing.assert_array_equal(actual,z.prediction.to_numpy(dtype=np.float32))
                            else:np.testing.assert_allclose(actual,z.prediction,atol=1e-12,rtol=1e-12)
                            predictions+=len(z)
                    models+=1;cutoffs.append(dict(market=market,family=family,arm=arm,kind=rec['kind'],cutoff=rec['cutoff'],maximum_label_end=rec['max_label_end']))
        assert all(s==sets[0] for s in sets)
    comparison=pd.read_csv(root/'comparison.csv');failures=json.loads((root/'failures.json').read_text());checks=[];orders=[]
    from .exit_replay import RUN,load_events,reconcile_events
    from .operational_research import membership
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events()
    for p in root.glob('*/portfolios/*/checks.json'):
        folder=p.parent;market=folder.parent.parent.name;mem=membership(market,prices)
        for c in json.loads(p.read_text()):
            bps=c['bps'];prefix='prefix_' if c.get('prefix') else '';d=pd.read_csv(folder/f'{prefix}{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');t=pd.read_csv(folder/f'{prefix}{bps}bps_trades.csv',parse_dates=['date','decision'],float_precision='round_trip');j=json.loads((folder/f'{prefix}{bps}bps_events.json').read_text())
            checks.append(dict(folder=str(folder),prefix=bool(prefix),bps=bps,**reconcile_events(prices,d,t,bps,events,j)))
            schedule=json.loads((folder/f'{bps}bps_schedule.json').read_text());by={pd.Timestamp(r['execution']):r for r in schedule[:-1]}
            for trade in t.itertuples():
                r=by[trade.date];target=json.loads(trade.target_weights);assert trade.decision<trade.date
                if folder.name!='native_index':assert set(target)-{'CASH'}<=mem.members(trade.decision)
                expected=r.get('variant_weights',{x:1/len(r['top']) for x in r['top']})
                assert set(target)==set(expected)
                for x in target:assert abs(target[x]-expected[x])<1e-12
                orders.append(dict(market=market,strategy=folder.name,bps=bps,prefix=bool(prefix),execution=trade.date))
    pd.DataFrame(checks).to_csv(root/'ledger_replay.csv',index=False);pd.DataFrame(orders).to_csv(root/'order_replay.csv',index=False)
    write(root/'review_checks.json',dict(**check,fits_reloaded=models,predictions_reproduced=predictions,max_ridge_equation_difference=maxridge,complete_ledgers=len(comparison),blocked_ledgers=len(failures),reconciled_ledgers=len(checks),orders_verified=len(orders),maximum_wealth_error=max(c['max_wealth_error'] for c in checks),all_information_arms_share_candidates=True,untouched_holdout=False))
    pd.DataFrame(cutoffs).to_csv(root/'cutoff_audit.csv',index=False);seal(root,'VERIFIED_EXPLORATORY',complete_ledgers=len(comparison),blocked_ledgers=len(failures),reloaded_fits=models);print(json.loads((root/'review_checks.json').read_text()),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['preflight','review']);p.add_argument('path',nargs='?',type=Path);a=p.parse_args();preflight(a.path or ROOT) if a.command=='preflight' else review(a.path)
