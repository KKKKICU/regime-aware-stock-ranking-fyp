"""One predeclared stress-transfer follow-up; reuses primary model predictions."""
import json,subprocess
from pathlib import Path
import numpy as np,pandas as pd
from .phase3 import save_case,OUT,RUN
from .phase2 import inputs
from .engine import decisions
from .research import prediction_schedule
from .operational_research import membership
from .exit_replay import load_events
from .lambdamart_paths import write,sha,seal

def run(parent):
    root=Path('artifacts/phase3_followup')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);print(root,flush=True)
    paths=[RUN/'price_close_panel.csv.gz',Path('data/processed/security_exit_terms.json'),parent/'registration.json']
    for market in ('sp500','ndx'):
        paths.extend([parent/market/'market_states.csv',parent/market/'feature_panel.csv.gz',parent/market/'market_model_stress2022/predictions.csv'])
    frozen={str(p):sha(p) for p in paths};write(root/'input_hashes.json',frozen)
    write(root/'registration.json',dict(parent=str(parent),hypothesis='fixed-policy2022transfer',
        git_head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),plan_sha256=sha(OUT/'FOLLOWUP_PLAN.md'),
        source_sha256=sha(Path(__file__)),new_fits=0,policies=['full','fixed50','trend_monthly','trend_daily','breadth_daily','learned_monthly']))
    (root/'registered_plan.md').write_bytes((OUT/'FOLLOWUP_PLAN.md').read_bytes());(root/'runner_source.py').write_bytes(Path(__file__).read_bytes())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events();all_rows=[];failures=[]
    for market in ('sp500','ndx'):
        members=membership(market,prices);table=pd.read_csv(parent/market/'feature_panel.csv.gz',parse_dates=['decision','execution','label_end'],float_precision='round_trip')
        base=decisions(prices,start='2021-12-31',end='2022-12-30',membership=members,benchmark='.SPX')
        assert len(base)==13 and base[0]['execution']==pd.Timestamp('2022-01-03') and base[-1]['execution']==pd.Timestamp('2023-01-03')
        pred=table.loc[table.decision.isin([r['decision'] for r in base[:-1]])].assign(model='momentum')
        pred['prediction']=pred.mom12_1;base=prediction_schedule(base,pred,'momentum')
        states=pd.read_csv(parent/market/'market_states.csv',index_col=0,parse_dates=True)
        forecasts=pd.read_csv(parent/market/'market_model_stress2022/predictions.csv',parse_dates=['decision'])
        for policy in ('full','fixed50','trend_monthly','trend_daily','breadth_daily','learned_monthly'):
            a,b=save_case(root,market,'followup2022','momentum_'+policy,base,prices,members,events,policy=policy,states=states,learned=forecasts)
            all_rows+=a;failures+=b
    pd.DataFrame(all_rows).to_csv(root/'comparison.csv',index=False);write(root/'failures.json',failures)
    assert all(sha(p)==h for p,h in frozen.items())
    seal(root,'EXECUTED_PENDING_REVIEW',complete_ledgers=len(all_rows),blocked_cost_cases=len(failures));return root

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);run(p.parse_args().parent)
