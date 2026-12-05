"""After-close PIT observation and separately scheduled research execution.

All prices, rankings and accounting come from the frozen LSEG study. No event
headline is inferred from a return, and no alert places a trade.
"""
from pathlib import Path
import argparse, hashlib, json, re, subprocess
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import adjusted_rand_score
from .engine import simulate, EvaluationError
from .exit_replay import RUN, load_events, reconcile_events, schedules
from .lseg import Membership, verify_snapshot
from .research import summarize

BASE=Path('artifacts/exit_runs/20261014T195055331137Z')
SNAPSHOT=Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2')
REPORT=Path('reports/operations')
POINTER=Path('data/processed/latest_operational_research.json')
CONFIG={
 'study':'DAILY_OBSERVATION_SCHEDULE_1','data_id':SNAPSHOT.name,
 'observation':'each supplied exchange-session close','candidate_universe':'dated observed membership',
 'price_drop_return_threshold':-.05,'benchmark_excess_threshold':-.03,
 'ranking_sources':['momentum_matched','lambdamart'],
 'ranking_frequency':'monthly saved decisions','rebalance_frequencies':['monthly','quarterly'],
 'quarterly_decision_months':[3,6,9,12],'initial_decision':'2024-01-31',
 'cost_bps':[0,10,25],'execution':'next supplied exchange-session close',
 'exception_policy':'review_only; no automatic order','trajectory_window':252,
 'trajectory_slowdown_sigma':1.,'trajectory_stagnation_sigma':.25,
 'relationship_groups':8,'relationship_window':126,'seed':42,
 'return_convention':'LSEG PriceClose plus reviewed exits; no dividend or split-adjustment certification',
 'evaluation':'historical exploratory; no untouched confirmation'}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):Path(path).write_text(json.dumps(value,indent=2,default=str))
def get_run():return Path(json.loads(POINTER.read_text())['path'])
def membership(market,prices):
    rows=pd.read_csv(RUN/market/'observed_membership_intervals.csv')
    end=min(prices.index[-1],pd.Timestamp('2026-10-01'))
    obj=Membership(rows,pd.to_datetime(rows['join']).min(),end).require_valid()
    return obj

def register():
    if POINTER.exists():raise ValueError('Existing active study; resume run or create a separately registered study')
    verify_snapshot(SNAPSHOT)
    frozen={str(p):sha(p) for root in [RUN,BASE] for p in root.rglob('*') if p.is_file()}
    assert all(sha(p)==h for p,h in frozen.items())
    out=Path('artifacts/operational_research')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    write(out/'config.json',CONFIG);write(out/'frozen_hashes.json',frozen)
    write(out/'registration.json',dict(git=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),plan_sha256=sha(REPORT/'PLAN.md'),price_source_sha256=sha(RUN/'price_close_panel.csv.gz'),membership_sha256={m:sha(RUN/m/'observed_membership_intervals.csv') for m in ['ndx','sp500']},runner_sha256=sha(__file__),registered_before_execution=True))
    write(POINTER,{'path':str(out)});print(out)
    return out

