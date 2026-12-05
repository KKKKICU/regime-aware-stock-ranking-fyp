"""Phase6C frozen-input diagnostics. No fitting or forecast-performance evaluation."""
from pathlib import Path
import hashlib,json
import joblib,numpy as np,pandas as pd,xgboost as xgb
from .engine import feature_frame
from .research import COMPACT
from .phase2 import predict as ridge_predict,SP,ND
from .lambdamart_paths import sha,write,seal
from .exit_replay import RUN

OUT=Path('reports/phase6c')
FROZEN=Path('artifacts/phase2/20261108T123253044687Z')
CACHE=Path('artifacts/price_verification/20261101T173925667047Z')
DATES=pd.to_datetime(['2026-05-29','2026-06-30','2026-07-31','2026-08-31'])


def read(path):
    q=pd.read_csv(path,float_precision='round_trip',usecols=lambda c:c!='target')
    for key in ('decision','execution','label_end','fit_cutoff','max_training_label_end'):
        if key in q:q[key]=pd.to_datetime(q[key])
    return q


def top(values):return set(values.sort_values(['value','ticker'],ascending=[False,True]).ticker.head(10))


def run():
    root=Path('artifacts/phase6c')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);print(root,flush=True)
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True,float_precision='round_trip')
    cache={p.stem+'.OQ':pd.read_csv(p,parse_dates=['date']).set_index('date').Close for p in sorted((CACHE/'tables').glob('*.csv'))}
    sources=[RUN/'price_close_panel.csv.gz',OUT/'PLAN.md',Path(__file__),Path('lab/price_evidence.py'),Path('lab/engine.py'),Path('lab/research.py'),Path('lab/phase2.py'),Path('lab/data.py')]
    sources += [p for p in CACHE.rglob('*') if p.is_file()]+[p for p in (OUT/'evidence').rglob('*') if p.is_file()]
    sources += [Path('reports/phase6/latest.json'),Path('reports/phase6b/latest.json')]
    for market in ('sp500','ndx'):
        sources += list((FROZEN/market/'P2_RIDGE').rglob('*.json'))+list((FROZEN/market/'P2_RIDGE'/'models').glob('*'))
        sources += [FROZEN/market/name/'predictions.csv.gz' for name in ('P2_RIDGE','frozen_L0')]
    for folder in (SP,ND/'ten_stopping'):
        records=json.loads((folder/'fit_records.json').read_text());sources+=[folder/'fit_records.json']+[Path(r['path']) for r in records]
    # The legacy pair is an explicit different-source diagnostic, never an LSEG substitute.
    legacy=Path('data/snapshots/7571ebb85860a5903431');sources += [legacy/'manifest.json',legacy/'raw/MSFT.csv',legacy/'raw/SPY.csv']
    frozen={str(p):sha(p) for p in sorted(set(sources))};write(root/'frozen_inputs.json',frozen)
    write(root/'registration.json',dict(parent='6977895',plan_sha256=sha(OUT/'PLAN.md'),model_fits=0,performance_metrics_permitted=False,scope='Frozen feature/score reproducibility;not economic ranking skill'))
    outcomes=[];coverage=[];native=[];modelcache={};featureerrors=[];scores=[];overlap=[]
    for market in ('sp500','ndx'):
        rp=read(FROZEN/market/'P2_RIDGE/predictions.csv.gz');lp=read(FROZEN/market/'frozen_L0/predictions.csv.gz')
        rr={r['path']:r for r in json.loads((FROZEN/market/'P2_RIDGE/fit_records.json').read_text())}
        folder=SP if market=='sp500' else ND/'ten_stopping';lr={r['tag']:r for r in json.loads((folder/'fit_records.json').read_text())}
        for day in DATES:
            a=rp.loc[rp.decision.eq(day)];b=lp.loc[lp.decision.eq(day)];common=sorted(set(a.ticker)&set(b.ticker)&set(cache));window=prices.loc[:day].tail(253);valid=[];external=window[['.SPX']].copy()
            for key in common:
                series=cache[key];dates=window.index;present=len(dates)==253 and dates.isin(series.index).all()
                error=float((window[key]-series.reindex(dates)).abs().max()) if present else np.nan
                finite=bool(present and np.isfinite(series.reindex(dates)).all() and series.reindex(dates).gt(0).all() and np.isfinite(window[key]).all())
                okay=bool(finite and error<=.00501)
                coverage.append(dict(market=market,decision=day,ticker=key,complete_independent_window=present,maximum_quote_difference=error,qualified_for_numerical_diagnostic=okay,reason='CORROBORATED253SESSION_PRICE_INPUTS' if okay else 'INCOMPLETE_LOOKBACK_OR_QUOTE_MISMATCH'))
                if okay:valid.append(key);external[key]=series.reindex(dates)
            overlap.append(dict(market=market,decision=day,cached_overlap=len(common),qualified=len(valid),minimum_comparison=15,status='NUMERICAL_DIAGNOSTIC_ONLY' if len(valid)>=15 else 'INSUFFICIENT_SHARED_SOURCE_COVERAGE'))
            if len(valid)<15:continue
            original=feature_frame(prices,day,benchmark='.SPX',candidates=valid);pub=feature_frame(external,day,benchmark='.SPX',candidates=valid)
            scaled=window[['.SPX',*valid]].copy();scaled[valid]*=7.;scaled['.SPX']*=.125
            sf=feature_frame(scaled,day,benchmark='.SPX',candidates=valid)
            assert set(original.index)==set(pub.index)==set(sf.index)==set(valid)
            x=a.set_index('ticker').loc[valid];y=b.set_index('ticker').loc[valid]
            np.testing.assert_allclose(original[COMPACT],x[COMPACT],atol=1e-10,rtol=1e-10)
            np.testing.assert_allclose(original[COMPACT],y[COMPACT],atol=1e-10,rtol=1e-10)
            np.testing.assert_allclose(original[COMPACT],sf[COMPACT],atol=1e-10,rtol=1e-10)
            featureerrors.append(dict(market=market,decision=day,max_source_vs_saved=float(np.max(np.abs(original[COMPACT].to_numpy()-x[COMPACT].to_numpy()))),max_constant_scale_feature_error=float(np.max(np.abs(original[COMPACT].to_numpy()-sf[COMPACT].to_numpy()))),max_publisher_rounding_feature_difference=float(np.max(np.abs(original[COMPACT].to_numpy()-pub[COMPACT].to_numpy())))))
            rec=rr[x.model_id.iloc[0]];lrec=lr[y.model_id.iloc[0]]
            for r,hkey in ((rec,'sha256'),(lrec,'model_sha256')):
                assert sha(r['path'])==r[hkey] and pd.Timestamp(r['max_label_end'])<pd.Timestamp(r['cutoff'])<=day
            assert rec['params']['alpha']==10. and lrec['representation']=='raw'
            if rec['path'] not in modelcache:modelcache[rec['path']]=joblib.load(rec['path'])
            if lrec['path'] not in modelcache:
                model=xgb.XGBRanker();model.load_model(lrec['path']);modelcache[lrec['path']]=model
            ridge=modelcache[rec['path']];ranker=modelcache[lrec['path']]
            rnative=ridge_predict(ridge,x);lnative=ranker.predict(y[COMPACT]);np.testing.assert_allclose(rnative,x.prediction,rtol=1e-12,atol=1e-12);np.testing.assert_array_equal(lnative,y.prediction.to_numpy(dtype=np.float32))
            native.append(dict(market=market,decision=day,ridge_rows=len(x),lambdamart_rows=len(y),ridge_error=float(np.max(np.abs(rnative-x.prediction))),ranker_error=float(np.max(np.abs(lnative-y.prediction.to_numpy(dtype=np.float32)))),training_labels_mature=True))
            for family in ('momentum','ridge','lambdamart'):
                results={}
                for name,frame in [('source_rebuilt',original),('publisher_rounded',pub),('constant_rescaled',sf)]:
                    value=frame.mom12_1.to_numpy() if family=='momentum' else ridge_predict(ridge,frame) if family=='ridge' else ranker.predict(frame[COMPACT])
                    results[name]=pd.DataFrame(dict(ticker=frame.index,value=value));scores+=results[name].assign(market=market,decision=day,family=family,input_view=name).to_dict('records')
                for view in ('publisher_rounded','constant_rescaled'):
                    u=results['source_rebuilt'];v=results[view];outcomes.append(dict(market=market,decision=day,family=family,candidates=len(valid),comparison=view,top10_overlap=len(top(u)&top(v)),score_order_spearman=float(u.value.corr(v.value,method='spearman')),max_score_difference=float(np.max(np.abs(u.value-v.value))),meaning='INPUT_REPRODUCIBILITY_NOT_PREDICTIVE_ACCURACY'))
    for name,rows in [('row_source_coverage',coverage),('diagnostic_candidate_counts',overlap),('feature_invariance',featureerrors),('native_prediction_replay',native),('score_reproducibility',outcomes),('diagnostic_scores',scores)]:pd.DataFrame(rows).to_csv(root/(name+'.csv'),index=False)
    pairs=[];pairsummary=[]
    for key in ('MSFT','SPY'):
        q=pd.read_csv(legacy/'raw'/(key+'.csv'),index_col=0,parse_dates=True);q=q.loc[q.index>='2015-01-01'].copy();factor=q['Adj Close']/q.Close;expected=1/(1-q.Dividends/q.Close.shift());error=(factor/factor.shift()-expected).abs();events=q.loc[q.Dividends.ne(0)|q['Stock Splits'].ne(0)]
        for day,r in events.iterrows():pairs.append(dict(provider='YAHOO_LEGACY_AUXILIARY_NOT_LSEG',ticker=key,date=day,close=r.Close,adjusted_close=r['Adj Close'],ratio=r['Adj Close']/r.Close,dividend=r.Dividends,split=r['Stock Splits'],daily_factor_identity_error=error.loc[day],as_traded_legal_share_certified=False))
        pairsummary.append(dict(provider='YAHOO_LEGACY_AUXILIARY_NOT_LSEG',ticker=key,rows=len(q),first=q.index.min(),last=q.index.max(),cash_dividend_rows=int(q.Dividends.ne(0).sum()),max_dividend_factor_identity_error=float(error.max()),note='Close may already be split-adjusted;not a raw legal-share certificate;no data inserted into LSEG'))
    pd.DataFrame(pairs).to_csv(root/'legacy_provider_paired_observations.csv',index=False);pd.DataFrame(pairsummary).to_csv(root/'legacy_pair_validation.csv',index=False)
    assert all(sha(p)==h for p,h in frozen.items());write(root/'verification.json',dict(model_fits=0,performance_metrics=0,new_backtests=0,cached_universe=len(cache),native_groups=len(native),native_prediction_rows=sum(r['ridge_rows']+r['lambdamart_rows'] for r in native),numerical_score_comparisons=len(outcomes),source_coverage_rows=len(coverage),max_rescale_feature_error=max([r['max_constant_scale_feature_error'] for r in featureerrors],default=None),scope='No economic label or performance comparison authorised;reproducibility on ex-post cached-universe only'))
    (root/'runner.py').write_bytes(Path(__file__).read_bytes());seal(root,'VERIFIED_NUMERICAL_DIAGNOSTICS_NOT_ECONOMIC_SKILL');write(OUT/'latest.json',dict(path=str(root),parent='6977895'));print(json.loads((root/'verification.json').read_text()),flush=True);return root

if __name__=='__main__':run()
