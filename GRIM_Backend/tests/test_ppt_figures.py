"""Check in the real window that a copied figure carries the name of the plot it shows and knows its datasets."""
import os
from pathlib import Path
import tempfile
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import QItemSelectionModel, QSettings, Qt
from PySide6.QtWidgets import QApplication

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow

BOXES = [{"name": "Left", "azimuth_band": (-30.0, 0.0), "frequency_band": (8e9, 10e9)},
         {"name": "Right", "azimuth_band": (0.0, 30.0), "frequency_band": (8e9, 12e9)}]
# Delta Map comes first: Plotting cannot yet draw it on a canvas that has held a colorbar.
LABELS = {"delta_map": "Delta Map", "waterfall": "Waterfall", "frequency": "Frequency", "cdf": "CDF",
          "elevation_sweep": "Elevation Sweep", "az_vs_range": "Azimuth / Downrange",
          "range_freq": "Range / Frequency", "azimuth_polar": "Polar",
          "sector_stats": "Sector Statistics", "compare": "Compare"}


def dataset(seed, polarizations=("VV",), start=8.0):
    azimuth, frequency = np.linspace(-30.0, 30.0, 31), np.linspace(start, start + 4.0, 16)
    x, y = np.random.default_rng(seed).uniform(-0.5, 0.5, (2, 4))
    angle, wave = np.deg2rad(azimuth)[:, None, None], 4 * np.pi * frequency[None, :, None] / 0.3
    field = np.exp(-1j * wave * (x * np.cos(angle) + y * np.sin(angle))).sum(axis=2)
    field = np.stack([field, field], axis=1)[..., None] * np.linspace(1.0, 0.5, len(polarizations))
    return RcsGrid(azimuth, [0.0, 5.0], frequency, list(polarizations), rcs=field,
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})


class FigureCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        settings = QSettings(str(Path(folder.name) / "grim.ini"), QSettings.IniFormat)
        self.window = GrimCutWindow(settings=settings)
        self.addCleanup(self.window.deleteLater)
        self.addCleanup(self.window._dispose_native_plot_snapshots)
        self.window.resize(1200, 800)
        self.window.show()
        for seed in (0, 1):
            self.window._add_dataset_row(dataset(seed), f"D{seed}", "", file_name=f"D{seed}.grim")
        self.report = self.window.ppt_workspace
        self.canvas = self.window._plot_contexts["plotting"]
        self.settle()

    def settle(self):
        window, deadline = self.window, time.monotonic() + 20.0
        while time.monotonic() < deadline:
            for _ in range(3):
                self.app.processEvents()
            timer = getattr(window, "_autoplot_timer", None)
            if not (getattr(window, "_ordinary_plot_pending", False) or getattr(window, "_isar_busy", False)
                    or timer is not None and timer.isActive() or window._background_job_active()):
                return
            time.sleep(0.005)
        self.fail("the window did not become idle")

    def choose(self, *rows, elevations=None, frequencies=None, tab="plotting"):
        window = self.window
        window._show_plot_workspace(tab)
        table = window.table
        table.clearSelection()
        for row in rows:
            table.selectionModel().select(table.model().index(row, 0),
                                          QItemSelectionModel.Select | QItemSelectionModel.Rows)
        for _ in range(3):
            self.app.processEvents()
        for widget, wanted in ((window.list_pol, None), (window.list_az, None),
                               (window.list_elev, elevations), (window.list_freq, frequencies)):
            for index in range(widget.count()):
                widget.item(index).setSelected(wanted is None or index in wanted)

    def draw_azimuth(self):
        self.window._plot_async_threshold = 10 ** 9
        self.choose(0, elevations=[0], frequencies=[3])
        self.window._plot_azimuth_rect()
        self.settle()

    def copied(self, canvas="plotting"):
        """Return the slide title of a copy made in the PPT tab, or the refusal."""
        self.window.main_tabs.setCurrentWidget(self.report)
        before = len(self.report.deck_sections())
        if self.report.add_figure_to_deck(canvas):
            return self.report.preview_plan.slides[-1].title
        self.assertEqual(len(self.report.deck_sections()), before)
        return self.report.last_error


