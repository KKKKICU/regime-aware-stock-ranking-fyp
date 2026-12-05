"""Versioned Phase6 data reconciliation; no model fitting or portfolio execution."""
from __future__ import annotations
from pathlib import Path
import argparse, hashlib, json, sqlite3, tempfile
import numpy as np
import pandas as pd
from .historical_identity import (SCHEMA, source_id, security_id, resolve_source,
    reconcile_registration, reconstruct_membership, select_cohort, issuer_at, label_within_security)
from .lambdamart_paths import sha, write
from .phase2 import inputs, SP, ND, ND_PANEL
from .financial_data import filings
from .financial_features import asof, observations, FEATURES

OUT = Path('reports/phase6')
SNAP = Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2')
RUN = Path('artifacts/lseg_runs/20261008T045750866811Z')
SOURCE = Path('data/reliability_followup/20261112T072634Z')
OLD = Path('data/financial_information/20261112T045125Z')
PARENT = Path('artifacts/interpretation/20261113T061714063477Z')


def save(q, path):
    q.to_csv(path, index=False, **({'compression': {'method': 'gzip', 'mtime': 0}} if str(path).endswith('.gz') else {}))


def provenance():
    paths = [SNAP/'membership_snapshots.csv', SNAP/'membership_events.csv', SNAP/'staging.sqlite', SNAP/'manifest.json',
             RUN/'price_close_panel.csv.gz', SP/'monthly_feature_panel.csv.gz', SP/'matched_base_schedule.json', ND_PANEL, ND/'matched_base_schedule.json',
             SOURCE/'registered_sample.csv', SOURCE/'dated_identity_decisions.csv', SOURCE/'annual_observations.csv.gz', SOURCE/'coverage_gate.json',
             OLD/'sp500_panel.csv.gz', OLD/'ndx_panel.csv.gz', SOURCE/'sp500_panel.csv.gz', SOURCE/'ndx_panel.csv.gz',
             Path('lab/historical_identity.py'), Path(__file__), OUT/'reconciliation_policy.json', OUT/'PLAN.md',
             Path('data/processed/security_exit_terms.json'), SOURCE/'raw/CIK0000053669_facts.json', Path('lab/financial_features.py'), Path('lab/financial_data.py'), Path('lab/phase2.py')]
    for m in ('sp500','ndx'):
        paths += [RUN/m/'membership_reconciliation.json', RUN/m/'observed_membership_intervals.csv']
    paths += [p for p in (OUT/'evidence').rglob('*') if p.is_file()]
    ident = pd.read_csv(SOURCE/'dated_identity_decisions.csv')
    paths += [Path(p) for p in ident.document_path.dropna().unique()]
    # Submissions and historical filing partitions actually supply accession metadata.
    paths += list((SOURCE/'raw').glob('*submissions*.json'))
    result = {str(p): sha(p) for p in sorted(set(paths))}
    return result


def make_source_map(ss, ev, refs, prices):
    policy = json.loads((OUT/'reconciliation_policy.json').read_text()); rules=[]; aliases=[]
    for market in ('sp500','ndx'):
        evidence = json.loads((RUN/market/'membership_reconciliation.json').read_text())
        for r in evidence['corrections']:
            if r['type'] not in ('predecessor_name_reconciliation', 'duplicate_company_snapshot'):
                raise ValueError('Unreviewed correction type')
            review = dict(policy['reviews'][r['new']])
            rows = ss.loc[ss.market.eq(market) & ss.date.eq(r['date']) & ss.ric.eq(r['old'])]
            if r.get('name'):
                rows = rows.loc[rows.name.eq(r['name'])]
            if len(rows) != 1:
                raise ValueError('Correction does not identify exactly one source row')
            row = rows.iloc[0]
            if r['type'] == 'predecessor_name_reconciliation':
                if not ((ev.market == market) & (ev.ric == r['new'])).any():
                    review['status'] = 'QUARANTINED_MISSING_EVENT_EVIDENCE'
                if r['new'] not in prices:
                    review['status'] = 'QUARANTINED_MISSING_EXACT_PRICE'
                    review['reason'] += ' Exact historical key absent from reconciled price panel; no successor column substituted.'
                if r['new'] != 'JCI.N^I16' and not ((refs.kind=='identity') & (refs.ric==r['new'])).any():
                    raise ValueError('Reviewed key lacks reference corroboration')
            rules.append(dict(market=market, raw_ric=r['old'], snapshot_date=r['date'], snapshot_name=row['name'],
                              proposed_key=r['new'], **review, inherited_basis=r['basis']))
        for r in evidence['updates']:
            if r['type']=='exchange_alias_leave':
                aliases.append(dict(market=market,date=r['date'],event_ric=r['event_ric'],target_ric=r['ric'],
                                    status='QUARANTINED_EXCHANGE_CONTINUITY',evidence_id='LUMN_DATED_EVENT_ALIAS'))
    collision_index=ss.groupby(['market','date','ric']).name.nunique();collisions=set(collision_index.loc[collision_index>1].index)
    result=[]
    for r in ss.to_dict('records'):
        v=resolve_source(r,rules,collisions)
        result.append(dict(r,source_record_id=source_id(r),historical_security_id=security_id(v['proposed_key']),**v))
    return pd.DataFrame(result),pd.DataFrame(rules),aliases


