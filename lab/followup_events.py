"""New evidence overlays; frozen historical ledgers and canonical defaults are untouched."""
from pathlib import Path
from dataclasses import asdict
import json,subprocess
import numpy as np,pandas as pd
from .followup_data import ROOT,OUT
from .financial_data import document_text
from .exit_accounting import SecurityExit
from .exit_replay import RUN,load_events,reconcile_events
from .phase3 import save_case
from .lambdamart_paths import write,sha,seal
from .operational_research import membership
OLD=Path('artifacts/financial_information/20261112T052330989321Z')
EA='EA.OQ^H26';WBA='WBA.OQ^H25'

def event_overlay(sensitivity=False):
    eaurl='https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2026-545';wbaurl='https://www.sec.gov/Archives/edgar/data/1618921/000119312525190603/d87240d8k.htm'
    _,ea,_=document_text(ROOT/'raw/ea_nasdaq.html');_,wba,_=document_text(ROOT/'raw/wba_closing_8k.html');_,wn,_=document_text(ROOT/'raw/wba_nasdaq.html')
    for term in ('Electronic Arts Inc. Common Stock','285512109','$210','August 4, 2026','following the close'):assert term in ea,term
    for term in ('WALGREENS BOOTS ALLIANCE','11.45','Divested Asset Proceed Right','August 28, 2025'):assert term in wba,term
    assert 'non-transferable' in wn and '931427108' in wn
    _,events=load_events();assert not any(e.ric in (EA,WBA) for e in events)
    events.append(SecurityExit(EA,'2026-08-04','cash',cash=210.,source=eaurl,phase='after_close',resolved=True,unit_basis='Contractual USD210 per historical common share;LSEG PriceClose units provisional;economic receivable treated as cash at next session,not verified broker settlement date',event_id='EA_NASDAQ_ECA2026_545'))
    if sensitivity:events.append(SecurityExit(WBA,'2025-08-28','cash',cash=11.45,source=wbaurl,phase='before_open',resolved=True,unit_basis='SENSITIVITY ONLY:confirmed cash plus permanent writeoff/omission of DAP right;not full economic consideration or primary valuation',event_id='WBA_CASH_ONLY_RIGHT_WRITEOFF_SENSITIVITY'))
    for e in events:e.validate()
    return events

def read_schedule(path):
    base=json.loads(Path(path).read_text())
    for r in base:
        for k in ('decision','execution'):r[k]=pd.Timestamp(r[k])
    return base

def run():
    root=Path('artifacts/reliability_followup')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);write(OUT/'events_run.json',{'path':str(root)});print(root,flush=True)
    frozen={str(p):sha(p) for p in OLD.rglob('*') if p.is_file()};frozen['data/processed/security_exit_terms.json']=sha('data/processed/security_exit_terms.json');write(root/'frozen_hashes.json',frozen);write(root/'registration.json',dict(parent=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),study='CA-GENERALISATION-RQ3-1_EVENTS',plan_sha256=sha(OUT/'PLAN.md'),frozen_run=str(OLD),model_refit=False))
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);events=event_overlay();sensitivity=event_overlay(True);write(root/'primary_events.json',[asdict(e) for e in events]);write(root/'sensitivity_events.json',[asdict(e) for e in sensitivity]);rows=[];failed=[];matches=[];entitlements=[]
    for market in ('sp500','ndx'):
        members=membership(market,prices)
        for old in sorted((OLD/market/'portfolios').iterdir()):
            if not old.is_dir():continue
            base=read_schedule(old/'10bps_schedule.json');kind='variant' if old.name=='equal_cohort' else 'top';a,b=save_case(root/'primary',market,'portfolios',old.name,base,prices,members,events,kind=kind);rows+=a;failed+=b
            new=root/'primary'/market/'portfolios'/old.name
            for bps in (0,10,25):
                olddaily=old/f'{bps}bps_daily.csv'
                if olddaily.exists():
                    d=pd.read_csv(olddaily,index_col=0,parse_dates=True,float_precision='round_trip');n=pd.read_csv(new/f'{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');pd.testing.assert_frame_equal(d,n,check_exact=True);matches.append(dict(market=market,strategy=old.name,bps=bps,exact_curve=True))
            if b and any(WBA in f['error'] for f in b):
                aa,bb=save_case(root/'wba_cash_only_right_writeoff',market,'portfolios',old.name,base,prices,members,sensitivity,kind=kind)
                write(new/'wba_sensitivity_location.json',{'path':str(root/'wba_cash_only_right_writeoff'/market/'portfolios'/old.name),'complete':len(aa),'blocked':bb})
                # Entitlement immediately before first missing WBA mark, not guessed portfolio weights.
                d=pd.read_csv(new/'prefix_10bps_daily.csv',index_col=0,parse_dates=True);t=pd.read_csv(new/'prefix_10bps_trades.csv',parse_dates=['date']);last=t.loc[t.date.le('2025-08-27')].iloc[-1];values=json.loads(last.post_stock_values);units=values.get(WBA,0)/prices.at[last.date,WBA]
                entitlements.append(dict(market=market,strategy=old.name,conversion='2025-08-28',last_mark='2025-08-27',units=units,confirmed_cash=units*11.45,dap_right_units=units,contractual_max_per_right=3.,right_value=None,primary_status='UNVALUED_CONTINGENT_ASSET;TOTAL_PATH_INCOMPLETE',settlement_timing='unknown;no actual broker cash date claimed'))
    pd.DataFrame(rows).to_csv(root/'primary_comparison.csv',index=False);write(root/'primary_failures.json',failed);pd.DataFrame(matches).to_csv(root/'old_curve_matches.csv',index=False);pd.DataFrame(entitlements).to_csv(root/'wba_entitlements.csv',index=False)
    sensitivity_rows=[pd.read_csv(p) for p in (root/'wba_cash_only_right_writeoff').glob('*/portfolios/*/metrics.csv')];pd.concat(sensitivity_rows,ignore_index=True).to_csv(root/'sensitivity_comparison.csv',index=False)
    checks=[]
    for label,ev in [('primary',events),('wba_cash_only_right_writeoff',sensitivity)]:
        for folder in (root/label).glob('*/portfolios/*'):
            for c in json.loads((folder/'checks.json').read_text()):
                prefix='prefix_' if c.get('prefix') else '';bps=c['bps'];d=pd.read_csv(folder/f'{prefix}{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');t=pd.read_csv(folder/f'{prefix}{bps}bps_trades.csv',float_precision='round_trip');j=json.loads((folder/f'{prefix}{bps}bps_events.json').read_text());checks.append(dict(scenario=label,folder=str(folder),bps=bps,prefix=bool(prefix),**reconcile_events(prices,d,t,bps,ev,j)))
    pd.DataFrame(checks).to_csv(root/'independent_reconciliation.csv',index=False);assert all(sha(p)==h for p,h in frozen.items());write(root/'verification.json',dict(original_curves_exact=len(matches),complete_primary=len(rows),blocked_primary=len(failed),sensitivity_complete=sum(len(q) for q in sensitivity_rows),reconciled=len(checks),max_wealth_error=max(c['max_wealth_error'] for c in checks),model_refit=False));(root/'runner.py').write_bytes(Path(__file__).read_bytes());seal(root,'VERIFIED_EXPLORATORY_EVENTS');print(json.loads((root/'verification.json').read_text()),flush=True);return root

if __name__=='__main__':run()
