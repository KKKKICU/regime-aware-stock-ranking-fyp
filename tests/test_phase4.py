import unittest
import numpy as np,pandas as pd
from lab.phase4 import exact_weights,risks,history,etf_panel

class Phase4Tests(unittest.TestCase):
    def test_proxy_is_not_actual_portfolio_downside(self):
        r=np.array([[.1,-.1],[-.1,.1]]);w=np.array([.5,.5]);z=risks(r,w)
        self.assertAlmostEqual(z['actual_downside_moment'],0.)
        self.assertGreater(z['proxy_negative_moment'],0.)
    def test_exact_solution_feasible_and_not_worse_than_equal(self):
        r=np.random.default_rng(42).normal(.001,.02,(252,10));w,info=exact_weights(r)
        self.assertAlmostEqual(w.sum(),1.);self.assertGreaterEqual(w.min(),.01-1e-9);self.assertLessEqual(w.max(),.2+1e-9)
        self.assertLessEqual(info['objective'],info['equal_objective']+1e-10)
        self.assertLess(info['stationarity_gap'],2e-6)
    def test_future_prices_cannot_change_history_or_weights(self):
        idx=pd.bdate_range('2020-01-01',periods=300);rng=np.random.default_rng(5)
        p=pd.DataFrame(np.cumprod(1+rng.normal(0,.01,(300,10)),axis=0),index=idx);date=idx[270]
        a=history(p,list(p.columns),date);p.loc[p.index>date]*=100
        b=history(p,list(p.columns),date);np.testing.assert_array_equal(a,b)
        np.testing.assert_array_equal(exact_weights(a)[0],exact_weights(b)[0])
    def test_missing_history_is_not_filled(self):
        p=pd.DataFrame(np.ones((253,10)),index=pd.bdate_range('2020-01-01',periods=253));p.iloc[10,0]=np.nan
        with self.assertRaises(ValueError):history(p,list(p.columns),p.index[-1])
    def test_tail_contributions_reconcile(self):
        r=np.random.default_rng(3).normal(0,.02,(252,10));q=risks(r,np.full(10,.1))
        self.assertAlmostEqual(sum(q['tail_contributions']),q['es95'])
        self.assertAlmostEqual(sum(q['variance_shares']),1.)
    def test_acquired_etf_snapshot_passes_distribution_gate(self):
        from pathlib import Path
        panel,audit=etf_panel(Path('reports/phase4/source_feasibility'))
        self.assertEqual(set(panel.columns),{'SPY','SGOV','SHY','IEF','GLD','XLU'})
        self.assertFalse(panel.isna().any().any());self.assertTrue(all(r['max_adjustment_error']<1e-5 for r in audit))
