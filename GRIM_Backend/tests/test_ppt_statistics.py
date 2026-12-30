"""Check what the PPT tab tells the user about its data against the data itself."""
from contextlib import nullcontext
from itertools import permutations
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from matplotlib.cbook import STEP_LOOKUP_MAP
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.io.loaders import load_flat_csv
from GRIM_Backend.plotting import distribution_analysis, sweep_analysis
from GRIM_Backend.reports.plot_data import (
    build_azimuth_specs, build_elevation_specs, build_frequency_spec, get_plot_availability, repeated_look_warnings,
)
from GRIM_Backend.reports.report import azimuth_3x2_geometry, render_plot_png
from GRIM_Backend.reports.statistics import (
    azimuth_coverage_warnings, build_statistical_specs, level_samples, uneven_azimuth_warnings,
)
from GRIM_Backend.reports.workflow import read_report_recipe, write_report_recipe
from GRIM_Backend.reports.workspace import DatasetCatalogEntry, PptWorkspace, _fit_azimuth_band, _line_patterns

FULL = np.arange(-180.0, 181.0)
REAR = FULL[np.abs(FULL) >= 90]


def dataset(azimuths, power=None, frequencies=(10.0,), unit="deg"):
    azimuths = np.asarray(azimuths, dtype=float)
    if power is None:
        power = 0.01 * (1 + 0.5 * np.random.default_rng(1).random(len(azimuths)))
    power = np.repeat(np.asarray(power, dtype=float)[:, None, None, None], len(frequencies), axis=2)
    return RcsGrid(azimuths, [0.0], frequencies, ["VV"], rcs_power=power,
                   units={"azimuth": unit, "elevation": unit, "frequency": "GHz"})


def panel(kind, *grids):
    return build_statistical_specs([(f"D{i}", grid) for i, grid in enumerate(grids)],
                                   frequencies=[10.0], elevation=0.0, polarization="VV", kind=kind)[0]


class KnownAnswerTests(unittest.TestCase):
    """Levels worked out by hand, not taken from the functions that Plotting and PPT share."""

    POWERS = [1.0, 10.0, 100.0, 1000.0]     # 0, 10, 20 and 30 dB

    def drawn(self, plot):
        """The first line of a rendered plot, and where its points lie from the middle of the axes, in pixels."""
        found = []

        def look(figure, *_args, **_options):
            figure.canvas.draw()    # A polar plot gets its place now.
            axes, = figure.axes
            line = axes.lines[0]
            middle = axes.transAxes.transform((0.5, 0.5))
            found.append((line, axes.transData.transform(line.get_xydata()) - middle))

        with tempfile.TemporaryDirectory() as folder, patch.object(Figure, "savefig", look):
            render_plot_png(plot, Path(folder) / "plot.png", width_points=300, height_points=220)
        return found[0]

    def test_polar_azimuths_run_clockwise_from_the_top(self):
        grid = dataset([0.0, 90.0, 180.0, 270.0], np.array(self.POWERS) * 10)
        plot, = build_azimuth_specs([("D", grid)], frequencies=[10.0], elevation=0.0, polarization="VV", kind="azimuth_polar")
        _line, places = self.drawn(plot)
        distances = np.hypot(*places.T)
        self.assertTrue(np.all(np.diff(distances) > 10), distances)     # the levels rise
        np.testing.assert_allclose(places / distances[:, None], [(0, 1), (1, 0), (0, -1), (-1, 0)], atol=1e-6)

    def test_nearest_rank_percentile(self):
        """The third of four samples is the 75th percentile: 20 dB, neither the median nor the maximum."""
        data = [("D", dataset([0.0, 10.0, 20.0, 30.0], self.POWERS[::-1]))]
        for percentile, level in ((25, 0.0), (50, 10.0), (75, 20.0), (100, 30.0)):
            with self.subTest(percentile=percentile):
                plot, = build_statistical_specs(data, frequencies=[10.0], elevation=0.0, polarization="VV",
                                                kind="sector_stats", statistic="percentile", percentile=percentile)
                self.assertAlmostEqual(plot.series[0].y[0], level, places=6)
                plot = build_frequency_spec(data, azimuth=None, azimuth_band=(0.0, 30.0), azimuth_percentile=percentile,
                                            elevation=0.0, polarization="VV")
                self.assertAlmostEqual(plot.series[0].y[0], level, places=6)

    def test_shares_between_the_stored_levels(self):
        """At 5 dB, three of four samples are higher and one is lower."""
        for kind, shares in (("exceedance", (75.0, 50.0, 25.0)), ("cdf", (25.0, 50.0, 75.0))):
            with self.subTest(kind=kind):
                line, _places = self.drawn(panel(kind, dataset([0.0, 10.0, 20.0, 30.0], self.POWERS)))
                x, y = STEP_LOOKUP_MAP[line.get_drawstyle()](*line.get_data())
                np.testing.assert_allclose(np.interp([5.0, 15.0, 25.0], x, y), shares, atol=1e-6)

    def test_a_percentile_without_a_number_is_the_90th(self):
        """The ninth of ten samples."""
        plot, = build_statistical_specs([("D", dataset(np.arange(10.0), [1.0] * 9 + [100.0]))], frequencies=[10.0],
                                        elevation=0.0, polarization="VV", kind="sector_stats", statistic="percentile")
        self.assertAlmostEqual(plot.series[0].y[0], 0.0, places=6)
        self.assertIn("P90 nearest rank", plot.title)

    def test_the_probability_axis_says_which_way_it_counts(self):
        grid = dataset([0.0, 10.0, 20.0, 30.0], self.POWERS)
        self.assertEqual(panel("exceedance", grid).y_label, "Samples at or above level (%)")
        self.assertEqual(panel("cdf", grid).y_label, "Samples at or below level (%)")

    def test_an_elevation_sweep_beside_other_cuts_is_refused(self):
        def grid(azimuth, frequency):
            return RcsGrid([azimuth, azimuth + 1.0], [0.0, 5.0], [frequency], ["VV"], rcs_power=np.ones((2, 2, 1, 1)))

        for azimuth, frequency, refused in ((0.0, 8.0, False), (0.1, 8.0, True), (0.0, 8.1, True), (0.1, 8.1, True)):
            with self.subTest(azimuth=azimuth, frequency=frequency), \
                    self.assertRaises(ValueError) if refused else nullcontext():
                plot, = build_elevation_specs([("A", grid(0.0, 8.0)), ("B", grid(azimuth, frequency))],
                                              frequencies=[8.0], azimuth=0.0, polarization="VV")
                self.assertEqual(len(plot.series), 2)

    def test_the_title_of_a_band_counts_its_valid_samples(self):
        """P75 is the third of four samples at 8 GHz, and the fourth of five at 9 GHz."""
        def grid(first, second):
            return RcsGrid(np.arange(5) * 10.0, [0.0], [8.0, 9.0], ["VV"],
                           rcs_power=np.array([first, second]).T[:, None, :, None])

        def sweep(*grids):
            return build_frequency_spec([(f"D{i}", each) for i, each in enumerate(grids)], azimuth=None, elevation=0.0,
                                        azimuth_band=(0.0, 40.0), azimuth_percentile=75.0, polarization="VV")

        whole, gap = [0.0, 1.0, 4.0, 100.0, 1000.0], [0.0, 1.0, 4.0, 100.0, np.nan]
        for grids, told in (((grid(whole, whole),), "5 common samples"),
                            ((grid(gap, whole),), "5 common samples, 4 to 5 valid"),
                            ((grid(gap, gap),), "5 common samples, 4 valid"),
                            ((grid(whole, whole), grid(gap, [np.nan] * 5)), "5 common samples, 0 to 5 valid")):
            self.assertIn(f"({told}; linear power, nearest rank)", sweep(*grids).title)
        np.testing.assert_allclose(sweep(grid(gap, whole)).series[0].y, 10 * np.log10([4.0, 100.0]))

    def test_curves_keep_the_order_of_the_datasets(self):
        for kind in ("exceedance", "cdf", "sector_stats"):
            for levels in ((0.0, 20.0), (20.0, 0.0)):
                with self.subTest(kind=kind, levels=levels):
                    plot = panel(kind, *(dataset([0.0, 10.0], [10 ** (level / 10)] * 2) for level in levels))
                    self.assertEqual([series.label for series in plot.series], ["D0", "D1"])
                    drawn = [series.y[0] if kind == "sector_stats" else level_samples(plot, series)[0] for series in plot.series]
                    np.testing.assert_allclose(drawn, levels, atol=1e-6)


