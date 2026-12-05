import unittest

from lab.exit_replay import RUN
from lab.portfolio_size_sensitivity import SIZES, observed_rank_diagnostics, ordered_schedules


class PortfolioSizeSensitivityTests(unittest.TestCase):
    def test_frozen_orderings_keep_prefix_and_pit_eligibility(self):
        for market, sizes in SIZES.items():
            for strategy in ('lambdamart', 'momentum'):
                with self.subTest(market=market, strategy=strategy):
                    schedules, coverage = ordered_schedules(RUN / market, strategy, sizes)
                    self.assertEqual(len(coverage), 24 if market == 'ndx' else 36)
                    self.assertGreaterEqual(int(coverage.eligible_count.min()), max(sizes))
                    for n in sizes:
                        self.assertEqual(len(schedules[n]), len(coverage) + 1)
                        for base, enlarged in zip(schedules[10][:-1], schedules[n][:-1]):
                            self.assertEqual(enlarged['top'][:10], base['top'])
                            self.assertEqual(len(enlarged['top']), n)
                            self.assertTrue(set(enlarged['top']) <= set(enlarged['eligible']))

    def test_top10_rank_diagnostic_reproduces_frozen_nasdaq(self):
        actual = observed_rank_diagnostics(RUN / 'ndx', 'lambdamart', (10, 20))
        mean = actual[actual.cutoff.eq(10)].ndcg.mean()
        self.assertAlmostEqual(mean, 0.470878, places=5)
        self.assertEqual(actual.decision.nunique(), 24)


if __name__ == '__main__':
    unittest.main()
