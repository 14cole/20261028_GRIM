"""Check that Mask Cut separates targets by place in the measured samples."""
import unittest
from unittest.mock import patch

from matplotlib.path import Path
import numpy as np

from GRIM_Backend.isar import mask_operator
from GRIM_Backend.isar.mask_operator import PolarFit
from GRIM_Backend.isar.masking import _cut_results, image_from_band
from GRIM_Backend.isar.support import is_supported, sampling_limits, supported_share
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.plotting.requests import PlotCancelled
from GRIM_Backend.tests.test_isar_formation import dataset, direct_sum, field

FREQUENCY = np.linspace(8.0e9, 12.0e9, 61)
INSIDE, OUTSIDE = (0.35, 0.3, 1.0), (-0.3, -0.35, 0.5)
AROUND = np.array([[0.1, 0.05], [0.6, 0.05], [0.6, 0.55], [0.1, 0.55]])


def db(value, reference=1.0):
    return 20.0 * np.log10(np.sqrt(np.mean(np.abs(value)**2)) / reference)


def cut(grid, vertices=AROUND, *, unit="m", cancel=None, **options):
    """Samples of Include and Exclude, and the report of the fit."""
    options = dict(aperture_mode="coherent", retain_complex=True, length_unit=unit) | options
    band, = form_isar(grid, **options)[0]
    source = image_from_band(band, dict(dataset=grid, pol_idx=0, elevation_deg=0.0, window_name="Hanning",
                                        unit_name=unit, freq_hz=np.asarray(grid.frequencies)))
    results = _cut_results(source, vertices, name="cut", cancel=cancel)
    return [radar.rcs[:, 0, :, 0] for _image, radar in results], results[0][0].inverse["native_fit"]


class Fit(unittest.TestCase):
    def test_the_sums_are_exact_and_adjoint(self):
        rng = np.random.default_rng(3)
        for azimuth in (np.linspace(-6.0, 6.0, 25), np.sort(rng.uniform(-40.0, 40.0, 25)), np.arange(0.0, 360.0, 8.0)):
            frequency = np.linspace(9.0e9, 11.0e9, 21)
            valid = rng.random((len(azimuth), len(frequency))) > 0.1
            fit = PolarFit(azimuth, frequency, 25.0, valid=valid)
            image, samples = (rng.normal(size=(size, 2)) @ (1.0, 1.0j) for size in fit.shape[::-1])
            with self.subTest(sector=np.ptp(azimuth)):
                formed = fit.matvec(image)
                self.assertLess(abs(np.vdot(samples, formed) - np.vdot(fit.rmatvec(samples), image)),
                                1e-5 * np.linalg.norm(samples) * np.linalg.norm(formed))
                # A few cells, against the direct sum over every sample.
                spread = np.zeros(valid.shape, complex)
                spread[valid] = samples
                picks = [np.linspace(0, count - 1, 7).astype(int) for count in fit.grid_shape]
                expected = direct_sum(azimuth, frequency * np.cos(np.deg2rad(25.0)), spread, np.ones(valid.shape),
                                      fit.x[picks[0]], fit.y[picks[1]]) * valid.size
                weights = fit.weights[np.ix_(*picks)]
                found = fit.rmatvec(samples).reshape(fit.grid_shape)[np.ix_(*picks)] * fit.normalization
                np.testing.assert_allclose(found, expected * weights, atol=2e-5 * np.abs(expected).max())

    def test_a_cell_weighs_by_the_samples_that_support_it(self):
        frequency = np.linspace(8.0e9, 12.0e9, 41)
        for azimuth in (np.linspace(-6.0, 6.0, 25), np.linspace(-35.0, 35.0, 141), np.arange(0.0, 360.0, 8.0)):
            limits = sampling_limits(azimuth, frequency, 20.0)
            x, y = (np.linspace(-2.0, 2.0, 41) * limit for limit in limits)
            share = supported_share(x, y, azimuth, frequency, 20.0)
            expected = np.zeros_like(share)
            for look in np.deg2rad(np.linspace(azimuth[0], azimuth[-1], 181)):
                across = np.abs(x[:, None] * np.cos(look) - y * np.sin(look))
                along = np.abs(x[:, None] * np.sin(look) + y * np.cos(look))
                expected += np.mean([(f / frequency[-1] * across <= limits[0]) & (along <= limits[1])
                                     for f in np.linspace(frequency[0], frequency[-1], 41)], axis=0) / 181
            with self.subTest(sector=np.ptp(azimuth)):
                np.testing.assert_allclose(share, expected, atol=0.06)
                inside = is_supported(0.999 * x, 0.999 * y, limits, np.ptp(azimuth))
                np.testing.assert_allclose(supported_share(0.999 * x, 0.999 * y, azimuth, frequency, 20.0)[inside], 1.0)
                fit = PolarFit(azimuth, frequency, 20.0)
                self.assertEqual((fit.weights.min(), fit.weights.max()), (np.float32(mask_operator._LEAST_WEIGHT), 1.0))

    def test_a_cell_counts_by_the_part_that_lies_inside(self):
        fit = PolarFit(np.linspace(-6.0, 6.0, 25), np.linspace(9.0e9, 11.0e9, 21))
        step = np.array([np.diff(axis[:2])[0] for axis in (fit.x, fit.y)])
        arrow = np.array([[-0.31, -0.22], [0.02, 0.05], [0.33, -0.27], [0.04, 0.36]])
        for name, vertices in (("concave", arrow), ("clockwise", arrow[::-1]), ("little more than a cell", 0.75 * step * [
                [-1, -1], [1, -1], [1, 1], [-1, 1]]), ("beyond the fit", 50.0 * arrow)):
            with self.subTest(name):
                share = fit.share_inside(vertices)
                offsets = (np.arange(20) - 9.5) / 20
                x, y = ((axis[:, None] + offsets * size).ravel() for axis, size in zip((fit.x, fit.y), step))
                places = np.stack(np.meshgrid(x, y, indexing="ij"), axis=-1)
                expected = Path(np.vstack((vertices, vertices[:1]))).contains_points(places.reshape(-1, 2))
                expected = expected.reshape(len(fit.x), 20, len(fit.y), 20).mean(axis=(1, 3))
                np.testing.assert_allclose(share, expected, atol=0.12)
                self.assertAlmostEqual(share.sum(), expected.sum(), delta=0.02 * expected.sum())


