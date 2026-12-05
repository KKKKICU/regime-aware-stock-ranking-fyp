import unittest
import numpy as np,pandas as pd
from lab.data import sessions
from lab.exit_accounting import SecurityExit,ExitBook
from lab.engine import simulate,EvaluationError
from lab.exit_replay import reconcile_events
from lab.recommendation_reliability import decision_indicators,past_median
from lab.followup_features import REJECT

class ReliabilityFollowupTests(unittest.TestCase):
    def test_ea_contract_cash_is_next_session_conversion_not_trade(self):
        dates=sessions('2026-07-31','2026-09-01');p=pd.DataFrame({'EA':209.7,'SPY':100.},index=dates);p.loc['2026-08-05':,'EA']=np.nan;s=[dict(decision=pd.Timestamp('2026-07-31'),execution=pd.Timestamp('2026-08-03'),top=['EA'],eligible=['EA']),dict(decision=pd.Timestamp('2026-08-31'),execution=pd.Timestamp('2026-09-01'),top=[],eligible=[])]
        e=SecurityExit('EA','2026-08-04','cash',cash=210.,phase='after_close',resolved=True,source='fixture:verified contractual notice',unit_basis='USD per common share');j=[];d,t=simulate(p,s,10,exit_events=[e],exit_journal=j);self.assertEqual(j[0]['date'],pd.Timestamp('2026-08-05'));self.assertAlmostEqual(d.at[pd.Timestamp('2026-08-04'),'equity'],1/1.001);self.assertAlmostEqual(d.equity.iloc[-1],210/209.7/1.001);self.assertEqual(len(t),1);self.assertEqual(j[0]['transaction_cost'],0.);self.assertAlmostEqual(j[0]['cash_received'],210/209.7/1.001);reconcile_events(p,d,t,10,[e],j)
    def test_wba_missing_contingent_value_keeps_primary_blocked(self):
        dates=sessions('2025-07-31','2025-09-02');p=pd.DataFrame({'WBA':11.98,'SPY':100.},index=dates);p.loc['2025-08-28':,'WBA']=np.nan;s=[dict(decision=pd.Timestamp('2025-07-31'),execution=pd.Timestamp('2025-08-01'),top=['WBA'],eligible=['WBA']),dict(decision=pd.Timestamp('2025-08-29'),execution=pd.Timestamp('2025-09-02'),top=[],eligible=[])]
        with self.assertRaises(EvaluationError):simulate(p,s,0)
        sensitivity=SecurityExit('WBA','2025-08-28','cash',cash=11.45,resolved=True,source='fixture sensitivity',unit_basis='RIGHT OMITTED;not primary full consideration');d,_=simulate(p,s,0,exit_events=[sensitivity]);self.assertAlmostEqual(d.equity.iloc[-1],11.45/11.98)
    def test_contingent_right_cannot_be_enabled_as_unsupported_type(self):
        with self.assertRaises(ValueError):ExitBook([SecurityExit('WBA','2025-08-28','unvalued_right',cash=11.45,resolved=True,source='fixture',unit_basis='unknown right')])
    def fixture(self):
        from lab.financial_features import FEATURES
        rng=np.random.default_rng(2);dates=pd.bdate_range('2019-01-01',periods=190);names=[f'S{i:02}' for i in range(20)];p=pd.DataFrame(np.exp(np.cumsum(rng.normal(0,.01,(190,21)),axis=0)),index=dates,columns=names+['SPY']);q=pd.DataFrame({'ticker':names,'prediction':np.arange(20),'mom12_1':rng.normal(size=20),'decision':dates[150],'target':rng.normal(size=20)})
        for f in FEATURES:q[f]=rng.normal(size=20)
        return p,q
    def test_indicators_ignore_future_prices_and_realised_labels(self):
        p,q=self.fixture();a,_=decision_indicators(q,q,p,'SPY');p.loc[p.index>q.decision.iloc[0]]*=1e9;q['target']=1e9;b,_=decision_indicators(q,q,p,'SPY');self.assertEqual(a,b)
    def test_margin_is_invariant_to_positive_score_rescaling(self):
        p,q=self.fixture();a,_=decision_indicators(q,q,p,'SPY');q.prediction=q.prediction*30+100;b,_=decision_indicators(q,q,p,'SPY');self.assertAlmostEqual(a['margin'],b['margin']);self.assertEqual(a['agreement'],b['agreement'])
    def test_tied_margin_and_weight_concentration_controls(self):
        p,q=self.fixture();q.prediction=0.;a,n=decision_indicators(q,q,p,'SPY');self.assertEqual(a['margin'],0.);self.assertEqual(n,sorted(q.ticker)[:10]);self.assertEqual(a['equal_weight_hhi'],.1)
    def test_update_threshold_requires_six_matured_observations(self):
        q=pd.DataFrame({'decision':pd.date_range('2020-01-01',periods=9,freq='MS'),'label_end':pd.date_range('2020-03-01',periods=9,freq='MS'),'update_stability':np.arange(9)/10});a,end,n=past_median(q,'update_stability','2020-10-01');self.assertEqual(n,7);self.assertLess(end,pd.Timestamp('2020-10-01'));q.loc[q.label_end.ge('2020-10-01'),'update_stability']=1e8;b,_,_=past_median(q,'update_stability','2020-10-01');self.assertEqual(a,b);self.assertTrue(np.isnan(past_median(q,'update_stability','2020-08-01')[0]))
    def test_known_ambiguous_securities_are_not_automatic_fuzzy_approvals(self):
        for ric in ('JCI.N','DIS.N','LILAK.OQ','LVNTA.OQ^C18','QVCGA.OQ^D26'):self.assertIn(ric,REJECT)
    def test_registered_extension_matches_original_deduplicated_hash_rule(self):
        import hashlib
        from lab.followup_data import ROOT
        sample=pd.read_csv(ROOT/'extension_sample.csv');snap=pd.read_csv('data/lseg/snapshots/66d5c0c2d8af723b0ad2/membership_snapshots.csv')
        for market,date in [('sp500','2015-12-31'),('ndx','2016-12-31')]:
            q=snap.loc[snap.market.eq(market)&snap.date.eq(date)].drop_duplicates('ric');q=q.assign(key=q.ric.map(lambda ric:hashlib.sha256(f'phase5-sec-v1|{market}|{ric}'.encode()).hexdigest())).sort_values('key').iloc[32:48];z=sample.loc[sample.market.eq(market)];self.assertEqual(len(z),16);self.assertEqual(z.ric.nunique(),16);self.assertEqual(z.ric.tolist(),q.ric.tolist())
    def test_primary_overlay_never_silently_zeros_wba_right(self):
        from lab.followup_events import event_overlay,EA,WBA
        primary=event_overlay();self.assertIn(EA,{e.ric for e in primary});self.assertNotIn(WBA,{e.ric for e in primary});ea=next(e for e in primary if e.ric==EA);self.assertEqual(ea.cash,210.);self.assertEqual(ea.phase,'after_close');sensitivity=next(e for e in event_overlay(True) if e.ric==WBA);self.assertIn('SENSITIVITY',sensitivity.event_id);self.assertIn('writeoff',sensitivity.unit_basis)
