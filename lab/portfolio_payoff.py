"""Portfolio payoff forecasts on frozen OOS baskets; no ranker training."""
from __future__ import annotations
import json
import hashlib
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from .engine import simulate
from .accounting import execute
from .exit_replay import RUN,load_events,reconcile_events
from .research import summarize
from .portfolio_risk import load_schedule,build_schedule,risk_estimate
from .sp500_transfer import research_frozen_hashes
from .operational_research import membership
from .lambdamart_paths import sha,write,seal

SOURCE=Path('artifacts/sp500_transfer/20261102T091258362359Z')
LOSS_SOURCE=Path('artifacts/learned_downside/20261103T014217276267Z')
OUT=Path('reports/portfolio_payoff')
X=['market_return63','breadth200','basket_vol63']
Y=['upside','downside','downside_square']
POLICIES=['full','fixed50','vol20','stock_loss','payoff_mean','payoff_conditional']
CONFIG=dict(study='PORTFOLIO-PAYOFF-1',features=X,targets=Y,ridge_alpha=10.,solver='svd',
    minimum_train=12,validation_periods=6,gamma=5.,actions=[0,.25,.5,.75,1.],costs=[0,5,10,25],
    decision_frequency='monthly',refits='first eligible and Jan/Apr/Jul/Oct decision months',cash_yield=0)


def portfolio_table(prices,base,states):
    rows=[]
    for a,b in zip(base[:-1],base[1:]):
        path=prices.loc[a['execution']:b['execution'],a['top']]
        if not np.isfinite(path).all().all() or path.le(0).any().any():raise ValueError('missing portfolio outcome; no skipping')
        wealth=path.div(path.iloc[0]).mean(axis=1);r=float(wealth.iloc[-1]-1)
        known=states.loc[a['decision']]
        risk=risk_estimate(prices,a['decision'],{s:.1 for s in a['top']})
        rows.append(dict(decision=a['decision'],execution=a['execution'],label_end=b['execution'],
            portfolio_return=r,upside=max(r,0),downside=max(-r,0),downside_square=max(-r,0)**2,
            adverse_excursion=max(0.,float(1-wealth.min())),within_period_drawdown=float(-(wealth/wealth.cummax()-1).min()),
            market_return63=float(known.market_return63),breadth200=float(known.breadth200),basket_vol63=risk['vol']))
    return pd.DataFrame(rows)


def available_rows(table,cutoff):
    return table.loc[table.label_end.lt(pd.Timestamp(cutoff))].sort_values('decision').reset_index(drop=True)


def validation_rows(table,cutoff):
    available=available_rows(table,cutoff);valid=available.tail(CONFIG['validation_periods'])
    if len(valid)<CONFIG['validation_periods']:raise ValueError('fewer than six mature validation periods')
    for date in valid.decision:
        if len(available_rows(table,date))<CONFIG['minimum_train']:raise ValueError('fewer than twelve purged inner training periods')
    return valid


def projected(values):
    result=np.maximum(np.asarray(values,dtype=float),0).copy()
    result[...,2]=np.maximum(result[...,2],result[...,1]**2)
    if not np.isfinite(result).all():raise ValueError('nonfinite partial moment forecast')
    return result


def fit(train,cutoff,path,tag,strategy):
    if len(train)<CONFIG['minimum_train'] or not train.label_end.lt(pd.Timestamp(cutoff)).all():
        raise ValueError('insufficient or unmatured portfolio training history')
    if not np.isfinite(train[X+Y]).all().all():raise ValueError('missing portfolio training value')
    model=make_pipeline(StandardScaler(),Ridge(alpha=CONFIG['ridge_alpha'],solver=CONFIG['solver']))
    model.fit(train[X],train[Y]);joblib.dump(model,path)
    digest=hashlib.sha256(pd.util.hash_pandas_object(train[['decision','label_end']+X+Y],index=False).to_numpy().tobytes()).hexdigest()
    record=dict(strategy=strategy,tag=tag,path=str(path),model_sha256=sha(path),cutoff=str(cutoff),
        max_label_end=str(train.label_end.max()),n=len(train),training_sha256=digest,
        mean=train[Y].mean().to_list(),scaler_mean=model['standardscaler'].mean_.tolist(),
        scaler_scale=model['standardscaler'].scale_.tolist(),coefficients=model['ridge'].coef_.tolist(),
        intercept=model['ridge'].intercept_.tolist())
    return model,record


