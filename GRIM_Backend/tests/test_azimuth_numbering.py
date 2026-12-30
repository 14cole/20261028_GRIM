"""Files that number their azimuths differently, and sweeps of a full turn or more, in the plots and datasets."""
import os
import unittest
import warnings

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.periodic_azimuth import numbered_like
from GRIM_Backend.plotting import distribution_analysis
from GRIM_Backend.plotting.analysis_preparation import CutRequest
from GRIM_Backend.plotting.engineering_tools import aligned_cuts, dataset_cut
from GRIM_Backend.plotting.image_analysis import heatmap_display_plane
from GRIM_Backend.plotting.modes import common, compare_mode, delta_map_mode
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.scripting.plotting import plot_datasets
from test_plot_window import WindowTestCase

FREQUENCIES = np.linspace(9.0, 11.0, 5)
HALF_OPEN = np.arange(0.0, 360.0, 5.0)
SIGNED = HALF_OPEN - 180.0


def level(degrees):
    """A pattern in dB with another level in every direction."""
    return 10.0 * np.cos(np.deg2rad(degrees)) + 4.0 * np.sin(np.deg2rad(2.0 * degrees + 20.0))


def grid(azimuths, level_db=None, *, frequencies=FREQUENCIES, unit="deg", extra=None):
    azimuths = np.asarray(azimuths, float)
    degrees = np.rad2deg(azimuths) if unit == "rad" else azimuths
    level_db = level(degrees) if level_db is None else np.asarray(level_db, float)
    field = 10.0 ** (level_db / 20.0) + 0j
    return RcsGrid(azimuths, [0.0, 5.0], frequencies, ["VV"],
                   rcs=np.broadcast_to(field[:, None, None, None], (len(azimuths), 2, len(frequencies), 1)).copy(),
                   units={"azimuth": unit, "elevation": "deg", "frequency": "GHz"}, extra=extra)


def one_cut(azimuths, field):
    field = np.asarray(field, complex)[:, None, None, None]
    return RcsGrid(azimuths, [0.0], [9.0], ["HH"], rcs=field,
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})


class Numbers(unittest.TestCase):
    def test_each_direction_gets_the_number_of_the_reference(self):
        quarter = [0.0, 90.0, 180.0, 270.0]
        for stored, reference, expected in (
            ([-180, -90, 0, 90], quarter, [180, 270, 0, 90]),
            (quarter, [-180, -90, 0, 90], [0, 90, -180, -90]),
            ([-10, 0, 10], [0, 10, 350], [350, 0, 10]),
            ([360, 450], quarter, [0, 90]),
            ([-60, 0, 60], [0, 60, 120], [-60, 0, 60]),        # 300 is not in the reference
            ([-180, -90, 0, 90, 180], quarter, [180, 270, 0, 90, 540]),  # the first look counts
        ):
            with self.subTest(stored=stored, reference=reference):
                np.testing.assert_array_equal(numbered_like(stored, reference), expected)

    def test_a_repeat_stands_in_for_an_empty_first_look(self):
        numbers = numbered_like([-180, -90, 0, 90, 180], [0, 90, 180, 270], empty=lambda look: look == 0)
        np.testing.assert_array_equal(numbers, [540, 270, 0, 90, 180])

    def test_the_seam_of_a_closed_reference_gets_the_number_that_is_wanted(self):
        closed = [0, 90, 180, 270, 360]
        for wanted, number in (([0.0], 0.0), ([270.0, 360.0], 360.0), (closed, 0.0)):
            with self.subTest(wanted=wanted):
                self.assertEqual(numbered_like([-180, -90, 0, 90], closed, wanted=wanted)[2], number)

    def test_rounded_radians_get_the_exact_number(self):
        stored = np.round(np.deg2rad(SIGNED), 6)
        reference = np.deg2rad(HALF_OPEN)
        numbers = numbered_like(stored, reference, 2.0 * np.pi)
        np.testing.assert_array_equal(np.sort(numbers), reference)

    def test_a_sweep_longer_than_a_turn_keeps_its_numbers(self):
        longer = np.arange(0.0, 451.0, 45.0)
        np.testing.assert_array_equal(numbered_like(longer, longer), longer)
        numbers = numbered_like(longer, SIGNED[::9])
        self.assertEqual(len(np.unique(numbers)), len(longer))
        np.testing.assert_array_equal(numbers[:4], longer[:4])

    def test_a_very_fine_scan_is_left_alone(self):
        stored = 359.9999 + np.arange(5) * 2e-5
        np.testing.assert_array_equal(numbered_like(stored, [0.0, 90.0]), stored)


