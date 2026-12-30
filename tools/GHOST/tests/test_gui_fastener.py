"""Check the solver page's choice for a round fastener in a flat skin.

    python -m unittest tests.test_gui_fastener      # from the GHOST folder
"""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.test_gui_quick_use import WindowTests
from tests.test_bor_fastener import fake_solve
from ghost_backend.runs.setup import FASTENER

COATED = """Title: coated
Segment: head 2
properties: 2 0 0 0 0
0 0 0.1 0
0.1 0 0.1 -0.05
0.1 -0.05 0.12 -0.05
0.12 -0.05 0.12 0
Segment: wall 3
properties: 3 0 0 1 0
0.12 0 0.12 0.03
0.12 0.03 0.2 0.03
Segment: metal 4
properties: 4 0 0 1 0
0.12 0 0.2 0
IBCS_Resistances:
Dielectrics:
1 4 -0.4 1.2 -0.3
"""
RIVET = ("Title: rivet\nSegment: s0 2\nproperties: 2 0 0 0 0\n0 0.05 0.1 0.05\n0.1 0.05 0.1 0\n0.1 0 0.15 0\n"
         "IBCS_Resistances:\nDielectrics:\n")


class FastenerPage(WindowTests):
    def setUp(self):
        super().setUp()
        self.rivet = self.folder / "rivet.geo"
        self.rivet.write_text(RIVET)
        self.window = self.start()
        self.tab = self.window.solver_tab
        self.window.setCurrentWidget(self.tab)
        self.window.show()
        self.addCleanup(self.window.close)
        self.choose(self.tab.cmb_solver_kind, "bor")

    def shown(self, tab):
        return [entry.isVisible() for entry in (tab.cmb_outline, tab.azimuth_line, tab.bor_elev_line)]

    def test_what_the_page_asks_for(self):
        tab = self.tab
        self.assertEqual(self.shown(tab), [True, True, True])
        tab.edit_bor_elev_list.setText("0, 100")
        with self.assertRaisesRegex(ValueError, "^Elevations must be different numbers from -90 to 90 degrees"):
            tab._collect_bor_radar_grid()
        tab.edit_bor_elev_list.setText("-30, 0")
        self.choose(tab.cmb_outline, "fastener")
        self.assertEqual(self.shown(tab), [True, False, True])
        self.assertEqual([tab.edit_bor_elev_start.text(), tab.edit_bor_elev_stop.text(), tab.edit_bor_elev_step.text()],
                         ["0", "90", "1"])
        grid = tab._collect_bor_radar_grid()
        self.assertEqual((grid["azimuths_deg"], grid["elevations_deg"], grid["axis_el_deg"]),
                         ([0.0], [float(n) for n in range(91)], 90.0))
        for start, stop in (("-5", "90"), ("0", "100")):
            tab.edit_bor_elev_start.setText(start)
            tab.edit_bor_elev_stop.setText(stop)
            with self.assertRaisesRegex(ValueError, "use 0 .along the skin. to 90"):
                tab._collect_bor_radar_grid()
        tab.edit_bor_elev_stop.setText("90")
        tab.edit_bor_elev_start.setText("10")
        # Each outline keeps its own elevations, also over a look at the other solver and at the next start.
        self.choose(tab.cmb_solver_kind, "2d")
        self.assertEqual(self.shown(tab), [False, True, False])
        self.choose(tab.cmb_solver_kind, "bor")
        tab._remember()
        again = self.start().solver_tab
        for page in (tab, again):
            self.assertEqual((page.cmb_outline.currentData(), page.edit_bor_elev_start.text()), ("fastener", "10"))
            self.choose(page.cmb_outline, "body")
            self.assertEqual((page.cmb_bor_elev_mode.currentIndex(), page.edit_bor_elev_list.text()), (0, "-30, 0"))

    def test_a_run_from_the_page_to_its_file(self):
        """All of a run but the solves of the plates, which another test does."""
        self.window.geometry_tab.open_file(str(self.rivet))
        tab, asked = self.tab, {}
        self.choose(tab.cmb_outline, "fastener")
        tab.cmb_units.setCurrentText("meters")
        tab.cmb_freq_mode.setCurrentIndex(0)
        tab.edit_freq_list.setText("1 2")
        tab.edit_bor_elev_step.setText("30")

        def run(solve, arguments, *_, on_frequency_complete=None, **__):
            asked.update(arguments, solve=solve.__name__)
            with patch("ghost_backend.bor.dispatch.solve_monostatic_rcs_bor", fake_solve), \
                    patch("ghost_backend.bor.dispatch._require_touching_quadrature", lambda *_: None):
                return solve(**{name: value for name, value in arguments.items() if name != "progress_callback"})

        fake_solve.finer = 0.0
        with patch("ghost_backend.execution.fresh_sweep.run_fresh", run):
            self.solve(tab)
        self.assertEqual(self.messages, [])
        self.assertEqual((asked["solve"], asked["mesh_certification"], sorted(asked["elevations_deg"])),
                         ("solve_fastener_rcs_bor", True, [0.0, 30.0, 60.0, 90.0]))
        self.assertIn("mesh converged (max 0 dB)", tab.lbl_status.text())
        self.assertIn("from the axis", tab.canvas.ax.get_xlabel())
        path, = self.folder.glob("rivet*.grim")
        with np.load(path) as saved:
            self.assertEqual(saved["elevations"].tolist(), [0.0, 30.0, 60.0, 90.0])
            self.assertEqual(saved["azimuths"].tolist(), [0.0, 90.0, 180.0, 270.0, 360.0])

    def validated(self):
        page = self.window.geometry_tab
        page.validate_geometry()
        self.until(lambda: page._validation_worker is None)
        return [[page.validation_results.item(row, column).text() for column in range(3)]
                for row in range(page.validation_results.rowCount())]

    def test_the_geometry_page_checks_the_drawing_as_it_is_solved(self):
        page = self.window.geometry_tab
        coated = self.folder / "coated.geo"
        coated.write_text(COATED)
        for path, inside in ((self.rivet, {("conductor", 0)}), (coated, {("conductor", 0), ("dielectric", 1)})):
            with self.subTest(path.name):
                self.choose(self.tab.cmb_outline, "body")
                page.open_file(str(path))
                self.assertIn(["ERROR", "-", FASTENER], self.validated())
                self.choose(self.tab.cmb_outline, "fastener")
                self.assertEqual(page.validation_results.rowCount(), 0, "findings of the other outline")
                self.assertEqual({level for level, *_ in self.validated()}, {"INFO"})
                report = page._current_region_report()
                self.assertEqual(report.error_items(), [])
                self.assertEqual({region.medium for region in report.regions if region.medium[0] != "air"}, inside)
        # What is wrong with it is told in the drawing's own rows.
        coated.write_text(COATED.replace("4 0 0 1 0", "4 0 0 7 0"))
        page.open_file(str(coated))
        self.assertIn(["ERROR", "-", "Segment 'metal' must have material 1, the skin's lowest layer."], self.validated())
        coated.write_text(COATED.replace(
            "0.12 0 0.12 0.03\n0.12 0.03 0.2 0.03", "0.2 0.03 0.12 0.03\n0.12 0.03 0.12 0"))
        page.open_file(str(coated))
        found = self.validated()
        self.assertTrue([row for level, row, _ in found if level == "ERROR" and row == "2"], found)
        self.assertLessEqual({row for _, row, _ in found}, {"-", "1", "2", "3"})

    def test_a_fastener_solved_as_a_whole_body(self):
        coated = self.folder / "coated.geo"
        coated.write_text(COATED)
        tab = self.tab
        self.choose(tab.cmb_mesh_workflow, "single")
        tab.cmb_freq_mode.setCurrentIndex(0)
        tab.edit_freq_list.setText("1")
        for path in (self.rivet, coated):
            with self.subTest(path.name):
                self.messages.clear()
                self.window.geometry_tab.open_file(str(path))
                self.solve(tab)
                self.assertEqual(len(self.messages), 1)
                self.assertTrue(self.messages[0].startswith(FASTENER), self.messages)
                self.assertEqual(tab.lbl_status.text(), f"Solve failed: {FASTENER}")


if __name__ == "__main__":
    unittest.main()
