"""Check that ISAR plots show and state no more of the scene than the samples support."""
from itertools import combinations
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from matplotlib.ticker import AutoLocator
import numpy as np
from PySide6.QtCore import Qt

from GRIM_Backend.isar.geometry import angular_bands, aperture_bands, blank_unsupported
from GRIM_Backend.isar.mask_geometry import load_mask, save_mask
from GRIM_Backend.isar.support import (image_outline, is_supported, look_limits, sampling_limits, spacing_weights,
                                       supported_half_extents, without_rounding)
from GRIM_Backend.plotting.modes import isar_mode
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.scripting.plotting import plot_datasets
from GRIM_Backend.plotting.spaced_ticks import space_ticks
from GRIM_Backend.tests.test_isar_formation import C0, dataset, field
from GRIM_Backend.ui.mask_cut import QFileDialog, open_mask_cut
from test_plot_window import WindowTestCase

POINT = ((0.0, 0.0, 1.0),)
WIDE_BAND = np.linspace(8.0e9, 12.0e9, 61)
NARROW_BAND = np.linspace(9.5e9, 10.5e9, 61)
SWEEP, BAND = np.arange(-20.0, 20.1, 0.5), np.linspace(9.0e9, 10.0e9, 21)
TWO_STEPS = np.r_[np.arange(-20.0, 0.0, 0.125), np.arange(0.0, 20.1, 0.5)]


def with_part(axis, first, last, step):
    """``axis`` with the steps ``step`` between two of its values."""
    part = np.linspace(first, last, round((last - first) / step) + 1)
    return np.sort(np.r_[axis[(axis < first) | (axis > last)], part])


