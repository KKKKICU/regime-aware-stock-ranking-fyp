"""Synthetic fixtures test chronology/accounting, never supply research prices."""
import unittest
from unittest.mock import patch
import json
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from lab.engine import sessions,simulate
from lab.portfolio_risk import risk_estimate,build_schedule,CONFIG
from lab.exit_replay import reconcile_events
from lab.portfolio_risk_review import completed_manifest


def fixture():
    dates=sessions(pd.Timestamp('2023-01-03'),pd.Timestamp('2023-08-02'))
    rng=np.random.default_rng(91)
    p=pd.DataFrame(np.exp(np.cumsum(rng.normal(0,.035,(len(dates),2)),axis=0))*100,index=dates,columns=['A','B'])
    decisions=pd.to_datetime(['2023-05-31','2023-06-30','2023-07-31'])
    schedule=[dict(decision=d,execution=dates[dates.get_loc(d)+1],top=['A','B'],eligible=['A','B']) for d in decisions]
    return p,schedule


class PortfolioRiskTests(unittest.TestCase):
    def test_manifest_checks_completion_in_both_recorded_schemas(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for status in ['COMPLETE',{'status':'COMPLETE','complete_ledgers':24}]:
                (root/'manifest.json').write_text(json.dumps(dict(status=status,artifacts_sha256={})))
                completed_manifest(root,'COMPLETE')
            (root/'manifest.json').write_text(json.dumps(dict(status='FAILED',artifacts_sha256={})))
            with self.assertRaisesRegex(ValueError,'incomplete'):completed_manifest(root,'COMPLETE')
    def test_risk_uses_only_past_exact_63_observations(self):
        p,s=fixture();d=s[0]['decision'];w={'A':.5,'B':.5}
        estimate=risk_estimate(p,d,w);q=p.copy();q.loc[q.index>d]*=30
        self.assertEqual(estimate,risk_estimate(q,d,w))
        self.assertEqual(estimate['observations'],63)
        x=p.loc[:d].tail(64).pct_change(fill_method=None).iloc[1:].mean(axis=1)
        self.assertAlmostEqual(estimate['vol'],x.std()*np.sqrt(252))
        self.assertLessEqual(estimate['desired'],1.)

    def test_missing_history_not_filled_and_flat_price_cap(self):
        p,s=fixture();d=s[0]['decision'];w={'A':.5,'B':.5}
        q=p.copy();q.loc[d,'A']=np.nan
        with self.assertRaisesRegex(ValueError,'missing risk history'):risk_estimate(q,d,w)
        with self.assertRaisesRegex(ValueError,'missing risk history'):risk_estimate(p.tail(12),p.index[-1],w)
        q=p*0+100;self.assertEqual(risk_estimate(q,d,w)['desired'],1.)

    def test_original_path_exact_and_overlay_self_financing(self):
        p,s=fixture()
        original,_=simulate(p,s,10)
        for policy in CONFIG['policies']:
            plan,signals,preview=build_schedule(p,s,policy,10)
            daily,trades=simulate(p,plan,10,'variant')
            np.testing.assert_allclose(preview.equity,daily.equity,rtol=0,atol=1e-12)
            self.assertLess(reconcile_events(p,daily,trades,10,[],[])['max_wealth_error'],1e-12)
            self.assertTrue(daily.cash.ge(-1e-12).all())
            self.assertFalse(any(r['execution']==s[-1]['execution'] for r in plan[:-1]))
            if policy=='original':np.testing.assert_allclose(original.equity,daily.equity,rtol=0,atol=1e-12)
            for row in plan[:-1]:
                self.assertEqual(row['execution'],p.index[p.index.get_loc(row['decision'])+1])
                self.assertAlmostEqual(sum(row['variant_weights'].values()),1.)
                self.assertGreaterEqual(row['variant_weights']['CASH'],0)

    def test_future_quotes_cannot_change_signals_or_prior_wealth(self):
        p,s=fixture();cut=pd.Timestamp('2023-06-15');q=p.copy();q.loc[q.index>cut]*=2
        a,sa,wa=build_schedule(p,s,'vol20',10);b,sb,wb=build_schedule(q,s,'vol20',10)
        pd.testing.assert_frame_equal(sa[sa.decision.le(cut)],sb[sb.decision.le(cut)])
        pd.testing.assert_frame_equal(wa.loc[:cut],wb.loc[:cut])

    def test_fixed_control_only_monthly_and_no_daily_reequalization(self):
        p,s=fixture();plan,signals,_=build_schedule(p,s,'fixed50',10)
        self.assertEqual(len(plan),len(s))
        for row in plan[:-1]:
            self.assertAlmostEqual(row['variant_weights']['A'],.25)
            self.assertAlmostEqual(row['variant_weights']['B'],.25)
            self.assertAlmostEqual(row['variant_weights']['CASH'],.5)
        with self.assertRaisesRegex(ValueError,'unregistered'):build_schedule(p,s,'best',10)

    def test_daily_nonmember_increase_is_suppressed_but_sales_are_allowed(self):
        p,s=fixture();s=s[:2];first=s[0]['decision']
        class Members:
            def members(self,date):return {'A','B'} if date==first else {'A'}
        def estimator(initial,later):
            def estimate(prices,date,weights,lookback):
                desired=initial if date==first else later
                return dict(vol=.2/desired,desired=desired,history_start=str(date-pd.Timedelta(days=90)),
                    history_end=str(date),observations=63,mean_pairwise_correlation=.1,weights=weights)
            return estimate
        with patch('lab.portfolio_risk.risk_estimate',side_effect=estimator(.25,1.)):
            plan,signals,_=build_schedule(p,s,'vol20',10,Members())
            self.assertEqual(len(plan),2)
            self.assertTrue(signals.iloc[1:].blocked_increase.all())
        with patch('lab.portfolio_risk.risk_estimate',side_effect=estimator(1.,.25)):
            plan,signals,_=build_schedule(p,s,'vol20',10,Members())
            self.assertGreater(len(plan),2)
            self.assertEqual(plan[1]['reason'],'volatility_adjustment')
            self.assertFalse(signals.iloc[1].blocked_increase)
            daily,trades=simulate(p,plan,10,'variant')
            order=trades.iloc[1]
            import json
            old=json.loads(order.pre_stock_values);target=json.loads(order.target_weights)
            for name in old:
                self.assertAlmostEqual(target[name]/.25,old[name]/sum(old.values()))


if __name__=='__main__':unittest.main()
