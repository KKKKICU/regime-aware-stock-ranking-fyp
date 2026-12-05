import json,tempfile,unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest
from lab.evidence_catalog import load_catalog,comparison_frame
ROOT=Path(__file__).resolve().parents[1]

class EvidenceInterfaceTests(unittest.TestCase):
    def app(self,study='PHASE6C',dataset='S&P 500 historical'):
        a=AppTest.from_file(str(ROOT/'app.py'));a.session_state['dataset']=dataset;a.session_state['evidence_workspace']=True;a.session_state['evidence_study']=study
        return a.run(timeout=60)
    def assert_healthy(self,a):self.assertFalse(a.exception,[e.message for e in a.exception])
    def test_all_studies_render_sources_and_scoped_status(self):
        a=self.app()
        for s in load_catalog(ROOT)['studies']:
            a.session_state['evidence_study']=s['id'];a.run(timeout=60);self.assert_healthy(a)
            text='\n'.join(str(e.value) for kind in ['markdown','caption','warning','info','code'] for e in getattr(a,kind))
            for expected in [s['universe'],s['return_basis'],s['source_commit']]:self.assertIn(expected,text,s['id'])
            self.assertTrue(any('predictive skill' in w.value for w in a.warning))
    def test_open_return_preserves_default_portfolio_selections(self):
        for dataset in ['S&P 500 historical','Nasdaq-100 historical','Fixed sample (exploratory)']:
            a=AppTest.from_file(str(ROOT/'app.py'));a.session_state['dataset']=dataset;a.run(timeout=60);self.assert_healthy(a)
            keys=['dataset','strategy','bps','decision','lseg_strategy','lseg_bps','lseg_decision','mode','appearance']
            before={k:a.session_state[k] for k in keys if k in a.session_state}
            next(b for b in a.button if b.key=='open_evidence').click().run(timeout=60);self.assert_healthy(a)
            self.assertEqual(a.title[0].value,'Research evidence library')
            a.session_state['evidence_study']='PHASE2';a.run(timeout=60)
            next(b for b in a.button if b.label=='Return to portfolio workspace').click().run(timeout=60);self.assert_healthy(a)
            for k,v in before.items():self.assertEqual(a.session_state[k],v,k)
    def test_incomplete_path_and_missing_curve_messages(self):
        s=next(s for s in load_catalog(ROOT)['studies'] if s['id']=='FINANCIAL-ORIGINAL')
        q=comparison_frame(ROOT,s,s['comparisons'][0]);key,d=next((k,d) for k,d in s['curves'].items() if d['prefix'])
        row=q[q.scenario_key.eq(key)].iloc[0]
        a=self.app('FINANCIAL-ORIGINAL');a.selectbox(key='evidence_scope_FINANCIAL-ORIGINAL_0').select(row.comparison_context).run(timeout=60)
        a.selectbox(key='evidence_path_FINANCIAL-ORIGINAL').select(key).run(timeout=60);self.assert_healthy(a)
        self.assertTrue(any('INCOMPLETE PATH' in w.value for w in a.warning));self.assertEqual(len(a.get('plotly_chart')),2)
        a.session_state['evidence_study']='SIX-CANDIDATES';a.run(timeout=60);self.assert_healthy(a)
        self.assertTrue(any('No unambiguous saved daily ledger' in i.value for i in a.info))
    def test_diagnostics_distinguish_numerical_agreement_and_profit(self):
        a=self.app('PHASE6C');self.assert_healthy(a)
        self.assertTrue(any('not prediction accuracy' in i.value for i in a.info))
        a.session_state['evidence_study']='RQ3';a.run(timeout=60);self.assert_healthy(a)
        self.assertTrue(any('not calibrated probabilities' in i.value for i in a.info))
        a.session_state['evidence_study']='PROSPECTIVE';a.run(timeout=60);self.assert_healthy(a)
        self.assertFalse(a.get('plotly_chart'));self.assertTrue(any('No timestamped prospective' in i.value for i in a.info))
    def test_modes_and_theme_do_not_change_evidence_scope(self):
        a=self.app('PHASE2');scope=a.selectbox(key='evidence_scope_PHASE2_0').value
        for mode,appearance in [('Simple','Light'),('Investor','Dark'),('Research','Dark')]:
            a.session_state['mode']=mode;a.session_state['appearance']=appearance;a.run(timeout=60);self.assert_healthy(a)
            self.assertEqual(a.selectbox(key='evidence_scope_PHASE2_0').value,scope)
    def test_missing_inventory_does_not_terminate_return_control(self):
        with tempfile.TemporaryDirectory() as d:
            code="from pathlib import Path\nimport streamlit as st\nfrom lab.evidence_ui import render\nrender(Path("+repr(d)+"))"
            a=AppTest.from_string(code).run(timeout=30);self.assert_healthy(a)
            self.assertTrue(a.error);self.assertTrue(any(b.label=='Return to portfolio workspace' for b in a.button))
    def test_changed_resource_is_visible_without_substitution(self):
        code="""from pathlib import Path
import streamlit as st
from lab.evidence_ui import checked_table
root=Path("""+repr(str(ROOT))+""")
a={'path':'reports/phase2/comparison.csv','sha256':'0'*64,'kind':'portfolio'}
q=checked_table(root,{},a)
st.write('No comparison loaded' if q is None else 'Unexpected result')
"""
        a=AppTest.from_string(code).run(timeout=30);self.assert_healthy(a)
        self.assertTrue(any('has changed' in w.value for w in a.warning));self.assertTrue(any('No comparison loaded' in m.value for m in a.markdown))

if __name__=='__main__':unittest.main()