class SupportedArea(unittest.TestCase):
    def test_the_acquired_steps_count(self):
        azimuth, frequency = np.arange(-10.0, 10.05, 0.1), WIDE_BAND
        expected = C0 / (4.0 * 12.0e9 * np.deg2rad(0.1)), C0 / (4.0 * np.diff(frequency).mean())
        gap = np.abs(azimuth) > 3.0
        for name, axes, factor in (
                ("full", (azimuth, frequency), 1.0), ("missing sector", (azimuth[gap], frequency), 1.0),
                ("missing band", (azimuth, np.delete(frequency, np.s_[20:40])), 1.0),
                ("repeated and unsorted", (np.r_[azimuth[::-1], azimuth[3]], frequency), 1.0),
                ("elevation", (azimuth, frequency, 60.0), 2.0)):
            with self.subTest(name):
                # The looks beside a missing sector support a little more than those in it would.
                np.testing.assert_allclose(supported_half_extents(*axes), np.multiply(expected, factor),
                                           rtol=2e-3 if name == "missing sector" else 1e-6)

    def test_the_coarsest_part_of_the_sweep_counts(self):
        expected = sampling_limits(SWEEP, BAND)
        cases = {f"0.1 degrees in {first} to {last}": (with_part(SWEEP, first, last, 0.1), BAND)
                 for first, last in ((-20.0, -10.0), (-5.0, 5.0), (10.0, 20.0), (-20.0, 18.0), (4.0, 5.0))}
        cases |= {f"10 MHz in {first} to {last} GHz": (SWEEP, with_part(BAND, 1.0e9 * first, 1.0e9 * last, 1.0e7))
                  for first, last in ((9.0, 9.3), (9.4, 9.7), (9.7, 10.0))}
        fine = with_part(SWEEP, 10.0, 20.0, 0.1)
        rng = np.random.default_rng(4)
        cases |= {"three steps": (with_part(with_part(SWEEP, -20.0, -8.0, 0.25), 8.0, 20.0, 0.1), BAND),
                  "through the seam": (np.sort(np.mod(with_part(SWEEP, -5.0, 5.0, 0.1), 360.0)), BAND),
                  "and a missing sector": (fine[(fine < -8.0) | (fine > -3.0)], BAND),
                  "and uneven looks": (fine + rng.uniform(-0.05, 0.05, len(fine)) * np.where(fine > 10.0, 0.1, 0.5), BAND)}
        for name, (azimuth, frequency) in cases.items():
            with self.subTest(name):
                # The highest frequency is the same in all of them.
                np.testing.assert_allclose(sampling_limits(azimuth, frequency), expected, rtol=0.03)
                self.assertEqual(len(angular_bands(range(len(azimuth)), np.unwrap(azimuth, period=360.0))),
                                 1 + ("missing" in name))

    def test_a_sweep_has_the_same_sectors_wherever_the_seam_lies(self):
        """A step that changes beside 0/360 once split the sweep there: 41, 1 and 191 looks instead of 233."""
        def sweep(*parts):
            return np.cumsum(np.concatenate([np.full(count, step) for count, step in parts]))

        for name, looks, count in (
                ("finer", sweep((20, 0.25), (30, 0.05)), 1), ("much finer", sweep((12, 1.0), (30, 0.1)), 1),
                ("two changes", sweep((9, 0.1), (12, 0.5), (15, 0.125)), 1),
                ("missing sector", sweep((15, 1.0), (1, 7.0), (8, 1.0), (15, 0.1)), 2)):
            expected = angular_bands(range(len(looks)), looks)
            self.assertEqual(len(expected), count)
            for low in (0.0, -180.0):
                for first in range(len(looks)):  # the first look past the seam
                    with self.subTest(name, low=low, first=first):
                        stored = np.round(np.mod(looks - looks[first], 360.0), 9) + low
                        order = np.argsort(stored)
                        bands, centers = aperture_bands(range(len(looks)), stored[order])
                        self.assertEqual(sorted(order[band].tolist() for band in bands), expected)
                        for band, center in zip(bands, centers):
                            through = 0 < first and {first - 1, first} <= set(order[band])
                            self.assertEqual(center is not None, through)
                            if through:
                                self.assertAlmostEqual(center, np.mean(looks[order[band]]) - looks[first] + low + 360.0, places=6)

    def test_a_full_circle_is_one_aperture_wherever_its_finer_part_lies(self):
        circle = np.arange(0.0, 360.1, 1.0)
        for first, last in ((80.0, 100.0), (0.0, 10.0), (1.0, 10.0), (2.0, 10.0), (350.0, 358.0), (350.0, 360.0)):
            for ends in ("0", "0 and 360", "-180", "-180 and 180"):
                with self.subTest(first=first, last=last, ends=ends):
                    looks = with_part(circle, first, last, 0.1)
                    looks = looks if "and" in ends else looks[:-1]
                    looks = looks - 180.0 if "180" in ends else looks
                    self.assertEqual(aperture_bands(range(len(looks)), looks), ([list(range(len(looks)))], [None]))

    def test_uneven_looks_and_missing_samples_do_not_make_a_sweep_coarser(self):
        rng = np.random.default_rng(5)
        steps = np.arange(len(SWEEP))
        for part in (0.05, 0.1, 0.25):
            with self.subTest(part=part):
                azimuth = SWEEP + 0.5 * rng.uniform(-part, part, len(SWEEP))
                np.testing.assert_allclose(sampling_limits(azimuth, BAND), sampling_limits(SWEEP, BAND), rtol=0.02)
                self.assertEqual(len(angular_bands(range(len(azimuth)), azimuth)), 1)
        for name, gone, count in (("one look", [40], 1), ("three looks", [15, 40, 62], 1), ("one sector", range(30, 37), 2),
                                  ("three sectors", [*range(14, 20), *range(38, 43), *range(60, 64)], 4)):
            with self.subTest(name):
                azimuth = np.delete(SWEEP, gone)
                np.testing.assert_allclose(sampling_limits(azimuth, BAND), sampling_limits(SWEEP, BAND), rtol=0.06)
                self.assertEqual(len(angular_bands(steps[:len(azimuth)], azimuth)), count)

    def test_two_passes_with_a_small_offset_are_one_aperture_with_the_area_of_one(self):
        expected = sampling_limits(SWEEP, BAND)
        for offsets in ((0.02,), (0.05,), (0.1,), (0.2,), (0.42,), (0.45,), (0.02, 0.05)):
            shifts = 0.5 * np.array((0.0, *offsets))
            with self.subTest(offsets=offsets):
                azimuth = np.sort((SWEEP[:, None] + shifts).ravel())
                self.assertEqual(len(angular_bands(range(len(azimuth)), azimuth)), 1)
                np.testing.assert_allclose(sampling_limits(azimuth, BAND), expected, rtol=0.03)
                frequency = np.sort((BAND[:, None] + 1.0e8 * shifts).ravel())
                along = sampling_limits(SWEEP, frequency)[1]
                self.assertAlmostEqual(along / expected[1], 1.0, delta=0.03)

    def test_an_even_sweep_keeps_its_area_when_its_positions_are_rounded(self):
        """Steps of 0.03, 0.03, 0.04 once counted as three passes, with a third of the area."""
        def half_up(values, decimals):  # as in a spreadsheet
            return np.sign(values) * np.floor(np.abs(values) * 10.0**decimals + 0.5 + 1e-9) / 10.0**decimals

        for points in (121, 151, 161, 201, 241, 301, 351):
            gigahertz = np.linspace(8.0, 12.0, points)
            expected = C0 / (4.0e9 * np.diff(gigahertz).mean())
            for rounded in (np.round, half_up):
                for decimals in (2, 3):
                    with self.subTest(points=points, decimals=decimals, rounded=rounded.__name__):
                        for stored in (1.0e9 * rounded(gigahertz, decimals),
                                       1.0e9 * rounded(gigahertz, decimals).astype(np.float32).astype(float)):
                            self.assertAlmostEqual(sampling_limits(SWEEP, stored)[1] / expected, 1.0, delta=1e-3)
        for step, unit in ((1.0 / 3.0, 0.1), (0.25, 0.1), (0.15, 0.1), (1.0 / 3.0, 0.05), (1.0 / 3.0, 0.01), (0.125, 0.01),
                           (1.5, 1.0), (0.7, 0.5), (0.05, 1.0 / 64.0), (0.1, 360.0 / 2**14)):
            azimuth = step * np.arange(-60, 61)
            expected = sampling_limits(azimuth, BAND)
            for rounded in (np.round, half_up):
                stored = unit * rounded(azimuth / unit, 0)
                for name, looks in (("plain", stored), ("shifted", stored + 201.234), ("missing sector", stored[np.r_[0:40, 47:121]]),
                                    ("32-bit radians", np.degrees(np.radians(stored).astype(np.float32).astype(float)))):
                    with self.subTest(name, step=step, unit=unit, rounded=rounded.__name__):
                        np.testing.assert_allclose(sampling_limits(looks, BAND), expected, rtol=0.01)

    def test_passes_on_a_decimal_grid_and_joined_rounded_sweeps_still_count(self):
        for offsets in ((0.05,), (0.1,), (0.15,), (0.1, 0.2)):
            azimuth = np.round(np.sort((SWEEP[:, None] + (0.0, *offsets)).ravel()), 2)
            for name, looks in (("azimuth", azimuth), ("missing sector", azimuth[np.r_[0:60, 73:len(azimuth)]])):
                with self.subTest(name, offsets=offsets):
                    np.testing.assert_allclose(sampling_limits(looks, BAND), sampling_limits(SWEEP, BAND), rtol=0.03)
        fine, coarse = np.arange(-20.0, 0.0, 1.0 / 3.0), np.arange(0.0, 20.1, 2.0 / 3.0)
        expected = sampling_limits(coarse, BAND)
        np.testing.assert_allclose(sampling_limits(np.round(np.r_[fine, coarse], 1), BAND), expected, rtol=0.03)

    def test_a_missing_look_does_not_split_a_rounded_sweep(self):
        for step in (0.15, 0.25, 0.35):
            azimuth = step * np.arange(-30, 31)
            for missing in range(3, 58, 3):
                exact, stored = (np.delete(axis, missing) for axis in (azimuth, np.round(azimuth, 1)))
                with self.subTest(step=step, missing=missing):
                    self.assertEqual(len(aperture_bands(range(60), stored)[0]), 1)
                    self.assertAlmostEqual(sampling_limits(stored, BAND)[0] / sampling_limits(exact, BAND)[0],
                                           1.0, delta=0.01)
        # Looks that are missing in an exact sweep do not make it a rounded one.
        exact = np.delete(np.round(0.7 * np.arange(60), 1), [20, 41])
        np.testing.assert_array_equal(without_rounding(exact)[0], exact)

    def test_a_missing_look_does_not_split_a_rounded_sweep_far_from_zero(self):
        # Azimuths near 345 degrees are off by up to 1.5e-5 degrees if they are stored with 32 bits.
        for step, decimals, start in ((0.0226, 2, 345.3), (0.00413, 3, 170.4), (0.0206, 2, 300.0), (0.00109, 3, 120.0)):
            azimuth = np.round(start + step * np.arange(400), decimals)
            for missing in range(10, 390, 7):
                sweep = np.delete(azimuth, missing).astype(np.float32).astype(float)
                with self.subTest(step=step, missing=missing):
                    self.assertEqual(len(angular_bands(range(399), sweep)), 1)

    def test_joined_exact_sweeps_and_two_of_three_passes_stay_as_they_are(self):
        runs = [0.2 * np.arange(40), 8.1 + 0.2 * np.arange(25), 12.8 + 0.2 * np.arange(60)]
        passes = 0.6 * np.arange(-10, 11)
        for sweep in (np.concatenate(runs[:2]), np.concatenate(runs), np.r_[runs[0], 7.9 + 0.2 * np.arange(30)],
                      np.sort(np.r_[passes, passes + 0.2])):
            sweep = np.round(sweep, 9)
            np.testing.assert_array_equal(without_rounding(sweep)[0], sweep)
        across = sampling_limits(np.sort(np.round(np.r_[passes, passes + 0.2], 9)), BAND)[0]
        self.assertAlmostEqual(across / sampling_limits(passes, BAND)[0], 1.0, delta=0.02)

    def test_a_short_exact_sweep_that_lacks_two_or_three_looks_stays_as_it_is(self):
        # Every second look of such a sweep has steps of two and three units, like a rounded sweep.
        for count in (16, 20, 24, 30):
            sweep = 0.5 * np.arange(count)
            whole = sampling_limits(sweep, BAND)[0]
            for missing in (*combinations(range(1, count - 1), 2), *combinations(range(1, count - 1, 3), 3)):
                if np.diff(missing).min() < 2:
                    continue  # two looks in a row are a gap
                stored = np.delete(sweep, missing)
                with self.subTest(count=count, missing=missing):
                    np.testing.assert_array_equal(without_rounding(stored)[0], stored)
                    self.assertGreater(sampling_limits(stored, BAND)[0], 0.7 * whole)

    def test_two_rounded_passes_have_the_area_of_one(self):
        for step, offset, unit in ((0.75, 0.1, 0.1), (0.35, 0.1, 0.1), (0.75, 0.2, 0.1), (1.0 / 3.0, 0.1, 0.1),
                                   (0.125, 0.03, 0.01)):
            one = step * np.arange(-20, 21)
            both = unit * np.floor(np.sort(np.r_[one, one + offset]) / unit + 0.5 + 1e-6)
            with self.subTest(step=step, offset=offset):
                self.assertAlmostEqual(sampling_limits(both, BAND)[0] / sampling_limits(one, BAND)[0], 1.0, delta=0.02)

    def test_a_target_far_out_is_shown_although_the_frequencies_are_rounded(self):
        frequency = 1.0e9 * np.round(np.linspace(8.0, 12.0, 121), 2)
        samples = field(SWEEP, frequency, ((0.1, 1.2, 1.0), (0.0, 0.0, 0.3)))
        (band,), _sector = form_isar(dataset(SWEEP, frequency, samples=samples), length_unit="m")
        shown = blank_unsupported(band, band["magnitude"].copy())
        x, y = np.argwhere(shown == np.nanmax(shown))[0]
        np.testing.assert_allclose((band["x_range"][x], band["y_range"][y]), (0.1, 1.2), atol=0.02)
        self.assertAlmostEqual(20.0 * np.log10(np.nanmax(shown)), 0.0, delta=0.5)

    def test_the_looks_of_a_joined_file_count_with_the_samples_that_they_have(self):
        everywhere, sector = sampling_limits(SWEEP, BAND), (SWEEP >= -5.0) & (SWEEP <= 5.0)
        # Every second frequency was measured only in the middle of the sweep.
        measured = sector[:, None] | (np.arange(len(BAND)) % 2 == 0)
        across, along = sampling_limits(SWEEP, BAND, measured=measured)
        np.testing.assert_allclose((across, 2.0 * along), everywhere, rtol=1e-6)
        # Fine looks that have only the lower half of the band leave the upper half coarse.
        azimuth = with_part(SWEEP, 10.0, 20.0, 0.1)
        coarse = np.isclose(azimuth * 2.0, np.round(azimuth * 2.0))
        measured = coarse[:, None] | (BAND <= 9.5e9)
        np.testing.assert_allclose(sampling_limits(azimuth, BAND, measured=measured), everywhere, rtol=0.03)
        # What is missing here and there changes nothing.
        measured = np.random.default_rng(6).random((len(SWEEP), len(BAND))) > 0.05
        np.testing.assert_allclose(sampling_limits(SWEEP, BAND, measured=measured), everywhere, rtol=1e-6)

    def test_missing_samples_do_not_hide_the_coarse_looks_of_a_joined_file(self):
        """With every look unlike the others, all counted with the frequency step that they have together."""
        rng = np.random.default_rng(8)
        band, looks = 9.0e9 + 5.0e6 * np.arange(300), np.linspace(-20.0, 20.0, 80)
        every_third, half = np.arange(300) % 3 == 0, np.arange(300) < 150
        for name, coarse in (("whole band", every_third), ("upper half", half | every_third)):
            for share in (0.0, 0.002, 0.03, 0.1):
                measured = np.where(looks[:, None] > 5.0, coarse, True) & (rng.random((80, 300)) >= share)
                with self.subTest(name, missing=share):
                    supported = look_limits(looks, band, measured=measured)[0][1]
                    expected = np.where(looks > 5.0, 1.0, 3.0) * C0 / (4.0 * 1.5e7)
                    np.testing.assert_allclose(supported, expected, rtol=0.03)

    def test_missing_samples_do_not_change_the_weights_of_a_joined_file(self):
        """Seen by frequency, the parts differ in only 20 of 121 looks."""
        looks, band = np.r_[np.linspace(-12.0, 0.0, 101), np.linspace(0.6, 12.0, 20)], np.linspace(8.0e9, 12.0e9, 121)
        whole = (looks <= 0.0)[:, None] | (np.arange(121) % 4 == 0)
        expected = spacing_weights(looks, band, whole)(slice(None))
        for seed in range(10):
            with self.subTest(seed=seed):
                measured = whole & (np.random.default_rng(seed).random(whole.shape) >= 0.03)
                ratio = (spacing_weights(looks, band, measured)(slice(None)) / expected)[measured]
                np.testing.assert_allclose(ratio, np.median(ratio), rtol=0.01)

    def test_nothing_false_is_shown_where_a_part_of_the_sweep_is_coarse(self):
        """A coarse part repeats a target. Within the stated limits, no picture shows that."""
        point = (0.55, 0.2, 1.0)
        joined = with_part(SWEEP, 10.0, 20.0, 0.1)
        few = np.where((np.abs(SWEEP) <= 5.0)[:, None] | (np.arange(len(BAND)) % 2 == 0), 1.0, np.nan)
        for name, azimuth, frequency, held in (
                ("fine part", joined, BAND, 1.0), ("fine frequencies", SWEEP, with_part(BAND, 9.0e9, 9.3e9, 1.0e7), 1.0),
                ("two passes", np.sort(np.r_[SWEEP, SWEEP + 0.05]), BAND, 1.0), ("joined file", SWEEP, BAND, few)):
            for mode in ("coherent", "composite"):
                with self.subTest(name, mode=mode):
                    grid = dataset(azimuth, frequency, samples=field(azimuth, frequency, (point,)) * held)
                    bands = form_isar(grid, aperture_mode=mode, length_unit="m")[0]
                    self.assertEqual(len(bands), 1)
                    band, = bands
                    if mode == "coherent":  # A Composite also shows what only some looks support.
                        expected = np.divide(sampling_limits(SWEEP, BAND), (1.0, 2.0 if held is few else 1.0))
                        np.testing.assert_allclose(band["supported_half_extent"], expected, rtol=0.03)
                    shown = blank_unsupported(band, band["magnitude"].copy())
                    x, y = band["x_range"], band["y_range"]
                    near = np.hypot(x[:, None] - point[0], y - point[1]) < 0.7
                    self.assertAlmostEqual(20.0 * np.log10(np.nanmax(shown[near])), 0.0, delta=0.5)
                    self.assertLess(20.0 * np.log10(np.nanmax(shown[~near])), -20.0)

    def test_a_coarse_part_with_uneven_steps_counts_with_their_mean(self):
        """No two of its steps need to be alike. An uneven sweep without such a part keeps its area."""
        rng = np.random.default_rng(0)
        for shift in (0.1, 0.2, 0.3):
            for finer in (1, 2, 4):
                steps = np.repeat([0.5, 0.5 / finer], (25, 25 * finer))
                around = np.minimum(np.r_[steps[0], steps], np.r_[steps, steps[-1]])
                azimuth = np.r_[0.0, np.cumsum(steps)] + rng.uniform(-shift, shift, len(steps) + 1) * around
                even = np.arange(0.0, 25.1, 0.5)
                with self.subTest(shift=shift, finer=finer):
                    # Three large steps that are alike by chance count too, so the area can be a little smaller.
                    np.testing.assert_allclose(sampling_limits(azimuth, BAND), sampling_limits(even, BAND), rtol=0.15)
                    # The same steps in frequency.
                    np.testing.assert_allclose(sampling_limits(SWEEP, 9.0e9 + 1.0e8 * azimuth)[1],
                                               sampling_limits(SWEEP, 9.0e9 + 1.0e8 * even)[1], rtol=0.15)

    def test_a_place_is_supported_if_every_look_keeps_it_within_both_limits(self):
        frequency = WIDE_BAND
        sectors = [(np.linspace(-half, half, 81), None) for half in (2.0, 15.0, 30.0, 44.0)]
        for azimuth, center in (*sectors, (np.linspace(20.0, 30.0, 41), 0.0), (TWO_STEPS, None)):
            limits, _repeat = look_limits(azimuth, frequency, 20.0)
            size = 2.5 * limits.min(axis=1).max()
            x, y = (np.linspace(-size, size, count) for count in (201, 171))
            across, along = np.meshgrid(x, y, indexing="ij")
            expected = np.ones(across.shape, bool)
            looks = np.deg2rad(azimuth - (azimuth.mean() if center is None else center))
            for look, *limit in zip(looks, *limits):
                expected &= np.abs(across * np.cos(look) - along * np.sin(look)) <= limit[0]
                expected &= np.abs(across * np.sin(look) + along * np.cos(look)) <= limit[1]
            with self.subTest(first=azimuth[0], last=azimuth[-1], center=center):
                supported = is_supported(x, y, image_outline(azimuth, frequency, 20.0, center=center))
                np.testing.assert_array_equal(supported, expected)
                largest = supported_half_extents(azimuth, frequency, 20.0, center=center)
                np.testing.assert_allclose([x[expected.any(axis=1)].max(), y[expected.any(axis=0)].max()], largest,
                                           atol=1.01 * max(np.diff(x[:2])[0], np.diff(y[:2])[0]))

    def test_a_target_at_any_shown_place_shows_there_only(self):
        """Also if the sector does not lie evenly around the range axis, and in each look of a Composite."""
        for name, azimuth, options in (
                ("center beside the sector", np.linspace(20.0, 30.0, 41), dict(aperture_center_degrees=0.0)),
                ("two steps", TWO_STEPS, {}), ("Composite", np.linspace(-5.0, 5.0, 81), dict(aperture_mode="composite")),
                ("Composite, Accurate", np.linspace(-5.0, 5.0, 81),
                 dict(aperture_mode="composite", reconstruction="accurate"))):
            options = {"aperture_mode": "coherent", "length_unit": "m", **options}
            angle = np.deg2rad(azimuth - options.get("aperture_center_degrees", azimuth.mean()))[:, None]
            if options["aperture_mode"] == "composite":
                angle = np.deg2rad(azimuth)[:, None]

            def picture(across, along, **flips):
                phase = -4.0 * np.pi / C0 * WIDE_BAND * (across * np.sin(angle) + along * np.cos(angle))
                (band,), _sector = form_isar(dataset(azimuth, WIDE_BAND, samples=np.exp(1j * phase)), **options, **flips)
                return band["x_range"], band["y_range"], blank_unsupported(band, band["magnitude"].copy())
            x, y, shown = picture(0.0, 0.0)
            for side in (-1.0, 1.0):
                # The shown place farthest out in this corner, and a little closer.
                corner = np.where(np.isfinite(shown), side * x[:, None] / x.max() + y / y.max(), -np.inf)
                row, column = np.unravel_index(np.argmax(corner), corner.shape)
                across, along = 0.95 * x[row], 0.95 * y[column]
                with self.subTest(name, side=side):
                    level = picture(across, along)[2]
                    near = (np.abs(x[:, None] - across) < 0.35) & (np.abs(y - along) < 0.35)
                    self.assertAlmostEqual(20.0 * np.log10(np.nanmax(level[near])), 0.0, delta=0.6)
                    self.assertLess(20.0 * np.log10(np.nanmax(level[~near])), -20.0)
            for flips, order in ((dict(flip_x=True), np.s_[::-1]), (dict(flip_y=True), np.s_[:, ::-1])):
                with self.subTest(name, **flips):
                    np.testing.assert_array_equal(np.isnan(picture(0.0, 0.0, **flips)[2]), np.isnan(shown[order]))

    def test_points_in_a_wide_sector_read_right_and_only_once(self):
        """The rectangle that a narrow sector supports holds places that a wide one shows low and doubled."""
        rng = np.random.default_rng(2)
        for half_span in (15.0, 40.0):
            azimuth = np.linspace(-half_span, half_span, 121)
            outline = image_outline(azimuth, WIDE_BAND)
            places = rng.uniform(-1.0, 1.0, (60, 2)) * supported_half_extents(azimuth, WIDE_BAND)
            places = [place for place in places if is_supported(*(place[:, None] / 0.97), outline)[0, 0]]
            for point in places[:8]:
                with self.subTest(half_span=half_span, point=point):
                    band, = form_isar(dataset(azimuth, WIDE_BAND, ((*point, 1.0),)), aperture_mode="coherent",
                                      length_unit="m")[0]
                    shown = blank_unsupported(band, band["magnitude"].copy())
                    x, y = band["x_range"], band["y_range"]
                    near = (np.abs(x[:, None] - point[0]) < 0.25) & (np.abs(y - point[1]) < 0.25)
                    self.assertAlmostEqual(20.0 * np.log10(np.nanmax(shown[near])), 0.0, delta=0.25)
                    self.assertLess(20.0 * np.log10(np.nanmax(shown[~near])), -28.0)

    def test_a_point_is_right_inside_the_stated_limit_and_doubled_outside(self):
        azimuth, frequency = np.linspace(-5.0, 5.0, 101), WIDE_BAND
        for reconstruction in ("fft", "accurate"):
            for fraction, inside in ((0.85, True), (1.25, False)):
                with self.subTest(reconstruction, fraction=fraction):
                    x = fraction * supported_half_extents(azimuth, frequency)[0]
                    band, = form_isar(dataset(azimuth, frequency, ((x, 0.0, 1.0),)), reconstruction=reconstruction,
                                      aperture_mode="coherent", length_unit="m")[0]
                    here = np.abs(band["x_range"] - x) < 0.3
                    level = 20.0 * np.log10(np.maximum(band["magnitude"], 1e-9))
                    self.assertEqual(level[here].max() > -1.5, inside)
                    self.assertEqual(level[band["x_range"] < 0.0].max() < -30.0, inside)