class CoverageTests(unittest.TestCase):
    """Statistics must account for every direction they leave out."""

    def warning(self, *grids):
        return " ".join(azimuth_coverage_warnings([(f"D{i}", grid) for i, grid in enumerate(grids)]))

    def test_counts_directions_dropped_inside_the_shared_range(self):
        fine = np.round(np.arange(515) * 0.7 - 180, 6)
        text = self.warning(dataset(FULL), dataset(fine))
        used = len(np.intersect1d(FULL, fine))
        self.assertIn(f"only the {used} azimuths", text)
        # -180 and 180 are one direction, so the full circle has 360.
        self.assertIn(f"{360 - used} of 360 from 'D0'", text)
        self.assertIn(f"{len(fine) - used} of {len(fine)} from 'D1'", text)

    def test_partial_sweep_is_reported_with_its_gap(self):
        text = self.warning(dataset(FULL), dataset(REAR))
        self.assertIn("179 of 360 from 'D0'", text)
        self.assertNotIn("'D1'", text)
        self.assertEqual(panel("exceedance", dataset(FULL), dataset(REAR)).note,
                         "181 common azimuths, -180 to -90 and 90 to 180 deg.")

    def test_nothing_is_reported_when_nothing_is_left_out(self):
        self.assertEqual(self.warning(dataset(FULL), dataset(FULL)), "")
        self.assertEqual(self.warning(dataset(FULL), dataset(FULL[1:])), "")
        self.assertEqual(self.warning(dataset(REAR)), "")
        self.assertEqual(self.warning(dataset(FULL), dataset(np.arange(361.0))), "")

    def test_radian_axes_count_the_same(self):
        text = self.warning(dataset(np.deg2rad(FULL), unit="rad"), dataset(np.deg2rad(REAR), unit="rad"))
        self.assertIn("179 of 360 from 'D0'", text)
        self.assertIn("-180 to -90 and 90 to 180 deg", text)

    def test_uneven_spacing_is_not_called_a_gap(self):
        uneven = np.r_[np.arange(0.0, 10.0, 0.1), np.arange(10.0, 91.0)]
        self.assertEqual(panel("cdf", dataset(uneven)).note, "181 common azimuths, 0 to 90 deg.")


class UnevenAzimuthTests(unittest.TestCase):
    """Every sample counts the same, so finer steps in one part give it more weight than its angle has."""

    NOSE = np.r_[np.arange(-180.0, -20.0), np.arange(-200, 200) / 10.0, np.arange(20.0, 181.0)]

    def warning(self, azimuths, **options):
        """The same in degrees, in radians, and with the azimuths counted from 0."""
        azimuths = np.asarray(azimuths, dtype=float)
        given = uneven_azimuth_warnings([("D", dataset(azimuths))], **options)
        self.assertLessEqual(len(given), 1)
        if "azimuth_band" not in options:
            radians = uneven_azimuth_warnings([("D", dataset(np.deg2rad(azimuths), unit="rad"))], **options)
            self.assertEqual(radians, given)
            if not options:
                turned = uneven_azimuth_warnings([("D", dataset(np.unique(np.mod(azimuths, 360.0))))])
                self.assertEqual(bool(turned), bool(given))
        return " ".join(given)

    def test_the_part_with_finer_steps_is_named(self):
        text = self.warning(self.NOSE)
        self.assertIn("55% of the samples lie between -19.9 and 19.9 deg, which is 11% of the covered angle", text)
        inside = np.abs(self.NOSE[:-1]) < 19.95         # -180 and 180 are one direction
        self.assertEqual(round(np.mean(inside), 2), 0.55)
        self.assertIn("340.1 and 19.9 deg", self.warning(np.unique(np.mod(self.NOSE, 360.0))))
        flash = np.r_[np.arange(-180.0, -1.0), np.arange(-10, 10) / 10.0, np.arange(1.0, 181.0)]
        self.assertIn("between -1 and 1 deg", self.warning(flash))

    def test_even_steps_and_what_is_missing_are_no_reason(self):
        steps = np.random.default_rng(2)
        for name, azimuths in {
                "closed": FULL, "open": FULL[1:], "from 0": np.arange(361.0), "sector": np.arange(-30.0, 31.0),
                "gap": REAR, "one look is missing": np.delete(FULL, 100), "one of 36": np.delete(np.arange(0.0, 360.0, 10.0), 7),
                "some are missing": np.delete(FULL, [3, 50, 51, 52, 120, 300]), "0.7": np.round(np.arange(515) * 0.7 - 180, 6),
                "rounded 0.35": np.round(np.arange(1029) * 0.35 - 180, 1), "rounded 0.15": np.round(np.arange(2400) * 0.15 - 180, 1),
                "last step is short": np.r_[np.arange(0.0, 90.0, 0.7), 90.0], "unsteady": FULL[1:] + steps.uniform(-0.2, 0.2, 360),
                "longer than a turn": np.arange(541.0), "two": [0.0, 180.0]}.items():
            with self.subTest(name):
                self.assertEqual(self.warning(azimuths), "")

    def test_only_shared_azimuths_count(self):
        self.assertEqual(uneven_azimuth_warnings([("D", dataset(self.NOSE)), ("E", dataset(FULL))]), ())

    def test_sectors_count_for_themselves(self):
        """The steps are even inside each sector of 20 degrees. The one from -30 to 0 has both."""
        self.assertEqual(self.warning(self.NOSE, sector_width_deg=20.0), "")
        text = self.warning(self.NOSE, sector_width_deg=30.0)
        self.assertIn("in 2 of 12 sectors. In the one from -30 to 0 deg, 94% of the samples lie between -19.9", text)
        self.assertEqual(self.warning(self.NOSE, sector_width_deg=360.0), self.warning(self.NOSE))

    def test_bands_count_for_themselves(self):
        self.assertEqual(self.warning(self.NOSE, azimuth_band=(-10.0, 10.0)), "")
        self.assertIn("83% of the samples lie between -19.9 and 19.9 deg, which is 33%",
                      self.warning(self.NOSE, azimuth_band=(-60.0, 60.0)))
        self.assertIn("between 340.1 and 19.9 deg",
                      self.warning(np.unique(np.mod(self.NOSE, 360.0)), azimuth_band=(300.0, 60.0)))


