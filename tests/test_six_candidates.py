"""Synthetic software checks only; investment evidence is the registered real-data run."""
import tempfile
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
import xgboost as xgb

from lab.six_models import (SPECS,equal_month_weights,query_weights,loss_labels,
    select_rank_rounds,fit_learner,score_learner)
from lab.six_candidates import blend_scores,fit_partner_gate
from tests.test_lambdamart_paths import fixture


def data(months):
    q=fixture(months)
    q['execution']=q.decision+pd.Timedelta(days=1)
    q['target']=q.target*.1
    p=pd.DataFrame({'.SPX':1.},index=pd.date_range(q.execution.min(),q.label_end.max(),freq='D'))
    return q,p


class SixCandidatesTests(unittest.TestCase):
    def test_month_and_query_weights_have_correct_units(self):
        q,_=data(25)
        w=query_weights(q,'2013-01-01')
        self.assertEqual(len(w),25)
        self.assertAlmostEqual(w.query_weight.iloc[-1]/w.query_weight.iloc[0],2.)
        self.assertAlmostEqual(w.query_weight.mean(),1.)
        uneven=q.drop(q.index[:7])
        row=equal_month_weights(uneven)
        totals=pd.Series(row,index=uneven.index).groupby(uneven.decision).sum()
        np.testing.assert_allclose(totals,totals.iloc[0],rtol=0,atol=1e-12)
        self.assertAlmostEqual(row.mean(),1.)
        with self.assertRaises(ValueError):query_weights(q,q.decision.max())

    def test_unknown_loss_outcome_stays_unknown(self):
        q,p=data(2)
        q.loc[q.index[0],'target']=np.nan
        y=loss_labels(q,p)
        self.assertTrue(np.isnan(y[0]))
        expected=q.target.iloc[1:].lt(-.1).to_numpy()
        np.testing.assert_array_equal(y[1:],expected)

    def test_actual_new_learners_reload_and_ignore_future_targets(self):
        q,p=data(8)
        cutoff=q.label_end.max()+pd.Timedelta(days=1)
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            for spec in (SPECS[0],SPECS[1],SPECS[2],SPECS[3],SPECS[5]):
                with self.subTest(model=spec['id']):
                    model,record=fit_learner(q,cutoff,folder,spec['id'],spec,p,rounds=5)
                    a=score_learner(model,q,record)
                    b=score_learner(model,q.assign(target=99999.,label_end=pd.Timestamp('2099-01-01')),record)
                    np.testing.assert_array_equal(a.prediction,b.prediction)
                    self.assertGreater(a.prediction.nunique(),1)
                    self.assertLess(pd.Timestamp(record['max_label_end']),pd.Timestamp(record['cutoff']))
                    if spec['family']=='rank':
                        native=json.loads(model.get_booster().save_config())
                        self.assertEqual(float(native['learner']['gradient_booster']['tree_train_param']['lambda']),spec['reg_lambda'])

    def test_recency_selector_receives_query_weights_and_unweighted_stopping(self):
        q,_=data(72)
        cutoff=q.label_end.max()+pd.Timedelta(days=1)
        original=xgb.XGBRanker.fit
        called=[]
        def checked(model,x,y,**kwargs):
            self.assertEqual(len(kwargs['sample_weight']),len(kwargs['group']))
            self.assertNotEqual(len(kwargs['sample_weight']),len(y))
            self.assertAlmostEqual(kwargs['sample_weight'].mean(),1.)
            np.testing.assert_array_equal(kwargs['sample_weight_eval_set'][1],np.ones(len(kwargs['eval_group'][1])))
            self.assertEqual(np.max(y),9)
            called.append(True)
            return original(model,x,y,**kwargs)
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(xgb.XGBRanker,'fit',checked):
                selected,info,curves=select_rank_rounds(q,cutoff,Path(directory),2024,SPECS[3])
            self.assertEqual(selected,1+np.argmax(curves['validation_1']['ndcg@10']))
            self.assertEqual(info['stopping_groups'],6)
            self.assertGreaterEqual(info['inner_groups'],60)
        self.assertEqual(len(called),1)

    def test_blend_keeps_cohort_and_fallback_is_exact_control(self):
        q,_=data(2)
        q=q.assign(model_id='control',fit_cutoff='2009-01-01',max_training_label_end='2008-12-01',bias=.5,contribution_mom1=.1)
        aux=q.assign(prediction=-q.prediction,model_id='aux')
        for mode in (SPECS[4]['id'],SPECS[5]['id']):
            a=blend_scores(q,aux,mode,False)
            np.testing.assert_array_equal(a.prediction,q.prediction)
            b=blend_scores(q,aux,mode,True)
            self.assertTrue(b.candidate_prediction.between(0,1).all())
            np.testing.assert_array_equal(b.prediction,b.candidate_prediction)
            self.assertNotIn('bias',b)
            self.assertNotIn('contribution_mom1',b)
            self.assertIn('control_bias',b)
            self.assertIn('control_contribution_mom1',b)
            np.testing.assert_array_equal(b.candidate_prediction,b.candidate_control_component+b.candidate_auxiliary_component)
            with self.assertRaises(ValueError):blend_scores(q,aux.iloc[:-1],mode,True)

    def test_partner_selection_rejects_unmatured_validation(self):
        q,_=data(12)
        q=q.assign(model_id='control',fit_cutoff='2009-01-01',max_training_label_end='2008-12-01')
        partners={SPECS[0]['id']:q.copy(),SPECS[1]['id']:q.copy()}
        cutoff=q.label_end.max()+pd.Timedelta(days=1)
        result=fit_partner_gate(q,partners,cutoff)
        self.assertEqual(result['partner'],SPECS[0]['id'])
        self.assertFalse(result['active'])
        with self.assertRaises(AssertionError):fit_partner_gate(q,partners,q.label_end.max())


if __name__=='__main__':unittest.main()
