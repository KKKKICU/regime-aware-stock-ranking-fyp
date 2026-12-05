"""Independent bounded numerical checks. No model fitting or historical output writes."""
from pathlib import Path
import hashlib,json,math,platform,sqlite3,subprocess
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/independent_audit'
P2=ROOT/'artifacts/phase2/20261108T123253044687Z'
SNAP=ROOT/'data/lseg/snapshots/66d5c0c2d8af723b0ad2'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def independent_features(x,m):
    x=np.asarray(x,float);m=np.asarray(m,float)
    if x.shape!=(253,) or m.shape!=(253,) or not np.isfinite(x).all() or not np.isfinite(m).all() or np.min(x)<=0 or np.min(m)<=0:raise ValueError('Independent feature check requires253positive finite aligned source prices')
    r=x[1:]/x[:-1]-1;b=m[1:]/m[:-1]-1
    design=np.column_stack([np.ones(126),b[-126:]]);coef=np.linalg.lstsq(design,r[-126:],rcond=None)[0];res=r[-126:]-design@coef
    return dict(mom1=x[-1]/x[-22]-1,mom3=x[-1]/x[-64]-1,mom6=x[-1]/x[-127]-1,mom12_1=x[-22]/x[0]-1,ma50=x[-1]/np.mean(x[-50:])-1,ma200=x[-1]/np.mean(x[-200:])-1,vol63=np.std(r[-63:],ddof=1)*252**.5,vol252=np.std(r,ddof=1)*252**.5,downside63=np.linalg.norm(np.minimum(r[-63:],0))/63**.5*252**.5,drawdown252=np.max(1-x/np.maximum.accumulate(x)),beta126=coef[1],idio126=np.std(res,ddof=1)*252**.5)


def independent_metrics(q):
    e=q.equity.to_numpy()
    if len(e)<2 or q.index.has_duplicates or not q.index.is_monotonic_increasing or not np.isfinite(e).all() or np.min(e)<=0:raise ValueError('Invalid saved wealth path;no repaired/extrapolated metrics')
    r=e/np.r_[1,e[:-1]]-1;years=(q.index[-1]-q.index[0]).days/365.25
    dd=np.r_[1,e]/np.maximum.accumulate(np.r_[1,e])-1;down=np.sqrt(np.mean(np.minimum(r,0)**2))*np.sqrt(252)
    return dict(total=e[-1]-1,terminal_wealth=e[-1],cagr=e[-1]**(1/years)-1,max_drawdown=float(dd.min()),annual_vol=np.std(r,ddof=1)*np.sqrt(252),sharpe_zero_rf=np.mean(r)/np.std(r,ddof=1)*np.sqrt(252),sortino_zero_rf=np.mean(r)*252/down if down else np.nan)


