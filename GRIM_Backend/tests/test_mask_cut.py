"""Check that Mask Cut separates targets by place in the measured samples."""
from pathlib import Path as FilePath
import runpy
import tempfile
import unittest
from unittest.mock import patch

from matplotlib.backend_bases import MouseEvent
from matplotlib.path import Path
import numpy as np

from GRIM_Backend.isar import mask_operator
from GRIM_Backend.isar.mask_geometry import load_mask, save_mask
from GRIM_Backend.isar.mask_operator import PolarFit
from GRIM_Backend.isar.masking import _cut_results, image_from_band, support_note
from GRIM_Backend.isar.source_frame import VEHICLE_FRAME
from GRIM_Backend.isar.support import image_outline, is_supported, sampling_limits, supported_share
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.plotting.requests import PlotCancelled
from GRIM_Backend.tests.test_isar_formation import dataset, direct_sum, field
from GRIM_Backend.tests.test_isar_shown_area import with_part
from GRIM_Backend.ui.mask_cut import QFileDialog
from test_plot_window import WindowTestCase

FREQUENCY = np.linspace(8.0e9, 12.0e9, 61)
LOW_BAND = np.linspace(3.0e9, 6.0e9, 31)
INSIDE, OUTSIDE = (0.35, 0.3, 1.0), (-0.3, -0.35, 0.5)
AROUND = np.array([[0.1, 0.05], [0.6, 0.05], [0.6, 0.55], [0.1, 0.55]])


def db(value, reference=1.0):
    return 20.0 * np.log10(np.sqrt(np.mean(np.abs(value)**2)) / reference)


def image(grid, *, unit="m", **options):
    options = dict(aperture_mode="coherent", retain_complex=True, length_unit=unit) | options
    band, = form_isar(grid, **options)[0]
    return image_from_band(band, dict(dataset=grid, pol_idx=0, elevation_deg=0.0, window_name="Hanning",
                                      unit_name=unit, freq_hz=np.asarray(grid.frequencies)))


