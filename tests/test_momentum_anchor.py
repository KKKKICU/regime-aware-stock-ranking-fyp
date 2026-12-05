"""Synthetic fixtures validate inference boundaries, not investment performance."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

from lab.momentum_anchor import (COMPACT, MODES, fit_pair, mature_rows,
                                 momentum_prior, predict_frame)


def fixture():
    rng = np.random.default_rng(42)
    rows = []
    for date in pd.date_range('2018-01-31', periods=6, freq='ME'):
        for i in range(20):
            feature = dict(zip(COMPACT, rng.normal(size=len(COMPACT))))
            target = .5 * feature['mom12_1'] - .2 * feature['mom1'] + rng.normal(scale=.1)
            rows.append(dict(decision=date, label_end=date + pd.Timedelta(days=25),
                             ticker=f'T{i:02d}', target=target, **feature))
    result = pd.DataFrame(rows)
    result['momentum_margin'] = momentum_prior(result)
    return result


class MomentumAnchorTests(unittest.TestCase):
    def test_prior_uses_all_candidates_independently_of_future_labels(self):
        q = pd.DataFrame(dict(decision=pd.to_datetime(['2020-01-31'] * 4),
            ticker=['A', 'B', 'C', 'D'], mom12_1=[0., 1., 1., 2.],
            target=[1., 2., np.nan, -10.]))
        original = momentum_prior(q)
        pd.testing.assert_series_equal(original, momentum_prior(q.assign(target=[-999., 0., 5., 999.])))
        self.assertAlmostEqual(original.sum(), 0.)
        self.assertEqual(original.iloc[1], original.iloc[2])
        self.assertAlmostEqual(original.iloc[0], -.375)
        self.assertAlmostEqual(original.iloc[3], .375)
        kept = q.assign(momentum_margin=original).dropna(subset=['target'])
        self.assertEqual(kept.loc[1, 'momentum_margin'], 0.)
        self.assertNotEqual(kept.loc[3, 'momentum_margin'], momentum_prior(kept).loc[3])

    def test_strict_label_end_boundary(self):
        q = fixture()
        cutoff = q.label_end.min()
        with self.assertRaises(ValueError):
            mature_rows(q, cutoff)
        result = mature_rows(q, cutoff + pd.Timedelta(days=1))
        self.assertEqual(len(result), 20)
        self.assertTrue(result.label_end.lt(cutoff + pd.Timedelta(days=1)).all())

    def test_saved_actual_ranker_needs_prior_and_ignores_outcome_columns(self):
        q = fixture()
        case = q.loc[q.decision.eq(q.decision.max())].copy()
        with tempfile.TemporaryDirectory() as directory:
            models, records = fit_pair(q, '2020-01-01', Path(directory), 'unit')
            self.assertEqual(records[0]['params'], records[1]['params'])
            for mode, record in zip(MODES, records):
                scored = predict_frame(models[mode], case, mode)
                altered = case.assign(target=np.arange(len(case)) * 1e6,
                                      label_end=pd.Timestamp('2099-01-01'))
                np.testing.assert_array_equal(scored.prediction,
                                               predict_frame(models[mode], altered, mode).prediction)
                loaded = xgb.XGBRanker()
                loaded.load_model(record['model_path'])
                np.testing.assert_allclose(scored.prediction,
                    predict_frame(loaded, case, mode).prediction, rtol=0, atol=1e-8)
                self.assertGreater(scored.prediction.nunique(), 1)
            with self.assertRaises(AttributeError):
                predict_frame(models[MODES[1]], case.drop(columns='momentum_margin'), MODES[1])

    def test_future_label_changes_cannot_change_fitted_model(self):
        q = fixture()
        earlier = q.decision.lt(q.decision.max())
        boundary = q.loc[~earlier, 'decision'].min()
        changed = q.copy()
        changed.loc[~earlier, 'target'] = np.arange((~earlier).sum()) * 1e6
        with tempfile.TemporaryDirectory() as directory:
            one, info1 = fit_pair(q, boundary, Path(directory), 'one')
            two, info2 = fit_pair(changed, boundary, Path(directory), 'two')
            self.assertEqual(info1[0]['training_rows_sha256'], info2[0]['training_rows_sha256'])
            for mode in MODES:
                np.testing.assert_array_equal(predict_frame(one[mode], q, mode).prediction,
                                               predict_frame(two[mode], q, mode).prediction)


if __name__ == '__main__':
    unittest.main()
