"""Check that RF Compare scores follow the size of the error."""
import unittest

import numpy as np

from GRIM_Backend.plotting.modes import compare_mode


def gain(decibels):
    return 10.0 ** (np.asarray(decibels, dtype=float) / 10.0)


class MagnitudeAgreement(unittest.TestCase):
    def setUp(self):
        self.x = np.linspace(-60.0, 60.0, 361)
        self.flat = np.ones(361)
        self.sinc = np.sinc(self.x / 6.0) ** 2 + 1.0e-4
        self.rng = np.random.default_rng(0)

    def score(self, left, right):
        return compare_mode.rf_agreement_statistics(self.x, left, right).score

    def test_identical_responses_score_100(self):
        for trace in (self.flat, self.sinc):
            self.assertAlmostEqual(self.score(trace, trace), 100.0, places=9)

    def test_flat_responses_score_by_level_error(self):
        for error, minimum in ((0.04, 99.0), (0.1, 99.0), (0.5, 95.0), (1.0, 90.0)):
            self.assertGreater(self.score(self.flat, self.flat * gain(error)), minimum, error)
        noisy = self.flat * gain(self.rng.normal(scale=0.05, size=361))
        self.assertGreater(self.score(self.flat, noisy), 99.0)

    def test_score_falls_as_level_error_grows(self):
        for trace in (self.flat, self.sinc):
            scores = [self.score(trace, trace * gain(e)) for e in (0, .1, .5, 1, 2, 3, 6, 10)]
            self.assertTrue(np.all(np.diff(scores) < 0.0), scores)
        self.assertLess(self.score(self.flat, self.flat * gain(6.0)), 10.0)

    def test_same_error_scores_alike_on_flat_and_patterned_traces(self):
        for error in (0.1, 0.5, 1.0):
            flat = self.score(self.flat, self.flat * gain(error))
            patterned = self.score(self.sinc, self.sinc * gain(error))
            self.assertLess(abs(flat - patterned), 3.0, error)

    def test_varying_patterns_keep_the_standard_concordance(self):
        left = self.sinc
        right = left * gain(self.rng.normal(scale=3.0, size=361))
        statistics = compare_mode.rf_agreement_statistics(self.x, left, right)
        for value, a, b in ((statistics.linear_ccc, left, right),
                            (statistics.log_ccc, 10 * np.log10(left), 10 * np.log10(right))):
            expected = 2 * np.mean((a - a.mean()) * (b - b.mean())) / (
                a.var() + b.var() + (a.mean() - b.mean()) ** 2)
            self.assertAlmostEqual(value, expected, places=12)

    def test_95_percent_of_the_points_lie_within_the_stated_bound(self):
        for count in (2, 10, 20, 37, 60, 100, 361):
            with self.subTest(count):
                error = self.rng.permutation(np.arange(1.0, count + 1.0) * 10.0 / count)
                right = self.rng.exponential(size=count)
                bound = compare_mode.rf_agreement_statistics(np.arange(count), right * gain(error), right).p95_db
                within = np.count_nonzero(error <= bound + 1e-9)
                self.assertGreaterEqual(100 * within, 95 * count)
                self.assertLess(100 * (within - 1), 95 * count)     # No smaller bound would do.

    def test_unrelated_patterns_stay_low(self):
        left, right = self.rng.exponential(size=(2, 361))
        self.assertLess(self.score(left, right), 15.0)

    def test_score_does_not_depend_on_absolute_level(self):
        right = self.flat * gain(0.5)
        reference = self.score(self.flat, right)
        for scale in (1.0e-12, 1.0e9):
            self.assertAlmostEqual(self.score(self.flat * scale, right * scale), reference, places=6)


class PhaseAgreement(unittest.TestCase):
    def score(self, difference):
        x = np.arange(len(difference), dtype=float)
        return compare_mode.phase_agreement_statistics(x, difference, np.zeros(len(x))).score

    def test_scale_runs_from_unrelated_to_identical(self):
        self.assertAlmostEqual(self.score(np.zeros(100)), 100.0, places=9)
        self.assertAlmostEqual(self.score(np.full(100, 60.0)), 50.0, places=9)
        self.assertAlmostEqual(self.score(np.full(100, 180.0)), 0.0, places=9)
        unrelated = np.random.default_rng(1).uniform(-180.0, 180.0, 20000)
        self.assertLess(self.score(unrelated), 3.0)

    def test_phases_that_cancel_have_no_mean_difference(self):
        x = np.arange(120.0)
        for name, difference, expected in (
                ("opposite", np.tile([0.0, 180.0], 60), np.nan), ("three ways", np.tile([10.0, 130.0, 250.0], 40), np.nan),
                ("nearly opposite", np.tile([0.0, 179.0], 60), 89.5), ("one way", np.full(120, -170.0), -170.0)):
            for kind in (np.float64, np.float32):
                with self.subTest(name, kind=kind.__name__):
                    statistics = compare_mode.phase_agreement_statistics(x, difference.astype(kind), np.zeros(120, kind))
                    np.testing.assert_allclose(statistics.mean_error, expected, atol=1e-3)


class Sector(unittest.TestCase):
    def test_the_first_of_two_closing_looks_counts(self):
        azimuth = np.arange(0.0, 361.0)
        for start, stop in ((350.0, 10.0), (300.0, 60.0), (-10.0, 10.0), (0.0, 360.0)):
            with self.subTest(start=start, stop=stop):
                order, _angles = compare_mode._sector_sample_order(
                    azimuth, compare_mode._azimuth_sector(start, stop, 360.0), tolerance=1e-6)
                self.assertIn(0, order)
                self.assertNotIn(360, order)


if __name__ == "__main__":
    unittest.main()
