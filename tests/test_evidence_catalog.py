import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np
import pandas as pd
from lab.evidence_catalog import (load_catalog,validate_catalog,within,resource_bytes,digest,
    comparison_frame,comparable,curve_frame,read_frame,CATALOG,SEAL)
ROOT=Path(__file__).resolve().parents[1]

class EvidenceCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.catalog=load_catalog(ROOT);cls.studies={s['id']:s for s in cls.catalog['studies']}
    def test_registered_sources_all_hash_match(self):
        count=0
        for s in self.catalog['studies']:
            for a in s['resources']+s['comparisons']+list(s['curves'].values()):
                resource_bytes(ROOT,a);count+=1
                if a.get('label')=='Saved run manifest':self.assertNotEqual(json.loads(resource_bytes(ROOT,a)).get('status'),'FAILED',s['id'])
            for version in s['data_versions']:self.assertTrue((ROOT/version).exists(),version)
        self.assertGreater(count,500)
    def test_metadata_axes_are_not_test_based_prediction_certificates(self):
        for s in self.catalog['studies']:
            self.assertFalse(s['certified_total_return'])
            self.assertNotIn(s['assessment']['ranking'],['Verified','Accurate'])
            self.assertIn('no outcomes',s['assessment']['prospective'])
        for mutation in ['duplicate','predictive','certificate']:
            obj=copy.deepcopy(self.catalog)
            if mutation=='duplicate':obj['studies'].append(obj['studies'][0])
            if mutation=='predictive':obj['studies'][0]['assessment']['ranking']='99% investment confidence'
            if mutation=='certificate':obj['studies'][0]['certified_total_return']=True
            with self.assertRaises(ValueError):validate_catalog(obj)
    def test_inventory_seal_detects_changes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/CATALOG).parent.mkdir(parents=True)
            (root/CATALOG).write_bytes((ROOT/CATALOG).read_bytes());(root/SEAL).write_bytes((ROOT/SEAL).read_bytes())
            load_catalog(root);(root/CATALOG).write_text('{}')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):load_catalog(root)
    def test_live_resource_tamper_missing_and_path_escape(self):
        with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as external:
            root=Path(d);p=root/'data.csv';p.write_text('x\n1\n');a={'path':'data.csv','sha256':digest(p)}
            self.assertIn(b'1',resource_bytes(root,a));p.write_text('x\n2\n')
            with self.assertRaisesRegex(ValueError,'changed'):resource_bytes(root,a)
            p.unlink()
            with self.assertRaises(FileNotFoundError):resource_bytes(root,a)
            for path in ['../escape','/tmp/escape']:
                with self.assertRaises(ValueError):within(root,path)
            (root/'outside').symlink_to(external,target_is_directory=True)
            with self.assertRaises(ValueError):within(root,'outside/secret')
    def test_blocked_cases_retained_and_not_annualised(self):
        s=self.studies['FINANCIAL-ORIGINAL'];q=comparison_frame(ROOT,s,s['comparisons'][0]);blocked=q[q.status.ne('COMPLETE')]
        self.assertEqual(len(blocked),18)
        for c in ['total','cagr','max_drawdown','terminal_wealth','total_cost']:self.assertTrue(blocked[c].isna().all(),c)
        self.assertEqual(len(q),78)
        for r in blocked.to_dict('records'):
            peer=q[q.comparison_context.eq(r['comparison_context'])]
            self.assertTrue(peer.status.eq('COMPLETE').any(),'Blocked row separated from same declared period')
    def test_cohort_sensitivity_and_cost_scopes_never_pool(self):
        a=self.studies['EA-ORIGINAL'];b=self.studies['FINANCIAL-EXPANDED'];c=self.studies['WBA-SENSITIVITY-ORIGINAL']
        qa=comparison_frame(ROOT,a,a['comparisons'][0]);qb=comparison_frame(ROOT,b,b['comparisons'][0]);qc=comparison_frame(ROOT,c,c['comparisons'][0])
        self.assertEqual(set(qa.evidence_scope),{'original_primary'});self.assertEqual(set(qb.evidence_scope),{'expanded_primary'})
        self.assertEqual(set(qc.evidence_scope),{'original_right_writeoff_sensitivity'})
        self.assertFalse(comparable(a,qa.iloc[0].comparison_context,b,qb.iloc[0].comparison_context))
        self.assertFalse(comparable(a,qa.iloc[0].comparison_context,c,qc.iloc[0].comparison_context))
        for _,group in qa.groupby('comparison_context'):
            self.assertEqual(group.bps.nunique(),1);self.assertEqual(group.market.nunique(),1)
        self.assertFalse(comparable(a,'same dates 10bps',a,'same dates 25bps'))
    def test_mixed_asset_and_period_scopes_do_not_merge(self):
        s=self.studies['PHASE4'];q=comparison_frame(ROOT,s,s['comparisons'][0])
        for _,g in q.groupby('comparison_context'):
            self.assertEqual(g.market.nunique(),1);self.assertEqual(g.scope.nunique(),1)
            self.assertLessEqual(g.start.nunique(),1);self.assertLessEqual(g.end.nunique(),1)
    def test_prefix_is_exact_saved_path_without_extrapolation(self):
        s=self.studies['FINANCIAL-ORIGINAL'];key,a=next((k,a) for k,a in s['curves'].items() if a['prefix'])
        raw=read_frame(ROOT,a);q=curve_frame(ROOT,s,key)
        self.assertEqual(len(raw),len(q));self.assertEqual(pd.Timestamp(raw.date.iloc[-1]),q.index[-1])
        np.testing.assert_array_equal(raw.equity,q.equity)
        expected=q.equity/q.equity.cummax().clip(lower=1)-1
        np.testing.assert_array_equal(q.display_drawdown,expected)
        self.assertIsNone(curve_frame(ROOT,s,'unknown scenario'))
    def test_every_registered_comparison_parses(self):
        for s in self.catalog['studies']:
            for a in s['comparisons']:
                q=comparison_frame(ROOT,s,a);self.assertGreater(len(q),0,s['id'])
                if a['kind']=='portfolio':
                    for row in q.to_dict('records'):
                        if row['status']=='COMPLETE' and row['scenario_key'] in s['curves']:
                            curve=curve_frame(ROOT,s,row['scenario_key'])
                            self.assertAlmostEqual(curve.equity.iloc[-1],row['terminal_wealth'],places=9)
                            self.assertEqual(str(curve.index[0].date()),row['start'])
                            self.assertEqual(str(curve.index[-1].date()),row['end'])
    def test_prospective_record_has_no_synthetic_returns(self):
        s=self.studies['PROSPECTIVE'];self.assertFalse(s['comparisons']);self.assertFalse(s['curves'])
        self.assertEqual(s['assessment']['prospective'],'Not started; no outcomes')

if __name__=='__main__':unittest.main()