def gate_from_rows(rows):
    q=pd.DataFrame(rows);evidence={};conditions={}
    for target in Y:
        model=float(np.sum((q['pred_'+target]-q[target])**2))
        baseline=float(np.sum((q['mean_'+target]-q[target])**2))
        evidence[target]=dict(model_sse=model,mean_sse=baseline,skill=1-model/baseline if baseline>0 else None)
        conditions[target]=(baseline>0 and model<baseline) if target!='downside_square' else model<=baseline
    return dict(active=all(conditions.values()),conditions=conditions,evidence=evidence)


def forecasts(table,folder,strategy):
    # Cutoff dates overlap between selectors; never overwrite another selector's model.
    folder=Path(folder)/strategy;folder.mkdir(parents=True,exist_ok=False)
    records=[];predictions=[];gates=[];validation=[];excluded=[];model=None
    for row in table.itertuples():
        d=row.decision
        try:valid=validation_rows(table,d)
        except ValueError as exc:excluded.append(dict(decision=d,reason=str(exc),matured=len(available_rows(table,d))));continue
        if model is None or d.month in [1,4,7,10]:
            validation_block=[]
            for v in valid.itertuples():
                train=available_rows(table,v.decision);tag=f'inner_{d:%Y%m%d}_{v.decision:%Y%m%d}'
                inner,record=fit(train,v.decision,folder/f'{tag}.joblib',tag,strategy);records.append(record)
                frame=table.loc[table.decision.eq(v.decision)]
                raw=inner.predict(frame[X])[0];pred=projected(raw);mean=projected(train[Y].mean().to_numpy())
                val=dict(strategy=strategy,outer_cutoff=d,decision=v.decision,label_end=v.label_end,tag=tag)
                for k,y in enumerate(Y):val[y]=getattr(v,y);val['pred_'+y]=pred[k];val['raw_'+y]=raw[k];val['mean_'+y]=mean[k]
                validation_block.append(val)
            gate=gate_from_rows(validation_block);gate.update(strategy=strategy,cutoff=str(d))
            gates.append(gate);validation.extend(validation_block)
            train=available_rows(table,d);tag=f'outer_{d:%Y%m%d}'
            model,record=fit(train,d,folder/f'{tag}.joblib',tag,strategy);records.append(record)
            mean=projected(train[Y].mean().to_numpy())
        frame=table.loc[table.decision.eq(d)];raw=model.predict(frame[X])[0];pred=projected(raw)
        value=dict(strategy=strategy,decision=d,execution=row.execution,label_end=row.label_end,
            fit_cutoff=record['cutoff'],max_training_label_end=record['max_label_end'],gate_active=gate['active'],tag=record['tag'])
        for k,y in enumerate(Y):value[y]=getattr(row,y);value['pred_'+y]=pred[k];value['raw_'+y]=raw[k];value['mean_'+y]=mean[k]
        predictions.append(value)
    return pd.DataFrame(predictions),records,gates,pd.DataFrame(validation),pd.DataFrame(excluded)


def choose_action(moment,old_weights,names,bps):
    up,down,square=projected(moment)
    candidates=[]
    for e in CONFIG['actions']:
        target={s:e/len(names) for s in names}
        turnover=sum(abs(target.get(s,0)-old_weights.get(s,0)) for s in sorted(set(target)|set(old_weights)))
        cost=bps/10000*turnover
        utility=e*(up-down)-CONFIG['gamma']/2*e*e*square-cost
        candidates.append(dict(exposure=e,utility=float(utility),estimated_turnover=turnover,estimated_cost=cost))
    best=max(r['utility'] for r in candidates)
    tied=[r for r in candidates if abs(r['utility']-best)<=1e-12]
    chosen=min(tied,key=lambda r:(r['estimated_turnover'],r['exposure']))
    return chosen,candidates