def observed_drop_rows(prices,m,market,days=63):
    cutoff=m.end;history=prices.loc[:cutoff];dates=history.index[-days:];rows=[];coverage=[]
    for date in dates:
        i=history.index.get_loc(date)
        if i==0:continue
        prior=history.index[i-1];members=m.members(date)
        benchmark=history.at[date,'.SPX']/history.at[prior,'.SPX']-1
        available=0
        for ric in sorted(members):
            if ric not in history:continue
            prev,now=history.at[prior,ric],history.at[date,ric]
            if not (np.isfinite(prev) and np.isfinite(now) and prev>0 and now>0):continue
            available+=1;ret=now/prev-1;excess=ret-benchmark
            if ret<=CONFIG['price_drop_return_threshold'] and excess<=CONFIG['benchmark_excess_threshold']:
                prior_r=history[ric].loc[:prior].pct_change(fill_method=None).tail(63)
                vol=float(prior_r.std()*np.sqrt(252)) if prior_r.notna().all() else None
                prior_prices=history[ric].loc[:prior].tail(64)
                def earlier_return(n):
                    block=prior_prices.tail(n+1)
                    return float(block.iloc[-1]/block.iloc[0]-1) if len(block)==n+1 and block.notna().all() and block.gt(0).all() else None
                rows.append(dict(market=market,ric=ric,decision_close=str(date.date()),prior_close_date=str(prior.date()),prior_close=float(prev),observed_close=float(now),price_return=float(ret),benchmark_price_return=float(benchmark),benchmark_excess=float(excess),prior_return21=earlier_return(21),prior_return63=earlier_return(63),prior_vol63=vol,evidence_status='NO_VERIFIED_EXPLANATION',review_status='OPEN',execution_status='NO_AUTOMATIC_TRADE',source_type='',source_url='',source_published_at='',research_note='Check price-unit/corporate-action continuity; inspect dated company/SEC/industry evidence. Co-movement is not a cause.'))
        coverage.append(dict(market=market,date=str(date.date()),members=len(members),valid_adjacent_closes=available,missing_or_invalid=len(members)-available,benchmark_return=float(benchmark)))
    return pd.DataFrame(rows),pd.DataFrame(coverage)

def trajectories(prices,m,market):
    date=m.end;hist=prices.loc[:date];rows=[];members=m.members(date);benchmark=hist['.SPX']
    for ric in sorted(members):
        if ric not in hist:continue
        x=hist[ric].tail(253)
        if len(x)!=253 or not (np.isfinite(x).all() and x.gt(0).all()):continue
        recent=x.iloc[-1]/x.iloc[-64]-1;previous=x.iloc[-64]/x.iloc[-127]-1
        daily=x.pct_change(fill_method=None).dropna();vol=daily.iloc[-63:].std()*np.sqrt(252)
        if not np.isfinite(vol) or vol==0:continue
        normal=float(vol*np.sqrt(63/252));r126=x.iloc[-1]/x.iloc[-127]-1
        b126=benchmark.iloc[-1]/benchmark.iloc[-127]-1
        drawdown=float((x/x.cummax()-1).min())
        rows.append(dict(market=market,ric=ric,asof=str(date.date()),return21=float(x.iloc[-1]/x.iloc[-22]-1),return63=float(recent),return126=float(r126),return252=float(x.iloc[-1]/x.iloc[0]-1),benchmark_excess126=float(r126-b126),earlier_nonoverlap63=float(previous),recent_nonoverlap63=float(recent),change_in_63_return=float(recent-previous),volatility63=float(vol),drawdown252=drawdown,positive_in_both_63_windows=bool(recent>0 and previous>0),price_momentum_slowing_flag=bool(recent>0 and previous>0 and previous-recent>CONFIG['trajectory_slowdown_sigma']*normal),near_flat_126_price_flag=bool(abs(r126)<=CONFIG['trajectory_stagnation_sigma']*vol*np.sqrt(126/252)),interpretation='descriptive price pattern; not fundamental growth or a price ceiling'))
    return pd.DataFrame(rows)

