import unittest
import numpy as np
import pandas as pd
from lab.allocation import minimum_variance,trailing_covariance,exposure_weight
from lab.data import sessions

class AllocationTests(unittest.TestCase):
    def test_equal_diagonal_and_binding_bounds(self):
        w,e=minimum_variance(np.eye(10)*.001)
        np.testing.assert_allclose(w,np.full(10,.1),atol=1e-7);self.assertFalse(e['fallback_equal_weight'])
        c=np.diag([.00001]+[.001]*9);w,e=minimum_variance(c)
        self.assertAlmostEqual(w[0],.2);self.assertLessEqual(e['optimality_gap'],2e-6)
        self.assertLessEqual(e['objective_variance'],e['equal_variance'])
        with self.assertRaises(ValueError):minimum_variance(np.eye(3))

    def test_covariance_future_isolation_and_exposure(self):
        idx=sessions('2019-01-01','2021-12-31');rng=np.random.default_rng(42)
        p=pd.DataFrame(100*np.exp(np.cumsum(rng.normal(0,.01,(len(idx),10)),axis=0)),index=idx)
        date=idx[400];a,e=trailing_covariance(p,list(p.columns),date)
        q=p.copy();q.loc[q.index>date]*=20;b,_=trailing_covariance(q,list(q.columns),date)
        np.testing.assert_array_equal(a,b);self.assertEqual(e['n'],252)
        exposure,vol=exposure_weight(np.eye(10)*.01,np.full(10,.1))
        self.assertAlmostEqual(exposure,.15/np.sqrt(.252));self.assertLessEqual(exposure,1)
