"""Chronology tests on fixtures; no synthetic data is investment evidence."""
import unittest
from unittest.mock import patch
import pandas as pd
from lab.full_timeline import eligibility,split_history
from tests.test_lambdamart_paths import fixture


class FullTimelineTests(unittest.TestCase):
    def test_start_comes_from_history_and_is_not_selected_from_returns(self):
        table=fixture(84)
        coverage,first=eligibility(table)
        self.assertEqual(first,pd.Timestamp('2016-08-31'))
        changed=table.assign(target=-1000*table.target+999.)
        second,other=eligibility(changed)
        self.assertEqual(first,other)
        pd.testing.assert_frame_equal(coverage,second)
        self.assertTrue(coverage.loc[coverage.decision.ge(first),'feasible'].all())
        self.assertTrue(coverage.loc[coverage.decision.lt(first),'feasible'].eq(False).all())

    def test_outer_validation_history_alone_is_not_enough_for_nested_model(self):
        table=fixture(75)
        train,valid,_=split_history(table,table.decision.max())
        self.assertGreaterEqual(train.decision.nunique(),60)
        self.assertEqual(valid.decision.nunique(),12)
        with self.assertRaisesRegex(ValueError,'no evaluable date'):
            eligibility(table)

    def test_bad_month_after_start_cannot_be_silently_skipped(self):
        table=fixture(84)
        original=split_history
        def with_gap(data,cutoff):
            if pd.Timestamp(cutoff)==pd.Timestamp('2016-10-31'):
                raise ValueError('simulated later coverage failure')
            return original(data,cutoff)
        with patch('lab.full_timeline.split_history',side_effect=with_gap):
            with self.assertRaisesRegex(ValueError,'do not skip a failed month'):
                eligibility(table)


if __name__=='__main__':
    unittest.main()