class RepeatedDirectionTests(unittest.TestCase):
    """A direction stored at both 0 and 360 follows the rule the Plotting tab uses."""

    circle = np.arange(0.0, 361.0, 10.0)

    def setUp(self):
        self.power = 0.01 * (1 + np.random.default_rng(4).random(37))
        self.power[-1] = 1.0            # the look at 360 differs from the one at 0

    def sectors(self, grid, statistic, percentile=90.0, width=30.0):
        plot = build_statistical_specs([("D", grid)], frequencies=[10.0], elevation=0.0, polarization="VV",
                                       kind="sector_stats", sector_width_deg=width, statistic=statistic,
                                       percentile=percentile)[0]
        return 10 ** (np.asarray(plot.series[0].y[::3]) / 10), plot

    def test_sectors_count_the_direction_once_where_it_starts(self):
        for statistic, function in (("mean", np.mean), ("median", np.median), ("max", np.max)):
            with self.subTest(statistic):
                got, plot = self.sectors(dataset(self.circle, self.power), statistic)
                want = [function(self.power[first:first + 3]) for first in range(0, 36, 3)]
                if statistic == "max":
                    want[0] = 1.0       # the maximum looks at both
                np.testing.assert_allclose(got, want, rtol=1e-6)
                self.assertTrue(plot.note.startswith("36 common azimuths"), plot.note)

    def test_a_closing_repeat_changes_nothing(self):
        self.power[-1] = self.power[0]
        for statistic in ("mean", "median", "max", "percentile"):
            closed, _plot = self.sectors(dataset(self.circle, self.power), statistic)
            opened, _plot = self.sectors(dataset(self.circle[:-1], self.power[:-1]), statistic)
            np.testing.assert_allclose(closed, opened, rtol=1e-12)

    def test_the_repeat_fills_a_missing_first_look(self):
        self.power[0] = np.nan
        got, plot = self.sectors(dataset(self.circle, self.power), "mean")
        self.assertAlmostEqual(got[0], np.mean([1.0, *self.power[1:3]]), places=6)
        self.assertNotIn("Invalid", plot.note)
        self.power[-1] = np.nan
        self.assertIn("Invalid", self.sectors(dataset(self.circle, self.power), "mean")[1].note)

    def test_the_first_stored_look_counts(self):
        # Stored from 360 down to 0, the look at 360 comes first.
        got, _plot = self.sectors(dataset(self.circle[::-1], self.power[::-1]), "mean")
        self.assertAlmostEqual(got[0], np.mean([1.0, *self.power[1:3]]), places=6)

    def test_every_look_of_a_longer_sweep_counts(self):
        sweep = np.arange(0.0, 721.0, 10.0)
        power = 0.01 * (1 + np.random.default_rng(5).random(73))
        got, plot = self.sectors(dataset(sweep, power), "mean", width=360.0)
        np.testing.assert_allclose(got, [power[:36].mean(), power[36:].mean()], rtol=1e-6)
        self.assertTrue(plot.note.startswith("73 common azimuths"), plot.note)

    def test_radians_give_the_same_sectors_as_degrees(self):
        degrees = np.arange(-180.0, 181.0)
        power = 0.01 * (1 + np.random.default_rng(6).random(361))
        radians = np.radians(degrees)
        for width in (5.0, 10.0, 30.0):
            want, _plot = self.sectors(dataset(degrees, power), "mean", width=width)
            for stored in (radians, radians.astype(np.float32)):
                with self.subTest(width=width, stored=stored.dtype):
                    got, _plot = self.sectors(dataset(stored, power, unit="rad"), "mean", width=width)
                    np.testing.assert_allclose(got, want, rtol=1e-6)

    def test_exceedance_matches_plotting(self):
        for azimuths, power in ((self.circle, self.power), (self.circle[::-1], self.power[::-1])):
            grid = dataset(azimuths, power)
            series = panel("exceedance", grid).series[0]
            plotted = distribution_analysis.population(grid, (np.arange(37), [0], [0], [0]))
            self.assertEqual(series.sample_count, 36)
            np.testing.assert_allclose(np.sort(series.x[1:-1]), plotted["values"], rtol=1e-12)

    def test_azimuth_band_matches_plotting(self):
        frequencies = (9.0, 10.0)
        config = dict(mode="percentile", percentile=90.0, interpolate=False)
        for unit, turn in (("deg", 1.0), ("rad", np.pi / 180)):
            for azimuths, power in ((self.circle, self.power), (self.circle[::-1], self.power[::-1])):
                grid = dataset(azimuths * turn, power, frequencies, unit)
                with self.subTest(unit=unit, first=azimuths[0]):
                    plot = build_frequency_spec(
                        [("D", grid)], azimuth=None, elevation=0.0, polarization="VV",
                        azimuth_band=(340 * turn, 20 * turn), azimuth_percentile=90.0)
                    inside = np.flatnonzero((azimuths >= 340) | (azimuths <= 20))
                    _x, want, *_rest = next(iter(sweep_analysis.iter_series(
                        "D", grid, grid, (inside, [0], np.arange(2), [0]), sweep_axis="frequency", config=config)))
                    np.testing.assert_allclose(plot.series[0].y, want, rtol=1e-6)
                    self.assertIn("5 common samples", plot.title)

    def test_a_band_that_ends_at_the_seam_uses_both_looks(self):
        def level(band, power):
            plot = build_frequency_spec([("D", dataset(self.circle, power))], azimuth=None, elevation=0.0,
                                        polarization="VV", azimuth_band=band, azimuth_percentile=100.0)
            return 10 ** (plot.series[0].y[0] / 10), plot.title
        got, title = level((340.0, 360.0), self.power)
        self.assertAlmostEqual(got, max(self.power[34], self.power[35], self.power[0]), places=6)
        self.assertIn("3 common samples", title)
        missing = self.power.copy()
        missing[0] = np.nan
        self.assertAlmostEqual(level((0.0, 20.0), missing)[0], 1.0, places=6)

    def test_two_different_looks_are_reported(self):
        def notes(power):
            return repeated_look_warnings([("D", dataset(self.circle, power))], elevation=0.0,
                                          polarization="VV", frequencies=[10.0])
        self.assertIn("Azimuths 0 and 360 deg are one direction but differ", notes(self.power)[0])
        self.power[-1] = self.power[0]
        self.assertEqual(notes(self.power), ())

    def test_the_preview_reports_two_different_looks(self):
        app = QApplication.instance() or QApplication([])
        tab = PptWorkspace()
        self.addCleanup(app.processEvents)
        self.addCleanup(tab.deleteLater)
        self.addCleanup(tab.dispose)
        tab.set_dataset_catalog([DatasetCatalogEntry("d", "D", dataset(self.circle, self.power))])
        tab.plot_type_combo.setCurrentIndex(tab.plot_type_combo.findData("sector_stats"))
        self.assertTrue(tab.build_preview(), tab.last_error)
        self.assertIn("one direction but differ", tab.status_label.text())


