"""Check what the GHOST tab hands to the window, and which dropped files it takes itself."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent

from GRIM_Backend.ui.palette import APPLICATION_PALETTES
from test_plot_window import WindowTestCase

ROD = "\n".join(("Title: rod", "Segment: skin 2", "properties: 2 0 0 0 0", *(
    f"{0.05 * np.cos(a)} {-0.05 * np.sin(a)} {0.05 * np.cos(b)} {-0.05 * np.sin(b)}"
    for a, b in zip(np.arange(12) * np.pi / 6, np.arange(1, 13) * np.pi / 6)), "IBCS_Resistances:", "Dielectrics:", ""))


class GhostTab(WindowTestCase):
    def setUp(self):
        super().setUp()
        self.window.main_tabs.setCurrentWidget(self.window.ghost_integration)
        self.ghost = self.window.ghost_integration.workspace
        self.page = self.ghost.solver_tab
        self.ghost.setCurrentWidget(self.page)
        self.geometry = self.folder / "rod.geo"
        self.geometry.write_text(ROD)

    def solve(self, scattering, azimuths):
        page = self.page
        page.cmb_units.setCurrentText("meters")
        page.cmb_scatter_mode.setCurrentText(scattering)
        page.cmb_mesh_workflow.setCurrentIndex(page.cmb_mesh_workflow.findData("single"))
        for mode, entry, text in ((page.cmb_freq_mode, page.edit_freq_list, "0.5 0.6"),
                                  (page.cmb_elev_mode, page.edit_elev_list, azimuths)):
            mode.setCurrentIndex(0)
            entry.setText(text)
        page.btn_run.click()
        self.assertTrue(page.job_is_running())
        self.assertTrue(self.wait(lambda: page.btn_plotting.isEnabled()), page.lbl_status.text())

    def test_show_in_plotting_draws_the_same_curves(self):
        window, page = self.window, self.page
        self.assertTrue(self.ghost.geometry_tab.open_file(str(self.geometry)))
        for scattering, azimuths, files, mode in (("Monostatic", "0 90 180", 1, "azimuth_rect"),
                                                  ("Bistatic", "0 45", 2, "azimuth_rect"),
                                                  ("Monostatic", "30", 1, "frequency")):
            with self.subTest(scattering, azimuths=azimuths):
                rows = window.table.rowCount()
                window.main_tabs.setCurrentWidget(window.ghost_integration)
                self.solve(scattering, azimuths)
                page.btn_plotting.click()
                self.assertTrue(self.wait(lambda: not window._po_handover._timer.isActive()
                                          and not window._background_job_active()))
                self.assertEqual(window.main_tabs.currentIndex(), 0)
                self.assertEqual(window.table.rowCount(), rows + files, "each file is loaded once")
                self.assertEqual((window.last_plot_mode, len(window._selected_datasets())), (mode, files))
                drawn = [np.asarray(line.get_ydata()) for axes in window.plot_figure.axes for line in axes.lines]
                curves = {key: y for lines in page._result_curves.values() for key, (_x, y) in lines.items()}
                if mode == "frequency":
                    curves = {pol: np.concatenate([curves[f, None, pol] for f in (0.5, 0.6)]) for pol in ("VV", "HH")}
                for name, levels in curves.items():
                    self.assertTrue(any(y.shape == levels.shape and np.allclose(y, levels) for y in drawn), name)
                self.settle()

    def drop(self, widget, *files):
        """Drop files over a widget, as the system does. Returns whether the window took them."""
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(file)) for file in files])
        place = QPointF(widget.mapTo(self.window, widget.rect().center()))
        for kind in (QDragEnterEvent, QDropEvent):
            event = kind(place if kind is QDropEvent else place.toPoint(), Qt.CopyAction | Qt.MoveAction, mime,
                         Qt.LeftButton, Qt.ShiftModifier)
            self.app.sendEvent(self.window.windowHandle(), event)
            self.assertIn(event.isAccepted() and event.dropAction(), (False, Qt.CopyAction))
        return event.isAccepted()

    def test_dropped_files(self):
        taken, geometry = [], self.ghost.geometry_tab
        result = self.folder / "result.grim"
        result.touch()
        with patch.object(self.window, "_handle_files_dropped", taken.extend):
            for page, widgets in ((self.page, (self.page.edit_output, self.page.geometry_name, self.page.canvas,
                                               self.page.edit_freq_start)),
                                  (geometry, (geometry.canvas, geometry.table.viewport()))):
                self.ghost.setCurrentWidget(page)
                self.settle()
                for widget in widgets:
                    geometry.loaded_path, before = "", len(taken)
                    self.assertTrue(self.drop(widget, self.geometry))
                    self.settle()
                    self.assertEqual((geometry.loaded_path, len(taken)), (str(self.geometry), before))
                    self.assertTrue(self.drop(widget, result))
                    self.assertEqual([Path(file) for file in taken[before:]], [result], "results go to the datasets")
            for files in ((self.geometry, result), (result, self.geometry)):
                geometry.loaded_path = ""
                taken.clear()
                self.assertTrue(self.drop(geometry.canvas, *files))
                self.settle()
                self.assertEqual((geometry.loaded_path, [Path(file) for file in taken]), (str(self.geometry), [result]),
                                 "each file of one drop goes to its place")
        self.assertNotIn("file:", self.page.edit_output.text() + self.page.edit_freq_start.text())

    def test_every_plot_button_can_be_seen_in_a_narrow_window(self):
        geometry = self.ghost.geometry_tab
        self.ghost.setCurrentWidget(geometry)
        self.window.resize(1280, 650)
        buttons = [action for action in geometry.toolbar.actions() if action.text()]
        self.assertEqual([action.text() for action in buttons], ["Home", "Back", "Forward", "Pan", "Zoom", "Save"])
        for name in APPLICATION_PALETTES:
            self.window._apply_application_palette(name)
            self.settle()
            with self.subTest(theme=name):
                self.assertEqual(self.window.width(), 1280)
                self.assertEqual([action.text() for action in buttons
                                  if not geometry.toolbar.widgetForAction(action).isVisible()], [])

    def test_the_entries_stay_with_the_settings_of_the_window(self):
        self.page.edit_freq_stop.setText("7")
        self.ghost.setCurrentWidget(self.ghost.geometry_tab)
        self.assertEqual(json.loads(self.window._settings.value("ghost/solver-entries-v1"))["entries"]["edit_freq_stop"], "7")


if __name__ == "__main__":
    unittest.main()