class Selections(unittest.TestCase):
    def test_a_line_breaks_where_the_stored_sweep_has_a_gap(self):
        reference = grid([0.0, 90.0, 270.0])
        partial = grid([-90.0, 0.0, 90.0])
        values = reference.azimuths.tolist()
        rows = common.native_axis_selection(reference, partial, "azimuth", values)
        np.testing.assert_array_equal(partial.azimuths[rows], [0.0, 90.0, -90.0])
        np.testing.assert_array_equal(
            common.selected_axis_values(reference, partial, "azimuth", rows, values), [0.0, 90.0, 270.0])
        self.assertEqual(common.selection_breaks(reference, partial, "azimuth", rows, values).tolist(), [2])

    def test_a_missing_direction_stays_out(self):
        reference, partial = grid(HALF_OPEN), grid(np.arange(-60.0, 61.0, 5.0))
        rows = common.native_axis_selection(reference, partial, "azimuth", HALF_OPEN.tolist())
        self.assertEqual(len(rows), 25)
        result = delta_map_mode.prepare(
            [("A", reference), ("B", partial)], reference=reference,
            selections={"azimuth": HALF_OPEN, "elevation": [0.0], "frequency": FREQUENCIES},
            polarization="VV", x_axis="azimuth", y_axis="frequency")
        self.assertEqual(int(np.isfinite(result.delta_db).sum()), 25 * len(FREQUENCIES))

    def test_phase_analysis_pairs_directions(self):
        first, second = grid(HALF_OPEN), grid(SIGNED)
        cuts = [dataset_cut(dataset, "azimuth", polarization="VV") for dataset in (first, second)]
        left, right = aligned_cuts(*cuts)
        self.assertEqual(len(left), len(HALF_OPEN))
        np.testing.assert_allclose(cuts[0].field[left], cuts[1].field[right])
        fixed = (("azimuth_index", 70), ("elevation_index", 0), ("frequency_index", 0))
        cut = CutRequest(second, "B", "frequency", fixed, "VV", source=first).read()
        np.testing.assert_allclose(cut.db, level(350.0))


class Statistics(unittest.TestCase):
    def test_a_closing_look_in_rounded_radians_joins_the_first_sector(self):
        azimuths = np.linspace(0.0, 2.0 * np.pi, 73)
        azimuths[-1] = 6.283185
        dataset = grid(azimuths, np.zeros(73), unit="rad", frequencies=[10.0])
        selection = (np.arange(73), np.array([0]), np.array([0]), np.array([0]))
        config = distribution_analysis.options({"grouping": "sector", "sector_width_deg": 30.0})
        counts = [
            distribution_analysis.population(
                dataset, chosen, scale="linear", weighting="samples", azimuth_arc=True)["counts"]["selected"]
            for chosen, _name in distribution_analysis.groups(
                dataset, dataset, selection, config, azimuths=azimuths, frequencies=np.array([10.0]))]
        self.assertEqual(counts, [6] * 12)

    def test_a_sector_up_to_the_closing_look_does_not_reach_back_to_the_first(self):
        azimuths = np.arange(0.0, 361.0, 5.0)
        order, positions = compare_mode._sector_sample_order(
            azimuths, compare_mode._azimuth_sector(300.0, 360.0, 360.0), tolerance=1e-6)
        np.testing.assert_array_equal(azimuths[order], np.arange(300.0, 361.0, 5.0))
        np.testing.assert_array_equal(positions, azimuths[order])

    def test_every_look_of_a_longer_sweep_counts(self):
        azimuths = np.arange(0.0, 451.0, 90.0)
        for start, stop, expected in (
            (0.0, 450.0, [0, 1, 2, 3, 4, 5]), (90.0, 360.0, [1, 2, 3, 4]), (270.0, 90.0, [3, 0, 4, 1, 5])):
            with self.subTest(start=start, stop=stop):
                order, _positions = compare_mode._sector_sample_order(
                    azimuths, compare_mode._azimuth_sector(start, stop, 360.0), tolerance=1e-6, long_sweep=True)
                self.assertEqual(order.tolist(), expected)