class RepeatedDirectionBesideOthersTests(unittest.TestCase):
    """A file that stores a direction twice gives beside others exactly what it gives alone."""

    def setUp(self):
        random = np.random.default_rng(8)
        self.files = {}
        for name, axis, looks in (("0 to 360", np.arange(0.0, 361.0, 10.0), (0.01, 10.0)),
                                  ("-180 to 180", np.arange(-180.0, 181.0, 10.0), (0.01, 10.0)),
                                  ("360 to 0", np.arange(360.0, -1.0, -10.0), (0.01, 10.0)),
                                  ("first missing", np.arange(-180.0, 181.0, 10.0), (np.nan, 10.0)),
                                  ("0 to 350", np.arange(0.0, 360.0, 10.0), (0.03, 0.05)),
                                  ("-170 to 180", np.arange(-170.0, 181.0, 10.0), (0.03, 0.05))):
            power = 0.01 * (1.0 + random.random(axis.size))
            power[0], power[-1] = looks
            self.files[name] = dataset(axis, power)

    def test_every_statistic_and_warning(self):
        options = dict(frequencies=[10.0], elevation=0.0, polarization="VV")
        kinds = [dict(kind="cdf"), dict(kind="exceedance")] + [
            dict(kind="sector_stats", statistic=statistic, sector_width_deg=360.0)
            for statistic in ("mean", "median", "max", "percentile")]

        def curves(names, kind):
            plot, = build_statistical_specs([(name, self.files[name]) for name in names], **options, **kind)
            return [(series.sample_count, np.unique([series.x[1:-1], series.y[1:-1]] if "statistic" not in kind
                                                    else series.y, axis=-1)) for series in plot.series]

        def bands(names):
            """The two seams, in the numbers of the first file."""
            return ((170.0, -170.0), (-10.0, 10.0)) if names[0].startswith("-") or names[0] == "first missing" else (
                (170.0, 190.0), (350.0, 10.0))

        def highest(names, band):
            plot = build_frequency_spec([(name, self.files[name]) for name in names], azimuth=None, elevation=0.0,
                                        polarization="VV", azimuth_band=band, azimuth_percentile=100.0)
            return [series.y[0] for series in plot.series]

        def warned(names, **chosen):
            return repeated_look_warnings([(name, self.files[name]) for name in names], elevation=0.0,
                                          polarization="VV", **chosen)

        for names in (*permutations(self.files, 2), *list(permutations(self.files, 3))[::7]):
            with self.subTest(names=names):
                for kind in kinds:
                    for name, (count, got) in zip(names, curves(names, kind)):
                        (alone, want), = curves([name], kind)
                        self.assertEqual(count, alone)
                        np.testing.assert_allclose(got, want, rtol=1e-9, atol=1e-9)
                self.assertEqual(warned(names, frequencies=[10.0]),
                                 sum((warned([name], frequencies=[10.0]) for name in names), ()))
                for seam, band in enumerate(bands(names)):
                    own = [bands([name])[seam] for name in names]
                    np.testing.assert_allclose(highest(names, band), [highest([name], angles)[0] for name, angles in
                                                                      zip(names, own)], rtol=1e-9)
                    self.assertEqual(warned(names, azimuth_band=band),
                                     sum((warned([name], azimuth_band=angles) for name, angles in zip(names, own)), ()))
        self.assertEqual(len(warned(list(self.files), frequencies=[10.0])), 3)      # A missing look has no level to differ.

    def test_the_highest_look_at_180_beside_a_file_from_0(self):
        """The example of the review: -20 dBsm at -180 and 10 dBsm at 180."""
        power = np.full(37, 0.001)
        power[0], power[-1] = 0.01, 10.0
        files = [("A", dataset(np.arange(0.0, 361.0, 10.0), np.full(37, 0.001))),
                 ("B", dataset(np.arange(-180.0, 181.0, 10.0), power))]
        for order in (files, files[::-1], files[1:]):
            with self.subTest(order=[name for name, _grid in order]):
                plot, = build_statistical_specs(order, frequencies=[10.0], elevation=0.0, polarization="VV",
                                                kind="sector_stats", statistic="max")
                levels = {series.label: max(series.y) for series in plot.series}
                self.assertAlmostEqual(next(level for label, level in levels.items() if label.startswith("B")), 10.0, places=4)
                note, = repeated_look_warnings(order, elevation=0.0, polarization="VV", frequencies=[10.0])
                self.assertIn("-180 and 180 deg are one direction but differ by up to 30 dB", note)

    def test_the_first_file_gives_the_sectors_and_the_range(self):
        closed = {"0 to 360": 0.0, "-180 to 180": -180.0}
        for first, start in closed.items():
            for others in permutations([name for name in self.files if name != first], 2):
                with self.subTest(first=first, others=others):
                    named = [(name, self.files[name]) for name in (first, *others)]
                    plot, = build_statistical_specs(named, frequencies=[10.0], elevation=0.0, polarization="VV",
                                                    kind="sector_stats", sector_width_deg=30.0)
                    self.assertEqual(plot.x_limits, (start, start + 360.0))
                    self.assertTrue(plot.note.startswith(f"36 common azimuths, {start:g} to {start + 360:g} deg"), plot.note)
                    for series in plot.series:
                        np.testing.assert_allclose(sorted(set(series.x)), start + np.arange(0.0, 361.0, 30.0))
                    # A cut can be at either number of the seam. It shows that look, so it can't be a missing one.
                    for cut in (start, start + 360.0) if "first missing" not in others else (start + 360.0,):
                        build_frequency_spec(named, azimuth=cut, elevation=0.0, polarization="VV")

    def test_a_sector_that_ends_at_the_seam_does_not_go_around(self):
        for start, stop in ((90.0, 180.0), (-180.0, -90.0)):
            with self.subTest(start=start, stop=stop):
                named = [("Circle", self.files["-180 to 180"]), ("Sector", dataset(np.arange(start, stop + 1.0, 10.0)))]
                plot, = build_statistical_specs(named, frequencies=[10.0], elevation=0.0, polarization="VV",
                                                kind="sector_stats", sector_width_deg=30.0)
                self.assertEqual(plot.x_limits, (start, stop))
                self.assertTrue(plot.note.startswith(f"10 common azimuths, {start:g} to {stop:g} deg"), plot.note)
                build_frequency_spec(named, azimuth=-start if start == -180.0 else -stop, elevation=0.0, polarization="VV")


