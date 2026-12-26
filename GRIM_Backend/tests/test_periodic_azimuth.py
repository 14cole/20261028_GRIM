"""Check the one azimuth rule in crop, statistics, distributions and comparison."""
import unittest
import warnings

import numpy as np

from GRIM_Backend.datasets import periodic_azimuth as rule
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from GRIM_Backend.datasets.statistics_bands import band_statistics_dataset
from GRIM_Backend.datasets.transforms import crop_dataset, offset_db
from GRIM_Backend.plotting import distribution_analysis, engineering_tools, sweep_analysis
from GRIM_Backend.plotting.modes import common, sector_stats_mode
from GRIM_Backend.plotting.modes.compare_mode import rf_agreement_statistics
from GRIM_Backend.scripting.action_recipe import ActionRecipe, axis_units

TURN = np.arange(0.0, 360.5, 5.0)  # 0 and 360 are both stored
LOBE = 0.01 + 100.0 * 10.0 ** (-(np.minimum(TURN, 360.0 - TURN) / 6.0) ** 2)


def dataset(azimuth, power, unit="deg"):
    return RcsGrid(azimuth, [0.0], [10.0], ["VV"], rcs_power=np.reshape(power, (len(azimuth), 1, 1, 1)),
                   units={"azimuth": unit, "elevation": unit, "frequency": "GHz"})


