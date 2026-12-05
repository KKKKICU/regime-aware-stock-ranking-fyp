"""Phase6: source scope, temporal identities and unchanged price/feature evidence."""
import json
from pathlib import Path
import unittest
import numpy as np
import pandas as pd
from lab.historical_identity import (resolve_source, source_id, security_id, reconcile_registration,
    reconstruct_membership, active_members, select_cohort, issuer_at, label_within_security, resolve_dated_relationship)


class HistoricalIdentityTests(unittest.TestCase):
    def row(self, **kw):
        return dict(market='sp500',ric='JCI.N',name='JOHNSON CONTROLS ORD',date='2015-12-31',file='source',sheet='base',row=163,**kw)

    def rule(self):
        return dict(market='sp500',raw_ric='JCI.N',snapshot_name='JOHNSON CONTROLS ORD',snapshot_date='2015-12-31',proposed_key='JCI.N^I16',status='APPROVED_DATED_KEY',evidence_id='dated_review')

    def test_jci_exact_name_and_date_only(self):
        rule=self.rule();r=self.row()
        self.assertEqual(resolve_source(r,[rule])['proposed_key'],'JCI.N^I16')
        self.assertEqual(resolve_source(dict(r,name='TYCO INTERNATIONAL PLC'),[rule])['proposed_key'],'JCI.N')
        self.assertEqual(resolve_source(dict(r,date='2018-12-31'),[rule])['proposed_key'],'JCI.N')

    def test_ambiguous_unreviewed_sibling_is_quarantined(self):
        r=dict(self.row(),name='TYCO INTERNATIONAL PLC')
        self.assertFalse(resolve_source(r,[self.rule()],{('sp500','2015-12-31','JCI.N')})['admitted'])

    def test_conflicting_or_duplicate_rules_fail_closed(self):
        r=self.rule()
        with self.assertRaises(ValueError):resolve_source(self.row(),[r,dict(r,proposed_key='OTHER')])
        with self.assertRaises(ValueError):resolve_source(self.row(),[r,r])

    def test_lilak_class_c_never_resolves_as_class_a(self):
        r=dict(self.row(),market='ndx',ric='LILAK.OQ',name='LIBERTY GLOBAL LILAC CL C ORD WI',date='2016-12-31')
        rule=dict(self.rule(),market='ndx',raw_ric='LILAK.OQ',snapshot_name=r['name'],snapshot_date=r['date'],proposed_key='LILAK.OQ^A18')
        self.assertEqual(resolve_source(r,[rule])['proposed_key'],'LILAK.OQ^A18')
        self.assertNotEqual(resolve_source(dict(r,ric='LILA.OQ'),[rule])['proposed_key'],'LILAK.OQ^A18')
        self.assertNotEqual(security_id('LILA.OQ^A18'),security_id('LILAK.OQ^A18'))

    def test_source_id_preserves_row_date_and_name(self):
        r=self.row();self.assertNotEqual(source_id(r),source_id(dict(r,row=328)))
        self.assertNotEqual(source_id(r),source_id(dict(r,date='2018-12-31')))

    def test_registration_resolves_before_cohort_filter(self):
        r=self.row();m=pd.DataFrame([dict(r,source_record_id=source_id(r),historical_security_id=security_id('JCI.N^I16'),**resolve_source(r,[self.rule()]))])
        reg=reconcile_registration(pd.DataFrame([r]),m)
        self.assertEqual(reg.proposed_key.iloc[0],'JCI.N^I16');self.assertEqual(reg.ric.iloc[0],'JCI.N')
        with self.assertRaises(ValueError):reconcile_registration(pd.DataFrame([dict(r,row=999)]),m)

    def test_duplicate_intentions_cannot_double_count(self):
        a=self.row();b=dict(a,row=164,name='SECOND ROW')
        rows=[dict(r,source_record_id=source_id(r),historical_security_id=security_id('X'),proposed_key='X',status='APPROVED_DATED_KEY',admitted=True,evidence_id='review') for r in (a,b)]
        q=reconcile_registration(pd.DataFrame([a,b]),pd.DataFrame(rows));self.assertFalse(q.admitted.any())
        with self.assertRaises(ValueError):reconcile_registration(pd.DataFrame([a,a]),pd.DataFrame(rows))

    def membership(self):
        ss=pd.DataFrame([dict(date='2020-01-01',proposed_key='A'),dict(date='2020-04-01',proposed_key='B')])
        ev=pd.DataFrame([dict(date='2020-02-01',ric='B',change='Joiner'),dict(date='2020-03-01',ric='A',change='Leaver')])
        return reconstruct_membership(ss,ev,'2020-04-01')[0]

    def test_membership_join_leave_half_open(self):
        q=self.membership();self.assertEqual(active_members(q,'2020-01-31'),{'A'})
        self.assertEqual(active_members(q,'2020-02-01'),{'A','B'});self.assertEqual(active_members(q,'2020-03-01'),{'B'})

    def test_later_snapshot_does_not_backdate_missing_join(self):
        ss=pd.DataFrame([dict(date='2020-01-01',proposed_key='A'),dict(date='2020-04-01',proposed_key='A'),dict(date='2020-04-01',proposed_key='B')])
        q,_=reconstruct_membership(ss,pd.DataFrame(columns=['date','ric','change']),'2020-04-01')
        self.assertNotIn('B',active_members(q,'2020-03-31'));self.assertIn('B',active_members(q,'2020-04-01'))

    def test_exchange_suffix_not_inferred_from_root(self):
        ss=pd.DataFrame([dict(date='2020-01-01',proposed_key='A.N')]);ev=pd.DataFrame([dict(date='2020-02-01',ric='A.OQ',change='Leaver')])
        q,issues=reconstruct_membership(ss,ev,'2020-03-01');self.assertIn('A.N',active_members(q,'2020-02-01'));self.assertIn('UNMATCHED_LEAVE',set(issues.issue))
        q,_=reconstruct_membership(ss,ev,'2020-03-01',[dict(date='2020-02-01',event_ric='A.OQ',target_ric='A.N')]);self.assertNotIn('A.N',active_members(q,'2020-02-01'))

    def test_identity_change_is_not_price_continuity(self):
        panel=pd.DataFrame(dict(decision=pd.to_datetime(['2020-01-31','2020-02-28']),ticker=['OLD','NEW'],target=[.1,.3],feature=[5.,9.]))
        reg=pd.DataFrame(dict(ric=['RAW'],proposed_key=['OLD'],admitted=[True]));interval=pd.DataFrame(dict(ric=['OLD'],join=pd.to_datetime(['2020-01-01']),leave=pd.to_datetime(['2020-02-01'])))
        q=select_cohort(panel,reg,interval)
        pd.testing.assert_frame_equal(q[panel.columns],panel.iloc[[0]])
        self.assertNotIn('NEW',set(q.ticker));self.assertNotIn('price',q.columns)

    def test_membership_violation_and_candidate_duplicate_fail(self):
        p=pd.DataFrame(dict(decision=pd.to_datetime(['2020-03-01']),ticker=['A']))
        reg=pd.DataFrame(dict(ric=['A'],proposed_key=['A'],admitted=[True]))
        with self.assertRaises(ValueError):select_cohort(p,reg,self.membership())
        with self.assertRaises(ValueError):select_cohort(pd.concat([p,p]),reg,self.membership())

    def test_unresolved_identity_not_replaced_or_backfilled(self):
        reg=pd.DataFrame(dict(ric=['A'],proposed_key=['A'],admitted=[False]));p=pd.DataFrame(dict(decision=pd.to_datetime(['2020-01-31']),ticker=['A'],target=[np.nan]))
        self.assertEqual(len(select_cohort(p,reg,self.membership())),0)
        self.assertTrue(select_cohort(p,reg,self.membership(),'proposed').target.isna().all())

    def test_dated_security_lookup_has_no_future_or_current_fallback(self):
        q=pd.DataFrame([dict(market='sp500',raw_ric='JCI.N',source_name='OLD JOHNSON',valid_from=pd.Timestamp('2015-12-31'),valid_to=pd.Timestamp('2016-09-06'),admitted=True,historical_security_id=security_id('JCI.N^I16'))])
        self.assertIsNone(resolve_dated_relationship(q,'sp500','JCI.N','OLD JOHNSON','2015-12-30'))
        self.assertEqual(resolve_dated_relationship(q,'sp500','JCI.N','OLD JOHNSON','2016-09-02'),security_id('JCI.N^I16'))
        self.assertIsNone(resolve_dated_relationship(q,'sp500','JCI.N','OLD JOHNSON','2016-09-06'))
        self.assertIsNone(resolve_dated_relationship(q,'sp500','JCI.N','TYCO','2016-01-04'))
        with self.assertRaises(ValueError):resolve_dated_relationship(pd.concat([q,q]),'sp500','JCI.N','OLD JOHNSON','2016-01-04')

    def association(self):
        return dict(cik=53669,approved=True,valid_from='2015-12-31',valid_to='2016-09-06',evidence_available='2015-11-18',document_verified=True)

    def test_sec_join_is_half_open_and_evidence_available(self):
        a=self.association();self.assertIsNone(issuer_at(a,'2015-12-30'));self.assertEqual(issuer_at(a,'2016-09-02'),53669);self.assertIsNone(issuer_at(a,'2016-09-06'))
        self.assertIsNone(issuer_at(dict(a,evidence_available='2016-01-05'),'2016-01-04'))

    def test_sec_unapproved_candidate_cik_never_falls_back(self):
        a=self.association();self.assertIsNone(issuer_at(dict(a,approved=False),'2016-01-04'));self.assertIsNone(issuer_at(dict(a,document_verified=False),'2016-01-04'))

    def test_outcome_gate_does_not_authorise_transition(self):
        self.assertFalse(label_within_security('2016-08-31','2016-10-03',['2016-09-06']))
        self.assertTrue(label_within_security('2016-07-29','2016-09-01',['2016-09-06']))
        self.assertFalse(label_within_security('2016-07-29',pd.NaT,[]))