class CommonFrequencyTests(unittest.TestCase):
    """Files share a frequency within 1 kHz in every unit, and what is offered can be drawn."""

    UNITS = {"Hz": 1e9, "kHz": 1e6, "MHz": 1e3, "GHz": 1.0}

    def grids(self, unit, *axes):
        """Datasets whose level tells the file, the frequency and the azimuth."""
        result = []
        for index, axis in enumerate(axes):
            axis = np.asarray(axis, dtype=float) * self.UNITS[unit]
            level = -40.0 + 10 * index + 0.05 * np.arange(axis.size)[:, None] + 0.01 * np.arange(4)
            grid = RcsGrid([0.0, 90.0, 180.0, 270.0], [0.0], axis, ["VV"],
                           rcs_power=10 ** (level.T[:, None, :, None] / 10),
                           units={"azimuth": "deg", "elevation": "deg", "frequency": unit})
            result.append((f"D{index}", grid))
        return result

    def rows(self, datasets, frequencies):
        """The rows that an azimuth report draws from each file, read back from the levels."""
        specs = build_azimuth_specs(datasets, frequencies=frequencies, elevation=0.0, polarization="VV")
        return [[round((series.y[0] + 40 - 10 * index) / 0.05) for spec in specs
                 for series in [spec.series[index]]] for index in range(len(datasets))]

    def test_frequencies_that_would_read_alike_get_more_digits(self):
        close = [34.0, 35.0, 35.0000004]
        for unit in self.UNITS:
            datasets = self.grids(unit, close)
            for build in (build_azimuth_specs, build_statistical_specs):
                chosen = get_plot_availability(datasets).frequencies
                specs = build(datasets, frequencies=chosen, elevation=0.0, polarization="VV")
                self.assertEqual([spec.title.split(" GHz")[0] for spec in specs], ["34", "35", "35.0000004"])

    def test_files_written_in_two_ways(self):
        steps = np.arange(101)
        for unit, scale in self.UNITS.items():
            with self.subTest(unit=unit), tempfile.TemporaryDirectory() as folder:
                datasets = []
                for name, axis in (("one", np.linspace(8, 18, 101) * scale), ("two", 8 * scale + steps * (scale / 10))):
                    lines = ["azimuth,elevation,frequency,frequency_unit,polarization,magnitude_dbsm"]
                    lines += [f"{azimuth},0,{value!r},{unit},VV,{-40 + 0.05 * row + (name == 'two') * 10}"
                              for azimuth in (0, 90, 180, 270) for row, value in enumerate(axis.tolist())]
                    path = Path(folder) / f"{name}.csv"
                    path.write_text("\n".join(lines))
                    datasets.append((name, load_flat_csv(str(path))))
                common = get_plot_availability(datasets).frequencies
                self.assertEqual(len(common), 101)
                self.assertEqual(self.rows(datasets, common), [steps.tolist()] * 2)
                for kind in ("cdf", "sector_stats"):
                    specs = build_statistical_specs(datasets, frequencies=common, elevation=0.0,
                                                    polarization="VV", kind=kind)
                    self.assertEqual(len(specs), 101)
                self.assertEqual(repeated_look_warnings(datasets, elevation=0.0, polarization="VV",
                                                        frequencies=common), ())

    def test_two_frequencies_of_one_file_stay_two(self):
        near = (10.0, 10.0 + 5e-7, 11.0)
        for unit, scale in self.UNITS.items():
            with self.subTest(unit=unit):
                alone = self.grids(unit, near)
                self.assertEqual(len(get_plot_availability(alone).frequencies), 3)
                self.assertEqual(self.rows(alone, alone[0][1].frequencies), [[0, 1, 2]])
                both = self.grids(unit, near, np.array(near)[::-1] + 1e-7)
                self.assertEqual(self.rows(both, get_plot_availability(both).frequencies), [[0, 1, 2], [2, 1, 0]])
                # The other file has only the second one, or only a value beside both.
                self.assertEqual(self.rows(*self.offered(unit, near, near[1:])), [[1, 2], [0, 1]])
                self.assertEqual(self.rows(*self.offered(unit, near, (10.0 + 4e-7, 11.0))), [[1, 2], [0, 1]])
                with self.assertRaisesRegex(ValueError, f"^Frequency .* {unit} is not in every selected dataset"):
                    self.rows(self.grids(unit, near, near[1:]), [10.0 * scale])

    def offered(self, unit, *axes):
        datasets = self.grids(unit, *axes)
        return datasets, get_plot_availability(datasets).frequencies

    def test_what_is_not_shared(self):
        for unit in self.UNITS:
            with self.subTest(unit=unit):
                for others in ([(10.0 + 2e-6, 11.0)], [(10.0, 10.0, 11.0)],
                               [(10.0 + 9e-7, 11.0), (10.0 - 9e-7, 11.0)]):
                    datasets, common = self.offered(unit, (10.0, 11.0), *others)
                    self.assertEqual(common, (datasets[0][1].frequencies[1],))
                datasets, common = self.offered(unit, (10.0, 11.0), (12.0,))
                self.assertEqual(common, ())

    def test_the_order_of_the_files_does_not_matter(self):
        """Neither for what is shared, nor for a chosen value beside a shared one."""
        cases = [((10.0, 11.0), (10.0, 10.0 + 5e-7, 11.0)),
                 ((10.0, 11.0), (10.0 + 8e-7, 11.0), (10.0, 10.0 + 1.2e-6, 11.0)),
                 ((10.0, 10.0 + 1.6e-6, 11.0), (10.0 + 8e-7, 11.0))]      # equally close to both
        for unit, scale in self.UNITS.items():
            for axes, count in zip(cases, (2, 1, 1)):
                shared, chosen = set(), set()
                for order in permutations(range(len(axes))):
                    grids = self.grids(unit, *axes)
                    available = get_plot_availability([grids[index] for index in order])
                    self.assertEqual(len(available.frequencies), count)
                    shared.add(tuple(tuple(available.frequency_rows[order.index(index)]) for index in range(len(axes))))
                    wanted = [value * scale for axis in axes for value in axis]
                    chosen.add(tuple(available.frequency_positions([value])[0] for value in wanted))
                with self.subTest(unit=unit, axes=axes):
                    self.assertEqual(len(shared), 1, shared)
                    self.assertEqual(len(chosen), 1, chosen)


class NoteLayoutTests(unittest.TestCase):
    """The longest note must stay inside its 3x2 panel and off the axis label."""

    def test_longest_notes_fit(self):
        power = 0.01 * np.ones(len(REAR))
        power[5], power[30:60] = np.nan, 0.0  # One whole 30 degree sector is zero.
        frame = azimuth_3x2_geometry().plot_frames[0]
        save = Figure.savefig
        for kind in ("exceedance", "cdf", "sector_stats"):
            spec = panel(kind, dataset(REAR, power))
            measured = []

            def measure(figure, *args, **options):
                figure.canvas.draw()
                renderer = figure.canvas.get_renderer()
                measured.append((figure.texts[0].get_window_extent(renderer), figure.bbox.frozen(),
                                 figure.axes[0].xaxis.label.get_window_extent(renderer),
                                 [tick.get_window_extent(renderer)
                                  for tick in figure.axes[0].get_xticklabels() if tick.get_text()],
                                 figure.texts[0].get_text()))
                return save(figure, *args, **options)

            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as folder, \
                    patch.object(Figure, "savefig", measure):
                render_plot_png(spec, Path(folder) / "panel.png",
                                width_points=frame.width, height_points=frame.height)
                (note, page, label, ticks, text), = measured
                self.assertIn("Invalid samples excluded.", text)
                self.assertIn("−∞ dB", text)
                self.assertGreaterEqual(note.x0, 0)
                self.assertGreaterEqual(note.y0, 0)
                self.assertLessEqual(note.x1, page.width)
                self.assertFalse(note.overlaps(label), (note, label))
                self.assertFalse(any(label.overlaps(tick) for tick in ticks), (label, ticks))


