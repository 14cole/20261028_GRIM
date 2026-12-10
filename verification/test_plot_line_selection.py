"""Exercise clicks on the real Plotting tab with several frequencies from one grid."""
import logging
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow


class PlotLineSelectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        settings = self.enterContext(tempfile.TemporaryDirectory())
        self.window = GrimCutWindow(settings=QSettings(str(Path(settings) / "test.ini"), QSettings.IniFormat))
        self.addCleanup(self.window.close)
        self.window.resize(1450, 900)
        self.window.show()
        azimuth = np.arange(0, 181, 10)
        power = np.broadcast_to([1., 10., 100.], (azimuth.size, 1, 3)).copy()
        grid = RcsGrid(azimuth, [0.], [2., 5., 8.], ["VV"], rcs_power=power[..., None])
        self.window._add_dataset_row(grid, "Example", "", dirty=False)
        self.window.table.selectRow(0)
        self.window.list_az.selectAll()
        self.window.list_freq.selectAll()
        self.window.list_elev.selectAll()
        self.window.list_pol.selectAll()
        self.window._plot_azimuth_rect()
        self.canvas = self.window.plot_canvas
        self.ax = self.window.plot_ax
        self.app.processEvents()
        self.canvas.draw()
        self.assertEqual(len(self.ax.lines), 3)
        self.assertEqual(len(set(line._grim_dataset_key for line in self.ax.lines)), 1)

    def click(self, xy):
        # Convert Matplotlib's bottom-left display pixels to Qt's top-left logical pixels.
        ratio = self.canvas.devicePixelRatioF()
        pos = QPoint(round(xy[0] / ratio), self.canvas.height() - round(xy[1] / ratio))
        QTest.mouseClick(self.canvas, Qt.LeftButton, Qt.NoModifier, pos)
        self.app.processEvents()
        self.canvas.draw()

    def check_selected(self, chosen):
        legend = self.ax.get_legend()
        self.assertEqual([bool(line.get_path_effects()) for line in self.ax.lines], chosen)
        self.assertEqual([bool(line.get_path_effects()) for line in legend.legend_handles], chosen)
        self.assertEqual([text.get_bbox_patch() is not None for text in legend.get_texts()], chosen)

    def test_curve_legend_and_empty_space(self):
        self.check_selected([False, False, False])
        self.click(self.ax.transData.transform((60, 10)))
        self.check_selected([False, True, False])
        legend = self.ax.get_legend()
        self.click(legend.get_texts()[2].get_window_extent().get_points().mean(axis=0))
        self.check_selected([False, False, True])
        self.click(legend.legend_handles[0].get_window_extent().get_points().mean(axis=0))
        self.check_selected([True, False, False])
        self.click(self.ax.transData.transform((90, 5)))
        self.check_selected([False, False, False])

    def test_rebuilding_legend_preserves_single_selected_curve(self):
        self.click(self.ax.transData.transform((60, 10)))
        self.ax.get_legend().remove()
        self.window._update_legend_visibility()
        self.canvas.draw()
        self.check_selected([False, True, False])


    def replot(self):
        self.window._plot_azimuth_rect()
        self.app.processEvents()
        self.ax = self.window.plot_ax
        self.canvas.draw()

    def test_matching_trace_survives_hold_and_unheld_replot(self):
        self.click(self.ax.transData.transform((60, 10)))
        for hold in (False, True):
            with self.subTest(hold=hold):
                self.window.btn_hold.setChecked(hold)
                self.replot()
                self.check_selected([False, True, False])

    def test_gone_trace_cannot_delete_a_sibling(self):
        self.click(self.ax.transData.transform((60, 10)))
        self.window.list_freq.item(1).setSelected(False)
        self.replot()
        self.check_selected([False, False])
        QTest.keyClick(self.canvas, Qt.Key_Delete)
        self.app.processEvents()
        self.assertEqual(len(self.ax.lines), 2)

    def test_dataset_scatter_style_and_delete_remain_dataset_wide(self):
        menu = self.window._dataset_plot_menu(self.ax.lines[1])
        plot_as = next(action.menu() for action in menu.actions() if action.text() == "Plot as")
        next(action for action in plot_as.actions() if action.text() == "Scatter").trigger()
        self.app.processEvents()
        self.assertTrue(all(line.get_linestyle() == "None" for line in self.ax.lines))
        self.click(self.ax.transData.transform((60, 20)))
        self.check_selected([False, False, True])
        QTest.keyClick(self.canvas, Qt.Key_Delete)
        self.app.processEvents()
        self.assertFalse(list(self.ax.lines))
        self.assertTrue(self.window.table.selectionModel().isRowSelected(0))

    def test_envelope_edges_share_one_legend_selection(self):
        self.window.btn_pbp.setChecked(True)
        self.replot()
        self.assertEqual(len(self.ax.lines), 2)
        text, = self.ax.get_legend().get_texts()
        self.click(text.get_window_extent().get_points().mean(axis=0))
        self.assertTrue(all(line.get_path_effects() for line in self.ax.lines))
        self.assertIsNotNone(text.get_bbox_patch())
        QTest.keyClick(self.canvas, Qt.Key_Delete)
        self.app.processEvents()
        self.assertFalse(list(self.ax.lines))
        self.assertFalse(list(self.ax.collections))


if __name__ == "__main__":
    unittest.main()