def decision_schedule(prices,base,pred,policy,bps):
    """Online planning; actual close quotes only mark/execute an earlier signal."""
    if policy not in ['payoff_mean','payoff_conditional']:raise ValueError('unknown payoff policy')
    by_execution={r['execution']:r for r in base[:-1]};by_decision={r['decision']:r for r in base[:-1]}
    forecasts_=pred.set_index('decision');shares={};cash=1.;pending=None;schedule=[];signals=[];preview=[]
    for date in prices.loc[base[0]['decision']:base[-1]['execution']].index:
        old={s:n*prices.at[date,s] for s,n in shares.items()}
        if any(not np.isfinite(v) or v<=0 for v in old.values()):raise ValueError('missing held price')
        pre=cash+sum(old.values())
        if date in by_execution:
            if pending is None:raise AssertionError('missing earlier exposure decision')
            row=by_execution[date];e=pending['exposure'];target={s:e/10 for s in row['top']};target['CASH']=1-e
            order=execute(pre,old,target,bps);shares={s:v/prices.at[date,s] for s,v in order['stock_values'].items()};cash=order['cash'];pre=order['post']
            schedule.append(dict(row,variant_weights=target));pending=None
        if date>=base[0]['execution']:preview.append(dict(date=date,equity=pre,cash=cash))
        if date in by_decision:
            row=by_decision[date];forecast=forecasts_.loc[date]
            conditional=policy=='payoff_conditional' and forecast.gate_active
            prefix='pred_' if conditional else 'mean_';moments=[forecast[prefix+y] for y in Y]
            weights={s:n*prices.at[date,s]/pre for s,n in shares.items()}
            action,candidates=choose_action(moments,weights,row['top'],bps);pending=action
            signals.append(dict(decision=date,execution=row['execution'],policy=policy,bps=bps,
                conditional_active=bool(conditional),forecast_tag=forecast.tag,old_weights=json.dumps(weights,sort_keys=True),
                moment=json.dumps(list(moments)),candidates=json.dumps(candidates),**action))
    schedule.append(dict(base[-1],variant_weights={'CASH':1.}))
    return schedule,pd.DataFrame(signals),pd.DataFrame(preview).set_index('date')


def constant_schedule(base,e):
    return [dict(r,variant_weights={**{s:e/10 for s in r['top']},'CASH':1-e}) for r in base]


