import unittest
import numpy as np
import pandas as pd
from lab.accounting import canonical_weights
from lab.portfolio import validate_weights, change_weights, trade
from lab.engine import metrics, decisions, simulate, self_financing, EvaluationError
from lab.data import sessions

class RegressionTests(unittest.TestCase):
    def test_near_one_rejected_at_every_entry(self):
        w={'AAPL':.500025,'MSFT':.500025}
        for f in [lambda:validate_weights(w.items(),w),lambda:trade(1,{},w,10),lambda:self_financing(1,{},w,10)]:
            with self.assertRaises(ValueError):f()
        w=canonical_weights({'AAPL':.5,'MSFT':.5+1e-12})
        for wealth in [1,10000,1e9]:
            t=trade(wealth,{},w,10)
            self.assertAlmostEqual((sum(t['stock_values'].values())+t['cash']+t['cost'])/wealth,1)

    def test_cash_creation_and_insufficient_cash(self):
        w=change_weights({'AAPL':.6,'MSFT':.4},'reweight','AAPL',.5,'cash')
        self.assertAlmostEqual(w['CASH'],.1)
        self.assertAlmostEqual(sum(w.values()),1)
        with self.assertRaises(ValueError):change_weights({'AAPL':.6,'MSFT':.4},'reweight','AAPL',.7,'cash')

    def test_initial_cost_in_volatility(self):
        daily=pd.DataFrame({'equity':[.9,.9,.9],'net_return':[-.1,0,0]},index=sessions('2020-01-02','2020-01-06'))
        self.assertAlmostEqual(metrics(daily)['annual_vol'],np.std([-.1,0,0],ddof=1)*np.sqrt(252))
        daily.at[daily.index[0],'net_return']=0
        with self.assertRaises(EvaluationError):metrics(daily)

    def test_invalid_trading_inputs(self):
        for bps in [-1,np.nan,10000]:
            with self.assertRaises(ValueError):trade(1,{}, {'A':1},bps)
        for w in [{'A':np.nan},{'A':2,'B':-1}]:
            with self.assertRaises(ValueError):trade(1,{},w,10)
        with self.assertRaises(ValueError):trade(1,{'A':2},{'A':1},10)

    def test_missing_calendar_row_and_partial_month(self):
        idx=sessions('2019-01-01','2021-03-15');t=np.arange(len(idx))
        p=pd.DataFrame({s:100*np.exp(.001*t+.01*np.sin(t/10)) for s in ['A','SPY']},index=idx)
        sched=decisions(p,top=1)
        self.assertLess(sched[-1]['decision'],pd.Timestamp('2021-03-01'))
        with self.assertRaises(EvaluationError):decisions(p.drop(index=sched[0]['execution']),top=1)
        with self.assertRaises(EvaluationError):simulate(p.drop(index=sched[0]['execution']),sched)
        bad=[dict(d) for d in sched];bad[0]['execution']+=pd.Timedelta(days=1)
        with self.assertRaises(EvaluationError):simulate(p,bad)

    def test_boundary_return_and_independent_drifted_trade(self):
        idx=sessions('2020-01-31','2020-03-03')
        p=pd.DataFrame({'A':100.,'B':100.,'SPY':100.},index=idx)
        p.loc['2020-03-02':,'A']=200.
        sched=[dict(decision=pd.Timestamp('2020-01-31'),execution=pd.Timestamp('2020-02-03'),top=['A'],eligible=['A']),
               dict(decision=pd.Timestamp('2020-02-28'),execution=pd.Timestamp('2020-03-02'),top=['B'],eligible=['B']),
               dict(decision=pd.Timestamp('2020-03-02'),execution=pd.Timestamp('2020-03-03'),top=['A'],eligible=['A'])]
        d,t=simulate(p,sched,bps=10)
        entry=1/1.001;pre=2*entry;post=pre*.999/1.001
        self.assertAlmostEqual(d.equity.iloc[-1],post)
        self.assertAlmostEqual(t.iloc[1].cost,.001*(pre+post))
        self.assertAlmostEqual((1+d.net_return).prod(),post)
        self.assertAlmostEqual(t.iloc[0].half_l1,.5)
        self.assertAlmostEqual(t.iloc[0].half_l1_including_cash,1)

    def test_cash_exposure_actual_cost_and_no_cash_interest(self):
        idx=sessions('2020-01-31','2020-03-02');p=pd.DataFrame({'A':100.,'SPY':100.},index=idx)
        schedule=[dict(decision=pd.Timestamp('2020-01-31'),execution=pd.Timestamp('2020-02-03'),top=['A'],eligible=['A'],variant_weights={'A':.5,'CASH':.5}),
                  dict(decision=pd.Timestamp('2020-02-28'),execution=pd.Timestamp('2020-03-02'),top=['A'],eligible=['A'])]
        daily,trades=simulate(p,schedule,10,'variant')
        expected=1/1.0005
        self.assertAlmostEqual(daily.equity.iloc[-1],expected)
        self.assertAlmostEqual(daily.cash.iloc[-1],expected*.5)
        self.assertAlmostEqual(trades.cost.sum(),expected*.5*.001)
        self.assertAlmostEqual(trades.iloc[0].half_l1,.25)
        self.assertAlmostEqual(trades.iloc[0].half_l1_including_cash,.5)

    def test_infinite_held_price_fails_explicitly(self):
        idx=sessions('2020-01-31','2020-03-02');p=pd.DataFrame({'A':100.,'SPY':100.},index=idx)
        schedule=[dict(decision=pd.Timestamp('2020-01-31'),execution=pd.Timestamp('2020-02-03'),top=['A'],eligible=['A']),
                  dict(decision=pd.Timestamp('2020-02-28'),execution=pd.Timestamp('2020-03-02'),top=['A'],eligible=['A'])]
        p.at[idx[2],'A']=np.inf
        with self.assertRaises(EvaluationError):simulate(p,schedule)