class CopiedFigureTests(FigureCase):
    def test_refused_plot_does_not_rename_the_picture(self):
        refused = {"waterfall": dict(elevations=[]), "compare": dict(elevations=[0], frequencies=[3])}
        for mode, selection in refused.items():
            with self.subTest(mode=mode):
                self.draw_azimuth()
                picture = list(self.canvas.plot_figure.axes)
                self.choose(0, **selection)
                self.window._render_plot_mode(mode)
                self.settle()
                self.assertEqual(self.canvas.plot_figure.axes, picture)
                self.assertIn(f"{LABELS[mode]}, was not drawn", self.copied())
                self.report._fill_figure_menu()
                self.assertEqual([entry.text() for entry in self.report._figure_menu.actions()],
                                 [f"{LABELS[mode]} (not drawn)"])
                self.draw_azimuth()
                self.assertEqual(self.copied(), "RCS Report — Azimuth")

    def test_a_refused_plot_of_the_same_type(self):
        """The picture of the click before stays on the canvas, and it isn't what was asked for."""
        def offered():
            return self.report._figure_source.choices()

        self.canvas.analysis_controls._sector_boxes = BOXES
        for hold in (False, True):
            for mode, label in {"azimuth_rect": "Azimuth", **LABELS}.items():
                with self.subTest(mode=mode, hold=hold):
                    self.window._clear_plot()
                    self.window._plot_async_threshold = 10 ** 9
                    self.window.btn_hold.setChecked(False)
                    rows = (0, 1) if mode in ("delta_map", "compare") else (0,)
                    chosen = dict(elevations=None if mode == "elevation_sweep" else [0],
                                  frequencies=[3] if mode in ("azimuth_rect", "azimuth_polar", "compare",
                                                              "elevation_sweep") else None)
                    self.choose(*rows, **chosen)
                    self.window._render_plot_mode(mode)
                    self.settle()
                    self.assertEqual(offered(), (("plotting", label),))
                    self.window.btn_hold.setChecked(hold)
                    self.choose(*rows, elevations=[], frequencies=[])
                    self.window._render_plot_mode(mode)
                    self.settle()
                    # Delta Map clears the canvas if it can't draw.
                    self.assertIn("has no plot" if mode == "delta_map" else f"{label}, was not drawn", self.copied())
                    self.choose(*rows, **chosen)
                    self.window._render_plot_mode(mode)
                    self.settle()
                    self.assertEqual(offered(), (("plotting", label),))

    def test_changes_to_a_drawn_plot_do_not_make_it_an_older_one(self):
        """They restyle the plot or draw a part of it anew without another click."""
        self.window._plot_async_threshold = 10 ** 9
        self.choose(0, elevations=[0])
        self.window._plot_waterfall()
        self.settle()
        self.window.chk_colorbar.setChecked(not self.window.chk_colorbar.isChecked())
        self.window._fit_both()
        self.settle()
        self.assertEqual(self.copied(), "RCS Report — Waterfall")
        self.choose(0, elevations=[0])
        self.window._plot_cdf()
        self.canvas.analysis_controls.spin_cdf_threshold.setValue(-20.0)
        self.canvas.analysis_controls.chk_cdf_threshold.setChecked(True)
        self.settle()
        self.assertEqual(self.copied(), "RCS Report — CDF")

    def test_opening_the_ppt_tab_while_a_plot_is_prepared(self):
        prepared = set()
        self.canvas.analysis_controls._sector_boxes = BOXES
        for mode, label in LABELS.items():
            with self.subTest(mode=mode):
                self.draw_azimuth()
                self.window._plot_async_threshold = 1
                rows = (0, 1) if mode in ("delta_map", "compare") else (0,)
                self.choose(*rows, elevations=None if mode == "elevation_sweep" else [0],
                            frequencies=[3] if mode in ("azimuth_polar", "compare", "elevation_sweep") else None)
                self.window._render_plot_mode(mode)
                if self.window._ordinary_plot_pending:
                    prepared.add(mode)
                    self.assertIn(f"{label}, was not drawn", self.copied())
                    self.window._show_plot_workspace("plotting")
                    self.window._render_plot_mode(mode)
                    self.settle()
                self.assertEqual(self.copied(), f"RCS Report — {label}")
        self.assertLessEqual({"waterfall", "frequency", "cdf", "az_vs_range"}, prepared)

    def test_isar_image_is_not_renamed_by_a_refused_composite(self):
        self.choose(0, elevations=[0], tab="isar")
        self.window._plot_isar_image(composite=False)
        self.settle()
        self.assertEqual(self.copied("isar"), "RCS Report — ISAR image")
        self.choose(0, elevations=[], tab="isar")
        self.window._plot_isar_composite()
        self.settle()
        self.assertIn("ISAR composite, was not drawn", self.copied("isar"))

    def test_a_refused_isar_image_of_the_same_type(self):
        for draw, label in ((self.window._plot_isar_image, "ISAR image"),
                            (self.window._plot_isar_composite, "ISAR composite")):
            with self.subTest(label=label):
                for elevations in ([0], [], [0]):
                    self.choose(0, elevations=elevations, tab="isar")
                    draw()
                    self.settle()
                    shown = self.copied("isar")
                    if elevations:
                        self.assertEqual(shown, f"RCS Report — {label}")
                    else:
                        self.assertIn(f"{label}, was not drawn", shown)

    def test_analysis_plots_are_copied_only_while_shown(self):
        self.draw_azimuth()
        self.window._show_engineering_tool().render_plot_mode("phase")
        self.settle()
        self.assertEqual(self.canvas.last_plot_mode, "engineering_phase")
        self.assertEqual(self.copied(), "RCS Report — Engineering phase")
        self.choose(0, elevations=[])
        self.window._plot_waterfall()
        self.settle()
        self.assertIn("Waterfall, was not drawn", self.copied())

    def test_an_analysis_refused_with_hold_keeps_older_curves(self):
        """Without Hold it clears the canvas. A slope needs the frequency axis."""
        drawn = "RCS Report — Engineering phase"
        for hold, message in ((True, "Engineering phase, was not drawn"), (False, "has no plot")):
            with self.subTest(hold=hold):
                self.window.btn_hold.setChecked(False)
                self.choose(0, elevations=[0])
                panel = self.window._show_engineering_tool()
                panel.phase_view.setCurrentIndex(panel.phase_view.findData("slope"))
                for axis, wanted in (("frequency", drawn), ("azimuth", message), ("frequency", drawn)):
                    self.window._show_plot_workspace("plotting")
                    panel.axis_combo.setCurrentIndex(panel.axis_combo.findData(axis))
                    panel.render_plot_mode("phase")
                    self.settle()
                    self.assertIn(wanted, self.copied())
                    self.window.btn_hold.setChecked(hold)


