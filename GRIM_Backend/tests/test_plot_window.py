"""Check in the real window that the plot, its labels, and the selection agree."""
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import warnings

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from matplotlib import get_data_path, rc_context, rcParamsDefault
from matplotlib.backend_bases import KeyEvent, MouseEvent
from matplotlib.colors import to_hex
from matplotlib.figure import Figure
from matplotlib.image import imread
from matplotlib.lines import Line2D
from matplotlib.mathtext import MathTextParser
from matplotlib.text import Text
from matplotlib.transforms import Bbox
import numpy as np
from PySide6.QtCore import QItemSelectionModel, QSettings, Qt
from PySide6.QtGui import QColor, QFontDatabase, QFontMetrics
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QStyle, QStyleOptionToolButton, QWidget

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.execution.plot_jobs import PlotJobRunner
from GRIM_Backend.isar.source_frame import GHOST_FRAME
from GRIM_Backend.plotting.analysis_preparation import nearest_sample
from GRIM_Backend.plotting.image_analysis import compare_records, records_from_figure
from GRIM_Backend.plotting.low_plots import _times_too_long, panel_title
from GRIM_Backend.plotting.modes import isar_mode
from GRIM_Backend.plotting.sweep_analysis import sector_text
from GRIM_Backend.reports.figure_capture import PlotFigureSource
from GRIM_Backend.reports.report import PlotSeries, PlotSpec, render_plot_png
from GRIM_Backend.scripting.plotting import plot_datasets
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.ui.dataset_dialogs import TimeGateDialog
from GRIM_Backend.ui.image_comparison import open_image_comparison
from GRIM_Backend.ui.iq_analysis import shared_and_own
from GRIM_Backend.ui.palette import APPLICATION_PALETTES
from GRIM_Backend.ui.sector_statistics_dialog import SectorStatisticsDialog
from GRIM_Backend.ui.sweep_export import SweepExporter

HH_GHZ = (2.0, 3.0, 4.0, 5.0, 6.0)
VV_GHZ = (8.0, 9.0, 10.0, 11.0, 12.0)


def dual_band_dataset():
    """HH and VV cover different bands. Each level in dB equals its frequency in GHz."""
    azimuth, frequency = np.arange(-10.0, 11.0), np.array(HH_GHZ + VV_GHZ)
    field = np.full((len(azimuth), 1, len(frequency), 2), np.nan + 0j)
    level = np.sqrt(10.0 ** (frequency / 10.0))
    field[:, 0, :5, 0], field[:, 0, 5:, 1] = level[:5], level[5:]
    return RcsGrid(azimuth, [0.0], frequency, ["HH", "VV"], rcs=field,
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})


def flat_dataset(level_db, azimuths=np.arange(-10.0, 11.0)):
    return RcsGrid(azimuths, [0.0], [8.0, 9.0], ["HH"],
                   rcs=np.full((len(azimuths), 1, 2, 1), 10.0 ** (level_db / 20.0), complex),
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})


class WindowTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        letters = QFontMetrics(cls.app.font())
        if letters.horizontalAdvance("i") == letters.horizontalAdvance("W"):
            # Windows gives Qt no fonts without a screen. Each letter is a wide box then, and the window wider.
            QFontDatabase.addApplicationFont(str(Path(get_data_path(), "fonts", "ttf", "DejaVuSans.ttf")))

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.window = GrimCutWindow(settings=QSettings(str(self.folder / "grim.ini"), QSettings.IniFormat))
        self.addCleanup(self.window.deleteLater)
        self.addCleanup(self.window._dispose_native_plot_snapshots)
        self.window.resize(1400, 900)
        self.window.show()
        self.settle()

    def wait(self, condition, seconds=20.0):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.app.processEvents()
            if condition():
                return True
            time.sleep(0.005)
        return False

    def settle(self):
        window = self.window

        def idle():
            timer = getattr(window, "_autoplot_timer", None)
            return not (timer is not None and timer.isActive()
                        or getattr(window, "_ordinary_plot_pending", False)
                        or getattr(window, "_isar_busy", False)
                        or window.inline_analysis is not None and window.inline_analysis._analysis_runner.busy
                        or window._background_job_active())
        for _ in range(3):
            self.app.processEvents()
        self.assertTrue(self.wait(idle), "the window did not become idle")
        for _ in range(3):
            self.app.processEvents()

    def add(self, dataset, name):
        self.window._add_dataset_row(dataset, name, "", file_name=f"{name}.grim")

    def select(self, *rows):
        table = self.window.table
        table.clearSelection()
        for row in rows:
            table.selectionModel().select(table.model().index(row, 0),
                                          QItemSelectionModel.Select | QItemSelectionModel.Rows)
        self.settle()

    def click(self, control):
        self.window._plot_controls_by_tab["plotting"][control].click()
        self.settle()

    def use_normal_letters(self):
        """Letters as Matplotlib comes, whatever this computer sets: 100 dots per inch, more on a scaled screen."""
        font = rc_context({key: rcParamsDefault[key] for key in ("font.family", "font.sans-serif", "text.hinting")})
        font.__enter__()
        self.addCleanup(font.__exit__, None, None, None)
        self.window.plot_figure.set_dpi(100 * self.window.plot_canvas.device_pixel_ratio)

    def assertLabelsFit(self):
        self.window.plot_canvas.draw()
        renderer, whole = self.window.plot_canvas.get_renderer(), self.window.plot_figure.bbox
        labels = [label for ax in self.window.plot_figure.axes
                  for label in (ax.xaxis.label, ax.yaxis.label, ax.title) if label.get_text()]
        if self.window.plot_figure._suptitle is not None:
            labels.append(self.window.plot_figure._suptitle)
        self.assertGreaterEqual(len(labels), 2)
        for label in labels:
            box = label.get_window_extent(renderer)
            self.assertGreaterEqual(min(box.x0, box.y0, whole.x1 - box.x1, whole.y1 - box.y1), 0)

    def set_auto_plot(self, enabled):
        if self.window.btn_auto_plot.isChecked() != enabled:
            self.click("auto_plot")

    def levels(self):
        """Mean plotted level of each dataset curve."""
        return [round(float(np.nanmean(line.get_ydata())), 6) for line in self.window.plot_ax.lines
                if getattr(line, "_grim_dataset_key", None) is not None]


