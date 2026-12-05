from pathlib import Path
import json,pandas as pd
from lab.followup_data import OUT
from lab.followup_events import event_overlay,read_schedule
from lab.exit_replay import RUN
from lab.operational_research import membership
from lab.phase3 import save_case
from lab.lambdamart_paths import seal
root=Path(json.loads((OUT/'events_run.json').read_text())['path'])/'expanded';f=pd.DataFrame(json.loads((root/'failures.json').read_text()));prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);events=event_overlay(True);rows=[];bad=[]
for r in f.loc[f.bps.eq(10)&f.error.str.contains('WBA',regex=False)].itertuples():
 p=root/r.market/'portfolios'/r.strategy;base=read_schedule(p/'10bps_schedule.json');a,b=save_case(root/'wba_cash_only_right_writeoff',r.market,'portfolios',r.strategy,base,prices,membership(r.market,prices),events,kind='variant' if r.strategy=='equal_cohort' else 'top');rows+=a;bad+=b
pd.DataFrame(rows).to_csv(root/'sensitivity_comparison.csv',index=False);assert not bad;seal(root,'EXECUTED_PRIMARY_AND_LABELLED_SENSITIVITY_PENDING_REVIEW');print('EXPANDED SENSITIVITY',len(rows))
