import unittest
import numpy as np
import pandas as pd
from lab.data import sessions
from lab.engine import simulate,EvaluationError
from lab.exit_accounting import SecurityExit,ExitBook

class ExitAccountingTests(unittest.TestCase):
    def fixture(self):
        dates=sessions('2024-01-31','2024-03-01')
        prices=pd.DataFrame({'OLD':10.,'NEW':20.,'SPY':100.},index=dates)
        schedule=[dict(decision=pd.Timestamp(d),execution=pd.Timestamp(e),top=['OLD'],eligible=['OLD']) for d,e in [('2024-01-31','2024-02-01'),('2024-02-29','2024-03-01')]]
        return prices,schedule
    def event(self,kind='cash',**kw):
        return SecurityExit('OLD','2024-02-15',kind,source='fixture:authoritative',resolved=True,unit_basis='fixture unadjusted USD per share',**kw)
    def run_event(self,e):
        p,s=self.fixture();p.loc['2024-02-15':,'OLD']=np.nan;j=[]
        d,t=simulate(p,s,0,exit_events=[e],exit_journal=j)
        self.assertEqual(len(j),1)
        self.assertAlmostEqual(d.filter(like='contrib_').sum(axis=1).sub(d.net_return).abs().max(),0)
        return d,t,j
    def test_cash_acquisition_reconciles(self):
        d,t,j=self.run_event(self.event(cash=12))
        self.assertAlmostEqual(d.equity.iloc[-1],1.2)
        self.assertAlmostEqual(d.cash.iloc[-1],1.2)
        self.assertEqual(t.cost.sum(),0)
    def test_stock_successor_conversion(self):
        d,t,j=self.run_event(self.event('stock',successor='NEW',ratio=.5))
        self.assertAlmostEqual(d.equity.iloc[-1],1.)
        self.assertAlmostEqual(j[0]['successor_units'],.05)
    def test_mixed_consideration_no_double_count(self):
        d,t,j=self.run_event(self.event('mixed',cash=2,successor='NEW',ratio=.5))
        self.assertAlmostEqual(d.equity.iloc[-1],1.2)
        self.assertAlmostEqual(d.cash.iloc[-1],.2)
        self.assertEqual(len(j),1)
    def test_continuity_no_artificial_profit(self):
        d,_,_=self.run_event(self.event('continuity',successor='NEW',ratio=.5))
        self.assertAlmostEqual(d.equity.iloc[-1],1)
    def test_evidenced_cancellation(self):
        p,s=self.fixture();e=SecurityExit('OLD','2024-03-01','cancellation',resolved=True,source='fixture:final cancellation',unit_basis='fixture shares');p.loc['2024-03-01','OLD']=np.nan
        d,_=simulate(p,s,0,exit_events=[e]);self.assertEqual(d.equity.iloc[-1],0)
    def test_bank_failure_without_terminal_evidence_is_rejected(self):
        with self.assertRaises(ValueError):ExitBook([self.event('bank_failure')])
        with self.assertRaises(ValueError):ExitBook([SecurityExit('OLD','2024-02-15','cancellation')])
    def test_trading_halt_not_forward_filled(self):
        p,s=self.fixture();p.loc['2024-02-15','OLD']=np.nan
        with self.assertRaises(EvaluationError):simulate(p,s,0)
    def test_missing_successor_quote_rejected(self):
        p,s=self.fixture();p.loc['2024-02-15','NEW']=np.nan
        with self.assertRaisesRegex(EvaluationError,'successor price'):simulate(p,s,0,exit_events=[self.event('stock',successor='NEW',ratio=.5)])
    def test_duplicate_event_rejected(self):
        e=self.event(cash=10)
        with self.assertRaises(ValueError):ExitBook([e,e])
    def test_ordinary_index_deletion_does_not_force_exit(self):
        from lab.lseg import Membership
        p,s=self.fixture();s[-1]['top']=[];s[-1]['eligible']=[]
        m=Membership(pd.DataFrame([dict(ric='OLD',join='2024-01-01',leave='2024-02-15')]),'2024-01-01','2024-03-01')
        p.loc['2024-02-20':,'OLD']=12
        d,t=simulate(p,s,0,membership=m)
        self.assertEqual(len(t),1);self.assertAlmostEqual(d.equity.iloc[-1],1.2)
    def test_cash_event_does_not_make_terminated_purchase_executable(self):
        p,s=self.fixture();e=SecurityExit('OLD','2024-02-01','cash',cash=12,resolved=True,source='fixture',unit_basis='shares')
        with self.assertRaisesRegex(EvaluationError,'scheduled purchase of terminated'):simulate(p,s,0,exit_events=[e])
    def test_existing_successor_position_and_costs(self):
        p,s=self.fixture();s[0]['top']=['OLD','NEW'];s[0]['eligible']=['OLD','NEW'];p.loc['2024-02-15':,'OLD']=np.nan
        d,t=simulate(p,s,10,exit_events=[self.event('stock',successor='NEW',ratio=.5)])
        self.assertAlmostEqual(d.equity.iloc[-1],1/1.001)
        self.assertAlmostEqual(t.cost.sum(),.001/1.001)
    def test_after_close_event_processed_at_next_session(self):
        p,s=self.fixture();p.loc['2024-02-16':,'OLD']=np.nan;j=[]
        d,_=simulate(p,s,0,exit_events=[self.event(cash=12,phase='after_close')],exit_journal=j)
        self.assertEqual(str(j[0]['date'].date()),'2024-02-16');self.assertAlmostEqual(d.loc['2024-02-15','equity'],1.)
