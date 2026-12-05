"""Independent checks of expansion fits and decision-known reliability thresholds."""
from pathlib import Path
import json
import joblib,numpy as np,pandas as pd,xgboost as xgb
from .followup_data import ROOT,OUT
from .followup_events import OLD,event_overlay,read_schedule
from .followup_experiment import preflight
from .financial_experiment import prepare,mature,fingerprint,predict,ARMS,FAMILIES
from .six_models import equal_month_weights
from .research import COMPACT
from .exit_replay import RUN,reconcile_events
from .operational_research import membership
from .lambdamart_paths import sha,write,seal,metrics
from .recommendation_reliability import decision_indicators,INDICATORS,past_median

def review():
    parent=Path(json.loads((OUT/'events_run.json').read_text())['path']);root=parent/'expanded';preflight();frozen=json.loads((root/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in frozen.items());checks=[];fits=0;scores=0;maximum=0.;cohorts=[]
    for market in json.loads((root/'registration.json').read_text())['passed']:
        table=prepare(pd.read_csv(ROOT/f'{market}_panel.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip'));sets=[]
        for folder in (root/market/'learning').iterdir():
            pred=pd.read_csv(folder/'predictions.csv.gz',parse_dates=['decision','label_end','fit_cutoff','max_training_label_end'],float_precision='round_trip');valid=pd.read_csv(folder/'validation_predictions.csv.gz',parse_dates=['decision','label_end'],float_precision='round_trip');sets.append(set(zip(pred.decision,pred.ticker)));assert (pred.max_training_label_end<pred.fit_cutoff).all() and (pred.fit_cutoff<=pred.decision).all()
            for r in json.loads((folder/'fit_records.json').read_text()):
                assert sha(r['path'])==r['sha256'];q=mature(table,r['cutoff']);cols=r['features'];assert fingerprint(q,cols)==r['train_hash'];assert q.label_end.max()<pd.Timestamp(r['cutoff'])
                if r['kind']=='validation':assert valid.loc[valid.model_id.eq(r['path']),'label_end'].max()<pd.Timestamp(r['outer_cutoff'])
                if r['family']=='ridge':
                    payload=joblib.load(r['path']);pd.testing.assert_series_equal(payload['medians'],q[cols].median().fillna(0.));w=equal_month_weights(q);z=payload['scale'].transform(q[cols].fillna(payload['medians']));x=np.column_stack([np.ones(len(q)),z]);y=(q.target.to_numpy()-payload['mean'])/payload['sd'];pen=np.eye(x.shape[1])*10;pen[0,0]=0.;coef=np.linalg.solve(x.T@(w[:,None]*x)+pen,x.T@(w*y));error=float(np.max(np.abs(coef-np.r_[payload['model'].intercept_,payload['model'].coef_])));assert error<1e-8;maximum=max(maximum,error)
                else:
                    m=xgb.XGBRanker();m.load_model(r['path']);payload=dict(family='lambdamart',features=cols,model=m);assert m.get_booster().num_boosted_rounds()==100;native=json.loads(m.get_booster().save_config())['learner']['objective'];assert native['name']=='rank:ndcg' and native['lambdarank_param']['ndcg_exp_gain']=='1'
                for frame in (pred,valid):
                    z=frame.loc[frame.model_id.eq(r['path'])]
                    if len(z):
                        if r['family']=='lambdamart':np.testing.assert_array_equal(predict(payload,z),z.prediction.to_numpy(dtype=np.float32))
                        else:np.testing.assert_allclose(predict(payload,z),z.prediction,atol=1e-12,rtol=1e-12)
                        scores+=len(z)
                fits+=1
        assert all(s==sets[0] for s in sets);cohorts.append(dict(market=market,common_candidate_rows=len(sets[0])))
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);events=event_overlay();orders=0
    folders=[(p,events) for p in root.glob('*/portfolios/*')]+[(p,event_overlay(True)) for p in (root/'wba_cash_only_right_writeoff').glob('*/portfolios/*')]
    for folder,case_events in folders:
        market=folder.parent.parent.name;members=membership(market,prices)
        for c in json.loads((folder/'checks.json').read_text()):
            prefix='prefix_' if c.get('prefix') else '';bps=c['bps'];d=pd.read_csv(folder/f'{prefix}{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');t=pd.read_csv(folder/f'{prefix}{bps}bps_trades.csv',parse_dates=['date','decision'],float_precision='round_trip');j=json.loads((folder/f'{prefix}{bps}bps_events.json').read_text());checks.append(dict(folder=str(folder),bps=bps,prefix=bool(prefix),**reconcile_events(prices,d,t,bps,case_events,j)));schedule=read_schedule(folder/f'{bps}bps_schedule.json');by={r['execution']:r for r in schedule[:-1]}
            for trade in t.itertuples():
                r=by[trade.date];target=json.loads(trade.target_weights);expected=r.get('variant_weights',{x:1/len(r['top']) for x in r['top']});assert set(target)==set(expected)
                if folder.name!='native_index':assert set(target)-{'CASH'}<=members.members(trade.decision)
                for x,v in expected.items():assert abs(target[x]-v)<1e-12
                assert trade.decision<trade.date;orders+=1
    pd.DataFrame(checks).to_csv(root/'independent_ledger_replay.csv',index=False)
    rel=parent/'reliability_v2';strata=pd.read_csv(rel/'coverage_strata.csv',parse_dates=['decision','label_end','threshold_latest_label_end']);decision=pd.read_csv(rel/'decision_indicators_and_outcomes.csv',parse_dates=['decision','label_end']);vchecks=0;indicator_checks=0
    for market in ('sp500','ndx'):
        rank=pd.read_csv(OLD/market/'learning/lambdamart_A_price/predictions.csv.gz',parse_dates=['decision','label_end'],float_precision='round_trip');ridge=pd.read_csv(OLD/market/'learning/ridge_A_price/predictions.csv.gz',parse_dates=['decision','label_end'],float_precision='round_trip');v=pd.read_csv(rel/f'{market}_earlier_validation_indicators.csv',parse_dates=['decision','label_end']);known=decision.loc[decision.market.eq(market)]
        validation=pd.read_csv(OLD/market/'learning/lambdamart_A_price/validation_predictions.csv.gz',parse_dates=['decision','label_end'],float_precision='round_trip');fit_records=json.loads((OLD/market/'learning/lambdamart_A_price/fit_records.json').read_text());records_by_path={r['path']:r for r in fit_records}
        for date,g in rank.groupby('decision'):
            values,_=decision_indicators(g,ridge.loc[ridge.decision.eq(date)],prices,'.SPX' if market=='sp500' else '.NDX');saved=known.loc[known.decision.eq(date)].iloc[0]
            for col,value in values.items():np.testing.assert_allclose(value,saved[col],atol=1e-12,equal_nan=True);indicator_checks+=1
            expected_update=np.nan
            if pd.notna(saved.previous_model):
                record=records_by_path[saved.previous_model];assert sha(record['path'])==record['sha256'];assert pd.Timestamp(record['max_label_end'])<pd.Timestamp(record['cutoff'])<pd.Timestamp(records_by_path[saved.model_id]['cutoff'])<=date
                m=xgb.XGBRanker();m.load_model(record['path']);z=g.copy();z['old_score']=m.predict(g[COMPACT]);prior=set(z.sort_values(['old_score','ticker'],ascending=[False,True]).ticker.head(10));current=set(g.sort_values(['prediction','ticker'],ascending=[False,True]).ticker.head(10));expected_update=len(prior&current)/10
            np.testing.assert_allclose(expected_update,saved.update_stability,atol=1e-12,equal_nan=True);indicator_checks+=1
            year=validation.loc[validation.validation_year.eq(date.year)];expected_health=metrics(year).rank_ic.mean();np.testing.assert_allclose(expected_health,saved.validation_health,atol=1e-12);indicator_checks+=1
            for row in strata.loc[strata.market.eq(market)&strata.decision.eq(date)].itertuples():
                if row.indicator=='validation_health':threshold=0.
                elif row.indicator=='update_stability':threshold,end,count=past_median(known,'update_stability',date);assert count==row.threshold_rows
                else:
                    earlier=v.loc[v.year.eq(date.year)];assert earlier.label_end.max()<date;threshold=float(earlier[row.indicator].median())
                np.testing.assert_allclose(threshold,row.threshold,atol=1e-12,equal_nan=True)
                if pd.notna(row.threshold_latest_label_end):assert row.threshold_latest_label_end<date
                if pd.notna(row.high):assert bool(row.high)==(INDICATORS[row.indicator]*saved[row.indicator]>=INDICATORS[row.indicator]*threshold)
                vchecks+=1
    write(parent/'followup_verification.json',dict(expansion_fits_reloaded=fits,expansion_predictions_reproduced=scores,ridge_equation_error=maximum,expansion_ledgers_reconciled=len(checks),expansion_order_checks=orders,expansion_max_wealth_error=max(c['max_wealth_error'] for c in checks),reliability_base_indicator_checks=indicator_checks,reliability_threshold_checks=vchecks,common_candidates=cohorts,independent_holdout=False));seal(root,'VERIFIED_EXPLORATORY_WITH_EXIT_BLOCKS');seal(rel,'VERIFIED_EXPLORATORY_RQ3');print(json.loads((parent/'followup_verification.json').read_text()),flush=True)

if __name__=='__main__':review()
