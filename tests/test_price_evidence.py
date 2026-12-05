"""Price factors are not share conversions; ranking and liquidation gates differ."""
import unittest
import numpy as np
import pandas as pd
from lab.price_evidence import verify_pairs,ranking_gate

class PriceEvidenceTests(unittest.TestCase):
    def sample(self):
        pairs=pd.DataFrame(dict(security_id=['S']*3,ric=['RIC']*3,date=['2020-01-02','2020-01-15','2020-02-03'],adjusted=[12.5]*3,unadjusted=[100.,25.,12.5],adjusted_currency=['USD']*3,unadjusted_currency=['USD']*3,vintage=['2020-02-05']*3))
        e=pd.DataFrame(dict(security_id=['S']*2,event_id=['SPLIT1','SPLIT2'],effective_date=['2020-01-10','2020-02-01'],price_factor=[.25,.5],adjustment_type=['CCH']*2,applied=[True]*2,rescinded=[False]*2,estimated=[False]*2))
        c={'S':dict(complete_history=True,coverage_start='2020-01-01',coverage_end='2020-02-05',vintage='2020-02-05')}
        return pairs,e,c

    def test_factors_apply_only_to_prices_before_each_event(self):
        q,e,c=self.sample();out=verify_pairs(q,e,c);np.testing.assert_allclose(out.event_product,[.125,.5,1.])
        self.assertFalse(out.share_quantity_certified.any());self.assertTrue(out.legal_share_factor.isna().all())

    def test_latest_factor_alone_cannot_rebuild_full_history(self):
        q,e,c=self.sample()
        with self.assertRaises(ValueError):verify_pairs(q,e.iloc[[1]],c)

    def test_pricing_only_factor_does_not_manufacture_legal_shares(self):
        q,e,c=self.sample();e.loc[1,['price_factor','adjustment_type']]=[.8,'RPO'];q['adjusted']=[20.,20.,20.];q.loc[2,'unadjusted']=20.
        out=verify_pairs(q,e,c);self.assertEqual(out.pricing_only_events.tolist(),[1,1,0]);self.assertFalse(out.share_quantity_certified.any())

    def test_empty_ledger_requires_explicit_complete_history(self):
        q,e,c=self.sample();q['adjusted']=q.unadjusted
        self.assertEqual(len(verify_pairs(q,e.iloc[:0],c)),3)
        c['S']['complete_history']=False
        with self.assertRaises(ValueError):verify_pairs(q,e.iloc[:0],c)

    def test_events_after_price_window_but_before_export_still_matter(self):
        q,e,c=self.sample();q=q.iloc[[0]];out=verify_pairs(q,e,c);self.assertEqual(out.event_product.iloc[0],.125)
        c['S']['coverage_end']='2020-01-02'
        with self.assertRaises(ValueError):verify_pairs(q,e,c)

    def test_no_missing_or_nonpositive_quotes(self):
        q,e,c=self.sample()
        for value in (0.,-1.,np.nan):
            bad=q.copy();bad.loc[0,'unadjusted']=value
            with self.assertRaises(ValueError):verify_pairs(bad,e,c)

    def test_duplicate_events_and_security_rows_fail(self):
        q,e,c=self.sample()
        with self.assertRaises(ValueError):verify_pairs(q,pd.concat([e,e.iloc[[0]]]),c)
        with self.assertRaises(ValueError):verify_pairs(pd.concat([q,q.iloc[[0]]]),e,c)

    def test_currency_and_export_vintage_must_match(self):
        q,e,c=self.sample();q.loc[0,'adjusted_currency']='GBp'
        with self.assertRaises(ValueError):verify_pairs(q,e,c)
        q,e,c=self.sample();q.loc[0,'vintage']='2020-02-04'
        with self.assertRaises(ValueError):verify_pairs(q,e,c)
        q,e,c=self.sample();q[['adjusted_currency','unadjusted_currency']]=''
        with self.assertRaises(ValueError):verify_pairs(q,e,c)

    def test_estimated_rescinded_unknown_status_and_future_events_fail(self):
        for field,value in [('estimated',True),('rescinded',True),('applied',False),('estimated','False')]:
            q,e,c=self.sample();e[field]=e[field].astype(object);e.at[0,field]=value
            with self.assertRaises(ValueError):verify_pairs(q,e,c)
        q,e,c=self.sample();e.loc[1,'effective_date']='2020-02-06'
        with self.assertRaises(ValueError):verify_pairs(q,e,c)

    def test_no_cross_class_or_unknown_adjustment_substitution(self):
        q,e,c=self.sample();e.loc[0,'security_id']='CLASS_A'
        with self.assertRaises(ValueError):verify_pairs(q,e,c)
        q,e,c=self.sample();e.loc[0,'adjustment_type']='UNKNOWN'
        with self.assertRaises(ValueError):verify_pairs(q,e,c)

    def ranking(self):
        r={k:True for k in ('identity_verified','membership_verified','features_available','label_convention_verified','label_quotes_verified','same_claim_verified','chronology_verified')}
        return dict(r,label_start='2020-01-02',label_end='2020-02-03',unresolved_transition='2021-01-01')

    def test_later_liquidation_does_not_invalidate_earlier_valid_label(self):
        self.assertEqual(ranking_gate(self.ranking()),[])

    def test_unresolved_transition_inside_label_stays_blocked(self):
        r=self.ranking();r['unresolved_transition']='2020-02-01';self.assertIn('unresolved_transition_inside_label',ranking_gate(r))

    def test_unverified_adjustment_or_future_feature_blocks_ranking(self):
        r=self.ranking();r['label_convention_verified']=False;r['features_available']=False
        self.assertEqual(ranking_gate(r),['features_available','label_convention_verified'])
        r=self.ranking();r['chronology_verified']=False;self.assertIn('chronology_verified',ranking_gate(r))

    def test_unknown_event_date_cannot_be_silently_ignored(self):
        q,e,c=self.sample();e.loc[0,'effective_date']=None
        with self.assertRaises(ValueError):verify_pairs(q,e,c)

    def test_unknown_coverage_bounds_and_empty_security_are_rejected(self):
        q,e,c=self.sample();c['S']['coverage_end']=None
        with self.assertRaises(ValueError):verify_pairs(q,e,c)
        q,e,c=self.sample();q.loc[0,'ric']=''
        with self.assertRaises(ValueError):verify_pairs(q,e,c)

    def test_unresolved_transition_at_label_start_is_not_waived(self):
        r=self.ranking();r['unresolved_transition']=r['label_start'];self.assertIn('unresolved_transition_inside_label',ranking_gate(r))

    def test_invalid_label_dates_are_not_passed(self):
        r=self.ranking();r['label_end']=pd.NaT;self.assertIn('invalid_label_interval',ranking_gate(r))

if __name__=='__main__':unittest.main()
