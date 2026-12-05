"""Evidence-gated involuntary corporate events, separate from membership and trading.

Fractional economic units are retained, as in the existing normalized-wealth
ledger. This is not an account-level cash-in-lieu or tax simulation.
"""
from dataclasses import dataclass
import math
import pandas as pd

@dataclass(frozen=True)
class SecurityExit:
    ric: str
    effective_date: str
    kind: str
    cash: float = 0.
    successor: str = ''
    ratio: float = 0.
    source: str = ''
    phase: str = 'before_open'
    resolved: bool = False
    unit_basis: str = ''
    event_id: str = ''

    def validate(self):
        if not self.resolved or not self.source or not self.unit_basis:
            raise ValueError('Resolved evidence and unit basis are required')
        if self.kind not in {'cash','stock','mixed','continuity','cancellation'}:
            raise ValueError('Unsupported terminal event; no automatic halt/bankruptcy recovery')
        if self.phase not in {'before_open','after_close'}:
            raise ValueError('Explicit event phase required')
        if not all(math.isfinite(v) and v>=0 for v in [self.cash,self.ratio]):
            raise ValueError('Invalid consideration')
        if self.kind=='cash' and (self.cash<=0 or self.ratio!=0):raise ValueError('Invalid cash event')
        if self.kind in {'stock','mixed','continuity'} and (not self.successor or self.successor==self.ric or self.ratio<=0):raise ValueError('Successor and positive ratio required')
        if self.kind in {'stock','continuity'} and self.cash!=0:raise ValueError('Unexpected cash')
        if self.kind=='mixed' and self.cash<=0:raise ValueError('Mixed consideration requires cash')
        if self.kind=='cancellation' and (self.cash or self.ratio or self.successor):raise ValueError('Cancellation must have evidenced zero consideration')
        pd.Timestamp(self.effective_date)

class ExitBook:
    def __init__(self,events):
        self.events={}
        for e in events:
            e.validate()
            if e.ric in self.events:raise ValueError('Duplicate/conflicting terminal event')
            self.events[e.ric]=e
        self.applied=set()
        self.journal=[]

    @staticmethod
    def due(e,date):
        effective=pd.Timestamp(e.effective_date)
        return date>=effective if e.phase=='before_open' else date>effective

    def terminated(self,ric,date):
        e=self.events.get(ric)
        return e is not None and self.due(e,date)

    def apply(self,date,previous_date,shares,cash,prices):
        """Atomic conversion before a session mark; journal includes legal effective date.

        After-close/weekend events first appear at the next session's valuation.
        No discretionary turnover or commission is invented for a legal conversion.
        """
        result=dict(shares);new_cash=cash;pnl={};journal=[];consumed=set();applied=set()
        for ric,e in self.events.items():
            if ric in self.applied or not self.due(e,date):continue
            applied.add(ric)
            units=result.get(ric,0.)
            if not units:continue
            if previous_date is None:raise ValueError('Cannot convert a position without a prior mark')
            before=units*float(prices.at[previous_date,ric])
            successor_value=0.
            if e.ratio:
                if e.successor not in prices or not math.isfinite(prices.at[date,e.successor]) or prices.at[date,e.successor]<=0:
                    raise ValueError(f'Missing successor price: {e.successor} at {date.date()}')
                # Do not silently apply two successive conversions on the same session.
                if self.terminated(e.successor,date):raise ValueError('Successor already terminated; explicit chained evidence required')
                successor_value=units*e.ratio*float(prices.at[date,e.successor])
            received=units*e.cash
            new_cash+=received
            result.pop(ric)
            if e.ratio:result[e.successor]=result.get(e.successor,0.)+units*e.ratio
            pnl[ric]=received+successor_value-before
            consumed.add(ric)
            journal.append(dict(date=date,effective_date=e.effective_date,phase=e.phase,ric=ric,kind=e.kind,units=units,cash_received=received,successor=e.successor,successor_units=units*e.ratio,successor_value=successor_value,prior_mark_value=before,event_pnl=pnl[ric],source=e.source,unit_basis=e.unit_basis,event_id=e.event_id,fractional_treatment='continuous economic units; no invented cash-in-lieu',transaction_cost=0.))
        self.applied.update(applied);self.journal.extend(journal)
        return result,new_cash,pnl,consumed