class AxisNumbers(WindowTestCase):
    """Without a tick step an axis chooses its own numbers, also after it had a step."""

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        azimuth, frequency = np.arange(-20.0, 21.0), np.linspace(8.0, 12.0, 21)
        turn = 40.0 * np.radians(azimuth)[:, None, None, None] * frequency[:, None]
        for name, part in (("a", 0.5), ("b", 0.8)):
            self.add(RcsGrid(azimuth, [-1.0, 0.0, 1.0], frequency, ["HH"],
                             rcs=np.repeat(np.exp(1j * turn) + part, 3, axis=1),
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        self.window.analysis_controls._sector_boxes = [
            {"name": name, "azimuth_band": band, "frequency_band": (8.0e9, 12.0e9)}
            for name, band in (("left", (-20.0, 0.0)), ("right", (0.0, 20.0)))]

    def numbers(self):
        window = self.window
        self.settle()
        window.plot_canvas.draw()
        return [[label.get_text() for label in axis.get_ticklabels()]
                for ax in window.plot_axes or [window.plot_ax] for axis in (ax.xaxis, ax.yaxis)]

    def test_every_plot(self):
        window = self.window
        for name, rows, elevations in (
                ("azimuth_rect", 2, 1), ("azimuth_polar", 2, 1), ("frequency", 2, 1), ("elevation_sweep", 2, 3),
                ("cdf", 2, 1), ("sector_stats", 2, 1), ("range_freq", 1, 1), ("compare", 2, 1), ("delta_map", 2, 1),
                ("waterfall", 1, 1), ("az_vs_range", 1, 1), ("isar_image", 1, 1), ("isar_composite", 1, 1)):
            with self.subTest(name):
                self.select(*range(rows))
                window.list_pol.selectAll()
                for listing, wanted in (
                        (window.list_az, 20 if name in ("frequency", "elevation_sweep") else None),
                        (window.list_freq, 10 if name in ("azimuth_rect", "azimuth_polar", "elevation_sweep",
                                                          "compare") else None),
                        (window.list_elev, None if elevations == 3 else 0)):
                    listing.selectAll()
                    if wanted is not None:
                        listing.clearSelection()
                        listing.item(wanted).setSelected(True)
                getattr(window, f"_plot_{name}")()
                self.settle()
                self.assertEqual(window.last_plot_mode, name)
                window._fit_both()
                own = self.numbers()

                def enter_steps():
                    for axis in "xy":
                        low, high, step = (getattr(window, f"spin_plot_{axis}{end}") for end in ("min", "max", "step"))
                        step.setValue((high.value() - low.value()) / 7.3)
                    self.assertNotEqual(self.numbers(), own)

                enter_steps()
                window.spin_plot_xstep.setValue(0.0)
                window.spin_plot_ystep.setValue(0.0)
                self.assertEqual(self.numbers(), own)
                enter_steps()
                window._fit_both()
                if name == "azimuth_polar":  # Fit leaves the angles alone, so their step stays in its box.
                    self.assertGreater(window.spin_plot_xstep.value(), 0.0)
                    window.spin_plot_xstep.setValue(0.0)
                self.assertEqual((window.spin_plot_xstep.value(), window.spin_plot_ystep.value()), (0.0, 0.0))
                self.assertEqual(self.numbers(), own)
                enter_steps()
                window._fit_x()
                window._fit_y()
                window.spin_plot_xstep.setValue(0.0)
                self.assertEqual(self.numbers(), own)

    def test_color_bars(self):
        window = self.window
        self.select(0)
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        window.list_elev.item(2).setSelected(False)

        def numbers():
            self.settle()
            window.plot_canvas.draw()
            return [[label.get_text() for label in bar.ax.get_yticklabels()] for bar in window.plot_colorbars]

        for shared in (True, False):
            window.chk_colorbar_shared.setChecked(shared)
            for name in ("waterfall", "az_vs_range", "range_freq", "isar_image", "isar_composite"):
                with self.subTest(name, shared=shared):
                    plot = getattr(window, f"_plot_{name}")
                    plot()
                    self.settle()
                    self.assertEqual(window.last_plot_mode, name)
                    low, high = window.plot_colorbars[0].mappable.get_clim()
                    stepped = []
                    for count in (7.3, 5.9):
                        window.spin_plot_zstep.setValue((high - low) / count)
                        stepped.append(numbers())
                    window.spin_plot_zstep.setValue(0.0)
                    own = numbers()
                    self.assertNotIn(own, stepped)
                    # Long numbers make a bar a little shorter, so compare with the plot drawn anew.
                    plot()
                    self.assertEqual(own, numbers())
                    self.assertEqual(len(own), 1 if shared or name == "range_freq" else 2)


class LowWindow(WindowTestCase):
    """What a maximized window has on a 1920 x 1080 screen at 150 percent."""

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        self.use_normal_letters()
        self.window.resize(1280, 673)
        azimuth, frequency = np.arange(-20.0, 21.0), np.linspace(8.0, 12.0, 21)
        for name, seed in (("a", 1), ("b", 2)):
            self.add(RcsGrid(azimuth, [0.0], frequency, ["HH"],
                             rcs=np.random.default_rng(seed).normal(size=(41, 1, 21, 1)) + 0.1j,
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        self.window.analysis_controls._sector_boxes = [
            {"name": "left", "azimuth_band": (-20.0, 0.0), "frequency_band": (8.0e9, 12.0e9)}]

    def plot(self, name, rows):
        window = self.window
        self.select(*range(rows))
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        if name in ("azimuth_rect", "azimuth_polar", "elevation_sweep", "cdf", "compare"):
            window.list_freq.select_rows([0], clear=True)
        getattr(window, f"_plot_{name}")()
        self.settle()
        self.assertEqual(window.last_plot_mode, name)

    def numbers_apart(self, axes):
        labels = [text.get_window_extent() for text in axes.get_yticklabels() if text.get_text()]
        inside = sorted((box.y0, box.y1) for box in labels
                        if axes.bbox.y0 - 1 <= (box.y0 + box.y1) / 2 <= axes.bbox.y1 + 1)
        return all(above[0] >= below[1] for below, above in zip(inside, inside[1:]))

    def assertWhole(self):
        """No control lies over the plot, all of it can be reached, and its labels are readable."""
        window, canvas = self.window, self.window.plot_canvas
        frame, scroll = canvas.parentWidget(), window._plot_views[window._active_plot_tab]
        self.assertTrue(self.wait(
            lambda: frame.height() == max(scroll.viewport().height(), frame.heightForWidth(frame.width())), 5.0))
        self.assertEqual((window.width(), window.height()), (1280, 673))
        self.assertGreaterEqual(canvas.height(), 200)
        controls = [widget for widget in frame.findChildren(QWidget, options=Qt.FindDirectChildrenOnly)
                    if widget is not canvas and widget.isVisible() and not widget.isWindow()]
        self.assertIn(window.hover_readout, controls)
        self.assertEqual([widget for widget in controls if widget.geometry().intersects(canvas.geometry())
                          or not frame.rect().contains(widget.geometry())], [])
        self.assertLabelsFit()
        figure = window.plot_figure
        labels = [axes.yaxis.label.get_window_extent() for axes in figure.axes if axes.get_ylabel()]
        self.assertFalse(any(one.overlaps(other) for number, one in enumerate(labels) for other in labels[:number]))
        self.assertTrue(all(self.numbers_apart(axes) for axes in figure.axes if axes.name != "polar"))

    def test_the_arrow_of_sector_stats_stands_apart(self):
        button = self.window.btn_sector_stats
        for name in APPLICATION_PALETTES:
            self.window._apply_application_palette(name, persist=False)
            self.settle()
            option = QStyleOptionToolButton()
            button.initStyleOption(option)
            arrow = button.style().subControlRect(QStyle.CC_ToolButton, option, QStyle.SC_ToolButtonMenu, button)
            picture = button.grab().toImage()
            ratio = picture.devicePixelRatio()
            before = {picture.pixel(int(x * ratio), int(y * ratio)) for x in range(arrow.left() - 4, arrow.left())
                      for y in range(6, button.height() - 6)}
            with self.subTest(name):
                self.assertEqual(len(before), 1, "the text reaches the arrow")

    def test_every_plot(self):
        for tab, plots in (
                ("plotting", (("azimuth_rect", 2), ("azimuth_polar", 2), ("frequency", 2), ("elevation_sweep", 2),
                              ("waterfall", 1), ("waterfall", 2), ("compare", 2), ("delta_map", 2),
                              ("sector_stats", 2), ("cdf", 2), ("range_freq", 1))),
                ("isar", (("isar_image", 1), ("isar_composite", 1), ("az_vs_range", 1), ("isar_image", 2)))):
            self.window._show_plot_workspace(tab)
            self.use_normal_letters()
            slider = self.window._plot_controls_by_tab[tab]["slider"]
            for name, rows in plots:
                for shown in (False, True):
                    with self.subTest(name, rows=rows, slider=shown):
                        slider.setChecked(shown)
                        self.plot(name, rows)
                        self.assertWhole()
            slider.setChecked(False)

    def test_scrolling_reaches_the_readout(self):
        window = self.window
        window._plot_controls_by_tab["plotting"]["slider"].setChecked(True)
        self.plot("waterfall", 1)
        self.assertWhole()
        bar, readout = window._plot_views["plotting"].verticalScrollBar(), window.hover_readout
        self.assertLess(readout.visibleRegion().boundingRect().height(), readout.height())
        bar.setValue(bar.maximum())
        self.settle()
        self.assertEqual(readout.visibleRegion().boundingRect().height(), readout.height())
        window._plot_controls_by_tab["plotting"]["slider"].setChecked(False)
        self.assertTrue(self.wait(lambda: bar.maximum() == 0, 5.0))
        self.assertWhole()

    def test_compare_labels_follow_the_height(self):
        self.plot("compare", 2)
        labels = lambda: [axes.get_ylabel() for axes in self.window.plot_figure.axes]
        for height, difference in ((673, "Diff.\n(dB)"), (1000, "Difference (dB)"), (673, "Diff.\n(dB)")):
            self.window.resize(1280, height)
            self.settle()
            self.assertEqual(labels(), ["RCS (dBsm)", difference])
        self.plot("azimuth_rect", 2)
        self.window.resize(1280, 700)
        self.settle()
        self.assertEqual(labels(), ["RCS (dBsm)"])

    def test_titles_follow_the_width(self):
        window = self.window
        window._show_plot_workspace("isar")
        self.use_normal_letters()
        window.resize(1550, 673)
        for rows in (1, 2):
            self.plot("isar_composite", rows)
            title = window.plot_figure._suptitle if rows == 2 else window.plot_ax.title
            normal = title.get_fontsize()
            for width in (1550, 1280, 1100, 1280, 1550):
                with self.subTest(rows=rows, width=width):
                    window.resize(width, 673)
                    self.settle()
                    self.assertLabelsFit()
                    if width == 1550:
                        self.assertAlmostEqual(title.get_fontsize(), normal, delta=0.2)
                    elif width == 1100 and rows == 1:
                        self.assertLess(title.get_fontsize(), normal - 0.5)

    def test_a_name_with_a_dollar_sign(self):
        """One alone is no formula."""
        frequency = np.linspace(8.0, 12.0, 21)
        self.add(RcsGrid(np.arange(-20.0, 21.0), [0.0], frequency, ["HH"], rcs=np.ones((41, 1, 21, 1), complex),
                         units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), "5$ each")
        self.window.table.selectRow(2)
        self.settle()
        for listing in (self.window.list_az, self.window.list_freq, self.window.list_pol, self.window.list_elev):
            listing.selectAll()
        self.window._plot_waterfall()
        self.settle()
        self.assertIn("5$ each", self.window.plot_ax.get_title())
        self.assertLabelsFit()

    def test_the_picture_for_a_report_is_the_same(self):
        for tab, name, rows in (("plotting", "compare", 2), ("plotting", "cdf", 2), ("isar", "isar_composite", 1)):
            self.window._show_plot_workspace(tab)
            self.use_normal_letters()
            pictures = []
            for size in ((1550, 900), (1150, 600)):
                self.window.resize(*size)
                self.plot(name, rows)
                self.window.plot_canvas.draw()
                pictures.append(imread(io.BytesIO(PlotFigureSource(self.window).capture(tab)[1].image_png)))
            with self.subTest(name):
                self.assertLess(np.abs(pictures[0] - pictures[1]).max(), 0.02)


class SeveralPanels(WindowTestCase):
    """Titles of images side by side stay apart, however long the dataset names are."""

    NAMES = ("A body with a long name, first measurement", "A body with a long name, second measurement", "short",
             "A body with a very long name that somebody has chosen, third measurement",
             "Plate_10x10_HHVV_2026-12-01_run_005_calibrated")

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        azimuth, frequency = np.arange(-20.0, 21.0), np.linspace(8.0, 12.0, 21)
        for seed, name in enumerate(self.NAMES):
            self.add(RcsGrid(azimuth, [0.0], frequency, ["HH"],
                             rcs=np.random.default_rng(seed).normal(size=(41, 1, 21, 1)) + 0.1j,
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)

    def plot(self, tab, name, rows, size=(1280, 673)):
        window = self.window
        window._show_plot_workspace(tab)
        self.use_normal_letters()
        window.resize(*size)
        self.select(*range(rows))
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        getattr(window, f"_plot_{name}")()
        self.settle()
        self.assertEqual(window.last_plot_mode, name)

    def assertApart(self):
        self.assertLabelsFit()
        canvas, figure = self.window.plot_canvas, self.window.plot_figure
        renderer = canvas.get_renderer()
        for texts in ([axes.title for axes in figure.axes], [axes.xaxis.label for axes in figure.axes]):
            texts = [text for text in texts if text.get_text()]
            boxes = [text.get_window_extent(renderer) for text in texts]
            for number, (text, box) in enumerate(zip(texts, boxes)):
                others = boxes[:number] + [axes.bbox for axes in figure.axes if axes is not text.axes] + [
                    axes.yaxis.label.get_window_extent(renderer) for axes in figure.axes if axes.get_ylabel()]
                for other in others:
                    # Title and image touch in height only by rounding.
                    beside = min(box.y1, other.y1) - max(box.y0, other.y0) < 1.0
                    self.assertTrue(beside or not box.overlaps(other), text.get_text())
        panels = self.window.plot_axes
        self.assertEqual(len({round(axes.title.get_fontsize(), 3) for axes in panels}), 1)
        self.assertGreater(min(axes.bbox.height for axes in panels), 35.0 * canvas.device_pixel_ratio)

    def test_titles_and_labels(self):
        sizes = (1163, 673), (1280, 900), (1920, 1010)
        for tab, name in (("plotting", "waterfall"), ("isar", "isar_image"), ("isar", "az_vs_range")):
            for rows in (2, 5):
                for size in sizes:
                    with self.subTest(name, rows=rows, size=size):
                        self.plot(tab, name, rows, size)
                        self.assertEqual(len(self.window.plot_axes), rows)
                        self.assertApart()

    def test_the_title_beside_one_image(self):
        """The color bar of a narrow window hid the end of the frequency above the vertical cut."""
        window, controls = self.window, self.window.image_analysis_controls
        azimuth, frequency = np.arange(-20.0, 21.0), np.linspace(8.0, 12.0, 22)
        self.add(RcsGrid(azimuth, [0.0], frequency, ["HH"], rcs=np.ones((41, 1, 22, 1), complex),
                         units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), "one")
        for combo, axis in ((controls.combo_x, "frequency"), (controls.combo_y, "azimuth")):
            combo.setCurrentIndex(combo.findData(axis))
        for size in ((1000, 673), (1163, 673), (1550, 900)):
            window.resize(*size)
            self.use_normal_letters()
            self.select(len(self.NAMES))
            for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
                listing.selectAll()
            self.click("waterfall")
            shared, vertical = window.chk_colorbar_shared, controls.check_vertical

            def cut(frequency):
                window.plot_figure._grim_linked_cuts.update(frequency, 0.0)
            for name, change in (("new", lambda: cut(10.1)),
                                 ("a color bar of its own", lambda: shared.setChecked(False)),
                                 ("the shared one", lambda: shared.setChecked(True)),
                                 ("without the cut", lambda: vertical.setChecked(False)),
                                 ("with it", lambda: vertical.setChecked(True)),
                                 ("another place", lambda: cut(8.2))):
                with self.subTest(name, size=size):
                    change()
                    self.settle()
                    self.assertApart()
                    titles = [axes.get_title() for axes in window.plot_figure.axes]
                    place = "8.19048" if name == "another place" else "10.0952"
                    self.assertEqual(f"Vertical cuts\nfrequency = {place} GHz" in titles, name != "without the cut")

    def test_only_a_plot_beside_a_title_makes_it_smaller(self):
        """The tail of a y reaches a little into the height of the plots below."""
        title = Bbox.from_extents(100.0, 99.3, 300.0, 130.0)
        for top, smaller in ((100.0, False), (130.0, True)):
            plots = Bbox.from_extents(120.0, 0.0, 240.0, 100.0), Bbox.from_extents(260.0, 0.0, 400.0, top)
            self.assertEqual(_times_too_long(title, [], plots, 1000.0, 4.0) > 1.0, smaller)

    def test_letters_are_still_when_nothing_changes(self):
        """The room for titles depends on their size, so they could grow and shrink in turn."""
        self.plot("isar", "isar_image", 2)
        self.window._plot_controls_by_tab["isar"]["slider"].setChecked(True)
        canvas = self.window.plot_canvas
        for rows, height, widths in ((2, 673, range(1280, 1551, 30)), (5, 900, (1550,))):
            for width in widths:
                with self.subTest(rows=rows, width=width):
                    self.plot("isar", "isar_image", rows, (width, height))
                    self.assertApart()
                    sizes = []
                    for _ in range(3):
                        canvas.draw()
                        sizes.append([axes.title.get_fontsize() for axes in self.window.plot_axes])
                    np.testing.assert_allclose(sizes, sizes[:1] * 3, atol=0.1)

    def test_one_dataset_has_large_letters_again(self):
        self.plot("isar", "isar_image", 1)
        own = self.window.plot_ax.title.get_fontsize(), self.window.plot_ax.xaxis.label.get_fontsize()
        self.plot("isar", "isar_image", 5)
        self.assertLess(self.window.plot_ax.title.get_fontsize(), own[0])
        self.plot("isar", "isar_image", 1)
        self.assertEqual((self.window.plot_ax.title.get_fontsize(), self.window.plot_ax.xaxis.label.get_fontsize()), own)

    def test_rows_that_do_not_fit_scroll(self):
        window = self.window
        self.plot("plotting", "waterfall", 5)
        canvas, bar = window.plot_canvas, window._plot_views["plotting"].verticalScrollBar()
        controls = window.image_analysis_controls
        controls.check_horizontal.setChecked(True)
        self.settle()
        canvas.draw()
        self.assertTrue(self.wait(lambda: canvas.height() >= 400 and bar.maximum() > 0, 5.0))
        self.assertApart()
        controls.check_horizontal.setChecked(False)
        self.settle()
        canvas.draw()
        self.assertEqual(canvas.minimumHeight(), 260)
        self.plot("plotting", "azimuth_rect", 1)
        canvas.draw()
        self.assertEqual(canvas.minimumHeight(), 200)
        self.assertTrue(self.wait(lambda: bar.maximum() == 0, 5.0))

    def test_the_whole_name(self):
        for plot, details, listed in (("isar_image", "HH | Elevation 0°", ""),
                                      ("az_vs_range", "Elevation 0 deg | Pol HH", ", Elevation 0 deg")):
            self.plot("isar", plot, 5)
            titles = [" ".join(axes.get_title().split()) for axes in self.window.plot_axes]
            for name, title in zip(self.NAMES[:4], titles):
                self.assertTrue(title.startswith(f"{name} {details}"), title)
            combo = self.window.spatial_overlays.panel_combo
            self.assertEqual([combo.itemText(row) for row in range(5)],
                             [f"{number}: {name}{listed}" for number, name in enumerate(self.NAMES, 1)])
        self.assertEqual(panel_title("a" * 45 + "b" * 45, ["HH"]),
                         "\n".join(("a" * 28, "a" * 12 + "…" + "b" * 15, "b" * 25, "HH")))

    def test_the_color_bar_off_and_on(self):
        for name in ("isar_image", "az_vs_range"):
            with self.subTest(name):
                self.plot("isar", name, 2, (1550, 900))
                places = []
                for shown in (True, False, True):
                    self.window.chk_colorbar.setChecked(shown)
                    self.settle()
                    self.window.plot_canvas.draw()
                    self.assertEqual(len(self.window.plot_colorbars), int(shown))
                    self.assertApart()
                    places.append([axes.bbox.extents for axes in self.window.plot_axes])
                np.testing.assert_allclose(places[0], places[2], atol=2.0)

    def test_the_picture_for_a_report_is_the_same(self):
        for tab, name in (("plotting", "waterfall"), ("isar", "isar_image"), ("isar", "az_vs_range")):
            pictures = []
            for size in ((1550, 900), (1163, 673)):
                self.plot(tab, name, 5, size)
                self.window.plot_canvas.draw()
                pictures.append(imread(io.BytesIO(PlotFigureSource(self.window).capture(tab)[1].image_png)))
            with self.subTest(name):
                self.assertLess(np.abs(pictures[0] - pictures[1]).max(), 0.02)


class PannedPlot(WindowTestCase):
    """The layout stays as it is from the press to the release, so the plot follows the mouse in every picture."""

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        self.use_normal_letters()
        self.window.resize(1300, 880)
        azimuth, frequency = np.arange(-20.0, 21.0), np.linspace(8.0, 12.0, 21)
        for name, seed in (("a", 1), ("b", 2)):
            self.add(RcsGrid(azimuth, [0.0], frequency, ["HH"],
                             rcs=np.random.default_rng(seed).normal(size=(41, 1, 21, 1)) + 0.1j,
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)

    def plot(self, name, rows=1):
        window = self.window
        self.select(*range(rows))
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        if name in ("azimuth_rect", "compare"):
            window.list_freq.select_rows([0], clear=True)
        getattr(window, f"_plot_{name}")()
        self.settle()
        window.plot_canvas.draw()

    def mouse(self, kind, pixel):
        canvas = self.window.plot_canvas
        canvas.callbacks.process(kind, MouseEvent(kind, canvas, *pixel, button=2))

    def drag(self, steps=40, between=lambda: None):
        """The largest distance between the grabbed point and the mouse in any picture."""
        window = self.window
        axes = window._zoom_target_axes()[-1]
        pixel = axes.transAxes.transform((0.9, 0.7))
        grabbed, beside = axes.transData.inverted().transform(pixel), []
        self.mouse("button_press_event", pixel)
        for _ in range(steps):
            pixel = pixel - 0.6 * axes.bbox.size / steps
            self.mouse("motion_notify_event", pixel)
            window.plot_canvas.draw()
            beside.append(np.abs(axes.transData.transform(grabbed) - pixel).max())
        between()
        self.mouse("button_release_event", pixel)
        self.settle()
        window.plot_canvas.draw()
        return max(beside)

    def assertLayoutWorks(self):
        """Longer numbers get their room again."""
        axes = self.window.plot_ax
        width = axes.bbox.width
        axes.set_ylim(100000.0, 100000.5)
        axes.ticklabel_format(axis="y", useOffset=False)
        self.window.plot_canvas.draw()
        self.assertLess(axes.bbox.width, width - 5.0)

    def test_every_picture(self):
        for tab, plots in (("plotting", (("azimuth_rect", 2), ("frequency", 2), ("waterfall", 1), ("compare", 2),
                                         ("delta_map", 2), ("range_freq", 1))),
                           ("isar", (("isar_image", 1), ("az_vs_range", 1)))):
            self.window._show_plot_workspace(tab)
            self.use_normal_letters()
            for name, rows in plots:
                with self.subTest(name):
                    self.plot(name, rows)
                    self.assertLess(self.drag(), 0.01)
                    self.assertLabelsFit()
        self.plot("azimuth_rect")
        self.drag()
        self.assertLayoutWorks()

    def test_a_plot_drawn_while_the_old_one_is_dragged(self):
        self.plot("frequency")
        self.drag(5, lambda: self.plot("azimuth_rect"))
        self.assertLayoutWorks()

    def test_a_blank_plot(self):
        self.window._clear_plot()
        self.assertIsNone(self.window.plot_figure.get_layout_engine())
        self.assertLess(self.drag(5), 0.01)


class LateIsarImage(WindowTestCase):
    """An ISAR image that is still being computed never replaces a newer plot in the ISAR tab."""

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        azimuth, frequency = np.arange(-20.0, 21.0), np.linspace(8.0, 12.0, 21)
        turn = 40.0 * np.radians(azimuth)[:, None, None, None] * frequency[:, None]
        self.add(RcsGrid(azimuth, [0.0], frequency, ["HH"], rcs=np.exp(1j * turn) + 0.5,
                         units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), "a")
        self.select(0)
        window = self.window
        window._show_isar_workspace()
        self.settle()
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        self.settle()
        # Hold every ISAR computation back until the test lets it go on.
        self.go, self.started, compute = threading.Event(), [], isar_mode.compute_selection
        self.addCleanup(self.go.set)
        self.heed_cancel = True

        def held(params):
            self.started.append(params["plot_mode"])
            params["progress"]("computing")
            self.go.wait(20.0)
            params["progress"]("nearly done")
            return compute(params if self.heed_cancel else {**params, "cancel_check": None})
        patcher = patch.object(isar_mode, "compute_selection", held)
        patcher.start()
        self.addCleanup(patcher.stop)

    def press(self, name):
        """Press a plot button and return without waiting for an ISAR image."""
        self.window._plot_controls_by_tab["isar"][name].click()
        for _ in range(5):
            self.app.processEvents()

    def shown(self):
        window = self.window
        return (window.last_plot_mode, window.plot_ax.get_xlabel(), window.plot_ax.get_ylabel(),
                window.plot_figure._suptitle and window.plot_figure._suptitle.get_text(),
                window.plot_ax.get_xlim(), window.plot_ax.get_ylim(), window.status.currentMessage())

    def test_the_newer_plot_stays(self):
        window = self.window
        for images in (["isar_image"], ["isar_composite"], ["isar_image", "isar_composite"]):
            for heed_cancel in (True, False):
                with self.subTest(images=images, heed_cancel=heed_cancel):
                    self.heed_cancel = heed_cancel
                    self.go.clear()
                    self.started.clear()
                    for name in images:
                        self.press(name)
                    self.assertTrue(window._isar_busy)
                    self.press("az_vs_range")
                    newer = self.shown()
                    self.assertEqual(newer[0], "az_vs_range")
                    self.assertIn("Azimuth", newer[1])
                    recipe = window.last_python_plot_spec
                    self.go.set()
                    self.settle()
                    self.assertFalse(window._isar_busy)
                    self.assertEqual(self.shown(), newer)
                    self.assertIs(window.last_python_plot_spec, recipe)
                    self.assertEqual(self.started, images[:1])  # One that waited is not even begun.

    def test_an_image_asked_for_again_is_drawn(self):
        window = self.window
        for last in ("isar_image", "isar_composite"):
            with self.subTest(last):
                self.go.clear()
                self.press("isar_image")
                self.press("az_vs_range")
                self.press(last)
                self.go.set()
                self.settle()
                self.assertEqual(window.last_plot_mode, last)
                self.assertIn("Cross-Range", window.plot_ax.get_xlabel())
                self.assertTrue(window._isar_figure_is_current())
                self.press("az_vs_range")
                self.settle()
                self.assertIn("Azimuth", window.plot_ax.get_xlabel())
                self.assertFalse(window._isar_figure_is_current())


class SliderCoordinates(WindowTestCase):
    def setUp(self):
        super().setUp()
        self.add(dual_band_dataset(), "dual band")
        self.select(0)
        self.window.list_az.selectAll()
        self.choose_polarization("VV")
        self.click("azimuth_rect")
        self.click("slider")
        self.bar = self.window.plot_slider
        self.bar.combo_axis.setCurrentIndex(self.bar.combo_axis.findData("frequency"))
        self.settle()

    def choose_polarization(self, name):
        listing = self.window.list_pol
        listing.clearSelection()
        for row in range(listing.count()):
            if listing.item(row).text() == name:
                listing.item(row).setSelected(True)
        self.settle()

    def assertFollows(self, frequencies):
        self.assertEqual(self.bar.slider.maximum(), len(frequencies) - 1)
        for position, frequency in reversed(list(enumerate(frequencies))):
            self.window._on_plot_slider_moved(position)
            self.settle()
            self.assertEqual(self.bar.value_label.text(), f"{frequency:g} GHz")
            self.assertEqual(self.levels(), [frequency])

    def test_label_and_curve_agree_for_each_polarization(self):
        self.assertFollows(VV_GHZ)
        # Both lists hold five rows, so only their coordinates differ.
        self.choose_polarization("HH")
        self.assertFollows(HH_GHZ)

    def test_a_step_is_drawn_although_the_plot_is_repainted_first(self):
        selection = self.window.list_freq.select_rows
        selection([1], clear=True)
        self.settle()
        for name, act, position in (
                ("next", self.bar.btn_next.click, 2), ("previous", self.bar.btn_prev.click, 1),
                ("drag", lambda: self.bar.slider.setValue(4), 4),
                # Rows selected after the step are newer than the step.
                ("list", lambda: (self.bar.btn_prev.click(), selection([0], clear=True)), 0)):
            with self.subTest(name):
                act()
                self.window.plot_canvas.draw()
                self.window._refresh_plot_slider()
                self.assertEqual(self.bar.slider.value(), position)
                self.assertTrue(self.wait(lambda: not self.bar._debounce.isActive()))
                self.settle()
                self.assertEqual(self.levels(), [VV_GHZ[position]])
                self.assertEqual(self.window.list_freq.selected_values(), [VV_GHZ[position]])

    def export(self):
        exporter = SweepExporter(self.window, self.folder / "sweep", kind="images", seconds=0.1)
        exporter.start()
        self.assertTrue(self.wait(lambda: exporter.finished), "the export did not finish")
        self.settle()
        return json.loads((self.folder / "sweep" / "manifest.json").read_text(encoding="utf-8"))

    def test_export_records_what_it_drew_and_restores_the_selection(self):
        self.window.list_freq.select_rows([1], clear=True)
        self.settle()
        drawn, capture = [], SweepExporter._capture

        def record(exporter, ok, detail):
            drawn.append(self.levels())
            capture(exporter, ok, detail)
        with patch.object(SweepExporter, "_capture", record):
            manifest = self.export()
        self.assertEqual(manifest["status"], "complete", manifest["detail"])
        self.assertEqual([frame["label"] for frame in manifest["frames"]], [f"{f:g} GHz" for f in VV_GHZ])
        self.assertEqual(drawn, [[f] for f in VV_GHZ])
        self.assertEqual([frame["sample_rows"] for frame in manifest["frames"]], [[5], [6], [7], [8], [9]])
        self.assertEqual(self.window.list_freq.selected_values(), [9.0])

    def test_export_reports_an_unexpected_error_instead_of_waiting(self):
        with patch.object(self.window, "_on_plot_slider_moved", side_effect=RuntimeError("renderer failed")):
            manifest = self.export()
        self.assertEqual(manifest["status"], "failed")
        self.assertIn("renderer failed", manifest["detail"])
        self.assertIsNone(self.window._sweep_export)


class PlottedDatasets(WindowTestCase):
    def setUp(self):
        super().setUp()
        for level, name in ((-10.0, "A"), (-20.0, "B"), (-30.0, "C")):
            self.add(flat_dataset(level), name)
        self.select(0, 1)
        self.window.list_az.selectAll()
        self.click("azimuth_rect")
        self.set_auto_plot(True)
        self.assertEqual(self.levels(), [-10.0, -20.0])

    def toggle(self, row):
        """Ctrl-click a row that is not the active one."""
        table = self.window.table
        table.selectionModel().select(table.model().index(row, 0),
                                      QItemSelectionModel.Toggle | QItemSelectionModel.Rows)
        self.settle()

    def active_row(self):
        return next(row for row in range(self.window.table.rowCount())
                    if self.window.table.item(row, 0).data(Qt.UserRole) is self.window.active_dataset)

    def test_auto_plot_follows_added_and_removed_datasets(self):
        other = 1 - self.active_row()
        self.toggle(other)
        self.assertEqual(self.levels(), [(-10.0, -20.0)[1 - other]])
        self.toggle(2)
        self.assertCountEqual(self.levels(), [(-10.0, -20.0)[1 - other], -30.0])

    def test_deleted_datasets_leave_the_plot_and_undo_restores_them(self):
        # Test rows are unsaved, so confirm the question about deleting them.
        with patch("GRIM_Backend.ui.dataset_actions.QMessageBox.question",
                   return_value=QMessageBox.StandardButton.Yes):
            self.window._delete_selected_datasets()
        self.settle()
        self.assertEqual(self.window.table.rowCount(), 1)
        self.assertEqual(self.levels(), [])
        self.assertIn("Undo Delete", self.window.status.currentMessage())
        self.window._undo_last_deleted_datasets()
        self.settle()
        self.assertEqual(self.levels(), [-10.0])

    def test_annotations_survive_an_empty_selection(self):
        overlays = self.window.spatial_overlays
        curve = next(line for line in self.window.plot_ax.lines if line._grim_dataset_key is not None)
        self.window._add_plot_marker(curve, 5)
        with patch.object(overlays, "clear", wraps=overlays.clear) as clear:
            self.select()
            clear.assert_not_called()
            self.assertEqual(self.levels(), [])
            self.assertEqual([m for m in self.window._plot_marker_list() if m["text"] is not None], [])
            self.select(0, 1)
            self.assertEqual(self.levels(), [-10.0, -20.0])
            marker, = self.window._plot_marker_list()
            self.assertIs(marker["text"].axes, self.window.plot_ax)
            clear.assert_not_called()
            # Clear itself still removes everything.
            self.click("clear")
            clear.assert_called_once()
        self.assertEqual(self.window._plot_marker_list(), [])

    def test_two_markers_on_a_polar_plot_differ_by_the_shortest_way_around(self):
        self.add(flat_dataset(-40.0, azimuths=np.arange(-179.0, 180.0, 2.0)), "circle")
        self.select(3)
        self.window.list_az.selectAll()
        for control, first, second, expected in (
                ("azimuth_polar", 179.0, -179.0, "+2"), ("azimuth_polar", -179.0, 179.0, "-2"),
                ("azimuth_polar", -179.0, 1.0, "+180"), ("azimuth_polar", 1.0, 31.0, "+30"),
                ("azimuth_rect", 179.0, -179.0, "-358")):
            with self.subTest(control, first=first, second=second):
                self.click(control)
                self.window._clear_plot_markers()
                for azimuth in (first, second):
                    self.window._add_plot_marker(self.window._marker_lines()[0], round((azimuth + 179.0) / 2.0))
                text = self.window._plot_marker_list()[1]["text"].get_text()
                self.assertIn(f"Δ M1: {expected}, +0", text)

    def test_markers_survive_on_plots_that_need_more_than_a_dataset(self):
        for control, rows, sweep in (("compare", (0, 1), "az"), ("phase_analysis", (0,), "freq"),
                                     ("polarization", (0,), "freq")):
            with self.subTest(control):
                self.click("clear")
                self.select(*rows)
                for name in ("az", "freq"):
                    axis = getattr(self.window, f"list_{name}")
                    axis.selectAll() if name == sweep else axis.select_rows([0], clear=True)
                self.settle()
                self.click(control)
                self.window._add_plot_marker(self.window._marker_lines()[0], 1)
                self.select()
                self.assertEqual([m["text"] for m in self.window._plot_marker_list()], [None])
                self.select(rows[0])
                self.assertEqual(len(self.window._plot_marker_list()), 1)
                self.select(*rows)
                marker, = self.window._plot_marker_list()
                self.assertIn(marker["text"].axes, self.window.plot_figure.axes)
                # Another kind of plot still drops them.
                self.click("waterfall")
                self.assertEqual(self.window._plot_marker_list(), [])

    def test_delta_map_keeps_outlines_while_it_waits_for_two_datasets(self):
        overlays = self.window.spatial_overlays
        self.window.list_freq.selectAll()
        with patch.object(overlays, "clear", wraps=overlays.clear) as clear:
            self.window._plot_delta_map()
            self.select()
            self.select(0)
            self.assertIn("exactly two datasets", self.window.status.currentMessage())
            clear.assert_not_called()

    def measure_an_image(self):
        self.window.list_freq.selectAll()
        self.select(0)
        self.window._plot_az_vs_range()
        self.settle()
        self.click("measure")
        self.assertTrue(self.window.inline_analysis._image_measurement_active)
        return self.window.plot_ax

    def test_a_deletion_below_an_open_image_tool_still_offers_undo(self):
        image = self.measure_an_image()
        with patch("GRIM_Backend.ui.dataset_actions.QMessageBox.question",
                   return_value=QMessageBox.StandardButton.Yes):
            self.window._delete_selected_datasets()
        self.settle()
        self.assertIs(self.window.plot_ax, image)
        self.assertRegex(self.window.status.currentMessage(), "Undo Delete can restore this batch. The image stays")
        self.window._do_autoplot()
        self.assertEqual(self.window.status.currentMessage().count("The image stays"), 1)
        self.window._last_deleted_dataset_rows = []  # as Clear Undo history does
        self.window._do_autoplot()
        self.assertNotIn("Undo Delete", self.window.status.currentMessage())

    def test_an_open_image_tool_keeps_its_image(self):
        image = self.measure_an_image()
        self.select()
        self.assertIs(self.window.plot_ax, image)
        self.assertTrue(self.window.inline_analysis._image_measurement_active)
        self.assertEqual(self.window.status.currentMessage(),
                         "No dataset is selected. The image stays while Mask Cut or Measure is open.")
        self.window.inline_analysis.deactivate()
        with patch.object(self.window, "_mask_cut_panel", SimpleNamespace(isVisible=lambda: True), create=True):
            self.window._do_autoplot()
            self.assertIs(self.window.plot_ax, image)
        self.window._mask_cut_panel = None
        self.window._do_autoplot()
        self.assertIsNot(self.window.plot_ax, image)

    def test_clearing_the_selection_clears_the_plot_and_keeps_its_type(self):
        self.select()
        self.assertEqual(self.levels(), [])
        self.select(2)
        self.assertEqual(self.levels(), [-30.0])

    def test_axis_labels_fit_into_a_low_plot(self):
        self.window.plot_figure.set_dpi(100)
        self.window.analysis_controls.set_sector_settings(boxes=[
            {"name": "Front", "azimuth_band": (-5.0, 5.0), "frequency_band": (7e9, 10e9)}])
        for control, before in (("azimuth_rect", "phase_analysis"), ("sector_stats", "phase_analysis"),
                                ("sector_stats", "azimuth_rect"), ("azimuth_polar", "phase_analysis"),
                                ("azimuth_polar", "waterfall"), ("compare", "phase_analysis"),
                                ("compare", "azimuth_polar")):
            self.window.resize(1900, 1000)
            self.click(before)
            self.click(control)
            for size in ((1900, 1000), (1366, 705), (1280, 673)):
                with self.subTest(control, before=before, size=size):
                    self.window.resize(*size)
                    self.settle()
                    self.assertLabelsFit()

    def test_delta_map_after_waterfall(self):
        self.window.list_freq.selectAll()
        limits = []
        for before in ("azimuth_rect", "waterfall"):
            self.click(before)
            self.click("delta_map")
            self.assertIn("Delta Map updated", self.window.status.currentMessage())
            self.window.plot_canvas.draw()
            limits.append([ax.get_window_extent().bounds for ax in self.window.plot_figure.axes])
        self.assertEqual(len(limits[0]), 2)  # The map and its color bar.
        np.testing.assert_allclose(limits[1], limits[0], atol=1.0)
        self.click("waterfall")
        self.assertIn("Waterfall updated", self.window.status.currentMessage())

    def test_downrange_images_of_ghost_and_other_files_agree(self):
        window = self.window
        azimuth, frequency = np.arange(-6.0, 7.0), np.linspace(8.0, 12.0, 41)
        path = 0.3 * np.cos(np.radians(azimuth))[:, None]
        field = np.exp(4j * np.pi * 1e9 / 299_792_458.0 * frequency * path)[:, None, :, None]
        units = {"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}
        for name, extra in (("ghost", {"imaging_coordinate_convention": GHOST_FRAME}), ("other", {})):
            self.add(RcsGrid(azimuth, [0.0], frequency, ["VV"], rcs=field.copy(), units=units, extra=extra), name)
        window._show_plot_workspace("isar")
        self.select(window.table.rowCount() - 2, window.table.rowCount() - 1)
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        self.settle()
        window._plot_controls_by_tab["isar"]["az_vs_range"].click()
        self.settle()
        ghost, other = records_from_figure(window)
        for record in (ghost, other):
            nearest = record.y[np.nanargmax(np.asarray(record.values)[:, 6])]
            self.assertAlmostEqual(nearest, -0.3 / 0.0254, delta=0.5, msg=record.name)
        np.testing.assert_allclose(compare_records(ghost, other)["difference"], 0.0, atol=1e-6)

    def test_the_grabbed_point_follows_the_mouse(self):
        window, canvas = self.window, self.window.plot_canvas
        window.plot_figure.set_dpi(100)
        window.resize(1300, 880)
        window.list_freq.selectAll()
        window.btn_pan.setChecked(True)
        for control in ("azimuth_rect", "frequency", "waterfall", "compare"):
            if control == "compare":
                window.list_freq.select_rows([0], clear=True)
            self.click(control)
            canvas.draw()
            ax = window.plot_ax if control != "waterfall" else window.plot_figure.axes[0]
            for step in ((0.03, 0.0), (-0.02, 0.05)):
                with self.subTest(control, step=step):
                    # Parts of the plot: beyond its edge Pan stops, and it can be very low.
                    step = np.multiply(step, ax.get_window_extent().size)
                    pixel = np.mean(ax.get_window_extent().get_points(), axis=0)
                    grabbed = ax.transData.inverted().transform(pixel)
                    size = np.ptp(ax.get_xlim()), np.ptp(ax.get_ylim())
                    canvas.callbacks.process(
                        "button_press_event", MouseEvent("button_press_event", canvas, *pixel, button=1))
                    for number in range(6):
                        pixel = pixel + step
                        canvas.callbacks.process("motion_notify_event", MouseEvent("motion_notify_event", canvas, *pixel))
                        self.assertLess(np.abs(ax.transData.transform(grabbed) - pixel).max(), 0.01)
                        if number % 2:
                            canvas.draw()
                    view = np.array([ax.get_xlim(), ax.get_ylim()])
                    np.testing.assert_allclose(np.ptp(view, axis=1), size, rtol=1e-3)
                    canvas.callbacks.process(
                        "button_release_event", MouseEvent("button_release_event", canvas, *pixel, button=1))
                    self.settle()
                    np.testing.assert_allclose(([*ax.get_xlim()], [*ax.get_ylim()]), view, atol=0.002 * min(size))

    def test_the_polar_level_label_is_clear_of_the_angles(self):
        window = self.window
        window.plot_figure.set_dpi(100)
        window.resize(1300, 880)
        self.click("azimuth_polar")
        for step in (0.0, 22.5, 10.0):
            window.spin_plot_xstep.setValue(step)
            for direction in range(window.combo_polar_zero.count()):
                window.combo_polar_zero.setCurrentIndex(direction)
                with self.subTest(step=step, direction=window.combo_polar_zero.currentText()):
                    self.settle()
                    self.assertLabelsFit()
                    ax = window.plot_ax
                    label = ax.yaxis.label.get_window_extent()
                    angles = [text for text in ax.get_xticklabels() if text.get_text()]
                    self.assertGreaterEqual(len(angles), 8)
                    self.assertEqual([text.get_text() for text in angles if label.overlaps(text.get_window_extent())], [])

    def test_a_large_legend_does_not_squeeze_the_plot(self):
        window, frequency = self.window, np.linspace(8.0, 12.0, 41)
        self.use_normal_letters()
        window.resize(1300, 880)
        for name in ("many curves", "a long name " * 12):
            self.add(RcsGrid(np.arange(-10.0, 11.0), [0.0], frequency, ["HH"],
                             rcs=np.ones((21, 1, 41, 1), complex),
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        for row, curves in ((3, 24), (4, 1)):
            with self.subTest(curves=curves):
                self.select(row)
                window.list_az.selectAll()
                window.list_freq.select_rows(range(curves), clear=True)
                self.settle()
                self.click("azimuth_rect")
                self.assertLabelsFit()
                whole, axes = window.plot_figure.bbox, window.plot_ax.get_window_extent()
                legend = window.plot_ax.get_legend().get_window_extent()
                self.assertTrue(legend.height > axes.height or legend.width > axes.width)
                self.assertGreater(axes.height, 0.7 * whole.height)
                self.assertGreater(axes.width, 0.7 * whole.width)
                # The file is drawn at 200 dpi and shows the whole legend.
                path = self.folder / f"{curves}.png"
                with patch("GRIM_Backend.ui.dataset_actions.QFileDialog.getSaveFileName", return_value=(str(path), "")):
                    window._export_plot()
                height, width = imread(path).shape[:2]
                scale = 200 / window.plot_figure.dpi
                self.assertGreaterEqual(height, scale * legend.height)
                self.assertGreaterEqual(width, scale * legend.width)

    def test_hold_and_manual_plots_do_not_change(self):
        self.set_auto_plot(False)
        self.toggle(1 - self.active_row())
        self.assertEqual(self.levels(), [-10.0, -20.0])
        self.set_auto_plot(True)
        self.click("azimuth_rect")
        held = self.levels()
        self.click("hold")
        self.select()
        self.assertEqual(self.levels(), held)


class PhaseAnalysisClicks(WindowTestCase):
    def setUp(self):
        super().setUp()
        frequency = np.linspace(8.0, 12.0, 21)
        for name, level in (("A", 1.0), ("B", 0.6)):
            field = level * np.exp(1j * frequency * (1.0 + level))
            self.add(RcsGrid([0.0], [0.0], frequency, ["HH"], rcs=field.reshape(1, 1, -1, 1),
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        self.select(0, 1)
        self.window.list_freq.selectAll()
        self.errors = []
        self.window.plot_canvas.callbacks.exception_handler = self.errors.append
        self.click("phase_analysis")

    def press(self, *pixel):
        """Click, then return the highlighted lines."""
        canvas = self.window.plot_canvas
        for name in ("button_press_event", "button_release_event"):
            canvas.callbacks.process(name, MouseEvent(name, canvas, *pixel, button=1))
        self.assertEqual(self.errors, [])
        return [line for line in self.window.plot_figure.axes[0].lines if line.get_path_effects()]

    def test_a_click_highlights_the_curve_it_hits(self):
        views = self.window.inline_analysis.phase_view
        for view in ("I/Q trajectory", "I/Q overlay A / B", "I/Q difference A − B", "I/Q phase / delay compensation"):
            with self.subTest(view):
                views.setCurrentIndex(views.findText(view))
                self.settle()
                ax = self.window.plot_figure.axes[0]
                self.window.plot_canvas.draw()
                points = next(np.asarray(c.get_offsets()) for c in ax.collections if len(c.get_offsets()) == 21)
                self.assertEqual(self.press(0, 0), [])
                # The legend covers the upper right.
                highlighted = self.press(*ax.transData.transform(points[np.argmin(points.sum(axis=1))]))
                curve, = [line for line in highlighted if len(line.get_xdata())]
                path = np.column_stack(curve.get_data())
                np.testing.assert_allclose(path[np.isfinite(path[:, 0])], points)
                self.assertLess(curve.get_zorder(), min(c.get_zorder() for c in ax.collections))
                # These views can't show a single dataset less, so nothing is removed.
                shown = [*ax.lines, *ax.collections, ax.get_legend()]
                canvas = self.window.plot_canvas
                canvas.callbacks.process("key_press_event", KeyEvent("key_press_event", canvas, "delete"))
                self.assertIn("I/Q views always show", self.window.status.currentMessage())
                self.assertEqual([*ax.lines, *ax.collections, ax.get_legend()], shown)
                legend = ax.get_legend()
                if legend is not None:
                    self.press(0, 0)
                    self.window.plot_canvas.draw()
                    box = legend.get_texts()[0].get_window_extent()
                    self.assertIn(curve, self.press((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2))

    def circles(self, x, y, half_width):
        """Zoom to a place and return the outlines of the guide circles that are drawn, in pixels."""
        ax, canvas = self.window.plot_figure.axes[0], self.window.plot_canvas
        height = half_width * ax.bbox.height / ax.bbox.width
        ax.set_xlim(x - half_width, x + half_width)
        ax.set_ylim(y - height, y + height)
        canvas.draw_idle()   # The next draw belongs to this test, not to a waiting one.
        renderer, outlines = canvas.get_renderer(), []
        draw_path = type(renderer).draw_path

        def record(renderer, gc, path, transform, face=None):
            outline = transform.transform_path(path)
            if gc.get_dashes()[1] is not None and len(outline.vertices) > 20:   # not the legend
                outlines.append(outline.to_polygons(closed_only=False)[0])
                if np.ptp(outlines[-1]) > 1e5:
                    return   # Matplotlib would place millions of dots.
            draw_path(renderer, gc, path, transform, face)
        with patch.object(type(renderer), "draw_path", record):
            self.window.plot_figure.draw(renderer)
        return outlines

    def test_guide_circles_are_drawn_only_as_far_as_the_plot_reaches(self):
        views = self.window.inline_analysis.phase_view
        for index in [index for index in range(views.count()) if views.itemText(index).startswith("I/Q")]:
            view = views.itemText(index)
            views.setCurrentIndex(index)
            self.settle()
            ax = self.window.plot_figure.axes[0]
            radius = max(circle.get_radius() for circle in ax.patches)
            direction = np.array([np.cos(0.7), np.sin(0.7)])
            for zoom in (1e3, 1e6, 1e9):
                with self.subTest(view, zoom=zoom):
                    half_width = radius / zoom
                    self.assertEqual(self.circles(0.0, 0.0, half_width), [])
                    outline, = self.circles(*(radius / 2.0 * direction), half_width)
                    # The circle passes through the middle of the plot. All points have its radius.
                    offset = outline - ax.bbox.get_points().mean(axis=0)
                    pixels = radius / 2.0 * ax.bbox.width / (2.0 * half_width)
                    distance = offset @ direction + np.sum(offset ** 2, axis=1) / (2.0 * pixels)
                    self.assertLess(np.max(np.abs(distance)), 0.01)
                    along = offset @ [-direction[1], direction[0]]
                    reach = np.hypot(*ax.bbox.size) / 2.0
                    self.assertLess(along.min(), -reach)
                    self.assertGreater(along.max(), reach)
                    self.assertLess(np.ptp(along), 3.0 * reach)
            self.assertEqual(len(self.circles(0.0, 0.0, 1.5 * radius)), 2)


class Legends(WindowTestCase):
    NAMES = ("_first", "second", "_third")

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        self.datasets = [(name, flat_dataset(level)) for level, name in enumerate(self.NAMES)]
        for name, dataset in self.datasets:
            self.add(dataset, name)
        self.select(0, 1, 2)
        for values in (self.window.list_az, self.window.list_freq):
            values.selectAll()

    @staticmethod
    def names(axes):
        return tuple(dict.fromkeys(text.get_text().split(" | ")[0].strip() for text in axes.get_legend().get_texts()))

    def test_one_that_is_switched_off_stays_off(self):
        legend_button, grid = self.window.chk_plot_legend, self.window.chk_plot_grid_visible
        for mode in ("azimuth_rect", "azimuth_polar", "frequency", "compare", "phase_analysis"):
            with self.subTest(mode):
                self.select(*(range(2) if mode == "compare" else range(3)))
                self.click(mode)
                if mode == "phase_analysis":
                    views = self.window.inline_analysis.phase_view
                    views.setCurrentIndex(views.findText("I/Q repeated runs"))
                    self.settle()
                axes = self.window.plot_ax
                self.assertTrue(axes.get_legend().get_visible())
                legend_button.setChecked(False)
                for change in (grid.toggle, grid.toggle,
                               lambda: self.window._apply_application_palette("Windows Classic", persist=False)):
                    change()
                    self.settle()
                    self.window.plot_canvas.draw()
                    self.assertFalse(axes.get_legend().get_visible())
                legend_button.setChecked(True)
                self.window.plot_canvas.draw()
                legend = axes.get_legend()
                self.assertTrue(legend.get_visible())
                self.assertEqual({text.get_color() for text in legend.get_texts()}, {"#000000"})
                self.assertEqual(to_hex(legend.get_frame().get_facecolor()), self.window._current_plot_bg())
                self.window._apply_application_palette("Dark", persist=False)

    def test_analysis_views_show_the_same_ones_whenever_it_is_on(self):
        window, button = self.window, self.window.chk_plot_legend
        self.select(1)
        self.click("phase_analysis")
        analysis = window.inline_analysis

        def legends():
            window.plot_canvas.draw()
            return [tuple(text.get_text() for text in axes.get_legend().get_texts())
                    if axes.get_legend() is not None and axes.get_legend().get_visible() else ()
                    for axes in window.plot_figure.axes]

        def update():
            analysis._queue_diagnostic(analysis.active_key)
            deadline = time.monotonic() + 10.0
            while analysis._analysis_runner.busy and time.monotonic() < deadline:
                self.settle()
            self.settle()
        for page, views, names in (("phase_analysis", analysis.phase_view, ("Magnitude + phase", "Frequency phase-slope fit")),
                                   ("polarization", analysis.pol_view, ("Channel strengths / ratios", "Channel phase difference"))):
            self.click(page)
            for name in names:
                with self.subTest(name):
                    views.setCurrentIndex(views.findText(name))
                    update()
                    shown = legends()
                    self.assertTrue(any(shown))
                    button.setChecked(False)
                    changes = {
                        "Update": update,
                        "Grid": window.chk_plot_grid_visible.toggle,
                        "theme": lambda: window._apply_application_palette("Windows Classic", persist=False),
                        "Hold": lambda: (window.btn_hold.setChecked(True), update()),
                        "in the background": lambda: (setattr(analysis, "_analysis_async_threshold", 0), update()),
                    }
                    for change, make in changes.items():
                        make()
                        self.assertFalse(any(legends()), change)
                    window.btn_hold.setChecked(False)
                    update()
                    button.setChecked(True)
                    self.assertEqual(legends(), shown)
                    for axes in window.plot_figure.axes:
                        if axes.get_legend() is not None:
                            self.assertEqual({text.get_color() for text in axes.get_legend().get_texts()}, {"#000000"})
                    del analysis._analysis_async_threshold
                    update()
                    self.assertEqual(legends(), shown)
                    window._apply_application_palette("Dark", persist=False)

    def test_names_that_begin_with_an_underscore_are_in_all_of_them(self):
        for mode in ("azimuth_rect", "azimuth_polar", "frequency"):
            with self.subTest(mode):
                self.click(mode)
                self.assertEqual(self.names(self.window.plot_ax), self.NAMES)
        lines = self.window.plot_ax.lines
        self.assertEqual({self.window._plot_item_name(line._grim_dataset_key) for line in lines}, set(self.NAMES))
        # With Hold the same curves replace each other, as those of other names do.
        before = len(lines)
        self.window.btn_hold.setChecked(True)
        self.click("frequency")
        self.assertEqual(len(self.window.plot_ax.lines), before)
        self.window.btn_hold.setChecked(False)
        self.click("phase_analysis")
        views = self.window.inline_analysis.phase_view
        views.setCurrentIndex(views.findText("I/Q repeated runs"))
        self.settle()
        self.assertEqual(self.names(self.window.plot_ax), (*self.NAMES, "Complex mean"))

        for mode in ("azimuth_rect", "frequency", "cdf"):
            with self.subTest("Python script", mode=mode):
                figure = plot_datasets(self.datasets, mode=mode, azimuths=[0.0, 1.0], elevations=[0.0],
                                       frequencies=[8.0, 9.0], polarization="HH")
                self.assertEqual(self.names(figure.axes[0]), self.NAMES)
        slide = PlotSpec("p", "frequency", "P", "x", "y", tuple(
            PlotSeries((1.0, 2.0), (1.0, 2.0), label=name) for name in self.NAMES), show_legend=True)
        shown = []
        with patch.object(Figure, "savefig", lambda figure, *_args, **_options: shown.append(self.names(figure.axes[0]))):
            render_plot_png(slide, self.folder / "plot.png", width_points=400.0, height_points=300.0)
        self.assertEqual(shown, [self.NAMES])

    def test_a_band_plotted_twice_with_hold_stands_there_once(self):
        """As a curve does. A band of other cuts is another one, also if it has the same first and last cut."""
        window = self.window
        controls = window._plot_controls_by_tab["plotting"]
        controls["pbp"].setChecked(True)

        def entries():
            self.settle()
            legend = window.plot_ax.get_legend()
            artists = (*window.plot_ax.lines, *window.plot_ax.collections)
            self.assertEqual(len({artist._grim_dataset_key for artist in artists if hasattr(artist, "_grim_dataset_key")}),
                             len(legend.get_texts()))
            self.assertLessEqual(len(window.plot_colorbars), 1)
            return len(legend.get_texts())
        for background in (False, True):
            window._plot_async_threshold = 0 if background else 10**9
            for mode, fill in (("azimuth_rect", "solid"), ("azimuth_polar", "solid"), ("frequency", "solid"),
                               ("azimuth_rect", "heatmap_rcs"), ("azimuth_rect", "heatmap_density")):
                with self.subTest(mode, fill=fill, background=background):
                    window.btn_hold.setChecked(False)
                    window.pbp_fill_mode = fill
                    window.list_az.selectAll()
                    window.list_freq.selectAll()
                    self.select(0)
                    self.click(mode)
                    self.assertEqual(entries(), 1)
                    window.btn_hold.setChecked(True)
                    self.click(mode)
                    self.assertEqual(entries(), 1)
                    self.select(0, 1)
                    self.click(mode)
                    self.assertEqual(entries(), 2)
                    self.click(mode)
                    self.assertEqual(entries(), 2)
                    for row in (5, 6):
                        window.list_az.item(row).setSelected(False)
                    self.click(mode)
                    self.assertEqual(entries(), 4)
                    self.click(mode)
                    self.assertEqual(entries(), 4)
                    window.list_az.selectAll()
                    self.click(mode)
                    self.assertEqual(entries(), 4)

    def test_held_statistics_of_other_azimuths_name_their_sector(self):
        """Percentiles over other azimuths once had the same entry. Alone, a curve needs no sector."""
        window = self.window
        azimuth, elevation = np.arange(0.0, 360.0, 10.0), np.array([0.0, 5.0, 10.0])
        level = 10.0 ** (np.cos(np.deg2rad(azimuth)) / 2.0)[:, None, None, None] * np.ones((36, 3, 3, 1))
        self.add(RcsGrid(azimuth, elevation, [8.0, 9.0, 10.0], ["HH"], rcs=level.astype(complex),
                         units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), "full turn")
        self.select(3)

        def plot(mode, *azimuths):
            window.list_az.clearSelection()
            for row in azimuths:
                window.list_az.item(row).setSelected(True)
            (window.list_freq if mode == "frequency" else window.list_elev).selectAll()
            self.click(mode)
            return [text.get_text() for text in window.plot_ax.get_legend().get_texts()]
        for mode, start in (("frequency", "full turn | Pol HH, El 0 deg, "), ("elevation_sweep", "full turn | Pol HH, Freq 8 GHz, ")):
            with self.subTest(mode):
                window.btn_hold.setChecked(False)
                window.list_elev.clearSelection()
                window.list_freq.clearSelection()
                (window.list_elev if mode == "frequency" else window.list_freq).item(0).setSelected(True)
                alone = start + "P50; n3/3"
                self.assertEqual(plot(mode, 0, 1, 2), [alone])
                window.btn_hold.setChecked(True)
                self.assertEqual(plot(mode, 0, 1, 2), [alone])
                self.assertEqual(plot(mode, 9, 10, 11), [start + f"Az {sector} deg, P50; n3/3" for sector in (
                    "0 to 20", "90 to 110")])
                # A sector through the seam, and one azimuth, whose level is no statistic.
                self.assertEqual(plot(mode, 34, 35, 0, 1)[2:], [start + "Az 340 to 10 deg, P50; n4/4"])
                everything = plot(mode, 18)
                self.assertEqual(len(everything), 4)
                self.assertEqual(len(set(everything)), 4)
                self.assertIn("180", everything[3])
                lines = window.plot_ax.lines
                self.assertEqual({line.get_label().split(" | ")[0] for line in lines}, {"full turn"})
                window.btn_hold.setChecked(False)
                self.assertEqual(plot(mode, 9, 10, 11), [alone])

    def test_a_direction_stored_at_both_ends_of_the_circle_counts_once_in_a_sector_name(self):
        def names(azimuth, *sectors, unit="deg"):
            grid = RcsGrid(azimuth, [0.0], [10.0], ["HH"], rcs=np.ones((len(azimuth), 1, 1, 1), complex),
                           units={"azimuth": unit, "elevation": "deg", "frequency": "GHz"})
            return [sector_text(grid, np.asarray(azimuth)[rows]) for rows in sectors]
        closed, signed, tenths = np.arange(0.0, 361.0), np.arange(-180.0, 181.0), np.arange(3600) * 0.1
        for azimuth, through, seam in ((closed, (closed <= 10.0) | (closed >= 350.0), "350 to 10"),
                                       (signed, np.abs(signed) >= 170.0, "170 to -170"),
                                       (tenths, (tenths < 10.05) | (tenths > 349.95), "350 to 10")):
            beside = np.abs(azimuth - 90.0) < 10.01
            circle = f"{azimuth[0]:.6g} to {azimuth[-1]:.6g}"
            self.assertEqual(names(azimuth, through, azimuth < 1000.0, beside),
                             [f"Az {text} deg" for text in (seam, circle, "80 to 100")])
        self.assertEqual(names(closed, [0, 360]), ["Az 0 deg"])
        # The other end of the circle beside a sector that starts or ends there.
        self.assertEqual(names(closed, (closed <= 10.0) | (closed == 360.0), (closed >= 350.0) | (closed == 0.0),
                               (closed <= 10.0) | (np.abs(closed - 175.0) <= 5.0) | (closed == 360.0)),
                         ["Az 0 to 10 deg", "Az 350 to 0 deg", "Az 0 to 180 deg"])
        self.assertEqual(names(signed, (signed <= -170.0) | (signed == 180.0)), ["Az -180 to -170 deg"])
        self.assertEqual(names(closed, closed != 359.0, closed % 10.0 == 0.0), ["Az 0 to 360 deg"] * 2)
        turned = names(np.deg2rad(closed), (closed <= 10.0) | (closed >= 350.0), closed < 1000.0, unit="rad")
        self.assertEqual(turned, ["Az 6.10865 to 0.174533 rad", "Az 0 to 6.28319 rad"])

    def test_every_run_has_a_dot_that_can_be_seen(self):
        self.click("phase_analysis")
        views = self.window.inline_analysis.phase_view
        views.setCurrentIndex(views.findText("I/Q repeated runs"))
        self.settle()

        def luminance(color):
            c = np.array([int(to_hex(color)[start:start + 2], 16) for start in (1, 3, 5)]) / 255.0
            return np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) @ [0.2126, 0.7152, 0.0722]
        for name in APPLICATION_PALETTES:
            self.window._apply_application_palette(name, persist=False)
            self.window.plot_canvas.draw()
            axes, back = self.window.plot_ax, luminance(self.window._current_plot_bg())
            dots = [line for line in (*axes.lines, *axes.get_legend().legend_handles) if line.get_marker() == "o"]
            self.assertEqual(len(dots), 6)
            for dot in dots:
                with self.subTest(theme=name, color=to_hex(dot.get_markerfacecolor())):
                    contrasts = [(max(back, ink) + 0.05) / (min(back, ink) + 0.05) for ink in map(
                        luminance, (dot.get_markerfacecolor(), dot.get_markeredgecolor()))]
                    self.assertGreater(max(contrasts), 2.5)


class PanelLegends(WindowTestCase):
    """The views of Phase Analysis and Polarization with panels above each other."""
    VIEWS = (("phase_analysis", "Magnitude + phase"), ("phase_analysis", "Frequency phase-slope fit"),
             ("polarization", "Channel strengths / ratios"), ("polarization", "HV / VH reciprocity"),
             ("polarization", "Channel phase difference"))

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        frequency, channels = np.linspace(8.0, 12.0, 41), np.arange(1.0, 5.0)
        for run in (1, 2):
            phase = 40.0 * frequency[:, None] * (0.1 * run + 0.03 * channels)
            field = np.exp(1j * phase) * (1.0 + 0.5 * np.cos(6.0 * frequency[:, None] * channels)) / channels
            self.add(RcsGrid([0.0, 1.0], [0.0], frequency, ["HH", "HV", "VH", "VV"], rcs=np.tile(field, (2, 1, 1, 1)),
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), f"rocket_run_{run}")
        self.select(0, 1)
        for values in (self.window.list_pol, self.window.list_freq):
            values.selectAll()

    def show_view(self, page, name):
        self.click(page)
        analysis = self.window.inline_analysis
        views = analysis.phase_view if page == "phase_analysis" else analysis.pol_view
        self.assertGreaterEqual(views.findText(name), 0)
        views.setCurrentIndex(views.findText(name))
        self.update_view()

    def update_view(self):
        self.window.inline_analysis._queue_diagnostic(self.window.inline_analysis.active_key)
        self.settle()
        self.window.plot_canvas.draw()

    def assert_apart(self):
        figure = self.window.plot_figure
        renderer = figure._get_renderer()
        panels = [axes.get_tightbbox(renderer, for_layout_only=True) for axes in figure.axes]
        titles = [axes.title.get_window_extent(renderer) for axes in figure.axes if axes.get_title()]
        legends = [axes.get_legend().get_window_extent(renderer) for axes in figure.axes
                   if axes.get_legend() is not None and axes.get_legend().get_visible()]
        labels = [axes.yaxis.label.get_window_extent(renderer) for axes in figure.axes]
        for number, legend in enumerate(legends):
            for other in (*panels, *titles, *legends[:number]):
                self.assertFalse(legend.overlaps(other))
            self.assertGreaterEqual(min(legend.x0, legend.y0), -1.0)
            self.assertLessEqual(legend.x1, figure.bbox.x1 + 1.0)
        for upper, lower in zip(labels, labels[1:]):
            self.assertFalse(upper.overlaps(lower))
        return legends

    def test_they_stand_beside_the_panels(self):
        window = self.window
        for page, name in self.VIEWS:
            with self.subTest(name):
                window.btn_hold.setChecked(False)
                window.inline_analysis and window.inline_analysis.dataset_combo.setCurrentIndex(0)
                self.show_view(page, name)
                legends = self.assert_apart()
                self.assertTrue(legends)
                texts = [text.get_text() for axes in window.plot_figure.axes if axes.get_legend() is not None
                         for text in axes.get_legend().get_texts()]
                self.assertFalse([text for text in texts if "rocket_run" in text])     # The title names it.
                narrow = window.plot_ax.bbox.width
                window.chk_plot_legend.setChecked(False)
                window.plot_canvas.draw()
                self.assertFalse(self.assert_apart())
                self.assertGreater(window.plot_ax.bbox.width, narrow + max(legend.width for legend in legends))
                window.chk_plot_legend.setChecked(True)
                window.plot_canvas.draw()
                self.assertTrue(self.assert_apart())
                self.assertAlmostEqual(window.plot_ax.bbox.width, narrow, delta=2.0)
                # With Hold every entry names its dataset, and those of a dataset that is removed go.
                window.btn_hold.setChecked(True)
                window.inline_analysis.dataset_combo.setCurrentIndex(1)
                self.update_view()
                self.assertTrue(self.assert_apart())
                for axes in window.plot_figure.axes:
                    if axes.get_legend() is not None:
                        texts = [text.get_text() for text in axes.get_legend().get_texts()]
                        self.assertEqual(len(set(texts)), len(axes.lines))
                        for run in (1, 2):
                            self.assertEqual(sum(f"run_{run}" in text for text in texts), len(axes.lines) // 2)
                window._remove_plot_dataset(window.plot_ax.lines[-1]._grim_dataset_key)
                window.plot_canvas.draw()
                self.assertTrue(self.assert_apart())

    def test_with_hold_the_entries_name_the_looks(self):
        """Two azimuths of the same dataset: the title doesn't tell them apart."""
        for page, name in self.VIEWS:
            with self.subTest(name):
                self.window.btn_hold.setChecked(False)
                for azimuth in (0, 1):
                    self.window.list_az.clearSelection()
                    self.window.list_az.item(azimuth).setSelected(True)
                    self.settle()
                    self.show_view(page, name)
                    self.window.btn_hold.setChecked(True)
                self.assertTrue(self.assert_apart())
                for axes in self.window.plot_figure.axes:
                    if axes.get_legend() is not None:
                        texts = [text.get_text().replace("\n", " ") for text in axes.get_legend().get_texts()]
                        self.assertEqual(len(set(texts)), len(axes.lines))
                        for azimuth in (0, 1):
                            look = f"azimuth={azimuth} deg"
                            self.assertEqual(sum(text.split(" · ")[0] == look for text in texts), len(axes.lines) // 2, texts)

    def test_with_hold_the_magnitude_panel_names_the_datasets(self):
        self.check_panel_of_datasets("Magnitude + phase", 0, "Wrapped")

    def test_with_hold_the_residual_panel_names_the_datasets(self):
        self.check_panel_of_datasets("Frequency phase-slope fit", 1, "Local unwrapped phase")

    def check_panel_of_datasets(self, view, number, same_color):
        """A panel with one curve for each dataset, which has the color of its curve ``same_color`` in the other panel."""
        window = self.window
        self.show_view("phase_analysis", view)

        def curves():
            return window.plot_figure.axes[number].get_legend_handles_labels()[0]

        def names():
            window.plot_canvas.draw()
            legend = window.plot_figure.axes[number].get_legend()
            self.assert_apart()
            return [text.get_text() for text in legend.get_texts()] if legend is not None and legend.get_visible() else None

        def assert_same_colors():
            others = [line for line in window.plot_figure.axes[1 - number].lines if line.get_label().endswith(same_color)]
            for value in (Line2D.get_color, lambda line: line._grim_dataset_key):
                self.assertEqual([value(line) for line in curves()], [value(line) for line in others])
        self.assertIsNone(names())     # The title names a single one.
        window.chk_plot_legend.setChecked(False)
        window.chk_plot_legend.setChecked(True)
        self.assertIsNone(names())
        window.btn_hold.setChecked(True)
        window.inline_analysis.dataset_combo.setCurrentIndex(1)
        self.update_view()
        self.assertEqual(names(), ["rocket_run_1", "rocket_run_2"])
        assert_same_colors()
        colors = [line.get_color() for line in curves()]
        self.assertEqual(len(set(colors)), 2)
        window.chk_plot_legend.setChecked(False)
        self.assertIsNone(names())
        window.chk_plot_legend.setChecked(True)
        self.assertEqual(names(), ["rocket_run_1", "rocket_run_2"])
        # A color for a dataset holds for new curves, too, and can be taken back.
        key = curves()[1]._grim_dataset_key
        window._set_dataset_plot_style([key], color="#ff00ff")
        self.update_view()
        self.assertEqual(curves()[1].get_color(), "#ff00ff")
        assert_same_colors()
        window._set_dataset_plot_style([key])
        self.assertNotIn(curves()[1].get_color(), ("#ff00ff", colors[0]))
        assert_same_colors()
        window._remove_plot_dataset(key)
        self.assertIsNone(names())
        # Ten cuts have different colors, also with many markers on them, and one that is drawn again keeps its own.
        grid = window.table.item(0, 0).data(Qt.UserRole)
        self.add(RcsGrid(np.arange(9.0), [0.0], grid.frequencies, ["HH"], rcs=np.tile(grid.rcs[:1, :, :, :1], (9, 1, 1, 1)),
                         units=grid.units), "nine")
        self.select(2)
        for azimuth in range(9):
            window.list_az.clearSelection()
            window.list_az.item(azimuth).setSelected(True)
            self.settle()
            self.show_view("phase_analysis", view)
            for sample in (5, 15, 25):
                window._add_plot_marker(curves()[-1], sample)
        self.assertEqual(len(curves()), 10)
        color = curves()[-1].get_color()
        for azimuth in (0, 8):
            self.assertEqual(len({line.get_color() for line in curves()}), 10)
            assert_same_colors()
            window.list_az.clearSelection()
            window.list_az.item(azimuth).setSelected(True)
            self.settle()
            self.show_view("phase_analysis", view)
        self.assertEqual(len(curves()), 10)
        self.assertEqual(curves()[-1].get_color(), color)
        # In a low window, there is room for both legends below each other only.
        window.plot_figure.set_dpi(100)
        for height in (720, 640):
            window.resize(1280, height)
            self.settle()
            self.assertEqual(len(names()), 10)

    def test_with_hold_a_phase_residual_names_the_datasets(self):
        window = self.window
        grid = window.table.item(0, 0).data(Qt.UserRole)

        def add(run, name):
            self.add(RcsGrid(np.arange(9.0), [0.0], grid.frequencies, ["HH"], units=grid.units,
                             rcs=np.tile(grid.rcs[:1, :, :, :1] ** run, (9, 1, 1, 1))), name)
        for run in (1, 2, 3):
            add(run, f"plate {run}")
        self.select(2, 3, 4)
        self.show_view("phase_analysis", "Phase residual A − B")
        first, second = window.inline_analysis.dataset_combo, window.inline_analysis.reference_combo

        def show(a, b):
            for combo, run in ((first, a), (second, b)):
                combo.setCurrentIndex(combo.findText(f"plate {run}"))
                self.settle()

        def names():
            window.plot_canvas.draw()
            self.assert_apart()
            axes, = window.plot_figure.axes
            self.assertEqual(len({line.get_color() for line in axes.lines}), len(axes.lines))
            legend = axes.get_legend()
            return [text.get_text() for text in legend.get_texts()] if legend is not None and legend.get_visible() else None
        show(1, 2)
        self.assertIsNone(names())     # The title names a single one.
        window.btn_hold.setChecked(True)
        show(3, 2)
        self.assertEqual(names(), ["plate 1", "plate 3"])     # The title names what is subtracted from both.
        window.chk_plot_legend.setChecked(False)
        self.assertIsNone(names())
        window.chk_plot_legend.setChecked(True)
        # Another B adds a curve, too.
        show(3, 1)
        self.assertEqual(names(), ["plate 1 minus plate 2", "plate 3 minus plate 2", "plate 3 minus plate 1"])
        window._remove_plot_dataset(window.plot_ax.lines[0]._grim_dataset_key)
        self.assertEqual(names(), ["minus plate 2", "minus plate 1"])
        self.update_view()
        self.assertEqual(names(), ["minus plate 2", "minus plate 1"])
        # What is subtracted stands right after the dataset, and not after the place.
        window.inline_analysis.fixed["azimuth"].setCurrentIndex(2)
        self.settle()
        self.assertEqual([name.replace("\n", " ") for name in names()],
                         ["minus plate 2 | azimuth=0 deg", "minus plate 1 | azimuth=0 deg", "minus plate 1 | azimuth=2 deg"])
        show(1, 2)
        self.assertEqual(names()[-1].replace("\n", " "), "plate 1 minus plate 2 | azimuth=2 deg")
        # Long names lose their middle, but not the place.
        add(4, "plate of ten by ten inches, calibrated with the sphere")
        add(5, "support without a target, with the lid shut")
        window._clear_plot()
        self.select(2, 5, 6)
        self.show_view("phase_analysis", "Phase residual A − B")
        for combo, number in ((second, 0), (first, 1), (second, 2), (window.inline_analysis.fixed["azimuth"], 1)):
            combo.setCurrentIndex(number)
            self.settle()
        self.assertRegex(names()[-1].replace("\n", " "), r"^plate … sphere minus support … (with )?the lid shut \| azimuth=1 deg$")
        # Nine looks have different colors, also after one is drawn again.
        window._clear_plot()
        self.select(2, 3)
        for azimuth in (*range(9), 4, 7):
            window.list_az.clearSelection()
            window.list_az.item(azimuth).setSelected(True)
            self.settle()
            self.show_view("phase_analysis", "Phase residual A − B")
        self.assertEqual(sorted(names()), [f"azimuth={azimuth} deg" for azimuth in range(9)])

    def test_a_title_wider_than_the_plot_stays_apart_from_the_y_label(self):
        window, grid = self.window, self.window.table.item(0, 0).data(Qt.UserRole)
        self.use_normal_letters()
        for name in ("rocket run 1", "rocket run 2", "empty range day 1", "empty range day 2"):
            self.add(grid, name)
        self.select(2, 3, 4, 5)
        self.show_view("phase_analysis", "Phase residual A − B")
        first, second = window.inline_analysis.dataset_combo, window.inline_analysis.reference_combo
        window.btn_hold.setChecked(True)
        for combo, number in ((second, 2), (first, 1), (second, 3)):
            combo.setCurrentIndex(number)
            self.settle()
        axes, = window.plot_figure.axes
        self.assertEqual(len(axes.lines), 4)
        for size, least, most in (((1100, 700), 8.0, 9.9), ((1280, 720), 8.0, 10.0), ((1500, 900), 10.0, 10.0)):
            window.resize(*size)
            self.settle()
            for _ in range(3):
                window.plot_canvas.draw()
                with self.subTest(size=size):
                    self.assertFalse(axes.yaxis.label.get_window_extent().overlaps(axes.title.get_window_extent()))
                    self.assertGreaterEqual(axes.yaxis.label.get_fontsize(), least)
                    self.assertLessEqual(axes.yaxis.label.get_fontsize(), most)

    def test_y_labels_stay_apart(self):
        for size in ((1500, 900), (1280, 720)):
            self.window.resize(*size)
            for page, name in (*self.VIEWS, ("phase_analysis", "Magnitude + phase")):
                with self.subTest(name, size=size):
                    self.show_view(page, name)
                    self.assert_apart()
        # In a high window they have their own size again.
        self.window.resize(1500, 1600)
        self.settle()
        self.window.plot_canvas.draw()
        self.assertEqual([axes.yaxis.label.get_fontsize() for axes in self.window.plot_figure.axes], [10.0, 10.0])

    def test_a_dragged_one_stays_where_it_is(self):
        self.show_view("phase_analysis", "Magnitude + phase")
        canvas, legend = self.window.plot_canvas, self.window.plot_figure.axes[1].get_legend()
        start = legend.get_window_extent()
        x, y = start.x0 + start.width / 2.0, start.y1 - 8.0

        def mouse(name, moved):
            canvas.callbacks.process(name, MouseEvent(name, canvas, x - moved, y + moved, button=1))
        for moved in (0.0, 60.0):     # A click alone moves nothing.
            mouse("button_press_event", 0.0)
            mouse("motion_notify_event", moved)
            mouse("button_release_event", moved)
            for _ in range(2):
                canvas.draw()
            self.assertIs(self.window.plot_figure.axes[1].get_legend(), legend)
            self.assertAlmostEqual(legend.get_window_extent().x0, start.x0 - moved, delta=1.0)
            self.assertAlmostEqual(legend.get_window_extent().y0, start.y0 + moved, delta=1.0)


class PhaseAnalysisOptions(WindowTestCase):
    """What is chosen in Parameters and in Options holds until something else is chosen."""

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        frequency = np.linspace(8.0, 12.0, 11)
        for name, azimuths, elevations, scale, channels in (
                ("turn", np.arange(0.0, 360.0, 10.0), [0.0, 5.0], 1.0, ["HH", "HV", "VH", "VV"]),
                ("signed", np.arange(-180.0, 180.0, 10.0), [5.0, 0.0, 10.0], 1000.0, ["VV", "VH", "HH", "HV"]),
                ("coarse", np.arange(5.0, 365.0, 20.0), [5.0], 1.0, ["HV", "VH"])):
            field = np.ones((len(azimuths), len(elevations), 11, len(channels)), dtype=complex)
            self.add(RcsGrid(azimuths, elevations, frequency * scale, channels, rcs=field,
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz" if scale == 1.0 else "MHz"}), name)
        self.window.table.setCurrentCell(0, 0)
        self.select(0, 1, 2)
        self.choose(azimuth=34, elevation=1, channel="VV")
        self.window.list_freq.selectAll()
        self.click("phase_analysis")
        self.analysis = self.window.inline_analysis
        self.view(self.analysis.phase_view, "Magnitude + phase")

    def choose(self, azimuth=None, elevation=None, channel=None):
        window = self.window
        channels = [window.list_pol.item(row).text() for row in range(window.list_pol.count())]
        for values, row in ((window.list_az, azimuth), (window.list_elev, elevation),
                            (window.list_pol, None if channel is None else channels.index(channel))):
            if row is not None:
                values.clearSelection()
                values.item(row).setSelected(True)
        self.settle()

    def view(self, views, name):
        views.setCurrentIndex(views.findText(name))
        self.settle()

    def dataset(self, combo, name):
        combo.setCurrentIndex(combo.findText(name))
        self.settle()

    def update(self):
        self.analysis.refresh_button.click()
        self.settle()

    def title(self):
        return self.window.plot_figure.axes[0].get_title()

    def test_another_dataset_keeps_the_channel_and_the_place(self):
        analysis = self.analysis
        self.assertEqual(self.title(), "turn | VV | azimuth=340 deg, elevation=5 deg")
        self.dataset(analysis.dataset_combo, "signed")
        self.assertEqual(self.title(), "signed | VV | azimuth=-20 deg, elevation=5 deg")
        self.assertNotIn("has no", analysis.summary.text())
        # The line above the plot says what a dataset doesn't have, and the next dataset has it again.
        self.dataset(analysis.dataset_combo, "coarse")
        self.assertEqual(self.title(), "coarse | HV | azimuth=345 deg, elevation=5 deg")
        self.assertIn("coarse has no azimuth=340 deg, VV: this is azimuth=345 deg, HV.", analysis.summary.text())
        self.dataset(analysis.dataset_combo, "turn")
        self.assertEqual(self.title(), "turn | VV | azimuth=340 deg, elevation=5 deg")
        self.assertNotIn("has no", analysis.summary.text())
        # Also if B doesn't have the place that is shown instead, which nobody chose.
        self.dataset(analysis.dataset_combo, "coarse")
        self.dataset(analysis.reference_combo, "turn")
        self.view(analysis.phase_view, "Phase residual A − B")
        self.assertRegex(analysis.summary.text(), r"^coarse has no azimuth=340 deg, VV: this is azimuth=345 deg, HV\. "
                                                  r"Analysis unavailable: turn has no matching azimuth=345 deg cut\.$")
        self.dataset(analysis.dataset_combo, "turn")
        self.view(analysis.phase_view, "Magnitude + phase")
        # The nearest azimuth can lie beyond the seam: 178 for -180, and not 188.
        for unit, scale in (("deg", 1.0), ("rad", np.pi / 180.0)):
            source, other = (RcsGrid(azimuths, [0.0], [10.0], ["HH"], rcs=np.ones((len(azimuths), 1, 1, 1), dtype=complex),
                                     units={"azimuth": name, "elevation": "deg", "frequency": "GHz"})
                             for azimuths, name in ((np.arange(-180.0, 180.0, 10.0), "deg"), (np.arange(8.0, 360.0, 10.0) * scale, unit)))
            self.assertEqual(nearest_sample(source, other, "azimuth", 0)[:2], (17, False))
        # The axis of the cut has no place that could be missing.
        self.view(analysis.axis_combo, "Azimuth")
        self.dataset(analysis.dataset_combo, "coarse")
        self.assertIn("coarse has no VV: this is HV.", analysis.summary.text())
        self.view(analysis.axis_combo, "Frequency")
        # A place chosen in Options holds for the next dataset, and Update takes the one in Parameters.
        self.dataset(analysis.dataset_combo, "signed")
        self.view(analysis.fixed["azimuth"], "-90 deg")
        self.view(analysis.fixed["polarization"], "VH")
        self.dataset(analysis.dataset_combo, "turn")
        self.assertEqual(self.title(), "turn | VH | azimuth=270 deg, elevation=5 deg")
        self.update()
        self.assertEqual(self.title(), "turn | VV | azimuth=340 deg, elevation=5 deg")

    def test_datasets_without_a_common_sample(self):
        """Nothing is interpolated. Then the line above the plot says why there is nothing to compare."""
        analysis, frequency = self.analysis, np.linspace(8.0, 12.0, 11)
        for name, frequencies in (("between", frequency + 0.2), ("wide steps", frequency[::2])):
            self.add(RcsGrid(np.arange(0.0, 360.0, 10.0), [0.0, 5.0], frequencies, ["VV"],
                             rcs=np.ones((36, 2, len(frequencies), 1), dtype=complex),
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        self.select(0, 1, 3, 4)

        def check(name, where=None):
            for view in ("Phase residual A − B", "I/Q overlay A / B", "I/Q difference A − B"):
                self.dataset(analysis.reference_combo, name)
                self.view(analysis.phase_view, view)
                with self.subTest(name, view=view, where=where):
                    said = f"turn and {name} have no common frequency{where}, so there is nothing to compare."
                    if where is None:
                        self.assertNotIn("no common", analysis.summary.text())
                        self.assertNotIn("unavailable", analysis.summary.text())
                    elif view.startswith("I/Q"):
                        self.assertEqual(analysis.summary.text(), f"Analysis unavailable: {said}")
                    else:
                        self.assertEqual(analysis.summary.text(), said)
        self.update()
        self.assertEqual(analysis.dataset_combo.currentText(), "turn")
        check("between", "")
        check("signed")     # The same frequencies in MHz.
        check("wide steps")
        # They have others in common.
        analysis.region_start.setValue(8.3)
        analysis.region_stop.setValue(8.5)
        analysis.use_region.setChecked(True)
        check("signed")
        check("wide steps", " in the region")
        check("between", "")
        analysis.use_region.setChecked(False)
        self.window.list_freq.clearSelection()
        self.window.list_freq.item(1).setSelected(True)
        self.update()
        check("wide steps", " among the selected samples")
        check("signed")

    def test_common_samples_without_a_phase(self):
        """Then Phase residual A − B is empty, too, and the line above the plot says which dataset is the reason."""
        analysis, window = self.analysis, self.window
        units = {"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}
        azimuths, elevations, frequency = np.arange(0.0, 360.0, 10.0), [0.0, 5.0], np.linspace(8.0, 12.0, 11)
        for name, bad in (("gap", slice(None)), ("late", slice(0, 6)), ("early", slice(6, None))):
            field = np.ones((36, 2, 11, 1), dtype=complex)
            field[:, :, bad] = np.nan
            self.add(RcsGrid(azimuths, elevations, frequency, ["VV"], rcs=field, units=units), name)
        self.add(RcsGrid(azimuths, elevations, frequency, ["VV"], rcs_power=np.ones((36, 2, 11, 1)), units=units), "strength")
        self.add(RcsGrid(azimuths, elevations, frequency + 0.2, ["VV"], rcs=np.ones((36, 2, 11, 1)), units=units), "between")
        self.select(0, 1, *range(3, 8))
        self.update()
        self.view(analysis.phase_view, "Phase residual A − B")

        def said(first, second):
            self.dataset(analysis.dataset_combo, first)
            self.dataset(analysis.reference_combo, second)
            text = analysis.summary.text()
            self.assertTrue(text.startswith("Phase A − B at matching") or text.endswith(", so there is nothing to compare."), text)
            return text.removesuffix(", so there is nothing to compare.")
        usual = said("turn", "signed")
        for first, second, reason in (
                ("turn", "gap", "gap has no data at the common frequencies"),
                ("gap", "turn", "gap has no data at the common frequencies"),
                ("turn", "strength", "strength has no phase at the common frequencies"),
                ("gap", "strength", "gap has no data and strength has no phase at the common frequencies"),
                ("late", "early", "late and early have no usable phase at the same frequency"),
                ("turn", "late", usual), ("early", "turn", usual)):
            with self.subTest(first, second=second):
                self.assertEqual(said(first, second), reason)
        self.view(analysis.axis_combo, "Azimuth")
        self.assertEqual(said("turn", "gap"), "gap has no data at the common azimuths among the selected samples")
        self.view(analysis.axis_combo, "Frequency")
        analysis.region_start.setValue(8.0)
        analysis.region_stop.setValue(9.0)
        analysis.use_region.setChecked(True)
        self.assertEqual(said("turn", "late"), "late has no data at the common frequencies in the region")
        self.assertEqual(said("turn", "early"), usual)
        analysis.use_region.setChecked(False)

        # With Hold, what has no curve has no entry in the legend, and the title names the last curve.
        def shown():
            axes, = window.plot_figure.axes
            legend = axes.get_legend()
            return (axes.get_title().split("\nminus ")[1].split(" | ")[0],
                    [text.get_text() for text in legend.get_texts()] if legend is not None and legend.get_visible() else None)
        said("turn", "signed")
        window.btn_hold.setChecked(True)
        for name in ("between", "gap", "strength"):
            said("turn", name)
            self.assertEqual(shown(), ("signed", None))
        said("turn", "late")
        said("turn", "between")
        self.assertEqual(shown(), ("late", ["minus signed", "minus late"]))
        analysis.region_start.setValue(8.0)
        analysis.region_stop.setValue(9.0)
        analysis.use_region.setChecked(True)
        self.assertEqual(said("turn", "late"), "late has no data at the common frequencies in the region")
        self.assertEqual(shown(), ("signed", None))     # It replaces its curve.
        analysis.use_region.setChecked(False)
        self.update()
        self.assertEqual(shown(), ("late", ["minus signed", "minus late"]))
        window.btn_hold.setChecked(False)
        said("turn", "gap")
        self.assertEqual(shown(), ("gap", None))
        self.click("measure")
        self.assertEqual(analysis.trace_combo.count(), 1)     # There is no curve to measure.

    def test_iq_views_of_common_samples_without_data(self):
        """The line above the plot says which dataset is the reason, and the points of the other one stay."""
        analysis, units = self.analysis, {"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}
        azimuths, elevations, frequency = np.arange(0.0, 360.0, 10.0), [0.0, 5.0], np.linspace(8.0, 12.0, 11)
        for name, bad, value in (("full", slice(0), 1), ("twin", slice(0), 1), ("gap", slice(None), np.nan),
                                 ("late", slice(0, 6), np.nan), ("early", slice(6, None), np.nan), ("zero", slice(None), 0)):
            field = np.ones((36, 2, 11, 1), dtype=complex)
            field[:, :, bad] = value
            self.add(RcsGrid(azimuths, elevations, frequency, ["VV"], rcs=field, units=units), name)
        self.add(RcsGrid(azimuths, elevations, frequency, ["VV"], rcs_power=np.ones((36, 2, 11, 1)), units=units), "strength")
        self.select(*range(3, 10))
        self.update()
        scale = analysis.iq_controls.scale_combo
        nothing = ", so there is nothing to compare."
        gap = "gap has no data at the common frequencies" + nothing
        strength = "strength has no phase at the common frequencies" + nothing
        both = "gap has no data and strength has no phase at the common frequencies" + nothing
        apart = "late and early have no usable phase at the same frequency" + nothing
        # A zero is a value, but it has no direction. Equal fields can be compared, too.
        zero = "zero has no phase at the common frequencies" + nothing
        for view, cases in (
                ("I/Q overlay A / B", (("full", "gap", gap, (11, 0)), ("gap", "full", gap, (0, 11)),
                                       ("full", "strength", strength, (11, 0)), ("gap", "strength", both, (0, 0)),
                                       ("late", "early", None, (5, 6)), ("full", "late", None, (11, 5)),
                                       ("full", "zero", {"phase_only": zero}, None), ("full", "twin", None, (11, 11)))),
                ("I/Q difference A − B", (("full", "gap", gap, (0,)), ("gap", "full", gap, (0,)),
                                          ("full", "strength", strength, (0,)), ("gap", "strength", both, (0,)),
                                          ("late", "early", apart, (0,)), ("full", "late", None, None),
                                          ("zero", "gap", gap, (0,)), ("full", "zero", None, (11,)),
                                          ("full", "twin", None, None)))):
            self.view(analysis.phase_view, view)
            for scaling in ("native", "phase_only"):
                scale.setCurrentIndex(scale.findData(scaling))
                self.settle()
                for first, second, said, points in cases:
                    with self.subTest(view, scale=scaling, first=first, second=second):
                        self.dataset(analysis.dataset_combo, first)
                        self.dataset(analysis.reference_combo, second)
                        if isinstance(said, dict):
                            said = said.get(scaling)
                        text = analysis.summary.text()
                        if said is None:
                            self.assertNotIn("nothing to compare", text)
                        else:
                            self.assertEqual(text, said)
                        if points is not None:
                            series = analysis._iq_controller.series
                            self.assertEqual(tuple(np.count_nonzero(each["valid"]) for each in series), points)
            scale.setCurrentIndex(0)
            self.settle()
            self.dataset(analysis.dataset_combo, "full")
            self.dataset(analysis.reference_combo, "late")
            self.assertNotIn("nothing to compare", analysis.summary.text())
            analysis.region_start.setValue(8.0)
            analysis.region_stop.setValue(9.0)
            analysis.use_region.setChecked(True)
            self.update()
            self.assertEqual(analysis.summary.text(), "late has no data at the common frequencies in the region" + nothing)
            analysis.use_region.setChecked(False)
            self.update()
            self.assertNotIn("nothing to compare", analysis.summary.text())

    def test_errors_can_be_read_in_every_theme(self):
        def bright(color):
            parts = np.array(color.getRgbF()[:3])
            return np.where(parts <= 0.04045, parts / 12.92, ((parts + 0.055) / 1.055) ** 2.4) @ (0.2126, 0.7152, 0.0722)

        def contrast(label):
            label.ensurePolished()
            ink = bright(label.palette().color(label.foregroundRole()))
            backs = [bright(QColor(window.application_palette[name])) for name in ("win_bg", "panel_bg")]
            return min((max(ink, back) + 0.05) / (min(ink, back) + 0.05) for back in backs)
        analysis, window = self.analysis, self.window
        self.view(analysis.axis_combo, "Azimuth")
        self.view(analysis.phase_view, "Frequency phase-slope fit")
        self.assertIn("Analysis unavailable", analysis.summary.text())
        dialog = SectorStatisticsDialog(window._plot_contexts["plotting"].analysis_controls, [0.0, 10.0], parent=window)
        self.addCleanup(dialog.deleteLater)
        dialog._show_error("Enter a start below the stop in row 1.")
        for name in APPLICATION_PALETTES:     # It changes while the texts are shown.
            window._apply_application_palette(name, persist=False)
            for label in (analysis.summary, dialog.error_label):
                with self.subTest(name, text=label.text()):
                    self.assertGreaterEqual(contrast(label), 4.5)
                    self.assertNotEqual(label.palette().color(label.foregroundRole()).name(), window.application_palette["text"])
        self.view(analysis.axis_combo, "Frequency")
        self.assertEqual(analysis.summary.palette().color(analysis.summary.foregroundRole()).name(), window.application_palette["text"])

    def test_an_unavailable_analysis_leaves_no_other_plot(self):
        """The plot of other datasets, or of another view, would look like the result."""
        analysis, window = self.analysis, self.window

        def curves():
            return [line for axes in window.plot_figure.axes for line in axes.lines if len(line.get_xdata())]

        def unavailable(reason):
            self.assertEqual(curves(), [])
            self.assertEqual([axes.get_title() for axes in window.plot_figure.axes], [""])
            self.assertRegex(analysis.summary.text(), f"Analysis unavailable: {reason}")
            self.assertEqual(window.status.currentMessage(), analysis.summary.text())
        self.view(analysis.phase_view, "I/Q overlay A / B")
        for hold in (False, True):      # This view draws anew with Hold, too.
            window.btn_hold.setChecked(hold)
            self.dataset(analysis.dataset_combo, "turn")
            shown = len(curves())
            self.assertGreater(shown, 0)
            self.dataset(analysis.dataset_combo, "coarse")
            unavailable("signed has no matching azimuth=345 deg cut")
            self.dataset(analysis.dataset_combo, "turn")
            self.assertEqual(len(curves()), shown)
        window.btn_hold.setChecked(False)
        # The view has the same limits and markers afterward.
        window.btn_auto_scale.setChecked(False)
        self.view(analysis.phase_view, "Frequency phase-slope fit")
        window.plot_figure.axes[0].set_xlim(9.0, 10.0)
        window._add_plot_marker(window._marker_lines()[0], 3)
        self.view(analysis.axis_combo, "Azimuth")
        unavailable("Select Frequency as the cut axis")
        self.view(analysis.axis_combo, "Azimuth")
        self.view(analysis.axis_combo, "Frequency")
        np.testing.assert_allclose(window.plot_figure.axes[0].get_xlim(), (9.0, 10.0))
        self.assertEqual(len(window._plot_marker_list()), 1)
        window.btn_auto_scale.setChecked(True)
        # With Hold, the curves of this view stay, and those of another view don't.
        window.btn_hold.setChecked(True)
        self.dataset(analysis.dataset_combo, "coarse")
        held = curves()
        self.view(analysis.axis_combo, "Azimuth")
        self.assertIn("Analysis unavailable", analysis.summary.text())
        self.assertEqual(curves(), held)
        self.view(analysis.axis_combo, "Frequency")
        self.assertEqual(len(curves()), len(held))
        self.view(analysis.phase_view, "I/Q overlay A / B")
        unavailable("signed has no matching")
        window.btn_hold.setChecked(False)
        # An ordinary plot, and a replot after the panel was closed.
        self.click("azimuth_rect")
        self.assertTrue(curves())
        self.click("phase_analysis")
        unavailable("coarse and signed have no common azimuth")
        self.assertFalse(analysis.isHidden())
        self.dataset(analysis.dataset_combo, "turn")
        self.assertTrue(curves())
        analysis.deactivate()
        self.assertTrue(curves())
        self.dataset(analysis.dataset_combo, "coarse")
        window._render_plot_mode(window.last_plot_mode)
        self.settle()
        self.assertTrue(analysis.isHidden())
        unavailable("coarse and signed have no common azimuth")
        # Polarization without a dataset.
        self.dataset(analysis.dataset_combo, "turn")
        self.click("polarization")
        self.assertTrue(curves())
        self.select()
        self.update()
        unavailable("Select a dataset")

    def test_limits_of_an_older_plot_do_not_come_back(self):
        """Without Auto Scale, an analysis that is unavailable for a moment keeps the limits, but only once."""
        analysis, window = self.analysis, self.window
        window.btn_auto_scale.setChecked(False)

        def limits(*wanted):
            if wanted:
                window.plot_figure.axes[0].set_xlim(*wanted)
            return window.plot_figure.axes[0].get_xlim()
        self.view(analysis.phase_view, "Phase residual A − B")
        limits(10.5, 11.0)
        self.dataset(analysis.reference_combo, "coarse")
        self.assertIn("Analysis unavailable", analysis.summary.text())
        self.dataset(analysis.reference_combo, "signed")
        np.testing.assert_allclose(limits(), (10.5, 11.0))
        limits(8.5, 9.5)
        # The plot is cleared in another way.
        self.set_auto_plot(True)
        self.select()
        self.assertFalse([line for line in window.plot_figure.axes[0].lines if len(line.get_xdata())])
        self.select(0, 1, 2)
        self.choose(azimuth=34, elevation=1, channel="VV")
        window.list_freq.selectAll()
        self.click("phase_analysis")
        self.dataset(analysis.reference_combo, "signed")
        self.assertNotIn("unavailable", analysis.summary.text())
        low, high = limits()
        self.assertLessEqual(low, 8.0)
        self.assertGreaterEqual(high, 12.0)

    def test_views_of_a_dataset_without_data_or_phase(self):
        """They are empty, and the line above the plot says why."""
        analysis, units = self.analysis, {"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}
        azimuths, elevations, frequency = np.arange(0.0, 360.0, 10.0), [0.0, 5.0], np.linspace(8.0, 12.0, 11)
        for name, bad, value in (("full", slice(0), 1), ("late", slice(0, 6), np.nan),
                                 ("gap", slice(None), np.nan), ("zero", slice(None), 0)):
            field = np.ones((36, 2, 11, 1), dtype=complex)
            field[18:, :, bad] = value     # The chosen azimuth is 340 degrees.
            self.add(RcsGrid(azimuths, elevations, frequency, ["VV"], rcs=field, units=units), name)
        self.add(RcsGrid(azimuths, elevations, frequency, ["VV"], rcs_power=np.ones((36, 2, 11, 1)), units=units), "strength")
        self.select(*range(3, 8))
        self.update()
        scale = analysis.iq_controls.scale_combo
        for view, missing, scalings in (("I/Q trajectory", "curve", ("native", "phase_only")),
                                        ("I/Q phase / delay compensation", "curve", ("native", "phase_only")),
                                        ("I/Q repeated runs", "point", ("native",)),
                                        ("Frequency phase-slope fit", "curve", ("phase_only",))):
            self.view(analysis.phase_view, view)
            for scaling in scalings:
                if view.startswith("I/Q"):
                    scale.setCurrentIndex(scale.findData(scaling))
                    self.settle()
                for name, lacks in (("gap", "data"), ("strength", "phase"), ("late", None), ("full", None),
                                    # A zero is a value, but it has no direction.
                                    ("zero", "phase" if scaling == "phase_only" else None)):
                    with self.subTest(view, scale=scaling, name=name):
                        self.dataset(analysis.dataset_combo, name)
                        if lacks is None:
                            self.assertNotIn("so it has no", analysis.summary.text())
                        else:
                            self.assertEqual(analysis.summary.text(), f"{name} has no {lacks}, so it has no {missing}.")
            scale.setCurrentIndex(0)
            self.settle()
        # A dataset can have data, but not in the region or in the selected samples.
        self.view(analysis.phase_view, "I/Q trajectory")
        self.dataset(analysis.dataset_combo, "late")
        self.assertNotIn("so it has no", analysis.summary.text())
        analysis.region_start.setValue(8.0)
        analysis.region_stop.setValue(9.0)
        analysis.use_region.setChecked(True)
        self.update()
        self.assertEqual(analysis.summary.text(), "late has no data in the region, so it has no curve.")
        analysis.use_region.setChecked(False)
        self.window.table.setCurrentCell(4, 0)     # The selected samples are those of the active dataset.
        self.select(*range(3, 8))
        self.choose(azimuth=34)
        self.window.list_freq.clearSelection()
        for row in range(3):
            self.window.list_freq.item(row).setSelected(True)
        self.update()
        self.assertEqual(analysis.summary.text(), "late has no data among the selected samples, so it has no curve.")

    def test_a_missing_channel_is_named(self):
        analysis = self.analysis
        self.add(RcsGrid(np.arange(0.0, 360.0, 10.0), [0.0, 5.0], np.linspace(8.0, 12.0, 11), ["HH"],
                         rcs=np.ones((36, 2, 11, 1), dtype=complex),
                         units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), "only HH")
        self.select(0, 3)
        self.update()
        self.assertEqual(self.title(), "turn | VV | azimuth=340 deg, elevation=5 deg")
        for view in ("Phase residual A − B", "I/Q overlay A / B", "I/Q difference A − B"):
            with self.subTest(view):
                self.view(analysis.phase_view, view)
                self.assertEqual(analysis.summary.text(), "Analysis unavailable: only HH has no VV channel.")

    def add_rising(self):
        """Select a dataset that has another level at each elevation: 20, 40, 60, and 80 dB."""
        field = np.ones((36, 4, 11, 2), dtype=complex) * np.array([10.0, 100.0, 1000.0, 10000.0])[:, None, None]
        self.add(RcsGrid(np.arange(0.0, 360.0, 10.0), [0.0, 5.0, 10.0, 15.0], np.linspace(8.0, 12.0, 11), ["HH", "VV"],
                         rcs=field * 1j, units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), "rising")
        self.window.table.setCurrentCell(3, 0)
        self.select(3)
        self.choose(azimuth=0, elevation=0, channel="VV")
        self.window.list_freq.selectAll()
        self.update()

    def levels(self):
        """The largest value of each curve in the upper plot."""
        iq = self.analysis._iq_controller
        curves = ([series["db"] for series in iq.series] if iq is not None else
                  [np.asarray(line.get_ydata()) for line in self.window.plot_figure.axes[0].lines])
        return {round(float(np.max(values))) for values in curves if len(values) > 2}

    def colors(self):
        """The color of each curve in the upper plot, by its largest value and its label."""
        return {(round(float(np.max(line.get_ydata()))), line.get_label()): line.get_color()
                for line in self.window.plot_figure.axes[0].lines if getattr(line, "_grim_dataset_key", None) is not None}

    def sweep(self, axis):
        """Export a sweep, and return its result and, for each picture, the step and the largest value of the plot in dB."""
        window, bar, taken = self.window, self.window.plot_slider, []
        bar.combo_axis.setCurrentIndex(bar.combo_axis.findData(axis))
        self.settle()
        folder = self.folder / f"sweep {len(list(self.folder.glob('sweep *')))}"
        exporter = SweepExporter(window, folder, kind="images", seconds=0.1)
        capture = exporter._capture

        def captured(ok, detail):
            taken.append((bar.value_label.text(), max(self.levels(), default=None)))
            capture(ok, detail)
        exporter._capture = captured
        exporter.start()
        self.assertTrue(self.wait(lambda: exporter.finished))
        self.settle()
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        return manifest["status"], manifest["detail"], [frame["label"] for frame in manifest["frames"]], taken

    def test_each_picture_of_a_sweep_shows_its_step(self):
        """Also if the analysis runs in the background, as with a large cut, and in Measure."""
        window, analysis, bar = self.window, self.analysis, self.window.plot_slider
        self.add_rising()
        self.click("slider")
        steps = [("0 deg", 20), ("5 deg", 40), ("10 deg", 60), ("15 deg", 80)]
        for button, view in (("phase_analysis", "Magnitude + phase"), ("phase_analysis", "I/Q trajectory"),
                             ("polarization", None), ("measure", None)):
            for threshold in (25_000, 0):
                with self.subTest(button, view=view, threshold=threshold):
                    analysis._analysis_async_threshold = threshold
                    self.click(button)
                    if view is not None:
                        self.view(analysis.phase_view, view)
                    if button == "measure":
                        analysis.trace_combo.setCurrentIndex(0)
                    self.assertTrue(self.wait(lambda: not analysis._analysis_runner.busy))
                    self.settle()
                    status, detail, labels, taken = self.sweep("elevation")
                    self.assertEqual((status, detail), ("complete", ""))
                    self.assertEqual(taken, steps)
                    self.assertEqual(labels, [label for label, _level in steps])
        # A step in the background ends if something else is shown instead, and Play stops.
        analysis._analysis_async_threshold = 0
        for other in ("azimuth_rect", "measure"):
            with self.subTest(other):
                self.click("phase_analysis")
                self.assertTrue(self.wait(lambda: not analysis._analysis_runner.busy))
                bar.btn_play.setChecked(True)
                window._on_plot_slider_moved(1)
                self.assertIsNotNone(window._slider_request)
                window._plot_controls_by_tab["plotting"][other].click()
                self.assertIsNone(window._slider_request)
                self.assertFalse(bar.btn_play.isChecked())
                self.settle()

    def test_the_slider_replaces_its_own_curve(self):
        """With Hold, all other curves stay. A large cut is analyzed in the background."""
        window, analysis, bar = self.window, self.analysis, self.window.plot_slider
        self.add_rising()
        self.click("slider")
        bar.combo_axis.setCurrentIndex(bar.combo_axis.findData("elevation"))

        def finish():
            self.assertTrue(self.wait(lambda: not analysis._analysis_runner.busy))
            self.settle()
            return self.levels()

        def step(row):
            window._on_plot_slider_moved(row)
            return finish()

        def show(row):
            self.choose(elevation=row)
            analysis.refresh_button.click()
            return finish()
        for button, view in (("phase_analysis", "Magnitude + phase"), ("phase_analysis", "I/Q trajectory"), ("polarization", None)):
            self.click(button)
            if view is not None:
                self.view(analysis.phase_view, view)
            for threshold in (25_000, 0):
                with self.subTest(button, view=view, threshold=threshold):
                    analysis._analysis_async_threshold = threshold
                    self.assertEqual(show(0), {20})
                    window.btn_hold.setChecked(True)
                    self.assertEqual([step(1), step(2)], [{20, 40}, {20, 60}])
                    self.assertEqual([show(3), step(1)], [{20, 60, 80}, {20, 40, 80}])
                    # A held curve stays, too, after the slider was at its place.
                    self.assertEqual([step(0), step(2)], [{20, 80}, {20, 60, 80}])
                    if view != "I/Q trajectory":     # Its colors follow the sweep.
                        colors = self.colors()
                        self.assertEqual([step(3), step(2)], [{20, 80}, {20, 60, 80}])
                        self.assertEqual(self.colors(), colors)
                window.btn_hold.setChecked(False)

    def test_the_slider_keeps_a_held_curve_at_its_place(self):
        """Also in the other plot types, and in its color."""
        window, bar = self.window, self.window.plot_slider
        self.add_rising()
        self.click("slider")
        window.analysis_controls.set_sector_settings(boxes=[
            {"name": "Front", "azimuth_band": (-5.0, 45.0), "frequency_band": (8e9, 12e9)}])

        def curves():
            self.assertTrue(self.wait(lambda: not getattr(window, "_ordinary_plot_pending", False)))
            self.settle()
            return [(line.get_color(), tuple(np.nan_to_num(line.get_ydata()))) for line in window.plot_figure.axes[0].lines
                    if getattr(line, "_grim_dataset_key", None) is not None]

        def step(row):
            window._on_plot_slider_moved(row)
            return curves()
        for background in (False, True):
            window._plot_async_threshold = 0 if background else 10**9
            for button, axis, sweep in (
                    ("azimuth_rect", "elevation", window.list_az), ("azimuth_polar", "elevation", window.list_az),
                    ("frequency", "elevation", window.list_freq), ("elevation_sweep", "azimuth", window.list_elev),
                    ("sector_stats", "elevation", window.list_az)):
                with self.subTest(button, background=background):
                    window.btn_hold.setChecked(False)
                    for values in (window.list_az, window.list_elev, window.list_freq):
                        values.clearSelection()
                        values.item(0).setSelected(True)
                    sweep.selectAll()
                    self.click(button)
                    bar.combo_axis.setCurrentIndex(bar.combo_axis.findData(axis))
                    held = curves()
                    self.assertEqual(len(held), 1)
                    window.btn_hold.setChecked(True)
                    for row, count in ((1, 2), (0, 1), (2, 2), (0, 1), (3, 2)):
                        now = step(row)
                        self.assertEqual((len(now), now[0]), (count, held[0]))

    def test_the_slider_at_a_held_band_leaves_it_there(self):
        window, bar = self.window, self.window.plot_slider
        self.add_rising()
        self.click("slider")
        window._plot_controls_by_tab["plotting"]["pbp"].setChecked(True)

        def bands():
            self.assertTrue(self.wait(lambda: not getattr(window, "_ordinary_plot_pending", False)))
            self.settle()
            lines = [line for line in window.plot_figure.axes[0].lines if getattr(line, "_grim_dataset_key", None) is not None]
            return tuple(dict.fromkeys((line._grim_dataset_key, to_hex(line.get_color())) for line in lines))
        for background in (False, True):
            window._plot_async_threshold = 0 if background else 10**9
            for button in ("azimuth_rect", "azimuth_polar", "frequency"):
                with self.subTest(button, background=background):
                    window.btn_hold.setChecked(False)
                    window.list_az.selectAll()
                    window.list_freq.selectAll()
                    self.choose(elevation=0)
                    self.click(button)
                    bar.combo_axis.setCurrentIndex(bar.combo_axis.findData("elevation"))
                    held = bands()
                    self.assertEqual(len(held), 1)
                    window.btn_hold.setChecked(True)
                    for row, count in ((1, 2), (0, 1), (2, 2), (0, 1), (3, 2)):
                        window._on_plot_slider_moved(row)
                        self.assertEqual((len(bands()), bands()[0]), (count, held[0]))

    def test_the_slider_has_colors_of_its_own(self):
        """With Hold, they are the same at every step, and no held curve has them."""
        window, bar = self.window, self.window.plot_slider
        self.add_rising()
        self.click("slider")

        def colors(row=None):
            """Those of the held curves, and those of the slider."""
            if row is not None:
                window._on_plot_slider_moved(row)
            self.assertTrue(self.wait(lambda: not getattr(window, "_ordinary_plot_pending", False)))
            self.settle()
            lines = [line for line in window.plot_figure.axes[0].lines if getattr(line, "_grim_dataset_key", None) is not None]
            return tuple([line.get_color() for line in lines if getattr(line, "_grim_slider_trace", False) == slider]
                         for slider in (False, True))
        for background in (False, True):
            window._plot_async_threshold = 0 if background else 10**9
            for button, bands in (("azimuth_rect", False), ("azimuth_polar", False), ("frequency", False),
                                  ("azimuth_rect", True), ("azimuth_polar", True), ("frequency", True)):
                with self.subTest(button, bands=bands, background=background):
                    window.btn_hold.setChecked(False)
                    window._plot_controls_by_tab["plotting"]["pbp"].setChecked(bands)
                    window.list_az.selectAll()
                    window.list_freq.selectAll()
                    if not bands:
                        single = window.list_az if button == "frequency" else window.list_freq
                        single.clearSelection()
                        single.item(0).setSelected(True)
                    self.choose(elevation=0)
                    window.list_pol.selectAll()
                    self.click(button)
                    bar.combo_axis.setCurrentIndex(bar.combo_axis.findData("elevation"))
                    first, _none = colors()
                    self.assertEqual(len(set(first)), 2)
                    window.btn_hold.setChecked(True)
                    held, own = colors(1)
                    self.assertEqual((held, len(set(own)), set(own) & set(held)), (first, 2, set()))
                    for row in (2, 3, 1, 2, 3, 1):     # The colors of the plots start again after ten curves.
                        self.assertEqual(colors(row), (held, own))
                    self.choose(elevation=3)     # Another held curve does not change them.
                    self.click(button)
                    held, _own = colors()
                    self.assertEqual((colors(2)[1], set(own) & set(held)), (own, set()))

    def test_the_name_of_a_dataset_does_not_tell_whether_a_plot_is_drawn(self):
        window = self.window
        units = {"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}
        for name, elevations in (("first", [0.0, 5.0, 10.0]), ("second", [0.0, 5.0]), ("updated", [0.0, 5.0])):
            self.add(RcsGrid(np.arange(0.0, 90.0, 10.0), elevations, np.linspace(8.0, 12.0, 11), ["VV"],
                             rcs=np.ones((9, len(elevations), 11, 1), dtype=complex), units=units), name)
        self.click("slider")
        for button, reason in (("delta_map", "Delta Map: {}: no matching fixed elevation sample"),
                               ("compare", "No compatible data in '{}' for the selected comparison parameters.")):
            for row, name in ((4, "second"), (5, "updated")):
                with self.subTest(button, name=name):
                    window.table.setCurrentCell(3, 0)
                    self.select(3, row)
                    window.list_az.selectAll()
                    window.list_freq.selectAll()
                    self.choose(elevation=0)
                    if button == "compare":
                        window.list_freq.clearSelection()
                        window.list_freq.item(0).setSelected(True)
                    self.click(button)
                    status, detail, labels, _taken = self.sweep("elevation")
                    self.assertEqual((status, detail, labels),
                                     ("failed", f"Frame 3: {reason.format(name)}", ["0 deg", "5 deg"]))

    def test_a_sweep_stops_at_a_step_without_a_result(self):
        """Also if the name of a dataset has the word that the slider looks for in the status bar."""
        window, analysis, bar = self.window, self.analysis, self.window.plot_slider
        self.add(RcsGrid([0.0, 10.0, 30.0], [5.0], np.linspace(8.0, 12.0, 11), ["VV"],
                         rcs=np.ones((3, 1, 11, 1), dtype=complex),
                         units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), "other_updated")
        self.select(0, 3)
        self.choose(azimuth=0, elevation=1, channel="VV")
        self.update()
        self.click("slider")
        bar.combo_axis.setCurrentIndex(bar.combo_axis.findData("azimuth"))
        self.settle()
        reason = "Analysis unavailable: other_updated has no matching azimuth=20 deg cut."
        for view in ("Phase residual A − B", "I/Q overlay A / B"):
            with self.subTest(view):
                self.view(analysis.phase_view, view)
                self.assertNotIn("unavailable", analysis.summary.text())
                window._on_plot_slider_moved(0)
                bar.btn_play.setChecked(True)
                self.assertTrue(self.wait(lambda: not bar.btn_play.isChecked()))
                self.settle()
                self.assertEqual(bar.value_label.text(), "20 deg")
                self.assertEqual(window.status.currentMessage(), reason)
                window._on_plot_slider_moved(0)
                self.settle()
                folder = self.folder / f"sweep {view[:3].strip().replace('/', ' ')}"
                exporter = SweepExporter(window, folder, kind="images", seconds=0.1)
                exporter.start()
                self.assertTrue(self.wait(lambda: exporter.finished))
                self.settle()
                manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
                self.assertEqual((manifest["status"], manifest["detail"]), ("failed", f"Frame 3: {reason}"))
                self.assertEqual([frame["label"] for frame in manifest["frames"]], ["0 deg", "10 deg"])

    def test_update_keeps_the_datasets(self):
        analysis, window = self.analysis, self.window

        def both():
            return analysis.dataset_combo.currentText(), analysis.reference_combo.currentText()
        self.assertEqual(both(), ("turn", "signed"))
        self.dataset(analysis.dataset_combo, "signed")
        self.dataset(analysis.reference_combo, "turn")
        self.choose(azimuth=3)
        self.update()
        self.assertEqual(both(), ("signed", "turn"))
        self.assertEqual(self.title(), "signed | VV | azimuth=30 deg, elevation=5 deg")
        self.click("phase_analysis")
        self.assertEqual(both(), ("signed", "turn"))
        # The channels of a phase difference stay, too.
        self.click("polarization")
        self.view(analysis.pol_view, "Channel phase difference")
        self.assertEqual((analysis.pol_a.currentText(), analysis.pol_b.currentText()), ("HH", "VV"))
        for combo, channel in ((analysis.pol_a, "VH"), (analysis.pol_b, "HV")):
            self.view(combo, channel)
        for change in (self.update, lambda: self.dataset(analysis.dataset_combo, "turn")):
            change()
            self.assertEqual((analysis.pol_a.currentText(), analysis.pol_b.currentText()), ("VH", "HV"))
            self.assertEqual({line.get_label().split(" · ")[-1] for line in window.plot_figure.axes[0].lines}, {"VH", "HV"})
        # Without the chosen dataset, A is the first one again.
        self.dataset(analysis.dataset_combo, "signed")
        self.select(0, 2)
        self.update()
        self.assertEqual(both(), ("turn", "coarse"))
        self.select(0, 1, 2)
        self.update()
        self.assertEqual(both(), ("turn", "coarse"))
        # Two datasets that were never chosen are the first ones.
        self.dataset(analysis.reference_combo, "turn")
        self.update()
        self.assertEqual(both(), ("turn", "signed"))


class PhaseAnalysisLegend(WindowTestCase):
    """The legend of the I/Q views lies beside the plot and names what tells the entries apart."""

    VIEWS = ("I/Q overlay A / B", "I/Q difference A − B", "I/Q phase / delay compensation", "I/Q repeated runs")

    def runs(self, names, spread=0.01):
        chance, frequency = np.random.default_rng(7), np.linspace(8.0, 12.0, 41)
        k = 2.0 * np.pi * frequency / 0.299792458
        target = np.exp(0.04j * k) + 0.5 * np.exp(-0.22j * k) + 0.25 * np.exp(0.42j * k)
        for name in names:
            field = target + spread * (chance.normal(size=41) + 1j * chance.normal(size=41))
            self.add(RcsGrid([0.0], [0.0], frequency, ["HH"], rcs=field.reshape(1, 1, -1, 1),
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        self.select(*range(len(names)))
        self.window.list_freq.selectAll()
        self.window.btn_auto_scale.setChecked(True)
        self.click("phase_analysis")

    def show_view(self, name):
        views = self.window.inline_analysis.phase_view
        views.setCurrentIndex(views.findText(name))
        self.settle()
        self.window.plot_canvas.draw()
        return self.window.plot_figure.axes[0]

    def boxes(self, ax):
        renderer = self.window.plot_canvas.get_renderer()
        parts = {"title": ax.title, "x label": ax.xaxis.label, "y label": ax.yaxis.label, "plot": ax}
        parts.update({f"offset {number}": axis.get_offset_text() for number, axis in enumerate((ax.xaxis, ax.yaxis))
                      if axis.get_offset_text().get_text()})
        boxes = {name: part.get_window_extent(renderer) for name, part in parts.items()}
        boxes.update({f"panel {number}": other.get_tightbbox(renderer)
                      for number, other in enumerate(self.window.plot_figure.axes) if other is not ax})
        return boxes

    def assert_beside(self, ax):
        legend = ax.get_legend().get_window_extent(self.window.plot_canvas.get_renderer())
        for part, box in self.boxes(ax).items():
            self.assertFalse(legend.overlaps(box), f"the legend covers the {part}")
        canvas = self.window.plot_figure.bbox
        self.assertGreaterEqual(min(legend.x0, legend.y0), 0.0)
        self.assertLessEqual(legend.x1, canvas.x1)
        self.assertLessEqual(legend.y1, canvas.y1)

    def test_it_lies_beside_the_plot(self):
        self.runs([f"repeat_{number}" for number in range(1, 6)])
        for size in ((1500, 900), (1900, 1000)):
            self.window.resize(*size)
            for view in self.VIEWS:
                with self.subTest(view, size=size):
                    self.assert_beside(self.show_view(view))
        for name in ("Windows Classic", "Dark"):
            self.window._apply_application_palette(name, persist=False)
            self.window.plot_canvas.draw()
            ax = self.window.plot_figure.axes[0]
            self.assert_beside(ax)
            self.assertEqual(ax.get_legend().get_title().get_color(), ax.xaxis.label.get_color())

    def test_it_names_what_differs(self):
        self.runs(["first", "second"])
        ax = self.show_view("I/Q overlay A / B")
        legend = ax.get_legend()
        self.assertEqual([text.get_text() for text in legend.get_texts()], ["A: first", "B: second"])
        self.assertEqual(legend.get_title().get_text(), "HH, azimuth=0 deg,\nelevation=0 deg")
        # The curves keep their whole names, which markers and tables show.
        self.assertEqual(ax.get_legend_handles_labels()[1],
                         [f"{name} | HH | azimuth=0 deg, elevation=0 deg" for name in ("A: first", "B: second")])
        self.window.chk_plot_legend.setChecked(False)
        self.assertFalse(legend.get_visible())
        ax = self.show_view("I/Q repeated runs")
        self.assertIsNone(ax.get_legend())
        self.window.chk_plot_legend.setChecked(True)
        self.window.plot_canvas.draw()
        self.assertEqual([text.get_text() for text in ax.get_legend().get_texts()], ["first", "second", "Complex mean"])
        self.assertEqual(ax.get_legend().get_title().get_text(), "HH, azimuth=0 deg,\nelevation=0 deg")
        self.assert_beside(ax)

    def test_no_place_in_the_plot_is_looked_for(self):
        """It took minutes for runs that are almost equal, around which the guide circles are very large."""
        self.runs(["first", "second"], spread=1e-13)
        with patch("matplotlib.legend.Legend._find_best_position", return_value=(0.0, 0.0)) as search:
            for view in self.VIEWS:
                with self.subTest(view):
                    self.assert_beside(self.show_view(view))
                    for _click in range(2):
                        self.window.chk_plot_legend.click()
                        self.window.plot_canvas.draw()
                    self.window.resize(self.window.width(), self.window.height() - 20)
                    self.settle()
                    self.window.plot_canvas.draw()
                    search.assert_not_called()

    def test_a_single_trajectory_has_one_on_request(self):
        self.runs(["first"])
        ax = self.show_view("I/Q trajectory")
        self.assertIsNone(ax.get_legend())
        self.window.chk_plot_legend.setChecked(False)
        self.window.chk_plot_legend.setChecked(True)
        self.window.plot_canvas.draw()
        self.assertEqual([text.get_text() for text in ax.get_legend().get_texts()], ["first"])
        self.assertEqual(ax.get_legend().get_title().get_text(), "HH, azimuth=0 deg,\nelevation=0 deg")
        self.assert_beside(ax)

    def test_linked_panels_have_none(self):
        self.runs(["first", "second"])
        self.window.inline_analysis.iq_controls.linked_checkbox.setChecked(True)
        for view in self.VIEWS[:3]:
            with self.subTest(view):
                self.show_view(view)
                panels = self.window.inline_analysis._iq_controller.axes
                self.assertEqual(len(panels), 3)
                for on in (True, False, True):
                    self.window.chk_plot_legend.setChecked(on)
                    self.window.plot_canvas.draw()
                    self.assertEqual([ax.get_legend() is not None and ax.get_legend().get_visible() for ax in panels],
                                     [on, False, False])

    def test_a_linked_panel_with_two_units_names_them(self):
        """Its axis can't, because the levels of the two files differ in their unit."""
        self.runs(["first", "second"])
        self.window.table.item(1, 0).data(Qt.UserRole).units["rcs_log_unit"] = "dB"
        self.window.inline_analysis.iq_controls.linked_checkbox.setChecked(True)
        self.show_view("I/Q overlay A / B")
        magnitude = self.window.inline_analysis._iq_controller.axes[1]
        for on in (True, False, True):
            self.window.chk_plot_legend.setChecked(on)
            self.assertEqual(magnitude.get_legend().get_visible(), on)
        self.assertEqual([text.get_text() for text in magnitude.get_legend().get_texts()],
                         ["A: first (dBsm)", "B: second (dB)"])

    def test_long_names_share_their_beginning(self):
        self.window.resize(1500, 900)
        self.runs([f"2026-12-27 sounding rocket with four fins, range 3, run {number}" for number in range(1, 9)])
        ax = self.show_view("I/Q repeated runs")
        self.assert_beside(ax)
        self.assertEqual([text.get_text() for text in ax.get_legend().get_texts()][:2], ["… run 1", "… run 2"])
        self.assertEqual(ax.get_legend().get_title().get_text(),
                         "2026-12-27 sounding rocket\nwith four fins, range 3, …\nHH, azimuth=0 deg,\nelevation=0 deg")

    def test_names_that_differ_differ_in_the_legend(self):
        self.window.resize(1500, 900)
        end = ", smoothed and calibrated with the 12 in sphere"
        bodies = [f"{body}, run {run}{end}" for body in ("sounding rocket with four fins", "plate of 10 by 10 in")
                  for run in (1, 2, 3)]
        self.runs(bodies)
        ax = self.show_view("I/Q repeated runs")
        self.assert_beside(ax)     # It is higher than the plot, and the title is wider.
        self.assertEqual([text.get_text() for text in ax.get_legend().get_texts()][2:4],
                         ["sounding … four fins, run 3 …", "plate of 10 by 10 in, run 1 …"])
        self.assertEqual(ax.get_legend().get_title().get_text(),
                         "… smoothed and calibrated with\nthe 12 in sphere,\nHH, azimuth=0 deg,\nelevation=0 deg")
        place = ax.get_legend().get_window_extent().bounds
        self.window.plot_canvas.draw()
        np.testing.assert_allclose(ax.get_legend().get_window_extent().bounds, place, atol=0.5)

        states = [f"rocket_{date}_range3_elevation0_{state}_HHVV_calibrated" for date in ("20261201", "20261202")
                  for state in ("open_door", "shut_door", "no_door")]
        for names, first in ((states, "rocket_20261201 … open …"),
                             ([f"{state}_run{run}" for state in states for run in (1, 2)], None),
                             ([f"{'without' * 9}{letter}{'separator' * 9}" for letter in "ABCDE"], None),
                             ([f"{'a' * 40}{run} {'b' * 40}{run % 3}" for run in range(9)], None)):
            with self.subTest(names[0]):
                shared, own = shared_and_own(tuple(f"{name} | HH | azimuth=0 deg, elevation=0 deg" for name in names))
                self.assertEqual(len(set(own)), len(names), own)
                self.assertFalse([text for text in (*shared, *own) if "  " in text])
                self.assertIn(first, (own[0], None))

    def test_a_dragged_legend_stays_where_it_is(self):
        self.runs(["first", "second"])
        ax = self.show_view("I/Q overlay A / B")
        canvas, legend = self.window.plot_canvas, ax.get_legend()
        start, plot = legend.get_window_extent(), ax.get_window_extent().bounds
        x, y = start.x0 + start.width / 2.0, start.y1 - 8.0
        errors = []
        canvas.callbacks.exception_handler = errors.append

        def mouse(name, moved):
            canvas.callbacks.process(name, MouseEvent(name, canvas, x - moved, y - moved, button=1))
        # A click alone moves nothing, and the legend still follows the plot.
        mouse("button_press_event", 0.0)
        mouse("button_release_event", 0.0)
        ax.set_xlim(-5.0, 5.0)
        canvas.draw()
        self.assert_beside(ax)
        self.window._fit_both()
        canvas.draw()
        np.testing.assert_allclose(legend.get_window_extent().bounds, start.bounds, atol=1.0)
        mouse("button_press_event", 0.0)
        mouse("motion_notify_event", 100.0)
        mouse("button_release_event", 100.0)
        for _ in range(2):
            canvas.draw()
        self.assertEqual(errors, [])
        self.assertAlmostEqual(legend.get_window_extent().x0, start.x0 - 100.0, delta=1.0)
        self.assertAlmostEqual(legend.get_window_extent().y0, start.y0 - 100.0, delta=1.0)
        np.testing.assert_allclose(ax.get_window_extent().bounds, plot, atol=1.0)

    def test_every_run_is_whole_at_each_coordinate(self):
        self.runs([f"repeat_{number}" for number in range(1, 6)])
        ax = self.show_view("I/Q repeated runs")
        for index in (0, 17, 40):
            with self.subTest(index):
                self.window.inline_analysis.iq_controls.coordinate_slider.setValue(index)
                self.window.plot_canvas.draw()
                plot, runs = ax.get_window_extent(), [line for line in ax.lines if line.get_marker() == "o"]
                self.assertEqual(len(runs), 5)
                for run in runs:
                    x, y = ax.transData.transform(np.column_stack(run.get_data()))[0]
                    radius = run.get_markersize() / 2.0 * self.window.plot_figure.dpi / 72.0
                    self.assertGreater(min(x - plot.x0, plot.x1 - x, y - plot.y0, plot.y1 - y), radius)

    def test_the_offset_of_almost_equal_runs_is_not_over_the_label(self):
        self.runs(["first", "second"], spread=1e-6)
        for view in ("I/Q difference A − B", "I/Q repeated runs"):
            with self.subTest(view):
                boxes = self.boxes(self.show_view(view))
                self.assertFalse(boxes["offset 0"].overlaps(boxes["x label"]))
                self.assertFalse(boxes["offset 1"].overlaps(boxes["title"]))
                self.assertGreater(boxes["x label"].y0, 0.0)
                self.assertLess(boxes["title"].y1, self.window.plot_figure.bbox.y1)


class Messages(WindowTestCase):
    """The status line names the sector a crop kept and a 0/360 repeat that differs."""

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        field = np.full((361, 1, 1, 1), 0.1, complex)
        field[0] = 1.0  # stored as -180 only
        self.add(RcsGrid(np.arange(-180.0, 181.0), [0.0], [10.0], ["HH"], rcs=field,
                         units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), "turn")
        self.select(0)

    def test_crop(self):
        for bounds, expected in (((-90.0, 90.0), "Azimuth -90 up to 90 deg, 181 looks."),
                                 ((90.0, -90.0), "Azimuth 90 up to -90 deg through the seam, 182 looks.")):
            parameters = {"mode": "range", "ranges": {"azimuth": bounds}, "selected_polarizations": False,
                          "strides": {"azimuth": 1, "elevation": 1, "frequency": 1}}
            with self.subTest(bounds), patch("GRIM_Backend.ui.dataset_actions.CropDialog") as dialog, \
                    warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dialog.return_value.exec.return_value = QDialog.Accepted
                dialog.return_value.get_params.return_value = parameters
                self.select(0)
                self.window._slice_selected()
                self.settle()
                self.assertIn(expected, self.window.status.currentMessage())

    def test_a_repeated_direction_that_differs(self):
        self.window._create_banded_statistics_datasets(
            [("turn", self.window.active_dataset)], [{}], statistic="mean", percentile=50.0, axes=("azimuth",),
            interpolate=False, operation_title="Statistics")
        self.settle()
        self.assertIn("Azimuths -180 and 180 deg are one direction but differ by up to 20 dB",
                      self.window.status.currentMessage())
        self.select(0)
        for axis in (self.window.list_az, self.window.list_elev, self.window.list_freq):
            axis.selectAll()
        box = {"name": "all", "azimuth_band": [-180.0, 180.0], "frequency_band": [9.0e9, 11.0e9]}
        self.window.analysis_controls.set_sector_settings(boxes=[box], statistic="mean")
        self.window._plot_sector_stats()
        self.settle()
        self.assertIn("-180 and 180 deg are one direction", " ".join(self.window._plot_render_notes))


class OtherFigures(WindowTestCase):
    """The figures outside the main plot have the colors of the theme, whether something is drawn or not."""
    def assertThemed(self, figure):
        palette = self.window.application_palette
        background, text = to_hex(palette["panel_bg"]), to_hex(palette["text"])
        figure.canvas.draw()
        self.assertEqual({to_hex(item.get_facecolor()) for item in (figure, *figure.axes)}, {background})
        for axes in figure.axes:
            labels = [*axes.texts, axes.title, axes.xaxis.label, axes.yaxis.label, axes.yaxis.get_offset_text(),
                      *axes.get_xticklabels(), *axes.get_yticklabels()]
            legend = axes.get_legend()
            if legend is not None:
                labels += legend.get_texts()
                self.assertEqual(to_hex(legend.get_frame().get_facecolor()), background)
            self.assertEqual({to_hex(label.get_color()) for label in labels if label.get_text()} - {text}, set())
            self.assertEqual({to_hex(spine.get_edgecolor()) for spine in axes.spines.values()} - {to_hex(palette["border"])}, set())

    def test_time_gate(self):
        for name in APPLICATION_PALETTES:
            with self.subTest(name):
                self.window._apply_application_palette(name, persist=False)
                dataset = RcsGrid(np.arange(3.0), [0.0], np.linspace(8.0, 12.0, 21), ["VV"], rcs=np.ones((3, 1, 21, 1), complex),
                                  units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})
                dialog = TimeGateDialog(dataset, parent=self.window)
                self.addCleanup(dialog.deleteLater)
                self.assertThemed(dialog._figure)     # Before the first preview.
                self.assertTrue(self.wait(lambda: dialog._axes.lines))
                self.assertThemed(dialog._figure)

    def test_images_a_and_b(self):
        window = self.window
        window._apply_application_palette("Dark", persist=False)
        dialog = open_image_comparison(window)
        self.addCleanup(dialog.close)
        self.add(flat_dataset(10.0), "wing")
        self.select(0)
        window.list_az.selectAll()
        window.list_freq.selectAll()
        self.click("waterfall")
        for captured, panels in (((), 1), (("a",), 3), (("a", "b"), 7)):
            for side in captured[-1:]:
                dialog.capture(side)
            self.assertTrue(self.wait(lambda: len(dialog.figure.axes) == panels), len(dialog.figure.axes))
            self.assertThemed(dialog.figure)
            for name in (*APPLICATION_PALETTES, "Dark"):     # The window is open while the theme changes.
                with self.subTest(name, captured=captured):
                    window._apply_application_palette(name, persist=False)
                    self.assertThemed(dialog.figure)
        dialog.combo_view.setCurrentIndex(dialog.combo_view.findData("swipe"))
        self.assertThemed(dialog.figure)


class LargeSelections(WindowTestCase):
    """Delta Map and Sector Stats prepare in the background and publish the same result."""

    def setUp(self):
        super().setUp()
        azimuth, frequency = np.arange(0.0, 361.0), np.linspace(8.0, 12.0, 41)
        for name, level in (("A", 2.0), ("B", 1.0)):
            field = np.full((361, 1, 41, 1), level, complex)
            field[[0, 360]] *= 10.0  # one strong direction, stored as both 0 and 360
            self.add(RcsGrid(azimuth, [0.0], frequency, ["HH"], rcs=field,
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        self.select(0, 1)
        self.set_auto_plot(False)
        for axis in (self.window.list_az, self.window.list_elev, self.window.list_freq):
            axis.selectAll()
        self.window._plot_async_threshold = 1

    def run_in_background(self, plot):
        plot()
        self.assertTrue(self.window._ordinary_plot_pending)
        self.settle()
        self.assertIn("updated", self.window.status.currentMessage())

    def test_delta_map(self):
        self.run_in_background(self.window._plot_delta_map)
        result = self.window.plot_ax._grim_delta_map
        np.testing.assert_allclose(result.delta_db, 20.0 * np.log10(2.0), atol=1e-9)
        mode, parameters = self.window.last_python_plot_spec[3:]
        self.assertEqual((mode, len(parameters["azimuths"]), parameters["polarization"]), ("delta_map", 361, "HH"))

    def test_sector_statistics_through_the_seam(self):
        box = {"name": "nose", "azimuth_band": [350.0, 10.0], "frequency_band": [8.0e9, 12.0e9]}
        self.window.analysis_controls.set_sector_settings(boxes=[box], statistic="mean")
        self.run_in_background(self.window._plot_sector_stats)
        rows = self.window.plot_figure._grim_sector_table["rows"]
        self.assertEqual([(row[0], row[5]) for row in rows], [("A", 21 * 41), ("B", 21 * 41)])
        self.assertAlmostEqual(rows[1][6], 10.0 * np.log10((100.0 + 20.0) / 21.0), places=6)

    def test_a_plot_is_finished_while_another_main_tab_is_open(self):
        """It was dropped without a word, and the status bar went on saying "Preparing ..."."""
        window, go, submit = self.window, threading.Event(), PlotJobRunner.submit
        plotting = window.main_tabs.currentIndex()

        def shown():
            self.settle()
            return window.last_plot_mode, [
                (ax.get_title(), ax.get_xlabel(), ax.get_ylabel(), ax.get_xlim(), ax.get_ylim(),
                 [np.nan_to_num(line.get_ydata()).tolist() for line in ax.lines],
                 [np.ma.filled(mesh.get_array(), -999.0).tolist() for mesh in ax.collections if mesh.get_array() is not None])
                for ax in window.plot_figure.axes]
        others = [window.main_tabs.indexOf(tab) for tab in (window.tab_python, window.ppt_workspace)]
        self.addCleanup(go.set)
        for button, other in zip(("waterfall", "frequency", "delta_map"), 2 * others):
            with self.subTest(button):
                self.click(button)
                expected = shown()
                window._clear_plot()
                go.clear()
                with patch.object(PlotJobRunner, "submit", lambda runner, compute, publish: submit(
                        runner, lambda cancel: (go.wait(20.0), compute(cancel))[1], publish)):
                    window._plot_controls_by_tab["plotting"][button].click()
                self.assertTrue(window._ordinary_plot_pending)
                window.main_tabs.setCurrentIndex(other)
                self.app.processEvents()
                go.set()
                self.settle()
                self.assertTrue(window._plot_is_drawn())
                self.assertNotIn("Preparing", window.status.currentMessage())
                window.main_tabs.setCurrentIndex(plotting)
                self.assertEqual(shown(), expected)


class DollarSigns(WindowTestCase):
    """Matplotlib takes text between two dollar signs for a formula. In GRIM it is part of a name."""

    def setUp(self):
        super().setUp()
        azimuth, frequency = np.arange(-30.0, 31.0), np.linspace(8.0, 12.0, 21)
        for number, name in enumerate(("cost $A__B$", "run $5 to $6")):       # The first is no valid formula.
            self.add(RcsGrid(azimuth, [-1.0, 0.0, 1.0], frequency, ["VV"],
                             rcs=np.full((61, 3, 21, 1), 1.0 + number, complex),
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        self.set_auto_plot(False)

    def test_names_stand_in_every_plot_as_they_are(self):
        window = self.window
        self.select(0, 1)
        for tab, plots in (
                ("plotting", ("azimuth_rect", "azimuth_polar", "frequency", "elevation_sweep", "waterfall", "compare",
                              "delta_map")),
                ("isar", ("isar_image", "isar_composite", "az_vs_range"))):
            window._show_plot_workspace(tab)
            for listing in (window.list_az, window.list_freq, window.list_elev, window.list_pol):
                listing.selectAll()
            for plot in plots:
                with self.subTest(plot), patch.object(MathTextParser, "parse", autospec=True) as formula:
                    formula.side_effect = RuntimeError("read as a formula")
                    window._plot_controls_by_tab[tab][plot].click()
                    self.settle()
                    window.plot_canvas.draw()
                    formula.assert_not_called()
                    self.assertEqual(window.last_plot_mode, plot)
                    self.assertTrue(any("$" in text.get_text() for text in window.plot_figure.findobj(Text)))
                    if plot == plots[-1]:
                        self.assertTrue(PlotFigureSource(window).capture(tab)[1].image_png)
                        formula.assert_not_called()

    def test_the_name_of_an_image_to_compare(self):
        dialog = open_image_comparison(self.window)
        self.addCleanup(dialog.close)
        self.window._show_plot_workspace("isar")
        self.select(0)
        self.window.list_az.selectAll()
        self.window.list_freq.selectAll()
        with patch.object(MathTextParser, "parse", autospec=True) as formula:
            formula.side_effect = RuntimeError("read as a formula")
            self.window._plot_controls_by_tab["isar"]["isar_image"].click()
            self.settle()
            dialog.capture("a")
            self.assertTrue(self.wait(lambda: len(dialog.figure.axes) == 3), len(dialog.figure.axes))
            dialog.canvas.draw()
            formula.assert_not_called()
        self.assertTrue(any("$" in text.get_text() for text in dialog.figure.findobj(Text)))

    def test_powers_of_ten_on_an_axis(self):
        """The toolbars of the analysis windows, GHOST and FREDDY offer logarithmic axes."""
        axes = Figure().add_subplot()
        axes.set_title("cost $A__B$")
        axes.plot((1.0, 1000.0), (1.0, 2.0))
        axes.set_xscale("log")
        axes.figure.canvas.draw()
        labels = [label for label in axes.get_xticklabels() if label.get_text()]
        self.assertTrue(labels and all("$" in label.get_text() and label.get_parse_math() for label in labels))
        self.assertFalse(axes.title.get_parse_math())


class MeasuredMean(WindowTestCase):
    """Measure reports the average power of a plotted trace, including zero returns."""

    def setUp(self):
        super().setUp()
        self.azimuth = np.arange(0.0, 361.0, 5.0)
        self.power = 10.0 ** np.random.default_rng(0).uniform(-3.0, 1.0, (73, 1, 2, 1))
        self.power[10], self.power[72] = 0.0, self.power[0]  # a null, and 0 stored again as 360
        for name in ("A", "B"):
            self.add(RcsGrid(self.azimuth, [0.0], [9.0, 10.0], ["HH"], rcs_power=self.power,
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        self.set_auto_plot(False)

    def table(self):
        cells = self.window.inline_analysis._panels["measure"][2]
        return {cells.item(row, 0).text(): cells.item(row, 1).text() for row in range(cells.rowCount())}

    def test_every_azimuth_trace(self):
        average = self.power[:72, 0, 0, 0].mean()
        for scale, expected in (("dbsm", 10.0 * np.log10(average)), ("linear", average)):
            box = self.window.combo_plot_scale
            box.setCurrentIndex(box.findData(scale))
            for control, rows in (("azimuth_rect", (0,)), ("azimuth_polar", (0,)), ("compare", (0, 1))):
                with self.subTest(control, scale=scale):
                    self.select(*rows)
                    self.window.list_az.selectAll()
                    self.window.list_freq.clearSelection()
                    self.window.list_freq.item(0).setSelected(True)
                    self.click(control)
                    self.click("measure")
                    self.window.inline_analysis.refresh_from_selection()
                    measured = self.table()
                    self.assertAlmostEqual(float(measured["Mean"]), expected, places=5)
                    self.assertEqual("Mean of dB" in measured, scale == "dbsm")


class MeasuredGaps(WindowTestCase):
    """Measure finds no crossing and no width where the curve is not drawn."""

    AZIMUTH = np.arange(-60.0, 61.0)
    LEVEL = -20.0 + 15.0 * np.exp(-((AZIMUTH - 25.0) / 2.0) ** 2)
    SECTORS = (AZIMUTH <= -50.0) | (AZIMUTH >= 25.0)      # The second one starts at the peak of the lobe.

    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)

    def show_sweep(self, name, axis="azimuth", missing=None):
        """One sweep with a lobe at 25 whose lower half can be missing."""
        field = 10.0 ** (self.LEVEL / 20.0) + 0j
        if missing is not None:
            field[missing] = np.nan
        axes = {"azimuth": [0.0, 1.0], "elevation": [0.0, 1.0], "frequency": [9.0, 10.0]}
        axes[axis] = self.AZIMUTH + (100.0 if axis == "frequency" else 0.0)
        number = ("azimuth", "elevation", "frequency").index(axis)
        shape = [2, 2, 2, 1]
        shape[number] = len(self.AZIMUTH)
        samples = np.broadcast_to(np.moveaxis(field[:, None, None, None], 0, number), shape).copy()
        self.add(RcsGrid(*axes.values(), ["HH"], rcs=samples,
                         units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        self.select(self.window.table.rowCount() - 1)
        self.lists = {"azimuth": self.window.list_az, "elevation": self.window.list_elev,
                      "frequency": self.window.list_freq}
        for each, widget in self.lists.items():
            widget.clearSelection()
            for row in range(widget.count() if each == axis else 1):
                widget.item(row).setSelected(True)
        self.settle()

    def measure(self, native_cut, gap=None):
        self.click("measure")
        panel = self.window.inline_analysis
        panel.trace_combo.setCurrentIndex(0 if native_cut else 1)
        self.assertEqual(panel.trace_combo.currentData() is None, native_cut)
        panel.crossing_level.setValue(-10.0)
        panel.gap.setValue(gap or 1.0)
        panel.gap_enabled.setChecked(gap is not None)
        panel._mark_measurement("peak")
        self.settle()
        result = panel._measurement[2]
        marker = self.window._plot_marker_list()[-1]
        return result, self.window._marker_point(marker), marker["line"]

    def check(self, control, shift=0.0, gap=None):
        for native_cut in (False, True):
            with self.subTest(control, native_cut=native_cut, gap=gap):
                self.click(control)
                result, (x, y), line = self.measure(native_cut, gap)
                self.assertEqual(np.round(np.subtract(result["crossings"], shift), 2).tolist(), [26.27])
                self.assertIsNone(result["bandwidth"])
                self.assertIn("not bracketed", result["bandwidth_note"])
                self.assertAlmostEqual(result["peak"]["x"], 25.0 + shift)
                if line.axes.name == "polar":
                    x = np.rad2deg(x)
                self.assertAlmostEqual(x, 25.0 + shift, places=5)     # The marker is on the peak.
                self.assertAlmostEqual(y, -5.0, places=4)
                self.assertTrue(np.isnan(np.asarray(line.get_ydata(), float)).any())
                self.window._clear_plot_markers()
                self.window.inline_analysis.gap_enabled.setChecked(False)
                self.window.inline_analysis.deactivate()

    def test_sectors_selected_apart(self):
        for axis, controls in (("azimuth", ("azimuth_rect", "azimuth_polar")), ("elevation", ("elevation_sweep",)),
                               ("frequency", ("frequency",))):
            self.show_sweep(axis, axis)
            for row in np.flatnonzero(~self.SECTORS):
                self.lists[axis].item(int(row)).setSelected(False)
            for control in controls:
                self.check(control, 100.0 if axis == "frequency" else 0.0)
        self.show_sweep("again")
        for row in np.flatnonzero(~self.SECTORS):
            self.lists["azimuth"].item(int(row)).setSelected(False)
        self.check("azimuth_rect", gap=2.0)

    def test_samples_that_are_missing(self):
        self.show_sweep("missing", missing=~self.SECTORS)
        self.check("azimuth_rect")

    def test_an_edge_of_a_percentile_band(self):
        self.show_sweep("band")
        self.window.list_freq.selectAll()
        for row in np.flatnonzero(~self.SECTORS):
            self.window.list_az.item(int(row)).setSelected(False)
        self.window.btn_pbp.setChecked(True)
        self.settle()
        self.click("azimuth_rect")
        result, _point, _line = self.measure(native_cut=False)
        self.assertEqual(np.round(result["crossings"], 2).tolist(), [26.27])
        self.assertIsNone(result["bandwidth"])

    def test_a_whole_lobe_keeps_its_width(self):
        self.show_sweep("whole")
        for native_cut in (False, True):
            self.click("azimuth_rect")
            result, _point, _line = self.measure(native_cut)
            self.assertAlmostEqual(result["bandwidth"]["width"], 1.81, places=2)
            self.window.inline_analysis.deactivate()


if __name__ == "__main__":
    unittest.main()