class Rule(unittest.TestCase):
    def test_intervals_of_a_crop(self):
        degrees = np.arange(0.0, 361.0)
        for start, stop, expected in (
            (350, 10, [*range(0, 11), *range(350, 361)]), (-10, 10, [*range(0, 11), *range(350, 360)]),
            (0, 10, range(0, 11)), (350, 360, range(350, 361)), (0, 360, range(0, 361)), (10, 350, range(10, 351)),
        ):
            with self.subTest(start=start, stop=stop):
                np.testing.assert_array_equal(
                    degrees[rule.in_interval(degrees, start, stop, by_position=True)], list(expected))

    def test_a_sector_holds_both_samples_of_a_repeated_direction(self):
        for degrees in (np.arange(0.0, 361.0), np.arange(-180.0, 181.0)):
            for start, stop in ((-10, 10), (350, 10), (0, 10), (170, 190), (-180, -170), (170, 180)):
                with self.subTest(first=degrees[0], start=start, stop=stop):
                    offsets = (degrees - start) % 360.0
                    np.testing.assert_array_equal(
                        rule.in_interval(degrees, start, stop), offsets <= (stop - start) % 360.0)

    def test_the_first_sample_stands_for_a_direction(self):
        degrees = np.arange(0.0, 361.0)
        for start, stop in ((350.0, 10.0), (300.0, 60.0), (-10.0, 10.0), (0.0, 10.0), (0.1, 360.1)):
            with self.subTest(start=start, stop=stop):
                order, angles = rule.interval_order(degrees, start, stop)
                self.assertIn(0, order)
                self.assertNotIn(360, order)
                self.assertTrue(np.all(np.diff(angles) > 0.5))
                np.testing.assert_allclose((angles - degrees[order]) % 360.0 % 360.0, 0.0, atol=1e-9)

    def test_repeats_and_differences(self):
        repeats, firsts = rule.repeated_directions(np.arange(0.0, 361.0))
        self.assertEqual((repeats.tolist(), firsts.tolist()), ([360], [0]))
        self.assertEqual(rule.repeated_directions(np.arange(-180.0, 180.0))[0].size, 0)
        self.assertAlmostEqual(float(rule.separation(359.0, 1.0)), -2.0)

    def test_a_closing_look_in_rounded_radians_is_the_first_direction(self):
        radians = np.round(np.deg2rad(np.arange(0.0, 361.0)), 6)
        self.assertEqual(rule.distinct_directions(radians, 2.0 * np.pi).size, 360)
        self.assertEqual(rule.distinct_directions(np.rad2deg(radians)).size, 360)

    def test_every_look_of_a_longer_sweep_counts(self):
        sweep = np.arange(-1.0, 362.0)
        self.assertEqual(rule.distinct_directions(sweep).size, sweep.size)
        self.assertEqual(rule.distinct_directions(sweep, every_turn=True).size, 360)
        for start, stop in ((-10, 10), (350, 10), (350, 370)):
            with self.subTest(start=start, stop=stop):
                directions = sweep[rule.in_interval(sweep, start, stop)] % 360.0
                self.assertEqual(sorted(set(directions)), [*range(0, 11), *range(350, 360)])
        by_position = sweep[rule.in_interval(sweep, 350, 370, by_position=True)]
        np.testing.assert_array_equal(by_position, np.arange(350.0, 362.0))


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

    def test_a_longer_sweep_is_cropped_by_position(self):
        cropped = crop_dataset(dataset(np.arange(0.0, 721.0), np.ones(721)), azimuth_range=(370.0, 380.0))
        np.testing.assert_array_equal(cropped.azimuths, np.arange(370.0, 381.0))

    def test_a_step_through_the_seam_keeps_every_pass(self):
        grid = dataset(np.arange(-1.0, 362.0), np.ones(363))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            cropped = crop_dataset(grid, azimuth_range=(349.0, 11.0), azimuth_stride=2)
        np.testing.assert_array_equal(cropped.azimuths, [*range(-1, 12, 2), *range(349, 362, 2)])

    def test_a_step_on_a_longer_sweep(self):
        for name, azimuth, bounds in (
            ("two passes through 0", np.arange(-180.0, 541.0), (350.0, 10.0)),
            ("stored in pieces", np.r_[180.0:360.0, 0.0:180.0, 360.0:541.0], (170.0, 190.0)),
            ("stored in pieces, through 0", np.r_[180.0:360.0, 0.0:180.0, 360.0:541.0], (350.0, 10.0)),
        ):
            with self.subTest(name), warnings.catch_warnings():
                warnings.simplefilter("ignore")
                grid = dataset(azimuth, np.ones(len(azimuth)))
                every, some = (crop_dataset(grid, azimuth_range=bounds, azimuth_stride=step).azimuths for step in (1, 2))
                np.testing.assert_array_equal(some, every[every % 2 == 0])

    def test_a_step_on_a_very_fine_sweep(self):
        fine = np.arange(2001) * 1e-6
        for name, azimuth in (("rising", fine), ("falling", fine[::-1])):
            with self.subTest(name):
                grid = dataset(azimuth, np.ones(len(azimuth)), "rad")
                cropped = crop_dataset(grid, azimuth_range=(-0.1, 0.1), azimuth_stride=10)
                np.testing.assert_array_equal(cropped.azimuths, azimuth[::10])

    def test_the_result_says_which_side_it_kept(self):
        grid = dataset(np.arange(-180.0, 181.0), np.ones(361))
        front = "Azimuth -90 up to 90 deg, 181 looks"
        rear = "Azimuth 90 up to -90 deg through the seam, 182 looks"
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            self.assertEqual(operation_notes(crop_dataset(grid, azimuth_range=(-90.0, 90.0))), [front])
        for name, crop in (("crop_dataset", crop_dataset), ("axis_crop", RcsGrid.axis_crop)):
            with self.subTest(name), self.assertWarnsRegex(UserWarning, "90 up to -90 deg.*182 looks.*lower bound first"):
                cropped = crop(grid, azimuth_range=(90.0, -90.0))
            self.assertEqual(operation_notes(cropped), [rear])
            self.assertIn("90 up to -90 deg through the seam, 182 looks", cropped.history)
        recipe = ActionRecipe("rear", axis_units(grid), [
            {"kind": "function", "name": "crop_dataset", "args": [], "kwargs": {"azimuth_range": [90.0, -90.0]}},
            {"kind": "function", "name": "offset_db", "args": [], "kwargs": {"value_db": 1.0}}])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.assertEqual(operation_notes(recipe.run(grid), grid), [rear])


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

    def test_a_longer_sweep_counts_every_look(self):
        azimuth = np.arange(0.0, 371.0)
        power = np.full(371, 0.01)
        power[365] = 10.0
        grid = dataset(azimuth, power)
        everything = (np.arange(371), [0], [0], [0])
        for name, expected in (("mean", power.mean()), ("max", 10.0), ("percentile", np.percentile(power, 99.9))):
            with self.subTest(name):
                reduced = grid.statistics_dataset(name, axes=("azimuth",), percentile=99.9, interpolate=True)
                self.assertAlmostEqual(float(reduced.power[0, 0, 0, 0]), expected, places=9)
        _x, mean, label, _key = next(iter(sweep_analysis.iter_series(
            "run", grid, grid, everything, sweep_axis="frequency", config={"mode": "mean"}, scale="linear")))
        self.assertAlmostEqual(float(mean[0]), power.mean(), places=9)
        self.assertIn("371/371", label)
        self.assertEqual(distribution_analysis.population(grid, everything, scale="linear")["counts"]["valid"], 371)
        self.assertAlmostEqual(
            engineering_tools.measure_trace(azimuth, power, x_label="Azimuth (deg)")["mean"], power.mean())

    def test_a_sector_through_the_seam_of_a_longer_sweep(self):
        azimuth = np.arange(-1.0, 362.0)
        grid = dataset(azimuth, np.where((azimuth % 360.0) <= 10.0, 1.0, 0.01))
        inside = (azimuth % 360.0 <= 10.0) | (azimuth % 360.0 >= 350.0)
        expected = float(grid.power[inside].mean())
        reduced = band_statistics_dataset(grid, statistic="mean", azimuth_band=(-10.0, 10.0))
        self.assertAlmostEqual(float(reduced.power[0, 0, 0, 0]), expected, places=9)
        self.assertAlmostEqual(self.sector(grid, -10.0, 10.0)["mean"], expected, places=9)

    @staticmethod
    def sector(grid, start, stop):
        sector = common.parse_sectors(f"{start}:{stop}", grid.azimuths)[0]
        members = np.flatnonzero(sector.contains(grid.azimuths))
        return sector_stats_mode.cut_statistics(sector_stats_mode.SectorCut(
            "run", grid, grid.azimuths[members], members, 0, np.array([0]), 0, (10e9, 10e9), sector, "box"), 90.0)

    def test_a_sector_uses_the_closing_look(self):
        grid = dataset(np.arange(0.0, 361.0), np.r_[np.full(360, 0.01), 2.0])
        missing = dataset(np.arange(0.0, 361.0), np.r_[np.nan, np.full(359, 0.01), 2.0])
        for start, stop, looks in ((-10.0, 10.0, 21), (350.0, 10.0, 21), (0.0, 10.0, 11)):
            with self.subTest(start=start, stop=stop):
                filled = (2.0 + 0.01 * (looks - 1)) / looks
                peak, mean, instead = (
                    band_statistics_dataset(data, statistic=name, azimuth_band=(start, stop))
                    for data, name in ((grid, "max"), (grid, "mean"), (missing, "mean")))
                for result, expected in ((peak, 2.0), (mean, 0.01), (instead, filled)):
                    np.testing.assert_allclose(result.power, expected, rtol=1e-9)
                for result in (peak, mean):
                    self.assertRegex(" ".join(operation_notes(result)), "Azimuths 0 and 360 deg are one direction")
                if start < stop:  # the result covers the stretch between the bounds
                    self.assertNotIn(360.0, peak.azimuths)
                table = self.sector(grid, start, stop)
                self.assertEqual((table["max"], table["count"]), (2.0, looks))
                self.assertAlmostEqual(table["mean"], 0.01)
                self.assertAlmostEqual(self.sector(missing, start, stop)["mean"], filled)

    def test_a_difference_in_a_weak_channel_is_reported(self):
        power = np.tile([1.0, 1.0e-6], (361, 1))
        power[360, 1] = 2.0e-6
        grid = RcsGrid(np.arange(0.0, 361.0), [0.0], [10.0], ["HH", "HV"], rcs_power=power[:, None, None, :])
        self.assertRegex(rule.repeat_note(grid), "differ by up to 3 dB")

    def test_two_different_closing_looks(self):
        for closing, extreme in ((2.0, "max"), (0.001, "min")):
            with self.subTest(extreme):
                power = np.full(361, 0.01)
                power[360] = closing
                grid = dataset(np.arange(0.0, 361.0), power)
                reduced = grid.statistics_dataset(extreme, axes=("azimuth",))
                self.assertAlmostEqual(float(reduced.power[0, 0, 0, 0]), closing, places=9)
                mean = grid.statistics_dataset("mean", axes=("azimuth",))
                self.assertAlmostEqual(float(mean.power[0, 0, 0, 0]), 0.01, places=9)
                self.assertAlmostEqual(self.sector(grid, 0.0, 360.0)[extreme], closing, places=9)
                for result in (reduced, mean, band_statistics_dataset(grid, statistic="mean")):
                    self.assertRegex(" ".join(operation_notes(result)), "Azimuths 0 and 360 deg are one direction")
                    self.assertIn("are one direction", result.history)
        _x, peak, label, _key = next(iter(sweep_analysis.iter_series(
            "run", dataset(TURN, np.r_[LOBE[:-1], 500.0]), dataset(TURN, LOBE), (np.arange(73), [0], [0], [0]),
            sweep_axis="frequency", config={"mode": "max"}, scale="linear")))
        self.assertAlmostEqual(float(peak[0]), 500.0)
        self.assertIn("72/72", label)
        self.assertEqual(operation_notes(dataset(TURN, LOBE).statistics_dataset("mean", axes=("azimuth",))), [])

    def test_peak_shift_is_the_short_way_around(self):
        azimuth = np.arange(-180.0, 181.0)
        def lobe(center):
            return 1e-3 + np.exp(-(rule.separation(azimuth, center) / 2.0) ** 2)
        shift = rf_agreement_statistics(azimuth, lobe(179.0), lobe(-179.0), period=360.0).peak_offset
        self.assertAlmostEqual(abs(shift), 2.0)


