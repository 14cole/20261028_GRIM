"""GRIM side of the Assembly tab: the vehicle's files, its parts list, the 3-D view and the results.

Skipped where Qt is not installed.
"""
import contextlib
import csv
import errno
import io
import json
import ntpath
import os
from pathlib import Path
import re
import runpy
import shutil
import stat
import sys
import tempfile
import threading
import time
import tracemalloc
from types import SimpleNamespace
import unittest
from unittest import mock
import zipfile

from matplotlib import get_data_path
import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtCore import QEvent, QMimeData, QObject, QPoint, QPointF, QRect, Qt, QUrl
    from PySide6.QtGui import (
        QColor, QDrag, QDragEnterEvent, QDragMoveEvent, QDropEvent, QFontDatabase, QFontMetrics, QHoverEvent,
        QMouseEvent, QShowEvent, QWheelEvent,
    )
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import (
        QAbstractButton, QAbstractSpinBox, QApplication, QComboBox, QDialog, QFileDialog, QLabel, QMenu, QMessageBox,
        QPushButton, QToolButton, QWidget,
    )
    from GRIM_Backend.assembly import (
        headless, interference, interference_page, panel as panel_module,
        response_comparison, skin_view, status_colors, vehicle_file,
    )
    from GRIM_Backend.assembly.folders import PartFolders
    from GRIM_Backend.assembly.gaps import response_traits, sort_pair
    from GRIM_Backend.assembly.headless import prepare_recipe, run_recipe
    from GRIM_Backend.assembly.line_points import (
        Skin, check_lines, direction_words, fitting_units, lay_line, read_lines, right_of_drawing, right_side_words,
    )
    from GRIM_Backend.assembly.line_table import LineTable
    from GRIM_Backend.assembly.model import (
        FEATURE_RECIPE_VERSION, FeatureAssemblyFormModel, SURFACE_MESH_SUFFIXES, _publication_snapshot,
        coerce_feature_workflow, format_study_samples, parse_study_samples, preflight_base_grim,
    )
    from GRIM_Backend.assembly.part_dialogs import LineDialog, SolidDialog
    from GRIM_Backend.assembly.pieces import piece_problem
    from GRIM_Backend.assembly.placed_points import check_points, lay_points, read_points
    from GRIM_Backend.assembly.recipe import (
        all_files, read_feature_assembly_recipe, save_vehicle, write_feature_assembly_recipe,
    )
    from GRIM_Backend.assembly.response_comparison import (
        BODY, WHOLE, ResponseComparison, range_statistics, told_apart, within_angles,
    )
    from GRIM_Backend.assembly.values import FeatureAssemblyValues, in_words
    from GRIM_Backend.assembly.vehicle_copy import _copy, copy_with_files, on_disk
    from GRIM_Backend.assembly.vehicle_builder import placed_lines
    from GRIM_Backend.datasets.grid import RcsGrid
except ImportError as error:
    raise unittest.SkipTest(f"GRIM with Qt is not available: {error}")

from GRIM_Backend.assembly.calculation import feature_family, workflow
from GRIM_Backend.assembly.calculation.placed_response import load_placed_response
from GRIM_Backend.geometry.frames import CAD2AXIS
from GRIM_Backend.geometry.surface import SURFACE_SUFFIXES, TriangleSurface
from GRIM_Backend.po.calculation import mesh_estimate
from GRIM_Backend.tests.test_assembly_features import (
    RingGaps, BuildFiles, amplitude, as_conic, box, handed_point_response, latch_field, load, revolved,
    write_latch, write_line_response, write_lines, write_point_response, write_points, write_round_part, write_stl,
)
from ghost_backend.assembly import fields


class SweepHoles(unittest.TestCase):
    """What Results takes for a hole of a sweep, in which nothing was built."""

    def holes(self, stored):
        stored = np.asarray(stored, float)
        return [(stored[i], stored[i + 1]) for i in np.flatnonzero(response_comparison._sweep_holes(stored))]

    def test_a_coarse_step_is_not_a_hole(self):
        looks = np.arange(0.0, 41.0)
        self.assertEqual(self.holes([0.0, 1.0, 2.0, 3.0, 9.0, 10.0, 11.0, 12.0]), [(3.0, 9.0)])
        for stored in (looks[::10],                                                             # evenly coarse
                       np.append(np.arange(0.0, 10.0, 0.5), [10.0, 20.0, 30.0, 40.0]),          # fine, then coarse
                       np.delete(looks, 7),                                                     # one sample missing
                       [0.0, 40.0]):                                                            # nothing to judge by
            self.assertEqual(self.holes(stored), [])
        self.assertEqual(self.holes(np.delete(looks, [7, 8])), [(6.0, 9.0)])
        # A lone sample between two holes.
        self.assertEqual(self.holes(np.delete(looks, [*range(7, 15), *range(16, 27)])), [(6.0, 15.0), (15.0, 27.0)])


class SavedFiles(BuildFiles):
    def test_grim_and_ghost_take_the_same_mesh_files(self):
        self.assertEqual(SURFACE_MESH_SUFFIXES, SURFACE_SUFFIXES)

    def test_the_body_and_the_saved_parts_add_up_to_the_vehicle(self):
        """In the datasets, with the coherent sum there, also for a body that stores V in the other direction."""
        native = self.body("native.grim", [0.0, 60.0])
        for body, turned in ((native, False), (self.rewrite(native, "conic.grim", as_conic), True)):
            plan = self.plan(body, nose_azimuth_deg=0.0)
            workflow.execute_feature_assembly(plan)
            stored, parts, vehicle = (
                RcsGrid.load(str(path)) for path in (body, plan.features_only_output_path, plan.output_path))
            total = parts.coherent_add(stored)
            np.testing.assert_allclose(total.rcs, vehicle.rcs, atol=1e-9)
            self.assertEqual("stores V in the opposite direction" in total.history, turned)

    def test_an_imported_sentri_table_lines_up_with_the_mesh(self):
        # One body field, written as GRIM looks and as a SENTRi theta/phi table
        # solved in the axes of the mesh: phi = azimuth + 90. Nothing is entered.
        native = load(self.body("native.grim", np.arange(0.0, 360.0, 45.0)))
        field = amplitude(native)
        table = self.dir / "body.csv"
        with open(table, "w") as stream:
            stream.write("freq_MHz,theta_deg,phi_deg," + ",".join(
                f"rcs_{pair}_dBsm,efield_phase_{pair}_deg" for pair in ("pp", "tt", "pt", "tp")) + "\n")
            for i, azimuth in enumerate(native["azimuths"]):
                for j, elevation in enumerate(native["elevations"]):
                    vv, hh, vh = field[i, j, 0]
                    cells = [3000.0, 90.0 - elevation, (azimuth + 90.0) % 360.0]
                    for value in (hh, vv, vh, vh):
                        cells += [10 * np.log10(max(4 * np.pi * abs(value) ** 2, 1e-30)),
                                  np.degrees(np.angle(value))]
                    stream.write(",".join(repr(float(cell)) for cell in cells) + "\n")
        body = self.dir / "sentri.grim"
        RcsGrid.read_SENTRi(str(table)).convert_sentri_elevation_to_grim().save(str(body))

        plan = self.plan(body)
        self.assertEqual(plan.radar_grid["axis_az_deg"], 90.0)
        said, = (text for text in plan.validation_warnings if "the same axes as the mesh" in text)
        self.assertIn(said, plan.record_notes)
        phi = amplitude(self.features(plan))
        native_first = amplitude(self.features(self.plan(self.dir / "native.grim", "native_vehicle.grim")))
        rows = [list(load(body)["azimuths"]).index((azimuth + 90.0) % 360.0) for azimuth in native["azimuths"]]
        np.testing.assert_allclose(phi[rows], native_first, atol=1e-6)
        self.assertGreater(np.abs(native_first).max(), 1e-4)

        stored = load(body)
        fields.add_features_to_monostatic_grim(
            str(body), str(self.dir / "sum.grim"), placements=[self.line],
            radar_grid=dict(frequencies_ghz=list(stored["frequencies"]),
                            azimuths_deg=list(stored["azimuths"]),
                            elevations_deg=list(stored["elevations"]),
                            axis_az_deg=90.0, axis_el_deg=0.0, roll_deg=0.0),
            declared_coherent_base=True)
        total = load(self.dir / "sum.grim")
        order = [list(total["polarizations"]).index(name) for name in ("VV", "HH", "VH", "HV")]
        # The table's azimuths are wrapped, so match each look by its phi.
        rows = [int(np.argmin(np.abs((total["azimuths"] - azimuth - 90.0 + 180.0) % 360.0 - 180.0)))
                for azimuth in native["azimuths"]]
        np.testing.assert_allclose(amplitude(total)[rows][..., order],
                                   2.0 * field[..., [0, 1, 2, 2]], atol=1e-6)
        self.assertGreater(np.abs(field[..., 2]).max(), 1e-3)

    def test_a_small_part_solved_in_sentri_is_placed(self):
        """Solved with the part and without it, subtracted in GRIM, and turned at its point."""
        azimuths, elevations = np.arange(0.0, 361.0, 10.0), np.arange(0.0, 91.0, 10.0)
        latch, plate = latch_field(azimuths, elevations), 0.3 * latch_field(azimuths, elevations, at=(0.1, 0.0, 0.0))
        read = []
        for name, field in (("with", plate + latch), ("without", plate)):
            with open(self.dir / f"{name}.csv", "w") as stream:
                stream.write("freq_MHz,theta_deg,phi_deg," + ",".join(
                    f"rcs_{pair}_dBsm,efield_phase_{pair}_deg" for pair in ("pp", "tt", "pt", "tp")) + "\n")
                for i, phi in enumerate(azimuths):
                    for j, elevation in enumerate(elevations):
                        vv, hh, vh = field[i, j]
                        cells = [3000.0, 90.0 - elevation, phi]
                        for value in (hh, vv, vh, vh):
                            cells += [10 * np.log10(max(4 * np.pi * abs(value) ** 2, 1e-30)), np.degrees(np.angle(value))]
                        stream.write(",".join(repr(float(cell)) for cell in cells) + "\n")
            read.append(RcsGrid.read_SENTRi(str(self.dir / f"{name}.csv")).convert_sentri_elevation_to_grim())
        read[0].coherent_subtract(read[1]).save(str(self.dir / "latch.grim"))
        write_latch(self.dir / "direct.grim", azimuths, elevations)
        found, wanted = (load_placed_response(self.dir / f"{name}.grim") for name in ("latch", "direct"))
        self.assertEqual(response_traits(self.dir / "latch.grim") & {"3-D", "difference"}, {"3-D", "difference"})
        looks = np.random.default_rng(3).normal(size=(200, 3))
        looks[:, 2] = np.abs(looks[:, 2])
        for turn in ([1.0, 0, 0], [0.574, 0.819, 0]):
            one, two = (fields.point_scatterer_amplitude(pattern, np.zeros(3), [0, 0, 1.0], looks, 3.0, roll_ref=turn)
                        for pattern in (found, wanted))
            for name in one:
                np.testing.assert_allclose(one[name], two[name], atol=1e-6)

    def test_recipe_carries_the_turn_of_the_body(self):
        body = self.silent(self.body("body.grim", [60.0, 150.0]))
        values = FeatureAssemblyValues(
            base_grim=str(body), output_grim=str(self.dir / "vehicle.grim"),
            coordinate_units="meters", surface_mesh=str(self.dir / "box.stl"),
            surface_units="meters", line_locations_csv=str(self.dir / "lines.csv"),
            line_datasets={"seam": str(self.dir / "seam.grim")}, body_turn_deg=-30.0,
            line_response_settings={"seam": {"slant_correction": True}})
        path = write_feature_assembly_recipe(
            values, self.dir / "study.assembly.json")
        model = FeatureAssemblyFormModel(read_feature_assembly_recipe(path).values)
        service = coerce_feature_workflow(workflow)
        model.update_dataset_requirements(model.query_dataset_ids(service))
        before = model._semantic_signature()
        self.assertEqual(model.prepare_preview(service).radar_grid["axis_az_deg"], 60.0)
        model.values.body_turn_deg = 0.0
        self.assertNotEqual(model._semantic_signature(), before)
        self.assertIs(model.values.line_response_settings["seam"]["slant_correction"], True)
        # The same recipe builds without the tab.
        run_recipe(path, acknowledge_warnings=True)
        built = amplitude(load(self.dir / "vehicle.grim"))
        self.assertGreater(np.abs(built - amplitude(load(body))).max(), 1e-4)

    def test_unattended_run_reports_an_unmapped_line(self):
        path = write_feature_assembly_recipe(FeatureAssemblyValues(
            base_grim=str(self.body("body.grim", [0.0])), output_grim=str(self.dir / "v.grim"),
            coordinate_units="meters", surface_mesh=str(self.dir / "box.stl"),
            surface_units="meters", line_locations_csv=str(self.dir / "lines.csv")),
            self.dir / "study.assembly.json")
        with self.assertRaisesRegex(ValueError, "seam"):
            run_recipe(path)

    def test_a_console_that_lacks_a_letter_does_not_end_a_run(self):
        self.body("body.grim", [0.0])
        (self.dir / "lines.csv").write_text(
            (self.dir / "lines.csv").read_text(encoding="utf-8").replace("side", "fl\u00fcgel \u03bb"), encoding="utf-8")
        path = write_feature_assembly_recipe(FeatureAssemblyValues(
            base_grim=str(self.dir / "body.grim"), output_grim=str(self.dir / "v.grim"),
            coordinate_units="meters", surface_mesh=str(self.dir / "box.stl"), surface_units="meters",
            line_locations_csv=str(self.dir / "lines.csv"),
            line_datasets={"seam": str(self.dir / "seam.grim")}, excluded_line_ids={"other \u03bb"}),
            self.dir / "study.assembly.json")
        console = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", write_through=True)
        with contextlib.redirect_stdout(console):
            status = headless.main(["--quiet", "run", str(path), "--acknowledge-warnings"])
        self.assertEqual(status, 0)
        self.assertIn(rb"stale line exclusion(s): other \u03bb", console.buffer.getvalue())
        self.assertTrue((self.dir / "v.grim").is_file())

    def test_a_damaged_body_file_is_reported(self):
        whole = Path(self.body("body.grim", [0.0])).read_bytes()
        name = whole.index(b"azimuths.npy")
        start = name + len(b"azimuths.npy") + int.from_bytes(whole[name - 2:name], "little")
        listed = whole.rindex(b"azimuths.npy") - 46
        for number, (place, damage) in enumerate((
                (start, b"\xff" * 20),  # samples that can't be unpacked
                (listed + 10, b"\x63\x00"))):  # packed in a way that Python doesn't know
            with self.subTest(place=place):
                path = self.dir / f"damaged{number}.grim"
                path.write_bytes(whole[:place] + damage + whole[place + len(damage):])
                found = preflight_base_grim(str(path))
                self.assertEqual(found.summary, f"{path.name} is damaged or not a .grim response. "
                                 "Export it again, or choose another file.")

    def test_a_command_line_run_names_a_part_that_is_built_again(self):
        self.body("body.grim", [0.0])
        path = write_feature_assembly_recipe(FeatureAssemblyValues(
            base_grim=str(self.dir / "body.grim"), output_grim=str(self.dir / "v.grim"),
            coordinate_units="meters", surface_mesh=str(self.dir / "box.stl"), surface_units="meters",
            line_locations_csv=str(self.dir / "lines.csv"),
            line_datasets={"seam": str(self.dir / "seam.grim")}, excluded_line_ids={"side"}),
            self.dir / "study.assembly.json")
        rows = self.dir / "lines.csv"
        for renamed in (False, True):
            if renamed:
                rows.write_text(rows.read_text().replace("side", "flank"))
            for command in (["validate"], ["--json", "validate"], ["run"], ["--json", "run"]):
                said = io.StringIO()
                with contextlib.redirect_stdout(said):
                    status = headless.main(["--quiet", *command, str(path)] + ["--acknowledge-warnings"] * ("run" in command))
                self.assertEqual(status, 0)
                self.assertEqual("stale line exclusion(s): side" in said.getvalue(), renamed, command)


class Panel(unittest.TestCase):
    def test_the_turn_of_the_body_is_entered_under_more_options(self):
        from GRIM_Backend.assembly.panel import FeatureAssemblyPanel

        app = QApplication.instance() or QApplication([])
        panel = FeatureAssemblyPanel()
        self.addCleanup(app.processEvents)
        self.addCleanup(panel.deleteLater)
        panel._pull_values()
        self.assertIsNone(panel.model.values.body_turn_deg)
        self.assertIs(panel.body_turn.parentWidget(), panel.flip_normals.parentWidget())
        self.assertFalse(panel.body_more_section.header.isChecked())
        panel.body_turn.setText("-30")
        panel._pull_values()
        self.assertEqual(panel.model.values.body_turn_deg, -30.0)
        with tempfile.TemporaryDirectory() as folder:
            path = panel.save_recipe_path(Path(folder) / "study.assembly.json")
            panel.body_turn.setText("0")
            panel.load_recipe_path(path, refresh=False)
        self.assertEqual(panel.body_turn.text(), "-30")
        self.assertTrue(panel.body_more_section.header.isChecked())
        panel.body_turn.setText("north")
        with self.assertRaisesRegex(ValueError, "The body's turn from the mesh"):
            panel._pull_values()

    def test_only_a_selected_part_is_marked(self):
        """Not the cell at the mouse, which Windows 11 fills like a selected one where rows have two colors."""
        from PySide6.QtWidgets import QProxyStyle, QStyle, QTableWidgetItem
        from GRIM_Backend.assembly.panel import FeatureAssemblyPanel
        from GRIM_Backend.ui.palette import APPLICATION_PALETTES
        from GRIM_Backend.ui.theme import build_qss

        class Windows11(QProxyStyle):
            def drawPrimitive(self, part, option, painter, widget=None):
                if (part == QStyle.PrimitiveElement.PE_PanelItemViewItem and widget.alternatingRowColors()
                        and option.state & QStyle.StateFlag.State_MouseOver):
                    painter.fillRect(option.rect, QColor("#0078d7"))
                else:
                    super().drawPrimitive(part, option, painter, widget)

        app = QApplication.instance() or QApplication([])
        panel, style = FeatureAssemblyPanel(), Windows11("Fusion")
        self.addCleanup(app.processEvents)
        self.addCleanup(panel.deleteLater)
        tables = {"parts": panel.parts_table, "placements": panel.problem_table,
                  "every placement": panel.validation_qa_table}
        for name, table in tables.items():
            own = table.styleSheet()
            table.setParent(None)
            self.addCleanup(table.deleteLater)
            table.setStyle(style)
            table.setRowCount(2)
            table.setItem(1, 1, QTableWidgetItem("part"))
            table.setFixedSize(500, 200)
            table.show()
            place = QPointF(table.visualItemRect(table.item(1, 1)).center())
            for theme, palette in APPLICATION_PALETTES.items():
                with self.subTest(name, theme=theme):
                    seen = []
                    for sheet, at in ((own, None), (own, place), ("", place)):
                        table.setStyleSheet(build_qss(palette) + sheet)
                        QApplication.sendEvent(table.viewport(), QHoverEvent(
                            QEvent.Type.HoverMove if at else QEvent.Type.HoverLeave, at or QPointF(-1, -1),
                            at or QPointF(-1, -1), QPointF(-1, -1)))
                        seen.append(table.viewport().grab().toImage())
                    without, at_mouse, fault = seen
                    self.assertEqual(at_mouse, without)
                    self.assertNotEqual(fault, without)


def saved_by_another_version(path, version=12):
    """The file of a vehicle, as another version of GRIM would have saved it."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    payload["version"] = version
    Path(path).write_text(json.dumps(payload), encoding="utf-8")
    return path


class Folders(unittest.TestCase):
    """The folders of the parts list, without a window."""

    def setUp(self):
        self.folders = PartFolders()
        for folder, *names in ((("Fasteners", "Size 10"), "ten"), (("Fasteners", "Size 2"), "two", "more"),
                               (("Fasteners",), "loose"), (("Lines",),)):
            self.folders.add(folder)
            self.folders.put([("point", name) for name in names], folder)

    def test_parts_are_listed_in_their_folders(self):
        folders, names = self.folders, ("ten", "free", "two", "loose", "more")
        # Folders come first, in the order of their numbers; the parts keep that of the list.
        self.assertEqual(folders.all(), [("Fasteners",), ("Fasteners", "Size 2"), ("Fasteners", "Size 10"), ("Lines",)])
        self.assertEqual([part[1] if part else folder[-1] for folder, part in folders.arranged([("point", name) for name in names])],
                         ["Fasteners", "Size 2", "two", "more", "Size 10", "ten", "loose", "Lines", "free"])
        self.assertEqual({name for _kind, name in folders.within(("Fasteners",))}, {"ten", "two", "more", "loose"})
        # A name in other letters is the same folder.
        self.assertEqual(folders.add(("fasteners", "SIZE 2", "Left")), ("Fasteners", "Size 2", "Left"))
        self.assertEqual((folders.free_name("size 2", ("Fasteners",)), folders.free_name("size 2")), ("size 2 2", "size 2"))

    def test_a_part_is_in_one_folder(self):
        folders, two = self.folders, ("point", "two")
        folders.put([two], ("Lines",))
        self.assertEqual((folders.of(two), folders.within(("Fasteners", "Size 2"))), (("Lines",), [("point", "more")]))
        folders.rename_part(two, ("piece", "other"))
        self.assertEqual((folders.of(two), folders.of(("piece", "other"))), ((), ("Lines",)))
        folders.put([("piece", "other")])
        self.assertEqual(folders.of(("piece", "other")), ())
        folders.rename_part(("piece", "other"), two)            # stays in none
        self.assertEqual(folders.of(two), ())

    def test_a_folder_is_moved_and_removed_with_what_is_in_it(self):
        folders = self.folders
        folders.move(("Fasteners",), ("Lines", "Screws"))
        self.assertEqual(folders.of(("point", "ten")), ("Lines", "Screws", "Size 10"))
        folders.add(("Lines", "Size 2"))
        folders.remove(("Lines", "Screws"))
        # Its parts go one level up, and a folder there keeps its own name.
        self.assertEqual({name: folders.of(("point", name)) for name in ("loose", "ten", "two")}, {
            "loose": ("Lines",), "ten": ("Lines", "Size 10"), "two": ("Lines", "Size 2 2")})
        self.assertEqual(folders.parts["Lines", "Size 2"], [])

    def test_a_folder_is_removed_around_one_of_its_own_name(self):
        folders = PartFolders()
        for number, folder in enumerate((("A",), ("A", "A"), ("A", "A", "B"), ("A", "B"), ("A", "B", "A"), ("B",))):
            folders.put([("line", str(number))], folder)
        folders.remove(("A",))
        self.assertEqual({part[1]: folder for folder, parts in folders.parts.items() for part in parts}, {
            "1": ("A",), "2": ("A", "B"), "3": ("B 2",), "4": ("B 2", "A"), "5": ("B",)})
        folders.remove(("A",))
        self.assertEqual((folders.of(("line", "2")), len(folders.parts)), (("B 3",), 4))

    def test_only_whole_folders_are_read_from_a_file(self):
        saved = json.loads(json.dumps(self.folders.saved()))
        self.assertEqual(PartFolders.read(saved), self.folders)
        self.assertEqual(PartFolders.read([]), PartFolders())
        folder = lambda **changes: {"name": "Bolts", "parts": [["point", "a"]], "folders": [], **changes}
        for wrong in ({}, None, "Bolts", [None], ["Bolts"], [{}], [folder(name="")], [folder(name=3)], [folder(parts=None)],
                      [folder(parts=[["body", ""]])], [folder(parts=[["point"]])], [folder(parts=[["point", 3]])],
                      [folder(parts=2 * [["point", "a"]])], [folder(), folder(name="BOLTS", parts=[])],
                      [folder(folders=[folder()])], [folder(folders=None)]):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "The saved vehicle's folders can't be read"):
                PartFolders.read(wrong)


class SavedVehicles(BuildFiles):
    """A vehicle is saved in full and built without the GUI."""

    def setUp(self):
        super().setUp()
        self.base = self.body("body.grim", np.arange(0.0, 360.0, 30.0))

    def values(self, **options):
        return FeatureAssemblyValues(**{**dict(
            base_dir=str(self.dir), base_grim="body.grim", output_grim="out.grim",
            coordinate_units="meters", surface_mesh="box.stl", surface_units="meters", shadow=True,
            line_locations_csv="lines.csv", line_datasets={"seam": "seam.grim"}), **options})

    def save(self, values, name="study.assembly.json"):
        return write_feature_assembly_recipe(values, self.dir / name)

    def test_a_script_puts_a_vehicle_together(self):
        example = Path(headless.__file__).parent / "example"
        for name in ("rocket.grim", "rocket.stl", "fastener.grim", "fastener.csv", "seam.grim", "seam.csv"):
            shutil.copy(example / name, self.dir / name)
        file = self.dir.joinpath
        # The mesh of a body from the PO Solver is found, with its units.
        vehicle = headless.Vehicle(file("rocket.grim"))
        self.assertEqual((vehicle.values.surface_mesh, vehicle.values.surface_units, vehicle.values.coordinate_units),
                         (str(file("rocket.stl").resolve()), "inches", "inches"))
        self.assertEqual(vehicle.add_3d_part(file("fastener.grim"), file("fastener.csv"), name="Bolts"),
                         "Added Bolts at 12 points of fastener.csv.")
        self.assertEqual(vehicle.add_line(file("seam.grim"), file("seam.csv"), mirror="x", correct_slant=True),
                         "Added seam from seam.csv.")
        self.assertFalse(vehicle.values.flip_surface_normals)
        self.assertTrue(headless.Vehicle(file("rocket.grim"), flip_normals=True).values.flip_surface_normals)
        settings = vehicle.values.line_response_settings["seam"]
        self.assertEqual((settings["mirror"], settings["slant_correction"]), ("x", True))
        # The settings that add_line has no word for are changed in values, also where nothing was chosen.
        plain = headless.Vehicle(file("rocket.grim"))
        plain.add_line(file("seam.grim"), file("seam.csv"))
        plain.values.line_response_settings["seam"]["grazing_taper_deg"] = 10.0
        kept = read_feature_assembly_recipe(plain.save(file("plain"))).values.line_response_settings["seam"]
        self.assertEqual((kept["grazing_taper_deg"], kept["mirror"]), (10.0, False))
        built = vehicle.build(file("study"))
        self.assertEqual(Path(built.output_path).name, "study.grim")
        again = run_recipe(file("study.assembly.json"))
        np.testing.assert_array_equal(amplitude(load(again.output_path)), amplitude(load(built.output_path)))
        # A build that fails leaves no vehicle behind, and keeps the one of an earlier build.
        kept = {path: path.read_bytes() for path in self.dir.iterdir()}
        file("rocket.grim").write_bytes(kept[file("rocket.grim")][:3000])
        vehicle.values.normal_tol_deg = 30.0
        for output in ("study", "other"):
            with self.assertRaisesRegex(ValueError, "rocket.grim is damaged or not a .grim response"):
                vehicle.build(file(output))
        file("rocket.grim").write_bytes(kept[file("rocket.grim")])
        self.assertEqual({path: path.read_bytes() for path in self.dir.iterdir()}, kept)

        line = (file("seam.grim"), file("seam.csv"))
        for refused, wrong in (
                (lambda: vehicle.add_3d_part(file("fastener.grim"), file("fastener.csv")), "at 3, 13, 0 already, as Bolts"),
                (lambda: vehicle.add_line(*line), "on the vehicle already"),
                (lambda: vehicle.add_line(*line, mirror=True), 'mirror is "x", "y" or "z"'),
                (lambda: headless.Vehicle(file("rocket.grim"), units="in"), "Units are inches, .* not 'in'"),
                (lambda: vehicle.add_3d_part(file("seam.grim")), "is a 2-D response. Add it as a line expansion, with the CSV"),
                (lambda: headless.Vehicle(file("rocket.stl")), r'rocket.stl is a mesh.*Vehicle\("body.grim", "rocket.stl"\)'),
                (lambda: headless.Vehicle(file("missing.grim")), "missing.grim was not found")):
            with self.assertRaisesRegex((ValueError, FileNotFoundError), wrong):
                refused()

    def test_a_script_stands_a_round_part_up(self):
        """The example's fastener as GHOST's own page solves it: lying down, one sweep from its axis to its side."""
        example = Path(headless.__file__).parent / "example"
        upright = load(example / "fastener.grim")
        sweep = 90.0 - upright["elevations"][::-1]
        frequencies = upright["frequencies"].tolist()
        fastener = lambda layer: lambda looks: [
            np.interp(looks, sweep, amplitude(upright)[0, ::-1, layer, channel]) for channel in (0, 1)]
        nothing = lambda layer: lambda looks: (0.0 * looks, 0.0 * looks)

        def difference(name, azimuths, elevations):
            """With the fastener less without it, subtracted in Plotting."""
            whole, less = (RcsGrid.load(write_round_part(self.dir / "one.grim", azimuths, elevations, response, frequencies))
                           for response in (fastener, nothing))
            whole.coherent_subtract(less).save(str(self.dir / name))
            return self.dir / name

        lying = difference("lying.grim", sweep, [0.0])
        parts = {}
        for name, response, options in (("up", example / "fastener.grim", {}), ("stood", lying, dict(stand_up=True))):
            vehicle = headless.Vehicle(example / "rocket.grim")
            vehicle.values.study_azimuths_deg = tuple(range(0, 360, 15))
            self.assertEqual(vehicle.add_3d_part(response, example / "fastener.csv", name="Bolts", **options),
                             "Added Bolts at 12 points of fastener.csv.")
            parts[name] = amplitude(load(vehicle.build(self.dir / name).features_only_output_path))
        np.testing.assert_allclose(parts["stood"], parts["up"], atol=1e-6 * np.abs(parts["up"]).max())
        kept = read_feature_assembly_recipe(self.dir / "stood.assembly.json").values.point_response_settings
        self.assertEqual(kept, {"Bolts": {"one_sided": True, "stand_up": True, "mirror": False}})
        # Not asked to, it doesn't turn the part, but says how it lies.
        around = difference("around.grim", np.arange(0.0, 360.0, 15.0), [0.0, 45.0, 90.0])
        vehicle = headless.Vehicle(example / "rocket.grim")
        self.assertEqual(vehicle.add_3d_part(around, example / "fastener.csv", name="Bolts"),
                         "Added Bolts at 12 points of fastener.csv. GHOST solved this part lying on its side. "
                         "With stand_up=True it is stood up.")
        self.assertEqual(vehicle.values.point_response_settings, {})
        with self.assertRaisesRegex(ValueError, "Uncheck Stand it up"):
            vehicle.add_3d_part(example / "fastener.grim", example / "fastener.csv", stand_up=True)
        for option in (dict(stand_up=True), dict(mirror="x"), dict(onto_surface=True)):
            with self.subTest(option), self.assertRaisesRegex(ValueError, "Without a CSV of points the part stays where it was"):
                vehicle.add_3d_part(lying, **option)

    def test_a_vehicle_is_kept_with_all_its_files(self):
        """In a folder that is sorted as the parts list is, and that can be moved anywhere."""
        example, work = Path(headless.__file__).parent / "example", self.dir / "work"
        shutil.copytree(example, work)
        vehicle = headless.Vehicle(work / "rocket.grim")
        vehicle.add_3d_part(work / "fastener.grim", work / "fastener.csv", folder=("Fasteners", 'Size 1/4"'))
        vehicle.add_line(work / "seam.grim", work / "seam.csv", folder="lines ")
        self.assertEqual(vehicle.values.folders.all(), [("Fasteners",), ("Fasteners", 'Size 1/4"'), ("lines",)])
        built = vehicle.build(work / "study")
        saved = read_feature_assembly_recipe(work / "study.assembly.json")
        self.assertEqual(saved.values.folders, vehicle.values.folders)
        self.assertTrue(saved.result_is_current)
        result = [str(work / name) for name in ("study.grim", "study_parts.grim")]
        copied, missing = copy_with_files(saved.values, self.dir / "first", "study", result=result)
        listed = lambda folder: {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}
        there = {"study.assembly.json", "study.assembly.points.csv", "study.assembly.lines.csv", "study.grim",
                 "study_parts.grim", "Body/rocket.grim", "Body/rocket.stl", "Fasteners/Size 1-4-/fastener.grim",
                 "Fasteners/Size 1-4-/fastener.csv", "lines/seam.grim", "lines/seam.csv"}
        self.assertEqual((missing, listed(self.dir / "first")), ([], there))
        # It needs none of the first files, and other dates of its own change nothing.
        shutil.rmtree(work)
        kept = self.dir / "elsewhere" / "kept"
        kept.parent.mkdir()
        shutil.move(copied.parent, kept)
        for path in kept.rglob("*"):
            os.utime(path, (1.0e9, 1.0e9))
        opened = read_feature_assembly_recipe(kept / copied.name)
        self.assertEqual((opened.source_warnings, opened.result_is_current, opened.values.folders),
                         ((), True, saved.values.folders))
        before = amplitude(load(kept / "study.grim"))
        np.testing.assert_array_equal(amplitude(load(run_recipe(kept / copied.name).output_path)), before)
        self.assertEqual(Path(built.output_path).name, "study.grim")
        # A file that is gone is left out and named, and one with the same name gets a number.
        (kept / "lines" / "seam.csv").unlink()
        twice = opened.values
        shutil.copy(kept / "lines" / "seam.grim", kept / "Body" / "fastener.grim")
        (kept / "Body" / "fastener.grim").chmod(stat.S_IREAD)
        twice.line_datasets = {name: str(kept / "Body" / "fastener.grim") for name in twice.line_datasets}
        twice.folders.put(twice.folders.within(("lines",)), ("Fasteners", 'Size 1/4"'))
        _saved, missing = copy_with_files(twice, self.dir / "second", "study")
        self.assertEqual((missing, listed(self.dir / "second")), (["seam.csv"], {
            path for path in there if not path.startswith(("lines", "study.grim", "study_parts"))}
            | {"Fasteners/Size 1-4-/fastener_2.grim"}))
        # Windows does not remove a file that can only be read. The copy of one can be written and removed.
        self.assertTrue((self.dir / "second" / "Fasteners" / "Size 1-4-" / "fastener_2.grim").stat().st_mode & stat.S_IWRITE)
        (kept / "Body" / "fastener.grim").chmod(stat.S_IREAD | stat.S_IWRITE)
        # Nothing is written over, and a copy that fails leaves nothing.
        with self.assertRaisesRegex(ValueError, "second exists already. Give the new folder another name."):
            copy_with_files(twice, self.dir / "second", "study")
        with mock.patch("GRIM_Backend.assembly.vehicle_copy.save_vehicle", side_effect=OSError("No space")), \
                self.assertRaisesRegex(OSError, "No space"):
            copy_with_files(twice, self.dir / "third", "study")
        self.assertFalse((self.dir / "third").exists())
        # What another program puts there in the meantime is not the copy's to remove or to write over.
        for before in (False, True):
            folder = self.dir / f"shared {before}"
            if before:
                folder.mkdir()

            def meanwhile(*_args, **_options):
                (folder / "Body" / "other.txt").write_text("other")
                raise OSError("No space")

            with mock.patch("GRIM_Backend.assembly.vehicle_copy.save_vehicle", side_effect=meanwhile), \
                    self.assertRaisesRegex(OSError, "No space"):
                copy_with_files(twice, folder, "study")
            self.assertEqual(listed(folder), {"Body/other.txt"})
        with mock.patch("GRIM_Backend.assembly.vehicle_copy.is_there", side_effect=lambda path: (
                (self.dir / "late" / "Body").mkdir(exist_ok=True),
                (self.dir / "late" / "Body" / "rocket.grim").write_text("other"))[1] > 0), \
                self.assertRaisesRegex(ValueError, "rocket.grim is in late already. Give the new folder another name."):
            copy_with_files(twice, self.dir / "late", "study")
        self.assertEqual((self.dir / "late" / "Body" / "rocket.grim").read_text(), "other")
        # That also holds for the file of the vehicle, and for one that takes the place of a copy.
        for vehicle in (True, False):
            folder = self.dir / f"other {vehicle}"
            place = folder / ("study.assembly.json" if vehicle else "Body/rocket.grim")

            def and_then(source, target):
                _copy(source, target)
                if target.suffix == ".stl":
                    (folder / "new.txt").write_text("other")
                    os.replace(folder / "new.txt", place)
                    if not vehicle:
                        raise OSError("No space")

            with mock.patch("GRIM_Backend.assembly.vehicle_copy._copy", and_then), self.assertRaisesRegex(
                    *(ValueError, "study.assembly.json is in other True already") if vehicle else (OSError, "No space")):
                copy_with_files(twice, folder, "study")
            self.assertEqual(listed(folder), {place.relative_to(folder).as_posix()})
            self.assertEqual(place.read_text(), "other")

    def test_folders_get_names_that_windows_allows(self):
        for name, now in (("Size 1/4", "Size 1-4"), ("Upper lines", "Upper lines"), ("con", "con_"), ("LPT1.x", "LPT1_.x"),
                          ("Aux. panels", "Aux_. panels"), ("aux .txt", "aux_ .txt"), ("nul.con", "nul_.con"),
                          ("CONIN$", "CONIN$_"), ("COM¹", "COM¹_"), ("Console", "Console"), ("con panels", "con panels"),
                          ("a. .", "a"), ("..", "Folder"), ('<>:"/\\|?*', "---------"), (" x ", "x")):
            with self.subTest(name):
                self.assertEqual(on_disk(name), now)

    def test_a_saved_vehicle_knows_whether_its_result_is_its_own(self):
        values, path = self.values(), self.dir / "study.assembly.json"
        current = lambda: read_feature_assembly_recipe(path).result_is_current
        write_feature_assembly_recipe(values, path)
        run_recipe(path, service=workflow)
        self.assertFalse(current())
        write_feature_assembly_recipe(values, path, built=True)
        self.assertTrue(current())
        line = Path(values.line_datasets["seam"])
        kept = (self.dir / line).read_bytes()
        (self.dir / line).write_bytes(kept + b" ")
        self.assertFalse(current())
        (self.dir / line).write_bytes(kept)
        self.assertTrue(current())
        shutil.copy(self.dir / line, self.dir / "out.grim")
        loaded = read_feature_assembly_recipe(path)
        self.assertEqual((loaded.result_is_current, loaded.source_warnings), (False, ()))

    def test_a_saved_vehicle_builds_as_a_direct_call_does(self):
        path = self.save(self.values())
        self.assertEqual(read_feature_assembly_recipe(path).source_warnings, ())
        built = run_recipe(path, service=workflow)
        plan = self.plan(self.base, "direct.grim")
        workflow.execute_feature_assembly(plan)
        np.testing.assert_array_equal(amplitude(load(built.output_path)),
                                      amplitude(load(plan.output_path)))

    def test_only_a_vehicle_that_this_version_saved_is_read(self):
        path = self.save(self.values())
        text = path.read_text(encoding="utf-8")
        for version in (FEATURE_RECIPE_VERSION - 1, FEATURE_RECIPE_VERSION + 1, None):
            with self.subTest(version=version), self.assertRaisesRegex(
                    ValueError, f"study.assembly.json was saved by another version of GRIM .file version {version}, and "
                                f"this one reads {FEATURE_RECIPE_VERSION}.. Put the vehicle together again."):
                run_recipe(saved_by_another_version(path, version), service=workflow)
        # Nothing is filled in for an entry that is not there.
        for key in json.loads(text)["values"]:
            payload = json.loads(text)
            del payload["values"][key]
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.subTest(key), self.assertRaisesRegex(ValueError, f"missing value.s.: {key}$"):
                read_feature_assembly_recipe(path)
        self.assertFalse((self.dir / "out.grim").exists())

    def test_a_run_keeps_the_parts_file_of_another_vehicle(self):
        """x_vehicle.grim and x.grim both have x_parts.grim beside them."""
        for first, second in (("x_vehicle.grim", "x.grim"), ("y.grim", "y_vehicle.grim")):
            parts = self.dir / f"{first[0]}_parts.grim"
            both = self.save(self.values(output_grim=first), "both.assembly.json")
            one = self.save(self.values(output_grim=second, excluded_line_ids={"side"}), "one.assembly.json")
            run = lambda path, command="run": headless.main(["--quiet", command, str(path)] + (
                ["--acknowledge-warnings"] if command == "run" else []))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run(both), 0)
            before = parts.read_bytes()
            for command in ("validate", "run"):
                said = io.StringIO()
                with self.subTest(second, command=command), contextlib.redirect_stderr(said):
                    self.assertEqual(run(one, command), 1)
                    self.assertIn(f"{parts.name} holds the parts of {first}", said.getvalue())
            self.assertEqual((parts.read_bytes(), (self.dir / second).exists()), (before, False))
            # Its own file can be built again, and so can the other one once the first is gone.
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run(both), 0)
                (self.dir / first).unlink()
                self.assertEqual(run(one), 0)
            self.assertNotEqual(parts.read_bytes(), before)

    def test_the_fade_toward_edge_on_is_only_there_when_it_is_asked_for(self):
        low = self.body("low.grim", np.arange(0.0, 360.0, 30.0), (3.0,))
        built = {}
        for stated in (None, 0.0, 10.0):
            path = self.save(self.values(base_grim="low.grim", line_response_settings=(
                {} if stated is None else {"seam": {"grazing_taper_deg": stated}})))
            plan = run_recipe(path, service=workflow, acknowledge_warnings=True).plan
            self.assertEqual(any("weakened" in text for text in plan.validation_warnings), bool(stated))
            built[stated] = amplitude(load(plan.output_path)) - amplitude(load(low))
        np.testing.assert_array_equal(built[0.0], built[None])
        self.assertLess(np.abs(built[10.0]).max(), 0.5 * np.abs(built[None]).max())

    def test_only_a_new_output_name_keeps_the_checked_plan(self):
        values = self.values()
        model = FeatureAssemblyFormModel(values)
        model.discover_dataset_ids(workflow)
        model.prepare_preview(workflow)
        values.output_grim = "renamed.grim"
        self.assertTrue(model.validated_plan_is_current(workflow, verify_sources=True))
        for name, changed in (("surface_mesh", "other.stl"), ("shadow", False), ("body_turn_deg", 5.0)):
            before = getattr(values, name)
            setattr(values, name, changed)
            self.assertFalse(model.validated_plan_is_current(workflow), name)
            setattr(values, name, before)
        model.assemble_validated(workflow)
        self.assertTrue((self.dir / "renamed.grim").is_file())

    def test_study_samples(self):
        for text, expected in (("", None), ("1, 2.5 4", (1.0, 2.5, 4.0)), ("0:1:0.25", (0, 0.25, 0.5, 0.75, 1.0))):
            samples = parse_study_samples(text)
            self.assertEqual(samples, expected)
            self.assertEqual(parse_study_samples(format_study_samples(samples)), samples)
        self.assertEqual(format_study_samples(parse_study_samples("0:359:1")), "0:359:1")
        for bad in ("3:1:1", "0:1:0", "0:1", "a:b:c"):
            with self.assertRaises(ValueError):
                parse_study_samples(bad)


def decibels(power):
    return 10 * np.log10(power)


class RangeStatistics(unittest.TestCase):
    """The numbers of the Results table."""

    def check(self, found, power, peak_azimuth):
        self.assertAlmostEqual(found["average"], decibels(np.mean(power)))
        self.assertAlmostEqual(found["median"], decibels(np.median(power)))
        self.assertAlmostEqual(found["peak"], decibels(np.max(power)))
        self.assertEqual(found["peak_azimuth"], peak_azimuth)

    def test_even_grids_give_the_plain_average_and_median(self):
        azimuths = np.arange(0.0, 360.0, 10.0)
        power = np.random.default_rng(3).lognormal(size=len(azimuths))
        power[5] = 90.0
        self.check(range_statistics(azimuths, power, np.ones(36, bool)), power, 50.0)
        # The end of a turn stored twice counts once.
        closed = np.append(azimuths, 360.0), np.append(power, power[0])
        self.check(range_statistics(*closed, np.ones(37, bool)), power, 50.0)
        # A part of the turn, through 360 as well, with an odd and an even count.
        for start, stop, count in ((20.0, 60.0, 5), (315.0, 45.0, 9), (330.0, 45.0, 8), (-45.0, 45.0, 9)):
            chosen = within_angles(azimuths, start, stop)
            self.assertEqual(chosen.sum(), count)
            found = range_statistics(azimuths, power, chosen)
            self.assertAlmostEqual(found["average"], decibels(np.mean(power[chosen])))
            self.assertAlmostEqual(found["median"], decibels(np.median(power[chosen])))
        self.assertTrue(within_angles(azimuths, 0.0, 360.0).all())
        self.assertEqual(within_angles(azimuths, 20.0, 20.0).sum(), 1)

    def test_uneven_grids_are_weighted_by_angle(self):
        # 1 m2 from 0 to 10, 3 m2 from 10 to 30, the first part stored finely.
        azimuths = np.concatenate((np.arange(0.5, 10.0), [15.0, 25.0]))
        power = np.where(azimuths < 10.0, 1.0, 3.0)
        found = range_statistics(azimuths, power, np.ones(12, bool))
        self.assertGreater(found["average"], decibels(2.0))
        self.assertAlmostEqual(found["median"], decibels(3.0))
        self.assertAlmostEqual(decibels(np.median(power)), 0.0)

    def test_a_hole_does_not_count(self):
        # Sectors stored evenly give the plain average, wherever they lie on the turn.
        sectors = [((0, 60), (300, 355)), ((0, 60), (190, 240)), ((40, 80), (200, 260)), ((0, 90),),
                   ((10, 20), (90, 100), (200, 210), (300, 310))]
        for spans in sectors:
            for turn in (0.0, 180.0):
                with self.subTest(spans=spans, turn=turn):
                    azimuths = np.concatenate([np.arange(low, high + 1, 5.0) for low, high in spans])
                    azimuths = np.sort((azimuths + turn) % 360.0)
                    power = np.random.default_rng(5).lognormal(size=len(azimuths))
                    found = range_statistics(azimuths, power, np.ones(len(azimuths), bool))
                    self.assertAlmostEqual(found["average"], decibels(np.mean(power)))
                    self.assertAlmostEqual(found["median"], decibels(np.median(power)))
        # One azimuth on its own counts as much as one of the sector.
        azimuths, power = np.append(np.arange(0.0, 31.0, 5.0), 180.0), np.append(np.ones(7), 9.0)
        self.assertAlmostEqual(range_statistics(azimuths, power, np.ones(8, bool))["average"], decibels(2.0))

    def test_a_look_stored_twice_beside_a_hole(self):
        # A nose sector and the tail look, stored at -180 and at 180 or only once.
        nose = np.arange(-60.0, 61.0, 5.0)
        for tail in ([-180.0], [180.0], [-180.0, 180.0]):
            azimuths = np.sort(np.append(nose, tail))
            power = np.where(np.abs(azimuths) == 180.0, 100.0, 1.0)
            found = range_statistics(azimuths, power, np.ones(len(azimuths), bool))
            self.assertAlmostEqual(found["average"], decibels((25.0 + 100.0) / 26.0))
            found = range_statistics(azimuths, power, within_angles(azimuths, 135.0, 225.0))
            self.assertAlmostEqual(found["average"], 20.0)
        # Two looks close together are a sector of their own.
        azimuths, power = np.array([10.0, 11.0, 60.0, 61.0]), np.array([1.0, 2.0, 3.0, 6.0])
        self.check(range_statistics(azimuths, power, np.ones(4, bool)), power, 61.0)

    def test_a_compared_file_counts_where_the_vehicle_was_built(self):
        app = QApplication.instance() or QApplication([])
        page = ResponseComparison()
        self.addCleanup(app.processEvents)
        self.addCleanup(page.deleteLater)

        def averages(built, stored):
            curves = [(WHOLE, "Whole vehicle", built, pattern(built)[None]),
                      (("variant", "other"), "other", stored, pattern(stored)[None])]
            page._last_result = dict(axes=(built, None, None, None), curves=curves, errors=[])
            page._collect(True)
            return [row["statistics"] and row["statistics"]["average"] for row in page._rows]

        def pattern(azimuths):
            return 10.0 * np.cos(np.radians(azimuths) / 2.0) ** 20 + 0.1

        turn, fine = np.arange(0.0, 360.0, 5.0), np.arange(-180.0, 181.0)
        near_the_nose = np.unique(np.concatenate((turn, np.arange(0.0, 30.0, 0.5), np.arange(330.0, 360.0, 0.5))))
        # The same pattern with other azimuths gives the same average.
        for built, stored in ((turn, near_the_nose), (turn, fine), (np.arange(0.0, 61.0, 5.0), fine),
                              (np.array([0.0]), fine), (np.array([0.0, 180.0]), fine)):
            vehicle, other = averages(built, stored)
            self.assertAlmostEqual(other, vehicle)
        for step in (0.7, 7.0):
            vehicle, other = averages(turn, np.arange(0.0, 360.0, step))
            self.assertAlmostEqual(other, vehicle, delta=0.01)
        # Looks where the vehicle has none do not count, whatever they hold.
        vehicle, other = averages(np.arange(90.0, 121.0, 5.0), np.arange(0.0, 360.0, 0.7))
        self.assertAlmostEqual(other, vehicle, delta=0.2)
        self.assertIsNone(averages(np.array([0.0]), np.array([10.0, 20.0]))[1])

    def test_the_body_row_of_a_fine_sweep_takes_little_memory(self):
        app = QApplication.instance() or QApplication([])
        page = ResponseComparison()
        self.addCleanup(app.processEvents)
        self.addCleanup(page.deleteLater)
        stored = np.arange(14_400) / 40.0
        built = stored[::2]
        page._last_result = dict(axes=(built, None, None, None), errors=[], curves=[
            (WHOLE, "Whole vehicle", built, np.ones((1, 7_200))), (BODY, "Body", stored, 10.0 ** (np.arange(14_400) % 2)[None])])
        tracemalloc.start()
        self.addCleanup(tracemalloc.stop)
        page._collect(True)
        self.assertLess(tracemalloc.get_traced_memory()[1], 50e6)
        np.testing.assert_array_equal(page._rows[1]["azimuths"], built)
        self.assertAlmostEqual(page._rows[1]["statistics"]["average"], 0.0)

    def test_unknown_and_empty_samples(self):
        azimuths, power = np.arange(4.0), np.array([np.nan, 1.0, 3.0, 0.0])
        found = range_statistics(azimuths, power, np.ones(4, bool))
        self.assertAlmostEqual(found["average"], decibels(4.0 / 3.0))
        self.assertIsNone(range_statistics(azimuths, power, np.zeros(4, bool)))
        nothing = range_statistics(azimuths, np.zeros(4), np.ones(4, bool))
        self.assertEqual((nothing["peak"], nothing["average"]), (-np.inf, -np.inf))

    def test_the_strongest_parts_of_each_cut_are_drawn(self):
        app = QApplication.instance() or QApplication([])
        page = ResponseComparison()
        self.addCleanup(app.processEvents)
        self.addCleanup(page.deleteLater)
        azimuths = np.arange(0.0, 360.0, 45.0)

        def show(**strengths):
            fields = [(("point", name), np.full((1, 8), value, complex)) for name, value in strengths.items()]
            power = 4 * np.pi * np.abs(sum(field for _key, field in fields)) ** 2
            page._show(dict(
                axes=(azimuths, np.zeros(1), np.ones(1), np.array(["VV"])), selected=(1.0, 0.0, "VV"),
                cuts=[(1.0, 0.0)], curves=[(WHOLE, "Whole vehicle", azimuths, power)], errors=[],
                shares=dict(azimuths=azimuths, fields=fields)))
            return [row["label"] for row in page._rows[1:]], {row["label"] for row in page._rows[1:] if row["shown"]}

        self.assertEqual(show(a=4, b=3, c=2, d=1), (["a", "b", "c", "d"], {"a", "b", "c"}))
        self.assertEqual(show(a=1, b=2, c=3, d=4), (["d", "c", "b", "a"], {"b", "c", "d"}))
        # A check mark set by hand stays, whatever the strengths.
        page.table.item(4, 0).setCheckState(Qt.Checked)
        page.table.item(1, 0).setCheckState(Qt.Unchecked)
        self.assertEqual(show(a=1, b=2, c=3, d=4)[1], {"a", "b", "c"})
        self.assertEqual(show(a=1, b=4, c=2, d=5)[1], {"a", "b", "c"})


def slab(low, high):
    """The top and bottom of a box, as triangles."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    faces = [[[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]] for z in (z0, z1)]
    return np.array([[face[k] for k in corners] for face in faces for corners in ((0, 1, 2), (0, 2, 3))], float)


class ScenePicking(unittest.TestCase):
    """What a click in the 3-D view is on."""

    def test_the_front_triangle_under_the_pointer(self):
        from GRIM_Backend.assembly.scene_picking import surface_depth
        near = [[0, 0, 1.0], [10, 0, 1.0], [0, 10, 3.0]]
        far = [[0, 0, 5.0], [10, 0, 5.0], [0, 10, 5.0]]
        edge_on = [[0, 0, 0.0], [5, 5, 0.0], [10, 10, 0.0]]
        for order in ([near, far, edge_on], [far, edge_on, near], [near[::-1], far]):
            self.assertAlmostEqual(surface_depth(order, (2, 5)), 2.0)
        self.assertIsNone(surface_depth([near, far], (8, 8)))

    def test_distance_to_a_path(self):
        from GRIM_Backend.assembly.scene_picking import nearest_on_path
        path = [[0, 0, 0], [10, 0, 0], [10, 10, 2]]
        for pointer, distance, depth in (((5, 3), 3, 0), ((13, 5), 3, 1), ((-3, -4), 5, 0), ((10, 0), 0, 0)):
            np.testing.assert_allclose(nearest_on_path(path, np.array(pointer, float)), (distance, depth))
        self.assertAlmostEqual(nearest_on_path([[1, 1, 0], [1, 1, 0]], np.array([4.0, 5.0]))[0], 5)

    def test_outline_keeps_open_and_sharp_edges(self):
        from GRIM_Backend.assembly.scene_picking import outline

        def edges(triangles):
            return {tuple(sorted(map(tuple, np.round(edge, 6)))) for edge in outline(triangles)}

        a, b, c, d = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 1.0, 0.0), (0.0, 1.0, 0.0)
        rim = {tuple(sorted(edge)) for edge in ((a, b), (b, c), (c, d), (d, a))}
        # The diagonal of a flat square goes, whichever way around its corners are.
        self.assertEqual(edges([(a, b, c), (a, c, d)]), rim)
        self.assertEqual(edges([(a, b, c), (d, c, a)]), rim)
        # A thin trailing edge stays: its faces turn back on themselves.
        above, below = (0.5, 1.0, 0.02), (0.5, 1.0, -0.02)
        for wedge in ([(a, b, above), (a, b, below)], [(a, b, above), (b, a, below)]):
            self.assertIn((a, b), edges(wedge))
        self.assertEqual(len(outline([(a, a, b)])), 0)

    def scene(self, **parts):
        """A shown workspace with a drawn plan, and pick(point) at a 3-D point."""
        from GRIM_Backend.assembly.scene_picking import on_screen
        from GRIM_Backend.assembly.workspace import AssemblyWorkspace
        app = QApplication.instance() or QApplication([])
        workspace = AssemblyWorkspace()
        self.addCleanup(app.processEvents)
        self.addCleanup(workspace.deleteLater)
        points, lines = parts.get("point_locations_cad_m", {}), parts.get("line_paths_cad_m", {})
        each = lambda vector: {name: np.tile(np.array(vector, float), (len(at), 1)) for name, at in points.items()}
        plan = dict(surface_triangles_cad_m=slab((-0.2, -1, -0.1), (0.2, 1, 0.1)), body_profile_rho_z_m=None,
                    point_locations_cad_m=points, line_paths_cad_m=lines, ring_paths_cad_m={},
                    point_placement_ids={name: tuple(f"{name} {i}" for i in range(len(at))) for name, at in points.items()},
                    point_normals_cad=each([0, 0, 1]), point_roll_references_cad=each([1, 0, 0]),
                    line_endpoint_normals_cad={name: {line: np.tile([0.0, 0.0, 1.0], (len(path) - 1, 2, 1))
                                                      for line, path in paths.items()} for name, paths in lines.items()},
                    preview_stage="input")
        workspace.load_feature_preview(SimpleNamespace(**{**plan, **parts}))
        canvas = workspace.scene_canvas

        def pick(point, offset=0.0):
            x, y, _depth = on_screen(canvas.axes, [point])[0]
            return workspace._part_at(x + offset, y)
        return workspace, canvas, pick

    def test_the_names_of_the_axes_keep_off_the_numbers(self):
        """Along a slender body, from any side and in any size of the window."""
        from matplotlib.path import Path as Outline
        from matplotlib.text import Text
        from matplotlib.transforms import Affine2D
        workspace, canvas, _pick = self.scene(surface_triangles_cad_m=slab((-0.13, -1.4, -0.13), (0.13, 1.4, 0.13)))
        drawn, draw = [], Text.draw

        def outline(text, renderer):
            middle, angle = text.get_window_extent(renderer).get_points().mean(axis=0), text.get_rotation()
            text.set_rotation(0.0)
            width, height = 0.5 * text.get_window_extent(renderer).size
            text.set_rotation(angle)
            corners = [[-width, -height], [width, -height], [width, height], [-width, height], [-width, -height]]
            return Outline(Affine2D().rotate_deg(angle).translate(*middle).transform(corners))

        def kept(text, renderer, *args, **kwargs):
            if text.get_text():
                drawn.append((text.get_text(), outline(text, renderer)))
            return draw(text, renderer, *args, **kwargs)

        names = ["x (in)", "y (in)", "z (in)"]
        for size in (1100, 760), (640, 480):
            workspace.resize(*size)
            for view in ((elev, azim) for elev in (10.0, 24.0, 60.0) for azim in (-150.0, -58.0, -20.0, 35.0, 120.0)):
                canvas.axes.view_init(*view)
                drawn.clear()
                with mock.patch.object(Text, "draw", kept):
                    canvas.draw()
                self.assertEqual(sorted(name for name, _shape in drawn if name in names), names)
                self.assertGreaterEqual(len(drawn), 9)
                over = [(name, number) for name, shape in drawn if name in names for number, other in drawn
                        if other is not shape and shape.intersects_path(other)]
                self.assertEqual(over, [], (size, view))

    def test_what_is_drawn_on_top_is_picked(self):
        workspace, canvas, pick = self.scene(
            point_locations_cad_m={"rivet": np.array([[0.6, 0, 0.61], [0.0, 0.3, 0.1]])},
            point_placement_ids={"rivet": ("r1", "r2")},
            line_paths_cad_m={"gap": {"left": np.array([[-0.1, -0.9, 0.1], [-0.1, 0.0, 0.1]]),
                                      "right": np.array([[0.1, -0.9, 0.1], [0.1, 0.0, 0.1]])}})
        for elevation in (85, -85):
            canvas.axes.view_init(elev=elevation, azim=-90)
            self.assertEqual(pick([0.6, 0, 0.61]), ("point", "rivet", "r1"))
            self.assertEqual(pick([0.0, 0.3, 0.1]), ("point", "rivet", "r2"))
            self.assertEqual(pick([0.1, -0.7, 0.1]), ("line", "gap", "right"))
            self.assertEqual(pick([0.0, -0.8, 0.1]), ("body", "", ""))
            self.assertIsNone(pick([0.9, 0.9, 0.0]))
        # A click may miss a point by a few pixels, and a hidden part is not there.
        canvas.axes.view_init(elev=85, azim=-90)
        reach = 8.0 * canvas.device_pixel_ratio
        self.assertEqual(pick([0.0, 0.3, 0.1], 0.9 * reach)[0], "point")
        self.assertEqual(pick([0.0, 0.3, 0.1], 1.1 * reach)[0], "body")
        canvas.set_group_visible("feature-assembly/points/rivet", False)
        self.assertEqual(pick([0.0, 0.3, 0.1]), ("body", "", ""))
        self.assertIsNone(pick([0.6, 0, 0.61]))

    def test_of_two_that_lie_over_each_other_the_front_one_is_picked(self):
        """Whichever comes first in the CSV: a point on the top and one on the bottom, and two lines."""
        for sides in ((-0.1, 0.1), (0.1, -0.1)):
            names = tuple("lower" if z < 0 else "upper" for z in sides)
            _workspace, canvas, pick = self.scene(
                point_locations_cad_m={"rivet": np.array([[0.0, 0.3, z] for z in sides])},
                point_placement_ids={"rivet": names},
                line_paths_cad_m={"gap": {name: np.array([[-0.1, -0.9, z], [-0.1, 0.0, z]])
                                          for name, z in zip(names, sides)}})
            for elevation, front in ((90, "upper"), (-90, "lower")):
                with self.subTest(csv=names, seen_from=elevation):
                    canvas.axes.view_init(elev=elevation, azim=-90)
                    self.assertEqual(pick([0.0, 0.3, 0.1]), ("point", "rivet", front))
                    self.assertEqual(pick([-0.1, -0.5, 0.1]), ("line", "gap", front))

    def test_the_wheel_zooms_about_the_pointer(self):
        from matplotlib.backend_bases import MouseEvent
        from GRIM_Backend.assembly.scene_picking import on_screen
        _workspace, canvas, _pick = self.scene()

        def turn(steps, pointer):
            canvas.callbacks.process("scroll_event", MouseEvent("scroll_event", canvas, *pointer, step=steps))

        spot = np.mean(canvas._limits(), axis=1) + [0.15, -0.6, 0.0]
        fitted = canvas._limits()
        x, y, _depth = on_screen(canvas.axes, [spot])[0]
        turn(2, (x, y))
        now = canvas._limits()
        np.testing.assert_allclose(np.ptp(now, axis=1), 0.85**2 * np.ptp(fitted, axis=1), rtol=1e-9)
        # (the event itself carries whole pixels)
        np.testing.assert_allclose(on_screen(canvas.axes, [spot])[0, :2], [x, y], atol=0.5)
        turn(-2, (x, y))
        np.testing.assert_allclose(canvas._limits(), fitted, atol=1e-9)
        # It stops before the view turns into nothing.
        for steps, low, high in ((4, 1e-5, 1e-2), (-4, 10, 200)):
            for _ in range(60):
                turn(steps, (x, y))
            self.assertTrue(low < np.ptp(canvas._limits()[1]) < high)
        # From too far out, for a vehicle that has become smaller, it still gets back.
        canvas.fit_bounds([[-500, -500, -500], [500, 500, 500]])
        turn(1, (x, y))
        self.assertLess(np.ptp(canvas._limits()[1]), 900 * 1.12)
        canvas.fit_visible()
        np.testing.assert_allclose(canvas._limits(), fitted)
        # A trackpad also reports pixels; those are not steps of a wheel.
        middle = QPointF(canvas.rect().center())
        QApplication.sendEvent(canvas, QWheelEvent(
            middle, QPointF(canvas.mapToGlobal(middle)), QPoint(0, 60), QPoint(0, 120),
            Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
        np.testing.assert_allclose(np.ptp(canvas._limits(), axis=1), 0.85 * np.ptp(fitted, axis=1))

    def test_surfaces_hide_each_other(self):
        _workspace, canvas, _pick = self.scene()
        # A second one passes below the body.
        canvas.model.add_body_triangles("across", slab((-1, 0.7, -0.5), (1, 0.8, -0.49)), color="#34d399", solid=True)
        from GRIM_Backend.assembly.scene_picking import on_screen

        def drawn(point):
            """What the picture shows at a 3-D point: the body is gray, the other one is green."""
            x, y, _depth = on_screen(canvas.axes, [point])[0]
            picture = np.asarray(canvas.buffer_rgba())[::-1]
            red, green, _blue, _alpha = map(int, picture[int(y), int(x)])
            return "across" if green > 2 * red else "body"

        for elevation, front in ((85, "body"), (-85, "across")):
            canvas.axes.view_init(elev=elevation, azim=-90)
            canvas.draw()
            self.assertEqual(drawn([0.0, 0.75, -0.495]), front)
            self.assertEqual(drawn([0.8, 0.75, -0.495]), "across")
        # Without the body, the one below it shows.
        canvas.axes.view_init(elev=85, azim=-90)
        canvas.set_group_visible("feature-assembly/body", False)
        canvas.draw()
        self.assertEqual(drawn([0.0, 0.75, -0.495]), "across")

    def test_the_drawing_of_the_body_is_worked_out_once(self):
        """Ahead of the window, however often the vehicle is drawn after that."""
        body = box((0.4, 2.0, 0.2))
        skin_view._drawings.clear()
        panel_module._drawn_ahead(SimpleNamespace(surface_triangles_cad_m=body))
        with mock.patch.object(skin_view, "for_the_view", wraps=skin_view.for_the_view) as worked_out:
            for _ in range(3):
                _workspace, canvas, _pick = self.scene(surface_triangles_cad_m=body)
        self.assertEqual(worked_out.call_count, 0)
        shown = canvas.model.group("feature-assembly/body").geometry
        self.assertLessEqual(np.linalg.norm(shown - shown[:, [1, 2, 0]], axis=2).max(), 2.0 / 16)

    def test_features_on_the_far_side_are_faint(self):
        paths = {"top": np.array([[0, -0.5, 0.1], [0, 0.0, 0.1], [0, 0.5, 0.1]]),
                 "bottom": np.array([[0, -0.5, -0.1], [0, 0.5, -0.1]])}
        up = np.array([0.0, 0.0, 1.0])
        _workspace, canvas, _pick = self.scene(
            point_locations_cad_m={"rivet": np.array([[0.1, 0, 0.1], [0.1, 0, -0.1]])},
            point_normals_cad={"rivet": np.array([up, -up])}, point_roll_references_cad={"rivet": np.eye(3)[[0, 0]]},
            line_paths_cad_m={"gap": paths},
            line_endpoint_normals_cad={"gap": {"top": np.tile(up, (2, 2, 1)), "bottom": np.tile(-up, (1, 2, 1))}})
        canvas.set_orientation_vectors_visible(False)
        faint = lambda group: canvas._artists[f"feature-assembly/{group}"].get_edgecolor()[:, 3] < 0.5
        for elevation, lines in ((60, [True, False, False]), (-60, [True, True, False])):
            canvas.axes.view_init(elev=elevation, azim=-90)
            canvas.draw()
            self.assertEqual(faint("lines/gap").tolist(), lines)        # the far ones first, below the others
            self.assertEqual(faint("points/rivet").tolist(), [True, False])
        canvas.set_group_visible("feature-assembly/body", False)
        canvas.draw()
        self.assertFalse(faint("lines/gap").any() or faint("points/rivet").any())

    def test_the_theme_that_is_in_use_decides_the_colors_of_the_scene(self):
        """The arrows, and the mark on the drawing's right side."""
        from matplotlib.colors import to_hex
        from GRIM_Backend.ui.palette import APPLICATION_PALETTES
        up = np.array([0.0, 0.0, 1.0])
        workspace, canvas, _pick = self.scene(
            point_locations_cad_m={"rivet": np.array([[0.1, 0, 0.1]])}, point_normals_cad={"rivet": up[None]},
            point_roll_references_cad={"rivet": np.eye(3)[[0]]},
            line_paths_cad_m={"gap": {"top": np.array([[0, -0.5, 0.1], [0, 0.5, 0.1]])}},
            line_endpoint_normals_cad={"gap": {"top": np.tile(up, (1, 2, 1))}})
        canvas.set_orientation_vectors_visible(True)
        table = LineTable()
        self.addCleanup(table.deleteLater)
        for name in ("Windows Classic", "Dark", "Neutral Dark", "Colorful", "Windows Classic"):
            palette = APPLICATION_PALETTES[name]
            workspace.apply_application_palette(palette)
            with self.subTest(name):
                arrows = [to_hex(artist.get_edgecolor()[0]) for part in ("points/rivet", "lines/gap")
                          for artist in canvas._artists[f"feature-assembly/{part}"][1:]]
                self.assertEqual(len(arrows), 5)
                table.set_lines([("gap", [[0, 0, 0], [0, 1, 0]], [[0, 0, 1]] * 2)], "inches")
                mark = table.horizontalHeaderItem(3).icon().pixmap(12, 12).toImage().pixelColor(6, 6).name()
                self.assertEqual(mark, arrows[4])       # the arrow across the line
                for color in arrows:
                    self.assertEqual(response_comparison._readable(color, palette["panel_bg"], 4.5), color)

    def test_a_drag_draws_the_vehicle_faster_and_a_click_does_not(self):
        from matplotlib.backend_bases import MouseEvent
        z = np.linspace(-1, 1, 101)
        profile = np.column_stack((0.3 * np.sqrt(1 - z**2), z))
        _workspace, canvas, _pick = self.scene(
            surface_triangles_cad_m=None, body_profile_rho_z_m=profile)
        body, clicks, skin = canvas.model.group("feature-assembly/body"), [], canvas._skin
        full = body.display_count
        self.assertGreater(full, 4000)
        canvas.clicked.connect(lambda *click: clicks.append(click))
        middle = np.floor((canvas.axes.bbox.min + canvas.axes.bbox.max) / 2)

        def mouse(kind, moved=0, **options):
            canvas.callbacks.process(kind, MouseEvent(kind, canvas, middle[0] + moved, middle[1], **options))

        mouse("button_press_event", button=1)
        mouse("motion_notify_event", 2)
        self.assertTrue(skin.smooth)
        mouse("button_release_event", 2, button=1)
        self.assertEqual(clicks, [(*middle, False)])
        mouse("button_press_event", button=1)
        mouse("motion_notify_event", 40)
        self.assertEqual((skin.smooth, body.display_count), (False, full))
        mouse("button_release_event", 40, button=1)
        self.assertEqual((skin.smooth, len(clicks)), (True, 1))
        # Fewer triangles are drawn while it is dragged as a wireframe. They too leave no holes.
        canvas.model.set_surface_detail("feature-assembly/body", 4000)
        self.assertTrue(2000 < body.display_count <= 4000, body.display_count)
        self.assertGreater(np.mean(body.style["closed"]), 0.95)
        self.assertEqual(len(body.style["closed"]), body.display_count)
        canvas.model.set_surface_detail("feature-assembly/body", None)
        self.assertEqual(body.display_count, full)
        # The release after a double click is not another click, nor is the right button.
        mouse("button_press_event", button=1, dblclick=True)
        mouse("button_release_event", button=1)
        mouse("button_press_event", button=3)
        mouse("button_release_event", button=3)
        self.assertEqual(clicks[1:], [(*middle, True)])


class PanelGuidance(BuildFiles):
    """What the tab says and draws while a vehicle is being put together."""

    def setUp(self):
        super().setUp()
        from GRIM_Backend.assembly.panel import FeatureAssemblyPanel
        from GRIM_Backend.assembly.workspace import AssemblyWorkspace

        self.app = QApplication.instance() or QApplication([])
        letters = QFontMetrics(self.app.font())
        if letters.horizontalAdvance("i") == letters.horizontalAdvance("W"):
            # Windows gives Qt no fonts without a screen. Each letter is a wide box then.
            QFontDatabase.addApplicationFont(str(Path(get_data_path(), "fonts", "ttf", "DejaVuSans.ttf")))
        self.workspace, self.panel = AssemblyWorkspace(), FeatureAssemblyPanel()
        self.workspace.set_feature_controls(self.panel)
        self.panel.set_service(workflow)
        self.panel._draft_path = self.dir / "drafts" / "vehicle.assembly.json"
        self.panel.preview_ready.connect(self.workspace.load_feature_preview)
        self.panel.preview_stale.connect(self.workspace.mark_preview_stale)
        self.results = self.workspace.response_comparison
        self.panel.comparison_ready.connect(self.results.set_outputs)
        self.addCleanup(self.app.processEvents)
        self.addCleanup(self.workspace.deleteLater)
        opened = []             # windows that no test answers: they would wait forever

        def unanswered(dialog):
            opened.append(f"{type(dialog).__name__}: {dialog.windowTitle()}")
            return QDialog.DialogCode.Rejected

        patch = mock.patch.object(QDialog, "exec", unanswered)
        patch.start()
        self.addCleanup(lambda: self.assertEqual(opened, []))
        self.addCleanup(patch.stop)

    def wait(self, other_thread=lambda: None):
        end, quiet = time.time() + 30, 0
        while quiet < 30 and time.time() < end:
            self.app.processEvents()
            busy = (self.panel.job_is_running() or self.panel._geometry_preview_timer.isActive()
                    or self.results._thread is not None or other_thread() is not None)
            quiet = 0 if busy else quiet + 1
            time.sleep(0.005)

    def pick(self, picker, path):
        picker.set_path(str(path))
        picker.editing_finished.emit()
        self.wait()

    def units(self, combo, units="meters"):
        combo.setCurrentIndex(combo.findData(units))
        self.wait()

    def body_and_mesh(self):
        self.pick(self.panel.base_picker, self.body("body.grim", np.arange(0.0, 360.0, 30.0)))
        self.pick(self.panel.surface_picker, self.dir / "box.stl")
        self.units(self.panel.surface_units)

    def parts(self):
        """{(kind, name): (placed, response, used, problem)} as listed."""
        return {part.key: (part.placed, part.response, part.used, part.problem)
                for part in self.panel.vehicle_parts()}

    def set_checked(self, name, state):
        row = [part.name for part in self.panel.vehicle_parts()].index(name)
        self.panel.parts_table.item(row, 0).setCheckState(state)
        self.wait()

    @property
    def next_step(self): return self.panel.next_step_label.text()

    @property
    def canvas(self): return self.workspace.scene_canvas

    def solved(self, name, triangles=None, **options):
        """A body that the PO solver wrote, as its tab hands it over."""
        mesh = self.dir / f"{name}.stl"
        write_stl(mesh, box() if triangles is None else triangles)
        made = mesh_estimate.estimate_body_from_mesh(str(mesh), units="meters", **{**dict(
            frequencies_ghz=(3.0,), azimuths_deg=np.arange(0.0, 360.0, 30.0), elevations_deg=(0.0,),
            output_grim=str(self.dir / f"{name}_po.grim")), **options})
        return dict(response=made["output"], mesh=str(mesh), units="meters", flip_normals=False)

    def test_shows_which_way_the_normals_of_the_mesh_point(self):
        """Blue is a side that they point away from, seen from outside. Flip mesh normals changes it at once."""
        from GRIM_Backend.ui.palette import APPLICATION_PALETTES
        panel, canvas = self.panel, self.canvas
        self.assertFalse(panel.mesh_normals.isEnabled())            # there is no mesh yet
        self.body_and_mesh()

        def seen():
            """The share of the view that is blue, and the share that is red."""
            canvas.draw()
            red, green, blue = np.moveaxis(np.asarray(canvas.buffer_rgba())[..., :3].astype(int), -1, 0)
            return [float(np.mean(each)) for each in ((blue > red + 60) & (green > red + 20), (red > blue + 60) & (red > green + 60))]

        plain = seen()
        panel.mesh_normals.click()
        blue, red = seen()
        self.assertGreater(blue, plain[0] + 0.02)
        self.assertLess(red, 0.005)                                 # that is the key
        # The box is closed, so a flip would do nothing.
        self.assertEqual((panel.flip_normals.text(), panel.flip_normals.isEnabled()),
                         ("Flip mesh normals (not needed: the mesh is closed)", False))
        # Without its lower side, and drawn from inside.
        write_stl(self.dir / "open.stl", box()[2:, ::-1])
        self.pick(panel.surface_picker, self.dir / "open.stl")
        self.assertEqual((panel.flip_normals.text(), panel.flip_normals.isEnabled()), ("Flip mesh normals", True))
        blue, red = seen()
        self.assertGreater(red, 0.02)
        self.assertLess(blue, 0.005)
        arrows = lambda: len(canvas._artists["feature-assembly/body"][0].get_segments())
        self.assertEqual(arrows(), 0)                               # they are inside the body
        panel.mesh_normals.click()
        self.assertLess(max(seen()), 0.005)
        panel.flip_normals.click()                                  # shows them too
        self.assertTrue(panel.mesh_normals.isChecked())
        for _ in range(2):                                          # at once, and drawn anew
            blue, red = seen()
            self.assertGreater(blue, 0.02)
            self.assertLess(red, 0.005)
            self.assertGreater(arrows(), 5)
            self.wait()
        # The build goes by the same normals: they point out of the body.
        surface = panel._body_skin().surface
        self.assertTrue(np.all(np.einsum("ij,ij->i", surface.face_normals, surface.centroids) > 0.0))
        for theme in ("Windows Classic", "Dark"):
            canvas.apply_theme(APPLICATION_PALETTES[theme])
            self.assertGreater(seen()[0], 0.02)
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            panel.clear_all()
        self.assertFalse(panel.mesh_normals.isChecked() or panel.flip_normals.isChecked())
        self.assertIsNone(canvas._normals_key)

    def test_the_normals_of_solids_that_share_a_face(self):
        """The second is a mirror image, drawn inside out. The build turns it right by itself, and so does the view."""
        from GRIM_Backend.assembly.skin_view import for_the_view
        image = box() * [-1.0, 1.0, 1.0] + [0.4, 0.0, 0.0]
        for name, beside in (("one inside out", image), ("both right", image[:, ::-1])):
            mesh = np.concatenate([box(), beside])
            with self.subTest(name):
                (shown, closed, normal), = for_the_view(mesh, np.zeros(len(mesh), int), 1)
                between = np.all(np.isclose(shown[:, :, 0], 0.2), axis=1)
                self.assertTrue(between.any() and closed[~between].all())
                self.assertEqual(set(normal.tolist()), {1})         # blue, and nothing to flip
                self.assertTrue(np.all(TriangleSurface(mesh).open_piece < 0))

    def test_a_saved_vehicle_without_points_is_drawn_when_it_is_opened(self):
        panel, saved = self.panel, self.dir / "body_only.json"
        self.body_and_mesh()
        panel.save_recipe_path(saved)
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            panel.clear_all()
        self.wait()
        self.assertNotIn("feature-assembly/body", self.canvas._artists)
        panel.load_recipe_path(saved)
        self.wait()
        self.assertIn("feature-assembly/body", self.canvas._artists)

    def test_leaves_checks_and_options_again(self):
        panel = self.panel
        self.body_and_mesh()
        self.latches("bolts.csv")
        write_latch(self.dir / "latch.grim")
        with self.part_dialogs({}):
            self.drop("bolts.csv", "latch.grim")
        part = panel._selected_part
        self.assertEqual(part[0], "point")
        self.assertFalse(panel.review_button.isChecked() or panel.back_button.isVisibleTo(panel))
        for leave in (panel.back_button, panel.review_button):
            with self.subTest(leave.text()):
                panel.review_button.click()
                self.assertEqual(panel._selected_part, ("review", ""))
                self.assertTrue(panel.review_button.isChecked() and panel.back_button.isVisibleTo(panel))
                self.assertFalse(panel.remove_part_button.isVisibleTo(panel))
                leave.click()
                self.assertEqual(panel._selected_part, part)
                self.assertFalse(panel.review_button.isChecked() or panel.back_button.isVisibleTo(panel))
        # A part that is gone by then is no way back.
        panel.review_button.click()
        panel._before_review = ("point", "gone")
        panel.back_button.click()
        self.assertEqual(panel._selected_part, part)

    def test_the_body_hides_parts_unless_the_vehicle_says_otherwise(self):
        panel = self.panel
        self.assertTrue(panel.shadow.isChecked() and FeatureAssemblyValues().shadow)
        self.body_and_mesh()
        panel.shadow.click()
        panel._pull_values()
        saved = self.dir / "seen.json"
        panel.save_recipe_path(saved)
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            panel.clear_all()
        self.assertTrue(panel.shadow.isChecked())
        panel.load_recipe_path(saved)
        self.wait()
        self.assertFalse(panel.shadow.isChecked())

    def test_the_example_builds_the_same_in_the_tab_and_in_a_script(self):
        source = Path(headless.__file__).parent / "example"
        files = ("rocket.grim", "rocket.stl", "fastener.grim", "fastener.csv", "seam.grim", "seam.csv")
        for name in files:
            shutil.copy(source / name, self.dir / name)
        with self.part_dialogs({}, {}):
            self.assertTrue(self.drop(*files))
        found = [(part.label, part.placed, part.problem) for part in self.panel.vehicle_parts()]
        self.assertEqual(found, [("Body (estimate)", "1", ""), ("Fastener", "12 points", ""), ("seam", "2 lines", "")])
        self.panel.show_part("line", "seam")
        self.panel.vehicle_feature_controls["line"]["slant"].click()
        self.assertEqual(self.next_step, "Ready to build.")
        self.panel._pull_values()
        self.panel.save_recipe_path(self.dir / "tab.assembly.json")

        script = runpy.run_path(str(source / "build_headless.py"))
        said = io.StringIO()
        with mock.patch.dict(script["main"].__globals__, OUTPUT=self.dir / "output" / "rocket_vehicle.grim"), \
                contextlib.redirect_stdout(said):
            script["main"]()
        self.assertIn("Added Fastener at 12 points of fastener.csv.\nAdded seam from seam.csv.\n", said.getvalue())
        output = self.dir / "output"
        self.assertEqual(sorted(path.name for path in output.glob("*.grim")), ["rocket_parts.grim", "rocket_vehicle.grim"])
        said = " ".join(prepare_recipe(output / "rocket_vehicle.assembly.json").validation_warnings)
        self.assertNotIn("correct slanted looks", said)
        tab = run_recipe(self.dir / "tab.assembly.json")
        np.testing.assert_array_equal(amplitude(load(tab.output_path)), amplitude(load(output / "rocket_vehicle.grim")))
        # The parts are there, and the tab opens what the script saved.
        self.assertGreater(np.abs(amplitude(load(output / "rocket_parts.grim"))).max(), 0.01)
        self.panel.load_recipe_path(output / "rocket_vehicle.assembly.json")
        self.wait()
        self.assertEqual([(part.label, part.placed, part.problem) for part in self.panel.vehicle_parts()], found)

    def test_takes_the_body_from_the_po_solver(self):
        panel, solved = self.panel, self.solved("pod")
        self.assertIn("or solve its mesh in the PO Solver or Full Wave tab", self.next_step)
        self.assertIn("solve its mesh in the PO Solver or Full Wave tab", panel.body_response_summary.text())
        # What was chosen for an earlier body does not carry over.
        panel.body_turn.setText("90")
        panel.study_fields["study_frequencies_ghz"].setText("9")
        self.assertTrue(panel.use_solved_body(solved))
        self.wait()
        self.assertEqual((panel.base_picker.path(), panel.surface_picker.path(), panel.surface_units.currentData()),
                         (solved["response"], solved["mesh"], "meters"))
        self.assertTrue(panel.shadow.isChecked())
        self.assertEqual((panel.body_turn.text(), panel.study_fields["study_frequencies_ghz"].text()), ("", ""))
        self.assertEqual(panel.vehicle_parts()[0].label, "Body (estimate)")
        self.assertIn("Solved by physical optics from the mesh pod.stl: bare metal, all bounces.\nFrequency: 3 GHz",
                      panel.body_response_summary.text())
        self.assertIn("Ready to build.", self.next_step)
        # The saved vehicle is marked too, here and in Results.
        panel.build_button.click()
        self.wait()
        self.assertIn("Done", self.next_step)
        self.assertIn("The vehicle is an estimate too", panel.record_notes_label.text())
        self.assertEqual(self.results._paths[0][1], "Body (estimate)")

    def test_tells_a_body_in_full_wave_from_an_estimate(self):
        panel = self.panel
        self.assertTrue(panel.use_solved_body(self.solved("pod", full_wave=True, frequencies_ghz=(0.5,))))
        self.wait()
        self.assertEqual(panel.vehicle_parts()[0].label, "Body (full wave)")
        self.assertIn("Solved from the mesh pod.stl: bare metal, full wave.", panel.body_response_summary.text())
        panel.build_button.click()
        self.wait()
        self.assertIn("Done", self.next_step)
        self.assertEqual(self.results._paths[0][1], "Body (full wave)")
        self.assertNotIn("estimate", panel.record_notes_label.text())

    def test_the_same_solved_body_again_keeps_what_was_entered(self):
        panel, solved = self.panel, self.solved("pod")
        controls = panel.body_turn, panel.study_fields["study_azimuths_deg"]
        entered = lambda: [control.text() for control in controls]

        def enter():
            for control, text in zip(controls, ("90", "0, 60")):
                control.setText(text)
                control.editingFinished.emit()

        for again, kept in ((solved, True), (dict(solved, mesh=""), True), (self.solved("other"), False)):
            with self.subTest(Path(again["response"]).name, mesh=again["mesh"]), mock.patch.object(
                    QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes) as asked:
                self.assertTrue(panel.use_solved_body(solved))
                enter()
                asked.reset_mock()
                self.assertTrue(panel.use_solved_body(again))
                self.wait()
                self.assertEqual(entered(), ["90", "0, 60"] if kept else ["", ""])
                self.assertEqual(asked.called, not kept)
        # Solved again for other looks, it keeps the ones that it still has.
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            self.assertTrue(panel.use_solved_body(solved))
        enter()
        panel.study_fields["study_frequencies_ghz"].setText("3")
        Path(solved["response"]).unlink()
        self.assertTrue(panel.use_solved_body(self.solved("pod", frequencies_ghz=(4.0,))))
        self.wait()
        self.assertEqual([*entered(), panel.study_fields["study_frequencies_ghz"].text()], ["90", "0, 60", ""])
        from GRIM_Backend.assembly.model import holds_samples
        for text, held in (("0, 60", True), ("-60, 0, 390", True), ("0:330:30", True), ("45", False), ("", True), ("x", False)):
            self.assertEqual(holds_samples(solved["response"], "azimuths", text), held, text)
        self.assertFalse(holds_samples(self.dir / "gone.grim", "azimuths", "0"))
        # Solved from another mesh, the turn does not hold for it.
        self.pick(panel.surface_picker, self.dir / "box.stl")
        self.assertTrue(panel.use_solved_body(solved))
        self.wait()
        self.assertEqual(entered(), ["", ""])

    def test_a_solved_body_brings_its_mesh(self):
        panel, solved = self.panel, self.solved("pod")
        entered = lambda: (panel.surface_picker.path(), panel.surface_units.currentData())
        self.pick(panel.base_picker, solved["response"])
        self.assertEqual(entered(), (solved["mesh"], "meters"))
        self.assertTrue(panel.shadow.isChecked())
        self.assertIn("Ready to build.", self.next_step)
        # Another mesh that is chosen for it stays, with the units that were entered.
        self.pick(panel.surface_picker, self.dir / "box.stl")
        self.units(panel.surface_units, "feet")
        self.assertEqual(entered(), (str(self.dir / "box.stl"), "feet"))
        # The one of the solve is known by its contents, wherever it is.
        elsewhere = self.dir / "elsewhere.stl"
        shutil.copy(solved["mesh"], elsewhere)
        self.pick(panel.surface_picker, elsewhere)
        self.assertEqual(entered(), (str(elsewhere), "meters"))
        # Not so a mesh of that name that has changed since, and nothing happens for a saved vehicle.
        write_stl(Path(solved["mesh"]), 2.0 * box())
        panel.clear_all()
        self.pick(panel.base_picker, solved["response"])
        self.assertEqual(entered(), ("", "inches"))
        self.assertIn("saves the body alone", self.next_step)
        saved = write_feature_assembly_recipe(
            panel.model.values, self.dir / "bare.assembly.json")
        shutil.copy(elsewhere, solved["mesh"])
        panel.load_recipe_path(saved)
        self.wait()
        self.assertEqual(entered(), ("", "inches"))

    def drop(self, *names, on=None):
        """Drop files on the 3-D view, or on a part in the list, with Shift held; whether the tab takes them.

        Explorer proposes to move them then, and would remove its own if that were accepted.
        """
        target, place = self.canvas, self.canvas.rect().center()
        if on is not None:
            table, row = self.panel.parts_table, [row[0].key for row in self.panel._shown_rows].index(on)
            if not self.workspace.isVisible():      # the list has hardly any height before
                self.workspace.resize(1200, 800)
                self.workspace.show()
                self.wait()
            table.scrollToItem(table.item(row, 1))
            target, place = table.viewport(), table.visualItemRect(table.item(row, 1)).center()
            self.assertEqual(self.panel.part_at(target.mapToGlobal(place)), on)
        dropped = QMimeData()
        dropped.setUrls([QUrl.fromLocalFile(str(self.dir / name)) for name in names])
        while not target.acceptDrops():         # as Qt does
            place, target = target.mapTo(target.parentWidget(), place), target.parentWidget()
        event = (Qt.DropAction.CopyAction | Qt.DropAction.MoveAction, dropped,
                 Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ShiftModifier)
        enter = QDragEnterEvent(place, *event)
        self.assertEqual(enter.proposedAction(), Qt.DropAction.MoveAction)
        QApplication.sendEvent(target, enter)
        if enter.isAccepted():
            done = QDropEvent(QPointF(place), *event)
            QApplication.sendEvent(target, done)
            self.assertEqual([each.dropAction() for each in (enter, done)], 2 * [Qt.DropAction.CopyAction])
            self.app.processEvents()
            self.wait()
        return enter.isAccepted()

    def test_files_that_can_only_be_moved_are_refused(self):
        response, dropped = self.body("body.grim", np.arange(0.0, 360.0, 30.0)), QMimeData()
        dropped.setUrls([QUrl.fromLocalFile(str(response))])
        for actions, taken in ((Qt.DropAction.MoveAction, False), (Qt.DropAction.CopyAction, True)):
            made = QDragEnterEvent(QPoint(9, 9), actions, dropped, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
            self.workspace.dragEnterEvent(made)
            self.assertEqual(made.isAccepted(), taken)

    @contextlib.contextmanager
    def answering(self, answer, until):
        """Press this button of a question once ``until()``; yields the questions."""
        asked, open_now = [], []

        def execute(question):
            self.assertEqual(open_now, [], "a second question opened over the first")
            open_now.append(question)
            asked.append(question.text() + " " + question.informativeText())
            end = time.time() + 30
            while not until() and time.time() < end:
                self.app.processEvents()
            for _ in range(20):
                self.app.processEvents()
            next(button for button in question.buttons() if button.text() == answer).click()
            open_now.pop()

        with mock.patch.object(QMessageBox, "exec", execute):
            yield asked

    def test_questions_about_dropped_files_wait_for_their_turn(self):
        """A preview begins or ends while a question is open. The files that follow wait, and none is lost."""
        panel = self.panel
        self.seam_csv()
        self.points_csv("rib.csv", [[-0.05, -0.2, 0.1], [-0.05, 0.3, 0.1]])
        write_point_response(self.dir / "button.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))
        self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        idle = lambda: not (panel.job_is_running() or panel._geometry_preview_timer.isActive())
        for answer, entries, wanted in (
                ("Line expansion", dict(response="seam.grim"), {"line": "rib"}),
                ("3-D part", dict(response="button.grim", name_edit="Rivet"), {"point": "Rivet"}), ("Cancel", None, {})):
            for state, until in (("ended", idle), ("runs", panel.job_is_running)):
                with self.subTest(answer, preview=state), self.part_dialogs(
                        *([entries] if entries else []), {}) as dialogs:
                    panel.clear_all()
                    self.wait()
                    # A preview goes on, or has just begun, as the question is answered.
                    begin = lambda: idle() and state == "runs" and panel._schedule_geometry_preview()
                    with self.answering(answer, lambda: begin() or until()) as asked:
                        self.drop("body.grim", "box.stl", "rib.csv", "seam.csv")
                    self.assertEqual((len(asked), asked[0].split("?")[0]), (1, "What are the points of rib.csv"))
                    self.assertEqual(dialogs, [
                        *([("rib.csv", "", "")] if entries else []), ("seam.csv", "seam.grim", "")])
                    self.assertEqual({key: part[1] for key, part in self.parts().items()}, {
                        ("body", ""): "body.grim", ("line", "seam"): "seam.grim",
                        **{key: entries["response"] for key in wanted.items()}})

    @contextlib.contextmanager
    def part_dialogs(self, *answers):
        """Answer each window for a part in turn with a dict of entries, or cancel it for None.

        Gives the files that each one started with; after its answer, what it asked to correct.
        """
        seen, answers = [], list(answers)

        def answer(dialog):
            self.addCleanup(dialog.deleteLater)
            dialog.show()
            seen.append(tuple(Path(picker.path()).name for picker in (dialog.csv, *dialog.pickers.values())))
            entries = answers.pop(0) if answers else None
            for name, entry in (entries or {}).items():
                field = dialog.pickers.get(name) or getattr(dialog, name)
                if name == "mirror":
                    field.box.setChecked(True)
                    field.axes[entry].click()
                elif name == "stand_up":
                    field.box.setChecked(entry)
                elif name in ("flip", "slant", "onto_surface"):
                    field.setChecked(entry)
                elif name == "name_edit":
                    field.setText(entry)
                else:
                    field.set_path(str(self.dir / entry))
                    field.editing_finished.emit()
            if entries is not None:
                dialog.accept()
                if dialog.isVisible():
                    seen.append(dialog.problem.text())
            dialog.hide()

        with mock.patch.object(LineDialog, "exec", answer), mock.patch.object(SolidDialog, "exec", answer):
            yield seen

    def points_csv(self, name, *lines, columns="x,y,z"):
        """A CSV of points; each line is a list of points, or (its name, the points)."""
        text = [columns if not isinstance(lines[0], tuple) else "line," + columns]
        for line in lines:
            named, points = line if isinstance(line, tuple) else (None, line)
            text += [",".join(([] if named is None else [named]) + [f"{value:.10g}" for value in point]) for point in points]
        (self.dir / name).write_text("\n".join(text) + "\n")
        return self.dir / name

    def add_seam(self):
        """A line part with the lines of ``lines.csv``, in meters. It needs no mesh for its outward directions."""
        self.units(self.panel.coordinate_units)
        self.seam_csv()
        self.panel.add_line(dict(points_csv=str(self.dir / "seam.csv"), response=str(self.dir / "seam.grim"),
                                 without_gap="", name="seam", mirror=False, flip_drawing=False, onto_surface=False))
        self.wait()

    def add_button(self, place=(0.05, 0.1, 0.1), outward=(0, 0, 1)):
        """A 3-D part with its one copy at this place; the CSV gives all directions."""
        along = (1, 0, 0) if outward[2] else (0, 0, 1)
        write_points(self.dir / "buttons.csv", [["button1", "button", *place, *outward, *along]])
        write_point_response(self.dir / "button.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))
        self.units(self.panel.coordinate_units)
        self.panel.add_copies(str(self.dir / "button.grim"), str(self.dir / "buttons.csv"), "button")
        self.wait()

    def seam_csv(self, name="seam.csv"):
        return self.points_csv(
            name, ("top", [[0.05, -0.2, 0.1, 0, 0, 1], [0.05, 0.3, 0.1, 0, 0, 1]]),
            ("side", [[-0.2, 0.1, -0.05, -1, 0, 0], [-0.2, 0.3, 0.05, -1, 0, 0]]), columns="x,y,z,nx,ny,nz")

    # Around a door in the top of the box, clockwise from outside.
    DOOR = [[-0.05, -0.2, 0.1], [-0.05, 0.25, 0.1], [0.1, 0.25, 0.1], [0.1, -0.2, 0.1], [-0.05, -0.2, 0.1]]

    def line_rows(self):
        """The lines of the vehicle: {id: [(start, end, normal), ...]}."""
        rows = {}
        with open(self.panel.model.values.line_locations_csv, newline="") as stream:
            for row in csv.DictReader(stream):
                rows.setdefault(row["line_id"], []).append(tuple(
                    [round(float(row[name]), 6) for name in names.split()]
                    for names in ("x1 y1 z1", "x2 y2 z2", "n1x n1y n1z")))
        return rows

    def test_a_line_is_added_from_a_csv_and_a_2d_file(self):
        """A CSV of points and a response; one that is not subtracted yet needs the other solve too."""
        panel, angles = self.panel, np.arange(0.0, 181.0, 5.0)
        clean = np.exp(0.3j * np.radians(angles))[:, None]
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        added = amplitude(load(self.dir / "seam.grim"))[:, 0, 0]
        for name, extra in (("panel.grim", 0.0), ("panel_with_gap.grim", 1.0)):
            write_line_response(self.dir / name, angles, [3.0], clean + extra * added[:, 1:],
                                clean + extra * added[:, :1])
            self.rewrite(self.dir / name, name, lambda payload: payload.update(     # as GHOST saves a solve
                solver_metadata_json="{}"))
        self.points_csv("door_gap.csv", [[0.05, -0.2, 0.1], [0.05, 0.3, 0.1]])
        pair = ("panel_with_gap.grim", "panel.grim")
        with self.part_dialogs({}, dict(csv="door_gap.csv"), {}, dict(csv="missing.csv"), None) as said:
            # In any order: the names say which one has the gap.
            self.drop("panel.grim", "panel_with_gap.grim")
            self.drop("panel_with_gap.grim")
            self.drop("panel.grim", "door_gap.csv", "panel_with_gap.grim")
            panel.add_part_actions["line"].trigger()
        self.assertEqual(said, [
            ("", *pair), "Choose the CSV with the points of the line.", ("", pair[0], ""),
            "panel_with_gap.grim is a whole solution, not a difference. Choose the response without the gap too.",
            ("door_gap.csv", *pair), ("", "", ""), "missing.csv was not found."])
        self.wait()
        made = "panel_with_gap_minus_panel.grim"
        self.assertEqual(self.parts()["line", "door_gap"], ("1 line", made, 2, ""))
        self.assertEqual(panel.status_label.text(),
                         f"Added door gap from door_gap.csv. The difference is saved as {made}.")
        self.assertIn("Ready to build.", self.next_step)
        self.assertEqual(self.line_rows(), {"door_gap": [([0.05, -0.2, 0.1], [0.05, 0.3, 0.1], [0, 0, 1])]})
        panel.build_button.click()
        self.wait()
        built = amplitude(load(panel.model.values.output_grim))
        # The same as the difference that was made otherwise, placed by hand.
        write_lines(self.dir / "lines.csv", [["top", "seam", 1, 0.05, -0.2, 0.1, 0.05, 0.3, 0.1, 0, 0, 1, 0, 0, 1]])
        plan = self.plan(self.dir / "body.grim", "by_hand.grim")
        workflow.execute_feature_assembly(plan)
        np.testing.assert_allclose(built, amplitude(load(plan.output_path)), atol=1e-6)
        # Another CSV on its page, or dropped on it, gives only this line other points.
        self.points_csv("side.csv", ("low", [[0.2, -0.2, 0.05], [0.2, 0.3, 0.05]]), ("high", [[0.2, 0.3, 0.07], [0.2, 0, 0.07]]))
        self.points_csv("other.csv", ("low", [[0.0, -0.2, 0.1], [0.0, 0.3, 0.1]]))
        with self.part_dialogs({}):
            self.drop("other.csv", "seam.grim")
        controls = panel.vehicle_feature_controls["line"]
        panel.show_part("line", "door_gap")
        self.assertEqual((controls["csv"].path(), controls["placement"].text()),
                         (str(self.dir / "door_gap.csv"), "1 line, on the surface"))
        self.pick(controls["csv"], self.dir / "side.csv")
        moved = {"low_2": [([0.2, -0.2, 0.05], [0.2, 0.3, 0.05], [1, 0, 0])],
                 "high": [([0.2, 0.3, 0.07], [0.2, 0, 0.07], [1, 0, 0])]}
        kept = {"low": [([0, -0.2, 0.1], [0, 0.3, 0.1], [0, 0, 1])]}
        self.assertEqual(self.line_rows(), {**moved, **kept})
        self.assertEqual(panel.status_label.text(), "door gap has the points of side.csv now.")
        self.assertEqual({key[1]: part[0] for key, part in self.parts().items()},
                         {"": "1", "door_gap": "2 lines", "other": "1 line"})
        self.drop("door_gap.csv", on=("line", "other"))
        self.assertEqual(self.line_rows()["other"], [([0.05, -0.2, 0.1], [0.05, 0.3, 0.1], [0, 0, 1])])
        self.assertEqual((panel._selected_part, len(self.parts())), (("line", "other"), 3))
        # One that can't be read changes nothing.
        before = self.line_rows()
        self.points_csv("short.csv", [[0, 0, 0.1]])
        self.pick(controls["csv"], self.dir / "short.csv")
        self.assertIn("short.csv has only one point", panel.status_label.text())
        self.assertEqual((self.line_rows(), Path(controls["csv"].path()).name), (before, "door_gap.csv"))

    def inlet(self, name="inlet_minus_clean.grim"):
        """What a part adds to tube.grim: notched.grim less it, subtracted in Plotting."""
        with_part, without_it = (RcsGrid.load(self.dir / name) for name in ("notched.grim", "tube.grim"))
        with_part.coherent_subtract(without_it).save(self.dir / name)
        return self.dir / name

    def test_a_part_comes_from_one_subtracted_response(self):
        """Such as an inlet: dropped, there is nothing to place and nothing to answer."""
        panel = self.panel
        self.workspace.resize(1200, 800)
        self.workspace.show()
        self.round_bodies()
        self.assertEqual(response_traits(self.inlet()), {"3-D", "difference", "vehicle axes", "on its side"})
        self.drop("inlet_minus_clean.grim", "tube.grim")
        part = "piece", "Inlet minus clean"
        self.assertEqual(self.parts(), {("body", ""): ("1", "tube.grim", None, ""),
                                        part: ("in place", "inlet_minus_clean.grim", 2, "")})
        self.assertEqual((panel._selected_part, self.next_step), (part, "Ready to build."))
        self.assertEqual(panel.status_label.text(), "Added Inlet minus clean. It stays where it was solved.")
        self.drop("inlet_minus_clean.grim")
        self.assertEqual(len(self.parts()), 2)
        panel.piece_page.name_edit.setText("Inlet")
        panel.piece_page.name_edit.editingFinished.emit()
        self.wait()
        part = "piece", "Inlet"
        self.assertEqual(panel._selected_part, part)
        panel.build_button.click()
        self.wait()
        self.assertIn("Done", self.next_step)
        output, wanted = panel.model.values.output_grim, amplitude(load(self.dir / "notched.grim"))
        np.testing.assert_allclose(amplitude(load(output)), wanted, atol=1e-6)
        listed = [self.results.table.item(row, column) for row in range(self.results.table.rowCount())
                  for column in range(self.results.table.columnCount())]
        self.assertIn("Inlet", [item.text() for item in listed if item])
        # Saved and opened again, and built without the window.
        saved = write_feature_assembly_recipe(
            panel.model.values, self.dir / "whole.assembly.json")
        self.set_checked("Inlet", Qt.Unchecked)
        self.assertEqual((self.parts()[part][2], panel.model.active_pieces()), (0, []))
        panel._remove_selected_part()
        self.wait()
        self.assertEqual(list(self.parts()), [("body", "")])
        with mock.patch.object(panel, "_confirm_dirty_recipe", return_value=True):
            self.drop(saved.name)
        self.assertEqual(self.parts()[part], ("in place", "inlet_minus_clean.grim", 2, ""))
        Path(output).unlink()
        with contextlib.redirect_stdout(io.StringIO()):
            run_recipe(str(saved))
        np.testing.assert_allclose(amplitude(load(output)), wanted, atol=1e-6)

    def test_a_part_that_does_not_fit_the_body_says_what_is_missing(self):
        panel = self.panel
        self.round_bodies()
        self.inlet()
        self.pick(panel.base_picker, self.body("body.grim", np.arange(0.0, 360.0, 15.0)))
        self.drop("inlet_minus_clean.grim")
        part = "piece", "Inlet minus clean"
        missing = "does not hold 12 of the body's azimuths, such as 15 deg. Solve it at the body's"
        self.assertIn(missing, self.parts()[part][3])
        self.assertIn(missing, panel.piece_page.info.text())
        self.assertRegex(self.next_step, "1 thing left")
        azimuths = panel.study_fields["study_azimuths_deg"]
        azimuths.setText("0:30:330")
        azimuths.editingFinished.emit()
        self.wait()
        self.assertEqual((self.parts()[part][3], self.next_step), ("", "Ready to build."))
        # Without its file it says so, and a 2-D response is no such part.
        self.pick(panel.piece_page.picker, self.dir / "seam.grim")
        self.assertIn("2-D", self.parts()[part][3])
        self.pick(panel.piece_page.picker, "")
        self.assertIn("choose the response of Inlet minus clean", self.parts()[part][3])

    def test_a_response_that_may_be_the_body_or_a_part(self):
        panel = self.panel
        self.workspace.resize(1200, 800)
        self.workspace.show()
        self.round_bodies()
        self.inlet()
        shutil.copy(self.dir / "notched.grim", self.dir / "other.grim")
        body = lambda: self.parts()["body", ""][1]
        at_once = lambda: True
        self.pick(panel.base_picker, self.dir / "tube.grim")
        # The file does not say that it is a difference.
        for answer, parts, now in (("Cancel", 0, "tube.grim"), ("Add as a part", 1, "tube.grim"),
                                   ("Replace the body", 1, "notched.grim")):
            with self.subTest(answer), self.answering(answer, at_once) as asked:
                self.drop("notched.grim" if parts == 1 and now != "tube.grim" else "other.grim")
                self.assertEqual(len(asked), 1)
                self.assertRegex(asked[0], "Is .*.grim the whole body, or only what a part adds")
                self.assertEqual((len(self.parts()) - 1, body()), (parts, now))
        # A difference is asked about only where it is given as the body.
        for answer, parts, now in (("Cancel", 1, "notched.grim"), ("Add as a part", 2, "notched.grim")):
            with self.subTest(answer), self.answering(answer, at_once) as asked:
                self.drop("inlet_minus_clean.grim", on=("body", ""))
                self.assertRegex(asked[0], "one response less another, so it may hold only what a part adds")
                self.assertEqual((len(self.parts()) - 1, body()), (parts, now))
        # A new response of the same name takes the place of the old one.
        (self.dir / "new").mkdir()
        shutil.copy(self.dir / "inlet_minus_clean.grim", self.dir / "new")
        self.drop("new/inlet_minus_clean.grim")
        self.assertEqual(len(self.parts()), 3)
        self.assertEqual(Path(panel.model.values.pieces[-1]["response"]), self.dir / "new" / "inlet_minus_clean.grim")
        self.assertIn("is the response of Inlet minus clean now, in place of", panel.status_label.text())

    def test_a_line_around_a_door_is_one_part(self):
        """A loop from its CSV is the same as its four edges one by one."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        self.points_csv("seam.csv", self.DOOR)
        with self.part_dialogs(dict(name_edit="Door")) as said:
            self.drop("seam.csv")
        self.assertEqual(said, [("seam.csv", "seam.grim", "")])     # the response beside it with its name
        self.assertEqual(self.parts()["line", "Door"], ("1 line", "seam.grim", 2, ""))
        self.assertEqual(panel.status_label.text(), "Added Door from seam.csv.")
        up = [0, 0, 1]
        edges = [(start, end, up) for start, end in zip(self.DOOR, self.DOOR[1:])]
        self.assertEqual(self.line_rows(), {"door": edges})
        panel.build_button.click()
        self.wait()
        built = amplitude(load(panel.model.values.output_grim))
        write_lines(self.dir / "lines.csv", [
            [f"edge{number}", "seam", 1, *start, *end, *up, *up] for number, (start, end, _up) in enumerate(edges)])
        plan = self.plan(self.dir / "body.grim", "by_hand.grim")
        workflow.execute_feature_assembly(plan)
        np.testing.assert_allclose(built, amplitude(load(plan.output_path)), atol=1e-6)
        # The other side and Use are those of the whole door.
        controls = panel.vehicle_feature_controls["line"]
        controls["mirror"].box.setChecked(True)
        self.wait()
        self.assertEqual(self.parts()["line", "Door"][0], "2 lines")
        self.set_checked("Door", Qt.Unchecked)
        self.assertEqual((self.parts()["line", "Door"][2], len(self.parts())), (0, 2))

    def marked(self):
        """({(way, place) of each arrowhead}, {way of a stretch: right side of its drawing}) in the 3-D view."""
        from GRIM_Backend.assembly.workspace import _LineDirections
        self.canvas.draw()
        found = [artist for artist in self.canvas._mark_artists if isinstance(artist, _LineDirections)]
        if not found:
            return None
        (artist,), at = found, found[0]._all[1]
        self.assertEqual(len(artist.get_paths()), len(at["lengths"]))
        ways, sides = ([direction_words(each) for each in at[name]] for name in ("along", "right"))
        rows = list(zip(at["arrows"], ways, sides, at["places"]))
        return ({(way, tuple(np.round(place, 6) + 0.0)) for arrow, way, _side, place in rows if arrow},
                {(way, tuple(np.round(place, 6) + 0.0)): side for arrow, way, side, place in rows if not arrow})

    def test_a_line_part_shows_where_its_lines_run(self):
        """The list in the window and on the page, the marks in the 3-D view, and the flipped drawing."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        rows = lambda table: [[table.item(row, column).text() for column in range(5)] for row in range(table.rowCount())
                              ] if table.isVisibleTo(table.window()) else []
        listed = [["door", "-0.05, -0.2, 0.1", "back at the start", "inside the loop", "0"],
                  ["seam", "0.2, -0.2, 0", "0.2, 0.25, 0", "−z", "0"]]
        flipped = [[*listed[0][:3], "outside the loop", "0"], [*listed[1][:3], "+z", "0"]]
        self.points_csv("both.csv", ("door", self.DOOR), ("seam", [[0.2, -0.2, 0], [0.2, 0.25, 0]]))

        def answer(dialog):
            self.addCleanup(dialog.deleteLater)
            dialog.show()
            self.assertEqual((rows(dialog.lines), dialog.name_edit.text()), ([], ""))
            self.assertIn("The CSV has the columns line, x, y, z, with one row per point in order, in meters",
                          dialog.check.text())
            self.pick(dialog.csv, self.dir / "both.csv")
            self.assertEqual((rows(dialog.lines), dialog.name_edit.text()), (listed, "both"))
            self.assertEqual(dialog.check.text(), "All 7 points are on the surface.")
            dialog.flip.setChecked(True)
            self.assertEqual(rows(dialog.lines), flipped)
            self.assertEqual([dialog.lines.horizontalHeaderItem(column).text().replace("\n", " ") for column in range(5)],
                             ["Line", "Start (m)", "End (m)", "Right side of drawing", "Off the surface (m)"])
            dialog.name_edit.setText("Door")
            self.pick(dialog.csv, self.dir / "both.csv")
            self.assertEqual(dialog.name_edit.text(), "Door")
            dialog.accept()
            self.assertFalse(dialog.isVisible())

        with mock.patch.object(LineDialog, "exec", answer):
            self.drop("seam.grim")
        self.wait()
        controls = panel.vehicle_feature_controls["line"]
        self.assertTrue(controls["flip"].isChecked())
        self.assertEqual(rows(controls["lines"]), flipped)
        # One arrowhead for each line, and a mark for each stretch between two corners.
        ways = {("+y", (-0.05, 0.025, 0.1)): "+x", ("+x", (0.025, 0.25, 0.1)): "−y",
                ("−y", (0.1, 0.025, 0.1)): "−x", ("−x", (0.025, -0.2, 0.1)): "+y",
                ("+y", (0.2, 0.025, 0.0)): "−z"}
        arrows = {("−x", (-0.05, -0.2, 0.1)), ("+y", (0.2, 0.25, 0.0))}
        other = {sign + axis: turned + axis for sign, turned in ("+−", "−+") for axis in "xyz"}
        turned_ways = {key: other[side] for key, side in ways.items()}
        self.assertEqual(self.marked(), (arrows, turned_ways))

        def build(name):
            self.pick(panel.output_picker, self.dir / name)
            panel.build_button.click()
            self.wait()
            return amplitude(load(self.dir / name))

        # The same as a file that was drawn the other way around.
        turned = build("turned.grim")
        self.rewrite(self.dir / "seam.grim", "drawn_flipped.grim", lambda payload: payload.update(
            {key: value[::-1] for key, value in payload.items() if np.ndim(value) == 4}))
        self.pick(controls["response"], self.dir / "drawn_flipped.grim")
        controls["flip"].click()
        self.wait()
        self.assertEqual((rows(controls["lines"]), self.marked()), (listed, (arrows, ways)))
        plain = build("plain.grim")
        np.testing.assert_allclose(turned, plain, atol=1e-6)
        self.pick(controls["response"], self.dir / "seam.grim")
        self.assertGreater(np.abs(build("other.grim") - plain).max(), 1e-4)

        # The setting stays with the other ones, another CSV and a saved vehicle.
        controls["flip"].click()
        self.wait()
        controls["slant"].click()
        moved = [[0.02 if point[0] < 0.0 else point[0], *point[1:]] for point in self.DOOR]
        self.points_csv("moved.csv", ("door", moved), ("seam", [[0.2, -0.2, 0], [0.2, 0.25, 0]]))
        self.pick(controls["csv"], self.dir / "moved.csv")
        controls["mirror"].box.click()
        self.wait()
        self.assertEqual(rows(controls["lines"]), [["door", "0.02, -0.2, 0.1", *flipped[0][2:]], flipped[1]])
        path = write_feature_assembly_recipe(
            panel.model.values, self.dir / "door.assembly.json")
        settings = read_feature_assembly_recipe(path).values.line_response_settings["Door"]
        self.assertEqual((settings["flip_drawing"], settings["mirror"]), (True, "x"))
        # The left door is the mirror image of the right one, marks included.
        across = lambda way: other[way] if way.endswith("x") else way
        ends, marks = self.marked()
        self.assertEqual((len(ends), len(marks)), (4, 10))
        for (way, place), side in marks.items():
            self.assertEqual(marks[across(way), (0.0 - place[0], *place[1:])], across(side))
        for way, place in ends:
            self.assertIn((across(way), (0.0 - place[0], *place[1:])), ends)
        # A line that is left out is not listed.
        panel.model.set_feature_instance_enabled("line", "door", False)
        panel._refresh_vehicle_ui()
        self.assertEqual(rows(controls["lines"]), flipped[1:])
        self.assertFalse(controls["lines"].isColumnHidden(0))
        panel.show_part("body")
        self.assertIsNone(self.marked())

    def test_checks_and_options_shows_problems_and_keeps_the_rest_under_advanced(self):
        panel = self.panel
        panel.feature_instance_selected.connect(self.workspace.focus_feature_instance)
        self.workspace.resize(1200, 800)
        self.workspace.show()
        self.body_and_mesh()
        self.add_seam()
        texts = lambda: [label.text() for label in panel.part_pages.currentWidget().findChildren(QLabel)
                         if label.isVisible() and label.text()]
        entries = ["Frequencies (GHz):", "Azimuths (deg):", "Elevations (deg):"]
        panel.review_button.click()
        self.assertEqual(texts(), ["Not checked yet.", *entries])
        self.assertEqual({field.placeholderText() for field in panel.study_fields.values()}, {"All"})
        self.assertFalse(panel.advanced_section.header.isChecked())
        panel.preview_button.click()
        self.wait()
        rows = panel.validation_qa_table.rowCount()
        self.assertGreater(rows, 1)
        self.assertEqual(texts()[0], f"\u2713 Checks passed: {rows} lines.")
        self.assertFalse(panel.problem_table.isVisible() or panel.validation_qa_table.isVisible())
        # The bar says that they were checked, so no second line does.
        self.assertIn("Placements checked.", self.next_step)
        self.assertEqual(panel.status_label.text(), "")
        self.assertTrue(self.workspace.lbl_status.isHidden())
        panel.advanced_section.header.click()
        self.assertTrue(all(widget.isVisible() for widget in (
            panel.preview_button, panel.feature_selection_section, panel.tolerance_section, panel.checks_section)))
        panel.advanced_section.header.click()

        # What can't be read leaves the check as it is, but not when another entry changes beside it.
        for key, text, checked in (("study_elevations_deg", "x", True), ("study_azimuths_deg", "90", False)):
            panel.study_fields[key].setText(text)
            panel.study_fields[key].editingFinished.emit()
            self.assertEqual(panel.validation_qa_label.text().startswith("✓"), checked)
            self.assertIn("Study samples must be", panel.status_label.text())

        # Seen from the other side alone, the line there adds nothing. It is listed without opening anything.
        for key, text in (("study_azimuths_deg", "270"), ("study_elevations_deg", "0")):
            panel.study_fields[key].setText(text)
            panel.study_fields[key].editingFinished.emit()
        self.assertEqual(panel.status_label.text(), "")
        panel.preview_button.click()
        self.wait()
        table = panel.problem_table
        self.assertEqual({panel.validation_qa_table.item(at, 0).text(): panel.validation_qa_table.item(at, 4).text()
                          for at in range(rows)}, {"top": "PASS", "side": "Not seen"})
        self.assertTrue(table.isVisible())
        self.assertEqual([table.item(at, 0).text() for at in range(table.rowCount())], ["side"])
        self.assertIn("lit at none of the vehicle's looks", panel.validation_warning_label.text())
        # A click on one marks it in the view, and the page stays as it is.
        table.cellClicked.emit(0, 0)
        self.assertIn("feature-assembly/selection", self.workspace.scene_model.group_ids)
        self.assertEqual((panel._selected_part, panel.advanced_section.header.isChecked()), (("review", ""), False))
        panel.normal_tol.setValue(20.0)
        self.assertFalse(table.isVisible())

    def test_points_that_changed_behind_the_tab_are_read_again_from_the_bar(self):
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        kept = Path(panel.model.values.line_locations_csv)
        kept.write_bytes(kept.read_bytes() + b"\n")
        panel._update_workflow_readiness()
        self.assertIn("read the placement CSV again", self.next_step)
        self.assertEqual(panel.next_step_action.text(), "Read again")
        panel.next_step_action.click()
        self.wait()
        self.assertEqual(self.next_step, "Ready to build.")
        self.assertEqual(panel.next_step_action.text(), "Show me")

    def test_the_list_of_single_placements_shows_plain_whole_names(self):
        """Behind Choose which: also where an underscore stands in the CSV, and for a name that is long."""
        panel, long = self.panel, "seam_over_the_access_panel_of_the_forward_equipment_bay"
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        path = self.points_csv("bay_seams.csv", (long, self.DOOR[:3]), ("short_one", self.DOOR[2:4]))
        panel.add_line(dict(points_csv=str(path), response=str(self.dir / "seam.grim"), without_gap="",
                            name="bay_seams", mirror=False, flip_drawing=False, onto_surface=False))
        self.wait()
        self.workspace.resize(1200, 800)
        self.workspace.show()
        panel.show_part("line", "bay_seams")
        tree, find = panel.spatial_feature_tree, panel.spatial_feature_filter
        next(button for button in panel.findChildren(QPushButton)
             if button.text() == "Choose which\u2026" and button.isVisibleTo(self.workspace)).click()
        self.app.processEvents()
        self.assertEqual(find.text(), "bay seams")
        self.assertTrue(tree.isVisibleTo(self.workspace))       # it stands under Advanced, closed until now
        self.assertFalse(tree.visibleRegion().isEmpty())

        def shown(item):
            return [] if item.isHidden() else [item.text(0), *sum((shown(item.child(at)) for at in range(item.childCount())), [])]

        lines = ["Body", "Line features (2)", "bay seams (2)", long.replace("_", " ") + " (2 segments)", "short one (1 segment)"]
        self.assertEqual(shown(tree.topLevelItem(0)), lines)
        for text in ("bay_seams", "Bay Seams"):         # as in the file, and as it is shown
            find.setText(text)
            self.assertEqual(shown(tree.topLevelItem(0)), lines)
        # Whole where there is room for it. Where there is not, the Use boxes stay in view.
        whole = tree.sizeHintForColumn(0)
        self.assertGreater(whole, tree.fontMetrics().horizontalAdvance(lines[3]))
        for width in (whole + 300, whole, whole + 300):
            tree.setFixedWidth(width)
            self.app.processEvents()
            self.assertEqual(tree.columnWidth(0) >= whole, width > whole)
            self.assertLessEqual(tree.header().length(), tree.viewport().width())
        group, = tree.findItems("bay seams (2)", Qt.MatchExactly | Qt.MatchRecursive)
        self.assertEqual((group.text(1), group.toolTip(1)), ("seam.grim", str(self.dir / "seam.grim")))
        self.assertEqual(group.child(0).toolTip(0), lines[3])
        group.child(1).setCheckState(2, Qt.Unchecked)
        self.wait()
        self.assertEqual(panel.model.values.excluded_line_ids, {"short_one"})

    def test_the_list_of_lines_names_directions(self):
        for vector, words in (((1, 0, 0), "+x"), ((0.87, 0, -0.5), "+x and −z"), ((-0.26, 0, 0.97), "+z"),
                              ((0, -1, 0), "−y"), ((-0.5, 0.71, 0.5), "+y, −x and +z"), ((0, 0, 0), "")):
            self.assertEqual(direction_words(vector), words)
        # Along +y with the skin facing up, the right side is toward +x.
        path, up = [[0, 0, 0], [0, 1, 0], [0, 3, 0]], [[0, 0, 1]] * 3
        np.testing.assert_allclose(right_of_drawing(path, up), [1, 0, 0])
        np.testing.assert_allclose(right_of_drawing(path[::-1], up), [-1, 0, 0])
        np.testing.assert_allclose(right_of_drawing(path, up, flipped=True), [-1, 0, 0])
        table = LineTable()
        self.addCleanup(table.deleteLater)
        row = lambda: [table.item(0, column).text() for column in range(5)]
        table.set_lines([(f"line_{number}", path, up) for number in range(1235)], "inches", left_out={"line_0"},
                        off={"line_1": 0.25}, limit=0.1)
        self.assertEqual((table.rowCount(), table.item(200, 0).text()), (201, "1,034 more"))
        self.assertEqual(row(), ["line 1", "0, 0, 0", "0, 3, 0", "+x", "0.25"])
        self.assertEqual(table.item(0, 4).foreground().color().name(), status_colors.todo())
        self.assertLess(table.height(), 400)
        table.set_lines([("far", [[1234.5678, -0.00001, 0], [100, 0.26, 7]], up[:2])], "millimeters",
                        off={"far": -0.05}, limit=0.1)
        self.assertEqual(row()[1:], ["1234.6, 0, 0", "100, 0.3, 7", "+y", "0.05"])
        self.assertNotEqual(table.item(0, 4).foreground().color().name(), status_colors.todo())
        self.assertEqual([table.isColumnHidden(column) for column in (0, 4)], [True, False])
        table.set_lines([("far", path, up)], "inches")
        self.assertTrue(table.isColumnHidden(4))        # there is no surface to compare with
        table.set_lines([], "")
        self.assertTrue(table.isHidden())

    def test_a_loop_has_an_inside(self):
        """On every side of a round body and on a flat nose, in one line or in four, either way around."""
        around = lambda angle, y: [0.1 * np.sin(np.radians(angle)), y, 0.1 * np.cos(np.radians(angle))]
        out = lambda points: np.asarray(points) * (10.0, 0.0, 10.0)
        flat = [[0.05, 0, 0.02], [-0.05, 0, 0.02], [-0.05, 0, -0.02], [0.05, 0, -0.02], [0.05, 0, 0.02]]
        loops = [("nose", flat, np.tile([0.0, 1.0, 0.0], (5, 1)))]
        for middle in (0, 65, 90, 180, 270):
            points = [around(middle + angle, y) for angle, y in (
                (-25, 0.1), (-25, 0.4), (0, 0.4), (25, 0.4), (25, 0.1), (0, 0.1), (-25, 0.1))]
            loops.append((middle, points, out(points)))
        for name, points, facing in loops:
            with self.subTest(name):
                points = np.asarray(points)
                edges = [(points[index:index + 2], facing[index:index + 2]) for index in range(len(points) - 1)]
                back = [(edge[::-1], way[::-1]) for edge, way in reversed(edges)]
                for lines, inside in (([(points, facing)], True), ([(points[::-1], facing[::-1])], False),
                                      (edges, True), (back, False)):
                    for flipped in (False, True):
                        self.assertEqual(set(right_side_words(lines, flipped=flipped)),
                                         {"inside the loop" if inside != flipped else "outside the loop"})
        # A line that goes all the way around the body has no inside.
        ring = np.array([around(angle, 0.0) for angle in range(0, 361, 10)])
        ring[-1] = ring[0]
        self.assertEqual(right_side_words([(ring, out(ring))]), ["−y"])

    def test_the_line_window_shows_what_its_files_need(self):
        self.body_and_mesh()
        self.units(self.panel.coordinate_units)
        self.rewrite(self.dir / "seam.grim", "whole.grim", lambda payload: payload.update(
            solver_metadata_json="{}"))
        dialog = LineDialog(type(self.panel.base_picker), self.panel.add_line, self.panel.look_at_lines, units="meters")
        self.addCleanup(dialog.deleteLater)
        response, without = dialog.pickers["response"], dialog.pickers["without_gap"]
        shows = lambda field: dialog.form.isRowVisible(field)
        for name, second in (("whole.grim", True), ("seam.grim", False)):
            with self.subTest(name):
                self.pick(response, self.dir / name)
                self.assertEqual(shows(without), second)
                self.assertEqual(dialog.form.labelForField(response).text(), "With the gap:" if second else "2-D response:")
        # The response beside the CSV that has its name is taken, and so is the name.
        self.pick(response, "")
        self.pick(dialog.csv, self.seam_csv())
        self.assertEqual((Path(response.path()).name, dialog.name_edit.text()), ("seam.grim", "seam"))
        # What GRIM writes for the build is no CSV of points.
        self.pick(dialog.csv, self.dir / "lines.csv")
        self.assertIn("lines.csv needs the columns line, x, y, z, with one row per point.", dialog.check.text())
        # A round body is no 2-D response. Its gap goes all the way around, and needs no points.
        self.round_bodies()
        self.points_csv("top.csv", ("a", [[0, -0.2, 0.1], [0, 0.2, 0.1]]))
        with self.part_dialogs(dict(response="tube.grim", name_edit="Top")) as said:
            self.drop("top.csv")
        self.assertEqual(said[1], "tube.grim is not a 2-D response from GHOST.")

    def round_bodies(self):
        """The two bodies of a gap that goes all the way around, and their mesh."""
        make = RingGaps("round")
        make.dir = self.dir
        notched = [*RingGaps.TUBE[:2], *RingGaps.GAP, *RingGaps.TUBE[2:]]
        make.round("tube.grim", RingGaps.TUBE)
        make.round("notched.grim", notched, 0.02)
        write_stl(self.dir / "tube.stl", revolved(RingGaps.TUBE) @ CAD2AXIS)

    def test_a_gap_all_the_way_around_is_one_part(self):
        panel = self.panel
        self.workspace.resize(1200, 800)
        self.workspace.show()
        self.round_bodies()
        shutil.copy(self.dir / "tube.grim", self.dir / "same.grim")
        self.pick(panel.base_picker, self.dir / "tube.grim")
        with self.part_dialogs() as asked:
            self.drop("tube.grim", "notched.grim")                      # the outlines say which one has it
        self.assertEqual(asked, [])
        self.assertEqual(panel.status_label.text(), "Added Gap, all the way around the body.")
        panel._remove_selected_part()
        # The same two chosen as a 3-D part.
        self.latches("places.csv", ("0.1,0.2,0",), "x,y,z")
        with self.part_dialogs(dict(response="notched.grim"), dict(
                response="notched.grim", without_gap="tube.grim", csv="places.csv"), dict(
                response="notched.grim", without_gap="tube.grim", name_edit="Joint")) as asked:
            for _ in range(3):
                panel.add_part_actions["piece"].trigger()
        self.assertEqual(asked, [("", "", ""), "notched.grim is a whole round body, with nothing subtracted. "
                                 "Choose the one without the gap too.", ("", "", ""),
                                 "notched.grim and tube.grim are whole bodies, and what they differ by goes all the way "
                                 "around the body. For a copy at each point, subtract them with Coherent - in Plotting and "
                                 "choose the result.", ("", "", "")])
        self.wait()
        self.assertEqual(self.parts()["ring", "Joint"], ("all around", "notched.grim", 2, ""))
        self.assertEqual(self.parts()["body", ""][1], "tube.grim")
        self.assertEqual(panel._selected_part, ("ring", "Joint"))
        self.assertIn("Ready to build.", self.next_step)
        self.assertIn("feature-assembly/rings/Joint", self.canvas._artists)
        # Entries on its page are told apart from the body's.
        page = panel.ring_page
        self.pick(page.pickers["with_gap"], self.dir / "same.grim")
        self.assertIn("hold the same outline", page.info.text())
        self.assertIn("hold the same outline", self.parts()["ring", "Joint"][3])
        self.assertIn("1 thing left", self.next_step)
        self.pick(page.pickers["with_gap"], self.dir / "notched.grim")
        page.name_edit.setText("Seal")
        page.name_edit.editingFinished.emit()
        self.wait()
        self.assertIn(("ring", "Seal"), self.parts())
        panel.build_button.click()
        self.wait()
        self.assertIn("Done", self.next_step)
        output = panel.model.values.output_grim
        np.testing.assert_allclose(amplitude(load(output)), amplitude(load(self.dir / "notched.grim")), atol=1e-7)
        self.assertIn("Seal", [self.results.table.item(row, column).text()
                               for row in range(self.results.table.rowCount())
                               for column in range(self.results.table.columnCount())
                               if self.results.table.item(row, column)])
        # It is saved with the vehicle, and can be left out or removed as any part.
        saved = write_feature_assembly_recipe(
            panel.model.values, self.dir / "ringed.assembly.json")
        self.set_checked("Seal", Qt.Unchecked)
        self.assertFalse(self.parts()["ring", "Seal"][2])
        self.assertEqual(panel.model.active_rings(), [])
        self.set_checked("Seal", Qt.Checked)
        panel._remove_selected_part()
        self.wait()
        self.assertEqual(list(self.parts()), [("body", "")])
        with mock.patch.object(panel, "_confirm_dirty_recipe", return_value=True):
            self.drop(saved.name)
        self.assertIn(("ring", "Seal"), self.parts())
        Path(output).unlink()
        with contextlib.redirect_stdout(io.StringIO()):
            run_recipe(str(saved))
        np.testing.assert_allclose(amplitude(load(output)), amplitude(load(self.dir / "notched.grim")), atol=1e-7)

    def test_the_names_say_which_file_has_the_gap(self):
        for without_gap, with_gap in (("seam", "seam_with_gap"), ("no_slot", "slot"), ("edge_without_gap", "edge_with_gap"),
                                      ("panel", "panel_gap"), ("clean", "feature"), ("gap_clean", "gap")):
            for pair in ((without_gap, with_gap), (with_gap, without_gap)):
                self.assertEqual(sort_pair([name + ".grim" for name in pair]), (with_gap + ".grim", without_gap + ".grim"))

    def lay(self, name, skin, *, scale=1.0, limit=1e-3, **options):
        return [lay_line(line, skin, scale=scale, limit=limit, **options) for line in read_lines(self.dir / name)]

    def test_the_outward_direction_is_that_of_the_round_surface(self):
        """Not that of the flat triangle there, but a flat panel stays flat up to its edges."""
        def wall(outline, along):
            """The skin over an outline in x and z, given counterclockwise, from one y to the next."""
            grid = np.array([[(x, y, z) for x, z in outline] for y in along])
            a, b, c, d = grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]
            return Skin(TriangleSurface(np.concatenate(
                [np.stack(each, axis=2).reshape(-1, 3, 3) for each in ((a, b, c), (a, c, d))])))

        def arc(center, radius, first, last, pieces):
            turn = np.radians(np.linspace(first, last, pieces + 1))
            return np.column_stack((center[0] + radius * np.cos(turn), center[1] + radius * np.sin(turn)))

        rng = np.random.default_rng(1)
        turn = rng.uniform(np.radians(4.0), np.radians(86.0), 400)
        out = np.column_stack((np.cos(turn), np.zeros(400), np.sin(turn)))
        along = rng.uniform(0.05, 0.95, 400)[:, None] * [0.0, 1.0, 0.0]
        off = lambda found, true: np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", found, true), -1.0, 1.0))).max()
        # Triangles 10 degrees apart are up to 5 degrees off by themselves, however long they are.
        for rows in (2, 30):
            tube = wall(arc((0.0, 0.0), 0.1, 0.0, 360.0, 36), np.linspace(0.0, 1.0, rows))
            points = 0.1 * out + along
            self.assertGreater(off(tube.nearest(points)[1], out), 4.5)
            self.assertLess(off(tube.outward(points, limit=1e-3), out), 0.6)
        # On coarse strips the direction is not round in the middle and flat at the edges: one rule for each strip.
        coarse = wall(arc((0.0, 0.0), 0.12, 0.0, 360.0, 24), (0.0, 1.0))
        self.assertGreater(off(coarse.nearest(1.2 * points)[1], out), 7.0)
        self.assertLess(off(coarse.outward(1.2 * points, limit=1e-3), out), 0.6)
        # A tube that far off its triangles, or a body with edges, is meant as it is drawn.
        np.testing.assert_allclose(tube.outward(points, limit=1e-7), tube.nearest(points)[1], atol=1e-3)
        edged = wall(arc((0.0, 0.0), 0.1, 0.0, 360.0, 15), (0.0, 1.0))
        self.assertGreater(off(edged.outward(points, limit=1e-3), out), 10.0)
        # A flat panel between two rounded edges: the panel is flat, the edge is round.
        panel = wall(np.concatenate([arc((0.4, 0.0), 0.05, 0.0, 90.0, 9), arc((-0.4, 0.0), 0.05, 90.0, 180.0, 9)]), (0.0, 1.0))
        level = along + rng.uniform(-0.39, 0.39, 400)[:, None] * [1.0, 0.0, 0.0] + [0.0, 0.0, 0.05]
        self.assertLess(off(panel.outward(level, limit=1e-3), np.tile([0.0, 0.0, 1.0], (400, 1))), 0.2)
        points = [0.4, 0.0, 0.0] + 0.05 * out + along
        self.assertLess(off(panel.outward(points, limit=1e-3), out), 0.6 * off(panel.nearest(points)[1], out))
        # The triangles of a pointed nose taper to its tip. The direction there is as good as farther back.
        rim = arc((0.0, 0.0), 0.1, 0.0, 360.0, 36)
        back = np.column_stack((rim[:, 0], np.full(37, 0.4), rim[:, 1]))
        nose = Skin(TriangleSurface(np.stack((np.zeros((36, 3)), back[:-1], back[1:]), axis=1)))
        straight = (0.4 * out - [0.0, 0.1, 0.0]) / np.hypot(0.4, 0.1)
        for share in (1e-4, 0.01, 0.1, 0.5):
            points = share * (0.1 * out + [0.0, 0.4, 0.0])
            self.assertGreater(off(nose.nearest(points)[1], straight), 4.5)
            self.assertLess(off(nose.outward(points, limit=1e-3), straight), 0.6)
        (self.dir / "seam.csv").write_text("x,y,z\n0,0,0\n0.1,0.4,0\n", encoding="utf-8")
        (laid,) = self.lay("seam.csv", nose)
        self.assertLess(off(laid.outward.reshape(-1, 3), np.array([[0.4, -0.1, 0.0]] * 2) / np.hypot(0.4, 0.1)), 0.6)
        skin = Skin(TriangleSurface(box()))
        points = np.array([[0.05, 0.1, 0.1], [0.2, 0.1, 0.0], [0.19999, 0.1, 0.1], [0.2, 0.5, 0.1]])
        hints = np.array([[0, 0, 1], [1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
        np.testing.assert_array_equal(skin.outward(points, hints, limit=1e-3), hints)
        self.assertEqual(skin.outward(np.empty((0, 3)), limit=1e-3).shape, (0, 3))

    def test_a_line_follows_the_surface_between_its_points(self):
        """On a mesh and on the outline of a round body, a loop included."""
        tube = np.array(RingGaps.TUBE)
        around = lambda angle, y, radius=0.1: [radius * np.sin(np.radians(angle)), y, radius * np.cos(np.radians(angle))]
        door = [around(30, -0.2), around(30, 0.1), around(65, 0.1), around(65, -0.2), around(30, -0.2)]
        self.points_csv("door.csv", door)
        self.points_csv("along.csv", [[0, -0.3, 0.1], [0, 0.2, 0.1]])
        self.points_csv("through.csv", [[0, 0, 0.1], [0, 0.1, -0.1]])
        self.points_csv("loose.csv", [*door[:2], around(65, 0.1, 0.11), *door[3:]])
        for skin in (Skin(TriangleSurface(revolved(tube) @ CAD2AXIS)), Skin(profile=tube)):
            with self.subTest(mesh=skin.surface is not None):
                straight, = self.lay("along.csv", skin)
                self.assertEqual(straight.points.tolist(), [[0, -0.3, 0.1], [0, 0.2, 0.1]])
                np.testing.assert_allclose(straight.outward, [2 * [[0, 0, 1]]], atol=0.05)
                loop, = self.lay("door.csv", skin)
                self.assertGreater(len(loop.points), 12)
                np.testing.assert_allclose(loop.points[loop.own], door, atol=1e-9)
                self.assertLess(np.abs(loop.farthest).max(), 3e-4)
                np.testing.assert_allclose(np.hypot(loop.points[:, 0], loop.points[:, 2]), 0.1, atol=3e-4)
                # Straight out at both ends of each piece, and square to it.
                np.testing.assert_allclose(np.einsum(
                    "ijk,ik->ij", loop.outward, np.diff(loop.points, axis=0)), 0.0, atol=1e-12)
                middles = 0.5 * (loop.points[1:] + loop.points[:-1]) * (10.0, 0.0, 10.0)
                self.assertGreater(np.einsum("ijk,ik->ij", loop.outward, middles).min(), 0.98)
                self.assertEqual(check_lines([loop], 1e-3, "meters"), ("All 5 points are on the surface.", True))
                # Across the body nobody knows the way, so nothing is added.
                through, = self.lay("through.csv", skin)
                self.assertEqual(len(through.points), 2)
                text, well = check_lines([through], 1e-3, "inches")
                self.assertRegex(text, r"^Between points 1 and 2 the line is 3\.9 in below the surface "
                                       r"\(allowed: 0\.039 in\)\. Add a point there\.$")
                self.assertFalse(well)
                # A point that floats is told, and moved only if that is asked for.
                floating, = self.lay("loose.csv", skin)
                self.assertRegex(check_lines([floating], 1e-3, "meters")[0],
                                 r"^Point 3 is 0\.01 m above the surface \(allowed: 0\.001 m\)\.$")
                self.assertAlmostEqual(floating.off[floating.own][2], 0.01, delta=2e-4)
                moved, = self.lay("loose.csv", skin, onto_surface=True)
                np.testing.assert_allclose(moved.points[moved.own], door, atol=3e-4)
                self.assertTrue(check_lines([moved], 1e-3, "meters")[1])
                with self.assertRaisesRegex(ValueError, "too far from the surface to be moved"):
                    self.lay("door.csv", skin, scale=0.5, onto_surface=True)
        # The numbers of another unit are recognized.
        self.points_csv("inches.csv", np.array(door) / 0.0254)
        lines = read_lines(self.dir / "inches.csv")
        self.assertEqual(fitting_units(lines, skin, 1e-3, "millimeters"), "inches")
        self.assertEqual(fitting_units(read_lines(self.dir / "loose.csv"), skin, 1e-3, "meters"), "")
        # Without a surface the CSV says which way is out.
        with self.assertRaisesRegex(ValueError, "surface mesh first.*Or add the columns nx, ny, nz"):
            self.lay("along.csv", Skin())
        self.points_csv("facing.csv", [[0, 0, 0, 0, 0.1, 2], [0, 1, 0, 0, 0, 1]], columns="x,y,z,nx,ny,nz")
        free, = self.lay("facing.csv", Skin())
        np.testing.assert_allclose(free.outward, [2 * [[0, 0, 1]]], atol=1e-12)
        self.assertEqual(check_lines([free], 1e-3, "meters"), ("", True))

    def floating(self):
        """The box with a door whose third point is 4 mm above it, and two buttons, one of them off."""
        self.body_and_mesh()
        self.units(self.panel.coordinate_units)
        loose = [list(point) for point in self.DOOR]
        loose[2][2] = 0.104
        self.points_csv("door.csv", loose)
        write_points(self.dir / "buttons.csv", [
            [f"button{y}", "button", x, y, 0.0, 1, 0, 0, 0, 0, 1] for x, y in ((0.2, 0.1), (0.195, 0.2))])
        write_point_response(self.dir / "button.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))

    def eyes(self):
        """{part: whether its eye is open}, of the parts that have one, and of the header's as "all"."""
        table, eyes = self.panel.parts_table, self.panel.part_eyes
        shown = {}
        for row, part in enumerate(self.panel.vehicle_parts()):
            button = table.cellWidget(row, 5)
            self.assertEqual(button.isEnabled(), not button.icon().isNull())
            if button.isEnabled():
                shown[part.name or part.kind] = button.accessibleName() == f"Hide {part.label}"
                self.assertEqual(shown[part.name or part.kind], part.key not in eyes.hidden())
        head = table.horizontalHeaderItem(5)
        return {**shown, **({} if head.icon().isNull() else {"all": head.toolTip() != "Show all parts"})}

    def click_eye(self, name):
        """Of a part (the body has no name), or of the header for None."""
        table, head = self.panel.parts_table, self.panel.parts_table.horizontalHeader()
        if name is None:
            target, place = head.viewport(), QPoint(head.sectionViewportPosition(5) + head.sectionSize(5) // 2,
                                                    head.height() // 2)
        else:
            target = table.cellWidget([part.name for part in self.panel.vehicle_parts()].index(name), 5)
            place = target.rect().center()
        QTest.mouseClick(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, place)

    # ---- folders of the parts list -----------------------------------------

    def listed(self):
        """The rows of the list: ">" for each folder that they are in, "+" before a closed one, "*" if selected."""
        table = self.panel.parts_table
        return [">" * depth + "+" * closed + part.label + "*" * (row in table.marked_rows())
                for row, (part, depth, closed) in enumerate(self.panel._shown_rows)]

    def row_place(self, label, arrow=False):
        """Where a row of the list is; its arrow, or its name."""
        table = self.panel.parts_table
        row = next(row for row, (part, _depth, _closed) in enumerate(self.panel._shown_rows) if part.label == label)
        table.scrollToItem(table.item(row, 1))
        spot, depth = table.visualItemRect(table.item(row, 1)), self.panel._shown_rows[row][1]
        return QPoint(spot.left() + 14 * depth + (8 if arrow else 30), spot.center().y())

    def click_row(self, label, *keys, arrow=False):
        held = Qt.KeyboardModifier.NoModifier
        for key in keys:
            held |= key
        QTest.mouseClick(self.panel.parts_table.viewport(), Qt.MouseButton.LeftButton, held, self.row_place(label, arrow))
        self.app.processEvents()

    def drag_row(self, label, to):
        """Drag the marked rows, held at this one, to another. None is the room below the rows."""
        table = self.panel.parts_table
        view, begin = table.viewport(), self.row_place(label)
        end = self.row_place(to) if to else QPoint(20, view.height() - 1)

        def moved(drag, _actions):
            events = (drag.mimeData(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
            for kind, place in ((QDragEnterEvent, begin), (QDragMoveEvent, end), (QDropEvent, QPointF(end))):
                event = kind(place, Qt.DropAction.MoveAction, *events)
                QApplication.sendEvent(view, event)
                self.assertTrue(event.isAccepted())
            return Qt.DropAction.MoveAction

        with mock.patch.object(QDrag, "exec", moved):
            for kind, held, place in ((QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton, begin), *(
                    (QEvent.Type.MouseMove, Qt.MouseButton.NoButton, begin + QPoint(far, 0)) for far in (0, 40))):
                QApplication.sendEvent(view, QMouseEvent(
                    kind, QPointF(place), QPointF(view.mapToGlobal(place)), held, Qt.MouseButton.LeftButton,
                    Qt.KeyboardModifier.NoModifier))    # Qt takes the release while it drags
        self.app.processEvents()

    def list_menu(self, *choice):
        """Choose this in the menu of the list, or tell what is in it: {entry: those behind it}."""
        def entries(menu):
            found = {action.text(): action for action in menu.actions() if not action.isSeparator()}
            held.append(found)              # Qt's Python objects for a menu go with those of its entries
            return found

        held, menu = [], self.panel._list_menu()
        self.addCleanup(menu.deleteLater)
        if not choice:
            return {text: list(entries(action.menu())) if action.menu() else [] for text, action in entries(menu).items()}
        *outer, last = choice
        for text in outer:
            menu = entries(menu)[text].menu()
        entries(menu)[last].trigger()
        self.app.processEvents()

    def new_folder(self, name, start=None):
        """Make a folder with **+ Add part**, or as ``start`` does, and type its name."""
        (start or self.panel.add_part_actions["folder"].trigger)()
        self.assertEqual(self.panel.folder_name.selectedText(), self.panel.folder_name.text())
        QTest.keyClicks(self.panel.folder_name, name)
        QTest.keyClick(self.panel.folder_name, Qt.Key.Key_Return)
        self.app.processEvents()

    def with_parts(self):
        """The box with a seam, a button and a 3-D piece, in the window as it is shown."""
        self.workspace.resize(1300, 900)
        self.workspace.show()
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        self.body("inlet.grim", np.arange(0.0, 360.0, 30.0))
        self.panel.add_part(dict(response=str(self.dir / "inlet.grim"), points_csv="", without_gap="", mirror=False,
                                 name="inlet", onto_surface=False, stand_up=False))
        self.wait()

    def test_a_placement_file_edited_by_hand_builds(self):
        """With a blank after each comma, empty lines, or a last line with only a blank."""
        panel = self.panel
        self.with_parts()
        self.pick(panel.output_picker, self.dir / "result.grim")
        panel.save_recipe_path(self.dir / "study.assembly.json")
        self.wait()
        files = [Path(getattr(panel.model.values, f"{kind}_locations_csv")) for kind in ("point", "line")]
        written, parts = [file.read_text() for file in files], self.parts()
        for edit in (lambda text: text.replace(",", ", "), lambda text: text + " \n", lambda text: text.replace("\n", "\n\n")):
            for file, text in zip(files, written):
                file.write_text(edit(text))
            for result in self.dir.glob("result*"):
                result.unlink()
            with mock.patch.object(panel, "_confirm_dirty_recipe", return_value=True):
                panel.load_recipe_path(self.dir / "study.assembly.json")
            self.wait()
            self.assertEqual(self.parts(), parts)
            panel.build_button.click()
            self.wait()
            self.assertTrue((self.dir / "result.grim").is_file(), panel.status_label.text())
            self.assertIn("Done.", self.next_step)
            # The parts can still be changed.
            self.assertEqual(len(placed_lines(panel.model.values, "seam")), 2)
            panel.remove_vehicle_feature("point", "button")
            self.wait()
            self.assertNotIn(("point", "button"), self.parts())

    def test_folders_sort_the_parts_list(self):
        """They are made, named, filled, closed and removed there, and the 3-D view and the checks stay as they are."""
        panel, shift = self.panel, Qt.KeyboardModifier.ShiftModifier
        self.with_parts()
        before, control = panel.vehicle_parts(), Qt.KeyboardModifier.ControlModifier
        self.assertEqual(self.listed(), ["Body", "inlet*", "button", "seam"])
        with mock.patch.object(panel, "_schedule_geometry_preview") as drawn:
            self.click_row("Body")
            self.new_folder("Hardware")
            self.assertEqual(self.listed(), ["Body", "Hardware*", "inlet", "button", "seam"])
            self.assertEqual((panel.part_title.text(), panel.remove_part_button.text()), ("Hardware", "Remove folder"))
            # Several at once, onto the folder; then one into a new folder in it.
            self.click_row("button")
            self.click_row("seam", control)
            self.assertEqual(self.listed()[-2:], ["button*", "seam*"])
            self.drag_row("seam", "Hardware")
            self.assertEqual(self.listed(), ["Body", "Hardware", ">button*", ">seam*", "inlet"])
            self.click_row("seam")
            self.new_folder("Lines", lambda: self.list_menu("Move to", "New folder"))
            self.assertEqual(self.listed(), ["Body", "Hardware", ">Lines*", ">>seam", ">button", "inlet"])
            # On a part means into its folder; the body is in none, and neither is the room below the rows.
            self.drag_row("inlet", "seam")
            self.assertEqual(self.listed(), ["Body", "Hardware", ">Lines", ">>inlet*", ">>seam", ">button"])
            self.drag_row("inlet", "Body")
            self.assertEqual(self.listed(), ["Body", "Hardware", ">Lines", ">>seam", ">button", "inlet*"])
            self.drag_row("Lines", None)
            self.assertEqual(self.listed(), ["Body", "Hardware", ">button", "Lines*", ">seam", "inlet"])
            self.drag_row("Body", "Hardware")
            self.assertEqual(self.listed()[0], "Body*")
            # A folder goes with all that is in it, but not into itself.
            self.drag_row("Hardware", "Lines")
            self.assertEqual(self.listed(), ["Body", "Lines", ">Hardware*", ">>button", ">seam", "inlet"])
            self.drag_row("Lines", "button")
            self.assertEqual(self.listed(), ["Body", "Lines*", ">Hardware", ">>button", ">seam", "inlet"])
            # The menu does the same.
            self.assertEqual(self.list_menu(), {"Move to": ["New folder"], "New folder in it": [], "Rename": [], "Remove folder": []})
            self.click_row("button")
            self.assertEqual(self.list_menu(), {"Move to": ["Lines", "No folder", "New folder"]})
            self.click_row("inlet", shift)
            self.assertEqual(self.list_menu(), {"Move to": ["Lines", "Lines › Hardware", "No folder", "New folder"]})
            self.list_menu("Move to", "Lines › Hardware")
            self.assertEqual(self.listed(), ["Body", "Lines", ">Hardware", ">>inlet*", ">>button*", ">>seam*"])
            self.click_row("Body")
            self.assertEqual(self.list_menu(), {"New folder": []})
            # A name that is there already is refused, one without letters is not taken.
            self.click_row("Hardware")
            self.list_menu("New folder in it")
            self.new_folder("Hardware", lambda: self.list_menu("New folder in it"))
            for name, said in (("hardware", ""), ("  ", "")):
                self.new_folder(name, lambda: self.list_menu("Rename"))
            self.assertEqual(self.listed()[2:5], [">Hardware", ">>New folder", ">>>hardware*"])
            self.list_menu("Move to", "Lines › Hardware")
            self.new_folder("NEW FOLDER", lambda: self.list_menu("Rename"))
            self.assertEqual((panel.status_label.text(), panel.folder_name.text()),
                             ("Another folder is already named NEW FOLDER.", "hardware"))
            # A name that is still being typed counts before the menu that ends the typing.
            self.click_row("Hardware")
            panel.folder_name.setText("Small parts")
            self.assertEqual(self.list_menu()["Move to"], ["No folder", "New folder"])
            self.assertEqual(self.listed()[2:4], [">Small parts*", ">>hardware"])
            panel.folder_name.setText("Hardware")
            self.list_menu("New folder in it")
            self.assertEqual(self.listed()[2:5], [">Hardware", ">>hardware", ">>New folder"])
            self.list_menu("Remove folder")
            # Its parts stay when a folder is removed.
            self.click_row("Hardware")
            panel.remove_part_button.click()
            self.assertEqual(self.listed(), ["Body", "Lines*", ">hardware", ">New folder", ">inlet", ">button", ">seam"])
            self.list_menu("Remove folder")
            self.assertEqual(self.listed(), ["Body*", "hardware", "New folder", "inlet", "button", "seam"])
            drawn.assert_not_called()
        self.assertEqual(panel.vehicle_parts(), before)
        self.assertTrue(panel._preview_is_current)

    def test_a_closed_folder_stands_for_its_parts(self):
        """Its check box and its eye are those of all parts in it."""
        panel, table = self.panel, self.panel.parts_table
        self.with_parts()
        self.click_row("button")
        self.new_folder("Small", lambda: self.list_menu("Move to", "New folder"))
        self.click_row("seam")
        self.list_menu("Move to", "Small")
        row = lambda label: next(row for row, each in enumerate(panel._shown_rows) if each[0].label == label)
        use = lambda label: table.item(row(label), 0).checkState()
        texts = lambda label: [table.item(row(label), column).text() for column in (2, 3, 4)]

        def set_use(label, state):
            table.item(row(label), 0).setCheckState(state)
            self.wait()

        self.assertEqual(texts("Small"), ["2 parts", "", "✓"])
        self.click_row("Small", arrow=True)
        self.assertEqual(self.listed(), ["Body", "+Small*", "inlet"])
        set_use("Small", Qt.CheckState.Unchecked)
        self.assertEqual({key: part[2] for key, part in self.parts().items() if key[1]},
                         {("piece", "inlet"): 2, ("point", "button"): 0, ("line", "seam"): 0})
        self.assertEqual((texts("Small"), use("Small")), (["2 parts", "", ""], Qt.CheckState.Unchecked))
        self.click_row("Small", arrow=True)
        set_use("seam", Qt.CheckState.Checked)
        self.assertEqual((use("Small"), use("button")), (Qt.CheckState.PartiallyChecked, Qt.CheckState.Unchecked))
        set_use("Small", Qt.CheckState.Checked)
        self.assertEqual(use("button"), Qt.CheckState.Checked)
        # The eye hides what is in it, also in the view.
        eye = lambda label: table.cellWidget(row(label), 5)
        hidden = lambda: {key[1] for key in panel.part_eyes.hidden()}
        eye("Small").click()
        self.assertEqual((hidden(), eye("seam").accessibleName()), ({"button", "seam"}, "Show seam"))
        eye("seam").click()
        self.assertEqual((hidden(), eye("Small").accessibleName()), ({"button"}, "Hide Small"))
        eye("Small").click()
        eye("Small").click()
        self.assertEqual(hidden(), set())
        # A problem in it is told on its row.
        self.click_row("inlet")
        self.list_menu("Move to", "Small")
        os.rename(self.dir / "inlet.grim", self.dir / "away.grim")
        panel.preview_button.click()
        self.wait()
        self.assertEqual(texts("Small")[2], "●")
        self.assertIn("inlet.grim", table.item(row("Small"), 4).toolTip())
        os.rename(self.dir / "away.grim", self.dir / "inlet.grim")
        self.back_in_the_window()
        self.assertEqual(texts("Small")[2], "✓")
        self.click_row("inlet")
        self.list_menu("Move to", "No folder")
        # A part that is picked in the view is shown in its folder.
        self.click_row("Small")
        QTest.keyClick(table, Qt.Key.Key_Left)
        self.assertEqual(self.listed(), ["Body", "+Small*", "inlet"])
        panel.pick_part("line", "seam")
        self.assertEqual(self.listed(), ["Body", "Small", ">button", ">seam*", "inlet"])
        self.click_row("Small", arrow=True)
        QTest.keyClick(table, Qt.Key.Key_Right)
        self.assertEqual(self.listed(), ["Body", "Small*", ">button", ">seam", "inlet"])
        QTest.mouseDClick(table.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, self.row_place("Small"))
        self.assertEqual(self.listed(), ["Body", "+Small*", "inlet"])

    def test_a_new_part_goes_into_the_selected_folder(self):
        panel = self.panel
        self.with_parts()
        self.click_row("Body")
        self.new_folder("Latches")
        self.latches("bolts.csv")
        write_latch(self.dir / "latch.grim")
        with self.part_dialogs({}):
            self.drop("bolts.csv", "latch.grim")
        self.assertEqual(self.listed(), ["Body", "Latches", ">Latch*", "inlet", "button", "seam"])
        # Files that are dropped on a folder go into it, whichever row is selected.
        self.click_row("Body")
        self.new_folder("More")
        self.click_row("inlet")
        self.latches("others.csv", ["0.05,0.1,0.1,0"])
        shutil.copy(self.dir / "latch.grim", self.dir / "others.grim")
        with self.part_dialogs({}):
            self.drop("others.csv", "others.grim", on=("folder", ("More",)))
        self.assertEqual(self.listed(), ["Body", "Latches", ">Latch", "More", ">Others*", "inlet", "button", "seam"])
        # That holds for this drop alone. A new name of a part keeps its place, and a part that is removed leaves it.
        self.assertIsNone(panel._folder_of_files)
        self.drag_row("inlet", "More")
        panel.show_part("piece", "inlet")
        panel._piece_edited("inlet", dict(panel._piece_record("inlet"), name="top inlet"))
        self.assertIn(">top inlet*", self.listed())
        panel.remove_part_button.click()
        self.wait()
        self.assertEqual(panel.model.values.folders.within(("More",)), [("point", "Others")])

    def test_folders_are_saved_and_leave_the_result_as_it_is(self):
        panel, title = self.panel, lambda: self.panel.vehicle_title.text()
        self.with_parts()
        self.builds()
        plain = load(self.dir / "body_vehicle.grim")
        self.assertEqual(title(), "Vehicle: body_vehicle")
        self.click_row("seam")
        self.new_folder("Lines", lambda: self.list_menu("Move to", "New folder"))
        self.click_row("Lines")
        self.new_folder("Upper")
        # It is a change to save, but the plan and the result stay those of the vehicle.
        self.assertEqual((title(), len(panel._result_files())), ("Vehicle: body_vehicle (not saved)", 2))
        self.assertTrue(panel._validated_plan_current)
        panel.save_vehicle_action.trigger()
        rows = [row.rstrip("*") for row in self.listed()]
        self.click_row("Lines", arrow=True)
        self.assertEqual(title(), "Vehicle: body_vehicle")          # what is closed is not part of it
        panel._new_vehicle()
        self.assertEqual((self.listed(), panel.model.values.folders.parts), (["Body*"], {}))
        self.recent()["body_vehicle"].trigger()
        self.wait()
        self.assertEqual(([row.rstrip("*") for row in self.listed()], title()), (rows, "Vehicle: body_vehicle"))
        self.assertEqual(len(panel._result_files()), 2)
        self.builds(QMessageBox.Yes)
        for name, values in load(self.dir / "body_vehicle.grim").items():
            if np.asarray(values).dtype.kind in "fc":
                np.testing.assert_array_equal(values, plain[name], name)

    def test_a_copy_of_the_vehicle_with_all_its_files(self):
        panel = self.panel

        def copies(name):
            """**Save copy with files…** into this folder; (what it proposed, what is said then)."""
            with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.dir / name), "")) as window:
                panel.save_copy_action.trigger()
                self.wait()
            return Path(window.call_args[0][2]).name, panel.status_label.text()

        there = lambda name: {path.relative_to(self.dir / name).as_posix()
                              for path in (self.dir / name).rglob("*") if path.is_file()}
        self.with_parts()
        self.click_row("seam")
        self.new_folder("Lines", lambda: self.list_menu("Move to", "New folder"))
        files = {"Body/body.grim", "Body/box.stl", "Lines/seam.grim", "Lines/seam.csv", "Parts/button.grim",
                 "Parts/buttons.csv", "Parts/inlet.grim", *(f"body_vehicle.assembly.{end}" for end in (
                     "json", "points.csv", "lines.csv"))}
        self.assertEqual(copies("first"), ("body_vehicle files", "Saved first with all files of the vehicle."))
        self.assertEqual(there("first"), files)
        # The open vehicle is still the one without a file.
        self.assertEqual((panel.vehicle_title.text(), panel._recipe_path), ("New vehicle", None))
        self.builds()
        self.assertEqual(copies("second")[1], "Saved second with all files of the vehicle.")
        self.assertEqual(there("second"), files | {"body_vehicle.grim", "body_parts.grim"})
        self.assertEqual(copies("second")[1], "second exists already. Give the new folder another name.")
        # A result from before a change is not that of this vehicle.
        panel.shadow.click()
        self.wait()
        self.assertEqual(copies("third")[1], "Saved third with all files of the vehicle. "
                                             "The result is not in it: build the vehicle again first.")
        self.assertEqual(there("third"), files)
        os.remove(self.dir / "seam.csv")
        self.assertIn("Saved fourth without seam.csv: not found.", copies("fourth")[1])
        self.assertEqual(there("fourth"), files - {"Lines/seam.csv"})
        # A copy opens with its folders and its own files, wherever it is.
        panel._recipe_dirty = False
        os.rename(self.dir / "second", self.dir / "kept")
        for name in ("body.grim", "seam.grim", "inlet.grim"):
            os.remove(self.dir / name)
        panel.load_recipe_path(self.dir / "kept" / "body_vehicle.assembly.json")
        self.wait()
        self.assertEqual((self.next_step, panel.status_label.text(), panel._recipe_dirty), ("Ready to build.", "", False))
        self.assertEqual([row.rstrip("*") for row in self.listed()], ["Body", "Lines", ">seam", "inlet", "button"])
        self.assertEqual(len(panel._result_files()), 2)
        self.assertTrue(all(Path(path).is_relative_to(self.dir / "kept") for path in all_files(panel.model.values)))

    def test_a_second_copy_does_not_go_into_the_first(self):
        """A file window that is given a folder that is there opens in it."""
        self.body_and_mesh()
        for name in ("body_vehicle files", "body_vehicle files 2", "body_vehicle files 3"):
            with mock.patch.object(QFileDialog, "getSaveFileName", side_effect=lambda *given: (given[2], "")):
                self.panel.save_copy_action.trigger()
                self.wait()
            self.assertEqual(self.panel.status_label.text(), f"Saved {name} with all files of the vehicle.")
            self.assertTrue((self.dir / name / "body_vehicle.assembly.json").is_file())

    def test_a_result_from_before_a_file_was_solved_again_is_an_old_one(self):
        """Also when GRIM's window was in front all the time, as when its PO Solver tab saved the body again."""
        panel, vehicle, body = self.panel, self.dir / "body_vehicle.assembly.json", self.dir / "body.grim"
        self.with_parts()

        def built_and_solved_again():
            self.builds(QMessageBox.Yes if vehicle.exists() else None)
            self.assertEqual((self.next_step[:5], len(panel._result_files())), ("Done.", 2))
            self.assertTrue(read_feature_assembly_recipe(vehicle).result_is_current)
            later = body.stat().st_mtime_ns + 10**9
            os.utime(body, ns=(later, later))

        def is_old(next_step="Ready to build."):
            self.wait()
            self.assertEqual((panel._result_files(), self.next_step), ((), next_step))
            panel.save_vehicle_action.trigger()
            self.wait()
            self.assertEqual(panel.status_label.text(), "Saved body_vehicle.assembly.json.")
            self.assertFalse(read_feature_assembly_recipe(vehicle).result_is_current)

        with self.subTest("Save"):
            built_and_solved_again()
            panel.save_vehicle_action.trigger()
            is_old()
        with self.subTest("copy"):
            built_and_solved_again()
            with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.dir / "kept"), "")):
                panel.save_copy_action.trigger()
                self.wait()
            self.assertEqual(panel.status_label.text(), "Saved kept with all files of the vehicle. "
                                                        "The result is not in it: build the vehicle again first.")
            self.assertFalse((self.dir / "kept" / "body_vehicle.grim").exists())
            is_old()
        with self.subTest("check"):
            built_and_solved_again()
            panel.preview_button.click()
            is_old("Placements checked. 2 things to check, or build now.")
        with self.subTest("another tab was shown"):
            built_and_solved_again()
            QApplication.sendEvent(panel, QShowEvent())
            is_old()

    def test_an_opened_vehicle_notices_a_part_that_was_solved_again(self):
        """Also a point or a line part, which is known to be in use only once the CSVs are read."""
        panel, vehicle, kept = self.panel, self.dir / "body_vehicle.assembly.json", self.dir / "kept"
        self.with_parts()
        self.builds()
        built = vehicle.read_bytes()

        def is_current():
            """Whether the result goes into a copy of the vehicle with its files."""
            shutil.rmtree(kept, ignore_errors=True)
            with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(str(kept), "")):
                panel.save_copy_action.trigger()
                self.wait()
            self.assertEqual((kept / "body_vehicle.grim").exists(), bool(panel._result_files()))
            return bool(panel._result_files())

        for name in ("seam.grim", "button.grim", "inlet.grim", "body.grim", "box.stl", "buttons.csv"):
            with self.subTest(name):
                same, file = name.endswith("csv"), self.dir / name      # the points stay as they were read
                vehicle.write_bytes(built)
                panel._recipe_dirty = False
                panel.load_recipe_path(vehicle)
                self.wait()
                self.assertTrue(panel._result_files())
                before = file.stat()
                os.utime(file, ns=(before.st_atime_ns, before.st_mtime_ns + 10**9))
                self.assertEqual(is_current(), same)
                panel.preview_button.click()
                self.wait()
                panel.save_vehicle_action.trigger()
                self.wait()
                self.assertEqual((is_current(), read_feature_assembly_recipe(vehicle).result_is_current), (same, same))
                os.utime(file, ns=(before.st_atime_ns, before.st_mtime_ns))

    def test_a_folder_name_stays_with_its_vehicle(self):
        """A name that is being typed is not for the folder of that name in another vehicle that is opened then."""
        panel, other = self.panel, self.dir / "other.assembly.json"
        self.with_parts()
        self.click_row("button")
        self.new_folder("Small", lambda: self.list_menu("Move to", "New folder"))
        panel.save_recipe_path(other)
        self.click_row("Small")
        panel.folder_name.setText("Large")
        panel._folder_name_entered()                        # which renames it a moment later
        panel._recipe_dirty = False
        panel.load_recipe_path(other)
        self.wait()
        self.assertEqual([row.rstrip("*") for row in self.listed()], ["Body", "Small", ">button", "inlet", "seam"])
        self.assertFalse(panel._recipe_dirty)

    def test_an_eye_hides_a_part_in_the_view_alone(self):
        from GRIM_Backend.ui.palette import APPLICATION_PALETTES
        panel, scene = self.panel, self.workspace.scene_model
        shown = lambda: {name or kind for group, (kind, name, _ids) in self.workspace._part_groups.items()
                         if scene.group(group).visible}
        self.workspace.resize(1300, 800)
        self.workspace.show()
        self.assertEqual(self.eyes(), {})
        self.body_and_mesh()
        self.assertEqual(self.eyes(), {"body": True})   # nothing for the header to hide
        self.add_seam()
        self.add_button()
        everything = {"body": True, "button": True, "seam": True, "all": True}
        self.assertEqual((self.eyes(), shown()), (everything, {"body", "button", "seam"}))
        panel._recipe_dirty = False
        parts, selected, limits = self.parts(), panel._selected_part, self.canvas._limits().tolist()
        self.click_eye("seam")
        self.assertEqual((self.eyes(), shown()), ({**everything, "seam": False, "all": False}, {"body", "button"}))
        # The vehicle, the selected part, the check of the placements and the camera stay.
        self.assertEqual((self.parts(), panel._selected_part, self.canvas._limits().tolist()), (parts, selected, limits))
        self.assertFalse(panel._recipe_dirty)
        self.assertTrue(panel._preview_is_current)
        # A hidden part still counts, and stays hidden when the vehicle is drawn again.
        saved = []
        for _ in range(2):
            with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):  # replace the file
                panel.build_button.click()
                self.wait()
            saved.append(RcsGrid.load(panel.output_picker.path()))
            self.click_eye(None)
        self.assertEqual(saved[0].rcs.tobytes(), saved[1].rcs.tobytes())
        self.assertGreater(np.abs(saved[0].rcs - RcsGrid.load(str(self.dir / "body.grim")).rcs).max(), 1e-3)
        # The header hides all but the body, and shows all if anything is hidden.
        self.assertEqual((self.eyes(), shown()), (
            {"body": True, "button": False, "seam": False, "all": False}, {"body"}))
        self.click_eye("")
        self.assertIn("Click an eye in the parts list", self.canvas._feedback_artist.get_text())
        self.click_eye(None)
        self.assertEqual((self.eyes(), shown()), (everything, {"body", "button", "seam"}))
        self.click_eye("seam")
        self.click_eye("")
        self.set_checked("button", Qt.Unchecked)    # which draws the vehicle again
        self.assertEqual((self.eyes(), shown()), ({"body": False, "seam": False, "all": False}, set()))
        self.click_eye("")
        # A part that is left out is not drawn, so it has no eye.
        self.assertEqual((self.eyes(), shown()), ({"body": True, "seam": False, "all": False}, {"body"}))
        self.assertEqual(sum(not each.isHidden() for each in panel.parts_table.viewport().findChildren(QToolButton)), 3)
        # One that is removed does not show again before the vehicle is redrawn.
        self.set_checked("button", Qt.Checked)
        self.click_eye("button")
        self.assertEqual((self.eyes()["button"], shown()), (False, {"body"}))
        panel.show_part("point", "button")
        panel.remove_part_button.click()
        self.assertEqual(shown(), {"body"})
        self.wait()
        self.assertEqual((self.eyes(), shown()), ({"body": True, "seam": False, "all": False}, {"body"}))
        # The ink follows the theme, and the selected row.
        for name in ("Windows Classic", "Dark"):
            palette = APPLICATION_PALETTES[name]
            self.workspace.apply_application_palette(palette)
            panel.show_part("line", "seam")
            for row, ink in ((0, palette["text"]), (1, "#ffffff")):
                icon = panel.parts_table.cellWidget(row, 5).icon().pixmap(16, 16).toImage()
                self.assertEqual({icon.pixelColor(x, y).name() for x in range(icon.width()) for y in range(icon.height())
                                  if icon.pixelColor(x, y).alpha() == 255}, {ink})
        # Another vehicle starts with everything shown.
        path = self.dir / "vehicle.assembly.json"
        panel.save_recipe_path(path)
        panel._load_recipe_file(str(path))
        self.wait()
        self.assertEqual((self.eyes(), shown()), ({"body": True, "seam": True, "all": True}, {"body", "seam"}))
        self.click_eye("seam")
        panel.clear_all()
        self.assertEqual((self.eyes(), panel.part_eyes.hidden()), ({}, frozenset()))

    def test_the_mouse_on_an_eye_selects_nothing(self):
        """The rule for the cell at the mouse makes Qt follow the mouse in the list, and give the keyboard to an eye there."""
        from GRIM_Backend.ui.palette import APPLICATION_PALETTES
        from GRIM_Backend.ui.theme import build_qss
        panel = self.panel
        self.with_parts()
        panel.show_part("body")
        self.workspace.setStyleSheet(build_qss(APPLICATION_PALETTES["Dark"]))
        self.workspace.resize(1400, 900)
        self.workspace.show()
        self.workspace.activateWindow()
        self.app.processEvents()
        self.assertTrue(self.workspace.isActiveWindow())
        for row in range(panel.parts_table.rowCount()):
            eye = panel.parts_table.cellWidget(row, 5)
            QTest.mouseMove(self.workspace.windowHandle(), eye.mapTo(self.workspace, eye.rect().center()))
            self.app.processEvents()
            self.assertTrue(eye.underMouse())
            self.assertEqual((panel.parts_table.marked_rows(), eye.hasFocus()), ([0], False))

    def loose_marks(self):
        """Where the 3-D view marks points off the surface."""
        from GRIM_Backend.assembly.workspace import _LOOSE_GROUP_ID
        groups = self.workspace.scene_model.group_ids
        return self.workspace.scene_model.group(_LOOSE_GROUP_ID).geometry.round(6).tolist() if _LOOSE_GROUP_ID in groups else []

    def test_points_off_the_surface_are_told(self):
        """In the window, on the page, in the parts list and in the 3-D view; a button moves them."""
        panel = self.panel
        self.floating()
        with self.part_dialogs(dict(response="seam.grim")), mock.patch.object(
                LineDialog, "accept", autospec=True, side_effect=LineDialog.accept) as accepted:
            self.drop("door.csv")
        dialog, = accepted.call_args.args
        self.assertEqual(dialog.check.text(), "Point 3 is 0.004 m above the surface (allowed: 0.001 m).")
        self.assertEqual(dialog.lines.item(0, 4).text(), "0.004")
        self.assertTrue(dialog.form.isRowVisible(dialog.onto_surface))
        dialog.onto_surface.setChecked(True)
        self.assertEqual(dialog.check.text(), "All 5 points are on the surface.")
        self.assertEqual(panel.status_label.text(), "Added door from door.csv. " + "Point 3 is 0.004 m above the surface "
                         "(allowed: 0.001 m).")
        said = "door is 0.004 m above the surface at 0.1, 0.25, 0.104"
        self.assertEqual(self.parts()["line", "door"][3], said)
        self.assertEqual(self.next_step, f"1 thing left: {said}.")
        self.assertFalse(panel.build_button.isEnabled())
        self.assertEqual(self.loose_marks(), [[0.1, 0.25, 0.104]])
        badge = lambda: self.canvas._stage_artist.get_text()
        self.assertEqual(badge(), "NOT ALL ON THE SURFACE")
        # A part that the view hides has no marks there. It still counts for the badge.
        panel.part_eyes.toggle(("line", "door"))
        self.assertEqual((self.loose_marks(), badge()), ([], "NOT ALL ON THE SURFACE"))
        panel.part_eyes.toggle(("line", "door"))
        self.assertEqual(self.loose_marks(), [[0.1, 0.25, 0.104]])
        # The marks follow the distance that the build accepts, under Checks and options.
        panel.phase_tol.setValue(60.0)
        for limit, count, text in ((0.3, 0, ""), (0.04, 1, "NOT ALL ON THE SURFACE")):      # only a problem is told
            panel.skin_tol.setValue(limit)
            self.assertEqual((len(self.loose_marks()), badge()), (count, text))
        panel.skin_tol.setValue(0.001 / 0.0254)
        panel.phase_tol.setValue(15.0)
        panel.show_part("body")
        panel._fix_next_requirement()
        self.assertEqual(panel._selected_part, ("line", "door"))
        controls = panel.vehicle_feature_controls["line"]
        shown = lambda name: controls[name].isVisibleTo(panel)
        self.assertEqual((controls["notice"].text(), controls["placement"].text()),
                         (f"Door is{said[7:]}. The build accepts up to 0.001 m.", "1 line"))
        self.assertTrue(shown("notice") and shown("fix"))
        self.workspace.show()
        for width in (1100, 1700):
            self.workspace.resize(width, 700)
            for _ in range(5):
                self.app.processEvents()
            self.assertGreaterEqual(controls["notice"].height(), controls["notice"].heightForWidth(controls["notice"].width()))
        controls["fix"].click()
        self.assertEqual(panel.status_label.text(), "Moved door onto the surface.")
        self.wait()
        self.assertEqual([row[:2] for row in self.line_rows()["door"]], list(zip(self.DOOR, self.DOOR[1:])))
        self.assertEqual((controls["placement"].text(), self.loose_marks()), ("1 line, on the surface", []))
        self.assertEqual((badge(), self.canvas._stage_artist.get_visible()), ("", False))
        self.assertFalse(shown("notice") or shown("fix"))
        # Points are told in the same way.
        with self.part_dialogs(dict(name_edit="button")) as asked:
            self.drop("buttons.csv", "button.grim")
        self.assertEqual(asked, [("buttons.csv", "button.grim", "")])
        said = "point button0.2 of button is 0.005 m below the surface at 0.195, 0.2, 0"
        self.assertEqual({key: part[3] for key, part in self.parts().items()},
                         {("body", ""): "", ("line", "door"): "", ("point", "button"): said})
        self.assertEqual(self.loose_marks(), [[0.195, 0.2, 0.0]])
        # Left out, a point does no harm.
        panel.model.set_feature_instance_enabled("point", "button0.2", False)
        panel._mark_preview_stale()
        panel._schedule_geometry_preview()
        self.wait()
        self.assertEqual((self.next_step, self.loose_marks()), ("Ready to build.", []))
        panel.model.set_feature_instance_enabled("point", "button0.2", True)
        panel._mark_preview_stale()
        panel._schedule_geometry_preview()
        self.wait()
        panel.show_part("point", "button")
        panel.vehicle_feature_controls["point"]["fix"].click()
        self.wait()
        self.assertEqual((self.next_step, self.parts()["point", "button"]), ("Ready to build.", ("2 points", "button.grim", 2, "")))
        with open(panel.model.values.point_locations_csv, newline="") as stream:
            np.testing.assert_allclose([[float(row[name]) for name in "xyz"] for row in csv.DictReader(stream)],
                             [[0.2, 0.1, 0.0], [0.2, 0.2, 0.0]])
        panel.build_button.click()
        self.wait()
        self.assertIn("Done", self.next_step)
        # Far off there is nothing to move onto. Wrong units are the usual reason.
        self.units(panel.coordinate_units, "inches")
        self.assertRegex(self.parts()["line", "door"][3], "^door is 3.8 in below the surface")
        panel.show_part("line", "door")
        self.assertTrue(shown("notice"))
        self.assertFalse(shown("fix"))
        self.points_csv("again.csv", self.DOOR)
        self.assertRegex(panel.look_at_lines(self.dir / "again.csv").text,
                         r"^All 5 points are off the surface, by up to 3\.\d in \(allowed: 0\.039 in\)\. "
                         r"In meters they would all be on it\.$")

    def test_a_line_bends_with_the_surface_in_the_units_that_are_right(self):
        """Added in the wrong units, it is laid again when these are corrected."""
        panel = self.panel
        self.round_bodies()
        self.pick(panel.base_picker, self.dir / "tube.grim")
        around = lambda angle, y: [100.0 * np.sin(np.radians(angle)), y, 100.0 * np.cos(np.radians(angle))]
        door = [around(30, -200), around(30, 100), around(65, 100), around(65, -200), around(30, -200)]
        self.points_csv("door.csv", door)
        with self.part_dialogs(dict(response="seam.grim")):
            self.drop("door.csv")
        self.assertRegex(self.parts()["line", "door"][3], r"^door is .* in above the surface")
        self.assertEqual(len(self.line_rows()["door"]), 4)
        panel.show_part("body")
        self.units(panel.coordinate_units, "millimeters")
        self.assertEqual((self.parts()["line", "door"][3], self.next_step, panel._selected_part),
                         ("", "Ready to build.", ("body", "")))
        self.assertGreater(len(self.line_rows()["door"]), 10)

    def test_the_check_measures_what_the_build_checks(self):
        """The build accepts a line just where the tab says that it is on the surface."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        for name, height, good in (("near", 0.10097, True), ("far", 0.10103, False)):
            with self.subTest(name):
                points = [[0.0, -0.2, 0.1], [0.0, 0.2, height]]
                self.points_csv("line.csv", points)
                self.assertEqual(panel.look_at_lines(self.dir / "line.csv").well, good)
                write_lines(self.dir / "lines.csv", [["line", "seam", 1, *points[0], *points[1], 0, 0, 1, 0, 0, 1]])
                made = lambda: workflow.execute_feature_assembly(self.plan(self.dir / "body.grim", f"{name}.grim"))
                if good:
                    made()
                else:
                    self.assertRaisesRegex(ValueError, "surface|skin", made)

    def test_everything_dropped_at_once(self):
        """Body, mesh and two pairs of a CSV and a response with its name, in any order."""
        panel = self.panel
        self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        self.units(panel.surface_units)
        self.units(panel.coordinate_units)
        for name, x in (("rib", 0.05), ("hatch", -0.05)):
            shutil.copy(self.dir / "seam.grim", self.dir / f"{name}.grim")
            self.points_csv(f"{name}.csv", [[x, -0.2, 0.1], [x, 0.2, 0.1]])
        with self.part_dialogs({}, {}) as said:
            self.drop("rib.csv", "hatch.grim", "body.grim", "rib.grim", "hatch.csv", "box.stl")
        self.assertEqual(said, [("rib.csv", "rib.grim", ""), ("hatch.csv", "hatch.grim", "")])
        self.assertEqual({key[1]: part[:2] for key, part in self.parts().items()},
                         {"": ("1", "body.grim"), "rib": ("1 line", "rib.grim"), "hatch": ("1 line", "hatch.grim")})
        self.assertEqual(self.next_step, "Ready to build.")

    def test_a_mirror_image_off_the_surface_is_told(self):
        """The body is not the same on both sides there."""
        panel = self.panel
        write_stl(self.dir / "box.stl", box() + np.array([0.02, 0.0, 0.0]))
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        self.points_csv("side.csv", [[0.22, -0.2, 0.0], [0.22, 0.2, 0.0]])
        with self.part_dialogs(dict(mirror="x")) as said:
            self.drop("side.csv", "seam.grim")
        self.assertEqual(len(said), 1)
        self.assertRegex(self.parts()["line", "side"][3], r"^line .* of side is 0\.04 m above the surface at -0\.22, ")

    def test_a_canceled_check_changes_nothing(self):
        """So the view is not out of date by it."""
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        drawn = set(self.workspace.scene_model.group_ids)
        panel.preview_button.click()
        self.assertTrue(panel.job_is_running())
        panel.cancel_operation_button.click()
        self.wait()
        self.assertIn("canceled", panel.status_label.text())
        self.assertEqual((self.canvas.preview_stage, self.next_step), ("input", "Ready to build."))
        self.assertEqual(set(self.workspace.scene_model.group_ids), drawn)

    def test_a_mesh_exported_again_is_drawn_again(self):
        """The view follows it when the window is used again. An earlier check no longer counts."""
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        length = lambda: np.ptp(np.asarray(self.workspace.scene_model.bounds())[:, 1])
        before = length()
        panel.preview_button.click()
        self.wait()
        self.assertEqual(self.canvas.preview_stage, "validated")
        write_stl(self.dir / "box.stl", box() * [1.0, 1.5, 1.0])
        QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate))
        self.wait()
        self.assertAlmostEqual(length(), 1.5 * before)
        self.assertEqual((self.canvas.preview_stage, self.next_step), ("input", "Ready to build."))

    def test_a_damaged_response_is_named(self):
        """As when it was cut off while it was copied, or is another kind of file."""
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        for name in ("seam.grim", "button.grim", "body.grim"):
            file = self.dir / name
            whole = file.read_bytes()
            for damaged in (whole[:len(whole) // 2], b"some text"):
                file.write_bytes(damaged)
                panel.preview_button.click()
                self.wait()
                self.assertEqual(panel.status_label.text(), f"{name} is damaged or not a .grim response. "
                                 "Export it again, or choose another file.")
            file.write_bytes(whole)
        # The body's file is looked at before a check, and again when the window is used again.
        self.assertIn("body.grim is damaged", self.next_step)
        QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate))
        self.wait()
        self.assertEqual(self.next_step, "Ready to build.")
        panel.preview_button.click()
        self.wait()
        self.assertEqual(panel.status_label.text(), "")
        # So is one that was solved again.
        self.body("body.grim", np.arange(0.0, 180.0, 30.0))
        QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate))
        self.wait()
        self.assertIn("Azimuth: 0 to 150", panel.body_response_summary.text())
        self.assertFalse(panel._validated_plan_current)

    @contextlib.contextmanager
    def refused(self, *names):
        """These files can't be opened or replaced: on Windows, when another program shares them with nobody.

        For a folder, no file can be made in it.
        """
        opened, replaced, held = open, os.replace, {str(self.dir / name) for name in names}

        def refuse(file, *given, **more):
            if held & {str(file), os.path.dirname(str(file))}:
                raise PermissionError(13, "Permission denied", str(file))
            return opened(file, *given, **more)

        def keep(source, target):
            if str(target) in held:
                raise PermissionError(13, "Access is denied", str(source), None, str(target))
            return replaced(source, target)
        with mock.patch("builtins.open", refuse), mock.patch("io.open", refuse), mock.patch("os.replace", keep):
            yield

    @contextlib.contextmanager
    def shut(self, folder):
        """Without rights to this folder: its files can't be opened, and not even be looked for."""
        def refuse(function):
            def call(file, *given, **more):
                if os.path.dirname(str(file)) == str(self.dir / folder):
                    raise PermissionError(13, "Permission denied", str(file))
                return function(file, *given, **more)
            return call
        with mock.patch("builtins.open", refuse(open)), mock.patch("io.open", refuse(open)), \
                mock.patch("os.stat", refuse(os.stat)):
            yield

    def back_in_the_window(self, window=None):
        QApplication.sendEvent(window or self.panel, QEvent(QEvent.Type.WindowActivate))
        self.wait()

    def test_a_file_that_another_program_uses_is_read_later(self):
        panel, in_use, back_in_the_window = self.panel, self.refused, self.back_in_the_window
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        said = lambda name: f"{name} can't be opened now. Another program may be using it."
        # The body is read when it was saved again, and once more after the other program is done.
        self.body("body.grim", np.arange(0.0, 180.0, 30.0))
        with in_use("body.grim"):
            back_in_the_window()
            self.assertEqual(self.next_step, f"1 thing left: {said('body.grim')}")
        back_in_the_window()
        self.assertEqual(self.next_step, "Ready to build.")
        self.assertIn("Azimuth: 0 to 150", panel.body_response_summary.text())
        # So is the mesh, and the view has the new one.
        length = lambda: np.ptp(np.asarray(self.workspace.scene_model.bounds())[:, 1])
        before = length()
        write_stl(self.dir / "box.stl", box() * [1.0, 1.5, 1.0])
        with in_use("box.stl"):
            for _twice in range(2):
                back_in_the_window()
                self.assertEqual((panel.status_label.text(), length()), (said("box.stl"), before))
        back_in_the_window()
        self.assertEqual(panel.status_label.text(), "")
        self.assertAlmostEqual(length(), 1.5 * before)
        # So is a response of a 3-D part. A check says the same of any file.
        piece = dict(name="inlet", response=str(self.dir / "body.grim"), enabled=True)
        with in_use("body.grim"):
            os.utime(self.dir / "body.grim", (1.0e9, 1.0e9))
            self.assertEqual(piece_problem(piece) + ".", said("body.grim"))
        self.assertEqual(piece_problem(piece), "")
        for name in ("seam.grim", "button.grim"):
            with in_use(name):
                panel.preview_button.click()
                self.wait()
                self.assertEqual(panel.status_label.text(), said(name))
        panel.preview_button.click()
        self.wait()
        self.assertEqual(panel.status_label.text(), "")

    def test_a_file_in_use_or_a_closed_folder_is_named(self):
        """Where parts are added or dropped, where the vehicle is saved, and where the result goes."""
        panel = self.panel
        self.body_and_mesh()
        said = lambda name: f"{name} can't be opened now. Another program may be using it."
        dialog = LineDialog(type(panel.base_picker), panel.add_line, panel.look_at_lines, units="meters")
        self.addCleanup(dialog.deleteLater)
        self.pick(dialog.pickers["response"], self.dir / "seam.grim")
        self.units(panel.coordinate_units)
        csv_file = self.seam_csv("edge.csv")
        with self.refused("edge.csv"):
            self.pick(dialog.csv, csv_file)
            self.assertEqual(dialog.check.text(), said("edge.csv"))
            self.drop("edge.csv")
            self.assertEqual(panel.status_label.text(), said("edge.csv"))
        self.back_in_the_window(dialog)
        self.assertNotIn("edge.csv", dialog.check.text())
        with self.refused("edge.csv"):
            dialog.accept()
            self.assertEqual(dialog.problem.text(), said("edge.csv"))
        with self.refused("seam.grim"):
            before = panel.model.values.base_grim
            self.drop("seam.grim")              # it is not known what it is, and not taken as the body
            self.assertEqual((panel.status_label.text(), panel.model.values.base_grim), (said("seam.grim"), before))
        dialog.accept()
        self.wait()
        self.assertEqual(panel.vehicle_parts()[-1].name, "edge")
        panel.save_recipe_path(self.dir / "study.assembly.json")
        with self.refused("study.assembly.json"):
            panel.save_vehicle_action.trigger()
            self.assertEqual(panel.status_label.text(), said("study.assembly.json"))
        closed = self.dir / "closed"
        closed.mkdir()
        panel.output_picker.set_path(str(closed / "vehicle.grim"))
        panel.output_picker.editing_finished.emit()
        with self.refused("closed"):
            panel.build_button.click()
            self.wait()
        self.assertEqual(panel.status_label.text(), f"GRIM can't write to {closed}. Choose another folder.")

    def test_a_full_drive_is_told_in_plain_words(self):
        """Which one it is, and what a build needs. A write does not name its file."""
        panel, full = self.panel, OSError(errno.ENOSPC, "No space left on device")
        self.body_and_mesh()
        self.add_seam()
        def said(folder, needs=""):
            root = os.path.splitdrive(folder)[0]
            drive = f"drive {root[:-1]}" if root else f"the drive of {folder}"
            return f"There is not enough space on {drive}{needs}. Free some, or choose another folder."
        with mock.patch.object(fields, "_feature_assembly_disk_free_bytes", return_value=0):
            panel.build_button.click()
            self.wait()
        self.assertRegex(panel.status_label.text(), "^" + re.escape(said(self.dir, "+")).replace(
            r"\+", r": the build needs about [\d.e+-]+ GB") + "$")
        with mock.patch.object(fields.np, "savez", side_effect=full), mock.patch.object(
                fields.np, "savez_compressed", side_effect=full):
            panel.build_button.click()
            self.wait()
        self.assertEqual(panel.status_label.text(), said(self.dir))
        for named in ((), (str(self.dir / "box.stl"), None, str(self.dir / "copy" / "Body" / "box.stl"))):
            with self.subTest(named), mock.patch.object(shutil, "copy2", side_effect=OSError(*full.args, *named)), (
                    mock.patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.dir / "copy"), ""))):
                panel._save_copy()
                self.wait()
                self.assertEqual(panel.status_label.text(), said(self.dir / "copy" / "Body"))
        with mock.patch.object(shutil, "copyfile", side_effect=OSError(*full.args)), self.assertRaises(OSError) as raised:
            panel.save_recipe_path(self.dir / "study.assembly.json")
        self.assertEqual(in_words(raised.exception), said(self.dir))
        self.assertEqual(in_words(OSError(*full.args)),
                         "There is not enough space on the drive. Free some, or choose another folder.")
        with mock.patch.object(os, "path", ntpath):
            self.assertEqual(in_words(OSError(*full.args, "D:\\runs\\a.grim")),
                             "There is not enough space on drive D. Free some, or choose another folder.")

    def test_points_of_earlier_edits_do_not_pile_up(self):
        """GRIM's own folder holds those of the open vehicle, and of the ones that were never saved."""
        panel, own = self.panel, self.panel._draft_path.parent
        own.mkdir(parents=True)
        (own / "vehicle_point_other.csv").write_text("of another window", encoding="utf-8")
        held = lambda: sorted(path.name for path in own.glob("vehicle_*.csv") if path.name != "vehicle_point_other.csv")
        used = lambda: sorted(Path(path).name for path in (
            panel.model.values.point_locations_csv, panel.model.values.line_locations_csv) if path)
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        for _again in range(3):
            panel.use_points("point", "button", self.dir / "buttons.csv")
        self.assertEqual((len(held()), held()), (2, used()))
        never_saved = used()
        panel._new_vehicle()
        self.assertEqual(held(), never_saved)
        self.recent()["body, not saved (when)"].trigger()
        self.wait()
        panel.use_points("point", "button", self.dir / "buttons.csv")
        self.assertEqual(len(held()), 3)                    # what was left without being saved can still be opened
        panel.save_recipe_path(self.dir / "study.assembly.json")
        self.assertEqual((held(), used()), ([], ["study.assembly.lines.csv", "study.assembly.points.csv"]))
        self.assertEqual(self.recent(), {})
        panel.use_points("point", "button", self.dir / "buttons.csv")
        self.assertEqual(len(held()), 1)                    # an edit is not saved yet
        panel._drop_last_point_files()                      # as GRIM ends
        self.assertEqual(held(), [])
        panel.load_recipe_path(self.dir / "study.assembly.json")
        self.wait()
        self.assertIn(("line", "seam"), self.parts())
        self.assertEqual(self.next_step, "Ready to build.")
        self.assertTrue((own / "vehicle_point_other.csv").exists())

    def test_a_folder_made_during_a_build_gets_its_name(self):
        panel, go_on = self.panel, threading.Event()
        self.with_parts()
        build = panel.model.assemble_validated

        def slow(*given, **more):
            go_on.wait(30)
            return build(*given, **more)

        self.click_row("button")
        with mock.patch.object(panel.model, "assemble_validated", slow, create=True):
            panel.build_button.click()
            end = time.time() + 30
            while panel._active_kind != "build" and time.time() < end:
                self.app.processEvents()
            try:
                self.assertTrue(panel.job_is_running())
                self.assertFalse(panel.coordinate_units.isEnabled())
                self.new_folder("Small", lambda: self.list_menu("Move to", "New folder"))
                self.assertTrue(panel.job_is_running())
                self.assertEqual([row.rstrip("*") for row in self.listed()], ["Body", "Small", ">button", "inlet", "seam"])
            finally:
                go_on.set()
            self.wait()
        self.assertIn("Done", self.next_step)
        saved = read_feature_assembly_recipe(panel._recipe_path).values
        self.assertEqual(saved.folders.of(("point", "button")), ("Small",))

    def test_a_folder_without_rights_does_not_lock_the_tab(self):
        """Such as that of a colleague: a check ends, and says which file it is about."""
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        theirs = self.dir / "theirs"
        theirs.mkdir()
        shutil.copy(self.dir / "box.stl", theirs)
        self.pick(panel.surface_picker, theirs / "box.stl")
        self.assertEqual(self.next_step, "Ready to build.")
        with self.shut("theirs"):
            panel.preview_button.click()
            self.wait()
            self.assertFalse(panel.job_is_running())
            self.assertEqual(panel.status_label.text(), "box.stl can't be opened now. Another program may be using it.")
        self.pick(panel.surface_picker, self.dir / "box.stl")
        self.assertEqual(self.next_step, "Ready to build.")

    def test_a_missing_file_that_is_back_is_noticed(self):
        """Such as on a network drive that was away: when the window is used again, as long as it takes."""
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        vehicle = self.dir / "study.assembly.json"
        panel.save_recipe_path(vehicle)
        panel.load_recipe_path(vehicle)         # and with it, the CSV files beside it
        self.wait()
        placed = sorted(path.name for path in self.dir.glob("study*.csv"))
        self.assertEqual(placed, ["study.assembly.lines.csv", "study.assembly.points.csv"])
        for name in ("box.stl", "body.grim", "seam.grim", "button.grim", *placed):
            asked = f"1 thing left: {name} was not found."
            for opened in (False, True) if name in placed else (False,):    # missed by a check, or on opening
                with self.subTest(name, opened=opened):
                    os.rename(self.dir / name, self.dir / "away")
                    if opened:
                        panel.load_recipe_path(vehicle)
                    else:
                        panel.preview_button.click()
                    self.wait()
                    self.assertIn(asked, self.next_step)
                    self.assertFalse(panel.find_files_button.isHidden())
                    if name == "body.grim":
                        self.assertEqual(panel.body_response_summary.text(), "body.grim was not found.")
                    elif name.endswith(".grim"):
                        kind = "line" if name == "seam.grim" else "point"
                        panel.show_part(kind, name[:-5])
                        self.assertEqual(panel.vehicle_feature_controls[kind]["info"].text(), f"{name} was not found.")
                    self.assertNotIn("No such file", panel.status_label.text())     # Python's own words
                    self.assertFalse(panel.files_changed())         # nothing to read yet
                    self.back_in_the_window()
                    self.assertIn(asked, self.next_step)
                    os.rename(self.dir / "away", self.dir / name)
                    self.back_in_the_window()
                    self.assertEqual((self.next_step, panel.status_label.text(), panel._recipe_dirty),
                                     ("Ready to build.", "", False))
                    self.assertFalse(panel.files_changed())
                    self.assertTrue(panel.find_files_button.isHidden())
                    self.assertEqual({part.response for part in panel.vehicle_parts()},
                                     {"body.grim", "seam.grim", "button.grim"})

    def saves_as(self, name, answer=None):
        """**Save as…** with this file name, and the answer if it is asked something; what it proposed."""
        with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.dir / name) if name else "", "")) as window, \
                mock.patch.object(QMessageBox, "question", return_value=answer) as question:
            self.panel.save_vehicle_as_action.trigger()
        self.assertEqual(question.called, answer is not None)
        return Path(window.call_args[0][2]).name

    def builds(self, answer=None):
        """Build with this answer if it is asked something; what that names."""
        with mock.patch.object(QMessageBox, "question", return_value=answer) as question:
            self.panel.build_button.click()
            self.wait()
        self.assertEqual(question.called, answer is not None)
        return re.findall(r"• (.*)", question.call_args[0][2]) if question.called else []

    def recent(self):
        """The entries of **Recent**: {what they read: action}."""
        self.panel._list_recent()
        return {re.sub(r"\(\w+ \d+, \d+:\d\d [AP]M\)", "(when)", action.text()): action
                for action in self.panel.recent_menu.actions()}

    def test_a_build_saves_the_vehicle(self):
        """In a file beside the result, or in the one that it has."""
        panel, title = self.panel, lambda: self.panel.vehicle_title.text()
        there = lambda: {path.name for path in self.dir.glob("*.assembly.*") if path.suffix != ".lock"}
        files = lambda name: {f"{name}.assembly.{end}" for end in ("json", "points.csv", "lines.csv")}
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        self.assertEqual(self.builds(), [])
        self.assertIn("Done. Saved body_vehicle.grim and body_parts.grim.", self.next_step)
        self.assertEqual((title(), there(), panel.status_label.text()),
                         ("Vehicle: body_vehicle", files("body_vehicle"), ""))
        # A script builds the same from it.
        first = load(self.dir / "body_vehicle.grim")
        run_recipe(self.dir / "body_vehicle.assembly.json", acknowledge_warnings=True)
        np.testing.assert_array_equal(load(self.dir / "body_vehicle.grim")["rcs_power"], first["rcs_power"])
        # Its own file is saved again without a question.
        self.set_checked("button", Qt.Unchecked)
        self.assertEqual(title(), "Vehicle: body_vehicle (not saved)")
        self.assertEqual(self.builds(QMessageBox.Yes), ["body_vehicle.grim", "body_parts.grim"])
        self.assertEqual(title(), "Vehicle: body_vehicle")
        excluded = lambda name: read_feature_assembly_recipe(
            self.dir / f"{name}.assembly.json").values.excluded_point_placement_ids
        self.assertEqual(excluded("body_vehicle"), {"button1"})
        # A result under another name is another vehicle; the first one stays as it was built.
        self.set_checked("button", Qt.Checked)
        self.pick(panel.output_picker, self.dir / "with_button.grim")
        self.assertEqual(self.builds(), [])
        self.assertEqual((title(), there()), ("Vehicle: with_button", files("body_vehicle") | files("with_button")))
        self.assertEqual((excluded("body_vehicle"), excluded("with_button")), ({"button1"}, set()))
        # One that belongs to another vehicle is replaced only after a question.
        self.pick(panel.output_picker, self.dir / "body_vehicle.grim")
        os.remove(self.dir / "body_vehicle.grim")
        self.assertEqual(self.builds(QMessageBox.No), ["body_parts.grim", "body_vehicle.assembly.json"])
        self.assertEqual((title(), excluded("body_vehicle")), ("Vehicle: with_button (not saved)", {"button1"}))
        # The result stays when the vehicle can't be saved, and that is told.
        shutil.copy(self.dir / "with_button.assembly.json", self.dir / "third.assembly.json")
        self.pick(panel.output_picker, self.dir / "third.grim")
        with self.refused("third.assembly.json"):
            self.assertEqual(self.builds(QMessageBox.Yes), ["third.assembly.json"])
        self.assertTrue((self.dir / "third.grim").is_file())
        self.assertEqual(panel.status_label.text(), "The vehicle itself was not saved: third.assembly.json can't be "
                                                    "opened now. Another program may be using it.")
        self.assertEqual((title(), there()), ("Vehicle: with_button (not saved)", {
            "third.assembly.json", *files("body_vehicle"), *files("with_button")}))

    def test_a_vehicle_is_saved_under_a_name(self):
        """It proposes that of the result, and the result follows it, so that a copy has its own."""
        panel, output = self.panel, lambda: Path(self.panel.output_picker.path()).name
        saved = lambda name: Path(read_feature_assembly_recipe(self.dir / f"{name}.assembly.json").values.output_grim).name
        self.assertEqual(self.saves_as(""), "vehicle.assembly.json")            # canceled
        self.body_and_mesh()
        self.add_seam()
        # A new one has no file yet.
        with mock.patch.object(QFileDialog, "getSaveFileName", return_value=("", "")) as window:
            panel.save_vehicle_action.trigger()
        self.assertEqual(Path(window.call_args[0][2]).name, "body_vehicle.assembly.json")
        self.assertEqual(self.saves_as("study"), "body_vehicle.assembly.json")
        self.assertEqual((panel.vehicle_title.text(), panel.status_label.text(), output(), saved("study")),
                         ("Vehicle: study", "Saved study.assembly.json.", "study.grim", "study.grim"))
        self.assertTrue(panel.vehicle_title.toolTip().endswith("study.assembly.json"))
        self.assertEqual(self.saves_as("copy"), "study.assembly.json")
        self.assertEqual((output(), saved("copy"), saved("study")), ("copy.grim", "copy.grim", "study.grim"))
        # A name that another vehicle has is asked about.
        self.saves_as("study", QMessageBox.No)
        self.assertEqual((panel.vehicle_title.text(), output()), ("Vehicle: copy", "copy.grim"))
        # The user's own name for the result stays, and no input is ever written over.
        self.pick(panel.output_picker, self.dir / "mine.grim")
        self.assertEqual(panel.vehicle_title.text(), "Vehicle: copy (not saved)")
        self.saves_as("third")
        self.assertEqual((output(), saved("third")), ("mine.grim", "mine.grim"))
        # study.json is another vehicle than study.assembly.json, with points and lines of its own.
        lines = lambda name: Path(read_feature_assembly_recipe(self.dir / name).values.line_locations_csv)
        first, text = lines("study.assembly.json"), lines("study.assembly.json").read_bytes()
        panel._change_part_settings("line", mirror="x")
        self.saves_as("study.json")
        self.assertEqual((lines("study.assembly.json"), first.read_bytes()), (first, text))
        self.assertNotEqual(lines("study.json"), first)
        self.saves_as("body")
        self.assertEqual(output(), "body_vehicle.grim")
        panel.save_vehicle_action.trigger()                                     # and into its own file, without a window
        self.assertEqual(panel.status_label.text(), "Saved body.assembly.json.")

    def test_a_vehicle_saved_as_another_works_on_its_own_points(self):
        """So it needs none of the first one's files, and no change of that one reaches it."""
        panel = self.panel
        placed = lambda values: {Path(values.point_locations_csv).name, Path(values.line_locations_csv).name}
        saved = lambda name: placed(read_feature_assembly_recipe(self.dir / f"{name}.assembly.json").values)
        own = lambda name: {f"{name}.assembly.{kind}.csv" for kind in ("points", "lines")}
        power = lambda name: load(self.dir / f"{name}.grim")["rcs_power"]
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        self.saves_as("first")
        self.assertEqual((placed(panel.model.values), self.next_step), (own("first"), "Ready to build."))
        self.saves_as("second")
        self.assertEqual((placed(panel.model.values), self.next_step), (own("second"), "Ready to build."))
        self.assertEqual(self.builds(), [])
        # The first one goes. What was built still shows its parts, and the next build needs nothing of it.
        for path in self.dir.glob("first.assembly.*"):
            path.unlink()
        self.set_checked("button", Qt.Unchecked)
        panel.save_vehicle_action.trigger()
        self.assertEqual((panel.status_label.text(), saved("second")), ("Saved second.assembly.json.", own("second")))
        self.assertEqual(self.builds(QMessageBox.Yes), ["second.grim", "second_parts.grim"])
        # A build under another name makes another vehicle, with points of its own.
        self.pick(panel.output_picker, self.dir / "third.grim")
        self.assertEqual(self.builds(), [])
        self.assertEqual((placed(panel.model.values), saved("third"), saved("second")), (own("third"), own("third"), own("second")))
        np.testing.assert_array_equal(power("third"), power("second"))
        for path in self.dir.glob("second.assembly.*"):
            path.unlink()
        self.set_checked("button", Qt.Checked)
        self.assertEqual(self.builds(QMessageBox.Yes), ["third.grim", "third_parts.grim"])
        # One that was saved by an earlier version, with the points of a vehicle that is gone.
        vehicle = self.dir / "third.assembly.json"
        vehicle.write_text(vehicle.read_text(encoding="utf-8").replace("third.assembly.points", "gone.assembly.points"),
                           encoding="utf-8")
        panel.load_recipe_path(vehicle)
        self.wait()
        self.assertEqual((placed(panel.model.values), self.next_step), (own("third"), "Ready to build."))

    def test_a_points_file_that_is_deleted_while_the_vehicle_is_open(self):
        """GRIM still has the points: Save and Build write the file again, and every change of the parts works."""
        panel, name = self.panel, "study.assembly.lines.csv"
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        self.saves_as("study")
        file = self.dir / name
        before = {path: path.read_bytes() for path in self.dir.glob("study.assembly.*.csv")}
        write_points(self.dir / "more.csv", [["button1", "button", 0.05, 0.2, 0.1, 0, 0, 1, 1, 0, 0]])
        changes = (("remove a part", lambda: panel.remove_vehicle_feature("point", "button")),
                   ("remove this part", lambda: panel.remove_vehicle_feature("line", "seam")),
                   ("read its CSV again", lambda: panel.use_points("line", "seam", panel.points_source("line", "seam"))),
                   ("another part", lambda: panel.add_copies(str(self.dir / "button.grim"), str(self.dir / "more.csv"), "more")))
        for number, (word, change) in enumerate(changes):
            with self.subTest(word):
                panel.load_recipe_path(self.dir / "study.assembly.json")
                self.wait()
                file.unlink()
                change()
                self.wait()
                self.assertEqual((self.next_step, file.exists()), ("Ready to build.", False))
                self.assertEqual(self.saves_as(f"copy{number}"), "study.assembly.json")
                self.assertEqual((self.dir / f"copy{number}.assembly.lines.csv").exists(), word != "remove this part")
                file.write_bytes(before[file])
        panel.load_recipe_path(self.dir / "study.assembly.json")
        self.wait()
        for path in before:
            path.unlink()
        panel.save_vehicle_action.trigger()
        self.assertEqual(panel.status_label.text(), "Saved study.assembly.json.")
        self.assertEqual({path: path.read_bytes() for path in self.dir.glob("study.assembly.*.csv")}, before)
        for path in before:
            path.unlink()
        self.assertEqual(self.builds(), [])
        self.assertEqual({path: path.read_bytes() for path in self.dir.glob("study.assembly.*.csv")}, before)
        # The points that are only in GRIM's own folder, too.
        self.points_csv("seam.csv", ("top", [[0.05, -0.2, 0.1, 0, 0, 1], [0.05, 0.1, 0.1, 0, 0, 1]]), columns="x,y,z,nx,ny,nz")
        panel.use_points("line", "seam", str(self.dir / "seam.csv"))
        changed = Path(panel.model.values.line_locations_csv)
        self.assertEqual(changed.parent, panel._draft_path.parent)
        kept = changed.read_bytes()
        changed.unlink()
        panel.save_vehicle_action.trigger()
        self.assertEqual(panel.status_label.text(), "Saved study.assembly.json.")
        self.assertEqual(file.read_bytes(), kept)
        self.assertEqual(list(panel._draft_path.parent.glob("vehicle_*")), [])

    def test_a_vehicle_is_not_saved_without_its_points(self):
        """When it was opened, they were gone already."""
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        self.saves_as("study")
        moved = self.dir / "moved"
        moved.mkdir()
        shutil.copy(self.dir / "study.assembly.json", moved)
        before = (moved / "study.assembly.json").read_bytes()
        panel.load_recipe_path(moved / "study.assembly.json")
        self.wait()
        panel.save_vehicle_action.trigger()
        self.assertEqual(panel.status_label.text(), "study.assembly.lines.csv was not found.")
        self.assertEqual([path.name for path in moved.iterdir()], ["study.assembly.json"])
        self.assertEqual((moved / "study.assembly.json").read_bytes(), before)

    def test_recent_vehicles(self):
        """Also those that were never saved, by the name of their body."""
        panel = self.panel
        self.assertEqual((self.recent(), panel.recent_menu.menuAction().isEnabled()), ({}, False))
        panel._new_vehicle()                        # nothing to keep
        self.assertEqual(self.recent(), {})
        self.body_and_mesh()
        self.add_seam()
        kept = self.parts()
        self.assertEqual(self.recent(), {})         # the one that is open is not listed
        panel._new_vehicle()
        self.wait()
        self.assertEqual((list(self.recent()), panel.status_label.text(), len(self.parts())),
                         (["body, not saved (when)"], "", 1))
        self.recent()["body, not saved (when)"].trigger()
        self.wait()
        self.assertEqual((panel.vehicle_title.text(), self.parts(), self.next_step),
                         ("New vehicle", kept, "Ready to build."))
        self.assertEqual(self.recent(), {})
        # Once it is saved, that is what is listed.
        self.saves_as("study")
        other = self.dir / "other"
        other.mkdir()
        self.saves_as("other/study")
        panel._new_vehicle()
        self.assertEqual(list(self.recent()), ["study  (other)", f"study  ({self.dir.name})"])
        self.assertEqual([action.toolTip() for action in self.recent().values()],
                         [str(place / "study.assembly.json") for place in (other, self.dir)])
        # One that was deleted since is told, and no longer listed.
        os.remove(other / "study.assembly.json")
        self.recent()["study  (other)"].trigger()
        self.assertIn("study.assembly.json was not found", panel.status_label.text())
        self.assertEqual(list(self.recent()), ["study"])
        self.recent()["study"].trigger()
        self.wait()
        self.assertEqual((panel.vehicle_title.text(), panel.status_label.text(), self.recent()), ("Vehicle: study", "", {}))
        # What changed in the files of a vehicle is said when it is opened.
        write_point_response(self.dir / "seam.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))
        self.drop("study.assembly.json")
        self.assertEqual(panel.status_label.text(), "seam.grim changed since this vehicle was saved.")

    def test_recent_vehicles_on_a_server_that_does_not_answer(self):
        """Nothing is asked of it, as each question can take 20 seconds, and it stays in the list."""
        panel, away = self.panel, Path(tempfile.gettempdir()).anchor + "server_that_is_away"
        self.body_and_mesh()
        self.saves_as("study")
        text = (self.dir / "study.assembly.json").read_text(encoding="utf-8")
        there = json.loads(text)
        there["values"]["base_grim"] = f"{away}/far.grim"
        panel._draft_path.parent.mkdir(parents=True, exist_ok=True)
        panel._draft_path.with_name("left.assembly.json").write_text(json.dumps(there), encoding="utf-8")
        panel._draft_path.with_name("odd.assembly.json").write_text("[]", encoding="utf-8")      # not from GRIM
        panel._remember_vehicle(f"{away}/their.assembly.json")
        asked, stat = [], os.stat

        def noted(path, *rest, **more):
            if "server_that_is_away" in str(path):
                asked.append(str(path))
            return stat(path, *rest, **more)

        panel._new_vehicle()
        with mock.patch.object(os, "stat", noted), mock.patch.object(os, "lstat", noted):
            listed = list(self.recent())
            panel._remember_vehicle(self.dir / "study.assembly.json")
        self.assertEqual((sorted(listed), asked), (["far, not saved (when)", "study", "their"], []))
        with mock.patch.object(os.path, "isdir", return_value=False):       # its share can't be reached
            self.recent()["their"].trigger()
        self.assertIn("was not found", panel.status_label.text())
        self.assertIn("their", self.recent())

    def test_work_is_kept_whatever_was_typed_last(self):
        """A number by halves does not cost the vehicle, and it is unsaved until another one is there."""
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        self.set_checked("seam", Qt.Unchecked)
        kept = self.parts()
        panel.body_turn.setText("-")
        panel._new_vehicle()
        self.wait()
        self.assertEqual((panel.body_turn.text(), len(self.parts())), ("", 1))
        self.recent()["body, not saved (when)"].trigger()
        self.wait()
        self.assertEqual((panel.body_turn.text(), self.parts()), ("", kept))
        # The changes are given up for a vehicle that can't be opened then.
        self.saves_as("study")
        self.set_checked("seam", Qt.Checked)
        (self.dir / "broken.assembly.json").write_text("{", encoding="utf-8")
        with mock.patch.object(QMessageBox, "warning", return_value=QMessageBox.StandardButton.Discard) as asked:
            panel._load_recipe_file(self.dir / "broken.assembly.json")
            self.assertIn("broken.assembly.json is not valid", panel.status_label.text())
            self.assertEqual(panel.vehicle_title.text(), "Vehicle: study (not saved)")
            self.assertTrue(panel.request_close())
            panel._new_vehicle()
            self.assertEqual((asked.call_count, panel.vehicle_title.text(), panel._recipe_dirty), (3, "New vehicle", False))
        self.assertTrue(panel.request_close())

    def test_what_is_being_typed_counts_when_grim_is_closed(self):
        """The X of the window does not end the typing, as a click on a button does."""
        panel = self.panel
        self.with_parts()
        self.new_folder("Lines")
        for field, text in ((panel.folder_name, "Seams"), (panel.study_fields["study_frequencies_ghz"], "3")):
            self.saves_as("study", QMessageBox.Yes if (self.dir / "study.assembly.json").exists() else None)
            self.wait()
            if field is not panel.folder_name:
                panel._go_to_requirement("Study scope")
            field.setFocus()
            field.selectAll()
            QTest.keyClicks(field, text)
            self.assertFalse(panel._recipe_dirty)
            with mock.patch.object(QMessageBox, "warning", return_value=QMessageBox.StandardButton.Save) as asked:
                self.assertTrue(panel.request_close())
            self.assertEqual(asked.call_count, 1)
        saved = read_feature_assembly_recipe(self.dir / "study.assembly.json").values
        self.assertEqual((saved.folders.all(), saved.study_frequencies_ghz), ([("Seams",)], (3.0,)))

    def test_a_vehicle_with_changes_is_not_lost(self):
        panel = self.panel
        self.body_and_mesh()
        self.saves_as("study")
        self.add_seam()
        with mock.patch.object(QMessageBox, "warning", return_value=QMessageBox.StandardButton.Cancel) as asked:
            self.assertFalse(panel.request_close())
            panel._new_vehicle()
        self.assertEqual([call[0][2] for call in asked.call_args_list], [
            f"study has changes that are not saved. Save them before you {what}?" for what in ("close GRIM", "start a new one")])
        self.assertIn(("line", "seam"), self.parts())
        with mock.patch.object(QMessageBox, "warning", return_value=QMessageBox.StandardButton.Save):
            panel._new_vehicle()
        self.assertEqual(len(self.parts()), 1)
        self.recent()["study"].trigger()
        self.wait()
        self.assertIn(("line", "seam"), self.parts())

    def test_moved_files_are_found_in_one_folder(self):
        panel, vehicle = self.panel, self.dir / "study.assembly.json"
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        self.set_checked("button", Qt.Unchecked)            # also what is left out for now is found
        self.assertTrue(panel.find_files_button.isHidden())
        panel.save_recipe_path(vehicle)
        kept, moved = self.parts(), ("body.grim", "box.stl", "seam.grim", "button.grim", "seam.csv", "buttons.csv")

        def move(where):
            (self.dir / where).mkdir(parents=True)
            for name in moved:
                shutil.move(self.dir / name, self.dir / where / name)

        def find(folder):
            with mock.patch.object(QFileDialog, "getExistingDirectory", return_value=str(self.dir / folder)) as window:
                panel.find_files_button.click()
            self.wait()
            return window.call_args[0][1:]

        move("moved/responses")
        panel.load_recipe_path(vehicle)
        self.wait()
        self.assertEqual((self.next_step, self.canvas.feedback_text),
                         ("3 things left. Next: body.grim was not found.", "body.grim was not found"))
        self.assertFalse(panel.find_files_button.isHidden())
        (self.dir / "empty").mkdir()
        find("empty")
        self.assertEqual((panel.status_label.text(), panel._recipe_dirty), ("None of the missing files is in empty.", False))
        # A folder with too many files, a whole drive, and one that the user may not enter.
        find_by_name = vehicle_file.find_by_name
        with mock.patch.object(vehicle_file, "find_by_name", lambda *found, **more: find_by_name(*found, **more, seconds=-1.0)):
            find("")
            self.assertEqual(panel.status_label.text(),
                             f"{self.dir.name} has too many files to look through. Choose a folder in it.")
        with mock.patch.object(vehicle_file, "find_by_name", return_value=({}, [], False)):
            find(self.dir.anchor)
            self.assertEqual(panel.status_label.text(),
                             f"{self.dir.anchor} has too many files to look through. Choose a folder in it.")
        with mock.patch.object(Path, "is_dir", side_effect=PermissionError):
            self.assertEqual(find("empty")[1], str(self.dir))
        self.assertEqual(find("moved"), ("Find body.grim, box.stl, seam.grim", str(self.dir)))
        self.assertEqual((self.parts(), self.next_step, panel.status_label.text(), panel.vehicle_title.text()),
                         (kept, "Ready to build.", "", "Vehicle: study (not saved)"))
        self.assertTrue(panel.find_files_button.isHidden())
        values = panel.model.values
        self.assertEqual({Path(path).parent.name for path in all_files(values) if ".assembly." not in path}, {"responses"})
        self.assertEqual(Path(values.output_grim).parent, self.dir)         # the result stays where it was wanted
        # The one in the folder itself counts before those in the folders of it. Of two others it can't know which.
        for name in ("more/one", "more/two"):
            (self.dir / name).mkdir(parents=True)
            shutil.copy(self.dir / "moved/responses/seam.grim", self.dir / name)
        panel.load_recipe_path(vehicle)
        self.wait()
        find("")
        self.assertEqual((panel.status_label.text(), self.next_step), (
            "Several files are named seam.grim. Choose the right one in its part.", "1 thing left: seam.grim was not found."))
        shutil.copy(self.dir / "more/one/seam.grim", self.dir / "more")
        find("more")
        self.assertEqual((panel.status_label.text(), self.next_step), ("", "Ready to build."))
        self.assertEqual(Path(panel.line_mapping.mapping()["seam"]).parent.name, "more")
        # A file of that name with something else in it is told, as when the vehicle is opened.
        (self.dir / "other").mkdir()
        write_point_response(self.dir / "other/button.grim", handed_point_response(4.0, 4.0, 0.02, 3.0))
        first = shutil.move(self.dir / "moved/responses/button.grim", self.dir / "first.grim")
        panel.load_recipe_path(vehicle)
        self.wait()
        find("moved")
        find("other")
        self.assertEqual(panel.status_label.text(), "button.grim changed since this vehicle was saved.")
        shutil.move(first, self.dir / "moved/responses/button.grim")
        # Files that are back where they were are just read.
        panel.load_recipe_path(vehicle)
        self.wait()
        for name in moved:
            shutil.copy(self.dir / "moved/responses" / name, self.dir)
        find("empty")
        self.assertEqual((panel.status_label.text(), self.next_step, panel.vehicle_title.text()),
                         ("", "Ready to build.", "Vehicle: study"))

    def test_a_file_that_another_part_uses_is_not_found_for_a_missing_one(self):
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        self.latches()
        for name, power in (("small", 4.0), ("large", 9.0)):
            (self.dir / name).mkdir()
            write_latch(self.dir / name / "latch.grim", field=np.full((181, 46, 3), power + 0j))
            panel.add_copies(str(self.dir / name / "latch.grim"), str(self.dir / "latches.csv"), name)
            self.wait()
        self.saves_as("study")
        used = lambda: {name: Path(path).parent.name for name, path in panel.point_mapping.mapping().items()}

        def find():
            with mock.patch.object(QFileDialog, "getExistingDirectory", return_value=str(self.dir)):
                panel.find_files_button.click()
            self.wait()
        moved = (self.dir / "large/latch.grim").read_bytes()
        (self.dir / "large/latch.grim").unlink()
        self.drop("study.assembly.json")
        find()
        self.assertEqual((used(), self.next_step, panel.status_label.text()), (
            {"small": "small", "large": "large"}, "1 thing left: latch.grim was not found.",
            f"None of the missing files is in {self.dir.name}."))
        # Two parts can share a file: the one that it was saved with is taken, also if the other has it already.
        (self.dir / "new").mkdir()
        (self.dir / "new/latch.grim").write_bytes(moved)
        self.pick(panel.vehicle_feature_controls["point"]["response"], self.dir / "new/latch.grim")
        (self.dir / "small/latch.grim").unlink()
        find()
        self.assertEqual((used(), self.next_step), ({"small": "new", "large": "new"}, "Ready to build."))

    def test_a_damaged_response_never_silences_build(self):
        """Each damage has its own kind of error. All are told with the file's name, and gone once it is right."""
        def unpackable(content):
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                starts = [each.header_offset + 80 + len(each.filename) for each in archive.infolist()]
            for start in starts:
                content = content[:start] + b"\xff" * 8 + content[start + 8:]
            return content

        def other_version(content):         # of zip, asked for by the first entry of the list at its end
            at = content.index(b"PK\x01\x02") + 6
            return content[:at] + b"\x63" + content[at + 1:]

        panel, names = self.panel, ("body.grim", "seam.grim", "button.grim", "inlet.grim")
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        panel.add_piece(self.body("inlet.grim", np.arange(0.0, 360.0, 30.0)))
        for name in names:                  # as the solvers write them
            with np.load(self.dir / name) as held:
                fields = dict(held)
            np.savez_compressed(self.dir / "small.npz", **fields)
            os.replace(self.dir / "small.npz", self.dir / name)
        self.back_in_the_window()
        panel.build_button.click()
        self.wait()
        self.assertIn("Done.", self.next_step)
        self.pick(panel.output_picker, self.dir / "new.grim")
        damages = dict(
            unpackable=unpackable, start_lost=lambda content: content[700:], empty=lambda content: b"",
            cut=lambda content: content[:len(content) // 2], other_version=other_version,
            middle_lost=lambda content: content[:len(content) // 3] + content[len(content) // 3 + 700:])
        for name in names:
            whole = (self.dir / name).read_bytes()
            # The window itself reads the files of the body and of a part in place.
            for damage, change in list(damages.items())[:2 if name in ("seam.grim", "button.grim") else None]:
                with self.subTest(name, damage=damage), mock.patch.object(sys, "excepthook") as escaped:
                    (self.dir / name).write_bytes(change(whole))
                    self.back_in_the_window()
                    panel.build_button.click()
                    self.wait()
                    self.assertIn(f"{name} is damaged or not a .grim response. Export it again, or choose another file.",
                                  (self.next_step.split(": ", 1)[-1], panel.status_label.text()))
                    if name == "body.grim":
                        self.assertIn("body.grim is damaged", panel.body_response_summary.text())
                    self.assertFalse((self.dir / "new.grim").exists())
                    (self.dir / name).write_bytes(whole)
                    self.back_in_the_window()
                    self.assertEqual((self.next_step, panel.status_label.text()), ("Ready to build.", ""))
                    self.assertEqual(escaped.call_args_list, [])

    def test_a_response_with_another_ending(self):
        """All files can be chosen in the file dialogs. Whatever they hold, the page goes on."""
        panel, choose = self.panel, "choose a response that ends in .grim; {} does not."
        (self.dir / "table.csv").write_text("x,y,z\n1,2,3\n")
        (self.dir / "nothing.txt").write_bytes(b"")
        others = ["table.csv", "nothing.txt", "half.bak"]
        damaged = "{} is damaged or not a .grim response. Export it again, or choose another file."
        with mock.patch.object(sys, "excepthook") as escaped:
            self.body_and_mesh()
            (self.dir / "half.bak").write_bytes((self.dir / "body.grim").read_bytes()[:3000])
            self.add_seam()
            self.add_button()
            panel.add_piece(self.body("inlet.grim", np.arange(0.0, 360.0, 30.0)))
            for kind, name, picker, right, said in (
                    ("body", "", panel.base_picker, "body.grim", "Clean-body response must use the .grim extension."),
                    ("point", "button", panel.vehicle_feature_controls["point"]["response"], "button.grim", choose),
                    ("line", "seam", panel.vehicle_feature_controls["line"]["response"], "seam.grim", choose),
                    ("piece", "Inlet", panel.piece_page.picker, "inlet.grim", damaged)):
                panel.show_part(kind, name)
                for other in others:
                    with self.subTest(kind, other=other):
                        self.pick(picker, self.dir / other)
                        self.assertEqual(self.next_step.split(": ", 1)[-1], said.format(other))
                        if kind == "body":
                            self.assertEqual(panel.body_response_summary.text(), damaged.format(other))
                        self.pick(picker, self.dir / right)
                        self.assertEqual(self.next_step, "Ready to build.")
        escaped.assert_not_called()

    def test_a_damaged_response_is_not_taken(self):
        """Neither dropped nor in the window of a new part."""
        panel, said = self.panel, "other.grim is damaged or not a .grim response."
        self.body_and_mesh()
        self.add_seam()
        self.add_button()
        parts = self.parts()
        (self.dir / "other.grim").write_bytes((self.dir / "body.grim").read_bytes()[:3000])
        self.assertTrue(self.drop("other.grim"))
        self.assertIn(said, panel.status_label.text())
        other, whole = str(self.dir / "other.grim"), str(self.dir / "seam.grim")
        line = dict(points_csv=str(self.dir / "seam.csv"), name="gap", mirror=False, flip_drawing=False,
                    onto_surface=False)
        part = dict(name="gap", mirror=False, onto_surface=False, stand_up=False)
        for add, entries in ((panel.add_line, dict(line, response=other, without_gap="")),
                             (panel.add_line, dict(line, response=other, without_gap=whole)),
                             (panel.add_line, dict(line, response=whole, without_gap=other)),
                             (panel.add_part, dict(part, response=other, without_gap="", points_csv="")),
                             (panel.add_part, dict(part, response=other, without_gap=str(self.dir / "body.grim"),
                                                   points_csv="")),
                             (panel.add_part, dict(part, response=other, without_gap="",
                                                   points_csv=str(self.dir / "buttons.csv")))):
            with self.subTest(entries), self.assertRaisesRegex(ValueError, said):
                add(entries)
        self.assertEqual(self.parts(), parts)
        # A line is held against the surface, for which the body's file is looked at too. So in a script.
        for content in (b"", b"some text", (self.dir / "body.grim").read_bytes()[700:]):
            with self.subTest(content=content[:9]), self.assertRaisesRegex(ValueError, said):
                (self.dir / "other.grim").write_bytes(content)
                headless.Vehicle(other, units="meters").add_line(whole, line["points_csv"])

    def test_the_same_output_name_again_builds_at_the_first_click(self):
        """Return in Save as, the same file chosen, or another name in between: the build did save there."""
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        out, other = self.dir / "study.grim", self.dir / "other.grim"
        checks = []
        prepare = panel.model.prepare_preview

        def build(name, checked):
            self.pick(panel.output_picker, name)
            checks.clear()
            before = _publication_snapshot(name)
            with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes), \
                    mock.patch.object(panel.model, "prepare_preview",
                                      lambda *given, **more: checks.append(1) or prepare(*given, **more)):
                panel.build_button.click()
                self.wait()
            self.assertEqual(panel.status_label.text(), "")
            self.assertIn(f"Done. Saved {name.name}", self.next_step)
            self.assertNotEqual(_publication_snapshot(name), before)
            self.assertEqual(len(checks), checked)

        build(out, 1)
        build(out, 1)                       # it is checked anew, as the last check did not see the file
        self.pick(panel.output_picker, other)
        build(out, 1)
        build(other, 0)                     # nothing was saved there after the check
        build(out, 0)
        build(out, 1)
        # A check after the build saw the files.
        panel.preview_button.click()
        self.wait()
        build(out, 0)

    def test_a_folder_without_rights_is_a_missing_file(self):
        """Also for a 3-D part in place and a gap around the body."""
        panel, theirs = self.panel, self.dir / "theirs"
        self.round_bodies()
        self.inlet()
        theirs.mkdir()
        for name in ("tube.grim", "notched.grim", "inlet_minus_clean.grim"):
            shutil.copy(self.dir / name, theirs)
        self.pick(panel.base_picker, self.dir / "tube.grim")
        panel.add_piece(str(theirs / "inlet_minus_clean.grim"))
        panel.add_ring(str(theirs / "notched.grim"), str(theirs / "tube.grim"), "Joint")
        self.wait()
        self.assertEqual(self.next_step, "Ready to build.")
        with self.shut("theirs"):
            panel.shadow.click()
            self.wait()
            self.assertIn("2 things left. Next: find the missing file notched.grim of Joint.", self.next_step)
            self.back_in_the_window()
            self.assertIn("2 things left.", self.next_step)
        self.back_in_the_window()
        self.assertEqual(self.next_step, "Ready to build.")

    def test_a_saved_vehicle_stays_saved_when_its_body_is_solved_again(self):
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        panel.save_recipe_path(self.dir / "study.assembly.json")
        for modified in (False, True):
            if modified:
                panel.shadow.click()
                self.wait()
            self.body("body.grim", np.arange(0.0, 180.0, 30.0 if modified else 60.0))
            write_stl(self.dir / "box.stl", box() * [1.0, 1.5 if modified else 1.25, 1.0])
            QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate))
            self.wait()
            self.assertEqual(panel._recipe_dirty, modified)

    def test_a_changed_csv_is_read_again(self):
        """The vehicle keeps the points that were read; it tells when the CSV has others now."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        path = self.points_csv("top.csv", [[0, -0.2, 0.1], [0, 0.2, 0.1]])
        with self.part_dialogs({}):
            self.drop("top.csv", "seam.grim")
        self.assertEqual(self.next_step, "Ready to build.")
        controls = panel.vehicle_feature_controls["line"]
        ends = lambda: [row[:2] for row in self.line_rows()["top"]]
        saved = save_vehicle(panel.model.values, self.dir / "lined.assembly.json")
        self.assertEqual(json.loads(saved.read_text())["values"]["line_sources"]["top"]["path"], "top.csv")
        self.points_csv("top.csv", [[0.05, -0.2, 0.1], [0.05, 0.2, 0.1]])
        QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate))
        self.wait()
        self.assertEqual(self.next_step, "1 thing left: read top.csv again for top, it was changed.")
        self.assertEqual((controls["notice"].text(), controls["fix"].text(), ends()),
                         ("top.csv was changed after it was read.", "Read it again", [([0, -0.2, 0.1], [0, 0.2, 0.1])]))
        controls["fix"].click()
        self.wait()
        self.assertEqual((self.next_step, ends()), ("Ready to build.", [([0.05, -0.2, 0.1], [0.05, 0.2, 0.1])]))
        # A CSV that is gone does no harm: the points are kept with the vehicle.
        path.unlink()
        panel._update_workflow_readiness()
        self.assertEqual(self.next_step, "Ready to build.")
        # A saved vehicle knows its CSV too.
        self.points_csv("top.csv", [[0.1, -0.2, 0.1], [0.1, 0.2, 0.1]])
        with mock.patch.object(panel, "_confirm_dirty_recipe", return_value=True):
            self.drop(saved.name)
        panel.show_part("line", "top")
        self.assertEqual(controls["csv"].path(), str(path))
        self.assertIn("read top.csv again", self.next_step)
        # A line always has its CSV: an emptied field shows it again.
        self.pick(controls["csv"], "")
        self.assertEqual((controls["csv"].path(), panel.points_source("line", "top")), 2 * (str(path),))
        path.unlink()
        self.assertRaisesRegex(ValueError, "Choose the points CSV of top again first: top.csv was not found",
                               panel.move_onto_surface, "line", "top")

    def test_a_vehicle_whose_lines_are_gone_says_what_to_do(self):
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        saved = write_feature_assembly_recipe(panel.model.values, self.dir / "lined.assembly.json")
        Path(panel.model.values.line_locations_csv).unlink()
        panel.load_recipe_path(saved)
        self.wait()
        panel.show_part("line", "seam")
        self.assertNotEqual(self.next_step, "Ready to build.")
        self.assertIn(("line", ""), self.parts())
        shown = panel.vehicle_feature_controls["line"]["unread"]
        self.assertEqual((panel._selected_part, shown.isHidden()), (("line", ""), False))
        panel.remove_part_button.click()
        self.wait()
        self.assertEqual({key: part[1] for key, part in self.parts().items()}, {("body", ""): "body.grim"})
        self.assertIn("This saves the body alone", self.next_step)
        self.add_seam()
        self.assertEqual((self.parts()["line", "seam"][0], shown.isHidden()), ("2 lines", True))

    def test_a_line_at_a_sharp_edge_takes_the_side_it_runs_on(self):
        """Around a corner of the box each piece faces out of its own side."""
        self.points_csv("over.csv", [[0.0, 0.0, 0.1], [0.2, 0.0, 0.1], [0.2, 0.0, 0.0]])
        line, = self.lay("over.csv", Skin(TriangleSurface(box())))
        np.testing.assert_allclose(line.outward, [2 * [[0, 0, 1]], 2 * [[1, 0, 0]]], atol=1e-9)
        self.assertEqual(len(line.points), 3)

    def test_a_csv_of_points_is_read(self):
        """Its own columns or none, comments and units in the names, and what is wrong with a row."""
        path = self.dir / "points.csv"

        def read(text):
            path.write_text(text)
            return [(line.name, line.points.tolist()) for line in read_lines(path)]

        one = [[1.0, 2.0, 3.0], [4.0, 5.5, -6.0]]
        for text in ("x,y,z\n1,2,3\n4,5.5,-6\n", "1,2,3\n4,5.5,-6", "\ufeffX (in), Y (in), Z (in),note\n1,2,3,a\n\n4,5.5,-6e0,\n,,,\n",
                     "z,part no,y,x\n3,7,2,1\n-6,8,5.5,4\n"):
            with self.subTest(text):
                path.write_text(text, encoding="utf-8")
                self.assertEqual([(line.name, line.points.tolist()) for line in read_lines(path)], [("", one)])
        self.assertEqual(read("Line,x,y,z\nleft,1,2,3\nleft,4,5.5,-6\n2,0,0,0\n2,0,1,0\n"),
                         [("left", one), ("2", [[0, 0, 0], [0, 1, 0]])])
        for text, said in (
                ("", "needs the columns line, x, y, z"), ("a,b\n1,2\n", "needs the columns line, x, y, z"),
                ("x,y,z\n1,2,3\n", "points.csv has only one point. A line needs two."),
                ("line,x,y,z\nA,1,2,3\nA,1,2,4\nB,1,2,3\n", "Line B has only one point."),
                ("x,y,z\n1,2,3\n1,two,3\n", "Row 3 of points.csv: y is not a number: two."),
                ("x,y,z\n1,2,3\n1,2\n", "Row 3 of points.csv: z is missing."),
                ("x,y,z\n1,2,3\n\n1,2,nan\n", "Row 4 of points.csv: z is not a number: nan."),
                ("x,y,z\n1,2,3\n1,2,3\n", "Rows 2 and 3 of points.csv are the same point."),
                ("line,x,y,z\nA,1,2,3\nB,1,2,3\nA,1,2,4\n", "Row 4 of points.csv: the rows of line A are not together."),
                ("x,y,z\n0,0,0\n2,0,0\n1,0,0\n", "turns back on itself at row 3."),
                ("x,y,z,nx,ny,nz\n0,0,0,0,0,0\n2,0,0,0,0,1\n", "an outward direction nx, ny, nz is 0, 0, 0.")):
            with self.subTest(said):
                self.assertRaisesRegex(ValueError, said.replace(".", r"\."), read, text)
        path.write_bytes("line,x,y,z\nT\u00fcr,1,2,3\n".encode("cp1252"))
        with self.assertRaisesRegex(ValueError, "save it as .CSV UTF-8"):
            read_lines(path)
        # The end of a loop is its start, also where the last digit differs.
        read("x,y,z\n0,0,0\n1,0,0\n1,1,0\n0.0000001,0,0\n")
        points = read_lines(path)[0].points
        self.assertEqual(points[-1].tolist(), points[0].tolist())

    # ---- a 3-D part that has a copy at each point of a CSV ---------------------

    def latches(self, name="latches.csv", rows=("0.05,0.2,0.1,55", "-0.05,-0.2,0.1,-90"), columns="x,y,z,angle"):
        (self.dir / name).write_text("\n".join([columns, *rows]) + "\n")
        return self.dir / name

    def test_a_csv_of_copies_is_read(self):
        """Its columns or none, names, units in the header, and what is wrong with a row."""
        path = self.dir / "copies.csv"

        def read(text):
            path.write_text(text, encoding="utf-8")
            found = read_points(path)
            return (list(found.names), found.points.tolist(), *(
                np.where(np.isfinite(each), each, 0.0).tolist() for each in (found.angle_deg, found.outward, found.toward)))

        none = 2 * [[0.0, 0.0, 0.0]]
        for text, names, angles in (
                ("x,y,z\n1,2,3\n4,5.5,-6\n", ["", ""], [0, 0]), ("1,2,3\n4,5.5,-6", ["", ""], [0, 0]),
                ("\ufeffName, X (in), Y (in), Z (in), Angle (deg)\nleft,1,2,3,30\n\nright,4,5.5,-6e0,\n", ["left", "right"], [30, 0]),
                ("angle,z,y,x,part no\n-10,3,2,1,7\n400,-6,5.5,4,8\n", ["", ""], [-10, 400])):
            with self.subTest(text):
                self.assertEqual(read(text), (names, [[1, 2, 3], [4, 5.5, -6]], angles, none, none))
        self.assertEqual(read("x,y,z,nx,ny,nz,roll_x,roll_y,roll_z\n1,2,3,0,0,1,0,1,0\n4,5.5,-6,,,,,,\n")[3:],
                         ([[0, 0, 1], [0, 0, 0]], [[0, 1, 0], [0, 0, 0]]))
        for text, said in (
                ("", "copies.csv needs the columns x, y, z, with one row per copy."),
                ("a,b\n1,2\n", "needs the columns x, y, z"), ("x,y,z\n", "copies.csv has no points."),
                ("line,x,y,z\nA,1,2,3\n", "copies.csv has a line column, so it holds the points of lines."),
                ("x,y,z,angle\n1,2,3,up\n", "Row 2 of copies.csv: angle is not a number: up."),
                ("x,y,z\n1,2,3\n1,,3\n", "Row 3 of copies.csv: y is missing."),
                ("x,y,z\n1,2,3\n1,2,3\n", "Rows 2 and 3 of copies.csv are the same point."),
                ("x,y,z,angle,roll_x,roll_y,roll_z\n1,2,3,30,1,0,0\n", "Row 2 of copies.csv gives the turn twice"),
                ("x,y,z,nx,ny,nz\n1,2,3,0,0,0\n", "Row 2 of copies.csv: the direction nx, ny, nz is 0, 0, 0."),
                ("dataset_id,x,y,z\nbolt,1,2,3\nlatch,1,2,4\n",
                 "copies.csv holds the points of 2 parts, such as bolt and latch. Make one CSV for each.")):
            with self.subTest(said):
                self.assertRaisesRegex(ValueError, said.replace(".", r"\."), read, text)

    def test_the_angle_says_where_the_part_points(self):
        """Seen from above, on the top, below and on a round body; a wall and the tip need a direction."""
        def lay(skin, *rows, **options):
            return lay_points(read_points(self.latches("copies.csv", rows)), skin, scale=1.0, limit=1e-3, **options)

        c, s = np.cos(np.radians(55.0)), np.sin(np.radians(55.0))
        laid = lay(Skin(TriangleSurface(box())), "0.05,0.2,0.1,55", "0.05,0.2,-0.1,55", "0,0,0.1,", "0.2,0,0,", "0.2,0.1,0,90")
        np.testing.assert_allclose(laid.outward, [[0, 0, 1], [0, 0, -1], [0, 0, 1], [1, 0, 0], [1, 0, 0]], atol=1e-9)
        np.testing.assert_allclose(laid.toward, [[c, s, 0], [c, s, 0], [0, 1, 0], [0, 1, 0], [0, 1, 0]], atol=1e-9)
        self.assertEqual(check_points(laid, 1e-3, "inches"), ("All 5 points are on the surface.", True))
        wall = Skin(TriangleSurface(box()))
        self.assertRaisesRegex(ValueError, "Row 3: the surface is a wall here.*roll_x, roll_y, roll_z",
                               lay, wall, "0,0,0.1,20", "0.2,0,0,20")
        self.assertRaisesRegex(ValueError, "Row 2: the surface faces straight along y here", lay, wall, "0,0.5,0,")
        # On the side of a round body the angle holds as seen from above, and nothing points out of the skin.
        tube = Skin(profile=np.array(RingGaps.TUBE))
        lean = np.radians(35.0)
        laid = lay(tube, f"{0.1 * np.sin(lean):.12g},0.1,{0.1 * np.cos(lean):.12g},55")
        along, = laid.toward
        self.assertAlmostEqual(np.degrees(np.arctan2(along[1], along[0])), 55.0, places=6)
        self.assertAlmostEqual(along @ laid.outward[0], 0.0, places=9)
        self.assertLess(along[2], -0.1)         # it follows the skin down
        np.testing.assert_allclose(lay(tube, "0,0.5,0,0", "0,-0.5,0,0").outward, [[0, 1, 0], [0, -1, 0]], atol=1e-12)
        # A point that floats is told, and moved only if that is asked for.
        above = "0,0.1,0.12,"
        self.assertEqual(check_points(lay(tube, above), 1e-3, "meters"),
                         ("The point is 0.02 m above the surface (allowed: 0.001 m).", False))
        np.testing.assert_allclose(lay(tube, above, onto_surface=True).points, [[0, 0.1, 0.1]], atol=1e-9)
        self.assertRaisesRegex(ValueError, "Choose the body's surface mesh first.*nx, ny, nz", lay, Skin(), above)

    def test_the_3d_part_window_shows_what_its_files_need(self):
        panel = self.panel
        self.round_bodies()
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        write_latch(self.dir / "door_latch.grim")
        shutil.copy(self.dir / "door_latch.grim", self.dir / "latches.grim")
        self.latches()
        self.latches("floating.csv", ("0.05,0.2,0.103,",))
        dialog = SolidDialog(panel._picker_type, panel.add_part, panel.look_at_points, units="meters", parent=panel)
        self.addCleanup(dialog.deleteLater)
        response, without = dialog.pickers.values()
        rows = lambda: [dialog.form.isRowVisible(row) for row in (without, dialog.csv, dialog.mirror, dialog.onto_surface)]

        def choose(picker, name):
            picker.set_path(str(self.dir / name) if name else "")
            picker.editing_finished.emit()

        self.assertEqual((rows(), dialog.name_edit.text()), ([False, True, False, False], ""))
        self.assertEqual(dialog.csv.edit.placeholderText(), "Empty: stays where it was solved")
        # A CSV brings the response of its name along, but a chosen one stays.
        choose(dialog.csv, "latches.csv")
        self.assertEqual((Path(response.path()).name, dialog.name_edit.text()), ("latches.grim", "Latches"))
        choose(response, "door_latch.grim")
        choose(dialog.csv, "latches.csv")
        self.assertEqual((Path(response.path()).name, dialog.name_edit.text()), ("door_latch.grim", "Door latch"))
        self.assertEqual((rows(), dialog.check.text()), ([False, True, True, False], "Both points are on the surface."))
        choose(dialog.csv, "floating.csv")
        self.assertEqual((rows(), dialog.check.text()), (
            [False, True, True, True], "The point is 0.003 m above the surface (allowed: 0.001 m)."))
        # A round body of GHOST with a gap all the way around needs the one without it, and no points.
        choose(dialog.csv, "")
        choose(response, "notched.grim")
        self.assertEqual((rows(), dialog.form.labelForField(response).text()), ([True, False, False, False], "With the gap:"))
        for name, points, said in (
                ("", "", "Choose the 3-D response of the part."), ("seam.grim", "", "seam.grim is a 2-D response"),
                ("notched.grim", "", "notched.grim is a whole round body, with nothing subtracted."),
                ("door_latch.grim", "seam.grim", "")):
            choose(response, name)
            choose(dialog.csv, points)
            dialog.accept()
            self.assertTrue(dialog.problem.text() if points else dialog.problem.text().startswith(said), dialog.problem.text())
        self.assertEqual(len(self.parts()), 1)

    def test_a_3d_part_stays_in_place_or_has_copies(self):
        """The CSV is given and taken away on its page. Built, saved, opened again and read again."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        panel.body_turn.setText("0")
        panel.body_turn.editingFinished.emit()
        write_latch(self.dir / "latch.grim")
        with self.part_dialogs(dict(response="latch.grim", name_edit="Latch")) as asked:
            panel.add_part_actions["piece"].trigger()
        self.assertEqual(asked, [("", "", "")])
        self.assertEqual(panel._selected_part, ("piece", "Latch"))
        self.assertRegex(self.parts()["piece", "Latch"][3], "does not hold .* of the body's (azimuths|elevations)")
        self.latches()
        self.pick(panel.piece_page.csv, self.dir / "latches.csv")
        part = "point", "Latch"
        self.assertEqual({key: each[:3] for key, each in self.parts().items()},
                         {("body", ""): ("1", "body.grim", None), part: ("2 points", "latch.grim", 2)})
        self.assertEqual((panel._selected_part, self.next_step), (part, "Ready to build."))
        self.assertEqual(panel.status_label.text(), "Added Latch at 2 points of latches.csv.")
        controls = panel.vehicle_feature_controls["point"]
        self.assertEqual((controls["csv"].path(), controls["placement"].text()),
                         (str(self.dir / "latches.csv"), "2 points, on the surface"))
        # What it adds is what a direct solution in these two places adds.
        panel.build_button.click()
        self.wait()
        added = amplitude(load(self.dir / "body_parts.grim"))[:, 2, 0, :3]
        c, s = np.cos(np.radians(55.0)), np.sin(np.radians(55.0))
        wanted = sum(latch_field(np.arange(0.0, 360.0, 30.0), (20.0,), np.transpose(
            [along, np.cross([0, 0, 1], along), [0, 0, 1]]), at)[:, 0]
                     for along, at in (([c, s, 0], [0.05, 0.2, 0.1]), ([0, -1, 0], [-0.05, -0.2, 0.1])))
        np.testing.assert_allclose(added, wanted, atol=0.01 * np.abs(wanted).max())
        # The vehicle keeps the points and knows their CSV.
        saved = write_feature_assembly_recipe(panel.model.values, self.dir / "latched.assembly.json")
        self.assertEqual(json.loads(saved.read_text())["values"]["point_sources"]["Latch"]["path"], "latches.csv")
        self.latches(rows=("0.05,0.2,0.1,55",))
        with mock.patch.object(panel, "_confirm_dirty_recipe", return_value=True):
            panel.clear_all()
            self.drop(saved.name)
        self.assertEqual((self.parts()[part][0], self.next_step),
                         ("2 points", "1 thing left: read latches.csv again for Latch, it was changed."))
        panel.show_part(*part)
        controls["fix"].click()
        self.wait()
        self.assertEqual((self.parts()[part][0], self.next_step), ("1 point", "Ready to build."))
        self.assertEqual(panel.status_label.text(), "Latch has the points of latches.csv now.")
        # A CSV that can't be used changes nothing, and none lets the part stay where it was solved.
        self.latches("bad.csv", ("0.05,0.2,0.1,east",))
        self.pick(controls["csv"], self.dir / "bad.csv")
        self.assertIn("angle is not a number: east", panel.status_label.text())
        self.assertEqual((controls["csv"].path(), self.parts()[part][0]), (str(self.dir / "latches.csv"), "1 point"))
        self.pick(controls["csv"], "")
        self.assertEqual({key: each[0] for key, each in self.parts().items()},
                         {("body", ""): "1", ("piece", "Latch"): "in place"})
        self.assertEqual((panel._selected_part, panel.status_label.text()),
                         (("piece", "Latch"), "Latch stays where it was solved now."))
        self.assertEqual(panel.model.values.point_sources, {})

    def test_a_round_part_that_ghost_solved_lying_down(self):
        """The window and the page say so. Only the check box turns the part, and it can be taken back."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        write_latch(self.dir / "latch.grim")
        level = np.arange(0.0, 91.0, 5.0)
        less = RcsGrid.load(write_round_part(self.dir / "less.grim", level, [0.0], lambda angle: (0.0 * angle, 0.0 * angle)))
        RcsGrid.load(write_round_part(self.dir / "whole.grim", level, [0.0])).coherent_subtract(less).save(
            str(self.dir / "bolt.grim"))
        self.latches("bolts.csv", ("0.05,0.2,0.1", "-0.05,-0.2,0.1"), "x,y,z")
        dialog = SolidDialog(panel._picker_type, panel.add_part, panel.look_at_points, units="meters", parent=panel)
        self.addCleanup(dialog.deleteLater)
        choice, lies = dialog.stand_up, "GHOST solved this part lying on its side."

        def choose(picker, name):
            picker.set_path(str(self.dir / name) if name else "")
            picker.editing_finished.emit()
            return dialog.form.isRowVisible(choice), choice.box.isChecked()

        response = dialog.pickers["response"]
        self.assertEqual(choose(response, "bolt.grim"), (False, False))         # without points it isn't turned
        self.assertEqual(choose(dialog.csv, "bolts.csv"), (True, False))
        self.assertEqual((choice.said.text(), choice.box.text()), (lies, "Stand it up"))
        dialog.accept()
        self.assertIn("isn't enough: check Stand it up", dialog.problem.text())
        choice.box.click()
        self.assertEqual(choose(response, "latch.grim"), (False, False))        # another file, asked anew
        self.assertEqual(choose(response, "bolt.grim"), (True, False))
        choice.box.click()
        dialog.accept()
        self.wait()
        part, controls = ("point", "Bolt"), panel.vehicle_feature_controls["point"]
        choice, settings = controls["stand_up"], lambda: panel.model.values.point_response_settings["Bolt"]
        shown = lambda: (not choice.isHidden(), choice.said.text() == lies, choice.box.isChecked())
        self.assertEqual((panel._selected_part, shown(), self.next_step), (part, (True, True, True), "Ready to build."))
        controls["model"].setCurrentIndex(1)
        controls["model"].activated.emit(1)
        self.assertEqual(settings(), {"one_sided": False, "stand_up": True, "mirror": False})
        saved = write_feature_assembly_recipe(panel.model.values, self.dir / "bolted.assembly.json")
        choice.box.click()
        self.assertEqual((settings()["stand_up"], shown()), (False, (True, True, False)))
        self.assertIn("1 thing left: bolt.grim holds azimuths 0 to 90 deg.", self.next_step)
        with mock.patch.object(panel, "_confirm_dirty_recipe", return_value=True):
            panel.clear_all()
            self.drop(saved.name)
        panel.show_part(*part)
        self.assertEqual((shown(), self.next_step), ((True, True, True), "Ready to build."))
        # One that stayed where it was solved gets its points on its page, which then asks.
        self.pick(controls["csv"], "")
        self.assertEqual(panel._selected_part, ("piece", "Bolt"))
        self.pick(panel.piece_page.csv, self.dir / "bolts.csv")
        self.assertEqual((panel._selected_part, shown()), (part, (True, True, False)))
        self.assertIn("1 thing left: bolt.grim holds azimuths 0 to 90 deg.", self.next_step)
        choice.box.click()
        self.assertEqual((shown(), self.next_step), ((True, True, True), "Ready to build."))
        # Another file that doesn't lie on its side is not turned, and has no box once it is unchecked.
        self.pick(controls["response"], self.dir / "latch.grim")
        self.assertEqual((shown(), self.next_step), (
            (True, False, True), "1 thing left: latch.grim doesn't say that GHOST solved it lying on its side. "
                                 "Uncheck Stand it up."))
        self.workspace.show()
        self.workspace.resize(1100, 700)            # its words fit into a narrow window
        for _ in range(5):
            self.app.processEvents()
        for each in (choice.said, choice.box):
            self.assertGreaterEqual(each.width(), each.sizeHint().width())
            self.assertGreaterEqual(each.visibleRegion().boundingRect().width(), each.width())
        choice.box.click()
        self.assertEqual((shown()[0], settings()["stand_up"], self.next_step), (False, False, "Ready to build."))

    def test_what_is_left_out_stays_left_out_when_a_csv_is_read_again(self):
        """It is the copy or line at that place, also when its number changes with the rows before it."""
        from GRIM_Backend.assembly import vehicle_builder
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        write_latch(self.dir / "latch.grim")
        rows = [f"{x},0.2,0.1" for x in (0.0, 0.03, 0.06)]
        path = self.latches(rows=rows, columns="x,y,z")
        panel.add_copies(str(self.dir / "latch.grim"), str(path))
        seams = [[[x, -0.2, 0.1], [x, 0.2, 0.1]] for x in (0.0, 0.03, 0.06)]
        self.points_csv("seams.csv", *zip("abc", seams))
        panel.add_line(dict(points_csv=str(self.dir / "seams.csv"), response=str(self.dir / "seam.grim"), without_gap="",
                            name="Seam", mirror=False, flip_drawing=False, onto_surface=False))
        self.wait()
        values = lambda: panel.model.values

        def left_out(kind):
            ids = {"point": values().excluded_point_placement_ids, "line": values().excluded_line_ids}[kind]
            name = "Latch" if kind == "point" else "Seam"
            return sorted(places[0][0] for each, places in
                          vehicle_builder._places(vehicle_builder._read_rows(values(), kind), kind, name).items() if each in ids)

        for kind, name in (("point", "Latch"), ("line", "Seam")):
            ids = list(vehicle_builder._places(vehicle_builder._read_rows(values(), kind), kind, name))
            (values().excluded_point_placement_ids if kind == "point" else values().excluded_line_ids).add(ids[1])
            self.assertEqual(left_out(kind), ["0.03"])
        self.latches(rows=rows[1:], columns="x,y,z")
        self.points_csv("seams.csv", *zip("bc", seams[1:]))
        panel.use_points("point", "Latch", str(path))
        panel.use_points("line", "Seam", str(self.dir / "seams.csv"))
        self.assertEqual((left_out("point"), left_out("line")), (["0.03"], ["0.03"]))
        # The same copies moved: the numbers tell which one. One that is gone leaves nothing out.
        self.latches(rows=["0.04,0.2,0.1", "0.07,0.2,0.1"], columns="x,y,z")
        panel.use_points("point", "Latch", str(path))
        self.assertEqual(left_out("point"), ["0.04"])
        self.latches(rows=["0.07,0.2,0.1"], columns="x,y,z")
        panel.use_points("point", "Latch", str(path))
        self.assertEqual((left_out("point"), values().excluded_point_placement_ids), ([], set()))
        # Many copies may have one name, or some have none.
        for names in (("bolt", "bolt", "bolt"), ("bolt", "", "bolt 2")):
            with self.subTest(names):
                named = [f"{name},{row}" for name, row in zip(names, rows)]
                self.latches(rows=named, columns="name,x,y,z")
                panel.use_points("point", "Latch", str(path))
                ids = list(vehicle_builder._places(vehicle_builder._read_rows(values(), "point"), "point", "Latch"))
                self.assertEqual(len(ids), 3)
                values().excluded_point_placement_ids.add(ids[1])
                for changed in (named, named[::-1], [*named, "bolt,0.09,0.2,0.1"], named[1:]):
                    self.latches(rows=changed, columns="name,x,y,z")
                    panel.use_points("point", "Latch", str(path))
                    self.assertEqual((self.parts()["point", "Latch"][0], left_out("point")),
                                     (f"{len(changed) - 1} of {len(changed)} points", ["0.03"]))
                values().excluded_point_placement_ids.clear()
        # A part that is left out as a whole stays so, whatever the CSV holds then.
        for kind, name in (("point", "Latch"), ("line", "Seam")):
            self.set_checked(name, Qt.Unchecked)
        self.latches(rows=[f"new {x},{x},0.1,0.1" for x in (0.01, 0.02, 0.05, 0.07)], columns="name,x,y,z")
        self.points_csv("seams.csv", *zip("wxyz", [[[x, -0.1, 0.1], [x, 0.1, 0.1]] for x in (0.01, 0.02, 0.05, 0.07)]))
        panel.use_points("point", "Latch", str(path))
        panel.use_points("line", "Seam", str(self.dir / "seams.csv"))
        self.wait()
        listed = lambda: {part: row[0] for part, row in self.parts().items() if part[0] != "body"}
        off = {("point", "Latch"): "0 of 4 points", ("line", "Seam"): "0 of 4 lines"}
        self.assertEqual(listed(), off)
        for units in ("inches", "meters"):
            self.units(panel.coordinate_units, units)
            self.assertEqual(listed(), off)
        self.set_checked("Latch", Qt.Checked)
        self.assertEqual(listed()["point", "Latch"], "4 points")

    def test_the_same_copies_are_not_added_twice(self):
        """A response counts once at each point, as a part that stays in place does."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        for name in ("latch.grim", "other.grim"):
            write_latch(self.dir / name)
        latch, first = str(self.dir / "latch.grim"), str(self.latches())
        panel.add_copies(latch, first)
        overlap = str(self.latches("more.csv", ("0.1,0.2,0.1", "0.05,0.20,0.1"), "x,y,z"))
        for path, place in ((first, "0.05, 0.2, 0.1"), (overlap, "0.05, 0.2, 0.1")):
            with self.assertRaisesRegex(ValueError, f"latch.grim is at {place} already, as Latch"):
                panel.add_copies(latch, path)
        self.assertEqual(list(self.parts()), [("body", ""), ("point", "Latch")])
        panel.add_copies(str(self.dir / "other.grim"), first)       # another response there, such as a layer on it
        panel.add_copies(latch, str(self.latches("rest.csv", ("0.1,0.2,0.1",), "x,y,z")), name="Rest")
        self.assertEqual([part[0] for part in self.parts().values()][1:], ["2 points", "2 points", "1 point"])

    def test_the_same_line_is_not_added_twice(self):
        """A response counts once along each line, whichever way it runs and however it is divided."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        shutil.copy(self.dir / "seam.grim", self.dir / "other.grim")
        add = lambda path, response="seam.grim", name="", **more: panel.add_line({
            "points_csv": str(path), "response": str(self.dir / response), "without_gap": "", "name": name or path.stem,
            "mirror": False, "flip_drawing": False, "onto_surface": False, **more})
        long = [[0.05, -0.2, 0.1], [0.05, 0.2, 0.1]]
        first = self.points_csv("rim.csv", ("left", [[-0.05, -0.2, 0.1], [-0.05, 0.2, 0.1]]), ("right", long))
        door = self.points_csv("door.csv", [[x, y, -0.1] for x, y in ((0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1), (0, 0))])
        add(first)
        add(door)
        turned = [[x, y, -0.1] for x, y in ((0.1, 0.1), (0.1, 0), (0, 0), (0, 0.1), (0.1, 0.1))]
        for name, lines, found in (
                ("again.csv", [("left", long)], ("The line", "rim")), ("back.csv", [long[::-1]], ("The line", "rim")),
                ("divided.csv", [[long[0], [0.05, 0.07, 0.1], long[1]]], ("The line", "rim")),
                ("part.csv", [[long[0], [0.05, 0.1, 0.1]]], ("The line", "rim")),
                ("longer.csv", [[long[0], [0.05, 0.3, 0.1]]], ("The line", "rim")),
                ("two.csv", [("new", [[0, -0.2, 0.1], [0, 0.2, 0.1]]), ("old one", long)], ("Line old one", "rim")),
                ("loop.csv", [turned], ("The line", "door"))):
            with self.subTest(name), self.assertRaisesRegex(
                    ValueError, f"^{found[0]} of {name} is on the vehicle already, with the same response, as {found[1]}\\.$"):
                add(self.points_csv(name, *lines), flip_drawing=True)
        self.assertEqual({key[1]: part[0] for key, part in self.parts().items()}, {"": "1", "rim": "2 lines", "door": "1 line"})
        # The window says so and stays open.
        with self.part_dialogs(dict(csv="rim.csv", response="seam.grim")) as said:
            panel.add_part_actions["line"].trigger()
        self.assertEqual(said[1], "Line left of rim.csv is on the vehicle already, with the same response, as rim.")
        # Another response there, a line that crosses or meets one, or runs beside it, or along a part of its length.
        add(first, "other.grim", "layer")
        for name, *points in (("cross", [0, 0.05, 0.1], [0.1, 0.05, 0.1]), ("on", [0.05, 0.2, 0.1], [0.05, 0.3, 0.1]),
                              ("beside", [0.051, -0.2, 0.1], [0.051, 0.2, 0.1]), ("past", [-0.05, 0, 0.1], [-0.05, 0.3, 0.1])):
            add(self.points_csv(f"{name}.csv", points))
        self.assertEqual(len(self.parts()), 8)
        self.assertEqual(self.next_step, "Ready to build.")

    def test_the_two_sides_of_a_sheet_are_two_places(self):
        """A mesh can hold a fin as a sheet without thickness. The CSV says there which side a feature is on."""
        panel = self.panel
        body = amplitude(load(self.body("body.grim", np.arange(0.0, 360.0, 30.0), (-40.0, -15.0, 15.0, 40.0))))
        corners = np.array([[-0.2, -0.4, 0.0], [0.2, -0.4, 0.0], [0.2, 0.4, 0.0], [-0.2, 0.4, 0.0]])
        write_stl(self.dir / "sheet.stl", corners[[[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]])
        self.pick(panel.base_picker, self.dir / "body.grim")
        self.pick(panel.surface_picker, self.dir / "sheet.stl")
        self.units(panel.surface_units)
        self.units(panel.coordinate_units)
        write_latch(self.dir / "latch.grim")
        line = lambda name, side: self.points_csv(
            name, [[0.0, -0.2, 0.0, 0, 0, side], [0.0, 0.2, 0.0, 0, 0, side]], columns="x,y,z,nx,ny,nz")
        point = lambda name, side: self.latches(name, (f"0.1,0.1,0,0,0,{side}",), "x,y,z,nx,ny,nz")
        with self.part_dialogs(*[{}] * 8) as said:
            for name, make, response in (("seam", line, "seam.grim"), ("latch", point, "latch.grim")):
                for where, side in (("upper", 1), ("lower", -1), ("again", -1), ("top", 1)):
                    make(f"{name}_{where}.csv", side)
                    self.drop(f"{name}_{where}.csv", response)
        self.assertEqual([text for text in said if isinstance(text, str)], [
            "The line of seam_again.csv is on the vehicle already, with the same response, as seam lower.",
            "The line of seam_top.csv is on the vehicle already, with the same response, as seam upper.",
            "latch.grim is at 0.1, 0.1, 0 already, as Latch 2.", "latch.grim is at 0.1, 0.1, 0 already, as Latch."])
        self.assertEqual([part[0] for part in self.parts().values()], ["1", "1 point", "1 point", "1 line", "1 line"])
        # Mirrored across the plane of the sheet, what is on its one side is on the other side too.
        def built(name):
            self.pick(panel.output_picker, self.dir / name)
            panel.build_button.click()
            self.wait()
            self.assertIn("Done", self.next_step)
            self.assertNotIn("twice", panel.validation_warning_label.text())
            return amplitude(load(self.dir / name))

        for kind, name in (("point", "Latch"), ("line", "seam_upper")):
            with self.subTest(kind):
                for each in ("Latch", "Latch_2", "seam_upper", "seam_lower"):
                    self.set_checked(each, Qt.CheckState.Checked if each == name else Qt.CheckState.Unchecked)
                self.wait()
                one = built(f"one_{kind}.grim") - body
                panel.show_part(kind, name)
                panel._change_part_settings(kind, mirror="z")
                self.wait()
                self.assertRegex(self.parts()[kind, name][0], "^2 ")
                wanted = one[:, ::-1] * [1.0, 1.0, -1.0]
                self.assertGreater(np.abs(wanted - one).max(), 0.1 * np.abs(one).max())
                np.testing.assert_allclose(
                    built(f"two_{kind}.grim") - body - one, wanted, atol=1e-5 * np.abs(one).max())

    def test_the_csv_gives_the_side_of_a_sheet(self):
        """Also of one that the mesh draws from its other side only, and not of the skin of a body."""
        fin = np.array([[[0.0, -0.4, 0.2], [0.0, 0.4, 0.2], [0.0, 0.4, 0.9]],
                        [[0.0, -0.4, 0.2], [0.0, 0.4, 0.9], [0.0, -0.4, 0.9]]])
        with_a_hole = box()[2:] + [-0.2, 0.0, 0.5]
        for name, side in (("right", 1), ("left", -1), ("none", None)):
            given = "" if side is None else f",{side},0,0"
            columns = "x,y,z" + (",nx,ny,nz" if given else "")
            (self.dir / f"{name}.csv").write_text(f"{columns}\n0.001,-0.2,0.45{given}\n0.001,0.1,0.55{given}\n")
            for mesh, wanted in ((fin, side or 1), (fin[:, ::-1], side or -1), (with_a_hole, 1)):
                skin = Skin(TriangleSurface(mesh))
                line, = (lay_line(each, skin, scale=1.0, limit=0.01) for each in read_lines(self.dir / f"{name}.csv"))
                np.testing.assert_allclose(line.outward, np.broadcast_to([wanted, 0, 0], line.outward.shape), atol=1e-12)
                # Above or below it is told from there as well.
                np.testing.assert_allclose(line.off, 0.001 * wanted, atol=1e-9)
                if mesh is with_a_hole:
                    continue
                points = lay_points(read_points(self.dir / f"{name}.csv"), skin, scale=1.0, limit=0.01)
                np.testing.assert_allclose(points.outward, [[wanted, 0, 0]] * 2, atol=1e-12)
                np.testing.assert_allclose(points.off, 0.001 * wanted, atol=1e-9)
        # On a curved one the points are a little off its flat triangles.
        x, y = np.meshgrid(np.linspace(0.0, 2.0, 13), [0.0, 1.0], indexing="ij")
        corner = np.stack([x, y, 0.1 * np.sin(0.5 * np.pi * x)], axis=-1)
        a, b, c, d = corner[:-1, 0], corner[1:, 0], corner[1:, 1], corner[:-1, 1]
        fin = np.concatenate([np.stack([a, b, c], axis=1), np.stack([a, c, d], axis=1)])
        x = np.linspace(0.21, 1.77, 9)
        points = np.stack([x, 0.2 + 0.3 * x, 0.1 * np.sin(0.5 * np.pi * x)], axis=1)
        up = np.stack([-0.05 * np.pi * np.cos(0.5 * np.pi * x), 0.0 * x, 1.0 + 0.0 * x], axis=1)
        up /= np.linalg.norm(up, axis=1)[:, None]
        for name, mesh in (("above", fin), ("below", fin[:, ::-1]), ("both", np.concatenate([fin, fin[:, ::-1]]))):
            for side in (1.0, -1.0):
                with self.subTest(drawn_from=name, side=side):
                    outward = Skin(TriangleSurface(mesh)).outward(points, side * up, limit=0.01)
                    self.assertGreater(np.einsum("ij,ij->i", outward, side * up).min(), np.cos(np.radians(0.3)))
        # One CSV can hold a part on each side at the same place, but not twice on one side.
        path = self.dir / "both.csv"
        path.write_text("x,y,z,nx,ny,nz\n0,0,0.5,1,0,0\n0,0,0.5,-1,0,0\n0,0.1,0.5,1,0,0\n")
        self.assertEqual(len(read_points(path).points), 3)
        for text in ("x,y,z,nx,ny,nz\n0,0,0.5,1,0,0\n0,0,0.5,-1,0,0\n0,0,0.5,1,0,0\n", "x,y,z\n0,0,0.5\n1,0,0.5\n0,0,0.5\n"):
            path.write_text(text)
            with self.assertRaisesRegex(ValueError, "Rows 2 and 4 of both.csv are the same point"):
                read_points(path)

    def test_a_response_without_a_frequency_of_the_body_is_told_at_once(self):
        """Not only when building. Entering the frequencies that both have settles it."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        write_latch(self.dir / "latch.grim")
        self.latches()
        panel.add_copies(str(self.dir / "latch.grim"), str(self.dir / "latches.csv"))
        self.wait()
        self.assertEqual(self.next_step, "Ready to build.")
        with np.load(self.dir / "body.grim", allow_pickle=True) as stored:
            body = dict(stored)
        held = float(body["frequencies"][0])
        for more, wanted in (((1.5,), "solve latch.grim at 1.5 GHz too"),
                             ((1.5, 2.0, 2.5), "solve latch.grim at 1.5 GHz and 2 more of the body's frequencies too")):
            wide = {key: np.repeat(value, 1 + len(more), axis=2) if key.startswith("rcs_") and value.ndim == 4 else value
                    for key, value in body.items()}
            with open(self.dir / "wide.grim", "wb") as file:
                np.savez(file, **{**wide, "frequencies": np.array([held, *more])})
            self.pick(panel.base_picker, self.dir / "wide.grim")
            self.assertIn(wanted, self.parts()["point", "Latch"][3])
            self.assertIn(wanted, self.next_step[0].lower() + self.next_step[1:])
            self.assertFalse(panel.build_button.isEnabled())
        panel.study_fields["study_frequencies_ghz"].setText(f"{held:g}")
        panel.study_fields["study_frequencies_ghz"].editingFinished.emit()
        self.wait()
        self.assertEqual((self.parts()["point", "Latch"][3], self.next_step), ("", "Ready to build."))

    def test_arrows_show_how_a_selected_part_is_turned(self):
        """Along the skin, where the +X of the solved model points; the mirror images are mirrored."""
        from GRIM_Backend.assembly import workspace
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        write_latch(self.dir / "latch.grim")
        self.latches()
        panel.add_copies(str(self.dir / "latch.grim"), str(self.dir / "latches.csv"), mirror="x")
        self.wait()
        found = lambda: [mark._all[1] for mark in self.canvas._mark_artists if isinstance(mark, workspace._LineDirections)]
        arrows, = found()
        c, s = np.cos(np.radians(55.0)), np.sin(np.radians(55.0))
        heads = arrows["arrows"]
        self.assertEqual({tuple(row) for row in np.hstack((arrows["places"], arrows["along"]))[heads].round(6)}, {
            tuple(np.round([side * x, y, 0.1, side * a, b, 0.0], 6) + 0.0)
            for x, y, a, b in ((0.05, 0.2, c, s), (-0.05, -0.2, 0.0, -1.0)) for side in (1, -1)})
        np.testing.assert_allclose(arrows["places"][heads], arrows["places"][~heads])
        self.canvas.draw()
        # Another part takes the mark, and a great many points show none.
        panel.show_part("body")
        self.assertEqual(found(), [])
        self.latches("many.csv", [f"0.1,{y:.4f},0.1" for y in np.linspace(-0.4, 0.4, 101)], "x,y,z")
        panel.use_points("point", "Latch", str(self.dir / "many.csv"))
        self.wait()
        self.assertEqual((self.canvas._marked_group, found()), ("feature-assembly/points/Latch", []))

    def test_a_csv_dropped_with_its_response_is_one_part(self):
        """Names decide first, then what the columns and the responses are for. Else the tab asks."""
        panel = self.panel
        self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        for name in ("latch.grim", "top.grim", "vent.grim"):
            write_latch(self.dir / name)
        write_point_response(self.dir / "button.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))
        self.latches()
        self.latches("top.csv", ("0,0.2,0.1", "0,0.3,0.1"), "x,y,z")
        shutil.copy(self.dir / "top.csv", self.dir / "spots.csv")
        for name in ("bolts.csv", "latch_points.csv"):
            shutil.copy(self.dir / "latches.csv", self.dir / name)
        self.seam_csv()
        base, seam = {("body", ""): "body.grim"}, ("seam.csv", "seam.grim", "")
        for names, asked, wanted, *told in (
                (("latches.csv", "latch.grim", "box.stl", "body.grim"), [("latches.csv", "latch.grim", "")],
                 {**base, ("point", "Latch"): "latch.grim"}),
                (("top.grim", "body.grim", "seam.csv", "box.stl", "top.csv", "seam.grim"),
                 [("top.csv", "top.grim", ""), seam], {**base, ("line", "seam"): "seam.grim", ("point", "Top"): "top.grim"}),
                # The columns do not tell, but what came with the CSV does.
                (("spots.csv", "seam.grim", "body.grim", "box.stl"), [("spots.csv", "seam.grim", "")],
                 {**base, ("line", "spots"): "seam.grim"}),
                (("spots.csv", "button.grim", "body.grim", "box.stl"), [("spots.csv", "button.grim", "")],
                 {**base, ("point", "Button"): "button.grim"}),
                # One of another name is a part of its own.
                (("top.csv", "top.grim", "latch.grim", "body.grim", "box.stl"), [("top.csv", "top.grim", "")],
                 {**base, ("point", "Top"): "top.grim", ("piece", "Latch"): "latch.grim"}),
                # A CSV may have the plural in its name, or more words. The whole vehicle can come at once.
                (("vent.grim", "latch.grim", "latches.csv", "seam.grim", "seam.csv", "body.grim", "box.stl"),
                 [("latches.csv", "latch.grim", ""), seam],
                 {**base, ("point", "Latch"): "latch.grim", ("line", "seam"): "seam.grim", ("piece", "Vent"): "vent.grim"}),
                (("vent.grim", "latch.grim", "latch_points.csv", "body.grim", "box.stl"), [("latch_points.csv", "latch.grim", "")],
                 {**base, ("point", "Latch"): "latch.grim", ("piece", "Vent"): "vent.grim"}),
                # What was left out is still told after the rest is added.
                (("bolts.csv", "latch.grim", "vent.grim", "seam.grim", "seam.csv", "body.grim", "box.stl"), [seam],
                 {**base, ("line", "seam"): "seam.grim"},
                 "Which one is at the points of bolts.csv: latch.grim, vent.grim", "Added seam from seam.csv")):
            with self.subTest(names), self.part_dialogs({}, {}) as dialogs:
                panel.clear_all()
                self.wait()
                self.drop(*names)
                self.assertEqual({key: part[1] for key, part in self.parts().items()}, wanted)
                self.assertEqual(sorted(dialogs), sorted(asked))
                for text in told:
                    self.assertIn(text, panel.status_label.text())
        # Dropped on a part it gives that part its points, whether it stood in place before or not.
        self.drop("latch.grim")
        for on, points in ((("piece", "Latch"), "2 points"), (("point", "Latch"), "1 point")):
            self.drop("latches.csv", on=on)
            self.assertEqual(self.parts()["point", "Latch"][0], points)
            self.latches(rows=("0.05,0.2,0.1,55",))
        # A response of GHOST that is for points only opens the window, and one that can't be turned is refused.
        panel.show_part("body")
        with self.part_dialogs({}) as dialogs:
            self.drop("button.grim")
        self.assertEqual(dialogs, [("", "button.grim", ""), "button.grim is for a part that is placed at points. "
                                   "Choose the CSV of its points too."])
        write_latch(self.dir / "half.grim", np.arange(0.0, 181.0, 5.0))
        with self.part_dialogs(dict(response="half.grim")) as dialogs:
            panel._add_solid((), str(self.dir / "spots.csv"))
        self.assertRegex(dialogs[1], "(?i)half.grim holds azimuths 0 to 180 deg.*needs all azimuths")

    def test_the_files_of_a_part_dropped_again_update_it(self):
        """The CSV and the response of a part are not a second part, which would count twice."""
        panel, angles = self.panel, np.arange(0.0, 181.0, 5.0)
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        for name in ("latch.grim", "vent.grim"):
            write_latch(self.dir / name)
        clean = np.exp(0.3j * np.radians(angles))[:, None]

        def solve(strength):                                                # a skin with a gap and without it, as GHOST saves them
            for name, extra in (("skin.grim", 0.0), ("skin_with_gap.grim", strength)):
                write_line_response(self.dir / name, angles, [3.0], clean + extra, clean + 2 * extra)
                self.rewrite(self.dir / name, name, lambda payload: payload.update(solver_metadata_json="{}"))

        solve(0.5)
        line = lambda name, *places: self.points_csv(
            name, *((f"at {x}", [[x, -0.2, 0.1], [x, 0.2, 0.1]]) for x in places))
        self.latches("bolts.csv")
        line("rim.csv", 0.05, 0.1)
        line("door.csv", -0.05)
        gap = ("skin_with_gap.grim", "skin.grim")
        with self.part_dialogs(dict(mirror="x"), dict(name_edit="Vents"), dict(name_edit="edge", flip=True), {}) as said:
            for files in (("bolts.csv", "latch.grim"), ("bolts.csv", "vent.grim"), ("rim.csv", "seam.grim"), ("door.csv", *gap)):
                if files[1] == "vent.grim":
                    self.latches("bolts.csv", ("0.0,0.3,0.1,0",))           # these two parts share the CSV
                self.drop(*files)
        self.assertEqual(len(said), 4, said)
        self.assertEqual({key: part[:2] for key, part in self.parts().items()}, {
            ("body", ""): ("1", "body.grim"), ("point", "Latch"): ("4 points", "latch.grim"),
            ("point", "Vents"): ("1 point", "vent.grim"), ("line", "edge"): ("2 lines", "seam.grim"),
            ("line", "door"): ("1 line", "skin_with_gap_minus_skin.grim")})
        settings = lambda: (panel.point_mapping.response_settings(), panel.line_mapping.response_settings())
        placed = lambda: {key[1]: part[:2] for key, part in self.parts().items() if key[1]}
        before = settings()
        self.latches("bolts.csv", ("0.05,0.3,0.1,0", "0.05,0.1,0.1,0", "0.05,0.0,0.1,0"))
        line("rim.csv", 0.1)
        line("door.csv", -0.05, -0.1)
        with self.part_dialogs() as said, mock.patch.object(panel, "_may_replace_body", return_value=True):
            for files, name, points in (
                    (("bolts.csv", "latch.grim"), "Latch", "6 points"), (("vent.grim", "bolts.csv"), "Vents", "3 points"),
                    (("rim.csv", "seam.grim"), "edge", "1 line"), (("skin.grim", "door.csv", "skin_with_gap.grim"), "door", "2 lines")):
                with self.subTest(files):
                    wanted = {**placed(), name: (points, placed()[name][1])}
                    self.drop(*files)
                    self.assertEqual((placed(), panel._selected_part[1]), (wanted, name))
                    self.assertEqual(panel.status_label.text(), f"{name} has the points of {Path(panel.points_source(*panel._selected_part)).name} now.")
            # All at once, though no name says that rim.csv goes with seam.grim, or bolts.csv with latch.grim.
            line("rim.csv", 0.0, 0.05, 0.1)
            self.latches("bolts.csv", ("0.05,0.3,0.1,0",))
            self.drop("rim.csv", "latch.grim", "seam.grim", "bolts.csv", "door.csv", *gap, "body.grim", "box.stl")
            self.assertEqual(placed(), {**wanted, "Latch": ("2 points", "latch.grim"), "Vents": ("3 points", "vent.grim"),
                                        "edge": ("3 lines", "seam.grim"), "door": ("2 lines", "skin_with_gap_minus_skin.grim")})
            # Both files of the gap were solved again: the line gets their new difference.
            solve(0.75)
            self.drop("door.csv", *gap)
            self.assertEqual(placed()["door"], ("2 lines", "skin_with_gap_minus_skin_2.grim"))
        self.assertEqual((said, settings()), ([], before))
        # Parts that share files are all updated: two lines with one gap, and two 3-D parts at one CSV.
        line("hatch.csv", 0.15)
        with self.part_dialogs({}) as said:
            self.drop("hatch.csv", *gap)
        solve(0.25)
        line("door.csv", -0.05)
        line("hatch.csv", 0.15, 0.16)
        self.latches("bolts.csv", ("0.05,0.3,0.1,0", "0.05,0.1,0.1,0"))
        with self.part_dialogs() as said:
            self.drop("door.csv", "hatch.csv", *gap)
            third = "skin_with_gap_minus_skin_3.grim"
            self.assertEqual((placed()["door"], placed()["hatch"]), (("1 line", third), ("2 lines", third)))
            self.drop("vent.grim", "bolts.csv", "latch.grim")
            self.assertEqual((placed()["Latch"], placed()["Vents"]), (("4 points", "latch.grim"), ("2 points", "vent.grim")))
            self.latches("bolts.csv", ("0.05,0.3,0.1,0",))
            self.drop("bolts.csv")
            self.assertEqual((placed()["Latch"][0], placed()["Vents"][0]), ("2 points", "1 point"))
        self.assertEqual((said, list(placed())), ([], ["Latch", "Vents", "edge", "door", "hatch"]))
        # The number in skin_2.grim is not that of the door's third difference.
        for name, source in (("wide_gap.grim", "skin_with_gap.grim"), ("skin_2.grim", "skin.grim")):
            self.rewrite(self.dir / source, name, lambda payload: payload.update(
                {key: 1.1 * payload[key] for key in ("rcs_amp_real", "rcs_amp_imag")}, rcs_power=1.21 * payload["rcs_power"]))
        line("rib.csv", 0.12)
        with self.part_dialogs({}) as said:
            self.drop("rib.csv", "wide_gap.grim", "skin_2.grim")
        known = placed()
        self.assertEqual(known["rib"], ("1 line", "wide_gap_minus_skin_2.grim"))
        with self.part_dialogs() as said:
            for files in (files := ["door.csv", "hatch.csv", "rib.csv", *gap, "wide_gap.grim", "skin_2.grim"], files[::-1]):
                self.drop(*files)
                self.assertEqual((said, placed()), ([], known))
        # Another response at the same points, or the same one at others, is a part of its own.
        shutil.copy(self.dir / "rim.csv", self.dir / "rim2.csv")
        with self.part_dialogs() as said:
            self.drop("rim.csv", "skin_with_gap_minus_skin.grim")
            self.drop("rim2.csv", "seam.grim")
        self.assertEqual(said, [("rim.csv", "skin_with_gap_minus_skin.grim", ""), ("rim2.csv", "seam.grim", "")])

    def test_a_vehicle_from_a_script_with_the_points_of_several_parts(self):
        """Its one placement CSV holds them all. It opens and builds, and takes a CSV per part."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        for name in ("bolt", "knob"):
            write_point_response(self.dir / f"{name}.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))
        up = [0, 0, 1, 1, 0, 0]
        write_points(self.dir / "points.csv", [["b1", "bolt", 0.05, 0.1, 0.1, *up], ["k1", "knob", 0.0, 0.2, 0.1, *up],
                                               ["b2", "bolt", -0.05, 0.1, 0.1, *up]])
        values = panel.model.values
        values.point_locations_csv = str(self.dir / "points.csv")
        values.point_datasets = {name: str(self.dir / f"{name}.grim") for name in ("bolt", "knob")}
        saved = write_feature_assembly_recipe(values, self.dir / "script.assembly.json")
        with mock.patch.object(panel, "_confirm_dirty_recipe", return_value=True):
            self.drop(saved.name)
        self.assertEqual((self.parts()["point", "bolt"], self.parts()["point", "knob"], self.next_step),
                         (("2 points", "bolt.grim", 2, ""), ("1 point", "knob.grim", 2, ""), "Ready to build."))
        panel.show_part("point", "bolt")
        controls = panel.vehicle_feature_controls["point"]
        # The empty field does not say that the part stays in place.
        self.assertEqual((controls["csv"].path(), controls["csv"].edit.placeholderText(), controls["placement"].text()),
                         ("", "A CSV replaces the saved points", "2 points, on the surface"))
        self.assertIn("saved with the vehicle", controls["csv"].edit.toolTip())
        self.latches("bolts.csv", ("0.05,0.1,0.1",), "x,y,z")
        self.pick(controls["csv"], self.dir / "bolts.csv")
        self.assertEqual((self.parts()["point", "bolt"][0], self.parts()["point", "knob"][0]), ("1 point", "1 point"))
        self.assertEqual(controls["csv"].path(), str(self.dir / "bolts.csv"))
        panel.build_button.click()
        self.wait()
        self.assertIn("Done", self.next_step)

    def test_dropped_files_that_fit_nothing_do_no_harm(self):
        panel = self.panel
        write_points(self.dir / "buttons.csv", [["button1", "button", 0.05, 0.1, 0.1, 0, 0, 1, 1, 0, 0]])
        write_point_response(self.dir / "button.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))
        self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        shutil.copy(self.dir / "box.stl", self.dir / "other.stl")
        shutil.copy(self.dir / "body.grim", self.dir / "second.grim")
        for name in ("flat.grim", "thin.grim"):
            shutil.copy(self.dir / "seam.grim", self.dir / name)
        text = (self.dir / "buttons.csv").read_text()
        (self.dir / "bad.csv").write_text(text.replace("0.05", "near"))
        (self.dir / "ansi.csv").write_bytes(text.replace("button1", "Kn\u00f6pfe").encode("cp1252"))
        everything = {("body", ""): "body.grim", ("point", "button"): "button.grim"}
        for names, wanted, said in (
                # The CSV of the line was forgotten: the others are used, and a new line is offered.
                (("seam.grim", "body.grim", "buttons.csv", "button.grim"), everything, "^Added button at 1 point of buttons.csv"),
                # The window says what is wrong with a row.
                (("bad.csv", "button.grim"), {("body", ""): "Choose file\u2026"}, "^$"),
                # Without its CSV nobody knows that this is the response of a 3-D part.
                (("ansi.csv", "button.grim"), {("body", ""): "Choose file\u2026"},
                 "save it as .CSV UTF-8.*So it is not clear what button.grim is for"),
                (("box.stl", "other.stl", "body.grim"), {("body", ""): "body.grim"},
                 "Which one is the body's surface mesh: box.stl, other.stl"),
                # Both problems are told at once.
                (("seam.grim", "flat.grim", "thin.grim", "body.grim", "second.grim"), {("body", ""): "Choose file\u2026"},
                 "seam.grim, flat.grim, thin.grim are 2-D responses. Drop each together with the CSV of its points.*"
                 "Which one is the body: body.grim, second.grim"),
                (("flat.grim", "body.grim", "second.grim"), {("body", ""): "Choose file\u2026"},
                 "^Which one is the body: body.grim, second.grim")):
            answers = {"seam.grim": [None, dict(name_edit="button")], "bad.csv": [{}], "flat.grim": [None]}.get(names[0], [])
            with self.subTest(names), self.part_dialogs(*answers) as dialogs:
                panel.clear_all()
                self.wait()
                self.drop(*names)
                self.assertEqual(dialogs, {
                    "seam.grim": [("", "seam.grim", ""), ("buttons.csv", "button.grim", "")] if len(names) == 4 else [],
                    "bad.csv": [("bad.csv", "button.grim", ""), "Row 2 of bad.csv: x is not a number: near."],
                    "flat.grim": [("", "flat.grim", "")],       # the line is offered all the same
                }.get(names[0], []))
                self.assertEqual({key: part[1] for key, part in self.parts().items()}, wanted)
                self.assertRegex(panel.status_label.text(), said)

    def test_dropped_files_become_the_parts_of_the_vehicle(self):
        panel, solved = self.panel, self.solved("pod")
        self.workspace.resize(1200, 800)
        self.workspace.show()
        write_points(self.dir / "buttons.csv", [
            [f"button{y}", "button", 0.2, y, 0.0, 1, 0, 0, 0, 0, 1] for y in (0.1, 0.2)])
        self.seam_csv()
        (self.dir / "table.csv").write_text("a,b\n1,2\n")
        for name in ("button.grim", "bolt.grim"):
            write_point_response(self.dir / name, handed_point_response(5.0, 5.0, 0.01, 3.0))
        files = lambda: {key: part[1] for key, part in self.parts().items()}
        self.units(panel.coordinate_units)
        # All at once, in any order. Responses go to the parts of their names, the other one to the body.
        everything = ("seam.grim", "pod_po.grim", "button.grim", "seam.csv", "buttons.csv")
        with self.part_dialogs({}, dict(name_edit="button")) as dialogs:
            self.assertTrue(self.drop(*everything))
        self.assertEqual(dialogs, [("seam.csv", "seam.grim", ""), ("buttons.csv", "button.grim", "")])
        whole = {("body", ""): "pod_po.grim", ("point", "button"): "button.grim", ("line", "seam"): "seam.grim"}
        self.assertEqual(files(), whole)
        self.assertEqual((panel.surface_picker.path(), panel.surface_units.currentData()), (solved["mesh"], "meters"))
        self.assertEqual(self.next_step, "Ready to build.")
        # One alone goes to the part it is dropped on, or to the selected one if that can have it.
        shutil.copy(self.dir / "seam.grim", self.dir / "flat.grim")
        shutil.copy(solved["response"], self.dir / "other.grim")
        self.drop("flat.grim", on=("line", "seam"))
        self.assertEqual(files()["line", "seam"], "flat.grim")
        self.assertEqual(panel.status_label.text(), "flat.grim is the response of seam now.")
        self.drop("other.grim", on=("line", "seam"))
        self.assertIn("3-D response", panel.status_label.text())
        panel.show_part("point", "button")
        # A 2-D one is no point, and the line has its response: it may be of another gap.
        with self.part_dialogs(None) as dialogs:
            self.drop("flat.grim")
        self.assertEqual(dialogs, [("", "flat.grim", "")])
        self.drop("flat.grim", on=("point", "button"))
        self.assertIn("flat.grim is a 2-D response, to be expanded along a line. Use + Add part \u2192 Line expansion",
                      panel.status_label.text())
        self.drop("bolt.grim")
        self.assertEqual(files(), {**whole, ("point", "button"): "bolt.grim", ("line", "seam"): "flat.grim"})
        # A result of the PO solver is a body, also while a point is selected.
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No) as asked:
            self.drop("other.grim")
        self.assertEqual((asked.call_count, files()["body", ""], files()["point", "button"]), (1, "pod_po.grim", "bolt.grim"))
        # The body of the vehicle stays it, also after it was solved again from another mesh, in other units.
        panel.show_part("point", "button")
        write_stl(self.dir / "smaller.stl", 0.5 * box())
        mesh_estimate.estimate_body_from_mesh(
            str(self.dir / "smaller.stl"), units="feet", frequencies_ghz=(3.0,), elevations_deg=(0.0,),
            azimuths_deg=np.arange(0.0, 360.0, 30.0), output_grim=solved["response"])
        kept = files()
        self.drop("pod_po.grim")
        self.assertEqual(files(), kept)
        self.assertEqual((panel.surface_picker.path(), panel.surface_units.currentData()),
                         (str(self.dir / "smaller.stl"), "feet"))
        self.assertIn("with its mesh smaller.stl", panel.status_label.text())
        # Another body only after a question.
        panel.show_part("body")
        for answer, body in ((QMessageBox.StandardButton.No, "pod_po.grim"), (QMessageBox.StandardButton.Yes, "other.grim")):
            with mock.patch.object(QMessageBox, "question", return_value=answer) as asked:
                self.drop("other.grim")
            self.assertEqual((asked.call_count, files()["body", ""]), (1, body))
        self.drop("box.stl")
        self.assertEqual(panel.surface_picker.path(), str(self.dir / "box.stl"))
        # The same CSV again needs no question, also where its path is written in another way,
        # as "C:\\" and "C:/" are. The part has its points then.
        for path in (str(self.dir / "buttons.csv"), os.path.join(str(self.dir), "..", self.dir.name, "buttons.csv")):
            panel.model.values.point_sources["button"]["path"] = path
            self.drop("buttons.csv")
            self.assertEqual(panel.status_label.text(), "button has the points of buttons.csv now.")
        kept = files()
        for name in ("table.csv", "lines.csv"):     # the second is as GRIM writes it for the build
            self.drop(name)
            self.assertIn(f"{name} holds no points. Its columns are x, y, z, with line for several lines, or angle for a "
                          "3-D part.", panel.status_label.text())
        # Files of no use here go on to the window, and nothing changes while a vehicle is being built.
        for name in ("notes.txt", "wing.geo"):
            self.assertFalse(self.drop(name))
        with mock.patch.object(panel, "_active_kind", "build"), mock.patch.object(panel, "_thread", object()):
            panel.use_files([str(self.dir / "box.stl")])
        self.assertIn("Wait for the current operation", panel.status_label.text())
        self.assertEqual(files(), kept)
        # A vehicle file is opened, and used alone. Until a body is chosen, a 3-D response is the body.
        saved = save_vehicle(panel.model.values, self.dir / "whole.assembly.json")
        with mock.patch.object(panel, "_confirm_dirty_recipe", return_value=True):
            panel.clear_all()
            self.units(panel.coordinate_units)
            with self.part_dialogs(dict(response="button.grim", name_edit="button")):
                self.drop("buttons.csv")
            self.assertEqual(panel._selected_part, ("point", "button"))
            self.drop("other.grim")
            self.assertEqual(files(), {("body", ""): "other.grim", ("point", "button"): "button.grim"})
            self.drop("box.stl", saved.name)
        self.assertEqual(files(), kept)

    def test_another_body_is_replaced_only_after_a_question(self):
        panel, solved = self.panel, self.solved("pod")
        self.body_and_mesh()
        before = panel.base_picker.path(), panel.surface_picker.path()
        ask = lambda answer: mock.patch.object(QMessageBox, "question", return_value=answer)
        with ask(QMessageBox.StandardButton.No) as asked:
            self.assertFalse(panel.use_solved_body(solved))
        self.assertIn("The body of this vehicle is body.grim. Use pod_po.grim instead?", asked.call_args.args[2])
        self.assertEqual((panel.base_picker.path(), panel.surface_picker.path()), before)
        # One of the same name is told by its folder.
        other = self.dir / "other" / "body.grim"
        other.parent.mkdir()
        shutil.copy(before[0], other)
        with ask(QMessageBox.StandardButton.No) as asked:
            self.assertFalse(panel.use_solved_body(dict(solved, response=str(other))))
        self.assertIn(f"The body of this vehicle is body.grim in {self.dir}. Use body.grim in {other.parent} instead?",
                      asked.call_args.args[2])
        # The mesh of an earlier result may be gone. That of the other body goes with it then.
        gone = Path(solved["mesh"]).rename(self.dir / "renamed.stl")
        with ask(QMessageBox.StandardButton.Yes):
            self.assertTrue(panel.use_solved_body(dict(solved, mesh="")))
        self.wait()
        self.assertEqual((panel.base_picker.path(), panel.surface_picker.path()), (solved["response"], ""))
        self.pick(panel.surface_picker, before[1])
        self.assertTrue(panel.use_solved_body(dict(solved, mesh="")))       # the same body: it stays
        self.wait()
        self.assertEqual(panel.surface_picker.path(), before[1])
        gone.rename(solved["mesh"])
        # Solved again under the same name, it needs no question.
        with ask(QMessageBox.StandardButton.No) as asked:
            self.assertTrue(panel.use_solved_body(solved))
        asked.assert_not_called()

    def test_a_line_says_whether_it_is_a_gap(self):
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        panel.show_part("line", "seam")
        controls, section = panel.vehicle_feature_controls["line"], panel.line_advanced_section
        shown = lambda: [controls["slant"].isChecked(), *(box.text() for box in controls["advanced"].values())]
        stored = lambda: panel.model.values.line_response_settings.get("seam", {})
        self.assertEqual(shown(), [False, "180°", "0°", "0°"])
        self.assertFalse(section.header.isChecked())
        controls["slant"].click()
        self.assertEqual((stored()["slant_correction"], stored()["psi_tm_deg"]), (True, 180.0))
        phase = controls["advanced"]["psi_tm_deg"]
        phase.lineEdit().selectAll()
        QTest.keyClicks(phase.lineEdit(), "33.123456")
        panel._refresh_vehicle_ui()
        self.assertEqual((stored()["psi_tm_deg"], phase.lineEdit().text()), (180.0, "33.123456°"))   # still typing
        QTest.keyClick(phase, Qt.Key.Key_Return)
        QTest.keyClick(phase, Qt.Key.Key_Return)    # once more, without a change
        self.assertEqual((stored()["psi_tm_deg"], phase.text()), (33.123456, "33.1235°"))
        self.assertEqual((stored()["slant_correction"], stored()["psi_te_deg"]), (True, 0.0))
        # The window that adds a line has the box too, and starts without it.
        self.points_csv("side.csv", [[0.2, 0.1, 0.0], [0.2, 0.3, 0.0]])
        self.points_csv("coated.csv", [[0.2, 0.1, 0.05], [0.2, 0.3, 0.05]])
        for name, answer in ("side", {"slant": True}), ("coated", {}):
            with self.part_dialogs(answer):
                self.drop(f"{name}.csv", "seam.grim")
            self.assertEqual(panel.model.values.line_response_settings.get(name, {}).get("slant_correction", False),
                             bool(answer))
            panel.show_part("line", name)
            self.assertEqual(shown(), [bool(answer), "180°", "0°", "0°"])
            panel.remove_part_button.click()
            self.wait()
        path = save_vehicle(panel.model.values, self.dir / "metal.assembly.json")
        # A new vehicle starts plain. The saved one opens what differs from that.
        self.assertTrue(panel.clear_all())
        self.assertFalse(section.header.isChecked())
        self.body_and_mesh()
        self.add_seam()
        panel.show_part("line", "seam")
        self.assertEqual(shown(), [False, "180°", "0°", "0°"])
        self.assertFalse(section.header.isChecked())
        panel.load_recipe_path(path)
        self.wait()
        panel.show_part("line", "seam")
        self.assertEqual(shown(), [True, "33.1235°", "0°", "0°"])
        self.assertTrue(section.header.isChecked())
        self.assertEqual(stored()["psi_tm_deg"], 33.123456)

    def test_a_line_csv_chosen_again_keeps_its_settings(self):
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        saved = {}
        for name, settings in (("faded", {"seam": {"grazing_taper_deg": 10.0}}), ("plain", {})):
            panel.model.values.line_response_settings = settings
            saved[name] = save_vehicle(panel.model.values, self.dir / f"{name}.assembly.json")
        fade = lambda: panel.model.values.line_response_settings.get("seam", {}).get("grazing_taper_deg", 0.0)
        panel.load_recipe_path(saved["faded"])
        self.wait()
        self.assertEqual(fade(), 10.0)
        (self.dir / "moved").mkdir()
        moved = shutil.copy(self.dir / "seam.csv", self.dir / "moved")
        panel.show_part("line", "seam")
        self.pick(panel.vehicle_feature_controls["line"]["csv"], moved)
        self.assertEqual(panel.points_source("line", "seam"), str(moved))
        self.assertEqual(fade(), 10.0)
        self.assertEqual(panel.line_mapping.response_settings()["seam"]["grazing_taper_deg"], 10.0)
        panel.load_recipe_path(saved["plain"])
        self.wait()
        self.assertEqual(fade(), 0.0)

    def test_guides_from_an_empty_tab_to_a_saved_vehicle(self):
        panel = self.panel
        self.assertIn("choose the body's response file", self.next_step)
        self.assertIn("Choose a body", self.canvas.feedback_text)
        self.pick(panel.base_picker, self.silent(self.body("body.grim", np.arange(0.0, 360.0, 30.0))))
        self.assertIn("saves the body alone", self.next_step)
        self.assertIn("surface mesh", self.canvas.feedback_text)
        # The seam response sits beside the CSV under the CSV's name.
        self.seam_csv()
        with self.part_dialogs({}):
            self.drop("seam.csv")
        self.assertEqual(panel.line_mapping.mapping(), {"seam": str(self.dir / "seam.grim")})
        self.assertIn("Added seam from seam.csv.", panel.status_label.text())
        self.assertRegex(self.next_step, "1 thing left.*surface mesh")
        self.assertEqual(self.parts()["line", "seam"], ("2 lines", "seam.grim", 2, ""))
        self.assertEqual((panel.coordinate_units.currentData(), panel.surface_units.currentData()),
                         ("inches", "inches"))
        self.units(panel.coordinate_units)
        self.assertEqual(self.canvas.display_units, "Meters")
        self.assertEqual(self.canvas.preview_stage, "input")
        self.pick(panel.surface_picker, self.dir / "box.stl")
        self.units(panel.surface_units)
        self.assertEqual(self.next_step, "Ready to build.")
        self.assertTrue(panel.next_step_action.isHidden())
        # A setting that moves nothing leaves the drawing in place.
        drawn = set(self.workspace.scene_model.group_ids)
        panel.normal_tol.setValue(panel.normal_tol.value() + 1.0)
        self.assertEqual(self.canvas.preview_stage, "input")
        self.assertEqual(set(self.workspace.scene_model.group_ids), drawn)
        panel.build_button.click()
        self.wait()
        for name in ("body_vehicle.grim", "body_parts.grim"):
            self.assertTrue((self.dir / name).is_file())
        # It is said once.
        self.assertIn("Saved body_vehicle.grim and body_parts.grim.", self.next_step)
        self.assertTrue(panel.status_label.isHidden())
        # What can change the result is offered; the rest waits in its own section.
        self.assertIn("2 things to check", self.next_step)
        self.assertTrue(panel.next_step_bar.property("todo"))
        self.assertTrue(panel.validation_warning_ack.isHidden())
        panel.next_step_action.click()
        self.assertEqual(panel._selected_part, ("review", ""))
        listed = panel.validation_warning_label.text()
        self.assertIn("does not say how it counts azimuth", listed)
        self.assertIn("lower frequency", listed)
        self.assertNotIn("nothing between them", listed)
        self.assertIn("nothing between them", panel.record_notes_label.text())
        self.assertFalse(panel.record_notes_section.isHidden())
        self.assertFalse(panel.record_notes_section.header.isChecked())
        # An entered turn settles that one. Without the seam nothing is left.
        panel.body_turn.setText("0")
        panel.body_turn.editingFinished.emit()
        self.wait()
        self.assertTrue(panel.validation_warning_label.isHidden())
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            panel.build_button.click()
            self.wait()
            self.assertIn("1 thing to check", self.next_step)
            self.set_checked("seam", Qt.Unchecked)
            panel.build_button.click()
            self.wait()
        self.assertRegex(self.next_step, "^Done. Saved body_vehicle.grim and body_parts.grim. Change anything")
        self.assertFalse(panel.next_step_bar.property("todo"))
        self.assertTrue(panel.next_step_action.isHidden())
        self.assertTrue(panel.validation_warning_label.isHidden())
        self.set_checked("seam", Qt.Checked)
        panel.line_mapping.set_path("seam", "")
        self.assertIn("choose a response file for seam", self.next_step)
        panel.next_step_action.click()
        self.assertEqual(panel._selected_part, ("line", "seam"))
        self.assertEqual(self.parts()["line", "seam"][3], "choose its response file")

    def test_one_button_offers_loaded_datasets_and_files(self):
        panel = self.panel
        self.add_button()
        page = panel.vehicle_feature_controls["point"]["response"]
        chosen = lambda: panel.point_mapping.mapping()["button"]
        listed = lambda button: [action.text() for action in button.menu().actions() if action.text()]
        fields = (
            (panel.base_picker.button, panel.base_picker.path), (page.button, chosen))
        for picker in (panel.base_picker, page):
            self.assertEqual(picker.findChildren(QPushButton), [picker.button])
        for number, (button, value) in enumerate(fields):
            with self.subTest(field=number):
                files = [self.dir / f"{name} {number}.grim" for name in ("loaded & saved", "from disk", "again")]
                for path in files:
                    shutil.copy(self.dir / "seam.grim", path)
                with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(files[1]), "")) as dialog:
                    # With nothing loaded there is nothing to list: a click opens the file dialog.
                    panel.set_loaded_dataset_catalog([])
                    button.click()
                    self.assertEqual((dialog.call_count, value()), (1, str(files[1])))
                    # What cannot be used stays listed, with the reason, below what can.
                    panel.set_loaded_dataset_catalog([
                        {"dataset_id": "1", "name": "sum", "path": ""},
                        {"dataset_id": "2", "name": "a & b", "path": str(files[0])},
                        {"dataset_id": "3", "name": files[1].stem, "path": str(files[1])}])
                    self.assertEqual(listed(button), [
                        f"a && b — loaded && saved {number}.grim", files[1].name,
                        "sum — save unsaved derived dataset first", "Browse…"])
                    first, _second, unsaved, _line, browse = button.menu().actions()
                    self.assertEqual((first.isEnabled(), unsaved.isEnabled()), (True, False))
                    first.trigger()
                    self.assertEqual((dialog.call_count, value()), (1, str(files[0])))
                    dialog.return_value = (str(files[2]), "")
                    browse.trigger()
                    self.assertEqual((dialog.call_count, value()), (2, str(files[2])))
                    # A dialog that is closed without a file changes nothing.
                    dialog.return_value = ("", "")
                    browse.trigger()
                    self.assertEqual((dialog.call_count, value()), (3, str(files[2])))
                self.wait()

    def test_a_low_window_scrolls_the_parts_and_covers_nothing(self):
        panel = self.panel
        self.body_and_mesh()
        self.add_button()
        self.add_seam()
        panel.add_piece(self.body("inlet.grim", np.arange(0.0, 360.0, 30.0)))
        self.wait()
        self.workspace.show()
        for lines in (0, 3, 8):  # what a build reports takes room from the parts
            panel.status_label.setText("Saved.\n" * lines)
            panel.status_label.setVisible(bool(lines))
            self.workspace.resize(1100, 1)
            self.wait()
            shown = [panel.parts_table, panel.add_part_button, panel.part_pages, panel.next_step_bar,
                     panel.output_picker, panel.build_button]
            places = [QRect(widget.mapTo(panel, QPoint()), widget.size()) for widget in shown]
            area = panel.parts_area.viewport()
            seen = QRect(area.mapTo(panel, QPoint()), area.size())
            self.assertGreaterEqual(places[0].height(), 100)
            self.assertGreaterEqual(places[2].height(), 150)
            for upper, lower in zip(places, places[1:3]):
                self.assertLess(upper.bottom(), lower.top())
            for upper, lower in zip([seen, *places[3:]], places[3:]):
                self.assertLess(upper.bottom(), lower.top())
            self.assertLess(places[-1].bottom(), panel.height())
        # "Show me" brings what is missing into view.
        self.pick(panel.piece_page.picker, "")
        panel.show_part("point", "button")
        panel.parts_area.verticalScrollBar().setValue(0)
        panel._go_to_requirement("Part: Inlet")
        self.wait()
        self.assertEqual(panel._selected_part, ("piece", "Inlet"))
        field = panel.piece_page.picker.edit
        self.assertEqual(field.visibleRegion().boundingRect(), field.rect())

    def stretch_font(self, percent):
        """Wider letters, as other systems have them."""
        font = self.app.font()
        self.addCleanup(self.app.setFont, self.app.font())
        font.setStretch(percent)
        self.app.setFont(font)
        self.wait()

    def test_a_long_text_hides_no_button(self):
        for percent in (100, 200):
            with self.subTest(font=percent):
                self.stretch_font(percent)
                self.check_buttons_beside_long_texts()

    def check_buttons_beside_long_texts(self):
        panel = self.panel
        self.assertTrue(panel.clear_all())
        self.workspace.show()
        self.workspace.resize(1100, 700)
        self.body_and_mesh()
        for name in ("", "Left engine inlet of the second configuration, with a rather long name " * 2):
            if name:
                panel.add_piece(self.body("inlet.grim", np.arange(0.0, 360.0, 30.0)), name)
                self.wait()
            for button in (panel.add_part_button, panel.review_button, panel.remove_part_button):
                self.assertEqual(button.visibleRegion().boundingRect(), button.rect(), button.text())
            table = panel.parts_table
            mark = table.viewport().mapTo(panel, table.visualItemRect(table.item(0, 4)).topRight())
            self.assertLess(mark.x(), panel.width())
            self.assertEqual(panel.parts_area.horizontalScrollBar().maximum(), 0)

    def test_show_me_opens_a_closed_section_at_the_field(self):
        panel = self.panel
        self.workspace.show()
        self.workspace.resize(1100, 1)
        self.body_and_mesh()
        for label, field in (("Study scope", panel.study_fields["study_frequencies_ghz"]),
                             ("Advanced settings valid", panel.shadow_bias),
                             ("Body turn valid", panel.body_turn),
                             ("Surface mesh", panel.surface_picker.edit)):
            for section in panel.findChildren(QWidget):
                if isinstance(getattr(section, "header", None), QAbstractButton) and hasattr(section, "body"):
                    section.header.setChecked(False)
            for area in (panel.parts_area, *panel._part_scrolls.values()):
                area.verticalScrollBar().setValue(0)
            panel.show_part("body")
            self.wait()
            panel._go_to_requirement(label)
            self.wait()
            self.assertEqual(field.visibleRegion().boundingRect(), field.rect(), label)
            # Also when only an edge of the field is cut off. A long message leaves less room.
            panel.status_label.setText("Saved.\n" * 8)
            panel.status_label.setVisible(True)
            self.wait()
            page = panel.part_pages.currentWidget()
            top = field.mapTo(page.widget(), QPoint()).y()
            for hidden in (top + 4, top + field.height() - 4 - page.viewport().height()):
                page.verticalScrollBar().setValue(hidden)
                panel._go_to_requirement(label)
                self.wait()
                self.assertEqual(field.visibleRegion().boundingRect(), field.rect(), label)

    def test_show_me_scrolls_to_a_field_two_sections_deep(self):
        panel, field = self.panel, self.panel.shadow_bias
        self.workspace.show()
        self.body_and_mesh()
        for height in range(550, 800, 50):
            self.workspace.resize(1100, height)
            panel.show_part("review")
            panel.tolerance_section.header.setChecked(False)
            for looked_at in (True, False):         # before, with the sections in it closed
                panel.advanced_section.header.setChecked(looked_at)
                self.wait()
            panel.show_part("body")
            panel._go_to_requirement("Advanced settings valid")
            self.wait()
            self.assertEqual(field.visibleRegion().boundingRect(), field.rect(), height)

    def test_single_precision_azimuths_keep_every_angle_of_the_body(self):
        def single(data):  # a sector in steps of 0.1 degree with one strong look
            data["azimuths"] = (100.0 + 0.1 * np.arange(1, 101)).astype(np.float32)
            data["rcs_amp_real"] = np.full(data["rcs_amp_real"].shape, 0.01)
            data["rcs_amp_real"][0] = 1.0
            data["rcs_amp_imag"] = np.zeros(data["rcs_amp_real"].shape)
            data["rcs_power"] = (4.0 * np.pi * data["rcs_amp_real"] ** 2).astype(np.float32)
            data["rcs_phase"] = np.zeros(data["rcs_amp_real"].shape, np.float32)

        panel = self.panel
        self.pick(panel.base_picker, self.rewrite(
            self.body("double.grim", np.arange(100.0)), "single.grim", single))
        self.pick(panel.surface_picker, self.dir / "box.stl")
        self.units(panel.surface_units)
        self.units(panel.coordinate_units)
        panel.build_button.click()
        self.wait()
        body = next(row for row in self.results._rows if row["key"] == BODY)
        self.assertEqual(len(body["azimuths"]), 100)
        self.assertAlmostEqual(body["statistics"]["peak"], 10.0 * np.log10(4.0 * np.pi), places=3)
        self.assertAlmostEqual(body["statistics"]["average"],
                               10.0 * np.log10(4.0 * np.pi * (1.0 + 99e-4) / 100.0), delta=0.05)

    def test_the_title_is_the_name_of_the_file(self):
        """A long one asks for no more room: its middle is left out."""
        panel = self.panel
        title = lambda: panel.vehicle_title.text()
        self.assertEqual(title(), "New vehicle")
        self.body_and_mesh()
        self.assertEqual(title(), "New vehicle")
        for name in ("rocket", "rocket" + 5 * "_with_a_long_name"):
            panel.save_recipe_path(self.dir / f"{name}.assembly.json")
            self.assertEqual((title(), panel.vehicle_title.minimumSizeHint().width()), (f"Vehicle: {name}", 0))
        self.add_seam()
        self.assertEqual(title(), f"Vehicle: {name} (not saved)")
        self.assertTrue(panel.clear_all())
        self.assertEqual(title(), "New vehicle")

    def test_many_points_are_small_dots(self):
        """The body and its seams stay visible between them. A single one is as large as ever."""
        self.body_and_mesh()
        self.add_button()
        size = lambda name: next(group.style["size"] for group in map(
            self.workspace.scene_model.group, self.workspace.scene_model.group_ids) if group.label == name
            or group.group_id.endswith(name))
        alone = size("button")
        x, y = (each.ravel() for each in np.meshgrid(np.linspace(-0.15, 0.15, 16), np.linspace(-0.4, 0.4, 25)))
        write_points(self.dir / "bolts.csv", [
            [f"bolt{i}", "bolt", *place, 0.1, 0, 0, 1, 1, 0, 0] for i, place in enumerate(zip(x, y))])
        shutil.copy(self.dir / "button.grim", self.dir / "bolt.grim")
        self.panel.add_copies(str(self.dir / "bolt.grim"), str(self.dir / "bolts.csv"), "bolt")
        self.wait()
        self.assertEqual(size("button"), alone)
        self.assertLess(size("bolt"), alone / 4.0)

    def test_the_mouse_wheel_changes_no_setting(self):
        self.add_seam()
        fields = [field for kind in (QComboBox, QAbstractSpinBox) for field in self.panel.findChildren(kind)]
        self.assertGreater(len(fields), 7)
        for field in fields:
            for turn in (-120, 120):
                before = field.currentText() if isinstance(field, QComboBox) else field.value()
                self.app.sendEvent(field, QWheelEvent(
                    QPointF(5, 5), field.mapToGlobal(QPointF(5, 5)), QPoint(), QPoint(0, turn),
                    Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
                after = field.currentText() if isinstance(field, QComboBox) else field.value()
                self.assertEqual(after, before, field.toolTip())

    def table(self):
        """The Results table as text."""
        table = self.results.table
        return [[table.item(row, column).text() for column in range(table.columnCount())]
                for row in range(table.rowCount())]

    def test_results_rank_the_parts_over_the_chosen_angles(self):
        panel, results = self.panel, self.results
        self.body_and_mesh()
        self.add_seam()
        self.add_button([0.2, 0.1, 0.0], [1, 0, 0])
        results.ready.connect(lambda: shown.append(True))
        shown = []
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            panel.build_button.click()
            self.wait()
            built = load(self.dir / "body_vehicle.grim")
            self.assertEqual(len(shown), 1)
            self.assertIs(self.workspace.viewer_tabs.currentWidget(), results)
            rows = {row[0]: row[1:] for row in self.table()}
            self.assertEqual([row[0] for row in self.table()][0], "Whole vehicle")
            self.assertEqual(set(rows), {"Whole vehicle", "Body", "button", "seam", "All added parts"})
            self.assertEqual((results.frequency.findText("All"), results.elevation.findText("All")), (-1, 0))
            # Another cut and the angles around +y, which is at azimuth 0 here.
            results.elevation.setCurrentIndex(results.elevation.findData(20.0))
            self.wait()
            results.polarization.setCurrentIndex(results.polarization.findData("HH"))
            self.wait()
            self.assertEqual([results.sector.itemText(i).split(",")[0] for i in range(results.sector.count())],
                             ["All angles", "+x", "+y", "−x", "−y", "Custom"])
            top, = results.axes.child_axes      # the plot names the same directions
            self.assertEqual({label.get_text(): place % 360.0 for label, place in zip(top.get_xticklabels(), top.get_xticks())},
                             {"+y": 0.0, "−x": 90.0, "−y": 180.0, "+x": 270.0})
            results.sector.setCurrentIndex(1)
            self.assertEqual((results.range_from.value(), results.range_to.value()), (225.0, 315.0))
            results.sector.setCurrentIndex(2)
            self.assertEqual((results.range_from.value(), results.range_to.value()), (315.0, 45.0))
            chosen = np.isin(built["azimuths"], (330.0, 0.0, 30.0))
            cut = (chosen, list(built["elevations"]).index(20.0), 0, list(built["polarizations"]).index("HH"))
            sigma = lambda path: 4 * np.pi * np.abs(amplitude(load(path))[cut]) ** 2
            vehicle = sigma(self.dir / "body_vehicle.grim")
            rows = {row[0]: row[1:] for row in self.table()}
            self.assertEqual([rows["Whole vehicle"][index] for index in (0, 2, 3)],
                             [f"{decibels(value):.1f}" for value in (vehicle.max(), vehicle.mean(), np.median(vehicle))])
            body = sigma(self.dir / "body.grim").mean()
            self.assertEqual(rows["Body"][2], f"{decibels(body):.1f}")
            averages = [float(row[3]) for row in self.table()[1:-1]]
            self.assertEqual(averages, sorted(averages, reverse=True))
            # What the table says of a part left out is what building without it gives.
            self.assertAlmostEqual(float(rows["All added parts"][4]), decibels(body / vehicle.mean()), delta=0.051)
            said = {}
            for name, sector, angles in (("button", 2, (330.0, 0.0, 30.0)), ("seam", 3, (60.0, 90.0, 120.0))):
                results.sector.setCurrentIndex(sector)
                cut = (np.isin(built["azimuths"], angles), *cut[1:])
                said[name] = (next(row for row in self.table() if row[0] == name)[5], cut,
                              sigma(self.dir / "body_vehicle.grim").mean())
            for name, (change, cut, whole) in said.items():
                self.set_checked(name, Qt.Unchecked)
                panel.build_button.click()
                self.wait()
                self.assertNotIn(name, [row[0] for row in self.table()])
                self.set_checked(name, Qt.Checked)
                left = sigma(self.dir / "body_vehicle.grim").mean()
                if name == "seam":  # the body hides the button from here
                    self.assertEqual((change, left), ("none left", 0.0))
                else:
                    self.assertLess(float(change), -3.0)
                    self.assertAlmostEqual(float(change), decibels(left / whole), delta=0.051)
            # The body is listed at the angles that the vehicle was built at.
            results.sector.setCurrentIndex(0)
            panel.study_fields["study_azimuths_deg"].setText("240:330:30")
            panel.study_fields["study_azimuths_deg"].editingFinished.emit()
            self.wait()
            panel.build_button.click()
            self.wait()
            results.elevation.setCurrentIndex(results.elevation.findData(20.0))
            self.wait()
            body = load(self.dir / "body.grim")
            self.assertEqual(results.polarization.currentText(), "VV")
            quarter = 4 * np.pi * np.abs(amplitude(body)[8:12, cut[1], 0, 0]) ** 2
            self.assertGreater(quarter.min(), 0.0)
            body = next(row for row in self.table() if row[0] == "Body")
            self.assertEqual([body[index] for index in (1, 3, 4)], [
                f"{decibels(value):.1f}" for value in (quarter.max(), quarter.mean(), np.median(quarter))])
        self.assertEqual(results.status.text(), "")
        # Typing a range leaves the named ones; a range without angles says so.
        results.range_from.setValue(31.0)
        results.range_to.setValue(59.0)
        self.assertEqual(results.sector.currentText(), "Custom")
        self.assertEqual(self.table()[0][1], "–")
        self.assertIn("no angle within this range", results.status.text())

        self.assertTrue(panel.clear_all())
        self.assertEqual(self.table(), [])
        self.assertIn("Build the vehicle", results.status.text())

    def test_results_over_all_frequencies_and_elevations(self):
        """The table counts every sample of the files, and the plot shows their average."""
        panel, results, page = self.panel, self.results, self.workspace.interference_page

        def and_weaker(payload):
            """At a second frequency."""
            payload["frequencies"] = np.array([3.0, 3.2])
            for key, share in (("rcs_amp_real", 0.5), ("rcs_amp_imag", 0.5), ("rcs_power", 0.25), ("rcs_phase", 1.0)):
                payload[key] = np.concatenate([payload[key], share * payload[key]], axis=2)

        self.body_and_mesh()
        self.pick(panel.base_picker, self.rewrite(self.dir / "body.grim", "two.grim", and_weaker))
        seam = load(self.dir / "seam.grim")
        field = np.linspace(0.2, 1.0, len(seam["azimuths"]))[:, None] * [1.0, 3.0]
        write_line_response(self.dir / "seam.grim", seam["azimuths"], [3.0, 3.2], field, 0.5j * field)
        self.add_seam()
        panel.build_button.click()
        self.wait()
        total = Path(results._paths[-1][2])

        def sigma(path):
            stored = load(path)
            return 4 * np.pi * np.abs(amplitude(stored)[..., list(stored["polarizations"]).index("VV")]) ** 2
        whole, body = sigma(total), sigma(self.dir / "two.grim")
        azimuths, elevations = np.arange(0.0, 360.0, 30.0), [-20.0, 0.0, 20.0]
        for frequency, elevation, sector in ((None, None, "All angles"), (3.2, None, "+x"), (None, 20.0, "+x")):
            with self.subTest(frequency, elevation=elevation, sector=sector):
                for combo, value in ((results.frequency, frequency), (results.elevation, elevation)):
                    combo.setCurrentIndex(0 if value is None else combo.findData(value))
                    self.wait()
                results.sector.setCurrentText(next(
                    results.sector.itemText(i) for i in range(results.sector.count())
                    if results.sector.itemText(i).startswith(sector)))
                at = (slice(None) if elevation is None else [elevations.index(elevation)],
                      slice(None) if frequency is None else [[3.0, 3.2].index(frequency)])
                seen = np.isin(azimuths, (240.0, 270.0, 300.0)) if sector == "+x" else np.full(12, True)
                vehicle, alone = whole[:, at[0]][:, :, at[1]], body[:, at[0]][:, :, at[1]]
                rows = {row[0]: row[1:] for row in self.table()}
                chosen = vehicle[seen]
                self.assertEqual(rows["Whole vehicle"][:4], [
                    f"{decibels(chosen.max()):.1f}", f"{azimuths[seen][np.argmax(chosen.max(axis=(1, 2)))]:g}",
                    f"{decibels(chosen.mean()):.1f}", f"{decibels(np.median(chosen)):.1f}"])
                self.assertEqual(rows["Body"][2], f"{decibels(alone[seen].mean()):.1f}")
                self.assertEqual(rows["seam"][4], f"{decibels(alone[seen].mean() / chosen.mean()):+.1f}")
                self.assertEqual(results.axes.get_ylabel(), "Average RCS (dBsm)")
                drawn = next(line for line in results.axes.lines if line.get_label() == "Whole vehicle")
                np.testing.assert_allclose(drawn.get_ydata(), decibels(vehicle.mean(axis=(1, 2))), atol=1e-4)
                # The Interference page is about one sample: where the vehicle returns the most.
                place = np.unravel_index(np.argmax(vehicle), vehicle.shape)
                self.assertEqual((page.azimuth.value(), page.sample.text()), (
                    azimuths[place[0]], f"{np.array([3.0, 3.2])[at[1]][place[2]]:g} GHz, "
                                        f"elevation {np.array(elevations)[at[0]][place[1]]:g}°, VV"))
                self.assertEqual(page.table.item(0, 1).text(), f"{decibels(vehicle.max()):.1f}")
        # The table can be saved, with what it was taken over.
        saved = self.dir / "out.csv"
        saved.touch()
        with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(str(saved), "")) as asked:
            with self.refused("out.csv"):
                results.save_table.click()
            self.assertIn("out.csv can't be opened now.", results.status.text())
            results.save_table.click()
        self.assertEqual(Path(asked.call_args.args[2]), total.with_name(f"{total.stem}_results.csv"))
        with open(saved, encoding="utf-8-sig", newline="") as stream:
            header, *rows = csv.reader(stream)
        self.assertEqual(header[:2] + header[-5:], [
            "Part", "Peak (dBsm)", "GHz", "Elevation (°)", "Pol", "Angles from (°)", "Angles to (°)"])
        self.assertEqual(rows, [[*row, "All", "20.0", "VV", "225", "315"] for row in self.table()])
        self.assertTrue(panel.clear_all())
        self.assertFalse(results.save_table.isEnabled())

    def test_results_name_a_file_that_is_gone_or_damaged(self):
        """One that was built, or that the vehicle was built from; so does the window for single placements."""
        panel, results, inspector = self.panel, self.results, self.workspace.interference_inspector
        self.body_and_mesh()
        self.add_seam()
        self.pick(panel.output_picker, self.dir / "whole.grim")
        panel.build_button.click()
        self.wait()
        parts, rows = "The parts could not be shown one by one: ", len(self.table())
        for name, before in (("whole.grim", ""), ("whole_parts.grim", ""), ("seam.grim", parts), ("body.grim", "")):
            file = self.dir / name
            whole, saved = file.read_bytes(), file.stat().st_mtime_ns
            inside = whole[:len(whole) // 3] + bytes(400) + whole[len(whole) // 3 + 400:]
            for content in (None, whole[:len(whole) // 2], b"some text", inside):
                with self.subTest(name, content=content and content[:9], size=content and len(content)):
                    if content is None:
                        file.unlink()
                    else:
                        file.write_bytes(content)
                    said = f"{name} was not found." if content is None else (
                        f"{name} is damaged or not a .grim response. Export it again, or choose another file.")
                    results._known.clear()          # the fields of the parts that were worked out before
                    results.elevation.setCurrentText("20.0" if results.elevation.currentText() == "0.0" else "0.0")
                    self.wait()
                    told = results.status.text().split(" | ")
                    self.assertIn(said, [each.removeprefix(parts) for each in told])
                    self.assertEqual(len(told), len(set(told)))
                    if content is not inside:
                        self.assertEqual(told, [before + said])
                        inspector.inspect_at(3.0, 45.0, 0.0, "VV")
                        self.wait(lambda: inspector._thread)
                        (self.assertNotIn if "whole" in name else self.assertIn)(said, inspector.status.text())
                    file.write_bytes(whole)
                    os.utime(file, ns=(saved, saved))
            results.elevation.setCurrentText("-20.0")
            self.wait()
            self.assertEqual((results.status.text(), len(self.table())), ("", rows))
        # The folder is named when it is gone itself, as on a network drive that is away.
        folder = Path(results._paths[-1][2]).parent
        os.rename(self.dir, f"{self.dir}_away")
        try:
            results.elevation.setCurrentText("20.0")
            self.wait()
        finally:
            os.rename(f"{self.dir}_away", self.dir)
        self.assertEqual(results.status.text(), f"The folder {folder} was not found.")

    def test_results_plot_follows_the_check_marks_and_the_theme(self):
        from GRIM_Backend.ui.palette import APPLICATION_PALETTES
        from matplotlib.backend_bases import MouseEvent
        from matplotlib.colors import to_hex

        panel, results = self.panel, self.results
        self.body_and_mesh()
        self.add_seam()
        self.add_button([0.2, 0.1, 0.0], [1, 0, 0])
        panel.build_button.click()
        self.wait()
        drawn = lambda: {line.get_label(): line for line in results.axes.lines if line.get_label()[0] != "_"}
        self.assertEqual(set(drawn()), {"Whole vehicle", "Body", "button", "seam"})
        names = [row[0] for row in self.table()]
        results.table.item(names.index("Body"), 0).setCheckState(Qt.Unchecked)
        self.assertEqual(set(drawn()), {"Whole vehicle", "button", "seam"})
        results.polarization.setCurrentIndex(1)  # the choice stays for another cut
        self.wait()
        self.assertEqual(set(drawn()), {"Whole vehicle", "button", "seam"})
        for name in ("Dark", "Windows Classic"):
            palette = APPLICATION_PALETTES[name]
            self.workspace.apply_application_palette(palette)
            self.assertEqual(to_hex(results.figure.get_facecolor()), palette["panel_bg"])
            self.assertEqual(to_hex(results.axes.yaxis.label.get_color()), palette["text"])
            icon = results.toolbar.actions()[0].icon().pixmap(24, 24).toImage()
            inks = {icon.pixelColor(x, y).name() for x in range(icon.width()) for y in range(icon.height())
                    if icon.pixelColor(x, y).alpha() == 255}
            self.assertEqual(inks, {palette["text"]})
            # What is to do and what is done can be read, also in a list that is lighter than the window.
            self.assertEqual(panel.parts_table.item(0, 4).foreground().color().name(), status_colors.done())
            for background in (palette["panel_bg"], palette.get("field_bg", palette["win_bg"])):
                for color in (status_colors.done(), status_colors.todo()):
                    self.assertEqual(response_comparison._readable(color, background, 4.5), color)
        for name, palette in APPLICATION_PALETTES.items():
            self.workspace.apply_application_palette(palette)
            with self.subTest(name):
                self.assertEqual(response_comparison._readable(status_colors.error(), palette["panel_bg"], 4.5),
                                 status_colors.error())
        # On the dark theme a part has exactly the color of the list.
        self.workspace.apply_application_palette(APPLICATION_PALETTES["Dark"])
        self.assertEqual(to_hex(drawn()["button"].get_color()), panel.part_color("point", "button"))
        # The pointer reads every drawn curve at the nearest stored angle.
        line = drawn()["button"]
        x, y = results.axes.transData.transform((242.0, sum(results.axes.get_ylim()) / 2))
        results._pointer_moved(MouseEvent("motion_notify_event", results.canvas, x, y))
        index = list(line.get_xdata()).index(240.0)
        self.assertIn("<b>240°</b>", results._readout.text())
        self.assertIn(f"<b>{line.get_ydata()[index]:.1f}</b> button", results._readout.text())
        # The change from the body has one scale of its own.
        body = next(row for row in results._rows if row["key"][0] == "body")["db"]
        whole = drawn()["Whole vehicle"].get_ydata()
        results.show_difference.setChecked(True)
        self.assertEqual(set(drawn()), {"Whole vehicle"})
        known = np.isfinite(body)
        np.testing.assert_allclose(drawn()["Whole vehicle"].get_ydata()[known], (whole - body)[known], atol=1e-9)
        self.assertEqual(len(results.figure.axes), 1)
        results.show_difference.setChecked(False)
        # Another result joins in, also one that is named like a curve of this one.
        names = [row[0] for row in self.table()]
        shutil.copy(self.dir / "body.grim", self.dir / "Whole vehicle.grim")
        for _again in range(2):
            with mock.patch("GRIM_Backend.assembly.response_comparison.QFileDialog.getOpenFileName",
                            return_value=(str(self.dir / "Whole vehicle.grim"), "")):
                results.add_variant()
            self.wait()
        rows = self.table()
        self.assertEqual([row[0] for row in rows], [*names, "Whole vehicle"])
        self.assertEqual(rows[-1][1:5], next(row for row in rows if row[0] == "Body")[1:5])
        self.assertNotEqual(rows[-1][1:5], rows[0][1:5])
        # Two of one name tell their folders, and any other just its name.
        self.assertEqual(told_apart(["/a/new/ship.grim", "/a/old/ship.grim", "/a/old/boat.grim"]),
                         ["ship (new)", "ship (old)", "boat"])
        self.assertEqual(told_apart(["/a/new/out/ship.grim", "/a/old/out/Ship.grim"]), ["ship (new)", "Ship (old)"])
        self.assertEqual(told_apart(["/a/b/ship.grim", "/a/c/ship.grim", "/b/c/ship.grim"]),
                         [f"ship ({Path(folder)})" for folder in ("/a/b", "/a/c", "/b/c")])
        # One that counts its azimuths from -180 has the same looks as the body.
        self.body("half_turn.grim", np.arange(-180.0, 181.0, 30.0))
        with mock.patch("GRIM_Backend.assembly.response_comparison.QFileDialog.getOpenFileName",
                        return_value=(str(self.dir / "half_turn.grim"), "")):
            results.add_variant()
        self.wait()
        results.show_difference.setChecked(True)
        change = drawn()["half_turn"]
        np.testing.assert_allclose(change.get_xdata(), np.arange(-180.0, 181.0, 30.0))
        alike = next(row["db"] for row in results._rows if row["key"][0] == "body")[[*range(6, 12), *range(7)]]
        np.testing.assert_allclose(change.get_ydata()[np.isfinite(alike)], 0.0, atol=1e-6)
        results.show_difference.setChecked(False)
        # Shares that no longer add up to the saved file are not shown.
        seam, other = load(self.dir / "seam.grim"), 0.5 * np.ones((37, 1))
        write_line_response(self.dir / "seam.grim", seam["azimuths"], seam["frequencies"], other, other)
        results.elevation.setCurrentIndex(results.elevation.findData(20.0))
        self.wait()
        self.assertIn("has changed since it was built", results.status.text())
        self.assertEqual({row[0] for row in self.table()}, {"Whole vehicle", "Body", "All added parts", "half_turn"})

    def test_results_say_when_the_vehicle_has_changed_since_the_build(self):
        """While a build would give another result, and not for what changes none."""
        panel, results, tabs = self.panel, self.results, self.workspace.viewer_tabs
        file, inlet = lambda name: self.dir / name, lambda: panel.model.values.pieces[0]

        def told():
            self.wait()
            tabs.setCurrentWidget(results)
            return results.changed_note.isVisible()

        def saved_again(name, seconds):
            before = file(name).stat()
            os.utime(file(name), ns=(before.st_atime_ns, before.st_mtime_ns + seconds * 10**9))
            QApplication.sendEvent(panel, QShowEvent())

        def moved(name, to):
            os.rename(file(name), file(to))
            QApplication.sendEvent(panel, QShowEvent())

        def seam_from(y):
            self.points_csv("seam.csv", ("top", [[0.05, y, 0.1, 0, 0, 1], [0.05, 0.3, 0.1, 0, 0, 1]]),
                            columns="x,y,z,nx,ny,nz")
            QApplication.sendEvent(panel, QShowEvent())

        def entered(box, text):
            box.setText(text)
            box.editingFinished.emit()

        def settings(kind, name, **changes):
            panel.show_part(kind, name)
            panel._change_part_settings(kind, **changes)

        self.with_parts()
        self.assertFalse(told())                            # there is no result yet
        self.builds()
        self.assertFalse(told())
        self.assertEqual(results.changed_note.text(), "The vehicle has changed since this build.")
        azimuths, read = panel.study_fields["study_azimuths_deg"], lambda: panel.use_points("line", "seam", file("seam.csv"))
        for what, change, take_back in (
                ("a part left out", lambda: self.set_checked("button", Qt.Unchecked),
                 lambda: self.set_checked("button", Qt.Checked)),
                ("a part removed", lambda: panel.remove_vehicle_feature("line", "seam"), self.add_seam),
                ("shadows", panel.shadow.click, panel.shadow.click),
                ("the turn of the body", lambda: entered(panel.body_turn, "30"), lambda: entered(panel.body_turn, "")),
                ("azimuths", lambda: entered(azimuths, "0, 30"), lambda: entered(azimuths, "")),
                ("units", lambda: self.units(panel.coordinate_units, "inches"), lambda: self.units(panel.coordinate_units)),
                ("mirror", lambda: settings("point", "button", mirror="x"), lambda: settings("point", "button", mirror=False)),
                ("sides", lambda: settings("line", "seam", flip_drawing=True),
                 lambda: settings("line", "seam", flip_drawing=False)),
                ("the mesh", lambda: self.pick(panel.surface_picker, ""), lambda: (
                    self.pick(panel.surface_picker, file("box.stl")), self.units(panel.surface_units))),
                *((name, lambda name=name: saved_again(name, 1), lambda name=name: saved_again(name, -1))
                  for name in ("body.grim", "box.stl", "button.grim", "seam.grim", "inlet.grim"))):
            with self.subTest(what):
                change()
                self.assertTrue(told())
                take_back()
                self.assertFalse(told())
        with self.subTest("the points of a line"):
            whole = file("seam.csv").read_bytes()
            seam_from(-0.1)                                 # in another program; the build asks to read it again
            self.assertTrue(told())
            read()
            self.assertTrue(told())
            file("seam.csv").write_bytes(whole)
            read()
            self.assertFalse(told())
        for what, change in (
                ("the name of a part", lambda: panel._piece_edited("inlet", dict(inlet(), name="duct"))),
                ("a folder", lambda: (self.click_row("seam"), self.new_folder(
                    "Lines", lambda: self.list_menu("Move to", "New folder")))),
                ("an eye", lambda: panel.part_eyes.set_hidden([("point", "button")])),
                ("the units of the view", lambda: self.workspace._choose_display_units("Feet")),
                ("a tolerance", lambda: panel.normal_tol.setValue(panel.normal_tol.value() + 5.0)),
                ("the place of the result", lambda: self.pick(panel.output_picker, file("other.grim"))),
                ("the place of the vehicle", lambda: panel.save_recipe_path(file("other.assembly.json"))),
                ("a file that is gone", lambda: moved("button.grim", "kept.grim")),
                ("a file that is back", lambda: moved("kept.grim", "button.grim")),
                ("the same part, added again", lambda: (
                    panel.show_part("piece", "duct"), panel.remove_part_button.click(),
                    panel.add_piece(str(file("inlet.grim")))))):
            with self.subTest(what):
                change()
                self.assertFalse(told())
        # A new build ends it, and another vehicle has no result here yet.
        panel.shadow.click()
        self.assertTrue(told())
        self.builds()
        self.assertFalse(told())
        panel.shadow.click()
        self.assertTrue(told())
        panel._recipe_dirty = False
        panel.load_recipe_path(file("other.assembly.json"))
        self.assertFalse(told())
        panel.shadow.click()
        self.assertFalse(told())

    def test_interference_shows_the_parts_at_the_clicked_angle(self):
        panel, results, page = self.panel, self.results, self.workspace.interference_page
        title = lambda: self.workspace.viewer_tabs.tabText(2)
        said = lambda: {page.table.item(row, 0).text(): [page.table.item(row, column).text() for column in (1, 2, 3)]
                        for row in range(page.table.rowCount())}
        self.workspace.resize(1300, 850)
        self.workspace.show()
        self.assertEqual(title(), "Interference")
        self.assertIn("Build the vehicle", page.message.text())
        self.assertFalse(page.single.isEnabled())
        self.body_and_mesh()
        self.add_seam()
        self.add_button([0.2, 0.1, 0.0], [1, 0, 0])
        panel.build_button.click()
        self.wait()
        # At first it is the peak of the vehicle, whatever the cut.
        for elevation in (0.0, 20.0):
            results.elevation.setCurrentIndex(results.elevation.findData(elevation))
            self.wait()
            self.assertEqual(page.azimuth.value(), float(self.table()[0][2]))
        self.assertEqual(set(said()), {"Whole vehicle", "Body", "button", "seam"})

        def click(azimuth, drag=0):
            canvas, axes = results.canvas, results.axes
            x, y = axes.transData.transform((azimuth, sum(axes.get_ylim()) / 2)) / canvas.device_pixel_ratio
            start = QPoint(round(x), round(canvas.height() - y))
            QTest.mousePress(canvas, Qt.LeftButton, Qt.NoModifier, start)
            QTest.mouseRelease(canvas, Qt.LeftButton, Qt.NoModifier, start + QPoint(drag, 0))
        click(242.0)
        self.assertEqual((title(), page.azimuth.value()), ("Interference at 240°", 240.0))
        self.assertIn(240.0, [line.get_xdata()[0] for line in results.axes.lines if len(line.get_xdata()) == 2])
        self.assertIs(self.workspace.viewer_tabs.currentWidget(), results)
        click(90.0, drag=40)
        self.assertEqual(title(), "Interference at 240°")
        page.azimuth.stepBy(1)
        self.assertEqual(title(), "Interference at 270°")
        page.azimuth.setValue(236.0)                        # typed: the nearest angle that is stored
        self.assertEqual((title(), page.azimuth.value()), ("Interference at 240°", 240.0))

        # The numbers are those of the files, and of a build without the part.
        def level(name):
            grid = load(self.dir / name)
            place = (list(grid["azimuths"]).index(240.0), list(grid["elevations"]).index(20.0), 0, 0)
            return decibels(4 * np.pi * np.abs(amplitude(grid)[place]) ** 2)
        before, whole = said(), level("body_vehicle.grim")
        self.assertEqual(before["Whole vehicle"], [f"{whole:.1f}", "", ""])
        self.assertEqual(before["Body"][0], f"{level('body.grim'):.1f}")
        self.assertEqual(before["Body"][2], f"{level('body_parts.grim') - whole:+.1f}")
        # The arrows of the parts lead from the start to the end of that of the vehicle.
        arrows = [np.diff(np.array(line.get_data()), axis=1)[:, 0]
                  for line in page.axes.lines if len(line.get_xdata()) == 2]
        self.assertEqual(len(arrows), 4)
        np.testing.assert_allclose(sum(arrows[1:]), arrows[0], atol=1e-9 * np.abs(arrows[0]).max())
        self.assertAlmostEqual(decibels(4 * np.pi * float(arrows[0] @ arrows[0])), whole, places=4)
        # Every placement at the same look, from the page's button.
        inspector = self.workspace.interference_inspector
        page.single.click()
        self.wait(lambda: inspector._thread)
        self.assertEqual(inspector._result["key"][1:], (float(results.frequency.currentData()), 240.0, 20.0))
        self.assertIn(f"({whole:.4g} dBsm)", inspector.total.text())
        # What was only checked, and not built, is never shown as the vehicle that is.
        self.set_checked("button", Qt.Unchecked)
        self.builds(QMessageBox.No)
        inspector.evaluate.click()
        self.wait(lambda: inspector._thread)
        self.assertIn("The vehicle has changed since it was built.", inspector.status.text())
        # Once it is as it was built again, the plan of the build counts, also after it was saved.
        self.set_checked("button", Qt.Checked)
        panel.save_vehicle_action.trigger()
        inspector.evaluate.click()
        self.wait(lambda: inspector._thread)
        self.assertIn(f"({whole:.4g} dBsm)", inspector.total.text())
        self.workspace.interference_dialog.close()
        self.set_checked("button", Qt.Unchecked)
        self.builds(QMessageBox.Yes)
        results.elevation.setCurrentIndex(results.elevation.findData(20.0))
        self.wait()
        self.assertEqual(title(), "Interference at 240°")   # the choice stays
        self.assertNotIn("button", said())
        self.assertEqual(before["button"][2], f"{level('body_vehicle.grim') - whole:+.1f}")
        self.assertTrue(panel.clear_all())
        self.assertEqual((title(), page.table.isHidden()), ("Interference", True))
        self.assertIn("Build the vehicle", page.message.text())

    def test_a_validation_study_is_checked_from_its_button(self):
        inspector, study, told = self.workspace.interference_inspector, self.dir / "study.json", []
        study.write_text(json.dumps(feature_family.study_template()), encoding="utf-8")
        with (mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(study), "")),
              mock.patch.object(QMessageBox, "exec", lambda dialog: told.append(dialog.text()))):
            inspector.family_study.click()
            self.wait(lambda: inspector._thread)
        self.assertIn("Family study: 0/13 cases passed", inspector.status.text())
        self.assertEqual(told[0].count("awaiting_reference_artifacts"), 13)

    def test_the_chosen_angle_goes_the_short_way_around(self):
        panel, results, page = self.panel, self.results, self.workspace.interference_page
        inspector = self.workspace.interference_inspector
        self.pick(panel.surface_picker, self.dir / "box.stl")
        self.units(panel.surface_units)
        self.add_seam()

        def build(*angles):
            name = f"body{len(list(self.dir.glob('body*')))}.grim"
            self.pick(panel.base_picker, self.body(name, np.arange(*angles)))
            panel.output_picker.set_path(str(self.dir / f"out_{name}"))
            panel.output_picker.editing_finished.emit()
            panel.build_button.click()
            self.wait()
            self.assertEqual(Path(results._paths[-1][2]).name, f"out_{name}")

        def at():
            """The angle of the page, and of the dashed line in Results."""
            return page.azimuth.value(), *(
                line.get_xdata()[0] for line in results.axes.lines if len(set(line.get_xdata())) == 1)
        for angles, typed in (((0.0, 360.0, 15.0), ((-90.0, 270.0), (353.0, 0.0), (-20.0, 345.0), (187.0, 180.0))),
                              ((-180.0, 181.0, 15.0), ((270.0, -90.0), (353.0, 0.0), (200.0, -165.0),
                                                       (179.0, 180.0), (-179.0, -180.0))),
                              # The same look closes the sweep, but it can be measured twice.
                              ((0.0, 361.0, 15.0), ((359.0, 360.0), (1.0, 0.0), (-20.0, 345.0)))):
            build(*angles)
            for azimuth, wanted in typed:
                with self.subTest(angles, typed=azimuth):
                    page.azimuth.setValue(azimuth)
                    self.assertEqual(at(), (wanted, wanted))
        page.azimuth.stepUp()                   # from 345, and there it ends
        self.assertEqual(at(), (360.0, 360.0))
        # Another body can have other angles, or none there: then it is the peak again.
        page.azimuth.setValue(-45.0)
        build(0.0, 360.0, 20.0)
        self.assertEqual(at(), (320.0, 320.0))
        build(0.0, 91.0, 15.0)
        self.assertEqual(at(), (float(self.table()[0][2]),))
        # The window for single placements shows the last angle that was asked for, not one after the other.
        page.azimuth.setValue(30.0)
        page.single.click()
        for azimuth in (45.0, 60.0):
            page.azimuth.setValue(azimuth)
            page.single.click()
        self.wait(lambda: inspector._thread)
        self.assertEqual(inspector._result["key"][2], 60.0)
        # Enter ends an entry there, and presses no button that would undo it.
        self.assertFalse(any(button.autoDefault() for button in self.workspace.interference_dialog.findChildren(QPushButton)))
        # The next look can have a polarization that the one before does not hold.
        with mock.patch.object(inspector, "_evaluate"), mock.patch.object(sys, "excepthook") as failed:
            inspector.inspect_at(3.0, 45.0, 0.0, "HV")
        self.assertEqual((inspector.polarization.currentText(), failed.call_count), ("HV", 0))
        self.workspace.interference_dialog.close()

    def test_results_find_a_polarization_by_the_names_of_the_build(self):
        """One HV stands for both cross-pols, and the added parts are the same in both."""
        panel, results = self.panel, self.results
        self.body_and_mesh()
        self.add_seam()
        for channels, stored in ((["VV", "HH", "HV"], ("VV", "HH", "VH")), (["VV", "HH", "VH", "HV"],) * 2):
            def renamed(payload):
                for key in ("rcs_amp_real", "rcs_amp_imag", "rcs_power", "rcs_phase"):
                    payload[key] = payload[key][..., [0, 1, 2, 2][:len(channels)]]
                payload["polarizations"] = np.array(channels)
                for key in ("polarization_alias_primary", "polarization_aliases_json"):
                    payload.pop(key, None)

            name = "_".join(channels)
            self.pick(panel.base_picker, self.rewrite(self.dir / "body.grim", f"{name}.grim", renamed))
            panel.output_picker.set_path(str(self.dir / f"out_{name}.grim"))
            panel.output_picker.editing_finished.emit()
            panel.build_button.click()
            self.wait()
            for polarization in stored:
                with self.subTest(channels, polarization=polarization):
                    results.polarization.setCurrentText(polarization)
                    self.wait()
                    self.assertEqual((results.polarization.currentText(), results._last_result["errors"]),
                                     (polarization, []))
                    self.assertEqual({row[0] for row in self.table()}, {"Whole vehicle", "Body", "seam", "All added parts"})
                    drawn = {}
                    for each in ("-20.0", "20.0", "All", "0.0"):
                        results.elevation.setCurrentText(each)
                        self.wait()
                        self.assertEqual(results._last_result["errors"], [])
                        drawn[each] = np.nan_to_num(10 ** (results.axes.lines[0].get_ydata() / 10))
                    np.testing.assert_allclose(drawn.pop("All"), np.mean(list(drawn.values()), axis=0), rtol=1e-6)
                    page = self.workspace.interference_page
                    self.assertEqual({page.table.item(row, 0).text() for row in range(page.table.rowCount())},
                                     {"Whole vehicle", "Body", "seam"})

    def test_an_angle_is_read_as_it_is_shown(self):
        for kind in (interference_page._StoredAngle, response_comparison._AngleBox):
            box = kind()
            self.addCleanup(box.deleteLater)
            box.setDecimals(4)
            box.setRange(-720.0, 720.0)
            box.setSuffix("\u00b0")
            box.show()
            box.setValue(147.1234)
            self.assertEqual(box.text(), "147.1234\u00b0")
            QTest.keyClick(box, Qt.Key.Key_Return)
            self.assertEqual(box.value(), 147.1234)
            box.selectAll()
            QTest.keyClicks(box, "47.5")
            QTest.keyClick(box, Qt.Key.Key_Return)
            self.assertEqual((box.value(), box.text()), (47.5, "47.5\u00b0"))

    def test_interference_numbers_have_no_minus_zero(self):
        number = interference_page._number
        self.assertEqual([number(-0.3, 0), number(-0.04, 1), number(-1.26, 1), number(2.0, 1, "+"),
                          number(-np.inf, 1), number(np.nan, 0)], ["0", "0.0", "-1.3", "+2.0", "none", "\u2013"])

    def test_two_parts_may_give_their_points_the_same_names(self):
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        self.add_button()
        self.assertEqual(panel.status_label.text(), "Added button at 1 point of buttons.csv.")
        self.assertEqual(self.canvas.preview_stage, "input")  # the message outlives the redraw
        panel.model.set_feature_instance_enabled("point", "button1", False)
        shutil.copy(self.dir / "button.grim", self.dir / "knob.grim")
        self.points_csv("knobs.csv", [[0.0, 0.2, 0.1], [-0.05, 0.3, 0.1]])
        (self.dir / "knobs.csv").write_text((self.dir / "knobs.csv").read_text().replace(
            "x,y,z", "x,y,z,name").replace("0.1\n", "0.1,button1\n"))
        before = (self.dir / "buttons.csv").read_bytes(), (self.dir / "knobs.csv").read_bytes()
        panel.add_copies(str(self.dir / "knob.grim"), str(self.dir / "knobs.csv"))
        self.wait()
        self.assertEqual([row[0] for row in panel.model.point_instances], ["button1", "button1_2", "button1_3"])
        self.assertEqual(panel.model.values.excluded_point_placement_ids, {"button1"})
        self.assertEqual(self.parts()["point", "button"][0], "0 of 1 point")
        self.assertEqual(self.parts()["point", "Knob"], ("2 points", "knob.grim", 2, ""))
        self.assertEqual(before, ((self.dir / "buttons.csv").read_bytes(), (self.dir / "knobs.csv").read_bytes()))
        self.assertEqual(self.next_step, "Ready to build.")
        self.set_checked("Knob", Qt.Unchecked)
        self.assertEqual(self.parts()["point", "Knob"][2], 0)
        panel.show_part("point", "Knob")
        panel._remove_selected_part()
        self.wait()
        self.assertNotIn(("point", "Knob"), self.parts())
        self.assertEqual(set(panel.model.values.point_sources), {"button"})

    def test_nothing_changes_while_the_vehicle_is_built(self):
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        panel.build_button.click()
        self.assertTrue(panel.job_is_running())
        self.assertIn("Building", self.next_step)
        for control in (panel.build_button, panel.add_part_button, panel.remove_part_button):
            self.assertFalse(control.isEnabled())
        self.assertTrue(panel.parts_table.isEnabled())
        panel.parts_table.item(1, 0).setCheckState(Qt.Unchecked)
        self.assertEqual(self.parts()["line", "seam"][2], 2)
        self.wait()
        self.assertIn("Saved body_vehicle.grim", self.next_step)
        self.assertTrue(panel.add_part_button.isEnabled())

    def test_the_axis_that_a_part_is_mirrored_across(self):
        """Which side is left depends on how the body is turned, so the axis is chosen."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        write_latch(self.dir / "latch.grim")
        self.latches("latches.csv", ["0.05,0.2,0.1"], "x,y,z")
        self.points_csv("side.csv", [[0.2, 0.1, 0.0], [0.2, 0.3, 0.0]])
        drawn = lambda: sorted(tuple(place) for place in self.workspace.scene_model.group(
            "feature-assembly/points/Latch").geometry.round(6).tolist())
        saved = lambda: panel.model.values.point_response_settings["Latch"]["mirror"]
        panel.add_copies(str(self.dir / "latch.grim"), str(self.dir / "latches.csv"))
        self.wait()
        choice = panel.vehicle_feature_controls["point"]["mirror"]
        enabled = lambda: {button.isEnabled() for button in choice.axes.values()}
        self.assertEqual((choice.axis(), enabled(), drawn()), (False, {False}, [(0.05, 0.2, 0.1)]))
        choice.box.click()
        self.assertEqual((saved(), enabled()), ("x", {True}))
        for axis, image in (("y", (0.05, -0.2, 0.1)), ("z", (0.05, 0.2, -0.1)), ("x", (-0.05, 0.2, 0.1)),
                            ("y", (0.05, -0.2, 0.1))):
            choice.axes[axis].click()
            self.wait()
            self.assertEqual((saved(), drawn()), (axis, sorted([(0.05, 0.2, 0.1), image])))
        self.assertEqual(self.next_step, "Ready to build.")
        # Without a mirror image, a click on the box takes the same axis again.
        choice.box.click()
        self.wait()
        self.assertEqual((saved(), len(drawn()), enabled()), (False, 1, {False}))
        choice.box.click()
        self.assertEqual(saved(), "y")
        self.wait()
        # The next part of the same body starts with it too, in its window and on its page.
        with mock.patch.object(LineDialog, "exec", lambda dialog: started.append(
                [axis for axis, button in dialog.mirror.axes.items() if button.isChecked()])):
            started = []
            self.drop("side.csv", "seam.grim")
        self.assertEqual(started, [["y"]])
        with self.part_dialogs(dict(mirror="z")):
            self.drop("side.csv", "seam.grim")
        self.assertEqual(panel.model.values.line_response_settings["side"]["mirror"], "z")
        # A saved vehicle keeps both.
        path = write_feature_assembly_recipe(
            panel.model.values, self.dir / "axes.assembly.json")
        self.assertEqual(read_feature_assembly_recipe(path).values.line_response_settings["side"]["mirror"], "z")
        text = path.read_text()
        self.assertEqual(text.count('"mirror": "y"'), 1)
        for other in ("true", '"w"'):
            path.write_text(text.replace('"mirror": "y"', f'"mirror": {other}'))
            self.assertRaisesRegex(ValueError, "Point response Latch: mirror must be x, y or z, or false",
                                   read_feature_assembly_recipe, path)

    def test_points_and_lines_also_on_the_other_side(self):
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        write_point_response(self.dir / "bolt.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))
        write_points(self.dir / "points.csv", [
            [name, "bolt", x, y, 0.1, 0, 0, 1, 1, 0, 0]
            for name, x, y in (("a", 0.05, 0.0), ("b", 0.05, 0.1), ("middle", 0.0, 0.2))])
        panel.add_copies(str(self.dir / "bolt.grim"), str(self.dir / "points.csv"), "bolt")
        self.add_seam()
        scene = self.workspace.scene_model
        drawn = lambda kind, name: scene.group(f"feature-assembly/{kind}/{name}").geometry
        self.assertEqual(self.parts()["point", "bolt"][0], "3 points")

        # One check mark: three points become five, because the one in the middle is its own mirror image.
        panel.show_part("point", "bolt")
        controls = panel.vehicle_feature_controls["point"]
        controls["mirror"].box.click()
        self.wait()
        self.assertEqual(self.parts()["point", "bolt"], ("5 points", "bolt.grim", 2, ""))
        self.assertIn("5 points, 2 of them mirror images", controls["placement"].text())
        self.assertEqual(len(drawn("points", "bolt")), 5)
        self.assertEqual(len(panel.point_mapping.response_settings()), 1)
        self.assertEqual(self.next_step, "Ready to build.")
        # The other setting of the part keeps it, and the other way around.
        controls["model"].setCurrentIndex(1)
        controls["model"].activated.emit(1)
        self.assertEqual(panel.model.values.point_response_settings["bolt"],
                         {"one_sided": False, "stand_up": False, "mirror": "x"})
        controls["model"].setCurrentIndex(0)
        controls["model"].activated.emit(0)
        # Leaving one point out leaves out both of its sides.
        panel.model.set_feature_instance_enabled("point", "a", False)
        panel._refresh_vehicle_ui()
        self.assertEqual(self.parts()["point", "bolt"][0], "3 of 5 points")
        panel.model.set_feature_instance_enabled("point", "a", True)

        panel.show_part("line", "seam")
        controls = panel.vehicle_feature_controls["line"]
        self.assertFalse(controls["mirror"].axis())     # each part has its own
        controls["mirror"].box.click()
        self.wait()
        self.assertEqual(self.parts()["line", "seam"][0], "4 lines")
        self.assertEqual(len(drawn("lines", "seam")), 4)
        controls["slant"].click()
        self.assertEqual(panel.model.values.line_response_settings["seam"]["mirror"], "x")
        self.wait()
        # A click on a mirror image selects its part.
        self.workspace.feature_instance_picked.connect(panel.select_feature_instance)
        panel.show_part("body")
        panel.select_feature_instance("line", "side (mirror)")
        self.assertEqual(panel._selected_part, ("line", "seam"))

        # Saved, loaded and built without the window: both sides, as the window shows.
        path = write_feature_assembly_recipe(
            panel.model.values, self.dir / "both.assembly.json")
        model = FeatureAssemblyFormModel(read_feature_assembly_recipe(path).values)
        model.values.output_grim = str(self.dir / "vehicle.grim")
        service = coerce_feature_workflow(workflow)
        model.update_dataset_requirements(model.query_dataset_ids(service))
        plan = model.prepare_preview(service)
        self.assertEqual((len(plan.point_records), len(plan.line_records)), (5, 4))

        # A part that is removed takes its setting along.
        panel.show_part("point", "bolt")
        panel._remove_selected_part()
        self.wait()
        self.assertNotIn("bolt", panel.model.values.point_response_settings)

    def click(self, point, twice=False):
        """Click a point of the vehicle in the 3-D view, as Qt reports it."""
        from PySide6.QtTest import QTest
        from GRIM_Backend.assembly.scene_picking import on_screen
        canvas, ratio = self.canvas, self.canvas.device_pixel_ratio
        x, y, _depth = on_screen(canvas.axes, [point])[0]
        spot = QPoint(round(x / ratio), round((canvas.figure.bbox.height - y) / ratio))
        QTest.mouseClick(canvas, Qt.LeftButton, Qt.NoModifier, spot)
        if twice:
            QTest.mouseDClick(canvas, Qt.LeftButton, Qt.NoModifier, spot)
            QTest.mouseRelease(canvas, Qt.LeftButton, Qt.NoModifier, spot)
        self.app.processEvents()
        return self.panel._selected_part

    def test_a_click_in_the_view_selects_the_part(self):
        panel, canvas, scene = self.panel, self.canvas, self.workspace.scene_model
        self.workspace.feature_instance_picked.connect(panel.select_feature_instance)
        panel.feature_instance_selected.connect(self.workspace.focus_feature_instance)
        self.workspace.resize(1500, 900)
        self.workspace.show()
        self.body_and_mesh()
        self.add_seam()
        self.add_button([0.2, 0.1, 0.0], [1, 0, 0])
        seam = scene.group("feature-assembly/lines/seam").geometry
        button, = scene.group("feature-assembly/points/button").geometry

        def marked():
            return canvas._marked_group if canvas._mark_artists else None

        self.assertEqual(marked(), "feature-assembly/points/button")  # as the parts list has it
        self.assertEqual(self.click(seam[0].mean(axis=0)), ("line", "seam"))
        self.assertEqual(marked(), "feature-assembly/lines/seam")
        self.assertEqual(panel.part_title.text(), "seam")
        limits = canvas._limits()
        self.assertEqual(self.click(button), ("point", "button"))
        self.assertEqual(marked(), "feature-assembly/points/button")
        # A place without a part changes nothing, and one click never moves the view.
        self.assertEqual(self.click(canvas._limits()[:, 1]), ("point", "button"))
        np.testing.assert_allclose(canvas._limits(), limits)

        # A double click zooms to the part, and an edit keeps the zoom.
        self.assertEqual(self.click(button, twice=True), ("point", "button"))
        zoomed = canvas._limits()
        self.assertLess(np.ptp(zoomed[1]), 0.7 * np.ptp(limits[1]))
        write_stl(self.dir / "longer.stl", box((0.4, 1.4, 0.2)))
        self.pick(panel.surface_picker, self.dir / "longer.stl")
        np.testing.assert_allclose(canvas._limits(), zoomed)
        self.workspace.fit_visible()
        fitted = canvas._limits()
        self.pick(panel.surface_picker, self.dir / "box.stl")
        self.assertLess(np.ptp(canvas._limits()[1]), np.ptp(fitted[1]))  # a fitted view keeps fitting

        # One line of a part: a double click marks and frames it.
        self.workspace.fit_visible()
        self.click(seam[1].mean(axis=0), twice=True)
        self.assertIn("feature-assembly/selection", scene.group_ids)
        self.assertLess(np.ptp(canvas._limits()[1]), 0.7 * np.ptp(fitted[1]))
        panel.show_part("point", "button")
        self.assertNotIn("feature-assembly/selection", scene.group_ids)
        # The body and the checks have no outline.
        for part in (("body", ""), ("review", "")):
            panel.show_part(*part)
            self.assertIsNone(marked())
        # A part that is drawn but was just removed is not selected.
        panel.pick_part("point", "gone")
        self.assertEqual(panel._selected_part, ("review", ""))

    def test_the_view_names_the_part_under_a_resting_pointer(self):
        from GRIM_Backend.assembly.scene_picking import on_screen
        self.body_and_mesh()
        self.add_seam()
        seam = self.workspace.scene_model.group("feature-assembly/lines/seam").geometry
        names = [self.canvas.describe_at(*on_screen(self.canvas.axes, [path.mean(axis=0)])[0, :2]) for path in seam]
        self.assertEqual(len(set(names)), len(seam))
        self.assertTrue(all(name.startswith("seam: ") for name in names), names)
        self.assertEqual(self.canvas.describe_at(1.0, 1.0), "")
        # The body's name shows in the tooltip itself, and the view's own help beside it.
        from PySide6.QtCore import QEvent, QPoint
        from PySide6.QtGui import QHelpEvent
        from PySide6.QtWidgets import QToolTip
        self.workspace.show()
        self.app.processEvents()
        x, y, _depth = on_screen(self.canvas.axes, [[0.0, 0.0, 0.0]])[0] / self.canvas.device_pixel_ratio
        for spot, text in ((QPoint(int(x), int(self.canvas.height() - y)), "Body"), (QPoint(2, 2), "Drag to rotate")):
            self.app.sendEvent(self.canvas, QHelpEvent(QEvent.ToolTip, spot, self.canvas.mapToGlobal(spot)))
            self.assertTrue(QToolTip.text().startswith(text), QToolTip.text())

    def test_opening_a_vehicle_shows_all_of_it(self):
        self.body_and_mesh()
        fitted = self.canvas._limits()
        saved = self.dir / "vehicle.assembly.json"
        self.panel.save_recipe_path(saved)
        self.canvas.fit_bounds([[0, 0, 0], [0.1, 0.1, 0.1]])
        self.panel.load_recipe_path(saved)
        self.wait()
        np.testing.assert_allclose(self.canvas._limits(), fitted)

    def test_an_entered_turn_is_seen_when_another_body_is_chosen(self):
        panel = self.panel
        self.body_and_mesh()
        self.pick(panel.base_picker, self.silent("body.grim", "one.grim"))
        self.assertFalse(panel.body_more_section.header.isChecked())
        panel.body_turn.setText("-90")
        panel.body_turn.editingFinished.emit()
        self.assertFalse(panel.body_more_section.header.isChecked())
        self.pick(panel.base_picker, self.silent("body.grim", "two.grim"))
        self.assertEqual((panel.body_turn.text(), panel.body_more_section.header.isChecked()), ("-90", True))

    def test_a_vehicle_that_another_version_saved_is_not_opened(self):
        panel = self.panel
        self.body_and_mesh()
        self.add_seam()
        kept, saved = self.parts(), self.dir / "vehicle.assembly.json"
        panel.save_recipe_path(saved)
        saved_by_another_version(saved)
        panel.status_label.clear()
        self.drop(saved.name)
        self.assertIn("vehicle.assembly.json was saved by another version of GRIM", panel.status_label.text())
        self.assertEqual((self.parts(), self.next_step), (kept, "Ready to build."))

    def test_opening_a_vehicle_leaves_the_last_one_behind(self):
        self.body_and_mesh()
        saved = self.dir / "second.assembly.json"
        self.pick(self.panel.output_picker, self.dir / "second.grim")
        self.panel.save_recipe_path(saved)
        self.pick(self.panel.output_picker, self.dir / "first.grim")
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            for _again in range(2):  # Building the same vehicle twice replaces it.
                self.panel.build_button.click()
                self.wait()
                self.assertIn("Saved first.grim", self.next_step)
                self.assertNotIn("changed", self.panel.status_label.text())
        self.assertIs(self.workspace.viewer_tabs.currentWidget(), self.results)
        self.assertTrue(self.table())
        self.panel.load_recipe_path(saved)
        self.wait()
        self.assertEqual(self.table(), [])
        self.assertIs(self.workspace.viewer_tabs.currentWidget(), self.canvas)
        self.panel.preview_button.click()
        self.wait()
        self.assertRegex(self.next_step, "^Placements checked")
        self.assertFalse((self.dir / "second.grim").exists())

    def test_a_body_without_cross_pol_is_said_before_the_build(self):
        panel = self.panel
        for channels, says in ((["VV"], "It also needs HH"), (["VV", "HH"], "saves the body alone")):
            def keep(payload):
                for key in ("rcs_amp_real", "rcs_amp_imag", "rcs_power", "rcs_phase"):
                    payload[key] = payload[key][..., :len(channels)]
                payload["polarizations"] = np.array(channels)
                for key in ("polarization_alias_primary", "polarization_aliases_json"):
                    payload.pop(key, None)

            name = "_".join(channels) + ".grim"
            self.pick(panel.base_picker, self.rewrite(self.body("body.grim", [0.0, 90.0]), name, keep))
            self.assertIn(says, self.next_step)
        self.pick(panel.surface_picker, self.dir / "box.stl")
        self.units(panel.surface_units)
        self.add_seam()
        self.assertIn("the body file holds only VV, HH. Points and lines also need VH or HV", self.next_step)
        self.set_checked("seam", Qt.Unchecked)
        self.assertIn("saves the body alone", self.next_step)

    def test_the_window_deletes_every_background_worker(self):
        # A worker that is deleted in its own thread can freeze the window for good, though rarely.
        window, deleted = threading.get_ident(), {}

        def watch(worker, thread):
            name = type(worker).__name__
            worker.destroyed.connect(
                lambda: deleted.setdefault(name, set()).add(threading.get_ident()), Qt.DirectConnection)
            QObject.moveToThread(worker, thread)

        kinds = (panel_module._OperationWorker, response_comparison._CutWorker, interference._InspectorWorker)
        for kind in kinds:
            patch = mock.patch.object(kind, "moveToThread", watch, create=True)
            patch.start()
            self.addCleanup(patch.stop)
        self.body_and_mesh()
        self.add_seam()
        self.panel.build_button.click()
        self.wait()
        inspector = self.workspace.interference_inspector
        inspector.evaluate.click()
        self.wait(lambda: inspector._thread)
        self.assertEqual(deleted, {kind.__name__: {window} for kind in kinds})

    def test_a_job_counts_until_the_window_has_cleared_it(self):
        # Clearing an ended job drops the worker, which must not be that of a job started in between.
        self.panel._start_operation("discover", lambda: None)
        thread = self.panel._thread
        thread.quit()
        self.assertTrue(thread.wait(30_000))
        self.assertTrue(self.panel.job_is_running())
        with self.assertRaisesRegex(RuntimeError, "already running"):
            self.panel._start_operation("discover", lambda: None)
        self.wait()
        self.assertFalse(self.panel.job_is_running())

    def test_display_units_follow_the_placements_until_chosen(self):
        self.assertEqual(self.canvas.display_units, "Inches")
        self.units(self.panel.coordinate_units, "millimeters")
        self.assertEqual(self.canvas.display_units, "Millimeters")
        self.assertTrue(self.panel.clear_all())
        self.assertEqual((self.panel.coordinate_units.currentData(), self.canvas.display_units), ("inches", "Inches"))
        self.units(self.panel.coordinate_units, "millimeters")
        choices = {action.data(): action for action in self.workspace.unit_choices.actions()}
        self.assertEqual([name for name, action in choices.items() if action.isChecked()], ["Millimeters"])
        choices["Feet"].trigger()
        self.units(self.panel.coordinate_units, "meters")
        self.assertEqual(self.canvas.display_units, "Feet")
        self.assertTrue(choices["Feet"].isChecked())

    def test_the_display_menu_changes_how_the_vehicle_is_drawn(self):
        self.body_and_mesh()
        menu, canvas = self.workspace.btn_display_options.menu(), self.canvas
        self.assertEqual([action.text() for action in menu.actions()], ["Camera", "Units", "Body", "Arrows"])
        camera, units, body = ({action.text(): action for action in submenu.actions()}
                               for submenu in menu.findChildren(QMenu))
        surface = canvas.model.group("feature-assembly/body")
        for entries, first in ((units, "Inches (in)"), (body, "Solid")):
            self.assertEqual([name for name, action in entries.items() if action.isChecked()], [first])
        canvas.axes.view_init(elev=10.0, azim=10.0)
        for _twice in range(2):                 # also after the view was turned by hand
            camera["From +z (x\u2013y)"].trigger()
            self.assertEqual((canvas.axes.elev, canvas.axes.azim), (90.0, -90.0))
            canvas.axes.view_init(elev=10.0, azim=10.0)
        units["Meters (m)"].trigger()
        self.assertEqual((canvas.display_units, canvas.axes.get_xlabel()), ("Meters", "x (m)"))
        body["Wireframe"].trigger()
        self.assertEqual(surface.style["render_mode"], "Wireframe")
        self.panel._schedule_geometry_preview()
        self.wait()                             # a view that is drawn anew keeps it
        self.assertEqual(canvas.model.group("feature-assembly/body").style["render_mode"], "Wireframe")
        self.assertFalse(canvas._orientation_vectors_visible)
        self.workspace.act_arrows.trigger()
        self.assertTrue(canvas._orientation_vectors_visible)

    def test_the_skin_distance_is_kept_exactly_and_shown_short(self):
        box = self.panel.skin_tol
        self.assertEqual(box.text(), "0.0394 in")
        self.assertAlmostEqual(box.value() * 0.0254, 1.0e-3, places=13)
        QTest.keyClick(box, Qt.Key.Key_Return)      # without typing anything
        self.assertAlmostEqual(box.value() * 0.0254, 1.0e-3, places=13)
        for typed, value, shown in (("0.02", 0.02, "0.02 in"), ("1", 1.0, "1 in"), ("0", 0.0, "0 in"),
                                    ("0.00012", 0.00012, "0.0001 in"), ("0.12345678", 0.12345678, "0.1235 in")):
            box.lineEdit().selectAll()
            QTest.keyClicks(box.lineEdit(), typed)
            for _once_more in range(2):
                QTest.keyClick(box, Qt.Key.Key_Return)
                self.assertEqual((box.value(), box.text()), (value, shown))


if __name__ == "__main__":
    unittest.main()
