"""Audit every intended frozen holding period; never substitute an exit price."""
import argparse
import gzip
import hashlib
import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from lab.data import sessions
from lab.research import prediction_schedule
from lab.lseg import verify_snapshot, attribution_from_ledger


def scan_periods(prices, schedule, selection='top'):
    rows=[]
    for d,nxt in zip(schedule,schedule[1:]):
        start,end=pd.Timestamp(d['execution']),pd.Timestamp(nxt['execution'])
        dates=sessions(start,end)
        block=prices.reindex(index=dates,columns=d[selection])
        missing=~np.isfinite(block)|(block<=0)
        for ric in missing.columns[missing.any()]:
            values=block[ric]
            bad=missing[ric]
            first=values.index[bad][0]
            series=prices[ric] if ric in prices else pd.Series(dtype=float,index=pd.DatetimeIndex([]))
            valid=series[np.isfinite(series)&(series>0)]
            prior=valid.loc[valid.index<first]
            later=valid.loc[valid.index>first]
            rows.append(dict(ric=ric,decision=str(pd.Timestamp(d['decision']).date()),entry_date=str(start.date()),period_end=str(end.date()),first_missing=str(first.date()),missing_sessions=int(bad.sum()),failure_kind='entry_price_missing' if first==start else 'held_price_disappears',last_valid_price_date=str(prior.index[-1].date()) if len(prior) else '',last_valid_price=float(prior.iloc[-1]) if len(prior) else None,next_valid_price_date=str(later.index[0].date()) if len(later) else '',gap_kind='temporary_gap' if len(later) else 'terminal_in_supplied_history'))
    return rows


def frozen_schedules(folder):
    base=json.loads((folder/'schedule.json').read_text())
    for d in base:
        for key in ['decision','execution']:d[key]=pd.Timestamp(d[key])
    panel=pd.read_csv(folder/'monthly_feature_panel.csv.gz',parse_dates=['decision'])
    momentum=[]
    for d in base[:-1]:
        g=panel.loc[panel.decision==d['decision']]
        assert set(g.ticker)==set(d['eligible'])
        momentum.append(dict(d,top=g.sort_values(['mom12_1','ticker'],ascending=[False,True]).ticker.iloc[:10].tolist()))
    momentum.append(base[-1])
    schedules={'universe_full':(base,'eligible'),'momentum_full':(momentum,'top'),'heuristic_full':(base,'top')}
    for stage,names in [('elastic',['fixed','adaptive']),('lambdamart',['lambdamart'])]:
        pred=pd.read_csv(folder/stage/'predictions.csv',parse_dates=['decision'])
        matched=[d for d in base if d['decision']>=pred.decision.min()]
        for name in names:schedules[name]=(prediction_schedule(matched,pred,name),'top')
    first=schedules['lambdamart'][0][0]['decision']
    for name in ['universe','momentum','heuristic']:
        s,key=schedules[name+'_full'];schedules[name+'_matched']=([d for d in s if d['decision']>=first],key)
    for stage in ['allocation','exposure']:
        evidence=json.loads((folder/stage/f'{stage}_evidence.json').read_text())
        bydate={pd.Timestamp(e['decision']):e for e in evidence}
        s=[dict(d,top=bydate[d['decision']]['selected']) for d in base if d['decision'] in bydate]
        s.append(base[-1]);schedules[stage]=(s,'top')
    return schedules


def markdown_table(frame):
    columns=list(frame.columns)
    def cell(x):return str(x).replace('|',';').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']+['| '+' | '.join(cell(x) for x in row)+' |' for row in frame.itertuples(index=False,name=None)])