def relationships(prices,m,market):
    date=m.end;hist=prices.loc[:date];members=m.members(date);names=[]
    for ric in sorted(members):
        if ric not in hist:continue
        q=hist[ric].tail(253)
        if len(q)==253 and q.gt(0).all() and np.isfinite(q).all():names.append(ric)
    if len(names)<16:raise ValueError(f'{market}: insufficient complete PIT histories for exploratory groups')
    block=hist[names+['.SPX']].tail(253).pct_change(fill_method=None).iloc[1:]
    if block.isna().any().any():raise ValueError('Incomplete relationship input after eligibility gate')
    previous=block.iloc[:126];recent=block.iloc[126:];cluster_rows=[];pairs=[];labels={}
    for period,frame in [('earlier126',previous),('recent126',recent)]:
        market_return=frame['.SPX'];x=frame[names]
        beta=x.apply(lambda col:col.cov(market_return)/market_return.var())
        resid=x.sub(x.mean()).sub(pd.DataFrame(np.outer(market_return-market_return.mean(),beta),index=x.index,columns=x.columns))
        corr=resid.corr().fillna(0).clip(-1,1);corr=corr.mask(np.eye(len(corr),dtype=bool),1.)
        distance=(1-corr).clip(lower=0);groups=AgglomerativeClustering(n_clusters=CONFIG['relationship_groups'],metric='precomputed',linkage='average').fit_predict(distance)
        labels[period]=groups
        for ric,group in zip(names,groups):cluster_rows.append(dict(market=market,asof=str(date.date()),period=period,ric=ric,group=int(group),role='exploratory market-residual return pattern; labels arbitrary'))
        if period=='recent126':
            raw=x.corr()
            for ric in names:
                best=corr.loc[ric].drop(ric).sort_values(ascending=False).head(3)
                for peer,v in best.items():pairs.append(dict(market=market,asof=str(date.date()),ric=ric,peer=peer,residual_correlation=float(v),raw_correlation=float(raw.at[ric,peer]),window_sessions=126,causal_or_industry_claim=False))
    summary=dict(market=market,asof=str(date.date()),assets=len(names),groups=CONFIG['relationship_groups'],prior_recent_adjusted_rand=float(adjusted_rand_score(labels['earlier126'],labels['recent126'])),window_sessions=126,benchmark='.SPX',exclusion='All 253 closing prices required; no sector/history fabrication')
    return pd.DataFrame(cluster_rows),pd.DataFrame(pairs),summary

def scheduled(source,frequency):
    original=schedules(RUN/'ndx')[source][0]
    if frequency=='monthly':return original
    if frequency!='quarterly':raise ValueError(frequency)
    chosen=[d for i,d in enumerate(original[:-1]) if i==0 or pd.Timestamp(d['decision']).month in CONFIG['quarterly_decision_months']]
    return chosen+[original[-1]]

def execute_schedules(out,prices):
    _,events=load_events();rows=[];failures=[];checks=[];market='ndx'
    point_in_time_membership=membership(market,prices)
    for source in CONFIG['ranking_sources']:
        for frequency in CONFIG['rebalance_frequencies']:
            name=source+'__'+frequency;folder=out/name;folder.mkdir(exist_ok=True);schedule=scheduled(source,frequency)
            write(folder/'schedule.json',schedule)
            for bps in CONFIG['cost_bps']:
                journal=[]
                try:daily,trades=simulate(prices,schedule,bps,'top',membership=point_in_time_membership,benchmark='.NDX',exit_events=events,exit_journal=journal)
                except EvaluationError as exc:
                    date=getattr(exc,'failure_date',None);match=re.search(r'\d{4}-\d{2}-\d{2}',str(exc));date=date or (match.group() if match else None)
                    record=dict(strategy=name,cost_bps=bps,status='BLOCKED',error=str(exc),first_unpriced_date=date,last_verified_equity=getattr(exc,'last_verified_equity',None))
                    if date:
                        prefix=prices[prices.index<pd.Timestamp(date)]
                        if len(prefix) and prefix.index[-1]>=schedule[0]['execution']:
                            pj=[];d,t=simulate(prefix,schedule,bps,'top',membership=point_in_time_membership,benchmark='.NDX',exit_events=events,exit_journal=pj)
                            check=reconcile_events(prices,d,t,bps,events,pj)
                            assert abs(d.equity.iloc[-1]-record['last_verified_equity'])<1e-9
                            record.update(prefix_end=str(d.index[-1].date()),prefix_equity=float(d.equity.iloc[-1]))
                            d.to_csv(folder/f'{bps}bps_prefix_daily.csv');t.to_csv(folder/f'{bps}bps_prefix_trades.csv',index=False)
                            checks.append(dict(strategy=name,cost_bps=bps,prefix=True,**check))
                    failures.append(record);continue
                check=reconcile_events(prices,daily,trades,bps,events,journal);benchmark,_=simulate(prices,schedule,bps,'spy',membership=point_in_time_membership,benchmark='.NDX')
                m=summarize(daily,trades,benchmark,bps)
                rows.append(dict(strategy=name,ranking_source=source,selection_frequency='monthly',rebalance_frequency=frequency,cost_bps=bps,status='COMPLETE',start=str(daily.index[0].date()),end=str(daily.index[-1].date()),decisions=len(schedule)-1,**m))
                daily.to_csv(folder/f'{bps}bps_daily.csv');trades.to_csv(folder/f'{bps}bps_trades.csv',index=False);write(folder/f'{bps}bps_events.json',journal)
                checks.append(dict(strategy=name,cost_bps=bps,prefix=False,**check))
            print('schedule',name,flush=True)
    pd.DataFrame(rows).to_csv(out/'schedule_results.csv',index=False)
    pd.DataFrame(failures).to_csv(out/'schedule_failures.csv',index=False)
    pd.DataFrame(checks).to_csv(out/'schedule_reconciliation.csv',index=False)
    return rows,failures,checks

