import tempfile,unittest
from pathlib import Path
import numpy as np,pandas as pd
from lab.phase3 import capped_weights,extra_metrics
from lab.phase3_risk import desired,plan_orders,market_states
from lab.phase3_models import path_features
from lab.engine import simulate
from lab.data import sessions

class Members:
    def __init__(self,index):self.start=index[0];self.end=index[-1]
    def members(self,date):return {'A','B'}

class Phase3Tests(unittest.TestCase):
    def fixture(self):
        idx=sessions('2020-01-01','2021-12-31');x=np.arange(len(idx))
        p=pd.DataFrame({'A':100*np.exp(.0005*x),'B':100*np.exp(.0002*x),'.SPX':100*np.exp(.0001*x)},index=idx)
        first=idx[300];end=idx[340]
        base=[dict(decision=first,execution=idx[301],top=['A','B'],eligible=['A','B']),
              dict(decision=idx[339],execution=end,top=[],eligible=[])]
        states=pd.DataFrame(dict(close=110.,ma150=100.,ma200=100.,ma250=100.,breadth200=.8,drawdown252=0.,return63=.1,vol63=.2,members=2,breadth_observed=2),index=idx)
        return p,base,states,Members(idx)
    def test_cash_sale_and_reentry_next_close(self):
        p,b,s,m=self.fixture();s.loc[p.index[310:320],'close']=90
        schedule,signals,preview=plan_orders(p,b,s,'trend_daily',10,m,[])
        d,t=simulate(p,schedule,10,'variant',benchmark='.SPX')
        np.testing.assert_allclose(preview[['equity','cash']],d[['equity','cash']],atol=1e-10)
        self.assertAlmostEqual(d.loc[p.index[311],'cash'],d.loc[p.index[311],'equity'])
        self.assertLess(d.loc[p.index[321],'cash'],1e-10)
    def test_delay_keeps_common_cash_start(self):
        p,b,s,m=self.fixture();schedule,_,preview=plan_orders(p,b,s,'trend_daily',10,m,[],delay=2)
        d,_=simulate(p,schedule,10,'variant',benchmark='.SPX')
        self.assertEqual(d.index[0],b[0]['execution']);self.assertEqual(d.equity.iloc[0],1.)
        np.testing.assert_allclose(preview.equity,d.equity,atol=1e-10)
    def test_future_prices_do_not_change_earlier_orders(self):
        p,b,s,m=self.fixture();date=p.index[320]
        a=plan_orders(p,b,s,'trend_daily',10,m,[])[0]
        changed=p.copy();changed.loc[changed.index>date]*=9
        z=plan_orders(changed,b,s,'trend_daily',10,m,[])[0]
        self.assertEqual([x for x in a if x['execution']<=date],[x for x in z if x['execution']<=date])
    def test_hysteresis_retains_state_and_limits_exposure(self):
        q=dict(close=100,ma200=100,breadth200=.5,drawdown252=-.1)
        self.assertEqual(desired('breadth_daily',q,0,False),0)
        self.assertEqual(desired('breadth_daily',q,1,False),1)
        self.assertEqual(desired('drawdown_daily',q,.5,False),.5)
    def test_cluster_cap_conserves_capital(self):
        w=capped_weights([1/3,1/3,*([1/24]*8)])
        self.assertAlmostEqual(w.sum(),1);self.assertLessEqual(w.max(),.2)
    def test_path_features_match_truncated_prices(self):
        p,b,s,m=self.fixture();date=p.index[300];q=pd.DataFrame(dict(decision=[date],ticker=['A']))
        a=path_features(p,q);z=path_features(p.loc[:date],q)
        pd.testing.assert_frame_equal(a,z)
        self.assertAlmostEqual(a.positive126.iloc[0],1.)
    def test_states_ignore_future_prices(self):
        p,b,s,m=self.fixture();date=p.index[300];a=market_states(p,m,'.SPX')
        z=market_states(p.loc[:date],Members(p.loc[:date].index),'.SPX')
        pd.testing.assert_frame_equal(a.loc[:date],z)
    def test_cash_benchmark_is_not_assigned_interest(self):
        p,b,s,m=self.fixture();s['close']=90
        schedule,_,_=plan_orders(p,b,s,'trend_daily',10,m,[])
        d,t=simulate(p,schedule,10,'variant',benchmark='.SPX')
        np.testing.assert_array_equal(d.equity,np.ones(len(d)))
    def test_static_full_does_not_reinvest_merger_cash_midmonth(self):
        from lab.exit_accounting import SecurityExit
        p,b,s,m=self.fixture()
        event=SecurityExit('A',str(p.index[310].date()),'cash',cash=110.,source='test evidence',resolved=True,unit_basis='fixture units')
        schedule,_,preview=plan_orders(p,b,s,'full',10,m,[event])
        self.assertEqual(len(schedule),2)
        d,t=simulate(p,schedule,10,'variant',benchmark='.SPX',exit_events=[event])
        self.assertGreater(d.cash.iloc[-1],.4)
        np.testing.assert_allclose(preview.equity,d.equity,atol=1e-10)
    def test_departed_member_blocks_cash_restoration(self):
        p,b,s,m=self.fixture();s.loc[p.index[310:320],'close']=90
        class Changed(Members):
            def members(self,date):return {'A','B'} if date<p.index[315] else {'B'}
        schedule,signals,preview=plan_orders(p,b,s,'trend_daily',10,Changed(p.index),[])
        self.assertTrue(signals.blocked_increase.any())
        self.assertAlmostEqual(preview.cash.iloc[-1],preview.equity.iloc[-1])
    def test_new_model_native_and_target_isolation(self):
        from lab.phase3_models import fit,predict,NEW,EXTRA
        from lab.phase2 import COMPACT
        rng=np.random.default_rng(10);q=pd.DataFrame(rng.normal(size=(100,8)),columns=COMPACT)
        q['vol63']=.2;q['decision']=np.repeat(pd.to_datetime(['2020-01-31','2020-02-28','2020-03-31','2020-04-30']),25)
        q['label_end']=q.decision+pd.Timedelta(days=32);q['ticker']=[str(i) for i in range(100)];q['target']=q.mom1*.03+rng.normal(0,.01,100)
        for f in EXTRA:q[f]=rng.normal(size=100)
        with tempfile.TemporaryDirectory() as tmp:
            for name in NEW:
                d,rec=fit(q,'2020-04-01',name,Path(tmp)/name/'m.joblib')
                np.testing.assert_allclose(predict(d,q),predict(d,q,True),atol=1e-12)
                z=q.assign(target=1e9,label_end=pd.Timestamp('2099-01-01'))
                np.testing.assert_array_equal(predict(d,q,True),predict(d,z,True))
    def test_cached_ridge_requires_no_refit(self):
        from lab.phase3_models import fit,EXTRA
        from lab.phase2 import COMPACT
        from unittest.mock import patch
        rng=np.random.default_rng(9);q=pd.DataFrame(rng.normal(size=(100,8)),columns=COMPACT)
        q['decision']=pd.Timestamp('2020-01-31');q['label_end']=pd.Timestamp('2020-03-01');q['ticker']=[str(i) for i in range(100)];q['target']=rng.normal(size=100)
        for f in EXTRA:q[f]=rng.normal(size=100)
        with tempfile.TemporaryDirectory() as tmp:
            old=Path(tmp)/'old.joblib';fit(q,'2021-01-01','C1_path_ridge',old)
            with patch('sklearn.linear_model.Ridge.fit',side_effect=AssertionError('must not fit')):
                d,r=fit(q,'2021-01-01','C1_path_ridge',Path(tmp)/'new.joblib',old)
            self.assertIsNotNone(r['reused_from'])
