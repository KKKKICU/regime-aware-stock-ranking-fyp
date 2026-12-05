"""Replay frozen predictions with reviewed events; never refit or fill prices."""
import argparse,hashlib,json,subprocess
from dataclasses import asdict
from pathlib import Path
import numpy as np
import pandas as pd
from .engine import simulate,EvaluationError
from .exit_accounting import SecurityExit
from .security_exits import frozen_schedules,markdown_table
from .research import summarize
from .lseg import attribution_from_ledger,verify_snapshot

RUN=Path('artifacts/lseg_runs/20261008T045750866811Z')
AUDIT=Path('reports/pit/exit_audit_20261008T101259515937Z')

def load_events(path=Path('data/processed/security_exit_terms.json')):
    rows=json.loads(Path(path).read_text());keys=set(SecurityExit.__dataclass_fields__)
    return rows,[SecurityExit(**{k:v for k,v in dict(r,resolved=True).items() if k in keys}) for r in rows if r['enabled']]

def reconcile_events(prices,daily,trades,bps,events,journal):
    """Independent replay of units/cash from consideration terms and saved trades.

    Does not use ExitBook or the journal's computed consideration values.
    """
    units={};cash=1.;previous=1.;applied=set();errors=[];event_count=0
    orders={pd.Timestamp(t['date']):t for t in trades.to_dict('records')}
    for date,row in daily.iterrows():
        for e in events:
            due=date>=pd.Timestamp(e.effective_date) if e.phase=='before_open' else date>pd.Timestamp(e.effective_date)
            if not due or e.ric in applied:continue
            applied.add(e.ric);n=units.pop(e.ric,0.)
            if n:
                cash+=n*e.cash
                if e.ratio:units[e.successor]=units.get(e.successor,0)+n*e.ratio
                event_count+=1
                records=[x for x in journal if x['ric']==e.ric and pd.Timestamp(x['date'])==date]
                assert len(records)==1
                assert abs(records[0]['cash_received']-n*e.cash)<1e-10
                assert abs(records[0]['successor_units']-n*e.ratio)<1e-10
        old={s:n*prices.at[date,s] for s,n in units.items()};wealth=cash+sum(old.values())
        if date in orders:
            t=orders[date];new=json.loads(t['post_stock_values']);recorded_old=json.loads(t['pre_stock_values'])
            for s in set(old)|set(recorded_old):assert abs(old.get(s,0)-recorded_old.get(s,0))<1e-9
            gross=sum(abs(new.get(s,0)-old.get(s,0)) for s in set(old)|set(new));cost=gross*bps/10000
            assert abs(cost-t['cost'])<1e-9;assert abs(gross-t['gross_traded_notional'])<1e-9
            assert abs(wealth-t['pre_equity'])<1e-9
            cash+=sum(old.values())-sum(new.values())-cost
            assert abs(cash-t['post_cash'])<1e-9
            units={s:v/prices.at[date,s] for s,v in new.items()};wealth=cash+sum(new.values())
        errors.append(abs(wealth-row.equity));assert abs(row.cash-cash)<1e-9
        assert abs(row.net_return-(wealth/previous-1))<1e-9;previous=wealth
    assert max(errors)<1e-9;assert event_count==len(journal)
    return dict(max_wealth_error=max(errors),events=event_count,sessions=len(daily))

def schedules(folder):
    result=frozen_schedules(folder)
    for stage in ['allocation','exposure']:
        ev=json.loads((folder/stage/f'{stage}_evidence.json').read_text());by={pd.Timestamp(x['decision']):x for x in ev}
        sched,key=result[stage]
        for d in sched[:-1]:
            x=by[d['decision']]
            if stage=='allocation':d['variant_weights']=dict(zip(x['selected'],x['weights']))
            else:
                d['variant_weights']={s:float(w)*x['exposure'] for s,w in zip(x['selected'],x['conditional_weights'])}
                d['variant_weights']['CASH']=1-x['exposure']
    return result

def master_register(prices,rows,events,out):
    info=pd.read_csv('reports/pit/security_exit_resolution.csv').fillna('');cases=pd.read_csv(AUDIT/'affected_periods.csv').fillna('')
    terms={r['ric']:r for r in rows};records=[]
    for (market,ric,a,b),g in cases.groupby(['market','ric','entry_date','period_end']):
        r=terms[ric];base=info[(info.market==market)&(info.RIC==ric)].iloc[0];x=g.iloc[0]
        s=[dict(decision=pd.Timestamp(x.decision),execution=pd.Timestamp(a),top=[ric],eligible=[ric]),dict(decision=pd.Timestamp(b)-pd.offsets.BMonthEnd(),execution=pd.Timestamp(b),top=[],eligible=[])]
        # Frozen next decision from the actual market schedule, not calendar approximation.
        original=json.loads((RUN/market/'schedule.json').read_text());last=next(d for d in original if str(pd.Timestamp(d['execution']).date())==b)
        s[-1]['decision']=pd.Timestamp(last['decision'])
        j=[]
        try:
            daily,trades=simulate(prices,s,0,benchmark='.SPX',exit_events=events,exit_journal=j)
            check=reconcile_events(prices,daily,trades,0,events,j);resolved=True;reason='isolated affected holding period completes and independently reconciles'
        except (EvaluationError,ValueError) as exc:resolved=False;reason=str(exc)
        records.append(dict(index=market,RIC=ric,company_name=base.company,ticker=ric.split('.')[0],portfolio_entry_date=a,scheduled_exit_date=b,membership_leave_date=base.index_leave_date,last_trading_date='',last_available_price_date=x.last_valid_price_date,last_available_price=x.last_valid_price,exit_type=r['category'],corporate_action_date=r['effective_date'],effective_date=r['effective_date'],cash_consideration=r['cash'] if r['terms_verified'] else None,stock_consideration_ratio=r['ratio'] if r['terms_verified'] else None,successor_security=r['successor'],other_consideration='',source_1=r['source'],source_2=r.get('source_2',''),retrieved=r['retrieved'],resolution_method='primary evidence plus exact supplied prices',confidence=r['confidence'],accounting_rule=r['kind'] if r['enabled'] else 'stop; unresolved',resolved=resolved,terms_verified=r['terms_verified'],event_enabled=r['enabled'],notes=r['notes']+' | '+reason,strategies=' | '.join(sorted(g.strategy.unique())),case_status=reason,available_evidence=r['research_file'],membership_status=base.membership_status))
    master=pd.DataFrame(records);master.to_csv(out/'security_exit_master.csv',index=False);master.to_csv('data/processed/security_exit_master.csv',index=False)
    return master

