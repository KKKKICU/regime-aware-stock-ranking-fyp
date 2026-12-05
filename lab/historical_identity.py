"""Dated, evidence-scoped security identities. No issuer/ticker/price inference.

A local historical_security_id is a research key, never a vendor permanent ID.
Proposed mappings are retained for audit; strict admission rejects ambiguity.
"""
from __future__ import annotations
import hashlib
import pandas as pd

SCHEMA = 'historical-security-v1'


def source_id(row):
    fields = ('market', 'file', 'sheet', 'row', 'date', 'ric', 'name')
    raw = '|'.join(str(row[k]) for k in fields)
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def security_id(key):
    return 'hs1:' + hashlib.sha256(('vendor-key-scope|' + str(key)).encode()).hexdigest()[:20]


def resolve_source(row, rules, collisions=()):
    """Exact dated/name-qualified rule only; never strip a dead or exchange suffix."""
    day = str(pd.Timestamp(row['date']).date())
    hits = [r for r in rules if (r['market'], r['raw_ric'], r['snapshot_date'], r['snapshot_name']) ==
            (row['market'], row['ric'], day, row['name'])]
    if len(hits) > 1:
        raise ValueError('Duplicate/conflicting source resolution rules')
    if hits:
        r = hits[0]
        return dict(proposed_key=r['proposed_key'], status=r['status'], evidence_id=r['evidence_id'],
                    admitted=r['status'] == 'APPROVED_DATED_KEY')
    ambiguous = (row['market'], day, row['ric']) in set(collisions)
    return dict(proposed_key=row['ric'], status='QUARANTINED_RAW_RIC_COLLISION' if ambiguous else 'UNCHANGED_OBSERVED_VENDOR_KEY',
                evidence_id='DATED_SOURCE_ROW', admitted=not ambiguous)


def reconcile_registration(sample, source_map):
    """Resolve the registered *source row* before selecting any feature histories."""
    keys = ['market', 'ric', 'name', 'date', 'file', 'sheet', 'row']
    if source_map.duplicated(keys).any():
        raise ValueError('Source-row identity is not unique')
    cols = keys + ['source_record_id', 'proposed_key', 'historical_security_id', 'status', 'admitted', 'evidence_id']
    q = sample.merge(source_map[cols], on=keys, how='left', validate='many_to_one')
    if q.source_record_id.isna().any():
        raise ValueError('Registered source row has no dated identity evidence')
    if q.duplicated(['market', 'source_record_id']).any():
        raise ValueError('Duplicate registered source row')
    # Different intended rows resolving to the same key must not silently count twice.
    conflict = q.duplicated(['market', 'proposed_key'], keep=False)
    q.loc[conflict, 'admitted'] = False
    q.loc[conflict, 'status'] = 'QUARANTINED_COHORT_KEY_COLLISION'
    return q


def active_members(intervals, date):
    date = pd.Timestamp(date)
    return set(intervals.loc[intervals['join'].le(date) &
                            (intervals.leave.isna() | intervals.leave.gt(date)), 'ric'])


