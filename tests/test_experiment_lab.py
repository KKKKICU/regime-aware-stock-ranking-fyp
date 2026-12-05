import unittest,tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from lab import experiment_lab as e

class ExperimentLabTests(unittest.TestCase):
    def test_registered_matrix_bounded_unique_frozen_settings(self):
        m=e.matrix();self.assertEqual(len(m),80);self.assertEqual(len({x['id'] for x in m}),80)
        for c in m:self.assertEqual(c['top_n'],10);self.assertEqual(c['costs'],[0,5,10,25]);self.assertEqual(c['execution'],'next_session_close')
        self.assertEqual(next(c for c in m if c['name']=='c3_seed7')['seed'],7)
    def fixture(self):
        return pd.DataFrame({f:np.arange(1.,21.) for f in e.COMPACT},index=range(20))
    def test_high_low_same_cross_section_opposite_scores(self):
        g=self.fixture()
        for f in e.COMPACT:np.testing.assert_array_equal(e.score(g,{'signal':f,'direction':1}),-e.score(g,{'signal':f,'direction':-1}))
    def test_cross_section_score_without_targets(self):
        g=self.fixture();a=e.score(g,{'signal':'z_composite'});g['target']=np.arange(20)*99;np.testing.assert_array_equal(a,e.score(g,{'signal':'z_composite'}));self.assertTrue(np.isfinite(a).all())
    def test_static_combination_direction(self):
        g=self.fixture();g['vol63']=g.vol63.iloc[::-1].to_numpy();v=e.score(g,{'signal':'mom_lowvol'});self.assertTrue(v.is_monotonic_increasing)
    def test_conditional_weight_rule_uses_fixed_state(self):
        g=self.fixture();g['market_trend']='positive';a=e.score(g,{'signal':'conditional'});g['market_trend']='negative';b=e.score(g,{'signal':'conditional'});self.assertTrue(a.is_monotonic_increasing);self.assertTrue(b.is_monotonic_decreasing)
    def test_buffers_remove_ineligible_and_preserve_topn(self):
        ranked=[str(i) for i in range(30)];old=['missing']+[str(i) for i in range(10,19)]
        for mode in ['buffer15','rank_gap5']:
            result=e.choose_buffer(ranked,old,mode);self.assertEqual(len(result),10);self.assertEqual(len(set(result)),10);self.assertNotIn('missing',result);self.assertLessEqual(set(result),set(ranked))
    def test_small_rank_changes_do_not_force_replacement(self):
        r=[str(i) for i in range(20)];old=r[:9]+[r[10]];self.assertIn(r[10],e.choose_buffer(r,old,'rank_gap5'));self.assertIn(r[10],e.choose_buffer(r,old,'buffer15'))
    def test_configured_fit_maturity_cache_and_reload(self):
        rows=[]
        for date in pd.date_range('2020-01-31',periods=4,freq='ME'):
            for i in range(10):rows.append(dict(decision=date,label_end=date+pd.Timedelta(days=2),ticker=str(i),target=float(i),**{f:float(i) for f in e.COMPACT}))
        t=pd.DataFrame(rows)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);(out/'models').mkdir();params=e.BASE|{'n_estimators':3}
            with self.assertRaises(AssertionError):e.fit_configured(out,t,e.COMPACT,params,t.label_end.max())
            a,info=e.fit_configured(out,t,e.COMPACT,params,'2021-01-01');b,other=e.fit_configured(out,t,e.COMPACT,params,'2021-01-01');self.assertEqual(info['model_id'],other['model_id']);self.assertEqual(info['groups'],4);np.testing.assert_array_equal(a.predict(t[e.COMPACT]),b.predict(t[e.COMPACT]))
    def test_configuration_id_changes_on_portfolio_change(self):
        c=e.matrix()[0].copy();h=e.digest(c);c['top_n']=20;self.assertNotEqual(h,e.digest(c))
    def test_market_features_ignore_future_benchmark_and_keep_stock_trend(self):
        dates=pd.bdate_range('2020-01-01',periods=400);prices=pd.DataFrame({'.NDX':100+np.arange(400)*.1},index=dates);decision=dates[300]
        panel=self.fixture();panel['decision']=decision;panel['trend']=123.
        before=e.add_state_features(panel,prices);prices.loc[prices.index>decision,'.NDX']=99999;after=e.add_state_features(panel,prices)
        pd.testing.assert_frame_equal(before,after);self.assertTrue(after.trend.eq(123).all());self.assertEqual(after.market_trend.iloc[0],'positive')
    def test_failed_portfolio_keeps_reconciled_prefix_without_exit_price(self):
        from lab.data import sessions
        import json
        dates=sessions('2024-01-31','2024-03-01');prices=pd.DataFrame({'OLD':10.,'.NDX':100.},index=dates);prices.loc['2024-02-15':,'OLD']=np.nan
        schedule=[dict(decision=pd.Timestamp('2024-01-31'),execution=pd.Timestamp('2024-02-01'),top=['OLD'],eligible=['OLD']),dict(decision=pd.Timestamp('2024-02-29'),execution=pd.Timestamp('2024-03-01'),top=[],eligible=[])]
        c=dict(id='fixture',weighting='equal',market='ndx')
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);folder=out/'fixture';folder.mkdir();e.evaluate(out,c,pd.DataFrame(),schedule,prices,None,[])
            status=json.loads((folder/'status.json').read_text());self.assertEqual(status['status'],'BLOCKED');self.assertEqual(status['prefixes'],4);self.assertFalse((folder/'metrics.csv').exists())
            for x in json.loads((folder/'failures.json').read_text()):self.assertEqual(x['prefix_end'],'2024-02-14 00:00:00');self.assertAlmostEqual(x['prefix_terminal_equity'],x['last_verified_equity'])
    def test_registry_preserves_previous_runs_on_resume(self):
        import json
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);report=root/'report';report.mkdir();out=root/'run';out.mkdir();c={'id':'fixture','market':'ndx','family':'A','name':'factor'};folder=out/'fixture';folder.mkdir();(folder/'config.json').write_text(json.dumps(c));(out/'matrix.json').write_text(json.dumps([c]));pd.DataFrame([{'experiment_id':'old','run':'historical'}]).to_csv(report/'EXPERIMENT_REGISTER.csv',index=False)
            with patch.object(e,'REPORT',report):e.update_registry(out);e.update_registry(out)
            saved=pd.read_csv(report/'EXPERIMENT_REGISTER.csv');self.assertEqual(len(saved),2);self.assertEqual(set(saved.experiment_id),{'old','fixture'})