def run():
    OUT.mkdir(parents=True,exist_ok=True);results={};inputs={}
    meta=json.loads((SNAP/'manifest.json').read_text());results['raw_workbook_hashes']={f:sha(SNAP/'raw'/f)==h for f,h in meta['raw_sha256'].items()}
    for f in meta['raw_sha256']:inputs[str((SNAP/'raw'/f).relative_to(ROOT))]=sha(SNAP/'raw'/f)
    # Re-read original Excel cells independently; no staging DB used for feature inputs.
    import openpyxl
    rows=[]
    w=openpyxl.load_workbook(SNAP/'raw/S&P500_PRICE.xlsx',read_only=True,data_only=True)
    for year in ('2025','2026'):
        for number,row in enumerate(w[year].iter_rows(min_row=2,values_only=True),2):
            for offset in (0,6):
                if row[offset] in ('AAPL.OQ','MSFT.OQ'):
                    rows.append(dict(ticker=row[offset],date=row[offset+2],price=row[offset+1],sheet=year,row=number,block=offset))
    w.close();raw=pd.DataFrame(rows);raw['date']=pd.to_datetime(raw.date);raw.price=pd.to_numeric(raw.price,errors='coerce')
    conflict=raw.groupby(['ticker','date']).price.nunique().gt(1);assert not conflict.any()
    raw=raw.drop_duplicates(['ticker','date']);p=raw.pivot(index='date',columns='ticker',values='price')
    w=openpyxl.load_workbook(SNAP/'raw/Benchmark.xlsx',read_only=True,data_only=True)
    obs=[(row[1],row[2]) for row in w['Sheet1'].iter_rows(min_row=2,values_only=True) if row[0]=='.SPX' and row[1] is not None];w.close()
    b=pd.Series({pd.Timestamp(d):v for d,v in obs},name='.SPX');p=p.join(b);cutoff=pd.Timestamp('2026-09-30');p=p.loc[(p.index>='2025-01-01')];p=p.loc[p.index.dayofweek<5]
    # Use real exchange sessions,not weekdays,including explicit missing-session rejection.
    from .data import sessions
    p=p.reindex(sessions(p.index.min(),p.index.max()));sample=p.loc[:cutoff].tail(253);assert sample.notna().all().all()
    from .engine import feature_frame
    actual=feature_frame(p,cutoff,'.SPX');checks=[]
    for ticker in ('AAPL.OQ','MSFT.OQ'):
        expected=independent_features(sample[ticker],sample['.SPX'])
        for key,value in expected.items():checks.append(dict(ticker=ticker,decision=str(cutoff.date()),feature=key,independent=value,implementation=float(actual.at[ticker,key]),absolute_error=abs(value-actual.at[ticker,key])))
    pd.DataFrame(checks).to_csv(OUT/'feature_recomputation.csv',index=False);assert max(x['absolute_error'] for x in checks)<1e-11
    future=p.copy();future.loc[future.index>cutoff]*=1000000
    np.testing.assert_array_equal(actual.to_numpy(),feature_frame(future,cutoff,'.SPX').to_numpy())
    prices=pd.read_csv(ROOT/'artifacts/lseg_runs/20261008T045750866811Z/price_close_panel.csv.gz',index_col=0,parse_dates=True)
    np.testing.assert_allclose(sample.to_numpy(),prices.reindex(index=sample.index,columns=sample.columns).to_numpy(),rtol=0,atol=0)
    results['features']=dict(raw_cell_records=len(raw),checks=len(checks),maximum_error=max(x['absolute_error'] for x in checks),future_mutation_invariant=True,normalised_panel_matches_raw=True,convention='PriceClose formulas only;not economic certification')
    # Independent eigenspace vs SVD PCA reconstruction.
    from .phase5 import relationship_values
    names=['AAPL.OQ','MSFT.OQ','AMZN.OQ','GOOG.OQ','META.OQ','NVDA.OQ','JPM.N','XOM.N','PG.N','COST.OQ']
    x=prices.loc[:cutoff,names].tail(127);r=np.diff(np.log(x.to_numpy()),axis=0);sd=np.std(r,axis=0,ddof=1);z=(r-r.mean(axis=0))/sd
    eigen,v=np.linalg.eigh(z.T@z);projector=v[:,-3:]@v[:,-3:].T;f=z@projector;res=(z-f)*sd;corr=z.T@z/125
    expected=np.column_stack([(f*f).sum(axis=0)/(z*z).sum(axis=0),np.expm1(res[-63:].sum(axis=0)),np.std(res[-63:],axis=0,ddof=1)*252**.5,(corr.sum(axis=0)-1)/(len(names)-1)])
    actual,_=relationship_values(prices,names,cutoff);np.testing.assert_allclose(actual,expected,rtol=0,atol=1e-11);results['pca']=dict(securities=10,maximum_error=float(np.max(abs(actual-expected))),scope='One trailing cross-section;not general PCA predictive validation')
    # Manual inference with persisted scalers/weights;no model helper's predict used.
    import joblib
    inference=[];chronology=[]
    for market in ('sp500','ndx'):
        for name in ('P2_RIDGE','P2_LOGIT','P2_RF','P2_MLP'):
            folder=P2/market/name;q=pd.read_csv(folder/'predictions.csv.gz',parse_dates=['decision','label_end']);g=q[q.decision.eq(q.decision.min())].copy();path=Path(g.model_id.iloc[0]);payload=joblib.load(ROOT/path);model=payload['model'];sc=payload['scale'];features=list(sc.feature_names_in_);xx=(g[features].to_numpy()-sc.mean_)/sc.scale_
            if name=='P2_RIDGE':value=(xx@model.coef_+model.intercept_)*payload['sd']+payload['mean']
            elif name=='P2_LOGIT':value=1/(1+np.exp(-(xx@model.coef_[0]+model.intercept_[0])))
            elif name=='P2_MLP':
                value=xx
                for i,(c,bias) in enumerate(zip(model.coefs_,model.intercepts_)):
                    value=value@c+bias
                    if i<len(model.coefs_)-1:value=np.tanh(value)
                value=value.ravel()*payload['sd']+payload['mean']
            else:
                leaves=[]
                for tree in model.estimators_:
                    t=tree.tree_;vals=[]
                    for one in xx:
                        node=0
                        # sklearn native tree traversal converts observations to float32.
                        one=one.astype(np.float32)
                        while t.children_left[node]!=-1:node=t.children_left[node] if one[t.feature[node]]<=t.threshold[node] else t.children_right[node]
                        vals.append(t.value[node].ravel()[0])
                    leaves.append(vals)
                value=np.mean(leaves,axis=0)*payload['sd']+payload['mean']
            error=float(np.max(abs(value-g.prediction)));assert error<1e-10
            inference.append(dict(market=market,model=name,rows=len(g),maximum_error=error,path=str(path),sha256=sha(ROOT/path)))
            records=json.loads((folder/'fit_records.json').read_text())
            for rec in records:
                ok=pd.Timestamp(rec['max_label_end'])<pd.Timestamp(rec['cutoff']);assert ok;chronology.append(dict(market=market,model=name,cutoff=rec['cutoff'],max_label_end=rec['max_label_end'],passes=bool(ok)))
    # Native frozen ranker,stored group identifiers and tree parameters.
    import xgboost as xgb
    folder=ROOT/'artifacts/full_timeline/20261102T071827859828Z/ten_stopping';q=pd.read_csv(folder/'predictions.csv.gz',parse_dates=['decision']);g=q[q.decision.eq(q.decision.min())]
    print('LAMBDA COLUMNS',list(g.columns),flush=True)
    modelid=g.model_id.iloc[0] if 'model_id' in g else None
    records=json.loads((folder/'fit_records.json').read_text())
    rec=next(r for r in records if str(r.get('model_id',''))==str(modelid)) if modelid is not None and any(str(r.get('model_id',''))==str(modelid) for r in records) else next(r for r in records if 'outer' in str(r.get('model_id',r.get('path',''))))
    path=Path(rec.get('path',rec.get('model_path',str(folder/'models'/f'{modelid}.json'))));path=path if path.is_absolute() else ROOT/path
    m=xgb.XGBRanker();m.load_model(path);from .research import COMPACT
    value=m.predict(g[COMPACT]);error=float(np.max(abs(value-g.prediction)));assert error<1e-10
    inference.append(dict(market='ndx',model='frozen_L0_LambdaMART_native',rows=len(g),maximum_error=error,path=str(path.relative_to(ROOT)),sha256=sha(path)))
    pd.DataFrame(inference).to_csv(OUT/'prediction_recomputation.csv',index=False);pd.DataFrame(chronology).to_csv(OUT/'chronology_checks.csv',index=False);results['prediction_rows']=sum(x['rows'] for x in inference)
    # Representative stock ledgers: reconstruct units/cash from original source marks.
    ledger=[];metric=[]
    for market,name in [('sp500','P2_RIDGE'),('ndx','P2_MLP')]:
        folder=P2/market/name;d=pd.read_csv(folder/'10bps_daily.csv',index_col=0,parse_dates=True);t=pd.read_csv(folder/'10bps_trades.csv',parse_dates=['date']);small=d.iloc[:45];tr=t[t.date.le(small.index[-1])].set_index('date');units={};cash=1.;previous=1.;maxerr=0.
        for date,row in small.iterrows():
            pre=cash+sum(n*prices.at[date,s] for s,n in units.items())
            if date in tr.index:
                order=tr.loc[date];old={s:n*prices.at[date,s] for s,n in units.items()};new=json.loads(order.post_stock_values);notional=sum(abs(new.get(s,0)-old.get(s,0)) for s in set(old)|set(new));fee=notional*.001
                assert abs(order.cost-fee)<1e-10 and abs(order.pre_equity-pre)<1e-10
                cash=float(order.post_cash);assert abs(sum(new.values())+cash+fee-pre)<1e-10;units={s:v/prices.at[date,s] for s,v in new.items()}
            actual=cash+sum(n*prices.at[date,s] for s,n in units.items());maxerr=max(maxerr,abs(actual-row.equity));assert maxerr<1e-10;assert abs(actual/previous-1-row.net_return)<1e-10;previous=actual
        ledger.append(dict(market=market,strategy=name,sessions=len(small),maximum_equity_error=maxerr,events='No terminal event in bounded sample;not a legal-share certificate'))
        calc=independent_metrics(d);source=pd.read_csv(P2/'comparison.csv');saved=source[source.market.eq(market)&source.name.eq(name)&source.bps.eq(10)].iloc[0]
        for key,value in calc.items():
            if key in saved:metric.append(dict(market=market,strategy=name,metric=key,independent=value,saved=float(saved[key]),absolute_error=abs(value-saved[key])))
        prev=np.r_[1,d.equity.to_numpy()[:-1]];cols=[c for c in d if c.startswith('contrib_')];attr=d[cols].fillna(0).to_numpy()*prev[:,None];assert abs(attr.sum()-(d.equity.iloc[-1]-1))<1e-9
    pd.DataFrame(ledger).to_csv(OUT/'ledger_recomputation.csv',index=False);pd.DataFrame(metric).to_csv(OUT/'performance_recomputation.csv',index=False);assert max(x['absolute_error'] for x in metric)<1e-10
    results['ledger_checks']=ledger;results['performance_maximum_error']=max(x['absolute_error'] for x in metric)
    # Current catalog bytes checked independently of catalog readers.
    catalog=json.loads((ROOT/'reports/phase7a/study_inventory.json').read_text());assets={a['path']:a['sha256'] for s in catalog['studies'] for a in s['resources']+s['comparisons']+list(s['curves'].values())}
    bad=[p for p,h in assets.items() if sha(ROOT/p)!=h];assert not bad;results['catalog_resources']=len(assets)
    results.update(parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),python=platform.python_version(),scope='Bounded independent samples;not every fit or economic return certified',input_hashes=inputs,source_sha256=sha(__file__))
    (OUT/'independent_checks.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))

if __name__=='__main__':run()