def cut(grid, vertices=AROUND, *, cancel=None, **options):
    """Samples of Include and Exclude, and the report of the fit."""
    results = _cut_results(image(grid, **options), vertices, name="cut", cancel=cancel)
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
                inside = is_supported(0.999 * x, 0.999 * y, image_outline(azimuth, frequency, 20.0))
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

    def test_a_part_with_finer_steps_and_joined_passes(self):
        """The fit once followed the fine steps, so the coarse looks lost most of a target."""
        sweep, band = np.arange(-20.0, 20.1, 0.5), np.linspace(9.0e9, 10.0e9, 21)
        targets = (0.3, 0.2, 1.0), (-0.35, -0.3, 1.0)
        vertices = np.array([[0.05, -0.05], [0.55, -0.05], [0.55, 0.45], [0.05, 0.45]])
        circle, low = np.arange(0.0, 360.0), np.linspace(2.5e9, 3.0e9, 11)
        cases = {f"0.1 degrees in {first} to {last}": (with_part(sweep, first, last, 0.1), band)
                 for first, last in ((-20.0, -10.0), (10.0, 20.0))}
        cases |= {f"10 MHz in {first} to {last} GHz": (sweep, with_part(band, 1.0e9 * first, 1.0e9 * last, 1.0e7))
                  for first, last in ((9.0, 9.3), (9.4, 9.7))}
        cases |= {f"two passes {offset} degrees apart": (np.sort(np.r_[sweep, sweep + offset]), band)
                  for offset in (0.025, 0.2)}
        cases |= {"0.2 degrees in 10 to 20": (np.unique(np.r_[sweep, np.linspace(10.0, 20.0, 51).round(6)]), band),
                  "through the seam": (np.sort(np.mod(with_part(sweep, -5.0, 5.0, 0.1), 360.0)), band),
                  "full circle": (with_part(circle, 80.0, 100.0, 0.2), low),
                  "joined file": (sweep, band)}
        for name, (azimuth, frequency) in cases.items():
            held = np.ones((len(azimuth), len(frequency)), bool)
            if name == "joined file":  # Every second frequency was measured only in the middle of the sweep.
                held = (np.arange(len(band)) % 2 == 0) | (np.abs(sweep) <= 5.0)[:, None]
            only = [np.where(held, field(azimuth, frequency, (target,)), np.nan) for target in targets]
            # The outermost looks and frequencies are uncertain.
            turned = np.where(azimuth > 180.0, azimuth - 360.0, azimuth) if name == "through the seam" else azimuth
            inner = np.ones(len(azimuth), bool) if name == "full circle" else np.abs(turned) < 0.9 * np.abs(turned).max()
            middle = (frequency[0] + frequency[-1]) / 2.0
            narrow = np.abs(frequency - middle) < 0.79 * np.abs(frequency - middle).max()
            for mode in ("coherent", "composite")[:2 if "0.1 degrees" in name else 1]:
                (include, exclude), _report = cut(dataset(azimuth, frequency, samples=sum(only)), vertices,
                                                  aperture_mode=mode)
                for steps, looks in self.by_step(azimuth, inner).items():
                    kept = held[looks][:, narrow]
                    for part, result, wanted in zip(("Include", "Exclude"), (include, exclude), only):
                        result, wanted = (value[looks][:, narrow][kept] for value in (result, wanted))
                        with self.subTest(name, mode=mode, steps=steps, part=part):
                            self.assertAlmostEqual(db(result) - db(wanted), 0.0, delta=0.5)
                            # The band of the circle is narrow for so small a mask, with even steps, too.
                            self.assertLess(db(result - wanted), -18.0 if name == "full circle" else -20.0)

    def test_two_looks_close_together_do_not_make_the_fit_larger(self):
        """Sweeps that meet at 20 and 20.001 degrees once needed gigabytes: the fit followed that step."""
        half = np.arange(0.0, 20.1, 0.5)
        even = PolarFit(np.arange(-20.0, 20.6, 0.5), FREQUENCY).grid_shape
        for gap in (0.001, 0.01, 0.1):
            with self.subTest(gap=gap):
                joined = np.r_[half - 20.0, half + gap]
                np.testing.assert_allclose(PolarFit(joined, FREQUENCY).grid_shape, even, rtol=0.03)
                self.check(joined)
        frequency = np.r_[np.linspace(8.0e9, 10.0e9, 31), np.linspace(10.0001e9, 12.0e9, 31)]
        np.testing.assert_allclose(PolarFit(half, frequency).grid_shape,
                                   PolarFit(half, np.linspace(8.0e9, 12.0e9, 62)).grid_shape, rtol=0.05)

    @staticmethod
    def by_step(azimuth, looks):
        """The ``looks`` with small steps to the next one, and those with large ones."""
        steps = np.diff(azimuth, append=2.0 * azimuth[-1] - azimuth[-2])
        coarse = steps > 0.6 * np.median(np.sort(steps)[-20:])
        parts = {"coarse": looks & coarse, "fine": looks & ~coarse}
        return {name: part for name, part in parts.items() if part.any()}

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

    def test_a_mask_over_the_whole_image_leaves_out_what_lies_beyond_it(self):
        """Every sample once passed on unchanged, so that Include held a target that the image doesn't show."""
        azimuth, frequency = np.linspace(-5.0, 5.0, 81), np.linspace(9.0e9, 11.0e9, 101)
        near, far, half = (0.1, 0.1, 1.0), (1.0, 0.6, 1.0), 0.61
        square = half * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
        grid, middle = dataset(azimuth, frequency, (near, far)), np.s_[16:-16, 20:-20]
        source = image(grid, scene_half_extent_m=(0.6, 0.6))
        self.assertLess(max(source.x[-1], source.y[-1]), half)
        self.assertEqual(support_note(source, square), "")
        for (_image, radar), target in zip(_cut_results(source, square, name="cut"), (near, far)):
            self.assertLess(db((radar.rcs[:, 0, :, 0] - field(azimuth, frequency, (target,)))[middle]), -18.0)
        # One that covers all that the samples can tell apart has nothing to leave out.
        (_image, include), (_image, exclude) = _cut_results(source, 100.0 * square, name="cut")
        np.testing.assert_array_equal(include.rcs, grid.rcs)
        self.assertFalse(np.any(exclude.rcs))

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


class RoundedPositions(unittest.TestCase):
    def test_a_cut_is_as_good_as_in_the_exact_file_and_keeps_the_stored_axes(self):
        azimuth, frequency = 0.15 * np.arange(-40, 41), 9.5e9 + 25.0e6 * np.arange(41)
        point = (0.55, 0.0, 1.0)
        samples = field(azimuth, frequency, (point,))
        around, inner = [(0.3, -0.3), (0.8, -0.3), (0.8, 0.3), (0.3, 0.3)], np.s_[8:-8, 8:-8]
        left = {}
        for name, axes in (("exact", (azimuth, frequency)),
                           ("rounded", (np.round(azimuth, 1), np.round(frequency / 1.0e9, 2) * 1.0e9))):
            results = _cut_results(image(dataset(*axes, samples=samples)), around, name="cut")
            for _image, radar in results:
                np.testing.assert_array_equal(radar.azimuths, axes[0])
                np.testing.assert_array_equal(radar.frequencies, axes[1])
            left[name] = db(results[1][1].rcs[:, 0, :, 0][inner])
        self.assertLess(left["exact"], -20.0)
        self.assertAlmostEqual(left["rounded"], left["exact"], delta=1.0)


