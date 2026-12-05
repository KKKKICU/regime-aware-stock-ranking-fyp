"""Paired-price/event-factor validation; never infer legal shares from price ratios."""
import numpy as np
import pandas as pd


def verify_pairs(pairs,events,coverage,tolerance=1e-8):
    """Reconcile a documented pricing convention, not a legal-share certificate.

    Canonical schema is an explicit importer contract, not fabricated provider fields.
    An empty event file requires affirmative complete-history coverage metadata.
    Forward/estimated/rescinded records cannot become applied historical adjustments.
    """
    required={'security_id','ric','date','adjusted','unadjusted','adjusted_currency','unadjusted_currency','vintage'}
    if not required<=set(pairs):raise ValueError('Missing paired-price schema')
    q=pairs.copy();q['date']=pd.to_datetime(q.date);e=events.copy()
    if q[['security_id','ric','date','vintage']].isna().any().any():raise ValueError('Missing security/date/vintage')
    if q[['security_id','ric']].astype(str).apply(lambda x:x.str.strip().eq('')).any().any():raise ValueError('Empty security identifier')
    if q.empty or q.duplicated(['security_id','date','vintage']).any():raise ValueError('Empty/duplicate price pairs')
    if not np.isfinite(q[['adjusted','unadjusted']]).all().all() or not q[['adjusted','unadjusted']].gt(0).all().all():raise ValueError('Nonpositive/missing paired prices')
    if q.adjusted_currency.isna().any() or q.adjusted_currency.astype(str).str.strip().eq('').any() or not q.adjusted_currency.eq(q.unadjusted_currency).all():raise ValueError('Quote currencies mismatch or unknown')
    if not {'security_id','event_id','effective_date','price_factor','adjustment_type','applied','rescinded','estimated'}<=set(e):raise ValueError('Missing event-ledger schema')
    e['effective_date']=pd.to_datetime(e.effective_date)
    if e[['security_id','event_id','effective_date','adjustment_type']].isna().any().any():raise ValueError('Unknown event identity/date/type')
    if e.duplicated(['security_id','event_id']).any():raise ValueError('Duplicate/conflicting capital event ID')
    if len(e) and (not np.isfinite(e.price_factor).all() or not e.price_factor.gt(0).all()):raise ValueError('Invalid price factor')
    if len(e) and not e.adjustment_type.isin(['CCH','RPO']).all():raise ValueError('Unsupported adjustment type;no inferred FX or share conversion')
    for key in ('applied','rescinded','estimated'):
        if not all(type(x) in (bool,np.bool_) for x in e[key]):raise ValueError('Unknown/string event status')
    if len(e) and (not e.applied.all() or e.rescinded.any() or e.estimated.any()):raise ValueError('Historical applied ledger contains unconfirmed/rescinded/unapplied events')
    rows=[]
    for sid,g in q.groupby('security_id'):
        meta=coverage.get(sid)
        if not meta or meta.get('complete_history') is not True:raise ValueError('Complete factor-history evidence missing')
        vintage=pd.Timestamp(meta['vintage']);end=pd.Timestamp(meta['coverage_end']);start=pd.Timestamp(meta['coverage_start'])
        if any(pd.isna(x) for x in (vintage,end,start)):raise ValueError('Unknown coverage/vintage dates')
        if g.vintage.nunique()!=1 or pd.Timestamp(g.vintage.iloc[0])!=vintage:raise ValueError('Mixed/mismatched export vintage')
        if start>g.date.min() or end<vintage or g.date.max()>vintage:raise ValueError('Factor coverage does not reach price/export vintage')
        relevant=e.loc[e.security_id.eq(sid)]
        if len(relevant) and (relevant.effective_date.gt(vintage).any() or relevant.effective_date.lt(start).any()):raise ValueError('Event outside declared historical coverage')
        for r in g.itertuples():
            later=relevant.loc[relevant.effective_date.gt(r.date)]
            factor=float(later.price_factor.prod());expected=r.unadjusted*factor
            if not np.isclose(expected,r.adjusted,rtol=tolerance,atol=tolerance):raise ValueError('Adjusted price inconsistent with complete event-factor ledger')
            rows.append(dict(security_id=sid,ric=r.ric,date=r.date,observed_price_ratio=r.adjusted/r.unadjusted,event_product=factor,pricing_only_events=int(later.adjustment_type.eq('RPO').sum()),share_quantity_certified=False,legal_share_factor=None,scope='PRICING_RECONCILIATION_ONLY;NOT_LEGAL_SHARE_CERTIFICATE'))
    if not set(e.security_id)<=set(q.security_id):raise ValueError('Unmatched event security/class')
    return pd.DataFrame(rows)


def ranking_gate(evidence):
    """A later unresolved liquidation is not a requirement for a prior same-claim label."""
    keys=('identity_verified','membership_verified','features_available','label_convention_verified','label_quotes_verified','same_claim_verified','chronology_verified')
    missing=[k for k in keys if evidence.get(k) is not True]
    first=pd.Timestamp(evidence['label_start']);last=pd.Timestamp(evidence['label_end'])
    if pd.isna(first) or pd.isna(last) or last<=first:missing.append('invalid_label_interval')
    when=evidence.get('unresolved_transition')
    if when and first<=pd.Timestamp(when)<=last:missing.append('unresolved_transition_inside_label')
    return sorted(set(missing))