class ShownArea(WindowTestCase):
    CASES = (("Accurate, wide band", "isar_image", "accurate", np.linspace(-5.0, 5.0, 101), WIDE_BAND, None),
             ("Fast, wide band", "isar_image", "fft", np.linspace(-5.0, 5.0, 101), WIDE_BAND, None),
             ("finer azimuth grid", "isar_image", "accurate", np.linspace(-5.0, 5.0, 51), NARROW_BAND, 0.05),
             ("wide aperture", "isar_image", "accurate", np.linspace(-20.0, 20.0, 401), NARROW_BAND, None),
             ("wide aperture, default", "isar_image", "auto", np.linspace(-20.0, 20.0, 401), NARROW_BAND, None),
             ("Composite", "isar_composite", "accurate", np.linspace(-10.0, 10.0, 201), WIDE_BAND, None),
             ("Composite, default", "isar_composite", "auto", np.linspace(-10.0, 10.0, 201), WIDE_BAND, None))

    def draw(self, button, reconstruction, grid_step=None, scene=None):
        window = self.window
        method = window.combo_isar_recon
        method.setCurrentIndex(method.findText(
            {"fft": "Fast", "accurate": "Accurate", "auto": "Recommended"}[reconstruction], Qt.MatchStartsWith))
        window.combo_isar_units.setCurrentText("m")
        window.chk_isar_az_interp.setChecked(grid_step is not None)
        if grid_step is not None:
            window.spin_isar_az_step.setValue(grid_step)
        options = window.isar_advanced
        options.scene.setChecked(scene is not None)
        for spin, value in zip((options.x_half, options.y_half), scene or ()):
            spin.setValue(value)
        window.status.showMessage("")
        window._plot_controls_by_tab["isar"][button].click()
        self.assertTrue(self.wait(lambda: "image updated" in window.status.currentMessage()), window.status.currentMessage())
        self.settle()
        return window._isar_meshes[0]

    def test_the_window_and_a_script(self):
        self.set_auto_plot(False)
        self.assertEqual(self.window.combo_isar_recon.currentText(), "Recommended")
        for row, (name, button, reconstruction, azimuth, frequency, grid_step) in enumerate(self.CASES):
            with self.subTest(name):
                data = dataset(azimuth, frequency, POINT)
                self.add(data, name)
                self.select(row)
                for listing in (self.window.list_az, self.window.list_freq, self.window.list_pol, self.window.list_elev):
                    listing.selectAll()
                if grid_step:
                    self.window.spin_isar_az_min.setValue(azimuth[0])
                    self.window.spin_isar_az_max.setValue(azimuth[-1])
                supported = supported_half_extents(azimuth, frequency)
                if button == "isar_composite":  # What the outermost look, from 0 to 10 degrees, supports.
                    sin, cos = np.sin(np.deg2rad(5.0)), np.cos(np.deg2rad(5.0))
                    outline = image_outline(azimuth[azimuth > -0.05], frequency) @ [[cos, -sin], [sin, cos]]
                    supported = tuple(np.abs(outline).max(axis=0))
                mesh = self.draw(button, reconstruction, grid_step)
                axes = mesh.axes
                limits = [*axes.get_xlim(), *axes.get_ylim()]
                whole = [round(value, 6) for value in mesh.native_extent]
                np.testing.assert_allclose(np.abs(limits), np.repeat(supported, 2), rtol=0.03)
                if reconstruction != "auto":  # Backprojection forms no more than this area.
                    self.assertGreater(whole[1], 1.03 * supported[0])
                stated = re.search(r"unambiguous \|x\|≤([\d.]+), \|r\|≤([\d.]+)", self.window.status.currentMessage())
                if button == "isar_image":
                    np.testing.assert_allclose([float(value) for value in stated.groups()], supported, rtol=0.01)
                if grid_step is None:
                    figure = plot_datasets(
                        [(name, data)], mode=button, azimuths=azimuth, frequencies=frequency, elevations=[0.0],
                        polarization="VV", isar_options={"reconstruction": reconstruction, "length_unit": "m"})
                    drawn = figure.axes[0]
                    np.testing.assert_allclose([*drawn.get_xlim(), *drawn.get_ylim()], limits, rtol=1e-3)
                    values = np.ma.filled((*drawn.images, *drawn.collections)[0].get_array(), np.nan)
                    np.testing.assert_allclose(np.reshape(values, mesh.native_values.shape), mesh.native_values, atol=1e-3)
                if button == "isar_image":
                    self.assert_blank_outside(mesh, image_outline(azimuth, frequency))
                # Fit returns to this view from any other one, and the rest of the image is still there.
                window = self.window
                for half_width in (0.2, whole[1]):
                    window.spin_plot_xmin.setValue(-half_width)
                    window.spin_plot_xmax.setValue(half_width)
                    window.plot_canvas.draw()
                    np.testing.assert_allclose(axes.get_xlim(), (-half_width, half_width), rtol=1e-3)
                    window._fit_both()
                    np.testing.assert_allclose([*axes.get_xlim(), *axes.get_ylim()], limits, rtol=1e-6)
                # An entered scene is shown as entered.
                if button == "isar_image":
                    mesh = self.draw(button, reconstruction, grid_step, scene=(1.1 * supported[0], 1.0))
                    self.assertGreater(mesh.axes.get_xlim()[1], 1.05 * supported[0])
                    self.assertTrue(np.isfinite(mesh.native_values).all())
                    self.assertNotIn("blank corners", self.window.status.currentMessage())

    def assert_blank_outside(self, mesh, outline):
        """The corners that some look does not support are blank, and only they."""
        blank = np.isnan(mesh.native_values)
        self.assertGreater(blank.mean(), 0.0)
        np.testing.assert_array_equal(blank, ~is_supported(mesh.native_x, mesh.native_y, outline).T)
        self.assertIn(", except in the blank corners", self.window.status.currentMessage())

    def test_the_status_line_says_that_a_sweep_was_taken_as_rounded(self):
        window, status = self.window, self.window.status
        self.set_auto_plot(False)
        azimuth, frequency = np.linspace(-10.0, 10.0, 150), np.linspace(8.0, 12.0, 256)
        samples = field(azimuth, 1.0e9 * frequency, POINT)
        azimuths = "azimuths treated as even steps rounded to 0.1°"
        frequencies = "frequencies treated as even steps rounded to 0.01 GHz"
        for row, (name, looks, band, notes) in enumerate((
                ("even", azimuth, frequency, []), ("azimuths", np.round(azimuth, 1), frequency, [azimuths]),
                ("both", np.round(azimuth, 1), np.round(frequency, 2), [azimuths, frequencies]))):
            grid = dataset(looks, band, samples=samples)
            grid.units["frequency"] = "GHz"
            self.add(grid, name)
            self.select(row)
            for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
                listing.selectAll()
            self.settle()
            for button in ("isar_image", "isar_composite", "az_vs_range"):
                with self.subTest(name, button=button):
                    status.showMessage("")
                    window._plot_controls_by_tab["isar"][button].click()
                    self.assertTrue(self.wait(lambda: "updated" in status.currentMessage()), status.currentMessage())
                    self.settle()
                    # Azimuth vs. Downrange has no use for the azimuth steps.
                    expected = [note for note in notes if button != "az_vs_range" or note is frequencies]
                    message = status.currentMessage()
                    said = re.findall(r"\w+ treated as even steps rounded to [\d.]+(?:°| GHz)", message)
                    self.assertEqual(said, expected)
                    if expected and button != "az_vs_range":
                        self.assertTrue(message.startswith(f"Accuracy notes: {expected[0]}"), message)

    def test_the_chosen_memory_limit_holds_for_every_step_of_a_composite(self):
        """The size of the image was planned with another limit, 2 GiB."""
        self.set_auto_plot(False)
        self.add(dataset(np.linspace(-10.0, 10.0, 101), WIDE_BAND, POINT), "data")
        self.select(0)
        for listing in (self.window.list_az, self.window.list_freq, self.window.list_pol, self.window.list_elev):
            listing.selectAll()
        self.window.isar_advanced.memory_auto.setChecked(False)
        self.window.isar_advanced.memory_limit.setValue(1024)
        with patch.object(isar_mode, "_ISAR_WORKING_SET_LIMIT", 1):
            self.draw("isar_composite", "auto")
        self.assertIn("(Backprojection)", self.window.status.currentMessage())

    def test_a_full_circle_has_no_blank_corners(self):
        mesh = self.plot(np.arange(0.0, 360.0, 1.0), reconstruction="auto")
        self.assertTrue(np.isfinite(mesh.native_values).all())
        self.assertNotIn("blank corners", self.window.status.currentMessage())

    def plot(self, azimuth, reconstruction="accurate", **options):
        self.set_auto_plot(False)
        self.add(dataset(azimuth, WIDE_BAND, POINT), "data")
        self.select(0)
        for listing in (self.window.list_az, self.window.list_freq, self.window.list_pol, self.window.list_elev):
            listing.selectAll()
        return self.draw("isar_image", reconstruction, **options)

    def test_each_sector_opens_at_the_limits_of_its_own_steps(self):
        fine, coarse = np.arange(-10.0, -4.95, 0.1), np.arange(20.0, 40.1, 0.5)
        self.plot(np.r_[fine, coarse])
        window = self.window
        supported = np.array([supported_half_extents(sector, WIDE_BAND) for sector in (fine, coarse)])

        def shown():
            window.plot_canvas.draw()
            return np.array([[axes.get_xlim(), axes.get_ylim()] for axes in window.plot_axes])

        def boxes():
            return [spin.value() for spin in (window.spin_plot_xmin, window.spin_plot_xmax)]

        def assert_fitted():
            np.testing.assert_allclose(shown(), supported[:, :, None] * [-1.0, 1.0], rtol=0.01)
            np.testing.assert_allclose(boxes(), supported[0, 0] * np.array([-1.0, 1.0]), rtol=0.01)

        assert_fitted()
        stated = re.search(r"unambiguous \|x\|≤([\d.]+) / ([\d.]+), \|r\|≤([\d.]+) m \(in panel order\)",
                           window.status.currentMessage())
        np.testing.assert_allclose([float(value) for value in stated.groups()], [*supported[:, 0], supported[0, 1]], rtol=0.01)
        # Another view holds for both panels, however it is chosen; Fit returns from it.
        window.spin_plot_xmin.setValue(-0.5)
        np.testing.assert_allclose(shown()[:, 0, 0], -0.5)
        window._fit_both()
        assert_fitted()
        for axes in window.plot_axes:
            window._on_plot_scroll_zoom(SimpleNamespace(
                canvas=window.plot_canvas, inaxes=axes, step=1.0, xdata=0.0, ydata=0.0))
            view = shown()
            np.testing.assert_allclose(view[0], view[1], rtol=1e-6)
            window._fit_x()
            np.testing.assert_allclose(shown()[:, 0, 1], supported[:, 0], rtol=0.01)
            window._fit_y()
            assert_fitted()
        window.spin_plot_xstep.setValue(0.5)
        self.assertLess(window.plot_axes[1].get_xticks().max(), supported[1, 0])
        assert_fitted()

    def assert_numbers_apart(self, axes):
        for axis in (axes.xaxis, axes.yaxis):
            low, high = sorted(axis.get_view_interval())
            extents = [label.get_window_extent() for place, label in zip(axis.get_majorticklocs(), axis.get_ticklabels())
                       if low <= place <= high]
            self.assertTrue(extents)
            ends = sorted((box.x0, box.x1) if axis is axes.xaxis else (box.y0, box.y1) for box in extents)
            self.assertTrue(all(left[1] < right[0] for left, right in zip(ends, ends[1:])), ends)

    def test_the_numbers_of_a_narrow_panel_stay_apart(self):
        azimuth = np.r_[np.arange(-10.0, -4.95, 0.1), np.arange(20.0, 40.1, 0.5)]
        for size in ((1500, 900), (1100, 700)):
            self.window.resize(*size)
            self.settle()
            self.plot(azimuth)
            for view in (None, (-0.31, 0.17), (-30.0, 30.0)):
                with self.subTest(size=size, view=view):
                    self.window._fit_both()
                    if view is not None:
                        self.window.spin_plot_ymin.setValue(view[0])
                        self.window.spin_plot_ymax.setValue(view[1])
                    self.window.plot_canvas.draw()
                    for axes in self.window.plot_axes:
                        self.assert_numbers_apart(axes)
        # A wide axis keeps the numbers that Matplotlib chooses.
        automatic = AutoLocator()
        wide = self.window.plot_axes[0].figure.add_axes([0.0, 0.0, 1.0, 1.0])
        self.addCleanup(wide.remove)
        space_ticks(wide)
        wide.set(xlim=(-3.0, 3.0))
        automatic.set_axis(wide.xaxis)
        np.testing.assert_array_equal(wide.xaxis.get_major_locator()(), automatic())

    def test_a_loaded_mask_is_shown_and_its_place_stated(self):
        axes = self.plot(np.linspace(-5.0, 5.0, 101)).axes
        supported = supported_half_extents(np.linspace(-5.0, 5.0, 101), WIDE_BAND)
        open_mask_cut(self.window)
        panel = self.window._mask_cut_panel
        self.assertTrue(self.wait(panel.load_button.isEnabled))
        edge = panel.image.x[-1]
        beyond = "The azimuth steps support only"
        widened, partly = "The view was widened to show it.", "Part of it lies outside this image."
        for left, right, reach, said, unsaid in (
                (0.2, 0.6, supported[0], (), (beyond, widened, "outside")),
                (supported[0] + 0.1, supported[0] + 0.4, supported[0] + 0.4, (widened, beyond), ("outside",)),
                (0.2, edge + 1.0, edge, (widened, partly, beyond), ()),
                (edge + 1.0, edge + 2.0, supported[0], ("It lies outside this image.",), (beyond, widened, partly))):
            with self.subTest(left=left, right=right):
                self.window._fit_both()
                file = self.folder / "mask.csv"
                save_mask(file, panel.image, [(left, -0.2), (right, -0.2), (right, 0.2), (left, 0.2)])
                with patch.object(QFileDialog, "getOpenFileName", return_value=(str(file), "")):
                    panel.load_button.click()
                np.testing.assert_allclose(panel.vertices, load_mask(file, panel.image)[0])
                self.assertTrue(reach * 0.99 <= axes.get_xlim()[1] <= reach * 1.05, axes.get_xlim())
                self.assertAlmostEqual(axes.get_xlim()[1], self.window.spin_plot_xmax.value())
                np.testing.assert_allclose([-axes.get_xlim()[0], axes.get_ylim()[1]], supported, rtol=0.01)
                for text in said:
                    self.assertIn(text, panel.message.text())
                for text in unsaid:
                    self.assertNotIn(text, panel.message.text())


if __name__ == "__main__":
    unittest.main()