class ActualHistoricalEvidenceTests(unittest.TestCase):
    def test_all_inherited_predecessor_rows_have_explicit_review(self):
        policy=json.loads(Path('reports/phase6/reconciliation_policy.json').read_text())
        for m in ('sp500','ndx'):
            q=json.loads(Path(f'artifacts/lseg_runs/20261008T045750866811Z/{m}/membership_reconciliation.json').read_text())
            for r in q['corrections']:self.assertIn(r['new'],policy['reviews'])
        self.assertFalse(policy['price_splicing_permitted']);self.assertFalse(policy['new_corporate_action_accounting_permitted'])

    def test_jci_and_lilak_actual_terminal_price_boundaries(self):
        p=pd.read_csv('artifacts/lseg_runs/20261008T045750866811Z/price_close_panel.csv.gz',index_col=0,parse_dates=True,usecols=lambda c:c in ('Unnamed: 0','JCI.N^I16','LILAK.OQ^A18'))
        self.assertEqual(str(p['JCI.N^I16'].dropna().index.max().date()),'2016-09-02')
        self.assertEqual(str(p['LILAK.OQ^A18'].dropna().index.max().date()),'2017-12-29')

    def test_additional_cb_dow_fti_dated_source_routes(self):
        rows=json.loads(Path('artifacts/lseg_runs/20261008T045750866811Z/sp500/membership_reconciliation.json').read_text())['corrections']
        for target in ('CB.N^A16','DOW.N^I17','FTI.N^A17'):
            r=next(x for x in rows if x['new']==target)
            rule=dict(market='sp500',raw_ric=r['old'],snapshot_name=r['name'],snapshot_date=r['date'],proposed_key=target,status='APPROVED_DATED_KEY',evidence_id='review')
            source=dict(self_source='real',market='sp500',ric=r['old'],name=r['name'],date=r['date'])
            self.assertEqual(resolve_source(source,[rule])['proposed_key'],target)
            self.assertNotEqual(resolve_source(dict(source,name='OTHER COMPANY'),[rule])['proposed_key'],target)

    def test_dd_predecessor_and_hst_duplicate_not_automatically_approved(self):
        p=json.loads(Path('reports/phase6/reconciliation_policy.json').read_text())['reviews']
        self.assertTrue(p['DD.N^I17']['status'].startswith('QUARANTINED'))
        self.assertTrue(p['HST.OQ']['status'].startswith('QUARANTINED'))

if __name__=='__main__':unittest.main()
