"""Independent Phase5 model equations, covariance, decisions and financial replay."""
from pathlib import Path
import argparse,json,hashlib
import joblib
import numpy as np,pandas as pd
from scipy.optimize import linprog
from sklearn.covariance import LedoitWolf
from .phase5 import OUT,RUN,P2,COMPACT,REL,expert_budget,online_schedules
from .exit_replay import load_events,reconcile_events
from .operational_research import membership
from .lambdamart_paths import sha,write,seal
from .phase4 import load_schedule

def read(path):
    q=pd.read_csv(path,float_precision='round_trip')
    for key in ('decision','execution','label_end','start','end','date'):
        if key in q:q[key]=pd.to_datetime(q[key])
    return q

def models(root):
    rows=[];checks=[]
    for folder in sorted(root.glob('*/learning/*')):
        name=folder.name;market=folder.parent.parent.name
        panel=root/market/('transfer_training_panel.csv.gz' if name=='transfer' else name+'_training_panel.csv.gz');table=read(panel)
        records=json.loads((folder/'fit_records.json').read_text());by={r['path']:r for r in records}
        for record in records:
            assert sha(record['path'])==record['sha256'];cutoff=pd.Timestamp(record['cutoff']);q=table.loc[table.label_end.lt(cutoff)&table.fit_target.notna()].sort_values(['decision','ticker'])
            features=record['features'];fingerprint=hashlib.sha256(q[['decision','ticker','label_end','fit_target',*features]].to_csv(index=False).encode()).hexdigest()
            assert fingerprint==record['train_hash'] and len(q)==record['rows'] and q.decision.nunique()==record['groups']
            if name=='transfer':
                prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);mem=membership('ndx',prices)
                for date,g in q.groupby('decision'):assert not set(g.ticker)&mem.members(date)
            if name=='centered':assert np.nanmax(np.abs(table.groupby('decision').fit_target.mean()))<1e-14
            w=len(q)/(q.decision.nunique()*q.groupby('decision').decision.transform('size').to_numpy())
            x=q[features].to_numpy();mu=np.average(x,axis=0,weights=w);sd=np.sqrt(np.average((x-mu)**2,axis=0,weights=w));z=(x-mu)/sd
            y=q.fit_target.to_numpy();ym=np.average(y,weights=w);ys=np.sqrt(np.average((y-ym)**2,weights=w));yn=(y-ym)/ys
            zm=np.average(z,axis=0,weights=w);ynm=np.average(yn,weights=w);zc=z-zm;yc=yn-ynm
            expected=np.linalg.solve(zc.T@(w[:,None]*zc)+10*np.eye(len(features)),zc.T@(w*yc));intercept=ynm-zm@expected
            model=joblib.load(record['path']);np.testing.assert_allclose(model['scale'].mean_,mu,atol=1e-12,rtol=1e-12);np.testing.assert_allclose(model['scale'].scale_,sd,atol=1e-12,rtol=1e-12)
            np.testing.assert_allclose(model['model'].coef_,expected,atol=1e-10,rtol=1e-10);assert abs(model['model'].intercept_-intercept)<1e-10
            assert q.label_end.max()==pd.Timestamp(record['max_label_end'])<cutoff
            rows.append(dict(market=market,model=name,path=record['path'],cutoff=cutoff,rows=len(q),coefficient_error=float(np.max(np.abs(expected-model['model'].coef_)))))
        for file in ('predictions.csv.gz','validation_predictions.csv.gz'):
            pred=read(folder/file)
            for path,g in pred.groupby('model_id'):
                model=joblib.load(path);r=by[path];assert pd.Timestamp(r['cutoff'])<=g.decision.min()
                v=((g[r['features']].to_numpy()-model['scale'].mean_)/model['scale'].scale_)@model['model'].coef_+model['model'].intercept_
                v=v*model['sd']+model['mean'];np.testing.assert_allclose(v,g.prediction,atol=1e-10,rtol=1e-10)
                checks.append(dict(market=market,model=name,file=file,rows=len(g),max_score_error=float(np.max(np.abs(v-g.prediction)))))
    pd.DataFrame(rows).to_csv(OUT/'model_replay.csv',index=False);pd.DataFrame(checks).to_csv(OUT/'prediction_replay.csv',index=False);return rows,checks

