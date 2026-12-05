"""Annual financial ratios with accession/availability/unit evidence and independent missingness."""
from pathlib import Path
import json
import numpy as np,pandas as pd
from .data import sessions
from .financial_data import filings,ROOT,OUT,SAMPLE
from .lambdamart_paths import write,sha
from .phase2 import inputs

FEATURES=['annual_revenue_growth','annual_net_margin','annual_cfo_assets','annual_leverage','annual_capex_assets']
TAGS={'revenue':[('us-gaap','RevenueFromContractWithCustomerExcludingAssessedTax'),('us-gaap','Revenues'),('us-gaap','SalesRevenueNet'),('ifrs-full','Revenue')],
'income':[('us-gaap','NetIncomeLoss'),('ifrs-full','ProfitLoss')],
'cfo':[('us-gaap','NetCashProvidedByUsedInOperatingActivities'),('ifrs-full','CashFlowsFromUsedInOperatingActivities')],
'assets':[('us-gaap','Assets'),('ifrs-full','Assets')],
'liabilities':[('us-gaap','Liabilities'),('ifrs-full','Liabilities')],
'capex':[('us-gaap','PaymentsToAcquirePropertyPlantAndEquipment'),('ifrs-full','PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities')]}
ANNUAL=('10-K','10-K/A','20-F','20-F/A','40-F','40-F/A')

def fiscal_end_compatible(end,report):
    end=pd.Timestamp(end);report=pd.Timestamp(report)
    if end>report:return False
    distances=[]
    for year in (end.year-1,end.year,end.year+1):
        try:anchor=report.replace(year=year)
        except ValueError:anchor=pd.Timestamp(year=year,month=2,day=28)
        distances.append(abs((end-anchor).days))
    return min(distances)<=14

def observations(root,cik,currency='USD'):
    history=filings(root,cik);rows=[];issues=[]
    if history.empty:return pd.DataFrame(),issues
    meta={}
    for r in history.itertuples():
        if r.form not in ANNUAL or not r.acceptanceDateTime or r.filingDate<'2009-01-01':continue
        day=max(pd.Timestamp(r.filingDate),pd.Timestamp(str(r.acceptanceDateTime)[:10]));cal=sessions(day,day+pd.Timedelta(days=10));available=cal[cal>day][1]
        meta[r.accessionNumber]=dict(available=available,filed=r.filingDate,acceptance=r.acceptanceDateTime,report_date=r.reportDate,form=r.form)
    p=Path(root)/'raw'/f'CIK{int(cik):010d}_facts.json'
    if not p.exists():return pd.DataFrame(),issues
    try:payload=json.loads(p.read_text())
    except ValueError:return pd.DataFrame(),issues
    if int(payload.get('cik',-1))!=int(cik):raise ValueError('Companyfacts issuer CIK mismatch')
    submitted=json.loads((Path(root)/'raw'/f'CIK{int(cik):010d}_submissions.json').read_text())
    if int(submitted.get('cik',-1))!=int(cik):raise ValueError('Submissions issuer CIK mismatch')
    obj=payload.get('facts',{})
    for field,tags in TAGS.items():
        for priority,(namespace,tag) in enumerate(tags):
            for fact in obj.get(namespace,{}).get(tag,{}).get('units',{}).get(currency,[]):
                acc=fact.get('accn');end=fact.get('end');m=meta.get(acc)
                if m is None or not end or fact.get('form') not in ANNUAL or not np.isfinite(fact.get('val',np.nan)):continue
                if not m['report_date'] or not fiscal_end_compatible(end,m['report_date']):continue
                if fact.get('filed')!=m['filed']:issues.append(dict(cik=int(cik),kind='filing_date_conflict',accn=acc,field=field));continue
                if pd.Timestamp(end)>pd.Timestamp(m['filed']):issues.append(dict(cik=int(cik),kind='future_period_end',accn=acc));continue
                duration=0
                if field not in ('assets','liabilities'):
                    if not fact.get('start'):continue
                    duration=(pd.Timestamp(end)-pd.Timestamp(fact['start'])).days
                    if not 330<=duration<=400:continue
                rows.append(dict(cik=int(cik),field=field,namespace=namespace,tag=tag,priority=priority,currency=currency,start=fact.get('start',''),end=pd.Timestamp(end),value=float(fact['val']),accn=acc,duration=duration,**m))
    if not rows:return pd.DataFrame(),issues
    q=pd.DataFrame(rows);keys=['accn','namespace','tag','currency','end','start'];conf=q.groupby(keys).value.nunique();bad=set(conf[conf>1].index)
    q=q.loc[[tuple(x) not in bad for x in q[keys].itertuples(index=False,name=None)]].drop_duplicates(keys)
    issues.extend(dict(cik=int(cik),kind='conflicting_fact_quarantined',key=str(k)) for k in bad)
    return q,issues