def verify_document(r):
    if pd.isna(r.get('document_path')) or not Path(r['document_path']).is_file():
        return False
    if sha(r['document_path'])!=r['document_sha256']:
        raise ValueError('SEC document hash mismatch')
    h=filings(SOURCE,int(r['cik']));match=h.loc[h.accessionNumber.eq(r['accession'])]
    if len(match)!=1 or match.iloc[0].filingDate!=r['index_date']:
        return False
    if pd.Timestamp(match.iloc[0].acceptanceDateTime)!=pd.Timestamp(r['filing_acceptance']):
        return False
    return True


def associations(reg, ident):
    rows=[]
    for r in reg.to_dict('records'):
        z=ident.loc[ident.market.eq(r['market']) & ident.ric.eq(r['ric'])]
        if len(z)!=1:
            raise ValueError('Missing/conflicting inherited issuer decision')
        old=z.iloc[0].to_dict();doc=verify_document(old) if pd.notna(old.get('cik')) else False
        approved=bool(old['feature_join_approved']) and bool(r['admitted']) and doc
        status='INHERITED_DATED_ASSOCIATION_CONDITIONAL' if approved else 'UNRESOLVED_NO_FINANCIAL_JOIN'
        until='' if pd.isna(old.get('valid_to')) else old['valid_to']
        # A newly scoped *old* JCI join uses the dated old-JCI filing, never acquirer facts.
        if r['proposed_key']=='JCI.N^I16' and r['admitted'] and doc and int(old['cik'])==53669:
            approved=True;until='2016-09-06';status='BOUNDED_OLD_JCI_ISSUER_ONLY'
        available=max(pd.Timestamp(old['index_date']),pd.Timestamp(old['filing_acceptance']).tz_localize(None).normalize()).strftime('%Y-%m-%d') if doc else r['date']
        rows.append(dict(market=r['market'],source_record_id=r['source_record_id'],raw_ric=r['ric'],historical_key=r['proposed_key'],
            historical_security_id=r['historical_security_id'],cik=old.get('cik'),issuer_id=('sec-cik:'+str(int(old['cik']))) if pd.notna(old.get('cik')) else '',
            approved=approved,status=status,valid_from=max(pd.Timestamp(r['date']),pd.Timestamp(old['valid_from'])).strftime('%Y-%m-%d'),valid_to=until,
            evidence_available=available,document_verified=doc,document_path=old.get('document_path'),document_sha256=old.get('document_sha256'),
            document_url=old.get('document_url'),accession=old.get('accession'),security_evidence=old.get('security_evidence'),
            inherited_review=old.get('identity_review'),approval_limit='Issuer ratios only; not permanent IDs, price continuity or realtime mapping'))
    return pd.DataFrame(rows)


