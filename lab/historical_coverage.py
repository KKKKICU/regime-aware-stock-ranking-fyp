"""Full source-bounded coverage audit, without fitting or portfolio evaluation.

Preserves original data; new files are validation outputs only. Partial snapshots
provide positive evidence, never negative resets. All economic gates stay explicit.
"""
from __future__ import annotations
import argparse,json,sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from tools.run_review_task import sha
from .lseg import FILES,workbook_meta,formula_dates,normalized_prices,verify_snapshot,number,date_value,clean
from .historical_identity import resolve_source,reconstruct_membership,active_members,security_id
from .engine import feature_frame,_features_one
from .research import COMPACT
from .data import sessions
from .price_evidence import ranking_gate
from .pit_coverage_pilot import ROOT,SNAP,HIST,RUN,SOURCE

def read(p,dates=()):return pd.read_csv(p,parse_dates=list(dates),float_precision='round_trip')
def dump(p,x):p.write_text(json.dumps(x,indent=2,default=str)+'\n')
def day(x):return str(pd.Timestamp(x).date())
def good(x):return x is not None and str(x) not in ('','NULL','N/A','#N/A')

def original_membership(metadata):
    """Read every source row; retain failed/partial snapshots as evidence, not resets."""
    members=[];events=[];snapshots=[];exceptions=[];slots=[]
    for market,file in [('sp500',FILES['sp500_membership']),('ndx',FILES['ndx_membership'])]:
        book=load_workbook(SOURCE/file,read_only=True,data_only=True)
        try:
            for sheet in book:
                query=formula_dates(metadata[file][sheet.title]['formulas']['0'])
                event='CHANGES' in sheet.title;valid=0;null=0;named=0
                for n,r in enumerate(sheet.iter_rows(min_row=4,values_only=True),4):
                    common=dict(market=market,file=file,sheet=sheet.title,row=n)
                    ric=r[2] if event else r[1];name=r[3] if event else r[2]
                    if not good(ric):
                        null+=1
                        if good(name):
                            named+=1;slots.append(dict(common,date=query['SDate'],name=name))
                            exceptions.append(dict(market=market,issue='NAMED_NULL_RIC_SLOT',date=query['SDate'],ric='',company=name,
                                file=file,sheet=sheet.title,row=n,reason='No source RIC; name cannot certify a historical key or departure'))
                        continue
                    valid+=1
                    if event:
                        assert r[4] in ('Joiner','Leaver')
                        events.append(dict(common,date=day(r[1]),ric=ric,name=name,change=r[4]))
                    else:members.append(dict(common,date=query['SDate'],ric=ric,name=name))
                if not event:
                    snapshots.append(dict(market=market,date=query['SDate'],file=file,sheet=sheet.title,
                        valid_rows=valid,null_rows=null,named_null_rows=named,complete=valid>0 and null==0))
                    if null:exceptions.append(dict(market=market,issue='PARTIAL_SNAPSHOT' if valid else 'EMPTY_SNAPSHOT',date=query['SDate'],ric='',file=file,sheet=sheet.title,row=4,reason=f'{null} NULL RIC rows; {named} named; not departure evidence'))
        finally:book.close()
    ss=pd.DataFrame(members);ev=pd.DataFrame(events)
    for actual,file in [(ss,'membership_snapshots.csv'),(ev,'membership_events.csv')]:
        old=read(SNAP/file);cols=list(old.columns)
        a=actual[cols].sort_values(['market','sheet','row']).reset_index(drop=True)
        b=old.sort_values(['market','sheet','row']).reset_index(drop=True)
        pd.testing.assert_frame_equal(a,b,check_dtype=False)
    return ss,ev,pd.DataFrame(snapshots),exceptions,slots

def build_history(mapped,events,snapshots,cutoff):
    """Use production reconstruction on complete checkpoints; audit uncertainty separately."""
    complete=set(snapshots.loc[snapshots.complete,'date'])
    base=mapped.loc[mapped.date.isin(complete)]
    partial=set(snapshots.loc[~snapshots.complete&snapshots.valid_rows.gt(0),'date']) if 'valid_rows' in snapshots else set(snapshots.loc[~snapshots.complete,'date'])
    intervals,issues=reconstruct_membership(mapped,events,cutoff,positive_only_dates=partial)
    start=pd.Timestamp(base.date.min());windows=[]
    for r in issues.itertuples():
        previous=max((pd.Timestamp(d) for d in complete if pd.Timestamp(d)<r.date),default=start)
        windows.append(dict(ric=r.ric,start=previous,end=r.date,issue=r.issue))
    return intervals,issues,windows,start

