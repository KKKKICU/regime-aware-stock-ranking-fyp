"""Coverage policy checks; fixtures are synthetic, not new financial observations."""
import unittest
import numpy as np
import pandas as pd
from lab.historical_coverage import build_history,candidate_states,monthly_dates,label_bounds,label_path,identity_at
from lab.engine import feature_frame
from lab.research import COMPACT
from lab.data import sessions

class HistoricalCoverageTests(unittest.TestCase):
    def sample(self,partial=False,second=('B',)):
        ss=pd.DataFrame([dict(date='2020-01-01',proposed_key=k) for k in ('A','B')]+[dict(date='2020-04-01',proposed_key=k) for k in second])
        sm=pd.DataFrame([dict(date='2020-01-01',complete=True),dict(date='2020-04-01',complete=not partial)])
        ev=pd.DataFrame(columns=['date','ric','change'])
        intervals,issues,windows,_=build_history(ss,ev,sm,'2020-05-01')
        return ss,sm,intervals,issues,windows

    def test_partial_checkpoint_cannot_create_departure(self):
        ss,sm,q,issues,w=self.sample(True)
        s=candidate_states(q,ss,sm,'2020-04-01',w)
        self.assertTrue(s['A']['observed_member']);self.assertTrue(s['A']['membership_uncertain'])
        self.assertEqual(s['A']['membership_evidence'],'UNCONFIRMED_PARTIAL_SNAPSHOT')
        self.assertFalse(s['B']['membership_uncertain']);self.assertTrue(q.loc[q.ric.eq('A'),'leave'].isna().all())
        self.assertFalse(issues.issue.eq('DATED_SNAPSHOT_REMOVAL').any())

    def test_complete_checkpoint_removal_does_not_invent_earlier_exit(self):
        ss,sm,q,issues,w=self.sample()
        feb=candidate_states(q,ss,sm,'2020-02-28',w)
        self.assertTrue(feb['A']['observed_member']);self.assertTrue(feb['A']['membership_uncertain'])
        self.assertNotIn('A',candidate_states(q,ss,sm,'2020-04-01',w))
        self.assertEqual(len(issues),1)

    def test_partial_positive_addition_persists_without_an_invented_exit(self):
        ss,sm,q,_,w=self.sample(True,('B','C'))
        self.assertIn('C',candidate_states(q,ss,sm,'2020-05-01',w))
        self.assertTrue(q.loc[q.ric.eq('C'),'leave'].isna().all())

    def test_later_snapshot_addition_is_only_possible_before_observation(self):
        ss=pd.DataFrame([dict(date='2020-01-01',proposed_key='A'),dict(date='2020-04-01',proposed_key='A'),dict(date='2020-04-01',proposed_key='C')]);sm=pd.DataFrame([dict(date='2020-01-01',complete=True),dict(date='2020-04-01',complete=True)])
        q,_,w,_=build_history(ss,pd.DataFrame(columns=['date','ric','change']),sm,'2020-05-01')
        early=candidate_states(q,ss,sm,'2020-02-28',w)['C']
        self.assertFalse(early['observed_member']);self.assertTrue(early['membership_uncertain'])
        self.assertTrue(candidate_states(q,ss,sm,'2020-04-01',w)['C']['observed_member'])

    def test_unmatched_leave_preserves_unknown_join(self):
        ss=pd.DataFrame([dict(date='2020-01-01',proposed_key='A')]);sm=pd.DataFrame([dict(date='2020-01-01',complete=True)])
        ev=pd.DataFrame([dict(date='2020-03-02',ric='B',change='Leaver')]);q,issues,w,_=build_history(ss,ev,sm,'2020-05-01')
        self.assertFalse(candidate_states(q,ss,sm,'2020-02-28',w)['B']['observed_member'])
        self.assertNotIn('B',candidate_states(q,ss,sm,'2020-03-02',w));self.assertEqual(issues.issue.iloc[0],'UNMATCHED_LEAVE')

    def test_join_leave_dates_remain_half_open(self):
        ss=pd.DataFrame([dict(date='2020-01-01',proposed_key='A')]);sm=pd.DataFrame([dict(date='2020-01-01',complete=True)])
        ev=pd.DataFrame([dict(date='2020-02-03',ric='B',change='Joiner'),dict(date='2020-03-02',ric='B',change='Leaver')]);q,_,w,_=build_history(ss,ev,sm,'2020-05-01')
        self.assertNotIn('B',candidate_states(q,ss,sm,'2020-01-31',w));self.assertIn('B',candidate_states(q,ss,sm,'2020-02-03',w));self.assertNotIn('B',candidate_states(q,ss,sm,'2020-03-02',w))

    def test_nasdaq_anchor_is_not_backdated_to_friday(self):
        d=monthly_dates('2016-12-31','2017-02-01');self.assertEqual(d.tolist(),[pd.Timestamp('2017-01-31')])
        self.assertEqual(monthly_dates('2015-12-31','2016-01-31')[0],pd.Timestamp('2015-12-31'))

    def test_no_month_end_after_source_cutoff(self):
        d=monthly_dates('2026-08-01','2026-10-01');self.assertEqual(d[-1],pd.Timestamp('2026-09-30'))

    def test_label_uses_next_execution_closes_not_month_end_closes(self):
        a,b=label_bounds('2026-08-31');self.assertEqual(a,pd.Timestamp('2026-09-01'));self.assertEqual(b,pd.Timestamp('2026-10-01'))

    def test_missing_interior_label_price_is_not_an_available_label(self):
        idx=sessions('2020-01-02','2020-03-02');p=pd.DataFrame({'A':100.,'.SPX':100.},index=idx)
        self.assertTrue(label_path(p,'A',idx[0],idx[-1])[0]);p.at[idx[10],'A']=np.nan
        self.assertFalse(label_path(p,'A',idx[0],idx[-1])[0]);self.assertFalse(label_path(p,'A',idx[0],pd.Timestamp('2020-04-01'))[0])

    def test_missing_price_rule_is_separate_from_identity_evidence(self):
        ss=pd.DataFrame([dict(proposed_key='OLD',date='2020-01-01',status='QUARANTINED_MISSING_EXACT_PRICE',admitted=False,file='f',sheet='s',row=4)]);ev=pd.DataFrame(columns=['ric','change','date'])
        available,_,legacy,_=identity_at('OLD',pd.Timestamp('2020-02-01'),ss,ev)
        self.assertTrue(available);self.assertFalse(legacy)

    def test_identity_quarantine_and_future_rows_never_fall_back(self):
        ss=pd.DataFrame([dict(proposed_key='A',date='2020-04-01',status='QUARANTINED_RAW_RIC_COLLISION',admitted=False,file='f',sheet='s',row=4)]);ev=pd.DataFrame(columns=['ric','change','date'])
        self.assertFalse(identity_at('A',pd.Timestamp('2020-02-01'),ss,ev)[0]);self.assertFalse(identity_at('A',pd.Timestamp('2020-05-01'),ss,ev)[0])

    def test_all_eight_features_keep_existing_complete_case_gate(self):
        idx=sessions('2018-01-01','2020-01-01');t=np.arange(len(idx));p=pd.DataFrame({'.SPX':100*np.exp(.001*t+.01*np.sin(t)),'A':50*np.exp(.002*t+.02*np.sin(t/3))},index=idx);date=idx[300]
        q=feature_frame(p,date,benchmark='.SPX');self.assertTrue(np.isfinite(q.loc['A',COMPACT]).all())
        future=p.copy();future.loc[future.index>date]=np.nan;pd.testing.assert_frame_equal(q,feature_frame(future,date,benchmark='.SPX'))
        p.at[idx[299],'A']=np.nan;self.assertNotIn('A',feature_frame(p,date,benchmark='.SPX').index)

if __name__=='__main__':unittest.main()