class Cuts(unittest.TestCase):
    def check(self, azimuth, frequency=FREQUENCY, *, noise=0.0, error=-25.0, **options):
        rng = np.random.default_rng(1)
        shape = len(azimuth), len(frequency)
        added = noise * np.sqrt(0.5) * (rng.normal(size=(*shape, 2)) @ (1.0, 1.0j))
        grid = dataset(azimuth, frequency, samples=field(azimuth, frequency, (INSIDE, OUTSIDE)) + added)
        (include, exclude), report = cut(grid, **options)
        middle = np.s_[shape[0] // 5:-(shape[0] // 5), shape[1] // 5:-(shape[1] // 5)]
        self.assertLess(db((include - field(azimuth, frequency, (INSIDE,)))[middle]), error)
        self.assertLess(db((exclude - added - field(azimuth, frequency, (OUTSIDE,)))[middle]), error)
        np.testing.assert_allclose(include + exclude, grid.rcs[:, 0, :, 0], atol=1e-6)
        self.assertLessEqual(report["relative_complex_residual"], 1e-3)
        self.assertLess(report["iterations"], 100 if noise == 0.0 else 220)
        return include

    def test_each_sector_and_method(self):
        for half_span, count, reconstruction in ((5.0, 51, "fast"), (5.0, 51, "accurate"), (5.0, 51, "auto"),
                                                 (20.0, 121, "auto"), (35.0, 201, "auto")):
            with self.subTest(half_span=half_span, reconstruction=reconstruction):
                self.check(np.linspace(-half_span, half_span, count), reconstruction=reconstruction)
        with self.subTest("full circle"):
            self.check(np.arange(0.0, 360.0, 0.5), FREQUENCY[::2])

    def test_an_ordinary_sweep(self):
        """The direct sum over 81 angles, 201 frequencies, and all pixels took too long, so this was refused."""
        self.check(np.linspace(-10.0, 10.0, 81), np.linspace(8.0e9, 12.0e9, 201))

    def test_noise_is_no_reason_to_refuse(self):
        """No image of the supported area alone reproduces noise."""
        for half_span, noise, error in ((5.0, 0.03, -25.0), (20.0, 0.03, -30.0), (20.0, 1.0, -10.0)):
            with self.subTest(half_span=half_span, noise=noise):
                self.check(np.linspace(-half_span, half_span, 101), noise=noise, error=error)

    def test_what_is_plotted_does_not_matter(self):
        azimuth = np.linspace(-5.0, 5.0, 51)
        expected = self.check(azimuth)
        inches = 1.0 / 0.0254
        for name, options in (("window", dict(window="Rectangular")), ("unit", dict(unit="in", vertices=AROUND * inches)),
                              ("flips", dict(flip_x=True, flip_y=True, vertices=-AROUND)),
                              ("method", dict(reconstruction="fast"))):
            with self.subTest(name):
                np.testing.assert_allclose(self.check(azimuth, **options), expected, atol=2e-2)

    def test_targets_outside_the_plot_stay_out_of_the_mask(self):
        """Large values inside must not imitate a target outside an entered scene or the supported area."""
        for name, azimuth, frequency, scene, places in (
                ("entered scene", np.linspace(-15.0, 15.0, 121), np.linspace(8.0e9, 12.0e9, 121), (0.25, 0.25),
                 [(0.3, 0.0), (0.6, 0.1), (0.97, 0.0), (0.0, 0.3), (0.1, 0.6), (0.0, 0.97), (-0.6, -0.6)]),
                ("no scene", np.linspace(-15.0, 15.0, 121), np.linspace(8.0e9, 12.0e9, 121), None,
                 [(1.05, 0.0), (-1.1, 0.2), (1.2, 0.0), (0.0, 1.05), (0.95, 0.95)]),
                ("small sweep", np.linspace(-7.5, 7.5, 41), np.linspace(8.0e9, 12.0e9, 43), None,
                 [(0.6, 0.0), (0.97, 0.0), (1.05, 0.0), (0.0, 0.97), (0.0, 1.05)])):
            limits = sampling_limits(azimuth, frequency)
            near = (0.05, 0.1, 1.0)
            vertices = np.array([[-0.12, -0.05], [0.2, -0.05], [0.2, 0.2], [-0.12, 0.2]])
            middle = np.s_[len(azimuth) // 5:-(len(azimuth) // 5), len(frequency) // 5:-(len(frequency) // 5)]
            for place in places:
                far = (*np.multiply(place, limits), 1.0)
                with self.subTest(name, place=place):
                    (include, exclude), _report = cut(dataset(azimuth, frequency, (near, far)), vertices,
                                                      scene_half_extent_m=scene)
                    self.assertLess(db((include - field(azimuth, frequency, (near,)))[middle]), -20.0)
                    self.assertLess(db((exclude - field(azimuth, frequency, (far,)))[middle]), -20.0)

    def test_missing_samples_stay_missing(self):
        azimuth = np.linspace(-5.0, 5.0, 51)
        samples = field(azimuth, FREQUENCY, (INSIDE, OUTSIDE))
        samples[20:23, 30:34] = samples[0, 0] = np.nan
        (include, exclude), _report = cut(dataset(azimuth, FREQUENCY, samples=samples))
        for result in (include, exclude):
            np.testing.assert_array_equal(np.isnan(result), np.isnan(samples))
        error = include - field(azimuth, FREQUENCY, (INSIDE,))
        self.assertLess(db(error[12:-12, 12:-12][np.isfinite(error[12:-12, 12:-12])]), -24.0)

    def test_too_little_memory_and_cancel(self):
        grid = dataset(np.linspace(-5.0, 5.0, 51), FREQUENCY, (INSIDE, OUTSIDE))
        with patch.object(mask_operator, "resolve_memory_limit", return_value=16 * 1024**2):
            with self.assertRaisesRegex(ValueError, "GiB of memory, more than half of what is free"):
                cut(grid)
        with self.assertRaises(PlotCancelled):
            cut(grid, cancel=lambda: True)


if __name__ == "__main__":
    unittest.main()