class ClosingLook(unittest.TestCase):
    def test_overlap_and_align_fill_the_first_look(self):
        closed = one_cut([0, 90, 180, 270, 360], [np.nan, 1, 1, 1, 2])
        for azimuths, field in (([-180, -90, 0, 90], [1, 1, 2, 1]), ([0, 90, 180, 270], [2, 1, 1, 1])):
            other = one_cut(azimuths, field)
            results = [RcsGrid.overlap_many(closed, other)[0],
                       closed.align_to(other, mode="intersect"), closed.align_to(other, mode="interp")]
            for result in results:
                with self.subTest(azimuths=azimuths):
                    np.testing.assert_array_equal(result.azimuths, azimuths)
                    np.testing.assert_allclose(result.rcs.ravel(), field)

    def test_a_present_first_look_and_a_closed_reference_stay_as_stored(self):
        closed = one_cut([0, 90, 180, 270, 360], [3, 1, 1, 1, 2])
        half_open = one_cut([0, 90, 180, 270], [1, 1, 1, 1])
        self.assertAlmostEqual(closed.align_to(half_open, mode="intersect").rcs.ravel()[0].real, 3.0, places=6)
        gap = one_cut([0, 90, 180, 270, 360], [np.nan, 1, 1, 1, 2])
        for mode in ("intersect", "interp"):
            field = gap.align_to(closed, mode=mode).rcs.ravel()
            self.assertTrue(np.isnan(field[0]))
            self.assertAlmostEqual(field[4].real, 2.0, places=6)

    def test_a_full_circle_image_uses_the_look_stored_first(self):
        azimuths, frequencies = np.arange(0.0, 361.0, 5.0), np.linspace(9.0, 11.0, 21)
        amplitude = np.ones(73)
        amplitude[-1] = 73.0
        for unit, axis in (("deg", azimuths), ("rad", np.round(np.deg2rad(azimuths), 6))):
            for frame in (None, "vehicle_coming_from_cos_sin_v1"):
                dataset = grid(axis, 20.0 * np.log10(amplitude), unit=unit, frequencies=frequencies,
                               extra=None if frame is None else {"imaging_coordinate_convention": frame})
                for center in (None, 0.0, 90.0):
                    with self.subTest(unit=unit, frame=frame, center=center), warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        bands, _seconds = form_isar(dataset, reconstruction="backprojection", window="Rectangular",
                                                    aperture_mode="coherent", aperture_center_degrees=center,
                                                    scene_half_extent_m=(0.05, 0.05))
                        self.assertEqual(len(bands[0]["az_values"]), 72)
                        self.assertAlmostEqual(float(np.max(bands[0]["magnitude"])), 1.0, places=3)

    def test_images_count_a_direction_once_and_fill_its_gaps(self):
        """Composite counted the closing look beside the first one, and neither image filled a gap at 0 from 360."""
        azimuths, frequencies = np.arange(361.0), np.linspace(9.0, 10.0, 21)
        amplitude = np.ones(361)
        amplitude[-1] = 10.0 ** (10.0 / 20.0)     # The closing look reads 10 dB more.
        gap = np.ones(361)
        gap[0] = np.nan
        body = {"imaging_coordinate_convention": "vehicle_coming_from_cos_sin_v1"}
        for mode in ("coherent", "composite"):
            for name, values, size, extra in (
                    ("another level", amplitude, 361, body), ("a gap", gap, 361, None),
                    ("a sector with a gap", gap, 11, None)):
                with self.subTest(name, mode=mode), warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    bands, _seconds = form_isar(grid(azimuths, 20.0 * np.log10(values), frequencies=frequencies,
                                                     extra=extra), reconstruction="backprojection",
                                                aperture_mode=mode, azimuth_indices=range(size),
                                                scene_half_extent_m=(0.05, 0.05), composite_side=33)
                    self.assertAlmostEqual(float(np.nanmax(bands[0]["magnitude"])), 1.0, places=3)
                    self.assertAlmostEqual(bands[0]["phase_coverage"], 1.0, places=6)


