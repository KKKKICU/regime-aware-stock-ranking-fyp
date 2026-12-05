import tempfile,unittest
from pathlib import Path
import numpy as np
import pandas as pd
from lab.phase2 import COMPACT,IDS,mature,fit,predict,estimator,diagnostic

class Phase2Tests(unittest.TestCase):
    def frame(self):
        rng=np.random.default_rng(42);n=96
        q=pd.DataFrame(rng.normal(size=(n,8)),columns=COMPACT)
        q['decision']=np.repeat(pd.to_datetime(['2020-01-31','2020-02-28','2020-03-31']),32)
        q['label_end']=q.decision+pd.Timedelta(days=32)
        q['ticker']=[str(i) for i in range(n)];q['target']=q.mom1*.1+rng.normal(0,.01,n)
        return q
    def test_strict_maturity_and_unknown(self):
        q=self.frame();q.loc[0,'target']=np.nan
        boundary=q.label_end.iloc[-1];r=mature(q,boundary)
        self.assertTrue(r.label_end.lt(boundary).all());self.assertFalse(r.target.isna().any())
        self.assertNotIn('0',set(r.ticker))
    def test_duplicate_rejected(self):
        q=self.frame()
        with self.assertRaises(ValueError):mature(pd.concat([q,q.iloc[:1]]),'2021-01-01')
    def test_native_and_analytical_family_inference(self):
        q=self.frame()
        with tempfile.TemporaryDirectory() as tmp:
            for name in IDS:
                payload,record=fit(q,'2021-01-01',name,Path(tmp)/name/'m.joblib')
                np.testing.assert_allclose(predict(payload,q),predict(payload,q,True),rtol=1e-10,atol=1e-10)
                poisoned=q.assign(target=999,label_end=pd.Timestamp('2099-01-01'))
                np.testing.assert_array_equal(predict(payload,q,True),predict(payload,poisoned,True))
                with self.assertRaises(ValueError):fit(q,'2021-01-01',name,Path(tmp)/name/'m.joblib')
    def test_future_labels_cannot_change_fit(self):
        q=self.frame();cutoff=pd.Timestamp('2020-04-01');poison=q.copy()
        poison.loc[poison.label_end.ge(cutoff),'target']=999
        with tempfile.TemporaryDirectory() as tmp:
            a,_=fit(q,cutoff,'P2_RIDGE',Path(tmp)/'a.joblib');b,_=fit(poison,cutoff,'P2_RIDGE',Path(tmp)/'b.joblib')
            np.testing.assert_array_equal(predict(a,q),predict(b,q))
    def test_no_random_validation_or_unbounded_network(self):
        p=estimator('P2_MLP').get_params()
        self.assertFalse(p['early_stopping']);self.assertFalse(p['shuffle'])
        self.assertEqual(p['hidden_layer_sizes'],(16,));self.assertEqual(p['max_iter'],100)
    def test_unknown_selected_outcome_does_not_replace_holding(self):
        q=self.frame().iloc[:32].copy();q['prediction']=np.arange(32);q['target']=np.arange(32,dtype=float)
        q.loc[q.index[-1],'target']=np.nan;q['model']='fixture'
        result=diagnostic(q)
        self.assertEqual(result['unknown'],1)
        self.assertEqual(result['selected_mean_relative_return'],26.)