class Ratio(unittest.TestCase):
    def test_a_ratio_beyond_single_precision_is_kept(self):
        numerator, null = (RcsGrid([0.0, 1.0], [0.0], [10.0], ["VV"], rcs_power=np.float32(power).reshape(2, 1, 1, 1))
                           for power in ([1.0, 1.0], [1.0, 1.0e-40]))
        for first, second, expected in ((numerator, null, 400.0), (null, numerator, -400.0)):
            ratio = first.arithmetic_db_subtract(second)
            np.testing.assert_allclose(10.0 * np.log10(ratio.power.ravel()), [0.0, expected], atol=1.0e-3)

    def test_an_offset_beyond_single_precision_is_kept(self):
        for level, offset in ((1.0e38, 20.0), (1.0e-37, -20.0)):
            grid = RcsGrid([0.0, 1.0], [0.0], [10.0], ["VV"], rcs_power=np.float32([1.0, level]).reshape(2, 1, 1, 1))
            np.testing.assert_allclose(offset_db(grid, offset).power.ravel(),
                                       np.array([1.0, level]) * 10.0 ** (offset / 10.0), rtol=1.0e-6)
            self.assertEqual(offset_db(grid, 1.0).power.dtype, np.float32)


if __name__ == "__main__":
    unittest.main()
