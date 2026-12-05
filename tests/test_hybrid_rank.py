import unittest
from pathlib import Path

import pandas as pd

from lab import hybrid_rank as hybrid


class HybridRankTests(unittest.TestCase):
    def test_fixed_blend_is_half_rank_and_ignores_outcomes(self):
        g = pd.DataFrame({
            'decision': pd.Timestamp('2025-01-31'), 'ticker': ['A', 'B', 'C', 'D'],
            'prediction': [.1, .5, .2, .4], 'mom12_1': [.4, .1, .3, .2],
            'mom6': [.3, .1, .4, .2], 'mom1': [.2, .1, .4, .3],
            'target': [100., -100., 10., 0.],
        })
        scores, components = hybrid.score_decision(g)
        expected = (g.prediction.rank(pct=True)+g.mom12_1.rank(pct=True))/2
        pd.testing.assert_series_equal(scores['lambdamart_plus_mom12_1'], expected)
        changed = g.copy(); changed['target'] = changed.target.iloc[::-1].to_numpy()
        more, more_components = hybrid.score_decision(changed)
        for name in hybrid.VARIANTS:
            pd.testing.assert_series_equal(scores[name], more[name])
        pd.testing.assert_frame_equal(components, more_components)

    @unittest.skipUnless(Path('artifacts/lseg_runs/20261008T045750866811Z/ndx/lambdamart/predictions.csv').exists(),
                         'requires frozen LSEG study')
    def test_saved_sources_match_all_original_monthly_selections(self):
        schedules, scores, overlaps = hybrid.schedules_and_scores()
        self.assertEqual(len(scores.model.unique()), 2)
        self.assertEqual(len(overlaps), 48)
        self.assertTrue(all(len(schedules[name]) == 25 for name in hybrid.VARIANTS))
        self.assertTrue(all(len(row['top']) == 10 for name in hybrid.VARIANTS for row in schedules[name][:-1]))

    @unittest.skipUnless(Path('data/processed/latest_hybrid_rank.json').exists(),
                         'requires executed hybrid study')
    def test_registered_hybrid_artifacts_verify(self):
        if (hybrid.get_run()/'manifest.json').exists():
            self.assertEqual(hybrid.verify(), hybrid.get_run())
