import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
import pandas as pd
from lab.lseg import Membership
from lab import operational_research as op

class OperationalResearchTests(unittest.TestCase):
    def test_alert_respects_membership_and_uses_observed_prior_close(self):
        dates=pd.bdate_range('2025-01-01',periods=75)
        p=pd.DataFrame({'.SPX':100.,'JOIN':100.,'OUT':100.},index=dates)
        p.loc[dates[40],'JOIN']=80.       # Large pre-entry move must never alert.
        p.loc[dates[41]:,'JOIN']=100.
        p.loc[dates[-1],'JOIN']=90.
        p.loc[dates[-1],'OUT']=50.
        m=Membership(pd.DataFrame([dict(ric='JOIN',join=dates[50],leave=pd.NaT),dict(ric='OUT',join=dates[0],leave=dates[10])]),dates[0],dates[-1])
        alert,coverage=op.observed_drop_rows(p,m,'ndx',days=75)
        self.assertEqual(alert.ric.tolist(),['JOIN']);self.assertEqual(alert.decision_close.iloc[0],str(dates[-1].date()))
        self.assertAlmostEqual(alert.price_return.iloc[0],-.1);self.assertEqual(alert.evidence_status.iloc[0],'NO_VERIFIED_EXPLANATION')
        self.assertEqual(alert.execution_status.iloc[0],'NO_AUTOMATIC_TRADE')
        self.assertEqual(coverage.members.iloc[0],1)
        self.assertEqual(coverage.members.iloc[-1],1)
    def test_alert_and_trajectory_ignore_future_prices(self):
        dates=pd.bdate_range('2024-01-01',periods=300)
        x=100*np.exp(np.arange(300)*.001)
        p=pd.DataFrame({'.SPX':100+np.arange(300)*.01,'A':x},index=dates)
        m=Membership(pd.DataFrame([dict(ric='A',join=dates[0],leave=pd.NaT)]),dates[0],dates[270])
        before=op.trajectories(p,m,'ndx');a,_=op.observed_drop_rows(p,m,'ndx',days=63)
        p.loc[dates[271]:,'A']=1.
        after=op.trajectories(p,m,'ndx');b,_=op.observed_drop_rows(p,m,'ndx',days=63)
        pd.testing.assert_frame_equal(before,after);pd.testing.assert_frame_equal(a,b)
    def test_quarterly_rebalance_uses_only_saved_decisions_and_same_endpoint(self):
        decisions=pd.bdate_range('2024-01-31',periods=25,freq='BME')
        rows=[dict(decision=d,execution=d+pd.offsets.BDay(1),top=['A'],eligible=['A']) for d in decisions]
        with patch.object(op,'schedules',return_value={'momentum_matched':(rows,'top')}):
            quarterly=op.scheduled('momentum_matched','quarterly');monthly=op.scheduled('momentum_matched','monthly')
        self.assertEqual(monthly,rows);self.assertEqual(quarterly[0],rows[0]);self.assertEqual(quarterly[-1],rows[-1])
        self.assertTrue(all(x in rows for x in quarterly))
        self.assertEqual([x['decision'].month for x in quarterly[1:-1]],[3,6,9,12,3,6,9,12])
    def test_relationships_are_descriptive_and_pit(self):
        dates=pd.bdate_range('2024-01-01',periods=260);rng=np.random.default_rng(42)
        market=rng.normal(0,.005,len(dates));p=pd.DataFrame({'.SPX':100*np.exp(np.cumsum(market))},index=dates)
        names=[f'S{i}' for i in range(20)]
        for i,n in enumerate(names):
            driver=rng.normal(0,.004,len(dates)) if i%4==0 else market
            p[n]=50*np.exp(np.cumsum(.4*market+.6*driver+rng.normal(0,.001,len(dates))))
        m=Membership(pd.DataFrame([dict(ric=n,join=dates[0],leave=pd.NaT) for n in names]),dates[0],dates[-1])
        groups,pairs,summary=op.relationships(p,m,'sp500')
        self.assertEqual(summary['assets'],20);self.assertEqual(len(groups),40)
        self.assertFalse(pairs.causal_or_industry_claim.any());self.assertTrue(-1<=summary['prior_recent_adjusted_rand']<=1)
    @unittest.skipUnless(Path('data/processed/latest_operational_research.json').exists(),'requires executed operational study')
    def test_saved_run_reconciles_with_frozen_controls(self):
        self.assertEqual(op.verify(),op.get_run())
