"""GRIM side of the Assembly tab: Field + cross-pol sign and the nose setting.

Skipped where GRIM or Qt is not installed beside GHOST.
"""
import contextlib
import csv
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import tracemalloc
from types import SimpleNamespace
import unittest
from unittest import mock

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_ROOT = Path(__file__).resolve().parents[3]
if (_ROOT / "GRIM_Backend").is_dir() and str(_ROOT) not in sys.path:
    sys.path.append(str(_ROOT))
try:
    from PySide6.QtCore import QMimeData, QObject, QPoint, QPointF, QRect, Qt, QUrl
    from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent, QWheelEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import (
        QAbstractButton, QAbstractSpinBox, QApplication, QComboBox, QDialog, QFileDialog, QMessageBox,
        QPushButton, QWidget,
    )
    from GRIM_Backend.assembly import (
        headless, interference, interference_page, panel as panel_module, placement_editor,
        response_comparison, skin_view, tree,
    )
    from GRIM_Backend.assembly.gap_page import GapDialog
    from GRIM_Backend.assembly.gaps import (
        direction_words, edge_names, lay_door, lay_on_skin, response_traits, right_of_drawing, right_side_words,
        sort_pair)
    from GRIM_Backend.assembly.headless import run_recipe
    from GRIM_Backend.assembly.model import (
        FEATURE_RECIPE_VERSION, FeatureAssemblyFormModel, SURFACE_MESH_SUFFIXES,
        coerce_feature_workflow, format_study_samples, parse_study_samples, preflight_base_grim,
    )
    from GRIM_Backend.assembly.recipe import (
        read_feature_assembly_recipe, write_feature_assembly_recipe,
    )
    from GRIM_Backend.assembly.response_comparison import (
        BODY, WHOLE, ResponseComparison, range_statistics, within_angles,
    )
    from GRIM_Backend.assembly.values import FeatureAssemblyValues
    from GRIM_Backend.assembly.wings import (
        format_vector, normalize_wings, parse_vector, wing_problem,
    )
    from GRIM_Backend.assembly.workspace import feature_preview_group_id
    from GRIM_Backend.datasets.grid import RcsGrid
except ImportError as error:
    raise unittest.SkipTest(f"GRIM with Qt is not available: {error}")

from tests.test_assembly_features import (
    RingGaps, BuildFiles, amplitude, as_conic, box, handed_point_response, load, revolved,
    write_line_response, write_lines, write_point_response, write_points, write_stl,
)
from ghost_backend.assembly import fields, mesh_estimate, workflow
from ghost_backend.geometry.frames import CAD2AXIS
from ghost_backend.geometry.surface import SURFACE_SUFFIXES, TriangleSurface
from ghost_backend.assembly.expand_wing_sections import expand_wing_sections

UNITS = dict(azimuth="deg", elevation="deg", frequency="GHz",
             rcs_linear_quantity="sigma_3d", rcs_log_unit="dBsm")
WING_GEO = ("title: w\nsegment: loop\nproperties: 2 -20 0 0 0\n"
            "-0.06 0 0 0.008\n0 0.008 0.06 0\n0.06 0 0 -0.008\n0 -0.008 -0.06 0\n")
UP, DOWN = "grim_conic_spherical_vh_v1", "earth V/H"


class Node:
    """The parts of a tree item that a build reads."""

    def __init__(self, name, grid=None, children=(), mode=None):
        self.name, self.children = name, list(children)
        self.values = {tree._ROLE_TYPE: tree._TYPE_LEAF if grid is not None else tree._TYPE_ROOT,
                       tree._ROLE_GRID: grid, tree._ROLE_MODE: mode or tree._MODE_COH}

    def text(self, _column): return self.name
    def data(self, _column, role): return self.values.get(role)
    def childCount(self): return len(self.children)
    def child(self, index): return self.children[index]
    def parent(self): return None
    def checkState(self, _column): return tree.Qt.Checked


def build(*grids, mode=None, names="abc", axis_mode="strict"):
    report = []
    root = Node("vehicle", children=[
        Node(name, grid, mode=mode) for name, grid in zip(names, grids)])
    grid, _history = tree.build_assembly_grid(root, axis_mode=axis_mode, report=report)
    return grid, " ".join(report)


