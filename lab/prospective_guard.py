"""Paper-research packet guard. Validation is not source certification or a trade."""
from pathlib import Path
import json,hashlib
import pandas as pd
import numpy as np
import exchange_calendars as xc
from .data import sessions
from .lambdamart_paths import sha,write

ROLES=('model','config','prices','membership','actions','predictions','verification')

def validate_packet(packet,recorded_at):
    now=pd.Timestamp(recorded_at);errors=[]
    if now.tzinfo is None:raise ValueError('Actual clock must be timezone-aware')
    if any(k in packet for k in ('recorded_at','realised_return','realized_return','outcome','future_outcome')):errors.append('caller_recorded_time_or_outcome_forbidden')
    try:
        decision=pd.Timestamp(packet['decision_at']);execution=pd.Timestamp(packet['execution_at']);ingested=pd.Timestamp(packet['ingested_at']);feature_time=pd.Timestamp(packet['max_feature_available_at']);label=pd.Timestamp(packet['max_training_label_end'])
        if any(t.tzinfo is None for t in (decision,execution,ingested,feature_time,label)):raise ValueError('timestamps require timezones')
        day=decision.tz_convert('America/New_York').date();cal=sessions(str(day),str(pd.Timestamp(day)+pd.Timedelta(days=10)));nextday=cal[cal>pd.Timestamp(day)][0]
        calendar=xc.get_calendar('XNYS')
        if not calendar.is_session(pd.Timestamp(day)):raise ValueError('decision is not an exchange session')
        if decision<calendar.session_close(pd.Timestamp(day)):errors.append('decision_before_market_close')
        if execution!=calendar.session_close(nextday):errors.append('execution_not_next_session_close')
        if decision>now:errors.append('decision_not_reached')
        if execution<=now:errors.append('execution_not_future_at_recording')
        if execution.tz_convert('America/New_York').date()!=nextday.date():errors.append('execution_not_next_exchange_session')
        if ingested>now:errors.append('ingestion_after_recording')
        if feature_time>decision:errors.append('feature_available_after_cutoff')
        if label>=decision:errors.append('unmatured_training_label')
        if pd.Timestamp(packet['price_last_session']).date()!=day:errors.append('prices_not_at_decision_session')
        for key in ('membership_through','actions_through'):
            if pd.Timestamp(packet[key]).date()<day:errors.append(key+'_stale')
    except (KeyError,ValueError,TypeError,IndexError):errors.append('invalid_or_missing_clock_coverage_metadata')
    for key in ('return_units_verified','identity_verified','membership_verified','actions_verified'):
        if packet.get(key) is not True:errors.append(key+'_not_verified')
    files=packet.get('files',{})
    for role in ROLES:
        q=files.get(role,{})
        try:
            p=Path(q['path'])
            if not p.is_file() or sha(p)!=q['sha256']:errors.append(role+'_missing_or_hash_mismatch')
        except (KeyError,TypeError):errors.append(role+'_missing_or_hash_mismatch')
    if not any(x.startswith('predictions_') for x in errors):
        try:
            p=pd.read_csv(files['predictions']['path'])
            if not {'ticker','prediction','decision_at'}<=set(p) or len(p)<10:raise ValueError('prediction schema')
            if set(p)&{'target','actual_return','realised_return','realized_return','outcome'}:raise ValueError('outcome included')
            if p.ticker.duplicated().any() or p.ticker.isna().any() or not np.isfinite(p.prediction).all():raise ValueError('invalid candidates')
            if not pd.to_datetime(p.decision_at,utc=True).eq(pd.Timestamp(packet['decision_at'])).all():raise ValueError('prediction cutoff mismatch')
        except (ValueError,TypeError,KeyError,OSError):errors.append('predictions_schema_or_cutoff_invalid')
    if not any(x.startswith('verification_') for x in errors):
        try:
            verified=json.loads(Path(files['verification']['path']).read_text())
            if verified.get('status')!='VERIFIED':raise ValueError('not verified')
            if any(verified.get('input_hashes',{}).get(role)!=files[role]['sha256'] for role in ROLES if role not in ('verification','predictions')):raise ValueError('verification not bound to inputs')
        except (ValueError,TypeError,KeyError,OSError):errors.append('verification_not_bound_to_inputs')
    return sorted(set(errors))

def register_packet(packet,output_dir):
    # Public registration never accepts a supplied historical clock.
    now=pd.Timestamp.now(tz='UTC');errors=validate_packet(packet,now)
    if errors:raise ValueError('Prospective package blocked: '+','.join(errors))
    body=dict(purpose='timestamped_paper_research_decision_not_trade',recorded_at=now.isoformat(),packet=packet,outcome_status='PENDING_UNOBSERVED')
    fingerprint=hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest();path=Path(output_dir)/(now.strftime('%Y%m%dT%H%M%S%fZ')+'_'+fingerprint[:12]+'.json');path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:json.dump(dict(body,record_sha256=fingerprint),f,indent=2)
    return path

def readiness(out):
    from .exit_replay import RUN
    p=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True);protocol=Path('reports/phase4/PROSPECTIVE_PROTOCOL.json');r=dict(assessment_date='2026-11-13',observed_clock_utc=pd.Timestamp.now(tz='UTC').isoformat(),status='NOT_STARTED_INPUT_DATA_MISSING',latest_stock_price=str(p.index.max().date()),supported_membership_through='2026-10-01',earliest_planned_decision='2026-11-30',earliest_planned_execution='2026-12-01',old_protocol_sha256=sha(protocol),blockers=['reconciled prices/actions/membership not available through planned decision','stock adjustment/dividend/share-unit verification incomplete','actual dated prediction packet before execution does not exist','subsequent outcomes not observed'],new_predictions=0,new_trades=0,prospective_outcomes=0,guard_limit='Hashes and declared checks do not independently certify provider identity or economic units. Offline validation is not prospective performance.')
    write(Path(out)/'PROSPECTIVE_READINESS.json',r);return r

if __name__=='__main__':readiness('reports/integrity_generalisation')
