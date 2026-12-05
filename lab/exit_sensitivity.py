"""Hypothetical delisting sensitivities, never part of the primary event register."""
import json
from pathlib import Path
import pandas as pd
from .exit_replay import RUN,load_events,reconcile_events,schedules
from .exit_accounting import SecurityExit
from .engine import simulate,EvaluationError

NASDAQ_PAPER='https://tylergshumway.org/Shumway-DelistingBiasCRSPs-1999.pdf'
def fallback_events(mode):
    if mode not in ['empirical_nasdaq_55','conservative_zero']:raise ValueError('Fallback requires separately labelled sensitivity mode')
    # These are hypothetical marks at the first missing quote, NOT observed proceeds or final recovery dates.
    cases=[('SBNY.OQ^C23','2023-03-13',70.),('SIVB.OQ^C23','2023-03-10',106.04)]
    if mode=='conservative_zero':cases.append(('FRC.N^E23','2023-05-01',3.51))
    return [SecurityExit(ric,date,'cash' if mode=='empirical_nasdaq_55' else 'cancellation',cash=price*.45 if mode=='empirical_nasdaq_55' else 0,source='sensitivity:'+NASDAQ_PAPER if mode=='empirical_nasdaq_55' else 'sensitivity:punitive zero-mark stress; not observed recovery',resolved=True,unit_basis='hypothetical mark from last observed USD close; not empirical truth',event_id=mode+'-'+ric) for ric,date,price in cases]

def run():
    root=Path(json.loads(Path('data/processed/latest_exit_replay.json').read_text())['path']);out=root/'sensitivities';out.mkdir(exist_ok=True)
    p=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,observed=load_events();rows=[]
    for mode in ['empirical_nasdaq_55','conservative_zero']:
        events=observed+fallback_events(mode)
        for e in fallback_events(mode):
            quote=p.loc[:pd.Timestamp(e.effective_date)-pd.Timedelta(days=1),e.ric].dropna().iloc[-1]
            if mode=='empirical_nasdaq_55':assert abs(quote*.45-e.cash)<1e-8
        for market in ['sp500','ndx']:
            s=schedules(RUN/market)['lambdamart'][0];j=[]
            try:
                d,t=simulate(p,s,10,benchmark='.SPX',exit_events=events,exit_journal=j);check=reconcile_events(p,d,t,10,events,j);d.to_csv(out/f'{market}_{mode}_daily.csv');status='COMPLETE';error='';wealth=float(d.equity.iloc[-1]);capital={}
            except EvaluationError as exc:status='INCOMPLETE';error=str(exc);wealth=None;capital=getattr(exc,'last_marked_capital',{})
            rows.append(dict(market=market,mode=mode,status=status,error=error,terminal_wealth=wealth,last_marked_capital=capital,note='Hypothetical first-missing-session terminal mark; not observed recovery. No executable purchase invented. Nasdaq empirical rule applies only identified Nasdaq performance-related bank exits; no blanket NYSE penalty.'))
    (out/'results.json').write_text(json.dumps(rows,indent=2));return rows
if __name__=='__main__':print(json.dumps(run(),indent=2))