class FieldAddition(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(4)
        self.field = rng.normal(size=(3, 2, 2, 4)) + 1j * rng.normal(size=(3, 2, 2, 4))
        self.sign = np.array([1, 1, -1, -1])

    def grid(self, field, basis, *, in_units=False, storage="complex"):
        samples = (dict(rcs=field) if storage == "complex"
                   else dict(rcs_power=np.abs(field) ** 2, rcs_phase=np.angle(field)))
        tag = {} if basis is None else {"polarization_basis": basis}
        return RcsGrid(np.arange(3.0), np.arange(2.0), np.array([9.0, 10.0]),
                       np.array(["VV", "HH", "VH", "HV"]), **samples,
                       units={**UNITS, **(tag if in_units else {})}, extra={} if in_units else tag)

    def test_opposite_v_directions_are_matched_before_adding(self):
        for storage in ("complex", "power_phase"):
            for in_units in (False, True):
                with self.subTest(storage=storage, in_units=in_units):
                    down = self.grid(self.field, DOWN)
                    up = self.grid(self.field * self.sign, UP, in_units=in_units, storage=storage)
                    before = np.array(up.rcs)
                    total, report = build(down, up)
                    np.testing.assert_allclose(total.rcs, 2 * self.field, rtol=1e-6)
                    self.assertEqual(total._declared_scalar_metadata("polarization_basis"), DOWN)
                    np.testing.assert_array_equal(up.rcs, before)
                    self.assertIn("sign of its VH/HV was changed", report)
                    self.assertNotIn("different polarization bases", report)
                    # The first input sets the basis of the result.
                    total, _ = build(up, down)
                    np.testing.assert_allclose(total.rcs, 2 * self.field * self.sign, rtol=1e-6)
                    self.assertEqual(total._declared_scalar_metadata("polarization_basis"), UP)

    def test_matching_undeclared_and_power_inputs_keep_their_samples(self):
        up = self.grid(self.field, UP)
        total, report = build(up, up)
        np.testing.assert_allclose(total.rcs, 2 * self.field)
        self.assertNotIn("VH/HV", report)
        total, report = build(up, self.grid(self.field, None))
        np.testing.assert_allclose(total.rcs, 2 * self.field)
        self.assertIn("no recognized V/H basis is stored in 'b'", report)
        total, report = build(self.grid(self.field, DOWN), up, mode=tree._MODE_INCOH)
        np.testing.assert_allclose(total.power, 2 * np.abs(self.field) ** 2)
        self.assertNotIn("VH/HV", report)


class EstimateMark(unittest.TestCase):
    """A sum in the tree says so when it holds a body that was estimated from a mesh."""

    def grid(self, **record):
        extra = {} if not record else {tree.MESH_ESTIMATE_KEY: json.dumps(
            {"schema": "ghost.assembly.mesh-estimate.v1", "bounces": 6, "warnings": [], **record})}
        return RcsGrid([0.0, 1.0], [0.0], [3.0], ["VV"], rcs=np.ones((2, 1, 1, 1), complex),
                       units=dict(UNITS), extra=extra)

    def mark(self, *grids, **options):
        return json.loads(str(build(*grids, **options)[0].extra.get(tree.MESH_ESTIMATE_KEY, "null")))

    def test_it_stays_with_a_sum(self):
        plain = self.grid()
        first = self.grid(mesh="a.stl", mesh_sha256="1" * 64, warnings=["coarse"])
        second = self.grid(mesh="b.stl", mesh_sha256="2" * 64, warnings=["coarse", "holes"])
        self.assertIsNone(self.mark(plain, plain))
        for mode in (tree._MODE_COH, tree._MODE_INCOH):
            self.assertEqual(self.mark(plain, first, mode=mode)["mesh"], "a.stl")
        self.assertEqual(self.mark(first), json.loads(first.extra[tree.MESH_ESTIMATE_KEY]))
        both = self.mark(first, second, plain)
        self.assertEqual((both["mesh"], both["warnings"], both["coating"]),
                         ("a.stl, b.stl", ["coarse", "holes"], None))
        coated = self.grid(mesh="a.stl", coating="ram.csv")
        self.assertEqual(self.mark(first, coated)["coating"], "ram.csv")
        part = self.grid(mesh="c.stl", coating="ram.csv", coated_area="nose.stl", coated_share=0.1)
        both = self.mark(first, part)
        self.assertEqual((both["coated_area"], both.get("coated_share")), ("nose.stl", None))
        self.assertNotIn("mesh_sha256", both)
        blocks = [dict(name="nose", coating="foam.csv", coating_sha256="3" * 64),
                  dict(name="rest", coating=None, coating_sha256=None)]
        blocked = self.grid(mesh="d.exo", blocks=blocks, coated_share=0.2)
        both = self.mark(blocked, coated)
        self.assertEqual((both["coating"], both.get("blocks")), ("foam.csv, ram.csv", None))
        self.assertEqual(self.mark(blocked, blocked)["blocks"], blocks)
        ahead, phi = (self.grid(mesh="a.stl", nose_azimuth_deg=nose) for nose in (0.0, 90.0))
        self.assertEqual((self.mark(phi, phi)["nose_azimuth_deg"], self.mark(phi, phi)["warnings"]), (90.0, []))
        both = self.mark(ahead, phi)
        self.assertNotIn("nose_azimuth_deg", both)
        self.assertIn("nose at different azimuths (0, 90)", " ".join(both["warnings"]))

    def test_grim_and_ghost_take_the_same_mesh_files(self):
        self.assertEqual(SURFACE_MESH_SUFFIXES, SURFACE_SUFFIXES)


class AzimuthTurns(unittest.TestCase):
    """The same looks numbered -180 to 180 and 0 to 360 must be added together."""

    def part(self, azimuths, unit="deg", power_only=False):
        azimuths = np.asarray(azimuths, float)
        angle = np.radians(azimuths)
        field = np.stack([(2.0 + np.sin(angle)) * np.exp(1j * angle), np.cos(angle) + 0j], axis=-1)
        return RcsGrid(azimuths if unit == "deg" else angle, [0.0, 10.0], [9.0], ["VV", "HH"],
                       rcs=np.stack([field, 2 * field], axis=1)[:, :, None],
                       units=dict(UNITS, azimuth=unit))

    def test_full_turns_match_whatever_the_numbering(self):
        turns = [np.arange(0.0, 361.0, 10.0), np.arange(0.0, 360.0, 10.0),
                 np.arange(-180.0, 181.0, 10.0), np.arange(-180.0, 180.0, 10.0)]
        for unit in ("deg", "rad"):
            for first in turns:
                for second in turns:
                    a, b, own = self.part(first, unit), self.part(second, unit), self.part(first, unit)
                    before = np.array(b.rcs)
                    for axis_mode in ("strict", "intersect"):
                        if axis_mode == "strict" and first is second:
                            continue
                        with self.subTest(unit=unit, first=first[[0, -1]], second=second[[0, -1]], mode=axis_mode):
                            total, report = build(a, b, axis_mode=axis_mode)
                            np.testing.assert_array_equal(total.azimuths, own.azimuths)
                            np.testing.assert_allclose(total.rcs, 2 * own.rcs, atol=1e-6)
                            if first[0] != second[0]:
                                self.assertIn("matched a full turn apart", report)
                    np.testing.assert_array_equal(b.rcs, before)
                    total, _report = build(a, b, axis_mode="interp", mode=tree._MODE_INCOH)
                    np.testing.assert_array_equal(total.azimuths, own.azimuths)
                    np.testing.assert_allclose(total.power, 2 * own.power, rtol=1e-5, atol=1e-9)

    def test_sector_across_the_seam(self):
        whole, sector = self.part(np.arange(0.0, 360.0, 10.0)), self.part(np.arange(-30.0, 31.0, 10.0))
        looks = [0, 10, 20, 30, 330, 340, 350]
        with self.assertRaisesRegex(ValueError, "shape|azimuth"):
            build(whole, sector)
        total, report = build(whole, sector, axis_mode="intersect")
        np.testing.assert_array_equal(total.azimuths, looks)
        np.testing.assert_allclose(total.rcs, 2 * self.part(looks).rcs, atol=1e-6)
        self.assertIn("'a' 28 of 144 samples kept; 'b' 28 of 28", report)
        # The 300 degrees the sector never covered are left out, not filled in,
        # also when the sector is stored in two pieces.
        for part in (sector, self.part(looks)):
            for first in (whole, self.part(np.arange(0.0, 361.0, 10.0)), self.part(np.arange(-180.0, 181.0, 10.0))):
                total, report = build(first, part, axis_mode="interp", mode=tree._MODE_INCOH)
                self.assertEqual({float(look) % 360 for look in total.azimuths}, set(looks))
                np.testing.assert_allclose(total.power, 2 * self.part(total.azimuths).power, rtol=1e-5)
                self.assertRegex(report, rf"kept {len(total.azimuths)} of {len(first.azimuths)} azimuth values "
                                         r"of 'a'.*'b' (has none between 30 and 330|covers -30 to 30)")

    def test_shared_numbering_is_left_alone(self):
        a, b = self.part(np.arange(-30.0, 31.0, 10.0)), self.part(np.arange(0.0, 61.0, 10.0))
        for axis_mode in ("intersect", "interp"):
            matched, notes = tree._match_azimuth_turns([a, b], None, axis_mode)
            self.assertIs(matched[0], a)
            self.assertIs(matched[1], b)
            self.assertEqual(notes, [])


class SweepHoles(unittest.TestCase):
    """Interpolate must not invent samples inside a hole of a part's own sweep."""

    def part(self, azimuths=(0.0, 1.0), elevations=(0.0,), frequencies=(9.0,)):
        power = 1.0 + np.add.outer(np.add.outer(np.asarray(azimuths, float), elevations), frequencies)
        return RcsGrid(azimuths, elevations, frequencies, ["VV"], rcs_power=power[..., None],
                       rcs_phase=np.full(power.shape + (1,), np.nan), rcs=None,
                       rcs_domain="power_phase", units=UNITS)

    def kept(self, axis, wanted, stored):
        first, second = self.part(**{axis: wanted}), self.part(**{axis: stored})
        total, report = build(first, second, axis_mode="interp", mode=tree._MODE_INCOH)
        values = np.asarray(getattr(total, axis))
        np.testing.assert_allclose(total.power, 2 * self.part(**{axis: values}).power, rtol=1e-5)
        return list(values), report

    def test_holes_are_left_out_on_every_axis(self):
        wanted, stored = np.arange(0.0, 13.0), [0.0, 1.0, 2.0, 3.0, 9.0, 10.0, 11.0, 12.0]
        for axis, label in (("azimuths", "azimuth"), ("elevations", "elevation"), ("frequencies", "frequency")):
            with self.subTest(axis=axis):
                shift = 1.0 if axis == "frequencies" else 0.0
                values, report = self.kept(axis, wanted + shift, np.add(stored, shift))
                self.assertEqual(values, list(np.add(stored, shift)))
                self.assertIn(f"kept 8 of 13 {label} values of 'a'", report)
                self.assertIn(f"'b' has none between {3 + shift:g} and {9 + shift:g}", report)

    def test_a_coarse_step_is_not_a_hole(self):
        wanted = np.arange(0.0, 41.0)
        for stored in (np.arange(0.0, 41.0, 10.0),                             # evenly coarse
                       np.append(np.arange(0.0, 10.0, 0.5), [10.0, 20.0, 30.0, 40.0]),  # fine, then coarse
                       np.delete(wanted, 7),                                   # one sample missing
                       [0.0, 40.0]):                                           # nothing to judge by
            values, report = self.kept("azimuths", wanted, stored)
            self.assertEqual(values, list(wanted))
            self.assertNotIn("Interpolate kept", report)
        for missing in ([7, 8], [*range(7, 15), *range(16, 27)]):    # one hole; a lone sample between two
            stored = np.delete(wanted, missing)
            values, _report = self.kept("azimuths", wanted, stored)
            self.assertEqual(values, list(stored))

    def test_nothing_left_names_the_hole(self):
        with self.assertRaisesRegex(ValueError, "no overlapping.*'b' has none between 2 and 20"):
            build(self.part([5.0, 6.0, 7.0]), self.part([0.0, 1.0, 2.0, 20.0, 21.0, 22.0]),
                  axis_mode="interp", mode=tree._MODE_INCOH)


class SavedFiles(BuildFiles):
    def test_saved_body_and_delta_with_different_azimuth_numbering(self):
        looks = np.arange(0.0, 360.0, 30.0)
        plan = self.plan(self.body("body.grim", looks), nose_azimuth_deg=0.0)
        workflow.execute_feature_assembly(plan)
        signed = self.dir / "signed.grim"
        RcsGrid.load(str(plan.features_only_output_path)).wrap_azimuth("-180_180").save(str(signed))
        body, delta = RcsGrid.load(str(self.dir / "body.grim")), RcsGrid.load(str(signed))
        self.assertEqual(delta.azimuths.min(), -180.0)
        for axis_mode in ("strict", "intersect"):
            total, _report = build(body, delta, axis_mode=axis_mode)
            np.testing.assert_array_equal(total.azimuths, looks)
            np.testing.assert_allclose(total.rcs, RcsGrid.load(str(plan.output_path)).rcs, atol=1e-9)

    def test_conic_body_plus_feature_delta_equals_the_built_vehicle(self):
        body = self.rewrite(self.body("body.grim", [0.0, 60.0]), "conic.grim", as_conic)
        plan = self.plan(body, nose_azimuth_deg=0.0)
        workflow.execute_feature_assembly(plan)
        stored = {name: RcsGrid.load(str(path)) for name, path in (
            ("body", body), ("delta", plan.features_only_output_path), ("vehicle", plan.output_path))}
        total, report = build(stored["delta"], stored["body"], names=("delta", "body"))
        np.testing.assert_allclose(total.rcs, stored["vehicle"].rcs, atol=1e-9)
        self.assertIn("'body' stores V in the opposite direction", report)
        # The tree still recognizes the body from its stored samples.
        self.assertEqual(tree._assembly_response_physics_sha256(stored["body"]),
                         tree._declared_base_response_hash(stored["delta"]))

    def test_imported_sentri_table_lines_up_at_nose_azimuth_90(self):
        # One body field, written as GRIM looks and as a SENTRi theta/phi table
        # solved in the CAD axes: phi = azimuth + 90.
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

        advice = "set Nose azimuth to 90"
        self.assertTrue(any(advice in text for text in self.plan(body).validation_warnings))
        plan = self.plan(body, nose_azimuth_deg=90.0)
        self.assertFalse(any(advice in text for text in plan.validation_warnings))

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

    def test_recipe_carries_the_nose_azimuth(self):
        body = self.body("body.grim", [0.0, 90.0])
        values = FeatureAssemblyValues(
            base_grim=str(body), output_grim=str(self.dir / "vehicle.grim"),
            coordinate_units="meters", surface_mesh=str(self.dir / "box.stl"),
            surface_units="meters", line_locations_csv=str(self.dir / "lines.csv"),
            line_datasets={"seam": str(self.dir / "seam.grim")}, nose_azimuth_deg=90.0,
            line_response_settings={"seam": {"slant_correction": True}})
        path = write_feature_assembly_recipe(
            values, self.dir / "study.assembly.json", name="study", variant="a")
        model = FeatureAssemblyFormModel(read_feature_assembly_recipe(path).values)
        service = coerce_feature_workflow(workflow)
        model.update_dataset_requirements(model.query_dataset_ids(service))
        before = model._semantic_signature()
        self.assertEqual(model.prepare_preview(service).radar_grid["axis_az_deg"], 90.0)
        model.values.nose_azimuth_deg = 0.0
        self.assertNotEqual(model._semantic_signature(), before)
        self.assertIs(model.values.line_response_settings["seam"]["slant_correction"], True)
        # The same recipe builds without the tab.
        run_recipe(path, acknowledge_warnings=True)
        built = amplitude(load(self.dir / "vehicle.grim"))
        self.assertGreater(np.abs(built - amplitude(load(body))).max(), 1e-4)
        text = Path(path).read_text(encoding="utf-8")
        old = self.dir / "old.assembly.json"
        old.write_text(text.replace('"nose_azimuth_deg": 90.0,', "").replace(
            f'"version": {FEATURE_RECIPE_VERSION}', '"version": 7'), encoding="utf-8")
        self.assertIsNone(read_feature_assembly_recipe(old).values.nose_azimuth_deg)

    def test_unattended_run_reports_an_unmapped_line(self):
        path = write_feature_assembly_recipe(FeatureAssemblyValues(
            base_grim=str(self.body("body.grim", [0.0])), output_grim=str(self.dir / "v.grim"),
            coordinate_units="meters", surface_mesh=str(self.dir / "box.stl"),
            surface_units="meters", line_locations_csv=str(self.dir / "lines.csv")),
            self.dir / "study.assembly.json", name="study", variant="a")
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
            self.dir / "study.assembly.json", name="study", variant="a")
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
                self.assertIn("Invalid GRIM container", found.summary)

    def test_a_command_line_run_names_a_part_that_is_built_again(self):
        self.body("body.grim", [0.0])
        path = write_feature_assembly_recipe(FeatureAssemblyValues(
            base_grim=str(self.dir / "body.grim"), output_grim=str(self.dir / "v.grim"),
            coordinate_units="meters", surface_mesh=str(self.dir / "box.stl"), surface_units="meters",
            line_locations_csv=str(self.dir / "lines.csv"),
            line_datasets={"seam": str(self.dir / "seam.grim")}, excluded_line_ids={"side"}),
            self.dir / "study.assembly.json", name="study", variant="a")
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
    def test_slant_correction_checkbox(self):
        from GRIM_Backend.assembly.panel import _ResponseModelDialog

        QApplication.instance() or QApplication([])
        for stored in (False, True):
            dialog = _ResponseModelDialog("line", "gap", {"slant_correction": stored})
            self.assertIs(dialog.settings()["slant_correction"], stored)
            dialog.slant_correction.setChecked(not stored)
            self.assertIs(dialog.settings()["slant_correction"], not stored)
            dialog.deleteLater()

    def test_nose_azimuth_field(self):
        from GRIM_Backend.assembly.panel import FeatureAssemblyPanel

        app = QApplication.instance() or QApplication([])
        panel = FeatureAssemblyPanel()
        self.addCleanup(app.processEvents)
        self.addCleanup(panel.deleteLater)
        panel._pull_values()
        self.assertIsNone(panel.model.values.nose_azimuth_deg)
        panel.nose_azimuth.setText("90")
        panel._pull_values()
        self.assertEqual(panel.model.values.nose_azimuth_deg, 90.0)
        with tempfile.TemporaryDirectory() as folder:
            panel.recipe_name_edit.setText("study")
            panel.recipe_variant_edit.setText("a")
            path = panel.save_recipe_path(Path(folder) / "study.assembly.json")
            panel.nose_azimuth.setText("0")
            panel.load_recipe_path(path, refresh=False)
        self.assertEqual(panel.nose_azimuth.text(), "90")
        panel.nose_azimuth.setText("north")
        with self.assertRaisesRegex(ValueError, "Nose azimuth"):
            panel._pull_values()