def asof(facts,date):
    values={f:np.nan for f in FEATURES};used={};date=pd.Timestamp(date)
    q=facts.loc[facts.available.le(date)&facts.end.le(date)].copy()
    if q.empty:return values,used
    # Semantic tag priority is fixed; latest available amendment for that tag/end wins.
    q=q.sort_values(['end','field','priority','available','accn'],ascending=[True,True,False,True,True]).drop_duplicates(['end','field'],keep='last')
    # Annual flows anchor fiscal ends; balance-sheet-only issuers remain usable for leverage.
    flow=q.loc[~q.field.isin(['assets','liabilities'])]
    end=(flow if len(flow) else q).end.max()
    if (date-end).days>550:return values,dict(status='STALE_ANNUAL')
    same=q.loc[q.end.eq(end)].set_index('field');refs=[]
    if 'revenue' in same.index:
        current=same.loc['revenue'];prior=q.loc[q.field.eq('revenue')&(end-q.end).dt.days.between(300,430)&q.tag.eq(current.tag)&q.namespace.eq(current.namespace)&q.currency.eq(current.currency)].sort_values('end')
        if len(prior) and prior.iloc[-1].value>0:
            values['annual_revenue_growth']=current.value/prior.iloc[-1].value-1;refs.extend([current,prior.iloc[-1]])
    for feature,num,den in [('annual_net_margin','income','revenue'),('annual_cfo_assets','cfo','assets'),('annual_leverage','liabilities','assets'),('annual_capex_assets','capex','assets')]:
        if num in same.index and den in same.index and same.loc[den,'value']>0 and same.loc[num,'currency']==same.loc[den,'currency']:
            values[feature]=same.loc[num,'value']/same.loc[den,'value'];refs.extend([same.loc[num],same.loc[den]])
    if refs:
        used=dict(status='AVAILABLE_PARTIAL',annual_end=str(end),max_available=str(max(r.available for r in refs)),accessions=';'.join(sorted({r.accn for r in refs})),currency=';'.join(sorted({r.currency for r in refs})),fact_keys=';'.join(sorted({r.namespace+':'+r.tag+'@'+r.accn for r in refs})))
        assert pd.Timestamp(used['max_available'])<=date
    return values,used

def build(root=ROOT):
    root=Path(root);ident=pd.read_csv(root/'dated_identity_decisions.csv');sample=pd.read_csv(SAMPLE);allfacts=[];issues=[];facts={}
    for row in ident.loc[ident.feature_join_approved].itertuples():
        currency='CNY' if row.ric in ('JD.OQ','BIDU.OQ') else 'USD';q,bad=observations(root,int(row.cik),currency);issues+=bad
        if len(q):facts[row.ric]=q;allfacts.append(q.assign(ric=row.ric))
    if allfacts:pd.concat(allfacts,ignore_index=True).to_csv(root/'annual_observations.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    maps=ident.set_index('ric');coverage=[];evidence=[];metadata=[]
    for market in ('sp500','ndx'):
        table,base,_=inputs(market);names=set(sample.loc[sample.market.eq(market),'ric']);table=table.loc[table.ticker.isin(names)].copy();out=[]
        for row in table.itertuples():
            values={f:np.nan for f in FEATURES};proof={}
            valid_to=maps.at[row.ticker,'valid_to']
            if row.ticker in facts and row.decision>=pd.Timestamp(maps.at[row.ticker,'valid_from']) and (pd.isna(valid_to) or row.decision<pd.Timestamp(valid_to)):values,proof=asof(facts[row.ticker],row.decision)
            out.append(dict(decision=row.decision,ticker=row.ticker,**values));evidence.append(dict(market=market,decision=row.decision,ric=row.ticker,cik=int(maps.at[row.ticker,'cik']) if pd.notna(maps.at[row.ticker,'cik']) else None,**proof))
        panel=table.merge(pd.DataFrame(out),on=['decision','ticker'],validate='one_to_one');panel.to_csv(root/f'{market}_panel.csv.gz',index=False,compression={'method':'gzip','mtime':0})
        for date,g in panel.groupby('decision'):
            coverage.append(dict(market=market,decision=date,candidates=len(g),any_financial=int(g[FEATURES].notna().any(axis=1).sum()),three_financial=int(g[FEATURES].notna().sum(axis=1).ge(3).sum()),complete_financial=int(g[FEATURES].notna().all(axis=1).sum()),**{f:int(g[f].notna().sum()) for f in FEATURES}))
    cov=pd.DataFrame(coverage);cov.to_csv(root/'feature_coverage.csv',index=False);pd.DataFrame(evidence).to_csv(root/'feature_evidence.csv.gz',index=False,compression={'method':'gzip','mtime':0});write(root/'feature_issues.json',issues)
    gate=[]
    for market in ('sp500','ndx'):
        q=cov.loc[cov.market.eq(market)].copy();q['decision']=pd.to_datetime(q.decision);z=ident.loc[ident.market.eq(market)];test=q.loc[q.decision.between('2023-10-31','2026-08-31')]
        annual=test.groupby(test.decision.dt.year)[['candidates','any_financial','three_financial']].sum();anymin=float((annual.any_financial/annual.candidates).min());threemin=float((annual.three_financial/annual.candidates).min());dead=z.ric.str.contains('\\^');deadok=int(z.loc[dead,'feature_join_approved'].sum())>=int(np.ceil(dead.sum()/2));prior=q.loc[q.decision.lt('2023-10-31')&q.any_financial.gt(0)].decision.nunique()
        passed=int(z.feature_join_approved.sum())>=24 and deadok and test.candidates.min()>=15 and prior>=60 and anymin>=.6 and threemin>=.4
        gate.append(dict(market=market,status='PASS_COHORT_CONDITIONAL' if passed else 'BLOCKED_GATE',mapped=int(z.feature_join_approved.sum()),sample=len(z),dead_total=int(dead.sum()),dead_mapped=int(z.loc[dead,'feature_join_approved'].sum()),minimum_candidates=int(test.candidates.min()),earlier_months=int(prior),minimum_year_any_fraction=anymin,minimum_year_three_fraction=threemin))
    write(root/'coverage_gate.json',gate);print(gate,flush=True);return gate

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('root',nargs='?',type=Path,default=ROOT);a=p.parse_args();build(a.root)
