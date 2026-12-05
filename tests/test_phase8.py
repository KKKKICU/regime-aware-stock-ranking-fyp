"""Bounded remediation regressions;no model fitting or market-data fixtures invented."""
import inspect,json,unittest
from pathlib import Path
import pandas as pd,numpy as np
from packaging.requirements import Requirement
from streamlit.testing.v1 import AppTest
from lab.research_labels import (strategy_label,display_frame,has_proxy,E2_QUALIFICATION,ARCHIVE_QUALIFICATION,RETURN_QUALIFICATION)
ROOT=Path(__file__).resolve().parents[1]

class Phase8RemediationTests(unittest.TestCase):
    def test_display_corrections_preserve_source_ids_and_numeric_values(self):
        source=pd.DataFrame({'strategy':['frozen_L0_E2_semivariance','exact_portfolio','momentum'],'total':[.2,-.1,np.nan],'scenario_key':['raw1','raw2','raw3']});before=source.copy(deep=True);shown=display_frame(source)
        pd.testing.assert_frame_equal(source,before);pd.testing.assert_series_equal(shown.total,source.total);pd.testing.assert_series_equal(shown.scenario_key,source.scenario_key)
        self.assertIn('co-moment proxy',shown.strategy.iloc[0]);self.assertEqual(shown.strategy.iloc[1],'exact_portfolio');self.assertTrue(has_proxy(source));self.assertFalse(has_proxy(shown))
    def test_proxy_and_exact_are_not_relabelled_as_same_model(self):
        self.assertIn('not exact portfolio downside',E2_QUALIFICATION)
        self.assertEqual(strategy_label('exact_downside'),'exact_downside')
        self.assertEqual(strategy_label('momentum'),'momentum')
        self.assertIn('not independently certified',RETURN_QUALIFICATION)
    def test_dependency_constraints_exclude_incompatible_mlp_environments(self):
        for filename in ['requirements.txt','requirements-ml.txt']:
            values=[Requirement(line) for line in (ROOT/filename).read_text().splitlines() if line.startswith('scikit-learn')];self.assertEqual(len(values),1)
            spec=values[0].specifier;self.assertNotIn('1.6.1',spec);self.assertIn('1.7.0',spec)
        from sklearn.neural_network import MLPRegressor
        self.assertIn('sample_weight',inspect.signature(MLPRegressor.fit).parameters)
    def test_ranking_gate_rejects_unknown_without_requiring_later_liquidation(self):
        from lab.baseline_readiness import ranking_gate
        keys=ranking_gate({});proof={k:True for k in keys}
        proof['later_liquidation_verified']=False
        self.assertEqual(ranking_gate(proof),[])
        proof['return_convention_supported']=None
        self.assertEqual(ranking_gate(proof),['return_convention_supported'])
        proof['return_convention_supported']='True'
        self.assertEqual(ranking_gate(proof),['return_convention_supported'])
    def test_original_ir_hash_contract_is_distinct_from_current_dataset(self):
        from lab.baseline_readiness import IR_EXPECTED
        self.assertEqual(set(IR_EXPECTED),{'sp500_stocks.csv','sp500_companies.csv'})
        self.assertTrue(all(len(v)==64 for v in IR_EXPECTED.values()))
    def app(self,study=None,dataset='S&P 500 historical'):
        a=AppTest.from_file(str(ROOT/'app.py'));a.session_state['dataset']=dataset
        if study:a.session_state['evidence_workspace']=True;a.session_state['evidence_study']=study
        a.run(timeout=60);self.assertFalse(a.exception,[e.message for e in a.exception]);return a
    def test_return_qualifier_visible_without_changing_default_metrics(self):
        for dataset in ['S&P 500 historical','Nasdaq-100 historical','Fixed sample (exploratory)']:
            a=self.app(dataset=dataset);self.assertTrue(any(RETURN_QUALIFICATION==x.value for x in a.caption));self.assertTrue(a.title)
    def test_archive_tables_are_explicitly_not_matched_leaderboards(self):
        for study in ['LEGACY-FIXED','LEARNED-DOWNSIDE','PIT-DEFAULT']:
            a=self.app(study);self.assertTrue(any(x.value==ARCHIVE_QUALIFICATION for x in a.info),study)
            self.assertFalse(any('Comparisons stay within' in x.value for x in a.caption))
    def test_proxy_warning_displayed_for_actual_phase3_source(self):
        a=self.app('PHASE3');self.assertTrue(any(x.value==E2_QUALIFICATION for x in a.info));self.assertFalse(any(x.value==ARCHIVE_QUALIFICATION for x in a.info))
    def test_legacy_source_and_research_artifacts_unchanged(self):
        from lab.evidence_catalog import digest
        m=json.loads((ROOT/'artifacts/operational_research/20261027T043105271005Z/manifest.json').read_text())
        self.assertEqual(digest(ROOT/'lab/lseg_ui.py'),m['final_ui_sha256'])
        # Byte-exact archived source/model/data checks remain independent of new display labels.
        frozen=json.loads((ROOT/'artifacts/phase6c/20261113T112952258758Z/frozen_inputs.json').read_text())
        self.assertTrue(all(digest(ROOT/p)==sha for p,sha in frozen.items()))

if __name__=='__main__':unittest.main()
