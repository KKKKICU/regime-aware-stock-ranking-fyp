"""Explicit offline commands; no background scheduler."""
import argparse,json,sys,time,hashlib
from pathlib import Path
import pandas as pd
from lab.data import acquire,fetch_yahoo,completed_session,import_csv,load,current
from lab.engine import returns,discover,persistence,decisions,simulate,metrics,block_interval,EvaluationError
from lab.portfolio import inverse_vol_weights,downside

ROOT=Path(__file__).resolve().parent

def evaluate(prices,manifest):
    # January 2026 decision supplies the exit endpoint for December 2025.
    schedule=decisions(prices,start='2011-01-01',end='2026-01-31')
    if len(schedule)<2:raise EvaluationError('fewer than two eligible monthly decisions')
    # The weights for every execution are frozen at its preceding monthly decision.
    for d in schedule[:-1]:d['variant_weights']=inverse_vol_weights(prices,d['top'],d['decision'])
    results={'snapshot_id':manifest['snapshot_id'],'decisions':len(schedule)-1,'first_decision':str(schedule[0]['decision'].date()),
             'last_decision':str(schedule[-2]['decision'].date()),'exit_endpoint':str(schedule[-1]['execution'].date()),
             'exploratory_survivor_selected':True,'costs':{}}
    configuration={'universe':'config/universe.csv','signal':'fixed percentile heuristic','top':10,
                   'decision_start':'2011-01-01','decision_end':'2025-12-31','cost_bps':[0,5,10,25],
                   'variant':'same top ten, inverse trailing 126-session volatility, 20% target cap'}
    results['configuration']=configuration
    results['experiment_id']=hashlib.sha256((manifest['snapshot_id']+json.dumps(configuration,sort_keys=True)).encode()).hexdigest()[:20]
    tables={}
    for bps in (0,5,10,25):
        for kind in ('top','variant','spy','universe'):
            daily,trades=simulate(prices,schedule,bps=bps,kind=kind)
            loss=downside(daily)
            # Calendar-year results use the previous year's last wealth when available.
            yearly_returns={}
            for year,group in daily.equity.groupby(daily.index.year):
                earlier=daily.equity.loc[:group.index[0]].iloc[-2] if group.index[0]!=daily.index[0] else 1.
                yearly_returns[str(year)]=float(group.iloc[-1]/earlier-1)
            key=f'{kind}_{bps}bps';results['costs'][key]=metrics(daily)|{
                'expected_shortfall_signed_95pct':loss['expected_shortfall_signed'],
                'longest_underwater_sessions':loss['longest_underwater_sessions'],
                'current_drawdown':loss['current_drawdown'],'annual_returns':yearly_returns,
                'mean_max_target_weight':float(trades.max_target_weight.mean()),'trade_count':len(trades),
                'sum_period_traded_over_pre_equity':float(trades.traded_over_pre_equity.sum()),
                'total_cost_initial_wealth_units':float(trades.cost.sum())}
            tables[key]=(daily,trades)
    return results,tables

def main():
    parser=argparse.ArgumentParser(); sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('acquire');sub.add_parser('update');sub.add_parser('audit');sub.add_parser('evaluate');sub.add_parser('probe-max')
    imp=sub.add_parser('import-csv');imp.add_argument('folder')
    args=parser.parse_args()
    if args.command=='probe-max':
        for symbol in ('AAPL','NVDA'):
            try:
                frame,meta=fetch_yahoo(symbol,None,None,True)
                print(symbol,'first',str(frame.index.min()),'last',str(frame.index.max()),'rows',len(frame),
                      'columns',dict(frame.dtypes.astype(str)),'missing',frame.isna().sum().to_dict(),
                      'dividends',int((frame.get('Dividends',pd.Series(dtype=float))!=0).sum()),
                      'splits',int((frame.get('Stock Splits',pd.Series(dtype=float))!=0).sum()))
            except Exception as exc:print(symbol,type(exc).__name__,str(exc))
            time.sleep(1)
        return
    if args.command in ('acquire','update'):
        result=acquire();print('promoted',result['snapshot_id']);return
    if args.command=='import-csv':
        result=import_csv(args.folder);print('promoted',result['snapshot_id']);return
    prices,manifest=load()
    if manifest is None:raise SystemExit('No usable snapshot; inspect data/last_attempt.json or import eligible CSVs')
    if args.command=='audit':
        print(json.dumps({'snapshot_id':manifest['snapshot_id'],'passing':len(manifest['passing']),
                          'excluded':manifest['excluded'],'reports':manifest['reports']},indent=2));return
    result,tables=evaluate(prices,manifest)
    from lab.research import source_hash
    from datetime import datetime, timezone
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    result['provenance']={'source_sha256':source_hash(),'processed_sha256':manifest['processed_sha256'],
                          'raw_sha256':manifest['raw_sha256'],'timestamp_utc':stamp,'command':' '.join(sys.argv)}
    directory=ROOT/'artifacts'/'runs'/(stamp+'_legacy_evaluate');directory.mkdir(parents=True,exist_ok=False)
    (directory/'evaluation.json').write_text(json.dumps(result,indent=2,default=str))
    for key,(daily,trades) in tables.items():
        daily.to_csv(directory/f'{key}_daily.csv');trades.to_csv(directory/f'{key}_trades.csv',index=False)
    r=returns(prices)
    rows=persistence(r.loc[:'2025-12-31'],'AAPL')
    if not rows.empty:
        rows.to_csv(directory/'AAPL_persistence.csv',index=False)
        top=rows[rows.group=='top_positive'].groupby('boundary').evaluation.mean()
        controls=rows[rows.group=='random'].groupby(['boundary','rep']).evaluation.mean().groupby('boundary').mean()
        difference=(top-controls).dropna()
        result['AAPL_persistence']={'periods':len(difference),'mean_difference':float(difference.mean()),
            'block_95pct':block_interval(difference),'preliminary':len(difference)<20}
        (directory/'evaluation.json').write_text(json.dumps(result,indent=2,default=str))
    print(json.dumps(result,indent=2,default=str))

if __name__=='__main__':
    try:main()
    except (ValueError,EvaluationError) as exc:print(type(exc).__name__,str(exc),file=sys.stderr);sys.exit(1)