def run():
    root=Path('artifacts/portfolio_payoff')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);(root/'models').mkdir()
    frozen=json.loads((LOSS_SOURCE/'frozen_hashes.json').read_text())
    for folder in [SOURCE,LOSS_SOURCE]:frozen.update({str(p):sha(p) for p in folder.rglob('*') if p.is_file()})
    frozen=research_frozen_hashes(frozen);assert all(sha(p)==h for p,h in frozen.items())
    write(root/'frozen_hashes.json',frozen);write(root/'config.json',CONFIG)
    (root/'PLAN.md').write_bytes((OUT/'PLAN.md').read_bytes());(root/'runner_source.py').write_bytes(Path(__file__).read_bytes())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);members=membership('sp500',prices);_,events=load_events()
    states=pd.read_csv(LOSS_SOURCE/'market_states.csv',parse_dates=['decision']).set_index('decision')
    tables=[];predictions=[];records=[];gates=[];validations=[];exclusions=[];bases={}
    for strategy in ['SP500_L0','momentum']:
        base=load_schedule(SOURCE/strategy/'schedule.json');assert not json.loads((SOURCE/strategy/'0bps_events.json').read_text())
        table=portfolio_table(prices,base,states);table['strategy']=strategy;tables.append(table)
        original=pd.read_csv(SOURCE/strategy/'0bps_daily.csv',index_col=0,parse_dates=True)
        for row in table.itertuples():assert abs(original.at[row.label_end,'equity']/original.at[row.execution,'equity']-1-row.portfolio_return)<1e-10
        pred,rr,gg,vv,ee=forecasts(table,root/'models',strategy);predictions.append(pred);records.extend(rr);gates.extend(gg)
        validations.append(vv);exclusions.append(ee.assign(strategy=strategy));bases[strategy]=[r for r in base if r['decision']>=pred.decision.min()]
        print('FORECASTS',strategy,len(pred),'models',len(rr),'gates',sum(g['active'] for g in gg),flush=True)
    table=pd.concat(tables,ignore_index=True);table.to_csv(root/'portfolio_panel.csv',index=False)
    predictions=pd.concat(predictions,ignore_index=True);predictions.to_csv(root/'predictions.csv',index=False)
    pd.concat(validations).to_csv(root/'validation.csv',index=False);pd.concat(exclusions).to_csv(root/'warmup_exclusions.csv',index=False)
    write(root/'fit_records.json',records);write(root/'gates.json',gates);write(root/'matched_bases.json',bases)
    comparisons=[];checks=[];signals=[]
    for strategy,base in bases.items():
        pred=predictions[predictions.strategy.eq(strategy)]
        for policy in POLICIES:
            folder=root/f'{strategy}_{policy}';folder.mkdir()
            for bps in CONFIG['costs']:
                preview=None
                if policy in ['payoff_mean','payoff_conditional']:
                    schedule,evidence,preview=decision_schedule(prices,base,pred,policy,bps);signals.append(evidence.assign(strategy=strategy))
                elif policy=='vol20':schedule,_,_=build_schedule(prices,base,'vol20',bps,members)
                elif policy=='stock_loss':
                    original=load_schedule(LOSS_SOURCE/f'{strategy}_learned'/'schedule.json');schedule=[r for r in original if r['decision']>=base[0]['decision']]
                else:schedule=constant_schedule(base,1. if policy=='full' else .5)
                write(folder/f'{bps}bps_schedule.json',schedule);journal=[]
                # Daily vol20 adjustments may only sell held departed members; validated separately by that rule.
                daily,trades=simulate(prices,schedule,bps,'variant',None if policy=='vol20' else members,'.SPX',events,journal)
                if preview is not None:np.testing.assert_allclose(preview[['equity','cash']],daily[['equity','cash']],rtol=0,atol=1e-10)
                ch=reconcile_events(prices,daily,trades,bps,events,journal);checks.append(dict(strategy=strategy,policy=policy,bps=bps,**ch))
                benchmark,_=simulate(prices,base,bps,'spy',benchmark='.SPX')
                values=summarize(daily,trades,benchmark,bps);comparisons.append(dict(strategy=strategy,policy=policy,**values))
                daily.to_csv(folder/f'{bps}bps_daily.csv');trades.to_csv(folder/f'{bps}bps_trades.csv',index=False);write(folder/f'{bps}bps_events.json',journal)
                print(strategy,policy,bps,values['total'],values['max_drawdown'],flush=True)
    folder=root/'benchmark';folder.mkdir()
    for bps in CONFIG['costs']:
        base=next(iter(bases.values()));daily,trades=simulate(prices,base,bps,'spy',benchmark='.SPX')
        ch=reconcile_events(prices,daily,trades,bps,[],[]);checks.append(dict(strategy='benchmark',policy='benchmark',bps=bps,**ch))
        comparisons.append(dict(strategy='benchmark',policy='benchmark',**summarize(daily,trades,daily,bps)))
        daily.to_csv(folder/f'{bps}bps_daily.csv');trades.to_csv(folder/f'{bps}bps_trades.csv',index=False)
    pd.DataFrame(comparisons).to_csv(root/'comparison.csv',index=False);pd.concat(signals).to_csv(root/'utility_decisions.csv',index=False)
    write(root/'reconciliation.json',checks);assert all(sha(p)==h for p,h in frozen.items())
    seal(root,'COMPLETE',portfolio_observations=len(table),held_out_months=int(predictions.decision.nunique()),native_fits=len(records),complete_ledgers=len(checks),frozen_files_unchanged=len(frozen))
    print('RUN',root,flush=True);return root


if __name__=='__main__':run()