class WingRecipes(BuildFiles):
    """Wings travel in the recipe and run without the GUI."""

    def setUp(self):
        super().setUp()
        (self.dir / "wing.geo").write_text(WING_GEO)
        self.wing = dict(name="Main wing", mirror=True, geometry_units="meters",
                         sections=[dict(geometry="wing.geo", root=[0.22, -0.02, 0], tip=[0.4, -0.05, 0],
                                        normal=[0, 0, 1])])
        self.base = self.body("body.grim", np.arange(0.0, 360.0, 30.0))

    def values(self, **options):
        return FeatureAssemblyValues(**{**dict(
            base_dir=str(self.dir), base_grim="body.grim", output_grim="out.grim",
            coordinate_units="meters", surface_mesh="box.stl", surface_units="meters", shadow=True,
            line_locations_csv="lines.csv", line_datasets={"seam": "seam.grim"},
            wings=normalize_wings([self.wing])), **options})

    def save(self, values, name="study.assembly.json"):
        return write_feature_assembly_recipe(values, self.dir / name, name="study", variant="a")

    def test_recipe_builds_body_features_and_wings_together(self):
        path = self.save(self.values())
        loaded = read_feature_assembly_recipe(path)
        self.assertEqual(loaded.source_warnings, ())
        self.assertEqual(loaded.values.wings[0]["sections"][0]["geometry"], str(self.dir / "wing.geo"))
        built = run_recipe(path, service=workflow)
        plan = self.plan(self.base, "direct.grim", wings=[self.wing], base_dir=str(self.dir))
        workflow.execute_feature_assembly(plan)
        np.testing.assert_array_equal(amplitude(load(built.output_path)),
                                      amplitude(load(plan.output_path)))
        # A recipe that holds its own angle step loads, and the step is picked anyway.
        payload = json.loads(path.read_text())
        self.assertNotIn("section_angle_step_deg", payload["values"]["wings"][0])
        payload["values"]["wings"][0]["section_angle_step_deg"] = 60.0
        path.write_text(json.dumps(payload))
        self.assertEqual(read_feature_assembly_recipe(path).values.wings, loaded.values.wings)
        # A recipe from before wings still loads.
        payload["version"] = 8
        del payload["values"]["wings"]
        path.write_text(json.dumps(payload))
        self.assertEqual(read_feature_assembly_recipe(path).values.wings, [])

    def test_a_run_keeps_the_parts_file_of_another_vehicle(self):
        """x_vehicle.grim and x.grim both have x_parts.grim beside them."""
        for first, second in (("x_vehicle.grim", "x.grim"), ("y.grim", "y_vehicle.grim")):
            parts = self.dir / f"{first[0]}_parts.grim"
            both = self.save(self.values(wings=[], output_grim=first), "both.assembly.json")
            one = self.save(self.values(wings=[], output_grim=second, excluded_line_ids={"side"}), "one.assembly.json")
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

    def test_an_earlier_vehicle_keeps_its_fade_toward_edge_on(self):
        low = self.body("low.grim", np.arange(0.0, 360.0, 30.0), (3.0,))
        path = self.save(self.values(base_grim="low.grim", wings=[]))
        payload = json.loads(path.read_text())
        self.assertEqual(payload["version"], FEATURE_RECIPE_VERSION)
        built = {}
        for version, stated, wanted in ((10, None, 0.0), (9, None, 10.0), (9, 0.0, 0.0)):
            payload["version"] = version
            payload["values"]["line_response_settings"] = (
                {} if stated is None else {"seam": {"grazing_taper_deg": stated}})
            path.write_text(json.dumps(payload))
            settings = read_feature_assembly_recipe(path).values.line_response_settings
            self.assertEqual(settings.get("seam", {}).get("grazing_taper_deg", 0.0), wanted)
            plan = run_recipe(path, service=workflow, acknowledge_warnings=True).plan
            self.assertEqual(
                any("weakened" in text for text in plan.validation_warnings), wanted > 0.0)
            built[version, stated] = amplitude(load(plan.output_path)) - amplitude(load(low))
        np.testing.assert_array_equal(built[9, 0.0], built[10, None])
        self.assertLess(np.abs(built[9, None]).max(), 0.5 * np.abs(built[10, None]).max())

    def test_wings_without_a_body(self):
        values = self.values(base_grim="", surface_mesh="", line_locations_csv="", line_datasets={},
                             study_frequencies_ghz=(1.0, 2.0), study_elevations_deg=(0.0, 20.0))
        with self.assertRaisesRegex(ValueError, "Enter azimuths"):
            FeatureAssemblyFormModel(values).validate()
        values.study_azimuths_deg = (0.0, 30.0, 90.0)
        built = run_recipe(self.save(values), service=workflow)
        # The coarse grid is noted; nothing needs a check.
        self.assertEqual(built.plan.validation_warnings, built.plan.record_notes)
        self.assertRegex(" ".join(built.plan.record_notes), "0.403 m from the origin")
        expand_wing_sections(
            self.wing["sections"], output_grim=str(self.dir / "apart.grim"), coordinate_units="meters",
            geometry_units="meters", mirror=True, section_angle_step_deg=None, base_dir=str(self.dir),
            frequencies_ghz=[1.0, 2.0], azimuths_deg=[0.0, 30.0, 90.0], elevations_deg=[0.0, 20.0])
        np.testing.assert_allclose(amplitude(load(built.output_path)),
                                   amplitude(load(self.dir / "apart.grim")), atol=1e-12)

    def test_what_a_wing_still_needs(self):
        wing = normalize_wings([dict(name="Fin")])[0]
        self.assertIn("add a section to Fin", wing_problem(wing))
        wing["sections"] = [dict(geometry=str(self.dir / "wing.geo"), root=None, tip=None, normal=None)]
        self.assertIn("starts and ends", wing_problem(wing))
        wing["sections"][0].update(root=[0, 0, 0], tip=parse_vector("4, 0 1.5"))
        self.assertIn("faces", wing_problem(wing))
        wing["sections"][0]["normal"] = parse_vector("Up")
        self.assertEqual(wing_problem(wing), "")
        self.assertEqual(format_vector([0.0, 0.0, 1.0], direction=True), "up")
        with self.assertRaisesRegex(ValueError, "three numbers"):
            parse_vector("4, 0")
        with self.assertRaisesRegex(ValueError, "Two wings"):
            normalize_wings([dict(name="Fin"), dict(name="fin")])

    def test_only_a_new_output_name_keeps_the_checked_plan(self):
        values = self.values()
        model = FeatureAssemblyFormModel(values)
        model.discover_dataset_ids(workflow)
        model.prepare_preview(workflow)
        values.output_grim = "renamed.grim"
        self.assertTrue(model.validated_plan_is_current(workflow, verify_sources=True))
        for name, changed in (("surface_mesh", "other.stl"), ("wings", []), ("nose_azimuth_deg", 5.0)):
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
            curves = [(WHOLE, "Whole vehicle", built, decibels(pattern(built))),
                      (("variant", "other"), "other", stored, decibels(pattern(stored)))]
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
            (WHOLE, "Whole vehicle", built, np.zeros(7_200)), (BODY, "Body", stored, np.arange(14_400) % 2 * 10.0)])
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
            fields = [(("point", name), np.full(8, value, complex)) for name, value in strengths.items()]
            power = 4 * np.pi * np.abs(sum(field for _key, field in fields)) ** 2
            page._show(dict(
                axes=(azimuths, np.zeros(1), np.ones(1), np.array(["VV"])), selected=(1.0, 0.0, "VV"),
                curves=[(WHOLE, "Whole vehicle", azimuths, decibels(power))], errors=[],
                shares=dict(azimuths=azimuths, fields=fields, known=None)))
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
        plan = dict(surface_triangles_cad_m=slab((-0.2, -1, -0.1), (0.2, 1, 0.1)), body_profile_rho_z_m=None,
                    point_locations_cad_m={}, line_paths_cad_m={}, point_placement_ids={},
                    wing_surfaces_cad_m={}, preview_stage="input")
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

        names = ["X right (in)", "Y nose (in)", "Z up (in)"]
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
        lower, upper = slab((0.3, -0.3, 0), (1, 0.3, 0.01)), slab((0.3, -0.3, 0.6), (1, 0.3, 0.61))
        across = slab((-1, 0.7, -0.5), (1, 0.8, -0.49))  # passes below the body
        workspace, canvas, pick = self.scene(
            wing_surfaces_cad_m={"Lower": lower, "Upper": upper, "Across": across},
            point_locations_cad_m={"rivet": np.array([[0.6, 0, 0.61], [0.0, 0.3, 0.1]])},
            point_placement_ids={"rivet": ("r1", "r2")},
            line_paths_cad_m={"gap": {"left": np.array([[-0.1, -0.9, 0.1], [-0.1, 0.0, 0.1]]),
                                      "right": np.array([[0.1, -0.9, 0.1], [0.1, 0.0, 0.1]])}})
        for orthographic in (True, False):
            canvas.set_projection_mode(orthographic)
            for elevation, front in ((85, "Upper"), (-85, "Lower")):
                canvas.axes.view_init(elev=elevation, azim=-90)
                self.assertEqual(pick([0.8, 0.1, 0.61 if elevation > 0 else 0.0]), ("wing", front, ""))
                self.assertEqual(pick([0.6, 0, 0.61]), ("point", "rivet", "r1"))
                self.assertEqual(pick([0.0, 0.3, 0.1]), ("point", "rivet", "r2"))
                self.assertEqual(pick([0.1, -0.7, 0.1]), ("line", "gap", "right"))
                self.assertEqual(pick([0.0, -0.8, 0.1]), ("body", "", ""))
                # A wing and the body hide each other.
                self.assertEqual(pick([0.0, 0.75, -0.495]),
                                 ("body", "", "") if elevation > 0 else ("wing", "Across", ""))
                self.assertIsNone(pick([0.9, 0.9, 0.0]))
        # A click may miss a point by a few pixels, and a hidden part is not there.
        canvas.axes.view_init(elev=85, azim=-90)
        reach = 8.0 * canvas.device_pixel_ratio
        self.assertEqual(pick([0.0, 0.3, 0.1], 0.9 * reach)[0], "point")
        self.assertEqual(pick([0.0, 0.3, 0.1], 1.1 * reach)[0], "body")
        workspace.set_group_visible("feature-assembly/wings/Upper", False)
        self.assertEqual(pick([0.8, 0.1, 0.01]), ("wing", "Lower", ""))

    def test_of_two_that_lie_over_each_other_the_front_one_is_picked(self):
        """Whichever comes first in the CSV: a point on the top and one on the bottom, and two lines."""
        for sides in ((-0.1, 0.1), (0.1, -0.1)):
            names = tuple("lower" if z < 0 else "upper" for z in sides)
            _workspace, canvas, pick = self.scene(
                point_locations_cad_m={"rivet": np.array([[0.0, 0.3, z] for z in sides])},
                point_placement_ids={"rivet": names},
                line_paths_cad_m={"gap": {name: np.array([[-0.1, -0.9, z], [-0.1, 0.0, z]])
                                          for name, z in zip(names, sides)}})
            canvas.set_projection_mode(True)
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
        for orthographic in (True, False):
            canvas.set_projection_mode(orthographic)
            x, y, _depth = on_screen(canvas.axes, [spot])[0]
            before = canvas._limits()
            turn(2, (x, y))
            now = canvas._limits()
            np.testing.assert_allclose(np.ptp(now, axis=1), 0.85**2 * np.ptp(before, axis=1), rtol=1e-9)
            if orthographic:  # there, depth does not move a spot on the screen
                # (the event itself carries whole pixels)
                np.testing.assert_allclose(on_screen(canvas.axes, [spot])[0, :2], [x, y], atol=0.5)
            turn(-2, (x, y))
            np.testing.assert_allclose(canvas._limits(), before, atol=1e-9)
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

    def test_parts_hide_each_other_and_a_wing_in_the_skin_is_over_it(self):
        flush, across = slab((0.05, -0.3, 0.09), (0.15, 0.3, 0.1)), slab((-1, 0.7, -0.5), (1, 0.8, -0.49))
        _workspace, canvas, pick = self.scene(wing_surfaces_cad_m={"Flush": flush, "Across": across})
        from GRIM_Backend.assembly.scene_picking import on_screen

        def drawn(point):
            """What the picture shows at a 3-D point: the body is gray, both wings are green."""
            x, y, _depth = on_screen(canvas.axes, [point])[0]
            picture = np.asarray(canvas.buffer_rgba())[::-1]
            red, green, _blue, _alpha = map(int, picture[int(y), int(x)])
            return "wing" if green > 2 * red else "body"

        for elevation, front in ((85, "body"), (-85, "wing")):
            canvas.axes.view_init(elev=elevation, azim=-90)
            canvas.draw()
            self.assertEqual(drawn([0.0, 0.75, -0.495]), front)
            self.assertEqual(drawn([0.8, 0.75, -0.495]), "wing")
        canvas.axes.view_init(elev=85, azim=-90)
        canvas.draw()
        self.assertEqual((drawn([0.1, 0.1, 0.1]), drawn([-0.1, 0.1, 0.1])), ("wing", "body"))
        self.assertEqual(pick([0.1, 0.1, 0.1]), ("wing", "Flush", ""))
        # Without the body, the wing below it shows.
        canvas.set_group_visible("feature-assembly/body", False)
        canvas.draw()
        self.assertEqual(drawn([0.0, 0.75, -0.495]), "wing")

    def test_many_wings_slow_nothing_down(self):
        """They are split no finer than their body needs, and its own drawing is worked out once."""
        body = box((0.4, 2.0, 0.2))
        wings = {f"Wing {number}": slab((0.3, 0.1 * number, 0), (0.6, 0.1 * number + 0.05, 0.01)) for number in range(8)}
        wings["Long"] = slab((-1.5, 0.9, 0), (1.5, 1.0, 0.01))
        skin_view._drawings.clear()
        panel_module._drawn_ahead(SimpleNamespace(surface_triangles_cad_m=body))
        with mock.patch.object(skin_view, "for_the_view", wraps=skin_view.for_the_view) as worked_out:
            for _ in range(3):
                workspace, canvas, _pick = self.scene(surface_triangles_cad_m=body, wing_surfaces_cad_m=wings)
        self.assertEqual(worked_out.call_count, len(wings))
        self.assertLess(max(len(call.args[0]) for call in worked_out.call_args_list), len(body))
        shown = canvas.model.group(feature_preview_group_id("wings", "Wing 1")).geometry
        longest = np.linalg.norm(shown - shown[:, [1, 2, 0]], axis=2).max()
        self.assertTrue(2.0 / 32 < longest <= 2.0 / 16, longest)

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

    def test_a_drag_draws_the_vehicle_faster_and_a_click_does_not(self):
        from matplotlib.backend_bases import MouseEvent
        z = np.linspace(-1, 1, 101)
        profile = np.column_stack((0.3 * np.sqrt(1 - z**2), z))
        _workspace, canvas, _pick = self.scene(
            surface_triangles_cad_m=None, body_profile_rho_z_m=profile,
            wing_surfaces_cad_m={"Wing": slab((0.3, -0.3, 0), (1, 0.3, 0.01))})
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
        # Fewer triangles are chosen in Display. They too leave no holes.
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

    def add_wing(self, name="Wing"):
        """Add a wing and type in its place; return its page."""
        (self.dir / "wing.geo").write_text(WING_GEO)
        self.panel.add_wing([str(self.dir / "wing.geo")], name)
        page = self.panel.wing_page
        page.geometry_units.setCurrentIndex(page.geometry_units.findData("meters"))
        page.table.item(0, 1).setText("0.22, -0.02, 0")
        page.table.item(0, 2).setText("0.4, -0.05, 0")
        self.wait()
        return page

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

    def test_takes_the_body_from_the_po_solver(self):
        panel, solved = self.panel, self.solved("pod")
        self.assertIn("or solve its mesh in the PO Solver tab", self.next_step)
        self.assertIn("solve its mesh in the PO Solver tab", panel.body_response_summary.text())
        # What was chosen for an earlier body does not carry over.
        panel.nose_azimuth.setText("90")
        panel.study_fields["study_frequencies_ghz"].setText("9")
        self.assertTrue(panel.use_solved_body(solved))
        self.wait()
        self.assertEqual((panel.base_picker.path(), panel.surface_picker.path(), panel.surface_units.currentData()),
                         (solved["response"], solved["mesh"], "meters"))
        self.assertTrue(panel.shadow.isChecked())
        self.assertEqual((panel.nose_azimuth.text(), panel.study_fields["study_frequencies_ghz"].text()), ("", ""))
        self.assertEqual(panel.vehicle_parts()[0].label, "Body (estimate)")
        self.assertIn("Solved by physical optics from the mesh pod.stl: bare metal, all bounces. "
                      "An estimate, not a full-wave result.\nFrequency: 3 GHz", panel.body_response_summary.text())
        self.assertIn("Ready to build.", self.next_step)
        # The saved vehicle is marked too, here and in Results.
        panel.build_button.click()
        self.wait()
        self.assertIn("Done", self.next_step)
        self.assertIn("The vehicle is an estimate too", panel.record_notes_label.text())
        self.assertEqual(self.results._paths[0][1], "Body (estimate)")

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
            panel.model.values, self.dir / "bare.assembly.json", name="study", variant="a")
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
            target = self.panel.parts_table.viewport()
            row = [part.key for part in self.panel.vehicle_parts()].index(on)
            place = self.panel.parts_table.visualItemRect(self.panel.parts_table.item(row, 1)).center()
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

    def test_the_tree_leaves_dropped_files_where_they_are(self):
        listing, taken, dropped = tree.AssemblyTree(), [], QMimeData()
        self.addCleanup(listing.deleteLater)
        listing.files_to_load.connect(taken.extend)
        response = self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        dropped.setUrls([QUrl.fromLocalFile(str(response))])
        event = (Qt.DropAction.CopyAction | Qt.DropAction.MoveAction, dropped,
                 Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ShiftModifier)
        for handler, made in ((listing.dragEnterEvent, QDragEnterEvent(QPoint(9, 9), *event)),
                              (listing.dragMoveEvent, QDragMoveEvent(QPoint(9, 9), *event)),
                              (listing.dropEvent, QDropEvent(QPointF(9, 9), *event))):
            handler(made)
            self.assertEqual((made.isAccepted(), made.dropAction()), (True, Qt.DropAction.CopyAction))
        self.assertEqual([Path(path) for path in taken], [Path(response)])

    def test_files_that_can_only_be_moved_are_refused(self):
        response, dropped = self.body("body.grim", np.arange(0.0, 360.0, 30.0)), QMimeData()
        dropped.setUrls([QUrl.fromLocalFile(str(response))])
        listing = tree.AssemblyTree()
        self.addCleanup(listing.deleteLater)
        for handler, event in ((self.workspace.dragEnterEvent, QDragEnterEvent), (listing.dragEnterEvent, QDragEnterEvent),
                               (listing.dragMoveEvent, QDragMoveEvent)):
            for actions, taken in ((Qt.DropAction.MoveAction, False), (Qt.DropAction.CopyAction, True)):
                made = event(QPoint(9, 9), actions, dropped, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
                handler(made)
                self.assertEqual(made.isAccepted(), taken)

    @contextlib.contextmanager
    def answering(self, answer, until):
        """Press this button of a question about a CSV once ``until()``; yields the questions."""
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
        up = [0, 0, 1, 1, 0, 0]
        for number, name in enumerate(("button", "knob")):
            write_points(self.dir / f"{name}s.csv", [[f"{name}1", name, 0.05 + 0.05 * number, 0.1, 0.1, *up]])
            write_point_response(self.dir / f"{name}.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))
        (self.dir / "gaps.csv").write_text((self.dir / "lines.csv").read_text().replace("seam", "gap"))
        shutil.copy(self.dir / "seam.grim", self.dir / "gap.grim")
        self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        first = ("body.grim", "box.stl", "buttons.csv", "lines.csv", "button.grim", "seam.grim")
        after = ("box.stl", "knobs.csv", "gaps.csv", "knob.grim", "gap.grim")
        files = lambda: {name: part[1] for (_kind, name), part in self.parts().items()}
        both = {"": "body.grim", "button": "button.grim", "seam": "seam.grim", "knob": "knob.grim", "gap": "gap.grim"}
        idle = lambda: not (panel.job_is_running() or panel._geometry_preview_timer.isActive())
        for answer, wanted in (("Add", both), ("Use instead", {
                name: both[name] for name in ("", "knob", "gap")})):
            for state, until in (("ended", idle), ("runs", panel.job_is_running)):
                with self.subTest(answer, preview=state):
                    panel.clear_all()
                    self.wait()
                    self.assertTrue(self.drop(*first))
                    # A preview goes on, or has just begun, as each question is answered.
                    begin = lambda: idle() and state == "runs" and panel._schedule_geometry_preview()
                    with self.answering(answer, lambda: begin() or until()) as asked:
                        self.drop(*after)
                    self.assertRegex(" ".join(asked), "points from buttons.csv.*lines from lines.csv")
                    self.assertEqual(len(asked), 2)
                    self.assertEqual(files(), wanted)

    @contextlib.contextmanager
    def gap_dialog(self, *answers):
        """Answer each gap dialog in turn with (field, entry) pairs, or cancel it for None.

        Gives the files that each one started with; after its answer, what it asked to correct.
        """
        seen, answers = [], list(answers)

        def answer(dialog):
            self.addCleanup(dialog.deleteLater)
            dialog.show()
            seen.append(tuple(Path(picker.path()).name for picker in dialog.pickers.values()))
            entries = answers.pop(0) if answers else None
            for name, entry in entries or {}:
                field = getattr(dialog, name)
                field.setChecked(entry) if name in ("mirror", "flip") else field.setCurrentIndex(
                    field.findText(entry)) if name in ("faces", "course") else field.setText(entry)
            if entries is not None:
                dialog.accept()
                if dialog.isVisible():
                    seen.append(dialog.problem.text())
            dialog.hide()

        with mock.patch.object(GapDialog, "exec", answer):
            yield seen

    def line_rows(self):
        """The lines of the vehicle: {id: [(start, end, normal), ...]}."""
        rows = {}
        with open(self.panel.line_csv_picker.path(), newline="") as stream:
            for row in csv.DictReader(stream):
                rows.setdefault(row["line_id"], []).append(tuple(
                    [round(float(row[name]), 6) for name in names.split()]
                    for names in ("x1 y1 z1", "x2 y2 z2", "n1x n1y n1z")))
        return rows

    def test_a_gap_is_added_from_its_two_files(self):
        """The two solves are subtracted, and the line is laid on the skin of the mesh."""
        panel, angles = self.panel, np.arange(0.0, 181.0, 5.0)
        clean = np.exp(0.3j * np.radians(angles))[:, None]
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        added = amplitude(load(self.dir / "seam.grim"))[:, 0, 0]
        for name, extra in (("panel.grim", 0.0), ("panel_with_gap.grim", 1.0)):
            write_line_response(self.dir / name, angles, [3.0], clean + extra * added[:, 1:],
                                clean + extra * added[:, :1])
            self.rewrite(self.dir / name, name, lambda payload: payload.update(     # as GHOST saves a solve
                solver_metadata_json="{}", units=str(payload["units"]).replace("dBsm", "dBke")))
        place = (("start_edit", "0.05, -0.2, 0.1"), ("end_edit", "0.05, 0.3, 0.1004"))
        with self.gap_dialog((), place, (*place, ("name_edit", "Door gap")), None) as said:
            # In any order: the names say which one has the gap.
            self.drop("panel.grim", "panel_with_gap.grim")
            self.drop("panel_with_gap.grim")
            self.drop("panel.grim", "panel_with_gap.grim")
        pair = ("panel_with_gap.grim", "panel.grim")
        self.assertEqual(said, [
            pair, "Enter where the gap starts: x, y and z.", (pair[0], ""),
            "panel_with_gap.grim is a whole solution, not a difference. Choose the response without the gap too.", pair])
        made = "panel_with_gap_minus_panel.grim"
        self.assertEqual(self.parts()["line", "Door_gap"], ("1 line", made, 2, ""))
        self.assertEqual(panel.status_label.text(), f"Added Door gap. The difference is saved as {made}.")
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
        # Its page has the start and end again, and moves only this line.
        with self.gap_dialog((("start_edit", "0.2, -0.2, 0.05"), ("end_edit", "0.2, 0.3, 0.05"))) as said:
            panel.vehicle_feature_controls["line"]["move"].click()
        self.assertEqual(len(said), 1)
        self.wait()
        self.assertEqual(self.line_rows(), {"door_gap": [([0.2, -0.2, 0.05], [0.2, 0.3, 0.05], [1, 0, 0])]})
        self.assertEqual(panel.status_label.text(), "Moved Door gap.")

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
        self.assertEqual(response_traits(self.inlet()), {"3-D", "difference", "vehicle axes"})
        self.drop("inlet_minus_clean.grim", "tube.grim")
        part = "piece", "Inlet minus clean"
        self.assertEqual(self.parts(), {("body", ""): ("1", "tube.grim", None, ""),
                                        part: ("in place", "inlet_minus_clean.grim", 2, "")})
        self.assertEqual((panel._selected_part, self.next_step), (part, "Ready to build."))
        self.assertEqual(panel.status_label.text(), "Added Inlet minus clean. There is nothing to place.")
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
            panel.model.values, self.dir / "whole.assembly.json", name="study", variant="a")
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
        self.assertEqual(panel.model.values.pieces[-1]["response"], str(self.dir / "new" / "inlet_minus_clean.grim"))
        self.assertIn("is the response of Inlet minus clean now, in place of", panel.status_label.text())

    def test_a_door_is_one_part(self):
        """From one subtracted gap and two corners: the same as its four edges one by one."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        door = ("course", "Around a door or panel")
        corners = ("start_edit", "-0.05, -0.2, 0.1"), ("end_edit", "0.1, 0.25, 0.1004")
        with self.gap_dialog((door, corners[0]), (door, *corners)) as said:
            self.drop("seam.grim")
            self.drop("seam.grim")
        self.assertEqual(said, [("seam.grim", ""), "Enter the opposite corner: x, y and z.", ("seam.grim", "")])
        self.assertEqual(self.parts()["line", "Door"], ("4 edges", "seam.grim", 2, ""))
        self.assertEqual(panel.status_label.text(), "Added Door.")
        rows, up = self.line_rows(), [0, 0, 1]
        at = [[-0.05, -0.2, 0.1], [-0.05, 0.25, 0.1], [0.1, 0.25, 0.1], [0.1, -0.2, 0.1]]
        edges = [[(at[number], at[(number + 1) % 4], up)] for number in range(4)]
        self.assertEqual(list(rows.values()), edges)
        panel.build_button.click()
        self.wait()
        built = amplitude(load(panel.model.values.output_grim))
        write_lines(self.dir / "lines.csv", [
            [f"edge{number}", "seam", 1, *start, *end, *up, *up] for number, ((start, end, _up),) in enumerate(edges)])
        plan = self.plan(self.dir / "body.grim", "by_hand.grim")
        workflow.execute_feature_assembly(plan)
        np.testing.assert_allclose(built, amplitude(load(plan.output_path)), atol=1e-6)
        # Move asks for the two corners again. The other side and Use are those of the whole door.
        controls = panel.vehicle_feature_controls["line"]
        panel.show_part("line", "Door")
        self.assertTrue(controls["move"].isVisibleTo(panel))
        with self.gap_dialog((("end_edit", "0.1, 0.1, 0.1"),)):
            controls["move"].click()
        self.wait()
        self.assertEqual(panel.status_label.text(), "Moved Door.")
        self.assertEqual([row[0][:2] for row in self.line_rows().values()][1], ([-0.05, 0.1, 0.1], [0.1, 0.1, 0.1]))
        controls["mirror"].setChecked(True)
        self.wait()
        self.assertEqual(self.parts()["line", "Door"][0], "8 edges")
        self.assertTrue(controls["move"].isVisibleTo(panel))
        self.set_checked("Door", Qt.Unchecked)
        self.assertEqual((self.parts()["line", "Door"][2], len(self.parts())), (0, 2))
        # An edge taken out leaves lines that are no door.
        self.set_checked("Door", Qt.Checked)
        path = Path(panel.line_csv_picker.path())
        path.write_text("".join(path.read_text().splitlines(keepends=True)[:-1]))
        panel.refresh_dataset_ids()
        self.wait()
        panel.show_part("line", "Door")
        self.assertRegex(self.parts()["line", "Door"][0], "lines")
        self.assertFalse(controls["move"].isVisibleTo(panel))

    def marked(self):
        """{direction of the line's end: right side of its drawing}, as marked in the 3-D view."""
        from GRIM_Backend.assembly.workspace import _LineDirections
        self.canvas.draw()
        found = [artist for artist in self.canvas._mark_artists if isinstance(artist, _LineDirections)]
        if not found:
            return None
        (artist,), places = found, found[0]._all[1]
        self.assertEqual(len(artist.get_paths()), 2 * len(places["lengths"]))
        name = lambda vector: direction_words(vector)
        np.testing.assert_allclose(places["right"][:, 0], places["right"][:, 1], atol=1e-12)
        return {(name(along), tuple(np.round(end, 6))): name(right) for end, along, right in zip(
            places["places"][:, 0], places["along"][:, 0], places["right"][:, 1])}

    def test_a_line_part_shows_where_its_lines_run(self):
        """The list in the dialog and on the page, the marks in the 3-D view, and the flipped drawing."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        rows = lambda shown: [[shown.table.item(row, column).text() for column in range(4)]
                              for row in range(shown.table.rowCount())] if shown.isVisibleTo(shown.window()) else []
        listed = [["Left edge", "-0.05, -0.2, 0.1", "-0.05, 0.25, 0.1", "the door"],
                  ["Front edge", "-0.05, 0.25, 0.1", "0.1, 0.25, 0.1", "the door"],
                  ["Right edge", "0.1, 0.25, 0.1", "0.1, -0.2, 0.1", "the door"],
                  ["Rear edge", "0.1, -0.2, 0.1", "-0.05, -0.2, 0.1", "the door"]]
        flipped = [[*row[:3], "the skin around it"] for row in listed]

        def answer(dialog):
            self.addCleanup(dialog.deleteLater)
            dialog.show()
            dialog.course.setCurrentIndex(dialog.course.findData("door"))
            seen = [rows(dialog.lines)]
            for field, text in ((dialog.start_edit, "-0.05, -0.2, 0.1"), (dialog.end_edit, "0.1, 0.25, 0.1004"),
                                (dialog.end_edit, "0.1, 0.25, 3")):
                field.setText(text)
                end = time.time() + 5
                while dialog._listing.isActive() and time.time() < end:
                    self.app.processEvents()
                seen.append(rows(dialog.lines))
            self.assertEqual(seen, [[], [], listed, []])           # nothing off the skin, and no message yet
            self.assertFalse(dialog.problem.isVisible())
            dialog.end_edit.setText("0.1, 0.25, 0.1004")
            dialog.flip.setChecked(True)
            self.assertEqual(rows(dialog.lines), flipped)
            self.assertEqual([dialog.lines.table.horizontalHeaderItem(column).text() for column in range(4)],
                             ["Edge", "Start (m)", "End (m)", "Right side of drawing"])
            self.assertEqual(dialog.lines.title.text(), "Edges GRIM draws from your corners")
            dialog.accept()

        with mock.patch.object(GapDialog, "exec", answer):
            self.drop("seam.grim")
        controls = panel.vehicle_feature_controls["line"]
        self.assertTrue(controls["flip"].isChecked())
        self.assertEqual(rows(controls["lines"]), flipped)
        self.assertEqual(controls["lines"].title.text(), "Edges GRIM draws from your corners")
        ends = (-0.05, 0.25, 0.1), (0.1, 0.25, 0.1), (0.1, -0.2, 0.1), (-0.05, -0.2, 0.1)
        ways, sides = (each.split(", ") for each in (
            "toward the nose, right, toward the tail, left", "right, toward the tail, left, toward the nose"))
        wanted = lambda table: {(way, end): sides[index if row[3] == "the door" else index - 2]
                                for index, (way, end, row) in enumerate(zip(ways, ends, table))}
        self.assertEqual(self.marked(), wanted(flipped))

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
        self.assertEqual((rows(controls["lines"]), self.marked()), (listed, wanted(listed)))
        plain = build("plain.grim")
        np.testing.assert_allclose(turned, plain, atol=1e-6)
        self.pick(controls["response"], self.dir / "seam.grim")
        self.assertGreater(np.abs(build("other.grim") - plain).max(), 1e-4)

        # The setting stays through the response model, Move and a saved vehicle.
        controls["flip"].click()
        self.wait()
        with mock.patch.object(panel_module._ResponseModelDialog, "exec", lambda dialog: QDialog.Accepted):
            panel._edit_part_response_model("line")
        moved = []

        def move(dialog):
            self.addCleanup(dialog.deleteLater)
            dialog.start_edit.setText("0.02, -0.2, 0.1")
            self.assertFalse(dialog.form.isRowVisible(dialog.flip))
            dialog._list_lines()
            moved.extend(rows(dialog.lines))
            dialog.accept()

        with mock.patch.object(GapDialog, "exec", move):
            controls["move"].click()
        controls["mirror"].click()
        self.wait()
        self.assertEqual((rows(controls["lines"]), [row[3] for row in moved]), (moved, [row[3] for row in flipped]))
        self.assertEqual(moved[1][1], "0.02, 0.25, 0.1")
        path = write_feature_assembly_recipe(
            panel.model.values, self.dir / "door.assembly.json", name="study", variant="a")
        settings = read_feature_assembly_recipe(path).values.line_response_settings["Door"]
        self.assertTrue(settings["flip_drawing"] and settings["mirror"])
        # The left door is the mirror image of the right one, marks included.
        marks = self.marked()
        self.assertEqual(len(marks), 8)
        across = {"left": "right", "right": "left"}
        for (way, end), side in list(marks.items()):
            image = across.get(way, way), (round(0.0 - end[0], 6), *end[1:])
            self.assertEqual(marks[image], across.get(side, side))
        # An edge that is left out is not listed. "Choose which..." calls the edges the same.
        self.assertEqual([item.text(0).rsplit(" (", 1)[0] for key, item in
                          panel.spatial_feature_tree._instance_items.items() if key[0] == "line"],
                         [f"door_edge_{number}, {row[0].lower()}" for number, row in enumerate(moved, 1)])
        panel.model.set_feature_instance_enabled("line", next(iter(self.line_rows())), False)
        panel._refresh_vehicle_ui()
        self.assertEqual(rows(controls["lines"]), moved[1:])
        self.assertFalse(controls["lines"].table.isColumnHidden(0))
        panel.show_part("body")
        self.assertIsNone(self.marked())

    def test_the_list_of_lines_names_directions(self):
        for vector, words in (((1, 0, 0), "right"), ((0.87, 0, -0.5), "right and down"), ((-0.26, 0, 0.97), "up"),
                              ((0, -1, 0), "toward the tail"),
                              ((-0.5, 0.71, 0.5), "toward the nose, left and up")):
            self.assertEqual(direction_words(vector), words)
        # Along the nose direction with the skin facing up, the right side is the vehicle's right.
        path, up = [[0, 0, 0], [0, 1, 0], [0, 3, 0]], [[0, 0, 1]] * 3
        np.testing.assert_allclose(right_of_drawing(path, up), [1, 0, 0])
        np.testing.assert_allclose(right_of_drawing(path[::-1], up), [-1, 0, 0])
        np.testing.assert_allclose(right_of_drawing(path, up, flipped=True), [-1, 0, 0])
        from GRIM_Backend.assembly.line_table import LineList
        shown = LineList()
        table = shown.table
        self.addCleanup(shown.deleteLater)
        shown.set_lines([(f"line_{number}", path, up) for number in range(1235)], "inches", "", left_out={"line_0"})
        self.assertEqual((table.rowCount(), table.item(200, 0).text()), (201, "1,034 more"))
        self.assertEqual([table.item(0, column).text() for column in range(4)], ["line 1", "0, 0, 0", "0, 3, 0", "right"])
        self.assertLess(table.height(), 400)
        shown.set_lines([("far", [[1234.5678, -0.00001, 0], [100, 0.26, 7]], up[:2])], "millimeters", "")
        self.assertEqual([table.item(0, column).text() for column in (1, 2)], ["1234.6, 0, 0", "100, 0.3, 7"])
        self.assertTrue(table.isColumnHidden(0))
        for door in (False, True):
            shown.set_lines([], "", "", door=door)
            self.assertTrue(shown.isHidden())

    def test_the_edges_of_a_door_are_named_by_their_place(self):
        """On every side of a round body and on a flat nose; the drawing's right side is the door."""
        radius = 0.1
        around = lambda angle: np.array([np.sin(np.radians(angle)), 0.0, np.cos(np.radians(angle))])
        profile = np.array([[radius, -1.0], [radius, 1.0]])
        for middle, along in ((0, "Right Left"), (90, "Upper Lower"), (180, "Right Left"), (270, "Upper Lower"),
                              (65, "Upper Lower"), (20, "Right Left")):
            corners = [radius * around(middle - 25) + [0, 0.1, 0], radius * around(middle + 25) + [0, 0.4, 0]]
            for first, second in (corners, corners[::-1]):
                with self.subTest(middle=middle, first=first):
                    edges, _moved = lay_door(first, second, profile=profile)
                    names = edge_names([points for points, _facing in edges])
                    self.assertEqual(set(names), {f"{word} edge" for word in f"Front Rear {along}".split()})
                    center = np.mean([points[0] for points, _facing in edges], axis=0)
                    way = dict(zip(("Right", "Left", "Front", "Rear", "Upper", "Lower"),
                                   np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]])))
                    for name, (points, _facing) in zip(names, edges):
                        self.assertGreater((0.5 * (points[0] + points[-1]) - center) @ way[name.split()[0]], 0.01)
                    self.assertEqual(set(right_side_words(edges, door=True)), {"the door"})
                    self.assertEqual(set(right_side_words(edges, door=True, flipped=True)), {"the skin around it"})
                    # A door of a CSV can run the other way around.
                    back = [(points[::-1], facing[::-1]) for points, facing in reversed(edges)]
                    self.assertEqual(set(right_side_words(back, door=True)), {"the skin around it"})
        flat = [[0.05, 0, 0.02], [0.05, 0, -0.02], [-0.05, 0, -0.02], [-0.05, 0, 0.02]]
        names = edge_names([(flat[index - 1], flat[index]) for index in range(4)])
        self.assertEqual(names, ["Upper edge", "Right edge", "Lower edge", "Left edge"])

    def test_the_gap_dialog_asks_for_what_its_files_leave_open(self):
        self.round_bodies()
        self.inlet("joint.grim")
        self.rewrite(self.dir / "seam.grim", "whole.grim", lambda payload: payload.update(
            solver_metadata_json="{}", units=str(payload["units"]).replace("dBsm", "dBke")))
        dialog = GapDialog(type(self.panel.base_picker), lambda entries: None, units="inches", has_skin=True)
        self.addCleanup(dialog.deleteLater)
        files = dialog.pickers["with_gap"], dialog.pickers["without_gap"]
        shows = lambda field: dialog.form.isRowVisible(field)
        label = lambda field: dialog.form.labelForField(field).text()
        for name, course, second in (("seam.grim", "line", False), ("whole.grim", "line", True),
                                     ("notched.grim", "around", True), ("joint.grim", "around", False)):
            with self.subTest(name):
                self.pick(files[0], self.dir / name)
                self.assertEqual((dialog.course.currentData(), shows(files[1])), (course, second))
                self.assertEqual(label(files[0]), "With the gap:" if second else "Response:")
                self.assertEqual(shows(dialog.start_edit), course != "around")
        self.pick(files[0], self.dir / "seam.grim")
        dialog.course.setCurrentIndex(dialog.course.findData("door"))
        self.assertEqual((dialog.name_edit.text(), label(dialog.start_edit), label(dialog.end_edit)),
                         ("Door", "One corner:", "Opposite corner:"))
        dialog.name_edit.setText("Hatch")
        dialog.course.setCurrentIndex(dialog.course.findData("line"))
        self.assertEqual((dialog.name_edit.text(), label(dialog.start_edit)), ("Hatch", "Starts at:"))
        # A round body less another holds the gap already, so it is added as it is.
        self.pick(self.panel.base_picker, self.dir / "tube.grim")
        with self.gap_dialog((("course", "All the way around the body"), ("name_edit", "Joint"))) as said:
            self.panel._add_gap([str(self.dir / "joint.grim")])
        self.wait()
        self.assertEqual(said, [("joint.grim", "")])
        self.assertEqual(self.parts()["piece", "Joint"], ("in place", "joint.grim", 2, ""))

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
        with self.gap_dialog((("name_edit", "Joint"),)) as said:
            self.drop("tube.grim", "notched.grim")
        self.assertEqual(said, [("notched.grim", "tube.grim")])         # the outlines say which one has it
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
            panel.model.values, self.dir / "ringed.assembly.json", name="study", variant="a")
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

    def test_a_line_is_laid_on_the_skin(self):
        """From its ends alone, on a mesh or on the outline of a round body."""
        tube = np.array(RingGaps.TUBE)
        inch = 0.0254
        for skin in (dict(surface=TriangleSurface(revolved(tube) @ CAD2AXIS)), dict(profile=tube)):
            with self.subTest(*skin):
                lay = lambda start, end, **options: lay_on_skin(start, end, **{**skin, **dict(
                    faces=None, closeness=1e-4), **options})
                points, normals, moved = lay((0, -0.3, 0.1), (0, 0.2, 0.101))
                self.assertEqual(len(points), 2)
                np.testing.assert_allclose(points, [[0, -0.3, 0.1], [0, 0.2, 0.1]], atol=2e-4)
                np.testing.assert_allclose(normals, 2 * [[0, 0, 1]], atol=0.05)
                self.assertAlmostEqual(float(max(moved)), 0.001, delta=2e-4)
                # A quarter of the way around: every part of it lies on the skin.
                points, normals, _moved = lay((0.1, 0, 0), (0, 0, 0.1))
                self.assertGreater(len(points), 8)
                np.testing.assert_allclose(np.hypot(points[:, 0], points[:, 2]), 0.1, atol=3e-4)
                np.testing.assert_allclose(normals, points / 0.1, atol=0.05)
                for start, end, said in (((0, 0, 0.1), (0, 0, -0.1), "opposite sides"),
                                         ((0, 0, 0.1), (0, 0, 0.1), "same place"),
                                         ((0, 0, 0.3), (0, 0.1, 0.3), "skin")):
                    with self.assertRaisesRegex(ValueError, said):
                        lay(start, end)
        with self.assertRaisesRegex(ValueError, "which way the gap faces"):
            lay_on_skin((0, 0, 0), (0, inch, 0), surface=None, profile=None, faces=None, closeness=1e-4)
        points, normals, _moved = lay_on_skin(
            (0, 0, 0), (0, inch, 0), surface=None, profile=None, faces=(0, 0, 1), closeness=1e-4)
        np.testing.assert_allclose(normals, 2 * [[0, 0, 1]])

    def test_the_edges_of_a_door_lie_on_the_skin(self):
        tube = np.array(RingGaps.TUBE)
        for skin in (dict(surface=TriangleSurface(revolved(tube) @ CAD2AXIS)), dict(profile=tube)):
            for corner, opposite in (((0.05, -0.2, 0.0866), (0.0866, 0.1, 0.05)),
                                     ((0.0866, 0.1, 0.05), (0.05, -0.2, 0.0866)),
                                     ((0.05, 0.1, 0.0866), (0.0866, -0.2, 0.05)),
                                     ((-0.05, -0.2, -0.0866), (-0.0866, 0.1, -0.05))):
                with self.subTest(*skin, corner=corner):
                    edges, moved = lay_door(corner, opposite, **skin, closeness=1e-4)
                    self.assertLess(max(moved), 3e-4)
                    middle = np.mean([points[0] for points, _facing in edges], axis=0)
                    for (points, facing), (after, _next) in zip(edges, edges[1:] + edges[:1]):
                        np.testing.assert_array_equal(points[-1], after[0])
                        np.testing.assert_allclose(np.hypot(points[:, 0], points[:, 2]), 0.1, atol=3e-4)
                        # Along the body, or across it at one station. The door is right of the drawing.
                        self.assertLess(min(np.ptp(points[:, 1]), np.ptp(points[:, 0])), 1e-3)
                        right = np.cross(points[-1] - points[0], facing[len(facing) // 2])
                        self.assertGreater(right @ (middle - (points[0] + points[-1]) / 2.0), 0.0)
        skin = dict(profile=tube, closeness=1e-4)
        for corner, opposite, said in (((0, 0, 0.1), (0, 0.2, 0.1), "corner"),
                                       ((0.05, -0.2, 0.0866), (-0.05, 0.2, -0.0866), "opposite sides"),
                                       ((0.05, -0.2, 0.0866), (0.0866, 5, 0.05), "skin")):
            with self.subTest(said), self.assertRaisesRegex(ValueError, said):
                lay_door(corner, opposite, **skin)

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
        (self.dir / "box.stl.assembly.json").write_text("{}")       # the binding of a mesh, not a vehicle
        everything = {("body", ""): "body.grim", ("point", "button"): "button.grim"}
        for names, wanted, said in (
                # The CSV of the line was forgotten: the others are used, and a new gap is offered.
                (("seam.grim", "body.grim", "buttons.csv", "button.grim"), everything, "body.grim is the body"),
                # Without its CSV nobody knows that this is the response of a point.
                (("bad.csv", "button.grim"), {("body", ""): "Choose file\u2026", ("point", ""): "bad.csv"},
                 "(?s)must be numeric.*So it is not clear what button.grim is for"),
                (("ansi.csv", "button.grim"), {("body", ""): "Choose file\u2026"},
                 "save it as .CSV UTF-8.*So it is not clear what button.grim is for"),
                (("box.stl", "other.stl", "body.grim"), {("body", ""): "body.grim"},
                 "Which one is the body's surface mesh: box.stl, other.stl"),
                # Both problems are told at once.
                (("seam.grim", "flat.grim", "thin.grim", "body.grim", "second.grim"), {("body", ""): "Choose file\u2026"},
                 "seam.grim, flat.grim, thin.grim are 2-D responses. Drop the two of one gap together.*"
                 "Which one is the body: body.grim, second.grim"),
                (("box.stl", "box.stl.assembly.json", "body.grim"), {("body", ""): "body.grim"},
                 "body.grim is the body of this vehicle now")):
            with self.subTest(names), self.gap_dialog(None) as dialogs:
                panel.clear_all()
                self.wait()
                self.drop(*names)
                self.assertEqual(dialogs, [("seam.grim", "")] if names[0] == "seam.grim" and len(names) == 4 else [])
                self.assertEqual({key: part[1] for key, part in self.parts().items()}, wanted)
                self.assertRegex(panel.status_label.text(), said)
        self.assertEqual(Path(panel.surface_picker.path()).name, "box.stl")

    def test_dropped_files_become_the_parts_of_the_vehicle(self):
        panel, solved = self.panel, self.solved("pod")
        self.workspace.resize(1200, 800)
        self.workspace.show()
        write_points(self.dir / "buttons.csv", [
            [f"button{y}", "button", 0.2, y, 0.0, 1, 0, 0, 0, 0, 1] for y in (0.1, 0.2)])
        (self.dir / "table.csv").write_text("a,b\n1,2\n")
        for name in ("button.grim", "bolt.grim"):
            write_point_response(self.dir / name, handed_point_response(5.0, 5.0, 0.01, 3.0))
        files = lambda: {key: part[1] for key, part in self.parts().items()}
        # All at once, in any order. Responses go to the parts of their names, the other one to the body.
        everything = ("seam.grim", "pod_po.grim", "button.grim", "lines.csv", "buttons.csv")
        self.assertTrue(self.drop(*everything))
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
        with self.gap_dialog(None) as dialogs:
            self.drop("flat.grim")
        self.assertEqual(dialogs, [("flat.grim", "")])
        self.drop("flat.grim", on=("point", "button"))
        self.assertIn("flat.grim is a 2-D response, for a gap or another line. Use + Add part \u2192 Gap or seam",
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
        self.drop("lines.csv")                  # the same file again needs no question
        # Nor does it where its path is written in another way, as "C:\\" and "C:/" are.
        panel.point_csv_picker.set_path(os.path.join(str(self.dir), "..", self.dir.name, "buttons.csv"))
        self.drop("buttons.csv")
        (self.dir / "wing.geo").write_text(WING_GEO)
        self.drop("wing.geo")
        self.assertIn(("wing", "Wing"), files())
        kept = files()
        self.drop("table.csv")
        self.assertIn("table.csv holds neither points nor lines", panel.status_label.text())
        # Files of no use here go on to the window, and nothing changes while a vehicle is being built.
        self.assertFalse(self.drop("notes.txt"))
        with mock.patch.object(panel, "_active_kind", "build"), mock.patch.object(panel, "_thread", object()):
            panel.use_files([str(self.dir / "box.stl")])
        self.assertIn("Wait for the current operation", panel.status_label.text())
        self.assertEqual(files(), kept)
        # A vehicle file is opened, and used alone. Until a body is chosen, a 3-D response is the body.
        saved = write_feature_assembly_recipe(
            panel.model.values, self.dir / "whole.assembly.json", name="study", variant="a")
        with mock.patch.object(panel, "_confirm_dirty_recipe", return_value=True):
            panel.clear_all()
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

    def test_a_wing_in_the_solved_mesh_stops_the_build(self):
        panel = self.panel
        wing = box((0.18, 0.12, 0.016)) + [0.31, -0.035, 0.0]
        self.assertTrue(panel.use_solved_body(self.solved(
            "winged", np.concatenate([box(), wing]), frequencies_ghz=(1.0, 3.0))))
        self.wait()
        self.assertIn("Check: The body is only 3.3 wavelengths long at 1 GHz.", panel.body_response_summary.text())
        self.units(panel.coordinate_units)
        self.add_wing("Main")
        panel.build_button.click()
        self.wait()
        self.assertRegex(panel.status_label.text(), "'Main' is already in the mesh .* count twice. Uncheck Use")
        self.assertFalse(Path(panel.output_picker.path()).exists())
        self.set_checked("Main", Qt.Unchecked)
        panel.build_button.click()
        self.wait()
        self.assertTrue(Path(panel.output_picker.path()).exists())

    def test_a_line_csv_chosen_again_keeps_its_settings(self):
        """A vehicle from before version 10 states its fade nowhere else."""
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        saved = {}
        for name, version in (("older", 9), ("newer", 10)):
            path = write_feature_assembly_recipe(
                panel.model.values, self.dir / f"{name}.assembly.json", name="study", variant="a")
            payload = json.loads(path.read_text())
            payload["version"], payload["values"]["line_response_settings"] = version, {}
            path.write_text(json.dumps(payload))
            saved[name] = path
        fade = lambda: panel.model.values.line_response_settings.get("seam", {}).get("grazing_taper_deg", 0.0)
        panel.load_recipe_path(saved["older"])
        self.wait()
        self.assertEqual(fade(), 10.0)
        (self.dir / "moved").mkdir()
        (self.dir / "moved" / "lines.csv").write_bytes((self.dir / "lines.csv").read_bytes())
        self.pick(panel.line_csv_picker, self.dir / "moved" / "lines.csv")
        self.assertEqual(fade(), 10.0)
        self.assertEqual(panel.line_mapping.response_settings()["seam"]["grazing_taper_deg"], 10.0)
        panel.load_recipe_path(saved["newer"])
        self.wait()
        self.assertEqual(fade(), 0.0)

    def test_guides_from_an_empty_tab_to_a_saved_vehicle(self):
        panel = self.panel
        self.assertIn("choose the body's response file", self.next_step)
        self.assertIn("Choose a body", self.canvas.feedback_text)
        self.pick(panel.base_picker, self.body("body.grim", np.arange(0.0, 360.0, 30.0)))
        self.assertIn("saves the body alone", self.next_step)
        self.assertIn("surface mesh", self.canvas.feedback_text)
        # The seam response sits beside the CSV under the CSV's own name for it.
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        self.assertEqual(panel.line_mapping.mapping(), {"seam": str(self.dir / "seam.grim")})
        self.assertIn("seam.grim", panel.status_label.text())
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
        self.assertIn("azimuth 0 is taken as the nose", listed)
        self.assertIn("lower frequency", listed)
        self.assertNotIn("No library record", listed)
        self.assertIn("No library record was found for seam", panel.record_notes_label.text())
        self.assertFalse(panel.record_notes_section.isHidden())
        self.assertFalse(panel.record_notes_section.header.isChecked())
        # Stating the nose settles that one. Without the seam nothing is left.
        panel.nose_azimuth.setText("0")
        panel.nose_azimuth.editingFinished.emit()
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

    def test_names_fill_in_only_blank_responses_with_one_match(self):
        panel = self.panel
        write_lines(self.dir / "two.csv", [
            ["a", "gap", 1, 0.05, -0.2, 0.1, 0.05, 0.3, 0.1, 0, 0, 1, 0, 0, 1],
            ["b", "seam", 1, -0.2, 0.1, -0.05, -0.2, 0.3, 0.05, -1, 0, 0, -1, 0, 0]])
        other = self.dir / "elsewhere"
        other.mkdir()
        shutil.copy(self.dir / "seam.grim", other / "seam.grim")
        panel.set_loaded_dataset_catalog([{"dataset_id": "1", "name": "seam", "path": str(other / "seam.grim")}])
        self.pick(panel.line_csv_picker, self.dir / "two.csv")
        self.assertEqual(panel.line_mapping.missing_ids(), ("gap", "seam"))
        # A later read never fills a choice the user has left blank.
        shutil.copy(self.dir / "seam.grim", self.dir / "gap.grim")
        panel.refresh_dataset_ids()
        self.wait()
        self.assertEqual(panel.line_mapping.missing_ids(), ("gap", "seam"))
        panel.line_mapping.set_path("seam", str(other / "seam.grim"))
        panel.refresh_dataset_ids()
        self.wait()
        self.assertEqual(panel.line_mapping.mapping(), {"gap": "", "seam": str(other / "seam.grim")})
        # With one file of that name left, choosing a CSV fills it in.
        panel.set_loaded_dataset_catalog([])
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        self.assertEqual(panel.line_mapping.mapping(), {"seam": str(self.dir / "seam.grim")})

    def test_one_button_offers_loaded_datasets_and_files(self):
        panel = self.panel
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        panel.show_part("line", "seam")
        page = panel.vehicle_feature_controls["line"]["response"]
        chosen = lambda: panel.line_mapping.mapping()["seam"]
        listed = lambda button: [action.text() for action in button.menu().actions() if action.text()]
        fields = (
            (lambda: panel.base_picker.button, panel.base_picker.path),
            (lambda: page.button, chosen),
            (lambda: panel.line_mapping._choose_buttons["seam"], chosen))       # made anew with every read
        for picker in (panel.base_picker, page):
            self.assertEqual(picker.findChildren(QPushButton), [picker.button])
        for number, (button, value) in enumerate(fields):
            button = button()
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

    def test_a_wing_is_one_part_of_the_vehicle(self):
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        (self.dir / "wing.geo").write_text(WING_GEO)
        panel.add_wing([str(self.dir / "wing.geo")], "Main wing")
        self.wait()
        self.assertIn("starts and ends", self.next_step)
        self.assertIn("starts and ends", self.parts()["wing", "Main wing"][3])
        page = self.add_wing("Main wing")  # a second one gets its own name
        self.assertEqual(panel._selected_part, ("wing", "Main wing 2"))
        panel.show_part("wing", "Main wing")
        panel._remove_selected_part()
        self.wait()
        self.assertEqual(self.next_step, "Ready to build.")
        page.mirror.setChecked(True)
        self.wait()
        self.assertEqual(self.parts()["wing", "Main wing 2"], ("2", "wing.geo", 2, ""))
        self.assertIn("right side faces aft", page.orientation_label.text())
        self.assertIn("more than 60\u00b0 are taken as at 60\u00b0", page.oblique.toolTip())
        # The 3-D view shows it in the color of its row.
        group = feature_preview_group_id("wings", "Main wing 2")
        self.assertIn(group, self.workspace.scene_model.group_ids)
        self.assertEqual(self.workspace._part_color("wing", "Main wing 2"),
                         panel.part_color("wing", "Main wing 2"))
        # Building adds it to the body exactly as a direct build does.
        panel.build_button.click()
        self.wait()
        self.assertIn("Saved body_vehicle.grim", self.next_step)
        plan = self.plan(str(self.dir / "body.grim"), "direct.grim",
                         wings=panel.model.values.wings, line_locations_csv=None, line_datasets={})
        workflow.execute_feature_assembly(plan)
        np.testing.assert_array_equal(amplitude(load(self.dir / "body_vehicle.grim")),
                                      amplitude(load(plan.output_path)))
        # Left out, it is neither drawn nor built.
        self.set_checked("Main wing 2", Qt.Unchecked)
        self.assertEqual(panel.model.active_wings(), [])
        self.assertNotIn(group, self.workspace.scene_model.group_ids)
        self.assertIn("saves the body alone", self.next_step)

    def test_wing_page_keeps_what_is_typed(self):
        page = self.add_wing("Fin")
        wing = lambda: self.panel.model.values.wings[0]
        self.assertEqual(wing()["sections"][0]["root"], [0.22, -0.02, 0.0])
        page.table.item(0, 1).setText("0.22, oops")
        self.assertIsNone(wing()["sections"][0]["root"])
        self.assertEqual(page.table.item(0, 1).text(), "0.22, oops")
        self.assertIn("three numbers", page.table.item(0, 1).toolTip())
        self.assertIn("three numbers", self.panel.status_label.text())
        page.table.item(0, 1).setText("0.22 0 0")
        self.assertEqual(wing()["sections"][0]["root"], [0.22, 0.0, 0.0])
        page.table.cellWidget(0, 3).setCurrentText("0, 1, 1")
        page.table.cellWidget(0, 3).lineEdit().editingFinished.emit()
        self.assertEqual(wing()["sections"][0]["normal"], [0.0, 1.0, 1.0])
        page.add_corner_button.click()
        self.wait()
        self.assertIn("corner estimate 1 of Fin", self.parts()["wing", "Fin"][3])
        page.corner_table.selectRow(0)
        page.remove_corner_button.click()
        page.name_edit.setText("Rudder")
        page.name_edit.editingFinished.emit()
        self.assertEqual(self.panel._selected_part, ("wing", "Rudder"))
        self.panel.add_wing([str(self.dir / "wing.geo")], "Fin")
        page.name_edit.setText("rudder")  # taken
        page.name_edit.editingFinished.emit()
        self.assertEqual([wing["name"] for wing in self.panel.model.values.wings], ["Rudder", "Fin"])
        self.assertEqual(page.name_edit.text(), "Fin")
        self.assertIn("already named", self.panel.status_label.text())
        self.assertTrue(self.panel.clear_all())
        self.assertEqual(list(self.parts()), [("body", "")])

    def test_a_low_window_scrolls_the_parts_and_covers_nothing(self):
        panel = self.panel
        self.body_and_mesh()
        for name in ("Main wing", "Fin", "Tail"):
            self.add_wing(name)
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
        panel.wing_page.table.item(0, 1).setText("")
        panel.parts_area.verticalScrollBar().setValue(0)
        panel._go_to_requirement("Wing: Tail")
        self.wait()
        table = panel.wing_page.table
        cell = table.viewport().mapTo(area, table.visualItemRect(table.item(0, 1)).center())
        self.assertTrue(area.rect().contains(cell), cell)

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
        for name in ("", "Left outer wing of the second configuration, with a rather long name " * 2):
            if name:
                self.add_wing(name)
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
        for label, field in (("Frequencies and angles", panel.study_fields["study_frequencies_ghz"]),
                             ("Advanced settings valid", panel.shadow_bias),
                             ("Reviewed solve ↔ mesh binding", panel.check_surface_binding_button),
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

    def test_show_me_finds_the_empty_cell_of_a_long_wing(self):
        panel = self.panel
        self.workspace.show()
        self.workspace.resize(1100, 1)
        self.body_and_mesh()
        (self.dir / "wing.geo").write_text(WING_GEO)
        panel.add_wing([str(self.dir / "wing.geo")] * 9)
        table = panel.wing_page.table
        for row in range(9):
            table.item(row, 1).setText("0.22, -0.02, 0")
            table.item(row, 2).setText("0.4, -0.05, 0")
        for row in (0, 8):
            table.item(row, 1).setText("")
            panel.show_part("body")
            for area in (panel.parts_area, *panel._part_scrolls.values()):
                area.verticalScrollBar().setValue(0)
            self.wait()
            panel._go_to_requirement("Wing: Wing")
            self.wait()
            cell = table.visualItemRect(table.item(row, 1))
            seen = table.viewport().visibleRegion().boundingRect() & cell
            self.assertEqual(seen.height(), cell.height(), row)
            table.item(row, 1).setText("0.22, -0.02, 0")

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

    def test_files_found_in_a_library_folder_are_offered(self):
        panel = self.panel
        library = self.dir / "library"
        library.mkdir()
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        mapping = panel.line_mapping
        found = library / "seam.grim"
        shutil.move(self.dir / "seam.grim", found)
        offered = []

        def answer(dialog):
            offered.append([box.itemText(i) for box in dialog.findChildren(QComboBox) for i in range(box.count())])
            return QDialog.Accepted

        for cancel in (True, False):
            mapping.set_path("seam", "")
            with mock.patch.object(QFileDialog, "getExistingDirectory", return_value=str(library)), \
                    mock.patch.object(QDialog, "exec", answer):
                mapping.suggest_folder_button.click()
                if cancel:
                    mapping._library_progress.findChild(QPushButton).click()
                self.wait(lambda: mapping._library_scan)
            self.assertEqual(offered, [] if cancel else [["Leave unmapped", str(found.resolve())]])
            self.assertEqual(mapping.mapping(), {"seam": "" if cancel else str(found.resolve())})

    def test_the_mouse_wheel_changes_no_setting(self):
        from GRIM_Backend.assembly.feature_composer import AddFeatureDialog
        from GRIM_Backend.assembly.panel import _ResponseModelDialog
        self.add_wing()
        dialogs = [AddFeatureDialog("point", dataset_choices={"ball": "ball.grim"}),
                   _ResponseModelDialog("point", "ball", {}), _ResponseModelDialog("line", "seam", {})]
        for dialog in dialogs:
            self.addCleanup(dialog.deleteLater)
        fields = [field for owner in (self.panel, *dialogs) for kind in (QComboBox, QAbstractSpinBox)
                  for field in owner.findChildren(kind)]
        self.assertGreater(len(fields), 10)
        for field in fields:
            for turn in (-120, 120):
                before = field.currentText() if isinstance(field, QComboBox) else field.value()
                self.app.sendEvent(field, QWheelEvent(
                    QPointF(5, 5), field.mapToGlobal(QPointF(5, 5)), QPoint(), QPoint(0, turn),
                    Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
                after = field.currentText() if isinstance(field, QComboBox) else field.value()
                self.assertEqual(after, before, field.toolTip())

    def test_a_wing_without_sections_gets_one_from_the_parts_list(self):
        page = self.add_wing("Fin")
        page.table.selectRow(0)
        page.remove_section_button.click()
        self.assertEqual(self.parts()["wing", "Fin"][1], "Choose file…")
        chosen = str(self.dir / "wing.geo")
        for paths in ([], [chosen]):  # canceled first
            with mock.patch("GRIM_Backend.assembly.wing_page.QFileDialog.getOpenFileNames", return_value=(paths, "")):
                self.panel._browse_selected_part()
            sections = self.panel.model.values.wings[0]["sections"]
            self.assertEqual([section["geometry"] for section in sections], paths)
        self.assertEqual(self.parts()["wing", "Fin"][1], "wing.geo")

    def test_wings_alone_ask_for_frequencies_and_angles(self):
        panel = self.panel
        self.add_wing()
        self.units(panel.coordinate_units)
        self.assertIn("or enter frequencies and angles", self.next_step)
        for (key, field), text in zip(panel.study_fields.items(), ("1, 2", "", "0")):
            field.setText(text)
            field.editingFinished.emit()
        self.assertIn("enter the azimuths", self.next_step)
        panel.next_step_action.click()
        self.assertEqual(panel._selected_part, ("review", ""))
        self.assertTrue(panel.study_section.header.isChecked())
        panel.study_fields["study_azimuths_deg"].setText("0:90:30")
        panel.study_fields["study_azimuths_deg"].editingFinished.emit()
        self.pick(panel.output_picker, self.dir / "alone.grim")
        panel.build_button.click()
        self.wait()
        self.assertIn("Saved alone.grim", self.next_step)
        self.assertEqual(self.parts()["body", ""], ("", "none", None, ""))

        # There is no body to list, or to compare with.
        self.assertEqual([row[0] for row in self.table()], ["Whole vehicle", "Wing", "All added parts"])
        self.assertFalse(self.results.show_difference.isEnabled())

    def table(self):
        """The Results table as text."""
        table = self.results.table
        return [[table.item(row, column).text() for column in range(table.columnCount())]
                for row in range(table.rowCount())]

    def test_results_rank_the_parts_over_the_chosen_angles(self):
        panel, results = self.panel, self.results
        self.body_and_mesh()
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        self.units(panel.coordinate_units)
        self.add_wing("Main wing")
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
            self.assertEqual(set(rows), {"Whole vehicle", "Body", "Main wing", "seam", "All added parts"})
            # Another cut and the angles around the nose, by azimuth 0 as nothing else is stated.
            results.elevation.setCurrentIndex(results.elevation.findData(20.0))
            self.wait()
            results.polarization.setCurrentIndex(results.polarization.findData("HH"))
            self.wait()
            self.assertEqual([results.sector.itemText(i).split(",")[0] for i in range(results.sector.count())],
                             ["All angles", "Nose", "Left side", "Tail", "Right side", "Custom"])
            results.sector.setCurrentIndex(4)
            self.assertEqual((results.range_from.value(), results.range_to.value()), (225.0, 315.0))
            results.sector.setCurrentIndex(1)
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
            for name, sector, angles in (("Main wing", 1, (330.0, 0.0, 30.0)), ("seam", 2, (60.0, 90.0, 120.0))):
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
                if name == "seam":  # the body hides the wing from here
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
        # Typing a range leaves the named ones; a range without angles says so.
        results.range_from.setValue(31.0)
        results.range_to.setValue(59.0)
        self.assertEqual(results.sector.currentText(), "Custom")
        self.assertEqual(self.table()[0][1], "–")
        self.assertIn("no angle within this range", results.status.text())

        self.assertTrue(panel.clear_all())
        self.assertEqual(self.table(), [])
        self.assertIn("Build the vehicle", results.status.text())

    def test_results_plot_follows_the_check_marks_and_the_theme(self):
        from GRIM_Backend.ui.palette import APPLICATION_PALETTES
        from matplotlib.backend_bases import MouseEvent
        from matplotlib.colors import to_hex

        panel, results = self.panel, self.results
        self.body_and_mesh()
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        self.units(panel.coordinate_units)
        self.add_wing("Main wing")
        panel.build_button.click()
        self.wait()
        drawn = lambda: {line.get_label(): line for line in results.axes.lines if line.get_label()[0] != "_"}
        self.assertEqual(set(drawn()), {"Whole vehicle", "Body", "Main wing", "seam"})
        names = [row[0] for row in self.table()]
        results.table.item(names.index("Body"), 0).setCheckState(Qt.Unchecked)
        self.assertEqual(set(drawn()), {"Whole vehicle", "Main wing", "seam"})
        results.polarization.setCurrentIndex(1)  # the choice stays for another cut
        self.wait()
        self.assertEqual(set(drawn()), {"Whole vehicle", "Main wing", "seam"})
        for name in ("Dark", "Windows Classic"):
            palette = APPLICATION_PALETTES[name]
            self.workspace.apply_application_palette(palette)
            self.assertEqual(to_hex(results.figure.get_facecolor()), palette["panel_bg"])
            self.assertEqual(to_hex(results.axes.yaxis.label.get_color()), palette["text"])
            icon = results.toolbar.actions()[0].icon().pixmap(24, 24).toImage()
            inks = {icon.pixelColor(x, y).name() for x in range(icon.width()) for y in range(icon.height())
                    if icon.pixelColor(x, y).alpha() == 255}
            self.assertEqual(inks, {palette["text"]})
        # On the dark theme a part has exactly the color of the list.
        self.workspace.apply_application_palette(APPLICATION_PALETTES["Dark"])
        self.assertEqual(to_hex(drawn()["Main wing"].get_color()), panel.part_color("wing", "Main wing"))
        # The pointer reads every drawn curve at the nearest stored angle.
        line = drawn()["Main wing"]
        x, y = results.axes.transData.transform((242.0, sum(results.axes.get_ylim()) / 2))
        results._pointer_moved(MouseEvent("motion_notify_event", results.canvas, x, y))
        index = list(line.get_xdata()).index(240.0)
        self.assertIn("<b>240°</b>", results._readout.text())
        self.assertIn(f"<b>{line.get_ydata()[index]:.1f}</b> Main wing", results._readout.text())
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
        # Shares that no longer add up to the saved file are not shown.
        seam, other = load(self.dir / "seam.grim"), 0.5 * np.ones((37, 1))
        write_line_response(self.dir / "seam.grim", seam["azimuths"], seam["frequencies"], other, other)
        results.elevation.setCurrentIndex(results.elevation.findData(20.0))
        self.wait()
        self.assertIn("has changed since it was built", results.status.text())
        self.assertEqual({row[0] for row in self.table()}, {"Whole vehicle", "Body", "All added parts"})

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
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        self.units(panel.coordinate_units)
        self.add_wing("Main wing")
        panel.build_button.click()
        self.wait()
        # At first it is the peak of the vehicle, whatever the cut.
        for elevation in (0.0, 20.0):
            results.elevation.setCurrentIndex(results.elevation.findData(elevation))
            self.wait()
            self.assertEqual(page.azimuth.value(), float(self.table()[0][2]))
        self.assertEqual(set(said()), {"Whole vehicle", "Body", "Main wing", "seam"})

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
        self.workspace.interference_dialog.close()
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            self.set_checked("Main wing", Qt.Unchecked)
            panel.build_button.click()
            self.wait()
        results.elevation.setCurrentIndex(results.elevation.findData(20.0))
        self.wait()
        self.assertEqual(title(), "Interference at 240°")   # the choice stays
        self.assertNotIn("Main wing", said())
        self.assertEqual(before["Main wing"][2], f"{level('body_vehicle.grim') - whole:+.1f}")
        self.assertTrue(panel.clear_all())
        self.assertEqual((title(), page.table.isHidden()), ("Interference", True))
        self.assertIn("Build the vehicle", page.message.text())

    def test_the_chosen_angle_goes_the_short_way_around(self):
        panel, results, page = self.panel, self.results, self.workspace.interference_page
        inspector = self.workspace.interference_inspector
        self.pick(panel.surface_picker, self.dir / "box.stl")
        self.units(panel.surface_units)
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        self.units(panel.coordinate_units)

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
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        self.units(panel.coordinate_units)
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

    def test_a_second_csv_joins_the_first(self):
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        first = [row[0] for row in panel.model.line_instances]
        self.assertIn("seam.grim", panel.status_label.text())
        self.assertEqual(self.canvas.preview_stage, "input")  # the message outlives the redraw
        panel.model.set_feature_instance_enabled("line", first[0], False)
        more = self.dir / "more"
        more.mkdir()
        shutil.copy(self.dir / "seam.grim", more / "gap.grim")
        write_lines(more / "more.csv", [
            [first[0], "seam", 1, 0.0, -0.2, 0.1, 0.0, 0.1, 0.1, 0, 0, 1, 0, 0, 1],
            [first[0], "seam", 2, 0.0, 0.1, 0.1, 0.0, 0.3, 0.1, 0, 0, 1, 0, 0, 1],
            ["other", "gap", 1, -0.05, -0.2, 0.1, -0.05, 0.3, 0.1, 0, 0, 1, 0, 0, 1]])
        before = (self.dir / "lines.csv").read_bytes(), (more / "more.csv").read_bytes()
        panel.add_placement_csv("line", str(more / "more.csv"))
        self.wait()
        self.assertEqual([row[0] for row in panel.model.line_instances],
                         [*first, f"{first[0]}_2", "other"])
        self.assertEqual(panel.model.values.excluded_line_ids, {first[0]})
        self.assertEqual(self.parts()["line", "seam"][0], f"{len(first)} of {len(first) + 1} lines")
        self.assertEqual(self.parts()["line", "gap"], ("1 line", "gap.grim", 2, ""))
        self.assertIn("gap.grim", panel.status_label.text())
        self.assertEqual(before, ((self.dir / "lines.csv").read_bytes(), (more / "more.csv").read_bytes()))
        self.assertEqual(self.next_step, "Ready to build.")
        self.set_checked("gap", Qt.Unchecked)
        self.assertEqual(self.parts()["line", "gap"][2], 0)
        panel.show_part("line", "gap")
        panel._remove_selected_part()
        self.wait()
        self.assertNotIn(("line", "gap"), self.parts())

    def test_nothing_changes_while_the_vehicle_is_built(self):
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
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

    def test_points_and_lines_also_on_the_other_side(self):
        panel = self.panel
        self.body_and_mesh()
        self.units(panel.coordinate_units)
        write_point_response(self.dir / "bolt.grim", handed_point_response(5.0, 5.0, 0.01, 3.0))
        write_points(self.dir / "points.csv", [
            [name, "bolt", x, y, 0.1, 0, 0, 1, 1, 0, 0]
            for name, x, y in (("a", 0.05, 0.0), ("b", 0.05, 0.1), ("middle", 0.0, 0.2))])
        self.pick(panel.point_csv_picker, self.dir / "points.csv")
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        scene = self.workspace.scene_model
        drawn = lambda kind, name: scene.group(f"feature-assembly/{kind}/{name}").geometry
        self.assertEqual(self.parts()["point", "bolt"][0], "3")

        # One check mark: three points become five, because the one in the middle is its own mirror image.
        panel.show_part("point", "bolt")
        controls = panel.vehicle_feature_controls["point"]
        controls["mirror"].click()
        self.wait()
        self.assertEqual(self.parts()["point", "bolt"], ("5", "bolt.grim", 2, ""))
        self.assertIn("5 points, 2 of them mirror images", controls["placement"].text())
        self.assertEqual(len(drawn("points", "bolt")), 5)
        self.assertEqual(len(panel.point_mapping.response_settings()), 1)
        self.assertEqual(self.next_step, "Ready to build.")
        # The other setting of the part keeps it, and the other way around.
        controls["model"].setCurrentIndex(1)
        controls["model"].activated.emit(1)
        self.assertEqual(panel.model.values.point_response_settings["bolt"], {"one_sided": False, "mirror": True})
        controls["model"].setCurrentIndex(0)
        controls["model"].activated.emit(0)
        # Leaving one point out leaves out both of its sides.
        panel.model.set_feature_instance_enabled("point", "a", False)
        panel._refresh_vehicle_ui()
        self.assertEqual(self.parts()["point", "bolt"][0], "3 of 5")
        panel.model.set_feature_instance_enabled("point", "a", True)

        panel.show_part("line", "seam")
        controls = panel.vehicle_feature_controls["line"]
        self.assertFalse(controls["mirror"].isChecked())  # each part has its own
        controls["mirror"].click()
        self.wait()
        self.assertEqual(self.parts()["line", "seam"][0], "4 lines")
        self.assertEqual(len(drawn("lines", "seam")), 4)
        with mock.patch.object(panel_module._ResponseModelDialog, "exec", lambda dialog: QDialog.Accepted):
            panel._edit_part_response_model("line")
        self.assertTrue(panel.model.values.line_response_settings["seam"]["mirror"])
        self.wait()
        # A click on a mirror image selects its part.
        self.workspace.feature_instance_picked.connect(panel.select_feature_instance)
        panel.show_part("body")
        panel.select_feature_instance("line", "side (mirror)")
        self.assertEqual(panel._selected_part, ("line", "seam"))

        # Saved, loaded and built without the window: both sides, as the window shows.
        path = write_feature_assembly_recipe(
            panel.model.values, self.dir / "both.assembly.json", name="study", variant="a")
        model = FeatureAssemblyFormModel(read_feature_assembly_recipe(path).values)
        model.values.output_grim = str(self.dir / "vehicle.grim")
        service = coerce_feature_workflow(workflow)
        model.update_dataset_requirements(model.query_dataset_ids(service))
        plan = model.prepare_preview(service)
        self.assertEqual((len(plan.point_records), len(plan.line_records)), (5, 4))
        self.assertEqual(model.enabled_line_segment_count, 4)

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
        self.units(panel.coordinate_units)
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        page = self.add_wing("Main wing")
        page.mirror.setChecked(True)
        self.wait()
        self.add_wing("Tail")
        page.table.item(0, 1).setText("0.22, -0.4, 0")
        page.table.item(0, 2).setText("0.4, -0.45, 0")
        self.wait()
        wing = scene.group("feature-assembly/wings/Main%20wing").geometry
        tail = scene.group("feature-assembly/wings/Tail").geometry
        seam = scene.group("feature-assembly/lines/seam").geometry

        def marked():
            return canvas._marked_group if canvas._mark_artists else None

        self.assertEqual(marked(), "feature-assembly/wings/Tail")  # as the parts list has it
        self.assertEqual(self.click(seam[0].mean(axis=0)), ("line", "seam"))
        self.assertEqual(marked(), "feature-assembly/lines/seam")
        self.assertEqual(panel.part_title.text(), "seam")
        limits = canvas._limits()
        middles = wing.mean(axis=1)
        right, left = middles[np.argmax(middles[:, 0])], middles[np.argmin(middles[:, 0])]
        self.assertEqual(self.click(right), ("wing", "Main wing"))
        self.assertEqual(page.name_edit.text(), "Main wing")
        self.assertEqual(marked(), "feature-assembly/wings/Main%20wing")
        # A place without a part changes nothing, and one click never moves the view.
        self.assertEqual(self.click(canvas._limits()[:, 1]), ("wing", "Main wing"))
        np.testing.assert_allclose(canvas._limits(), limits)

        # A value that is still being typed goes to its own wing.
        page.name_edit.setFocus()
        page.name_edit.setText("Front wing")
        page.name_edit.setModified(True)
        self.assertEqual(self.click(tail.reshape(-1, 3).mean(axis=0)), ("wing", "Tail"))
        self.wait()
        self.assertEqual([record["name"] for record in panel.model.values.wings], ["Front wing", "Tail"])
        self.assertEqual(marked(), "feature-assembly/wings/Tail")

        # A double click zooms to the side that was clicked, and an edit keeps the zoom.
        for side, sign in ((right, 1), (left, -1)):
            self.workspace.fit_visible()
            self.assertEqual(self.click(side, twice=True), ("wing", "Front wing"))
            zoomed = canvas._limits()
            self.assertLess(np.ptp(zoomed[0]), 0.7 * np.ptp(limits[0]))
            self.assertGreater(sign * zoomed[0].mean(), 0.2)
        reach = scene.group("feature-assembly/wings/Front%20wing").bounds_m[1, 0]
        page.table.item(0, 2).setText("0.42, -0.05, 0")
        self.wait()
        np.testing.assert_allclose(canvas._limits(), zoomed)
        self.assertGreater(scene.group("feature-assembly/wings/Front%20wing").bounds_m[1, 0], reach + 0.01)
        self.workspace.fit_visible()
        fitted = canvas._limits()
        page.table.item(0, 2).setText("0.52, -0.05, 0")
        self.wait()
        self.assertGreater(np.ptp(canvas._limits()[0]), np.ptp(fitted[0]))  # a fitted view keeps fitting

        # One line of a part: a double click marks and frames it.
        self.workspace.fit_visible()
        self.click(seam[1].mean(axis=0), twice=True)
        self.assertIn("feature-assembly/selection", scene.group_ids)
        self.assertIn("Zoomed to line", self.workspace.lbl_status.text())
        panel.show_part("wing", "Tail")
        self.assertNotIn("feature-assembly/selection", scene.group_ids)
        # The body and the checks have no outline.
        for part in (("body", ""), ("review", "")):
            panel.show_part(*part)
            self.assertIsNone(marked())
        # A part that is drawn but was just removed is not selected.
        panel.pick_part("wing", "gone")
        self.assertEqual(panel._selected_part, ("review", ""))

    def test_the_view_names_the_part_under_a_resting_pointer(self):
        from GRIM_Backend.assembly.scene_picking import on_screen
        self.body_and_mesh()
        self.units(self.panel.coordinate_units)
        self.pick(self.panel.line_csv_picker, self.dir / "lines.csv")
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
        self.pick(panel.line_csv_picker, self.dir / "lines.csv")
        self.units(panel.coordinate_units)
        self.assertIn("the body file holds only VV, HH. Points and lines also need VH or HV", self.next_step)
        self.set_checked("seam", Qt.Unchecked)
        self.add_wing()
        self.assertEqual(self.next_step, "Ready to build.")
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            panel.build_button.click()
            self.wait()
        self.assertIn("Done. Saved", self.next_step)
        self.assertIn("wings' cross-pol is not in", panel.record_notes_label.text())
        self.assertEqual({row[0] for row in self.table()}, {"Whole vehicle", "Body", "Wing", "All added parts"})

    def test_the_window_deletes_every_background_worker(self):
        # A worker that is deleted in its own thread can freeze the window for good, though rarely.
        window, deleted = threading.get_ident(), {}

        def watch(worker, thread):
            name = type(worker).__name__
            worker.destroyed.connect(
                lambda: deleted.setdefault(name, set()).add(threading.get_ident()), Qt.DirectConnection)
            QObject.moveToThread(worker, thread)

        kinds = (panel_module._OperationWorker, response_comparison._CutWorker, interference._InspectorWorker,
                 placement_editor._SurfaceWorker, tree._AssemblyBuildWorker, tree._AssemblySaveWorker)
        for kind in kinds:
            patch = mock.patch.object(kind, "moveToThread", watch, create=True)
            patch.start()
            self.addCleanup(patch.stop)
        self.body_and_mesh()
        self.pick(self.panel.line_csv_picker, self.dir / "lines.csv")
        self.units(self.panel.coordinate_units)
        self.panel.build_button.click()
        self.wait()
        inspector = self.workspace.interference_inspector
        inspector.evaluate.click()
        self.wait(lambda: inspector._thread)
        self.panel._edit_placements("line")
        editor = self.panel._placement_editors["line"]
        editor.table.selectAll()
        editor.project(False)
        self.wait(lambda: editor._thread)
        self.assertIn("Surface helper complete", editor.status.text())
        parts = self.workspace.assembly_tree_panel
        root = parts.tree._make_node("Vehicle", tree._TYPE_ROOT)
        parts.tree.addTopLevelItem(root)
        root.addChild(parts.tree._make_leaf("body", RcsGrid.load(str(self.dir / "body.grim"))))
        parts.tree.setCurrentItem(root)
        built = []
        parts.platform_built.connect(lambda *result: built.append(result))
        with mock.patch.object(tree.BuildDialog, "exec", return_value=tree.QDialog.Accepted):
            parts._build()
        self.wait(lambda: parts._build_thread)
        self.assertEqual(len(built), 1)
        self.assertTrue(parts._save(self.dir / "tree.asy"))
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
        combo = self.workspace.cmb_display_units
        combo.setCurrentIndex(combo.findData("Feet"))
        combo.activated.emit(combo.currentIndex())
        self.units(self.panel.coordinate_units, "meters")
        self.assertEqual(self.canvas.display_units, "Feet")


if __name__ == "__main__":
    unittest.main()
