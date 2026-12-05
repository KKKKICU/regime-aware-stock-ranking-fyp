"""Registered transfer of Phase5 risk estimators to existing 2022 momentum schedules."""
import json
from pathlib import Path
import pandas as pd
from .phase5 import allocated,OUT,RUN,COSTS
from .phase3 import save_case
from .phase4 import load_schedule
from .exit_replay import load_events
from .operational_research import membership
from .lambdamart_paths import sha,write,seal

SOURCE=Path('artifacts/phase3_followup/20261108T140215672528Z')
def run():
    root=Path('artifacts/phase5_stress')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True);print(root,flush=True)
    frozen={str(p):sha(p) for p in [OUT/'STRESS_PLAN.md',RUN/'price_close_panel.csv.gz',Path('data/processed/security_exit_terms.json')]}
    write(root/'registration.json',dict(plan_sha256=sha(OUT/'STRESS_PLAN.md'),source_sha256=sha(__file__),model_fits=0,independent_holdout=False))
    (root/'registered_plan.md').write_bytes((OUT/'STRESS_PLAN.md').read_bytes());(root/'runner_source.py').write_bytes(Path(__file__).read_bytes())
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);_,events=load_events();rows=[];failures=[]
    for market in ('sp500','ndx'):
        folder=SOURCE/market/'followup2022/momentum_full';base=load_schedule(folder/'10bps_schedule.json');members=membership(market,prices)
        for method in ('equal','capped_erc','factor3','full_lw'):
            schedule=base;evidence=[]
            if method!='equal':schedule,evidence=allocated(prices,base,method)
            a,b=save_case(root,market,'stress2022','momentum_'+method,schedule,prices,members,events,kind='top' if method=='equal' else 'variant',costs=COSTS);rows+=a;failures+=b
            write(root/market/'stress2022'/('momentum_'+method)/'weight_evidence.json',evidence)
        for p in folder.rglob('*'):
            if p.is_file():frozen[str(p)]=sha(p)
    pd.DataFrame(rows).to_csv(root/'comparison.csv',index=False);write(root/'failures.json',failures);write(root/'frozen_hashes.json',frozen)
    assert all(sha(p)==h for p,h in frozen.items());seal(root,'EXECUTED_PENDING_REVIEW',complete_ledgers=len(rows),blocked_cases=len(failures));return root
if __name__=='__main__':run()
