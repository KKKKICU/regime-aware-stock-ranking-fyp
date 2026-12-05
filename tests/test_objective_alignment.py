"""Synthetic software fixtures; no investment claims arise from these tests."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from lab.objective_alignment import MODES, fit_twins, metric_values, predict, validation_screen
from tests.test_momentum_anchor import fixture


class ObjectiveAlignmentTests(unittest.TestCase):
    def test_common_linear_and_exponential_metrics_match_independent_dcg(self):
        grades = np.array([3, 0, 2, 1])
        scores = np.array([.4, .3, .2, .1])
        actual = metric_values(grades, scores)
        discount = np.log2(np.arange(2, 6))
        for key, gain in [('linear_ndcg10', grades), ('exponential_ndcg10', 2.**grades-1)]:
            expected = (gain/discount).sum() / (np.sort(gain)[::-1]/discount).sum()
            self.assertAlmostEqual(actual[key], expected, places=12)
        self.assertNotEqual(actual['linear_ndcg10'], actual['exponential_ndcg10'])

    def test_only_native_gain_changes_and_actual_tree_fit_changes(self):
        q = fixture()
        with tempfile.TemporaryDirectory() as folder:
            models, records = fit_twins(q, '2020-01-01', Path(folder), 'unit')
            differing = [key for key in records[0]['params']
                         if records[0]['params'][key] != records[1]['params'][key]]
            self.assertEqual(differing, ['ndcg_exp_gain'])
            self.assertEqual(records[0]['training_sha256'], records[1]['training_sha256'])
            self.assertEqual(records[0]['native_objective']['lambdarank_param']['ndcg_exp_gain'], '0')
            self.assertEqual(records[1]['native_objective']['lambdarank_param']['ndcg_exp_gain'], '1')
            self.assertNotEqual(models[MODES[0]].get_booster().get_dump(),
                                models[MODES[1]].get_booster().get_dump())

    def test_future_targets_do_not_change_fits_or_inference(self):
        q = fixture()
        boundary = q.decision.max()
        changed = q.copy()
        changed.loc[changed.decision.eq(boundary), 'target'] = np.arange(20)*1e5
        with tempfile.TemporaryDirectory() as folder:
            one, a = fit_twins(q, boundary, Path(folder), 'one')
            two, b = fit_twins(changed, boundary, Path(folder), 'two')
            for i, mode in enumerate(MODES):
                first = predict(one[mode], q, mode, a[i]).prediction
                np.testing.assert_array_equal(first, predict(two[mode], q, mode, b[i]).prediction)
                polluted = q.assign(target=9999., label_end=pd.Timestamp('2099-01-01'))
                np.testing.assert_array_equal(first, predict(one[mode], polluted, mode, a[i]).prediction)

    def test_validation_screen_requires_all_folds_and_rank_ic_condition(self):
        rows = []
        for year in (2024,2025,2026):
            rows.extend([dict(year=year, model=MODES[0], exponential_ndcg10=.4, rank_ic=.02),
                         dict(year=year, model=MODES[1], exponential_ndcg10=.41, rank_ic=.03)])
        frame = pd.DataFrame(rows)
        self.assertTrue(validation_screen(frame)['passed'])
        frame.loc[frame.model.eq(MODES[1]), 'rank_ic'] = .01
        self.assertFalse(validation_screen(frame)['passed'])
        with self.assertRaises(ValueError):
            validation_screen(frame[frame.year.ne(2026)])


if __name__ == '__main__':
    unittest.main()