def candidate_states(intervals,mapped,snapshot_meta,date,windows):
    """No source slot is a guessed ticker; possible members remain outside observed counts."""
    date=pd.Timestamp(date);observed=active_members(intervals,date);positive=set()
    partial=snapshot_meta.loc[(pd.to_datetime(snapshot_meta.date)==date)&~snapshot_meta.complete]
    direct_complete=bool(((pd.to_datetime(snapshot_meta.date)==date)&snapshot_meta.complete).any())
    if len(partial):positive=set(mapped.loc[pd.to_datetime(mapped.date).eq(date),'proposed_key'])
    observed|=positive
    uncertain={w['ric'] for w in windows if w['start']<date<w['end']}
    possible=uncertain-observed
    states={k:dict(observed_member=True,membership_uncertain=k in uncertain or (len(partial)>0 and k not in positive),
                   membership_evidence='DIRECT_PARTIAL_SNAPSHOT' if k in positive else 'UNCONFIRMED_PARTIAL_SNAPSHOT' if len(partial) else 'DIRECT_COMPLETE_SNAPSHOT' if direct_complete else 'EVENT_BRIDGED_OBSERVED_HISTORY') for k in observed}
    states.update({k:dict(observed_member=False,membership_uncertain=True,membership_evidence='POSSIBLE_MEMBER_UNDATED_TRANSITION') for k in possible})
    return states

def monthly_dates(start,end):
    dates=sessions(pd.Timestamp(start).to_period('M').start_time,pd.Timestamp(end).to_period('M').end_time.normalize())
    return pd.DatetimeIndex(pd.Series(dates,index=dates).groupby(dates.to_period('M')).last()).intersection(dates[dates>=pd.Timestamp(start)]).intersection(dates[dates<=pd.Timestamp(end)])

def label_bounds(decision):
    decision=pd.Timestamp(decision)
    next_end=sessions((decision.to_period('M')+1).start_time,(decision.to_period('M')+1).end_time.normalize())[-1]
    return sessions(decision,decision+pd.Timedelta(days=10))[1],sessions(next_end,next_end+pd.Timedelta(days=10))[1]

def label_path(prices,ric,first,last):
    if first<prices.index.min() or last>prices.index.max():return False,'LABEL_OUTSIDE_PRICE_COVERAGE'
    if ric not in prices:return False,'NO_EXACT_PRICE_SERIES'
    x=prices.loc[first:last,[ric,'.SPX']]
    expected=sessions(first,last)
    if not x.index.equals(expected) or not np.isfinite(x.to_numpy()).all() or not x.gt(0).all().all():return False,'MISSING_LABEL_PATH_PRICE'
    return True,''

def identity_at(key,date,mapped,events):
    rows=mapped.loc[mapped.proposed_key.eq(key)&pd.to_datetime(mapped.date).le(date)]
    if len(rows):
        latest=rows.loc[rows.date.eq(rows.date.max())]
        statuses=set(latest.status);evidence=';'.join(f'{r.file}/{r.sheet}:{r.row}' for r in latest.itertuples())
        # Missing prices are not an identity failure; original strict admission is preserved separately.
        usable=all(s in ('APPROVED_DATED_KEY','UNCHANGED_OBSERVED_VENDOR_KEY','QUARANTINED_MISSING_EXACT_PRICE') for s in statuses)
        return usable,';'.join(sorted(statuses)),bool(latest.admitted.all()),evidence
    joins=events.loc[events.ric.eq(key)&events.change.eq('Joiner')&pd.to_datetime(events.date).le(date)]
    if len(joins):
        r=joins.sort_values(['date','row']).iloc[-1]
        return True,'DATED_EVENT_KEY_ONLY',False,f'{r["file"]}/{r["sheet"]}:{r["row"]}'
    return False,'NO_DATED_IDENTITY_AT_DECISION',False,''

def pooled_prices(db):
    panels={};audit={}
    for market in ('sp500','ndx'):
        panels[market],keys=normalized_prices(db,market)
        audit[market]=dict(price_keys=len(keys),invalid_keys=int((~keys.valid).sum()),price_rics=len(panels[market].columns))
    a,b=panels['sp500'],panels['ndx'];common=a.columns.intersection(b.columns)
    conflicts=a[common].notna()&b[common].notna()&~np.isclose(a[common],b[common],rtol=1e-10,atol=1e-10,equal_nan=True)
    prices=a.combine_first(b)
    for ric in common:prices.loc[conflicts.index[conflicts[ric]],ric]=np.nan
    calendar=sessions(prices.index.min(),prices.index.max());prices=prices.reindex(calendar)
    benchmark=pd.read_sql_query('SELECT * FROM benchmark',db)
    for ric in ('.SPX','.NDX'):
        z=benchmark.loc[benchmark.ric.eq(ric)&benchmark.field.eq('Price Close')].groupby('date').value.agg(['min','max'])
        z.index=pd.to_datetime(z.index);prices[ric]=z['min'].where(z['min'].eq(z['max'])).reindex(calendar)
    old=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True,float_precision='round_trip')
    old.index=old.index.as_unit('ns');prices.index=prices.index.as_unit('ns')
    pd.testing.assert_frame_equal(prices.sort_index(axis=1),old.sort_index(axis=1),check_names=False,check_freq=False,check_dtype=False,rtol=1e-12,atol=1e-12)
    audit['cross_export_conflicts']=int(conflicts.sum().sum())
    audit['benchmark_total_return_numeric']=int(benchmark.loc[benchmark.field.eq('Total Return'),'value'].notna().sum())
    return prices,audit