class SetupTests(FigureCase):
    """Use current Plotting setup must not bring back what was left out in Plotting."""

    def setUp(self):
        super().setUp()
        self.window._plot_async_threshold = 10 ** 9
        power = 0.01 * (1.0 + np.random.default_rng(3).random((8, 8, 2, 1)))
        for name, step in (("Sector", 5.0), ("Circle", 45.0)):
            self.window._add_dataset_row(
                RcsGrid(step * np.arange(8), 5.0 * np.arange(8), [9.0, 10.0], ["VV"], rcs_power=power,
                        units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}),
                name, "", file_name=f"{name}.grim")
        self.settle()

    def transfer(self, mode, left_out, row=2):
        """Draw a sweep without these rows and take it over. Return what both show, or the refusal."""
        window = self.window
        swept, fixed = window.list_az, window.list_elev
        if mode == "elevation_sweep":
            swept, fixed = fixed, swept
        self.choose(row, frequencies=[1])
        for widget, wanted in ((swept, set(range(8)) - set(left_out)), (fixed, {3})):
            for index in range(widget.count()):
                widget.item(index).setSelected(index in wanted)
        window._render_plot_mode(mode)
        self.settle()
        line = self.canvas.plot_ax.lines[0]
        x = np.asarray(line.get_xdata(), dtype=float)[np.isfinite(line.get_ydata())]
        drawn = np.round(np.rad2deg(x) if mode == "azimuth_polar" else x, 6).tolist()
        self.assertEqual(drawn, [{2: 5.0, 3: 45.0}[row] * index for index in range(8) if index not in left_out])
        window.main_tabs.setCurrentWidget(self.report)
        self.report._show_error("")
        self.report._use_current_plot_setup()
        if self.report.last_error:
            return self.report.last_error
        self.assertTrue(self.report.build_preview(), self.report.last_error)
        plot = self.report.preview_plan.slides[0].plots[0].plot
        low, high = (0.0, 360.0) if mode == "azimuth_polar" else plot.x_limits
        return drawn, [x for x in plot.series[0].x if low <= x <= high]

    def test_a_sweep_with_a_hole_is_refused(self):
        for mode, axis in (("azimuth_rect", "Azimuth"), ("elevation_sweep", "Elevation")):
            for left_out in ([4], [1, 2], [1, 3, 5]):
                with self.subTest(mode=mode, left_out=left_out):
                    self.assertRegex(self.transfer(mode, left_out),
                                     f"^{axis} reports draw every {axis.lower()} between .*Add Plotting figure")

    def test_a_polar_plot_needs_every_azimuth_of_the_file(self):
        """The slide shows the whole circle, so a plain sector would bring back the rest, too."""
        for row in (2, 3):
            for left_out in ([4], [0, 1, 7], [7], list(range(1, 8))):
                with self.subTest(row=row, left_out=left_out):
                    self.assertRegex(self.transfer("azimuth_polar", left_out, row),
                                     "^Polar reports draw every azimuth, so .*Add Plotting figure")

    def add_sweeps(self, frequencies=(10.0,), **axes):
        """Add a dataset for each azimuth axis. It gets the next free row."""
        for name, axis in axes.items():
            power = np.repeat(0.01 * (1.0 + np.mod(axis, 360.0))[:, None, None, None], len(frequencies), axis=2)
            self.window._add_dataset_row(
                RcsGrid(axis, [0.0], frequencies, ["VV"], rcs_power=power,
                        units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}),
                name, "", file_name=f"{name}.grim")
        self.settle()

    def test_files_whose_azimuths_are_counted_in_different_ways(self):
        """Plotting numbers them like the active dataset, which isn't always the first one."""
        window = self.window
        self.add_sweeps(Open=np.arange(0.0, 360.0, 10.0), Closed=np.arange(-180.0, 181.0, 10.0),
                        Nose=np.arange(-30.0, 31.0, 10.0), Tail=np.arange(150.0, 211.0, 10.0))
        self.assertEqual(window.table.rowCount(), 8)

        def drawn(x, y):
            return [None if np.isnan(level) else (round(float(angle), 6), round(float(level), 4)) for angle, level in zip(x, y)]

        for rows in ((4, 5), (4, 6), (5, 7), (4, 5, 6, 7)):
            for active in rows[:2]:
                with self.subTest(rows=rows, active=active):
                    window.table.setCurrentCell(active, 0)
                    self.choose(*rows)
                    window.list_az.selectAll()
                    window._render_plot_mode("azimuth_rect")
                    self.settle()
                    plotting = {line._grim_dataset_key: drawn(line.get_xdata(), line.get_ydata())
                                for line in self.canvas.plot_ax.lines}
                    window.main_tabs.setCurrentWidget(self.report)
                    self.report._show_error("")
                    self.report._use_current_plot_setup()
                    self.assertTrue(self.report.build_preview(), self.report.last_error)
                    self.assertEqual(self.report.selected_dataset_ids()[0], window.last_python_plot_spec[1][rows.index(active)].dataset_id)
                    plot = self.report.preview_plan.slides[0].plots[0].plot
                    low, high = plot.x_limits
                    slide = {key: [sample for sample in drawn(series.x, series.y) if sample is None or low <= sample[0] <= high]
                             for key, series in zip(self.report.selected_dataset_ids(), plot.series)}
                    if active in (4, 5):        # A sector on top shows only a part of the others.
                        self.assertEqual(slide, plotting)
                        self.assertGreaterEqual(min(len(samples) for samples in slide.values()), 7)
                    self.assertEqual({key: [s for s in samples if s] for key, samples in slide.items()},
                                     {key: [s for s in samples if s] for key, samples in plotting.items()})

    def test_a_polar_plot_of_a_sector_beside_a_whole_circle(self):
        """Plotting shows the circle only where the first file has azimuths, the slide would show all of it."""
        window = self.window
        self.add_sweeps(Open=np.arange(0.0, 360.0, 10.0), Closed=np.arange(-180.0, 181.0, 10.0),
                        Part=np.arange(40.0, 121.0, 10.0))
        for rows, refusal in (((4, 5), ""), ((5, 4), ""), ((6,), ""), ((4, 6), ""), ((6, 4), "'Open'"), ((6, 5), "'Closed'")):
            with self.subTest(rows=rows):
                self.choose(*rows)
                window.list_az.selectAll()
                window._render_plot_mode("azimuth_polar")
                self.settle()
                window.main_tabs.setCurrentWidget(self.report)
                self.report._show_error("")
                self.report._use_current_plot_setup()
                self.assertEqual(bool(refusal), bool(self.report.last_error), self.report.last_error)
                if refusal:
                    self.assertRegex(self.report.last_error, f"^Polar reports .* in {refusal}.*with Add Plotting figure")

    def test_whole_sweeps_and_sectors_go_over(self):
        for mode, left_out, row in (("azimuth_rect", [], 2), ("azimuth_rect", [0, 1, 7], 2),
                                    ("azimuth_polar", [], 2), ("azimuth_polar", [], 3),
                                    ("elevation_sweep", [], 2), ("elevation_sweep", [0, 6, 7], 2)):
            with self.subTest(mode=mode, left_out=left_out, row=row):
                drawn, shown = self.transfer(mode, left_out, row)
                self.assertEqual(shown, drawn)

    def shown(self, mode, *rows, chosen, zoom=None):
        """Draw these rows of the swept axis. Return what Plotting and the slide show, and the slide's range."""
        window = self.window
        self.choose(*rows, elevations=[1], frequencies=[1])
        for widget, wanted in ((window.list_az, chosen if mode == "azimuth_rect" else [3]),
                               (window.list_elev, [3] if mode == "azimuth_rect" else chosen)):
            for index in range(widget.count()):
                widget.item(index).setSelected(index in wanted)
        window._render_plot_mode(mode)
        window._fit_x()
        if zoom:
            self.canvas.plot_ax.set_xlim(*zoom)
        self.settle()
        low, high = self.canvas.plot_ax.get_xlim()
        drawn = [[x for x in line.get_xdata() if low <= x <= high] for line in self.canvas.plot_ax.lines]
        window.main_tabs.setCurrentWidget(self.report)
        self.report._show_error("")
        self.report._use_current_plot_setup()
        if self.report.last_error:
            return self.report.last_error
        self.assertTrue(self.report.build_preview(), self.report.last_error)
        plot = self.report.preview_plan.slides[0].plots[0].plot
        self.assertEqual([[x for x in series.x if plot.x_limits[0] <= x <= plot.x_limits[1]]
                          for series in plot.series], drawn)
        return plot.x_limits, (low, high)

    def test_a_sector_does_not_reach_into_the_margin(self):
        """With fine steps the margin of the plot holds samples that weren't selected."""
        axis = np.arange(0.0, 90.0, 1.0)
        for name, start, stop in (("Fine", 0, 90), ("Part", 20, 61)):
            sweep = axis[start:stop]
            power = 0.01 * (1.0 + np.random.default_rng(4).random((sweep.size, sweep.size, 2, 1)))
            self.window._add_dataset_row(
                RcsGrid(sweep, sweep, [9.0, 10.0], ["VV"], rcs_power=power,
                        units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}),
                name, "", file_name=f"{name}.grim")
        self.settle()
        for mode in ("azimuth_rect", "elevation_sweep"):
            with self.subTest(mode=mode):
                self.assertEqual(self.shown(mode, 4, chosen=range(20, 61))[0], (20.0, 60.0))
                # Where the file ends, there is nothing to hide, and the margin stays.
                report, plotting = self.shown(mode, 4, chosen=range(61))
                self.assertEqual(report, (plotting[0], 60.0))
                report, plotting = self.shown(mode, 4, chosen=range(90))
                np.testing.assert_allclose(report, plotting, atol=1e-6)
                self.assertLess(report[0], 0.0)
                # A zoom inside the sector stays, one beyond it ends at the sector.
                self.assertEqual(self.shown(mode, 4, chosen=range(20, 61), zoom=(30.5, 41.0))[0], (30.5, 41.0))
                self.assertEqual(self.shown(mode, 4, chosen=range(20, 61), zoom=(10.0, 41.0))[0], (20.0, 41.0))
                # All of the first file is selected, but the second one has more.
                self.assertEqual(self.shown(mode, 5, 4, chosen=range(41))[0], (20.0, 60.0))
                for chosen, zoom in (([30], None), (range(20, 61), (70.0, 80.0))):
                    self.assertIn("at least two of the selected", self.shown(mode, 4, chosen=chosen, zoom=zoom))

    def test_a_frequency_sweep_shows_what_plotting_shows(self):
        """One file has frequencies between those of the other."""
        window = self.window
        for name, axis in (("Fine", [8.0, 8.5, 9.0, 9.5, 10.0]), ("Coarse", [8.0, 9.0, 10.0]), ("Wide", [7.0, 8.0, 10.0, 11.0])):
            window._add_dataset_row(
                RcsGrid([0.0], [0.0], axis, ["VV"], rcs_power=0.01 * np.asarray(axis)[None, None, :, None],
                        units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}),
                name, "", file_name=f"{name}.grim")
        self.settle()
        fine, coarse, wide = 4, 5, 6
        for rows, active, chosen, refused in (
                ((fine, coarse), fine, [8.0, 9.0, 10.0], True),
                ((fine, coarse), fine, [8.0, 8.5, 9.0, 9.5, 10.0], False),
                ((fine, coarse), fine, [8.5, 9.0, 9.5], False),
                ((fine, coarse), fine, [8.0, 8.5, 9.5, 10.0], True),
                ((fine, coarse), coarse, [8.0, 9.0, 10.0], False),
                ((fine, coarse), coarse, [8.0, 10.0], True),
                ((fine,), fine, [8.0, 9.0, 10.0], True),
                ((fine, wide), fine, [8.0, 8.5, 9.0, 9.5, 10.0], False),
                ((fine, wide), wide, [7.0, 8.0, 10.0, 11.0], False)):
            with self.subTest(rows=rows, active=active, chosen=chosen):
                window.table.setCurrentCell(active, 0)
                self.choose(*rows, frequencies=())
                for index in range(window.list_freq.count()):
                    item = window.list_freq.item(index)
                    item.setSelected(float(item.text()) in chosen)
                window._render_plot_mode("frequency")
                self.settle()
                plotting = {line._grim_dataset_key: line.get_xdata()[np.isfinite(line.get_ydata())].tolist()
                            for line in self.canvas.plot_ax.lines}
                self.assertEqual(plotting[window.last_python_plot_spec[1][rows.index(active)].dataset_id], chosen)
                window.main_tabs.setCurrentWidget(self.report)
                self.report._show_error("")
                self.report._use_current_plot_setup()
                if refused:
                    self.assertRegex(self.report.last_error, "^Frequency reports draw every frequency between .*Add Plotting figure")
                    continue
                self.assertTrue(self.report.build_preview(), self.report.last_error)
                plot = self.report.preview_plan.slides[0].plots[0].plot
                low, high = plot.x_limits
                self.assertEqual({key: [x for x in series.x if low <= x <= high] for key, series in
                                  zip(self.report.selected_dataset_ids(), plot.series)}, plotting)

    def test_a_cut_at_either_number_of_the_seam(self):
        """Plotting draws -180 of an active file from -180 to 180, also beside a file that has only 180."""
        window = self.window
        self.add_sweeps((9.0, 10.0), Closed=np.arange(-180.0, 181.0, 10.0), Other=np.arange(0.0, 361.0, 10.0),
                        Open=np.arange(0.0, 360.0, 10.0))
        for active, others in ((4, (5, 6)), (5, (4, 6))):
            for other in others:
                for cut in (0, 36):
                    with self.subTest(active=active, other=other, cut=cut):
                        window.table.setCurrentCell(active, 0)
                        self.choose(active, other)
                        for index in range(window.list_az.count()):
                            window.list_az.item(index).setSelected(index == cut)
                        window._render_plot_mode("frequency")
                        self.settle()
                        plotting = {line._grim_dataset_key: line.get_ydata() for line in self.canvas.plot_ax.lines}
                        self.assertEqual(len(plotting), 2)
                        window.main_tabs.setCurrentWidget(self.report)
                        self.report._show_error("")
                        self.report._use_current_plot_setup()
                        self.assertTrue(self.report.build_preview(), self.report.last_error)
                        plot = self.report.preview_plan.slides[0].plots[0].plot
                        for key, series in zip(self.report.selected_dataset_ids(), plot.series):
                            np.testing.assert_allclose(series.y, plotting[key], atol=1e-6)

    def test_a_frequency_sweep_of_files_written_in_two_ways(self):
        """In Hz the two axes differ in the last digit at 17.2 and 17.7 GHz."""
        steps, window = np.arange(101), self.window
        for name, axis in (("One", np.linspace(8, 18, 101) * 1e9), ("Two", 8e9 + steps * 1e8)):
            window._add_dataset_row(
                RcsGrid([0.0, 5.0], [0.0], axis, ["VV"], rcs_power=np.full((2, 1, 101, 1), 0.01),
                        units={"azimuth": "deg", "elevation": "deg", "frequency": "Hz"}),
                name, "", file_name=f"{name}.grim")
        self.settle()
        for left_out, refusal in ((None, ""), (92, "Select them too")):
            self.choose(4, 5, frequencies=set(steps) - {left_out})
            window.list_az.item(0).setSelected(False)
            window._render_plot_mode("frequency")
            self.settle()
            window.main_tabs.setCurrentWidget(self.report)
            self.report._show_error("")
            self.report._use_current_plot_setup()
            self.assertIn(refusal, self.report.last_error)
            self.assertEqual(bool(refusal), bool(self.report.last_error), self.report.last_error)
            self.assertEqual(len(self.report.selected_dataset_ids()), 2)


