import unittest,tempfile,json,copy
from pathlib import Path
import numpy as np,pandas as pd
from lab.interpretation import selected_mean,shortlist
from lab.prospective_guard import validate_packet,register_packet,ROLES
from lab.lambdamart_paths import sha

class InterpretationTests(unittest.TestCase):
    def test_unknown_selected_target_is_not_replaced_by_eleventh(self):
        q=pd.DataFrame({'ticker':[f'S{i}' for i in range(12)],'prediction':np.arange(12),'target':np.arange(12,dtype=float)});q.loc[11,'target']=np.nan;self.assertTrue(np.isnan(selected_mean(q)));self.assertEqual(len(shortlist(q)),10)
    def test_score_path_difference_is_algebra_not_cagr(self):
        old=.02;opportunity=.015;expanded=.023;self.assertAlmostEqual((opportunity-old)+(expanded-opportunity),expanded-old)
    def packet(self,tmp):
        tmp=Path(tmp);files={}
        for role in ROLES:
            p=tmp/(role+'.csv');p.write_text('fixture only')
            if role=='predictions':pd.DataFrame({'ticker':[f'S{i}' for i in range(10)],'prediction':np.arange(10),'decision_at':'2026-11-30T21:15:00Z'}).to_csv(p,index=False)
            files[role]={'path':str(p),'sha256':sha(p)}
        p=Path(files['verification']['path']);p.write_text(json.dumps({'status':'VERIFIED','input_hashes':{k:v['sha256'] for k,v in files.items() if k not in ('verification','predictions')},'fixture_not_research_data':True}));files['verification']['sha256']=sha(p)
        return dict(decision_at='2026-11-30T21:15:00Z',execution_at='2026-12-01T21:00:00Z',ingested_at='2026-11-30T21:16:00Z',max_feature_available_at='2026-11-30T21:00:00Z',max_training_label_end='2026-11-01T21:00:00Z',price_last_session='2026-11-30',membership_through='2026-11-30',actions_through='2026-11-30',return_units_verified=True,identity_verified=True,membership_verified=True,actions_verified=True,files=files)
    def test_only_fixture_preflight_passes_with_complete_evidence(self):
        with tempfile.TemporaryDirectory() as t:self.assertEqual(validate_packet(self.packet(t),'2026-11-30T21:20:00Z'),[])
    def test_past_execution_and_user_backdate_are_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=self.packet(t);p['recorded_at']='2026-11-30';errors=validate_packet(p,'2026-12-02T21:20:00Z');self.assertIn('caller_recorded_time_or_outcome_forbidden',errors);self.assertIn('execution_not_future_at_recording',errors)
    def test_decision_before_close_and_non_close_execution_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=self.packet(t);p['decision_at']='2026-11-30T18:00:00Z';p['execution_at']='2026-12-01T18:00:00Z';e=validate_packet(p,'2026-11-30T22:00:00Z');self.assertIn('decision_before_market_close',e);self.assertIn('execution_not_next_session_close',e)
    def test_stale_coverage_future_features_and_labels_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=self.packet(t);p.update(price_last_session='2026-10-06',membership_through='2026-10-01',max_feature_available_at='2026-12-01T10:00Z',max_training_label_end='2026-11-30T21:15Z');e=validate_packet(p,'2026-11-30T21:20Z');self.assertIn('prices_not_at_decision_session',e);self.assertIn('membership_through_stale',e);self.assertIn('feature_available_after_cutoff',e);self.assertIn('unmatured_training_label',e)
    def test_hash_changes_and_unverified_units_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=self.packet(t);Path(p['files']['prices']['path']).write_text('changed');p['return_units_verified']=False;e=validate_packet(p,'2026-11-30T21:20Z');self.assertIn('prices_missing_or_hash_mismatch',e);self.assertIn('return_units_verified_not_verified',e)
    def test_outcomes_in_prediction_file_rejected_even_if_hash_updated(self):
        with tempfile.TemporaryDirectory() as t:
            p=self.packet(t);f=Path(p['files']['predictions']['path']);q=pd.read_csv(f);q['target']=.1;q.to_csv(f,index=False);p['files']['predictions']['sha256']=sha(f);self.assertIn('predictions_schema_or_cutoff_invalid',validate_packet(p,'2026-11-30T21:20Z'))
    def test_verification_cannot_belong_to_other_snapshot(self):
        with tempfile.TemporaryDirectory() as t:
            p=self.packet(t);f=Path(p['files']['verification']['path']);q=json.loads(f.read_text());q['input_hashes']['prices']='other';f.write_text(json.dumps(q));p['files']['verification']['sha256']=sha(f);self.assertIn('verification_not_bound_to_inputs',validate_packet(p,'2026-11-30T21:20Z'))
    def test_public_registration_cannot_take_a_backdated_clock(self):
        with tempfile.TemporaryDirectory() as t:
            p=self.packet(t);p['recorded_at']='2020-01-01'
            with self.assertRaises(ValueError):register_packet(p,Path(t)/'packets')
            self.assertFalse((Path(t)/'packets').exists())
    def test_feature_carry_does_not_bridge_missing_calendar_month(self):
        from lab.interpretation import financial_refresh_counts
        q=pd.DataFrame({'decision':pd.to_datetime(['2020-12-31','2021-01-29','2021-03-31','2021-04-30']),'ratio':[1.,1.,1.,2.]});self.assertEqual(financial_refresh_counts(q,'ratio'),dict(adjacent_observed_pairs=2,unchanged=1))
    def test_source_alias_requires_exact_historical_name_and_date(self):
        from lab.cohort_identity_audit import name_qualified_key
        c=[dict(type='predecessor_name_reconciliation',old='JCI.N',new='JCI.N^I16',name='OLD JOHNSON',date='2015-12-31')]
        self.assertEqual(name_qualified_key('JCI.N','OLD JOHNSON','2015-12-31',c),'JCI.N^I16');self.assertEqual(name_qualified_key('JCI.N','TYCO','2015-12-31',c),'JCI.N');self.assertEqual(name_qualified_key('JCI.N','OLD JOHNSON','2020-12-31',c),'JCI.N')
    def test_conflicting_source_alias_is_not_guessed(self):
        from lab.cohort_identity_audit import name_qualified_key
        a=dict(type='predecessor_name_reconciliation',old='A',new='OLD_A',name='Alpha',date='2020-01-01')
        with self.assertRaises(ValueError):name_qualified_key('A','Alpha','2020-01-01',[a,dict(a,new='OTHER')])
