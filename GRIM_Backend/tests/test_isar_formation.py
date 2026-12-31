"""Check ISAR image levels against the direct sum over every sample."""
import re
import unittest

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar.artifact import build_isar_manifest
from GRIM_Backend.isar.backprojection import _window_at
from GRIM_Backend.isar.comparison import compare_images, hydrate_band
from GRIM_Backend.isar.masking import _cut_results, image_from_band
from GRIM_Backend.isar.quality import physical_coefficients, reconstruction_advisories
from GRIM_Backend.isar.support import selection_without_rounding, spacing_weights, supported_half_extents
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest

C0 = 299_792_458.0
POINTS = ((0.10, 0.05, 1.0), (-0.12, 0.10, 0.5j), (0.05, -0.15, 0.25))


def field(azimuth, frequency, points):
    """GRIM's undeclared law: exp(-j 2k (x sin a + y cos a))."""
    a = np.deg2rad(azimuth)[:, None]
    return sum(level * np.exp(-4j * np.pi / C0 * frequency[None, :] * (x * np.sin(a) + y * np.cos(a)))
               for x, y, level in points)


def dataset(azimuth, frequency, points=POINTS, samples=None):
    samples = field(azimuth, frequency, points) if samples is None else samples
    return RcsGrid(azimuth, [0.0], frequency, ["VV"], rcs=samples[:, None, :, None],
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "Hz"})


def image(grid, reconstruction, **options):
    bands = form_isar(grid, reconstruction=reconstruction, aperture_mode="coherent",
                      retain_complex=True, **options)[0]
    assert len(bands) == 1, len(bands)
    return bands[0]


def direct_sum(azimuth, frequency, samples, weights, x, y):
    k = 4.0 * np.pi / C0 * frequency
    total = np.zeros((len(x), len(y)), complex)
    for angle, row in zip(np.deg2rad(azimuth), np.nan_to_num(samples) * weights):
        total += (np.exp(1j * np.outer(x, k * np.sin(angle))) * row) @ np.exp(1j * np.outer(k * np.cos(angle), y))
    return total / weights.sum()


def range_panel(grid):
    """Azimuth vs. Downrange of the whole dataset."""
    plan = PlotPlan("a", grid, (range(len(grid.azimuths)), [0], range(len(grid.frequencies)), [0]))
    return prepare_azimuth_range(PlotRequest("az_vs_range", grid, (plan,), options=dict(
        window="Hanning", unit_name="m", unit_scale=1.0))).items[0]


def peak_db(band):
    return 20.0 * np.log10(np.nanmax(np.abs(band["complex_image"])))


class Backprojection(unittest.TestCase):
    def check(self, azimuth, frequency, samples, **options):
        band = image(dataset(azimuth, frequency, samples=samples), "backprojection", **options)
        circle = np.ptp(azimuth) > 300.0
        across = np.ones(len(azimuth)) if circle else _window_at(np.hanning, azimuth)
        weights = (across[:, None] * _window_at(np.hanning, frequency) * np.isfinite(samples)
                   * spacing_weights(azimuth, frequency, np.isfinite(samples), circle)(slice(None)))
        look = band["image_contract"]["look_center_degrees"]
        expected = direct_sum(azimuth - look, frequency, samples, weights, band["x_range"], band["y_range"])
        formed = physical_coefficients(band["complex_image"], band["x_range"], band["y_range"], band["image_contract"])
        self.assertLess(np.abs(formed - expected).max(), 1.0e-6 * np.abs(expected).max())

    def test_every_sweep_matches_the_direct_sum(self):
        uniform = np.linspace(8.0e9, 12.0e9, 61)
        rng = np.random.default_rng(0)
        for jitter in (0.0, 1.0e3, 2.0e7):
            frequency = uniform.copy()
            frequency[1:-1] += rng.uniform(-jitter, jitter, 59)
            for name, azimuth in (("circle", np.arange(0.0, 360.0, 3.0)), ("sector", np.linspace(30.0, 42.0, 41))):
                with self.subTest(jitter_hz=jitter, aperture=name):
                    samples = field(azimuth, frequency, POINTS)
                    samples[3, 5] = np.nan
                    self.check(azimuth, frequency, samples)
                    self.check(azimuth, frequency, samples, scene_half_extent_m=(0.2, 0.13))


