"""Check that Measure averages power, whichever unit the trace is drawn in."""
import unittest

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.engineering_tools import dataset_cut, linear_power_summary, measure_trace

RCS, WIDTH = "RCS (dBsm)", "Scattering Width (dBke)"


def mean(levels, x=None, *, y_label=RCS, **options):
    x = np.arange(len(levels), dtype=float) if x is None else x
    return measure_trace(x, levels, y_label=y_label, **options)


class PowerMean(unittest.TestCase):
    def test_decibel_trace_averages_power(self):
        for label in (RCS, WIDTH, "RCS P50 (dBsm)", "Mixed dB", "dBsm", "Native log level (units in legend)"):
            with self.subTest(label):
                result = mean([0.0, -20.0], y_label=label)
                self.assertAlmostEqual(result["mean"], 10.0 * np.log10((1.0 + 0.01) / 2.0))
                self.assertAlmostEqual(result["mean_of_db"], -10.0)

    def test_zero_power_counts_and_missing_samples_do_not(self):
        result = mean([0.0, -np.inf, np.nan, 0.0, -np.inf])
        self.assertAlmostEqual(result["mean"], 10.0 * np.log10(0.5))
        self.assertEqual((result["mean_of_db"], result["finite_count"]), (0.0, 2))

    def test_extreme_levels_stay_finite(self):
        for level in (-4000.0, 4000.0):
            self.assertAlmostEqual(mean([level, level - 20.0])["mean"] - level, 10.0 * np.log10(0.505))

    def test_other_ordinates_keep_their_plain_mean(self):
        for label in ("RCS (m²)", "Phase (deg)", "Samples at or below level (%)", ""):
            with self.subTest(label):
                result = mean([1.0, 100.0], y_label=label)
                self.assertEqual(result["mean"], 50.5)
                self.assertNotIn("mean_of_db", result)


class RepeatedDirection(unittest.TestCase):
    def test_a_closed_sweep_counts_its_seam_once(self):
        degrees, levels = np.arange(0.0, 361.0, 90.0), np.array([20.0, 0.0, 0.0, 0.0, 20.0])
        for label, scale in (("Azimuth (deg)", 1.0), ("Azimuth (rad)", np.pi / 180.0)):
            with self.subTest(label):
                result = mean(levels, degrees * scale, x_label=label)
                self.assertAlmostEqual(result["mean"], 10.0 * np.log10(103.0 / 4.0))
        self.assertAlmostEqual(mean(levels, degrees, x_label="Frequency (GHz)")["mean"], 10.0 * np.log10(203.0 / 5.0))

    def test_a_region_keeps_the_only_copy_it_holds(self):
        result = mean([20.0, 0.0, 0.0, 0.0, 20.0], np.arange(0.0, 361.0, 90.0),
                      x_label="Azimuth (deg)", region=(200.0, 360.0))
        self.assertAlmostEqual(result["mean"], 10.0 * np.log10(101.0 / 2.0))

    def test_trace_native_cut_and_dataset_statistics_agree(self):
        azimuth = np.arange(0.0, 361.0, 5.0)
        power = np.random.default_rng(0).exponential(size=azimuth.size)
        power[-1] = power[0]
        power[7] = 0.0
        grid = RcsGrid(azimuth, [0.0], [10.0], ["VV"], rcs_power=power[:, None, None, None],
                       units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})
        cut = dataset_cut(grid, "azimuth", polarization="VV")
        expected = power[:-1].mean()
        self.assertAlmostEqual(linear_power_summary(cut)["mean"], expected, places=6)
        trace = measure_trace(cut.x, cut.db, x_label="Azimuth (deg)", y_label=RCS)
        self.assertAlmostEqual(10.0 ** (trace["mean"] / 10.0), expected, places=6)
        reduced = grid.statistics_dataset("mean", axes=("azimuth",))
        self.assertAlmostEqual(float(reduced.power[0, 0, 0, 0]), expected, places=6)


if __name__ == "__main__":
    unittest.main()