def replay(run=RUN):
    run=Path(run);m=json.loads((run/'manifest.json').read_text());verify_snapshot(Path('data/lseg/snapshots')/m['dataset_id'])
    for f,h in m['artifacts_sha256'].items():assert hashlib.sha256((run/f).read_bytes()).hexdigest()==h,f
    out=Path('artifacts/exit_runs')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    rows,events=load_events();prices=pd.read_csv(run/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    (out/'reviewed_terms.json').write_text(json.dumps(rows,indent=2));master=master_register(prices,rows,events,out)
    results=[];failures=[];checks=[];concentration=[]
    for market in ['sp500','ndx']:
        sc=schedules(run/market);folder=out/market;folder.mkdir()
        matched=sc['lambdamart'][0];sc={k:v for k,v in sc.items() if not k.endswith('_full')};sc['benchmark']=(matched,'benchmark')
        for bps in [0,5,10,25]:
            benchmark='.SPX' if market=='sp500' else '.NDX';bench,_=simulate(prices,matched,bps,'spy',benchmark=benchmark)
            for strategy,(sched,key) in sc.items():
                j=[];kind='spy' if strategy=='benchmark' else 'variant' if strategy in ['allocation','exposure'] else 'universe' if key=='eligible' else 'top'
                try:d,t=simulate(prices,sched,bps,kind,benchmark=benchmark,exit_events=events,exit_journal=j)
                except EvaluationError as exc:
                    failures.append(dict(market=market,strategy=strategy,bps=bps,status='INCOMPLETE',error=str(exc),last_verified_equity=getattr(exc,'last_verified_equity',None),last_marked_capital=getattr(exc,'last_marked_capital',{}),failure_date=getattr(exc,'failure_date',None),note='Actual capital only through first failure; later intended holdings are not executed capital.'));continue
                prefix=f'{strategy}_{bps}bps';d.to_csv(folder/f'{prefix}_daily.csv');t.to_csv(folder/f'{prefix}_trades.csv',index=False);pd.DataFrame(j).to_csv(folder/f'{prefix}_events.csv',index=False)
                check=reconcile_events(prices,d,t,bps,events,j);checks.append(dict(market=market,strategy=strategy,bps=bps,**check))
                result=summarize(d,t,bench,bps);results.append(dict(market=market,strategy=strategy,start=str(d.index[0].date()),end=str(d.index[-1].date()),**result))
                if bps==10:
                    attr,summary=attribution_from_ledger(d);attr.to_csv(folder/f'{prefix}_attribution.csv')
                    stocks=attr.drop(index=['CASH','COST'],errors='ignore').wealth_contribution;positive=stocks[stocks>0].sort_values(ascending=False)
                    for n in [1,5,10]:concentration.append(dict(market=market,strategy=strategy,top=n,contribution=float(positive.head(n).sum()),positive_profit_share=float(positive.head(n).sum()/positive.sum()),net_gain_share=float(positive.head(n).sum()/summary['net_gain']) if summary['net_gain'] else None))
                    annual=d.filter(like='contrib_').fillna(0).mul(d.equity.shift(1).fillna(1),axis=0).groupby(d.index.year).sum();annual.to_csv(folder/f'{prefix}_yearly_contributions.csv')
        print(market,'replayed',flush=True)
    pd.DataFrame(results).to_csv(out/'metrics.csv',index=False);pd.DataFrame(concentration).to_csv(out/'concentration.csv',index=False)
    for filename,data in [('failures.json',failures),('reconciliation.json',checks)]: (out/filename).write_text(json.dumps(data,indent=2,default=str))
    inputs=[run/'manifest.json',Path('data/processed/security_exit_terms.json')]+list(Path('lab').glob('*.py'))
    manifest=dict(experiment='A_ORIGINAL_REGISTERED_LAMBDAMART',event_mode='documented_event_terms_provisional_price_basis',availability_mode='frozen_complete_case',frozen_run=str(run),dataset=m['dataset_id'],git=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),model_refit=False,return_convention=m['return_convention'],seed=42,costs=[0,5,10,25],inputs_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},artifacts_sha256={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file()})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));Path('data/processed/latest_exit_replay.json').write_text(json.dumps({'path':str(out)},indent=2));print(out)
    return out

if __name__=='__main__':replay()
