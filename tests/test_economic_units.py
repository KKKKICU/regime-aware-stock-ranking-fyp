"""Legal-share versus normalized-price accounting; passing fixtures are not source certification."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
import numpy as np
import pandas as pd
from lab.economic_units import UnitEvidence,normalized_consideration,guarded_event,study_status
from lab.exit_accounting import ExitBook
from lab.lambdamart_paths import sha


class EconomicUnitTests(unittest.TestCase):
    def fixture(self,tmp):
        path=Path(tmp)/'FIXTURE.txt';path.write_text('SYNTHETIC WORKFLOW FIXTURE;NOT ACTUAL ECONOMIC UNIT EVIDENCE')
        prices=pd.DataFrame({'OLD':[50.,np.nan, np.nan],'NEW':[np.nan,80/3,27.]},index=pd.to_datetime(['2017-12-29','2018-01-02','2018-01-03']))
        terms=dict(event_id='FIXTURE_ONLY',predecessor='OLD',predecessor_class='C',successor='NEW',successor_class='C',kind='mixed',cash_per_legal_share=10.,cash_currency='USD',stock_ratio=.5,effective_date='2017-12-29',phase='after_close',last_predecessor_mark='2017-12-29',first_successor_mark='2018-01-02',legal_terms_verified=True,complete_consideration=True,unvalued_rights=False,source_path=str(path),source_sha256=sha(path),source_url='fixture://not-real-market-evidence')
        pre=UnitEvidence('OLD','C','2017-12-29','2017-12-29',2.,'USD',str(path),sha(path),True)
        post=UnitEvidence('NEW','C','2018-01-02','2018-01-02',3.,'USD',str(path),sha(path),True)
        return terms,pre,post,prices

    def test_raw_split_requires_shares_but_continuous_series_does_not(self):
        raw=normalized_consideration(0,4,1,1);adjusted=normalized_consideration(0,4,4,1)
        self.assertEqual(raw['ratio'],4);self.assertEqual(adjusted['ratio'],1)
        self.assertEqual(raw['ratio']*50/200,1);self.assertEqual(adjusted['ratio']*50/50,1)
        self.assertEqual(4*50/50-1,3)  # Deliberately wrong double application produces +300%.

    def test_legal_wealth_invariant_under_different_stored_unit_scales(self):
        for kp,ks in [(1,1),(4,1),(2,3),(.7,1.8)]:
            v=normalized_consideration(10,.5,kp,ks);stored_units=7*kp
            self.assertAlmostEqual(stored_units*v['cash']+stored_units*v['ratio']*(80/ks),7*(10+.5*80))

    def test_unit_guard_integrates_existing_atomic_event_book(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t);event=guarded_event(terms,pre,post,p);book=ExitBook([event]);j,c,pnl,used=book.apply(p.index[1],p.index[0],{'OLD':2},0,p)
            self.assertEqual(j,{'NEW':1.5});self.assertEqual(c,10.);self.assertAlmostEqual(c+j['NEW']*p.NEW.iloc[1],50.)
            self.assertEqual(used,{'OLD'});self.assertEqual(book.journal[0]['transaction_cost'],0.)
            j2,c2,_,used2=book.apply(p.index[2],p.index[1],j,c,p);self.assertEqual(j2,j);self.assertEqual(c2,c);self.assertEqual(used2,set())

    def test_absent_factor_does_not_default_to_one(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            for value in (None,0.,-1.,float('nan'),float('inf')):
                with self.assertRaises(ValueError):guarded_event(terms,replace(pre,stored_units_per_legal_share=value),post,p)
            with self.assertRaises(ValueError):guarded_event(terms,None,post,p)

    def test_unapproved_factor_is_rejected_even_if_number_plausible(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            with self.assertRaises(ValueError):guarded_event(terms,replace(pre,approved=False),post,p)

    def test_class_c_cannot_use_class_a_certificate(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            with self.assertRaises(ValueError):guarded_event(terms,pre,replace(post,share_class='A'),p)
            with self.assertRaises(ValueError):guarded_event(terms,replace(pre,ric='OTHER'),post,p)

    def test_factor_scope_does_not_backdate_or_extend(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            with self.assertRaises(ValueError):guarded_event(terms,replace(pre,valid_from='2018-01-02'),post,p)
            with self.assertRaises(ValueError):guarded_event(terms,pre,replace(post,valid_to='2017-12-29'),p)

    def test_changed_evidence_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t);Path(pre.evidence_path).write_text('changed')
            with self.assertRaises(ValueError):guarded_event(terms,pre,post,p)

    def test_no_forward_filled_or_nonpositive_successor(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            for value in (np.nan,0.,-1.):
                q=p.copy();q.loc[p.index[1],'NEW']=value
                with self.assertRaises(ValueError):guarded_event(terms,pre,post,q)

    def test_cannot_choose_later_convenient_successor_mark(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            with self.assertRaises(ValueError):guarded_event(dict(terms,first_successor_mark='2018-01-03'),pre,post,p)

    def test_cannot_convert_before_legal_after_close_event(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            with self.assertRaises(ValueError):guarded_event(dict(terms,first_successor_mark='2017-12-29'),pre,post,p)

    def test_cash_and_quote_currency_require_explicit_compatibility(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            with self.assertRaises(ValueError):guarded_event(terms,pre,replace(post,currency='GBP'),p)
            with self.assertRaises(ValueError):guarded_event(dict(terms,cash_currency='GBP'),pre,post,p)

    def test_unvalued_right_does_not_become_a_cash_only_primary(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            with self.assertRaises(ValueError):guarded_event(dict(terms,unvalued_rights=True),pre,post,p)
            with self.assertRaises(ValueError):guarded_event(dict(terms,complete_consideration=False),pre,post,p)

    def test_string_approval_and_undeclared_residual_assets_fail_closed(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            with self.assertRaises(ValueError):guarded_event(terms,replace(pre,approved='False'),post,p)
            with self.assertRaises(ValueError):guarded_event(dict(terms,legal_terms_verified='False'),pre,post,p)
            q=dict(terms);q.pop('unvalued_rights')
            with self.assertRaises(ValueError):guarded_event(q,pre,post,p)

    def test_missing_exchange_session_does_not_justify_later_mark(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t);p=p.drop(pd.Timestamp('2018-01-02'))
            with self.assertRaises(ValueError):guarded_event(dict(terms,first_successor_mark='2018-01-03'),pre,replace(post,valid_from='2018-01-03',valid_to='2018-01-03'),p)

    def test_unknown_class_and_boolean_factor_are_not_certificates(self):
        with tempfile.TemporaryDirectory() as t:
            terms,pre,post,p=self.fixture(t)
            with self.assertRaises(ValueError):guarded_event(dict(terms,predecessor_class=''),replace(pre,share_class=''),post,p)
            with self.assertRaises(ValueError):guarded_event(terms,replace(pre,stored_units_per_legal_share=True),post,p)

    def test_price_only_study_does_not_require_financial_issuer_gate(self):
        e={'A':'PASS','B':'PASS','C':'BLOCKED','D':'AWAITING_EVIDENCE'}
        self.assertEqual(study_status(['A','B'],e),'VALID_WITHIN_DECLARED_SCOPE')
        self.assertEqual(study_status(['A','B','C'],e),'BLOCKED')
        self.assertEqual(study_status(['A','B','D'],e),'AWAITING_EVIDENCE')

    def test_conditional_is_not_pass_and_missing_gate_is_error(self):
        self.assertEqual(study_status(['A','B'],{'A':'CONDITIONAL','B':'PASS'}),'CONDITIONAL')
        with self.assertRaises(ValueError):study_status(['A','B'],{'A':'PASS'})

class ActualLiLACRegressionTests(unittest.TestCase):
    def test_actual_class_c_terms_do_not_activate_unknown_price_units(self):
        from lab.economic_audit import terms,RUN
        t=terms();self.assertEqual((t['predecessor_class'],t['successor_class'],t['stock_ratio']),('C','C',1.))
        self.assertFalse(t['enabled']);self.assertEqual(t['effective_date'],'2017-12-29')
        p=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
        self.assertTrue(np.isfinite(p.at[pd.Timestamp('2018-01-02'),'LILAK.OQ']))
        with self.assertRaisesRegex(ValueError,'unit evidence'):guarded_event(t,None,None,p)

    def test_original_vendor_class_a_conflict_is_preserved(self):
        p=pd.read_csv('data/historical_security/v1/3d26b58ab056199bc30e/reference_and_action_evidence.csv')
        q=p.loc[p.kind.eq('action')&p.ric.eq('LILAK.OQ^A18')]
        self.assertEqual(len(q),1);self.assertIn('Class A',q.iloc[0].value2)

if __name__=='__main__':unittest.main()
