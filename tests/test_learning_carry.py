import unittest

import numpy as np
import pandas as pd

from lab.learning_carry import carry_copy


class PreviousCloseLearningSensitivityTests(unittest.TestCase):
    def test_past_only_stock_fill_preserves_source_and_benchmark(self):
        dates = pd.bdate_range('2023-01-02', periods=6)
        source = pd.DataFrame({'ABC.OQ': [np.nan, 10., np.nan, np.nan, 11., np.nan],
                               '.SPX': [100., 101., np.nan, 102., 103., 104.]}, index=dates)
        original = source.copy(deep=True)
        filled, mask = carry_copy(source)
        self.assertTrue(source.equals(original))
        self.assertTrue(np.isnan(filled['ABC.OQ'].iloc[0]))
        self.assertEqual(filled['ABC.OQ'].tolist()[1:], [10., 10., 10., 11., 11.])
        self.assertEqual(mask['ABC.OQ'].tolist(), [False, False, True, True, False, True])
        self.assertTrue(filled['.SPX'].equals(source['.SPX']))

    def test_future_price_cannot_change_earlier_carry(self):
        dates = pd.bdate_range('2023-01-02', periods=4)
        base = pd.DataFrame({'ABC.OQ': [10., np.nan, np.nan, 11.], '.SPX': [100., 101., 102., 103.]}, index=dates)
        a, _ = carry_copy(base)
        changed = base.copy()
        changed.iloc[-1, 0] = 999.
        b, _ = carry_copy(changed)
        self.assertTrue(a.iloc[:3].equals(b.iloc[:3]))

    def test_nonpositive_observed_close_is_rejected(self):
        frame = pd.DataFrame({'ABC.OQ': [10., -1.], '.SPX': [100., 101.]},
                             index=pd.bdate_range('2023-01-02', periods=2))
        with self.assertRaises(ValueError):
            carry_copy(frame)


if __name__ == '__main__':
    unittest.main()
