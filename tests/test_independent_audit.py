"""Synthetic arithmetic fixtures for audit tools,not market-data evidence."""
import unittest
import numpy as np,pandas as pd
from lab.independent_system_audit import independent_features,independent_metrics

class IndependentAuditTests(unittest.TestCase):
    def test_initial_capital_is_in_drawdown(self):
        q=pd.DataFrame({'equity':[.99,1.1,1.]},index=pd.to_datetime(['2020-01-02','2020-01-03','2021-01-02']))
        a=independent_metrics(q);self.assertAlmostEqual(a['max_drawdown'],1/1.1-1);self.assertEqual(a['total'],0.)
        q.equity=[.9,.95,.99];self.assertAlmostEqual(independent_metrics(q)['max_drawdown'],-.1)
    def test_metrics_reject_missing_and_duplicate_marks(self):
        q=pd.DataFrame({'equity':[1.,np.nan]},index=pd.to_datetime(['2020-01-02','2020-01-03']))
        with self.assertRaises(ValueError):independent_metrics(q)
        q.equity=[1.,1.1];q.index=[q.index[0]]*2
        with self.assertRaises(ValueError):independent_metrics(q)
    def test_feature_missing_history_is_not_filled(self):
        p=np.exp(np.arange(253)*.001)
        for x in [p[:-1],np.where(np.arange(253)==100,np.nan,p)]:
            with self.assertRaises(ValueError):independent_features(x,p)
    def test_feature_ratios_and_constant_stock_scale(self):
        t=np.arange(253);p=np.exp(.001*t+.01*np.sin(t));m=np.exp(.0005*t+.005*np.cos(t));a=independent_features(p,m);b=independent_features(7*p,.125*m)
        self.assertAlmostEqual(a['mom12_1'],p[-22]/p[0]-1)
        for k in a:self.assertAlmostEqual(a[k],b[k],places=11)

if __name__=='__main__':unittest.main()