class NumberedAzimuthTests(unittest.TestCase):
    """All files are drawn with the azimuth numbers of the first one, as in Plotting."""

    sweeps = {"0 to 350": np.arange(0.0, 360.0, 10.0), "0 to 360": np.arange(0.0, 361.0, 10.0),
              "-180 to 170": np.arange(-180.0, 180.0, 10.0), "-180 to 180": np.arange(-180.0, 181.0, 10.0)}

    @staticmethod
    def level(degrees):
        """A different level for every direction."""
        return -40.0 + np.mod(np.round(degrees), 360.0) / 12.0

    def grids(self, unit, *axes):
        return [(f"D{index}", dataset(np.radians(axis) if unit == "rad" else axis, 10 ** (self.level(axis) / 10), unit=unit))
                for index, axis in enumerate(axes)]

    def curves(self, unit, *axes, kind="azimuth_rect"):
        plot, = build_azimuth_specs(self.grids(unit, *axes), frequencies=[10.0], elevation=0.0, polarization="VV", kind=kind)
        for series in plot.series:
            x, y = np.asarray(series.x), np.asarray(series.y)
            np.testing.assert_allclose(y[np.isfinite(y)], self.level(x[np.isfinite(y)]), atol=1e-4)
        return [[round(x) if np.isfinite(y) else None for x, y in zip(series.x, series.y)] for series in plot.series]

    def test_the_same_circle_gives_the_same_curve(self):
        for unit in ("deg", "rad"):
            for first, axis in self.sweeps.items():
                for second, other in self.sweeps.items():
                    with self.subTest(unit=unit, first=first, second=second):
                        one, two = self.curves(unit, axis, other)
                        self.assertEqual(one, axis.astype(int).tolist())
                        if axis[0] == other[0]:
                            self.assertEqual(two, other.astype(int).tolist())
                        else:       # A look at the seam has one of its two numbers, and no other look has it.
                            self.assertNotIn(None, two)
                            self.assertLessEqual(set(two), set(one))
                        self.assertEqual(sorted(set(np.mod(two, 360))), list(range(0, 360, 10)))
                        polar = self.curves(unit, axis, other, kind="azimuth_polar")
                        self.assertEqual(polar, [axis.astype(int).tolist(), other.astype(int).tolist()])

    def test_a_sector_across_the_seam_is_not_joined_the_long_way(self):
        circles = self.sweeps["0 to 350"], self.sweeps["-180 to 170"]
        for unit in ("deg", "rad"):
            for circle, sector, want in ((circles[0], np.arange(-30.0, 31.0, 10.0), [0, 10, 20, 30, None, 330, 340, 350]),
                                         (circles[1], np.arange(160.0, 201.0, 10.0), [-180, -170, -160, None, 160, 170]),
                                         (circles[1], np.arange(-30.0, 31.0, 10.0), [-30, -20, -10, 0, 10, 20, 30])):
                with self.subTest(unit=unit, want=want):
                    self.assertEqual(self.curves(unit, circle, sector)[1], want)

    def test_a_single_look_at_the_seam_is_shared_whichever_number_it_has(self):
        """With -180 to 180 first, the 180 of one file and the -180 of another are one direction."""
        axes = self.sweeps["-180 to 180"], np.arange(0.0, 181.0, 10.0), np.arange(-180.0, 1.0, 10.0)
        for unit in ("deg", "rad"):
            for order in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (2, 1, 0)):
                with self.subTest(unit=unit, order=order):
                    plot, = build_statistical_specs(self.grids(unit, *(axes[index] for index in order)),
                                                    frequencies=[10.0], elevation=0.0, polarization="VV", kind="cdf")
                    self.assertEqual([series.sample_count for series in plot.series], [2, 2, 2])
                    for series in plot.series:
                        np.testing.assert_allclose(series.x[1:-1], self.level([0.0, 180.0]), atol=1e-6)   # between the ends

    def test_statistics_and_cuts_count_the_whole_circle(self):
        axes = self.sweeps["0 to 350"], self.sweeps["-180 to 180"]
        for unit in ("deg", "rad"):
            for first, second in (axes, axes[::-1]):
                mixed = self.grids(unit, first, second)
                with self.subTest(unit=unit, first=first[0]):
                    self.assertEqual(azimuth_coverage_warnings(mixed), ())
                    for kind in ("cdf", "exceedance", "sector_stats"):
                        options = dict(frequencies=[10.0], elevation=0.0, polarization="VV", kind=kind)
                        plot, = build_statistical_specs(mixed, **options)
                        alone, = build_statistical_specs(mixed[:1], **options)
                        self.assertTrue(plot.note.startswith("36 common azimuths"), plot.note)
                        for series in plot.series:
                            np.testing.assert_allclose(series.x, alone.series[0].x, atol=1e-9)
                            np.testing.assert_allclose(series.y, alone.series[0].y, atol=1e-9)
                    cut = float(np.radians(first[30]) if unit == "rad" else first[30])
                    plot = build_frequency_spec(mixed, azimuth=cut, elevation=0.0, polarization="VV")
                    np.testing.assert_allclose([series.y[0] for series in plot.series], self.level(first[30]), atol=1e-4)


class RoundedAzimuthTests(unittest.TestCase):
    """Azimuths match within 1e-6 rad, so that a file stored in 32 bits counts in full."""

    def test_its_closing_look_is_drawn(self):
        axis = np.arange(3601) / 10.0
        plot, = build_azimuth_specs([("A", dataset(axis[:-1])), ("B", dataset(axis.astype(np.float32)))],
                                    frequencies=[10.0], elevation=0.0, polarization="VV")
        self.assertEqual([len(series.x) for series in plot.series], [3600, 3601])
        self.assertTrue(np.isfinite(plot.series[1].y).all())

    def test_a_file_stored_in_32_bits(self):
        degrees = np.arange(3600) / 10.0
        for unit in ("deg", "rad"):
            axis = degrees if unit == "deg" else np.radians(degrees)
            grids = dataset(axis, unit=unit), dataset(axis.astype(np.float32), unit=unit)
            named = [("A", grids[0]), ("B", grids[1])]
            for order in (named, named[::-1]):
                with self.subTest(unit=unit, first=order[0][0]):
                    self.assertEqual(len(get_plot_availability(order).azimuths), 3600)
                    self.assertEqual(azimuth_coverage_warnings(order), ())
                    last = float(axis[-1])      # 6e-6 deg from the one in 32 bits
                    for band in (None, (float(axis[3000]), last)):
                        cut = {"azimuth": last} if band is None else {
                            "azimuth": None, "azimuth_band": band, "azimuth_percentile": 50.0}
                        plot = build_frequency_spec(order, elevation=0.0, polarization="VV", **cut)
                        self.assertAlmostEqual(plot.series[0].y[0], plot.series[1].y[0], places=5)
                        self.assertIn("Azimuth 359.9 deg" if band is None else "600 common samples", plot.title)

    def test_steps_finer_than_that_stay_apart(self):
        fine = np.arange(50) * 2e-5
        self.assertEqual(get_plot_availability([("A", dataset(fine)), ("B", dataset(fine))]).azimuths, tuple(fine))


class WorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def workspace(self, *grids, kind=None):
        tab = PptWorkspace()
        self.addCleanup(tab.deleteLater)
        self.addCleanup(tab.dispose)
        tab.set_dataset_catalog([DatasetCatalogEntry(f"d{i}", f"D{i}", grid) for i, grid in enumerate(grids)])
        if kind:
            tab.set_plot_kind(kind)
        return tab

    def test_the_frequency_list_tells_close_frequencies_apart(self):
        tab = self.workspace(dataset([0.0, 90.0], frequencies=(34.0, 35.0, 35.0000004)))
        self.assertEqual([tab.frequency_list.item(row).text() for row in range(3)], ["34 GHz", "35 GHz", "35.0000004 GHz"])

    def test_directions_left_out_are_named_beside_the_preview(self):
        tab = self.workspace(dataset(FULL[1:]), dataset(REAR[1:]), kind="exceedance")
        self.assertTrue(tab.build_preview(), tab.last_error)
        self.assertIn("179 of 360 from 'D0'", tab.axis_warning_label.text())
        tab.select_dataset_ids(["d0"])
        self.assertTrue(tab.build_preview(), tab.last_error)
        self.assertEqual(tab.axis_warning_label.text(), "")

    def test_uneven_steps_are_named_beside_the_preview(self):
        """The numbers stay those of the samples. A maximum has no weights."""
        nose = dataset(UnevenAzimuthTests.NOSE)
        for kind, statistic, told in (("exceedance", None, True), ("sector_stats", "mean", True),
                                      ("sector_stats", "median", True), ("sector_stats", "percentile", True),
                                      ("sector_stats", "max", False), ("azimuth_rect", None, False)):
            with self.subTest(kind=kind, statistic=statistic):
                tab = self.workspace(nose, kind=kind)
                if statistic:
                    tab.sector_statistic_combo.setCurrentIndex(tab.sector_statistic_combo.findData(statistic))
                self.assertTrue(tab.build_preview(), tab.last_error)
                self.assertEqual("unevenly spaced" in tab.axis_warning_label.text(), told)
        tab = self.workspace(dataset(UnevenAzimuthTests.NOSE, frequencies=(9.0, 10.0)), kind="frequency")
        tab.frequency_azimuth_mode_combo.setCurrentIndex(tab.frequency_azimuth_mode_combo.findData("band"))
        for reach, told in ((10.0, False), (60.0, True)):
            tab.azimuth_band_min_spin.setValue(-reach)
            tab.azimuth_band_max_spin.setValue(reach)
            self.assertTrue(tab.build_preview(), tab.last_error)
            self.assertEqual("unevenly spaced" in tab.axis_warning_label.text(), told)

    def test_a_title_that_cannot_fit_is_named_beside_the_preview(self):
        tab = self.workspace(dataset(FULL), kind="azimuth_rect")
        for title, told in (("x" * 500, True), ("RCS", False)):
            tab.deck_title_edit.setText(title)
            self.assertTrue(tab.build_preview(), tab.last_error)
            self.assertEqual("too long for its box" in tab.axis_warning_label.text(), told)
            self.assertTrue(tab.add_plots_to_deck(), tab.last_error)
            self.assertEqual(tab.axis_warning_label.text().count("too long for its box"), 1)

    def test_scale_warning_counts_samples_and_sectors(self):
        """100 of 360 samples share one floor level, which a distribution draws as a single point."""
        power = 0.01 * 10 ** (np.random.default_rng(1).normal(0, 3, 360) / 10)
        power[:100] = 1e-28
        for kind, counted in (("azimuth_rect", "100 of 360 plotted samples"), ("exceedance", "100 of 360 samples"),
                              ("sector_stats", "3 of 12 sectors")):
            with self.subTest(kind=kind):
                tab = self.workspace(dataset(np.arange(360.0), power), kind=kind)
                self.assertTrue(tab.build_preview(), tab.last_error)
                warnings = " ".join(tab._last_plan_warnings)
                self.assertIn(f"leaves out {counted} more than 60 dB", warnings)
                self.assertIn("lowest -280 dB", warnings)

    def test_a_fixed_level_range_counts_the_samples_it_leaves_out(self):
        """The ends of the curve, which lead it to the edges of the plot, are none."""
        two = dataset([0.0, 90.0], [1.0, 10.0])                                     # 0 and 10 dB
        many = dataset(np.arange(360.0), np.where(np.arange(360) < 100, 1.0, 10.0))
        for grid, low, high, told in ((two, 0, 10, None), (two, 1, 10, "1 of 2"), (two, 0, 9, "1 of 2"),
                                      (two, -1, 11, None), (many, 5, 10, "100 of 360")):
            with self.subTest(low=low, high=high):
                tab = self.workspace(grid, kind="exceedance")
                tab.x_scale_mode_combo.setCurrentIndex(tab.x_scale_mode_combo.findData("fixed"))
                for spin, value in ((tab.x_min_spin, low), (tab.x_max_spin, high), (tab.x_step_spin, 1)):
                    spin.setValue(value)
                self.assertTrue(tab.build_preview(), tab.last_error)
                warnings = " ".join(tab._last_plan_warnings)
                self.assertEqual(warnings.count("clip"), bool(told), warnings)
                self.assertIn(f"clip {told} plotted samples" if told else "", warnings)
        tab.x_min_spin.setValue(20)
        tab.x_max_spin.setValue(30)
        self.assertTrue(tab.build_preview(), tab.last_error)
        self.assertIn("limits contain no stored sample centers", " ".join(tab._last_plan_warnings))

    def test_a_color_that_repeats_gets_another_line_pattern(self):
        tab = self.workspace(*[dataset([0.0, 90.0])] * 14, kind="azimuth_rect")

        def looks():
            self.assertTrue(tab.build_preview(), tab.last_error)
            slide = tab.preview_plan.slides[0]
            drawn = [(series.color or index % 6, series.line_style) for index, series in enumerate(slide.plots[0].plot.series)]
            self.assertEqual([(entry.color or entry.series_index % 6, entry.line_style) for entry in slide.master_legend],
                             drawn, "the legend shows what is drawn")
            return drawn

        drawn = looks()
        self.assertEqual([pattern for _color, pattern in drawn], ["-"] * 6 + ["--"] * 6 + [":"] * 2)
        tab.global_line_style_combo.setCurrentIndex(tab.global_line_style_combo.findData("--"))
        self.assertEqual([pattern for _color, pattern in looks()], ["--"] * 6 + ["-"] * 6 + [":"] * 2)
        # What the user chose stays, and the others make way for it.
        tab._series_line_styles.update(d0="-", d13="-")
        tab._series_line_colors["d8"] = "#112233"
        drawn = looks()
        self.assertEqual(len(set(drawn)), 14)
        self.assertEqual([drawn[index] for index in (0, 13, 8)], [(0, "-"), (1, "-"), ("#112233", "--")])
        self.assertEqual([pattern for _color, pattern in drawn[1:6]], ["--"] * 5)

    def test_line_patterns(self):
        """They start again after the last one. A choice for a later dataset doesn't change the first six."""
        self.assertEqual(_line_patterns([None] * 25, [False] * 25, "-"),
                         ["-"] * 6 + ["--"] * 6 + [":"] * 6 + ["-."] * 6 + ["-"])
        self.assertEqual(_line_patterns([None] * 6 + ["-"] + [None] * 6, [False] * 13, "-"),
                         ["-"] * 7 + ["--"] * 6)
        # The first color is not the default one, so the seventh dataset is alone in that.
        self.assertEqual(_line_patterns([None] * 8, [True] + [False] * 7, "-"), ["-"] * 7 + ["--"])

    def test_a_recipe_keeps_its_cuts_in_other_units(self):
        """8 GHz are 8000 MHz. The other file also has 0.008 MHz."""
        saved = self.workspace(dataset([0.0, 90.0], frequencies=(8.0, 9.0)))
        saved.select_frequencies([8.0])
        other = dataset(np.radians([0.0, 90.0]), frequencies=(0.008, 8000.0), unit="rad")
        other.units["frequency"] = "MHz"
        opened = self.workspace(other)
        with tempfile.TemporaryDirectory() as folder:
            recipe = Path(folder) / "team.report.json"
            write_report_recipe(recipe, saved.capture_report_setup())
            opened.apply_report_setup(read_report_recipe(recipe))
        self.assertEqual(opened.selected_frequencies(), (8000.0,))
        opened.set_plot_kind("frequency")
        saved.set_plot_kind("frequency")
        saved.azimuth_combo.setCurrentIndex(1)
        saved.select_dataset_ids(["d0"])
        opened.apply_report_setup(saved.capture_report_setup())
        self.assertAlmostEqual(opened.azimuth_combo.currentData(), np.pi / 2)

    def test_distribution_curves_give_back_their_samples(self):
        power = 0.01 * 10 ** (np.random.default_rng(1).normal(0, 3, 360) / 10)
        power[:50], power[50:60], power[60:65] = 1e-28, 0.0, np.nan
        grid = dataset(np.arange(360.0), power)
        finite = np.sort(10 * np.log10(power[power > 0]))
        for kind in ("exceedance", "cdf"):
            with self.subTest(kind=kind):
                spec = panel(kind, grid)
                np.testing.assert_allclose(level_samples(spec, spec.series[0]), finite, atol=1e-4)
        tab = self.workspace(grid, kind="exceedance")
        self.assertTrue(tab.build_preview(), tab.last_error)
        self.assertIn("leaves out 50 of 345 samples", " ".join(tab._last_plan_warnings))

    def test_shares_do_not_pass_the_fixed_probability_axis(self):
        """A sum of equal weights can round to a little over 100%, which read as clipped samples."""
        for count in range(2, 120):
            for kind in ("exceedance", "cdf"):
                series = panel(kind, dataset(np.arange(float(count)))).series[0]
                self.assertEqual((min(series.y), max(series.y)), (0.0, 100.0), (count, kind))
        for count in (11, 35, 41, 47):
            tab = self.workspace(dataset(np.arange(float(count))), kind="exceedance")
            self.assertTrue(tab.build_preview(), tab.last_error)
            self.assertNotIn("clip", " ".join(tab._last_plan_warnings))

    def test_titles_tell_close_frequencies_apart(self):
        near = (10.0, 10.00001, 10.00025)
        for kind in ("exceedance", "sector_stats"):
            specs = build_statistical_specs([("D", dataset(FULL, frequencies=near))], frequencies=near,
                                            elevation=0.0, polarization="VV", kind=kind)
            self.assertEqual([spec.title.split(" | ")[0] for spec in specs],
                             ["10 GHz", "10.00001 GHz", "10.00025 GHz"], kind)

    def test_a_missing_cut_beside_a_shared_one_is_named(self):
        """Even 500 Hz beside it, where the other file has only the shared one."""
        for unit, scale, offset in ((unit, scale, offset) for unit, scale in CommonFrequencyTests.UNITS.items()
                                    for offset in (2e-6, 5e-7)):
            with self.subTest(unit=unit, offset=offset):
                grids = [dataset(FULL, frequencies=np.array(values) * scale)
                         for values in ((10.0, 10.0 + offset, 11.0), (10.0, 11.0))]
                for grid in grids:
                    grid.units["frequency"] = unit
                tab = self.workspace(*grids)
                tab.select_dataset_ids(["d0"])
                tab.select_frequencies(grids[0].frequencies[1:])
                self.assertEqual(len(tab.selected_frequencies()), 2)
                self.assertEqual(tab.selection_notice_label.text(), "")
                tab.select_dataset_ids(["d0", "d1"])
                self.assertEqual(tab.selected_frequencies(), (11.0 * scale,))
                self.assertIn("1 of 2 chosen frequencies", tab.selection_notice_label.text())
                # Also with the other file on top. Its only frequency nearby is a different one.
                for top in ("d1", "d0"):
                    tab.dataset_list.move_rows_to_insertion([1], 0)
                    tab.dataset_list.order_changed.emit()
                    self.assertEqual(tab.dataset_ids_in_order()[0], top)
                    self.assertEqual(tab.selected_frequencies(), (11.0 * scale,))
                    self.assertIn("1 of 2 chosen frequencies", tab.selection_notice_label.text())
                # The choice stays, also after another one in between.
                tab.frequency_list.item(0).setCheckState(Qt.CheckState.Checked)
                tab.select_dataset_ids(["d0"])
                self.assertEqual(tab.selected_frequencies(), tuple(grids[0].frequencies))

    def test_frequencies_left_out_are_told_from_the_ones_shown(self):
        """3 or 4 Hz beside 10 GHz take more digits than usual, as in the list."""
        for scale, unit in ((1e9, "Hz"), (1e3, "MHz"), (1.0, "GHz")):
            with self.subTest(unit=unit):
                chosen = [value * scale for value in (10.0, 10.000000003, 10.000000004, 11.0)]
                grids = [dataset(FULL, frequencies=chosen), dataset(FULL, frequencies=chosen[:1])]
                for grid in grids:
                    grid.units["frequency"] = unit
                tab = self.workspace(*grids)
                tab.select_dataset_ids(["d0"])
                listed = [tab.frequency_list.item(row).text() for row in range(4)]
                self.assertEqual(listed, ["10 GHz", "10.000000003 GHz", "10.000000004 GHz", "11 GHz"])
                for wanted, left_out in ((chosen, "10.000000003, 10.000000004, 11"), (chosen[::2], "10.000000004"),
                                         (chosen[::3], "11")):
                    tab.select_dataset_ids(["d0"])
                    tab.select_frequencies(wanted)
                    tab.select_dataset_ids(["d0", "d1"])
                    self.assertEqual(tab.selected_frequencies(), (10.0 * scale,))
                    self.assertIn(f"{len(wanted) - 1} of {len(wanted)} chosen frequencies are not in every selected "
                                  f"dataset and are left out: {left_out} GHz.", tab.selection_notice_label.text())

    def test_frequency_fallback_notice_ends_with_a_new_choice(self):
        tab = self.workspace(dataset(FULL, frequencies=(8.0, 9.0, 10.0, 11.0)),
                             dataset(FULL, frequencies=(2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 7.5)))
        tab.select_dataset_ids(["d0"])
        tab.select_frequencies([9.0, 11.0])
        tab.select_dataset_ids(["d1"])
        self.assertIn("Using the first 6 common frequencies", tab.selection_notice_label.text())
        for row in range(5):
            tab.frequency_list.item(row).setCheckState(Qt.CheckState.Unchecked)
        self.assertEqual(tab.selected_frequencies(), (7.0,))
        self.assertEqual(tab.selection_notice_label.text(),
                         "2 of 3 chosen frequencies are not in every selected dataset and are left out: 9, 11 GHz.")
        self.assertTrue(tab.build_preview(), tab.last_error)
        self.assertNotIn("Using the first", tab.axis_warning_label.text())
        tab.select_dataset_ids(["d0"])
        self.assertEqual(tab.selected_frequencies(), (9.0, 11.0))

    def test_remembered_azimuth_cut_follows_its_direction(self):
        tab = self.workspace(dataset(np.arange(360.0)), dataset(FULL[:-1]), kind="elevation")
        tab.select_dataset_ids(["d0"])
        tab.azimuth_combo.setCurrentIndex(270)
        tab.select_dataset_ids(["d1"])
        self.assertEqual(tab.azimuth_combo.currentData(), -90.0)
        self.assertIn("Azimuth 270 deg is written as -90 deg", tab.selection_notice_label.text())
        tab.select_dataset_ids(["d0"])
        self.assertEqual(tab.azimuth_combo.currentData(), 270.0)
        self.assertEqual(tab.selection_notice_label.text(), "")

    def test_a_file_stored_in_32_bits_keeps_the_cut_and_the_band(self):
        axis = np.arange(3600) / 10.0
        tab = self.workspace(dataset(axis), dataset(axis.astype(np.float32)), kind="frequency")
        tab.select_dataset_ids(["d0"])
        tab.azimuth_combo.setCurrentIndex(3599)
        tab.azimuth_band_min_spin.setValue(300.0)
        setup = tab.capture_report_setup()
        for ids in (["d1"], ["d0"], ["d0", "d1"]):
            tab.select_dataset_ids(ids)
            self.assertEqual(tab.azimuth_combo.currentIndex(), 3599)
            self.assertAlmostEqual(tab.azimuth_band_max_spin.value(), 359.9, delta=1e-5)
            self.assertEqual(tab.selection_notice_label.text(), "")
        # A recipe finds its cut as well.
        setup["selected"], setup["order"] = ["d1"], ["d1", "d0"]
        tab.apply_report_setup(setup)
        self.assertEqual(tab.azimuth_combo.currentIndex(), 3599)

    def test_band_across_the_seam_reports_directions_it_loses(self):
        tab = self.workspace(dataset(FULL), dataset(np.arange(181.0)), dataset(FULL[:-1]), kind="frequency")
        tab.select_dataset_ids(["d0"])
        mode = tab.frequency_azimuth_mode_combo
        mode.setCurrentIndex(mode.findData("band"))
        tab.azimuth_band_min_spin.setValue(175.0)
        tab.azimuth_band_max_spin.setValue(20.0)
        tab.select_dataset_ids(["d1"])
        self.assertIn("Directions outside 0 to 180 deg are left out", tab.selection_notice_label.text())
        tab.select_dataset_ids(["d2"])
        self.assertEqual(tab.selection_notice_label.text(), "")

    def test_band_on_a_full_circle_loses_nothing(self):
        self.assertEqual(_fit_azimuth_band((170.0, -170.0), (0.0, 359.0), step=1.0),
                         ((170.0, 190.0), "Azimuth band 170 to -170 deg is written as 170 to 190 deg "
                                          "on these datasets' axis."))
        self.assertEqual(_fit_azimuth_band((175.0, 20.0), (-180.0, 179.0), step=1.0), ((175.0, 20.0), ""))


if __name__ == "__main__":
    unittest.main()