def check_original_price_cells(db,metadata):
    """Direct cached-cell checks in every yearly worksheet/block, without emitting values."""
    records=db.execute('SELECT file,sheet,row,block,ric,date,close FROM prices WHERE row<=21').fetchall()
    lookup={(f,s,n,b):(ric,d,v) for f,s,n,b,ric,d,v in records};count=0
    for file in (FILES['sp500_prices'],FILES['ndx_prices']):
        book=load_workbook(SOURCE/file,read_only=True,data_only=True)
        try:
            for sheet in book:
                if not sheet.title.isdigit():continue
                blocks=[int(k) for k,f in metadata[file][sheet.title]['formulas'].items() if 'TR.PriceClose' in f]
                for n,r in enumerate(sheet.iter_rows(min_row=2,max_row=21,values_only=True),2):
                    for b in blocks:
                        if clean(r[b]) is None:continue
                        expected=lookup[(file,sheet.title,n,b)]
                        assert (str(r[b]),date_value(r[b+2]),number(r[b+1]))==expected,'Original price cell/staging mismatch'
                        count+=1
        finally:book.close()
    return count

def validate(output):
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    if (out/'security_month_eligibility.csv').exists():raise ValueError('Refuse to overwrite validation outputs')
    inputs={}
    def pin(p):inputs[str(p)]=sha(p)
    source_manifest=verify_snapshot(SNAP);pin(SNAP/'manifest.json')
    metadata={}
    for file,h in source_manifest['raw_sha256'].items():
        assert sha(SOURCE/file)==h;pin(SOURCE/file);pin(SNAP/'raw'/file)
        metadata[file]=workbook_meta(SOURCE/file)
    for f in source_manifest['processed_sha256']:pin(SNAP/f)
    hist_manifest=json.loads((HIST/'manifest.json').read_text());pin(HIST/'manifest.json')
    for f,h in hist_manifest['artifacts_sha256'].items():assert sha(HIST/f)==h;pin(HIST/f)
    for p in (ROOT/'reports/workbook_inventory_20261114').rglob('*'):
        if p.is_file():pin(p)
    pin(RUN/'price_close_panel.csv.gz');pin(ROOT/'reports/phase6b/experiment_validation_gates.csv');pin(ROOT/'reports/phase6c/exact_field_requests.csv')
    dump(out/'workbook_metadata.json',metadata)
    ss,ev,sm,exceptions,slots=original_membership(metadata)
    rules=read(HIST/'reviewed_rules.csv').to_dict('records')
    collisions={(m,d,k) for (m,d,k),n in ss.groupby(['market','date','ric']).name.nunique().items() if n>1}
    mapped=pd.DataFrame([dict(r,**resolve_source(r,rules,collisions)) for r in ss.to_dict('records')])
    saved=read(HIST/'source_identity_map.csv')
    for field in ('proposed_key','status','admitted','evidence_id'):assert mapped[field].tolist()==saved[field].tolist()
    for r in mapped.loc[~mapped.status.eq('UNCHANGED_OBSERVED_VENDOR_KEY')].itertuples():
        exceptions.append(dict(market=r.market,issue=r.status,date=r.date,ric=r.ric,proposed_key=r.proposed_key,file=r.file,sheet=r.sheet,row=r.row,reason=f'Dated rule {r.evidence_id}; no price splice or permanent-ID certification'))
    changes=read(HIST/'name_change_review_inventory.csv')
    for r in changes.itertuples():
        exceptions.append(dict(market=r.market,issue='MULTIPLE_SOURCE_NAMES_REQUIRE_CONTINUITY_REVIEW',date='',ric=r.ric,reason=f'{r.distinct_names} source names; names alone do not certify legal continuity'))
    db=sqlite3.connect('file:'+str(SNAP/'staging.sqlite')+'?mode=ro',uri=True)
    try:
        prices,price_audit=pooled_prices(db)
        price_audit['direct_original_price_cells_checked']=check_original_price_cells(db,metadata)
        refs=pd.read_sql_query('SELECT * FROM reference',db)
    finally:db.close()
    actions=refs.loc[refs.kind.eq('action')].copy();actions['ex_date']=pd.to_datetime(actions.value3,errors='coerce')
    links=read(HIST/'corporate_action_links.csv');links['effective_date']=pd.to_datetime(links.effective_date,errors='coerce')
    source_fields=' '.join(f for w in metadata.values() for s in w.values() for f in s['formulas'].values())
    pair_fields_present='TR.ClosePrice' in source_fields and 'Adjusted=0' in source_fields and 'Adjusted=1' in source_fields
    complete_factor_fields='TR.CAAdjustmentFactor' in source_fields and 'TR.CAAdjustmentType' in source_fields
    # Presence alone would not pass an economic gate. A changed source needs a new evidence review.
    assert not pair_fields_present and not complete_factor_fields,'New economic fields require review, not automatic certification'
    economic_convention_verified=False
    rows=[];snapcheck=[];eventcheck=[];summaries={};representative_checks=0
    aliases=json.loads((HIST/'event_alias_proposals.json').read_text())
    for market in ('sp500','ndx'):
        local=mapped.loc[mapped.market.eq(market)].copy();events=ev.loc[ev.market.eq(market)].copy();snap=sm.loc[sm.market.eq(market)].copy()
        event_meta=next(s for n,s in metadata[FILES[market+'_membership']].items() if 'CHANGES' in n)
        cutoff=pd.Timestamp(formula_dates(event_meta['formulas']['0'])['EDate'])
        legacy,legacy_issues=reconstruct_membership(local,events,cutoff,event_aliases=[a for a in aliases if a['market']==market])
        pd.testing.assert_frame_equal(legacy,read(HIST/f'{market}_observed_membership.csv',('join','leave')),check_dtype=False)
        pd.testing.assert_frame_equal(legacy_issues,read(HIST/f'{market}_membership_issues.csv',('date',)),check_dtype=False)
        intervals,issues,windows,start=build_history(local,events,snap,cutoff)
        intervals.to_csv(out/f'{market}_observed_intervals.csv',index=False)
        for r in issues.itertuples():
            w=next(w for w in windows if w['ric']==r.ric and w['end']==r.date and w['issue']==r.issue)
            exceptions.append(dict(market=market,issue=r.issue,date=day(r.date),ric=r.ric,window_start=day(w['start']),window_end=day(w['end']),reason='Source gap; reset date is not an inferred earlier join/leave date'))
        # Snapshot evidence is validated against reconstructed known positives, never approximate index size.
        for s in snap.itertuples():
            date=pd.Timestamp(s.date);expected=set(local.loc[local.date.eq(s.date),'proposed_key'])
            state=candidate_states(intervals,local,snap,date,windows) if date>=start else {}
            actual={k for k,v in state.items() if v['observed_member']}
            if s.valid_rows:assert expected<=actual
            if s.complete:assert expected==actual
            snapcheck.append(dict(market=market,date=s.date,worksheet=s.sheet,source_valid_rows=s.valid_rows,source_null_rows=s.null_rows,source_named_null_rows=s.named_null_rows,distinct_mapped_source_keys=len(expected),observed_key_count=len(actual),missing_positive_keys=len(expected-actual),unconfirmed_additional_keys=len(actual-expected),complete_checkpoint=s.complete))
        for r in events.itertuples():
            date=pd.Timestamp(r.date);before=r.ric in active_members(intervals,date-pd.Timedelta(days=1));after=r.ric in active_members(intervals,date)
            status='BEFORE_SUPPORTED_ANCHOR' if date<start else 'RECONCILED' if ((not before and after) if r.change=='Joiner' else (before and not after)) else 'UNRESOLVED_OR_CHECKPOINT_CONFLICT'
            eventcheck.append(dict(market=market,date=r.date,ric=r.ric,change=r.change,file=r.file,sheet=r.sheet,row=r.row,before=before,after=after,status=status))
        latest=snap.loc[snap.valid_rows.gt(0)].sort_values('date').iloc[-1]
        latest_keys=set(local.loc[local.date.eq(latest.date),'proposed_key'])
        latest_active=set(candidate_states(intervals,local,snap,pd.Timestamp(latest.date),windows))
        def stratum(k):
            last_events=events.loc[events.ric.eq(k)&pd.to_datetime(events.date).gt(pd.Timestamp(latest.date))&pd.to_datetime(events.date).le(cutoff)]
            if len(last_events):
                last_change=last_events.sort_values(['date','row']).iloc[-1].change
                if last_change=='Leaver':return 'FORMER_OR_NONCURRENT_EXACT_KEY'
                if last_change=='Joiner':return 'LATEST_OBSERVED_CONSTITUENT_KEY'
            if k in latest_keys:return 'LATEST_OBSERVED_CONSTITUENT_KEY'
            if not latest.complete and k in latest_active:return 'CURRENT_STATUS_UNKNOWN_PARTIAL_SNAPSHOT'
            return 'FORMER_OR_NONCURRENT_EXACT_KEY'
        strata_by_key={k:stratum(k) for k in set(local.proposed_key)|set(events.ric)}
        identity_mapped={k:g.assign(date=pd.to_datetime(g.date)) for k,g in local.groupby('proposed_key')}
        identity_events={k:g.assign(date=pd.to_datetime(g.date)) for k,g in events.groupby('ric')}
        action_by_key={k:g for k,g in actions.groupby('ric')}
        link_by_key={k:g for k,g in links.groupby('raw_ric')}
        dates=monthly_dates(start,cutoff)
        for decision in dates:
            if decision==dates[0] or decision.month==1:print('Validating',market,day(decision),flush=True)
            states=candidate_states(intervals,local,snap,decision,windows)
            candidates=set(states);frame=feature_frame(prices,decision,benchmark='.SPX',candidates=candidates)
            trailing=prices.loc[:decision].tail(253);first,last=label_bounds(decision)
            benchmark_complete=len(trailing)==253 and np.isfinite(trailing['.SPX']).all() and trailing['.SPX'].gt(0).all()
            for ric,state in sorted(states.items()):
                identity,identity_status,strict_identity,ref=identity_at(ric,decision,identity_mapped.get(ric,local.iloc[:0]),identity_events.get(ric,events.iloc[:0]))
                present=ric in prices;history=trailing[ric] if present else pd.Series(dtype=float)
                current_price=present and np.isfinite(prices.at[decision,ric]) and prices.at[decision,ric]>0
                features=ric in frame.index and np.isfinite(frame.loc[ric,COMPACT]).all()
                path,path_reason=label_path(prices,ric,first,last)
                relevant=link_by_key.get(ric,links.iloc[:0]);relevant=relevant.loc[relevant.effective_date.ge(first)&relevant.effective_date.le(last)]
                action=action_by_key.get(ric,actions.iloc[:0])
                in_label=action.ex_date.between(first,last)
                known_transition=len(relevant)>0
                mechanical_candidate=state['observed_member'] and not state['membership_uncertain'] and identity and features
                mechanical_label=mechanical_candidate and path and not known_transition
                reasons=[]
                if not state['observed_member']:reasons.append('POSSIBLE_MEMBERSHIP_ONLY')
                if state['membership_uncertain']:reasons.append('MEMBERSHIP_TRANSITION_UNRESOLVED')
                if not identity:reasons.append('IDENTITY_QUARANTINED_OR_UNAVAILABLE')
                if not current_price:reasons.append('NO_DECISION_PRICE')
                if not features:
                    reasons.append('INCOMPLETE_253_SESSION_FEATURE_FRAME')
                    if len(trailing)<253:reasons.append('INSUFFICIENT_TRAILING_CALENDAR_SESSIONS')
                    if not present or not (np.isfinite(history)&history.gt(0)).all():reasons.append('MISSING_OR_NONPOSITIVE_TRAILING_STOCK_PRICES')
                    if not benchmark_complete:reasons.append('INCOMPLETE_BENCHMARK_FEATURE_HISTORY')
                    if present and len(history)==253 and np.isfinite(history).all() and history.gt(0).all() and benchmark_complete:reasons.append('DEGENERATE_OR_NONFINITE_FEATURE_CALCULATION')
                if not path:reasons.append(path_reason)
                if known_transition:reasons.append('KNOWN_TRANSITION_INSIDE_LABEL')
                reasons.append('ECONOMIC_ADJUSTMENT_CONVENTION_UNVERIFIED')
                rows.append(dict(market=market,decision=day(decision),ric=ric,source_slot_id='',historical_security_id=security_id(ric),
                    **state,identity_conditionally_usable=bool(identity),identity_status=identity_status,source_row_rule_admitted=strict_identity,source_evidence=ref,
                    latest_constituent_status=strata_by_key[ric],dead_ric_style='^' in ric,price_series_present=present,decision_price_available=bool(current_price),
                    trailing_price_sessions=len(history),trailing_positive_prices=int((np.isfinite(history)&history.gt(0)).sum()),benchmark_history_complete=bool(benchmark_complete),
                    **{f'{f}_available':bool(features) for f in COMPACT},all_eight_features_available=bool(features),
                    execution=day(first),label_end=day(last),label_path_complete=path,label_path_reason=path_reason,known_transition_inside_label=known_transition,
                    action_reference_rows=len(action),dated_action_rows_in_label=int(in_label.sum()),undated_action_rows=int(action.ex_date.isna().sum()),
                    mechanical_candidate=bool(mechanical_candidate),mechanical_label_eligible=bool(mechanical_label),economic_label_eligible=False,
                    membership_delivery_time_verified=False,return_convention_verified=economic_convention_verified,tradeability_verified=False,exclusion_reasons=';'.join(reasons)))
            # Independent scalar calculation at first/middle/last monthly decisions; no model execution.
            if decision in (dates[0],dates[len(dates)//2],dates[-1]) and len(frame):
                for ric in frame.index:
                    f=_features_one(prices.loc[:decision],prices.loc[:decision,'.SPX'],ric)
                    np.testing.assert_allclose(frame.loc[ric,COMPACT],[f[k] for k in COMPACT],rtol=1e-12,atol=1e-12)
                    representative_checks+=1
                future=prices.copy();future.loc[future.index>decision]=np.nan
                pd.testing.assert_frame_equal(frame,feature_frame(future,decision,benchmark='.SPX',candidates=candidates))
            for slot in (s for s in slots if s['market']==market and pd.Timestamp(s['date'])==decision):
                rows.append(dict(market=market,decision=day(decision),ric='',source_slot_id=f'{slot["file"]}/{slot["sheet"]}:{slot["row"]}',source_name=slot['name'],historical_security_id='',observed_member=False,membership_uncertain=True,
                    membership_evidence='UNRESOLVED_NAMED_SOURCE_SLOT_NONADDITIVE',identity_conditionally_usable=False,identity_status='NULL_RIC_NO_MAPPING',source_evidence=f'{slot["file"]}/{slot["sheet"]}:{slot["row"]}',
                    latest_constituent_status='CURRENT_STATUS_UNKNOWN_PARTIAL_SNAPSHOT',mechanical_candidate=False,mechanical_label_eligible=False,economic_label_eligible=False,
                    exclusion_reasons='NULL_RIC_SOURCE_SLOT;NOT_AN_ADDITIONAL_CONFIRMED_SECURITY;ECONOMIC_ADJUSTMENT_CONVENTION_UNVERIFIED'))
        summaries[market]=dict(anchor=day(start),first_decision=day(dates.min()),last_decision=day(dates.max()),source_cutoff=day(cutoff),months=len(dates),complete_snapshots=int(snap.complete.sum()),event_rows=len(events),membership_issues=len(issues),windows=len(windows))
    q=pd.DataFrame(rows)
    assert not q.loc[q.ric.ne('')].duplicated(['market','decision','ric']).any()
    q.to_csv(out/'security_month_eligibility.csv',index=False)
    pd.DataFrame(exceptions).fillna('').to_csv(out/'membership_exceptions.csv',index=False)
    pd.DataFrame(snapcheck).to_csv(out/'snapshot_reconciliation.csv',index=False)
    pd.DataFrame(eventcheck).to_csv(out/'event_reconciliation.csv',index=False)
    monthly=[]
    for (market,date),g in q.groupby(['market','decision']):
        keyed=g.loc[g.ric.ne('')];observed=keyed.loc[keyed.observed_member]
        counts=dict(market=market,decision=date,observed_keys=len(observed),possible_additional_keys=int((~keyed.observed_member).sum()),unresolved_named_slots_nonadditive=int(g.ric.eq('').sum()),
            observed_membership_not_flagged=int((~observed.membership_uncertain).sum()),identity_conditionally_usable=int(observed.identity_conditionally_usable.sum()),
            decision_price_available=int(observed.decision_price_available.sum()),all_eight_features_available=int(observed.all_eight_features_available.sum()),
            mechanical_candidates=int(keyed.mechanical_candidate.sum()),label_paths_complete=int(observed.label_path_complete.sum()),mechanical_labels_eligible=int(keyed.mechanical_label_eligible.sum()),economic_labels_eligible=int(g.economic_label_eligible.sum()),
            minimum15_mechanical_candidates=int(keyed.mechanical_candidate.sum())>=15,complete_membership_certified=False)
        monthly.append(counts)
    monthly=pd.DataFrame(monthly);monthly.to_csv(out/'monthly_coverage.csv',index=False)
    observed=q.loc[q.ric.ne('')&q.observed_member].copy();observed['year']=observed.decision.str[:4]
    strata=observed.groupby(['market','year','latest_constituent_status']).agg(security_months=('ric','size'),features_available=('all_eight_features_available','sum'),mechanical_candidates=('mechanical_candidate','sum'),label_paths_complete=('label_path_complete','sum')).reset_index()
    strata.to_csv(out/'former_current_coverage.csv',index=False)
    strata_monthly=observed.groupby(['market','decision','latest_constituent_status']).agg(security_months=('ric','size'),features_available=('all_eight_features_available','sum'),mechanical_candidates=('mechanical_candidate','sum'),label_paths_complete=('label_path_complete','sum')).reset_index()
    strata_monthly.to_csv(out/'former_current_monthly_coverage.csv',index=False)
    frozen=[]
    for market in ('sp500','ndx'):
        for family in ('elastic','lambdamart'):
            p=RUN/market/family/'predictions.csv';pin(p);pred=read(p)
            for (date,model),g in pred.groupby(['decision','model']):
                current=q.loc[q.market.eq(market)&q.decision.eq(date)&q.mechanical_candidate]
                old=set(g.ticker);new=set(current.ric)
                frozen.append(dict(market=market,family=family,model=model,decision=date,saved_candidates=len(old),current_conditional_candidates=len(new),same_candidate_population=old==new,saved_only=len(old-new),current_only=len(new-old),economic_label_gate=False,comparison_enabled=False,reason='Unverified economic labels; candidate changes separately counted'))
    frozen=pd.DataFrame(frozen);frozen.to_csv(out/'frozen_comparison_prerequisites.csv',index=False)
    gate=ranking_gate(dict(identity_verified=False,membership_verified=False,features_available=True,label_convention_verified=economic_convention_verified,label_quotes_verified=False,same_claim_verified=False,chronology_verified=True,label_start='2026-08-03',label_end='2026-09-01'))
    assert 'label_convention_verified' in gate
    assert all(sha(p)==h for p,h in inputs.items()),'Source changed during validation'
    result=dict(mechanical_status='PASS',economic_ranking_status='BLOCKED',scope='EXPLORATORY_HISTORICAL_INDEX;NOT_IR_FIXED_SURVIVOR',markets=summaries,
        source_snapshot_rows=len(ss),source_event_rows=len(ev),all_security_month_rows=len(q),observed_security_months=len(observed),
        conditional_feature_rows=int(observed.all_eight_features_available.sum()),conditional_candidate_rows=int(q.mechanical_candidate.sum()),
        mechanical_label_rows=int(q.mechanical_label_eligible.sum()),economic_label_rows=int(q.economic_label_eligible.sum()),
        representative_scalar_feature_rows=representative_checks,price_audit=price_audit,ranking_gate_failures=gate,protected_inputs_sha256=inputs,
        model_fits=0,new_predictions=0,new_backtests=0,downloads=0)
    dump(out/'verification.json',result)
    write_verdict(out,q,monthly,strata,frozen,result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('protected_inputs_sha256','price_audit')},default=str))
    return result

