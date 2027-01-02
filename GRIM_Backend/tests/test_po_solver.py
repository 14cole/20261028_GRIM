"""The PO Solver and Full Wave tabs: entries, solving, results, and what it hands to the other tabs.

Skipped where Qt is not installed.
"""
import contextlib
import gc
import io
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sys
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock
import weakref

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, QRect, QSettings, QSize, Qt, QUrl
    from PySide6.QtGui import (
        QCloseEvent, QColor, QDragEnterEvent, QDragLeaveEvent, QDragMoveEvent, QDropEvent, QHelpEvent, QMouseEvent,
        QWheelEvent,
    )
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import (
        QApplication, QColorDialog, QFileDialog, QGroupBox, QLineEdit, QMessageBox, QStyle,
        QStyleOptionComboBox, QToolTip,
    )
    from GRIM_Backend.assembly.model import MESH_ESTIMATE_KEY
    from GRIM_Backend.assembly.response_comparison import _readable
    from GRIM_Backend.assembly.scene_picking import on_screen
    from GRIM_Backend.datasets import transforms
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po import scene, workspace as po
    from GRIM_Backend.po.entries import COLORS, METAL_COLOR
    from GRIM_Backend.po.plot import RUN_COLORS
    from GRIM_Backend.po.workspace import SolverWorkspace
    from GRIM_Backend.ui.palette import APPLICATION_PALETTES
except ImportError as error:
    raise unittest.SkipTest(f"GRIM with Qt is not available: {error}")

from GRIM_Backend.geometry.frames import CAD2AXIS
from GRIM_Backend.geometry.surface import read_surface_mesh
from GRIM_Backend.po.calculation import mesh_estimate
from GRIM_Backend.po.calculation.ray_view import RayView
from GRIM_Backend.tests.test_assembly_features import BuildFiles, amplitude, box, load, write_stl
from GRIM_Backend.tests.test_assembly_mesh import round_mesh
from GRIM_Backend.tests.test_assembly_round_body import OUTLINE, fins
from GRIM_Backend.tests.test_assembly_surface_files import CORNERS, QUADS, TOP, write_exodus

RAM = "frequency_hz,resistance_ohm,reactance_ohm\n2e9,100,140\n4e9,140,160\n"


def enter_samples(entry, text):
    """Enter a list, or start:stop:step."""
    if ":" in text:
        entry.set_range(*map(float, text.split(":")))
    else:
        entry.list.setText(text)
        entry.mode.setCurrentIndex(0)


def curves(plot):
    """The samples, and the levels of each curve beside each other, when all have the same samples."""
    found, missing = plot.curves()
    assert not missing and all(np.array_equal(each[2], found[0][2]) for each in found)
    return found[0][2], np.stack([each[3] for each in found], axis=1)