class Scripts(unittest.TestCase):
    def lines(self, mode, azimuths, **options):
        figure = plot_datasets(
            [("A", grid(HALF_OPEN)), ("B", grid(SIGNED, level(SIGNED) - 20.0))], mode=mode, azimuths=azimuths,
            elevations=[0.0], frequencies=options.pop("frequencies", [10.0]), polarization="VV", **options)
        return figure

    def test_recorded_plots_use_both_numberings(self):
        lines = self.lines("azimuth_rect", HALF_OPEN).axes[0].lines
        for line, offset in zip(lines, (0.0, -20.0)):
            np.testing.assert_array_equal(line.get_xdata(), HALF_OPEN)
            np.testing.assert_allclose(line.get_ydata(), level(HALF_OPEN) + offset, atol=1e-5)
        lines = self.lines("frequency", [350.0], frequencies=FREQUENCIES,
                           sweep_options={"mode": "individual"}).axes[0].lines
        self.assertEqual(len(lines), 2)
        for line, offset in zip(lines, (0.0, -20.0)):
            np.testing.assert_allclose(line.get_ydata(), level(350.0) + offset, atol=1e-5)
            self.assertIn("350", line.get_label())
        figure = self.lines("waterfall", HALF_OPEN, frequencies=FREQUENCIES)
        self.assertEqual(len(figure._grim_waterfall_panels), 2)

    def test_a_waterfall_mean_counts_each_direction_once(self):
        field = np.sqrt([100.0, 1.0, 1.0, 1.0, 50.0])
        for name, first, unit in (("both ends", 10.0, "deg"), ("a gap at 0", np.nan, "deg"), ("radians", 10.0, "rad")):
            azimuths = np.array([0.0, 90.0, 180.0, 270.0, 360.0])
            azimuths = np.round(np.deg2rad(azimuths), 6) if unit == "rad" else azimuths
            field[0] = first
            closed = grid(azimuths, 20.0 * np.log10(field), unit=unit)
            for axes in (("elevation", "frequency"), ("frequency", "elevation")):
                with self.subTest(name, axes=axes):
                    figure = plot_datasets([("A", closed)], mode="waterfall", azimuths=azimuths, elevations=[0.0, 5.0],
                                           frequencies=FREQUENCIES, polarization="VV",
                                           heatmap_options={"axes": axes, "aggregation": "mean_power"})
                    panel, = figure._grim_waterfall_panels
                    power = (3.0 + np.nan_to_num(first**2, nan=50.0)) / 4.0
                    np.testing.assert_allclose(panel["native_display"], 10.0 * np.log10(power), atol=1e-4)
                    self.assertIn("over 4 azimuth samples", figure.axes[0].get_title())
        phases = np.exp(1j * np.deg2rad([0.0, 90.0, 90.0, 90.0, 0.0]))
        plane = heatmap_display_plane(one_cut([0.0, 90.0, 180.0, 270.0, 360.0], phases),
                                      (np.arange(5), [0], [0], [0]), "elevation", "frequency", phase=True)
        self.assertAlmostEqual(plane.item(), np.rad2deg(np.arctan2(3.0, 1.0)), places=4)
        longer = one_cut([0.0, 90.0, 180.0, 270.0, 360.0, 450.0], np.sqrt([10.0, 1.0, 1.0, 1.0, 10.0, 1.0]))
        plane = heatmap_display_plane(longer, (np.arange(6), [0], [0], [0]), "elevation", "frequency")
        self.assertAlmostEqual(plane.item(), 10.0 * np.log10(24.0 / 6.0), places=4)


