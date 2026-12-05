import unittest,json
import numpy as np
import pandas as pd
from lab.data import sessions
from lab.engine import feature_frame
from lab.availability import partial_features,fit,INDICATORS
from lab.research import COMPACT,grade_targets,split_history
from lab.exit_replay import reconcile_events
from lab.exit_sensitivity import fallback_events

class AvailabilityReplayTests(unittest.TestCase):
    def prices(self):
        ix=sessions('2022-01-03','2024-03-01');rng=np.random.default_rng(19)
        return pd.DataFrame({s:100*np.exp(np.cumsum(rng.normal(0,.01,len(ix)))) for s in ['OLD','NEW','.SPX']},index=ix)
    def test_complete_case_formula_reproduction(self):
        p=self.prices();d=p.index[-1];a=feature_frame(p,d,'.SPX',['OLD']);b=partial_features(p,d,['OLD']);np.testing.assert_array_equal(a[COMPACT],b[COMPACT])
    def test_no_future_price_leakage(self):
        p=self.prices();d=p.index[-22];a=partial_features(p,d,['OLD']);p.loc[p.index>d,'OLD']*=30;pd.testing.assert_frame_equal(a,partial_features(p,d,['OLD']))
    def test_short_history_nan_indicators(self):
        p=self.prices();p.loc[p.index[:-30],'NEW']=np.nan;f=partial_features(p,p.index[-1],['NEW']).iloc[0]
        self.assertTrue(f.rankable_B);self.assertFalse(f.rankable_A);self.assertTrue(np.isnan(f.mom12_1));self.assertEqual(f.has_mom12_1,0);self.assertEqual(f.has_mom1,1)
    def test_insufficient_mom1_not_rankable(self):
        p=self.prices();p.loc[p.index[:-10],'NEW']=np.nan;self.assertFalse(partial_features(p,p.index[-1],['NEW']).iloc[0].rankable_B)
    def test_gap_not_imputed(self):
        p=self.prices();p.loc[p.index[-2],'OLD']=np.nan;f=partial_features(p,p.index[-1],['OLD']).iloc[0];self.assertFalse(f.rankable_B)
    def test_pre_membership_prices_allowed_no_selection_before_join(self):
        from lab.engine import ranking
        from lab.lseg import Membership
        p=self.prices();join=p.index[-2];m=Membership(pd.DataFrame([dict(ric='OLD',join=join,leave=None)]),p.index[0],p.index[-1]);self.assertTrue(ranking(p,p.index[-3],m,'.SPX').empty);self.assertIn('OLD',ranking(p,join,m,'.SPX').index)
    def test_native_missing_grouped_fit_default_directions(self):
        rows=[]
        for date in pd.date_range('2020-01-31',periods=6,freq='ME'):
            for i in range(20):rows.append(dict(decision=date,label_end=date+pd.Timedelta(days=1),ticker=str(i),target=float(i),**{f:(float(i) if i%3 else np.nan) for f in COMPACT}))
        t=pd.DataFrame(rows);model=fit(t,COMPACT,{'max_depth':2},'2021-01-01');pred=model.predict(t[COMPACT]);self.assertTrue(np.isfinite(pred).all())
        dump=json.loads(model.get_booster().get_dump(dump_format='json')[0]);self.assertIn('missing',dump)
        other=fit(t.sample(frac=1,random_state=4),COMPACT,{'max_depth':2},'2021-01-01');np.testing.assert_array_equal(pred,other.predict(t[COMPACT]))
    def test_grades_ties_and_order(self):
        x=pd.Series([0,0,1,2,3,4,5,6,7,8]);g=grade_targets(x);self.assertEqual(g.iloc[0],g.iloc[1]);self.assertTrue(g.is_monotonic_increasing);self.assertTrue(g.between(0,4).all())
    def test_fallback_not_primary(self):
        with self.assertRaises(ValueError):fallback_events('primary')
        self.assertEqual({e.ric for e in fallback_events('empirical_nasdaq_55')},{'SBNY.OQ^C23','SIVB.OQ^C23'})
    def test_independent_event_reconciliation_rejects_tamper(self):
        from lab.engine import simulate
        from tests.test_exit_accounting import ExitAccountingTests
        helper=ExitAccountingTests();p,s=helper.fixture();event=helper.event(cash=12);p.loc['2024-02-15':,'OLD']=np.nan;j=[];d,t=simulate(p,s,10,exit_events=[event],exit_journal=j)
        reconcile_events(p,d,t,10,[event],j);j[0]['cash_received']+=1
        with self.assertRaises(AssertionError):reconcile_events(p,d,t,10,[event],j)
    def test_fit_rejects_unmatured_labels(self):
        rows=[dict(decision=pd.Timestamp('2020-01-31'),label_end=pd.Timestamp('2020-03-02'),ticker=str(i),target=float(i),**{f:float(i) for f in COMPACT}) for i in range(10)]
        with self.assertRaises(AssertionError):fit(pd.DataFrame(rows),COMPACT,{'max_depth':2},'2020-03-02')
    def test_purged_split_keeps_month_groups_and_mature_labels(self):
        rows=[]
        for d in pd.date_range('2010-01-31',periods=90,freq='ME'):
            for i in range(10):rows.append(dict(decision=d,label_end=d+pd.Timedelta(days=32),ticker=str(i),target=float(i)))
        train,valid,available=split_history(pd.DataFrame(rows),'2017-07-31')
        self.assertTrue(train.groupby('decision').size().eq(10).all());self.assertTrue(valid.groupby('decision').size().eq(10).all())
        self.assertLess(train.label_end.max(),valid.decision.min());self.assertLess(valid.label_end.max(),pd.Timestamp('2017-07-31'))
        self.assertFalse(set(train.decision)&set(valid.decision))
    def test_saved_schedule_replay_deterministic_with_event(self):
        from lab.engine import simulate
        from tests.test_exit_accounting import ExitAccountingTests
        helper=ExitAccountingTests();p,s=helper.fixture();event=helper.event(cash=12);p.loc['2024-02-15':,'OLD']=np.nan
        loaded=json.loads(json.dumps(s,default=str))
        for row in loaded:
            for key in ['decision','execution']:row[key]=pd.Timestamp(row[key])
        a,at=simulate(p,s,10,exit_events=[event]);b,bt=simulate(p,loaded,10,exit_events=[event])
        pd.testing.assert_frame_equal(a,b);pd.testing.assert_frame_equal(at,bt)