class RoundedPositions(unittest.TestCase):
    """Rounding made a target stand again, 8 to 12 dB weaker, at places that the samples support."""

    def check(self, exact, rounded, **options):
        stored = np.array(rounded.azimuths)
        bands = [form_isar(grid, **options)[0][0] for grid in (exact, rounded)]
        expected, formed = (np.nan_to_num(np.asarray(band["magnitude"], float)) for band in bands)
        self.assertEqual(formed.shape, expected.shape)
        self.assertLess(np.abs(formed - expected).max(), 0.01 * expected.max())
        np.testing.assert_array_equal(rounded.azimuths, stored)
        if len(bands[1]["az_values"]) == len(stored):
            np.testing.assert_allclose(bands[1]["az_values"], stored, atol=1e-9)

    def test_rounded_azimuths_give_the_exact_image(self):
        azimuth, frequency, point = 0.15 * np.arange(-40, 41), np.linspace(9.5e9, 10.5e9, 41), ((0.55, 0.0, 1.0),)
        samples = field(azimuth, frequency, point)
        exact, rounded = (dataset(axis, frequency, samples=samples) for axis in (azimuth, np.round(azimuth, 1)))
        for options in (dict(reconstruction="fast"), dict(reconstruction="accurate"),
                        dict(reconstruction="backprojection"), dict(aperture_mode="composite"),
                        dict(reconstruction="fast", azimuth_target_degrees=np.linspace(-6.0, 6.0, 81))):
            with self.subTest(**options):
                self.check(exact, rounded, **{"aperture_mode": "coherent", **options})

    def test_rounded_frequencies_give_the_exact_image(self):
        azimuth, frequency = np.linspace(-3.0, 3.0, 41), 8.0e9 + 25.0e6 * np.arange(121)
        samples = field(azimuth, frequency, ((0.0, 0.6, 1.0),))
        exact, rounded = (dataset(azimuth, axis, samples=samples)
                          for axis in (frequency, np.round(frequency / 1.0e9, 2) * 1.0e9))
        for reconstruction in ("fast", "backprojection"):
            with self.subTest(reconstruction):
                self.check(exact, rounded, reconstruction=reconstruction, aperture_mode="coherent")

    def test_steps_just_above_a_whole_unit_give_the_exact_image(self):
        frequency = np.linspace(9.5e9, 10.5e9, 21)
        for step, count, place in ((0.105, 121, 1.0), (0.205, 81, 0.5), (0.305, 61, 0.4), (0.505, 61, 0.2)):
            azimuth = step * (np.arange(count) - count // 2)
            samples = field(azimuth, frequency, ((place, 0.0, 1.0),))
            with self.subTest(azimuth_step=step):
                self.check(dataset(azimuth, frequency, samples=samples),
                           dataset(np.round(azimuth, 1), frequency, samples=samples), aperture_mode="coherent")
        # 8.2 to 12.4 GHz in 1,024 points and whole MHz
        azimuth, frequency = np.linspace(-1.5, 1.5, 13), np.linspace(8.2e9, 12.4e9, 1024)
        samples = field(azimuth, frequency, ((0.0, 7.0, 1.0),))
        self.check(dataset(azimuth, frequency, samples=samples),
                   dataset(azimuth, np.round(frequency / 1.0e6) * 1.0e6, samples=samples), aperture_mode="coherent")

    def test_fast_and_accurate_use_the_coarser_parts_of_a_sweep(self):
        # They counted as gaps, so that two targets ran together and read up to 4 dB too high.
        fine, coarse = 0.35 * np.arange(-6, 7), 2.1 + 1.05 * np.arange(1, 7)
        azimuth, frequency = np.r_[-coarse[::-1], fine, coarse], np.linspace(9.0e9, 11.0e9, 41)
        samples = field(azimuth, frequency, ((0.0, 0.0, 1.0), (0.12, 0.0, 1.0)))
        for reconstruction in ("fast", "accurate"):
            exact, rounded = (image(dataset(axis, frequency, samples=samples), reconstruction)
                              for axis in (azimuth, np.round(azimuth, 1)))
            with self.subTest(reconstruction):
                self.assertEqual((exact["az_gap_count"], rounded["az_gap_count"]), (0, 0))
                self.assertAlmostEqual(peak_db(exact), 0.0, delta=0.5)
                difference = np.nan_to_num(np.abs(exact["complex_image"] - rounded["complex_image"]))
                self.assertLess(difference.max(), 0.05 * np.nanmax(np.abs(exact["complex_image"])))

    def test_azimuth_against_range_uses_the_even_frequencies(self):
        azimuth, frequency = np.linspace(-1.0, 1.0, 3), np.linspace(8.0e9, 12.0e9, 256)
        samples, panels = field(azimuth, frequency, ((0.0, 2.0, 1.0),)), []
        for axis in (frequency, np.round(frequency / 1.0e9, 2) * 1.0e9):
            grid = dataset(azimuth, axis, samples=samples)
            panels.append(range_panel(grid))
            np.testing.assert_array_equal(panels[-1]["freq_hz"], grid.frequencies)
        exact, rounded = (10.0 ** (np.asarray(panel["display"]) / 20.0) for panel in panels)
        self.assertLess(np.abs(rounded - exact).max(), 0.01 * exact.max())
        np.testing.assert_allclose(panels[1]["range_axis"], panels[0]["range_axis"], rtol=1e-3)

    def test_an_exact_sweep_without_the_multiples_of_a_number_is_not_rounded(self):
        """Its samples were moved: a target 6 m out read 2.5 dB too low, and appeared again at -6.5 dB."""
        frequency, azimuth = 1.0e7 * np.arange(800, 1201), 0.5 * np.arange(-60, 61)
        frequency, azimuth = frequency[np.arange(800, 1201) % 10 != 0], azimuth[np.arange(-60, 61) % 10 != 0]
        circle, band = np.arange(360.0), np.linspace(9.0e9, 11.0e9, 41)
        for name, looks, sweep, point, false in (
                ("frequencies", np.linspace(-5.0, 5.0, 21), frequency, (0.0, 6.0, 1.0), -15.0),
                ("azimuths", azimuth, band, (0.6, 0.0, 1.0), -15.0),
                ("azimuths of a circle", circle[circle % 45.0 != 0.0], band, (0.2, 0.0, 1.0), -10.0)):
            with self.subTest(name):
                band = image(dataset(looks, sweep, (point,)), "auto", length_unit="m")
                self.assertFalse(any("rounded" in note for note in band["isar_metadata_notes"]))
                level = 20.0 * np.log10(np.abs(band["complex_image"]))
                row, column = np.unravel_index(np.nanargmax(level), level.shape)
                x, y = band["x_range"], band["y_range"]
                self.assertAlmostEqual(np.hypot(x[row], y[column]), max(point[:2]), delta=0.03)
                self.assertAlmostEqual(np.nanmax(level), 0.0, delta=0.4)
                near = np.hypot(x[:, None] - x[row], y - y[column]) < 0.25
                self.assertLess(np.nanmax(level[~near]), false)
        panel = range_panel(dataset(
            np.arange(3.0), frequency, samples=field(np.zeros(3), frequency, ((0.0, 6.0, 1.0),))))
        near = np.abs(panel["range_axis"] - 6.0) < 0.15
        self.assertFalse(any("rounded" in note for note in panel["metadata_notes"]))
        self.assertAlmostEqual(np.max(panel["display"][:, near]), 0.0, delta=0.2)
        self.assertLess(np.max(panel["display"][:, ~near]), -40.0)

    def test_the_whole_sweep_tells_whether_a_selected_part_was_rounded(self):
        # Steps of 1.1 units, and an exact sweep without every 11th sample. A part of either looks like the other.
        numbers = np.arange(3000, 3604)
        rounded, holes = np.round(0.11 * np.arange(300), 1), 0.1 * numbers[(numbers + 4) % 11 != 0]
        for first in range(0, 240, 7):
            part = np.arange(first, first + 60)
            with self.subTest(first=first):
                values, unit = selection_without_rounding(rounded, part)
                self.assertAlmostEqual(unit, 0.1)
                self.assertLess(np.ptp(values - 0.11 * part), 0.02)
                self.assertEqual(selection_without_rounding(holes, part)[1], 0.0)
        # Also in a part that passes the seam, in a file that stores its azimuths in any order.
        true = np.arange(0.0, 360.0, 0.11)
        order = np.random.default_rng(2).permutation(len(true))
        stored, chosen = np.round(true, 1)[order], np.flatnonzero((true[order] <= 3.0) | (true[order] >= 357.05))
        frequency = np.linspace(9.5e9, 10.5e9, 21)
        samples = field(true[order], frequency, ((0.9, 0.0, 1.0),))
        exact, formed = (form_isar(dataset(axis, frequency, samples=samples), azimuth_indices=chosen,
                                   frequency_indices=range(21), aperture_center_degrees=0.0,
                                   aperture_mode="coherent", scene_half_extent_m=(1.5, 1.0))[0][0]
                         for axis in (true[order], stored))
        self.assertIn("rounded", formed["isar_metadata_notes"][0])
        self.assertLess(np.abs(formed["magnitude"] - exact["magnitude"]).max(), 0.01 * exact["magnitude"].max())

    def test_a_rounded_circle_is_still_closed(self):
        azimuth, frequency = np.arange(1081) / 3.0, np.linspace(2.0e9, 3.0e9, 21)
        samples = field(azimuth, frequency, ((0.3, 0.2, 1.0),))
        self.check(dataset(azimuth, frequency, samples=samples),
                   dataset(np.round(azimuth, 1), frequency, samples=samples), aperture_mode="coherent")


class MixedSteps(unittest.TestCase):
    """A part with finer steps once counted more, which left a false return beside a strong target."""

    FREQUENCY = 9.0e9 + 1.0e7 * np.arange(201)
    AZIMUTH = np.linspace(-8.0, 8.0, 161)
    POINT = (0.35, 0.5, 1.0)

    def check(self, azimuth, frequency, limit, measured=None, **options):
        """The target reads 0 dB, and nothing away from it is stronger than ``limit`` (dB)."""
        samples = field(azimuth, frequency, (self.POINT,))
        if measured is not None:
            samples[~measured] = np.nan
        band = form_isar(dataset(azimuth, frequency, samples=samples), reconstruction="backprojection",
                         **{"aperture_mode": "coherent", **options})[0][0]
        level = 20.0 * np.log10(np.fmax(np.asarray(band["magnitude"], float), 1e-6))
        near = ((np.abs(np.asarray(band["x_range"]) - self.POINT[0]) < 0.45)[:, None]
                & (np.abs(np.asarray(band["y_range"]) - self.POINT[1]) < 0.35))
        self.assertAlmostEqual(level[near].max(), 0.0, delta=0.2)
        self.assertLess(level[~near].max(), limit)

    def test_a_part_with_finer_steps_does_not_count_more(self):
        fine = np.r_[9.0e9 + 2.0e6 * np.arange(200), 9.4e9 + 1.0e7 * np.arange(161)]
        self.check(self.AZIMUTH, fine, -50.0)
        coarse = np.arange(2.3, 8.0, 0.3)
        self.check(np.r_[-coarse[::-1], np.linspace(-2.0, 2.0, 41), coarse], self.FREQUENCY, -34.0)
        self.check(np.r_[np.arange(-30.0, -10.0, 0.25), np.arange(-10.0, 10.0, 0.05), np.arange(10.0, 30.1, 0.25)],
                   self.FREQUENCY[::4], -30.0, aperture_mode="composite")

    def test_in_a_joined_file_each_look_goes_by_its_own_frequencies(self):
        left = self.AZIMUTH < 0.0
        for other in (2.0e7, 7.0e6):
            own = 9.0e9 + other * np.arange(int(2.0e9 / other) + 1)
            frequency = np.union1d(self.FREQUENCY, own)
            with self.subTest(frequency_step=other):
                self.check(self.AZIMUTH, frequency, -50.0,
                           np.where(left[:, None], np.isin(frequency, self.FREQUENCY), np.isin(frequency, own)))
        upper = self.FREQUENCY >= 1.0e10
        self.check(self.AZIMUTH, self.FREQUENCY, -50.0, ~(upper & (np.arange(161) % 2 == 1)[:, None]))

    def test_a_full_circle_goes_around(self):
        looks = np.r_[np.arange(0.0, 90.0), np.arange(90.0, 360.0, 5.0)]
        weights = spacing_weights(looks, self.FREQUENCY, None, True)(slice(None))[:, 0]
        np.testing.assert_allclose(weights[[0, 1, 89, 90, 91, -1]] / weights[1], [3.0, 1.0, 1.0, 3.0, 5.0, 5.0])

    def test_azimuth_against_range_sums_each_sample_at_its_own_frequency(self):
        """Uneven steps were interpolated to even ones first, which cost up to 5 dB at long range."""
        jitter = np.random.default_rng(1).uniform(-0.2, 0.2, 101)
        for name, frequency, step in (
                ("two steps", 9.0e9 + 1.0e7 * np.r_[0:40, 40:102:2], 2.0e7),
                ("a fine part", 9.0e9 + 1.0e7 * np.r_[0:10:0.5, 10:102:2], 2.0e7),
                ("jitter", 9.0e9 + 1.0e7 * (np.arange(101) + jitter), 1.0e7)):
            limit = C0 / (4.0 * step)
            for share in (0.25, 0.65, 0.95):
                with self.subTest(name, share=share):
                    axis, level = self.range_profile(frequency, share * limit)
                    near = np.abs(axis - share * limit) < 0.3
                    self.assertAlmostEqual(level[near].max(), 0.0, delta=0.15)
                    self.assertLess(level[~near & (np.abs(axis) < 0.9 * limit)].max(), -14.0)
                    self.assertAlmostEqual(axis[-1], limit, delta=0.02 * limit)

    def test_azimuth_against_range_reads_scattered_frequencies_like_even_ones(self):
        """Summed as they are, they showed the target weakly at all ranges, up to -12 dB."""
        rng = np.random.default_rng(5)
        limit = C0 / (4.0 * 1.0e7)
        for size in (0.03, 0.1, 0.25, 0.4):
            frequency = 9.0e9 + 1.0e7 * (np.arange(201) + rng.uniform(-size, size, 201))
            for share in (0.1, 0.5, 0.8):
                with self.subTest(off_by=size, share=share):
                    samples = field(np.zeros(3), frequency, ((0.0, share * limit, 1.0),))
                    samples[1, [50, 120]] = np.nan  # This look can't be moved to even frequencies.
                    axis, levels = self.range_panel(frequency, samples)
                    near = np.abs(axis - share * limit) < 0.3
                    for level in levels:
                        self.assertAlmostEqual(level[near].max(), 0.0, delta=0.15)
                    for level in levels[::2]:
                        self.assertLess(level[~near & (np.abs(axis) < 0.9 * limit)].max(), -42.0)

    def test_azimuth_against_range_says_that_one_frequency_is_not_enough(self):
        samples = field(np.zeros(3), self.FREQUENCY, POINTS)
        samples[:, 1:] = np.nan
        with self.assertRaisesRegex(ValueError, "No azimuth row has finite, supported phase history"):
            self.range_panel(self.FREQUENCY, samples)

    def test_azimuth_against_range_shows_what_the_steps_of_each_look_support(self):
        """A look with every other frequency has a false return beyond its own limit."""
        frequency = 9.0e9 + 1.0e7 * np.arange(101)
        samples = field(np.zeros(6), frequency, ((0.0, 2.0, 1.0),))
        samples[3:, 1::2] = np.nan
        axis, levels = self.range_panel(frequency, samples)
        limit = C0 / (4.0 * 2.0e7)
        self.assertAlmostEqual(axis[np.isfinite(levels[0])].max(), 2.0 * limit, delta=0.1)
        self.assertAlmostEqual(axis[np.isfinite(levels[3])].max(), limit, delta=0.1)
        for level in levels:
            self.assertAlmostEqual(np.nanmax(level), 0.0, delta=0.1)
            self.assertAlmostEqual(axis[np.nanargmax(level)], 2.0, delta=0.05)

    def range_panel(self, frequency, samples):
        """Range axis (m) and level (dB) of each look."""
        panel = range_panel(dataset(np.arange(float(len(samples))), frequency, samples=samples))
        return np.asarray(panel["range_axis"]), np.asarray(panel["display"])

    def range_profile(self, frequency, distance):
        axis, levels = self.range_panel(frequency, field(np.zeros(2), frequency, ((0.0, distance, 1.0),)))
        return axis, levels[0]

    def test_an_even_sweep_has_equal_weights(self):
        """Also with gaps, so its image is the same to the last bit as without weights."""
        azimuth, frequency = self.AZIMUTH, self.FREQUENCY
        holes = np.random.default_rng(3).random((len(azimuth), len(frequency))) > 0.1
        for name, looks, band, measured in (
                ("even", azimuth, frequency, None), ("32 bits", (azimuth + 340.0).astype(np.float32), frequency, None),
                ("missing samples", azimuth, frequency, holes),
                ("missing looks", np.delete(azimuth, [20, 60, 61, 62]), frequency, None),
                ("missing band", azimuth, np.delete(frequency, np.arange(40, 90)), None),
                ("full circle", np.arange(0.0, 360.0, 2.0), frequency, None)):
            with self.subTest(name):
                weights = spacing_weights(looks, band, measured, name == "full circle")(slice(None))
                np.testing.assert_array_equal(weights, np.ones((len(looks), len(band))))
                for positions in (looks, band):
                    np.testing.assert_array_equal(_window_at(np.hanning, np.asarray(positions, float)),
                                                  np.hanning(len(positions)))


class FastPolarFormat(unittest.TestCase):
    def test_level_holds_away_from_the_center(self):
        azimuth, frequency = np.linspace(-4.0, 4.0, 81), np.linspace(9.0e9, 11.0e9, 81)
        half_width = C0 / (4.0 * frequency.mean() * np.deg2rad(0.1))
        for fraction, tolerance in ((0.0, 0.1), (0.5, 0.2), (0.75, 0.4)):
            grid = dataset(azimuth, frequency, ((fraction * half_width, 0.4, 1.0),))
            with self.subTest(fraction=fraction):
                self.assertAlmostEqual(peak_db(image(grid, "fast")), 0.0, delta=tolerance)


class Methods(unittest.TestCase):
    """What the default method and the note for Fast PFA promise."""
    frequency = np.linspace(8.0e9, 12.0e9, 161)

    def level(self, half_span, point, **options):
        azimuth = np.linspace(-half_span, half_span, 81)
        band, = form_isar(dataset(azimuth, self.frequency, ((*point, 1.0),)), length_unit="m", **options)[0]
        near = np.ix_(np.abs(band["x_range"] - point[0]) < 0.3, np.abs(band["y_range"] - point[1]) < 0.3)
        return 20.0 * np.log10(band["magnitude"][near].max()), band

    def test_the_default_keeps_the_level_everywhere(self):
        for mode, half_span in (("coherent", 5.0), ("coherent", 20.0), ("composite", 20.0)):
            across, along = supported_half_extents(np.linspace(-half_span, half_span, 81), self.frequency)
            if mode == "composite":  # Every look has to support the point.
                across = along = 0.6 * min(across, along)
            for point in ((0.0, 0.0), (0.9 * across, 0.0), (0.0, 0.9 * along), (0.6 * across, -0.6 * along)):
                with self.subTest(mode, half_span=half_span, point=point):
                    level, band = self.level(half_span, point, aperture_mode=mode)
                    self.assertEqual(band["resolved_reconstruction"], "backprojection")
                    self.assertAlmostEqual(level, 0.0, delta=0.25)
                    self.assertEqual([note for note in reconstruction_advisories([band]) if "PFA" in note], [])

    def test_the_note_for_fast_states_where_it_costs_one_db(self):
        for mode, half_span in (("coherent", 5.0), ("coherent", 12.0), ("composite", 15.0)):
            for unit, scale in (("m", 1.0), ("in", 1.0 / 0.0254)):
                with self.subTest(mode, half_span=half_span, unit=unit):
                    options = dict(aperture_mode=mode, reconstruction="fast")
                    _level, band = self.level(half_span, (0.0, 0.0), **options)
                    note = reconstruction_advisories([band], unit, scale)[0]
                    stated = re.fullmatch(rf"Fast PFA reads targets more than 1 dB low beyond ([\d.]+) {unit} in range from "
                                          r"the center\. Choose Recommended to avoid this", note)
                    distance = float(stated[1]) / scale
                    self.assertAlmostEqual(self.level(half_span, (0.0, distance), **options)[0], -1.0, delta=0.35)
        # Nothing to say if the image ends before that distance.
        _level, band = self.level(5.0, (0.0, 0.0), aperture_mode="coherent", reconstruction="fast",
                                  scene_half_extent_m=(1.0, 0.5))
        self.assertEqual([note for note in reconstruction_advisories([band]) if "PFA" in note], [])

    def test_an_azimuth_grid_uses_accurate_pfa(self):
        band = self.level(5.0, (0.3, 0.3), aperture_mode="coherent", azimuth_target_degrees=np.arange(-5.0, 5.01, 0.1))[1]
        self.assertEqual(band["resolved_reconstruction"], "accurate")


class MaskCut(unittest.TestCase):
    def test_cut_images_keep_the_plotted_levels(self):
        azimuth, frequency = np.linspace(-5.0, 5.0, 51), np.linspace(9.0e9, 11.0e9, 51)
        grid = dataset(azimuth, frequency, ((0.4, 0.3, 1.0), (-0.4, -0.3, 0.5)))
        corners = np.array([[0.1, 0.0], [0.8, 0.0], [0.8, 0.6], [0.1, 0.6]])
        for reconstruction in ("fast", "accurate", "backprojection"):
            extent = {} if reconstruction == "fast" else {"scene_half_extent_m": (0.8, 0.8)}
            with self.subTest(reconstruction):
                source = image_from_band(image(grid, reconstruction, **extent), dict(
                    dataset=grid, pol_idx=0, elevation_deg=0.0, window_name="Hanning", unit_name="m",
                    freq_hz=frequency))
                (kept, kept_radar), (rest, rest_radar) = _cut_results(source, corners, name="cut")
                self.assertAlmostEqual(20 * np.log10(np.nanmax(kept.magnitude)), 0.0, delta=0.5)
                self.assertAlmostEqual(20 * np.log10(np.nanmax(rest.magnitude)), -6.0, delta=0.5)
                np.testing.assert_array_equal(kept.complex_image + rest.complex_image, source.complex_image)
                np.testing.assert_allclose(kept_radar.rcs + rest_radar.rcs, grid.rcs, atol=1.0e-6)


class Comparison(unittest.TestCase):
    """compare_images states an assumption instead of refusing undeclared data."""

    def formed(self, level, basis=None):
        azimuth, frequency = np.linspace(-5.0, 5.0, 41), np.linspace(9.0e9, 11.0e9, 41)
        grid = dataset(azimuth, frequency, ((0.1, 0.05, level),))
        if basis:
            grid.units["polarization_basis"] = basis
        band = image(grid, "fast")
        manifest = build_isar_manifest(grid, dict(
            bands=[list(range(41))], freq_indices_sorted=list(range(41)), freq_hz=frequency, elev_idx=0, pol_idx=0,
            elevation_deg=0.0, recon="fast", window_name="Hanning", unit_name="m", flip_x=False, flip_y=False), [band], 0.0)
        return manifest, hydrate_band(band, manifest)

    def test_polarization_basis(self):
        for bases, notes in (((None, None), 0), (("conic", "conic"), 0), ((None, "conic"), 1), (("conic", None), 1)):
            with self.subTest(bases):
                result = compare_images(*self.formed(2.0, bases[0]), *self.formed(1.0, bases[1]))
                self.assertEqual(len(result["notes"]), notes)
                self.assertAlmostEqual(float(np.nanmedian(result["delta_db"])), 20.0 * np.log10(2.0), places=3)
        self.assertIn("Only one image declares its polarization basis (conic)", result["notes"][0])
        with self.assertRaisesRegex(ValueError, "Different declared polarization basis"):
            compare_images(*self.formed(2.0, "conic"), *self.formed(1.0, "great circle"))
        # Opposite V directions change only the sign of VH and HV: solved SENTRi data against a conic measurement.
        result = compare_images(*self.formed(2.0, "earth V/H"), *self.formed(1.0, "grim_conic_spherical_vh_v1"))
        self.assertEqual(result["notes"], [])
        self.assertAlmostEqual(float(np.nanmedian(result["delta_db"])), 20.0 * np.log10(2.0), places=3)


class AzimuthSeam(unittest.TestCase):
    """A sector through 0/360 is the same aperture as one through zero."""
    frequency = np.linspace(9.0e9, 11.0e9, 41)
    points = ((0.4, 0.3, 1.0), (-0.4, -0.3, 0.5))

    def setUp(self):
        self.turn, plain = np.arange(0.0, 360.25, 0.5), np.linspace(-5.0, 5.0, 21)
        self.grid, self.reference = (dataset(a, self.frequency, self.points) for a in (self.turn, plain))
        self.sector = np.flatnonzero((self.turn <= 5.0) | (self.turn >= 355.0))

    def test_sector_and_centered_aperture_match_the_plain_sector(self):
        for reconstruction in ("fast", "accurate", "backprojection"):
            expected = image(self.reference, reconstruction)["complex_image"]
            for options in ({}, {"aperture_center_degrees": 0.0}):
                with self.subTest(reconstruction, **options):
                    band = image(self.grid, reconstruction, azimuth_indices=self.sector, **options)
                    self.assertEqual(len(band["az_values"]), 21)
                    self.assertLess(np.abs(band["complex_image"] - expected).max(), 1e-5 * np.abs(expected).max())

    def test_a_change_of_step_beside_the_seam_matches_the_plain_sector(self):
        """The coarse look at 0.5 degrees once counted as a sector of its own, and nothing was drawn."""
        plain = np.r_[np.arange(-6.0, 0.51, 0.25), np.linspace(0.55, 4.0, 70)]
        stored = np.sort(np.round(np.mod(plain, 360.0), 9))
        for mode in ("coherent", "composite"):
            with self.subTest(mode):
                formed = [form_isar(dataset(azimuth, self.frequency, self.points), aperture_mode=mode, length_unit="m")[0]
                          for azimuth in (stored, plain)]
                (band,), (expected,) = formed
                np.testing.assert_allclose(band["magnitude"], expected["magnitude"], atol=1e-5)

    def test_cut_dataset_is_stored_in_increasing_azimuth(self):
        band = image(self.grid, "fast", azimuth_indices=self.sector)
        source = image_from_band(band, dict(dataset=self.grid, pol_idx=0, elevation_deg=0.0,
                                            window_name="Hanning", unit_name="m", freq_hz=self.frequency))
        everything = np.array([[-9.0, -9.0], [9.0, -9.0], [9.0, 9.0], [-9.0, 9.0]])
        radar = _cut_results(source, everything, name="cut")[0][1]
        self.assertTrue(np.all(np.diff(radar.azimuths) > 0.0))
        np.testing.assert_allclose(radar.rcs[:, 0, :, 0], field(radar.azimuths, self.frequency, self.points), atol=1e-6)


if __name__ == "__main__":
    unittest.main()
