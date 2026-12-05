"""Temporal/model tests on synthetic fixtures, never portfolio evidence."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from lab.lambdamart_paths import (COMPACT,add_relative_features,apply_trust,confidence,
    fit_fixed,fit_trust_policy,grades,matrix,score,select_rounds,stopping_split)
from lab.momentum_anchor import momentum_prior
from lab.research import grade_targets


def fixture(months=12):
    rng = np.random.default_rng(42)
    rows=[]
    for date in pd.date_range('2010-01-31',periods=months,freq='ME'):
        for i in range(20):
            values=dict(zip(COMPACT,rng.normal(size=len(COMPACT))))
            rows.append(dict(decision=date,label_end=date+pd.Timedelta(days=25),
                ticker=f'T{i:02d}',target=values['mom12_1']-.2*values['mom1'],**values))
    q=pd.DataFrame(rows)
    q['momentum_margin']=momentum_prior(q)
    q['base_margin']=q.momentum_margin
    q['learned_correction']=q.mom1*.05
    q['prediction']=q.base_margin+q.learned_correction
    q['model']='anchor_fixture'
    return add_relative_features(q)


class LambdaPathsTests(unittest.TestCase):
    def test_training_grades_preserve_ties_and_control(self):
        values=pd.Series(np.arange(100,dtype=float))
        pd.testing.assert_series_equal(grades(values,5),grade_targets(values))
        self.assertEqual(grades(values,10).eq(9).sum(),10)
        self.assertEqual(grades(values,5).eq(4).sum(),20)
        values.iloc[1]=values.iloc[0]
        self.assertEqual(grades(values,10).iloc[0],grades(values,10).iloc[1])

    def test_relative_cohorts_ignore_outcomes_and_future_months(self):
        q=fixture(3)
        first=add_relative_features(q)
        changed=add_relative_features(q.assign(target=9999.))
        pd.testing.assert_frame_equal(matrix(first,'relative'),matrix(changed,'relative'))
        extended=add_relative_features(pd.concat([q,fixture(4).query('decision > @q.decision.max()')]))
        pd.testing.assert_frame_equal(matrix(first,'relative').reset_index(drop=True),
            matrix(extended.iloc[:len(q)],'relative').reset_index(drop=True))

    def test_relative_ranks_computed_before_missing_labels_are_removed(self):
        q=fixture(1).sort_values('mom12_1').copy()
        q.loc[q.index[-1],'target']=np.nan
        full=add_relative_features(q)
        kept=full.dropna(subset=['target'])
        reranked=add_relative_features(kept)
        self.assertNotEqual(kept.relative_mom12_1.iloc[0],reranked.relative_mom12_1.iloc[0])
        self.assertEqual(matrix(kept,'relative').mom12_1.iloc[0],full.relative_mom12_1.iloc[0])

    def test_nested_stopping_leaves_independent_outer_validation(self):
        q=fixture(72)
        boundary=q.label_end.max()+pd.Timedelta(days=10)
        inner,stopping=stopping_split(q,boundary)
        self.assertGreaterEqual(inner.decision.nunique(),60)
        self.assertEqual(stopping.decision.nunique(),6)
        self.assertLess(inner.label_end.max(),stopping.decision.min())
        self.assertLess(stopping.label_end.max(),boundary)
        with tempfile.TemporaryDirectory() as directory:
            chosen,info,history=select_rounds(q,boundary,Path(directory),2024)
            self.assertEqual(chosen,np.argmax(history['validation_1']['ndcg@10'])+1)
            self.assertLessEqual(chosen,300)
            spec=dict(id='S2_early_stop',grades=5,representation='raw')
            model,record=fit_fixed(q,boundary,Path(directory),'refit',spec,chosen)
            self.assertEqual(model.get_booster().num_boosted_rounds(),chosen)

    def test_native_relative_model_uses_processed_features_and_ignores_targets(self):
        q=fixture(6)
        spec=dict(id='relative_fixture',grades=5,representation='relative')
        with tempfile.TemporaryDirectory() as directory:
            model,record=fit_fixed(q,'2012-01-01',Path(directory),'relative',spec,20)
            observed=score(model,q,record).prediction
            np.testing.assert_array_equal(observed,score(model,q.assign(target=-999.),record).prediction)
            self.assertGreater(observed.nunique(),1)

    def test_trust_policies_apply_exact_correction_and_handle_zero_gap(self):
        q=fixture(1)
        np.testing.assert_array_equal(apply_trust(q,'prior_only',0).prediction,q.base_margin)
        np.testing.assert_array_equal(apply_trust(q,'full_correction',0).prediction,q.prediction)
        np.testing.assert_allclose(apply_trust(q,'half_correction',0).prediction,
                                   q.base_margin+.5*q.learned_correction)
        constant=q.assign(prediction=1.)
        self.assertEqual(confidence(constant)['normalized_gap'],0.)
        np.testing.assert_array_equal(apply_trust(constant,'margin_gate',0).prediction,q.base_margin)

    def test_trust_policy_fit_requires_matured_months_and_inference_ignores_future(self):
        q=fixture(12)
        cutoff=q.label_end.max()+pd.Timedelta(days=1)
        choice=fit_trust_policy(q,cutoff)
        self.assertEqual(choice['validation_groups'],12)
        self.assertEqual(len(choice['attempts']),4)
        one=apply_trust(q,choice['policy'],choice['threshold'])
        two=apply_trust(q.assign(target=-999.),choice['policy'],choice['threshold'])
        np.testing.assert_array_equal(one.prediction,two.prediction)
        bad=q.copy()
        bad.loc[bad.index[-1],'label_end']=cutoff
        with self.assertRaises(ValueError):
            fit_trust_policy(bad,cutoff)


if __name__=='__main__':
    unittest.main()
