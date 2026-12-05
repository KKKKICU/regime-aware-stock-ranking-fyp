import unittest
import pandas as pd
import numpy as np
from lab.security_exits import scan_periods

class SecurityExitTests(unittest.TestCase):
    def fixture(self):
        p=pd.DataFrame({'A':[10,11,np.nan,12,np.nan]},index=pd.to_datetime(['2024-03-01','2024-03-04','2024-03-05','2024-03-06','2024-03-07']))
        s=[dict(decision=pd.Timestamp(d)-pd.Timedelta(days=1),execution=pd.Timestamp(d),top=['A']) for d in ['2024-03-01','2024-03-05','2024-03-07']]
        return p,s
    def test_exhaustive_inclusive_boundaries_and_entry_failure(self):
        p,s=self.fixture();r=scan_periods(p,s)
        self.assertEqual(len(r),2)
        self.assertEqual(r[0]['first_missing'],'2024-03-05')
        self.assertEqual(r[0]['failure_kind'],'held_price_disappears')
        self.assertEqual(r[1]['failure_kind'],'entry_price_missing')
        self.assertEqual(r[1]['missing_sessions'],2)
        self.assertEqual(r[0]['last_valid_price'],11)
        self.assertEqual(r[0]['next_valid_price_date'],'2024-03-06')
    def test_terminal_gap_and_no_mutation(self):
        p,s=self.fixture();p.loc['2024-03-06','A']=np.nan;copy=p.copy()
        r=scan_periods(p,s)
        self.assertEqual(r[0]['gap_kind'],'terminal_in_supplied_history')
        pd.testing.assert_frame_equal(p,copy)
    def test_absent_column_and_nonpositive_prices(self):
        p,s=self.fixture();s[0]['top']=['B'];p.loc['2024-03-05','A']=0
        r=scan_periods(p,s)
        self.assertIsNone(r[0]['last_valid_price'])
        self.assertEqual(r[1]['failure_kind'],'entry_price_missing')
    def test_missing_session_not_silently_skipped(self):
        p,s=self.fixture();p=p.drop(pd.Timestamp('2024-03-04'))
        self.assertEqual(scan_periods(p,s)[0]['first_missing'],'2024-03-04')
    def test_final_sentinel_is_not_a_new_purchase(self):
        p,s=self.fixture();p[:]=10;s[-1]['top']=['NO_PRICE']
        self.assertEqual(scan_periods(p,s),[])
    def test_scanner_agrees_with_primary_fail_closed_ledger(self):
        from lab.data import sessions
        from lab.engine import simulate,EvaluationError
        dates=sessions('2024-01-31','2024-03-01')
        p=pd.DataFrame({'A':10.,'SPY':100.},index=dates)
        schedule=[dict(decision=pd.Timestamp(d),execution=pd.Timestamp(e),top=['A'],eligible=['A']) for d,e in [('2024-01-31','2024-02-01'),('2024-02-29','2024-03-01')]]
        self.assertEqual(scan_periods(p,schedule),[])
        daily,_=simulate(p,schedule,10)
        self.assertAlmostEqual(daily.equity.iloc[-1],1/1.001)
        p.loc['2024-03-01','A']=np.nan
        self.assertEqual(scan_periods(p,schedule)[0]['first_missing'],'2024-03-01')
        with self.assertRaisesRegex(EvaluationError,'2024-03-01 missing held/execution price'):
            simulate(p,schedule,10)