def relations(root,prices):
    rows=[]
    for market in ('sp500','ndx'):
        table=read(root/market/'relationship_panel.csv.gz')
        for date,g in table.groupby('decision'):
            g=g.sort_values('ticker');p=prices.loc[:date,g.ticker].tail(127).to_numpy();r=np.log(p[1:]/p[:-1]);r-=r.mean(axis=0);sd=np.std(r,axis=0,ddof=1);z=r/sd
            # Independent time-Gram eigendecomposition instead of runner's SVD.
            eig,u=np.linalg.eigh(z@z.T);basis=u[:,-3:];f=basis@(basis.T@z);res=(z-f)*sd
            expected=np.column_stack([(f*f).sum(axis=0)/(z*z).sum(axis=0),np.expm1(res[-63:].sum(axis=0)),res[-63:].std(axis=0,ddof=1)*np.sqrt(252),((z.T@z/125).sum(axis=0)-1)/(len(g)-1)])
            np.testing.assert_allclose(expected,g[REL],atol=2e-10,rtol=2e-10)
            rows.append(dict(market=market,decision=date,rows=len(g),max_feature_error=float(np.max(np.abs(expected-g[REL].to_numpy())))))
    pd.DataFrame(rows).to_csv(OUT/'relationship_replay.csv',index=False);return rows

def weights(root,prices):
    rows=[]
    folders=sorted(root.glob('*/allocation/*'))+sorted(root.glob('*/stress2022/*'))
    for folder in folders:
        if not (folder/'weight_evidence.json').exists():continue
        records=json.loads((folder/'weight_evidence.json').read_text());method=folder.name.split('_')[-1];method='capped_erc' if folder.name.endswith('capped_erc') else 'full_lw' if folder.name.endswith('full_lw') else method
        for row in records:
            date=pd.Timestamp(row['decision']);names=row['names'];h=prices.loc[:date,names].tail(253).to_numpy();r=h[1:]/h[:-1]-1;lw=LedoitWolf().fit(r).covariance_;cov=np.array(row['estimated_covariance']);w=np.array(row['weights'])
            if method=='factor3':
                x=r-r.mean(axis=0);values,v=np.linalg.eigh(x.T@x/251);factor=(v[:,-3:]*values[-3:])@v[:,-3:].T;resdiag=np.diag(x.T@x/251-factor);expected=factor+np.diag(resdiag);expected+=np.eye(10)*1e-8*np.trace(expected)/10
            else:expected=lw
            np.testing.assert_allclose(cov,expected,atol=1e-12,rtol=1e-10);assert np.linalg.eigvalsh(cov).min()>0
            assert abs(w.sum()-1)<1e-9 and w.min()>=.01-1e-9 and w.max()<=.2+1e-9
            shares=w*(cov@w)/(w@cov@w);np.testing.assert_allclose(shares,row['variance_shares'],atol=1e-12)
            if method=='capped_erc':
                raw=np.array(row['uncapped_weights']);parts=raw*(cov@raw)/(raw@cov@raw);assert max(abs(parts-.1))<1e-5
                # Projection first-order condition on the bounded simplex.
                grad=2*(w-raw);lp=linprog(grad,A_eq=np.ones((1,10)),b_eq=[1],bounds=[(.01,.2)]*10,method='highs');assert lp.success and grad@(w-lp.x)<1e-8
            else:
                grad=2*cov@w/np.trace(cov);lp=linprog(grad,A_eq=np.ones((1,10)),b_eq=[1],bounds=[(.01,.2)]*10,method='highs');assert lp.success and grad@(w-lp.x)<2e-6
            rows.append(dict(market=folder.parent.parent.name,scope=folder.parent.name,strategy=folder.name,decision=date,hhi=float(w@w),max_variance_share=float(shares.max()),parity_deviation=float(max(abs(shares-.1)))))
    return rows

