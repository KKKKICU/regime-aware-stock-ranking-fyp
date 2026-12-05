"""Strict economic-unit adapter for NEW accounting studies; legacy ledgers untouched.

k = stored ledger units per one legal share. Legal value = k * stored price.
A normalized split-adjusted series may have k != 1 before a capital event.
Hashes bind declared evidence; they cannot independently certify its economics.
"""
from dataclasses import dataclass
from pathlib import Path
import math
import pandas as pd
from .lambdamart_paths import sha
from .exit_accounting import SecurityExit
from .data import sessions


@dataclass(frozen=True)
class UnitEvidence:
    ric: str
    share_class: str
    valid_from: str
    valid_to: str
    stored_units_per_legal_share: float | None
    currency: str
    evidence_path: str
    evidence_sha256: str
    approved: bool = False

    def validate(self, ric, share_class, date):
        if self.approved is not True:raise ValueError('Unverified legal-share units: '+ric)
        k=self.stored_units_per_legal_share
        if k is None or isinstance(k,bool) or not math.isfinite(k) or k<=0:raise ValueError('Missing/invalid legal-share factor')
        if not share_class or (self.ric,self.share_class)!=(ric,share_class):raise ValueError('Security/class unit mismatch')
        day=pd.Timestamp(date)
        if not pd.Timestamp(self.valid_from)<=day<=pd.Timestamp(self.valid_to):raise ValueError('Unit evidence outside date scope')
        if not self.currency:raise ValueError('Unknown quote currency')
        if not Path(self.evidence_path).is_file() or sha(self.evidence_path)!=self.evidence_sha256:raise ValueError('Unit evidence hash mismatch')
        return k


def normalized_consideration(cash_per_legal,ratio,predecessor_factor,successor_factor=None):
    values=[cash_per_legal,ratio,predecessor_factor]
    if not all(math.isfinite(x) for x in values) or cash_per_legal<0 or ratio<0 or predecessor_factor<=0:raise ValueError('Invalid economic consideration')
    if ratio and (successor_factor is None or not math.isfinite(successor_factor) or successor_factor<=0):raise ValueError('Missing successor legal-share factor')
    return dict(cash=cash_per_legal/predecessor_factor,ratio=ratio*successor_factor/predecessor_factor if ratio else 0.)


def guarded_event(terms,predecessor,successor,prices):
    """Turn independently approved legal terms into panel-unit terms or refuse.

    No default k=1, automatic price-ratio inference, future fill or residual writeoff.
    Legal terms alone never activate an action. Evidence review remains separate.
    """
    if terms.get('legal_terms_verified') is not True or terms.get('complete_consideration') is not True:raise ValueError('Incomplete/unverified legal consideration')
    if terms.get('unvalued_rights') is not False:raise ValueError('Unvalued residual rights block primary accounting')
    if not terms.get('source_path') or sha(terms['source_path'])!=terms.get('source_sha256'):raise ValueError('Legal terms evidence hash mismatch')
    pre=terms['predecessor'];succ=terms.get('successor','');prior=pd.Timestamp(terms['last_predecessor_mark']);mark=pd.Timestamp(terms['first_successor_mark'])
    effective=pd.Timestamp(terms['effective_date']);phase=terms['phase']
    if phase not in ('before_open','after_close') or (phase=='after_close' and mark<=effective) or (phase=='before_open' and mark<effective):raise ValueError('Invalid event mark/phase')
    if prior>=mark or prior>effective:raise ValueError('Invalid predecessor mark')
    calendar=sessions(effective-pd.Timedelta(days=10),effective+pd.Timedelta(days=10))
    eligible=calendar[calendar>effective] if phase=='after_close' else calendar[calendar>=effective]
    if not len(eligible) or mark!=eligible[0]:raise ValueError('Event must use first available market session, not a later convenient mark')
    earlier=calendar[calendar<mark]
    if not len(earlier) or prior!=earlier[-1]:raise ValueError('Predecessor mark must be prior market session')
    if pre not in prices or prior not in prices.index or not math.isfinite(prices.at[prior,pre]) or prices.at[prior,pre]<=0:raise ValueError('Missing predecessor price')
    if predecessor is None:raise ValueError('Missing predecessor unit evidence')
    kp=predecessor.validate(pre,terms['predecessor_class'],prior);ks=None
    if terms['stock_ratio']:
        if succ not in prices or mark not in prices.index or not math.isfinite(prices.at[mark,succ]) or prices.at[mark,succ]<=0:raise ValueError('Missing successor price')
        if successor is None:raise ValueError('Missing successor unit evidence')
        ks=successor.validate(succ,terms['successor_class'],mark)
        if predecessor.currency!=successor.currency:raise ValueError('FX conversion evidence required')
    if terms['cash_per_legal_share'] and predecessor.currency!=terms['cash_currency']:raise ValueError('Cash currency differs from quote units')
    value=normalized_consideration(terms['cash_per_legal_share'],terms['stock_ratio'],kp,ks)
    event=SecurityExit(pre,terms['effective_date'],terms['kind'],cash=value['cash'],successor=succ,ratio=value['ratio'],source=terms['source_url'],phase=phase,resolved=True,unit_basis='Evidence-gated legal shares converted to stored units;predecessor_k='+str(kp)+';successor_k='+str(ks),event_id=terms['event_id'])
    event.validate();return event


def study_status(requirements,evidence):
    """Only explicitly required gates apply; no issuer gate for a price-only study."""
    if not requirements or any(k not in evidence for k in requirements):raise ValueError('Missing declared study gates')
    statuses={k:evidence[k] for k in requirements}
    if any(v=='BLOCKED' for v in statuses.values()):return 'BLOCKED'
    if all(v=='PASS' for v in statuses.values()):return 'VALID_WITHIN_DECLARED_SCOPE'
    if any(v not in ('PASS','CONDITIONAL','AWAITING_EVIDENCE') for v in statuses.values()):raise ValueError('Unknown gate status')
    return 'AWAITING_EVIDENCE' if 'AWAITING_EVIDENCE' in statuses.values() else 'CONDITIONAL'
