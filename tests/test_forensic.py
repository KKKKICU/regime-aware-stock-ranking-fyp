import ast,inspect,unittest
import numpy as np
import pandas as pd
from lab import forensic as f

class ForensicTests(unittest.TestCase):
    def test_states_exclude_future_prices(self):
        ix=pd.bdate_range('2020-01-01',periods=400);p=pd.Series(np.exp(np.arange(400)*.001),index=ix);d=ix[300];before=f.states(p,d);p.loc[p.index>d]*=100;self.assertEqual(before,f.states(p,d))
    def test_thresholds_are_fixed_not_test_fitted(self):
        source=inspect.getsource(f.states);self.assertNotIn('quantile',source);self.assertNotIn('median',source);self.assertIn('v>=.20',source);self.assertIn('dd>=.10',source)
    def test_ic_keeps_natural_negative_direction(self):
        rows=[]
        for d in [pd.Timestamp('2020-01-31'),pd.Timestamp('2020-02-28')]:
            for i in range(20):rows.append(dict(decision=d,execution=d+pd.Timedelta(days=3),label_end=d+pd.Timedelta(days=33),target=-i,**{x:i for x in f.COMPACT}))
        q=f.monthly_ic(pd.DataFrame(rows));self.assertEqual(len(q),16);self.assertTrue(q.n_stocks.eq(20).all());np.testing.assert_allclose(q.rank_ic,-1)
    def test_ic_rejects_mixed_horizons_inside_query(self):
        t=pd.DataFrame([dict(decision=pd.Timestamp('2020-01-31'),execution=pd.Timestamp('2020-02-03'),label_end=pd.Timestamp(d),target=i,**{x:i for x in f.COMPACT}) for i,d in enumerate(['2020-03-02','2020-04-01'])])
        with self.assertRaises(AssertionError):f.monthly_ic(t)
    def test_no_fitting_calls(self):
        tree=ast.parse(inspect.getsource(f));names=[n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)];self.assertFalse(set(names)&{'fit','train','fit_transform','partial_fit'})
    def test_wealth_gap_assignment_reconciles(self):
        ix=pd.to_datetime(['2024-02-01','2024-03-01','2024-04-01']);d=pd.DataFrame({'equity':[.99,1.08,1.20],'contrib_COST':[-.01,-.01,0],'contrib_X':[0,.1009090909090909,.1111111111111111]},index=ix);z=f.wealth_periods(d,ix.to_numpy());self.assertAlmostEqual(z.contribution.sum(),.20);self.assertAlmostEqual(z.query("period==1 and security=='COST'").contribution.sum(),-.0099)
    def test_hash_guard_detects_prediction_change(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as d:
            p=Path(d)/'predictions.csv';p.write_text('1');before=f.hashes([p]);p.write_text('2');self.assertNotEqual(before,f.hashes([p]))

    def test_label_horizon_reconstruction_uses_spx_and_execution_endpoints(self):
        dates=pd.to_datetime(['2024-01-31','2024-02-01','2024-03-01'])
        prices=pd.DataFrame({'X':[1.,100.,120.],'.SPX':[1.,200.,210.]},index=dates)
        panel=pd.DataFrame([dict(decision=dates[0],execution=dates[1],label_end=dates[2],ticker='X',target=.15)])
        self.assertLess(f.verify_labels(panel,prices),1e-12)
        panel['target']=.2
        with self.assertRaises(AssertionError):f.verify_labels(panel,prices)
