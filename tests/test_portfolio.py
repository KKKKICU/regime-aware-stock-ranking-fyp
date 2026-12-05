"""Synthetic, hand-checkable fixtures only. These results are not market evidence."""
import unittest
import numpy as np
import pandas as pd
from lab.data import sessions
from lab.engine import returns,ranking,EvaluationError,decisions,simulate
from lab.portfolio import (CASH,validate_weights,change_weights,risk_estimate,risk_from_covariance,
                           market_checks,downside,replay,monthly_attribution,strategy_monthly_attribution,
                           compare,trade,inverse_vol_weights)

class PortfolioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx=sessions('2019-01-01','2021-12-31')
        t=np.arange(len(cls.idx));market=.0002+.004*np.sin(t*.17)
        curves={'SPY':market}
        for j,s in enumerate(['AAPL','NVDA','CVX','XOM','MSFT','JPM','JNJ','PG','KO','PEP']):
            curves[s]=.0002+(j%4+1)*.003*np.sin(t*(.11+.003*j)+j)+market*(.4+.1*j)
        cls.prices=pd.DataFrame({s:100*np.cumprod(1+v) for s,v in curves.items()},index=cls.idx)
        cls.asof=cls.idx[-1]

    def test_T04_asof_isolation(self):
        date=self.idx[400];old=risk_estimate(self.prices,{'AAPL':.5,'NVDA':.5},date,126)
        changed=self.prices.copy();changed.loc[changed.index>date,'AAPL']*=20
        new=risk_estimate(changed,{'AAPL':.5,'NVDA':.5},date,126)
        np.testing.assert_array_equal(old['covariance'],new['covariance'])
        pd.testing.assert_frame_equal(ranking(self.prices,date),ranking(changed,date))
        self.assertEqual(decisions(self.prices,end=date)[-1]['top'],decisions(changed,end=date)[-1]['top'])

    def test_T05_beta_independent_OLS(self):
        result=market_checks(self.prices,['AAPL','NVDA','CVX','XOM','MSFT'],self.asof)
        self.assertTrue((result.status=='available').all())
        self.assertTrue((result.max_difference<1e-8).all())
        self.assertEqual(set(result.ticker),{'AAPL','NVDA','CVX','XOM','MSFT'})

    def test_T06_residual_pair_same_dates(self):
        from lab.engine import discover
        t=np.arange(126);m=np.sin(t*.2);e=np.cos(t*.7)
        r=pd.DataFrame({'A':2*m+e,'B':3*m-e,'SPY':m},index=self.idx[:126])
        row=discover(r,'A',r.index[-1],126).iloc[0]
        self.assertLess(row.market_adjusted,-.999999)
        self.assertEqual(row.market_n,126)

    def test_T07_T10_covariance_risk(self):
        c=np.array([[.0004,0],[0,.0004]])
        one,one_parts,_=risk_from_covariance(c[:1,:1],[1])
        self.assertAlmostEqual(one,np.sqrt(252*.0004));self.assertAlmostEqual(one_parts.sum(),one)
        two,parts,_=risk_from_covariance(c,[.5,.5])
        self.assertAlmostEqual(two,one/np.sqrt(2));self.assertAlmostEqual(parts.sum(),two)
        cash,_,_=risk_from_covariance(c,[.25,.25]);self.assertAlmostEqual(cash,two*.5)
        zero,component,_=risk_from_covariance(np.zeros((1,1)),[1]);self.assertEqual(zero,0)
        self.assertEqual(component[0],0)
        negative,parts,_=risk_from_covariance(np.array([[4.,-1.],[-1.,1.]]),[.1,.9])
        self.assertAlmostEqual(sum(parts),negative)
        self.assertLess(parts[0],0)

    def test_T11_T12_weight_validation_and_funding(self):
        universe=['AAPL','NVDA','MSFT'];base={'AAPL':.6,'MSFT':.2,CASH:.2}
        for row in [[('AAPL',-.1),('MSFT',1.1)],[('AAPL',np.nan)],[('AAPL',.6),('AAPL',.4)],
                    [('AAPL',.9)],[('WRONG',1.)]]:
            with self.assertRaises(ValueError):validate_weights(row,universe)
        for method,source in [('proportional',None),('one_holding','AAPL'),('cash',None)]:
            got=change_weights(base,'add','NVDA',.1,method,source)
            self.assertAlmostEqual(sum(got.values()),1.)
            self.assertAlmostEqual(got['NVDA'],.1)
        with self.assertRaises(ValueError):change_weights(base,'reweight','AAPL',-1,'cash')
        with self.assertRaises(ValueError):change_weights(base,'add','NVDA',.3,'cash')
        self.assertEqual(change_weights(base,'remove','MSFT',method='cash')[CASH],.4)
        self.assertAlmostEqual(change_weights(base,'replace','AAPL',replacement='NVDA')['NVDA'],.6)

    def test_T13_T14_identical_shared_sample(self):
        w={'AAPL':.5,'NVDA':.5}
        out=compare(self.prices,w,w,self.asof,126,bps=10)
        self.assertEqual(out['before']['n'],out['after']['n'])
        self.assertTrue(out['before']['sample_dates'].equals(out['after']['sample_dates']))
        self.assertAlmostEqual(out['before']['volatility'],out['after']['volatility'])
        self.assertAlmostEqual(out['before_downside']['max_drawdown'],out['after_downside']['max_drawdown'])
        self.assertAlmostEqual(out['trades']['cost'],0)
        p=self.prices.copy();p.at[p.index[-50],'NVDA']=np.nan
        a=risk_estimate(p,{'AAPL':1.},self.asof,126,union=['AAPL','NVDA'])
        b=risk_estimate(p,{'NVDA':1.},self.asof,126,union=['AAPL','NVDA'])
        self.assertTrue(a['sample_dates'].equals(b['sample_dates']))
        with self.assertRaises(EvaluationError):compare(p,{'AAPL':1.},{'NVDA':1.},self.asof,126)

    def test_T15_T17_downside_and_recovery(self):
        idx=pd.to_datetime(['2020-01-02','2020-01-03','2020-01-06','2020-01-07'])
        eq=pd.DataFrame({'equity':[.9,.945,1.01,.99]},index=idx)
        loss=downside(eq)
        self.assertAlmostEqual(loss['max_drawdown'],-.1)
        self.assertEqual(loss['episodes'][0]['peak_date'],idx[0]-pd.Timedelta(days=1))
        self.assertEqual(loss['episodes'][0]['recovery_date'],idx[2])
        self.assertTrue(loss['episodes'][0]['recovered'])
        self.assertFalse(loss['episodes'][1]['recovered'])
        self.assertIsNone(loss['episodes'][1]['recovery_date'])
        self.assertEqual(loss['es_k'],1);self.assertAlmostEqual(loss['expected_shortfall_signed'],-.1)
        longer=pd.DataFrame({'equity':np.cumprod(1+np.array([-.1,.05,.04,.03]*6))},index=self.idx[:24])
        x=downside(longer);self.assertEqual(x['es_k'],2)
        self.assertAlmostEqual(x['expected_shortfall_signed'],-.1)

    def test_T18_T24_replay_cost_drift_and_attribution(self):
        idx=self.idx[:3];p=pd.DataFrame({'AAPL':[100.,110.,110.],'NVDA':[100.,100.,90.]},index=idx)
        replayed=replay(p,{'AAPL':.5,'NVDA':.5},idx[0],idx[-1],bps=10)
        entry=replayed['daily'].equity.iloc[0]
        self.assertAlmostEqual(entry,1/(1+.001))
        self.assertAlmostEqual(replayed['trade']['cost'],1-entry)
        # Buy-and-hold drift after unequal returns: AAPL 55/105 of invested stock value.
        self.assertAlmostEqual(replayed['shares']['AAPL']*p.at[idx[1],'AAPL']/(replayed['daily'].equity.iloc[1]),55/105)
        self.assertAlmostEqual(replayed['daily'].equity.iloc[-1],entry)
        attr=replayed['attribution'];self.assertAlmostEqual(attr.loc[idx[0],'net'],-replayed['trade']['cost'])
        for day in idx[1:]:
            self.assertAlmostEqual(attr.loc[day,'net'],replayed['daily'].equity.loc[day]/replayed['daily'].equity.shift(1).loc[day]-1)
            self.assertAlmostEqual(attr.loc[day,['AAPL','NVDA',CASH,'COST']].sum(),attr.loc[day,'net'])
        monthly=monthly_attribution(replayed)
        self.assertAlmostEqual(monthly.iloc[0].drop(labels=['start','end','return_net']).sum(),monthly.iloc[0].return_net)
        self.assertAlmostEqual(sum(replayed['period_attribution'].values()),replayed['daily'].equity.iloc[-1]-1)
        traded=trade(100.,{'AAPL':100.},{'NVDA':1.},10)
        self.assertAlmostEqual(traded['cost'],.001*(traded['buys']+traded['sells']))
        self.assertAlmostEqual(traded['post']+traded['cost'],100.)
        self.assertGreater(traded['buys']+traded['sells'],199)
        cash_trade=trade(100.,{'AAPL':80.},{'AAPL':.5,CASH:.5},10)
        self.assertAlmostEqual(cash_trade['post']+cash_trade['cost'],100.)
        self.assertAlmostEqual(cash_trade['cash']+sum(cash_trade['stock_values'].values()),cash_trade['post'])
        broken=p.copy();broken.at[idx[1],'AAPL']=np.nan
        with self.assertRaises(EvaluationError):replay(broken,{'AAPL':1.},idx[0],idx[-1])

    def test_T25_T26_variant_cap_and_timing(self):
        chosen=['AAPL','NVDA','CVX','XOM','MSFT','JPM','JNJ','PG','KO','PEP']
        date=self.idx[350];a=inverse_vol_weights(self.prices,chosen,date)
        self.assertAlmostEqual(sum(a.values()),1.)
        self.assertLessEqual(max(a.values()),.2+1e-12)
        changed=self.prices.copy();changed.loc[changed.index>date,chosen[0]]*=10
        self.assertEqual(a,inverse_vol_weights(changed,chosen,date))
        schedule=decisions(self.prices,top=10)
        for d in schedule[:-1]:d['variant_weights']=inverse_vol_weights(self.prices,d['top'],d['decision'])
        daily,trades=simulate(self.prices,schedule,kind='variant',bps=10)
        self.assertGreater(len(daily),10)
        self.assertLessEqual(trades.max_target_weight.max(),.2+1e-12)
        self.assertAlmostEqual(daily.iloc[0].net_return,daily.iloc[0].contrib_COST)
        monthly=strategy_monthly_attribution(daily)
        for _,row in monthly.iterrows():
            self.assertAlmostEqual(row.drop(labels=['start','end','return_net']).sum(),row.return_net)

    def test_T27_T28_score_and_cache_keys(self):
        rank=ranking(self.prices,self.asof)
        row=rank.iloc[0]
        self.assertAlmostEqual(row.score,sum(row[c]*w for c,w in
            [('momentum',.5),('trend',.2),('downside',.15),('volatility',.1),('drawdown',.05)]))
        w={'AAPL':1.};a=risk_estimate(self.prices,w,self.asof,126)
        b=risk_estimate(self.prices,{'NVDA':1.},self.asof,126)
        self.assertNotEqual(a['volatility'],b['volatility'])
        self.assertNotEqual(a['window_start'],risk_estimate(self.prices,w,self.asof,252)['window_start'])

if __name__=='__main__':unittest.main()
