"""Synthetic regression fixtures, never research-price substitutes."""
import unittest
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from lab.learned_downside import absolute_labels,market_features,allocation_exposure,choose_head,fit_head


class LearnedDownsideTests(unittest.TestCase):
    def test_absolute_stock_loss_not_relative_underperformance_and_unknown_retained(self):
        dates=pd.to_datetime(['2024-01-02','2024-02-01']);prices=pd.DataFrame({'A':[100,89.],'.SPX':[100,80.]},index=dates)
        table=pd.DataFrame(dict(decision=[pd.Timestamp('2023-12-29')]*2,ticker=['A','A'],
            execution=[dates[0]]*2,label_end=[dates[1]]*2,target=[.09,np.nan]))
        q=absolute_labels(table,prices)
        self.assertAlmostEqual(q.absolute_return.iloc[0],-.11)
        self.assertEqual(q.loss_label.iloc[0],1.)
        self.assertTrue(np.isnan(q.loss_label.iloc[1]))

    def test_breadth_is_current_members_only_and_future_invariant(self):
        dates=pd.bdate_range('2020-01-01',periods=300);d=dates[260]
        prices=pd.DataFrame({'.SPX':np.arange(300)+100.,'A':np.arange(300)+10.,
            'B':np.arange(300)+100.,'NONMEMBER':np.arange(300)[::-1]+1.},index=dates)
        prices.loc[dates[200],'B']=np.nan
        class Members:
            def members(self,date):return {'A','B','ABSENT'}
        q=market_features(prices,[d],Members());self.assertEqual(q.breadth200.iloc[0],1.)
        self.assertEqual(q.breadth_observed.iloc[0],1);self.assertEqual(q.breadth_missing.iloc[0],2)
        changed=prices.copy();changed.loc[changed.index>d]*=100
        pd.testing.assert_frame_equal(q,market_features(changed,[d],Members()))

    def test_risk_rule_is_bounded_and_pause_restoration_are_explicit(self):
        self.assertEqual(allocation_exposure(.05,.1),1)
        self.assertAlmostEqual(allocation_exposure(.15,.1),.5)
        self.assertEqual(allocation_exposure(.25,.1),0)
        self.assertEqual(allocation_exposure(.08,.1),1)
        for p,b in [(np.nan,.1),(.2,0),(-.1,.1),(1.1,.1)]:
            with self.assertRaises(ValueError):allocation_exposure(p,b)

    def test_bad_validation_cannot_force_policy_activation(self):
        dates=pd.date_range('2020-01-31',periods=12,freq='ME');rows=[]
        for h in ['H0','H1']:
            for d in dates:
                for k in range(10):rows.append(dict(head=h,decision=d,loss_label=float(k==0),probability=.9,prior=.1))
        result=choose_head(pd.DataFrame(rows))
        self.assertFalse(result['active']);self.assertIsNone(result['head']);self.assertEqual(result['fixed_exposure'],1)

    def test_market_head_must_improve_both_proper_scores(self):
        rows=[]
        for h,p in [('H0',.3),('H1',.2)]:
            for d in pd.date_range('2020-01-31',periods=12,freq='ME'):
                for k in range(10):
                    y=float(k<2);rows.append(dict(head=h,decision=d,loss_label=y,
                        probability=1-p if y else p,prior=.2))
        result=choose_head(pd.DataFrame(rows));self.assertTrue(result['active']);self.assertEqual(result['head'],'H1')

    def test_fit_rejects_boundary_labels_before_preprocessing(self):
        train=pd.DataFrame(dict(decision=[pd.Timestamp('2020-01-31')],label_end=[pd.Timestamp('2020-03-02')],loss_label=[1.],mom1=[0.]))
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError,'unmatured'):
                fit_head(train,'2020-03-02',['mom1'],Path(folder)/'x.joblib','test','test')


if __name__=='__main__':unittest.main()
