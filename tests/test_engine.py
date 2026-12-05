import tempfile,unittest
from pathlib import Path
import numpy as np
import pandas as pd
from lab.data import sessions,normalize,promote,load,SYMBOLS,current,acquire
from lab.engine import (returns,discover,residuals,ranking,decisions,self_financing,
                        simulate,metrics,EvaluationError,persistence,block_interval,monthly_labels,purge_labels)

class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx=sessions('2019-01-01','2021-02-26')
        n=len(cls.idx);x=np.arange(n)
        cls.prices=pd.DataFrame({s:100*np.exp(.0002*x+.001*np.sin(x/(8+j))) for j,s in enumerate(SYMBOLS)},index=cls.idx)
        cls.frames={s:pd.DataFrame({'Open':v,'High':v*1.01,'Low':v*.99,'Close':v,
                     'Adj Close':v,'Volume':np.full(n,1000000),'Dividends':0.,'Stock Splits':0.},index=cls.idx)
                    for s,v in cls.prices.items()}

    def test_T01_T02_missing_session_and_no_padding(self):
        raw=self.frames['AAPL'].drop(index=self.idx[10])
        with tempfile.TemporaryDirectory() as folder:
            f=self.frames.copy();f['AAPL']=raw
            m=promote(f,{},folder,self.idx[-1]);p,_=load(folder)
            self.assertTrue(pd.isna(p.at[self.idx[10],'AAPL']))
            self.assertTrue(pd.isna(returns(p).at[self.idx[11],'AAPL']))
            self.assertEqual(m['reports']['AAPL']['missing_sessions'],1)

    def test_T03_to_T10_correlation(self):
        idx=self.idx[:126];m=np.sin(np.arange(126));u=np.cos(np.arange(126)*.3)
        r=pd.DataFrame({'SPY':m,'A':m+u,'B':2*(m+u),'C':-3*(m+u),'CONST':1.},index=idx)
        f=discover(r,'A',idx[-1],126).set_index('ticker')
        self.assertEqual(set(f.index),{'B','C'})
        self.assertAlmostEqual(f.at['B','pearson'],1)
        self.assertAlmostEqual(f.at['C','pearson'],-1)
        self.assertAlmostEqual(discover(r,'B',idx[-1],126).set_index('ticker').at['A','pearson'],1)
        self.assertAlmostEqual(f.at['B','market_adjusted'],1)
        changed=r.copy();changed.loc[idx[100]:,'B']=0
        pd.testing.assert_frame_equal(discover(r,'A',idx[80],63),discover(changed,'A',idx[80],63))
        sparse=r.copy();sparse.loc[idx[:13],'B']=np.nan
        self.assertNotIn('B',discover(sparse,'A',idx[-1],126).ticker.values)
        self.assertEqual(f.at['B','pair_n'],126)

    def test_T09_common_market(self):
        m=pd.Series(np.linspace(-1,1,126));u=pd.Series(np.sin(np.arange(126)))
        self.assertLess(residuals(2*m+u,m).corr(residuals(3*m-u,m)),-.99)

    def test_T11_T12_lookback_determinism(self):
        p=self.prices
        d=p.index[300]
        a=ranking(p,d);b=ranking(p[p.columns[::-1]],d)
        pd.testing.assert_frame_equal(a,b)
        missing=p.copy();missing.at[p.index[80],'AAPL']=np.nan
        self.assertNotIn('AAPL',ranking(missing,d).index)
        self.assertIn('AAPL',a.index)

    def test_T13_execution_next_session(self):
        sched=decisions(self.prices,top=10)
        self.assertGreater(len(sched),1)
        self.assertEqual(self.prices.index.get_loc(sched[0]['execution']),self.prices.index.get_loc(sched[0]['decision'])+1)
        labels=monthly_labels(self.prices,sched)
        first=labels.iloc[0]
        expected=(self.prices.at[first.label_end,first.ticker]/self.prices.at[first.execution,first.ticker]-1)-(
            self.prices.at[first.label_end,'SPY']/self.prices.at[first.execution,'SPY']-1)
        self.assertAlmostEqual(first.target,expected)
        self.assertFalse((purge_labels(labels,first.label_end).label_end>=first.label_end).any())

    def test_T18_T19_T20_rebalance_ledger(self):
        post,cost,traded,alloc=self_financing(1.,{'A':1.},{'B':1.},10)
        self.assertAlmostEqual(post+cost,1.)
        self.assertAlmostEqual(traded,1+post)
        self.assertGreater(traded,1.99)
        self.assertAlmostEqual(cost,.001*traded)
        drift_post,drift_cost,drift_traded,_=self_financing(1.5,{'A':1.,'B':.5},{'A':.5,'B':.5},0)
        self.assertAlmostEqual(drift_post,1.5)
        self.assertAlmostEqual(drift_traded,.5)
        sched=decisions(self.prices,top=10)
        daily,trades=simulate(self.prices,sched,bps=10)
        self.assertAlmostEqual(trades.iloc[0].gross_traded_notional,trades.iloc[0].post_equity)
        self.assertGreater(trades.iloc[1].gross_traded_notional,0)
        self.assertEqual(daily.index[-1],sched[-1]['execution'])

    def test_T21_T24_initial_peak_and_elapsed_time(self):
        from lab.engine import metrics
        d=pd.DataFrame({'equity':[.9,.945]},index=pd.to_datetime(['2020-01-31','2020-03-31']))
        m=metrics(d)
        self.assertAlmostEqual(m['max_drawdown'],-.1)
        expected=.945**(365.25/60)-1
        self.assertAlmostEqual(m['cagr'],expected)

    def test_T22_missing_held_price_stops(self):
        sched=decisions(self.prices,top=10)
        p=self.prices.copy();p.at[sched[0]['execution']+pd.offsets.BDay(1),sched[0]['top'][0]]=np.nan
        with self.assertRaises(EvaluationError):simulate(p,sched)

    def test_T23_comparator_eligibility_decision_only(self):
        sched=decisions(self.prices,top=10)
        p=self.prices.copy();s=sched[0]['eligible'][0]
        p.at[sched[1]['execution'],s]=np.nan
        self.assertIn(s,sched[0]['eligible'])
        with self.assertRaises(EvaluationError):simulate(p,sched,kind='universe')

    def test_T25_to_T28_snapshot_promotion(self):
        with tempfile.TemporaryDirectory() as folder:
            m=promote(self.frames,{},folder,self.idx[-1]);first=m['snapshot_id'];p,_=load(folder)
            self.assertEqual(promote(self.frames,{},folder,self.idx[-1])['snapshot_id'],first)
            with self.assertRaises(RuntimeError):promote(self.frames,{},folder,self.idx[-1],inject_failure=True)
            self.assertEqual(load(folder)[1]['snapshot_id'],first)
            with self.assertRaises(ValueError):promote({s:v for s,v in self.frames.items() if s!='SPY'}, {},folder,self.idx[-1])
            self.assertEqual(load(folder)[1]['snapshot_id'],first)
            revised={s:v.copy() for s,v in self.frames.items()}
            revised['AAPL'].loc[self.idx[:30],'Adj Close']*=.5
            second=promote(revised,{},folder,self.idx[-1])['snapshot_id']
            self.assertNotEqual(first,second)
            p2,_=load(folder)
            self.assertAlmostEqual(p2.at[self.idx[0],'AAPL'],p.at[self.idx[0],'AAPL']*.5)
            self.assertAlmostEqual(p2.at[self.idx[40],'AAPL'],p.at[self.idx[40],'AAPL'])

    def test_provider_rate_limit_suspends_and_preserves_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            first=promote(self.frames,{},folder,self.idx[-1])['snapshot_id']
            called=[]
            def denied(symbol,start,end,maximum):
                called.append(symbol)
                raise RuntimeError('HTTP 429 rate limited')
            with self.assertRaises(ValueError):
                acquire(folder,denied,now=pd.Timestamp('2021-03-01 12:00',tz='America/New_York'),pause=0)
            self.assertEqual(called,['AAPL','MSFT'])
            self.assertEqual(load(folder)[1]['snapshot_id'],first)

    def test_negative_volume_duplicate_and_ohlc_warning(self):
        bad=self.frames['AAPL'].copy();bad.at[self.idx[3],'Volume']=-1
        with self.assertRaises(ValueError):normalize(bad,self.idx[-1])
        dupe=pd.concat([bad.iloc[:1],bad.iloc[:1]])
        with self.assertRaises(ValueError):normalize(dupe,self.idx[-1])
        ohlc=self.frames['AAPL'].copy();ohlc.at[self.idx[5],'High']=1
        with self.assertRaises(ValueError):normalize(ohlc,self.idx[-1])

    def test_persistence_determinism_and_block_interval(self):
        r=returns(self.prices.iloc[:350])
        a=persistence(r,'AAPL');b=persistence(r,'AAPL')
        pd.testing.assert_frame_equal(a,b)
        self.assertEqual(block_interval([1,2,3]),block_interval([1,2,3]))

if __name__=='__main__':unittest.main()