class PoSolver(BuildFiles):
    """The tab by itself."""

    def setUp(self):
        super().setUp()
        self.app = QApplication.instance() or QApplication([])
        self.page = self.new_page()

    def new_page(self, settings=None, **more):
        page = SolverWorkspace(settings=settings, **more)
        page.show()
        self.addCleanup(self.app.processEvents)
        self.addCleanup(page.deleteLater)
        self.addCleanup(page.close)
        return page

    def until(self, ended):
        deadline = time.monotonic() + 120.0             # for a busy computer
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

    def enter(self, mesh="box.stl", frequencies="3", azimuths="0:360:30", elevations="0"):
        page = self.page
        page.units.setCurrentIndex(page.units.findData("meters"))
        self.choose(page.mesh, self.dir / mesh)
        for entry, text in zip(page.axes.values(), (frequencies, azimuths, elevations)):
            enter_samples(entry, text)

    def material(self, key, text, answer=""):
        """Pick a material in the line of ``key``, and answer the window that asks for a file."""
        choice = self.page.materials.choice(key)
        choice.setCurrentIndex(choice.findText(text))
        with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(answer), "")):
            choice.activated.emit(choice.currentIndex())
        self.look()
        return self.page.materials.choice(key).currentText()

    def coat(self, path, key=""):
        return self.material(key, "Material file\u2026", path)

    def solve_by(self, method):
        """Choose this method, as a click on its entry in the list does."""
        choice = self.page.method
        choice.setCurrentIndex(choice.findData(method))
        choice.activated.emit(choice.currentIndex())

    def ghost_tip(self):
        """What the entry of GHOST's round body says, and whether it can be chosen."""
        item = self.page.method.model().item(1)
        return item.toolTip(), item.isEnabled()

    def solve(self):
        self.page.solve_button.click()
        self.assertEqual(self.page.error.text() if self.page.error.isVisible() else "", "")
        self.until(lambda: not self.page.job_is_running())
        self.look()

    def reuse(self, path):
        """Open a result, and enter what it was solved with."""
        self.page.open_result(str(path))
        self.page.runs.use_button.click()
        self.look()

    def states(self):
        return [(run.name, run.state) for run in self.page.runs.runs]

    def refused(self, wanted):
        """Solve says what is missing, and starts nothing."""
        self.page.solve_button.click()
        self.assertFalse(self.page.job_is_running())
        self.assertTrue(self.page.error.isVisible())
        self.assertIn(wanted, self.page.error.text())

    def test_solves_a_body_and_shows_the_result(self):
        page = self.page
        self.assertEqual([entry.samples() for entry in page.axes.values()],
                         [tuple(range(1, 11)), tuple(range(360)), (0.0,)])
        self.assertTrue(page.result_side.isHidden())
        self.refused("Choose the surface mesh")
        self.choose(page.mesh, self.dir / "box.stl")
        self.assertFalse(page.error.isVisible())
        # A mesh is in inches unless something else is chosen.
        self.assertEqual(page.mesh_size.text(), "0.4 \u00d7 1 \u00d7 0.2 in, good past 100 GHz")
        self.assertIn("12 triangles", page.mesh_size.toolTip())
        self.assertFalse(page.mesh_hint.isVisible())
        # A mesh may be drawn any way around: the tab does not say where its nose is.
        self.assertEqual([text.get_text() for text in page.canvas.axes.texts if "\u00b0" in text.get_text()],
                         ["0\u00b0 (+X)", "90\u00b0 (+Y)", "180\u00b0", "270\u00b0"])
        self.assertEqual(page.settings()["units"], "inches")
        page.units.setCurrentIndex(page.units.findData("meters"))
        self.assertEqual(page.mesh_size.text(), "0.4 \u00d7 1 \u00d7 0.2 m, good past 100 GHz")
        for text, wanted in (("", "Enter the values of the frequencies"),
                             ("3, x", "The frequencies cannot be read"), ("0", "above 0 GHz")):
            enter_samples(page.axes["frequencies_ghz"], text)
            self.refused(wanted)
        self.assertEqual(page.output.path(), str(self.dir / "box_po.grim"))
        enter_samples(page.axes["frequencies_ghz"], "1, 6")
        enter_samples(page.axes["azimuths_deg"], "0:360:30")
        said = []
        page.status_changed.connect(said.append)
        page.solve_button.click()
        self.assertTrue(page.job_is_running() and page.runs.table.isVisible())
        self.assertEqual((self.states(), page.runs.remove_button.text()), ([("box_po", "Running")], "Cancel"))
        self.assertTrue(page.solve_button.isVisible() and page.mesh.isEnabled())
        self.assertEqual(page.result, "")
        self.until(lambda: not page.job_is_running())
        self.assertEqual((self.states(), page.runs.remove_button.text()), ([("box_po", "Done")], "Remove"))
        self.assertIn("Solved the body and saved box_po.grim. 1 thing to check: rest the pointer on the run.", said)
        # The result: what was solved, what to check, and the levels of the file.
        self.assertTrue(page.result_side.isVisible() and page.canvas.isVisible())
        self.assertEqual(page.result, str(self.dir / "box_po.grim"))
        self.assertIn("box.stl, bare metal, all bounces", page.runs.current().about())
        (check,) = page.runs.current().checks()             # wide azimuth steps are the user's choice
        self.assertIn("only 3.3 wavelengths long at 1 GHz", check)
        # No text explains the plot. The list has a sign, and tells it all when the pointer rests on the run.
        row = [page.runs.table.item(0, column) for column in range(page.runs.table.columnCount())]
        self.assertFalse(row[-1].icon().isNull())
        for text in ("box_po.grim", "only 3.3 wavelengths long", "bare metal, all bounces"):
            self.assertTrue(all(text in item.toolTip() for item in row), text)
        self.assertNotIn("dB higher", row[0].toolTip())         # true of every run, so it stands in the guide
        payload = load(page.result)
        stored = 10.0 * np.log10(payload["rcs_power"])      # azimuth, elevation, frequency, VV HH VH
        plot = page.plot
        choice = plot.at["frequencies"][1]
        self.assertEqual([choice.itemText(k) for k in range(choice.count())], ["1 GHz", "6 GHz"])
        self.assertFalse(plot.at["elevations"][1].isVisible())
        choice.setCurrentIndex(1)
        samples, levels = curves(plot)
        np.testing.assert_allclose(samples, np.arange(0.0, 360.0, 30.0))
        np.testing.assert_allclose(levels, stored[:, 0, 1, :2], atol=1e-3)
        plot.along.setCurrentIndex(plot.along.findText("Frequency"))
        plot.at["azimuths"][1].setCurrentIndex(3)
        samples, levels = curves(plot)
        np.testing.assert_allclose(samples, [1.0, 6.0])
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
        self.assertEqual([each["files"] for each in shown], [[page.result]])
        self.assertEqual(used, [dict(response=page.result, mesh=str(self.dir / "box.stl"), units="meters",
                                     flip_normals=False)])

    def test_the_ring_and_the_arrow_show_the_look(self):
        page, canvas = self.page, self.page.canvas
        page.resize(1200, 800)
        self.enter()
        canvas.draw()
        # The ring lies around the body, and all of it is in view with its names.
        center, radius, _far = canvas._ring
        np.testing.assert_allclose(center, [(np.min(each) + np.max(each)) / 2.0 for each in box().T], atol=1e-12)
        self.assertGreater(radius, np.hypot(0.2, 0.5))
        seen = lambda points: on_screen(canvas.axes, points)[:, :2]
        around = seen(center + radius * scene.direction(np.arange(0.0, 360.0, 5.0)))
        width, height = canvas.figure.bbox.size
        self.assertTrue(np.all((around > 0.0) & (around < (width, height))))
        self.assertGreater(max(np.ptp(around, axis=0) / (width, height)), 0.6)
        names = {text.get_text(): seen(text.get_position_3d())[0]
                 for text in canvas.axes.texts if "\u00b0" in text.get_text()}
        at = np.array(list(names.values()))
        self.assertTrue(np.all((at > (30.0, 9.0)) & (at < (width - 30.0, height - 9.0))))
        # The names stand in the directions that the solver counts: 0 is +x, 90 is +y.
        for name, way in (("0\u00b0 (+X)", (1, 0, 0)), ("90\u00b0 (+Y)", (0, 1, 0))):
            stands, points = names[name] - seen(center)[0], seen(center + np.array(way, float))[0] - seen(center)[0]
            np.testing.assert_allclose(stands / np.linalg.norm(stands), points / np.linalg.norm(points))
        enter_samples(page.axes["elevations_deg"], "0, 30")
        self.solve()
        # The arrow comes from the look next to the pointer over the plot, along either axis.
        plot, drawn, rays = page.plot, [], RayView(read_surface_mesh(str(self.dir / "box.stl")))
        canvas.draw()
        with mock.patch.object(canvas, "draw_idle", side_effect=drawn.append):
            for along, value, others, look in (("azimuths", 118.0, dict(elevations=1), (120.0, 30.0)),
                                               ("elevations", 3.0, dict(azimuths=9), (270.0, 0.0))):
                plot.along.setCurrentIndex(plot.along.findData(along))
                for key, index in others.items():
                    plot.at[key][1].setCurrentIndex(index)
                plot._point_out(mock.Mock(inaxes=plot.figure.axes[0], xdata=value))
                self.assertEqual(canvas._look, look)
                tail, tip = canvas._arrow._posA_posB
                toward = rays.paths(*look).toward           # as the solver itself has it
                np.testing.assert_allclose([tail, tip], seen(center + canvas._ring[2] * np.outer([1.0, 0.5], toward)))
            picture = np.asarray(canvas.buffer_rgba()).copy()
            plot._point_out(None)
            self.assertIsNone(canvas._look)
            self.assertTrue(np.any(picture != np.asarray(canvas.buffer_rgba())))
        self.assertEqual(drawn, [])                         # the body was not drawn again for it
        # A click there takes the look for the rays.
        self.click(29.0)
        self.assertEqual(page.bounce_row.look(), (270.0, 30.0))
        # A view that was zoomed stays so in a panel of another size. A double click fits it again.
        fitted = canvas._limits()
        canvas._set_limits(0.5 * fitted)
        page.resize(1300, 900)
        self.app.processEvents()
        np.testing.assert_allclose(canvas._limits(), 0.5 * fitted)
        canvas.clicked.emit(9.0, 9.0, True)
        canvas.draw()
        around = seen(center + radius * scene.direction(np.arange(0.0, 360.0, 5.0)))
        self.assertTrue(np.all((around > 0.0) & (around < canvas.figure.bbox.size)))

    def place(self, sample, level=None):
        """Where this sample is in the plot, in the middle of it or at this level."""
        canvas, axes = self.page.plot.canvas, self.page.plot.figure.axes[0]
        x, y = axes.transData.transform((sample, np.mean(axes.get_ylim()) if level is None else level))
        return QPoint(round(x / canvas.device_pixel_ratio), round(canvas.height() - y / canvas.device_pixel_ratio))

    def click(self, sample):
        canvas = self.page.plot.canvas
        canvas.draw()
        QTest.mouseClick(canvas, Qt.LeftButton, Qt.NoModifier, self.place(sample))
        self.app.processEvents()

    def dots(self):
        """Where the dots of the looks are drawn: those behind the body, and those in front of it."""
        self.page.canvas.draw()
        return [part.get_offsets() for part in self.page.canvas._parts if isinstance(part, scene._Looks)]

    def test_a_dot_shows_each_look_that_is_entered(self):
        page, canvas = self.page, self.page.canvas
        page.resize(1200, 800)
        enter_samples(page.axes["azimuths_deg"], "0:360:15")
        self.assertEqual(self.dots(), [])                       # no body, nothing to look at
        self.enter(azimuths="0:360:15", elevations="0:30:10")
        center, _radius, far = canvas._ring
        seen = lambda azimuths, elevations: on_screen(canvas.axes, (center + far * np.concatenate(
            [scene.direction(np.array(azimuths, float), elevation) for elevation in elevations])))
        for azimuths, elevations in ((range(0, 360, 15), (0, 10, 20, 30)), ((20, 50, 110), (-40,)),
                                     ((135,), (0, 90))):
            with self.subTest(azimuths):
                for key, values in (("azimuths_deg", azimuths), ("elevations_deg", elevations)):
                    enter_samples(page.axes[key], ", ".join(map(str, values)))
                behind, front = self.dots()
                places = seen(azimuths, elevations)
                near = places[:, 2] < on_screen(canvas.axes, center)[0, 2]
                for found, wanted in ((behind, places[~near]), (front, places[near])):
                    order = lambda points: points[np.lexsort(np.round(points, 3).T)]
                    np.testing.assert_allclose(order(np.asarray(found)), order(wanted[:, :2]), atol=1e-6)
                # All of them are in view, with the body and the ring.
                self.assertTrue(np.all((places[:, :2] > 0.0) & (places[:, :2] < canvas.figure.bbox.size)))
        # Those behind the body are drawn under it, and the others over it.
        orders = [part.get_zorder() for part in canvas._parts if isinstance(part, scene._Looks)]
        self.assertTrue(orders[0] < canvas._skin.get_zorder() < orders[1])
        # Of more looks than can be told apart, some are drawn, and the ends are among them.
        enter_samples(page.axes["azimuths_deg"], "10:80:0.01")
        enter_samples(page.axes["elevations_deg"], "0")
        drawn = np.concatenate(self.dots())
        self.assertTrue(50 < len(drawn) < 3500)
        for end in seen((10, 80), (0,))[:, :2]:
            self.assertLess(np.linalg.norm(drawn - end, axis=1).min(), 1e-6)
        # Looks that are close together share one, and those that stand alone have theirs.
        for azimuths, count in (("0, 0.5, 90, 180, 270", 4), ("0, 0.2, 0.4, 0.6, 0.8, 1, 45, 90, 135, 180", 5)):
            enter_samples(page.axes["azimuths_deg"], azimuths)
            drawn = np.concatenate(self.dots())
            self.assertEqual(len(drawn), count)
            for look in seen([float(each) for each in azimuths.split(", ")], (0,))[:, :2]:
                self.assertLess(np.linalg.norm(drawn - look, axis=1).min(), 5.0)
            sizes = [part.get_sizes() for part in canvas._parts if isinstance(part, scene._Looks)]
            self.assertGreater(np.sqrt(np.min(sizes) * 4.0 / np.pi), 5.0)
        # While the entries cannot be read there are none, and none beside the rays of one look.
        enter_samples(page.axes["azimuths_deg"], "nose")
        self.assertEqual(self.dots(), [])
        enter_samples(page.axes["azimuths_deg"], "0:360:30")
        self.assertEqual(sum(map(len, self.dots())), 12)
        page.bounce_row.wanted.click()
        self.assertEqual(self.dots(), [])
        page.bounce_row.wanted.click()
        self.assertEqual(sum(map(len, self.dots())), 12)
        # A view that was zoomed stays so.
        canvas._set_limits(0.5 * canvas._limits())
        zoomed = canvas._limits()
        enter_samples(page.axes["elevations_deg"], "0, 60")
        np.testing.assert_allclose(canvas._limits(), zoomed)

    def answer(self, button):
        return mock.patch.object(po.QMessageBox, "question", return_value=button)

    def test_each_run_gets_a_file_of_its_own(self):
        page, output = self.page, self.page.output
        typed = lambda text: (output.edit.selectAll(), output.edit.insert(text), output.edit.textEdited.emit(text))
        path = lambda name: str(self.dir / name)
        self.enter()
        for wanted in ("box_po.grim", "box_po_2.grim"):
            self.assertEqual(output.path(), path(wanted))
            self.solve()
            self.assertEqual(page.result, path(wanted))
        # The coating is in the name, and a typed name stays whatever else is changed.
        ram, area = self.dir / "ram.csv", self.dir / "nose.stl"
        ram.write_text(RAM)
        write_stl(area, box()[np.isclose(box()[:, :, 1].min(axis=1), 0.5)])
        self.coat(ram)
        self.assertEqual(output.edit.text(), "box_po_ram")
        page.set_area(str(area))
        self.assertEqual(output.edit.text(), "box_po_nose_ram")
        page.set_area("")
        typed("3.5 GHz run")
        self.material("", "Metal (PEC)")
        self.assertEqual(output.path(), path("3.5 GHz run.grim"))
        self.solve()
        self.assertEqual((page.result, output.edit.text()), (path("3.5 GHz run.grim"), "3.5 GHz run_2"))
        typed("what?")
        self.refused("cannot hold any of")
        typed("")                               # back to a proposal
        self.assertEqual(output.edit.text(), "box_po_3")
        # Another folder stays for the next mesh too.
        (self.dir / "runs").mkdir()
        for chosen in ("", path("runs")):
            with mock.patch.object(QFileDialog, "getExistingDirectory", return_value=chosen):
                output.button.click()
            self.assertEqual(output.path(), path("runs/box_po.grim" if chosen else "box_po_3.grim"))
        self.enter("nose.stl")
        self.assertEqual(Path(output.path()).parent, self.dir / "runs")
        # An opened result goes on beside itself, under its own name if it has one.
        for opened, wanted in (("box_po.grim", "box_po_3"), ("3.5 GHz run.grim", "3.5 GHz run_2")):
            self.reuse(path(opened))
            self.assertEqual(output.path(), path(wanted + ".grim"))

    def test_starts_again_with_the_last_entries(self):
        kept = QSettings(str(self.dir / "kept.ini"), QSettings.IniFormat)
        ram, other = self.dir / "ram.csv", self.dir / "other"
        ram.write_text(RAM)
        other.mkdir()
        write_stl(other / "box.stl", 2.0 * box())
        (self.dir / "runs").mkdir()

        def start():
            self.page = SolverWorkspace(settings=kept)
            self.page.show()
            self.addCleanup(self.page.deleteLater)
            self.look()
            return self.page, [self.page.mesh.choice.itemText(row) for row in range(self.page.mesh.choice.count())]

        page, names = start()
        self.assertEqual((page.mesh.path(), names, page.output.path()), ("", [], ""))
        self.choose(page.mesh, other / "box.stl")
        page.units.setCurrentIndex(page.units.findData("feet"))
        for entry in page.axes.values():
            enter_samples(entry, "1")
        self.solve()
        self.enter(frequencies="2:4:0.5", azimuths="90, 0")     # in meters
        self.coat(ram)
        page.advanced.set_bounces(3)
        page.output.set_folder(self.dir / "runs")
        page.close()
        page, names = start()
        self.assertEqual(names, [f"box.stl  ({self.dir.name})", "box.stl  (other)"])
        self.assertEqual((page.mesh.path(), page.units.currentData(), page.advanced.bounces()),
                         (str(self.dir / "box.stl"), "meters", 3))
        self.assertEqual(page.materials.materials(), {"": str(ram)})
        self.assertEqual([entry.samples() for entry in page.axes.values()],
                         [(2.0, 2.5, 3.0, 3.5, 4.0), (0.0, 90.0), (0.0,)])
        self.assertEqual(page.axes["azimuths_deg"].list.text(), "90, 0")
        self.assertEqual(page.output.path(), str(self.dir / "runs" / "box_po_ram.grim"))
        self.assertFalse(page.error.isVisible() or page.area_hint.isVisible())
        # One of the last meshes comes with the units that it was solved in.
        page.mesh.choice.activated.emit(1)
        self.assertEqual((page.mesh.path(), page.units.currentData()), (str(other / "box.stl"), "feet"))
        self.look()
        page.close()
        # What a version before the colors has kept is entered too.
        last = json.loads(kept.value("po-solver/entries-v1"))
        self.assertEqual(last.pop("paint"), {"given": {str(ram): COLORS[0]}, "picked": {}})
        kept.setValue("po-solver/entries-v1", json.dumps(last))
        page, names = start()
        self.assertEqual((page.mesh.path(), page.materials.materials()), (str(other / "box.stl"), {"": str(ram)}))
        page.close()
        # A mesh that is gone is not entered, nor its materials. The looks are.
        (other / "box.stl").unlink()
        page, names = start()
        self.assertEqual((page.mesh.path(), page.materials.materials(), page.axes["azimuths_deg"].samples()),
                         ("", {"": None}, (0.0, 90.0)))
        page.close()
        for text in ("", "{}", "no JSON", '{"recent": {}, "mesh": 1}'):
            kept.setValue("po-solver/entries-v1", text)
            page, names = start()
            self.assertEqual((page.mesh.path(), names), ("", []))
            page.close()

    def test_a_coating_of_a_mesh_before_is_still_asked_about_at_the_next_start(self):
        """It shows again with its block, but was not chosen for this mesh."""
        kept, ram = QSettings(str(self.dir / "kept.ini"), QSettings.IniFormat), self.dir / "ram.csv"
        ram.write_text(RAM)
        self.blocks("two.exo", ("hull", [0, 1, 2]), ("nose", [3, 4, 5]))
        self.blocks("one.exo", ("all", range(6)))
        self.page = page = SolverWorkspace(settings=kept)
        page.show()
        self.addCleanup(page.deleteLater)
        self.enter("two.exo")
        self.coat(ram, "nose")
        self.enter("one.exo")
        self.coat(ram)
        self.material("", "Metal (PEC)")
        self.enter("two.exo")
        shown = page.materials.materials()
        self.assertEqual(shown, {"hull": None, "nose": str(ram)})
        for _start in range(2):                                 # and again at the one after it
            page.close()
            self.page = page = SolverWorkspace(settings=kept)
            page.show()
            self.addCleanup(page.deleteLater)
            self.look()
            self.assertEqual(page.materials.materials(), shown)
            self.assertIn("The mesh has other blocks than before", page.area_hint.text())
        self.refused("The mesh has other blocks than before. Check the materials")
        self.coat(ram, "nose")                                  # chosen: no more questions
        page.close()
        self.page = page = SolverWorkspace(settings=kept)
        page.show()
        self.addCleanup(page.deleteLater)
        self.look()
        self.assertEqual((page.materials.materials(), page.area_hint.text()), (shown, ""))
        self.solve()

    def test_files_that_can_only_be_moved_are_refused(self):
        dropped = QMimeData()
        dropped.setUrls([QUrl.fromLocalFile(str(self.dir / "box.stl"))])
        for actions, taken in ((Qt.MoveAction, False), (Qt.CopyAction, True)):
            entered = QDragEnterEvent(QPoint(9, 9), actions, dropped, Qt.LeftButton, Qt.NoModifier)
            self.page.dragEnterEvent(entered)
            self.assertEqual(entered.isAccepted(), taken)

    def drop(self, *files):
        """Drop these files on the tab, with Shift held; whether it takes them.

        Explorer proposes to move them then, and would remove its own if that were accepted.
        """
        dropped = QMimeData()
        dropped.setUrls([QUrl.fromLocalFile(str(file)) for file in files])
        event = Qt.CopyAction | Qt.MoveAction, dropped, Qt.LeftButton, Qt.ShiftModifier
        entered = QDragEnterEvent(QPoint(9, 9), *event)
        self.assertEqual(entered.proposedAction(), Qt.MoveAction)
        entered.ignore()
        self.page.dragEnterEvent(entered)
        if entered.isAccepted():
            done = QDropEvent(QPointF(9, 9), *event)
            self.page.dropEvent(done)
            self.assertEqual((entered.dropAction(), done.dropAction()), (Qt.CopyAction, Qt.CopyAction))
            self.look()
        return entered.isAccepted()

    def test_takes_dropped_files(self):
        page = self.page
        self.assertFalse(any(field.acceptDrops() for field in page.findChildren(QLineEdit)))
        page.units.setCurrentIndex(page.units.findData("meters"))
        self.assertTrue(self.drop(self.dir / "box.stl"))
        self.assertEqual((page.mesh.path(), page.mesh_size.text()),
                         (str(self.dir / "box.stl"), "0.4 \u00d7 1 \u00d7 0.2 m, good past 100 GHz"))
        self.enter()
        self.solve()
        solved = page.result
        # A result comes with its entries. Other files are left to the main window.
        self.page = page = self.new_page()
        self.assertTrue(self.drop(solved))
        self.assertEqual((page.result, page.mesh.path()), (solved, str(self.dir / "box.stl")))
        self.assertEqual(page.axes["azimuths_deg"].samples(), tuple(np.arange(0.0, 360.0, 30.0)))
        (self.dir / "note.txt").write_text("no mesh")
        (self.dir / "other.grim").write_text("no result")
        self.assertFalse(self.drop(self.dir / "note.txt", self.dir / "other.grim"))
        self.assertFalse(page.error.isVisible())

    def test_a_material_is_dropped_on_a_block(self):
        page, listed, canvas = self.page, self.page.materials, self.page.canvas
        ram, foam, metal = str(self.dir / "ram.csv"), str(self.dir / "foam.csv"), "Metal (PEC)"
        for file in (ram, foam):
            Path(file).write_text("# from FREDDY\n\n" + RAM)
        (self.dir / "table.csv").write_text("azimuth,frequency,rcs\n0,10,1\n")
        self.blocks("box.exo", ("hull", [0, 1, 2, 3]), ("top", [5]), ("under", [4]))
        self.enter("box.exo")
        page.resize(1200, 900)
        self.app.processEvents()
        canvas.draw()

        def line(key):
            self.app.processEvents()                    # the list is laid out
            return listed.choice(key).mapTo(page, listed.choice(key).rect().center())

        def surface(group):
            """A place in the view where this group is seen."""
            at = on_screen(canvas.axes, canvas.model.group(group).master_geometry)[:3].mean(axis=0) / (
                canvas.device_pixel_ratio)
            return canvas.mapTo(page, QPoint(round(at[0]), round(canvas.height() - at[1])))

        def drag(place, *files):
            """Drag files there, from the edge of the tab: whether they can be dropped, and what is pointed out."""
            dropped = QMimeData()
            dropped.setUrls([QUrl.fromLocalFile(str(file)) for file in files])
            event = Qt.CopyAction | Qt.MoveAction, dropped, Qt.LeftButton, Qt.ShiftModifier
            entered, moved = (QDragEnterEvent(QPoint(1, 1), *event), QDragMoveEvent(place, *event))
            page.dragEnterEvent(entered)
            self.assertTrue(entered.isAccepted())
            page.dragMoveEvent(moved)
            pointed = listed.selected(), canvas._marked_group
            done = QDropEvent(QPointF(place), *event)
            page.dropEvent(done)
            self.look()
            self.assertEqual(done.isAccepted(), moved.isAccepted())
            if moved.isAccepted():
                self.assertEqual((moved.dropAction(), done.dropAction()), (Qt.CopyAction, Qt.CopyAction))
            return moved.isAccepted(), *pointed

        used = lambda: [name for _key, name in listed.lines().values()]
        listed.select("under")
        self.assertEqual(drag(line("hull"), ram), (True, ("hull",), "block/hull"))
        self.assertEqual(used(), ["ram.csv", metal, metal])
        self.assertEqual(drag(surface("block/top"), foam), (True, ("top",), "block/top"))
        self.assertEqual(used(), ["ram.csv", "foam.csv", metal])
        self.assertEqual((listed.selected(), canvas._marked_group), (("under",), "block/under"))    # as before
        # Beside the blocks, or with another one, it is refused, and does not go to the datasets.
        for place, *files in ((QPoint(1, 1), ram), (canvas.mapTo(page, QPoint(3, 3)), ram), (line("top"), ram, foam)):
            self.assertEqual(drag(place, *files), (False, ("under",), "block/under"))
        self.assertFalse(self.drop(self.dir / "table.csv"))         # that one is no material
        self.assertFalse(self.drop(ram, self.dir / "table.csv"))
        self.assertEqual(used(), ["ram.csv", "foam.csv", metal])
        # Dropped above the lines, it is for all of them.
        self.assertEqual(drag(line(None), foam), (True, ("hull", "top", "under"), None))
        self.assertEqual(used(), ["foam.csv"] * 3)
        # What is dragged away again leaves nothing behind.
        moved = QMimeData()
        moved.setUrls([QUrl.fromLocalFile(ram)])
        for place, kind in ((QPoint(1, 1), QDragEnterEvent), (line("top"), QDragMoveEvent)):
            event = kind(place, Qt.CopyAction, moved, Qt.LeftButton, Qt.NoModifier)
            (page.dragEnterEvent if kind is QDragEnterEvent else page.dragMoveEvent)(event)
        self.assertEqual(listed.selected(), ("top",))
        page.dragLeaveEvent(QDragLeaveEvent())
        self.assertEqual((listed.selected(), used()), (("under",), ["foam.csv"] * 3))
        # The entries are locked while Solve reads the mesh.
        page._waiting = ()
        self.assertEqual(drag(line("top"), ram)[0], False)
        page._waiting = None
        # A body without blocks takes it anywhere on its surface, and one with a coated part on that part.
        self.enter()
        canvas.draw()
        self.assertEqual(drag(surface(f"block/{page._block_names()[0]}"), ram)[0], True)
        self.assertEqual(page.settings()["coating"], ram)
        write_stl(self.dir / "part.stl", box()[:2])
        page.set_area(str(self.dir / "part.stl"))
        self.look()
        self.app.processEvents()                        # the list is laid out
        canvas.draw()
        self.assertEqual(drag(line("rest"), foam)[0], False)
        self.assertEqual(drag(line(""), foam)[0], True)
        self.assertEqual(used(), ["foam.csv", metal])
        seen = {page._keys_at(canvas.mapTo(page, QPoint(x, y)))
                for x in range(0, canvas.width(), 9) for y in range(0, canvas.height(), 9)}
        self.assertLessEqual(seen, {(), ("",)})

    def test_one_line_sets_all_blocks(self):
        page, listed = self.page, self.page.materials
        ram, foam, metal = str(self.dir / "ram.csv"), str(self.dir / "foam.csv"), "Metal (PEC)"
        for file in (ram, foam):
            Path(file).write_text(RAM)
        self.enter()
        self.assertEqual(listed._of_all, ())                # a body without blocks has one line already
        self.blocks("box.exo", ("hull", [0, 1, 2, 3]), ("top", [5]), ("under", [4]))
        self.enter("box.exo")
        used = lambda: (listed.choice(None).currentText(), [name for _key, name in listed.lines().values()])
        self.assertEqual(used(), (metal, [metal] * 3))
        told = mock.Mock()
        listed.changed.connect(told)
        self.coat(ram, None)
        self.assertEqual((used(), told.call_count), (("ram.csv", ["ram.csv"] * 3), 1))
        self.assertEqual(page.output.edit.text(), "box_po_ram")
        self.assertEqual(page.settings()["block_coatings"], dict.fromkeys(("hull", "top", "under"), ram))
        self.coat(foam, "top")
        self.assertEqual((listed.choice(None).currentIndex(), listed.choice(None).placeholderText()), (-1, "Mixed"))
        self.coat("", None)                                 # canceled
        self.assertEqual(used(), ("", ["ram.csv", "foam.csv", "ram.csv"]))
        self.material(None, metal)
        self.assertEqual(used(), (metal, [metal] * 3))

    def test_a_material_is_looked_for_beside_the_mesh(self):
        asked = []
        library = self.dir / "library"
        library.mkdir()
        ram, foam = str(library / "ram.csv"), str(library / "foam.csv")
        for file in (ram, foam):
            Path(file).write_text(RAM)

        def ask(key, answer=""):
            choice = self.page.materials.choice(key)
            choice.setCurrentIndex(choice.count() - 1)
            with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(answer, "")) as window:
                choice.activated.emit(choice.currentIndex())
            asked.append(window.call_args.args[1:3])
            return asked[-1]

        self.assertEqual(ask(""), ("Choose the material of Whole body", ""))
        self.blocks("box.exo", ("hull", [0, 1, 2, 3]), ("ends", [4, 5]))
        self.enter("box.exo")
        self.assertEqual(ask("hull", ram), ("Choose the material of hull", str(self.dir)))
        # Then beside the last material, or at the file that the line has.
        self.assertEqual(ask("ends"), ("Choose the material of ends", str(library)))
        self.assertEqual(ask("hull"), ("Choose the material of hull", ram))
        self.assertEqual(ask(None, foam), ("Choose the material of all blocks", str(library)))
        self.assertEqual(ask("hull"), ("Choose the material of hull", foam))
        # A folder that is gone counts for nothing.
        shutil.rmtree(library)
        self.assertEqual(ask("ends"), ("Choose the material of ends", str(self.dir)))

    def test_a_file_counts_once_however_it_is_written(self):
        """On Windows Qt writes C:/folder/file, and the rest of GRIM C:\\folder\\file."""
        page, ram = self.page, self.dir / "ram.csv"
        ram.write_text(RAM)
        by_qt = lambda name: f"{self.dir.as_posix()}/./{name}"
        self.enter()
        self.coat(by_qt("ram.csv"))
        self.solve()
        self.assertEqual(page.materials.materials(), {"": str(ram)})
        self.choose(page.mesh, by_qt("box.stl"))
        self.assertEqual((page.mesh.path(), page.mesh.choice.count()), (str(self.dir / "box.stl"), 1))
        page.open_result(by_qt("box_po_ram.grim"))
        self.assertEqual(self.states(), [("box_po_ram", "Done")])
        page.set_area(by_qt("box.stl"))
        self.assertEqual(page.area, str(self.dir / "box.stl"))
        page.set_area("")
        self.assertEqual(page.area, "")

    def test_a_plain_mesh_has_none_of_the_coatings_before(self):
        kept, ram = QSettings(str(self.dir / "kept.ini"), QSettings.IniFormat), self.dir / "ram.csv"
        ram.write_text(RAM)
        write_exodus(self.dir / "split.exo", (CORNERS - 0.5) * [0.4, 1.0, 0.2],
                     [(1, "SHELL4", QUADS[:4]), (2, "SHELL4", np.array([QUADS[4], [4, 5, 6, 7]]))], ["hull", "nose"])
        self.page = page = SolverWorkspace(settings=kept)
        page.show()
        self.addCleanup(page.deleteLater)
        self.enter("split.exo")
        self.coat(ram, "nose")
        self.solve()
        self.enter()
        self.refused("The mesh has other blocks than before")       # that is said once
        self.solve()
        page.runs.use_button.click()
        self.look()
        self.assertFalse(page.area_hint.isVisible())
        page.runs.select(page.runs.runs[0])
        page.runs.use_button.click()
        self.look()
        self.assertEqual(page.materials.materials(), {"hull": None, "nose": str(ram)})
        self.assertFalse(page.area_hint.isVisible())
        page.runs.select(page.runs.runs[1])
        page.runs.use_button.click()
        self.look()
        page.close()
        self.page = page = SolverWorkspace(settings=kept)
        page.show()
        self.addCleanup(page.deleteLater)
        self.look()
        self.assertEqual((page.mesh.path(), page.area_hint.isVisible()), (str(self.dir / "box.stl"), False))
        self.solve()

    def test_a_file_is_replaced_only_after_a_question(self):
        page, answer = self.page, self.answer
        self.enter()
        self.solve()
        before = Path(self.page.result).stat().st_mtime_ns
        page.output.set_path(str(self.dir / "box_po.grim"))
        with answer(QMessageBox.StandardButton.No) as asked:
            self.page.solve_button.click()
        self.assertEqual((asked.call_count, self.page.job_is_running()), (1, False))
        with answer(QMessageBox.StandardButton.Yes):
            self.solve()
        self.assertNotEqual(Path(self.page.result).stat().st_mtime_ns, before)

    def test_what_another_program_saves_meanwhile_is_kept(self):
        """The name is free, or its file may be replaced, only as it was when Solve was pressed."""
        page, taken, solve = self.page, self.dir / "box_po.grim", mesh_estimate.estimate_body_from_mesh
        self.enter()

        def beside(*mesh, **settings):
            taken.write_text("precious")        # saved there while the run goes on
            return solve(*mesh, **settings)

        # The same file, however its name is typed.
        (self.dir / "other").mkdir()
        for name in "box_po", f"../{self.dir.name}/box_po", "other/../box_po":
            taken.unlink(missing_ok=True)
            page.output.edit.setText(name)
            with self.subTest(name), mock.patch.object(mesh_estimate, "estimate_body_from_mesh", beside):
                self.assertEqual(page.output.path(), str(taken))
                page.solve_button.click()
                self.until(lambda: not page.job_is_running())
                self.assertEqual(taken.read_text(), "precious")
                self.assertRegex(page.result, r"box_po_\d\.grim$")
                self.assertTrue(page.error.isVisible())
                self.assertEqual(page.error.text(), "box_po.grim was saved by another program meanwhile, and is "
                                                    f"kept. The result was saved as {page.result}.")
                self.assertFalse(Path(page.output.path()).exists())
        # A yes counts for the file that was asked about, not for one that came in its place.
        page.output.set_path(str(taken))
        yes, slow = QMessageBox.StandardButton.Yes, mock.patch.object(page, "_reading", return_value=True)
        with self.answer(yes) as asked, mock.patch.object(page, "_start") as start:
            with slow:
                page.solve_button.click()
                self.assertEqual((asked.call_count, page.solve_button.text()), (1, "Cancel"))
                page.solve_button.click()       # canceled
            taken.write_text("precious too")
            with slow:
                page.solve_button.click()
            self.assertEqual(asked.call_count, 2)
            taken.write_text("and this as well")
            self.until(lambda: not page.job_is_running() or asked.call_count > 2 or start.called)
        self.assertEqual(asked.call_count, 3)

    def test_the_news_of_several_runs_are_told_together(self):
        """Where a result went stays on the screen while other files change and other runs fail."""
        page, taken, solve = self.page, self.dir / "box_po.grim", mesh_estimate.estimate_body_from_mesh
        self.enter()
        self.solve()
        page.output.set_path(str(taken))
        enter_samples(page.axes["frequencies_ghz"], "4")

        def beside(*mesh, **settings):
            solve(*mesh, **{**settings, "frequencies_ghz": [6.0], "output_grim": str(taken), "may_write": None})
            return solve(*mesh, **settings)

        with mock.patch.object(mesh_estimate, "estimate_body_from_mesh", beside), self.answer(
                QMessageBox.StandardButton.Yes):
            page.solve_button.click()
            self.until(lambda: not page.job_is_running())
        news = ["box_po.grim was saved by another program meanwhile, and is kept. The result was saved as "
                f"{self.dir / 'box_po_2.grim'}.",
                "box_po.grim has changed. The list and the plot show what the file holds now."]
        self.assertEqual((page.error.isVisible(), page.error.text().split("\n")), (True, news))
        page._end(page.runs.runs[0], "No room on the disk.")
        self.assertEqual(page.error.text().split("\n"), [*news, "box_po: No room on the disk."])
        # The last three are enough, and what is entered next makes them go.
        page._end(page.runs.runs[1], "No room on the disk.")
        self.assertEqual(page.error.text().split("\n")[0], news[1])
        page.output.edit.setText("next")
        self.assertFalse(page.error.isVisible())
        page._end(page.runs.runs[0], "No room on the disk.")
        self.assertEqual(page.error.text(), "box_po: No room on the disk.")

    def test_a_result_that_is_saved_anew_is_shown_as_it_is(self):
        page, plot, sent = self.page, self.page.plot, []
        page.show_in_plotting.connect(sent.append)
        page.use_in_assembly.connect(sent.append)
        self.enter()
        self.solve()
        path, shown = Path(page.result), lambda: curves(plot)[1][:, 0]
        before = shown()
        # Solved by another window of GRIM, with another mesh, under the same name.
        write_stl(self.dir / "long.stl", box() * [1.0, 2.0, 1.0])
        solve = lambda name: mesh_estimate.estimate_body_from_mesh(
            str(self.dir / name), units="meters", frequencies_ghz=[3.0], azimuths_deg=np.arange(0.0, 360.0, 30.0),
            elevations_deg=[0.0], output_grim=str(path))
        for look in (lambda: page._show_in_plotting(), lambda: page._use_in_assembly(),
                     lambda: self.app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))):
            for name in ("long.stl", "box.stl"):
                solve(name)
                look()                          # hands over nothing that was not seen
                self.assertEqual((sent, page.error.isVisible()), ([], True))
                self.assertEqual(page.error.text(), "box_po.grim has changed. The list and the plot show what "
                                                    "the file holds now.")
                np.testing.assert_allclose(shown(), 10.0 * np.log10(load(path)["rcs_power"][:, 0, 0, 0]), atol=1e-3)
                self.assertEqual(np.allclose(shown(), before, atol=0.1), name == "box.stl")
                self.assertIn(name, page.runs.table.item(0, 0).toolTip())
        solve("long.stl")
        look()
        page.plotting_button.click()            # now it is what the plot shows
        page.assembly_button.click()
        self.assertEqual(sent[0]["files"], [str(path)])
        self.assertEqual((sent[1]["mesh"], page.error.isVisible()), (str(self.dir / "long.stl"), False))
        page.runs.use_button.click()
        self.assertEqual(page.mesh.path(), str(self.dir / "long.stl"))
        # One that cannot be read anymore keeps its curve, and is not handed over either.
        levels = shown()
        for change, said in ((lambda: path.write_text("no result"), "box_po.grim has changed. "),
                             (path.unlink, "box_po.grim is not there anymore.")):
            change()
            page.error.hide()
            for button in (page.plotting_button, page.assembly_button):
                button.click()
                self.assertIn(said, page.error.text())
            np.testing.assert_array_equal(shown(), levels)
        self.assertEqual(len(sent), 2)

    def test_solve_waits_for_a_mesh_that_is_still_read(self):
        page = self.page
        self.enter()
        # A new export under the same name: nothing of the old one counts.
        write_stl(self.dir / "box.stl", 2.0 * box())
        os.utime(self.dir / "box.stl", ns=(1, 1))
        page.solve_button.click()
        self.until(lambda: not page.job_is_running())
        self.assertFalse(page.error.isVisible())
        self.assertEqual(page.mesh_size.text(), "0.8 \u00d7 2 \u00d7 0.4 m, good past 100 GHz")
        self.assertTrue(Path(page.result).exists())
        # The wait is a part of the run: its entries stay, and it can be canceled.
        page.output.set_path(str(self.dir / "later.grim"))
        go, read, started = threading.Event(), po.MeshSurvey._read, []

        def slowly(survey, mesh):
            go.wait(10.0)
            read(survey, mesh)

        def start(run):
            started.append(run.settings)
            page._drop(run)

        page.runs.remove_button.click()
        self.assertEqual(self.states(), [])
        with mock.patch.object(po.MeshSurvey, "_read", slowly), mock.patch.object(page, "_start", start):
            for stamp in (2, 3):
                os.utime(self.dir / "box.stl", (stamp, stamp))     # seconds: Windows counts in 100 ns
                page.solve_button.click()
                self.assertTrue(page.job_is_running() and not page.axes["frequencies_ghz"].isEnabled())
                self.assertEqual((page.solve_button.text(), started, self.states()), ("Cancel", [], []))
                self.assertEqual(page._droppable(mock.Mock()), [])
                if stamp == 2:
                    page.solve_button.click()
                    self.assertFalse(page.job_is_running())
                    self.assertTrue(page.axes["frequencies_ghz"].isEnabled())
                    self.assertEqual(page.solve_button.text(), "Solve")
                go.set()
                self.until(lambda: not page.job_is_running())
                self.look()
                self.assertEqual(len(started), stamp - 2)
                go.clear()

    def test_a_file_that_is_saved_anew_while_the_mesh_is_read_is_not_solved(self):
        """The mesh and the coatings count as they were when Solve was pressed."""
        page, ram = self.page, self.dir / "ram.csv"
        ram.write_text(RAM)
        self.enter()
        self.coat(ram)
        reading = [True]
        with mock.patch.object(page, "_reading", side_effect=lambda: reading[0]):
            page.solve_button.click()
            self.assertEqual(page.solve_button.text(), "Cancel")
            ram.write_text(RAM.replace("140,160", "10,16"))
            reading[0] = False
            page._look_at_files()
            self.until(lambda: not page.job_is_running())
        self.assertEqual(self.states(), [("box_po_ram", "Failed")])
        self.assertIn("ram.csv has changed since", page.error.text())
        self.assertFalse((self.dir / "box_po_ram.grim").exists())

    def test_a_finished_run_is_never_lost(self):
        page = self.page
        self.enter()
        page.output.set_path(str(self.dir / "gone" / "box.grim"))
        self.refused("The folder")
        if os.name == "posix":
            page.output.set_path(str(self.dir / ("long" * 80 + ".grim")))
            self.refused("No file can have this name (File name too long). Enter another.")
        page.output.set_path(str(self.dir / "taken.grim"))
        replace = os.replace

        def held(source, target):
            """Another program holds the file."""
            if Path(target) == self.dir / "taken.grim":
                raise PermissionError(13, "in use")
            replace(source, target)

        with mock.patch.object(os, "replace", held):
            page.solve_button.click()
            self.until(lambda: not page.job_is_running())
        self.assertEqual(page.error.text(), "taken.grim could not be replaced (in use). The result was "
                                            f"saved as {self.dir / 'taken_2.grim'}.")
        self.assertEqual(page.result, str(self.dir / "taken_2.grim"))

    def test_tells_the_time(self):
        page = self.page
        self.assertEqual(page.run_time.text(), "")
        self.enter(frequencies="1, 20", azimuths="0:360:1")
        self.assertEqual(page._survey.problem, "")
        self.assertRegex(page.run_time.text(), r"Takes .* for 360 looks\.")
        enter_samples(page.axes["azimuths_deg"], "nose")
        self.assertEqual(page.run_time.text(), "")
        enter_samples(page.axes["azimuths_deg"], "0")
        self.assertRegex(page.run_time.text(), r"Takes .* for 1 look\.")
        # Looking at the entries must not slow down the looks whose time is told.
        with mock.patch("GRIM_Backend.integrations.ghost.discover_ghost_backend") as loaded:
            for _ in range(3):
                page._advise()
        loaded.assert_not_called()
        # A file that is no mesh says so at once, and so does one that is only lines.
        (self.dir / "text.stl").write_text("no mesh")
        write_stl(self.dir / "line.stl", box() * [1.0, 0.0, 0.0])
        for name, said in (("text.stl", ""), ("line.stl", "line.stl: no triangle of this mesh has an area.")):
            self.choose(page.mesh, self.dir / name)
            self.assertIn("The mesh cannot be used. " + said, page.mesh_hint.text())
            self.assertEqual(page.run_time.text(), "")
            self.refused(name)

    def test_enters_a_list_or_a_range(self):
        """As on the GHOST tab: the stop is always a sample, and a full turn has no look twice."""
        page = self.page
        entry, turn = page.axes["elevations_deg"], page.axes["azimuths_deg"]
        self.assertEqual([each.mode.currentText() for each in page.axes.values()],
                         ["Range", "Range", "List"])
        self.assertTrue(entry.list.isVisible())
        self.assertFalse(any(field.isVisible() for field in entry.fields.values()))
        entry.mode.setCurrentIndex(1)
        self.assertFalse(entry.list.isVisible())
        self.assertTrue(all(field.isVisible() for field in entry.fields.values()))
        for text, wanted in (("1:2:0.5", (1.0, 1.5, 2.0)), ("1:2:0.4", (1.0, 1.4, 1.8, 2.0)),
                             ("10:-10:5", (-10.0, -5.0, 0.0, 5.0, 10.0)), ("4:4:1", (4.0,)),
                             ("0:0.3:0.1", (0.0, 0.1, 0.2, 0.3)), ("8, 2 4,2", (2.0, 4.0, 8.0)),
                             ("0:0.7:0.1", (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7))):
            with self.subTest(text):
                enter_samples(entry, text)
                self.assertEqual(entry.samples(), wanted)
        for text, wanted in (("0:360:90", (0.0, 90.0, 180.0, 270.0)), ("0:359:90", (0.0, 90.0, 180.0, 270.0, 359.0)),
                             ("-180:180:120", (-180.0, -60.0, 60.0)), ("0, 180, 360", (0.0, 180.0, 360.0))):
            with self.subTest(text):
                enter_samples(turn, text)
                self.assertEqual(turn.samples(), wanted)
        for start, stop, step, wanted in (("1", "", "1", "Enter the start, stop and step of the elevations"),
                                          ("1", "2", "0", "Elevations: .*step above 0"),
                                          ("1", "x", "1", '"x" is not a number'),
                                          ("0", "inf", "1", "must be finite"),
                                          ("0", "1e9", "1", "Use a larger step")):
            with self.subTest(wanted), self.assertRaisesRegex(ValueError, wanted):
                for field, text in zip(entry.fields.values(), (start, stop, step)):
                    field.setText(text)
                entry.mode.setCurrentIndex(1)
                entry.samples()
        entry.mode.setCurrentIndex(0)
        entry.list.setText("0:10:1")
        with self.assertRaisesRegex(ValueError, "Choose Range"):
            entry.samples()
        # Samples of an earlier result come back as they were, as a range where they are one.
        for text, shown in (("0:360:1", "Range"), ("0:360:0.3", "Range"), ("-45:45:0.7", "Range"),
                            ("0:10:2.5", "Range"), ("1, 2, 4, 8", "List"), ("3", "List")):
            with self.subTest(text):
                enter_samples(turn, text)
                samples = turn.samples()
                enter_samples(turn, "7")
                turn.show_samples(samples)
                self.assertEqual((turn.samples(), turn.mode.currentText()), (samples, shown))
        # So do fine ones in a small sector, and a long list whose steps are not even.
        turn.show_samples(fine := (40.0, 40.001, 40.002, 40.003))
        self.assertEqual((turn.samples(), turn.mode.currentText()), (fine, "Range"))
        turn.show_samples(many := tuple(k / 16.0 + 0.001 * (k % 2) for k in range(5000)))
        self.assertEqual((turn.samples(), turn.mode.currentText()), (many, "List"))

    def test_looks_next_to_each_other_can_be_told_apart(self):
        page, plot = self.page, self.page.plot
        self.enter(azimuths="90, 270.1002", elevations="0, 1")
        self.solve()
        plot.along.setCurrentIndex(plot.along.findText("Elevation"))
        choice = plot.at["azimuths"][1]
        choice.setCurrentIndex(1)
        self.assertEqual(choice.currentText(), "270.1\u00b0")
        # The choice stays when another run gives it more digits.
        enter_samples(page.axes["azimuths_deg"], "90, 270.1, 270.1002")
        self.solve()
        self.assertEqual(choice.currentText(), "270.1002\u00b0")
        self.assertEqual([choice.itemText(row) for row in (0, 1, 2)], ["90\u00b0", "270.1\u00b0", "270.1002\u00b0"])
        stored = 10.0 * np.log10(load(page.result)["rcs_power"][:, :, 0, 0])
        for row in (0, 1, 2):
            choice.setCurrentIndex(row)
            np.testing.assert_allclose(curves(plot)[1][:, 0], stored[row], atol=1e-3)

    def test_the_rays_take_the_very_look_of_the_plot(self):
        row = self.page.bounce_row
        for look, wanted in (((450.0, 0.0), 90.0), ((-400.0, 0.0), -40.0), ((350.0, 75.04), 350.0),
                             ((12.123456, -7.5), 12.123456)):
            with self.subTest(look):
                row.set_look(look)
                self.assertEqual(row.look(), (wanted, look[1]))

    def test_a_mesh_with_holes_offers_to_flip_it(self):
        page = self.page
        self.choose(page.mesh, self.dir / "box.stl")
        self.assertFalse(page.flip_normals.isVisible())
        write_stl(self.dir / "open.stl", box()[2:, ::-1])
        self.enter("open.stl")
        self.assertTrue(page.flip_normals.isVisible())
        self.assertIn("The mesh has holes.", page.mesh_hint.text())
        # The view shows which way the normals point, and what the flip does.
        skin, faces = page.canvas._skin, lambda: skin._together[2][:, 0].mean() > skin._together[2][:, 2].mean()
        self.assertFalse(page.show_normals.isChecked())
        page.show_normals.click()
        page.canvas.draw()
        self.assertFalse(faces())               # the side that the triangles are drawn from has the normals: blue
        page.flip_normals.click()
        page.canvas.draw()
        self.assertTrue(page.flip_normals.isChecked() and page.show_normals.isChecked() and faces())
        page.show_normals.click()
        self.assertIsNone(page.canvas._normals)
        self.solve()
        self.assertTrue(page._body_of(page.runs.current())["flip_normals"])
        again = self.new_page()
        again.open_result(page.result)
        self.assertTrue(again.flip_normals.isChecked())

    def test_solves_a_coated_body(self):
        page, coating = self.page, self.dir / "ram.csv"
        self.enter(frequencies="3, 5")
        self.assertEqual(page.materials.lines(), {"": ("Whole body", "Metal (PEC)")})
        self.assertEqual(page.settings()["coating"], "")
        coating.write_text(RAM)
        self.assertEqual(self.coat(coating), "ram.csv")
        coating.unlink()
        for text, wanted in ((None, "The coating file ram.csv was not found"),
                             ("frequency_hz,eps_real\n3e9,4\n", "resistance_ohm"),
                             ("\n".join(RAM.splitlines()[:2]), "covers 2 GHz. The run needs 3 to 5 GHz"),
                             (RAM, "covers 2 to 4 GHz. The run needs 3 to 5 GHz")):
            if text:
                coating.write_text(text)
            self.refused(wanted)
        enter_samples(page.axes["frequencies_ghz"], "3")
        self.solve()
        self.assertIn("box.stl, metal coated as in ram.csv, all bounces", page.runs.current().about())
        self.assertEqual(self.material("", "Metal (PEC)"), "Metal (PEC)")
        self.assertEqual(page.settings()["coating"], "")

    def test_solves_a_body_coated_in_part(self):
        page, coating, area = self.page, self.dir / "ram.csv", self.dir / "nose.stl"
        coating.write_text(RAM)
        body = box()
        nose = body[np.isclose(body[:, :, 1].min(axis=1), 0.5)]
        write_stl(area, nose + [0.0, 0.1, 0.0])
        self.enter()
        self.assertEqual(page.settings()["coated_area"], "")

        def choose_part(path):
            with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
                page.part_button.click()
            self.look()

        # The part is a line of its own, and the rest of the body stays metal.
        self.assertEqual(page.part_button.text(), "Coat only a part\u2026")
        self.assertFalse(page.whole_button.isVisible() or page.area_hint.isVisible())
        choose_part("")                         # canceled
        self.assertEqual(page.area, "")
        choose_part(area)
        self.assertEqual(page.materials.lines(), {"": ("nose", "Metal (PEC)"),
                                                  "rest": ("Rest of the body", "Metal (PEC)")})
        self.assertFalse(page.materials.choice("rest").isEnabled())
        self.coat(coating)
        self.assertEqual(page.materials.materials(), {"": str(coating), "rest": None})
        self.refused("does not lie on the skin of the body")
        choose_part(self.dir / "gone.stl")
        self.assertEqual(page.area_hint.text(), "The mesh gone.stl was not found.")
        # Warnings and errors can be read on every theme, also when it changes while they are shown.
        page._tell_error("Something is wrong.")
        for name in ("Windows Classic", "Dark", "Neutral Dark", "Colorful", "Windows Classic"):
            palette = APPLICATION_PALETTES[name]
            page.apply_application_palette(palette)
            for label, least in ((page.mesh_hint, 4.5), (page.area_hint, 4.5), (page.error, 3.7)):
                color = label.styleSheet().removeprefix("color: ").rstrip(";")
                self.assertEqual(_readable(color, palette["panel_bg"], least), color)
        page.apply_application_palette(APPLICATION_PALETTES["Dark"])
        self.refused("The mesh gone.stl of the coated part was not found")
        # A new export under the same name counts at once, and is looked at when it is chosen.
        write_stl(area, nose)
        os.utime(area, ns=(1, 1))
        choose_part(area)
        self.assertEqual(page.settings()["coated_area"], str(area))
        self.assertEqual(page.area_hint.text(), "nose covers 5.88% of the skin, 0.08 m\u00b2.")
        # Back from the CAD program, the tab sees what was exported there meanwhile.
        write_stl(area, np.concatenate([nose, nose[:, ::-1] * [1.0, -1.0, 1.0]]))
        QApplication.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
        self.look()
        self.assertEqual(page.area_hint.text(), "nose covers 11.8% of the skin, 0.16 m\u00b2.")
        write_stl(area, nose)
        os.utime(area, ns=(1, 1))
        QApplication.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
        self.look()
        model, colors = page.canvas.model, page.materials.colors()
        self.assertEqual({name: model.group(name).style["color"] for name in model.group_ids if name != "body"},
                         {"bare metal": colors["rest"], "coated area": colors[""]})
        self.assertNotEqual(colors["rest"], colors[""])
        # Its name outlines it.
        page.materials._names[""].click()
        self.assertEqual(page.canvas._marked_group, "coated area")
        page.materials._names[""].click()
        self.assertIsNone(page.canvas._marked_group)
        # As metal it does not count, and the whole body can be coated again.
        self.material("", "Metal (PEC)")
        self.assertEqual(page.settings()["coated_area"], "")
        self.coat(coating)
        page.whole_button.click()
        self.look()
        self.assertEqual(page.materials.lines(), {"": ("Whole body", "ram.csv")})
        self.assertEqual((page.settings()["coated_area"], page.settings()["coating"]), ("", str(coating)))
        self.assertNotIn("coated area", page.canvas.model.group_ids)
        choose_part(area)
        self.solve()
        self.assertIn("bare metal, coated as in ram.csv on the area of nose.stl (5.88% of the skin)",
                      page.runs.current().about())
        again = self.new_page()
        again.open_result(page.result)
        self.assertEqual((again.materials.files[""], again.area), (str(coating), str(area)))

    def test_looks_for_one_coated_area_at_a_time(self):
        """Large meshes take a while, and each entry asks for another look."""
        page, asked, go = self.page, [], threading.Event()
        self.enter()

        def coated_share(_mesh, _area, units, cancel_check):
            asked.append(units)
            go.wait(10.0)
            if cancel_check():
                raise InterruptedError
            return 0.5, 1.0, [], box((1.0, 1.0, 1.0)), np.arange(12) % 2

        with mock.patch.object(mesh_estimate, "coated_share", coated_share):
            page.set_area(str(self.dir / "box.stl"))
            for units in ("meters", "inches", "feet", "millimeters"):
                page.units.setCurrentIndex(page.units.findData(units))
                page._look_at_files()
                self.until(lambda: asked)
            go.set()
            self.look()
        self.assertEqual(asked, ["meters", "millimeters"])
        self.assertIn("box covers 50% of the skin", page.area_hint.text())

    def test_solves_a_body_with_a_material_for_each_block(self):
        page, mesh, listed = self.page, self.dir / "box.exo", self.page.materials
        nodes = (CORNERS - 0.5) * [0.4, 1.0, 0.2]       # as box.stl
        write_exodus(mesh, nodes, [(1, "SHELL4", QUADS[[0, 2, 4]]), (2, "SHELL4", QUADS[[1, 3]]),
                                   (3, "TRISHELL3", TOP)], ["skin", "ends", "roof"])
        ram, foam = self.dir / "ram.csv", self.dir / "foam.csv"
        ram.write_text(RAM)
        foam.write_text("frequency_hz,resistance_ohm,reactance_ohm\n2e9,60,-200\n2.5e9,60,-200\n")
        self.enter()
        self.assertEqual(list(listed.lines()), [""])
        # A mesh with blocks has a line for each, in place of the one for the whole body.
        self.enter("box.exo")
        metal, browse = "Metal (PEC)", "Material file\u2026"
        self.assertEqual(listed.lines(), {name: (name, metal) for name in ("skin", "ends", "roof")})
        self.assertEqual([label.text() for label in listed._names.values()], ["skin:", "ends:", "roof:"])
        self.assertEqual(listed._names["ends"].toolTip(), "ends: 11.8% of the skin")
        self.assertFalse(page.part_button.isVisible())
        offered = lambda key: [listed.choice(key).itemText(k) for k in range(listed.choice(key).count())]
        self.assertEqual(offered("skin"), [metal, browse])
        self.assertEqual(self.coat(foam, "ends"), "foam.csv")
        self.assertEqual(self.coat("", "ends"), "foam.csv")     # canceled
        self.assertEqual(self.coat(ram, "roof"), "ram.csv")
        self.assertEqual(offered("skin"), [metal, "foam.csv", "ram.csv", browse])
        # Each material has its color, in the list and in the view.
        model = page.canvas.model
        shown = {name: model.group(name).style["color"] for name in model.group_ids if name != "body"}
        self.assertEqual(shown, {f"block/{name}": color for name, color in listed.colors().items()})
        self.assertEqual(len(set(shown.values())), 3)
        listed._names["ends"].click()
        self.assertEqual(page.canvas._marked_group, "block/ends")
        # A click on a block in the view points out its line.
        roof = on_screen(page.canvas.axes, page.canvas.model.group("block/roof").master_geometry)
        page.canvas.clicked.emit(*roof[:3].mean(axis=0)[:2], False)
        self.assertEqual(page.canvas._marked_group, "block/roof")
        self.assertEqual([name for name in listed.lines() if listed.is_selected(name)], ["roof"])
        self.refused("Block ends: The coating file covers 2 to 2.5 GHz.")
        self.assertEqual(self.material("ends", "ram.csv"), "ram.csv")
        self.assertFalse(page.error.isVisible())
        self.assertEqual(self.material("roof", metal), metal)
        self.assertEqual(page.settings()["block_coatings"], {"skin": None, "ends": str(ram), "roof": None})
        self.solve()
        self.assertIn("bare metal, coated as in ram.csv on ends (11.8% of the skin)", page.runs.current().about())
        self.page = again = self.new_page()
        again.open_result(page.result)
        self.look()
        self.assertEqual(again.materials.materials(), {"skin": None, "ends": str(ram), "roof": None})
        # A lost file is named.
        ram.unlink()
        self.refused("ram.csv of block ends was not found")
        # A mesh that turns out to have other blocks asks for a look at the materials first.
        self.enter()
        write_exodus(self.dir / "new.exo", nodes, [(1, "SHELL4", QUADS[[0, 1]]), (2, "SHELL4", QUADS[2:5]),
                                                   (3, "TRISHELL3", TOP)], ["a", "b", "c"])
        again.mesh.set_path(str(self.dir / "new.exo"))
        with self.answer(QMessageBox.StandardButton.Yes):
            again.solve_button.click()
        self.until(lambda: not again.job_is_running())
        self.assertIn("The mesh has other blocks than before. Check the materials", again.error.text())

    def blocks(self, name, *blocks):
        """A box as an Exodus mesh, with these blocks: a name and which of the six sides."""
        cells = [*QUADS, [4, 5, 6, 7]]
        write_exodus(self.dir / name, (CORNERS - 0.5) * [0.4, 1.0, 0.2], [
            (number, "SHELL4", np.array([cells[k] for k in sides]))
            for number, (_name, sides) in enumerate(blocks, 1)], [name for name, _sides in blocks])

    def test_tells_the_runs_apart(self):
        page, runs = self.page, self.page.runs
        ram, foam = self.dir / "ram.csv", self.dir / "foam.csv"
        for file in (ram, foam):
            file.write_text(RAM)
        self.blocks("box.exo", ("hull", [0, 1]), ("nose", [2, 3]), ("fin", [4]), ("tail: 5/8", [5]))
        row = lambda run: [runs.table.item(runs.runs.index(run), column).text() for column in (1, 2, 3)]
        self.enter("box.exo", "2, 2.5, 3", "0:360:30", "0, 10, 30")
        looks, wanted, solve = "2 to 3 GHz, el 0 to 30\u00b0", [], mesh_estimate.estimate_body_from_mesh
        gate = threading.Event()

        def held(**settings):
            gate.wait(20.0)
            return solve(**settings)

        with mock.patch.object(mesh_estimate, "estimate_body_from_mesh", held):
            for coats, name, material in (
                    ({}, "box_po", "Metal"),
                    ({"nose": ram}, "box_po_nose_ram", "nose: ram"),
                    ({"fin": ram}, "box_po_nose_fin_ram", "nose, fin: ram"),
                    ({"hull": ram}, "box_po_3_blocks_ram", "hull, nose, fin: ram"),
                    ({"tail: 5/8": ram}, "box_po_ram", "ram"),
                    ({"tail: 5/8": foam, "fin": "", "hull": ""}, "box_po_nose_ram_tail_ 5_8_foam",
                     "nose: ram; tail: 5/8: foam")):
                for block, file in coats.items():
                    self.coat(file, block) if file else self.material(block, "Metal (PEC)")
                self.assertEqual(page.output.edit.text(), name)
                page.solve_button.click()
                wanted.append([name, material, looks])
            # Part of a turn is told, and that the bounces are fewer than there are.
            enter_samples(page.axes["azimuths_deg"], "-30:60:30")
            enter_samples(page.axes["elevations_deg"], "5")
            enter_samples(page.axes["frequencies_ghz"], "3")
            page.advanced.set_bounces(1)
            page.solve_button.click()
            wanted.append([wanted[-1][0] + "_2", wanted[-1][1], "3 GHz, el 5\u00b0, az -30 to 60\u00b0, 1 bounce"])
            self.assertEqual([row(run) for run in runs.runs], wanted)       # before any of them is solved
            self.assertEqual({run.state for run in runs.runs}, {"Running", "Waiting"})
            for text in ("box.exo, nose: ram; tail: 5/8: foam",
                         "Frequency 3 GHz (1), azimuth -30 to 60\u00b0 (4), elevation 5\u00b0 (1)"):
                self.assertIn(text, runs.table.item(6, 1).toolTip())
            gate.set()
            self.until(lambda: not page.job_is_running())
        self.assertEqual({run.state for run in runs.runs}, {"Done"})
        self.assertEqual([row(run) for run in runs.runs], wanted)
        self.assertIn("Frequency 2 to 3 GHz (3), azimuth 0 to 330\u00b0 (12)", runs.table.item(1, 1).toolTip())
        # The files say the same. With the settings of one, the name goes on from its own.
        files, self.page = [run.path for run in runs.runs], self.new_page()
        for file in files:
            self.page.open_result(file)
        runs = self.page.runs
        self.assertEqual([row(run) for run in runs.runs], wanted)
        for number, name in ((1, "box_po_nose_ram_2"), (4, "box_po_ram_2"), (6, wanted[5][0] + "_3")):
            runs.select(runs.runs[number])
            runs.use_button.click()
            self.look()
            self.assertEqual(self.page.output.edit.text(), name)
        self.material("nose", "Metal (PEC)")
        self.assertEqual(self.page.output.edit.text(), "box_po_tail_ 5_8_foam")

    def test_two_coatings_of_one_name_stay_apart(self):
        page, files = self.page, [self.dir / folder / "ram.csv" for folder in ("first", "second")]
        for number, file in enumerate(files):
            file.parent.mkdir()
            file.write_text(RAM + f"9e9,{100 + number},0\n")
        self.blocks("box.exo", ("hull", [0, 1]), ("nose", [2, 3]), ("fin", [4, 5]))
        self.enter("box.exo")
        for block, file in zip(("nose", "fin"), files):
            self.coat(file, block)
        page.solve_button.click()
        wanted = ("nose: ram; fin: ram", "box_po_nose_ram_fin_ram")
        told = lambda run: (run.material(), run.name)
        self.assertEqual(told(page.runs.current()), wanted)
        self.until(lambda: not page.job_is_running())
        self.assertEqual(told(page.runs.current()), wanted)
        page.open_result(page.result)
        self.assertEqual(told(page.runs.current()), wanted)
        self.coat(files[0], "fin")
        self.assertEqual(page.output.edit.text(), "box_po_nose_fin_ram")

    def test_a_proposed_name_is_never_too_long(self):
        page, files = self.page, [self.dir / f"{90 * letter}.csv" for letter in "ab"]
        for file in files:
            file.write_text(RAM)
        self.blocks("box.exo", (32 * "h", [0, 1]), (32 * "n", [2, 3]), ("fin", [4, 5]))
        self.enter("box.exo")
        self.coat(files[0], "fin")
        self.assertEqual(page.output.edit.text(), f"box_po_fin_{90 * 'a'}")
        self.coat(files[0], 32 * "n")
        self.assertEqual(page.output.edit.text(), "box_po_1_coating")
        self.coat(files[1], 32 * "h")
        self.assertEqual(page.output.edit.text(), "box_po_2_coatings")
        self.solve()
        self.assertEqual((page.runs.current().state, page.runs.current().name), ("Done", "box_po_2_coatings"))
        page.runs.use_button.click()            # the next name goes on from the proposal
        self.look()
        self.assertEqual(page.output.edit.text(), "box_po_2_coatings_2")

    def test_the_list_tells_azimuths_that_are_no_full_turn(self):
        run = po.Run("a.grim", settings={"frequencies_ghz": [3.0], "elevations_deg": [0.0, -7.5]})
        for azimuths, told in ((range(360), ""), (range(0, 361, 5), ""), (range(-180, 180, 30), ""),
                               (range(180), ", az 0 to 179\u00b0"), ([45.0], ", az 45\u00b0"),
                               ([350.0, 0.0], ", az 0 to 350\u00b0"), ([0.0, 180.0], ", az 0 to 180\u00b0"),
                               (range(-160, 161, 5), ", az -160 to 160\u00b0")):
            run.settings["azimuths_deg"] = tuple(azimuths)
            self.assertEqual(run.looks(), "3 GHz, el -7.5 to 0\u00b0" + told)

    def test_the_columns_of_the_list_fill_its_width(self):
        page, table = self.page, self.page.runs.table
        self.enter()
        self.solve()
        page.output.set_path(str(self.dir / f"{40 * 'long '}name.grim"))
        self.solve()
        header, fitted = table.horizontalHeader(), []
        texts = [max(table.sizeHintForColumn(column), header.sectionSizeHint(column)) for column in range(5)]
        for width in (2400, 1400, 1000):
            page.resize(width, 700)
            for _again in range(4):
                self.app.processEvents()
            columns = [table.columnWidth(column) for column in range(5)]
            self.assertEqual(sum(columns), table.viewport().width())
            self.assertFalse(table.horizontalScrollBar().isVisible())
            # Only the long name is cut, where the width is enough for that with the letters of this system.
            whole = 0.75 * (table.viewport().width() - texts[0] - texts[4]) > texts[2] + texts[3]
            for column in (0, 2, 3, 4) if whole else (0, 4):
                self.assertGreaterEqual(columns[column], texts[column])
            self.assertGreater(min(columns), 10)
            fitted.append(whole)
        self.assertTrue(fitted[0])

    def test_a_material_keeps_its_color(self):
        page, listed = self.page, self.page.materials
        kept = QSettings(str(self.dir / "kept.ini"), QSettings.IniFormat)
        files = [self.dir / f"{name}.csv" for name in "abc"]
        for file in files:
            file.write_text(RAM)
        self.blocks("box.exo", ("hull", [0, 1]), ("nose", [2, 3]), ("fin", [4]), ("tail", [5]))
        self.enter("box.exo")
        shown = lambda: {name.removeprefix("block/"): page.canvas.model.group(name).style["color"]
                         for name in page.canvas.model.group_ids if name.startswith("block/")}
        self.coat(files[0], "fin")
        self.coat(files[0], "tail")
        first, second = COLORS[:2]
        self.assertEqual(listed.colors(), {"hull": METAL_COLOR, "nose": METAL_COLOR, "fin": first, "tail": first})
        # Another one, in a line above them, takes the next color and changes no other.
        self.coat(files[1], "hull")
        self.assertEqual(listed.colors(), {"hull": second, "nose": METAL_COLOR, "fin": first, "tail": first})
        # A color that is picked counts for the material, in each of its lines and in the view.
        def pick(key, color):
            with mock.patch.object(QColorDialog, "getColor", return_value=QColor(color)) as asked:
                listed._squares[key].click()
            return asked.call_args[0][0].name()

        self.assertEqual(pick("tail", COLORS[2]), first)
        self.assertEqual(pick("nose", "#ffffff"), METAL_COLOR)
        self.assertEqual(pick("hull", ""), second)              # canceled
        wanted = {"hull": second, "nose": "#ffffff", "fin": COLORS[2], "tail": COLORS[2]}
        self.assertEqual((listed.colors(), shown()), (wanted, wanted))
        square = listed._squares["fin"].icon().pixmap(16, 16).toImage()
        self.assertEqual(square.pixelColor(square.rect().center()).name(), COLORS[2])
        self.assertEqual(listed._squares["fin"].toolTip(), "Pick the color of a.csv")
        # A new material takes no color that is in use, and one that comes back has what was picked.
        self.coat(files[2], "tail")
        self.assertNotIn(listed.colors()["tail"], (COLORS[2], second, "#ffffff"))
        self.material("fin", "Metal (PEC)")
        self.assertEqual(listed.colors()["fin"], "#ffffff")
        self.coat(files[0], "fin")
        wanted["tail"] = listed.colors()["tail"]
        self.assertEqual((listed.colors(), shown()), (wanted, wanted))
        # The colors do not count as a change of what is solved, and are the same at the next start.
        page._settings = kept
        page.close()
        page = self.page = SolverWorkspace(settings=kept)
        page.show()
        self.addCleanup(page.deleteLater)
        self.look()
        self.assertEqual((page.materials.colors(), shown()), (wanted, wanted))
        self.assertEqual(set(page.entries()), {
            "mesh", "units", "flip_normals", "bounces", "round_body", "full_wave", "area", "materials", "looks"})
        page.close()

    def test_the_example_has_a_material_for_each_block(self):
        page, listed = self.page, self.page.materials
        source = Path(mesh_estimate.__file__).parents[1] / "example"
        for path in (*source.glob("*.exo"), *source.glob("*.csv")):
            shutil.copy(path, self.dir / path.name)
        script = runpy.run_path(str(source / "solve_headless.py"))
        self.enter("rocket.exo", frequencies="6", azimuths="0,60,90,270")
        page.units.setCurrentIndex(page.units.findData(script["UNITS"]))
        for block, material in script["MATERIALS"].items():
            if material:
                self.coat(self.dir / material.name, block)
        self.assertEqual({name: line[1] for name, line in listed.lines().items()}, {
            "nose": "magnetic_100mil.csv", "body": "Metal (PEC)", "fins": "dielectric_100mil.csv"})
        self.solve()
        output, said = self.dir / "output" / "rocket_coated.grim", io.StringIO()
        with mock.patch.dict(script["main"].__globals__, OUTPUT=output, AZIMUTHS_DEG=[0, 60, 90, 270]), \
                contextlib.redirect_stdout(said):
            script["main"]()
        self.assertEqual(said.getvalue(), f"Solved: {output}\n")
        np.testing.assert_array_equal(amplitude(load(output)), amplitude(load(page.runs.runs[0].path)))

    def test_hides_blocks_in_the_view_alone(self):
        page, listed, ram = self.page, self.page.materials, self.dir / "ram.csv"
        ram.write_text(RAM)
        self.enter()
        self.assertFalse(listed._eyes[""].isVisible())          # nothing to hide in a whole body
        self.blocks("box.exo", ("hull", [0, 1, 2, 3]), ("top", [5]), ("under", [4]))
        self.enter("box.exo")
        self.coat(ram, "top")
        model, canvas, eyes = page.canvas.model, page.canvas, listed._eyes
        drawn = lambda: len(model.group("body").master_geometry) if "body" in model.group_ids else 0
        whole, view, name = drawn(), canvas._limits(), page.output.path()
        self.assertTrue(eyes["top"].isVisible())
        at = on_screen(canvas.axes, model.group("block/top").master_geometry)[:3].mean(axis=0)[:2]
        point_out = lambda: (canvas.clicked.emit(*at, False), next(
            (key for key in listed.lines() if listed.is_selected(key)), None))[1]
        self.assertEqual(point_out(), "top")
        listed.select()
        self.assertEqual(eyes["top"].accessibleName(), "Hide top")
        eyes["top"].click()
        self.assertEqual(drawn(), whole - len(model.group("block/top").master_geometry))
        self.assertEqual((eyes["top"].accessibleName(), eyes["top"].toolTip()), ("Show top", "Show it in the view"))
        # The rest stays where it is, and a click goes through to what is behind.
        np.testing.assert_array_equal(canvas._limits(), view)
        self.assertNotEqual(point_out(), "top")
        listed._names["top"].click()                            # its name shows where it is
        self.assertTrue(canvas._mark_artists)
        # It is solved as before, with a word about it nowhere.
        self.assertEqual(page.settings()["block_coatings"], {"hull": None, "top": str(ram), "under": None})
        self.assertEqual(page.output.path(), name)
        # The transparent body with the rays leaves it out too, and so does another material.
        page.bounce_row.wanted.setChecked(True)
        self.until(lambda: any(each.startswith("rays/") for each in model.group_ids))
        self.assertLess(drawn(), whole)
        page.bounce_row.wanted.setChecked(False)
        self.coat(ram, "hull")
        self.assertLess(drawn(), whole)
        for key in ("hull", "under"):
            eyes[key].click()
        self.assertEqual(drawn(), 0)
        eyes["hull"].click()
        self.assertGreater(drawn(), 0)
        # The same mesh, exported again, stays as it is seen. Another one is shown whole.
        os.utime(self.dir / "box.exo", ns=(1, 1))
        QApplication.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
        self.look()
        self.assertEqual(listed.hidden(), {"top", "under"})
        self.blocks("other.exo", ("hull", [0, 1, 2, 3]), ("top", [4, 5]))
        self.enter("other.exo")
        self.assertEqual((listed.hidden(), drawn()), (set(), whole))
        # A coated part and the rest of a body without blocks can be hidden as well.
        self.enter()
        part = box()[:2]
        write_stl(self.dir / "part.stl", part)
        page.set_area(str(self.dir / "part.stl"))
        self.look()
        whole = drawn()
        page.materials._eyes["rest"].click()
        self.assertEqual(drawn(), len(model.group("coated area").master_geometry))
        self.assertLess(drawn(), whole)
        page.whole_button.click()
        self.look()
        self.assertEqual((listed.hidden(), drawn()), (set(), whole))

    def test_another_mesh_after_blocks_were_hidden(self):
        """A file that is not there has no blocks, and showing them all again must not ask for one."""
        page, listed = self.page, self.page.materials
        self.blocks("box.exo", ("hull", [0, 1, 2]), ("top", [3]), ("under", [4, 5]))
        self.enter("box.exo")
        for key in ("hull", "top"):
            listed._eyes[key].click()
        with mock.patch.object(sys, "excepthook") as failed:
            self.choose(page.mesh, self.dir / "gone.exo")
        failed.assert_not_called()
        self.assertEqual([name for name, _material in listed.lines().values()], ["Whole body"])
        self.assertEqual((listed.hidden(), page.mesh_size.text(), page.mesh_hint.text()),
                         (set(), "", "There is no such file."))

    def test_a_mesh_that_was_just_read_can_be_drawn_at_once(self):
        """The window can be used before the next look at what was read."""
        page = self.page
        self.blocks("box.exo", ("hull", [0, 1, 2, 3]), ("ends", [4, 5]))
        self.enter("box.exo")
        self.blocks("box.exo", ("all", range(6)))
        os.utime(self.dir / "box.exo", ns=(1, 1))
        page._look_at_files()
        while page._survey.blocks is None:                      # read, and no timer has come by
            time.sleep(0.005)
        page.apply_application_palette(APPLICATION_PALETTES["Dark"])
        self.assertEqual(list(page.materials.lines()), [""])
        self.assertIn("body", page.canvas.model.group_ids)
        # The same for a click on the round body, with a coated part and a name of one's own.
        write_stl(self.dir / "part.stl", box()[:2])
        self.blocks("two.exo", ("hull", [0, 1, 2, 3]), ("ends", [4, 5]))
        self.choose(page.mesh, self.dir / "two.exo")
        page.set_area(str(self.dir / "part.stl"))
        self.look()
        page.output.edit.setText("mine")
        page.output.edit.textEdited.emit("mine")
        page.mesh.set_path(str(self.dir / "box.stl"))
        page.mesh.editing_finished.emit()
        while page._survey.blocks is None:
            time.sleep(0.005)
        page._method_changed()
        self.assertEqual(list(page.materials.lines()), ["", "rest"])

    def test_entries_and_names_fit_in_the_smallest_window(self):
        page, plot = self.page, self.page.plot
        self.blocks("box.exo", ("leading_edge_of_the_left_wing", [0, 1, 2, 3]), ("WWWWWWWWWWWWWWWW", [4, 5]))
        self.enter("box.exo")
        self.solve()
        first = Path(page.result)
        for name in ("WWWWWWWWWWWWWWWW", "mmmmmmmmmmmmmmmmmmmmmmmmmmmmmm"):
            (self.dir / f"{name}.grim").write_bytes(first.read_bytes())
            page.open_result(str(self.dir / f"{name}.grim"))
        area, font = page._entries_area, page.font()
        side = area.parentWidget()
        for points in (9, 14):                                  # as wide as on another system
            font.setPointSize(points)
            page.setStyleSheet(f"* {{ font-size: {points}pt; }}")
            for _again in range(4):
                self.app.processEvents()
            page.resize(page.minimumSizeHint())
            for _again in range(4):
                self.app.processEvents()
            end = area.viewport().mapTo(side, area.viewport().rect().topRight()).x()
            self.assertTrue(area.verticalScrollBar().isVisible())
            self.assertLess(end, side.width())
            for box_ in page._entries.findChildren(QGroupBox):
                self.assertLessEqual(box_.mapTo(side, box_.rect().topRight()).x(), end)
        for width in range(page.width(), page.width() + 900, 60):
            page.resize(width, 900)
            self.app.processEvents()
            plot.canvas.draw()
            for legend in plot.figure.legends:
                self.assertLessEqual(legend.get_window_extent().x1, plot.figure.bbox.width)
        self.assertTrue(plot.figure.legends)

    def test_the_texts_of_the_boxes_are_whole(self):
        """Also when a saved result is the first thing in the tab."""
        for name, grid in (("short", ("1, 2", "0:90:30", "0, 5")),
                           ("long", ("2.10125, 2.20625", "-12.5:77.5:30", "-2.375, 12.625"))):
            self.enter(frequencies=grid[0], azimuths=grid[1], elevations=grid[2])
            self.solve()
            os.replace(self.page.result, self.dir / f"{name}.grim")
        self.page.close()
        page = self.page = self.new_page()

        def cut():
            """The texts that have less room than they need, in the boxes over the plot and under the shape."""
            found = []
            for choice in (page.plot.along, *(box_ for _label, box_ in page.plot.at.values()),
                           page.plot.polarization, page.bounce_row.least):
                option = QStyleOptionComboBox()
                choice.initStyleOption(option)
                room = choice.style().subControlRect(
                    QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, choice)
                texts = [choice.itemText(k) for k in range(choice.count())] if choice.isVisible() else []
                found += [text for text in texts
                          if choice.fontMetrics().horizontalAdvance(text) > room.width()]
            return found

        def at_each_size():
            for size in (QSize(1500, 860), QSize(1, 1)):        # and as small as it gets
                for _again in range(20):                        # the least size follows the texts
                    page.resize(size.expandedTo(page.minimumSizeHint()))
                    self.app.processEvents()
                self.assertEqual(cut(), [])

        for name in ("short", "long"):
            page.open_result(str(self.dir / f"{name}.grim"))
            with self.subTest(name):
                at_each_size()
        self.assertTrue(page.plot.polarization.isVisible() and page.plot.at["frequencies"][1].isVisible())
        self.enter()
        page.bounce_row.wanted.setChecked(True)
        self.until(lambda: page.bounce_row.least.count() > 0)
        at_each_size()
        page.setStyleSheet("QSplitter { border: 5px solid; }")     # some themes give them one
        at_each_size()

    def test_coatings_do_not_vanish_with_their_blocks(self):
        """A new export may have other blocks, or one alone."""
        page, listed, mesh, ram = self.page, self.page.materials, self.dir / "body.exo", self.dir / "ram.csv"
        ram.write_text(RAM)
        stamps = iter(range(1, 100))

        def export(*blocks):
            nodes, cells = (CORNERS - 0.5) * [0.4, 1.0, 0.2], [*QUADS, [4, 5, 6, 7]]
            write_exodus(mesh, nodes, [(number, "SHELL4", np.array([cells[k] for k in sides]))
                                       for number, (_name, sides) in enumerate(blocks, 1)],
                         [name for name, _sides in blocks])
            os.utime(mesh, ns=(next(stamps),) * 2)

        def back():
            """Back from the CAD program."""
            QApplication.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
            self.look()

        split, one = (("hull", [0, 1, 2, 3]), ("nose", [4, 5])), (("body", range(6)),)
        said = "The mesh has other blocks than before. Check the materials"
        for early in (False, True):
            with self.subTest(early=early), mock.patch.object(
                    page, "_start", side_effect=page._drop) as started:
                page.error.hide()
                export(*split)
                self.enter("body.exo")
                self.coat(ram, "nose")
                self.assertFalse(page.area_hint.isVisible())
                export(*split[::-1])                    # the same ones in another order
                back()
                self.assertFalse(page.area_hint.isVisible())
                self.assertEqual(listed.materials(), {"nose": str(ram), "hull": None})
                export(*one)
                if not early:
                    back()
                    self.assertIn(said, page.area_hint.text())
                page.solve_button.click()
                self.until(lambda: not page.job_is_running())
                self.assertIn(said, page.error.text())
                self.assertEqual(list(listed.lines()), [""])
                started.assert_not_called()
                # Once it was said, bare metal is what is wanted.
                self.assertFalse(page.area_hint.isVisible())
                page.solve_button.click()
                self.until(lambda: started.called)
        # A coating of the whole body does not come back unseen either.
        self.coat(ram)
        self.assertFalse(page.area_hint.isVisible())
        export(*split)
        back()
        self.assertIn(said, page.area_hint.text())
        self.material("hull", "Metal (PEC)")
        self.assertFalse(page.area_hint.isVisible())
        export(*one)
        back()
        self.assertEqual(listed.lines()[""][1], "ram.csv")
        self.refused(said)

    def test_tells_how_fine_the_mesh_is(self):
        turn = np.linspace(0.0, 2.0 * np.pi, 25)
        ring = np.stack([0.2 * np.cos(turn), 0.0 * turn, 0.2 * np.sin(turn)], axis=1)
        a, b = ring[:-1], ring[1:]
        far = [0.0, 1.0, 0.0]
        tube = np.concatenate([np.stack(part, axis=1) for part in (
            (a, a + far, b), (b, a + far, b + far), (b, 0.0 * a, a), (a + far, 0.0 * a + far, b + far))])
        write_stl(self.dir / "tube.stl", tube)
        read, going_on, far_enough = threading.Event(), threading.Event(), mesh_estimate.MeshShape.coarse_above_ghz

        def wait(shape):
            read.set()
            going_on.wait(30)
            return far_enough(shape)

        page = self.page
        page.units.setCurrentIndex(page.units.findData("meters"))
        narrowest = page._entries.minimumSizeHint().width()
        with mock.patch.object(mesh_estimate.MeshShape, "coarse_above_ghz", wait):
            page.mesh.set_path(str(self.dir / "tube.stl"))
            page.mesh.editing_finished.emit()
            self.until(lambda: read.is_set() and "0.4" in page.mesh_size.text())
            # The size is there before the shape is known.
            self.assertEqual(page.mesh_size.text(), "0.4 \u00d7 1 \u00d7 0.4 m")
            going_on.set()
            self.look()
        # The flat sides lie 0.2 * (1 - cos(7.5 degrees)) = 1.71 mm below the round: 1/250 wavelength at 0.701 GHz.
        self.assertEqual(page.mesh_size.text(), "0.4 \u00d7 1 \u00d7 0.4 m, good to 0.7 GHz")
        for frequencies, said in (("0.5, 0.7", ""), ("0.5, 0.71", "The mesh is too coarse above 0.7 GHz.")):
            enter_samples(page.axes["frequencies_ghz"], frequencies)
            self.assertEqual(page.mesh_hint.text(), said)
        # The run names the same one.
        enter_samples(page.axes["azimuths_deg"], "0, 90")
        self.solve()
        self.assertIn("good to 0.7 GHz", " ".join(page.runs.runs[0].checks()))
        # The same numbers in smaller units are a smaller body, and a finer mesh.
        for units, size in (("inches", "in, good to 27 GHz"), ("millimeters", "mm, good past 100 GHz")):
            page.units.setCurrentIndex(page.units.findData(units))
            self.assertEqual(page.mesh_size.text(), f"0.4 \u00d7 1 \u00d7 0.4 {size}")
            self.assertEqual(page.mesh_hint.text(), "")
        # A long size takes two lines, rather than make the entries wider.
        self.assertEqual(page._entries.minimumSizeHint().width(), narrowest)

    def test_a_large_mesh_is_shown_without_gaps(self):
        """The view joins near corners. It leaves out no triangle that would leave a hole."""
        turn, along = np.linspace(0.0, 2.0 * np.pi, 121), np.linspace(-1.0, 1.0, 101)
        skin = np.stack([0.3 * np.cos(turn)[None, :] * np.ones((101, 1)), along[:, None] * np.ones(121),
                         0.3 * np.sin(turn)[None, :] * np.ones((101, 1))], axis=-1)
        a, b, c, d = skin[:-1, :-1], skin[1:, :-1], skin[1:, 1:], skin[:-1, 1:]
        mesh = np.concatenate([np.stack(corners, axis=2).reshape(-1, 3, 3) for corners in ((a, b, c), (a, c, d))])
        block = (mesh[:, :, 1].mean(axis=1) > 0.0).astype(int)
        shown = np.concatenate([part for part, _closed, _normal in po.for_the_view(mesh, block, 2, 3000)])
        self.assertTrue(1000 < len(shown) <= 3000, len(shown))
        self.assertEqual([part[:, :, 1].mean() > 0.0 for part, _closed, _normal in po.for_the_view(mesh, block, 2, 3000)],
                         [False, True])
        area = lambda triangles: 0.5 * np.linalg.norm(np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1).sum()
        self.assertAlmostEqual(area(shown) / area(mesh), 1.0, delta=0.05)
        # Every edge has two triangles, but for the rims of the open tube.
        corners = np.unique(np.round(shown.reshape(-1, 3), 9), axis=0, return_inverse=True)[1].reshape(-1, 3)
        edges = np.sort(corners[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
        count = np.unique(edges, axis=0, return_counts=True)[1]
        self.assertGreater(np.mean(count == 2), 0.95)
        few, closed, _normal = po.for_the_view(mesh[:4000], np.zeros(4000, int), 1)[0]
        np.testing.assert_allclose(sorted(few.tolist()), sorted(mesh[:4000].tolist()))
        self.assertFalse(closed.any())
        # The view sorts triangles by their depth, so long ones are split for it.
        plate = box((1.0, 3.0, 0.1))
        parts = po.for_the_view(plate, np.arange(12), 12)
        split = np.concatenate([triangles for triangles, _closed, _normal in parts])
        self.assertLess(np.linalg.norm(split - split[:, [1, 2, 0]], axis=2).max(), 0.2)
        self.assertAlmostEqual(area(split), area(plate), places=9)
        self.assertAlmostEqual(area(parts[3][0]), area(plate[3:4]), places=9)

    def test_a_body_with_many_small_parts_is_shown(self):
        """Each of them needs more triangles than its share, and the view takes no more than it says."""
        place = np.stack(np.meshgrid(*3 * [np.arange(12.0)], indexing="ij"), axis=-1).reshape(-1, 1, 1, 3)
        mesh = (box((0.5, 0.5, 0.02)) + place).reshape(-1, 3, 3)
        (shown, closed, _normal), = po.for_the_view(mesh, np.zeros(len(mesh), int), 1, 4000)
        self.assertTrue(1000 < len(shown) <= 4000, len(shown))
        self.assertEqual(len(closed), len(shown))
        np.testing.assert_allclose([shown.min(), shown.max()], [-0.25, 11.25], atol=0.5)

    def plate(self, halvings):
        """A closed thin plate, both sides cut like a cake about other middles; the blocks top and rest."""
        corners, along = np.array([[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]]), np.arange(6)[:, None] / 6.0
        rim = np.concatenate([a + along * (b - a) for a, b in zip(corners, np.roll(corners, -1, axis=0))])
        low, high = (np.column_stack([rim, np.full(len(rim), z)]) for z in (-0.01, 0.01))
        (low, low_next), (high, high_next) = ((each, np.roll(each, -1, axis=0)) for each in (low, high))
        mesh = np.concatenate([np.stack(part, axis=1) for part in (
            (0.0 * high + [0.2, 0.3, 0.01], high, high_next), (0.0 * low + [-0.3, -0.1, -0.01], low_next, low),
            (low, low_next, high_next), (low, high_next, high))])
        top = np.arange(len(mesh)) < len(rim)
        for _ in range(halvings):
            a, b, c = np.moveaxis(mesh, 1, 0)
            mesh = np.concatenate([np.stack(part, axis=1) for part in (
                (a, (a + b) / 2, (c + a) / 2), ((a + b) / 2, b, (b + c) / 2),
                ((c + a) / 2, (b + c) / 2, c), ((a + b) / 2, (b + c) / 2, (c + a) / 2))])
            top = np.tile(top, 4)
        return mesh, (~top).astype(int)

    def test_a_large_thin_part_keeps_both_sides(self):
        mesh, block = self.plate(4)
        area = lambda mesh: 0.5 * np.linalg.norm(np.cross(
            mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1).sum()
        turned = mesh.copy()                        # a piece that is drawn from its inside
        turned[:] = turned[:, ::-1]
        for drawn in (mesh, turned):
            (top, closed, normal), (rest, *_more) = po.for_the_view(drawn, block, 2, 2000)
            self.assertLessEqual(len(top) + len(rest), 2000)
            self.assertAlmostEqual(area(top), 1.0, delta=0.05)
            self.assertAlmostEqual(area(rest), 1.0, delta=0.1)
            self.assertGreater(closed.mean(), 0.95)
            up = np.cross(top[:, 1] - top[:, 0], top[:, 2] - top[:, 0])[:, 2]
            self.assertGreater(np.mean(up > 0.0), 0.95)
            # The normals are all outside, and Flip mesh normals turns none of a closed piece.
            np.testing.assert_array_equal(normal, np.where(up > 0.0, 1, -1))

    def test_the_far_side_of_a_thin_part_does_not_show_through(self):
        """Also while the view turns, when a mesh of many triangles was drawn with holes, in one color."""
        from matplotlib.backend_bases import MouseEvent
        from matplotlib.path import Path as Outline

        page, canvas = self.page, self.page.canvas
        mesh, block = self.plate(3)
        self.assertGreater(len(mesh), 4000)
        nodes, corner = np.unique(np.round(mesh.reshape(-1, 3), 9), axis=0, return_inverse=True)
        corner = corner.reshape(-1, 3)
        write_exodus(self.dir / "plate.exo", nodes, [
            (number + 1, "TRI3", corner[block == number]) for number in range(2)], ["top", "rest"])
        self.enter("plate.exo")
        (self.dir / "ram.csv").write_text(RAM)
        self.coat(self.dir / "ram.csv", "top")
        canvas.axes.view_init(35.0, -50.0)

        def colors():
            """The range of the colors within the top as it is seen, and their middle."""
            picture = np.asarray(canvas.buffer_rgba())[::-1, :, :3].astype(int)
            edge = on_screen(canvas.axes, np.array(
                [[-0.45, -0.45, 0.01], [0.45, -0.45, 0.01], [0.45, 0.45, 0.01], [-0.45, 0.45, 0.01]]))[:, :2]
            y, x = np.mgrid[:picture.shape[0], :picture.shape[1]]
            seen = picture[Outline(edge).contains_points(np.column_stack([x.ravel(), y.ravel()])).reshape(x.shape)]
            self.assertGreater(len(seen), 1000)
            return np.ptp(seen, axis=0).max(), np.median(seen, axis=0)

        canvas.draw()
        spread, coated = colors()
        self.assertLess(spread, 12)
        self.assertGreater(np.ptp(coated), 30)      # not the gray of metal

        def mouse(kind, moved):
            x, y = 0.5 * canvas.figure.bbox.size
            held = {"buttons": [1]} if kind.startswith("motion") else {}
            canvas.callbacks.process(kind, MouseEvent(kind, canvas, x + moved, y, 1, **held))

        mouse("button_press_event", 0)
        for moved in (20, 25):
            mouse("motion_notify_event", moved)
        canvas.draw()
        spread, turning = colors()
        self.assertLess(spread, 12)
        np.testing.assert_allclose(turning, coated, atol=2)
        self.assertFalse(canvas._lod_artist.get_visible())
        mouse("button_release_event", 25)
        self.assertTrue(canvas._skin.smooth)
        # Without the top one looks at the inside of the other side.
        page.materials._eyes["top"].click()
        canvas.draw()
        spread, inside = colors()
        self.assertLess(np.ptp(inside), 30)
        self.assertGreater(np.abs(inside - np.asarray(canvas.buffer_rgba())[2, 2, :3]).max(), 40)

    def corner(self):
        """A fin that stands on a plate: rays from the side above bounce off both."""
        write_stl(self.dir / "corner.stl", np.concatenate([
            box((1.0, 1.0, 0.05)), box((0.05, 1.0, 0.6)) + [0.0, 0.0, 0.325]]))
        self.enter("corner.stl", elevations="30")

    def test_a_number_of_bounces_can_be_chosen(self):
        page, advanced = self.page, self.page.advanced
        self.corner()
        self.assertFalse(advanced.number.isVisible())
        self.assertEqual((advanced.button.text(), page.settings()["bounces"]), ("Advanced", None))
        self.solve()
        self.assertIn("all bounces (up to 2)", page.runs.current().about())
        automatic, levels = page.result, page.runs.current().levels["VV"]
        # It opens at the lower end of the entries, and comes into sight.
        page.resize(page.width(), page.minimumSizeHint().height())
        advanced.button.click()
        self.until(lambda: not advanced.number.visibleRegion().isEmpty())
        advanced.number.setCurrentIndex(advanced.number.findText("1"))
        speeds = {(coated, once): mock.Mock(seconds=lambda *_, took=100.0 * coated + 1000.0 * once: took)
                  for coated in (False, True) for once in (False, True)}
        with mock.patch.object(page._survey, "speeds", speeds):
            page._tell_the_looks()
            self.assertIn("17 minutes", page.run_time.text())
        advanced.button.click()
        self.assertEqual((advanced.button.text(), page.settings()["bounces"]), ("Advanced: 1 bounce", 1))
        page.output.set_path(str(self.dir / "one.grim"))
        self.solve()
        self.assertIn("one bounce", page.runs.current().about())
        self.assertGreater(np.abs(page.runs.current().levels["VV"] - levels).max(), 3.0)
        # The settings of a result hold the number that it was solved with.
        self.reuse(automatic)
        self.assertIsNone(page.settings()["bounces"])
        self.reuse(self.dir / "one.grim")
        self.assertEqual(page.settings()["bounces"], 1)
        advanced.set_bounces(14)
        self.assertEqual((page.settings()["bounces"], advanced.number.currentText()), (14, "14"))
        self.assertEqual([advanced.number.itemData(row) for row in range(1, advanced.number.count())],
                         sorted(advanced.number.itemData(row) for row in range(1, advanced.number.count())))

    def test_shows_the_rays_from_bounce_to_bounce(self):
        page, row, model = self.page, self.page.bounce_row, self.page.canvas.model
        rays = lambda: {name.removeprefix("rays/"): np.array(model.group(name).geometry)
                        for name in model.group_ids if name.startswith("rays/")}
        self.assertFalse(row.isVisible())
        self.corner()
        self.assertTrue(row.isVisible())
        self.assertFalse(row.azimuth.isVisible() or rays())
        solid = np.array(model.group("body").geometry)
        row.azimuth.setValue(180.0)
        row.elevation.setValue(30.0)
        row.wanted.click()
        self.look()
        self.assertTrue(row.azimuth.isVisible())
        self.assertEqual([row.least.itemData(at) for at in range(row.least.count())], [1, 2])
        self.assertEqual(row.least.currentData(), 2)
        self.assertRegex(row.said.text(), r"Of the rays that hit the body, \d+% bounce more than once, at most twice\.")
        legs = rays()
        self.assertEqual(list(legs), ["to the body", "after bounce 1", "after bounce 2"])
        # From the left and above they go to the fin or the plate, then to the other one, and back.
        toward = np.array([-np.cos(np.pi / 6), 0.0, 0.5])
        for name in ("to the body", "after bounce 2"):
            along = np.diff(legs[name], axis=1)[:, 0]
            along /= np.linalg.norm(along, axis=1)[:, None]
            np.testing.assert_allclose(along, np.tile(toward if name[0] == "a" else -toward, (len(along), 1)), atol=1e-6)
        ends = legs["after bounce 1"].reshape(-1, 3)
        self.assertLess(np.minimum(np.abs(ends[:, 0] + 0.025), np.abs(ends[:, 2] - 0.025)).max(), 1e-6)
        # What a chosen number leaves out is dashed: here all after the first bounce.
        page.advanced.set_bounces(1)
        self.assertRegex(row.said.text(), r"After 1 bounce, as chosen under Advanced, \d+% go on and are left out")
        self.assertEqual(list(rays()), ["to the body", "left out"])
        self.assertEqual(model.group("rays/left out").style["linestyle"], "--")
        self.assertEqual(len(rays()["left out"]), len(legs["after bounce 1"]) + len(legs["after bounce 2"]))
        row.least.setCurrentIndex(0)
        self.assertEqual((row.least.currentIndex(), list(rays())), (0, ["to the body", "left out", "after bounce 1"]))
        page.advanced.set_bounces(2)
        self.assertEqual(list(rays()), ["to the body", "after bounce 1", "after bounce 2"])
        self.assertNotIn("Advanced", row.said.text())
        # From the right side below the plate each ray bounces once.
        row.azimuth.setValue(0.0)
        row.elevation.setValue(-30.0)
        self.look()
        self.assertIn("bounces once and leaves", row.said.text())
        self.assertEqual(list(rays()), ["to the body", "after bounce 1"])
        self.choose(page.mesh, self.dir / "box.stl")
        self.assertEqual(page._ray_survey.files[0], str(self.dir / "box.stl"))
        self.assertTrue(rays())
        # What keeps the rays from being followed is said, and not tried again and again.
        with mock.patch("GRIM_Backend.po.calculation.ray_view.RayView", side_effect=MemoryError("too large")):
            self.choose(page.mesh, self.dir / "corner.stl")
        self.assertEqual((row.said.text(), page._look.isActive()), ("too large", False))
        row.wanted.click()
        self.assertFalse(rays() or row.azimuth.isVisible())
        np.testing.assert_array_equal(np.array(model.group("body").geometry), solid)
        self.assertEqual(model.group("body").style["alpha"], 1.0)

    def test_ghost_solves_the_round_body(self):
        """It can be chosen for a mesh with a round body, and the view outlines that."""
        write_stl(self.dir / "rocket.stl", np.concatenate([round_mesh(OUTLINE, 24), fins()]) @ CAD2AXIS)
        page, method = self.page, self.page.method.currentData
        names = lambda: set(page.canvas.model.group_ids)
        self.enter("rocket.stl", azimuths="0:360:45")
        self.until(lambda: not page._survey.running())
        self.look()
        tip, offered = self.ghost_tip()
        self.assertEqual((method(), page.method.toolTip(), offered), ("po", "", True))
        self.assertIn("without its fins", tip)
        self.assertNotIn("round body", names())
        seconds = lambda: page.run_time.text()
        told = []
        with mock.patch.object(po.estimate_advice, "in_words", side_effect=lambda each: told.append(each) or "1"):
            page._tell_the_looks()
            self.solve_by("po_ghost")
        self.assertGreater(told[-1], 2.0 * told[0])
        self.assertEqual(page.method.toolTip(), tip)        # the closed list has that of its choice
        self.assertIn("8 looks", seconds())
        self.assertEqual(Path(page.output.path()).stem, "rocket_po_ghost")
        self.assertIn("round body", names())
        line = page.canvas.model.group("round body").geometry
        np.testing.assert_allclose(np.concatenate(line).max(axis=0), (0.05, 0.3, 0.05), atol=1e-3)
        page.bounce_row.wanted.setChecked(True)             # the rays have the view for themselves
        self.look()
        self.assertNotIn("round body", names())
        page.bounce_row.wanted.setChecked(False)
        self.solve()
        run = page.runs.runs[0]
        self.assertEqual(run.state, po.DONE)
        self.assertTrue(run.record["round_body"])
        self.assertIn("the round body solved by GHOST", run.tip())
        self.assertEqual(run.looks(), "3 GHz, el 0\u00b0, with GHOST")
        self.solve_by("po")
        self.assertEqual(Path(page.output.path()).stem, "rocket_po")
        page.runs.use_button.click()
        self.look()
        self.assertEqual(method(), "po_ghost")
        self.reuse(run.path)                                # from the file alone
        self.assertEqual(method(), "po_ghost")
        # Another mesh has none, and says so.
        self.choose(page.mesh, self.dir / "box.stl")
        self.until(lambda: page._survey.round_body is not None)
        self.look()
        self.assertEqual(method(), "po")
        self.assertEqual(self.ghost_tip(), ("This mesh has no round body.", False))
        self.assertEqual(Path(page.output.path()).stem, "box_po")
        self.assertNotIn("round body", names())
        # When Solve was pressed before that was known, nothing else is solved in its place.
        page._solve(tuple(page.materials.lines()), "po_ghost")
        self.assertIn("This mesh has no round body.", page.error.text())
        self.assertFalse(page.job_is_running())
        # A nose that floats in front of its tube is not left out without a word.
        parts = [round_mesh([*OUTLINE[:13], (0.0, 0.15)], 48) + [0.0, 0.0, 0.05],
                 round_mesh([(0.0, 0.15), *OUTLINE[12:]], 40)]
        write_stl(self.dir / "apart.stl", np.concatenate(parts) @ CAD2AXIS)
        self.choose(page.mesh, self.dir / "apart.stl")
        self.until(lambda: page._survey.round_body is not None)
        self.look()
        tip, offered = self.ghost_tip()
        self.assertIn("lie apart", tip)
        self.assertFalse(offered)

    def test_a_mesh_that_is_saved_anew_while_it_is_read(self):
        """An export that ends after one is back in GRIM shows as soon as the reading ends."""
        page, mesh = self.new_page(full_wave=True), self.dir / "body.stl"
        self.page = page
        write_stl(mesh, box((0.1, 0.3, 0.05)))
        self.enter(mesh.name, frequencies="1")
        self.look()
        old, started, release = page._survey, threading.Event(), threading.Event()
        even = po.full_wave.even

        def wait_for_export(*args):
            started.set()
            release.wait(30)
            return even(*args)

        with mock.patch.object(po.full_wave, "even", wait_for_export):
            try:
                enter_samples(page.axes["frequencies_ghz"], "2")
                self.until(started.is_set)
                write_stl(self.dir / "other.stl", box((0.2, 0.4, 0.1)))
                os.replace(self.dir / "other.stl", mesh)
            finally:
                release.set()
            self.look()
        self.assertIsNot(page._survey, old)
        np.testing.assert_allclose(page._survey.size, (0.2, 0.4, 0.1))
        self.assertIn("0.2 \u00d7 0.4 \u00d7 0.1", page.mesh_size.text())
        self.assertIn(" GB", page.run_time.text())

    def test_each_tab_tries_only_its_own_methods(self):
        """So full wave tells its time soon. Its trial does not keep the shape that PO needs."""
        shapes, shape_of = [], po.estimate_advice.shape_of
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)))

        def observe(*args, **kwargs):
            shape = shape_of(*args, **kwargs)
            shapes.append(weakref.ref(shape))
            return shape

        watched = [(po.round_body, "find_round_body"), (po.estimate_advice, "measured_speed"),
                   (po.full_wave, "skin_of"), (po.full_wave, "measured_speed")]
        for full, wanted in ((True, (0, 0, 1, 1)), (False, (1, 4, 0, 0))):
            with self.subTest(full_wave=full), contextlib.ExitStack() as patched:
                calls = [patched.enter_context(mock.patch.object(where, name, wraps=getattr(where, name)))
                         for where, name in watched]
                patched.enter_context(mock.patch.object(po.estimate_advice, "shape_of", observe))
                page = self.page = self.new_page(full_wave=full)
                enter_samples(page.axes["frequencies_ghz"], "1")
                self.enter("body.stl", frequencies="1")
                self.look()
                self.assertRegex(page.run_time.text(), "^Takes .*" + " GB" * full)
                self.assertEqual(" GB" in page.run_time.text(), full)
                self.assertEqual(tuple(call.call_count for call in calls), wanted)
                for call in calls:
                    call.reset_mock()                       # it keeps what it was called with
                gc.collect()
                self.assertEqual([each() for each in shapes], [None])
                shapes.clear()

    def test_a_tab_that_is_left_while_looks_are_tried(self):
        """It ends the trial at once, and tries only what is missing when it is shown again."""
        page, mesh = self.page, self.dir / "body.stl"
        write_stl(mesh, box((0.1, 0.3, 0.05)))
        page.units.setCurrentIndex(page.units.findData("meters"))
        enter_samples(page.axes["frequencies_ghz"], "1")
        started, release, stopped = threading.Event(), threading.Event(), threading.Event()
        measure, calls = po.estimate_advice.measured_speed, []

        def pause(*args, **kwargs):
            calls.append((kwargs["coated"], kwargs["bounces"]))
            if len(calls) == 2:
                started.set()
                if release.wait(30) and kwargs["cancel_check"]():
                    stopped.set()
                    raise InterruptedError
            return measure(*args, **kwargs)

        with mock.patch.object(po.estimate_advice, "measured_speed", pause):
            try:
                page.mesh.set_path(str(mesh))
                page.mesh.editing_finished.emit()
                self.until(started.is_set)
                page.hide()
            finally:
                release.set()
            self.look()
            self.assertTrue(stopped.is_set())
            self.app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
            self.look()
            self.assertEqual((len(page._survey.speeds), len(calls)), (1, 2))
            page.show()
            self.look()
            self.assertEqual((len(page._survey.speeds), len(calls)), (4, 5))
            self.assertEqual(calls.count(calls[0]), 1)
            self.assertRegex(page.run_time.text(), "^Takes ")

    def test_solves_in_full_wave(self):
        """The Full Wave tab says what a run takes, and what it cannot solve. It shows nothing that only PO has."""
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)))
        page = self.page = self.new_page(full_wave=True)
        name = lambda: Path(page.output.path()).stem
        self.enter("body.stl", frequencies="1", azimuths="0:360:45")
        self.look()
        self.assertRegex(page.run_time.text(),
                         r"^Takes a few seconds and 0\.\d GB of memory for 8 looks\.$")
        self.assertEqual(name(), "body_full_wave")
        of_po = page.method, page.advanced.button, page.advanced, page.bounce_row, page.flip_row
        self.assertFalse(any(part.isVisible() for part in of_po))
        self.assertIsNone(page.settings()["bounces"])
        self.solve()
        run = page.runs.runs[0]
        self.assertEqual((run.state, run.looks()), (po.DONE, "1 GHz, el 0\u00b0, full wave"))
        self.assertIn("bare metal, full wave", run.tip())
        self.assertTrue(run.record["full_wave"])
        # Too much for this computer: said beside the mesh, and again when Solve is pressed.
        enter_samples(page.axes["frequencies_ghz"], "300")
        self.look()
        self.assertRegex(page.mesh_hint.text(), "of memory for this body at 300 GHz.*It fits up to about")
        self.assertEqual(page.run_time.text(), "")
        page.solve_button.click()
        self.assertEqual((page.error.text(), len(page.runs.runs)), (page.mesh_hint.text(), 1))
        enter_samples(page.axes["frequencies_ghz"], "3")
        self.look()
        self.assertFalse(page.mesh_hint.isVisible())
        # Coated skin takes four times the memory, and is solved as well.
        (self.dir / "ram.csv").write_text(RAM)
        enter_samples(page.axes["frequencies_ghz"], "60")
        self.look()
        told = lambda: float(re.search(r"([\d.,]+) GB", page.run_time.text() + page.mesh_hint.text())[1].replace(",", ""))
        bare = told()
        self.coat(self.dir / "ram.csv")
        self.assertEqual((name(), page.run_time.text()), ("body_full_wave_ram", ""))    # not at 60 GHz
        page.solve_button.click()
        self.assertIn("covers 2 to 4 GHz", page.error.text())
        (self.dir / "wide.csv").write_text(RAM.replace("4e9", "9e10"))
        self.coat(self.dir / "wide.csv")
        self.assertTrue(3.0 * bare < told() < 5.0 * bare, (bare, told()))
        enter_samples(page.axes["frequencies_ghz"], "3")
        self.look()
        self.solve()
        self.assertIn("metal coated as in wide.csv, full wave", page.runs.runs[-1].tip())
        self.material("", "Metal (PEC)")
        # A mesh that it cannot solve says why, also when Solve was pressed before that was known.
        write_stl(self.dir / "open.stl", box()[1:])
        self.choose(page.mesh, self.dir / "open.stl")
        why = ("Full wave needs a closed skin, in which every side of a triangle meets one other. "
               "This mesh has holes.")
        self.assertEqual((page.mesh_hint.text(), name(), page.run_time.text()), (why, "open_full_wave", ""))
        self.assertFalse(any(part.isVisible() for part in of_po))
        os.utime(self.dir / "open.stl", (1, 1))
        page.solve_button.click()
        self.until(lambda: page._waiting is None)
        self.assertEqual((page.error.text(), page.job_is_running()), (why, False))
        self.choose(page.mesh, self.dir / "body.stl")
        self.assertFalse(page.mesh_hint.isVisible())

    def test_a_method_that_the_mesh_does_not_allow(self):
        """It is gray in the list, with the reason. PO takes its place, and the tab says so until a choice."""
        page = self.page
        write_stl(self.dir / "rocket.stl", np.concatenate([round_mesh(OUTLINE, 24), fins()]) @ CAD2AXIS)
        write_stl(self.dir / "open.stl", box((0.1, 0.3, 0.05))[1:])
        self.enter(frequencies="1", azimuths="0:360:45")
        none, holes = "This mesh has no round body.", "The mesh has holes. A closed one is safer."
        choice, view, told = page.method, page.method.view(), none + " The method is now PO."
        self.assertEqual([choice.itemText(index) for index in range(choice.count())],
                         ["PO", "PO with GHOST's round body"])
        now = lambda: (choice.currentData(), page.mesh_hint.text())

        def point_at(method):
            """Rest the pointer on this entry of the open list, then click it. Returns what is told."""
            choice.showPopup()
            place = view.visualRect(choice.model().index(choice.findData(method), 0)).center()
            there = view.viewport().mapToGlobal(place)
            self.app.sendEvent(view.viewport(), QHelpEvent(QEvent.Type.ToolTip, place, there))
            told = QToolTip.text()
            QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=place)
            choice.hidePopup()
            return told

        self.assertEqual((point_at("po_ghost"), now()), (none, ("po", "")))     # it was not chosen
        choice.setFocus()
        QTest.keyClick(choice, Qt.Key.Key_Down)
        self.assertEqual(now(), ("po", ""))
        self.choose(page.mesh, self.dir / "rocket.stl")
        self.look()
        self.assertIn("without its fins", point_at("po_ghost"))
        self.assertEqual(now(), ("po_ghost", ""))
        QTest.keyClick(choice, Qt.Key.Key_Up)
        QTest.keyClick(choice, Qt.Key.Key_Down)
        self.assertEqual(now(), ("po_ghost", ""))
        # Another mesh takes it away.
        self.choose(page.mesh, self.dir / "box.stl")
        self.look()
        self.assertEqual((now(), page.mesh_hint.isVisible()), (("po", told), True))
        enter_samples(page.axes["frequencies_ghz"], "2")    # it stays with other entries
        self.look()
        self.assertEqual(now(), ("po", told))
        self.solve()
        self.assertEqual((page.runs.runs[-1].looks(), now()), ("2 GHz, el 0\u00b0", ("po", told)))
        point_at("po")                                      # the choice that the list shows already
        self.assertEqual(now(), ("po", ""))
        # A mesh with holes says both, and another mesh ends the line as well.
        self.choose(page.mesh, self.dir / "rocket.stl")
        self.look()
        self.solve_by("po_ghost")
        for mesh, said in (("open.stl", f"{told} {holes}"), ("box.stl", ""), ("open.stl", holes)):
            self.choose(page.mesh, self.dir / mesh)
            self.look()
            self.assertEqual(now(), ("po", said))

    def test_the_method_comes_back(self):
        """With Use, also while a mesh is open that does not allow it, and when GRIM starts again."""
        kept = QSettings(str(self.dir / "kept.ini"), QSettings.IniFormat)
        page = self.page = self.new_page(kept)
        write_stl(self.dir / "rocket.stl", round_mesh(OUTLINE, 24) @ CAD2AXIS)
        now = lambda: (page.method.currentData(), page.mesh_hint.text())
        self.enter("rocket.stl", frequencies="1", azimuths="0:360:45")
        for row, method in enumerate(("po", "po_ghost")):
            with self.subTest(method):
                self.solve_by(method)
                self.look()
                self.assertEqual((page.entries()["round_body"], page.entries()["full_wave"]),
                                 (method == "po_ghost", False))
                self.solve()
                self.assertEqual(Path(page.runs.runs[row].path).stem, f"rocket_{method}")
                self.choose(page.mesh, self.dir / "box.stl")
                self.look()
                self.assertEqual(now()[0], "po")
                page.runs.use_button.click()
                self.look()
                self.assertEqual(now(), (method, ""))
                again = self.new_page(kept)
                self.until(lambda: not again._look.isActive())
                self.assertEqual((again.method.currentData(), again.mesh_hint.isVisible()), (method, False))
                again.close()
        # The mesh of the run was saved anew as another body, and later as it was.
        round_one = (self.dir / "rocket.stl").read_bytes()

        def save(data):
            (self.dir / "rocket.stl").write_bytes(data)
            self.app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))    # back from the CAD program
            self.look()

        save((self.dir / "box.stl").read_bytes())
        lost = "po", "This mesh has no round body. The method is now PO."
        self.assertEqual(now(), lost)
        self.solve_by("po")
        self.assertEqual(now(), ("po", ""))
        page.runs.use_button.click()
        self.assertIn("rocket.stl has changed since", page.error.text())
        self.assertEqual((now(), Path(page.output.path()).stem), (lost, "rocket_po_2"))
        save(round_one)
        self.assertEqual((now(), self.ghost_tip()[1]), (("po", "The method is now PO."), True))
        page.runs.use_button.click()
        self.look()
        self.assertEqual(now(), ("po_ghost", ""))

    def test_a_result_of_the_other_tab(self):
        """Either tab shows both kinds of results. Use enters all but the method, and proposes a name for its own."""
        full = self.page = self.new_page(full_wave=True)
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)))
        (self.dir / "ram.csv").write_text(RAM)
        self.enter("body.stl", frequencies="3", azimuths="0:360:45")
        self.coat(self.dir / "ram.csv")
        self.solve()
        solved = [full.runs.runs[0].path]
        page = self.page = self.new_page()
        page.advanced.set_bounces(2)
        self.reuse(solved[0])
        entered = lambda: {key: value for key, value in page.settings().items()
                           if key not in ("output_grim", "bounces", "full_wave", "flip_normals")}
        self.assertEqual(entered(), {key: value for key, value in full.settings().items() if key in entered()})
        self.assertEqual((page.method.currentData(), page.advanced.bounces()), ("po", 2))
        self.assertEqual(page.runs.runs[0].looks(), "3 GHz, el 0\u00b0, full wave")
        self.assertEqual(Path(page.output.path()).name, "body_po_ram.grim")
        self.solve()
        solved.append(page.result)
        self.assertEqual([run.record["mesh"] for run in page.runs.plotted()], ["body.stl"])
        page.runs.set_plotted(page.runs.runs[0])
        self.assertEqual(len(page.plot.curves()[0]), 2)     # both kinds over each other
        wanted = entered()
        # And back, also from a run with a name of its own, and with a mesh that was flipped for PO.
        page.flip_normals.setChecked(True)
        page.output.set_path(str(self.dir / "first try.grim"))
        self.solve()
        for path, name in ((solved[1], "body_full_wave_ram_2"), (page.result, "first try_2")):
            again = self.new_page(full_wave=True)
            again.open_result(path)                         # the first one is entered as well
            self.assertEqual(Path(again.output.path()).stem, name)      # before the mesh is read, too
            self.until(lambda: not again._look.isActive())
            settings = again.settings()
            self.assertEqual({key: settings[key] for key in wanted}, wanted)
            self.assertEqual((settings["full_wave"], settings["round_body"], settings["bounces"],
                              settings["flip_normals"]), (True, False, None, False))
            self.assertEqual(Path(settings["output_grim"]).stem, name)
            again.close()

    def test_mimics_the_setup_of_the_other_tab(self):
        """One click enters its mesh, units, materials and looks. What only one of the methods has stays."""
        kept, ram = QSettings(str(self.dir / "kept.ini"), QSettings.IniFormat), self.dir / "ram.csv"
        ram.write_text(RAM)
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)))
        taken = lambda page: {key: page.entries()[key] for key in ("mesh", "units", "area", "materials", "looks")}
        solver, full = (self.new_page(kept, full_wave=each) for each in (False, True))
        self.assertEqual((solver.mimic_button.text(), full.mimic_button.text()),
                         ("Mimic Full Wave tab setup", "Mimic PO tab setup"))

        def leave_for(page):
            """Show this tab in the place of the other one. Returns whether its button can be clicked."""
            (full if page is solver else solver).hide()
            page.show()
            self.page = page
            self.look()
            return page.mimic_button.isEnabled()

        self.assertFalse(leave_for(solver))         # the other tab has nothing yet
        self.assertEqual(solver.mimic_button.toolTip(), "There is no mesh to take from the Full Wave tab.")
        self.enter("box.stl", frequencies="2.5, 3", azimuths="0:180:15", elevations="-10, 10")
        solver.units.setCurrentIndex(solver.units.findData("feet"))
        self.coat(ram)
        with mock.patch.object(QColorDialog, "getColor", return_value=QColor("#123456")):
            solver.materials._pick("")
        solver.advanced.set_bounces(2)
        solver.flip_normals.setChecked(True)
        (self.dir / "runs").mkdir()
        solver.output.set_folder(self.dir / "runs")
        self.assertTrue(leave_for(full))
        full.mimic_button.click()
        self.look()
        self.assertEqual(taken(full), taken(solver))
        self.assertEqual((full.entries()["materials"], full.materials.colors()), ({"": str(ram)}, {"": "#123456"}))
        self.assertEqual(full.output.path(), str(self.dir / "runs" / "box_full_wave_ram.grim"))
        self.assertEqual({key: full.settings()[key] for key in ("full_wave", "bounces", "flip_normals")},
                         {"full_wave": True, "bounces": None, "flip_normals": False})
        # And back, with another mesh. It takes the place of what was entered.
        self.enter("body.stl", frequencies="1")
        full.output.set_folder(self.dir)                    # beside the mesh: none is chosen here
        self.material("", "Metal (PEC)")
        self.assertTrue(leave_for(solver))
        solver.axes["elevations_deg"].list.setText("no number")
        solver.solve_button.click()
        self.assertTrue(solver.error.isVisible())
        solver.mimic_button.click()
        self.look()
        self.assertEqual(taken(solver), taken(full))
        self.assertEqual((solver.units.currentData(), solver.entries()["materials"]), ("meters", {}))
        self.assertEqual((solver.advanced.bounces(), solver.flip_normals.isChecked(), solver.error.isVisible()),
                         (2, True, False))
        self.assertEqual(solver.output.path(), str(self.dir / "runs" / "body_po.grim"))
        self.assertRegex(solver.run_time.text(), "^Takes ")
        # It waits while Solve reads the mesh, as the other entries do.
        os.utime(self.dir / "body.stl", (1, 1))
        solver.solve_button.click()
        self.assertFalse(solver.mimic_button.isEnabled())
        self.until(lambda: not solver.job_is_running())
        self.assertTrue(solver.mimic_button.isEnabled())
        # At the next start the other tab need not have been opened. A mesh that is gone is not taken.
        solver.close()
        again = self.page = self.new_page(kept, full_wave=True)
        self.look()
        self.enter("box.stl", frequencies="1")
        again._tell_error("Of the mesh before.")
        again.mimic_button.click()                  # nothing but the mesh is another one
        self.look()
        self.assertEqual(taken(again), taken(solver))
        self.assertIn("0.1 \u00d7 0.3 \u00d7 0.05 m", again.mesh_size.text())
        self.assertFalse(again.error.isVisible())
        self.enter("box.stl")
        (self.dir / "body.stl").unlink()
        before = again.entries()
        again.mimic_button.click()
        self.assertEqual((again.entries(), again.mimic_button.isEnabled()), (before, False))

    def test_the_wheel_leaves_the_method(self):
        """It scrolls the entries, and does not turn the list under the pointer."""
        choice = self.page.method
        write_stl(self.dir / "rocket.stl", round_mesh(OUTLINE, 24) @ CAD2AXIS)
        self.enter("rocket.stl")
        choice.setFocus()
        place = choice.rect().center()
        for method, turned in (("po", -120), ("po_ghost", 120)):
            self.solve_by(method)
            self.app.sendEvent(choice, QWheelEvent(
                QPointF(place), QPointF(choice.mapToGlobal(place)), QPoint(), QPoint(0, turned), Qt.NoButton,
                Qt.NoModifier, Qt.NoScrollPhase, False))
            self.assertEqual(choice.currentData(), method)

    def test_frequencies_on_the_way_to_others(self):
        """No time is told for the 0 that 0.5 begins with. With Python 3.11 an error in ``event`` would end GRIM."""
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)))
        for full in (True, False):
            page = self.page = self.new_page(full_wave=full)
            self.enter("body.stl", frequencies="1")
            frequencies = page.axes["frequencies_ghz"]
            self.look()
            self.assertRegex(page.run_time.text(), "^Takes ")
            for typed in ("0", "-1", "0, 1", "0:3:1", "-1e308:1e308:1e307", "1e-300", "1e200"):
                with self.subTest(typed, full=full), mock.patch.object(sys, "excepthook") as failed:
                    enter_samples(frequencies, typed)
                    self.app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))    # back from another window
                    self.assertEqual(failed.call_count, 0)
                    if full or typed not in ("1e-300", "1e200"):    # those PO solves, whatever they are good for
                        self.assertEqual(page.run_time.text(), "")
            enter_samples(frequencies, "0.5")
            self.look()
            self.assertRegex(page.run_time.text(), "^Takes ")

    def test_counts_azimuth_in_the_axes_of_the_mesh(self):
        page = self.page
        self.corner()
        page.bounce_row.azimuth.setValue(45.0)
        page.bounce_row.elevation.setValue(30.0)
        page.bounce_row.wanted.click()
        self.look()
        np.testing.assert_allclose(page._ray_survey.paths.toward, [np.sqrt(0.375), np.sqrt(0.375), 0.5], atol=1e-9)
        self.enter()
        self.solve()
        payload = load(page.result)
        # The box is longest along y: it returns most toward +x and -x.
        self.assertEqual(set(np.argsort(payload["rcs_power"][:, 0, 0, 0])[-2:]), {0, 6})
        self.reuse(page.result)
        self.assertFalse(page.error.isVisible())
        # Assembly finds the nose of a file whose angles are as solved, if it holds the record.
        solved = RcsGrid.load(page.result)
        for name, made, kept in (("crop.grim", solved.axis_crop(azimuths=solved.azimuths[:5]), True),
                                 ("shift.grim", solved.shift_azimuth(30.0), False)):
            made.save(str(self.dir / name))
            payload = load(self.dir / name)
            self.assertEqual(mesh_estimate.nose_azimuth_of(payload),
                             90.0 if kept and "component_provenance_json" in payload else None)

    def test_a_canceled_or_failed_run_changes_nothing(self):
        page, said = self.page, []
        page.status_changed.connect(said.append)
        self.enter(azimuths="0:360:0.25", elevations="0, 10, 20")
        settings = page.settings()
        page.solve_button.click()
        page.runs.remove_button.click()
        self.assertEqual((self.states(), page.runs.remove_button.isEnabled()), ([("box_po", "Canceling\u2026")], False))
        self.until(lambda: not page.job_is_running())
        self.assertIn("Canceled box_po. No file was changed.", said)
        self.assertEqual((page.settings(), self.states()), (settings, []))
        self.assertFalse(Path(settings["output_grim"]).exists() or page.result_side.isVisible())
        # The trial looks for the run time stopped for the run, and are made again after it.
        self.look()
        self.assertEqual(len(page._survey.speeds), 4)
        # What the solver itself refuses is shown where the entries are.
        write_stl(self.dir / "flat.stl", box()[:2])
        with mock.patch.object(page, "settings", return_value=dict(settings, mesh=str(self.dir / "bad.stl"))):
            (self.dir / "bad.stl").write_text("not a mesh")
            page.solve_button.click()
        self.until(lambda: not page.job_is_running())
        self.assertIn("bad.stl", page.error.text())
        self.assertTrue(page.result_side.isHidden())
        self.assertEqual(self.states(), [("box_po", "Failed")])
        self.assertFalse(page.runs.table.item(0, 0).flags() & Qt.ItemFlag.ItemIsUserCheckable)
        page.runs.remove_button.click()
        self.assertTrue(page.runs.isHidden() and page.open_button.isVisible())

    def test_runs_wait_for_each_other(self):
        page, runs, said, order, solve = self.page, self.page.runs, [], [], mesh_estimate.estimate_body_from_mesh

        def held(**settings):
            """The first run goes on until it is canceled."""
            order.append(Path(settings["output_grim"]).stem)
            while order == ["box_po"] and not settings["cancel_check"]():
                time.sleep(0.005)
            return solve(**settings)

        page.status_changed.connect(said.append)
        ram, other = self.dir / "ram.csv", self.dir / "other.csv"
        for file in (ram, other):
            file.write_text(RAM)
        write_stl(self.dir / "long.stl", box((0.4, 2.0, 0.2)))
        with mock.patch.object(mesh_estimate, "estimate_body_from_mesh", held):
            self.enter()
            page.solve_button.click()
            # The same again is a slip, such as a double click.
            self.refused_beside("box_po is in the list with these settings already.")
            for coating in (ram, other):
                self.coat(coating)
                page.solve_button.click()
            self.choose(page.mesh, self.dir / "long.stl")
            # Read beside the run.
            self.assertEqual(page.mesh_size.text(), "0.4 \u00d7 2 \u00d7 0.2 m, good past 100 GHz")
            page.solve_button.click()
            self.material("", "Metal (PEC)")
            page.output.set_path(str(self.dir / "last.grim"))
            page.solve_button.click()
            names = ["box_po", "box_po_ram", "box_po_other", "long_po_other", "last"]
            self.assertEqual(self.states(), list(zip(names, ["Running"] + 4 * ["Waiting"])))
            # The list says how much is done, however long it takes. How long is told at the pointer.
            page._running.started -= 60.0
            page._progressed(25, "Solving")
            self.assertEqual([runs.table.item(row, 4).text() for row in range(5)], ["25%"] + 4 * ["Waiting"])
            self.assertIn("3 minutes left", runs.table.item(0, 4).toolTip())
            self.assertEqual([runs.table.item(row, 2).text() for row in range(5)],
                             ["Metal", "ram", "other", "other", "Metal"])
            self.assertIn("last is solved later. 4 runs waiting.", said)
            # No run takes the file of another one, and a new name is none that will be written.
            enter_samples(page.axes["frequencies_ghz"], "3.5")
            page.output.set_path(str(self.dir / "box_po_ram.grim"))
            self.refused_beside("A run in the list will write box_po_ram.grim.")
            page.output.next()
            self.assertEqual(page.output.path(), str(self.dir / "box_po_ram_2.grim"))
            # One that waits can go, and one whose files are changed is not solved as something else.
            runs.select(runs.runs[3])
            self.assertEqual(runs.remove_button.text(), "Cancel")
            runs.remove_button.click()
            self.assertIn("Canceled long_po_other. No file was changed.", said)
            other.write_text(RAM + "8e9,140,160\n")
            (self.dir / "last.grim").write_text("written by someone else")
            runs.select(runs.runs[0])
            runs.remove_button.click()
            self.until(lambda: not page.job_is_running())
        self.assertEqual(order, ["box_po", "box_po_ram"])
        self.assertEqual(self.states(), [("box_po_ram", "Done"), ("box_po_other", "Failed"), ("last", "Failed")])
        self.assertIn("other.csv has changed since this run was added", runs.runs[1].said)
        self.assertEqual((self.dir / "last.grim").read_text(), "written by someone else")
        self.assertIn("last: last.grim has changed since", page.error.text())
        # Its settings are entered again, under a name that is free.
        runs.select(runs.runs[1])
        self.assertIn("other.csv has changed since", page.error.text())
        runs.use_button.click()
        self.look()
        self.assertFalse(page.error.isVisible())
        self.assertEqual((page.mesh.path(), page.materials.files[""], page.output.path()),
                         tuple(str(self.dir / name) for name in ("box.stl", "other.csv", "box_po_other.grim")))
        self.solve()
        self.assertEqual(self.states(), [("box_po_ram", "Done"), ("last", "Failed"), ("box_po_other", "Done")])
        # The button follows the row that is marked. A file that was saved anew since is named.
        runs.select(runs.runs[0])
        self.assertEqual(runs.remove_button.text(), "Remove")
        ram.write_text(RAM + "8e9,140,160\n")
        runs.use_button.click()
        self.look()
        self.assertEqual(page.error.text(), "Before you solve again: ram.csv has changed since.")
        # Its thread ends a moment after a run. Until then the run can be removed, or the window closed.
        enter_samples(page.axes["frequencies_ghz"], "3")
        for canceled in (False, True):
            ended = []
            with mock.patch.object(page, "_ended", lambda: ended.append(True)):
                page.solve_button.click()
                run = runs.current()
                if canceled:
                    runs.remove_button.click()
                self.until(lambda: ended)
            self.assertIs(page._running, run)
            if not canceled:
                self.assertEqual(run.state, "Done")
                runs.remove_button.click()
            self.assertNotIn(run, runs.runs)
            page.request_cancel()
            page._ended()
        self.assertFalse(page.job_is_running())
        # The window closes only after every run was canceled.
        for frequency in ("2:4:0.1", "2:4:0.2"):
            enter_samples(page.axes["frequencies_ghz"], frequency)
            enter_samples(page.axes["azimuths_deg"], "0:360:0.25")
            page.solve_button.click()
        runs.select(runs.runs[0])
        self.assertEqual(runs.remove_button.text(), "Remove")
        runs.table.selectRow(4)
        self.assertEqual((runs.current().state, runs.remove_button.text()), ("Waiting", "Cancel"))
        page.request_cancel()
        self.until(lambda: not page.job_is_running())
        self.assertEqual(len(runs.runs), 3)

    def refused_beside(self, wanted):
        """Solve says what is wrong, and adds no run to those that go on."""
        before = self.states()
        self.page.solve_button.click()
        self.assertTrue(self.page.error.isVisible())
        self.assertIn(wanted, self.page.error.text())
        self.assertEqual(self.states(), before)

    def test_compares_runs_in_the_plot(self):
        page, runs, plot = self.page, self.page.runs, self.page.plot
        page.resize(1500, 900)
        self.enter(frequencies="3, 4")
        self.solve()
        self.assertEqual(plot.polarization.currentText(), "VV and HH")
        (self.dir / "ram.csv").write_text(RAM)
        self.coat(self.dir / "ram.csv")
        enter_samples(page.axes["azimuths_deg"], "0:360:45")
        self.solve()
        bare, coated = runs.runs
        # The one that was solved last is plotted alone. A check mark brings back the one before.
        self.assertEqual((runs.plotted(), {run for run, *_ in plot.curves()[0]}), ([coated], {coated}))
        runs.table.item(0, 0).setCheckState(Qt.CheckState.Checked)
        # The list is drawn anew at each check mark, and loading a module of the solver takes a moment.
        with mock.patch("GRIM_Backend.integrations.ghost.discover_ghost_backend") as loaded:
            for run in runs.runs:
                runs.refresh(run)
        loaded.assert_not_called()
        self.assertIn("metal coated as in ram.csv", runs.table.item(1, 0).toolTip())
        colors = lambda: [line.get_color() for line in plot.figure.axes[0].lines[:-1]]
        # Two runs are drawn in one polarization, until both are asked for; each at its own azimuths.
        self.assertEqual((plot.polarization.currentText(), [run.slot for run in runs.runs]), ("VV", [0, 1]))
        self.assertEqual(colors(), list(RUN_COLORS[True][:2]))
        self.assertEqual([text.get_text() for text in plot.figure.legends[0].get_texts()], ["box_po", "box_po_ram"])
        axes = plot.figure.axes[0]
        # With room for the names. A system without fonts, as in some test runs, has very wide letters.
        with mock.patch.object(plot.readout, "width", return_value=10_000):
            plot._point_out(mock.Mock(inaxes=axes, xdata=91.0))
            self.assertEqual(plot.readout.text(), "90\u00b0: box_po {:.1f}, box_po_ram {:.1f} dBsm".format(
                bare.levels["VV"][3, 0, 0], coated.levels["VV"][2, 0, 0]))
            plot._point_out(mock.Mock(inaxes=axes, xdata=46.0))
            self.assertEqual(plot.readout.text(), "45\u00b0: box_po \u2013, box_po_ram {:.1f} dBsm".format(
                coated.levels["VV"][1, 0, 0]))
        plot.polarization.setCurrentIndex(0)
        plot.polarization.activated.emit(0)
        self.assertEqual(colors(), [RUN_COLORS[True][k] for k in (0, 0, 1, 1)])
        self.assertEqual(plot.for_plotting()[1]["samples"]["polarizations"], ["VV", "HH"])
        self.assertEqual([text.get_text() for text in plot.figure.legends[0].get_texts()],
                         ["box_po", "box_po_ram", "VV", "HH"])
        # A new run is shown where it was solved, whatever was chosen for the ones before.
        plot.at["frequencies"][1].setCurrentIndex(1)
        enter_samples(page.axes["frequencies_ghz"], "3")
        self.solve()
        shown = lambda: (plot.at["frequencies"][1].currentText(), len(plot.curves()[0]))
        self.assertEqual((runs.plotted(), shown()), (runs.runs[2:], ("3 GHz", 2)))
        for row in (0, 1):
            runs.table.item(row, 0).setCheckState(Qt.CheckState.Checked)
        self.assertEqual((shown(), plot.readout.text()), (("3 GHz", 6), ""))
        # A run that lacks what is chosen then is left out, and that is said.
        plot.at["frequencies"][1].setCurrentIndex(1)
        self.assertEqual(shown(), ("4 GHz", 4))
        self.assertEqual(plot.readout.text(), "box_po_ram_2: not solved at this cut")
        handed = []
        page.show_in_plotting.connect(handed.append)
        page.plotting_button.click()            # those that the plot shows, and no others
        self.assertEqual(sorted(handed[0]["files"]), sorted(run.path for run in runs.runs[:2]))
        # Without its check mark a run leaves the plot, and the others keep their colors.
        runs.table.item(0, 0).setCheckState(Qt.CheckState.Unchecked)
        self.assertEqual(colors(), 2 * [RUN_COLORS[True][1]])
        for run in runs.plotted():
            runs.set_plotted(run, False)
        self.assertEqual((plot.curves()[0], page.plotting_button.isEnabled()), ([], False))
        # The oldest check mark makes room for the sixth run.
        for number in range(6):
            (self.dir / f"copy{number}.grim").write_bytes(Path(bare.path).read_bytes())
        self.assertTrue(self.drop(*(self.dir / f"copy{number}.grim" for number in range(6))))
        self.assertEqual([run.name for run in runs.plotted()], [f"copy{number}" for number in range(1, 6)])
        self.assertEqual(sorted(run.slot for run in runs.plotted()), list(range(5)))
        # Where the names do not fit, the colors stand for them, and hovering tells the names.
        plot.polarization.setCurrentIndex(1)
        page.resize(page.minimumSizeHint())
        self.app.processEvents()
        plot._point_out(mock.Mock(inaxes=plot.figure.axes[0], xdata=0.0))
        self.assertRegex(plot.readout.text(), "^0\u00b0: <span")
        self.assertEqual([plot.readout.text().count(color) for color in RUN_COLORS[True]], [1] * 5)
        self.assertIn("copy1 ", plot.readout.toolTip())
        with mock.patch.object(plot.canvas, "width", return_value=150):
            plot._draw()
            self.assertFalse(plot.figure.legends)           # nor does the legend
        self.assertEqual(page.materials.files[""], str(self.dir / "ram.csv"))   # the entries stay
        # What is told below the plot, and goes to Assembly, is the run that is marked.
        runs.select(coated)
        self.assertIn("coated as in ram.csv", page.runs.current().about())
        self.assertEqual(page._body_of(runs.current())["response"], coated.path)
        runs.select(bare)
        self.assertIn("bare metal", page.runs.current().about())
        # Whatever the files are called, the legend has their names.
        for run in runs.plotted():
            runs.set_plotted(run, False)
        for name in ("_first", "5$ and 6$", "\\$x$" if os.name == "posix" else "x$"):
            (self.dir / f"{name}.grim").write_bytes(Path(bare.path).read_bytes())
            page.open_result(str(self.dir / f"{name}.grim"))
        page.resize(1500, 900)
        self.app.processEvents()
        plot.canvas.draw()
        self.assertEqual([text.get_text().strip() for text in plot.figure.legends[0].get_texts()],
                         [run.name for run in runs.plotted()] + ["VV", "HH"])
        runs.select(bare)
        # A result that was written anew takes the place of the old one in the list.
        page.open_result(coated.path)
        self.assertEqual([run.name for run in runs.runs].count("box_po_ram"), 1)
        self.assertEqual(len(runs.plotted()), 4)
        runs.remove_button.click()
        self.assertTrue(Path(coated.path).exists())

    def test_a_click_plots_a_run(self):
        page, runs, handed = self.page, self.page.runs, []
        table, offered = runs.table, lambda: page.assembly_button.isEnabled()
        page.use_in_assembly.connect(lambda body: handed.append(Path(body["response"]).stem[-1]))
        shown = lambda: ([run.name[-1] for run in runs.plotted()], runs.current() and runs.current().name[-1])
        drawn = lambda: {run.name[-1] for run, *_ in page.plot.curves()[0]}

        def click(row, column=1):
            table.scrollToItem(table.item(row, column))
            place = table.visualItemRect(table.item(row, column))
            where = QPoint(place.left() + 10, place.center().y()) if column == 0 else place.center()
            QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, where)

        page.resize(1500, 900)
        self.enter()
        for name in "abc":
            page.output.set_path(str(self.dir / f"run_{name}.grim"))
            self.solve()
        self.assertEqual((shown(), drawn(), offered()), ((["c"], "c"), {"c"}, True))
        # A click plots a run alone, and the boxes add others. Assembly gets the marked one.
        for column, row in enumerate((0, 1, 0, 1), 1):
            click(row, column)
            self.assertEqual((shown(), drawn()), (([" ab"[row + 1]], " ab"[row + 1]), {" ab"[row + 1]}))
        click(0, 0)
        self.assertEqual((shown(), drawn()), ((["a", "b"], "b"), {"a", "b"}))
        page.assembly_button.click()
        # One that leaves the plot is not marked anymore, unless nothing else is plotted.
        click(1, 0)
        self.assertEqual(shown(), (["a"], "a"))
        page.assembly_button.click()
        self.assertEqual(handed, ["b", "a"])
        click(0, 0)
        self.assertEqual((shown(), offered()), (([], "a"), False))
        click(1)
        self.assertEqual((shown(), offered()), ((["b"], "b"), True))
        # Assembly gets no run that was not solved at the frequency that is plotted.
        click(0, 0)
        run, frequency = runs.current(), page.plot.at["frequencies"][1]
        run.samples = dict(run.samples, frequencies=run.samples["frequencies"] + 1.0)
        page.plot.show_runs(runs.plotted())
        self.assertEqual((frequency.count(), run.name[-1], drawn(), offered()), (2, "b", {"b"}, True))
        frequency.setCurrentIndex(0)
        self.assertEqual((drawn(), offered()), ({"a"}, False))
        frequency.setCurrentIndex(1)
        self.assertEqual((drawn(), offered()), ({"b"}, True))
        click(0, 0)
        # The arrow keys do the same.
        for key, wanted in ((Qt.Key.Key_Down, "c"), (Qt.Key.Key_Up, "b"), (Qt.Key.Key_PageUp, "a")):
            QTest.keyClick(table, key)
            self.assertEqual(shown(), ([wanted], wanted))
        # A run that goes on or waits is only marked, and can be canceled without losing the plot.
        solve, gate = mesh_estimate.estimate_body_from_mesh, threading.Event()

        def held(**settings):
            while not gate.wait(0.005) and not settings["cancel_check"]():
                pass
            return solve(**settings)

        with mock.patch.object(mesh_estimate, "estimate_body_from_mesh", held):
            for name, frequency in zip("def", ("4", "5", "6")):
                enter_samples(page.axes["frequencies_ghz"], frequency)
                page.output.set_path(str(self.dir / f"run_{name}.grim"))
                page.solve_button.click()
            click(1, 0)
            for row in (3, 4):
                click(row)
                self.assertEqual((shown(), offered()), ((["a", "b"], "def"[row - 3]), False))
            runs.remove_button.click()          # the next one is marked, to be canceled too
            self.assertEqual(shown(), (["a", "b"], "f"))
            runs.remove_button.click()
            self.assertEqual(shown(), (["a", "b"], "d"))
            click(0)
            # The finished one takes the place of the marked one, in the plot and for Assembly.
            gate.set()
            self.until(lambda: not page.job_is_running())
        self.assertEqual((shown(), offered()), ((["d"], "d"), True))
        # When the one in the plot is taken off the list, the next one is plotted.
        runs.remove_button.click()
        self.assertEqual((shown(), drawn()), ((["c"], "c"), {"c"}))
        click(0, 0)
        runs.remove_button.click()              # the marked one of two in the plot
        self.assertEqual((shown(), drawn()), ((["a"], "a"), {"a"}))

    def test_the_list_of_runs_stands_beside_the_shape(self):
        page = self.page
        page.resize(1350, 640)                  # what a small laptop leaves for the tab
        place = lambda widget: QRect(widget.mapTo(page, QPoint(0, 0)), widget.size())
        self.enter()
        self.app.processEvents()
        self.assertFalse(page.runs.isVisible())
        whole, width = page.canvas.width(), page.width()        # the shape has the room of the list until there is a run
        self.solve()
        for _again in range(4):
            self.app.processEvents()
        shape, runs, rays, plot = map(place, (page.canvas, page.runs, page.bounce_row, page.plot))
        self.assertLess(shape.right(), runs.left())
        # The entries for the rays stand below both: beside the list, the tab is wider than a small laptop.
        self.assertTrue(max(shape.bottom(), runs.bottom()) < rays.top() < rays.bottom() < plot.top())
        self.assertTrue(plot.left() < shape.right() and plot.right() > runs.left())     # below both
        self.assertLess(shape.width(), 0.6 * whole)
        # The entries need not share their height with the list: Solve stands right below them.
        row = page.runs.table.rowHeight(0)
        self.assertGreater(page.runs.table.viewport().height(), 4 * row)
        self.assertLess(place(page.solve_button).top() - place(page._entries_area).bottom(), row)
        # Without a run the shape has all of it again.
        page.runs.remove_button.click()
        for _again in range(4):
            self.app.processEvents()
        # Wide letters may have made the page wider for the list, and it stays so.
        self.assertEqual((page.runs.isVisible(), page.canvas.width()), (False, whole + page.width() - width))

    def zoomable(self):
        """Two runs along the azimuth, one of them coated; the limits of the plot, and how to turn the wheel."""
        page, canvas = self.page, self.page.plot.canvas
        page.resize(1200, 900)
        self.enter(azimuths="0:360:5", frequencies="3, 4")
        self.solve()
        (self.dir / "ram.csv").write_text(RAM)
        self.coat(self.dir / "ram.csv")
        self.solve()
        canvas.draw()

        def limits():
            axes = page.plot.figure.axes[0]
            return np.array([axes.get_xlim(), axes.get_ylim()])

        def wheel(place, steps):
            QApplication.sendEvent(canvas, QWheelEvent(
                QPointF(place), QPointF(canvas.mapToGlobal(place)), QPoint(), QPoint(0, 120 * steps), Qt.NoButton,
                Qt.NoModifier, Qt.NoScrollPhase, False))
            canvas.draw()

        return limits, wheel

    def drag(self, start, *places):
        """Drag the plot from one place over others, and let go at the last one."""
        canvas = self.page.plot.canvas
        QTest.mousePress(canvas, Qt.LeftButton, Qt.NoModifier, start)
        for place in places:
            QApplication.sendEvent(canvas, QMouseEvent(
                QEvent.Type.MouseMove, QPointF(place), QPointF(canvas.mapToGlobal(place)), Qt.NoButton, Qt.LeftButton,
                Qt.NoModifier))
            canvas.draw()
        QTest.mouseRelease(canvas, Qt.LeftButton, Qt.NoModifier, places[-1])

    def test_zooms_in_the_plot(self):
        limits, wheel = self.zoomable()
        plot, picked = self.page.plot, []
        plot.picked.connect(picked.append)
        whole, place = limits(), self.place(180.0)
        np.testing.assert_allclose(whole[0], (0.0, 355.0))
        # The wheel zooms, and what is under the pointer stays there.
        level = np.mean(whole[1])
        wheel(place, 4)
        wheel(place, 1)
        np.testing.assert_allclose(np.ptp(limits(), axis=1), 0.85 ** 5 * np.ptp(whole, axis=1))
        self.assertLess((self.place(180.0, level) - place).manhattanLength(), 20)       # the numbers can be wider now
        # A drag moves it with the pointer, and takes no look.
        zoomed, width = limits(), plot.figure.axes[0].bbox.width / plot.canvas.device_pixel_ratio
        self.drag(place, place + QPoint(-30, 0), place + QPoint(-90, 0))
        self.assertAlmostEqual(limits()[0, 0] - zoomed[0, 0], 90.0 / width * np.ptp(zoomed[0]), delta=2.0)
        np.testing.assert_allclose(np.ptp(limits(), axis=1), np.ptp(zoomed, axis=1))
        np.testing.assert_allclose(limits()[1], zoomed[1])
        QTest.qWait(QApplication.doubleClickInterval() + 50)
        self.assertEqual(picked, [])
        # A click takes the look, as soon as no second one can follow. A double click shows all of it, and takes none.
        QTest.mouseClick(plot.canvas, Qt.LeftButton, Qt.NoModifier, self.place(200.0))
        self.assertEqual(picked, [])
        plot._point_out(None)                               # the pointer goes away meanwhile
        self.until(lambda: picked)
        self.assertEqual(picked, [(200.0, 0.0)])
        QTest.mouseClick(plot.canvas, Qt.LeftButton, Qt.NoModifier, self.place(200.0))
        QTest.mouseDClick(plot.canvas, Qt.LeftButton, Qt.NoModifier, self.place(200.0))
        np.testing.assert_allclose(limits(), whole)
        QTest.qWait(QApplication.doubleClickInterval() + 50)
        self.assertEqual(len(picked), 1)

    def test_a_zoom_stays_to_compare_and_goes_no_further_than_the_curves(self):
        limits, wheel = self.zoomable()
        page, plot = self.page, self.page.plot
        page.runs.set_plotted(page.runs.runs[0], alone=True)        # the one of metal, with the higher peak
        plot.canvas.draw()
        whole = limits()
        wheel(self.place(180.0), 4)
        self.drag(self.place(180.0), self.place(180.0) + QPoint(0, 400))     # to the upper end of the stronger one
        zoomed = limits()
        self.assertAlmostEqual(zoomed[1, 1], whole[1, 1])
        for change in (lambda: page.runs.set_plotted(page.runs.runs[1], alone=True),
                       lambda: page.runs.set_plotted(page.runs.runs[0]),
                       lambda: plot.at["frequencies"][1].setCurrentIndex(1),
                       lambda: plot.polarization.setCurrentIndex(1),
                       lambda: plot.apply_application_palette(APPLICATION_PALETTES["Windows Classic"])):
            change()
            np.testing.assert_allclose(limits(), zoomed)
        # Along another axis all is shown, and so it is where no curve runs through what was zoomed to.
        plot.along.setCurrentIndex(1)
        self.assertEqual(plot.along.currentText(), "Frequency")
        self.assertIsNone(plot._part)
        plot.along.setCurrentIndex(0)
        np.testing.assert_allclose(limits()[0], whole[0])
        plot._part = "azimuths", np.array([[100.0, 120.0], [80.0, 90.0]])
        plot._draw()
        np.testing.assert_allclose(limits()[0], whole[0])
        # No further out than all samples and all levels, and no closer than two steps.
        whole = limits()
        for _again in range(5):
            wheel(self.place(100.0), -4)
        np.testing.assert_allclose(limits()[0], whole[0])
        self.assertLessEqual(limits()[1, 0], min(each[3].min() for each in plot.curves()[0]))
        self.assertAlmostEqual(limits()[1, 1], whole[1, 1])
        out = limits()
        self.drag(self.place(100.0), self.place(100.0) + QPoint(300, 200))
        np.testing.assert_allclose(limits(), out)
        plot._draw()                                    # all of it is shown, so other curves are shown whole
        np.testing.assert_allclose(limits(), whole)
        for _again in range(30):
            wheel(self.place(100.0), 4)
        np.testing.assert_allclose(np.ptp(limits(), axis=1), (10.0, 0.5))
        steps = np.diff(plot.figure.axes[0].get_xticks())
        np.testing.assert_allclose(steps, np.full(len(steps), 2.0))

    def test_a_run_with_one_look_can_be_seen_beside_others(self):
        page, plot = self.page, self.page.plot
        self.enter(azimuths="0:360:10")
        self.solve()
        self.enter(azimuths="90")
        self.solve()
        page.runs.table.item(0, 0).setCheckState(Qt.CheckState.Checked)
        lines = {len(line.get_xdata()): line for line in plot.figure.axes[0].lines[:-1]}
        self.assertEqual((lines[36].get_marker(), lines[36].get_linestyle()), ("None", "-"))
        self.assertNotIn(lines[1].get_marker(), ("None", None, ""))

    def test_a_finished_run_takes_the_place_of_the_one_before_in_the_plot(self):
        """Once the one before stayed, as the plot kept its elevation."""
        runs, plot = self.page.runs, self.page.plot
        for number, (azimuths, elevations) in enumerate((("0:360:30", "0"), ("0:360:30", "15"), ("90", "0:40:10"))):
            self.enter(azimuths=azimuths, elevations=elevations)
            self.solve()
            run = runs.runs[number]
            found, missing = plot.curves()
            self.assertEqual((runs.plotted(), [each[0] for each in found], missing), ([run], [run, run], []))
            along = "elevations" if number == 2 else "azimuths"
            for _run, name, samples, levels in found:
                np.testing.assert_array_equal(samples, run.samples[along])
                np.testing.assert_array_equal(levels, run.levels[name].ravel())
        # One that is checked by hand joins it, at the nearest elevation that was solved.
        level, tilted, _side = runs.runs
        runs.set_plotted(level, alone=True)
        runs.table.item(1, 0).setCheckState(Qt.CheckState.Checked)
        self.assertEqual((plot.at["elevations"][1].currentText(), plot.readout.text()),
                         ("15\u00b0", "box_po: not solved at this cut"))
        self.assertEqual([each[0] for each in plot.curves()[0]], [tilted])

    def test_opens_an_earlier_result(self):
        page, coating = self.page, self.dir / "ram.csv"
        coating.write_text(RAM)
        self.enter()
        self.coat(coating)
        self.solve()
        result = page.result
        self.page = again = self.new_page()
        with mock.patch.object(QFileDialog, "getOpenFileNames", return_value=([result], "")):
            again.open_button.click()
        self.look()
        self.assertEqual(again.settings(), page.settings())
        self.assertEqual((again.result, again.result_side.isVisible()), (result, True))
        self.assertEqual(again._body_of(again.runs.current()), page._body_of(page.runs.current()))
        self.assertFalse(again.error.isVisible())
        # A file that was changed or lost since is named, and only that keeps it from solving.
        coating.write_text(RAM.replace("140", "150"))
        self.reuse(result)
        self.assertIn("ram.csv has changed since", again.error.text())
        self.assertEqual(again.materials.files[""], str(coating))
        (self.dir / "box.stl").unlink()
        coating.unlink()
        self.reuse(result)
        self.assertIn("box.stl was not found, ram.csv was not found", again.error.text())
        self.assertEqual(again._body_of(again.runs.current())["mesh"], "")
        # Units that the tab does not know are asked for, and not taken for the ones chosen last.
        again.runs.current().record["mesh_units"] = "yards"
        again.runs.use_button.click()
        self.assertIn("ram.csv was not found, choose the units of the mesh.", again.error.text())
        self.refused("Choose the surface mesh")
        # Any other file is refused, and changes nothing.
        data = Path(result).read_bytes()
        contents = {"text.grim": b"no result", "empty.grim": b"", "half.grim": data[:len(data) // 2],
                    "damaged.grim": data[:200] + bytes(60) + data[260:]}
        for name, content in contents.items():
            (self.dir / name).write_bytes(content)
        self.body("other.grim", np.arange(0.0, 360.0, 30.0))
        for name in ("other.grim", *contents):
            with self.subTest(name):
                again.error.hide()
                again.open_result(str(self.dir / name))
                self.assertRegex(again.error.text(),
                                 f"{name} (is not a result of the PO Solver or Full Wave tab|cannot be read)")
                self.assertTrue(again.error.isVisible())
                self.assertEqual(again.result, result)

    def test_shows_the_levels_of_a_file_that_was_worked_on(self):
        """Such a file may store its field in another way, or hold one channel."""
        page = self.page
        self.enter()
        self.solve()
        solved = RcsGrid.load(page.result)
        _samples, before = curves(page.plot)
        page.runs.remove_button.click()
        for name, made, names in (("offset.grim", transforms.offset_db(solved, 10.0), ["VV", "HH"]),
                                  ("one.grim", solved.axis_crop(polarizations=["VV"]), ["VV"])):
            with self.subTest(name):
                made = made[0] if isinstance(made, tuple) else made
                made.extra[MESH_ESTIMATE_KEY] = solved.extra[MESH_ESTIMATE_KEY]
                made.save(str(self.dir / name))
                page.open_result(str(self.dir / name))
                self.assertEqual(page.result, str(self.dir / name))
                _samples, levels = curves(page.plot)
                np.testing.assert_allclose(
                    levels, before[:, :len(names)] + 10.0 * (name == "offset.grim"), atol=1e-3)
                axes = page.plot.figure.axes[0]
                page.plot._point_out(mock.Mock(inaxes=axes, xdata=0.0))
                self.assertEqual(page.plot.readout.text(), "0\u00b0: " + ", ".join(
                    f"{pol} {level:.1f}" for pol, level in zip(names, levels[0])) + " dBsm")
                page.runs.remove_button.click()

    def test_the_very_file_is_found_by_what_it_holds(self):
        """Two bodies, each with its own coating of the same name beside it."""
        page, results = self.page, []
        for name, ohms in (("one", "100"), ("two", "300")):
            (self.dir / name).mkdir()
            write_stl(self.dir / name / "box.stl", box())
            (self.dir / name / "ram.csv").write_text(RAM.replace("100", ohms))
            self.enter(f"{name}/box.stl")
            self.coat(self.dir / name / "ram.csv")
            self.solve()
            results.append(page.result)
        self.reuse(results[0])
        self.assertEqual(page.materials.files[""], str(self.dir / "one" / "ram.csv"))
        self.reuse(results[1])
        self.assertEqual(page.materials.files[""], str(self.dir / "two" / "ram.csv"))


class MainWindow(BuildFiles):
    """The two tabs, between their neighbors."""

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
        self.assertEqual(names[:6], ["Plotting", "FREDDY", "GHOST", "PO Solver", "Full Wave", "Assembly (BETA)"])
        self.assertIsNone(tab.workspace)                    # it loads when it is opened
        window.main_tabs.setCurrentWidget(tab)
        page = tab.workspace
        page.units.setCurrentIndex(page.units.findData("meters"))
        page.mesh.set_path(str(self.dir / "box.stl"))
        page.mesh.editing_finished.emit()
        enter_samples(page.axes["frequencies_ghz"], "3")
        enter_samples(page.axes["azimuths_deg"], "0:360:0.25")
        enter_samples(page.axes["elevations_deg"], "0:40:10")
        page.solve_button.click()
        self.until(tab.job_is_running)
        # Closing stops the run first, and says so.
        window.main_tabs.setCurrentIndex(0)
        event = QCloseEvent()
        with mock.patch.object(QMessageBox, "warning") as warned:
            window.closeEvent(event)
        self.assertEqual(warned.call_args.args[1], "PO Solver Still Running")
        self.assertIn("PO Solver was told to stop", warned.call_args.args[2])
        self.assertFalse(event.isAccepted())
        self.assertIs(window.main_tabs.currentWidget(), tab)
        self.until(lambda: not tab.job_is_running())
        self.assertFalse(Path(page.output.path()).exists())
        # A result goes to the datasets, and to Assembly as the body.
        enter_samples(page.axes["azimuths_deg"], "0:360:30")
        enter_samples(page.axes["elevations_deg"], "0")
        page.solve_button.click()
        self.until(lambda: page.result and not tab.job_is_running())
        page.plotting_button.click()
        self.assertEqual(window.main_tabs.currentIndex(), 0)
        self.assertEqual(json.loads(window._settings.value("po-solver/entries-v1"))["mesh"], str(self.dir / "box.stl"))
        self.until(lambda: window.table.rowCount() == 1)
        self.until(lambda: not window._background_job_active())
        window.main_tabs.setCurrentWidget(tab)
        page.assembly_button.click()
        panel = window.feature_assembly_panel
        self.assertIs(window.main_tabs.currentWidget(), window.assembly_workspace)
        self.assertEqual((panel.base_picker.path(), panel.surface_picker.path()),
                         (page.result, str(self.dir / "box.stl")))
        self.until(lambda: not panel.job_is_running() and not panel._geometry_preview_timer.isActive())
        self.assertFalse(hasattr(panel, "estimate_body_button"))
        self.assertIsNone(window.full_wave.workspace)       # all the while

    def open(self, tab, mesh="box.stl", frequencies="3"):
        """Show this tab, and enter a mesh. Returns its page."""
        self.window.main_tabs.setCurrentWidget(tab)
        self.app.processEvents()                            # a new page is shown now
        page = tab.workspace
        page.units.setCurrentIndex(page.units.findData("meters"))
        for entry, text in zip(page.axes.values(), (frequencies, "0:360:30", "0")):
            enter_samples(entry, text)
        page.mesh.set_path(str(self.dir / mesh))
        page.mesh.editing_finished.emit()
        self.until(lambda: not page._look.isActive())
        return page

    def test_full_wave_has_a_tab_of_its_own(self):
        """With entries, runs and a plot of its own. Its result goes to Plotting and Assembly as well."""
        window = self.window
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)))
        solver = self.open(window.po_solver)
        window._apply_application_palette("Windows Classic")
        page = self.open(window.full_wave, "body.stl", "1")
        self.assertFalse(page._dark or solver._dark)        # also where the tab was opened later
        window._apply_application_palette("Dark")
        self.assertTrue(page._dark and solver._dark)
        self.assertTrue(page.run_time.text().startswith("Takes "))
        page.solve_button.click()
        self.until(lambda: page.result and not window.full_wave.job_is_running())
        self.assertEqual(([run.name for run in page.runs.runs], solver.runs.runs), (["body_full_wave"], []))
        page.plotting_button.click()
        self.until(lambda: window.table.rowCount() == 1 and not window._background_job_active())
        self.assertEqual((window.main_tabs.currentIndex(), window.table.item(0, 0).text()), (0, "body_full_wave"))
        kept = {key: json.loads(window._settings.value(f"{key}/entries-v1"))["mesh"]
                for key in ("po-solver", "full-wave")}
        self.assertEqual(kept, {"po-solver": str(self.dir / "box.stl"), "full-wave": str(self.dir / "body.stl")})
        window.main_tabs.setCurrentWidget(window.full_wave)
        page.assembly_button.click()
        panel = window.feature_assembly_panel
        self.assertIs(window.main_tabs.currentWidget(), window.assembly_workspace)
        self.assertEqual((panel.base_picker.path(), panel.surface_picker.path()),
                         (page.result, str(self.dir / "body.stl")))
        self.assertIn("Solved from the mesh body.stl: bare metal, full wave.", panel.body_response_summary.text())
        self.until(lambda: not panel.job_is_running() and not panel._geometry_preview_timer.isActive())

    def test_runs_in_both_tabs(self):
        """They go on side by side. Neither tries how fast a mesh is meanwhile, nor writes over the other's file."""
        window, solve, release = self.window, mesh_estimate.estimate_body_from_mesh, threading.Event()
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)))
        begun = []

        def wait(*args, **settings):
            begun.append(settings["full_wave"])
            release.wait(60)
            return solve(*args, **settings)

        solver, warned = self.open(window.po_solver), []
        self.assertEqual(len(solver._survey.speeds), 4)
        with mock.patch.object(mesh_estimate, "estimate_body_from_mesh", wait), \
                mock.patch.object(QMessageBox, "warning", lambda *args: warned.append(args[1:])):
            try:
                solver.solve_button.click()
                self.until(lambda: begun == [False])
                page, running = self.open(window.full_wave, "body.stl", "1"), dict(solver.runs.runs[0].settings)
                page.mimic_button.click()                   # the run that goes on is not changed
                self.assertEqual((page.mesh.path(), page.output.path()), (
                    solver.mesh.path(), str(self.dir / "box_full_wave.grim")))
                self.assertEqual(solver.runs.runs[0].settings, running)
                self.open(window.full_wave, "body.stl", "1")
                self.assertEqual((page._survey.trials, page.run_time.text()), ({}, ""))     # it would seem slow
                solver._worker.request_cancel()
                release.set()
                self.until(lambda: page.run_time.text().startswith("Takes "))   # once the other tab is done
                self.assertEqual((solver.job_is_running(), len(page._survey.trials)), (False, 1))
                release.clear()
                solver.solve_button.click()
                self.until(lambda: begun == [False, False])
                enter_samples(page.axes["frequencies_ghz"], "2")
                self.until(lambda: not page._look.isActive())
                self.assertEqual((len(page._survey.trials), page.run_time.text()), (1, ""))
                page.output.set_path(solver.runs.runs[-1].path)
                page.solve_button.click()
                self.assertEqual(page.error.text(),
                                 "A run in the PO Solver tab will write box_po.grim. Enter another name.")
                page.output.next()
                self.assertEqual(Path(page.output.path()).name, "box_po_2.grim")
                page.solve_button.click()
                self.until(lambda: begun == [False, False, True])
                self.assertTrue(window.po_solver.job_is_running() and window.full_wave.job_is_running())
                # The first one ends, and the other one still goes on.
                solver._worker.request_cancel()
                release.set()
                self.until(lambda: not window.po_solver.job_is_running())
                self.until(lambda: page.result and not window.full_wave.job_is_running())
                self.assertEqual(Path(page.result).name, "box_po_2.grim")
                self.until(lambda: not page._look.isActive())
                self.assertTrue(page.run_time.text().startswith("Takes "))      # now it is tried
                # GRIM is closed while both run: both stop, and the message names them.
                release.clear()
                for each in (page, solver):
                    window.main_tabs.setCurrentWidget(each.parentWidget())
                    each.output.set_path(str(self.dir / f"{each.title}.grim"))
                    each.solve_button.click()
                self.until(lambda: len(begun) == 5)
                window.main_tabs.setCurrentWidget(window.full_wave)
                event = QCloseEvent()
                window.closeEvent(event)
                self.assertFalse(event.isAccepted())
                self.assertIs(window.main_tabs.currentWidget(), window.full_wave)
                self.assertEqual(warned[-1][0], "PO Solver and Full Wave Still Running")
                self.assertIn("PO Solver and Full Wave were told to stop.", warned[-1][1])
            finally:
                release.set()
            self.until(lambda: not (window.po_solver.job_is_running() or window.full_wave.job_is_running()))
        self.assertEqual({path.name for path in self.dir.glob("*.grim")} - {"seam.grim"}, {"box_po_2.grim"})

    def test_only_the_tab_that_is_shown_reads_and_tries(self):
        """Also when the window is activated. The other one goes on where it was once it is shown."""
        window = self.window
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)))
        solver, page = self.open(window.po_solver), self.open(window.full_wave, "body.stl", "1")
        surveys = solver._survey, page._survey
        write_stl(self.dir / "box.stl", 2.0 * box())
        os.utime(self.dir / "box.stl", (1, 1))
        QApplication.sendEvent(window, QEvent(QEvent.Type.WindowActivate))
        self.until(lambda: not page._look.isActive())
        self.assertEqual((solver._survey, page._survey), surveys)
        enter_samples(solver.axes["frequencies_ghz"], "2")
        self.assertFalse(surveys[0].running())
        window.main_tabs.setCurrentWidget(window.po_solver)
        self.until(lambda: not solver._look.isActive())
        self.assertIsNot(solver._survey, surveys[0])
        self.assertIn("0.8 \u00d7 2 \u00d7 0.4 m", solver.mesh_size.text())
        self.assertIs(page._survey, surveys[1])
        tried = dict(surveys[1].trials)
        enter_samples(page.axes["frequencies_ghz"], "2")    # as by a script, while it is hidden
        self.assertFalse(surveys[1].running())
        window.main_tabs.setCurrentWidget(window.full_wave)
        self.until(lambda: not page._look.isActive())
        self.assertIs(page._survey, surveys[1])
        self.assertEqual(len(surveys[1].trials), len(tried) + 1)

    def write(self, name, factor=1.0):
        """A result as the solver writes it, with levels that tell each sample from the others."""
        axes = np.arange(0.0, 360.0, 30.0), np.array([0.0, 5.0]), np.array([2.0, 3.0, 4.0]), np.array(["VV", "HH", "VH"])
        field = factor * np.arange(1.0, 1.0 + 12 * 2 * 3 * 3).reshape(12, 2, 3, 3).astype(complex)
        path = self.dir / name
        RcsGrid(*axes, field, rcs_domain="complex_amplitude").save(str(path))
        return str(path)

    def write_run(self, path, factor, azimuths, elevations, frequencies):
        """A result with the record of the PO solver, at these samples."""
        solved = self.dir / "solved.grim"
        if not solved.exists():
            mesh_estimate.estimate_body_from_mesh(
                str(self.dir / "box.stl"), units="meters", output_grim=str(solved), bounces=1,
                frequencies_ghz=[3.0], azimuths_deg=[0.0], elevations_deg=[0.0])
        with np.load(solved, allow_pickle=True) as file:
            kept = {name: file[name] for name in file.files}
        shape = len(azimuths), len(elevations), len(frequencies), len(kept["polarizations"])
        kept.update(azimuths=np.asarray(azimuths, float), elevations=np.asarray(elevations, float),
                    frequencies=np.asarray(frequencies, float),
                    rcs_complex=(factor * np.arange(1.0, 1.0 + np.prod(shape))).reshape(shape).astype(complex))
        with open(path, "wb") as file:
            np.savez(file, **kept)

    def test_plots_the_same_cut_in_plotting(self):
        window, tab = self.window, self.window.po_solver
        window.main_tabs.setCurrentWidget(tab)
        plot, paths = tab.workspace.plot, [self.write("one.grim"), self.write("two.grim", 2.0)]

        def run(slot, path):
            grid = RcsGrid.load(path)
            return SimpleNamespace(
                name=Path(path).stem, path=path, slot=slot,
                samples={axis: getattr(grid, axis) for axis in ("azimuths", "elevations", "frequencies")},
                levels={name: 10.0 * np.log10(grid.rcs_power[..., k]) for k, name in enumerate(grid.polarizations)})

        def show(files, along="azimuths", **at):
            plot.show_runs([run(*each) for each in enumerate(files)])
            plot.along.setCurrentIndex(plot.along.findData(along))
            for key, index in at.items():
                plot.at[key][1].setCurrentIndex(index)
            window.main_tabs.setCurrentWidget(tab)
            window.last_plot_mode = None
            runs, cut, note = plot.for_plotting()
            tab.show_in_plotting.emit({"files": [each.path for each in runs], "cut": cut, "note": note})
            self.until(lambda: not window._po_handover._timer.isActive())
            self.assertEqual(window.main_tabs.currentIndex(), 0)
            names = [window.table.item(row, 0).text() for row in range(window.table.rowCount())]
            chosen = [window._selected_values(each) for each in (
                window.list_pol, window.list_freq, window.list_elev, window.list_az)]
            return names, [name for name, _grid in window._selected_datasets()], window.last_plot_mode, chosen

        every = np.arange(0.0, 360.0, 30.0).tolist()
        names, selected, mode, chosen = show(paths[:1], frequencies=1, elevations=1)
        self.assertEqual((names, selected, mode), (["one"], ["one"], "azimuth_rect"))
        self.assertEqual(chosen, [["VV", "HH"], [3.0], [5.0], every])
        lines = [line for axes in window.plot_figure.axes for line in axes.lines if len(line.get_xdata()) == 12]
        for column, line in enumerate(lines):
            np.testing.assert_allclose(line.get_ydata(), curves(plot)[1][:, column])
        self.assertEqual(len(lines), 2)
        # The next one joins it, along another axis. What is loaded is not loaded twice.
        names, selected, mode, chosen = show(paths, "frequencies", elevations=1, azimuths=3)
        self.assertEqual((names, sorted(selected), mode), (["one", "two"], ["one", "two"], "frequency"))
        self.assertEqual(chosen, [["VV"], [2.0, 3.0, 4.0], [5.0], [90.0]])
        names, selected, mode, chosen = show(paths[1:], "elevations", azimuths=2)
        self.assertEqual((names, selected, mode), (["one", "two"], ["two"], "elevation_sweep"))
        self.assertEqual(chosen, [["VV", "HH"], [3.0], [0.0, 5.0], [60.0]])     # the frequency stays
        # A file that was written anew is loaded again, and one that is gone leaves the plot.
        self.write("two.grim", 30.0)
        self.assertEqual(show(paths[1:])[:3], (["one", "two", "two"], ["two"], "azimuth_rect"))
        # Runs in other steps are plotted together, each at its own azimuths.
        solved = RcsGrid.load(paths[0])
        solved.axis_crop(azimuths=solved.azimuths[::3]).save(str(self.dir / "coarse.grim"))
        show([paths[0], str(self.dir / "coarse.grim")], frequencies=0, elevations=0)
        drawn = [line for axes in window.plot_figure.axes for line in axes.lines if len(line.get_xdata()) > 2]
        found, _missing = plot.curves()
        self.assertEqual([len(each[2]) for each in found], [12, 4])
        for line, (_run, _name, samples, levels) in zip(drawn, found, strict=True):
            seen = np.isfinite(line.get_ydata())
            np.testing.assert_allclose(np.asarray(line.get_xdata())[seen], samples)
            np.testing.assert_allclose(np.asarray(line.get_ydata())[seen], levels)
        rows = window.table.rowCount()
        tab.show_in_plotting.emit({"files": [str(self.dir / "gone.grim")], "cut": plot.for_plotting()[1]})
        self.until(lambda: not window._background_job_active() and not window._po_handover._timer.isActive())
        self.assertEqual(window.table.rowCount(), rows)
        self.assertIn("gone", window.status.currentMessage())

    def test_plotting_draws_what_the_tab_draws(self):
        """Two runs with other samples, whichever comes first: the same curves, or a word about it."""
        window, tab = self.window, self.window.po_solver
        window.main_tabs.setCurrentWidget(tab)
        plot, page, every = tab.workspace.plot, tab.workspace, np.arange(0.0, 360.0, 30.0)
        level, swept = [0.0], np.array([2.0, 3.0, 4.0])
        cases = {
            "other frequencies": ((every, level, [3.0]), (every, level, [4.0]), ""),
            "coarse and fine": ((every, level, [3.0]), (np.arange(0.0, 360.0, 10.0), level, [3.0]), ""),
            "one common elevation": ((every, [0.0, 5.0], [3.0]), (every, [5.0, 10.0], [3.0]), ""),
            "samples in between": ((every, level, [3.0]), (every[1:] - 15.0, level, [3.0]), ""),
            "signed and unsigned": ((every, level, [3.0]), (every - 180.0, level, [3.0]), ""),
            "two halves": ((every[:7], level, [3.0]), (every[6:], level, [3.0]),
                           "Plotting can't show all of 5b. It draws only azimuth 0\u00b0 to 180\u00b0, as far as 5a goes."),
            "two bands": (([0.0, 30.0], level, swept), ([0.0, 30.0], level, swept + 1.0),
                          "Plotting can't show all of 6b. It draws only frequency 2 GHz to 4 GHz, as far as 6a goes."),
        }
        for number, (name, (one, two, said)) in enumerate(cases.items()):
            paths = [str(self.dir / f"{number}{letter}.grim") for letter in "ab"]
            for path, factor, axes in zip(paths, (1.0, 5.0), (one, two)):
                self.write_run(path, factor, *axes)
            for files in (paths, paths[::-1]):
                with self.subTest(name, first=Path(files[0]).stem):
                    window.main_tabs.setCurrentWidget(tab)
                    for run in list(page.runs.runs):
                        page.runs.remove(run)
                    for path in files:
                        page.open_result(path)
                    plot.along.setCurrentIndex(max(0, plot.along.findText(
                        "Frequency" if len(one[2]) > 1 else "Azimuth")))

                    def curve(samples, levels):
                        """In the order of the directions: 350 and -10 are one."""
                        samples = np.mod(samples, 360.0) if plot.along.currentData() == "azimuths" else samples
                        order = np.argsort(samples)
                        return samples[order], levels[order]

                    wanted = {run.name: curve(samples, levels) for run, _name, samples, levels in plot.curves()[0]}
                    page.plotting_button.click()
                    self.until(lambda: not window._background_job_active()
                               and not window._po_handover._timer.isActive())
                    drawn = {}
                    for line in (line for axes in window.plot_figure.axes for line in axes.lines):
                        at, levels = np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float)
                        for run in wanted:
                            if str(line.get_label()).startswith(run) and np.isfinite(levels).any():
                                drawn[run] = curve(at[np.isfinite(levels)], levels[np.isfinite(levels)])
                    short = said and (said if files is paths else "Plotting can't show all of ")
                    self.assertIn(short, window.status.currentMessage())
                    self.assertEqual("" if page.error.isHidden() else page.error.text(),
                                     window.status.currentMessage() if short else "")
                    self.assertEqual({*drawn}, {*wanted})
                    whole = [run for run in wanted if np.array_equal(drawn[run][0], wanted[run][0])]
                    self.assertEqual(len(whole), 1 if short else len(wanted))
                    for run in whole:
                        np.testing.assert_allclose(drawn[run][1], wanted[run][1])
                    # It holds for this plot alone.
                    page.runs.table.item(0, 0).setCheckState(Qt.CheckState.Unchecked)
                    self.assertTrue(page.error.isHidden())


if __name__ == "__main__":
    unittest.main()