def write_report(run,archive,output,table,periods,checks,comparison):
    # Compare audit's first failure with the saved simulator failures; do not rerun blocked LambdaMART.
    verified=[]
    for market in ['sp500','ndx']:
        for stage in ['baselines_full','baselines_matched','elastic','lambdamart']:
            path=run/market/stage/'portfolio_failures.json'
            if not path.exists():continue
            for f in json.loads(path.read_text()):
                name=f['strategy']
                if name in ['universe','momentum','heuristic']:name+=('_full' if stage=='baselines_full' else '_matched')
                expected=checks.loc[(checks.market==market)&(checks.strategy==name),'first_failure'].iloc[0]
                assert f['error'].startswith(expected+' missing held/execution price:'), f
                verified.append(dict(market=market,stage=stage,strategy=name,bps=f['bps'],first_failure=expected))
    assert table.membership_violations.sum()==0
    pd.DataFrame(verified).to_csv(archive/'first_failure_verification.csv',index=False)
    old=Path('artifacts/runs/20261003T061449762921Z_lambdamart/lambdamart_10bps_daily.csv')
    daily=pd.read_csv(old,index_col=0,parse_dates=True)
    attrib,summary=attribution_from_ledger(daily);attrib.to_csv(archive/'old_fixed_lambdamart_attribution.csv')
    stocks=attrib.drop(index=['CASH','COST'],errors='ignore').wealth_contribution
    positive=stocks[stocks>0];concentration=[]
    for n in [1,5,10]:
        value=float(positive.head(n).sum())
        concentration.append(dict(top_securities=n,wealth_contribution=value,share_positive_profit=value/positive.sum(),share_net_gain=value/summary['net_gain']))
    pd.DataFrame(concentration).to_csv(archive/'old_fixed_lambdamart_concentration.csv',index=False)
    (archive/'old_attribution_provenance.json').write_text(json.dumps(dict(path=str(old),sha256=hashlib.sha256(old.read_bytes()).hexdigest(),**summary),indent=2))
    relevant=periods.loc[periods.strategy=='lambdamart']
    comparison_rows=[]
    for market in ['sp500','ndx']:
        for stage,name,label in [('lambdamart','spy','SPX price benchmark'),('elastic','momentum','Momentum'),('elastic','fixed','Fixed Elastic Net'),('elastic','adaptive','Adaptive Elastic Net')]:
            g=comparison.loc[(comparison.dataset==market)&(comparison.stage==stage)&(comparison.strategy==name+'_10bps')]
            assert len(g)==1
            r=g.iloc[0];comparison_rows.append(dict(market=market,strategy=label,start=r.start,end=r.end,terminal_wealth=r.terminal_wealth,CAGR=r.cagr,max_drawdown=r.max_drawdown,status='Previously completed; frozen artifacts verified'))
        for label in ['Equal-weight universe','LambdaMART']:
            comparison_rows.append(dict(market=market,strategy=label,status='BLOCKED; no complete result'))
    from lab.engine import metrics
    native=pd.read_csv(run/'ndx/ndx_10bps_daily.csv',index_col=0,parse_dates=True)
    m=metrics(native)
    comparison_rows.append(dict(market='ndx',strategy='NDX price benchmark',start=str(native.index[0].date()),end=str(native.index[-1].date()),terminal_wealth=float(native.equity.iloc[-1]),CAGR=m['cagr'],max_drawdown=m['max_drawdown'],status='Previously completed; frozen artifacts verified'))
    selected=pd.DataFrame(comparison_rows);selected.to_csv(archive/'comparison.csv',index=False)
    total=len(periods[['market','ric','entry_date','period_end']].drop_duplicates())
    lines=['# Historical security exit resolution',
      f'Frozen study: `{run}`. Evidence archive: `{archive}`. Dataset `66d5c0c2d8af723b0ad2`. Executed on supplied real price-close data; economic exits remain unresolved.',
      '## Result',
      f'{periods.ric.nunique()} distinct RICs, {len(table)} market/RIC cases and {total} unique market/security/holding periods have a missing required price. Counts do not multiply by transaction-cost scenarios. Full and matched comparator copies are deduplicated in the unique-period count. All cases remain unresolved for primary accounting.',
      'LambdaMART has three directly affected S&P 500 scheduled periods (Signature Bank once, First Republic twice) and one Nasdaq-100 period (Splunk). First Republic was hidden behind the initial Signature failure. The first incomplete period prevents the chained wealth path for 35 of 36 S&P periods and 23 of 24 Nasdaq periods. These are not 35/23 distinct missing-security events.',
      markdown_table(relevant[['market','ric','entry_date','period_end','first_missing','last_valid_price_date','last_valid_price','failure_kind']]),
      'No frozen LambdaMART rerun or retraining was attempted because the required exits remain unresolved. No claim that its advantage survives, becomes similar to momentum, or disappears is defensible yet.',
      '## Evidence and membership',
      'Signature Bank: source join 2021-12-20, leave 2023-03-15; last close 70 on 2023-03-10; first missing session 2023-03-13. No identity/action row or cross-reference action description supplies recovery or successor terms. Do not infer shareholder recovery from the bank name or dead-RIC suffix.',
      'First Republic: source identity exists, but no populated action supplies terminal consideration. Last close 3.51 on 2023-04-28; missing 2023-05-01; leave 2023-05-04. April holdings require a May 1 mark; the April 28 decision also schedules a May 1 purchase. Resolving recovery for an existing holding would not create an executable May 1 purchase price. Skipping that purchase would change the frozen execution policy and needs a separately registered design.',
      'Splunk: joined 2019-12-23, left 2022-12-19, rejoined 2023-12-18, left 2024-03-18. Its February 29 selection is therefore membership-valid. Last close 156.90 on March 15; Action row 403 is NULL in all three action fields; Identity row 175 names Splunk LLC but provides no dated acquisition terms. The supplied data does not establish a cash consideration; neither the last close nor remembered acquisition terms are an exit value.',
      'Every blocked decision was checked against its reconstructed half-open membership intervals: zero nonmember decisions. Source events, checkpoints, reconstructed intervals, source-price rows, exact identity/action rows, and textual cross-reference candidates are in evidence.json.gz. Same-root identities are candidates only and are never joined to prices. This does not certify missing source transitions.',
      'Praxair PX.N^J18 has no exact-RIC leave event: its removal occurs at the 2018-12-31 checkpoint although quotes stop October 30. The true transition remains unknown. LVLT and AZN leave during an already-held month; the frozen monthly policy does not liquidate on index removal. Moving a sale to the last quote retrospectively would introduce look-ahead.',
      'Biogen has temporary missing sessions (2020-11-06 and 2023-06-09), with quotes resuming the next session. These are not established terminal exits. Liberty LILAK has a one-for-one Class A demerger description but predecessor membership names Class C and successor identities omit share class; cancellation, full consideration and adjustment basis are not established. Fox records specify a 0.263183-share distribution but not the complete terminal consideration or consolidation basis. Older buybacks, splits and demergers cannot value later disappearances.',
      'Raw action/identity sheets were inspected beyond their normalized four columns. S&P sheets have formatting extending to 85,972/86,475 rows, but only 831/381 populated rows and no populated extra columns; Nasdaq has four columns. No additional acquisition-term table was hidden in those columns. All supplied action descriptions were inspected, including cross-company name/RIC mentions. Missing dated identity, currency and price-adjustment basis remain limitations.',
      '## Frozen comparison at 10 bps',markdown_table(selected.fillna('Unavailable')),
      'These are price-close changes, not total returns. Benchmark-labelled spy files here contain the SPX price-index proxy. Native NDX benchmark remains separately available in the frozen study. No incomplete strategy is ranked against complete controls.',
      '## LambdaMART concentration',
      'The preserved old fixed-sample matched-window LambdaMART CAGR was 50.83% (S&P window) and 47.59% (Nasdaq window); new complete-period results remain unavailable. These contrasts also change return conventions and training-history coverage. New PIT top 1/5/10 contributions: unavailable for a complete wealth path. Reporting only the successful prefix would conceal the unresolved exits. The following is explicitly the OLD fixed-sample full-history LambdaMART result, not the PIT result:',
      markdown_table(pd.DataFrame(concentration)),
      f"Old terminal wealth {summary['terminal_wealth']:.9f}; net gain {summary['net_gain']:.9f}. Attribution sums to net gain including costs. Positive-profit shares use gross positive security contributions as denominator; net-gain shares use net portfolio gain. Top securities are ranked by additive realized wealth contribution. This is concentration in the realized path, not a counterfactual removal backtest.",
      '## Sensitivity assessment',
      'A zero-recovery write-down at the first missing mark could be registered as a punitive stress scenario for existing holdings, with no invented proceeds. It is not a factual exit value or a guaranteed lower bound on the entire strategy: altered wealth, later reinvestment and temporary gaps change the path. It also cannot execute a purchase at a missing price. Last-close carry, last-close cash exits, and deleting affected stocks/months can bias results upward or use future information. No fallback was applied or sensitivity performance manufactured.',
      '## Validation and scope',
      f'Raw/processed snapshot hashes and all registered frozen study artifact hashes pass. {len(verified)} saved simulator first-failure records agree with the exhaustive scan. Every period includes both execution endpoints, including the final valuation; later intended selections are explicitly not executed trades. entry_date denotes the scheduled execution/rebalance date for the affected holding period, not necessarily the first purchase in a continuous holding episode. No model, feature, hyperparameter, cost, portfolio-size, membership interval or primary accounting rule was changed.',
      markdown_table(checks),
      '## Next justified action',
      'Obtain auditable event-level terminal terms and execution availability for SBNY, FRC and SPLK, including effective date, share/unit basis, cash currency, successor identifier/ratio and any delayed recovery. Resolve First Republic missing entry execution separately. For complete equal-universe histories, resolve every row in security_exit_resolution.csv, including temporary price gaps and absent membership transitions. Do not tune the model or infer that incomplete evidence disproves its old result.',
      '## Reproduce',
      '```sh\ncd "/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab"\n.venv/bin/python -m lab.security_exits --run artifacts/lseg_runs/20261008T045750866811Z\n.venv/bin/python -m unittest discover -s tests -v\n.venv/bin/streamlit run app.py\n```',
      'The audit creates a new timestamped evidence directory and refreshes the two requested report paths. Previous studies and prior audit attempts remain preserved.']
    text='\n\n'.join(lines)+'\n'
    (archive/'security_exit_resolution.md').write_text(text)
    (output/'security_exit_resolution.md').write_text(text)


