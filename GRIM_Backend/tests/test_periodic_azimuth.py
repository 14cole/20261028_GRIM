"""Check the one azimuth rule in crop, statistics, distributions and comparison."""
import unittest

import numpy as np

from GRIM_Backend.datasets import periodic_azimuth as rule
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import crop_dataset
from GRIM_Backend.plotting import distribution_analysis, sweep_analysis
from GRIM_Backend.plotting.modes.compare_mode import rf_agreement_statistics

TURN = np.arange(0.0, 360.5, 5.0)  # 0 and 360 are both stored
LOBE = 0.01 + 100.0 * 10.0 ** (-(np.minimum(TURN, 360.0 - TURN) / 6.0) ** 2)


def dataset(azimuth, power, unit="deg"):
    return RcsGrid(azimuth, [0.0], [10.0], ["VV"], rcs_power=np.reshape(power, (len(azimuth), 1, 1, 1)),
                   units={"azimuth": unit, "elevation": unit, "frequency": "GHz"})


class Rule(unittest.TestCase):
    def test_intervals(self):
        degrees = np.arange(0.0, 361.0)
        for start, stop, expected in (
            (350, 10, [*range(0, 11), *range(350, 361)]), (-10, 10, [*range(0, 11), *range(350, 360)]),
            (0, 10, range(0, 11)), (350, 360, range(350, 361)), (0, 360, range(0, 361)), (10, 350, range(10, 351)),
        ):
            with self.subTest(start=start, stop=stop):
                np.testing.assert_array_equal(degrees[rule.in_interval(degrees, start, stop)], list(expected))

    def test_repeats_and_differences(self):
        repeats, firsts = rule.repeated_directions(np.arange(0.0, 361.0))
        self.assertEqual((repeats.tolist(), firsts.tolist()), ([360], [0]))
        self.assertEqual(rule.repeated_directions(np.arange(-180.0, 180.0))[0].size, 0)
        self.assertAlmostEqual(float(rule.separation(359.0, 1.0)), -2.0)


class Crop(unittest.TestCase):
    def test_range_through_the_seam(self):
        degrees = np.arange(0.0, 361.0)
        expected = np.r_[0.0:11.0, 350.0:361.0]
        for unit, scale in (("deg", 1.0), ("rad", np.pi / 180.0)):
            with self.subTest(unit):
                grid = dataset(degrees * scale, np.ones(361), unit)
                cropped = crop_dataset(grid, azimuth_range=(350.0 * scale, 10.0 * scale))
                np.testing.assert_allclose(cropped.azimuths, expected * scale)

    def test_ordinary_range_is_unchanged(self):
        cropped = crop_dataset(dataset(TURN, LOBE), azimuth_range=(10.0, 50.0), azimuth_stride=2)
        np.testing.assert_array_equal(cropped.azimuths, [10.0, 20.0, 30.0, 40.0, 50.0])


class Statistics(unittest.TestCase):
    def test_dataset_statistics_count_the_seam_once(self):
        for name, expected in (("mean", LOBE[:-1].mean()), ("std", LOBE[:-1].std()), ("max", LOBE.max()),
                               ("median", np.median(LOBE[:-1]))):
            with self.subTest(name):
                reduced = dataset(TURN, LOBE).statistics_dataset(name, axes=("azimuth",))
                self.assertAlmostEqual(float(reduced.power[0, 0, 0, 0]), expected, places=9)

    def test_the_repeat_stands_in_for_a_missing_first_sample(self):
        power = LOBE.copy()
        power[0] = np.nan
        reduced = dataset(TURN, power).statistics_dataset("mean", axes=("azimuth",))
        self.assertAlmostEqual(float(reduced.power[0, 0, 0, 0]), LOBE[:-1].mean(), places=9)

    def test_sweep_and_cdf(self):
        grid, selection = dataset(TURN, LOBE), (np.arange(73), [0], [0], [0])
        _x, mean, label, _key = next(iter(sweep_analysis.iter_series(
            "run", grid, grid, selection, sweep_axis="frequency", config={"mode": "mean"}, scale="linear")))
        self.assertAlmostEqual(float(mean[0]), LOBE[:-1].mean(), places=9)
        self.assertIn("72/72", label)
        config = distribution_analysis.options({"grouping": "sector"})
        sectors = [distribution_analysis.prepare_curve("run", grid, part, name, config, scale="linear")
                   for part, name in distribution_analysis.groups(
                       grid, grid, selection, config, azimuths=TURN, frequencies=np.array([10.0]))]
        self.assertEqual([curve["population"]["counts"]["valid"] for curve in sectors], [6] * 12)

    def test_peak_shift_is_the_short_way_round(self):
        azimuth = np.arange(-180.0, 181.0)
        def lobe(center):
            return 1e-3 + np.exp(-(rule.separation(azimuth, center) / 2.0) ** 2)
        shift = rf_agreement_statistics(azimuth, lobe(179.0), lobe(-179.0), period=360.0).peak_offset
        self.assertAlmostEqual(abs(shift), 2.0)


if __name__ == "__main__":
    unittest.main()
