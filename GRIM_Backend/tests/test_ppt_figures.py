"""Check in the real window that a copied figure carries the name of the plot it shows."""
import os
from pathlib import Path
import tempfile
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import QItemSelectionModel, QSettings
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


def dataset(seed):
    azimuth, frequency = np.linspace(-30.0, 30.0, 31), np.linspace(8.0, 12.0, 16)
    x, y = np.random.default_rng(seed).uniform(-0.5, 0.5, (2, 4))
    angle, wave = np.deg2rad(azimuth)[:, None, None], 4 * np.pi * frequency[None, :, None] / 0.3
    field = np.exp(-1j * wave * (x * np.cos(angle) + y * np.sin(angle))).sum(axis=2)
    return RcsGrid(azimuth, [0.0, 5.0], frequency, ["VV"], rcs=np.stack([field, field], axis=1)[..., None],
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})


class CopiedFigureTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
