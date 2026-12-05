import unittest
import numpy as np
import pandas as pd
from lab.research import split_history,fit_en,en_evidence,COMPACT,grade_targets

class ResearchTests(unittest.TestCase):
    def table(self):
        dates=pd.date_range('2010-01-31',periods=100,freq='ME')
        rng=np.random.default_rng(42)
        rows=[]
        for d in dates:
            for ticker in ['A','B','C']:
                f=rng.normal(size=len(COMPACT));rows.append(dict(decision=d,label_end=d+pd.Timedelta(days=35),ticker=ticker,target=f[0]*.01,**dict(zip(COMPACT,f))))
        return pd.DataFrame(rows)

    def test_purge_at_both_validation_and_outer_cutoffs(self):
        table=self.table();cutoff=table.decision.max()
        train,valid,available=split_history(table,cutoff)
        self.assertLess(train.label_end.max(),valid.decision.min())
        self.assertLess(available.label_end.max(),cutoff)
        self.assertEqual(valid.decision.nunique(),12)
        self.assertGreaterEqual(train.decision.nunique(),60)

    def test_future_outcomes_do_not_change_fit(self):
        table=self.table();cutoff=table.decision.iloc[-10]
        train=table.loc[table.label_end<cutoff];params=dict(alpha=.001,l1_ratio=.2)
        a,w=fit_en(train,params,cutoff);self.assertEqual(w,[])
        changed=table.copy();changed.loc[changed.label_end>=cutoff,COMPACT+['target']]=1000000
        b,_=fit_en(changed.loc[changed.label_end<cutoff],params,cutoff)
        np.testing.assert_array_equal(a.predict(train[COMPACT]),b.predict(train[COMPACT]))
        e=en_evidence(a,train,cutoff,params,'test')
        x=train[COMPACT].iloc[0].to_numpy();prediction=np.dot((x-e['scaler_mean'])/e['scaler_scale'],e['coef'])+e['intercept']
        self.assertAlmostEqual(prediction,a.predict(train[COMPACT].iloc[:1])[0])
        with self.assertRaises(AssertionError):fit_en(table,params,cutoff)

    def test_equal_labels_equal_grades(self):
        grades=grade_targets(pd.Series([1.,1.,2.,3.,4.,5.]))
        self.assertEqual(grades.iloc[0],grades.iloc[1]);self.assertTrue(grades.between(0,4).all())

    def test_ranker_grouped_future_isolation_and_saved_scores(self):
        from lab.research import fit_ranker
        import tempfile
        from pathlib import Path
        from xgboost import XGBRanker
        table=self.table();cutoff=table.decision.iloc[-10];train=table.loc[table.label_end<cutoff]
        a,w=fit_ranker(train,dict(max_depth=2),cutoff);self.assertEqual(w,[])
        b,_=fit_ranker(train.sample(frac=1,random_state=4),dict(max_depth=2),cutoff)
        np.testing.assert_array_equal(a.predict(train[COMPACT]),b.predict(train[COMPACT]))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'model.json';a.save_model(path);loaded=XGBRanker();loaded.load_model(path)
            np.testing.assert_array_equal(a.predict(train[COMPACT]),loaded.predict(train[COMPACT]))
        with self.assertRaises(AssertionError):fit_ranker(table,dict(max_depth=2),cutoff)
