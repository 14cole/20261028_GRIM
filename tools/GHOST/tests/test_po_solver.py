"""The PO Solver tab: entries, solving, results, and what it hands to the other tabs.

Skipped where GRIM or Qt is not installed beside GHOST.
"""
import os
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest import mock

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_ROOT = Path(__file__).resolve().parents[3]
if (_ROOT / "GRIM_Backend").is_dir() and str(_ROOT) not in sys.path:
    sys.path.append(str(_ROOT))
try:
    from PySide6.QtCore import QEvent, QSettings
    from PySide6.QtGui import QCloseEvent
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
    from GRIM_Backend.assembly.scene_picking import on_screen
    from GRIM_Backend.po import workspace as po
    from GRIM_Backend.po.workspace import PoSolverWorkspace
except ImportError as error:
    raise unittest.SkipTest(f"GRIM with Qt is not available: {error}")

from ghost_backend.assembly import mesh_estimate
from tests.test_assembly_features import BuildFiles, box, load, write_stl
from tests.test_assembly_surface_files import CORNERS, QUADS, TOP, write_exodus

RAM = "frequency_hz,resistance_ohm,reactance_ohm\n2e9,100,140\n4e9,140,160\n"


class PoSolver(BuildFiles):
    """The tab by itself."""

    def setUp(self):
        super().setUp()
        self.app = QApplication.instance() or QApplication([])
        self.page = self.new_page()

    def new_page(self):
        page = PoSolverWorkspace()
        page.show()
        self.addCleanup(self.app.processEvents)
        self.addCleanup(page.deleteLater)
        self.addCleanup(page.close)
        return page

    def until(self, ended):
        deadline = time.monotonic() + 30.0
        while not ended() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertTrue(ended())

    def look(self):
        """Wait until the tab has looked at the files."""
        self.until(lambda: not self.page._look.isActive())

    def choose(self, picker, path):
        picker.set_path(str(path))
        picker.editing_finished.emit()
        self.look()

    def enter(self, mesh="box.stl", frequencies="3", azimuths="0:330:30", elevations="0"):
        page = self.page
        page.units.setCurrentIndex(page.units.findData("meters"))
        self.choose(page.mesh, self.dir / mesh)
        for field, text in zip(page.axes.values(), (frequencies, azimuths, elevations)):
            field.setText(text)

    def solve(self):
        self.page.solve_button.click()
        self.assertEqual(self.page.error.text() if self.page.error.isVisible() else "", "")
        self.until(lambda: not self.page.job_is_running())
        self.look()

    def refused(self, wanted):
        """Solve says what is missing, and starts nothing."""
        self.page.solve_button.click()
        self.assertFalse(self.page.job_is_running())
        self.assertTrue(self.page.error.isVisible())
        self.assertIn(wanted, self.page.error.text())

    def test_solves_a_body_and_shows_the_result(self):
        page = self.page
        self.assertEqual([field.text() for field in page.axes.values()], ["", "0:359:1", "0"])
        self.assertFalse(page.views.isTabVisible(1))
        self.refused("Choose the surface mesh")
        self.choose(page.mesh, self.dir / "box.stl")
        self.assertFalse(page.error.isVisible())
        self.assertEqual(page.mesh_hint.text(),
                         "12 triangles, 0.4 \u00d7 1 \u00d7 0.2 units of the mesh (width, length, height).")
        self.refused("units of the mesh")
        page.units.setCurrentIndex(page.units.findData("meters"))
        self.assertIn("0.2 m (width", page.mesh_hint.text())
        for text, wanted in (("", "Enter the frequencies"), ("3, x", "frequencies cannot be read"),
                             ("0", "above 0 GHz")):
            page.axes["frequencies_ghz"].setText(text)
            self.refused(wanted)
        self.assertEqual(page.output.path(), str(self.dir / "box_po.grim"))
        page.axes["frequencies_ghz"].setText("3, 6")
        page.axes["azimuths_deg"].setText("0:330:30")
        said = []
        page.status_changed.connect(said.append)
        page.solve_button.click()
        self.assertTrue(page.job_is_running() and page.progress.isVisible() and page.cancel_button.isVisible())
        self.assertFalse(page.solve_button.isVisible() or page.mesh.isEnabled())
        self.until(lambda: not page.job_is_running())
        self.assertTrue(page.solve_button.isVisible() and page.mesh.isEnabled())
        self.assertFalse(page.progress.isVisible())
        self.assertIn("Solved the body and saved box_po.grim. 1 thing to check, listed under the plot.", said)
        # The result: what was solved, its limits, and the levels of the file.
        self.assertEqual((page.views.currentIndex(), page.result), (1, str(self.dir / "box_po.grim")))
        self.assertIn("box.stl, bare metal, up to 6 bounces", page.result_title.text())
        self.assertIn("Check: The azimuth steps of 30\u00b0 are too coarse", page.result_checks.text())
        self.assertIn("5 to 10 dB higher", page.result_limits.text())
        payload = load(page.result)
        stored = 10.0 * np.log10(payload["rcs_power"])      # azimuth, elevation, frequency, VV HH VH
        plot = page.plot
        choice = plot.at["frequencies"][1]
        self.assertEqual([choice.itemText(k) for k in range(choice.count())], ["3 GHz", "6 GHz"])
        self.assertFalse(plot.at["elevations"][1].isVisible())
        choice.setCurrentIndex(1)
        samples, levels = plot.curves()
        np.testing.assert_allclose(samples, np.arange(0.0, 360.0, 30.0))
        np.testing.assert_allclose(levels, stored[:, 0, 1, :2], atol=1e-3)
        plot.along.setCurrentIndex(plot.along.findText("Frequency"))
        plot.at["azimuths"][1].setCurrentIndex(3)
        samples, levels = plot.curves()
        np.testing.assert_allclose(samples, [3.0, 6.0])
        np.testing.assert_allclose(levels, stored[3, 0, :, :2], atol=1e-3)
        # The pointer reads the look next to it.
        axes = plot.figure.axes[0]
        plot._point_out(mock.Mock(inaxes=axes, xdata=5.5))
        self.assertEqual(plot.readout.text(), f"6 GHz: VV {levels[1, 0]:.1f}, HH {levels[1, 1]:.1f} dBsm")
        plot._point_out(None)
        self.assertEqual(plot.readout.text(), "")
        # What the buttons beside it hand on.
        shown, used = [], []
        page.show_in_plotting.connect(shown.append)
        page.use_in_assembly.connect(used.append)
        page.plotting_button.click()
        page.assembly_button.click()
        self.assertEqual(shown, [page.result])
        self.assertEqual(used, [dict(response=page.result, mesh=str(self.dir / "box.stl"), units="meters",
                                     flip_normals=False)])

    def test_a_file_is_replaced_only_after_a_question(self):
        self.enter()
        self.solve()
        before = Path(self.page.result).stat().st_mtime_ns
        answer = lambda button: mock.patch.object(po.QMessageBox, "question", return_value=button)
        with answer(QMessageBox.StandardButton.No) as asked:
            self.page.solve_button.click()
        self.assertEqual((asked.call_count, self.page.job_is_running()), (1, False))
        with answer(QMessageBox.StandardButton.Yes):
            self.solve()
        self.assertNotEqual(Path(self.page.result).stat().st_mtime_ns, before)

    def test_solve_waits_for_a_mesh_that_is_still_read(self):
        page = self.page
        self.enter()
        # A new export under the same name: nothing of the old one counts.
        write_stl(self.dir / "box.stl", 2.0 * box())
        os.utime(self.dir / "box.stl", ns=(1, 1))
        page.solve_button.click()
        self.until(lambda: page.job_is_running() or page.error.isVisible())
        self.until(lambda: not page.job_is_running())
        self.assertFalse(page.error.isVisible())
        self.assertIn("0.8 \u00d7 2 \u00d7 0.4 m", page.mesh_hint.text())
        self.assertTrue(Path(page.result).exists())

    def test_advises_the_angle_step_and_tells_the_time(self):
        page = self.page
        azimuths, button = page.axes["azimuths_deg"], page.use_step
        self.assertEqual((page.advice.text(), button.isVisible(), page.run_time.text()), ("", False, ""))
        self.choose(page.mesh, self.dir / "box.stl")
        self.assertEqual(page._survey.problem, "")
        page.axes["frequencies_ghz"].setText("1, 20")
        self.assertEqual(page.advice.text(), "")          # its size is not known yet
        self.assertRegex(page.run_time.text(), r"Takes .* for 360 looks\.")
        page.units.setCurrentIndex(page.units.findData("meters"))
        # The box is 1.08 m from corner to corner, so its lobes are 0.4 degrees wide.
        self.assertRegex(page.advice.text(), r"1\.08 m across: at 20 GHz, steps of 1\u00b0 miss peaks")
        self.assertEqual(button.text(), "Use 0.3\u00b0")
        for before, after in (("0:359:1", "0:359.7:0.3"), ("", "0:359.7:0.3"), ("0:360:1", "0:359.7:0.3"),
                              ("-180:179:1", "-180:179.7:0.3"), ("-45:45:1", "-45:45:0.3")):
            with self.subTest(before):
                azimuths.setText(before)
                self.assertTrue(button.isVisible())
                button.click()
                self.assertEqual(azimuths.text(), after)
                self.assertFalse(button.isVisible())
                self.assertIn("steps of 0.3\u00b0 or finer follow every lobe", page.advice.text())
        # Single looks are no sweep, finer steps than needed stay, and one sweep cannot stand for
        # two or for what cannot be read.
        for text in ("0, 90, 180", "0:10:0.1", "0:40:1, 90:130:1", "0:359:1:2", "nose"):
            with self.subTest(text):
                azimuths.setText(text)
                self.assertFalse(button.isVisible())
        # Looking at the entries must not slow down the looks whose time is told.
        with mock.patch.object(po, "load_ghost_module") as loaded:
            for _ in range(3):
                page._advise()
        loaded.assert_not_called()
        # A file that is no mesh says so at once.
        (self.dir / "text.stl").write_text("no mesh")
        self.choose(page.mesh, self.dir / "text.stl")
        self.assertIn("The mesh cannot be used. ", page.mesh_hint.text())
        self.assertEqual((button.isVisible(), page.run_time.text()), (False, ""))
        self.refused("text.stl")

    def test_a_mesh_with_holes_offers_to_flip_it(self):
        page = self.page
        self.choose(page.mesh, self.dir / "box.stl")
        self.assertFalse(page.flip_normals.isVisible())
        write_stl(self.dir / "open.stl", box()[2:, ::-1])
        self.enter("open.stl")
        self.assertTrue(page.flip_normals.isVisible())
        self.assertIn("It has holes.", page.mesh_hint.text())
        page.flip_normals.setChecked(True)
        self.solve()
        self.assertTrue(page._result_body["flip_normals"])
        again = self.new_page()
        again.open_result(page.result)
        self.assertTrue(again.flip_normals.isChecked())

    def test_solves_a_coated_body(self):
        page, coating = self.page, self.dir / "ram.csv"
        self.enter(frequencies="3, 5")
        self.assertEqual((page.coating.path(), page.coating.edit.placeholderText()), ("", "Blank: bare metal"))
        self.assertEqual(page.settings()["coating"], "")
        page.coating.set_path(str(coating))
        for text, wanted in ((None, "The coating file ram.csv was not found"),
                             ("frequency_hz,eps_real\n3e9,4\n", "resistance_ohm"),
                             (RAM, "covers 2 to 4 GHz. The estimate needs 3 to 5 GHz")):
            if text:
                coating.write_text(text)
            self.refused(wanted)
        page.axes["frequencies_ghz"].setText("3")
        self.solve()
        self.assertIn("box.stl, metal coated as in ram.csv, up to 6 bounces", page.result_title.text())

    def test_solves_a_body_coated_in_part(self):
        page, coating, area = self.page, self.dir / "ram.csv", self.dir / "nose.stl"
        coating.write_text(RAM)
        body = box()
        nose = body[np.isclose(body[:, :, 1].min(axis=1), 0.5)]
        write_stl(area, nose + [0.0, 0.1, 0.0])
        self.enter()
        # There is only something to ask once there is a coating.
        self.assertFalse(page.coated_area.isVisible() or page.area_hint.isVisible())
        self.choose(page.coating, coating)
        self.assertTrue(page.coated_area.isVisible() and page.area_hint.isVisible())
        self.assertEqual(page.coated_area.edit.placeholderText(), "Blank: the whole body")
        self.assertIn("export that skin as a mesh of its own", page.area_hint.text())
        self.assertEqual(page.settings()["coated_area"], "")
        for path, wanted in ((self.dir / "gone.stl", "gone.stl of the coated area was not found"),
                             (area, "does not lie on the skin of the body")):
            self.choose(page.coated_area, path)
            self.refused(wanted)
        # A new export under the same name counts at once, and is looked at when it is chosen.
        write_stl(area, nose)
        os.utime(area, ns=(1, 1))
        self.assertEqual(page.settings()["coated_area"], str(area))
        self.choose(page.coated_area, area)
        self.assertEqual(page.area_hint.text(), "Covers 5.88% of the skin, 0.08 m\u00b2.")
        # Back from the CAD program, the tab sees what was exported there meanwhile.
        write_stl(area, np.concatenate([nose, nose[:, ::-1] * [1.0, -1.0, 1.0]]))
        QApplication.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
        self.look()
        self.assertEqual(page.area_hint.text(), "Covers 11.8% of the skin, 0.16 m\u00b2.")
        write_stl(area, nose)
        os.utime(area, ns=(1, 1))
        QApplication.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
        self.look()
        self.assertIn("coated area", page.canvas.model.group_ids)
        # Without a coating it does not count.
        self.choose(page.coating, "")
        self.assertFalse(page.coated_area.isVisible())
        self.assertEqual(page.settings()["coated_area"], "")
        self.choose(page.coating, coating)
        self.solve()
        self.assertIn("bare metal, coated as in ram.csv on the area of nose.stl (5.88% of the skin)",
                      page.result_title.text())
        again = self.new_page()
        again.open_result(page.result)
        self.assertEqual((again.coating.path(), again.coated_area.path()), (str(coating), str(area)))

    def test_looks_for_one_coated_area_at_a_time(self):
        """Large meshes take a while, and each entry asks for another look."""
        page, asked, go = self.page, [], threading.Event()
        (self.dir / "ram.csv").write_text(RAM)
        self.enter()
        self.choose(page.coating, self.dir / "ram.csv")

        def coated_share(_mesh, _area, units, cancel_check):
            asked.append(units)
            go.wait(10.0)
            if cancel_check():
                raise InterruptedError
            return 0.5, 1.0, []

        with mock.patch.object(mesh_estimate, "coated_share", coated_share):
            page.coated_area.set_path(str(self.dir / "box.stl"))
            for units in ("meters", "inches", "feet", "millimeters"):
                page.units.setCurrentIndex(page.units.findData(units))
                page._look_at_files()
                self.until(lambda: asked)
            go.set()
            self.look()
        self.assertEqual(asked, ["meters", "millimeters"])
        self.assertIn("Covers 50% of the skin", page.area_hint.text())

    def material(self, row, text, answer=""):
        """Pick an entry of a block's list, and answer the window that asks for a file."""
        table = self.page.blocks
        choice = table.cellWidget(row, 2)
        choice.setCurrentIndex(choice.findText(text))
        with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(answer), "")):
            choice.activated.emit(choice.currentIndex())
        return table.cellWidget(row, 2).currentText()

    def test_solves_a_body_with_a_material_for_each_block(self):
        page, mesh, table = self.page, self.dir / "box.exo", self.page.blocks
        nodes = (CORNERS - 0.5) * [0.4, 1.0, 0.2]       # as box.stl
        write_exodus(mesh, nodes, [(1, "SHELL4", QUADS[[0, 2, 4]]), (2, "SHELL4", QUADS[[1, 3]]),
                                   (3, "TRISHELL3", TOP)], ["skin", "ends", "roof"])
        ram, foam = self.dir / "ram.csv", self.dir / "foam.csv"
        ram.write_text(RAM)
        foam.write_text("frequency_hz,resistance_ohm,reactance_ohm\n2e9,60,-200\n2.5e9,60,-200\n")
        self.enter()
        self.assertTrue(page.coating.isVisible())
        self.assertFalse(table.isVisible())
        # A mesh with blocks brings its table, in place of the one coating.
        self.enter("box.exo")
        self.assertTrue(table.isVisible() and not page.coating.isVisible())
        self.assertEqual([[table.item(row, column).text() for column in (0, 1)] for row in range(3)],
                         [["skin", "58.8%"], ["ends", "11.8%"], ["roof", "29.4%"]])
        offered = lambda row: [table.cellWidget(row, 2).itemText(k)
                               for k in range(table.cellWidget(row, 2).count())]
        self.assertEqual(offered(0), ["Metal (PEC)", "Material file\u2026"])
        self.assertEqual(self.material(1, "Material file\u2026", foam), "foam.csv")
        self.assertEqual(self.material(1, "Material file\u2026"), "foam.csv")     # canceled
        self.assertEqual(self.material(2, "Material file\u2026", ram), "ram.csv")
        self.assertEqual(offered(0), ["Metal (PEC)", "foam.csv", "ram.csv", "Material file\u2026"])
        # Each material has its color, in the table and in the view.
        model = page.canvas.model
        shown = {name: model.group(name).style["color"] for name in model.group_ids}
        self.assertEqual(shown, {f"block/{name}": color for name, color in table.colors().items()})
        self.assertEqual(len(set(shown.values())), 3)
        table.selectRow(1)
        self.assertEqual(page.canvas._marked_group, "block/ends")
        # A click on a block in the view chooses its row.
        roof = on_screen(page.canvas.axes, page.canvas.model.group("block/roof").master_geometry)
        page.canvas.clicked.emit(*roof[:3].mean(axis=0)[:2], False)
        self.assertEqual(page.canvas._marked_group, "block/roof")
        self.refused("Block ends: The coating file covers 2 to 2.5 GHz.")
        self.assertEqual(self.material(1, "ram.csv"), "ram.csv")
        self.assertFalse(page.error.isVisible())
        self.assertEqual(self.material(2, "Metal (PEC)"), "Metal (PEC)")
        self.assertEqual(page.settings()["block_coatings"], {"skin": None, "ends": str(ram), "roof": None})
        self.solve()
        self.assertIn("bare metal, coated as in ram.csv on ends (11.8% of the skin)", page.result_title.text())
        self.page = again = self.new_page()
        again.open_result(page.result)
        self.look()
        self.assertEqual(again.blocks.materials(), {"skin": None, "ends": str(ram), "roof": None})
        # A lost file is named.
        ram.unlink()
        self.refused("ram.csv of block ends was not found")
        # A mesh that turns out to have blocks asks for a look at the materials first.
        self.enter()
        write_exodus(self.dir / "new.exo", nodes, [(1, "SHELL4", QUADS[[0, 1]]), (2, "SHELL4", QUADS[2:5]),
                                                   (3, "TRISHELL3", TOP)], ["a", "b", "c"])
        again.mesh.set_path(str(self.dir / "new.exo"))
        again.solve_button.click()
        self.until(lambda: again.error.isVisible() or again.job_is_running())
        self.assertIn("The mesh has new blocks. Check the material of each.", again.error.text())

    def test_a_large_mesh_is_shown_without_gaps(self):
        """The view joins near corners. It leaves out no triangle that would leave a hole."""
        turn, along = np.linspace(0.0, 2.0 * np.pi, 121), np.linspace(-1.0, 1.0, 101)
        skin = np.stack([0.3 * np.cos(turn)[None, :] * np.ones((101, 1)), along[:, None] * np.ones(121),
                         0.3 * np.sin(turn)[None, :] * np.ones((101, 1))], axis=-1)
        a, b, c, d = skin[:-1, :-1], skin[1:, :-1], skin[1:, 1:], skin[:-1, 1:]
        mesh = np.concatenate([np.stack(corners, axis=2).reshape(-1, 3, 3) for corners in ((a, b, c), (a, c, d))])
        block = (mesh[:, :, 1].mean(axis=1) > 0.0).astype(int)
        shown, shown_block = po.for_the_view(mesh, block, 3000)
        self.assertTrue(1000 < len(shown) < 4500, len(shown))
        self.assertEqual(set(shown_block.tolist()), {0, 1})
        area = lambda triangles: 0.5 * np.linalg.norm(np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1).sum()
        self.assertAlmostEqual(area(shown) / area(mesh), 1.0, delta=0.05)
        # Every edge has two triangles, but for the rims of the open tube.
        corners = np.unique(np.round(shown.reshape(-1, 3), 9), axis=0, return_inverse=True)[1].reshape(-1, 3)
        edges = np.sort(corners[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
        count = np.unique(edges, axis=0, return_counts=True)[1]
        self.assertGreater(np.mean(count == 2), 0.95)
        few = po.for_the_view(mesh[:10], block[:10])[0]
        np.testing.assert_array_equal(few, mesh[:10])

    def test_a_canceled_or_failed_run_changes_nothing(self):
        page, said = self.page, []
        page.status_changed.connect(said.append)
        self.enter(azimuths="0:359.75:0.25", elevations="0, 10, 20")
        settings = page.settings()
        page.solve_button.click()
        page.cancel_button.click()
        self.until(lambda: not page.job_is_running())
        self.assertIn("Canceled. No file was changed.", said)
        self.assertEqual(page.settings(), settings)
        self.assertFalse(Path(settings["output_grim"]).exists() or page.views.isTabVisible(1))
        # The trial looks for the run time stopped for the run, and are made again after it.
        self.look()
        self.assertIsNotNone(page._survey.speed)
        # What the solver itself refuses is shown where the entries are.
        write_stl(self.dir / "flat.stl", box()[:2])
        with mock.patch.object(page, "settings", return_value=dict(settings, mesh=str(self.dir / "bad.stl"))):
            (self.dir / "bad.stl").write_text("not a mesh")
            page.solve_button.click()
        self.until(lambda: not page.job_is_running())
        self.assertIn("bad.stl", page.error.text())
        self.assertFalse(page.views.isTabVisible(1))

    def test_opens_an_earlier_result(self):
        page, coating = self.page, self.dir / "ram.csv"
        coating.write_text(RAM)
        self.enter()
        self.choose(page.coating, coating)
        self.solve()
        result = page.result
        self.page = again = self.new_page()
        with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(result, "")):
            again.open_button.click()
        self.look()
        self.assertEqual(again.settings(), page.settings())
        self.assertEqual((again.result, again.views.currentIndex()), (result, 1))
        self.assertEqual(again._result_body, page._result_body)
        self.assertFalse(again.error.isVisible())
        # A file that was changed or lost since is named, and only that keeps it from solving.
        coating.write_text(RAM.replace("140", "150"))
        again.open_result(result)
        self.assertIn("ram.csv has changed since", again.error.text())
        self.assertEqual(again.coating.path(), str(coating))
        (self.dir / "box.stl").unlink()
        coating.unlink()
        again.open_result(result)
        self.assertIn("box.stl was not found, ram.csv was not found", again.error.text())
        self.assertEqual(again._result_body["mesh"], "")
        self.refused("Choose the surface mesh")
        # Any other file is refused, and changes nothing.
        for name in ("other.grim", "text.grim"):
            other = self.dir / name
            if name == "other.grim":
                other = self.body(name, np.arange(0.0, 360.0, 30.0))
            else:
                other.write_text("no result")
            again.open_result(str(other))
            self.assertIn(f"{name} is not a result of the PO solver.", again.error.text())
            self.assertEqual(again.result, result)

    def test_the_very_file_is_found_by_what_it_holds(self):
        """Two bodies, each with its own coating of the same name beside it."""
        page, results = self.page, []
        for name, ohms in (("one", "100"), ("two", "300")):
            (self.dir / name).mkdir()
            write_stl(self.dir / name / "box.stl", box())
            (self.dir / name / "ram.csv").write_text(RAM.replace("100", ohms))
            self.enter(f"{name}/box.stl")
            self.choose(page.coating, self.dir / name / "ram.csv")
            self.solve()
            results.append(page.result)
        page.open_result(results[0])
        self.assertEqual(page.coating.path(), str(self.dir / "one" / "ram.csv"))
        page.open_result(results[1])
        self.assertEqual(page.coating.path(), str(self.dir / "two" / "ram.csv"))


class MainWindow(BuildFiles):
    """The tab between its neighbors."""

    def setUp(self):
        super().setUp()
        from GRIM_Backend.ui.app import GrimCutWindow
        self.app = QApplication.instance() or QApplication([])
        self.window = GrimCutWindow(settings=QSettings(str(self.dir / "grim.ini"), QSettings.IniFormat))
        self.addCleanup(self.app.processEvents)
        self.addCleanup(self.window.deleteLater)
        self.window.show()
        self.app.processEvents()

    until = PoSolver.until

    def test_solves_between_ghost_and_assembly(self):
        window, tab = self.window, self.window.po_solver
        names = [window.main_tabs.tabText(k) for k in range(window.main_tabs.count())]
        self.assertEqual(names[:5], ["Plotting", "FREDDY", "GHOST", "PO Solver", "Assembly (BETA)"])
        self.assertIsNone(tab.workspace)                    # it loads when it is opened
        window.main_tabs.setCurrentWidget(tab)
        page = tab.workspace
        page.units.setCurrentIndex(page.units.findData("meters"))
        page.mesh.set_path(str(self.dir / "box.stl"))
        page.mesh.editing_finished.emit()
        page.axes["frequencies_ghz"].setText("3")
        page.axes["azimuths_deg"].setText("0:359.75:0.25")
        page.axes["elevations_deg"].setText("0:40:10")
        page.solve_button.click()
        self.until(tab.job_is_running)
        # Closing stops the run first, and says so.
        window.main_tabs.setCurrentIndex(0)
        event = QCloseEvent()
        with mock.patch.object(QMessageBox, "warning") as warned:
            window.closeEvent(event)
        self.assertIn("PO solver was told to stop", warned.call_args.args[2])
        self.assertFalse(event.isAccepted())
        self.assertIs(window.main_tabs.currentWidget(), tab)
        self.until(lambda: not tab.job_is_running())
        self.assertFalse(Path(page.output.path()).exists())
        # A result goes to the datasets, and to Assembly as the body.
        page.axes["azimuths_deg"].setText("0:330:30")
        page.axes["elevations_deg"].setText("0")
        page.solve_button.click()
        self.until(lambda: page.result and not tab.job_is_running())
        page.plotting_button.click()
        self.assertEqual(window.main_tabs.currentIndex(), 0)
        self.until(lambda: window.table.rowCount() == 1)
        window.main_tabs.setCurrentWidget(tab)
        page.assembly_button.click()
        panel = window.feature_assembly_panel
        self.assertIs(window.main_tabs.currentWidget(), window.assembly_workspace)
        self.assertEqual((panel.base_picker.path(), panel.surface_picker.path()),
                         (page.result, str(self.dir / "box.stl")))
        self.until(lambda: not panel.job_is_running() and not panel._geometry_preview_timer.isActive())
        self.assertFalse(hasattr(panel, "estimate_body_button"))


if __name__ == "__main__":
    unittest.main()