def reconstruct_membership(snapshots, events, end, event_aliases=(), positive_only_dates=()):
    """Observed effective dates, [join,leave), reset only on each snapshot's own date.

    event_aliases must contain explicit dated source/target evidence. No root matching.
    No snapshot is back-projected; no terminal prices or share conversions are created.
    Explicit positive_only_dates retain supplied positives without inferring leaves
    from an incomplete snapshot. Default behaviour for historical callers is unchanged.
    """
    ss = snapshots.copy(); ev = events.copy()
    ss['date'] = pd.to_datetime(ss.date); ev['date'] = pd.to_datetime(ev.date)
    start = ss.date.min(); end = pd.Timestamp(end); active = {}; intervals = []; issues = []
    aliases = {}; positive_only_dates = {pd.Timestamp(d) for d in positive_only_dates}
    for r in event_aliases:
        k = (pd.Timestamp(r['date']), r['event_ric'])
        if k in aliases:
            raise ValueError('Conflicting event aliases')
        aliases[k] = r['target_ric']
    for day in sorted(set(ss.date) | set(ev.loc[ev.date.ge(start), 'date'])):
        if day > end:
            continue
        for r in ev.loc[ev.date.eq(day)].sort_values(['ric', 'change']).itertuples():
            key = aliases.get((day, r.ric), r.ric)
            if r.change == 'Joiner':
                if key in active:
                    issues.append(dict(date=day, ric=key, issue='REDUNDANT_JOIN'))
                else:
                    active[key] = day
            elif r.change == 'Leaver':
                if key in active:
                    joined = active.pop(key)
                    if joined < day:
                        intervals.append(dict(ric=key, join=joined, leave=day))
                else:
                    issues.append(dict(date=day, ric=key, issue='UNMATCHED_LEAVE'))
            else:
                raise ValueError('Unknown membership event')
        dated = ss.loc[ss.date.eq(day)]
        if len(dated):
            expected = set(dated.proposed_key)
            for key in sorted(set(active) - expected) if day not in positive_only_dates else ():
                joined = active.pop(key)
                if joined < day:
                    intervals.append(dict(ric=key, join=joined, leave=day))
                issues.append(dict(date=day, ric=key, issue='DATED_SNAPSHOT_REMOVAL'))
            for key in sorted(expected - set(active)):
                active[key] = day
                if day != start:
                    issues.append(dict(date=day, ric=key, issue='DATED_SNAPSHOT_ADDITION'))
    intervals.extend(dict(ric=k, join=d, leave=pd.NaT) for k, d in active.items())
    q = pd.DataFrame(intervals, columns=['ric', 'join', 'leave'])
    for c in ('join', 'leave'):
        q[c] = pd.to_datetime(q[c])
    q = q.sort_values(['ric', 'join']).reset_index(drop=True)
    for key, group in q.groupby('ric'):
        group = group.sort_values('join')
        if len(group) > 1 and (group['join'].iloc[1:].to_numpy() < group.leave.iloc[:-1].fillna(pd.Timestamp.max).to_numpy()).any():
            raise ValueError('Overlapping membership intervals: ' + key)
    return q, pd.DataFrame(issues, columns=['date', 'ric', 'issue'])


def select_cohort(panel, registration, intervals, mode='admitted'):
    """Preserve feature/target values; no interpolation, alias splice or replacement."""
    if mode not in ('raw', 'proposed', 'admitted'):
        raise ValueError('Unknown cohort layer')
    reg = registration.copy()
    if mode == 'admitted':
        reg = reg.loc[reg.admitted]
    names = set(reg.ric if mode == 'raw' else reg.proposed_key)
    q = panel.loc[panel.ticker.isin(names)].copy()
    if q.duplicated(['decision', 'ticker']).any():
        raise ValueError('Duplicate security in monthly candidates')
    if mode != 'raw':
        for day, g in q.groupby('decision'):
            if not set(g.ticker) <= active_members(intervals, day):
                raise ValueError('Feature row outside dated membership')
        q['historical_security_id'] = q.ticker.map(security_id)
    return q


def issuer_at(association, date):
    """Unapproved mappings never fall back to a candidate CIK or current ticker."""
    date = pd.Timestamp(date)
    if not association.get('approved', False) or pd.isna(association.get('cik')):
        return None
    if date < pd.Timestamp(association['valid_from']) or date < pd.Timestamp(association['evidence_available']):
        return None
    until = association.get('valid_to')
    if until and pd.notna(until) and date >= pd.Timestamp(until):
        return None
    if not association.get('document_verified', False):
        return None
    return int(association['cik'])


def label_within_security(decision, label_end, discontinuities):
    """Outcome-only training gate. Do not use it to remove live candidate rows."""
    if pd.isna(label_end):
        return False
    return not any(pd.Timestamp(decision) < pd.Timestamp(day) <= pd.Timestamp(label_end) for day in discontinuities)


def resolve_dated_relationship(relations, market, raw_ric, name, date):
    """No latest/current-key fallback when a dated named relationship is unavailable."""
    day=pd.Timestamp(date)
    q=relations.loc[relations.market.eq(market)&relations.raw_ric.eq(raw_ric)&relations.source_name.eq(name)&
                    relations.valid_from.le(day)&(relations.valid_to.isna()|relations.valid_to.gt(day))]
    q=q.loc[q.admitted]
    if len(q)>1:raise ValueError('Ambiguous dated security relationship')
    return q.iloc[0].historical_security_id if len(q)==1 else None