def ledgers(root,prices,events):
    results=[];orders=[];comparison=read(root/'comparison.csv')
    for (market,scope,name),group in comparison.groupby(['market','scope','strategy']):
        folder=root/market/scope/name;mem=membership(market,prices)
        for bps in (0,10,25):
            d=pd.read_csv(folder/f'{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');t=read(folder/f'{bps}bps_trades.csv');j=json.loads((folder/f'{bps}bps_events.json').read_text())
            results.append(dict(market=market,scope=scope,strategy=name,bps=bps,**reconcile_events(prices,d,t,bps,events,j)))
            sched=load_schedule(folder/f'{bps}bps_schedule.json');by={r['execution']:r for r in sched[:-1]}
            for trade in t.itertuples():
                r=by[trade.date];target=json.loads(trade.target_weights);assert trade.decision<trade.date
                assert set(target)-{'CASH'}<=mem.members(trade.decision)
                expected=r.get('variant_weights',{x:1/len(r['top']) for x in r['top']})
                for x in target:assert abs(target[x]-expected.get(x,0))<1e-12
                orders.append(dict(market=market,scope=scope,strategy=name,bps=bps,date=trade.date))
            if scope=='financial' and name in ('frozen_L0','P2_RIDGE','momentum'):
                old=pd.read_csv(P2/market/name/f'{bps}bps_daily.csv',index_col=0,parse_dates=True);np.testing.assert_allclose(d.equity,old.equity,rtol=1e-10,atol=1e-10)
    return results,orders

def review(root,stress):
    root=Path(root);stress=Path(stress)
    for p in (root,stress):
        m=json.loads((p/'manifest.json').read_text());assert all(sha(p/f)==h for f,h in m['artifacts_sha256'].items());assert all(sha(f)==h for f,h in json.loads((p/'frozen_hashes.json').read_text()).items())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events()
    a,b=models(root);print('MODEL EQUATIONS PASS',len(a),flush=True);c=relations(root,prices);print('RELATIONSHIPS PASS',len(c),flush=True)
    w=weights(root,prices)+weights(stress,prices);pd.DataFrame(w).to_csv(OUT/'risk_weight_replay.csv',index=False);print('WEIGHTS PASS',len(w),flush=True)
    l,o=ledgers(root,prices,events);ll,oo=ledgers(stress,prices,events);l+=ll;o+=oo
    pd.DataFrame(l).to_csv(OUT/'ledger_replay.csv',index=False);pd.DataFrame(o).to_csv(OUT/'order_replay.csv',index=False)
    feedback_checks=[]
    for market in ('sp500','ndx'):
        base=load_schedule(root/market/'base_schedule.json');new,e,feedback=online_schedules(prices,market,base)
        old=json.loads((root/market/'online_evidence.json').read_text());assert len(e)==len(old)
        for expected,observed in zip(e,old):
            assert pd.Timestamp(observed['max_feedback_end'])<pd.Timestamp(observed['decision']);np.testing.assert_allclose(expected['expert_weights'],observed['expert_weights'],atol=1e-14)
            feedback_checks.append(dict(market=market,decision=observed['decision'],max_end=observed['max_feedback_end']))
        for name,schedule in new.items():
            stored=load_schedule(root/market/'online'/name/'10bps_schedule.json')
            for arow,brow in zip(schedule,stored):
                for x,v in arow['variant_weights'].items():assert abs(v-brow['variant_weights'].get(x,0))<1e-14
    pd.DataFrame(feedback_checks).to_csv(OUT/'online_replay.csv',index=False)
    # Stress equal-weight control exactly matches previously saved 2022 economic outcomes.
    from .phase5_stress import SOURCE
    stress_controls=0
    for market in ('sp500','ndx'):
        for bps in (0,10,25):
            a0=pd.read_csv(stress/market/'stress2022/momentum_equal'/f'{bps}bps_daily.csv',index_col=0,parse_dates=True);b0=pd.read_csv(SOURCE/market/'followup2022/momentum_full'/f'{bps}bps_daily.csv',index_col=0,parse_dates=True)
            np.testing.assert_allclose(a0.equity,b0.equity,atol=1e-10,rtol=1e-10);stress_controls+=1
    v=dict(run=str(root),stress_run=str(stress),model_equations=len(a),prediction_groups=len(b),pca_decisions=len(c),weight_checks=len(w),complete_ledgers=len(l),order_checks=len(o),online_decisions=len(feedback_checks),stress_control_matches=stress_controls,
        max_score_error=max(x['max_score_error'] for x in b),max_wealth_error=max(x['max_wealth_error'] for x in l))
    write(OUT/'verification.json',v)
    for p in (root,stress):
        if not (p/'execution_manifest.json').exists():(p/'execution_manifest.json').write_bytes((p/'manifest.json').read_bytes())
        write(p/'verification.json',v);seal(p,'COMPLETE_REVIEWED',verification=v)
    print(v,flush=True);return v
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('stress',type=Path);a=p.parse_args();review(a.run,a.stress)