def generate(root, source_hashes):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    ss=pd.read_csv(SNAP/'membership_snapshots.csv');ev=pd.read_csv(SNAP/'membership_events.csv')
    with sqlite3.connect(f'file:{SNAP/"staging.sqlite"}?mode=ro',uri=True) as c:
        refs=pd.read_sql_query('select * from reference',c)
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True,float_precision='round_trip')
    source_map,rules,aliases=make_source_map(ss,ev,refs,prices.columns)
    save(source_map,root/'source_identity_map.csv');save(rules,root/'reviewed_rules.csv');write(root/'event_alias_proposals.json',aliases)
    # Reference fields are descriptive, not effective-dated identity facts or model inputs.
    keys=set(rules.proposed_key)|set(rules.raw_ric)|{a['event_ric'] for a in aliases}|{a['target_ric'] for a in aliases}
    save(refs.loc[refs.ric.isin(keys)],root/'reference_and_action_evidence.csv')
    groups=refs.loc[refs.kind.eq('identity')].groupby('ric').agg(reference_names=('value1',lambda x:';'.join(sorted(set(x.dropna())))),reference_tickers=('value2',lambda x:';'.join(sorted(set(x.dropna())))))
    names=source_map.groupby('proposed_key').name.agg(lambda x:';'.join(sorted(set(x)))).rename('observed_names')
    registry=pd.DataFrame({'historical_key':sorted(set(source_map.proposed_key)|set(ev.ric))});registry['historical_security_id']=registry.historical_key.map(security_id)
    registry=registry.join(groups,on='historical_key').join(names,on='historical_key')
    registry['share_class']=registry.observed_names.fillna('').map(lambda x:'TRACKING_CLASS_C' if 'LILAC CL C' in x else 'EXPLICIT_SOURCE_CLASS_TEXT_ONLY;NOT_NORMALISED')
    registry['continuity_permission']='NONE';registry['identity_scope']='OBSERVED_VENDOR_KEY_ONLY';save(registry,root/'security_registry.csv')
    sample=pd.read_csv(SOURCE/'registered_sample.csv');reg=reconcile_registration(sample,source_map)
    blocked_source_keys=set(source_map.loc[~source_map.admitted,'proposed_key'])|{a['target_ric'] for a in aliases}
    blocked=reg.proposed_key.isin(blocked_source_keys)
    reg.loc[blocked,'admitted']=False
    reg.loc[blocked & reg.status.eq('UNCHANGED_OBSERVED_VENDOR_KEY'),'status']='QUARANTINED_GLOBAL_KEY_SCOPE'
    save(reg,root/'cohort_old_to_new.csv');ident=pd.read_csv(SOURCE/'dated_identity_decisions.csv');assoc=associations(reg,ident);save(assoc,root/'issuer_associations.csv')
    facts=pd.read_csv(SOURCE/'annual_observations.csv.gz',parse_dates=['available','end'],float_precision='round_trip')
    jci,jci_issues=observations(SOURCE,53669)
    save(jci,root/'bounded_old_jci_annual_observations.csv.gz');write(root/'bounded_old_jci_fact_issues.json',jci_issues)
    if len(jci):facts=pd.concat([facts,jci],ignore_index=True)
    factcache={};coverage=[];cohort_stats=[];secproof=[];panels={};intervals={}
    discontinuities={'JCI.N^I16':['2016-09-06'],'LILA.OQ^A18':['2018-01-02'],'LILAK.OQ^A18':['2018-01-02']}
    blocked_source_keys=set(source_map.loc[~source_map.admitted,'proposed_key'])|{a['target_ric'] for a in aliases}
    for market in ('sp500','ndx'):
        local=source_map.loc[source_map.market.eq(market)];member,issues=reconstruct_membership(local,ev.loc[ev.market.eq(market)],'2026-10-01',[r for r in aliases if r['market']==market]);intervals[market]=member
        save(member,root/f'{market}_observed_membership.csv');save(issues,root/f'{market}_membership_issues.csv')
        safe=member.loc[~member.ric.isin(blocked_source_keys)].copy();save(safe,root/f'{market}_admitted_membership.csv')
        original,base,_=inputs(market);marketreg=reg.loc[reg.market.eq(market)]
        for scope in ('original','combined'):
            selected=marketreg.loc[marketreg.cohort.eq('original')] if scope=='original' else marketreg
            for mode in ('raw','proposed','admitted'):
                # Global unresolved collision/alias keys are excluded from the strict view.
                subset=selected.copy()
                if mode=='admitted':subset.loc[subset.proposed_key.isin(blocked_source_keys),'admitted']=False
                q=select_cohort(original,subset,member if mode!='admitted' else safe,mode)
                save(q,root/f'{market}_{scope}_{mode}_price_panel.csv.gz')
                for day,g in q.groupby('decision'):
                    coverage.append(dict(market=market,scope=scope,layer=mode,decision=day,candidates=len(g),known_targets=int(g.target.notna().sum()),extension_candidates=int(g.ticker.isin(set(marketreg.loc[marketreg.cohort.eq('extension'),'ric' if mode=='raw' else 'proposed_key'])).sum())))
                cohort_stats.append(dict(market=market,scope=scope,layer=mode,registered_source_rows=len(selected),admitted_source_rows=int(subset.admitted.sum()),feature_rows=len(q),distinct_feature_keys=q.ticker.nunique(),recent_feature_rows=int(q.decision.between('2023-10-31','2026-08-31').sum())))
                if scope=='combined' and mode=='admitted':panels[market]=q
        q=panels[market];values=[]
        lookup=assoc.loc[assoc.market.eq(market)].set_index('historical_key')
        for r in q.itertuples():
            a=lookup.loc[r.ticker].to_dict();cik=issuer_at(a,r.decision);v={f:np.nan for f in FEATURES};proof={}
            if cik is not None:
                # The cached facts are issuer facts, but no unapproved security can request them.
                currency='CNY' if r.ticker in ('JD.OQ','BIDU.OQ') else 'USD';key=(cik,currency)
                if key not in factcache:
                    factcache[key]=facts.loc[facts.cik.eq(cik)&facts.currency.eq(currency)].drop_duplicates(['accn','field','namespace','tag','currency','end','start','value'])
                if len(factcache[key]):v,proof=asof(factcache[key],r.decision)
            values.append(dict(decision=r.decision,ticker=r.ticker,**v,issuer_join_approved=cik is not None,label_security_continuity=label_within_security(r.decision,r.label_end,discontinuities.get(r.ticker,[]))))
            secproof.append(dict(market=market,decision=r.decision,historical_key=r.ticker,cik=cik,**proof))
        financial=q.merge(pd.DataFrame(values),on=['decision','ticker'],validate='one_to_one');save(financial,root/f'{market}_combined_admitted_financial_panel.csv.gz')
        panels[market]=financial
    save(pd.DataFrame(coverage),root/'monthly_coverage.csv');save(pd.DataFrame(cohort_stats),root/'cohort_summary.csv');save(pd.DataFrame(secproof),root/'financial_join_evidence.csv.gz')
    # All unresolved associations retained, including absent price/feature rows.
    unresolved=reg.loc[~reg.admitted].assign(issue_type='SECURITY_ROUTING_QUARANTINE')
    save(unresolved,root/'quarantined_source_intentions.csv');save(assoc.loc[~assoc.approved],root/'unresolved_issuer_associations.csv')
    gates=[]
    for market in ('sp500','ndx'):
        panel=panels[market];extension=set(reg.loc[reg.market.eq(market)&reg.cohort.eq('extension'),'proposed_key']);new=panel.loc[panel.ticker.isin(extension)];recent=new.loc[new.decision.between('2023-10-31','2026-08-31')]
        # Reindex every required month so no empty month can disappear and raise the minimum.
        base=inputs(market)[1];dates=[r['decision'] for r in base[:-1]];count=recent.groupby('decision').size().reindex(dates,fill_value=0)
        oldgate=next(x for x in json.loads((SOURCE/'coverage_gate.json').read_text()) if x['market']==market)
        gates.append(dict(market=market,previous_gate=oldgate['status'],previous_minimum_new=oldgate['minimum_new_candidates'],new_minimum_new=int(count.min()),required_minimum_new=8,
            source_membership_status='CONDITIONAL_OBSERVED_HISTORY',identity_status='PARTIAL_DATED_KEY_RECONCILIATION',return_unit_status='NOT_CERTIFIED',accounting_status='WBA_RIGHT_AND_ACTION_UNIT_LIMITATIONS_REMAIN',
            new_ml_permission=False,reason='No new cohort enlargement; identity scope and accounting/source gates do not establish a complete matched financial comparison.'))
    write(root/'gates.json',gates)
    # Candidate selection is independent of future returns, and does not admit/fetch new issuers.
    # Raw-reference actions and prior event register are evidence, never new enabled conversions.
    save(refs.loc[refs.kind.eq('action')],root/'vendor_action_inventory.csv')
    canonical=json.loads(Path('data/processed/security_exit_terms.json').read_text())
    actionrows=[]
    for a in canonical:
        actionrows.append(dict(raw_ric=a['ric'],historical_security_id=security_id(a['ric']),successor=a.get('successor',''),
            successor_security_id=security_id(a['successor']) if a.get('successor') else '',effective_date=a.get('effective_date',''),
            prior_event_enabled=a.get('enabled',False),source=a.get('source',''),unit_basis=a.get('unit_basis',''),
            new_identity_continuity_permission=False,new_accounting_permission=False))
    save(pd.DataFrame(actionrows),root/'corporate_action_links.csv')
    relationship=[]
    for r in source_map.to_dict('records'):
        day=pd.Timestamp(r['date']);future=source_map.loc[source_map.market.eq(r['market'])&source_map.ric.eq(r['ric'])&(source_map.date>r['date']),'date']
        until=pd.Timestamp(future.min()) if len(future) else pd.NaT
        episode=intervals[r['market']].loc[lambda x:x.ric.eq(r['proposed_key'])&x['join'].le(day)&(x.leave.isna()|x.leave.gt(day))]
        if len(episode)!=1:raise ValueError('Snapshot key not in exactly one dated episode')
        stop=episode.iloc[0].leave
        if pd.notna(stop) and (pd.isna(until) or stop<until):until=stop
        relationship.append(dict(source_record_id=r['source_record_id'],market=r['market'],raw_ric=r['ric'],source_name=r['name'],historical_key=r['proposed_key'],
            historical_security_id=r['historical_security_id'],valid_from=day,valid_to=until,source_observation_date=r['date'],
            admitted=bool(r['admitted']) and r['proposed_key'] not in blocked_source_keys,evidence_id=r['evidence_id'],status=r['status'],
            availability_scope='Retrospective source/entity reconciliation;not announcement-time provider delivery evidence'))
    save(pd.DataFrame(relationship),root/'dated_security_relationships.csv')
    first=ss.groupby('market').date.min().to_dict();candidate=[]
    for market,member in intervals.items():
        earliest=member.groupby('ric')['join'].min()
        current=set(reg.loc[reg.market.eq(market),'proposed_key'])
        for key,day in earliest.items():
            if key in current:continue
            h=hashlib.sha256(f'phase6-entry-feasibility-v1|{market}|{key}'.encode()).hexdigest()
            candidate.append(dict(market=market,historical_key=key,first_observed_join=day,cohort='LATER_OBSERVED_ENTRY' if day>pd.Timestamp(first[market]) else 'INITIAL_UNREGISTERED',dead_ric='^' in key,selection_hash=h,issuer_mapping_status='NOT_REVIEWED_NOT_ADMITTED',selected_for_data_collection=False))
    candidates=pd.DataFrame(candidate).sort_values(['market','cohort','selection_hash']);save(candidates,root/'coverage_feasibility_inventory.csv')
    sourceissues=source_map.loc[source_map.status.ne('UNCHANGED_OBSERVED_VENDOR_KEY')];save(sourceissues,root/'source_scope_issues.csv')
    # Name changes and same-name/multi-RIC records are review leads, never automatic aliases.
    rename=ss.groupby(['market','ric']).agg(names=('name',lambda x:';'.join(sorted(set(x)))),distinct_names=('name','nunique'));save(rename.loc[rename.distinct_names.gt(1)].reset_index(),root/'name_change_review_inventory.csv')
    dup=ss.loc[ss.duplicated(['market','date','name'],keep=False)].sort_values(['market','date','name','ric']);save(dup,root/'same_name_source_duplicates.csv')
    write(root/'source_hashes.json',source_hashes)
    manifest=dict(schema=SCHEMA,dataset_id=root.name,parent='c33c34c',status='VALIDATED_CONDITIONAL_IDENTITY_DATA_NOT_MODEL_READY',source_hashes_sha256=sha(root/'source_hashes.json'),new_model_fits=0,new_backtests=0,
        scope='Raw cohort retained; admitted/proposed views explicitly separate; source history not certified complete; no automatic economic continuity or total return.',
        artifacts_sha256={str(p.relative_to(root)):sha(p) for p in sorted(root.iterdir()) if p.is_file()})
    write(root/'manifest.json',manifest)
    return manifest


def run(rebuild=False):
    sources=provenance();version=hashlib.sha256(json.dumps(sources,sort_keys=True).encode()).hexdigest()[:20];root=Path('data/historical_security/v1')/version
    if not root.exists():generate(root,sources)
    elif json.loads((root/'source_hashes.json').read_text())!=sources:raise ValueError('Version collision')
    if rebuild:
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t)/version;generate(dest,sources)
            expected={p.name:sha(p) for p in root.iterdir() if p.is_file()};actual={p.name:sha(p) for p in dest.iterdir() if p.is_file()}
            if expected!=actual:raise AssertionError('Processed rebuild not byte-exact')
            write(OUT/'rebuild_verification.json',dict(dataset=str(root),byte_exact_files=len(expected),model_fits=0))
    write(OUT/'latest.json',dict(dataset=str(root),schema=SCHEMA,parent='c33c34c'))
    print(root,flush=True)
    return root

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--verify-rebuild',action='store_true');args=p.parse_args();run(args.verify_rebuild)