def execute():
    out=get_run();config=json.loads((out/'config.json').read_text());assert config==CONFIG
    frozen=json.loads((out/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in frozen.items())
    verify_snapshot(SNAPSHOT)
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    meta=[];alerts=[];coverage=[];trajectory=[];groups=[];peers=[]
    for market in ['sp500','ndx']:
        m=membership(market,prices);meta.append(dict(market=market,latest_price=str(prices.index[-1].date()),latest_supported_membership=str(m.end.date()),monitor_asof=str(m.end.date()),membership_count=len(m.members(m.end)),price_to_membership_gap_days=(prices.index[-1]-m.end).days))
        a,c=observed_drop_rows(prices,m,market);alerts.append(a);coverage.append(c)
        trajectory.append(trajectories(prices,m,market))
        g,p,s=relationships(prices,m,market);groups.append(g);peers.append(p);meta[-1].update(s)
    for name,frame in [('price_alerts',pd.concat(alerts,ignore_index=True)),('daily_coverage',pd.concat(coverage,ignore_index=True)),('trajectories',pd.concat(trajectory,ignore_index=True)),('relationship_groups',pd.concat(groups,ignore_index=True)),('relationship_peers',pd.concat(peers,ignore_index=True))]:frame.to_csv(out/f'{name}.csv',index=False)
    rows,failures,checks=execute_schedules(out,prices)
    assert all(sha(p)==h for p,h in frozen.items())
    write(out/'execution_summary.json',dict(data=meta,alert_count=sum(len(x) for x in alerts),trajectory_rows=sum(len(x) for x in trajectory),complete_scenarios=len(rows),blocked_scenarios=len(failures),accounting_checks=len(checks),max_wealth_error=max((x['max_wealth_error'] for x in checks),default=None),frozen_files_unchanged=len(frozen),exception_policy=CONFIG['exception_policy']))
    print('EXECUTED',out,flush=True)
    return out

def verify():
    out=get_run();manifest=json.loads((out/'manifest.json').read_text())
    frozen=json.loads((out/'frozen_hashes.json').read_text())
    assert all(sha(p)==h for p,h in frozen.items()),'Frozen input changed'
    assert all(sha(out/name)==digest for name,digest in manifest['artifacts_sha256'].items()),'Operational output changed'
    assert sha(__file__)==manifest['final_runner_sha256'],'Runner source changed'
    assert sha('lab/lseg_ui.py')==manifest['final_ui_sha256'],'UI source changed'
    summary=json.loads((out/'execution_summary.json').read_text())
    assert summary['complete_scenarios']==12 and summary['blocked_scenarios']==0
    assert summary['accounting_checks']==12 and summary['max_wealth_error']<1e-9
    for source in CONFIG['ranking_sources']:
        for bps in CONFIG['cost_bps']:
            actual=pd.read_csv(out/f'{source}__monthly/{bps}bps_daily.csv')
            original=pd.read_csv(BASE/f'ndx/{source}_{bps}bps_daily.csv')
            assert actual.shape==original.shape and actual.columns.equals(original.columns)
            assert np.array_equal(actual.equity.to_numpy(),original.equity.to_numpy()),'Frozen monthly equity mismatch'
    print('VERIFIED',out,'monthly_controls=6','reconciled_scenarios=12','frozen_files=',len(frozen),flush=True)
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['register','run','verify']);args=parser.parse_args()
    register() if args.action=='register' else execute() if args.action=='run' else verify()
