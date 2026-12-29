"""Check fast statistics against NumPy, and that large slices keep their extremes."""
import unittest
from unittest.mock import patch
import warnings

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import (
    convert_extrusion, decimate_axis, medianize_azimuth, time_gate, translate_phase_center)
from GRIM_Backend.plotting import distribution_analysis, image_analysis, sweep_analysis
from GRIM_Backend.plotting.modes import common, delta_map_mode, range_freq_mode, sector_stats_mode

UNITS = {"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}


def noise(shape, seed=0, missing=0.0, dtype=np.complex64):
    rng = np.random.default_rng(seed)
    values = (rng.normal(size=shape) + 1j * rng.normal(size=shape)).astype(dtype)
    values[rng.random(shape) < missing] = np.nan
    return values


def dataset(shape, *, azimuth=None, **options):
    azimuth = np.arange(shape[0], dtype=float) if azimuth is None else azimuth
    return RcsGrid(azimuth, np.arange(shape[1], dtype=float), np.linspace(8.0, 12.0, shape[2]),
                   ["VV", "HH"][:shape[3]], rcs=noise(shape, **options), units=dict(UNITS))


class Statistics(unittest.TestCase):
    def test_medianize_matches_a_median_per_window(self):
        grid = dataset((180, 2, 7, 2), azimuth=np.arange(0.0, 360.0, 2.0), missing=0.3)
        power = np.asarray(grid.power)
        result = medianize_azimuth(grid, window_degrees=9.0, slide_degrees=5.0)
        for index, center in enumerate(result.azimuths):
            members = np.abs((grid.azimuths - center + 180.0) % 360.0 - 180.0) <= 4.5 + 1e-9
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                expected = np.nanmedian(power[members], axis=0)
            np.testing.assert_array_equal(np.asarray(result.power[index]), expected.astype(np.float32))

    def test_sweep_ranks_match_numpy(self):
        power = np.random.default_rng(1).exponential(size=(181, 40))
        power[np.random.default_rng(2).random(power.shape) < 0.05] = np.nan
        for config, quantile, method in (({"mode": "median"}, 50.0, "linear"),
                                         ({"mode": "percentile", "percentile": 90.0}, 90.0, "inverted_cdf")):
            with self.subTest(**config):
                value, _count = sweep_analysis.reduce_power(power, sweep_analysis.options(config))
                np.testing.assert_array_equal(value, np.nanpercentile(power, quantile, axis=0, method=method))

    def test_weighted_distribution_is_sorted_with_its_own_weights(self):
        grid = dataset((60, 3, 20, 1), missing=0.05)
        grid.rcs[5:9] = 1.0  # ties keep selection order
        selection = (np.arange(60), np.arange(3), np.arange(20), np.array([0]))
        limit = distribution_analysis.INDEXED_SORT_CELLS
        try:
            in_memory = distribution_analysis.population(grid, selection, weighting="all_axes")
            distribution_analysis.INDEXED_SORT_CELLS = 0
            on_disk = distribution_analysis.population(grid, selection, weighting="all_axes")
        finally:
            distribution_analysis.INDEXED_SORT_CELLS = limit
        self.assertTrue(np.all(np.diff(in_memory["values"]) >= 0.0))
        for key in ("values", "weights"):
            np.testing.assert_array_equal(in_memory[key], on_disk[key])

    def test_a_weighted_median_at_an_exact_half_is_the_lower_level(self):
        """The lowest level that half the weight does not exceed, whatever its sum is rounded to."""
        for count in (4, 6, 10, 22, 60, 122, 360):
            with self.subTest(count):
                half = count // 2
                field = np.repeat([1.0, 10.0], half).reshape(count, 1, 1, 1) + 0j
                grid = RcsGrid(np.linspace(-9.0, 9.0, count), [0.0], [9.0], ["VV"], rcs=field, units=dict(UNITS))
                selection = np.arange(count), np.array([0]), np.array([0]), np.array([0])
                curve = distribution_analysis.prepare_curve(
                    "step", grid, selection, "", distribution_analysis.options({"weighting": "all_axes"}), scale="linear")
                self.assertAlmostEqual(curve["median"] / np.asarray(grid.power).min(), 1.0, places=6)


class LargeSlices(unittest.TestCase):
    shape = (1500, 1, 1400, 1)  # more cells than one displayed image

    def test_delta_map_keeps_the_largest_difference_of_either_sign(self):
        first, second = dataset(self.shape, seed=1), dataset(self.shape, seed=2)
        self.assertTrue(common.image_requires_decimation(1500, 1400))
        for cell, level in (((700, 0, 333, 0), 1e-5), ((20, 0, 1200, 0), 1e5)):
            first.rcs[cell] = level
            second.rcs[cell] = 1.0
            result = delta_map_mode.prepare(
                [("a", first), ("b", second)], reference=first, polarization="VV",
                selections={"azimuth": first.azimuths, "elevation": [0.0], "frequency": first.frequencies})
            native = np.asarray(result.delta_db)
            np.testing.assert_allclose(
                native, 10.0 * np.log10(np.asarray(first.power)[:, 0, :, 0].T / np.asarray(second.power)[:, 0, :, 0].T),
                atol=1e-4)
            drawn = result.display[2]
            self.assertLessEqual(drawn.size, common.MAX_IMAGE_CELLS)
            strongest = native.flat[np.abs(native).argmax()]
            self.assertEqual(drawn.flat[np.nanargmax(np.abs(drawn))], strongest)
            self.assertEqual(result.peak, abs(strongest))

    def test_sector_statistics_match_numpy(self):
        grid = dataset(self.shape, missing=0.01)
        cut = sector_stats_mode.SectorCut(
            "a", grid, np.linspace(0.0, 100.0, 1500), np.arange(1500), 0, np.arange(1400), 0,
            (8e9, 12e9), common.Sector(0.0, 100.0, 360.0), "box")
        result = sector_stats_mode.cut_statistics(cut, 90.0)
        power = np.asarray(grid.power, dtype=float).ravel()
        power = power[np.isfinite(power)]
        self.assertEqual(result, {
            "count": power.size, "mean": power.mean(), "max": power.max(), "min": power.min(),
            "median": np.median(power), "percentile": np.percentile(power, 90.0, method="inverted_cdf")})


class Precision(unittest.TestCase):
    def test_operations_keep_the_input_precision(self):
        operations = {
            "interpolate": lambda grid: grid.interpolate_axis("frequency", np.linspace(8.1, 11.9, 30)),
            "power ratio": lambda grid: grid.arithmetic_db_subtract(grid),
            "decimate": lambda grid: decimate_axis(grid, axis="azimuth", factor=3),
            "gate": lambda grid: time_gate(grid, start_m=-0.2, stop_m=0.2),
            "translate": lambda grid: translate_phase_center(grid, x_m=0.1, y_m=0.0, z_m=0.0),
            "extrusion": lambda grid: convert_extrusion(grid, to="dbke", length_m=0.7),
        }
        single, double = (dataset((12, 2, 32, 1), dtype=dtype) for dtype in (np.complex64, np.complex128))
        for name, operation in operations.items():
            with self.subTest(name), warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                a, b = operation(single), operation(double)
                self.assertEqual((a.real_dtype, b.real_dtype), (np.float32, np.float64))
                np.testing.assert_allclose(np.asarray(a.power), np.asarray(b.power), atol=2e-6 * np.nanmax(b.power))


class RangeResolution(unittest.TestCase):
    def test_readout_is_the_measured_width_of_a_point(self):
        frequency = np.linspace(8e9, 12e9, 401)
        step, c0 = frequency[1] - frequency[0], 299_792_458.0
        for window in ("Rectangular", "Hanning", "Blackman"):
            for width in (25, 100):
                with self.subTest(window=window, width=width):
                    reported = range_freq_mode.range_resolution_m(frequency, width, window)
                    taper = range_freq_mode._window_array(window, width)
                    offsets = np.linspace(0.0, 3.0, 6001) * c0 / (2.0 * step * width)
                    phase = 4j * np.pi * step / c0 * (np.arange(width) - (width - 1) / 2.0)
                    response = np.abs(np.exp(np.outer(offsets, phase)) @ taper) ** 2
                    half = offsets[np.flatnonzero(response <= 0.5 * response[0])[0]]
                    self.assertAlmostEqual(reported / (2.0 * half), 1.0, delta=0.01)


class WaterfallMean(unittest.TestCase):
    def test_the_mean_over_frequency(self):
        """The same as adding up one frequency after the other, in one step for all but dBke."""
        field = noise((30, 2, 1500, 1), missing=0.1, dtype=np.complex128)
        field[3], field[4, 0], field[5, :, 7:] = np.nan, 0.0, np.nan
        axes = np.arange(30.0), np.arange(2.0), np.linspace(2.0, 18.0, 1500), ["VV"]
        for unit in ("dBsm", "dB", "dBke"):
            for dtype in (np.complex64, np.complex128):
                for power_only in (False, True):
                    samples = field.astype(dtype)
                    samples = {"rcs_power": np.abs(samples) ** 2} if power_only else {"rcs": samples}
                    grid = RcsGrid(*axes, **samples, units={**UNITS, "rcs_log_unit": unit})
                    power = np.asarray(grid.power, float)[..., 0]
                    if unit == "dBke":  # the width times the wavenumber
                        power = power * (2.0e9 * np.pi / 299_792_458.0 * grid.frequencies)
                    with warnings.catch_warnings(), np.errstate(divide="ignore"):
                        warnings.simplefilter("ignore", RuntimeWarning)  # no sample at an angle
                        expected = 10.0 * np.log10(np.nanmean(power, axis=2))
                    expected[4, 0] = np.nan  # no level without power
                    for x_axis, y_axis in (("azimuth", "elevation"), ("elevation", "azimuth")):
                        with (self.subTest(unit=unit, dtype=dtype, power_only=power_only, x_axis=x_axis),
                              patch.object(image_analysis, "heatmap_plane", wraps=image_analysis.heatmap_plane) as read):
                            plane = image_analysis.heatmap_display_plane(
                                grid, [range(30), range(2), range(1500), [0]], x_axis, y_axis)
                            plane = plane if x_axis == "azimuth" else plane.T
                            np.testing.assert_allclose(plane, expected, atol=1e-9, rtol=0.0)
                            if unit != "dBke":  # its reference depends on the frequency
                                read.assert_called_once()


if __name__ == "__main__":
    unittest.main()