def main(run,output):
    run=Path(run);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    stamp=pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    archive=output/f'exit_audit_{stamp}';archive.mkdir()
    manifest=json.loads((run/'manifest.json').read_text())
    snapshot=Path('data/lseg/snapshots')/manifest['dataset_id']
    verify_snapshot(snapshot)
    for file,expected in manifest['artifacts_sha256'].items():
        assert hashlib.sha256((run/file).read_bytes()).hexdigest()==expected, file
    prices=pd.read_csv(run/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    rows=[];checks=[]
    for market in ['sp500','ndx']:
        for strategy,(sched,key) in frozen_schedules(run/market).items():
            found=scan_periods(prices,sched,key)
            for row in found:row.update(market=market,strategy=strategy,schedule_status='intended frozen schedule; not proof of executed trade')
            rows.extend(found)
            checks.append(dict(market=market,strategy=strategy,scheduled_periods=len(sched)-1,affected_periods=len({r['entry_date'] for r in found}),security_periods=len(found),first_failure=min((r['first_missing'] for r in found),default='')))
    periods=pd.DataFrame(rows);periods.to_csv(archive/'affected_periods.csv',index=False)
    pd.DataFrame(checks).to_csv(archive/'schedule_checks.csv',index=False)
    db=sqlite3.connect(f'file:{snapshot / "staging.sqlite"}?mode=ro',uri=True)
    refs=pd.read_sql_query('SELECT * FROM reference',db)
    events=pd.read_csv(snapshot/'membership_events.csv').fillna('')
    snapshots=pd.read_csv(snapshot/'membership_snapshots.csv').fillna('')
    result=[];evidence={}
    for (market,ric),g in periods.groupby(['market','ric']):
        ref=refs.loc[refs.ric==ric].fillna('')
        ev=events.loc[(events.market==market)&(events.ric==ric)]
        ss=snapshots.loc[(snapshots.market==market)&(snapshots.ric==ric)]
        names=list(dict.fromkeys(ref.loc[ref.kind=='identity','value1'].tolist()+ev.name.tolist()+ss.name.tolist()))
        names=[n for n in names if n]
        actions=ref.loc[ref.kind=='action']
        intervals=pd.read_csv(run/market/'observed_membership_intervals.csv').fillna('')
        intervals=intervals.loc[intervals.ric==ric]
        violations=[]
        for d in g.decision.unique():
            if not any(str(x['join'])<=d and (not x['leave'] or d<str(x['leave'])) for x in intervals.to_dict('records')):violations.append(d)
        sourceprices=pd.read_sql_query('SELECT * FROM prices WHERE ric=? AND in_requested_range=1 AND close>0 AND date IN ('+','.join('?' for _ in g.last_valid_price_date.unique())+')',db,params=[ric,*g.last_valid_price_date.unique()])
        terms={n.lower() for n in names if len(n)>4}|{ric.lower()}
        mentions=refs.loc[(refs.kind=='action') & (refs.ric!=ric) & refs.value2.fillna('').str.lower().apply(lambda x:any(t in x for t in terms))].fillna('')
        aliases=refs.loc[(refs.kind=='identity') & (refs.ric!=ric) & refs.ric.str.split('^',regex=False).str[0].eq(ric.split('^')[0])].fillna('')
        actiontext=' | '.join(' ; '.join(str(x[k]) for k in ['value1','value2','value3'] if x[k]) for x in actions.to_dict('records')).strip(' |')
        evidence[market+':'+ric]=dict(cross_reference_action_mentions=mentions.to_dict('records'),same_root_identity_candidates_not_merged=aliases.to_dict('records'),same_root_membership_checkpoints_not_merged=snapshots.loc[(snapshots.market==market)&snapshots.ric.str.split('^',regex=False).str[0].eq(ric.split('^')[0])].to_dict('records'),identity_and_actions=ref.to_dict('records'),membership_events=ev.to_dict('records'),membership_checkpoints=ss.to_dict('records'),reconstructed_intervals=intervals.to_dict('records'),last_price_source_rows=sourceprices.fillna('').to_dict('records'),nonmember_decisions=violations)
        result.append(dict(market=market,RIC=ric,company=' | '.join(names),entry_date=' | '.join(sorted(g.entry_date.unique())),index_leave_date=' | '.join(ev.loc[ev.change=='Leaver','date'].unique()),last_valid_price_date=' | '.join(g.last_valid_price_date.unique()),last_valid_price=' | '.join(map(str,g.last_valid_price.unique())),known_corporate_action=actiontext or 'No populated action record supplied',likely_exit_mechanism='Unestablished from supplied evidence; '+ ' | '.join(g.gap_kind.unique()),available_evidence=f'evidence.json.gz key {market}:{ric}; {len(ref)} reference rows; {len(ev)} membership events; {len(ss)} checkpoints',resolution_status='UNRESOLVED',proposed_accounting_treatment='Stop at missing held/execution price; no cash, successor units, or carry-forward invented',confidence_level='High: observed data gap; unestablished: economic exit terms',affected_unique_periods=g[['entry_date','period_end']].drop_duplicates().shape[0],affected_strategy_periods=len(g),strategies=' | '.join(sorted(g.strategy.unique())),membership_violations=len(violations),membership_intervals=' | '.join(f"[{x['join']}, {x['leave']})" for x in intervals.to_dict('records')),membership_status='Source leave absent; checkpoint removal only' if not len(ev.loc[ev.change=='Leaver']) and ric!='BIIB.OQ' else 'Decision inside reconstructed interval; no immediate liquidation on leave',cross_reference_mentions=len(mentions),same_root_identity_candidates=len(aliases)))
    db.close()
    for row in result:
        ric=row['RIC']
        row['unresolved_reason']='No dated terminal cash amount or fully specified successor conversion in supplied records. Dead-RIC suffix and membership removal do not establish proceeds.'
        if ric=='BIIB.OQ':
            row['likely_exit_mechanism']='Temporary missing close; trading resumes in supplied history'
            row['unresolved_reason']='No observed close on gap sessions; old demerger/buybacks do not explain or value these gaps. No forward fill.'
        elif ric=='LILAK.OQ^A18':
            row['likely_exit_mechanism']='Demerger described on 2018-01-02; successor class/basis unresolved'
            row['unresolved_reason']='Action says one Class A Liberty Latin America share; membership names predecessor Class C, identities do not identify successor share classes, and LILA/LILAK both have new prices. Demerger description does not establish full predecessor cancellation or price adjustment basis; cannot treat as verified terminal conversion.'
        elif ric in ['TFCF.OQ^C19','TFCFA.OQ^C19']:
            row['likely_exit_mechanism']='Demerger on 2019-03-19 followed by terminal price disappearance'
            row['unresolved_reason']='0.263183 Fox shares describes a distribution before disappearance, not complete terminal consideration; consolidation terms and remaining security outcome absent.'
        elif ric=='AZN.OQ^B26':
            row['unresolved_reason']='2015 ADR ratio action cannot value 2026 disappearance; no dated successor conversion or exit terms supplied.'
    table=pd.DataFrame(result);table.to_csv(archive/'security_exit_resolution.csv',index=False)
    with gzip.open(archive/'evidence.json.gz','wt') as handle:
        json.dump(evidence,handle,indent=2,default=str)
    refs.loc[refs.kind=='action'].to_csv(archive/'all_supplied_actions.csv',index=False)
    comparison=pd.read_csv(run/'comparison.csv');comparison.to_csv(archive/'frozen_comparison.csv',index=False)
    paths=[p for p in run.rglob('*') if p.is_file()]+[snapshot/'staging.sqlite',Path(__file__)]
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    (archive/'provenance.json').write_text(json.dumps(dict(run=str(run),inputs=hashes,model_changes=False,accounting_changes=False),indent=2))
    table.to_csv(output/'security_exit_resolution.csv',index=False)
    write_report(run,archive,output,table,periods,pd.DataFrame(checks),comparison)
    print(str(archive));print(pd.DataFrame(checks).to_string(index=False));print(table[['market','RIC','affected_unique_periods','membership_violations']].to_string(index=False))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',required=True);parser.add_argument('--output',default='reports/pit');args=parser.parse_args();main(args.run,args.output)
