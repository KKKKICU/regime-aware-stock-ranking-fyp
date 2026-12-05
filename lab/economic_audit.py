"""Predeclared economic-unit diagnostics; no model fit or new investment strategy."""
from pathlib import Path
from dataclasses import asdict
import hashlib,json,sqlite3
import numpy as np
import pandas as pd
from .economic_units import guarded_event,study_status
from .identity_dataset import RUN,SOURCE
from .exit_replay import reconcile_events
from .followup_events import event_overlay,read_schedule
from .lambdamart_paths import sha,write
from .financial_data import document_text

OUT=Path('reports/phase6b')
PRIOR=Path('artifacts/reliability_followup/20261112T073324916000Z')
PRICE=Path('artifacts/price_verification/20261101T173925667047Z')
ACTIONS=Path('artifacts/price_verification_actions/20261102T065210140354Z')
SAMPLE=['MU.OQ','AMAT.OQ','GOOG.OQ','CRWD.OQ','KLAC.OQ','JCI.N^I16','LILAK.OQ^A18','LILA.OQ^A18','EA.OQ^H26','WBA.OQ^H25']
SPLITS=[('CRWD.OQ','2026-07-02',4),('KLAC.OQ','2026-06-12',10)]


def inputs():
    dataset=Path(json.loads(Path('reports/phase6/latest.json').read_text())['dataset'])
    paths=[RUN/'price_close_panel.csv.gz',dataset/'manifest.json',dataset/'source_hashes.json',Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2/manifest.json'),Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2/staging.sqlite'),Path('data/processed/security_exit_terms.json'),Path('reports/reliability_followup/EXPERIMENT_REGISTER.csv'),Path('reports/reliability_followup/wba_entitlements_all.csv'),OUT/'PLAN.md',Path('lab/economic_audit.py'),Path('lab/economic_units.py')]
    for f in (PRICE,ACTIONS,PRIOR,Path('reports/phase6/evidence')):
        paths += [p for p in f.rglob('*') if p.is_file()]
    paths += [p for p in (OUT/'evidence').rglob('*') if p.is_file()]
    paths += [Path('lab')/name for name in ('data.py','exit_replay.py','followup_events.py','followup_data.py','financial_data.py','exit_accounting.py','lambdamart_paths.py')]
    paths += [Path('reports/reliability_followup/working.json')]
    paths += [SOURCE/'raw'/name for name in ('ea_nasdaq.html','wba_closing_8k.html','wba_nasdaq.html')]
    return {str(p):sha(p) for p in sorted(set(paths))}


def terms():
    src=Path('reports/phase6/evidence/raw/liberty_2017_11k.html');_,text,_=document_text(src)
    assert 'one Class C common share' in text and 'each Class C LiLAC ordinary share' in text and 'deferred shares' in text
    return dict(schema='economic-action-v1',event_id='LILAK_CLASSC_PRIMARY_TERMS_V1_NOT_EXECUTABLE',predecessor='LILAK.OQ^A18',predecessor_class='C',successor='LILAK.OQ',successor_class='C',kind='stock',legal_terms_verified=True,complete_consideration=True,unvalued_rights=False,cash_per_legal_share=0.,cash_currency='',stock_ratio=1.,effective_date='2017-12-29',phase='after_close',first_successor_mark='2018-01-02',last_predecessor_mark='2017-12-29',source_path=str(src),source_sha256=sha(src),source_url='https://www.sec.gov/Archives/edgar/data/1570585/000157058518000257/a2017lg11-k.htm',predecessor_factor=None,successor_factor=None,enabled=False,permission='LEGAL_TERMS_CORRECTION_ONLY;UNIT_FACTORS_UNVERIFIED',raw_source_preserved=True,original_vendor_conflict='ClassA consideration in ClassC source row;Jan2 vendor action date versus Dec29 legal after-close distribution')