class FigureDatasetTests(FigureCase):
    """A figure in the deck is marked once a dataset it shows changes, and only then."""

    def setUp(self):
        super().setUp()
        self.window._add_dataset_row(dataset(2), "D2", "", file_name="D2.grim")
        self.window._plot_async_threshold = 10 ** 9
        self.prepared = set()     # What was drawn after it was prepared in the background.

    def hold(self, on):
        self.window.btn_hold.setChecked(on)

    def replace(self, row, grid):
        """Put other data under the name of a row, and return the old."""
        item = self.window.table.item(row, 0)
        old = item.data(Qt.UserRole)
        item.setData(Qt.UserRole, grid)
        return old

    def is_marked(self):
        deck = self.report.deck_list
        marked = "(data changed since drawn)" in deck.item(deck.count() - 1).text()
        section = self.report.deck_sections()[-1]
        self.assertEqual(marked, any(section.label in warning and "Draw it again" in warning
                                     for warning in self.report._deck_warnings()))
        return marked

    def shown(self, canvas="plotting"):
        """Add the canvas to the deck, and return the rows whose new data or new name mark it."""
        self.copied(canvas)
        self.assertFalse(self.is_marked())
        found = {"data": [], "name": []}
        for row in range(self.window.table.rowCount()):
            old = self.replace(row, dataset(9))
            if self.is_marked():
                found["data"].append(row)
            self.replace(row, old)
            item = self.window.table.item(row, 0)
            name = item.text()
            item.setText("Renamed")
            if self.is_marked():
                found["name"].append(row)
            item.setText(name)
            self.assertFalse(self.is_marked())
        self.assertEqual(found["data"], found["name"])
        self.empty_deck()
        return found["data"]

    def empty_deck(self):
        self.report.deck_list.selectAll()
        self.report.remove_selected_sections()

    def marked_when_added(self, canvas="plotting"):
        self.copied(canvas)
        marked = self.is_marked()
        self.empty_deck()
        return marked

    def draw(self, mode, *rows):
        self.choose(*rows, elevations=None if mode == "elevation_sweep" else [0],
                    frequencies=[3] if mode in ("azimuth_rect", "azimuth_polar", "compare", "elevation_sweep")
                    else None)
        self.window._render_plot_mode(mode)
        if self.window._ordinary_plot_pending:
            self.prepared.add(mode)
        self.settle()

    def test_every_plot_type_with_two_datasets(self):
        self.canvas.analysis_controls._sector_boxes = BOXES
        for threshold in (10 ** 9, 1):
            for mode in ("azimuth_rect", *LABELS):
                with self.subTest(mode=mode, threshold=threshold):
                    self.window._clear_plot()
                    self.window._plot_async_threshold = threshold
                    self.draw(mode, 0, 2)
                    self.assertEqual(self.shown(), [0, 2])
                    if threshold > 1 and mode in ("azimuth_rect", "azimuth_polar", "waterfall"):
                        self.draw(mode, 1)
                        self.assertEqual(self.shown(), [1])
            background = {"waterfall", "frequency", "cdf", "az_vs_range"}
            self.assertEqual(self.prepared & background, background if threshold == 1 else set())

    def test_hold_and_curves_taken_off_the_canvas(self):
        for band in (False, True):
            with self.subTest(band=band):
                self.window._clear_plot()
                self.hold(False)
                self.window.btn_pbp.setChecked(band)
                self.draw("frequency", 0)
                self.hold(True)
                self.draw("frequency", 2)
                self.assertEqual(self.shown(), [0, 2])
                self.window._show_plot_workspace("plotting")
                key = self.canvas.plot_ax.collections[0]._grim_dataset_key if band else \
                    self.window._dataset_plot_key(self.window.table.item(0, 0).data(Qt.UserRole))
                self.assertTrue(self.window._remove_plot_dataset(key))
                self.assertEqual(self.shown(), [2])

    def test_hold_draws_new_data_in_place_of_the_old(self):
        self.draw("azimuth_rect", 0)
        self.hold(True)
        self.draw("azimuth_rect", 1)
        self.replace(0, dataset(5))
        self.assertTrue(self.marked_when_added())
        self.draw("azimuth_rect", 0)
        self.assertEqual(self.shown(), [0, 1])

    def test_data_changed_before_the_figure_is_added(self):
        """The section is marked at once, and no longer after the plot is drawn again."""
        def replaced(): self.replace(0, dataset(5))
        def renamed(): self.window.table.item(0, 0).setText("Other")
        def removed():
            self.choose(0)
            self.window._delete_selected_datasets()
        self.window.btn_auto_plot.setChecked(False)
        for change in (replaced, renamed, removed):
            with self.subTest(change=change.__name__):
                self.draw("azimuth_rect", 0)
                change()
                self.assertTrue(self.marked_when_added())
                self.draw("azimuth_rect", 0)
                self.assertFalse(self.marked_when_added())
        self.window.table.item(0, 0).setText(" ")
        self.draw("azimuth_rect", 0)
        self.assertFalse(self.marked_when_added())

    def test_renamed_while_the_plot_is_prepared(self):
        """The picture shows the name of the click, so a new name leaves it behind, as after drawing."""
        self.window._plot_async_threshold = 1
        self.window.btn_auto_plot.setChecked(False)
        item, prepared = self.window.table.item(0, 0), set()
        for number, mode in enumerate(("waterfall", "frequency", "cdf", "az_vs_range", "range_freq", "isar")):
            with self.subTest(mode=mode):
                canvas = "isar" if mode == "isar" else "plotting"
                self.choose(0, 1, elevations=[0], tab=canvas)
                if canvas == "isar":
                    self.window._plot_isar_image(composite=False)
                    prepared |= {mode} if self.window._isar_busy else set()
                else:
                    self.window._render_plot_mode(mode)
                    prepared |= {mode} if self.window._ordinary_plot_pending else set()
                before = item.text()
                item.setText(f"Name {number}")
                self.settle()
                self.assertTrue(self.marked_when_added(canvas))
                names = {name for _row, name, _data in self.report._figure_source.datasets(canvas)}
                self.assertEqual(names, {before, "D1"})
                if canvas == "plotting":
                    self.draw(mode, 0, 1)
                    names = {name for _row, name, _data in self.report._figure_source.datasets(canvas)}
                    self.assertEqual(names, {item.text(), "D1"})
        self.assertLessEqual({"waterfall", "frequency", "cdf", "az_vs_range", "isar"}, prepared)

    def test_renamed_while_an_analysis_is_prepared(self):
        panel = self.window._show_engineering_tool()
        panel._analysis_async_threshold = 0
        self.window.btn_auto_plot.setChecked(False)
        item = self.window.table.item(0, 0)
        for view in ("phase", "iq", "residual"):
            with self.subTest(view=view):
                item.setText("Before")
                self.choose(0, 1, elevations=[0], frequencies=[3])
                panel.phase_view.setCurrentIndex(panel.phase_view.findData(view))
                panel.render_plot_mode("phase")
                self.assertTrue(panel._analysis_runner.busy)
                item.setText("After")
                deadline = time.monotonic() + 20.0
                while panel._analysis_runner.busy and time.monotonic() < deadline:
                    self.app.processEvents()
                self.settle()
                self.assertTrue(self.marked_when_added())
                item.setText("Before")
                self.assertFalse(self.marked_when_added())

    def test_datasets_that_were_left_out_do_not_count(self):
        self.window._add_dataset_row(dataset(3, start=2.0), "Other band", "", file_name="other.grim")
        for mode in ("azimuth_rect", "waterfall"):
            with self.subTest(mode=mode):
                self.choose(0, 3, elevations=[0], frequencies=[3] if mode == "azimuth_rect" else None)
                self.window._render_plot_mode(mode)
                self.settle()
                self.assertEqual(self.shown(), [0])

    def test_isar_images(self):
        for composite in (False, True):
            for rows in ((0,), (0, 2)):
                with self.subTest(composite=composite, rows=rows):
                    self.choose(*rows, elevations=[0], tab="isar")
                    if composite:
                        self.window._plot_isar_composite()
                    else:
                        self.window._plot_isar_image(composite=False)
                    self.settle()
                    self.assertEqual(self.shown("isar"), list(rows))

    def test_phase_polarization_and_measure_views(self):
        for row in (0, 2):
            self.replace(row, dataset(row, ("HH", "HV", "VH", "VV")))
        self.choose(0, 2, elevations=[0], frequencies=[3])
        panel = self.window._show_engineering_tool()
        both = {"residual", "iq_compare", "iq_difference", "iq_repeat"}
        views = [("phase", panel.phase_view, panel.phase_view.itemData(index)) for index in range(panel.phase_view.count())]
        views += [("polarization", panel.pol_view, panel.pol_view.itemData(index)) for index in range(panel.pol_view.count())]
        for tab, combo, view in views:
            with self.subTest(tab=tab, view=view):
                self.window._show_plot_workspace("plotting")
                combo.setCurrentIndex(combo.findData(view))
                panel.axis_combo.setCurrentIndex(panel.axis_combo.findData("frequency"))
                panel.render_plot_mode(tab)
                self.settle()
                self.assertEqual(self.shown(), [0, 2] if view in both else [0])
        self.window._show_plot_workspace("plotting")
        panel.render_plot_mode("measure")
        self.settle()
        self.assertEqual(self.shown(), [0])

    def test_phase_views_with_hold(self):
        for view in ("phase", "iq"):
            with self.subTest(view=view):
                self.hold(False)
                self.choose(0, elevations=[0], frequencies=[3])
                panel = self.window._show_engineering_tool()
                panel.phase_view.setCurrentIndex(panel.phase_view.findData(view))
                panel.render_plot_mode("phase")
                self.hold(True)
                self.choose(2, elevations=[0], frequencies=[3])
                panel.render_plot_mode("phase")
                self.settle()
                self.assertEqual(self.shown(), [0, 2])


if __name__ == "__main__":
    unittest.main()
