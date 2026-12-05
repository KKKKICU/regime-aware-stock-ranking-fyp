import unittest

import numpy as np
import pandas as pd

from lab.paper_transfer import FEATURES, labels, reset_ewm, security_features


class PaperTransferTests(unittest.TestCase):
    def test_all_22_features_use_only_past_prices(self):
        dates = pd.bdate_range('2017-01-02', periods=1100)
        price = pd.Series(100 * np.exp(np.cumsum(0.0003 + 0.001 * np.sin(np.arange(len(dates)) / 13))), index=dates)
        first = security_features(price)
        changed = price.copy()
        changed.iloc[1001:] *= 1.5
        second = security_features(changed)
        self.assertEqual(len(FEATURES), 22)
        pd.testing.assert_frame_equal(first.iloc[:1001], second.iloc[:1001])
        self.assertTrue(np.isfinite(first.loc[dates[900], FEATURES]).all())

    def test_missing_observation_cannot_be_carried_into_macd(self):
        dates = pd.bdate_range('2017-01-02', periods=1100)
        price = pd.Series(100 + np.arange(len(dates)) * .01 + np.sin(np.arange(len(dates)) / 10), index=dates)
        price.iloc[900] = np.nan
        frame = security_features(price)
        self.assertTrue(np.isnan(frame.loc[dates[900], 'raw63']))
        self.assertTrue(np.isnan(frame.loc[dates[901], 'raw63']))
        self.assertTrue(np.isnan(frame.loc[dates[901], 'macd8_24_lag0']))
        self.assertTrue(np.isfinite(frame.loc[dates[899], 'macd8_24_lag0']))

    def test_five_and_ten_grades_preserve_order_and_ties(self):
        values = pd.Series(np.arange(100, dtype=float))
        self.assertEqual(sorted(labels(values, 10).unique().tolist()), list(range(10)))
        self.assertEqual(sorted(labels(values, 5).unique().tolist()), list(range(5)))
        tied = pd.Series([0., 0., 1., 2., 3., 4., 5., 6., 7., 8.])
        self.assertEqual(labels(tied, 10).iloc[0], labels(tied, 10).iloc[1])

    def test_macd_source_parameter_uses_one_over_s_alpha(self):
        dates = pd.bdate_range('2020-01-01', periods=40)
        values = pd.Series(100 + np.arange(40, dtype=float), index=dates)
        expected = values.ewm(alpha=1 / 8, adjust=False, min_periods=8).mean()
        actual = reset_ewm(values, 8, one_over_s=True)
        pd.testing.assert_series_equal(actual, expected)


if __name__ == '__main__':
    unittest.main()