class PlotsOfTwoNumberings(WindowTestCase):
    def show(self, first, second, *, frequencies=(0,), azimuths=None):
        self.add(first, "A")
        self.add(second, "B")
        self.select(0)
        self.window.table.setCurrentCell(0, 0)
        self.select(0, 1)
        for widget, rows in ((self.window.list_pol, [0]), (self.window.list_elev, [0]),
                             (self.window.list_freq, frequencies), (self.window.list_az, azimuths)):
            widget.clearSelection()
            for row in range(widget.count()) if rows is None else rows:
                widget.item(row).setSelected(True)
        self.settle()

    def plot(self, control):
        controls = self.window._plot_controls_by_tab
        (controls["plotting"].get(control) or controls["isar"][control]).click()
        self.settle()
        return self.window.plot_figure

    def test_lines_show_every_direction_at_the_number_of_the_active_dataset(self):
        self.show(grid(HALF_OPEN), grid(SIGNED, level(SIGNED) - 20.0))
        for control, degrees in (("azimuth_rect", 1.0), ("azimuth_polar", 180.0 / np.pi)):
            with self.subTest(control=control):
                lines = [line for line in self.plot(control).axes[0].lines if len(line.get_xdata()) > 2]
                self.assertEqual(len(lines), 2)
                for line, offset in zip(lines, (0.0, -20.0)):
                    x = np.asarray(line.get_xdata(), float) * degrees
                    np.testing.assert_allclose(x, HALF_OPEN, atol=1e-9)
                    np.testing.assert_allclose(line.get_ydata(), level(x) + offset, atol=1e-4)

    def test_a_cut_at_350_finds_a_stored_minus_10(self):
        self.show(grid(HALF_OPEN), grid(SIGNED, level(SIGNED) - 20.0), frequencies=None, azimuths=[70])
        lines = [line for line in self.plot("frequency").axes[0].lines if len(line.get_xdata()) == len(FREQUENCIES)]
        self.assertEqual(len(lines), 2)
        for line, offset in zip(lines, (0.0, -20.0)):
            np.testing.assert_allclose(line.get_ydata(), level(350.0) + offset, atol=1e-4)
        self.assertNotIn("Skipped", self.window.status.currentMessage())

    def test_images_show_both_files(self):
        for closed in (False, True):
            with self.subTest(closed=closed):
                self.window.table.setRowCount(0)
                azimuths = np.arange(0.0, 361.0, 5.0) if closed else HALF_OPEN
                self.show(grid(azimuths), grid(SIGNED), frequencies=None)
                for control in ("waterfall", "az_vs_range"):
                    figure = self.plot(control)
                    self.assertNotIn("Skipped", self.window.status.currentMessage())
                    images = [image for axes in figure.axes if axes.get_title()
                              for image in (*axes.images, *axes.collections) if np.ndim(image.get_array()) == 2]
                    self.assertEqual(len(images), 2)
                    np.testing.assert_allclose(images[0].get_array(), images[1].get_array(), atol=1e-4)

    def test_an_image_on_an_interpolated_grid_is_the_same_for_both_files(self):
        def point(azimuths):
            look, wavenumber = np.deg2rad(azimuths)[:, None], 2e9 * np.pi * FREQUENCIES / 299792458.0
            field = np.exp(-2j * wavenumber * (0.3 * np.sin(look) + 0.1 * np.cos(look)))
            return RcsGrid(azimuths, [0.0], FREQUENCIES, ["VV"], rcs=field[:, None, :, None],
                           units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})
        azimuths = np.arange(0.0, 360.0)
        self.show(point(azimuths), point(azimuths - 180.0), frequencies=None, azimuths=range(170, 191))
        self.plot("isar_image")
        window = self.window
        window.chk_isar_az_interp.setChecked(True)
        for spin, value in ((window.spin_isar_az_min, 172.0), (window.spin_isar_az_max, 184.0),
                            (window.spin_isar_az_step, 0.5)):
            spin.setValue(value)
        images = [image for axes in self.plot("isar_image").axes if axes.get_title()
                  for image in (*axes.images, *axes.collections) if np.ndim(image.get_array()) == 2]
        self.assertEqual(len(images), 2)
        np.testing.assert_allclose(images[0].get_array(), images[1].get_array(), atol=1e-3)

    def test_an_interpolated_image_of_a_sector_across_the_seam(self):
        def point(azimuths):
            look, wavenumber = np.deg2rad(azimuths)[:, None], 2e9 * np.pi * FREQUENCIES / 299792458.0
            field = np.exp(-2j * wavenumber * (0.3 * np.sin(look) + 0.1 * np.cos(look)))
            return RcsGrid(azimuths, [0.0], FREQUENCIES, ["VV"], rcs=field[:, None, :, None],
                           units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})
        window, whole = self.window, point(np.arange(262.0, 279.0))
        window._show_plot_workspace("isar")
        for last, low in ((269.0, -90.0), (270.0, 266.0)):  # 270 is -90 again
            azimuths = np.arange(-90.0, last + 1.0)
            sector = np.flatnonzero(np.abs(np.mod(azimuths - 90.0, 360.0) - 180.0) <= 8.0)
            images = []
            for shown, rows, start in ((point(azimuths), sector, low), (whole, None, low % 360.0)):
                window.table.setRowCount(0)
                window.chk_isar_az_interp.setChecked(False)
                for spin, value in ((window.spin_isar_az_min, start), (window.spin_isar_az_max, start + 8.0),
                                    (window.spin_isar_az_step, 0.5)):
                    spin.setValue(value)
                self.show(shown, shown, frequencies=None, azimuths=rows)
                self.select(0)
                window.chk_isar_az_interp.setChecked(True)
                for method in ("Fast PFA (FFT)", "Coherent backprojection (full azimuth or sector)"):
                    window.combo_isar_recon.setCurrentText(method)
                    images.append([(axes.get_xlim() + axes.get_ylim(), image.get_array())
                                   for axes in self.plot("isar_image").axes if axes.get_title()
                                   for image in (*axes.images, *axes.collections)
                                   if np.ndim(image.get_array()) == 2])
            for method, across, contiguous in zip(("fast", "backprojection"), images[:2], images[2:]):
                with self.subTest(method, last=last, low=low):
                    self.assertEqual((len(across), len(contiguous)), (1, 1))
                    np.testing.assert_allclose(across[0][0], contiguous[0][0], rtol=1e-4)
                    np.testing.assert_allclose(across[0][1], contiguous[0][1], atol=0.02)

    def test_compare_and_delta_map_pair_directions(self):
        first = grid([0.0, 10.0, 350.0], [0.0, 0.0, 20.0])
        self.show(first, grid([-10.0, 0.0, 10.0], [0.0, 0.0, 0.0]))
        axes = self.plot("compare").axes
        residual = next(line for line in axes[1].lines if line.get_label() == "A - B")
        np.testing.assert_array_equal(residual.get_xdata(), [0.0, 10.0, 350.0])
        np.testing.assert_allclose(residual.get_ydata(), [0.0, 0.0, 20.0], atol=1e-4)
        self.assertIn("Average level error: 6.67 dB", axes[0].get_title())
        self.plot("delta_map")
        self.assertIn("3/3 paired cells", self.window.status.currentMessage())

    def test_compare_counts_every_look_of_a_longer_sweep(self):
        azimuths = np.arange(0.0, 451.0, 90.0)
        self.show(grid(azimuths, np.zeros(6)), grid(azimuths, [0.0, 0.0, 0.0, 0.0, 20.0, 20.0]))
        self.assertIn("Average level error: 6.67 dB", self.plot("compare").axes[0].get_title())

    def test_compare_uses_the_closing_look_where_the_first_is_missing(self):
        closed = np.arange(0.0, 361.0, 90.0)
        self.show(grid(closed, [np.nan, 0.0, 0.0, 0.0, 20.0]), grid(closed, np.zeros(5)))
        self.assertIn("Average level error: 5.00 dB", self.plot("compare").axes[0].get_title())

    def test_the_selected_directions_stay_when_the_active_dataset_changes(self):
        for rows, expected in (([70, 71], [-10.0, -5.0]), (None, SIGNED)):
            with self.subTest(rows=rows):
                self.window.table.setRowCount(0)
                self.show(grid(HALF_OPEN), grid(SIGNED), azimuths=rows)
                self.window.table.setCurrentCell(1, 0)
                self.select(1)
                self.assertEqual(self.window.lbl_az.text(), "Azimuth (deg)")
                np.testing.assert_array_equal(
                    np.sort(self.window._selected_values(self.window.list_az)), expected)
                self.assertNotIn("azimuth", self.window._pending_parameter_selection_notice)


if __name__ == "__main__":
    unittest.main()
