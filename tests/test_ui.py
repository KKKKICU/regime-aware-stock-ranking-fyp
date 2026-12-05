"""Product navigation, evidence isolation and presentation invariants."""
import json,tempfile,unittest
from pathlib import Path
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
import lab.data as source
from lab.ui_data import runs_for_snapshot,series_frames,holdings_table,context_rows,comparison_table,STRATEGIES
from lab.engine import ranking

ROOT=Path(__file__).resolve().parents[1]

class InterfaceTests(unittest.TestCase):
    def app(self):
        app=AppTest.from_file(str(ROOT/'app.py'));app.session_state['dataset']='Fixed sample (exploratory)'
        return app.run(timeout=60)

    def assert_clean(self,app):
        self.assertFalse(app.exception,[x.message for x in app.exception])

    def test_empty_snapshot_and_mismatched_evidence(self):
        prior=source.DATA
        try:
            with tempfile.TemporaryDirectory() as folder:
                source.DATA=Path(folder);app=self.app();self.assert_clean(app)
                self.assertTrue(any('No usable real-data snapshot' in x.value for x in app.error))
                idx=source.sessions('2019-01-01','2020-10-30');t=np.arange(len(idx));frames={}
                for j,s in enumerate(source.SYMBOLS):
                    x=100*np.exp(.0002*t+.003*np.sin(t/(7+j)))
                    frames[s]=pd.DataFrame({'Open':x,'High':x*1.01,'Low':x*.99,'Close':x,'Adj Close':x,'Volume':1000000,'Dividends':0.,'Stock Splits':0.},index=idx)
                m=source.promote(frames,{},folder,idx[-1]);app=self.app();self.assert_clean(app)
                self.assertTrue(any('no completed, matching portfolio run exists' in x.value for x in app.info))
                self.assertEqual(runs_for_snapshot(ROOT,m),{})
        finally:source.DATA=prior

    def test_primary_and_secondary_pages_and_deep_links(self):
        app=self.app();self.assert_clean(app)
        for label,page in [('See the full portfolio','Portfolio'),('Why this stock?','Stocks')]:
            next(b for b in app.button if b.label==label).click().run(timeout=60)
            self.assert_clean(app);self.assertEqual(app.session_state['page'],page)
        for page in ['Overview','Portfolio','Stocks','Performance','Risk','Strategies','Research','Data & Methodology','Settings']:
            app.session_state['page']=page;app.run(timeout=60);self.assert_clean(app)
        next(b for b in app.button if b.label=='Data & Methodology').click().run(timeout=60)
        self.assertEqual(app.session_state['page'],'Data & Methodology');self.assert_clean(app)
        app.session_state['page']='Portfolio';app.session_state['portfolio_section']='Portfolio Changes';app.run(timeout=60);self.assert_clean(app)
        self.assertTrue(any('What changed' in t.value for t in app.title))

    def test_modes_preserve_metrics_and_all_research_strategies_render(self):
        app=self.app();before=[m.value for m in app.metric]
        for mode in ['Simple','Investor','Research']:
            app.session_state['mode']=mode;app.run(timeout=60);self.assert_clean(app)
            self.assertEqual(before,[m.value for m in app.metric])
        for strategy in STRATEGIES:
            next(s for s in app.selectbox if s.label=='Research strategy').set_value(strategy).run(timeout=60)
            self.assert_clean(app)
            app.session_state['page']='Stocks';app.run(timeout=60);self.assert_clean(app)
            app.session_state['page']='Overview';app.run(timeout=60)
        for page in ['Risk','Research']:
            app.session_state['page']=page;app.run(timeout=60);self.assert_clean(app)

    def test_artifact_weights_scores_and_cost_comparison(self):
        p,m=source.load();runs=runs_for_snapshot(ROOT,m);daily,trades=series_frames(runs,'heuristic',10)
        row=trades.iloc[-1];h,scores=holdings_table(runs,'heuristic',row,trades.iloc[-2],p)
        expected=ranking(p,row.decision)
        self.assertEqual(h.Holding.tolist(),expected.head(10).index.tolist())
        np.testing.assert_allclose(scores.score,expected.score)
        self.assertAlmostEqual(h.Weight.sum(),1.)
        self.assertEqual(row.date,pd.Timestamp('2026-01-02'))
        comparison=comparison_table(runs,10)
        self.assertEqual(len(comparison),9);self.assertEqual(comparison.Start.nunique(),1);self.assertEqual(comparison.End.nunique(),1)
        self.assertEqual(comparison.Strategy.iloc[0],'Transparent rules') # never sorted by return
        c25=comparison_table(runs,25)
        self.assertTrue((comparison.terminal_wealth>=c25.terminal_wealth).all())

    def test_constant_scores_honest_reason_and_cash_selection(self):
        p,m=source.load();runs=runs_for_snapshot(ROOT,m);_,trades=series_frames(runs,'fixed',10)
        idx=trades.index[trades.decision.dt.year==2019][0]
        h,_=holdings_table(runs,'fixed',trades.loc[idx],trades.loc[idx-1],p)
        self.assertTrue(h.Reason.str.contains('alphabetical tie-break').all())
        _,trades=series_frames(runs,'exposure',10)
        row=next(t for _,t in trades.iterrows() if json.loads(t.target_weights).get('CASH',0)>0)
        h,_=holdings_table(runs,'exposure',row,None,p)
        self.assertIn('CASH',h.Holding.values);self.assertAlmostEqual(h.Weight.sum(),1.)

    def test_appearance_survives_page_navigation(self):
        app=self.app();app.session_state['page']='Settings';app.run(timeout=60)
        next(r for r in app.radio if r.label=='Appearance').set_value('Light').run(timeout=60)
        self.assertEqual(app.session_state['appearance'],'Light')
        for page in ['Overview','Stocks','Settings']:
            app.session_state['page']=page;app.run(timeout=60);self.assert_clean(app)
            self.assertEqual(app.session_state['appearance'],'Light')

    def test_partial_or_failed_manifest_cannot_replace_verified_run(self):
        p,m=source.load();runs=runs_for_snapshot(ROOT,m)
        self.assertTrue(all(r['manifest']['status']=='COMPLETE' for r in runs.values()))
        changed=dict(m,processed_sha256='wrong');self.assertEqual(runs_for_snapshot(ROOT,changed),{})

if __name__=='__main__':unittest.main()
