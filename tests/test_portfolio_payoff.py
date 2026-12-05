"""Synthetic target/chronology/decision tests; no fixture is research evidence."""
import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from lab.portfolio_payoff import (X,Y,CONFIG,available_rows,validation_rows,projected,fit,
    gate_from_rows,choose_action,portfolio_table,decision_schedule,forecasts)
from lab.lambdamart_paths import sha
from lab.portfolio_payoff_review import period_rows
from lab.engine import sessions,simulate
from lab.exit_replay import reconcile_events


def table_fixture():
    dates=pd.date_range('2020-01-31',periods=30,freq='ME')
    q=pd.DataFrame(dict(decision=dates,label_end=dates+pd.offsets.MonthEnd(2)))
    for i,x in enumerate(X):q[x]=np.linspace(0,1,len(q))+.1*i
    r=np.sin(np.arange(len(q)))*.05
    q['upside']=np.maximum(r,0);q['downside']=np.maximum(-r,0);q['downside_square']=q.downside**2
    return q


class PortfolioPayoffTests(unittest.TestCase):
    def test_period_table_partitions_execution_close_without_duplicate_mark(self):
        dates=pd.to_datetime(['2024-01-02','2024-02-01','2024-03-01'])
        daily=pd.DataFrame({'equity':[.999,1.09,1.3]},index=dates)
        trades=pd.DataFrame({'date':dates[:2],'pre_equity':[1.,1.10]})
        base=[dict(decision=d-pd.Timedelta(days=1),execution=d) for d in dates]
        rows=period_rows(daily,trades,base)
        self.assertAlmostEqual(rows[0]['net_return'],.1)
        self.assertAlmostEqual(rows[1]['net_return'],1.3/1.1-1)
        self.assertAlmostEqual(np.prod([1+r['net_return'] for r in rows]),1.3)

    def test_portfolio_models_are_namespaced_and_never_overwritten(self):
        q=table_fixture();q['execution']=q.decision+pd.offsets.BDay(1)
        with tempfile.TemporaryDirectory() as folder:
            _,first,_,_,_=forecasts(q,Path(folder),'selector_A')
            before={r['path']:sha(r['path']) for r in first}
            _,second,_,_,_=forecasts(q,Path(folder),'selector_B')
            self.assertFalse(set(before)&{r['path'] for r in second})
            self.assertTrue(all(sha(path)==digest for path,digest in before.items()))

    def test_strict_maturity_and_purged_inner_history(self):
        q=table_fixture();cut=q.label_end.iloc[12]
        self.assertNotIn(q.decision.iloc[12],available_rows(q,cut).decision.to_list())
        with self.assertRaisesRegex(ValueError,'twelve'):validation_rows(q,q.decision.iloc[18])
        v=validation_rows(q,q.decision.iloc[22]);self.assertEqual(len(v),6)
        for d in v.decision:self.assertGreaterEqual(len(available_rows(q,d)),12)

    def test_projection_preserves_nonnegative_consistent_moments(self):
        np.testing.assert_allclose(projected([-.1,.2,-.3]),[0,.2,.04])
        with self.assertRaises(ValueError):projected([np.nan,0,0])

    def test_ridge_future_rows_cannot_enter_fit_and_targets_not_inference_inputs(self):
        q=table_fixture();cut=q.decision.iloc[20];train=available_rows(q,cut)
        with tempfile.TemporaryDirectory() as folder:
            m,record=fit(train,cut,Path(folder)/'m.joblib','test','test')
            self.assertLess(pd.Timestamp(record['max_label_end']),cut)
            a=m.predict(q.iloc[[20]][X]);polluted=q.copy();polluted[Y]=999
            np.testing.assert_array_equal(a,m.predict(polluted.iloc[[20]][X]))
            with self.assertRaisesRegex(ValueError,'unmatured'):
                fit(q,cut,Path(folder)/'bad.joblib','bad','test')

    def test_failed_validation_does_not_activate_and_both_payoffs_must_improve(self):
        rows=[]
        for _ in range(6):
            r={}
            for target in Y:r[target]=.1;r['mean_'+target]=.11;r['pred_'+target]=.3
            rows.append(r)
        self.assertFalse(gate_from_rows(rows)['active'])
        for r in rows:
            for target in Y:r['pred_'+target]=r[target]
        self.assertTrue(gate_from_rows(rows)['active'])
        for r in rows:r['pred_upside']=.9
        self.assertFalse(gate_from_rows(rows)['active'])

    def test_utility_accounts_for_upside_downside_and_turnover(self):
        names=['A','B'];old={'A':.5,'B':.5}
        self.assertEqual(choose_action([.2,0,0],old,names,10)[0]['exposure'],1)
        self.assertEqual(choose_action([0,.2,.04],old,names,10)[0]['exposure'],0)
        a,_=choose_action([0,0,0],old,names,25);self.assertEqual(a['exposure'],1)
        b,_=choose_action([0,0,0],{},names,25);self.assertEqual(b['exposure'],0)
        unusual={'D':.3333333333333333,'A':1e-16,'C':.1,'B':.2}
        a=choose_action([.02,.01,.0001],unusual,['C','D','A','B'],10)
        b=choose_action([.02,.01,.0001],dict(reversed(list(unusual.items()))),['B','A','D','C'],10)
        self.assertEqual(a,b)

    def test_actual_basket_targets_and_next_close_cash_ledger(self):
        dates=sessions(pd.Timestamp('2023-12-01'),pd.Timestamp('2024-08-02'))
        names=[f'S{i}' for i in range(10)];rng=np.random.default_rng(123)
        prices=pd.DataFrame(np.exp(np.cumsum(rng.normal(0,.01,(len(dates),10)),axis=0))*100,index=dates,columns=names)
        decisions=pd.to_datetime(['2024-04-30','2024-05-31','2024-06-28'])
        base=[dict(decision=d,execution=dates[dates.get_loc(d)+1],top=names,eligible=names) for d in decisions]
        state=pd.DataFrame({'market_return63':[.1]*3,'breadth200':[.5]*3},index=decisions)
        q=portfolio_table(prices,base,state)
        for row,a,b in zip(q.itertuples(),base[:-1],base[1:]):
            expected=float((prices.loc[b['execution']]/prices.loc[a['execution']]-1).mean())
            self.assertAlmostEqual(row.upside-row.downside,expected)
            self.assertAlmostEqual(row.downside_square,max(-expected,0)**2)
        pred=q[['decision']].assign(gate_active=False,tag='fixture')
        for y,value in zip(Y,[.1,.01,.0001]):pred['mean_'+y]=value;pred['pred_'+y]=0.
        plan,signals,preview=decision_schedule(prices,base,pred,'payoff_conditional',10)
        daily,trades=simulate(prices,plan,10,'variant')
        np.testing.assert_allclose(preview.equity,daily.equity,atol=1e-12,rtol=0)
        self.assertLess(reconcile_events(prices,daily,trades,10,[],[])['max_wealth_error'],1e-12)
        changed=prices.copy();changed.loc[changed.index>decisions[0]]*=2
        _,other,_=decision_schedule(changed,base,pred,'payoff_conditional',10)
        self.assertEqual(signals.exposure.iloc[0],other.exposure.iloc[0])
        for order in plan[:-1]:self.assertEqual(order['execution'],dates[dates.get_loc(order['decision'])+1])


if __name__=='__main__':unittest.main()
