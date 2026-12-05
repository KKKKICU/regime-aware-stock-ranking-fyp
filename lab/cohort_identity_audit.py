"""Evidence-scoped source-key audit; never rewrites an experiment or approves a CIK."""
from pathlib import Path
import json
import pandas as pd
from .interpretation import OUT,DATA,RUN,PARENT,read,shortlist
from .phase2 import inputs
from .lambdamart_paths import write

def name_qualified_key(ric,name,date,corrections):
    matches=[r for r in corrections if r.get('type')=='predecessor_name_reconciliation' and r.get('old')==ric and r.get('name')==name and str(pd.Timestamp(r['date']).date())==str(pd.Timestamp(date).date())]
    targets={r['new'] for r in matches}
    if len(targets)>1:raise ValueError('Conflicting dated source-key evidence')
    return next(iter(targets)) if targets else ric

def audit():
    root=Path(json.loads((OUT/'latest.json').read_text())['path']);sample=pd.read_csv(DATA/'registered_sample.csv');rows=[];selections=[]
    for market in ('sp500','ndx'):
        corrections=json.loads((RUN/market/'membership_reconciliation.json').read_text())['corrections'];intervals=pd.read_csv(RUN/market/'observed_membership_intervals.csv',parse_dates=['join','leave']);panel,_,_=inputs(market)
        for r in sample.loc[sample.market.eq(market)].itertuples():
            canonical=name_qualified_key(r.ric,r.name,r.date,corrections)
            if canonical==r.ric:continue
            episode=intervals.loc[intervals.ric.eq(canonical)];raw=panel.loc[panel.ticker.eq(r.ric)];target=panel.loc[panel.ticker.eq(canonical)];rows.append(dict(market=market,registered_ric=r.ric,registered_name=r.name,snapshot_date=r.date,name_qualified_historical_ric=canonical,raw_ric_feature_months=len(raw),historical_ric_feature_months=len(target),historical_intervals=episode.to_json(orient='records',date_format='iso'),raw_recent_feature_months=int(raw.decision.between('2023-10-31','2026-08-31').sum()),historical_recent_feature_months=int(target.decision.between('2023-10-31','2026-08-31').sum()),status='COHORT_KEY_SCOPE_CONFLICT;NOT_AUTO_REPAIRED',basis='Existing dated name-qualified predecessor correction;provisional permanent identity;not a financial-issuer approval',source=str(RUN/market/'membership_reconciliation.json')))
            if market=='sp500':
                for folder in (PARENT/'expanded/sp500/learning').iterdir():
                    p=read(folder/'predictions.csv.gz');selected=sum(r.ric in set(shortlist(g).ticker) for _,g in p.groupby('decision'));selections.append(dict(strategy=folder.name,raw_ric=r.ric,selected_months=selected,unresolved_scope=True))
                p=read(PARENT/'expanded/sp500/momentum_predictions.csv.gz');selections.append(dict(strategy='momentum',raw_ric=r.ric,selected_months=sum(r.ric in set(shortlist(g).ticker) for _,g in p.groupby('decision')),unresolved_scope=True))
    pd.DataFrame(rows).to_csv(root/'cohort_identity_scope_conflicts.csv',index=False);pd.DataFrame(selections).to_csv(root/'scope_conflict_selected_months.csv',index=False);print(pd.DataFrame(rows)[['market','registered_ric','name_qualified_historical_ric','raw_ric_feature_months','historical_ric_feature_months','raw_recent_feature_months','historical_recent_feature_months']].to_string(index=False));return rows

if __name__=='__main__':audit()