def write_verdict(out,q,monthly,strata,frozen,result):
    lines=['# Historical membership and ML coverage verdict','','**Numerical coverage validation completed. Economically certified ranking comparisons remain BLOCKED.**',
        '', 'This is the exploratory changing-index LSEG population, not the approved fixed-survivor/SPY IR population. No training, predictions, backtests, downloads or source edits were performed.','',
        '## Source-supported periods','', '| Market | Source anchor | Monthly decisions | Months | Change-query cutoff |','|---|---|---|---:|---|']
    for m,s in result['markets'].items():lines.append(f'|{m}|{s["anchor"]}|{s["first_decision"]} through {s["last_decision"]}|{s["months"]}|{s["source_cutoff"]}|')
    lines+=['','S&P starts at its2015-12-31 snapshot; the2015 prices are feature history, not a full2015 membership history. Nasdaq has no usable2015 snapshot; its2016-12-31 anchor is after the2016-12-30 trading month end, so its first supported monthly decision is January2017. No October2026 month-end decision is invented. Prices end2026-10-06; the last monthly label needs later prices and remains unavailable.','',
        'Complete checkpoints reconcile to exact mapped source rows. Between them, reconstruction is conditional on source event completeness. Known contradiction windows are flagged; undiscovered gaps and provider announcement/delivery timing remain unknown. No entire monthly population is certified complete. A snapshot reset is not an inferred historical transition date.','',
        '## Coverage of observed reconstructed candidates','', '| Market | Observed key-months | Eight features | Conditional candidates | Mechanically eligible labels | Economic labels | Months with >=15 conditional candidates |','|---|---:|---:|---:|---:|---:|---:|']
    for m,g in q.loc[q.ric.ne('')&q.observed_member].groupby('market'):
        n=len(g);f=int(g.all_eight_features_available.sum());mm=monthly.loc[monthly.market.eq(m)]
        lines.append(f'|{m}|{n}|{f} ({f/n:.2%})|{int(g.mechanical_candidate.sum())}|{int(g.mechanical_label_eligible.sum())}|{int(g.economic_label_eligible.sum())}|{int(mm.minimum15_mechanical_candidates.sum())}/{len(mm)}|')
    lines+=['', 'The denominator is membership-driven, never selected by prices or returns. Possible extra members are separate uncertainty rows; NULL named source slots are non-additive and are not fabricated securities. Conditional candidates require observed membership not in a known uncertainty window, an acceptable dated vendor-key scope and all eight production features; they are not economically verified recommendations. The15-candidate diagnostic is the existing Phase6C comparison floor, not proof of full-universe coverage.','',
        '## Former and current exact-key coverage','', '| Market | Retrospective stratum | Key-months | Feature coverage | Label price-path coverage |','|---|---|---:|---:|---:|']
    for (m,s),g in q.loc[q.ric.ne('')&q.observed_member].groupby(['market','latest_constituent_status']):lines.append(f'|{m}|{s}|{len(g)}|{g.all_eight_features_available.mean():.2%}|{g.label_path_complete.mean():.2%}|')
    for m,g in q.loc[q.ric.ne('')&q.observed_member].groupby('market'):
        comparable=g.loc[g.latest_constituent_status.isin(['LATEST_OBSERVED_CONSTITUENT_KEY','FORMER_OR_NONCURRENT_EXACT_KEY'])]
        bymonth=comparable.groupby(['decision','latest_constituent_status']).all_eight_features_available.mean().unstack().dropna()
        if len(bymonth):
            difference=bymonth['FORMER_OR_NONCURRENT_EXACT_KEY']-bymonth['LATEST_OBSERVED_CONSTITUENT_KEY']
            lines.append(f'\n{m}: former/noncurrent exact-key feature coverage is lower in {int(difference.lt(0).sum())}/{len(difference)} comparable months; mean within-month difference {difference.mean():+.2%} and median {difference.median():+.2%}. This is a descriptive availability imbalance, not a performance or causal estimate.')
    lines+=['', 'These strata concern exact vendor keys at the source cutoff, not whether a company is alive. Exchange aliases, renamed issuers and multiple classes can cross strata. Current status of unconfirmed keys at a partial checkpoint is UNKNOWN. Dead-style suffixes are a separate column. The comparison is retrospective descriptive coverage; it is not used to choose candidates. Year/month counts are available for checking calendar composition. Lower former-key coverage demonstrates data-availability imbalance, not a causal estimate of its performance effect. Survivorship and selection bias are reduced by enumeration but not eliminated by deleting missing rows.','',
        '## Membership and identity exceptions','',
        'The five named NULL Nasdaq rows are retained as unresolved source slots, each with its company name and original worksheet row in membership_exceptions.csv and security_month_eligibility.csv. The partial2026-09-30 snapshot contributes its known positives but does not remove absent keys from reconstruction. Their name-to-RIC correspondence is not guessed. Empty2015, unmatched leavers, snapshot-only transitions, source collisions and quarantined predecessor/share-class rules remain in the exception/evidence files. Existing quarantined LUMN exchange continuity is not silently activated.','',
        'Raw names/RICs are not permanent instrument IDs. Identity flags distinguish approved dated rules, ordinary dated snapshot/event keys and explicit quarantine. source_row_rule_admitted refers only to the reviewed rule on that source row; it is not global or historical-cohort admission. A rule blocked solely by missing prices is reported separately from the price flag; old experiment admission is unchanged. Corporate-action count columns count source reference rows, possibly duplicated across exports, not certified distinct economic events. No price splice or same-issuer/share-class inference is made.','',
        '## Labels, frozen comparisons and external evidence','',
        f'{result["mechanical_label_rows"]} conditional labels have a complete positive stock/SPX daily path, known next-execution-close endpoints and no known registered transition inside the label. **{result["economic_label_rows"]} labels are certified economically interpretable under the available full source evidence.** This does not prove all price changes are wrong; it means supplied PriceClose conventions, complete adjustment factors, quote currency/legal share units and same-claim outcomes are not certified. Source prices are not labelled total returns. No sample target return was manufactured.',
        '',f'Frozen comparison audit: {len(frozen)} saved model-month groups, {int(frozen.same_candidate_population.sum())} with identical conditional candidate populations; {int(frozen.comparison_enabled.sum())} enabled economic comparisons. Candidate differences are listed separately from the economic block. Existing models are not refit. A matching population alone does not certify their training or evaluation labels.',
        '', 'Still required: targeted dated membership/identity evidence for the listed exceptions; exact missing historical quote keys and interior gaps where needed; same-vintage adjusted/unadjusted price pairs and complete applicable action-factor/currency metadata; defensible legal-share and exit outcomes where labels/portfolios cross those events. Existing benchmark price levels and many former-security histories already exist—do not request everything again. WBA rights and financial-issuer gates are separate from an earlier otherwise-valid price-only label.','',
        '**Single most useful next action:** obtain and validate the already specified bounded11-security LSEG price-unit/factor evidence through the existing Phase6C validator. It is the common economic-label blocker; further algorithm searches cannot resolve it. Full-index membership ambiguities must still be resolved before claiming full-universe confirmation.','',
        '## Interpretation and reproduction','',
        'All eight availability flags mean the unchanged feature_frame actually emitted a finite value; its253-positive-session complete-case gate is preserved. Individual shorter horizons do not override it. Label availability is checked independently of feature availability, using every daily session and exact execution-close endpoints. Future missing outcomes never remove an observed member from the coverage table. Permanent IDs, tradeability and decision-time delivery are not certified by this audit.',
        '', 'Source hashes/field metadata, raw/staging lineage, scalar feature checks and actual command receipts are separate evidence. Read verification.json, snapshot_reconciliation.csv, event_reconciliation.csv, membership_exceptions.csv and frozen_comparison_prerequisites.csv. security_month_eligibility.csv contains reasons and source-row references; former_current_coverage.csv provides yearly strata. The source workbooks remain local; no licensed workbook was attached to a remote review context.',
        '', 'Run from repository root using the existing task runner and a new output directory:', '', '```sh', '.venv/bin/python -B tools/run_review_task.py .codex/tasks/historical-coverage-001.json reports/historical_coverage/reproduction-unique', '```', '', 'The receipt records exact commands, statuses, code diff and hashes. Passing tests establish mechanics, not economic conventions or academic scope approval. Independent review is recorded separately.']
    (out/'VALIDATION_VERDICT.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args();validate(a.output)