def run():
    frozen=inputs();version=hashlib.sha256(json.dumps(frozen,sort_keys=True).encode()).hexdigest()[:20];root=Path('data/economic_returns/v1')/version;root.mkdir(parents=True,exist_ok=True)
    if (root/'manifest.json').exists():
        previous=json.loads((root/'manifest.json').read_text())
        assert all(sha(root/name)==h for name,h in previous['artifacts_sha256'].items()),'Existing version modified'
    write(root/'source_hashes.json',frozen)
    p=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True,float_precision='round_trip')
    with sqlite3.connect('file:data/lseg/snapshots/66d5c0c2d8af723b0ad2/staging.sqlite?mode=ro',uri=True) as c:
        refs=pd.read_sql_query('select * from reference',c);bench=pd.read_sql_query('select * from benchmark',c)
    refs.loc[refs.ric.isin(SAMPLE+['LILAK.OQ','JCI.N'])].to_csv(root/'sample_vendor_reference.csv',index=False)
    imported=json.loads(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2/manifest.json').read_text());queries=[]
    for book,sheets in imported['sheets'].items():
        for name,meta in sheets.items():
            for col,formula in meta.get('formulas',{}).items():
                if 'TR.PriceClose' in formula:queries.append(dict(workbook=book,sheet=name,column=col,formula=formula,explicit_adjustment_factor='TR.AdjmtFactor' in formula,explicit_return_index='TotalReturn' in formula))
    pd.DataFrame(queries).to_csv(root/'export_query_inventory.csv',index=False)
    rows=[];split=[]
    for key in SAMPLE:
        series=p[key].dropna() if key in p else pd.Series(dtype=float)
        category='PROVIDER_CORPORATE_ACTION_ADJUSTED;FULL_EVENT_FACTORS_UNKNOWN' if len(series) else 'MISSING_EXACT_HISTORY'
        if key in ('CRWD.OQ','KLAC.OQ'):category='SPLIT_ADJUSTED_AT_AUDITED_EVENT;NOT_FULL_HISTORY_CERTIFICATION'
        rows.append(dict(ric=key,observations=len(series),first_valid=str(series.index.min().date()) if len(series) else '',last_valid=str(series.index.max().date()) if len(series) else '',return_classification=category,ordinary_dividend_adjustment='Provider generally excludes regular cash dividends in most markets;export-specific completeness unverified',legal_share_factor_status='UNVERIFIED',cash_dividends_added=False,certified_total_return=False))
    pd.DataFrame(rows).to_csv(root/'unit_classification.csv',index=False)
    for key,day,ratio in SPLITS:
        day=pd.Timestamp(day);before=p.index[p.index<day][-1];a=p.at[before,key];b=p.at[day,key]
        split.append(dict(ric=key,date_before=before,date_after=day,legal_split_ratio=ratio,stored_pre=a,stored_post=b,stored_price_return=b/a-1,wrong_extra_share_multiplication_return=ratio*b/a-1,previous_evidence='Observed continuous split-adjusted series;extra multiplication would double count',absolute_legal_factor_unverified=True))
    pd.DataFrame(split).to_csv(root/'split_double_count_diagnostics.csv',index=False)
    term=terms();write(root/'lilac_class_c_terms_correction.json',term)
    try:guarded_event(term,None,None,p)
    except ValueError as exc:blocked=str(exc)
    else:raise AssertionError('Unverified actual LiLAC conversion unexpectedly activated')
    transition=[]
    for key,succ,before,after,cash,ratio in [('LILAK.OQ^A18','LILAK.OQ','2017-12-29','2018-01-02',0.,1.),('JCI.N^I16','JCI.N','2016-09-02','2016-09-06',5.7293,.8357)]:
        a=p.at[pd.Timestamp(before),key];b=p.at[pd.Timestamp(after),succ]
        transition.append(dict(predecessor=key,successor=succ,predecessor_last=before,stored_pre=a,successor_first=after,stored_post=b,contractual_ratio=ratio,contractual_cash=cash,naive_unverified_k1_mark_change=(cash+ratio*b)/a-1,warning='Arithmetic discrepancy diagnostic only;not realised economic return or a calibrated adjustment factor',predecessor_k=None,successor_k=None,conversion_enabled=False))
    pd.DataFrame(transition).to_csv(root/'transition_unit_boundaries.csv',index=False);write(root/'lilac_activation_check.json',dict(status='BLOCKED_UNIT_EVIDENCE',reason=blocked,successor_prices_exist=True,price_series_concatenated=False))
    external=[];start=pd.read_csv(PRICE/'0bps_shadow_daily.csv',index_col=0,parse_dates=True).index.min();end=pd.read_csv(PRICE/'0bps_shadow_daily.csv',index_col=0,parse_dates=True).index.max()
    for key in SAMPLE[:5]:
        file=PRICE/'tables'/(key.removesuffix('.OQ')+'.csv');q=pd.read_csv(file,parse_dates=['date']);s=q.set_index('date').Close;dates=p.loc[start:end].index.intersection(s.index);d=(p.loc[dates,key]-s.loc[dates]).abs()
        external.append(dict(ric=key,common_cached_dates=len(dates),start=start,end=end,maximum_close_difference=float(d.max()) if len(d) else None,within_display_cent_tolerance=bool(d.le(.00501).all()),scope='Saved public publisher;may share vendor;not share-unit certification',dividend_annotations=int(q.get('Events',pd.Series(dtype=str)).astype(str).str.contains(r'\bDiv(?:idend)?\b',case=False,regex=True).sum())))
    pd.DataFrame(external).to_csv(root/'cached_price_comparison.csv',index=False)
    issued=pd.read_csv(ACTIONS/'issuer_evidence.csv');issued.loc[issued.id.str.contains('dividend')].to_csv(root/'cached_issuer_dividend_evidence.csv',index=False)
    pd.read_csv(PRICE/'held_events.csv').to_csv(root/'cached_held_event_annotations.csv',index=False)
    # All prior financial cases are inventoried; COMPLETE means saved arithmetic, not certified economics.
    cases=pd.read_csv('reports/reliability_followup/EXPERIMENT_REGISTER.csv');inventory=[]
    for r in cases.to_dict('records'):
        label=r['evidence_scope'];prefix=PRIOR/{'original_primary':'primary','expanded_primary':'expanded','original_right_writeoff_sensitivity':'wba_cash_only_right_writeoff','expanded_right_writeoff_sensitivity':'expanded/wba_cash_only_right_writeoff'}[label]
        folder=prefix/r['market']/'portfolios'/r['strategy'];partial=r['status']!='COMPLETE';tradefile=folder/(('prefix_' if partial else '')+str(int(r['bps']))+'bps_trades.csv')
        held=set();holdingperiods=0
        assert tradefile.exists(),str(tradefile)
        if tradefile.exists():
            trades=pd.read_csv(tradefile)
            for text in trades.post_stock_values:
                keys=set(json.loads(text));held|=keys;holdingperiods+=bool(keys&set(SAMPLE))
        inventory.append(dict(case_id=r['case_id'],market=r['market'],strategy=r['strategy'],scope=label,bps=int(r['bps']),saved_arithmetic_status=r['status'],economic_status='BLOCKED_RIGHTS_AND_UNITS' if partial else 'CONDITIONAL_STORED_UNIT_LEDGER_NOT_ECONOMIC_CERTIFICATION',sample_held=';'.join(sorted(held&set(SAMPLE))),sample_actual_orders=holdingperiods,trade_file_found=tradefile.exists(),data_scope='Prior raw-RIC cohort;not a newly reconciled-cohort outcome',return_convention='PriceClose/events;not certified totalreturn'))
    pd.DataFrame(inventory).to_csv(root/'portfolio_path_inventory.csv',index=False)
    checks=[]
    events=event_overlay()
    for cohort,base in [('original',PRIOR/'primary'),('expanded',PRIOR/'expanded')]:
        for name in ('ridge_A_price','lambdamart_A_price','momentum'):
            folder=base/'sp500/portfolios'/name;d=pd.read_csv(folder/'10bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip');t=pd.read_csv(folder/'10bps_trades.csv',float_precision='round_trip');journal=json.loads((folder/'10bps_events.json').read_text())
            checks.append(dict(cohort=cohort,strategy=name,**reconcile_events(p,d,t,10,events,journal),scope='Existing ledger arithmetic only;unit assumptions not certified'))
    pd.DataFrame(checks).to_csv(root/'existing_ledger_reconciliation.csv',index=False)
    ent=pd.read_csv('reports/reliability_followup/wba_entitlements_all.csv');ent['stored_units_are_legal_shares_verified']=False;ent['legal_cash_per_share']=11.45;ent['rights_per_legal_share']=1.;ent['new_certified_cash_total']=np.nan;ent['new_certified_rights_total']=np.nan;ent['audit_note']='Old normalized-unit quantities retained;per-legal-share terms known,absolute factor still unverified;no right valuation or new distribution assumed';ent.to_csv(root/'wba_entitlement_unit_review.csv',index=False)
    # Benchmark source observations must be the actual stored source, not Yahoo substitutes.
    alignment=[]
    for key in ('.SPX','.NDX'):
        q=bench.loc[bench.ric.eq(key)] if 'ric' in bench else bench.loc[bench.iloc[:,0].eq(key)];datecol='date';value='value'
        source=q.dropna(subset=[datecol]).copy();source[datecol]=pd.to_datetime(source[datecol]);source=source.set_index(datecol)
        if value not in source:value=next(c for c in ('close','price') if c in source)
        dates=p.index.intersection(source.index);error=(p.loc[dates,key]-source.loc[dates,value]).abs()
        assert len(dates) and error.max()<1e-9
        alignment.append(dict(index=key,source_aligned_dates=len(dates),max_source_difference=float(error.max()),return_type='PRICE_INDEX;regular_cash_dividends_not_reinvested',tradability='Index level proxy,not a directly executable security',total_return_comparable=False))
    pd.DataFrame(alignment).to_csv(root/'benchmark_alignment.csv',index=False)
    write(root/'verification.json',dict(new_fits=0,new_financial_backtests=0,sample=len(SAMPLE),cached_quote_checks=len(external),existing_ledger_checks=len(checks),maximum_ledger_error=max(x['max_wealth_error'] for x in checks),prior_cases=len(inventory),lilac_enabled=False,terms_correction='CLASS_C_ONE_FOR_ONE_LEGAL_TERMS_ONLY',scope='Economic-unit diagnostics and existing-ledger checks;not a new validated performance result'))
    assert all(sha(path)==h for path,h in frozen.items())
    write(root/'manifest.json',dict(status='VERIFIED_DIAGNOSTICS_ECONOMIC_GATES_INCOMPLETE',artifacts_sha256={p.name:sha(p) for p in sorted(root.iterdir()) if p.is_file() and p.name!='manifest.json'}))
    write(OUT/'latest.json',dict(path=str(root),parent='b08fd68',new_models=0));print(root,flush=True);return root

if __name__=='__main__':run()