class OnComposite(unittest.TestCase):
    """A Composite has no phase, but the samples behind it have."""

    def test_one_boundary_gives_the_same_cut_on_composite_and_isar(self):
        inches = 1.0 / 0.0254
        flips = [(f"flips {x} {y}", np.linspace(35.0, 55.0, 81), None, dict(flip_x=x < 0, flip_y=y < 0), (x, y))
                 for x, y in ((-1, 1), (1, -1), (-1, -1))]
        for name, azimuth, frame, options, scale in (
                ("one look", np.linspace(35.0, 45.0, 51), None, {}, 1.0),
                ("body axes", np.linspace(100.0, 130.0, 121), VEHICLE_FRAME, {}, 1.0),
                ("inches", np.linspace(100.0, 130.0, 121), None,
                 dict(unit="in", window="Rectangular", reconstruction="fast"), inches),
                ("through the seam", np.linspace(-200.0, -140.0, 241), None, {}, 1.0),
                ("full circle", np.arange(0.0, 360.0, 1.0), None, {}, 1.0), *flips):
            frequency = LOW_BAND if len(azimuth) == 360 else FREQUENCY
            # In body axes, the direction toward the radar is (cos a, sin a).
            looks = azimuth if frame is None else 270.0 - azimuth
            grid = dataset(azimuth, frequency, samples=field(looks, frequency, (INSIDE, OUTSIDE)))
            if frame is not None:
                grid.extra["imaging_coordinate_convention"] = frame
            composite = image(grid, aperture_mode="composite", composite_side=256, **options)
            coherent = image(grid, **options)
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                file = FilePath(folder, "mask.csv")
                save_mask(file, composite, AROUND * scale)
                (_kept, include), (_rest, exclude) = _cut_results(composite, AROUND * scale, name="cut")
                (_kept, expected), _rest = _cut_results(coherent, load_mask(file, coherent)[0], name="cut")
                samples = include.rcs[:, 0, :, 0]
                middle = np.s_[len(azimuth) // 5:-(len(azimuth) // 5), len(frequency) // 5:-(len(frequency) // 5)]
                self.assertLess(db((samples - field(looks, frequency, (INSIDE,)))[middle]), -25.0)
                self.assertLess(db(include.rcs - expected.rcs), -40.0)
                self.assertIsNone(composite.complex_image)
                # The cuts list the azimuths as the source does, so the two add up to it.
                np.testing.assert_allclose(include.coherent_add(exclude).rcs, grid.rcs, atol=1e-6)
                np.testing.assert_allclose(include.azimuths, azimuth)

    def test_directions_without_samples_and_more_than_a_turn(self):
        turn, more = np.arange(0.0, 360.1), np.arange(0.0, 540.1)
        for name, azimuth, unknown, left_out in (("360 beside 0", turn, [], [360]), ("0 is empty", turn, [0], [0]),
                                                 ("a gap", turn, np.arange(50, 100), [360]), ("540 degrees", more, [], [])):
            frequency = LOW_BAND
            samples = field(azimuth, frequency, (INSIDE, OUTSIDE))
            samples[unknown] = np.nan
            grid = dataset(azimuth, frequency, samples=samples)
            with self.subTest(name):
                include = _cut_results(image(grid, aperture_mode="composite", composite_side=256), AROUND, name="cut")[0][1]
                kept = np.delete(np.arange(len(azimuth)), left_out)
                np.testing.assert_allclose(include.azimuths, azimuth[kept])
                result = include.rcs[:, 0, :, 0]
                np.testing.assert_array_equal(np.isnan(result), np.isnan(samples[kept]))
                error = (result - field(azimuth[kept], frequency, (INSIDE,)))[:, 6:-6]
                self.assertLess(db(error[np.isfinite(error)]), -25.0)

    def test_a_place_that_only_some_azimuths_support(self):
        turn, frequency = np.arange(-180.0, 180.0, 1.0), np.linspace(2.0e9, 3.0e9, 41)
        side, _ahead = sampling_limits(turn, frequency)
        ahead = 1.5 * side
        around = np.array([[-0.3, -0.3], [0.3, -0.3], [0.3, 0.3], [-0.3, 0.3]]) + [0.0, ahead]

        def include(azimuth):
            source = image(dataset(azimuth, frequency, ((0.0, ahead, 1.0), (0.2, -0.1, 1.0))),
                           aperture_mode="composite", composite_side=128)
            samples = _cut_results(source, around, name="cut")[0][1].rcs[:, 0, 8:-8, 0]
            return support_note(source, around), 20.0 * np.log10(np.sqrt(np.mean(np.abs(samples)**2, axis=1)))

        note, level = include(turn)
        self.assertIn("support only 1.43 m to the side of the center. Part of the mask lies farther out at some", note)
        self.assertLess(level[turn == 90.0], -20.0)
        # The advice of the message: these azimuths have all of the mask within the limit.
        a = np.deg2rad(turn)[:, None]
        within = (np.abs(around[:, 0] * np.cos(a) - around[:, 1] * np.sin(a)) <= side).all(axis=1) & (np.abs(turn) < 90.0)
        note, level = include(turn[within])
        self.assertEqual(note, "")
        self.assertGreater(len(level), 40)
        self.assertLess(np.abs(level[8:-8]).max(), 0.5)

    def test_what_the_steps_support(self):
        everywhere = [[-9.0, -9.0], [9.0, -9.0], [9.0, 9.0], [-9.0, 9.0]]
        for name, azimuth, frequency, mask, said in (
                ("frequency steps", np.arange(-180.0, 180.0, 0.5), np.linspace(2.0e9, 3.0e9, 11), [0.0, 0.9],
                 "The frequency steps support only 0.749 m ahead of and behind the center. Part of the mask lies "
                 "farther out at some azimuths, where Include reads too low. Plot only the other azimuths to cut it right."),
                ("no azimuth", np.linspace(-10.0, 10.0, 21), np.linspace(2.0e9, 3.0e9, 41), [1.6, 0.0],
                 "The azimuth steps support only 1.43 m to the side of the center. Part of the mask lies farther out "
                 "at every azimuth, so Include reads too low."),
                ("inside", np.linspace(-10.0, 10.0, 21), np.linspace(2.0e9, 3.0e9, 41), [1.2, 0.0], "")):
            with self.subTest(name):
                source = image(dataset(azimuth, frequency), aperture_mode="composite", composite_side=128)
                corners = np.array([[-0.1, -0.1], [0.1, -0.1], [0.0, 0.1]]) + mask
                self.assertEqual(support_note(source, corners), said)
                # A mask of the whole image is no fit: it passes the samples on.
                self.assertEqual(support_note(source, everywhere), "")


class InTheWindow(WindowTestCase):
    def composite(self, azimuth, frequency, targets, unit="m"):
        self.set_auto_plot(False)
        self.add(dataset(azimuth, frequency, targets), "panel")
        self.select(0)
        window = self.window
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        window._show_isar_workspace()
        window.combo_isar_units.setCurrentText(unit)
        self.plot("isar_composite")

    def plot(self, name):
        self.window.status.showMessage("")
        self.window._plot_controls_by_tab["isar"][name].click()
        self.drawn()

    def drawn(self):
        self.assertTrue(self.wait(lambda: "image updated" in self.window.status.currentMessage()),
                        self.window.status.currentMessage())
        self.settle()

    def open_mask_cut(self):
        self.window.btn_mask_cut.click()
        panel = self.window._mask_cut_panel
        self.assertTrue(self.wait(panel.load_button.isEnabled), panel.details.text())
        return panel

    def click_at(self, axes, place):
        canvas = self.window.plot_canvas
        for kind in ("motion_notify_event", "button_press_event", "button_release_event"):
            button = None if kind.startswith("motion") else 1
            canvas.callbacks.process(kind, MouseEvent(kind, canvas, *axes.transData.transform(place), button=button))

    def finish(self, panel):
        """Press Finish Cut, and return the samples of the new dataset."""
        self.window.status.showMessage("")
        panel.finish.click()
        self.drawn()
        (_name, result), = self.window._selected_datasets()
        return result.rcs[:, 0, :, 0]

    def draw(self, panel, corners):
        for place in (*corners, corners[0]):
            self.click_at(panel.ax, place)

    def test_a_cut_drawn_on_composite(self):
        window, azimuth = self.window, np.linspace(100.0, 130.0, 121)
        self.composite(azimuth, FREQUENCY, (INSIDE, OUTSIDE))
        panel = self.open_mask_cut()
        self.draw(panel, AROUND)
        np.testing.assert_allclose(panel.vertices, AROUND, atol=0.01)
        file = self.folder / "mask.csv"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(file), "")):
            panel.save_button.click()
        samples = self.finish(panel)
        self.assertLess(db((samples - field(azimuth, FREQUENCY, (INSIDE,)))[24:-24, 12:-12]), -25.0)
        # The new dataset is plotted as the image that was cut.
        self.assertEqual(window.last_plot_mode, "isar_composite")
        self.assertIn("Composite image updated", window.status.currentMessage())
        mesh, = window._isar_meshes
        levels = [np.nanmax(mesh.native_values[np.ix_(np.abs(mesh.native_y - y) < 0.05, np.abs(mesh.native_x - x) < 0.05)])
                  for x, y, _level in (INSIDE, OUTSIDE)]
        self.assertAlmostEqual(levels[0], 0.0, delta=0.3)
        self.assertLess(levels[1], -30.0)
        # The saved boundary gives the same cut on ISAR, where it is turned to the look at 115 degrees.
        self.select(0)
        self.plot("isar_image")
        panel = self.open_mask_cut()
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(file), "")):
            panel.load_button.click()
        self.assertGreater(np.abs(np.subtract(panel.vertices, AROUND)).max(), 0.1)
        np.testing.assert_allclose(self.finish(panel), samples, atol=1e-6)
        self.assertEqual(window.last_plot_mode, "isar_image")

    def test_a_cut_in_the_recorded_script(self):
        window, recorder = self.window, self.window.python_recorder
        self.composite(np.linspace(100.0, 130.0, 61), LOW_BAND, (INSIDE, OUTSIDE))
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.folder / "image.png"), "")):
            # All of the image needs no word about limits. A part of it does.
            for low, said in ((None, 0), (0.0, 1)):
                if low is not None:
                    window.spin_plot_xmin.setValue(low)
                window._export_plot()
                self.assertEqual(recorder.script.count("axis limits were not recorded: GRIM's file shows x from 0"), said)
                self.assertEqual(recorder.script.count("axis limits"), said)
        recorder.clear()
        self.draw(self.open_mask_cut(), AROUND)
        self.finish(window._mask_cut_panel)
        self.assertIn("# Mask Cut was not recorded: panel_include came from a boundary drawn on the image of panel.",
                      recorder.script)
        path = self.folder / "panel_include.grim"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            window._save_selected_datasets()
        self.settle()
        self.assertTrue(path.is_file(), window.status.currentMessage())
        self.assertIn("# Save panel_include was not recorded: no step of this script makes that dataset.", recorder.script)
        # The script neither loads the finished cut to save it over itself, nor needs its file so far.
        self.assertNotIn("panel_include.grim')", recorder.script)
        window.btn_flip_phase.click()
        self.settle()
        script = self.folder / "script.py"
        script.write_text(recorder.script, encoding="utf-8")
        saved = path.read_bytes()
        flipped = window.table.item(window.table.rowCount() - 1, 0).data(256)
        np.testing.assert_array_equal(runpy.run_path(str(script))["dataset_2"].rcs, flipped.rcs)
        self.assertEqual(path.read_bytes(), saved)

    def test_a_mask_beyond_what_the_azimuth_steps_support(self):
        window = self.window
        # Steps of 2 degrees support 0.716 m, which is 28.2 in, to the side at 3 GHz.
        window.chk_isar_flip_x.setChecked(True)
        self.addCleanup(window.chk_isar_flip_x.setChecked, False)
        self.composite(np.arange(0.0, 360.0, 2.0), np.linspace(2.0e9, 3.0e9, 21), ((0.4, 0.2, 1.0), (0.8, 0.6, 1.0)), "in")
        panel = self.open_mask_cut()
        square = np.array([[-5.0, -5.0], [5.0, -5.0], [5.0, 5.0], [-5.0, 5.0]])
        beyond = "The azimuth steps support only 28.2 in to the side of the center."
        for number, (center, said) in enumerate((((-0.4, 0.2), False), ((-0.8, 0.6), True))):
            corners = square + np.divide(center, 0.0254)
            with self.subTest(center=center):
                panel.selector.clear()
                self.draw(panel, corners)
                np.testing.assert_allclose(panel.vertices, corners, atol=0.3)
                self.assertEqual(beyond in panel.message.text(), said, panel.message.text())
                self.assertEqual(bool(panel.message.text()), said)
                file = self.folder / f"{number}.csv"
                with patch.object(QFileDialog, "getSaveFileName", return_value=(str(file), "")):
                    panel.save_button.click()
                with patch.object(QFileDialog, "getOpenFileName", return_value=(str(file), "")):
                    panel.load_button.click()
                self.assertIn("Mask loaded", panel.message.text())
                self.assertEqual(beyond in panel.message.text(), said, panel.message.text())


if __name__ == "__main__":
    unittest.main()
