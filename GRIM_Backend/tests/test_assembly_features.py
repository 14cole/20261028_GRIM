"""Assembly placement checks: cross-pol sign, how the body lies on the mesh, and line shadows."""
import csv
import itertools
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from unittest import mock

import numpy as np

from scipy.special import h2vp, hankel2, jv, jvp

from GRIM_Backend.assembly.calculation import placed_response, workflow
from GRIM_Backend.assembly.calculation.body_axes import recorded_azimuth
from GRIM_Backend.assembly.pieces import piece_problem
from GRIM_Backend.assembly.calculation.inspector import ContributionInspector, part_cut
from GRIM_Backend.assembly.calculation.pieces import Piece, cross_pol_note
from GRIM_Backend.assembly.calculation.placed_response import load_placed_response
from GRIM_Backend.assembly.calculation.ring_gaps import RingGap, gap_places
from GRIM_Backend.assembly.gaps import made_from, response_traits, sort_pair, subtract_gap
from GRIM_Backend.assembly.line_points import Skin
from GRIM_Backend.assembly.placed_points import check_points, lay_points, point_rows, read_points
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import crop_dataset, join_datasets, offset_db, shift_dataset, translate_phase_center
from GRIM_Backend.geometry.frames import CAD2AXIS, to_axis_frame
from GRIM_Backend.geometry.surface import TriangleSurface
from ghost_backend.assembly import fields
from ghost_backend.assembly.curved_skin import ELEVATIONS
from ghost_backend.assembly.line_expansion import (
    C0, SeamCoefficients, expand_perimeter, prepare_perimeter_frame,
)
from ghost_backend.data_tools.cem_tools import grim_native
from ghost_backend.data_tools.cem_tools.native_samples import decode_native_samples
from ghost_backend.geometry import triangle_tree
from ghost_backend.geometry.line_visibility import skin_height_along_pieces
from ghost_backend.geometry.occlusion import Occluder
from ghost_backend.io.grim import _save_grim_npz
from ghost_backend.twod.assembly.native import rays as native_rays

GHZ = 3.0
LINE_HEADER = (
    "line_id,dataset_id,segment_index,x1,y1,z1,x2,y2,z2,"
    "n1x,n1y,n1z,n2x,n2y,n2z").split(",")
CONIC = "grim_conic_spherical_vh_v1"


def load(path):
    with np.load(path, allow_pickle=False) as data:
        return decode_native_samples({key: data[key] for key in data.files}, label=str(path))


def amplitude(payload):
    return payload["rcs_amp_real"] + 1j * payload["rcs_amp_imag"]


def write_seam(path, frequency=GHZ):
    """A 2-D gap response whose TE and TM differ and vary with angle."""
    angles = np.arange(0.0, 181.0, 5.0)
    write_line_response(path, angles, [frequency],
                        0.02j * np.exp(0.4j * np.radians(angles))[:, None],
                        0.01 * (1.0 + 0.5 * np.cos(np.radians(angles)))[:, None])


def write_line_response(path, angles, frequencies, tm, te):
    """Native 2-D coefficients, (angle, frequency), as a GHOST .grim."""
    angles, frequencies = np.asarray(angles, float), np.asarray(frequencies, float)
    field = np.stack([te, tm], axis=-1).astype(complex)[:, None]
    k = (2.0 * np.pi * frequencies * 1e9 / C0)[None, None, :, None]
    _save_grim_npz(dict(
        azimuths=angles, elevations=np.array([0.0]), frequencies=frequencies,
        polarizations=np.array(["VV", "HH"]),
        rcs_amp_real=field.real, rcs_amp_imag=field.imag,
        rcs_power=(np.abs(field) ** 2 / (4.0 * k)).astype(np.float32),
        rcs_phase=np.angle(field).astype(np.float32),
        time_convention="exp(+jwt)", amplitude_version=2,
        complex_field_domain=fields.PHYSICAL_2D_FIELD_DOMAIN,
        phase_reference=fields.PHYSICAL_2D_PHASE_REFERENCE,
        amplitude_convention=fields.PHYSICAL_2D_AMPLITUDE_CONVENTION,
        raw_complex_amplitude_preserved=True, rcs_domain="power_phase",
        power_domain="linear_rcs", source_path="", history="test",
        units=json.dumps(dict(azimuth="deg", elevation="deg", frequency="GHz",
                              rcs_log_unit="dBke", rcs_linear_quantity="sigma_2d")),
    ), str(path))


def handed_point_response(step_az, step_el, radius=0.02, frequency=10.0, height=0.02, first=0.0):
    """Two point scatterers with one polarization tensor; it has no symmetry plane."""
    az = first + np.arange(0.0, 360.0 + step_az / 2, step_az)
    el = np.arange(0.0, 90.0 + step_el / 2, step_el)
    a, e = np.meshgrid(np.radians(az), np.radians(el), indexing="ij")
    look = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], axis=-1)
    look[:, -1] = [0.0, 0.0, 1.0]                      # one look, one basis
    v, h = (part.reshape(look.shape) for part in fields._pol_unit_vectors(look.reshape(-1, 3)))
    tensor = np.array([[1.0, 0.3, 0.2], [0.3, 0.8, -0.1], [0.2, -0.1, 0.6]])
    k = 2.0 * np.pi * frequency * 1e9 / C0
    phase = np.exp(2j * k * radius * look[..., 0]) + 0.7j * np.exp(2j * k * height * look[..., 2])
    amp = np.stack([np.einsum("...i,ij,...j", p, tensor, q) * phase
                    for p, q in ((v, v), (h, h), (v, h))], axis=-1)[:, :, None]
    return fields.prepare_point_pattern(dict(
        azimuths=az, elevations=el, frequencies=[frequency], polarizations=["VV", "HH", "VH"],
        amp=0.01 * amp, time_convention="exp(+jwt)", **fields.point_pattern_convention_metadata()))


def write_point_response(path, pattern):
    _save_grim_npz(dict(
        azimuths=pattern.azimuths, elevations=pattern.elevations, frequencies=pattern.frequencies,
        polarizations=np.array(["VV", "HH", "VH"]),
        rcs_amp_real=pattern.amplitude.real, rcs_amp_imag=pattern.amplitude.imag,
        rcs_power=(4.0 * np.pi * np.abs(pattern.amplitude) ** 2).astype(np.float32),
        rcs_phase=np.angle(pattern.amplitude).astype(np.float32), amplitude_version=2,
        raw_complex_amplitude_preserved=True, rcs_domain="power_phase", power_domain="linear_rcs",
        source_path="", history="test", time_convention="exp(+jwt)",
        units=json.dumps(dict(azimuth="deg", elevation="deg", frequency="GHz",
                              rcs_log_unit="dBsm", rcs_linear_quantity="sigma_3d")),
        **fields.point_pattern_convention_metadata()), str(path))


LATCH = [(0.02, 0.0, 0.0), (0.0, 0.01, 0.02)], [[1.0, 0.3, 0.2], [0.3, 0.8, -0.1], [0.2, -0.1, 0.6]]


def bolt(angle):
    """VV and HH of an invented round part, by the angle from its axis in degrees. Along the axis they are alike."""
    angle = np.radians(angle)
    along = 0.02 * np.exp(0.8j * np.cos(angle))
    return along + 0.01j * np.sin(angle), along * np.cos(2.0 * angle) - 0.004 * np.sin(angle)


def write_round_part(path, azimuths, elevations, response=bolt, frequencies=(GHZ,), axis_el=0.0):
    """A round part as GHOST's round-body solver saves it, whose axis is level unless ``axis_el`` says otherwise.

    ``response`` gives VV and HH by the angle from the axis, or such a function for each number of a frequency.
    """
    looks = fields.radar_grid_aspects(azimuths, elevations, 0.0, axis_el)
    solved = {}
    for layer, frequency in enumerate(frequencies):
        vv, hh = (response if len(frequencies) == 1 else response(layer))(looks)
        solved[frequency] = dict(theta_deg=looks, amp_vv=vv, amp_hh=hh)
    return Path(fields.save_monostatic_grim(
        solved,
        np.array([(0.0, 0.01), (0.01, 0.0), (0.0, -0.01)]), str(path), azimuths_deg=azimuths, elevations_deg=elevations,
        axis_az_deg=0.0, axis_el_deg=axis_el))


def latch_field(azimuths, elevations, turn=np.eye(3), at=(0.0, 0.0, 0.0), frequency=GHZ):
    """VV, HH and VH of two scatterers with one polarization tensor, turned and moved, as a solver counts angles."""
    a, e = np.meshgrid(np.radians(azimuths), np.radians(elevations), indexing="ij")
    look = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], axis=-1)
    h = np.stack([-np.sin(a), np.cos(a), 0.0 * a], axis=-1)
    v = np.cross(h, look)
    places, tensor = np.array(LATCH[0]) @ np.transpose(turn) + at, turn @ np.array(LATCH[1]) @ np.transpose(turn)
    phase = np.exp(4j * np.pi * frequency * 1e9 / C0 * (look @ places.T)).sum(axis=-1)
    return 0.01 * np.stack([np.einsum("...i,ij,...j", p, tensor, q) * phase
                            for p, q in ((v, v), (h, h), (v, h))], axis=-1)


def write_latch(path, azimuths=np.arange(0.0, 361.0, 2.0), elevations=np.arange(0.0, 91.0, 2.0), field=None):
    """The latch solved on a small piece of skin, less the piece alone, as Plotting saves it."""
    field = (latch_field(azimuths, elevations) if field is None else field)[:, :, None]
    _save_grim_npz(dict(
        azimuths=np.array(azimuths), elevations=np.array(elevations), frequencies=np.array([GHZ]),
        polarizations=np.array(["VV", "HH", "VH"]), rcs_amp_real=field.real, rcs_amp_imag=field.imag,
        rcs_power=(4.0 * np.pi * np.abs(field) ** 2).astype(np.float32),
        rcs_phase=np.angle(field).astype(np.float32), raw_complex_amplitude_preserved=True,
        rcs_domain="power_phase", power_domain="linear_rcs", source_path="", history="test",
        units=json.dumps(dict(azimuth="deg", elevation="deg", frequency="GHz",
                              rcs_log_unit="dBsm", rcs_linear_quantity="sigma_3d")),
        phase_reference="origin=(0,0,0) vehicle frame, convention=exp(+jwt), radar earth-frame V/H monostatic amplitude",
        amplitude_convention="F physical far-field amplitude; sigma_3d=4*pi*|F|^2", polarization_basis="earth V/H",
        complex_field_domain="coherent_radar_frame_far_field_amplitude"), str(path))
    with np.load(path, allow_pickle=False) as saved:
        payload = {**saved, "coherent_sample_qa_json": json.dumps({"operation": "coherent-subtract"})}
    with open(path, "wb") as stream:
        np.savez(stream, **payload)
    return path


def write_points(path, rows):
    with open(path, "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow("placement_id,dataset_id,x,y,z,nx,ny,nz,roll_x,roll_y,roll_z".split(","))
        writer.writerows(rows)


def box(size=(0.4, 1.0, 0.2)):
    """Closed CAD box centered on the origin, outward normals."""
    x, y, z = np.asarray(size) / 2.0
    corner = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z],
                       [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]])
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]
    return np.array([corner[list(part)] for a, b, c, d in quads
                     for part in ((a, b, c), (a, c, d))])


def write_stl(path, triangles):
    with open(path, "wb") as stream:
        stream.write(b"\0" * 80 + struct.pack("<I", len(triangles)))
        for triangle in triangles:
            normal = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
            normal /= np.linalg.norm(normal)
            stream.write(np.concatenate([normal, triangle.ravel()]).astype("<f4").tobytes() + b"\0\0")


def write_lines(path, rows):
    with open(path, "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(LINE_HEADER)
        writer.writerows(rows)


def plate_strip(width, angles, frequency):
    """Physical-optics strip: native 2-D (TM, TE) coefficients, (angle, frequency)."""
    phi = np.radians(np.asarray(angles, float))[:, None]
    k = 2.0 * np.pi * np.asarray(frequency, float)[None, :] * 1e9 / C0
    line = -2j * k * width * np.sin(phi) * np.sinc(k * width * np.cos(phi) / np.pi)
    return -line, line


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        # Windows may name its temp folder by a short alias, and the tab shows the full name.
        self.dir = Path(folder.name).resolve()
        phi = np.arange(0.0, 181.0, 5.0)
        seam = SeamCoefficients(GHZ, phi, 0.3 * np.sin(np.radians(phi)) + 0.1j,
                                0.5 * np.ones(len(phi)) + 0j)
        segment = np.array([[[0.0, 0.0, 0.0], [0.08, 0.05, 0.10]]])
        tangent = segment[0, 1] / np.linalg.norm(segment[0, 1])
        normal = np.array([0.2, 0.7, 0.7])
        self.line = dict(delta=seam, perimeter=segment, normal=normal - (normal @ tangent) * tangent)

    def body(self, name, azimuths, elevations=(-20.0, 0.0, 20.0)):
        """A coherent 3-D body response with real cross-pol and no geometry."""
        path = self.dir / name
        fields.export_radar_grim(
            str(path), bor_result=None, placements=[self.line], frequencies_ghz=[GHZ],
            azimuths_deg=list(azimuths), elevations_deg=list(elevations))
        return path

    def silent(self, source, name=None, without=(), **entries):
        """The file without what GHOST writes into the history: how its azimuths lie on the mesh."""
        with np.load(self.dir / source, allow_pickle=False) as data:
            payload = {**{key: data[key] for key in data.files if key not in without}, "history": "", **entries}
        path = self.dir / (name or Path(source).name)
        with open(path, "wb") as stream:
            np.savez(stream, **payload)
        return path

    def moved(self, source, name, x=0.0, y=0.0, z=0.0):
        """The file as Plotting's Phase Center saves it."""
        translate_phase_center(RcsGrid.load(str(self.dir / source)), x_m=x, y_m=y, z_m=z).save(str(self.dir / name))

    def rewrite(self, source, name, change):
        payload = load(source)
        change(payload)
        path = self.dir / name
        _save_grim_npz(payload, str(path))
        return path


def as_conic(payload):
    """The same field written the way GRIM's conic conversion stores it."""
    field = amplitude(payload)
    cross = [i for i, name in enumerate(payload["polarizations"]) if str(name) in ("VH", "HV")]
    field[..., cross] *= -1
    payload["rcs_amp_real"], payload["rcs_amp_imag"] = field.real, field.imag
    payload["rcs_phase"] = np.angle(field).astype(np.float32)
    payload["polarization_basis"] = np.asarray(CONIC)


class CrossPolSign(Files):
    def setUp(self):
        super().setUp()
        self.grid = dict(frequencies_ghz=[GHZ], azimuths_deg=list(np.arange(0.0, 81.0, 20.0)),
                         elevations_deg=[-20.0, 0.0, 20.0],
                         axis_az_deg=0.0, axis_el_deg=0.0, roll_deg=0.0)
        self.native = self.body("native.grim", self.grid["azimuths_deg"])

    def build(self, body, name):
        fields.add_features_to_monostatic_grim(
            str(body), str(self.dir / name), placements=[self.line],
            radar_grid=dict(self.grid), declared_coherent_base=True)
        return load(self.dir / name)

    def test_both_bases_give_the_same_vehicle(self):
        conic = self.rewrite(self.native, "conic.grim", as_conic)
        expected = 2.0 * amplitude(load(self.native))
        self.assertGreater(np.abs(expected[..., 2]).max(), 1e-3)
        for body in (self.native, conic):
            result = self.build(body, "out_" + body.name)
            np.testing.assert_allclose(amplitude(result), expected, atol=1e-12)
            self.assertEqual(str(result["polarization_basis"]), "earth V/H")
        self.assertIn("VH and HV changed sign", str(result["metadata_advisories_json"]))

    def test_basis_stated_only_in_units_and_both_cross_channels(self):
        def four_channels(payload):
            for key in ("rcs_amp_real", "rcs_amp_imag", "rcs_power", "rcs_phase"):
                payload[key] = np.concatenate([payload[key], payload[key][..., 2:]], axis=-1)
            payload["polarizations"] = np.array(["VV", "HH", "VH", "HV"])
            for key in ("polarization_alias_primary", "polarization_aliases_json"):
                payload.pop(key, None)
            as_conic(payload)
            payload.pop("polarization_basis")
            units = json.loads(str(payload["units"]))
            payload["units"] = np.asarray(json.dumps(dict(units, polarization_basis=CONIC)))

        body = self.rewrite(self.native, "four.grim", four_channels)
        result = self.build(body, "out.grim")
        expected = 2.0 * amplitude(load(self.native))[..., [0, 1, 2, 2]]
        np.testing.assert_allclose(amplitude(result), expected, atol=1e-12)
        self.assertEqual(json.loads(str(result["units"]))["polarization_basis"], "earth V/H")

    def test_power_and_phase_only_body(self):
        def phase_only(payload):
            as_conic(payload)
            for key in ("rcs_amp_real", "rcs_amp_imag", "raw_complex_amplitude_preserved"):
                payload.pop(key)

        body = self.rewrite(self.native, "phase.grim", phase_only)
        expected = 2.0 * amplitude(load(self.native))
        np.testing.assert_allclose(amplitude(self.build(body, "out.grim")), expected, atol=1e-6)

    def test_body_is_identified_by_its_stored_samples(self):
        conic = self.rewrite(self.native, "conic.grim", as_conic)
        result = self.build(conic, "out.grim")
        self.assertEqual(str(result["assembly_base_response_sha256"]),
                         fields.assembly_response_physics_sha256(load(conic)))

    def test_a_body_with_two_opposite_bases_is_pointed_out(self):
        # Vehicles built on a conic body before its sign was converted say both.
        def both(payload):
            units = json.loads(str(payload["units"]))
            payload["units"] = np.asarray(json.dumps(dict(units, polarization_basis=CONIC)))

        body = self.rewrite(self.native, 'na\u00efve "old".grim'.replace('"', "'"), both)
        said = lambda texts: [text for text in texts if "states two V/H bases" in text]
        write_stl(self.dir / "box.stl", box())
        plan = workflow.prepare_feature_assembly(workflow.FeatureAssemblyRequest(
            base_grim=str(body), output_grim=str(self.dir / "out.grim"),
            surface_mesh=str(self.dir / "box.stl"), surface_units="meters"))
        self.assertEqual(len(said(plan.validation_warnings)), 1)
        self.assertEqual(said(plan.record_notes), [])

    def test_untagged_body_is_not_converted(self):
        body = self.rewrite(self.native, "bare.grim", lambda p: p.pop("polarization_basis"))
        payload = fields._load_grim(str(body))
        self.assertIs(fields.in_assembly_polarization_basis(payload, "body"), payload)


class BuildFiles(Files):
    """Inputs for the tab's own path: request, validated plan, saved vehicle."""

    def setUp(self):
        super().setUp()
        write_seam(self.dir / "seam.grim")
        write_stl(self.dir / "box.stl", box())
        write_lines(self.dir / "lines.csv", [
            ["top", "seam", 1, 0.05, -0.2, 0.1, 0.05, 0.3, 0.1, 0, 0, 1, 0, 0, 1],
            ["side", "seam", 1, -0.2, 0.1, -0.05, -0.2, 0.3, 0.05, -1, 0, 0, -1, 0, 0]])

    def plan(self, body, name="vehicle.grim", **options):
        return workflow.prepare_feature_assembly(workflow.FeatureAssemblyRequest(**{**dict(
            base_grim=str(body), output_grim=str(self.dir / name), coordinate_units="meters",
            surface_mesh=str(self.dir / "box.stl"), surface_units="meters", shadow=True,
            line_locations_csv=str(self.dir / "lines.csv"),
            line_datasets={"seam": str(self.dir / "seam.grim")}), **options}))

    def features(self, plan):
        workflow.execute_feature_assembly(plan)
        return load(plan.features_only_output_path)


class SurfaceOutside(BuildFiles):
    """A build counts the outer side of the body mesh, however its triangles are drawn."""

    def setUp(self):
        super().setUp()
        self.base = self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        self.pod = 0.3 * box() + [0.6, 0.0, 0.0]        # a closed piece beside the body
        self.top = self.pod[..., 2].max()
        self.seam_on_the_pod()

    def seam_on_the_pod(self, up=1):
        write_lines(self.dir / "lines.csv", [
            ["pod", "seam", 1, 0.6, -0.05, self.top, 0.6, 0.05, self.top, 0, 0, up, 0, 0, up]])

    def built(self, pod, **options):
        write_stl(self.dir / "box.stl", np.concatenate([box(), pod]))
        plan = self.plan(self.base, **options)
        return amplitude(self.features(plan)), plan

    def said(self, plan):
        return [text for text in map(str, plan.validation_warnings)
                if "triangles of the surface mesh" in text or "orientation" in text or "wind" in text
                or "wound" in text]

    def test_closed_pieces_are_turned_outward(self):
        clean, plan = self.built(self.pod)
        self.assertGreater(np.abs(clean).max(), 0.0)
        self.assertEqual(self.said(plan), [])
        one = self.pod.copy()
        one[3] = one[3, ::-1]
        for name, pod, flip, turned in (
                ("a reversed piece", self.pod[:, ::-1], False, 12),
                ("one reversed triangle", one, False, 1),
                ("a piece drawn twice", np.concatenate([self.pod[:, ::-1]] * 2), False, 24),
                ("all of it reversed, and flipped", self.pod[:, ::-1], True, 12),
                ("flipped for nothing", self.pod, True, 0)):
            with self.subTest(name):
                found, plan = self.built(pod, flip_surface_normals=flip)
                np.testing.assert_allclose(found, clean, atol=1e-12)
                notes = self.said(plan)
                self.assertEqual(len(notes), bool(turned), notes)
                if turned:
                    self.assertTrue(notes[0].startswith(f"{turned} of the "), notes)
                    self.assertIn(notes[0], plan.record_notes)       # nothing to check

    def test_an_open_piece_goes_by_its_drawing(self):
        clean, _plan = self.built(self.pod)
        below = self.pod[..., 2].max(axis=1) < self.top - 1e-9
        hole = self.pod[~below]                          # its bottom is open
        self.assertLess(len(hole), len(self.pod))
        np.testing.assert_allclose(self.built(hole)[0], clean, atol=1e-3)
        with self.assertRaisesRegex(ValueError, "not an outward skin normal.*turn on Flip mesh normals"):
            self.built(hole[:, ::-1])
        found, _plan = self.built(hole[:, ::-1], flip_surface_normals=True)
        np.testing.assert_allclose(found, clean, atol=1e-3)

    def test_the_side_that_most_of_the_skin_is_drawn_from_counts(self):
        """Not that of most triangles: one side of an open piece is reversed and finely meshed."""
        clean, _plan = self.built(self.pod)
        hole = self.pod[self.pod[..., 2].max(axis=1) > self.top - 1e-9]
        side = np.isclose(hole[..., 0], hole[..., 0].max()).all(axis=1)
        fine = hole[side]
        for _ in range(3):
            middle = fine.mean(axis=1)
            fine = np.concatenate([np.stack([fine[:, i], fine[:, (i + 1) % 3], middle], 1) for i in range(3)])
        self.assertGreater(len(fine), 4 * len(hole))
        found, plan = self.built(np.concatenate([hole[~side], fine[:, ::-1]]))
        np.testing.assert_allclose(found, clean, atol=1e-3)
        self.assertTrue(self.said(plan)[0].startswith(f"{len(fine)} of the "))

    def test_pieces_that_share_a_face(self):
        """The pod stands on another solid, and each of them draws the face between them."""
        clean, _plan = self.built(self.pod)
        foot = self.pod * [1.0, 1.0, -1.0] - [0.0, 0.0, np.ptp(self.pod[..., 2])]
        for name, pod in (("drawn right", self.pod), ("inside out", self.pod[:, ::-1])):
            with self.subTest(name):
                found, _plan = self.built(np.concatenate([pod, foot[:, ::-1]]))
                np.testing.assert_allclose(found, clean, atol=1e-3)

    def test_a_sheet_drawn_from_both_sides_does_not_face_inward(self):
        at = np.linspace(0.0, 1.0, 9)
        x, y = np.meshgrid(at, at, indexing="ij")
        bent = np.stack([0.3 * x + 0.1 * y - 0.9, 0.4 * y + 0.2, 0.05 * np.sin(3.0 * x) + 0.13 * y + 0.3], -1)
        a, b, c, d = (part.reshape(-1, 3) for part in (
            bent[:-1, :-1], bent[1:, :-1], bent[1:, 1:], bent[:-1, 1:]))
        sheet = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        for one in (sheet, sheet[:, ::-1]):
            both = TriangleSurface(np.concatenate([box(), one, one[:, ::-1]]))
            self.assertEqual(both.turned_count, 0)

    def test_slivers_turn_with_their_neighbors(self):
        """A sliver thinner than the distance at which corners are joined."""
        cut = box()
        a, b, c = cut[0]
        near = a + 1e-7 * (b - a)
        cut = np.concatenate([[[a, near, c], [near, b, c]], cut[1:]])
        whole = TriangleSurface(cut)
        self.assertEqual((len(whole.triangles), whole.turned_count), (13, 0))
        turned = TriangleSurface(cut[:, ::-1])
        self.assertEqual(turned.turned_count, 13)
        np.testing.assert_allclose(turned.face_normals, whole.face_normals, atol=1e-7)

    def test_a_normal_that_points_into_the_body_is_refused(self):
        self.seam_on_the_pod(up=-1)
        for pod in (self.pod, self.pod[:, ::-1]):
            with self.assertRaisesRegex(ValueError, "not an outward skin normal"):
                self.built(pod)


class SavedParts(BuildFiles):
    """What each part adds, and what a build does with files that change or a stop."""

    def setUp(self):
        super().setUp()
        self.base = self.body("body.grim", np.arange(0.0, 360.0, 30.0))

    def test_part_cuts_add_up_to_the_saved_vehicle(self):
        shutil.copy(self.dir / "seam.grim", self.dir / "gap.grim")
        write_lines(self.dir / "lines.csv", [
            ["top", "seam", 1, 0.05, -0.2, 0.1, 0.05, 0.3, 0.1, 0, 0, 1, 0, 0, 1],
            ["side", "gap", 1, -0.2, 0.1, -0.05, -0.2, 0.3, 0.05, -1, 0, 0, -1, 0, 0],
            ["low", "seam", 1, 0.05, -0.2, -0.1, 0.05, 0.3, -0.1, 0, 0, -1, 0, 0, -1]])
        files = {name: str(self.dir / f"{name}.grim") for name in ("seam", "gap")}
        body = self.rewrite(self.base, "conic.grim", as_conic)
        inlet = self.rewrite(self.base, "inlet.grim", lambda payload: None)
        # Only some of the body's azimuths are built.
        options = dict(line_datasets=files, nose_azimuth_deg=30.0, study_azimuths_deg=(0.0, 60.0, 90.0, 270.0))
        pieces = [dict(name="Inlet", response=str(inlet))]
        plan = self.plan(body, pieces=pieces, **options)
        workflow.execute_feature_assembly(plan)
        saved = load(plan.output_path)
        without = {
            ("piece", "Inlet"): self.plan(body, "no_inlet.grim", **options),
            ("line", "gap"): self.plan(body, "no_gap.grim", pieces=pieces, enabled_line_ids=("top", "low"), **options),
        }
        for other in without.values():
            workflow.execute_feature_assembly(other)
        for index, elevation in enumerate(saved["elevations"]):
            cut = part_cut(plan, GHZ, float(elevation))
            self.assertEqual([(kind, name) for kind, name, _field in cut["parts"]],
                             [("piece", "Inlet"), ("line", "seam"), ("line", "gap")])
            self.assertEqual(cut["channels"], list(saved["polarizations"]))
            np.testing.assert_array_equal(cut["azimuths_deg"], saved["azimuths"])
            total = cut["body"] + sum(field for _kind, _name, field in cut["parts"])
            np.testing.assert_allclose(total, amplitude(saved)[:, index, 0], atol=1e-12)
            for kind, name, field in cut["parts"]:
                if (kind, name) in without:
                    built = amplitude(load(without[kind, name].output_path))[:, index, 0]
                    self.assertGreater(np.abs(field).max(), 1e-6)
                    np.testing.assert_allclose(total - field, built, atol=1e-12)
        with self.assertRaises(InterruptedError):
            part_cut(plan, GHZ, float(elevation), cancel_check=lambda: True)

    def test_a_nose_on_look_continues_the_looks_beside_it(self):
        """V and H can swap here with a tiny turn of the look."""
        azimuths, seen = [0.0, 0.001, 180.0, 180.001], {}
        right, nose, up = to_axis_frame(np.eye(3))
        for name, along in (("fin", up), ("flat", right), ("raised", np.sqrt(0.75) * right + 0.5 * up)):
            path, _ = fields.export_radar_grim(
                str(self.dir / (name + ".grim")), bor_result=None, frequencies_ghz=[GHZ],
                azimuths_deg=azimuths, elevations_deg=[0.0], placements=[
                    dict(delta=self.line["delta"], perimeter=np.array([[0.1 * along, 0.4 * along]]), normal=way)
                    for way in (nose, -nose)], _return_payload=True)
            field = amplitude(load(path))[:, 0, 0]
            for on, beside in ((0, 1), (2, 3)):
                np.testing.assert_allclose(field[on], field[beside], atol=1e-3 * np.abs(field).max(), err_msg=name)
            self.assertGreater(np.abs(field).max(axis=1).min(), 1e-4)
            seen[name] = field[0]
        # Turned upright, the line gives VV what HH was. Half way it has cross-pol.
        np.testing.assert_allclose(seen["fin"][:2], seen["flat"][1::-1], rtol=1e-6)
        self.assertGreater(abs(seen["raised"][2]), 0.1 * abs(seen["raised"][0] - seen["raised"][1]))

    def test_a_whole_cut_is_read_as_the_whole_file_is(self):
        with np.load(self.base) as data:
            stored = {key: data[key] for key in data.files}
        for order in "CF":
            path = self.dir / f"order_{order}.grim"
            with open(path, "wb") as stream:
                np.savez_compressed(stream, **{key: np.array(value, order=order) for key, value in stored.items()})
            whole = fields._load_grim(str(path))
            for index, elevation in enumerate(whole["elevations"]):
                cut = fields._load_grim_sample(str(path), GHZ, None, float(elevation))
                np.testing.assert_array_equal(cut["azimuths"], whole["azimuths"])
                np.testing.assert_array_equal(cut["_amp"][:, 0, 0], whole["_amp"][:, index, 0])


    def test_what_changed_after_the_check_is_not_built(self):
        plan = self.plan(self.base, "edited.grim")
        write_line_response(self.dir / "seam.grim", [0.0, 90.0, 180.0], [GHZ], np.ones((3, 1)), np.ones((3, 1)))
        with self.assertRaisesRegex(RuntimeError, "changed"):
            workflow.execute_feature_assembly(plan)
        self.assertFalse((self.dir / "edited.grim").exists())

    def test_a_canceled_build_leaves_no_files(self):
        plan = self.plan(self.base, "kept.grim")
        messages = []
        with self.assertRaises(InterruptedError):
            workflow.execute_feature_assembly(
                plan, cancel_check=lambda: any("GHz" in text for text in messages),
                progress_callback=lambda done, total, text: messages.append(text))
        self.assertTrue(messages)
        self.assertEqual([path.name for path in self.dir.glob("*kept*.grim")], [])


class RoundBodies(BuildFiles):
    """A round body without a gap around it and with one, as GHOST saves them."""

    TUBE = [(0.0, 0.5), (0.1, 0.3), (0.1, -0.5), (0.0, -0.5)]
    GAP = [(0.1, 0.02), (0.09, 0.02), (0.09, 0.0), (0.1, 0.0)]
    AZIMUTHS, ELEVATIONS = tuple(np.arange(0.0, 360.0, 30.0)), (-20.0, 0.0, 20.0)

    def setUp(self):
        super().setUp()
        self.notched = [*self.TUBE[:2], *self.GAP, *self.TUBE[2:]]
        self.round("tube.grim", self.TUBE)
        self.round("notched.grim", self.notched, 0.02)
        write_stl(self.dir / "tube.stl", revolved(self.TUBE) @ CAD2AXIS)

    def round(self, name, outline, gap=0.0, *, nose=0.0, elevations=ELEVATIONS, frequency=GHZ):
        """A round body as GHOST saves it, with an invented response of both channels."""
        looks = fields.radar_grid_aspects(self.AZIMUTHS, elevations, nose, 0.0)
        angle = np.radians(looks)
        solved = dict(theta_deg=looks, amp_vv=0.3 * np.sin(angle) + 0.1j + gap * np.exp(1j * angle),
                      amp_hh=0.2 - 0.1j * np.cos(angle) + gap * np.cos(3.0 * angle))
        return Path(fields.save_monostatic_grim(
            {frequency: solved}, np.array(outline), str(self.dir / name),
            azimuths_deg=self.AZIMUTHS, elevations_deg=elevations, axis_az_deg=nose))


class RingGaps(RoundBodies):
    """A gap around a round body: the difference of two solved bodies, on the body's skin."""

    def setUp(self):
        super().setUp()
        self.ring = self.pair("notched.grim", "tube.grim")

    def pair(self, with_gap, without_gap, **options):
        return {"name": "Joint", "with_gap": str(self.dir / with_gap),
                "without_gap": str(self.dir / without_gap), **options}

    def ringed(self, body="tube.grim", *rings, **options):
        return self.plan(self.dir / body, rings=rings or (self.ring,), **{**dict(
            surface_mesh=None, shadow=False, line_locations_csv=None, line_datasets={}), **options})

    def test_the_vehicle_is_the_body_with_the_gap(self):
        plan = self.ringed()
        self.assertEqual(len(plan.validation_warnings), 0, plan.validation_warnings)
        path, = plan.ring_paths_cad_m["Joint"]
        np.testing.assert_allclose(np.hypot(path[:, 0], path[:, 2]), 0.1, atol=1e-12)
        np.testing.assert_allclose(path[:, 1], 0.01, atol=1e-12)
        added = amplitude(self.features(plan))
        saved, wanted = load(plan.output_path), load(self.dir / "notched.grim")
        self.assertGreater(np.abs(added).max(), 0.01)
        np.testing.assert_allclose(amplitude(saved), amplitude(wanted), atol=1e-12)
        for index, elevation in enumerate(self.ELEVATIONS):
            cut = part_cut(plan, GHZ, elevation)
            (kind, name, field), = cut["parts"]
            self.assertEqual((kind, name), ("ring", "Joint"))
            np.testing.assert_allclose(field, added[:, index, 0], atol=1e-12)
            sample = ContributionInspector().evaluate(plan, GHZ, 60.0, elevation)
            self.assertEqual(sample["labels"][-1], "Gap Joint")
            np.testing.assert_allclose(sample["fields"][-1], added[2, index, 0], atol=1e-12)

    def test_the_gap_lies_on_a_body_from_a_mesh(self):
        """Any body with its nose elsewhere: the same field as the files solved in that attitude."""
        self.body("other.grim", self.AZIMUTHS)
        plan = self.ringed("other.grim", surface_mesh=str(self.dir / "tube.stl"), nose_azimuth_deg=90.0)
        added = amplitude(self.features(plan))
        there = [amplitude(load(self.round(name, outline, gap, nose=90.0))) for name, outline, gap in (
            ("a.grim", self.notched, 0.02), ("b.grim", self.TUBE, 0.0))]
        np.testing.assert_allclose(added, there[0] - there[1], atol=1e-12)
        self.assertGreater(np.abs(added[..., 2]).max(), 1e-3)       # at these looks V is not along the body
        # Some of the body's looks, and a gap that is left out.
        few = self.ringed(study_azimuths_deg=(60.0,), study_elevations_deg=(20.0,))
        self.assertEqual(amplitude(self.features(few)).shape[:2], (1, 1))
        self.assertEqual(self.ringed("tube.grim", {**self.ring, "enabled": False}).ring_paths_cad_m, {})

    def test_a_moved_body_is_refused(self):
        """The gap is read from the bodies' own solutions, which stay about the first origin."""
        for name in ("tube", "notched"):
            self.moved(f"{name}.grim", f"{name}_moved.grim", x=0.05)
        for ring in (self.ring, self.pair("notched_moved.grim", "tube_moved.grim")):
            with self.assertRaisesRegex(ValueError, "^tube_moved.grim was moved with Phase Center, but a gap around the "
                                                    "body stays.*from before the move, and move the finished vehicle"):
                self.ringed("tube_moved.grim", ring)
        # A pair that was moved counts as solved.
        plan = self.ringed("tube.grim", self.pair("notched_moved.grim", "tube_moved.grim"))
        self.features(plan)
        np.testing.assert_allclose(amplitude(load(plan.output_path)), amplitude(load(self.dir / "notched.grim")), atol=1e-12)

    def test_a_shallow_gap_beside_a_deep_one(self):
        """The body has the shallow one already, so the pair with both would add it again."""
        shallow = [(0.1, -0.28), (0.0995, -0.28), (0.0995, -0.3), (0.1, -0.3)]
        self.round("both.grim", [*self.notched[:-2], *shallow, *self.notched[-2:]], 0.05)
        self.round("shallow.grim", [*self.TUBE[:2], *shallow, *self.TUBE[2:]], 0.03)
        both = self.pair("both.grim", "tube.grim")
        self.assertEqual(len(self.ringed("tube.grim", both).ring_paths_cad_m["Joint"]), 2)
        for body in ("shallow.grim", "notched.grim"):
            with self.subTest(body), self.assertRaisesRegex(ValueError, "already in the shape of the body.* count twice"):
                self.ringed(body, both)
        self.assertEqual(len(self.ringed("shallow.grim", self.pair("both.grim", "shallow.grim")).ring_paths_cad_m), 1)
        # A nose that is drawn with other points is no gap.
        nose = lambda count: [(0.1 * np.sin(turn), 0.3 + 0.2 * np.cos(turn)) for turn in np.linspace(0.0, np.pi / 2, count)]
        gaps = gap_places(np.array([*nose(40), *self.notched[2:]]), np.array([*nose(33), *self.TUBE[2:]]))
        self.assertEqual([round(gap["depth"], 6) for gap in gaps], [0.01])

    def test_a_shallow_gap_without_a_sharp_corner(self):
        """It goes in and out again, however slowly. A curve that is drawn with other points does not."""
        ramps = [(0.1, -0.26), (0.0995, -0.27), (0.0995, -0.3), (0.1, -0.31)]
        self.round("both.grim", [*self.notched[:-2], *ramps, *self.notched[-2:]], 0.05)
        self.round("shallow.grim", [*self.TUBE[:2], *ramps, *self.TUBE[2:]], 0.03)
        with self.assertRaisesRegex(ValueError, "already in the shape of the body.* count twice"):
            self.ringed("shallow.grim", self.pair("both.grim", "tube.grim"))

        def skin(height):       # a rounded nose, a tube, a flare and a tail that narrows
            return np.where(height > 1.6, 0.1 * np.sqrt(np.maximum(1.0 - ((height - 1.6) / 0.4)**2, 0.0)), np.where(
                height > 0.8, 0.1, np.where(height > 0.4, 0.1 + 0.15 * (0.8 - height),
                                            0.13 + 0.03 * np.cos(np.pi * (0.4 - height) / 0.4))))

        def drawn(count, *changes):
            heights = np.unique(np.concatenate([1.6 + 0.4 * np.sin(np.linspace(0.0, np.pi / 2, count)), np.linspace(
                0.0, 0.4, count), [0.8]]))
            for change in changes:
                heights = np.concatenate([heights[(heights < change[0, 0]) | (heights > change[-1, 0])], change[:, 0]])
            heights = np.sort(heights)[::-1]
            off = sum((np.interp(heights, *change.T, left=0.0, right=0.0) for change in changes), np.zeros(len(heights)))
            return np.concatenate([[[0.0, 2.0]], np.stack([skin(heights) + off, heights], axis=1)[1:], [[0.0, 0.0]]])

        deep = np.array([(1.2, 0.0), (1.2 + 1e-9, -0.01), (1.22, -0.01), (1.22 + 1e-9, 0.0)])
        for count, other in ((60, 60), (60, 47), (60, 200)):
            clean = drawn(other)
            self.assertEqual(len(gap_places(drawn(count, deep), clean)), 1, (count, other))
            for middle in (1.8, 1.58, 0.83, 0.6, 0.3):
                for depth in (-0.0009, 0.0004):
                    for wide, shape in ((0.02, [(-1, 0), (0, 1), (1, 0)]), (0.04, [(-1, 0), (-0.5, 1), (0.5, 1), (1, 0)]), (
                            0.03, [(turn / np.pi, (1.0 + np.cos(turn)) / 2.0) for turn in np.linspace(-np.pi, np.pi, 17)])):
                        change = np.array([(middle + wide / 2.0 * along, depth * share) for along, share in shape])
                        with self.subTest(count=count, other=other, middle=middle, depth=depth, points=len(shape)):
                            found = gap_places(drawn(count, deep, change), clean)
                            self.assertEqual(len(found), 2)
                            shallow = min(found, key=lambda gap: gap["depth"])
                            self.assertAlmostEqual(shallow["deepest"][1], middle, delta=wide / 2.0)

    def test_a_wide_shallow_gap_that_ends_where_a_flare_begins(self):
        """Beside a deep one, and whether or not the other outline has a point in it."""
        front, deep = [(0.0, 0.5), (0.1, 0.5)], [(0.1, 0.2), (0.09, 0.19), (0.1, 0.18)]
        shallow = [(0.1, 0.02), (0.0995, 0.0), (0.1, -0.02)]
        for before in (0.0001, 0.001, 0.005, 0.015):
            tail = [(0.1, -0.02 - before), (0.12, -0.05), (0.12, -0.5), (0.0, -0.5)]
            for between in ([], [(0.1, -0.01)], [(0.1, 0.0)], [(0.1, 0.01)]):
                with self.subTest(before=before, between=between):
                    gaps = gap_places(np.array([*front, *deep, *shallow, *tail]), np.array([*front, *between, *tail]))
                    self.assertEqual([round(gap["depth"], 6) for gap in gaps], [0.01, 0.0005])

    def test_a_wide_shallow_gap_with_one_end_in_the_corner_of_a_flare(self):
        """Beside a deep one. The skin can get wider or narrower there, behind the gap or in front of it."""
        deep, shallow = [(0.1, 0.2), (0.09, 0.19), (0.1, 0.18)], [(0.1, 0.02), (0.0995, 0.0), (0.1, -0.02)]
        for far in (0.12, 0.08):
            with_gap = np.array([(0.0, 0.5), (0.1, 0.5), *deep, *shallow, (far, -0.05), (far, -0.5), (0.0, -0.5)])
            clean = np.array([(0.0, 0.5), (0.1, 0.5), (0.1, -0.02), (far, -0.05), (far, -0.5), (0.0, -0.5)])
            for name, turn in (("behind", 1), ("in front", -1)):
                with self.subTest(far=far, corner=name):
                    gaps = gap_places(with_gap[::turn] * [1, turn], clean[::turn] * [1, turn])
                    self.assertEqual(sorted(round(gap["depth"], 6) for gap in gaps), [0.0005, 0.01])

    def test_a_joint_drawn_with_few_decimals_keeps_its_two_files_apart(self):
        """An ogive on a tube, each file with points of its own to 0.1 mm or 0.001 in."""
        def drawn(count, *joint, unit):
            nose = [(0.15 * (1.0 - share**2), 0.2 + 0.7 * share) for share in np.linspace(1.0, 0.0, count)]
            path = np.array([*nose, *joint, (0.15, -0.37), (0.11, -0.4), (0.0, -0.4)])
            return np.round(path / unit) * unit

        groove = [(0.15, 0.1), (0.145, 0.1), (0.145, 0.0873), (0.15, 0.0873)]
        for unit in (1e-4, 0.0254e-3):
            for count, other in ((41, 38), (60, 47), (80, 113), (25, 90)):
                with self.subTest(unit=unit, count=count, other=other):
                    self.round("joint.grim", drawn(count, *groove, unit=unit), 0.02)
                    self.round("clean.grim", drawn(other, unit=unit))
                    names = str(self.dir / "joint.grim"), str(self.dir / "clean.grim")
                    self.assertEqual((sort_pair(names), sort_pair(names[::-1])), (names, names))
                    self.assertEqual(len(RingGap("", *names).gaps), 1)

    def test_frequencies_close_to_each_other_are_told_apart(self):
        bodies = {2.0: "first", 2.0000005: "second", 3.0: "third"}
        for wanted in (*bodies, 2.0000004):
            self.assertEqual(fields._pick_body(bodies, wanted), bodies.get(wanted, "second"))
        self.round("high.grim", self.notched, frequency=GHZ + 2e-6)
        with self.assertRaisesRegex(ValueError, "high.grim was not solved at 3 GHz"):
            self.ringed("tube.grim", self.pair("high.grim", "tube.grim"))
        self.round("tube_high.grim", self.TUBE, frequency=GHZ + 2e-6)
        with self.assertRaisesRegex(ValueError, r"notched.grim was not solved at 3\.000002 GHz"):
            self.ringed("tube_high.grim")

    def test_what_does_not_fit_is_refused(self):
        shutil.copy(self.dir / "tube.grim", self.dir / "same.grim")
        self.body("other.grim", self.AZIMUTHS)
        self.round("level.grim", self.notched, elevations=(0.0,))
        self.round("high.grim", self.notched, frequency=2.0 * GHZ)
        self.round("fat.grim", 1.05 * np.array(self.notched))
        self.round("thin.grim", 1.05 * np.array(self.TUBE))
        mesh = dict(surface_mesh=str(self.dir / "tube.stl"))
        for body, ring, options, said in (
                ("tube.grim", self.pair("same.grim", "tube.grim"), {}, "hold the same outline"),
                ("tube.grim", self.pair("other.grim", "tube.grim"), {}, "other.grim is not a round body from GHOST"),
                ("tube.grim", self.pair("level.grim", "tube.grim"), {}, "level.grim was not solved at .* angles from \\+y"),
                ("tube.grim", self.pair("high.grim", "tube.grim"), {}, "high.grim was not solved at 3 GHz"),
                ("tube.grim", self.pair("fat.grim", "thin.grim"), {}, "lies 0.197 in off the skin of the body"),
                ("tube.grim", self.pair("tube.grim", "notched.grim"), {}, "Swap the two files"),
                ("notched.grim", self.ring, {}, "already in the shape of the body"),
                ("other.grim", self.pair("fat.grim", "thin.grim"), mesh, "off the skin of the body"),
                ("tube.grim", {**self.ring, "without_gap": ""}, {}, "choose the file without the gap"),
                ("tube.grim", self.pair("gone.grim", "tube.grim"), {}, "the file with the gap was not found")):
            with self.subTest(said), self.assertRaisesRegex((ValueError, FileNotFoundError), said):
                self.ringed(body, ring, **options)
        with self.assertRaisesRegex(ValueError, "Gap names must be unique: Joint"):
            self.ringed("tube.grim", self.ring, self.ring)
        with self.assertRaisesRegex(ValueError, "aliases a file of a gap"):
            self.ringed(name="notched.grim")
        # A mesh with the gap may still belong to a response without it.
        write_stl(self.dir / "notched.stl", revolved(self.notched) @ CAD2AXIS)
        said = str(self.ringed("other.grim", surface_mesh=str(self.dir / "notched.stl")).validation_warnings)
        self.assertIn("already in the shape of the body", said)
        self.assertIn("not checked that gap 'Joint' lies on", str(self.ringed("other.grim").validation_warnings))


class SolvedPieces(RoundBodies):
    """A part solved in 3-D where it is, such as an inlet: one response, already subtracted."""

    BARE = dict(surface_mesh=None, shadow=False, line_locations_csv=None, line_datasets={}, nose_azimuth_deg=0.0)

    def setUp(self):
        super().setUp()
        self.silent(self.body("body.grim", self.AZIMUTHS))
        self.line = {**self.line, "perimeter": 0.7 * self.line["perimeter"] - [0.0, 0.5, 0.0]}
        self.inlet = self.silent(self.body("inlet.grim", self.AZIMUTHS))
        self.added = amplitude(load(self.inlet))
        # As Plotting marks one response less another.
        self.write_in("inlet.grim", coherent_sample_qa_json=json.dumps({"operation": "coherent-subtract"}))

    def write_in(self, name, **entries):
        with np.load(self.dir / name, allow_pickle=False) as data:
            payload = {**data, **entries}
        with open(self.dir / name, "wb") as stream:
            np.savez(stream, **payload)

    def with_piece(self, response="inlet.grim", body="body.grim", name="Inlet", **options):
        for old in self.dir.glob("vehicle*.grim"):
            old.unlink()
        return self.plan(self.dir / body, **{**self.BARE, "pieces": (
            dict(name=name, response=str(self.dir / response)),), **options})

    def test_it_is_added_as_it_is(self):
        plan = self.with_piece()
        self.assertEqual(len(plan.validation_warnings), 0, plan.validation_warnings)
        np.testing.assert_allclose(amplitude(self.features(plan)), self.added, atol=1e-12)
        saved = load(plan.output_path)
        np.testing.assert_allclose(amplitude(saved), amplitude(load(self.dir / "body.grim")) + self.added, atol=1e-12)
        record, = plan.feature_provenance["pieces"]
        self.assertEqual((record["part"], record["stated_as_difference"]), ("Inlet", True))
        self.assertEqual(len(record["response"]["sha256"]), 64)
        for index, elevation in enumerate(self.ELEVATIONS):
            (kind, name, field), = part_cut(plan, GHZ, elevation)["parts"]
            self.assertEqual((kind, name), ("piece", "Inlet"))
            np.testing.assert_allclose(field, self.added[:, index, 0], atol=1e-12)
            sample = ContributionInspector().evaluate(plan, GHZ, 60.0, elevation)
            self.assertEqual(sample["labels"][-1], "Part Inlet")
            np.testing.assert_allclose(sample["fields"][-1], self.added[2, index, 0], atol=1e-12)
        # Beside every other kind of part it adds the same, and it can be left out.
        parts = dict(surface_mesh=str(self.dir / "box.stl"), line_locations_csv=str(self.dir / "lines.csv"),
                     line_datasets={"seam": str(self.dir / "seam.grim")})
        both = amplitude(self.features(self.with_piece(**parts)))
        alone = amplitude(self.features(self.with_piece(**{**parts, "pieces": (
            dict(name="Inlet", response="gone.grim", enabled=False),)})))
        np.testing.assert_allclose(both - alone, self.added, atol=1e-12)

    def test_the_same_piece_in_other_files(self):
        """Another direction of V, another order, another numbering, and more than the body has."""
        def other_order(payload):
            for key in ("rcs_amp_real", "rcs_amp_imag", "rcs_power", "rcs_phase"):
                payload[key] = np.roll(payload[key], 6, axis=0)[..., ::-1]
            payload["azimuths"] = np.roll(payload["azimuths"], 6) - np.repeat([360.0, 0.0], 6)
            payload["polarizations"] = payload["polarizations"][::-1]

        def only_hv(payload):
            payload["polarizations"] = np.array(["VV", "HH", "HV"])

        self.rewrite(self.inlet, "conic.grim", as_conic)
        self.rewrite(self.inlet, "order.grim", other_order)
        self.rewrite(self.inlet, "hv.grim", only_hv)
        self.silent(self.body("finer.grim", np.arange(0.0, 360.0, 15.0), (-20.0, -10.0, 0.0, 10.0, 20.0)))
        for nose in (0.0, 90.0):
            for name in ("conic.grim", "order.grim", "hv.grim", "finer.grim"):
                with self.subTest(name, nose=nose):
                    plan = self.with_piece(name, nose_azimuth_deg=nose)
                    np.testing.assert_allclose(amplitude(self.features(plan)), self.added, atol=1e-12)
        few = dict(study_azimuths_deg=(60.0, 330.0), study_elevations_deg=(20.0,))
        np.testing.assert_allclose(amplitude(self.features(self.with_piece("order.grim", **few))),
                                   self.added[[2, 11]][:, [2]], atol=1e-12)

    def test_the_two_ends_of_a_full_turn_are_one_look(self):
        def closed(share):
            def rewrite(payload):
                for key in ("rcs_amp_real", "rcs_amp_imag", "rcs_power", "rcs_phase"):
                    payload[key] = np.concatenate([payload[key], payload[key][:1]])
                payload["azimuths"] = np.append(payload["azimuths"], 360.0)
                payload["rcs_amp_real"][-1] *= share
                payload["rcs_amp_imag"][-1] *= share
                payload["rcs_power"][-1] *= share**2
            return rewrite

        self.rewrite(self.inlet, "closed.grim", closed(1.0))
        self.rewrite(self.inlet, "torn.grim", closed(1.5))
        np.testing.assert_allclose(amplitude(self.features(self.with_piece("closed.grim"))), self.added, atol=1e-12)
        with self.assertRaisesRegex(ValueError, "torn.grim holds different fields at azimuths 0 and 360 deg, which are the same"):
            self.with_piece("torn.grim")

        def weak(payload):      # at another frequency, where the field is a thousandth of this one's
            torn = dict(payload)
            closed(1.0)(payload), closed(1.5)(torn)
            for key, scale in (("rcs_amp_real", 1e-3), ("rcs_amp_imag", 1e-3), ("rcs_power", 1e-6), ("rcs_phase", 1.0)):
                payload[key] = np.concatenate([payload[key], scale * torn[key]], axis=2)
            payload["frequencies"] = np.append(payload["frequencies"], 2.0 * GHZ)

        self.rewrite(self.inlet, "weak.grim", weak)
        with self.assertRaisesRegex(ValueError, "weak.grim holds different fields at azimuths 0 and 360 deg"):
            Piece("Inlet", self.dir / "weak.grim")

    def test_a_piece_that_phase_center_moved(self):
        """Solved about another origin than the body, and moved to that of the body."""
        self.moved("inlet.grim", "away.grim", x=-0.03, z=0.02)
        self.rewrite(self.dir / "away.grim", "off.grim", lambda payload: (
            payload.pop("phase_center_translation_json"),
            payload.update(phase_reference=load(self.inlet)["phase_reference"])))
        self.moved("off.grim", "fixed.grim", x=0.03, z=-0.02)
        off, fixed = (self.with_piece(name) for name in ("off.grim", "fixed.grim"))
        # In the vehicle's axes: the nose is at azimuth 0 of the files.
        self.assertEqual([str(text) for text in fixed.validation_warnings if "moved" in text], [
            "fixed.grim was moved by (0, 1.181, -0.7874) inches with Phase Center, in the vehicle's axes. "
            "Its origin is now there."])
        self.assertNotIn("moved", str(off.validation_warnings))
        self.assertNotIn("does not state", str(fixed.validation_warnings))
        np.testing.assert_allclose(amplitude(self.features(fixed)), self.added, atol=1e-6)
        wrong = amplitude(self.features(self.with_piece("off.grim")))
        self.assertGreater(np.abs(wrong - self.added).max(), 0.1 * np.abs(self.added).max())

    def test_a_piece_that_leaves_its_conventions_unsaid(self):
        """It is used like a body that does, and the build says so."""
        conventions = ("phase_reference", "amplitude_convention", "complex_field_domain")
        for name, unsaid in (("silent.grim", conventions), ("amplitude.grim", conventions[1:2])):
            with np.load(self.inlet, allow_pickle=False) as data, open(self.dir / name, "wb") as stream:
                np.savez(stream, **{key: data[key] for key in data.files if key not in unsaid})
        plan = self.with_piece("silent.grim")
        said, = (text for text in plan.validation_warnings if "does not state" in text)
        self.assertRegex(said, "^silent.grim does not state its phase origin, amplitude convention, kind of field. "
                               ".*If its solver used others, Inlet is added in the wrong place or with the wrong phase")
        self.assertNotIn(said, plan.record_notes)       # to check
        np.testing.assert_allclose(amplitude(self.features(plan)), self.added, atol=1e-12)
        # The kind of field says what the amplitude is.
        self.assertNotIn("does not state", str(self.with_piece("amplitude.grim").validation_warnings))
        # Phase Center has no text to put its remark after, but keeps a record.
        self.moved("silent.grim", "moved.grim", x=0.0254)
        self.assertIn("moved.grim was moved by (0, 1, 0) inches", str(self.with_piece("moved.grim").validation_warnings))

    def test_a_piece_without_cross_pol(self):
        def two_channels(payload):
            for key in ("rcs_amp_real", "rcs_amp_imag", "rcs_power", "rcs_phase"):
                payload[key] = payload[key][..., :2]
            payload["polarizations"] = payload["polarizations"][:2]

        self.rewrite(self.inlet, "two.grim", two_channels)
        plan = self.with_piece("two.grim", nose_azimuth_deg=90.0)
        self.assertIn("two.grim holds VV and HH only, so Inlet adds no cross-pol", str(plan.validation_warnings))
        added = amplitude(self.features(plan))
        np.testing.assert_allclose(added[..., :2], self.added[..., :2], atol=1e-12)
        self.assertLess(np.abs(added[..., 2:]).max(), 1e-15)
        # The other way around, the body stays without it and the parts keep it.
        self.rewrite(self.dir / "body.grim", "body_two.grim", two_channels)
        plan = self.with_piece(body="body_two.grim")
        self.assertIn("so the parts' cross-pol is not in the saved vehicle", str(plan.validation_warnings))
        np.testing.assert_allclose(amplitude(self.features(plan)), self.added, atol=1e-12)

    def test_the_nose_of_both_files(self):
        """A piece that records its axes is turned to the body's, and SENTRi's has those of the mesh.
        Any other is taken as it is."""
        self.round("ahead.grim", self.notched, 0.02)
        self.round("left.grim", self.notched, 0.02, nose=90.0)
        ahead, left = (self.with_piece(name, "tube.grim", nose_azimuth_deg=None) for name in ("ahead.grim", "left.grim"))
        self.assertIn("turned by -90 deg", str(left.validation_warnings))
        self.assertNotIn("turned", str(ahead.validation_warnings))
        added = amplitude(self.features(ahead))
        left = self.with_piece("left.grim", "tube.grim", nose_azimuth_deg=None)
        np.testing.assert_allclose(amplitude(self.features(left)), added, atol=1e-12)
        self.assertIn("inlet.grim does not say how it lies on the mesh, so it is taken to count azimuth as the body's",
                      str(self.with_piece(body="tube.grim", nose_azimuth_deg=None).validation_warnings))

        for name, axis in (("table.grim", "grim_elevation_waterline_zero_top_positive"),
                           ("theta.grim", "sentri_theta_top_zero")):
            units = {**json.loads(str(load(self.inlet)["units"])), "elevation_coordinate_convention": axis}
            shutil.copy(self.inlet, self.dir / name)
            self.write_in(name, source_format="SENTRi compact MHz RCS table", units=json.dumps(units))
        self.round("tube_left.grim", self.TUBE, nose=90.0)
        # GHOST's body has +y at azimuth 0, and SENTRi at 90.
        for body, turn in (("tube.grim", 3), ("tube_left.grim", 0)):
            plan = self.with_piece("table.grim", body, nose_azimuth_deg=None)
            np.testing.assert_allclose(amplitude(self.features(plan)), np.roll(self.added, -turn, axis=0), atol=1e-12)
            self.assertEqual("table.grim is taken to have the same axes as the mesh, and the body's response has "
                             "others, so it was turned by -90 deg to fit." in plan.record_notes, turn != 0)
        # Its azimuths may have been shifted since.
        self.silent("table.grim", "shifted.grim", without=("assembly_angular_coordinate_contract",))
        plan = self.with_piece("shifted.grim", "tube.grim", nose_azimuth_deg=None)
        np.testing.assert_allclose(amplitude(self.features(plan)), self.added, atol=1e-12)
        self.assertIn("If the azimuths of shifted.grim were not shifted since, Inlet is out of place: shift them by "
                      "-90 deg in Plotting", str(plan.validation_warnings))
        with self.assertRaisesRegex(ValueError, "Part 'Inlet': theta.grim: it retains unconverted SENTRi"):
            self.with_piece("theta.grim")

    def test_a_sentri_piece_on_a_body_with_a_turn(self):
        """It has the axes of the mesh, or those of a body from SENTRi, which was solved on the same model."""
        units = {**json.loads(str(load(self.inlet)["units"])),
                 "elevation_coordinate_convention": "grim_elevation_waterline_zero_top_positive"}
        table, moved = dict(source_format="SENTRi compact MHz RCS table", units=json.dumps(units)), (
            "assembly_angular_coordinate_contract",)
        self.silent("inlet.grim", "table.grim", **table)
        self.silent("inlet.grim", "table_shifted.grim", moved, **table)
        self.silent("body.grim", "sentri.grim", **table)
        self.silent("body.grim", "sentri_shifted.grim", moved, **table)
        self.round("round.grim", self.TUBE)
        for body, entered in (("body.grim", 0.0), ("sentri_shifted.grim", 0.0), ("sentri.grim", 130.0)):
            workflow.execute_feature_assembly(self.plan(
                self.dir / body, "on_" + body, nose_azimuth_deg=entered, line_locations_csv=None, line_datasets={}))
        for body, entered, turned in (
                ("body.grim", 0.0, True), ("body.grim", 90.0, False), ("sentri_shifted.grim", 0.0, True),
                ("round.grim", 0.0, True), ("round.grim", None, True), ("on_body.grim", None, True),
                ("on_sentri_shifted.grim", None, True), ("sentri.grim", None, False), ("sentri.grim", 130.0, False),
                ("on_sentri.grim", None, False), ("on_sentri.grim", 130.0, False)):
            with self.subTest(body, entered=entered):
                self.assertEqual(piece_problem(dict(name="Inlet", response="table.grim", enabled=True), base_dir=str(
                    self.dir), body=str(self.dir / body), nose_azimuth_deg=entered), "")
                plan = self.with_piece("table.grim", body, nose_azimuth_deg=entered)
                np.testing.assert_allclose(
                    amplitude(self.features(plan)), np.roll(self.added, -3 * turned, axis=0), atol=1e-12)
                self.assertEqual("so it was turned by -90 deg to fit" in str(plan.record_notes), turned)
                self.assertNotIn("is out of place", str(plan.validation_warnings))
        # Only one of the two was shifted in Plotting, or both come from a turned model.
        for piece, body, entered, said in (
                ("table_shifted.grim", "sentri.grim", None, True), ("table.grim", "sentri.grim", 130.0, True),
                ("table.grim", "sentri.grim", None, False)):
            self.assertEqual(f"{piece} does not say how it lies on the mesh, so it is taken to count azimuth as the "
                             "body's response does." in self.with_piece(piece, body, nose_azimuth_deg=entered).record_notes, said)

    def test_a_piece_that_still_holds_the_body(self):
        body, inlet = (load(self.dir / name) for name in ("body.grim", "inlet.grim"))
        whole = amplitude(body) + 0.3 * amplitude(inlet)

        def filled(payload):
            payload.update(rcs_amp_real=whole.real, rcs_amp_imag=whole.imag, rcs_phase=np.angle(whole),
                           rcs_power=4.0 * np.pi * np.abs(whole) ** 2)

        self.rewrite(self.inlet, "whole.grim", filled)
        self.assertIn("whole.grim looks much like the body's own response, so the body may count twice",
                      str(self.with_piece("whole.grim").validation_warnings))
        self.rewrite(self.inlet, "unsaid.grim", lambda payload: None)
        self.assertIn("unsaid.grim does not say that it is a difference",
                      str(self.with_piece("unsaid.grim").validation_warnings))
        self.rewrite(self.inlet, "empty.grim", lambda payload: payload.update({
            key: 0.0 * payload[key] for key in ("rcs_amp_real", "rcs_amp_imag", "rcs_power", "rcs_phase")}))
        self.assertIn("so Inlet adds nothing", str(self.with_piece("empty.grim").validation_warnings))

    def test_what_does_not_fit_is_refused(self):
        self.body("few.grim", self.AZIMUTHS[:-1])
        self.body("level.grim", self.AZIMUTHS, (0.0,))
        self.rewrite(self.inlet, "high.grim", lambda payload: payload.update(frequencies=np.array([2.0 * GHZ])))
        for name, said in (("few.grim", "few.grim does not hold 1 of the body's azimuths, such as 330 deg"),
                           ("level.grim", "does not hold 2 of the body's elevations, such as -20 deg"),
                           ("high.grim", "does not hold 1 of the body's frequencies, such as 3 GHz.*Checks and options"),
                           ("seam.grim", "seam.grim is a 2-D response"), ("gone.grim", "was not found")):
            with self.subTest(name), self.assertRaisesRegex((ValueError, FileNotFoundError), "Part 'Inlet': .*" + said):
                self.with_piece(name)
        self.with_piece("few.grim", study_azimuths_deg=(60.0,))
        piece = dict(name="Inlet", response=str(self.inlet))
        for pieces, said in (((piece, piece), "names of 3-D parts must be unique: Inlet"),
                             ((piece, {**piece, "name": "Other"}), "'Inlet' and 'Other' hold the same response"),
                             (({**piece, "response": ""},), "choose its response")):
            with self.subTest(said), self.assertRaisesRegex(ValueError, said):
                self.with_piece(pieces=pieces)
        with self.assertRaisesRegex(ValueError, "aliases the response of a part"):
            self.with_piece(name="Inlet", pieces=(piece,), output_grim=str(self.inlet))


class AzimuthNumbering(BuildFiles):
    """A body may number its azimuths over any one turn."""

    def test_grid_rule(self):
        for good in ([0.0, 360.0], np.arange(-180.0, 181.0, 5.0), [350.0, 10.0], [90.0, 270.0, 449.0]):
            self.assertEqual(len(fields.validate_radar_grid(good, [0.0])[0]), len(good))
        for bad in ([], [np.nan], [10.0, 10.0], [-180.0, 180.0, 0.0, 180.0], [-10.0, 20.0, 350.0, 351.0],
                    [0.0, 400.0]):
            with self.assertRaisesRegex(ValueError, "within one turn"):
                fields.validate_radar_grid(bad, [0.0])

    def test_edge_on_looks_do_not_depend_on_the_numbering(self):
        # Many of these looks lie exactly in a face, where look . normal is only
        # a rounding error. It must not switch the feature on.
        pattern = PointSampling().pattern(15.0, 15.0)
        seam = self.line["delta"]
        azimuths, elevations = np.arange(-360.0, 1.0, 15.0), [-30.0, 0.0, 20.0, 45.0]
        for normal in ([1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], [0.6, 0.8, 0]):
            normal = np.array(normal)
            along = np.cross(normal, [0.3, -0.5, 0.8])
            segment = np.array([[[0.0, 0, 0], 0.2 * along]])
            features = dict(
                point=lambda looks: fields.point_scatterer_amplitude(
                    pattern, [0.1, 0.2, 0.3], normal, looks, 10.0, roll_ref=along),
                line=lambda looks: expand_perimeter(
                    segment, seam, lambda p: np.tile(normal, (len(p), 1)), looks, GHZ,
                    grazing_taper_deg=0.0))
            for attitude in ((0, 0, 0), (20, 0, 0), (0, 0, 30), (0, 10, 0)):
                # radar_frame_basis takes each look within one turn. These differ in the last digits.
                turned = []
                for turn in (0.0, 360.0, 720.0):
                    az, el = np.meshgrid(np.deg2rad(azimuths + turn), np.deg2rad(elevations), indexing="ij")
                    turned.append(np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)],
                                           axis=-1).reshape(-1, 3) @ fields._attitude(*attitude)[0])
                np.testing.assert_allclose(
                    turned[0], fields.radar_frame_basis(azimuths, elevations, *attitude)[0], atol=1e-14)
                for name, feature in features.items():
                    with self.subTest(name, normal=normal, attitude=attitude):
                        first, *rest = (np.stack([feature(looks)[key] for key in ("F_vv", "F_hh", "F_vh")])
                                        for looks in turned)
                        self.assertGreater(np.abs(first).max(), 0.0)
                        for again in rest:
                            np.testing.assert_allclose(again, first, atol=1e-9 * np.abs(first).max())

    def test_a_look_has_one_direction_however_it_is_numbered(self):
        azimuths, elevations = np.arange(180.0, 361.0, 7.5), [-30.0, 0.0, 45.0]
        for attitude in ((0, 0, 0), (90, 0, 0), (20, 10, 30)):
            for one, other in zip(fields.radar_frame_basis(azimuths, elevations, *attitude),
                                  fields.radar_frame_basis(azimuths - 360.0, elevations, *attitude)):
                np.testing.assert_array_equal(one, other)

    def test_signed_and_unsigned_bodies_build_the_same_vehicle(self):
        looks = np.arange(0.0, 361.0, 30.0)
        plain = self.body("plain.grim", looks)

        def renumber(payload):
            order = np.r_[6:12, 0:7]                       # 180..330, then 0..180
            for key, value in payload.items():
                if np.ndim(value) == 4:
                    payload[key] = value[order]
            payload["azimuths"] = np.arange(-180.0, 181.0, 30.0)

        signed = self.rewrite(plain, "signed.grim", renumber)
        built = {}
        for name, body in (("plain", plain), ("signed", signed)):
            plan = self.plan(body, name + "_vehicle.grim", nose_azimuth_deg=20.0)
            workflow.execute_feature_assembly(plan)
            built[name] = load(plan.output_path)
            added = amplitude(load(plan.features_only_output_path))
            self.assertGreater(np.abs(added).max(), 1e-4)
        np.testing.assert_array_equal(built["signed"]["azimuths"], np.arange(-180.0, 181.0, 30.0))
        np.testing.assert_allclose(amplitude(built["signed"]),
                                   amplitude(built["plain"])[np.r_[6:12, 0:7]], atol=1e-12)

        # Study samples may use either numbering; the output keeps the body's.
        plan = self.plan(signed, "study.grim", nose_azimuth_deg=20.0, study_azimuths_deg=(30.0, 210.0, 330.0))
        workflow.execute_feature_assembly(plan)
        study = load(plan.output_path)
        np.testing.assert_array_equal(study["azimuths"], [-150.0, -30.0, 30.0])
        np.testing.assert_allclose(amplitude(study), amplitude(built["plain"])[[7, 11, 1]], atol=1e-12)
        with self.assertRaisesRegex(ValueError, "95 is not stored .*-180 to 180"):
            self.plan(signed, study_azimuths_deg=(30.0, 95.0))


class PointSampling(BuildFiles):
    """A point response that is too coarse to interpolate must say so."""

    def pattern(self, step_az, step_el, radius=0.02, frequency=10.0):
        return handed_point_response(step_az, step_el, radius, frequency, height=radius)

    def test_estimate_bounds_the_real_interpolation_error(self):
        looks = np.random.default_rng(1).normal(size=(4000, 3))
        looks[:, 2] = np.abs(looks[:, 2])

        def placed(pattern):
            return np.stack(list(fields.point_scatterer_amplitude(
                pattern, np.zeros(3), [0, 0, 1.0], looks, 10.0, roll_ref=[1.0, 0, 0]).values()))

        exact = placed(self.pattern(0.5, 0.5))
        for steps in ((1.0, 1.0), (5.0, 5.0), (6.0, 1.0), (1.0, 6.0)):
            with self.subTest(steps=steps):
                coarse = self.pattern(*steps)
                found = fields.point_pattern_sampling(coarse, 10.0, (0.0, 90.0))
                estimate = found["azimuth_error"] + found["elevation_error"]
                real = np.abs(placed(coarse) - exact).max() / np.abs(exact).max()
                self.assertGreater(estimate, 0.8 * real)
                self.assertLess(estimate, 3.0 * real + 1e-3)
                worse = "azimuth_error" if steps[0] > steps[1] else "elevation_error"
                if steps[0] != steps[1]:
                    self.assertGreater(found[worse], 0.8 * estimate)
        # Looks that stay on a stored elevation are not interpolated in elevation.
        self.assertEqual(fields.point_pattern_sampling(coarse, 10.0, (0.0, 0.0))["elevation_error"], 0.0)

    def test_advisory(self):
        def advisory(steps, elevations=(0.0, 90.0), **options):
            return workflow.point_sampling_advisory(
                self.pattern(*steps, **options), "cavity", [10.0], elevations)

        self.assertIsNone(advisory((2.0, 2.0)))
        self.assertRegex(advisory((10.0, 1.0)), r"'cavity'.* at 10 GHz \(10 deg in azimuth\).* near 5%")
        self.assertRegex(advisory((15.0, 15.0), radius=0.06), "25% of its peak or more")
        self.assertRegex(advisory((1.0, 90.0)), "only two elevations are stored")
        self.assertIsNone(advisory((1.0, 90.0), (0.0, 0.0)))

    def test_validation_reports_a_coarse_response_once(self):
        write_points(self.dir / "points.csv", [
            ["p1", "cavity", 0, 0.1, 0.1, 0, 0, 1, 0, 1, 0],
            ["p2", "cavity", 0, 0.3, 0.1, 0, 0, 1, 0, 1, 0]])
        for step, count in ((20.0, 1), (2.0, 0)):
            response = self.dir / f"cavity{step:g}.grim"
            write_point_response(response, self.pattern(
                step, step if step < 10 else 15.0, radius=0.05, frequency=GHZ))
            plan = self.plan(self.body("body.grim", np.arange(-180.0, 181.0, 45.0)),
                             line_locations_csv=None, line_datasets={},
                             point_locations_csv=str(self.dir / "points.csv"),
                             point_datasets={"cavity": str(response)})
            coarse = [text for text in plan.validation_warnings if "too far apart" in text]
            self.assertEqual(len(coarse), count, coarse)


class PlacedParts(BuildFiles):
    """A 3-D part that was solved once by itself and stands at the points of a CSV."""

    AZIMUTHS, ELEVATIONS = np.arange(0.0, 360.0, 20.0), (-20.0, 0.0, 25.0, 60.0)

    def built(self, text, triangles, response="latch.grim", shadow=False, **options):
        """What the points of a CSV add to a body with this skin, and the plan."""
        (self.dir / "latches.csv").write_text(text)
        laid = lay_points(read_points(self.dir / "latches.csv"), Skin(TriangleSurface(triangles)), scale=1.0, limit=1e-3)
        self.assertEqual(check_points(laid, 1e-6, "meters")[1], True)
        names = [f"latch{number}" for number in range(len(laid.points))]
        write_points(self.dir / "points.csv", point_rows(laid, "latch", names, scale=1.0))
        write_stl(self.dir / "skin.stl", triangles)
        plan = self.plan(self.body("body.grim", self.AZIMUTHS, self.ELEVATIONS), shadow=shadow,
                         surface_mesh=str(self.dir / "skin.stl"), line_locations_csv=None, line_datasets={}, nose_azimuth_deg=90.0,
                         point_locations_csv=str(self.dir / "points.csv"),
                         point_datasets={"latch": str(self.dir / response)}, **options)
        return amplitude(self.features(plan))[:, :, 0], plan

    def test_a_round_part_that_ghost_solved_lying_down_is_stood_up(self):
        """From any sweep that goes from its axis to 90 degrees off it, and only if the user says so."""
        level = np.arange(0.0, 91.0, 5.0)
        write_round_part(self.dir / "upright.grim", np.arange(0.0, 360.0, 30.0), level, axis_el=90.0)
        upright = amplitude(load(self.dir / "upright.grim"))
        self.assertGreater(np.abs(upright[0, :, 0, 0] - upright[0, :, 0, 1]).max(), 0.01)
        around = np.arange(0.0, 360.0, 5.0)
        for name, azimuths, elevations in (
                ("sweep", level, [0.0]), ("half", np.arange(-90.0, 91.0, 5.0), [0.0]), ("circle", around, [0.0]),
                ("upward", [0.0], level), ("grid", around, [0.0, 30.0, 60.0, 90.0])):
            path = write_round_part(self.dir / f"{name}.grim", azimuths, elevations)
            with self.subTest(name):
                stood = load_placed_response(path, stand_up=True)
                kept = stood.elevations >= 0.0
                np.testing.assert_allclose(stood.elevations[kept], level)
                np.testing.assert_allclose(stood.amplitude[0][kept], upright[0], atol=1e-12)
                self.assertEqual((stood.azimuths[0], stood.azimuths[-1]), (0.0, 360.0))
                self.assertIn("on its side", response_traits(path))
        # What it adds to a body is what the upright solution adds. Left alone, it lies on the body.
        text, setting = "x,y,z\n0.05,0.2,0.1\n", {"latch": {"stand_up": True}}
        write_latch(self.dir / "latch.grim", around, level, np.repeat(upright[:1, :, 0], len(around), axis=0))
        wanted, plan = self.built(text, box())
        self.assertNotIn("lying on its side", str(plan.validation_warnings))
        stood, plan = self.built(text, box(), "sweep.grim", point_response_settings=setting)
        np.testing.assert_allclose(stood, wanted, atol=1e-7)
        self.assertIn("GHOST solved sweep.grim lying on its side. It is stood up.", plan.record_notes)
        self.assertEqual(plan.point_records[0]["response_settings"], {"one_sided": True, "stand_up": True})
        lying, plan = self.built(text, box(), "grid.grim")
        self.assertGreater(np.abs(lying - wanted).max(), 0.3 * np.abs(wanted).max())
        self.assertIn("GHOST solved grid.grim lying on its side. It is placed that way.", plan.record_notes)
        # Plotting's difference still knows how it lies, a turned one and a vehicle on a round body don't.
        whole = RcsGrid.load(self.dir / "sweep.grim")
        whole.coherent_subtract(RcsGrid.load(write_round_part(self.dir / "less.grim", level, [0.0], lambda angle: (
            0.001 * angle + 0.01, 0.01 - 0.001 * angle)))).save(str(self.dir / "difference.grim"))
        self.assertIn("on its side", response_traits(self.dir / "difference.grim"))
        load_placed_response(self.dir / "difference.grim", stand_up=True)
        for name, change in (("turned", lambda payload: payload.pop("assembly_angular_coordinate_contract")),
                             ("vehicle", lambda payload: payload.update(feature_provenance_json="[]"))):
            self.rewrite(self.dir / "sweep.grim", f"{name}.grim", change)
            self.assertNotIn("on its side", response_traits(self.dir / f"{name}.grim"))

    def test_a_fastener_from_ghost_stands_already(self):
        """GHOST's own run for a fastener in a flat skin gives a file that needs nothing but its points."""
        level = np.arange(0.0, 91.0, 5.0)
        vv, hh = bolt(level)
        fields.save_fastener_grim({GHZ: dict(theta_deg=level, amp_vv=vv, amp_hh=hh)}, str(self.dir / "latch.grim"))
        self.assertEqual(response_traits(self.dir / "latch.grim"), {"3-D", "own axes"})
        placed = load_placed_response(self.dir / "latch.grim")
        stood = load_placed_response(write_round_part(self.dir / "sweep.grim", level, [0.0]), stand_up=True)
        np.testing.assert_allclose(placed.elevations, level)
        np.testing.assert_allclose(placed.amplitude[0], stood.amplitude[0][stood.elevations >= 0.0], atol=1e-12)
        _, plan = self.built("x,y,z\n0.05,0.2,0.1\n", box())
        self.assertNotIn("lying on its side", " ".join([str(plan.validation_warnings), *plan.record_notes]))
        with self.assertRaisesRegex(ValueError, "Uncheck Stand it up"):
            load_placed_response(self.dir / "latch.grim", stand_up=True)

    def rivets(self, impedance=0.0):
        """latch.grim as GHOST's run saves a fastener in such a skin, plain.grim without what it says of the skin."""
        level = np.arange(0.0, 91.0, 1.0)
        rise = np.sin(np.radians(level))
        body = {GHZ: dict(theta_deg=90.0 - level[::-1], amp_vv=np.full(len(level), 0.02), amp_hh=-0.02 * rise[::-1] ** 2)}
        if impedance:
            rise = np.maximum(rise[::-1], 1e-6)             # a coating takes this much of the field on the way in, and out
            body[GHZ]["amp_vv"] = 0.02 * (rise / (rise + impedance)) ** 2
            body[GHZ]["amp_hh"] = -0.02 * (rise / (1.0 + impedance * rise)) ** 2
        body[GHZ]["amp_hh"][0] = body[GHZ]["amp_vv"][0]     # straight at it V and H are one
        fields.save_fastener_grim(body, str(self.dir / "latch.grim"), skin_impedances={
            GHZ: [[impedance, impedance]] * len(ELEVATIONS)})
        fields.save_fastener_grim(body, str(self.dir / "plain.grim"))

    def test_a_fastener_from_a_flat_skin_follows_a_round_one(self):
        """Copies around a tube, seen square to it: the tube's exact field, in and out. Each half has a mirror image."""
        self.rivets()
        radius, tall = 0.06, np.linspace(-0.5, 0.5, 9)
        turn = np.linspace(0.0, 2.0 * np.pi, 73)
        ring = radius * np.stack([np.cos(turn), 0.0 * turn, np.sin(turn)], axis=1)
        tube = []
        for low, high in zip(tall, tall[1:]):
            a, b = ring + [0.0, low, 0.0], ring + [0.0, high, 0.0]
            tube += [np.stack([a[1:], a[:-1], b[:-1]], axis=1), np.stack([a[1:], b[:-1], b[1:]], axis=1)]
        for end, order in ((tall[0], (0, 1, 2)), (tall[-1], (0, 2, 1))):
            flat = ring + [0.0, end, 0.0]
            tube.append(np.stack([np.broadcast_to([0.0, end, 0.0], flat[1:].shape), flat[:-1], flat[1:]], axis=1)[:, order])
        tube = np.concatenate(tube)
        if np.einsum("ij,ij->", tube[:, 0], np.cross(tube[:, 1], tube[:, 2])) < 0.0:
            tube = tube[:, ::-1]
        place = np.radians(2.5)                             # in the middle of a flat piece
        self.AZIMUTHS, self.ELEVATIONS = [0.0, 180.0], np.arange(-90.0, 91.0, 2.5)
        flat = radius * np.cos(place)
        text = "x,y,z,roll_x,roll_y,roll_z\n" + ",".join(map(repr, (
            float(flat * np.cos(place)), 0.0, float(flat * np.sin(place)), 0.0, 1.0, 0.0))) + "\n"
        k = 2.0 * np.pi * GHZ * 1e9 / C0
        placed, plan = self.built(text, tube)
        as_solved, bare = self.built(text, tube, "plain.grim")
        note = "Corrected for the curve of the skin: latch.grim."
        self.assertIn(note, plan.record_notes)
        self.assertTrue(plan.point_records[0]["corrected_for_skin_bend"])
        self.assertNotIn("curve of the skin", " ".join(bare.record_notes))
        self.assertNotIn("corrected_for_skin_bend", bare.point_records[0])
        self.assertNotEqual(workflow.feature_assembly_plan_sha256(plan), workflow.feature_assembly_plan_sha256(bare))
        above = 90.0 - np.abs(self.ELEVATIONS - np.degrees(place))
        seen = above > -0.1
        x, turned = k * radius, np.radians(90.0 - above[seen])[:, None]
        m = np.arange(-int(x + 20), int(x + 20) + 1)
        waves = 1j ** m * np.exp(1j * m * turned)
        # The magnetic field along the tube for the plane across it, and the current for the field along it.
        hard = (waves * (jv(m, x) - hankel2(m, x) * jvp(m, x) / h2vp(m, x))).sum(axis=1)
        soft = (waves * (jvp(m, x) - h2vp(m, x) * jv(m, x) / hankel2(m, x))).sum(axis=1)
        np.testing.assert_array_less(np.abs(20.0 * np.log10(np.abs(placed[0, seen, 0]) / (0.02 * np.abs(hard) ** 2 / 4.0))), 1.5)
        np.testing.assert_array_less(np.abs(20.0 * np.log10(np.abs(placed[0, seen, 1]) / (0.02 * np.abs(soft) ** 2 / 4.0))), 1.5)
        np.testing.assert_array_equal(placed[:, ~seen], 0.0)
        self.assertGreater(20.0 * np.log10(np.abs(as_solved / placed)[0, np.abs(above - 2.5) < 1.0, 0]).min(), 4.0)
        # A mirror image, which has its own part and bends, adds what the same looks from the other side show.
        both, plan = self.built(text, tube, point_response_settings={"latch": {"mirror": "x"}})
        self.assertEqual(plan.record_notes.count(note), 1)
        np.testing.assert_allclose(both, placed + placed[::-1] * [1.0, 1.0, -1.0], atol=1e-3 * np.abs(placed).max())

    def test_a_fastener_on_a_slim_nose(self):
        """The exact field of a cone with a tube behind it, seen from the nose, and the same however the part is turned.

        Of metal, with a thin coat of paint, and with a coating that takes some of the wave.
        """
        wave, lean = C0 / (GHZ * 1e9), np.radians(15.0)
        wide = 1.27 * wave                                  # the tube's radius
        turn = np.linspace(0.0, 2.0 * np.pi, 181)
        rings = [(0.0, wide / np.tan(lean)), *((wide * f, wide / np.tan(lean) * (1.0 - f)) for f in np.linspace(0.0, 1.0, 41)[1:]),
                 *((wide, -wave * f) for f in np.linspace(0.0, 7.0, 36)[1:]), (0.0, -7.0 * wave)]
        rings = [np.stack([r * np.cos(turn), np.full(len(turn), y), r * np.sin(turn)], axis=1) for r, y in rings]
        cone = np.concatenate([np.concatenate([np.stack([a[1:], a[:-1], b[:-1]], axis=1), np.stack([a[1:], b[:-1], b[1:]], axis=1)])
                               for a, b in zip(rings, rings[1:])])
        cone = cone[np.linalg.norm(np.cross(cone[:, 1] - cone[:, 0], cone[:, 2] - cone[:, 0]), axis=1) > 1e-12 * wave ** 2]
        if np.einsum("ij,ij->", cone[:, 0], np.cross(cone[:, 1], cone[:, 2])) < 0.0:
            cone = cone[:, ::-1]
        self.AZIMUTHS, self.ELEVATIONS = [90.0], np.array([2.0, 5.0, 10.0])
        # From the currents of GHOST's round-body solver, once with the field across the skin and once with that along it.
        for impedance, exact in (
                (0.0, [[-1.51, -37.58], [-0.86, -32.94], [-1.36, -26.90]]),
                (0.03j, [[-0.43, -35.90], [-0.04, -31.71], [-1.20, -26.22]]),
                (0.1, [[-6.99, -35.15], [-6.29, -31.57], [-6.12, -26.50]])):
            with self.subTest(impedance=impedance):
                self.rivets(impedance)
                levels = []
                for turned in (0.0, 10.0, 33.0) if not impedance else (0.0,):
                    a = np.radians(turned)
                    text = "x,y,z,roll_x,roll_y,roll_z\n" + ",".join(map(repr, map(float, (
                        0.0, -wave, wide, np.sin(a), np.cos(a), 0.0)))) + "\n"
                    placed, _ = self.built(text, cone)
                    levels.append(20.0 * np.log10(np.abs(placed[0, :, :2]) / 0.02))
                    np.testing.assert_allclose(levels[-1], levels[0], atol=0.2)
                off = levels[0] - exact
                self.assertLess(np.abs(off[:, 0]).max(), 2.0, off)
                self.assertLess(np.abs(off[1:, 1]).max(), 2.0, off)     # H is weak so low above the skin

    def test_a_fastener_from_a_flat_skin_on_a_flat_one(self):
        """Along a panel nothing changes. Toward an edge close by its low looks do, as the field is weaker there."""
        self.rivets()
        self.AZIMUTHS, self.ELEVATIONS = np.arange(0.0, 360.0, 45.0), np.arange(0.0, 90.0, 7.5)
        wide, near = "x,y,z\n0,0,0.5\n", "x,y,z\n1.98,0,0.5\n"
        panel = box((40.0, 40.0, 1.0))                      # its edges are 200 wavelengths away
        flat, plan = self.built(wide, panel)
        np.testing.assert_allclose(flat[:, 1:], self.built(wide, panel, "plain.grim")[0][:, 1:], atol=1e-12)
        panel = box((4.0, 4.0, 1.0))
        edge, plan = self.built(near, panel)
        self.assertIn("Corrected for the curve of the skin: latch.grim.", plan.record_notes)
        change = np.abs(edge - self.built(near, panel, "plain.grim")[0])[:, :, :2].max(axis=2) / 0.02
        self.assertGreater(change[0, :4].min(), 0.3)        # azimuth 0 looks over the edge beside it
        self.assertLess(change[4, 1:].max(), 0.12)          # and 180 along the panel, 40 wavelengths long
        self.assertLess(change[4, 2:].max(), 1e-3)

    def test_what_a_part_needs_to_be_stood_up(self):
        write_latch(self.dir / "latch.grim")
        write_round_part(self.dir / "short.grim", np.arange(0.0, 61.0, 5.0), [0.0])
        sweep = write_round_part(self.dir / "sweep.grim", np.arange(0.0, 91.0, 5.0), [0.0])
        full = write_round_part(self.dir / "full.grim", np.arange(0.0, 360.0, 30.0), [0.0])

        def one_side(payload):
            payload["rcs_amp_real"][2] *= 1.5
            payload["rcs_power"] = (4.0 * np.pi * (payload["rcs_amp_real"] ** 2 + payload["rcs_amp_imag"] ** 2)).astype(np.float32)
            payload["rcs_phase"] = np.angle(payload["rcs_amp_real"] + 1j * payload["rcs_amp_imag"]).astype(np.float32)

        def weak(payload):      # at another frequency, where the field is a thousandth of this one's
            torn = {key: np.array(value) for key, value in payload.items()}
            one_side(torn)
            for key, scale in (("rcs_amp_real", 1e-3), ("rcs_amp_imag", 1e-3), ("rcs_power", 1e-6), ("rcs_phase", 1.0)):
                payload[key] = np.concatenate([payload[key], (scale * torn[key]).astype(payload[key].dtype)], axis=2)
            payload["frequencies"] = np.append(payload["frequencies"], 2.0 * GHZ)

        self.rewrite(full, "lopsided.grim", one_side)
        self.rewrite(full, "weak.grim", weak)
        for name, wrong in (("latch", "latch.grim doesn't say that GHOST solved it lying on its side. Uncheck Stand it up"),
                            ("short", "can't be stood up. That takes azimuths 0 to 90 deg at elevation 0"),
                            ("lopsided", "isn't of a round part"), ("weak", "isn't of a round part")):
            with self.subTest(name), self.assertRaisesRegex(ValueError, wrong):
                load_placed_response(self.dir / f"{name}.grim", stand_up=True)
        with self.assertRaisesRegex(ValueError, "azimuths 0 to 90 deg. For a part that lies on its side that isn't enough: "
                                                "check Stand it up, or solve 0 to 360 deg in even steps"):
            load_placed_response(sweep)
        with self.assertRaisesRegex(ValueError, "stand_up must be True or False"):
            self.built("x,y,z\n0,0.2,0.1\n", box(), point_response_settings={"latch": {"stand_up": "yes"}})

    def test_a_turned_part_is_as_if_it_was_solved_there(self):
        """On a slanted skin, at the angle that its CSV gives, seen from above."""
        write_latch(self.dir / "latch.grim")
        slope, heel = np.radians(35.0), np.radians(20.0)
        tilt = np.array([[np.cos(slope), 0, np.sin(slope)], [0, 1, 0], [-np.sin(slope), 0, np.cos(slope)]]) @ (
            np.array([[1, 0, 0], [0, np.cos(heel), -np.sin(heel)], [0, np.sin(heel), np.cos(heel)]]))
        skin = box() @ tilt.T
        a, e = np.meshgrid(np.radians(self.AZIMUTHS), np.radians(self.ELEVATIONS), indexing="ij")
        looks = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], axis=-1)
        for side in (1.0, -1.0):
            outward, place = tilt @ [0.0, 0.0, side], tilt @ [0.05, 0.2, 0.1 * side]
            lit = looks @ outward > 0.02
            for angle, entry in ((55.0, "55"), (250.0, "-110"), (None, "")):
                with self.subTest(angle=angle, side=side):
                    added, _plan = self.built("x,y,z,angle\n" + ",".join(map(repr, map(float, place))) + f",{entry}\n", skin)
                    if angle is None:       # along the skin, as close to the direction of the nose as it goes
                        along = np.array([0.0, 1.0, 0.0]) - outward[1] * outward
                    else:                   # along the skin, above the line that has this angle in the plan
                        level = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle)), 0.0])
                        along = np.cross([-level[1], level[0], 0.0], outward)
                        along *= np.sign(along @ level)
                    along /= np.linalg.norm(along)
                    turn = np.stack([along, np.cross(outward, along), outward], axis=1)
                    wanted = latch_field(self.AZIMUTHS, self.ELEVATIONS, turn, place)
                    self.assertGreater(np.count_nonzero(lit), 20)
                    np.testing.assert_allclose(added[lit][:, :3], wanted[lit], atol=0.01 * np.abs(wanted).max())
                    self.assertLess(np.abs(added[looks @ outward < -0.02]).max(), 1e-12)

    def test_on_round_skin_the_flat_triangles_of_the_mesh_do_not_show(self):
        """Neither in how a part is turned nor, close to its horizon, in what hides it."""
        write_latch(self.dir / "latch.grim")
        sectors = 64        # flat pieces 5.6 degrees apart
        skin = workflow.bor_shadow_triangles([[0, 0.5], [0.1, 0.5], [0.1, -0.5], [0, -0.5]],
                                             max_sag_m=0.01, normal_tolerance_deg=10.0)[0] @ CAD2AXIS
        a, e = np.meshgrid(np.radians(self.AZIMUTHS), np.radians(self.ELEVATIONS), indexing="ij")
        looks = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], axis=-1)
        close = 0
        for turn in (21.5, 71.5, 110.5, 160.5, 269.0):
            outward = np.array([np.cos(np.radians(turn)), 0.0, np.sin(np.radians(turn))])
            place = TriangleSurface(skin).nearest(0.1 * outward[None])[1][0]
            across = np.cross(outward, [0.0, 1.0, 0.0])
            wanted = latch_field(self.AZIMUTHS, self.ELEVATIONS, np.stack([[0.0, 1.0, 0.0], across, outward], axis=1), place)
            height = np.degrees(np.arcsin(looks @ outward))
            close += np.count_nonzero((height > 0.3) & (height < 180.0 / sectors))
            for shadow in (False, True):
                with self.subTest(turn=turn, shadow=shadow):
                    added, _plan = self.built("x,y,z\n" + ",".join(map(repr, map(float, place))) + "\n", skin, shadow=shadow)
                    np.testing.assert_allclose(added[height > 0.3][:, :3], wanted[height > 0.3], atol=0.01 * np.abs(wanted).max())
                    self.assertLess(np.abs(added[height < -0.3]).max(), 1e-12)
        self.assertGreater(close, 5)

    def test_a_part_seen_edge_on_reads_its_response_at_elevation_0(self):
        """On top of a flat skin all around, and on a tube from the nose and the tail."""
        write_latch(self.dir / "latch.grim")
        self.AZIMUTHS = np.arange(0.0, 360.0, 30.0)
        tube = workflow.bor_shadow_triangles([[0, 0.5], [0.1, 0.5], [0.1, -0.5], [0, -0.5]],
                                             max_sag_m=0.01, normal_tolerance_deg=10.0)[0] @ CAD2AXIS
        slanted = np.array([np.cos(np.radians(40.0)), 0.0, np.sin(np.radians(40.0))])
        for skin, outward, place, looks in (
                (box(), np.array([0.0, 0.0, 1.0]), np.array([0.05, 0.2, 0.1]), np.arange(12)),
                (tube, slanted, TriangleSurface(tube).nearest(0.1 * slanted[None])[1][0], np.array([3, 9]))):
            turn = np.stack([[0.0, 1.0, 0.0], np.cross(outward, [0.0, 1.0, 0.0]), outward], axis=1)
            wanted = latch_field(self.AZIMUTHS, [0.0], turn, place)[looks, 0]
            text = "x,y,z\n" + ",".join(map(repr, map(float, place))) + "\n"
            for shadow in (False, True):
                with self.subTest(looks=len(looks), shadow=shadow):
                    added, plan = self.built(text, skin, shadow=shadow)
                    self.assertGreater(np.abs(wanted).max(axis=1).min(), 0.0)
                    np.testing.assert_allclose(added[looks, 1, :3], wanted, atol=0.01 * np.abs(wanted).max())
        # A wall across the nose side still hides it, but not a step lower than 1/16 of a wavelength, 6 mm.
        for height, hidden in ((0.05, [1, 2, 3, 4, 5]), (0.004, [])):
            wall = box((0.4, 0.02, height)) + [0.0, 0.3, 0.1 + 0.5 * height]
            added, _plan = self.built("x,y,z\n0.0,0.2,0.1\n", np.concatenate([box(), wall]), shadow=True)
            self.assertEqual(np.flatnonzero(np.abs(added[:, 1]).max(axis=-1) == 0.0).tolist(), hidden)

    def test_how_far_below_its_skin_a_part_still_counts(self):
        rise = np.sin(np.radians([-90.0, -0.3, -0.2, 0.0, 0.2, 90.0]))
        lit, elevation = fields.response_elevations(rise)
        self.assertEqual(lit.tolist(), [False, False, True, True, True, True])
        np.testing.assert_allclose(elevation[lit], [0.0, 0.0, 0.2, 90.0], atol=1e-6)
        lit, elevation = fields.response_elevations(rise, one_sided=False)
        self.assertTrue(lit.all())
        np.testing.assert_allclose(elevation, [-90.0, -0.3, -0.2, 0.0, 0.2, 90.0], atol=1e-6)

    def test_copies_add_up_each_with_its_own_turn(self):
        write_latch(self.dir / "latch.grim")
        rows = ["0.05,0.2,0.1,0", "0.05,-0.1,0.1,135", "-0.1,0.0,0.1,"]
        alone = [self.built("x,y,z,angle\n" + row + "\n", box())[0] for row in rows]
        both, plan = self.built("x,y,z,angle\n" + "\n".join(rows) + "\n", box())
        np.testing.assert_allclose(both, sum(alone), atol=1e-12)
        self.assertEqual(len(plan.point_records), 3)

    def test_a_part_that_phase_center_moved_to_its_origin(self):
        """Solved with the skin above z = 0 and off center, it adds what it adds when solved at the origin."""
        around, level, off = np.arange(0.0, 361.0, 2.0), np.arange(0.0, 91.0, 2.0), (0.004, -0.003, 0.006)
        write_latch(self.dir / "latch.grim")
        write_latch(self.dir / "off.grim", field=latch_field(around, level, at=off))
        self.moved("off.grim", "fixed.grim", *off)
        self.moved("off.grim", "away.grim", 0.01, 0.0, 0.0)
        self.moved("away.grim", "back.grim", -0.01, 0.0, 0.0)
        text = "x,y,z,angle\n0.05,0.2,0.1,30\n-0.1,0.0,0.1,\n"
        added, said = {}, {}
        for name in ("latch", "off", "fixed", "back"):
            added[name], plan = self.built(text, box(), f"{name}.grim")
            said[name] = [note for note in plan.record_notes if "Phase Center" in note]
            self.assertEqual("Phase Center" in str(plan.validation_warnings), bool(said[name]))
        strongest = np.abs(added["latch"]).max()
        np.testing.assert_allclose(added["fixed"], added["latch"], atol=1e-6 * strongest)
        np.testing.assert_allclose(added["back"], added["off"], atol=1e-6 * strongest)
        self.assertGreater(np.abs(added["off"] - added["latch"]).max(), 0.5 * strongest)
        self.assertEqual(said, {"latch": [], "off": [], "back": [], "fixed": [
            "fixed.grim was moved by (0.1575, -0.1181, 0.2362) inches with Phase Center. Its origin is now there."]})

    def test_a_lying_part_that_phase_center_moved(self):
        """Its one sweep shows a move along its axis, x, but not one off it, which would be lost."""
        sweep, height = np.arange(0.0, 91.0, 2.0), 0.03
        write_round_part(self.dir / "bolt.grim", sweep, [0.0])
        write_round_part(self.dir / "high.grim", sweep, [0.0], lambda angle: [
            field * np.exp(4j * np.pi * GHZ * 1e9 / C0 * height * np.cos(np.radians(angle))) for field in bolt(angle)])
        wanted = load_placed_response(self.dir / "bolt.grim", stand_up=True).amplitude
        self.moved("high.grim", "along.grim", x=height)
        np.testing.assert_allclose(load_placed_response(self.dir / "along.grim", stand_up=True).amplitude, wanted, atol=1e-6)
        for name, move in (("up", dict(z=height)), ("beside", dict(y=height)), ("both", dict(x=height, z=0.001))):
            self.moved("high.grim", f"{name}.grim", **move)
            with self.subTest(name), self.assertRaisesRegex(
                    ValueError, f"{name}.grim was moved off the axis of the part with Phase Center.*enter only x there"):
                load_placed_response(self.dir / f"{name}.grim", stand_up=True)

    def test_angles_of_a_part_that_is_stood_up_are_named_as_in_its_file(self):
        """The file holds azimuths, which count from the axis of the part."""
        setting = {"latch": {"stand_up": True, "one_sided": False}}
        text = "x,y,z\n0.05,0.2,0.1\n"
        write_round_part(self.dir / "half.grim", np.arange(0.0, 91.0, 5.0), [0.0])
        with self.assertRaisesRegex(ValueError, "The response of latch holds looks up to 90 deg off the axis of the part, but the "
                                                "radar also sees it 110 deg off the axis. Solve it at azimuths 0 to 180 deg"):
            self.built(text, box(), "half.grim", point_response_settings=setting)
        write_round_part(self.dir / "whole.grim", np.arange(0.0, 181.0, 5.0), [0.0])
        self.built(text, box(), "whole.grim", point_response_settings=setting)
        lobes = lambda angle: (0.01 * np.cos(np.radians(8.0 * angle)), 0.01 * np.cos(np.radians(8.0 * angle)))
        write_round_part(self.dir / "coarse.grim", np.arange(0.0, 181.0, 10.0), [0.0], lobes)
        _added, plan = self.built(text, box(), "coarse.grim", point_response_settings=setting)
        coarse, = (note for note in plan.validation_warnings if "too far apart" in note)
        self.assertIn("(10 deg in azimuth)", coarse)
        self.assertNotIn("elevation", coarse)

    def test_a_part_at_the_tip_of_a_nose_faces_straight_ahead(self):
        """Not like one of the triangles that meet there, 72 degrees off to the side."""
        write_latch(self.dir / "latch.grim")
        turn = np.cumsum([30.0, 40.0, 20.0, 35.0, 25.0, 45.0, 30.0, 25.0, 40.0, 20.0, 30.0, 20.0])
        around = 0.1 * np.stack([np.cos(np.radians(turn)), 0.0 * turn, -np.sin(np.radians(turn))], axis=1)
        tip, base = np.array([0.0, 0.3, 0.0]), np.zeros(3)
        nose = np.array([corners for one, two in zip(around, np.roll(around, -1, axis=0))
                         for corners in ((tip, one, two), (base, two, one))])
        normal = lambda text: self.built(text, nose)[1].point_placements[0]["aperture_normal"]
        off = lambda facing: np.degrees(np.arccos(facing[2]))
        self.assertGreater(off(TriangleSurface(nose).nearest(tip[None])[2][0] @ CAD2AXIS.T), 70.0)
        self.assertLess(off(normal("x,y,z,angle\n0,0.3,0,0\n")), 2.0)
        self.assertAlmostEqual(off(normal("x,y,z,nx,ny,nz,angle\n0,0.3,0,0,1,0,0\n")), 0.0)
        with self.assertRaisesRegex(ValueError, "supplied normal differs from the outward skin normal by"):
            normal("x,y,z,nx,ny,nz,angle\n0,0.3,0,0.95,0.31,0,90\n")
        # The corner of a box keeps the side that it was on.
        corner = 0.5 * np.array([[0.4, 1.0, 0.2]])
        for lean in (0.0, 0.05):                                    # a block, and a fin that gets thinner toward its tip
            block = box()
            block[..., 0] *= 1.0 - lean * (block[..., 1] + 0.5) - lean * (block[..., 2] + 0.1)
            place = corner * [1.0 - 1.2 * lean, 1.0, 1.0] * [0.1 if lean else 1.0, 1.0, 1.0]
            block[..., 0] *= 0.1 if lean else 1.0
            skin = Skin(TriangleSurface(block))
            self.assertLess(np.linalg.norm(skin.nearest(place)[0] - place), 1e-9)
            self.assertTrue(np.isnan(skin.at_tips(place, limit=1e-3)).all())
        beside = Skin(TriangleSurface(nose)).at_tips(tip + [[1e-5, -1e-5, 0.0], [0.02, -0.06, 0.0]], limit=1e-3)
        self.assertEqual(np.isnan(beside).all(axis=1).tolist(), [False, True])

    def test_vh_and_hv_that_differ_are_told(self):
        """The average of the two is used, of a part at points as of one that stays where it was solved."""
        around, level = np.arange(0.0, 361.0, 30.0), np.arange(0.0, 91.0, 10.0)
        write_latch(self.dir / "latch.grim", around, level[:-1])

        def with_hv(share):
            def rewrite(payload):
                field = payload["rcs_amp_real"] + 1j * payload["rcs_amp_imag"]
                field = np.concatenate([field, share * field[..., 2:]], axis=-1)
                payload.update(polarizations=np.array(["VV", "HH", "VH", "HV"]), rcs_amp_real=field.real,
                               rcs_amp_imag=field.imag, rcs_phase=np.angle(field).astype(np.float32),
                               rcs_power=(4.0 * np.pi * np.abs(field) ** 2).astype(np.float32))
            return rewrite

        for share, said, recorded in ((1.0, "", False), (0.5, "Their average is used.", True), (
                -1.0, "VH and HV have opposite signs in both.grim, so its cross-pol mostly cancels. "
                "Save it with the same sign for both.", False)):
            self.rewrite(self.dir / "latch.grim", "both.grim", with_hv(share))
            parts = {"placed": self.built("x,y,z\n0,0.2,0.1\n", box(), "both.grim")[1], "stays": self.plan(
                self.dir / "body.grim", line_locations_csv=None, line_datasets={}, study_azimuths_deg=(0.0, 60.0),
                study_elevations_deg=(60.0,), pieces=(dict(name="Latch", response=str(self.dir / "both.grim")),))}
            for route, plan in parts.items():
                with self.subTest(route, share=share):
                    told = [text for text in plan.validation_warnings if "VH and HV" in text]
                    self.assertEqual([text.endswith(said) for text in told], [True] * bool(said), told)
                    self.assertEqual(bool(set(told) & set(plan.record_notes)), recorded)
        # Straight down it shows in VV and HH too, once they are turned.
        write_latch(self.dir / "latch.grim", around, level)
        self.rewrite(self.dir / "latch.grim", "both.grim", with_hv(-1.0))
        with self.assertRaisesRegex(ValueError, "all azimuths are the same look, .* VH and HV have opposite signs in both.grim"):
            load_placed_response(self.dir / "both.grim")
        # At one frequency only, whatever the field is at another one. Rounding is no difference.
        one, noise = np.exp(1j * np.arange(5.0)), 1e-5 * np.exp(1j * np.arange(5.0)**2)
        note = lambda *compared: cross_pol_note("a.grim", compared, str.upper)
        self.assertIsNone(note((one, one, 1.0), (noise, -noise, 1.0)))
        self.assertIn("opposite signs", note((one, one, 1.0), (1e-3 * one, -1e-3 * one, 1e-3)))
        self.assertIn("AVERAGE", note((one, one, 1.0), (1e-3 * one, 9e-4 * one, 1e-3)))

    def test_the_look_straight_down_is_read_at_each_frequency_by_itself(self):
        """One that is a thousand times weaker than another, and turns with the azimuth as that one does not."""
        around = np.arange(90.0, 451.0, 30.0)
        cos, sin = np.cos(np.radians(around)), np.sin(np.radians(around))
        turned = np.stack([4 * cos**2 + sin**2, cos**2 + 4 * sin**2, -3 * cos * sin], axis=-1).astype(complex)
        wanted = np.array([4.0, 1.0, 0.0])
        level = np.tile(np.array([1.0, 1.0, 0.0], complex), (len(around), 1))
        fixed = np.tile(wanted.astype(complex), (len(around), 1))
        for strong, weak in ((level, turned), (level, fixed), (fixed, turned), (turned, fixed), (turned, turned)):
            rows = np.stack([strong, 1e-4 * weak], axis=1)
            most = np.abs(rows).max(axis=(0, 2))
            seen = placed_response._straight_down(rows, around, 90.0, "part.grim", most)
            for index, (held, scale) in enumerate(((strong, 1.0), (weak, 1e-4))):
                np.testing.assert_allclose(seen[:, index], np.tile(
                    scale * (level[0] if held is level else wanted), (len(around), 1)), atol=1e-12)
        for torn in ((0.1, 0.1), (0.0, 0.1), (0.1, 0.0)):
            with self.subTest(torn=torn), self.assertRaisesRegex(ValueError, "all azimuths are the same look"):
                placed_response._straight_down(rows * (1.0 + cos[:, None] * torn)[..., None], around, 90.0, "part.grim", most)

    def test_what_a_placed_part_needs(self):
        level = np.arange(0.0, 91.0, 10.0)
        around = np.arange(0.0, 361.0, 30.0)
        write_latch(self.dir / "half.grim", around[:7], level)
        write_latch(self.dir / "low.grim", around, level[:5])
        write_latch(self.dir / "high.grim", around, level[1:])
        write_latch(self.dir / "two.grim", around, level)
        self.rewrite(self.dir / "two.grim", "two.grim", lambda payload: payload.update(
            {key: payload[key][..., :2] for key in ("rcs_amp_real", "rcs_amp_imag", "rcs_power", "rcs_phase", "polarizations")}))
        write_latch(self.dir / "steep.grim", around, level, latch_field(around, level) * (
            2.0 + np.cos(np.radians(around)))[:, None, None])
        for name, said in (
                ("half.grim", "half.grim holds azimuths 0 to 180 deg.*it needs all azimuths, 0 to 360 deg in even steps"),
                ("two.grim", r"two.grim holds VV and HH only.*needs the cross-pol \(VH or HV\) too"),
                ("steep.grim", "at an elevation of 90 deg all azimuths are the same look")):
            with self.subTest(name), self.assertRaisesRegex(ValueError, said):
                load_placed_response(self.dir / name)
        with self.assertRaisesRegex(ValueError, "The response of latch holds elevations 0 to 40 deg, but the radar "
                                                "also sees this part at 60 deg above its own horizon.*0 to 90 deg"):
            self.built("x,y,z\n0,0.2,0.1\n", box(), "low.grim")
        with self.assertRaisesRegex(ValueError, "holds elevations 10 to 90 deg, but the radar also sees this part at 0 deg"):
            self.built("x,y,z\n0,0.2,0.1\n", box(), "high.grim")
        # One that states the frame of a placed part is taken as it is.
        write_point_response(self.dir / "handed.grim", handed_point_response(5.0, 5.0, 0.01, GHZ))
        wanted, taken = fields.prepare_point_pattern(str(self.dir / "handed.grim")), load_placed_response(self.dir / "handed.grim")
        np.testing.assert_allclose(taken.amplitude, wanted.amplitude, atol=1e-12)


class MirrorImages(BuildFiles):
    """Points and lines that are placed on one side only and count on both."""

    MIRROR = {"point_response_settings": {"cavity": {"mirror": "x"}},
              "line_response_settings": {"seam": {"mirror": "x"}}}

    def setUp(self):
        super().setUp()
        self.azimuths = np.arange(0.0, 360.0, 10.0)
        self.base = self.body("body.grim", self.azimuths, (-20.0, 15.0, 40.0))
        # Its angles start at 0.5 degrees, so their mirror images are not among them.
        write_point_response(self.dir / "cavity.grim",
                             handed_point_response(2.0, 2.0, 0.03, GHZ, height=0.01, first=0.5))
        # On a slanted roof every sign counts: the skin's normal leans to the right.
        self.roof = np.array([[[x, -0.5, z] for x, z in ((0.0, 0.2), (0.3, 0.05), (0.3, 0.05))],
                              [[x, 0.5, z] for x, z in ((0.0, 0.2), (0.0, 0.2), (0.3, 0.05))]])
        right = np.array([[[0, -0.5, 0.2], [0.3, -0.5, 0.05], [0.3, 0.5, 0.05]],
                          [[0, -0.5, 0.2], [0.3, 0.5, 0.05], [0, 0.5, 0.2]]])
        left = (right * [-1.0, 1.0, 1.0])[:, ::-1]
        self.mesh = np.concatenate([right, left])
        write_stl(self.dir / "box.stl", self.mesh)
        self.up = np.array([0.15, 0.0, 0.3]) / np.hypot(0.15, 0.3)
        self.place(points=[["p1", 0.1, 0.1], ["p2", 0.2, -0.3]],
                   lines=[["gap", (0.05, -0.2), (0.2, 0.1), (0.1, 0.3)]])

    def skin(self, x, y):
        return [x, y, 0.2 - abs(x) / 2]

    def place(self, points=(), lines=()):
        """Points (ID, x, y[, part]) and lines (ID, (x, y), ...) on the roof."""
        def normal(x):
            return [np.sign(x) * self.up[0], 0.0, self.up[2]] if x else [0.0, 0.0, 1.0]
        write_points(self.dir / "points.csv", [
            [name, *(part or ["cavity"]), *self.skin(x, y), *normal(x), 0.3, 1.0, 0.0]
            for name, x, y, *part in points] or [["none", "none", *[0] * 9]])
        rows = []
        for name, *path in lines:
            middle = np.mean([x for x, _y in path])
            for index, (start, end) in enumerate(zip(path, path[1:]), 1):
                rows.append([name, "seam", index, *self.skin(*start), *self.skin(*end),
                             *normal(middle), *normal(middle)])
        write_lines(self.dir / "lines.csv", rows or [["none", "none", 1, *[0] * 12]])

    def build(self, name="vehicle.grim", **options):
        plan = self.plan(self.base, name, **{**dict(
            normal_tol_deg=40.0, point_locations_csv=str(self.dir / "points.csv"),
            point_datasets={"cavity": str(self.dir / "cavity.grim")}), **options})
        return amplitude(self.features(plan)), plan

    def mirrored(self, field):
        """The field that a radar sees of the mirrored parts: x to -x, so cross-pol changes sign."""
        back = (-np.arange(len(self.azimuths))) % len(self.azimuths)
        return field[back] * [1.0, 1.0, -1.0]

    def test_the_other_side_adds_the_mirrored_field(self):
        for kind, chosen in (("both", {}), ("point", dict(enabled_line_ids=())),
                             ("line", dict(enabled_point_placement_ids=()))):
            with self.subTest(kind=kind):
                one, _plan = self.build("one.grim", **chosen)
                both, plan = self.build("both.grim", **self.MIRROR, **chosen)
                added, wanted = both - one, self.mirrored(one)
                peak = np.abs(wanted).max(axis=(0, 1, 2))
                self.assertTrue(np.all(peak > 1e-4), peak)
                np.testing.assert_allclose(added, wanted, atol=1e-6 * peak.max())
        # The mirrored vehicle is symmetric, though neither feature is.
        np.testing.assert_allclose(both, self.mirrored(both), atol=1e-6 * peak.max())
        self.assertGreater(np.abs(one - self.mirrored(one)).max(), 0.1 * peak.max())

    def test_each_axis_mirrors_the_field(self):
        """On a body whose skin leans along all three axes, so that every sign counts."""
        size = np.array([0.4, 0.5, 0.3])
        corner = np.diag(size)
        faces = [corner * signs for signs in itertools.product((1, -1), repeat=3)]
        write_stl(self.dir / "box.stl", np.array(
            [face if np.dot(np.cross(face[1] - face[0], face[2] - face[0]), face.sum(axis=0)) > 0 else face[::-1]
             for face in faces]))
        outward = (1.0 / size) / np.linalg.norm(1.0 / size)
        skin = lambda x, y: [x, y, size[2] * (1.0 - x / size[0] - y / size[1])]
        write_points(self.dir / "points.csv", [["p", "cavity", *skin(0.1, 0.15), *outward, 0.3, 1.0, 0.0]])
        path = [skin(0.05, 0.2), skin(0.2, 0.1), skin(0.1, 0.3)]
        write_lines(self.dir / "lines.csv", [
            ["gap", "seam", index, *start, *end, *outward, *outward]
            for index, (start, end) in enumerate(zip(path, path[1:]), 1)])
        elevations = (-40.0, -15.0, 15.0, 40.0)
        self.base = self.body("leaning.grim", self.azimuths, elevations)
        turn = np.arange(len(self.azimuths))        # azimuth 0 is +y here
        looks = {"x": (-turn, slice(None)), "y": (len(turn) // 2 - turn, slice(None)),
                 "z": (turn, slice(None, None, -1))}
        settings = lambda axis: {"point_response_settings": {"cavity": {"mirror": axis}},
                                 "line_response_settings": {"seam": {"mirror": axis}}}
        images = []
        for kind, chosen in (("point", dict(enabled_line_ids=())), ("line", dict(enabled_point_placement_ids=()))):
            one, _plan = self.build("one.grim", **chosen)
            for axis, (azimuths, tilts) in looks.items():
                with self.subTest(kind=kind, axis=axis):
                    both, plan = self.build("both.grim", **settings(axis), **chosen)
                    wanted = one[azimuths][:, tilts] * [1.0, 1.0, -1.0]
                    peak = np.abs(wanted).max(axis=(0, 1, 2))
                    self.assertTrue(np.all(peak > 1e-4), peak)
                    np.testing.assert_allclose(both - one, wanted, atol=1e-6 * peak.max())
                    images.append(wanted)
        # Each axis gives another one.
        for first, second in itertools.combinations(images[:3], 2):
            self.assertGreater(np.abs(first - second).max(), 0.1 * np.abs(first).max())
        # Points and lines can have axes of their own.
        self.assertEqual(plan.feature_provenance["line_response_settings"]["seam"]["mirror"], "z")
        shown = workflow.prepare_feature_input_preview(
            point_locations_csv=self.dir / "points.csv", line_locations_csv=self.dir / "lines.csv",
            coordinate_units="meters", mirrored_point_datasets={"cavity": "y"}, mirrored_line_datasets={"seam": "z"})
        np.testing.assert_allclose(shown.point_locations_cad_m["cavity"], np.array(skin(0.1, 0.15)) * [[1, 1, 1], [1, -1, 1]])
        np.testing.assert_allclose(shown.line_paths_cad_m["seam"]["gap (mirror)"], np.array(path)[::-1] * [1, 1, -1])
        for other in (True, "w"):
            with self.assertRaisesRegex(ValueError, "'cavity' mirror must be x, y or z, or false"):
                self.build(point_response_settings={"cavity": {"mirror": other}})

    def test_what_the_build_records(self):
        _field, plan = self.build(**self.MIRROR)
        self.assertEqual([(r["placement_id"], r.get("mirror_of")) for r in plan.point_records],
                         [("p1", None), ("p2", None), ("p1 (mirror)", "p1"), ("p2 (mirror)", "p2")])
        self.assertEqual([(r["line_id"], r.get("mirror_of")) for r in plan.line_records],
                         [("gap", None), ("gap (mirror)", "gap")])
        self.assertEqual(plan.feature_provenance["point_response_settings"]["cavity"]["mirror"], "x")
        self.assertEqual(plan.dataset_requirements.point_placement_count, 4)
        shown = workflow.prepare_feature_input_preview(
            point_locations_csv=self.dir / "points.csv", line_locations_csv=self.dir / "lines.csv",
            coordinate_units="meters", enabled_point_placement_ids=("p2",),
            mirrored_point_datasets={"cavity": "x"}, mirrored_line_datasets={"seam": "x"})
        self.assertEqual(shown.point_placement_ids["cavity"], ("p2", "p2 (mirror)"))
        np.testing.assert_allclose(shown.point_locations_cad_m["cavity"][:, 0], [0.2, -0.2])
        np.testing.assert_allclose(shown.line_paths_cad_m["seam"]["gap (mirror)"][:, 0], [-0.1, -0.2, -0.05])
        # What the CSV itself holds does not change with the switch.
        self.assertEqual(shown.dataset_requirements.point_placement_count, 2)
        # Without the switch, nothing about it is recorded.
        _field, plan = self.build(point_response_settings={"cavity": {"mirror": False}})
        self.assertNotIn("mirror", plan.feature_provenance["point_response_settings"]["cavity"])
        self.assertFalse([r for r in plan.point_records + plan.line_records if "mirror_of" in r])
        with self.assertRaisesRegex(ValueError, "'cavity' mirror must be x, y or z, or false"):
            self.build(point_response_settings={"cavity": {"mirror": "yes"}})

    def test_a_flipped_drawing(self):
        """The same as a file of the drawing with left and right swapped, on both sides of the body."""
        def turned_file(payload):
            np.testing.assert_allclose(payload["azimuths"], 180.0 - payload["azimuths"][::-1])
            payload.update({key: value[::-1] for key, value in payload.items() if np.ndim(value) == 4})

        self.rewrite(self.dir / "seam.grim", "drawn_flipped.grim", turned_file)
        other = {"line_datasets": {"seam": str(self.dir / "drawn_flipped.grim")}}
        path = [(0.05, -0.2), (0.2, 0.1), (0.1, 0.3)]
        for mirror in ({}, {"mirror": "x"}):
            with self.subTest(**mirror):
                settings = lambda **more: dict(
                    enabled_point_placement_ids=(), line_response_settings={"seam": {**mirror, **more}})
                self.place([["p1", 0.1, 0.1]], [["gap", *path]])
                plain, _plan = self.build("plain.grim", **settings())
                flipped, plan = self.build("flipped.grim", **settings(flip_drawing=True))
                wanted, _plan = self.build("drawn.grim", **settings(), **other)
                peak = np.abs(wanted).max()
                np.testing.assert_allclose(flipped, wanted, atol=1e-6 * peak)
                self.assertGreater(np.abs(flipped - plain).max(), 0.1 * peak)
                self.assertTrue(plan.feature_provenance["line_response_settings"]["seam"]["flip_drawing"])
                # Or a line that is drawn from its end to its start.
                self.place([["p1", 0.1, 0.1]], [["gap", *path[::-1]]])
                backward, _plan = self.build("backward.grim", **settings())
                np.testing.assert_allclose(flipped, backward, atol=1e-6 * peak)
        self.assertNotIn("flip_drawing", _plan.feature_provenance["line_response_settings"]["seam"])
        self.place([["p1", 0.1, 0.1]], [["gap", *path], ["other", (0.2, 0.0), (0.2, 0.2)]])
        shown = [workflow.prepare_feature_input_preview(
            line_locations_csv=self.dir / "lines.csv", coordinate_units="meters", enabled_line_ids=("gap",),
            mirrored_line_datasets={"seam": "x"}, flipped_line_datasets=chosen) for chosen in ((), ("seam",))]
        for name in ("gap", "gap (mirror)"):
            for key, turn in (("line_paths_cad_m", (slice(None, None, -1),)),
                              ("line_endpoint_normals_cad", (slice(None, None, -1),) * 2)):
                plain, flipped = (getattr(each, key)["seam"][name] for each in shown)
                np.testing.assert_array_equal(flipped, plain[turn])
        for settings, message in (
                ({"line_response_settings": {"seam": {"flip_drawing": 1}}}, "flip_drawing must be True or False"),
                ({"point_response_settings": {"cavity": {"flip_drawing": True}}}, "Unknown point response settings")):
            with self.assertRaisesRegex(ValueError, message):
                self.build(**settings)

    def test_nothing_counts_twice(self):
        def images(points=(), lines=(), axis="x"):
            self.place(points or [["p", 0.1, 0.0]], lines or [["l", (0.1, 0.0), (0.1, 0.1)]])
            found = workflow.discover_feature_dataset_ids(
                point_locations_csv=self.dir / "points.csv", line_locations_csv=self.dir / "lines.csv")
            return (found.points_without_image if points else found.lines_without_image)[axis]

        self.assertEqual(images([["on the plane", 0.0, 0.1], ["right", 0.1, 0.1]]), ("right",))
        self.assertEqual(images([["right", 0.1, 0.1], ["left", -0.1, 0.1], ["alone", 0.2, 0.1]]), ("alone",))
        # Across y, others are alone.
        self.assertEqual(images([["on the plane", 0.1, 0.0], ["a", 0.1, 0.1], ["b", 0.1, -0.1], ["alone", -0.1, 0.1]],
                                axis="y"), ("alone",))
        self.assertEqual(images(lines=[["across", (0.1, -0.2), (0.1, 0.2)], ["alone", (-0.1, 0.1), (0.1, 0.1)]],
                                axis="y"), ("alone",))
        ring = [(0.1 * np.sin(t), 0.1 * np.cos(t)) for t in np.linspace(0.3, 0.3 + 2 * np.pi, 13)]
        for name, lines, wanted in (
            ("along the plane", [["a", (0.0, -0.2), (0.0, 0.3)]], ()),
            ("across the plane", [["a", (-0.1, 0.1), (0.1, 0.1)]], ()),
            ("a round hatch, whose corners are not mirrored", [["a", *ring]], ()),
            ("both sides", [["r", (0.1, 0.0), (0.2, 0.1)], ["l", (-0.1, 0.0), (-0.2, 0.1)]], ()),
            ("both sides, one drawn in two lines",
             [["r", (0.1, 0.0), (0.2, 0.2)], ["l1", (-0.1, 0.0), (-0.15, 0.1)], ["l2", (-0.2, 0.2), (-0.15, 0.1)]],
             ()),
            ("both sides, one reaches further",
             [["r", (0.1, 0.0), (0.2, 0.1)], ["l", (-0.1, 0.0), (-0.195, 0.095)]], ("r",)),
            ("from the plane outward", [["a", (0.0, 0.1), (0.2, 0.1)]], ("a",)),
            ("a hinge beside the plane", [["a", (0.002, -0.4), (0.004, 0.0), (0.002, 0.4)]], ("a",)),
        ):
            with self.subTest(name):
                self.assertEqual(images(lines=lines), wanted)

    def test_a_sheet_in_the_plane_has_two_sides(self):
        """A fin without thickness at x = 0: the image of what is on its one side is on the other."""
        fin = np.array([[[0, -0.4, 0.2], [0, 0.4, 0.2], [0, 0.4, 0.9]], [[0, -0.4, 0.2], [0, 0.4, 0.9], [0, -0.4, 0.9]]])
        meshes = {"both sides": np.concatenate([fin, fin[:, ::-1]]), "one side": fin}
        places = {"point": lambda name, side, x=0: [[name, "cavity", x, 0.1, 0.5, side, 0, 0, 0, 0.6, 0.8]],
                  "line": lambda name, side, x=0: [[name, "seam", 1, x, -0.2, 0.4, x, 0.1, 0.6, *[side, 0, 0] * 2]]}

        def built(kind, rows, mirror=False):
            write_points(self.dir / "points.csv", rows if kind == "point" else [["none", "none", *[0] * 9]])
            write_lines(self.dir / "lines.csv", rows if kind == "line" else [["none", "none", 1, *[0] * 12]])
            found = workflow.discover_feature_dataset_ids(
                point_locations_csv=self.dir / "points.csv", line_locations_csv=self.dir / "lines.csv")
            other = {"point": "enabled_line_ids", "line": "enabled_point_placement_ids"}[kind]
            field, plan = self.build(**{other: ()}, **(self.MIRROR if mirror else {}))
            self.assertFalse([text for text in plan.validation_warnings if "twice" in text])
            return field, len(getattr(plan, f"{kind}_records")), getattr(found, f"{kind}s_without_image")["x"]

        for kind, place in places.items():
            # Two fins whose triangles face the same way.
            write_stl(self.dir / "box.stl", np.concatenate([self.mesh, fin + [0.25, 0, 0], fin - [0.25, 0, 0]]))
            alone, pair = (built(kind, place("a", 1, 0.25), mirror)[0] for mirror in (False, True))
            np.testing.assert_allclose(pair - alone, self.mirrored(alone), atol=1e-6 * np.abs(alone).max())
            one, both = place("a", 1), place("a", 1) + place("b", -1)
            fields = {}
            for name, fin_mesh in meshes.items():
                with self.subTest(kind=kind, mesh=name):
                    write_stl(self.dir / "box.stl", np.concatenate([self.mesh, fin_mesh]))
                    alone, count, without = built(kind, one)
                    self.assertEqual((count, without), (1, ("a",)))
                    fields[name], count, _without = built(kind, one, mirror=True)
                    self.assertEqual(count, 2)
                    wanted = self.mirrored(alone)
                    np.testing.assert_allclose(fields[name] - alone, wanted, atol=1e-6 * np.abs(wanted).max())
                    self.assertGreater(np.abs(wanted - alone).max(), 0.1 * np.abs(wanted).max())
            np.testing.assert_allclose(*fields.values(), atol=1e-6 * np.abs(wanted).max())
            # Its other side counts too where the CSV gives it, however it is drawn.
            behind = []
            for fin_mesh in meshes.values():
                write_stl(self.dir / "box.stl", np.concatenate([self.mesh, fin_mesh]))
                behind.append(built(kind, place("a", -1))[0])
            np.testing.assert_allclose(*behind, atol=1e-6 * np.abs(wanted).max())
            self.assertGreater(np.abs(behind[0] - alone).max(), 0.1 * np.abs(wanted).max())
            # The inside of a body does not, also if its mesh has a hole or if it is an image.
            write_stl(self.dir / "box.stl", box((1.0, 1.0, 1.0))[2:] + [-0.5, 0.0, 0.5])
            built(kind, one)
            with self.assertRaisesRegex(ValueError, "is not an outward skin normal"):
                built(kind, place("a", -1))
            write_stl(self.dir / "box.stl", box((1.0, 1.0, 1.0)) + [-0.5, 0.0, 0.5])
            built(kind, one)
            with self.assertRaisesRegex(ValueError, "is not an outward.*inside the body there: uncheck Mirror"):
                built(kind, one, mirror=True)
            # A CSV that holds both sides gets nothing more.
            write_stl(self.dir / "box.stl", np.concatenate([self.mesh, meshes["both sides"]]))
            given, mirrored = (built(kind, both, mirror) for mirror in (False, True))
            self.assertEqual((given[1:], mirrored[1:]), ((2, ()), (2, ())))
            np.testing.assert_array_equal(given[0], mirrored[0])
        # What another part has at that place counts twice only if it is on the side of the image.
        for others, wanted in (([1], 0), ([-1], 1), ([1, -1], 1), ([-1, 1], 1)):
            write_points(self.dir / "points.csv", places["point"]("a", 1) + [
                [f"o{side}", "other", 0, 0.1, 0.5, side, 0, 0, 0, 1, 0] for side in others])
            _field, plan = self.build(
                point_datasets={name: str(self.dir / "cavity.grim") for name in ("cavity", "other")},
                point_response_settings=self.MIRROR["point_response_settings"], enabled_line_ids=())
            self.assertEqual(len([text for text in plan.validation_warnings if "twice" in text]), wanted, others)
        # The sharp edge of a solid fin lies in that plane too, but there is only one.
        for angle in (1.0, 5.0, 60.0):
            lean = [np.cos(np.radians(angle)), 0, np.sin(np.radians(angle))]
            write_points(self.dir / "points.csv", [["p", "cavity", 0, 0.1, 0.9, *lean, 0, 1, 0]])
            write_lines(self.dir / "lines.csv", [["l", "seam", 1, 0, -0.2, 0.9, 0, 0.1, 0.9, *lean * 2]])
            found = workflow.discover_feature_dataset_ids(
                point_locations_csv=self.dir / "points.csv", line_locations_csv=self.dir / "lines.csv")
            self.assertEqual((found.points_without_image["x"], found.lines_without_image["x"]), ((), ()))

    def test_lines_over_their_own_image_are_refused(self):
        for lines in ([["frame", (0.0, 0.0), (0.2, 0.0), (0.2, 0.2), (0.0, 0.2), (0.0, 0.0)]],
                      [["frame", (-0.1, 0.1), (0.2, 0.1)]], [["frame", (-0.1, 0.1), (0.2, 0.3)]],
                      # Also when it reaches only a little further on one side.
                      [["frame", (-0.19, 0.1), (0.2, 0.1)]], [["frame", (0.199, 0.1), (0.0, 0.1), (-0.2, 0.1)]]):
            with self.subTest(lines=lines):
                self.place([["p", 0.1, 0.0]], lines)
                with self.assertRaisesRegex(
                        ValueError, r"^The mirror image of frame would lie over .* crosses x = 0 there, or uncheck Mirror\.$"):
                    self.build(**self.MIRROR)
                self.build(point_response_settings=self.MIRROR["point_response_settings"], shadow=False,
                           enabled_line_ids=())

    def test_a_stretch_counts_once(self):
        """Of two lines with the same response, or of one that runs over itself."""
        def told(lines, parts=None, **options):
            self.place(lines=lines)
            if parts:
                text = (self.dir / "lines.csv").read_text().splitlines()
                (self.dir / "lines.csv").write_text("\n".join(
                    [text[0], *(row.replace(",seam,", f",{part},", 1) for row, part in zip(text[1:], parts))]))
            try:
                self.build(point_locations_csv=None, point_datasets={}, **options)
            except ValueError as exc:
                return str(exc)
            return ""

        inch, mirror = 0.0254, dict(line_response_settings=self.MIRROR["line_response_settings"])
        long = ["a", (0.1, -0.4), (0.1, 0.0)]
        for shared, said in ((0.0, ""), (0.5e-3, ""), (0.2 * inch, "for 0.2 in"), (5 * inch, "for 5 in")):
            for other in (["b", (0.1, -shared), (0.1, 0.4)], ["b", (0.1, 0.4), (0.1, 0.2), (0.1, -shared)]):
                with self.subTest(shared=shared, other=other):
                    self.assertIn(said, answer := told([long, other]))
                    self.assertEqual(bool(answer), bool(said), answer)
            # What is on both sides already, and what Mirror adds to it.
            other = ["b", (-0.1, 0.4), (-0.1, -shared)]
            self.assertEqual(told([long, other]), "")
            self.assertEqual("Mirror" in told([long, other], **mirror), bool(said), shared)
        self.assertEqual(told([long, ["b", (0.1, 0.4), (0.1, -inch)]]),
                         "Lines a and b overlap for 1 in near x 3.937, y -0.5, z 5.906 in, so this stretch would count "
                         "twice. Draw it in one of them only.")
        # 2 of its 10 in, which is less than what tells a line that crosses the plane from one that runs over its image.
        self.assertRegex(told([long, ["b", (-0.1, 0.4), (-0.1, -0.01)]], **mirror),
                         r"^Lines b and a \(mirror\) overlap for 0.394 in .* Draw it in one of them only, or uncheck Mirror\.$")
        around = [(0.1, 0.0), (0.2, 0.0), (0.2, 0.1), (0.1, 0.1), (0.1, 0.0)]
        for lines, said in (
                ([["a", *around]], ""), ([["a", *around, (0.15, 0.0)]], "Line a overlaps itself for .* Draw it once"),
                ([["a", *around], ["b", (0.1, 0.1), (0.1, 0.3), (0.05, 0.3)]], ""),
                ([["a", *around], ["b", (0.05, 0.1), (0.3, 0.1)]], "Lines a and b overlap"),
                ([["a", *around], ["b", (0.05, 0.05), (0.3, 0.05)]], ""),
                ([["a", *around], ["b", (0.05, 0.102), (0.3, 0.102)]], "")):
            with self.subTest(lines=lines):
                self.assertRegex(told(lines), said or "^$")
        # The rounded corner of a door leaves its straight edge slowly. A seam that ends where it begins shares nothing.
        for radius, count in ((0.012, 18), (0.05, 18), (0.05, 45), (0.09, 30)):
            turn = np.linspace(0.0, np.pi / 2, count + 1)
            corner = [(0.1 - radius * (1.0 - np.cos(each)), 0.1 + radius * np.sin(each)) for each in turn]
            for door in (["b", (0.1, 0.0), *corner], ["b", *corner[::-1], (0.1, 0.0)]):
                for past in (0.0, 0.5 * inch):
                    with self.subTest(radius=radius, count=count, past=past, start=door[1]):
                        answer = told([["a", (0.1, 0.4), (0.1, 0.1 - past)], door])
                        self.assertEqual(bool(answer), past > 0.0, answer)
                        if past:
                            self.assertAlmostEqual(float(answer.split(" for ")[1].split()[0]), 0.5, delta=0.1)
        # Parts with the same response, and with another one.
        write_line_response(self.dir / "other.grim", [0.0, 90.0, 180.0], [GHZ], np.ones((3, 1)), np.ones((3, 1)))
        shutil.copy(self.dir / "seam.grim", self.dir / "again.grim")
        for name, twice in (("again", True), ("other", False)):
            answer = told([long, ["b", (0.1, -0.1), (0.1, 0.4)]], ("seam", "door"), line_datasets={
                "seam": str(self.dir / "seam.grim"), "door": str(self.dir / f"{name}.grim")})
            self.assertEqual(answer.startswith("Lines a of seam and b of door overlap for 3.94 in"), twice, answer)
        for mirrored in (False, True):          # a part with one line has it under the name of the part
            side = -1.0 if mirrored else 1.0
            answer = told([["seam", (0.1, -0.4), (0.1, 0.0)], ["upper_door", (side * 0.1, -0.1), (side * 0.1, 0.4)]],
                          ("seam", "Upper_door"), line_datasets={
                              name: str(self.dir / "seam.grim") for name in ("seam", "Upper_door")},
                          line_response_settings={"Upper_door": {"mirror": "x"}} if mirrored else {})
            self.assertIn(f"Lines seam and Upper door{' (mirror)' * mirrored} overlap", answer)
        # One that is left out does not count.
        self.assertEqual(told([long, ["b", (0.1, -0.1), (0.1, 0.4)]], enabled_line_ids=("a",)), "")

    def test_a_left_out_placement_stays_out(self):
        self.place([["right", 0.1, 0.1], ["left", -0.1, 0.1]], [["l", (0.1, 0.0), (0.1, 0.1)]])
        _field, plan = self.build(**self.MIRROR, enabled_point_placement_ids=("right",))
        self.assertEqual([record["placement_id"] for record in plan.point_records], ["right"])

    def test_images_that_may_count_twice_are_pointed_out(self):
        def asked(points):
            self.place(points, [["l", (0.1, 0.0), (0.1, 0.1)]])
            _field, plan = self.build(
                point_datasets={name: str(self.dir / "cavity.grim") for name in ("cavity", "other")},
                point_response_settings=self.MIRROR["point_response_settings"])
            return [text for text in plan.validation_warnings if "twice" in text]

        self.assertEqual(asked([["a", 0.1, 0.1], ["b", 0.0, 0.1]]), [])
        self.assertRegex(asked([["a", 0.1, 0.1], ["b", 0.002, 0.1]])[0],
                         r"^1 point lies less than 5 mm from x = 0, .*\(b\).* set its x to 0\.$")
        self.assertRegex(asked([["a", 0.1, 0.1], ["b", -0.1, 0.1, "other"]])[0],
                         r"^The mirror image of 1 point of cavity \(a\) lies where another part")
        # Both sides given, measured one by one.
        self.assertRegex(asked([["r", 0.1, 0.1], ["m", -0.101, 0.1]])[0],
                         r"^The mirror image of 2 points of cavity \(r, m\) lies less than 10 mm from another")
        self.assertEqual(asked([["r", 0.1, 0.1], ["m", -0.12, 0.1]]), [])
        self.place([["a", 0.1, 0.1]], [["r", (0.1, 0.0), (0.1, 0.1)], ["l", (-0.101, 0.1), (-0.101, 0.0)]])
        _field, plan = self.build(line_response_settings=self.MIRROR["line_response_settings"])
        self.assertRegex([text for text in plan.validation_warnings if "twice" in text][0],
                         r"^The mirror image of 2 lines of seam \(r, l\) lies less than 10 mm .*: uncheck Mirror\.")

    def test_a_body_that_differs_on_the_other_side(self):
        write_stl(self.dir / "box.stl", self.mesh[:2])
        with self.assertRaisesRegex(ValueError, r"lines\.csv: line_id 'gap \(mirror\)' is .* off the skin"):
            self.build(**self.MIRROR)
        with self.assertRaisesRegex(ValueError, r"points\.csv:line 2 \(mirror image\) is .* off the skin"):
            self.build(**{**self.MIRROR, "line_response_settings": {}})


class MovedOrigin(BuildFiles):
    """Lines and bodies that Plotting's Phase Center moved."""

    def test_a_line_drawn_off_its_origin(self):
        angles, x, y = np.arange(0.0, 181.0, 1.0), 0.02, 0.01
        k, look = 2.0 * np.pi * GHZ * 1e9 / C0, np.radians(angles)
        turn = np.exp(2j * k * (x * np.cos(look) + y * np.sin(look)))
        tm, te = (part[:, 0] for part in plate_strip(0.06, angles, np.array([GHZ])))
        for name, phase in (("seam.grim", 1.0), ("off.grim", turn)):
            write_line_response(self.dir / name, angles, [GHZ], (tm * phase)[:, None], (0.4 * te * phase)[:, None])
        self.moved("off.grim", "fixed.grim", x, y)
        body, built, said = self.body("body.grim", np.arange(0.0, 360.0, 30.0)), {}, {}
        for name in ("seam", "off", "fixed"):
            plan = self.plan(body, f"{name}_built.grim", line_datasets={"seam": str(self.dir / f"{name}.grim")})
            built[name] = amplitude(self.features(plan))
            said[name] = [note for note in plan.record_notes if "Phase Center" in note]
        strongest = np.abs(built["seam"]).max()
        np.testing.assert_allclose(built["fixed"], built["seam"], atol=1e-6 * strongest)
        self.assertGreater(np.abs(built["off"] - built["seam"]).max(), 0.5 * strongest)
        self.assertEqual(said, {"seam": [], "off": [], "fixed": [
            "fixed.grim was moved by (0.7874, 0.3937, 0) inches with Phase Center. Its origin is now there."]})

    def test_a_body(self):
        """The mesh has to move by what the build says: in the vehicle's axes, not in those of the file."""
        self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        self.moved("body.grim", "away.grim", x=0.0254, y=-0.0508, z=0.0127)
        for nose, by in ((0.0, "(2, 1, 0.5)"), (90.0, "(1, -2, 0.5)")):
            plan = self.plan(self.dir / "away.grim", f"vehicle_{nose:g}.grim", nose_azimuth_deg=nose)
            note, = (text for text in plan.validation_warnings if "Phase Center" in text)
            self.assertEqual(note, f"away.grim was moved by {by} inches with Phase Center, in the vehicle's axes. "
                                   "The mesh and the parts must have their origin there too.")
            self.assertNotIn(note, plan.record_notes)       # to check
            self.assertNotIn("does not state", str(plan.validation_warnings))
        added = amplitude(self.features(plan))
        np.testing.assert_allclose(amplitude(load(plan.output_path)) - added, amplitude(load(self.dir / "away.grim")),
                                   atol=1e-9)
        # The saved vehicle is about that origin too, and says so when more is added to it.
        shutil.copy(plan.output_path, self.dir / "stage.grim")
        again = self.plan(self.dir / "stage.grim", line_locations_csv=None, line_datasets={}, nose_azimuth_deg=90.0)
        self.assertIn("stage.grim was moved by (1, -2, 0.5) inches", str(again.validation_warnings))

    def test_a_move_whose_axes_were_turned_later(self):
        """The numbers belong to the axes before that, so they are not given."""
        self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        self.moved("body.grim", "away.grim", x=0.0254)
        RcsGrid.load(str(self.dir / "away.grim")).shift_azimuth(90.0).save(str(self.dir / "turned.grim"))
        said = str(self.plan(self.dir / "turned.grim").validation_warnings)
        self.assertIn("turned.grim was moved with Phase Center. The mesh and the parts must", said)

    def test_only_responses_with_one_origin_are_subtracted(self):
        """In Assembly and in GHOST's CEM Tools: off by many times the gap if only one of the two moved."""
        angles = np.arange(0.0, 181.0, 1.0)
        tm, te = plate_strip(0.06, angles, np.array([GHZ]))
        for name, share in (("with.grim", 1.02), ("without.grim", 1.0)):
            write_line_response(self.dir / name, angles, [GHZ], share * tm, share * 0.4 * te)
        self.moved("with.grim", "with_moved.grim", 0.02, 0.01)
        self.moved("without.grim", "without_moved.grim", 0.02, 0.01)
        self.moved("without.grim", "half.grim", 0.02)
        self.moved("half.grim", "without_in_two.grim", y=0.01)
        for name in ("with", "without"):
            RcsGrid.load(str(self.dir / f"{name}_moved.grim")).shift_azimuth(30.0).save(
                str(self.dir / f"{name}_turned.grim"))

        def assembly(one, other):
            return load(subtract_gap(self.dir / one, self.dir / other))

        def cem_tools(one, other):
            return grim_native.subtract_payloads(
                *(grim_native.load_grim(self.dir / name) for name in (one, other)), featured_label=one, clean_label=other)

        look = np.radians(angles)
        turn = np.exp(-4j * np.pi * GHZ * 1e9 / C0 * (0.02 * np.cos(look) + 0.01 * np.sin(look)))
        for subtract in (assembly, cem_tools):
            plain = amplitude(subtract("with.grim", "without.grim"))
            for other in ("without_moved.grim", "without_in_two.grim"):
                with self.subTest(other, by=subtract.__name__):
                    made = subtract("with_moved.grim", other)
                    np.testing.assert_allclose(amplitude(made), plain * turn[:, None, None, None], atol=1e-9)
                    np.testing.assert_allclose(fields.phase_center_move(made)[1], (0.02, 0.01, 0.0), atol=1e-12)
            self.assertFalse(fields.phase_center_move(subtract("with.grim", "without.grim"))[1].any())
            for one, other, said in (
                    ("with_moved.grim", "without.grim", r"with_moved.grim was moved by \(0.787402, 0.393701, 0\) inches "
                     "with Phase Center and without.grim was not, so they have different origins. Move both alike, or "
                     "subtract them first"),
                    ("with.grim", "without_moved.grim", "without_moved.grim was moved by .* and with.grim was not"),
                    ("with_moved.grim", "half.grim", "with_moved.grim was moved by .* and half.grim was moved by"),
                    ("with_turned.grim", "without_turned.grim", "its angles were changed after that")):
                with self.subTest(one, less=other, by=subtract.__name__), self.assertRaisesRegex(
                        (ValueError, grim_native.CemToolError), said):
                    subtract(one, other)

    def test_only_responses_with_one_origin_are_joined(self):
        """In GHOST's CEM Tools: half of the band would be off by up to four times the usual level."""
        angles, bands = np.arange(0.0, 181.0, 1.0), {"low": np.array([8.0, 9.0]), "high": np.array([10.0, 11.0, 12.0])}
        for name, frequencies in {**bands, "whole": np.concatenate(list(bands.values()))}.items():
            tm, te = plate_strip(0.06, angles, frequencies)
            write_line_response(self.dir / f"{name}.grim", angles, frequencies, tm, 0.4 * te)
            self.moved(f"{name}.grim", f"{name}_moved.grim", 0.02, 0.01)
            self.moved(f"{name}.grim", f"{name}_half.grim", 0.02)
            self.moved(f"{name}_half.grim", f"{name}_in_two.grim", y=0.01)
            RcsGrid.load(str(self.dir / f"{name}_moved.grim")).shift_azimuth(30.0).save(
                str(self.dir / f"{name}_turned.grim"))
            for part in ("", "_moved"):
                self.rewrite(self.dir / f"{name}{part}.grim", f"{name}{part}_silent.grim",
                             lambda payload: payload.pop("phase_reference"))

        def join(*names, axis="frequencies"):
            paths = [self.dir / f"{name}.grim" for name in names]
            return grim_native.join_payloads([grim_native.load_grim(path) for path in paths], axis=axis,
                                             labels=[str(path) for path in paths])

        for names, whole, by in ((("low", "high"), "whole", 0.0), (("low_silent", "high_silent"), "whole", 0.0),
                                 (("low_moved", "high_moved"), "whole_moved", (0.02, 0.01, 0.0)),
                                 (("low_moved", "high_in_two"), "whole_moved", (0.02, 0.01, 0.0)),
                                 (("low_moved_silent", "high_moved_silent"), "whole_moved", (0.02, 0.01, 0.0))):
            with self.subTest(names):
                made = join(*names)
                np.testing.assert_allclose(amplitude(made), amplitude(load(self.dir / f"{whole}.grim")), atol=1e-9)
                np.testing.assert_allclose(fields.phase_center_move(made)[1], by, atol=1e-12)
        for names, said in ((("low", "high_moved"), r"^high_moved.grim was moved by \(0.787402, 0.393701, 0\) inches with "
                             "Phase Center and low.grim was not, so they have different origins. Move both alike, or join "
                             "them first and then move the joined file.$"),
                            (("low_silent", "high_moved_silent"), "high_moved_silent.grim was moved by .* and low_silent"),
                            (("low_moved", "high_half"), "low_moved.grim was moved by .* and high_half.grim was moved by"),
                            (("low_turned", "high_turned"), "its angles were changed after that.* Join them as they were "
                             "before the move, and then move the joined file.$")):
            with self.subTest(names), self.assertRaisesRegex(grim_native.CemToolError, said):
                join(*names)

    def test_other_notes_are_still_refused(self):
        self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        for note in ("azimuth and elevation swapped", "moved by (0, 0) m in body axes", "moved by hand",
                     "moved by (0, 0, 1) m in body axes; and more"):
            self.rewrite(self.dir / "body.grim", "noted.grim", lambda payload: payload.update(
                phase_reference=f"{payload['phase_reference']}; {note}"))
            with self.subTest(note), self.assertRaisesRegex(ValueError, "phase_reference="):
                self.plan(self.dir / "noted.grim")


class WholeSolutions(BuildFiles):
    """A gap file with nothing subtracted holds the whole skin."""

    def test_a_response_straight_from_a_solve_is_pointed_out(self):
        body = self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        said = lambda: [text for text in map(str, self.plan(body).validation_warnings) if "whole 2-D solution" in text]
        self.assertEqual(said(), [])
        self.rewrite(self.dir / "seam.grim", "seam.grim", lambda payload: payload.update(solver_metadata_json="{}"))
        self.assertEqual(len(said()), 1)
        # A difference saved in Plotting keeps what it had from the solve.
        with np.load(self.dir / "seam.grim", allow_pickle=False) as saved:
            kept = {key: saved[key] for key in saved.files}
        with open(self.dir / "seam.grim", "wb") as stream:
            np.savez(stream, **kept, coherent_sample_qa_json='{"operation":"coherent-subtract"}')
        self.assertEqual(said(), [])

    def test_after_an_operation_in_plotting(self):
        """Phase Center, Crop and Offset take out the solver's record. The solution is still a whole one."""
        for name, share in (("with.grim", 1.0), ("without.grim", 0.9)):
            self.rewrite(self.dir / "seam.grim", name, lambda payload: payload.update(
                solver_metadata_json="{}", rcs_amp_real=share * payload["rcs_amp_real"],
                rcs_amp_imag=share * payload["rcs_amp_imag"], rcs_power=share ** 2 * payload["rcs_power"]))
        whole, other = (RcsGrid.load(str(self.dir / name)) for name in ("with.grim", "without.grim"))
        made = subtract_gap(self.dir / "with.grim", self.dir / "without.grim")
        operations = {
            "move": lambda grid: translate_phase_center(grid, x_m=0.01, y_m=0.0, z_m=0.0),
            "crop": lambda grid: crop_dataset(grid, azimuth_range=(0.0, 90.0)),
            "offset": lambda grid: offset_db(grid, 1.0),
            "join": lambda grid: RcsGrid.join_many(crop_dataset(grid, azimuth_range=(0.0, 90.0)),
                                                   crop_dataset(grid, azimuth_range=(91.0, 180.0)))}
        for expected, source in ((True, whole), (False, whole.coherent_subtract(other)), (False, RcsGrid.load(made))):
            for name, change in operations.items():
                with self.subTest(name, whole=expected, source=str(source.history)[:30]):
                    change(source).save(str(self.dir / "changed.grim"))
                    self.assertIs("whole" in response_traits(self.dir / "changed.grim"), expected)
        body = self.body("body.grim", np.arange(0.0, 360.0, 30.0))
        operations["move"](whole).save(str(self.dir / "moved.grim"))
        self.assertIn("is a whole 2-D solution, not a difference", str(self.plan(
            body, line_datasets={"seam": str(self.dir / "moved.grim")}).validation_warnings))


    def test_a_difference_knows_its_files(self):
        """A number at the end of its name can belong to the second file or count the differences."""
        places = {}

        def solve(name, share):
            self.rewrite(self.dir / "seam.grim", f"{name}.grim", lambda payload: payload.update(
                solver_metadata_json="{}", rcs_amp_real=share * payload["rcs_amp_real"],
                rcs_amp_imag=share * payload["rcs_amp_imag"], rcs_power=share ** 2 * payload["rcs_power"]))
            places[name] = str(self.dir / f"{name}.grim")

        def made(difference, *names):
            return tuple(Path(each).stem for each in made_from(difference, [places[name] for name in names]))

        for name, share in (("skin", 0.1), ("skin_2", 0.2), ("gap_a", 1.0), ("gap_b", 2.0)):
            solve(name, share)
        pairs = {}
        for pair in (("gap_a", "skin"), ("gap_a", "skin_2"), ("gap_b", "skin_2")):
            pairs[subtract_gap(*(places[name] for name in pair))] = pair
        solve("gap_b", 3.0)
        pairs[subtract_gap(places["gap_b"], places["skin"])] = "gap_b", "skin"
        solve("gap_b", 4.0)
        pairs[subtract_gap(places["gap_b"], places["skin"])] = "gap_b", "skin"
        self.assertEqual([Path(each).stem for each in pairs], [
            "gap_a_minus_skin", "gap_a_minus_skin_2", "gap_b_minus_skin_2", "gap_b_minus_skin", "gap_b_minus_skin_3"])
        for names in itertools.permutations(places):
            for difference, pair in pairs.items():
                self.assertEqual(made(difference, *names), pair)
        last = list(pairs)[-1]
        self.assertEqual(made(last, "gap_b", "skin_2", "gap_a"), ())
        # Without the file its name has to do, the one that is right without counting first.
        for difference in pairs:
            Path(difference).unlink()
        for names in itertools.permutations(places):
            self.assertEqual(made(self.dir / "gap_a_minus_skin_2.grim", *names), ("gap_a", "skin_2"))
            self.assertEqual(made(last, *names), ("gap_b", "skin"))
        self.assertEqual(made(self.dir / "gap_a_minus_skin_2.grim", "skin", "gap_a"), ("gap_a", "skin"))
        self.assertEqual(made(self.dir / "seam.grim", *places), ())


class LineFade(BuildFiles):
    """The optional fade of a line response toward edge-on looks."""

    def test_off_unless_asked_for_and_then_reported(self):
        body = self.body("body.grim", np.arange(0.0, 360.0, 30.0), (-20.0, 3.0, 40.0))
        built = {}
        for name, settings in (("plain", {}), ("faded", {"seam": {"grazing_taper_deg": 10.0}})):
            plan = self.plan(body, f"{name}.grim", line_response_settings=settings, shadow=False,
                             enabled_line_ids=("top",))
            built[name] = amplitude(self.features(plan))[..., :2]
            told = [text for text in plan.validation_warnings if "weakened" in text]
            self.assertEqual(len(told), 0 if name == "plain" else 1, told)
        self.assertRegex(told[0], r"^Line response 'seam' is weakened at 12 of the 24 looks.*10 deg")
        # 3 degrees above the skin the fade takes 14 dB; high above it takes nothing.
        ratio = np.abs(built["faded"][:, 1]).max() / np.abs(built["plain"][:, 1]).max()
        self.assertAlmostEqual(20 * np.log10(ratio), -13.7, delta=0.2)
        np.testing.assert_allclose(built["faded"][:, 2], built["plain"][:, 2], atol=1e-14)

    def test_a_cut_at_elevation_0_needs_the_response_along_the_skin(self):
        """Unless a fade takes all of it."""
        angles = np.arange(5.0, 176.0, 5.0)
        write_line_response(self.dir / "short.grim", angles, [GHZ], *[np.full((len(angles), 1), 0.02j)] * 2)
        body = self.body("body.grim", np.arange(0.0, 360.0, 30.0), (0.0, 10.0))
        chosen = dict(shadow=False, enabled_line_ids=("top",))
        level = amplitude(self.features(self.plan(body, **chosen)))[:, 0, 0]
        seen = np.abs(level).max(axis=-1)
        self.assertEqual(np.flatnonzero(seen < 1e-9).tolist(), [0, 6])      # along the line
        chosen["line_datasets"] = {"seam": str(self.dir / "short.grim")}
        with self.assertRaisesRegex(ValueError, r"covers cut angles \[5, 175\] deg, but .*needs \[0, 180\]"):
            self.plan(self.body("level.grim", np.arange(0.0, 360.0, 30.0), (0.0,)), **chosen)
        plan = self.plan(self.body("level.grim", np.arange(0.0, 360.0, 30.0), (0.0,)), **chosen,
                         line_response_settings={"seam": {"grazing_taper_deg": 10.0}})
        self.assertEqual(np.abs(amplitude(self.features(plan))).max(), 0.0)
        self.assertRegex(" ".join(plan.validation_warnings), "lit at none of the vehicle's looks")


class LineSampling(BuildFiles):
    """A line response that is too coarse to interpolate must say so."""

    def strip(self, step, width=0.06, offset=0.0):
        """A flat strip, solved ``offset`` meters away from the 2-D origin."""
        angles = np.arange(0.0, 180.0 + step / 2, step)
        turn = np.exp(4j * np.pi * GHZ * 1e9 / C0 * offset * np.cos(np.radians(angles)))
        tm, te = (part[:, 0] * turn for part in plate_strip(width, angles, np.array([GHZ])))
        return SeamCoefficients(GHZ, angles, tm, 0.4 * te)

    def test_estimate_follows_the_real_interpolation_error(self):
        for offset, read in ((0.0, (0.0, 180.0)), (0.05, (0.0, 180.0)), (0.05, (20.0, 60.0))):
            exact, looks = self.strip(0.02, offset=offset), np.linspace(*read, 3001)
            wanted = exact.sample(looks)
            for step in (1.0, 2.0, 5.0, 10.0):
                with self.subTest(offset=offset, read=read, step=step):
                    coarse = self.strip(step, offset=offset)
                    used = (coarse.phi_deg >= read[0]) & (coarse.phi_deg <= read[1])
                    peak = np.abs(coarse.dA_tm[used]).max()
                    real = max(np.abs(a - b).max() for a, b in zip(coarse.sample(looks), wanted)) / peak
                    estimate, found_step = fields.line_response_sampling(coarse, read)
                    self.assertAlmostEqual(found_step, step)
                    self.assertLess(real, 0.3)
                    self.assertGreater(estimate, 0.75 * real)
                    self.assertLess(estimate, 2.0 * real + 1e-3)

    def test_only_the_angles_that_are_read_count(self):
        # Fine where the lines look, one wide gap elsewhere.
        angles = np.concatenate([[0.0], np.arange(60.0, 121.0, 1.0), [180.0]])
        whole = self.strip(1.0)
        response = SeamCoefficients(GHZ, angles, *whole.sample(angles))
        self.assertIsNone(workflow.line_sampling_advisory("gap", [(response, 60.0, 120.0)]))
        self.assertIn("(60 deg in cut angle)",
                      workflow.line_sampling_advisory("gap", [(response, 50.0, 120.0)]))
        self.assertIsNone(workflow.line_sampling_advisory("gap", []))

    def test_validation_reports_a_coarse_response_once(self):
        body = self.body("body.grim", np.arange(0.0, 360.0, 45.0))
        for step, count in ((20.0, 1), (2.0, 0)):
            response = self.strip(step, offset=0.05)
            write_line_response(self.dir / "seam.grim", response.phi_deg, [GHZ],
                                response.dA_tm[:, None], response.dA_te[:, None])
            coarse = [text for text in self.plan(body).validation_warnings if "too far apart" in text]
            self.assertEqual(len(coarse), count, coarse)
            for text in coarse:
                self.assertRegex(text, r"^Line response 'seam'.*20 deg in cut angle")


class FullBuild(BuildFiles):
    def test_nose_azimuth_places_features_in_the_body_frame(self):
        nose_first = np.arange(0.0, 360.0, 45.0)
        reference = self.features(self.plan(self.body("nose.grim", nose_first), "a.grim"))
        # The same looks, counted from CAD +x as SENTRi's phi: the nose is at 90.
        turned = self.features(self.plan(
            self.body("phi.grim", nose_first), "b.grim", nose_azimuth_deg=90.0))
        shifted = np.roll(amplitude(reference), 2, axis=0)
        self.assertGreater(np.abs(shifted).max(), 1e-4)
        np.testing.assert_allclose(amplitude(turned), shifted, atol=1e-12)
        self.assertGreater(np.abs(amplitude(reference) - shifted).max(), 1e-4)

    def test_a_body_has_the_axes_of_the_mesh_unless_it_says_otherwise(self):
        """The same samples, from files that say more or less about their azimuths."""
        looks = np.arange(0.0, 360.0, 45.0)
        ghost = self.body("ghost.grim", looks)              # +y at azimuth 0, says its history
        table, moved = dict(source_format="SENTRi compact MHz RCS table", units=json.dumps(
            {**json.loads(str(load(ghost)["units"])), "elevation_coordinate_convention":
             "grim_elevation_waterline_zero_top_positive"})), ("assembly_angular_coordinate_contract",)
        silent, sentri = self.silent(ghost, "silent.grim"), self.silent(ghost, "sentri.grim", **table)
        shifted = self.rewrite(ghost, "shifted.grim", lambda payload: payload.pop(*moved))
        same = "is taken to have the same axes as the mesh: azimuth 0 is +x and 90 is +y."
        ahead = amplitude(self.features(self.plan(ghost, "ghost_vehicle.grim")))
        self.assertGreater(np.abs(ahead).max(), 1e-4)
        for body, turn, said, check in (
                (ghost, 0, False, False), (silent, 2, True, True), (sentri, 2, True, False),
                (shifted, 2, True, True), (self.silent(ghost, "sentri_shifted.grim", moved, **table), 2, True, True)):
            with self.subTest(body.name):
                plan = self.plan(body, body.stem + "_vehicle.grim")
                self.assertEqual(plan.radar_grid["axis_az_deg"], 45.0 * turn)
                np.testing.assert_allclose(amplitude(self.features(plan)), np.roll(ahead, turn, axis=0), atol=1e-12)
                found = [text for text in plan.validation_warnings if same in text]
                self.assertEqual(len(found), said)
                self.assertEqual(any(text not in plan.record_notes for text in found), check)
                self.assertEqual("Enter 0 to confirm" in "".join(found), check)
        for turn in (0.0, 90.0):        # entered
            self.assertNotIn(same, " ".join(self.plan(silent, nose_azimuth_deg=turn).validation_warnings))
        said = " ".join(self.plan(ghost, nose_azimuth_deg=90.0).validation_warnings)
        self.assertIn("ghost.grim says that it is turned by -90 deg from the mesh, but it was entered as not turned", said)
        # The parts that stay in place are read as the body is.
        self.silent(self.body("inlet.grim", looks), **table)
        inlet = dict(line_locations_csv=None, line_datasets={}, pieces=(
            dict(name="Inlet", response=str(self.dir / "inlet.grim")),))
        self.assertNotIn(same, " ".join(self.plan(sentri, **inlet).validation_warnings))
        self.assertIn(same, " ".join(self.plan(silent, **inlet).validation_warnings))
        with self.assertRaisesRegex(ValueError, "azimuth of the mesh's .y axis"):
            self.plan(silent, nose_azimuth_deg=float("nan"))

    def test_what_plotting_leaves_of_the_axes(self):
        """A crop, an offset or a difference keeps them, and a shift of the azimuths does not."""
        self.body("ghost.grim", np.arange(0.0, 360.0, 30.0))
        ghost = RcsGrid.load(str(self.dir / "ghost.grim"))
        workflow.execute_feature_assembly(self.plan(
            self.silent("ghost.grim", "silent.grim"), "vehicle.grim", nose_azimuth_deg=40.0))
        vehicle = RcsGrid.load(str(self.dir / "vehicle.grim"))
        for source, azimuth in ((ghost, 0.0), (vehicle, 40.0)):
            for change, wanted in ((crop_dataset(source, azimuth_range=(0.0, 180.0)), azimuth),
                                   (offset_db(source, 1.0), azimuth),
                                   (source.coherent_subtract(offset_db(source, -3.0)), azimuth),
                                   (shift_dataset(source, azimuth_degrees=30.0), None)):
                change.save(str(self.dir / "changed.grim"))
                self.assertEqual(recorded_azimuth(load(self.dir / "changed.grim")), wanted)
        # A build was told how they lie after a shift, and the history still has what was before.
        shift_dataset(ghost, azimuth_degrees=30.0).save(str(self.dir / "shifted.grim"))
        workflow.execute_feature_assembly(self.plan(self.dir / "shifted.grim", "told.grim", nose_azimuth_deg=30.0))
        self.assertIn("axis_az=0 axis_el=0", str(load(self.dir / "told.grim")["history"]))
        self.assertEqual(recorded_azimuth(load(self.dir / "told.grim")), 30.0)

    def test_halves_that_are_joined_in_plotting(self):
        """That drops the records of the builds, so the history has to say how the azimuths lie."""
        self.body("ghost.grim", np.arange(0.0, 360.0, 30.0))
        ghost = RcsGrid.load(str(self.dir / "ghost.grim"))
        shift_dataset(ghost, azimuth_degrees=-60.0).save(str(self.dir / "shifted.grim"))
        turned = self.silent("ghost.grim", "turned.grim")
        asks = "The file does not say how it counts azimuth. Enter 0 to confirm this"
        for body, entered, azimuth in (
                ("ghost.grim", None, 0.0), (turned.name, 40.1234567, 40.1234567), (turned.name, None, None),
                ("shifted.grim", 300.0, None), ("shifted.grim", None, None)):       # its history has 0 as well
            with self.subTest(body, entered=entered):
                workflow.execute_feature_assembly(self.plan(self.dir / body, "vehicle.grim", nose_azimuth_deg=entered))
                vehicle = RcsGrid.load(str(self.dir / "vehicle.grim"))
                first, last = float(vehicle.azimuths[0]), float(vehicle.azimuths[-1])
                join_datasets(crop_dataset(vehicle, azimuth_range=(first, first + 150.0)),
                              crop_dataset(vehicle, azimuth_range=(first + 180.0, last))).save(str(self.dir / "joined.grim"))
                self.assertNotIn("feature_provenance_json", load(self.dir / "joined.grim"))
                self.assertEqual(recorded_azimuth(load(self.dir / "joined.grim")), azimuth)
                plan = self.plan(self.dir / "joined.grim", "second.grim")
                self.assertEqual(plan.radar_grid["axis_az_deg"], 90.0 if azimuth is None else azimuth)
                self.assertEqual(asks in str([text for text in plan.validation_warnings
                                              if text not in plan.record_notes]), azimuth is None)

    def test_a_second_build_goes_on_from_the_first(self):
        """The parts of both lie alike, and what was only assumed is said again."""
        looks, none = np.arange(0.0, 360.0, 45.0), dict(line_locations_csv=None, line_datasets={})
        silent = self.silent(self.body("ghost.grim", looks), "silent.grim")
        sentri = self.silent(silent, "sentri.grim", source_format="SENTRi compact MHz RCS table")
        unsaid = self.silent(silent, "unsaid.grim", ("assembly_angular_coordinate_contract",))
        same, asks = "is taken to have the same axes as the mesh", "Enter 0 to confirm this"

        def built(body, **options):
            plan = self.plan(body, "first.grim", **options)
            workflow.execute_feature_assembly(plan)
            return self.dir / "first.grim", plan

        for body, entered, first, azimuth, said, check in (
                (silent, 0.0, {}, 0.0, False, False), (unsaid, 0.0, {}, 0.0, False, False),
                (unsaid, 0.0, none, 0.0, False, False), (silent, None, {}, 90.0, True, True),
                (silent, None, none, 90.0, True, True), (sentri, None, {}, 90.0, False, False),
                (sentri, None, none, 90.0, True, False), (sentri, 120.0, {}, 120.0, False, False)):
            with self.subTest(body.name, entered=entered, parts=not first):
                vehicle, plan = built(body, nose_azimuth_deg=entered, **first)
                turn = (90.0 if entered is None else entered) - 90.0
                self.assertEqual(f"{body.name} is taken as turned by {turn:g} deg from the mesh, as entered."
                                 in plan.record_notes, bool(turn and not first))
                plan = self.plan(vehicle, "second.grim")
                self.assertEqual(plan.radar_grid["axis_az_deg"], azimuth)
                found = [text for text in plan.validation_warnings if same in text]
                self.assertEqual((len(found), asks in str(found)), (said, check))
                self.assertNotIn("holds parts", str(plan.validation_warnings))
                # A turn can still be entered if nothing was placed by what was assumed.
                told = str(self.plan(vehicle, "second.grim", nose_azimuth_deg=30.0).validation_warnings)
                self.assertEqual("first.grim is taken as turned by -60 deg from the mesh, as entered." in told,
                                 entered is None and bool(first))
                self.assertEqual("Enter the same turn for the body" in told, entered is not None or not first)

    def test_messages_that_ask_for_nothing_are_told_apart(self):
        # The body is only sampled every 90 deg, and does not say how it lies on the mesh.
        body = self.silent(self.body("body.grim", [90.0, 180.0]))
        plan = self.plan(body)
        self.assertLessEqual(set(plan.record_notes), set(plan.validation_warnings))
        notes = " ".join(plan.record_notes)
        self.assertRegex(notes, "steps of .*° in azimuth")
        checks = [text for text in plan.validation_warnings if text not in plan.record_notes]
        self.assertEqual(len(checks), 2, checks)
        self.assertIn("does not say how it counts azimuth", checks[0])
        self.assertIn("Solving the gap down to 1.5 GHz", checks[1])
        # Everything stays in the saved record, whichever group it is in.
        workflow.execute_feature_assembly(plan)
        record = json.loads(str(load(plan.output_path)["feature_provenance_json"]))
        self.assertIn(plan.record_notes[0], json.dumps(record, ensure_ascii=False))
        # An entered turn settles that one; the notes stay as they were.
        stated = self.plan(body, nose_azimuth_deg=90.0)
        self.assertEqual(stated.record_notes, plan.record_notes)
        self.assertEqual([text for text in stated.validation_warnings
                          if text not in stated.record_notes], checks[1:])

    def test_steps_named_in_the_sampling_note_follow_every_lobe(self):
        point = [dict(location=np.array([0.0, 2.0, 0.0]))]
        grid = lambda step: dict(azimuths_deg=np.arange(0.0, 90.0, step), elevations_deg=[0.0],
                                 frequencies_ghz=[GHZ])
        (note,) = workflow.assembly_sampling_warnings(grid(1.0), [], point)
        step = float(note.split("steps of ")[1].split("°")[0])
        # Half a turn of two-way phase at 2 m from the origin.
        self.assertAlmostEqual(2 * GHZ * 1e9 / C0 * 2.0 * np.radians(step), 0.5, delta=0.02)
        self.assertEqual(workflow.assembly_sampling_warnings(grid(0.98 * step), [], point), [])
        self.assertEqual(workflow.assembly_sampling_warnings(grid(1.0), [], []), [])
        line = dict(perimeter=np.array([[[0.1, 0.0, 0.0], [0.0, 2.0, 0.0]]]))
        self.assertEqual(workflow.assembly_sampling_warnings(grid(1.0), [line], []), [note])

    def test_second_batch_reports_a_different_turn(self):
        first = self.plan(self.silent(self.body("body.grim", [0.0, 90.0])), "one.grim", nose_azimuth_deg=30.0)
        workflow.execute_feature_assembly(first)
        write_lines(self.dir / "more.csv", [
            ["rear", "seam", 1, -0.1, -0.5, 0.0, 0.1, -0.5, 0.0, 0, -1, 0, 0, -1, 0]])
        more = dict(line_locations_csv=str(self.dir / "more.csv"))
        said = "one.grim holds parts that were placed with it turned by -60 deg from the mesh. This build takes it as not"
        for azimuth, wanted in ((90.0, True), (30.0, False), (None, False)):
            plan = self.plan(self.dir / "one.grim", "two.grim", nose_azimuth_deg=azimuth, **more)
            self.assertEqual(any(said in text for text in plan.validation_warnings), wanted)
            self.assertEqual(plan.radar_grid["axis_az_deg"], azimuth or 30.0)       # blank: as the first ones

    def test_slant_correction_reaches_the_saved_vehicle(self):
        # A small gap scales as frequency squared. A look slanted by tau returns cos(tau)^2
        # of the uncorrected field with the electric field across the gap, and all of it along the gap.
        angles, stored = np.arange(0.0, 181.0, 5.0), np.arange(1.0, 3.01, 0.05)
        small = 0.01 * np.ones((len(angles), 1)) * (stored[None, :] / GHZ) ** 2
        write_lines(self.dir / "one.csv", [
            ["top", "small", 1, 0.0, -0.05, 0.1, 0.0, 0.05, 0.1, 0, 0, 1, 0, 0, 1]])
        body = self.body("body.grim", [20.0, 45.0, 90.0], elevations=(30.0,))
        slant = 1.0 - (np.cos(np.radians(30.0)) * np.cos(np.radians([20.0, 45.0, 90.0]))) ** 2
        for name, along, across, expected in ("along", 1.0, 0.0, np.ones(3)), ("across", 0.0, 1.0, slant):
            write_line_response(self.dir / "small.grim", angles, stored, along * small, across * small)
            built, plans = {}, {}
            for corrected in (False, True):
                plans[corrected] = self.plan(
                    body, f"slant_{name}_{corrected}.grim", nose_azimuth_deg=0.0,
                    line_locations_csv=str(self.dir / "one.csv"),
                    line_datasets={"small": str(self.dir / "small.grim")},
                    line_response_settings={"small": {"slant_correction": corrected}})
                built[corrected] = amplitude(self.features(plans[corrected]))[:, 0, 0]
            self.assertGreater(np.abs(built[False]).max(axis=1).min(), 0.0)
            np.testing.assert_allclose(
                built[True], built[False] * expected[:, None], atol=2e-3 * np.abs(built[False]).max())
        advice = [" ".join(plans[key].validation_warnings) for key in (False, True)]
        self.assertIn('"Gap: correct slanted looks" should be checked', advice[0])
        self.assertNotIn("correct slanted looks", advice[1])
        record = json.loads(str(load(plans[True].output_path)["feature_provenance_json"]))
        self.assertIn('"slant_correction": true', json.dumps(record))
        sample = ContributionInspector().evaluate(plans[True], GHZ, 45.0, 30.0)
        np.testing.assert_allclose(sample["fields"].sum(axis=0), built[True][1], atol=1e-12)
        with self.assertRaisesRegex(ValueError, "slant_correction must be True or False"):
            self.plan(body, line_response_settings={"seam": {"slant_correction": 1}})

    def test_inspector_matches_the_saved_vehicle_for_a_conic_body(self):
        body = self.rewrite(self.body("body.grim", [0.0, 60.0]), "conic.grim", as_conic)
        plan = self.plan(body, nose_azimuth_deg=0.0)
        self.assertTrue(any("VH and HV changed sign" in text for text in plan.validation_warnings))
        workflow.execute_feature_assembly(plan)
        sample = ContributionInspector().evaluate(plan, GHZ, 60.0, 20.0)
        saved = amplitude(load(plan.output_path))[1, 2, 0]
        np.testing.assert_allclose(sample["body"] + sample["fields"].sum(axis=0), saved, atol=1e-12)


class SlantedLooks(Files):
    """Across a line, the field of a strip must match the same plate's 3-D physical optics."""

    WIDTH, LENGTH = 0.03, 0.01

    def plate(self, frequency, looks):
        k = 2.0 * np.pi * frequency * 1e9 / C0
        area = self.WIDTH * self.LENGTH
        return (-1j * k / (2.0 * np.pi) * area * looks[:, 2]
                * np.sinc(k * self.WIDTH * looks[:, 1] / np.pi)
                * np.sinc(k * self.LENGTH * looks[:, 0] / np.pi))

    def test_slanted_strip_equals_the_flat_plate(self):
        angles, stored = np.arange(0.0, 181.0, 1.0), np.arange(1.0, 10.01, 0.25)
        path = self.dir / "strip.grim"
        both = plate_strip(self.WIDTH, angles, stored)
        ends = np.array([[[-self.LENGTH / 2, 0, 0], [self.LENGTH / 2, 0, 0]]])
        up = np.broadcast_to([0.0, 0.0, 1.0], (1, 2, 3))
        slant, turn = (part.ravel() for part in np.radians(np.meshgrid(
            [0.0, 15.0, 30.0, 45.0, 60.0], [35.0, 60.0, 90.0, 110.0], indexing="ij")))
        looks = np.column_stack([np.sin(slant), np.cos(slant) * np.cos(turn),
                                 np.cos(slant) * np.sin(turn)])
        truth = self.plate(10.0, looks)
        flat = np.sin(slant) == 0.0
        # VV and HH together are the field along the line and the one across it. A flat plate returns the same of both.
        for name, along, across in ("along", 1.0, 0.0), ("across", 0.0, 1.0):
            write_line_response(path, angles, stored, along * both[0], across * both[1])
            errors, found = {}, {}
            for corrected in (False, True):
                seam = fields.load_seam_from_grim(str(path), 10.0, slant_correction=corrected)
                one, many = (expand_perimeter(
                    ends, seam, None, looks, segment_normals=up, grazing_taper_deg=0.0,
                    _look_batch_size=size) for size in (1, 8))
                for key in one:
                    np.testing.assert_allclose(one[key], many[key], atol=1e-15)
                found[corrected] = one["F_vv"] + one["F_hh"]
                errors[corrected] = np.abs(found[corrected] - truth) / np.abs(truth).max()
                self.assertLess(errors[corrected][flat].max(), 1e-3)
            self.assertGreater(errors[False].max(), 0.1)
            if name == "across":
                self.assertLess(errors[True].max(), 5e-3)
            else:
                np.testing.assert_array_equal(found[True], found[False])

    def test_slant_tables_at_and_beyond_the_stored_band(self):
        angles, stored = np.arange(0.0, 181.0, 30.0), np.array([4.0, 6.0, 10.0])
        tm = (1.0 + 1j) * stored[None, :] ** 2 * np.sin(np.radians(angles))[:, None]
        path = self.dir / "gap.grim"
        write_line_response(path, angles, stored[::1], tm, 2.0 * tm)
        seam = fields.load_seam_from_grim(str(path), 10.0, slant_correction=True, delta_sign=-1.0)
        along, across = seam.sample(np.full(5, 90.0), np.array([1.0, 0.8, 0.6, 0.4, 0.1]))
        np.testing.assert_allclose(along / -(1.0 + 1j), np.full(5, 100.0), rtol=1e-12)
        np.testing.assert_allclose(across / -(2.0 + 2j), [100.0, 68.0, 36.0, 16.0, 16.0], rtol=1e-12)
        np.testing.assert_allclose(seam.as_electric_line().sample(90.0, 0.6), [(1 + 1j) * 100.0, -(2 + 2j) * 36.0])
        plain = fields.load_seam_from_grim(str(path), 10.0)
        np.testing.assert_array_equal(plain.sample(45.0, 0.5), plain.sample(45.0))

    def test_advice(self):
        angles, stored = np.arange(0.0, 181.0, 30.0), np.array([4.0, 5.0, 6.0, 8.0, 10.0])
        small = np.ones((7, 1)) * stored[None, :] ** 2 + 0j

        def advice(slant, enabled, requested=(10.0,), table=small, axis=stored, across=None):
            path = self.dir / "gap.grim"
            write_line_response(path, angles, axis, table, table if across is None else across)
            return " ".join(fields.line_slant_advisories(
                fields._load_grim(str(path)), "gap", requested, slant, enabled))

        self.assertIn("about 12.0 dB too strong at 60 deg", advice(80.0, False))
        self.assertIn("about 18.1 dB too strong at 60 deg in TE", advice(80.0, False, across=small * stored[None, :]))
        self.assertEqual(advice(80.0, False, across=np.ones_like(small)), "")       # along the gap nothing is corrected
        self.assertEqual(advice(10.0, False), "")
        self.assertEqual(advice(80.0, False, table=np.ones_like(small)), "")
        self.assertIn("Solving the gap down to 6.43 GHz",
                      advice(50.0, False, table=small[:, :1], axis=[10.0]))
        self.assertEqual(advice(80.0, True), "")
        self.assertIn("at 5 GHz the slant correction stops at 37 deg",
                      advice(80.0, True, requested=(5.0, 10.0)))
        self.assertIn("finer frequency step", advice(
            60.0, True, table=np.ones((7, 1)) * np.exp(1.2j * stored)[None, :]))

    def test_one_warning_for_several_lines(self):
        say = lambda name, slant, much: [
            f"Line response {name!r}: looks reach {slant} deg from broadside to the line and are not corrected for "
            f"that. If the feature is a gap, it reads about {much} dB too strong at 60 deg in TE, and "
            "\"Gap: correct slanted looks\" should be checked."]
        one, two = say("lower", 90, 13.0), say("rear", 86, 13.8)
        self.assertEqual(fields.one_for_all({"lower": one, "rear": [], "front": []}), one)
        together, = fields.one_for_all({"lower": one, "rear": two})
        self.assertTrue(together.startswith("Line responses 'lower', 'rear': looks reach 86 deg"), together)
        self.assertIn("they read up to 13.8 dB too strong", together)
        other = ["Line response 'slot': the slant correction interpolates between 4 and 5 GHz."]
        self.assertEqual(len(fields.one_for_all({"lower": one, "slot": other, "rear": two})), 2)

    def test_a_response_in_the_vehicles_axes_is_no_point_feature(self):
        with self.assertRaisesRegex(ValueError, r"inlet\.grim is a response in the vehicle's own axes"):
            fields._assume_field_metadata(
                {"phase_reference": "origin=(0,0,0) vehicle frame, convention=exp(+jwt)"}, "/some/folder/inlet.grim",
                {"phase_reference": fields.POINT_PATTERN_PHASE_REFERENCE})


def revolved(profile, frequency=10.0):
    triangles, _ = workflow.bor_shadow_triangles(
        np.asarray(profile, float), max_sag_m=C0 / (frequency * 1e9) / 16.0, normal_tolerance_deg=3.0)
    return triangles


def looks(elevations=(-50.0, -5.0, 20.0, 60.0), step=45.0):
    return fields.radar_frame_basis(np.arange(0.0, 360.0, step), elevations)[0]


class LineShadows(Files):
    """Line pieces on curved, faceted skin must not be shadowed by their own facet."""

    GHZ = 10.0

    def prepare(self, triangles, points, normals):
        points, normals = np.asarray(points, float), np.asarray(normals, float)
        write_seam(self.dir / "seam10.grim", self.GHZ)
        write_lines(self.dir / "path.csv", [
            ["path", "seam", i + 1, *points[i][[1, 2, 0]], *points[i + 1][[1, 2, 0]],
             *normals[i][[1, 2, 0]], *normals[i + 1][[1, 2, 0]]]
            for i in range(len(points) - 1)])
        placements, _ = workflow.prepare_line_placements(
            None, TriangleSurface(triangles), coordinate_scale=1.0, skin_limit_m=1e-3,
            wavelength_m=C0 / (self.GHZ * 1e9), normal_tolerance_deg=15.0,
            locations_csv=str(self.dir / "path.csv"),
            datasets={"seam": str(self.dir / "seam10.grim")}, base_dir=str(self.dir),
            prepare_shadow_origins=True)
        return placements[0]

    def visible_against_points(self, triangles, placement, directions):
        """(true, traced, mismatched) share of lit length; truth is point by point."""
        surface, occluder = TriangleSurface(triangles), Occluder(triangles)
        start, tangent, length, middle, normal, _ = prepare_perimeter_frame(
            placement["perimeter"], placement["max_piece_length_m"],
            segment_normals=placement["segment_normals"])
        count = max(9, int(np.ceil(200 / len(length))))
        share = (np.arange(count) + 0.5) / count
        points = (start[:, None] + tangent[:, None] * length[:, None, None]
                  * share[None, :, None]).reshape(-1, 3)
        owner = np.repeat(np.arange(len(length)), count)
        _, skin, facets, _ = surface.nearest(points, normal_hints=normal[owner])
        skin = skin + 1e-7 * facets
        offset = placement["shadow_points"] - middle
        weight = length[owner] / count
        true = traced = wrong = total = 0.0
        for look in directions:
            lit = (normal @ look > np.sin(np.radians(4.0)))[owner]
            if not lit.any():
                continue
            mine = np.zeros((len(length), count), bool)
            whole, rows, _, lows, highs = occluder.visible_lines(
                start + offset, start + offset + tangent * length[:, None], look).looks(0, 1)
            mine[whole[:, 0]] = True
            for row, low, high in zip(rows, lows, highs):
                mine[row] |= (share >= low) & (share <= high)
            mine = mine.ravel()[lit]
            expected = np.asarray(occluder.visible(skin[lit], look), bool)
            total += weight[lit].sum()
            true += weight[lit][expected].sum()
            traced += weight[lit][mine].sum()
            wrong += weight[lit][mine != expected].sum()
        return true / total, traced / total, wrong / total

    def test_ring_on_a_cylinder_is_fully_visible(self):
        triangles = revolved([[0, 1.0], [0.3, 1.0], [0.3, -1.0], [0, -1.0]])
        angle = np.linspace(0.0, np.pi / 2, 19)
        ring = np.column_stack([np.cos(angle), np.sin(angle), 0 * angle])
        placement = self.prepare(triangles, 0.3 * ring, ring)
        directions = looks()
        true, traced, wrong = self.visible_against_points(triangles, placement, directions)
        self.assertEqual((true, traced, wrong), (1.0, 1.0, 0.0))
        seam = fields.load_seam_from_grim(str(self.dir / "seam10.grim"), self.GHZ)
        # Faded toward edge-on: there a facet and the smooth skin it stands for
        # disagree about which way they face.
        options = dict(segment_normals=placement["segment_normals"], grazing_taper_deg=10.0,
                       max_piece_length_m=placement["max_piece_length_m"])
        free = expand_perimeter(placement["perimeter"], seam, None, directions, **options)
        shadowed = expand_perimeter(placement["perimeter"], seam, None, directions,
                                    occluder=Occluder(triangles),
                                    shadow_points=placement["shadow_points"], **options)
        for key in free:
            np.testing.assert_allclose(shadowed[key], free[key], atol=2e-2 * np.abs(free[key]).max())

    def test_a_ring_on_fine_facets_is_fully_visible(self):
        # Facets of 53 and 2.5 mm on a radius of 0.6 m, against line pieces of 1.5 mm.
        angle = np.radians(np.arange(0.0, 41.0, 5.0))
        ring = np.column_stack([np.cos(angle), np.sin(angle), 0 * angle])
        for sides in (72, 1500):
            turn = 2 * np.pi * np.arange(sides + 1) / sides
            low, high = (np.column_stack([0.6 * np.cos(turn), 0.6 * np.sin(turn), 0 * turn + z])
                         for z in (-0.3, 0.3))
            triangles = np.concatenate([np.stack([low[:-1], low[1:], high[1:]], axis=1),
                                        np.stack([low[:-1], high[1:], high[:-1]], axis=1)])
            with self.subTest(sides=sides):
                placement = self.prepare(triangles, 0.6 * ring, ring)
                self.assertEqual(self.visible_against_points(triangles, placement, looks()), (1.0, 1.0, 0.0))

    def test_curved_meridian_with_a_fin_matches_point_tracing(self):
        # Concave flare then convex shoulder, so both skin curvatures are used.
        along = np.linspace(0.0, 2.0, 81)
        radius = lambda at: 0.2 + 0.1 * (1.0 - np.cos(np.pi * at / 2.0))
        body = revolved(np.vstack([[[0, 1.0]], np.column_stack([radius(along), 1.0 - along]),
                                   [[0, -1.0]]]))
        fin = np.array([[[0.18, 0.03, -0.4], [0.8, 0.03, -0.4], [0.8, 0.03, 0.4]],
                        [[0.18, 0.03, -0.4], [0.8, 0.03, 0.4], [0.18, 0.03, 0.4]]])
        at = np.linspace(0.3, 1.7, 41)
        slope = 0.05 * np.pi * np.sin(np.pi * at / 2.0)
        normal = np.column_stack([np.ones_like(at), 0 * at, slope])
        normal /= np.linalg.norm(normal, axis=1)[:, None]
        placement = self.prepare(body, np.column_stack([radius(at), 0 * at, 1.0 - at]), normal)
        true, traced, wrong = self.visible_against_points(
            np.concatenate([body, fin]), placement, looks(step=30.0))
        self.assertLess(true, 0.95)
        self.assertGreater(true, 0.5)
        self.assertLess(wrong, 2e-3)

    def test_straight_line_is_traced_once_with_the_same_result(self):
        triangles = np.concatenate([
            revolved([[0, 1.0], [0.3, 1.0], [0.3, -1.0], [0, -1.0]]),
            np.array([[[0.25, 0.02, -0.2], [0.7, 0.02, -0.2], [0.7, 0.02, 0.3]],
                      [[0.25, 0.02, -0.2], [0.7, 0.02, 0.3], [0.25, 0.02, 0.3]]])])
        normal = np.array([1.0, 0.0, 0.0])
        placement = self.prepare(triangles, [[0.3, 0, 0.8], [0.3, 0, -0.8]], [normal, normal])
        self.assertEqual(len(placement["shadow_points"]), 1)
        seam = fields.load_seam_from_grim(str(self.dir / "seam10.grim"), self.GHZ)
        directions, occluder = looks(), Occluder(triangles)
        options = dict(segment_normals=placement["segment_normals"], occluder=occluder)
        whole = expand_perimeter(placement["perimeter"], seam, None, directions,
                                 max_piece_length_m=placement["max_piece_length_m"],
                                 shadow_points=placement["shadow_points"], **options)
        fine = 0.05 * C0 / (self.GHZ * 1e9)
        middle = prepare_perimeter_frame(placement["perimeter"], fine,
                                         segment_normals=placement["segment_normals"])[3]
        lift = placement["shadow_points"][0] - placement["perimeter"][0].mean(axis=0)
        split = expand_perimeter(placement["perimeter"], seam, None, directions,
                                 max_piece_length_m=fine, shadow_points=middle + lift, **options)
        free = expand_perimeter(placement["perimeter"], seam, None, directions,
                                segment_normals=placement["segment_normals"])
        for key in whole:
            scale = np.abs(free[key]).max()
            np.testing.assert_allclose(whole[key], split[key], atol=1e-9 * scale)
        self.assertGreater(np.abs(whole["F_vv"] - free["F_vv"]).max(), 0.05 * np.abs(free["F_vv"]).max())

    def test_skin_height_finds_a_ridge_between_samples(self):
        # Two facets meet 0.02 above the line at 0.4, away from every sample.
        n = np.array([0.0, 0.0, 1.0])
        height = lambda at: 0.02 - 0.05 * np.abs(at - 0.4)
        at = np.linspace(0.0, 1.0, 5) ** 1.3
        points = np.column_stack([at, 0 * at, height(at)])
        rising, falling = np.array([-0.05, 0, 1.0]), np.array([0.05, 0, 1.0])
        facets = np.where((at < 0.4)[:, None], rising, falling)
        facets /= np.linalg.norm(facets, axis=1)[:, None]
        high, low = skin_height_along_pieces(
            [0, 0, 0], [1.0, 0, 0], [n, n], at, points, facets, [0.0, 0.6, 1.0])
        np.testing.assert_allclose(high, [0.02, height(0.6)], atol=1e-12)
        np.testing.assert_allclose(low, [height(0.0), height(1.0)], atol=1e-12)
        # Skin that bends at 0.4 but falls all the way is highest at its start.
        height = lambda at: np.where(at < 0.4, -0.05 * at, -0.02 - 0.2 * (at - 0.4))
        points = np.column_stack([at, 0 * at, height(at)])
        facets = np.where((at < 0.4)[:, None], [0.05, 0, 1.0], [0.2, 0, 1.0])
        facets /= np.linalg.norm(facets, axis=1)[:, None]
        high, _low = skin_height_along_pieces(
            [0, 0, 0], [1.0, 0, 0], [n, n, n], at, points, facets, [0.0, 0.3, 0.6, 1.0])
        np.testing.assert_allclose(high, height(np.array([0.0, 0.3, 0.6])), atol=1e-12)

    def test_visibility_is_traced_once_for_every_frequency(self):
        body = revolved([[0, 1.0], [0.3, 1.0], [0.3, -1.0], [0, -1.0]])
        fin = np.array([[[0.25, 0.02, -0.2], [0.7, 0.02, -0.2], [0.7, 0.02, 0.3]],
                        [[0.25, 0.02, -0.2], [0.7, 0.02, 0.3], [0.25, 0.02, 0.3]]])
        angle = np.radians(np.arange(-35.0, 51.0, 5.0))
        ring = np.column_stack([np.cos(angle), np.sin(angle), 0 * angle])
        placement = self.prepare(body, 0.3 * ring, ring)
        frequencies, angles = [9.0, 9.5, 10.0], np.arange(0.0, 181.0, 5.0)
        table = 0.02 * np.exp(0.4j * np.radians(angles))[:, None] * np.ones(3)
        write_line_response(self.dir / "wide.grim", angles, frequencies, table, 0.5 * table)
        placement["delta"] = str(self.dir / "wide.grim")
        occluder = Occluder(np.concatenate([body, fin]))
        grid = dict(bor_result=None, placements=[placement],
                    azimuths_deg=np.arange(0.0, 360.0, 7.0), elevations_deg=[-20.0, 30.0])

        def field(name, chosen, **options):
            path = fields.export_radar_grim(str(self.dir / name), frequencies_ghz=chosen,
                                            **grid, **options)
            return amplitude(load(path))

        with mock.patch.object(Occluder, "visible_lines", autospec=True,
                               side_effect=Occluder.visible_lines) as traced:
            together = field("all.grim", frequencies, occluder=occluder)
            self.assertEqual(traced.call_count, 1)
        for i, frequency in enumerate(frequencies):
            np.testing.assert_allclose(
                together[:, :, i], field(f"{i}.grim", [frequency], occluder=occluder)[:, :, 0],
                atol=1e-15)
        self.assertGreater(np.abs(together - field("free.grim", frequencies)).max(),
                           0.05 * np.abs(together).max())


    def test_a_line_seen_edge_on_reads_its_response_along_the_skin(self):
        """From 0.25 degrees below its skin up, on a top, a bottom and a side wall, and around a tube."""
        flat = np.array([[-0.03, 0.2], [0.05, -0.3]])
        tube, angle = revolved([[0, 0.5], [0.1, 0.5], [0.1, -0.5], [0, -0.5]]), np.linspace(0.0, 2.0 * np.pi, 73)
        ring = np.column_stack([np.cos(angle), np.sin(angle), 0 * angle])
        cases = [("ring", tube, 0.1 * ring, ring, [[0.0, 0.0, 1.0], [0.0, 0.0, -1.0]])]
        for name, axis, side, half in (("top", 2, 1, 0.1), ("bottom", 2, -1, 0.1), ("side", 0, 1, 0.2)):
            rest = [i for i in range(3) if i != axis]
            points, normal = np.empty((2, 3)), side * np.eye(3)[axis]
            points[:, axis], points[:, rest] = side * half, flat[:, ::-1] if axis == 0 else flat
            along = (points[1] - points[0]) / np.linalg.norm(points[1] - points[0])
            across = np.cross(along, normal)
            cases.append((name, box(), points, [normal] * 2,
                          [np.cos(turn) * across + np.sin(turn) * along
                           for turn in np.radians([0.0, 40.0, 89.0, 180.0, 250.0])]))
        for name, triangles, points, normals, level in cases:
            placement = self.prepare(triangles, points, normals)
            up = np.array(normals[0]) if name != "ring" else np.array([0.6, 0.0, 0.8])
            occluder = Occluder(triangles)

            def field(above, looks=level, **options):
                rise = np.radians(above)
                return np.stack([part for part in expand_perimeter(
                    placement["perimeter"], fields.load_seam_from_grim(str(self.dir / "seam10.grim"), self.GHZ),
                    None, np.cos(rise) * np.asarray(looks) + np.sin(rise) * up, occluder=occluder,
                    segment_normals=placement["segment_normals"], shadow_points=placement["shadow_points"],
                    max_piece_length_m=placement["max_piece_length_m"],
                    edge_on_shadow_rise_m=placement["edge_on_shadow_rise_wavelengths"] * C0 / (self.GHZ * 1e9), **options).values()])

            with self.subTest(name):
                self.assertEqual(placement["edge_on_shadow_rise_wavelengths"], 1.0 / 16.0)
                along_the_skin = field(0.0)
                self.assertGreater(np.abs(along_the_skin).max(axis=0).min(), 1e-6)
                if name == "ring":
                    # From the end where the cut angle is 0: TM 0.02j and TE 0.015, each over half of the ring.
                    np.testing.assert_allclose(np.abs(along_the_skin[:2, 1]), 0.2 * np.pi * 0.025 / (8.0 * np.pi), rtol=1e-3)
                    for above in (1e-12, -1e-12, 1e-6, -1e-6):
                        np.testing.assert_allclose(field(above), along_the_skin, atol=1e-6)
                    continue
                strength = np.abs(along_the_skin)           # its phase follows the height above the origin
                for above in (0.26, 0.24, 1e-12, -1e-12, -0.24):
                    np.testing.assert_allclose(np.abs(field(above)), strength, atol=0.04 * strength.max())
                self.assertEqual(np.abs(field(-0.26)).max(), 0.0)
                self.assertEqual(np.abs(field(0.0, grazing_taper_deg=10.0)).max(), 0.0)
                # Along the line itself its response has no direction.
                along = points[1] - points[0]
                self.assertEqual(np.abs(field(0.0, [along, -along] / np.linalg.norm(along))).max(), 0.0)

    def test_what_hides_a_line_that_is_seen_edge_on(self):
        """A wall beside half of it does, but not a step lower than 1/16 of a wavelength, 1.9 mm."""
        points, up = [[0.0, -0.3, 0.1], [0.0, 0.3, 0.1]], [[0.0, 0.0, 1.0]] * 2
        for height, left in ((0.05, 0.5), (0.001, 1.0)):
            wall = box((0.02, 0.4, height)) + [0.1, 0.2, 0.1 + 0.5 * height]
            triangles = np.concatenate([box(), wall])
            placement = self.prepare(triangles, points, up)
            for looks, share in (([1.0, 0.0, 0.0], left), ([-1.0, 0.0, 0.0], 1.0)):
                shadowed, free = (np.abs(expand_perimeter(
                    placement["perimeter"], fields.load_seam_from_grim(str(self.dir / "seam10.grim"), self.GHZ),
                    None, [looks], segment_normals=placement["segment_normals"], **options)["F_vv"][0]) for options in (
                        dict(occluder=Occluder(triangles), shadow_points=placement["shadow_points"],
                             max_piece_length_m=placement["max_piece_length_m"],
                             edge_on_shadow_rise_m=placement["edge_on_shadow_rise_wavelengths"] * C0 / (self.GHZ * 1e9)), {}))
                with self.subTest(height=height, looks=looks):
                    self.assertAlmostEqual(shadowed / free, share, places=6)

    def test_a_frequency_is_the_same_whatever_others_are_built_with_it(self):
        """Beside a wall of 2.8 mm: 1/16 of a wavelength is higher at 5 GHz, 3.7 mm, and lower at 10 GHz, 1.9 mm."""
        wall = box((0.4, 0.02, 0.0028)) + [0.0, 0.3, 0.1014]
        triangles = np.concatenate([box(), wall])
        place, up, along = np.array([0.0, 0.0, 0.1]), np.array([0.0, 0.0, 1.0]), np.array([1.0, 0.0, 0.0])
        placement = self.prepare(triangles, [place - 0.1 * along, place + 0.1 * along], [up] * 2)
        write_line_response(self.dir / "two.grim", *(np.arange(0.0, 181.0, 45.0), [5.0, 10.0]), *[np.full((5, 2), 0.02)] * 2)
        placement["delta"] = str(self.dir / "two.grim")
        fastener = dict(location=place, aperture_normal=up, shadow_location=place, edge_on_shadow_location=place,
                        edge_on_shadow_rise_wavelengths=placement["edge_on_shadow_rise_wavelengths"])
        looks, occluder = np.array([[0.0, 1.0, 0.0], [0.0, -1.0, 0.0]]), Occluder(triangles)

        def line(name, chosen):
            path = fields.export_radar_grim(
                str(self.dir / name), bor_result=None, placements=[placement],
                azimuths_deg=[90.0, 270.0], elevations_deg=[0.0, 20.0], frequencies_ghz=chosen, occluder=occluder)
            return np.abs(amplitude(load(path)))

        def point(chosen):
            seen = fields._point_visibility([fastener], looks, chosen, occluder)
            return [seen.at(i).to_dense()[0].tolist() for i in range(len(chosen))]

        self.assertEqual(point([5.0, 10.0]), [[True, True], [False, True]])
        self.assertEqual(point([5.0]) + point([10.0]), point([5.0, 10.0]))
        together, low, high = line("both.grim", [5.0, 10.0]), line("low.grim", [5.0]), line("high.grim", [10.0])
        np.testing.assert_allclose(together, np.concatenate([low, high], axis=2), atol=1e-15)
        behind = together.max(axis=-1).min(axis=(0, 1))         # of the two sides, the one with the wall
        self.assertGreater(behind[0], 1e-6)
        self.assertEqual(behind[1], 0.0)

    def test_a_line_along_a_tube_is_seen_alike_from_both_sides(self):
        """Its flat triangle doesn't hide it from the side toward which the round skin is higher; a wall does."""
        around = np.radians(15.0 * np.arange(25))
        ring = 0.05 * np.column_stack([np.cos(around), np.sin(around), 0.0 * around])
        low, high = ring - [0.0, 0.0, 0.5], ring + [0.0, 0.0, 0.5]
        tube = np.concatenate([np.stack(each, axis=1) for each in (
            (low[:-1], low[1:], high[1:]), (low[:-1], high[1:], high[:-1]),
            (np.full((24, 3), [0.0, 0.0, 0.5]), high[:-1], high[1:]),
            (np.full((24, 3), [0.0, 0.0, -0.5]), low[1:], low[:-1]))])
        surface = TriangleSurface(tube)
        wall = box((0.02, 0.6, 0.05))[..., [2, 0, 1]] + [0.06, 0.03, 0.0]
        for angle in np.radians([0.0, 1.0, 2.5, 4.0, 7.0, 11.0]):
            up, right = np.array([np.cos(angle), np.sin(angle), 0.0]), np.array([-np.sin(angle), np.cos(angle), 0.0])
            place = surface.nearest(0.05 * up[None])[1][0]
            points = [[*place[:2], -0.2], [*place[:2], 0.2]]
            rise = np.radians([0.26, 0.5, 1.0, 2.0, 4.0, 8.0])[:, None]
            for walled in (False, True):
                triangles = np.concatenate([tube, wall]) if walled else tube
                placement = self.prepare(triangles, points, [up] * 2)
                self.assertLessEqual(np.max((placement["shadow_points"] - place) @ up), C0 / (self.GHZ * 1e9) / 16.0 * 1.001)
                self.assertEqual(len(placement["shadow_points"]), 1)        # still one piece
                start = placement["shadow_points"] - 0.5 * np.diff(placement["perimeter"][0], axis=0)
                for side in (1.0, -1.0):
                    seen = Occluder(triangles).visible_lines(
                        start, start + np.diff(placement["perimeter"][0], axis=0), np.cos(rise) * side * right + np.sin(rise) * up,
                        facing_normals=up[None]).looks(0, len(rise))
                    with self.subTest(angle=np.degrees(angle), side=side, walled=walled):
                        self.assertEqual(len(seen[1]), 0)
                        self.assertEqual(seen[0].all(), not walled or side < 0.0)
                        self.assertEqual(seen[0].any(), not walled or side < 0.0)
        # On a flat skin nothing is lifted, so a low step hides as before.
        flat = self.prepare(box(), [[0.0, -0.3, 0.1], [0.0, 0.3, 0.1]], [[0.0, 0.0, 1.0]] * 2)
        np.testing.assert_allclose(flat["shadow_points"][:, 2], 0.1, atol=1e-6)


def scattered_triangles(count=400, seed=2):
    """Disconnected triangles from tiny to long and thin, plus a coplanar quad."""
    rng = np.random.default_rng(seed)
    size = rng.lognormal(-2.0, 1.0, size=(count, 1, 1))
    shape = rng.normal(size=(count, 3, 3)) * np.array([1.0, 0.2, 3.0])
    corner = np.array([[2.0, 2.0, 0.0], [3.0, 2.0, 0.0], [3.0, 3.0, 0.0], [2.0, 3.0, 0.0]])
    return np.concatenate([rng.normal(size=(count, 1, 3)) + size * shape,
                           corner[[[0, 1, 2], [0, 2, 3]]]])


class SurfaceSearch(unittest.TestCase):
    """The box tree must give the answers of testing every triangle."""

    def small_blocks(self):
        """Force every way the searches split their work."""
        return (mock.patch.object(triangle_tree, "_QUERY_BLOCK", 7),
                mock.patch.object(triangle_tree, "_PAIR_LIMIT", 40),
                mock.patch.object(Occluder, "_RAY_BLOCK", 50),
                mock.patch.object(Occluder, "_PAIR_BLOCK", 11))

    def test_nearest_equals_testing_every_triangle(self):
        triangles, rng = scattered_triangles(), np.random.default_rng(4)
        surface = TriangleSurface(triangles)
        points = np.concatenate([
            rng.normal(size=(40, 3)), triangles[:20, 0], 30.0 * rng.normal(size=(5, 3)),
            [[2.5, 2.5, 0.0], [2.5, 2.5, 1.0]]])
        squared = np.stack([surface._closest_on_triangles(point, triangles)[0] for point in points])
        distance, closest, normal, facet = surface.nearest(points)
        np.testing.assert_allclose(distance, np.sqrt(squared.min(axis=1)), rtol=1e-12, atol=1e-13)
        np.testing.assert_array_equal(facet, squared.argmin(axis=1))
        np.testing.assert_allclose(np.linalg.norm(closest - points, axis=1), distance, atol=1e-12)
        np.testing.assert_array_equal(normal, surface.face_normals[facet])
        patches = self.small_blocks()
        with patches[0], patches[1]:
            for whole, split in zip((distance, closest, normal, facet), surface.nearest(points)):
                np.testing.assert_array_equal(whole, split)
        self.assertEqual(surface.nearest(np.empty((0, 3)))[1].shape, (0, 3))

    def test_shared_edge_takes_the_face_nearest_the_hint(self):
        surface = TriangleSurface(box())
        edge = np.tile([[0.2, 0.1, 0.1]], (2, 1))       # where +x meets +z
        _, _, normal, _ = surface.nearest(edge, normal_hints=[[1.0, 0, 0.2], [0.2, 0, 5.0]])
        np.testing.assert_allclose(normal, [[1.0, 0, 0], [0, 0, 1.0]], atol=1e-12)

    def test_the_inside_of_a_body_is_no_side_of_a_sheet(self):
        """Not even where its sides share no corners, so that each of them is an open piece of its own."""
        turn = lambda count: 2.0 * np.pi * np.arange(count + 1) / count
        round_edge = lambda count, height, start=0.0: np.stack(
            [np.cos(turn(count) + start), np.sin(turn(count) + start), 0.0 * turn(count) + height], axis=1)

        def cap(count, height, start=0.0):
            edge = round_edge(count, height, start)
            return np.stack([edge[:-1], edge[1:], np.broadcast_to([0.0, 0.0, height], edge[1:].shape)], axis=1)

        low, high = round_edge(36, 0.0), round_edge(36, 6.0)
        tube = np.concatenate([np.stack([low[:-1], low[1:], high[1:]], axis=1), np.stack([low[:-1], high[1:], high[:-1]], axis=1)])
        fin = np.array([[[1.0, 0.0, 1.0], [2.0, 0.0, 1.0], [2.0, 0.0, 3.0]], [[1.0, 0.0, 1.0], [2.0, 0.0, 3.0], [1.0, 0.0, 3.0]]])
        ways = lambda way: np.array([way, np.negative(way)], float)
        for name, count, start in (("the same corners", 36, 0.0), ("turned a little", 36, 0.03), ("finer", 72, 0.0), ("coarser", 20, 0.0)):
            for drawn in (1, -1):
                surface = TriangleSurface(np.concatenate([tube, cap(count, 6.0, start), cap(36, 0.0)[:, ::-1], fin[:, ::drawn]]))
                normals = lambda place, way: surface.nearest([place] * 2, normal_hints=ways(way))[2]
                with self.subTest(name, drawn=drawn):
                    np.testing.assert_allclose(normals([0.5, 0.1, 6.0], [0, 0, 1]), [[0, 0, 1]] * 2, atol=1e-12)
                    np.testing.assert_allclose(normals([1.5, 0.0, 2.0], [0, 1, 0]), ways([0, 1, 0]), atol=1e-12)
                    # Its root lies on the tube: the direction still gives the side.
                    np.testing.assert_allclose(normals([1.0, 0.0, 2.0], [0, 1, 0]), ways([0, 1, 0]), atol=1e-12)

    def test_long_thin_facets_do_not_draw_in_the_whole_mesh(self):
        body = revolved([[0, 4.0], [0.3, 4.0], [0.3, 0.0], [0, 0.0]])
        angle = np.linspace(0.0, 2.0 * np.pi, 500)
        points = np.column_stack([0.3 * np.cos(angle), 0.3 * np.sin(angle), 0 * angle + 1.0])
        surface, tested = TriangleSurface(body), []
        test = TriangleSurface._closest_on_triangles
        with mock.patch.object(TriangleSurface, "_closest_on_triangles", staticmethod(
                lambda point, tris: tested.append(len(tris)) or test(point, tris))):
            surface.nearest(points)
        self.assertLess(sum(tested), 12 * len(points))

    @unittest.skipUnless(native_rays.available(), "the ray library is for 64-bit Windows and Linux")
    def test_rays_in_the_library_equal_those_in_numpy(self):
        triangles, rng = scattered_triangles(400), np.random.default_rng(8)
        sheet = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[1, 0, 0], [1, 1, 0], [0, 1, 0]]], float)
        both_sides = np.concatenate([sheet[:, ::-1] + [0, 0, 1e-8], sheet, sheet + [0, 0, 1.0]])
        for mesh in (triangles, both_sides, box(), sheet[:1]):
            occluder, count = Occluder(mesh), 3000
            # Aimed at places on the mesh, some of them on an edge or corner, some along an axis.
            weight = rng.dirichlet(np.ones(3), count)
            weight[:300], weight[300:600] = (0.5, 0.5, 0.0), (1.0, 0.0, 0.0)
            look = rng.normal(size=(count, 3))
            look[::3] = np.eye(3)[rng.integers(3, size=1000)] * rng.choice([-1.0, 1.0], (1000, 1))
            look /= np.linalg.norm(look, axis=1)[:, None]
            start = np.einsum("ni,nij->nj", weight, mesh[rng.integers(len(mesh), size=count)])
            start -= rng.choice([0.0, 1.0], (count, 1)) * rng.random((count, 1)) * look * occluder.diag
            found = []
            for native in (True, False):
                with mock.patch.object(native_rays, "ENABLED", native):
                    found.append((occluder._rays_clear(start, look, occluder.bias, None),
                                  *occluder.nearest(start, look, occluder.bias)))
            (clear, face, reach), (clear_, face_, reach_) = found
            np.testing.assert_array_equal(clear, clear_)
            np.testing.assert_array_equal(np.isfinite(reach), ~clear)
            np.testing.assert_allclose(reach, reach_, rtol=0.0, atol=1e-10 * occluder.diag)
            # On an edge the rounding may choose between the triangles there.
            self.assertGreater(np.mean(face == face_), 0.95)
        with self.assertRaises(InterruptedError):
            occluder.nearest(start, look, 0.0, lambda: True)

    def test_shadows_equal_testing_every_triangle(self):
        triangles, rng = scattered_triangles(120), np.random.default_rng(6)
        occluder = Occluder(triangles)
        starts = rng.normal(size=(30, 3))
        ends = starts + 0.6 * rng.normal(size=(30, 3))
        looks = np.concatenate([rng.normal(size=(12, 3)), np.eye(3), -np.eye(3)])
        looks /= np.linalg.norm(looks, axis=1)[:, None]

        normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])

        def blocked(origin, look):
            """Meet each plane, then check which side of every edge that is."""
            facing = np.flatnonzero(np.abs(normal @ look) > 1e-12)
            corner, n = triangles[facing], normal[facing]
            distance = np.sum((corner[:, 0] - origin) * n, axis=1) / (n @ look)
            meet = (origin + distance[:, None] * look)[:, None]
            side = np.sum(np.cross(np.roll(corner, -1, axis=1) - corner, meet - corner)
                          * n[:, None], axis=2)
            return bool(np.any(np.all(side > 0, axis=1) & (distance > occluder.bias)))

        lines = occluder.visible_lines(starts, ends, looks)
        whole, piece, look, low, high = lines.looks(0, len(looks))
        self.assertEqual(lines.shape, (30, len(looks)))
        self.assertTrue(np.all(high > low))
        self.assertGreater(len(piece), 50)
        for at in (0.03, 0.31, 0.64, 0.97):
            here = starts + at * (ends - starts)
            expected = np.array([[not blocked(point, look) for look in looks] for point in here])
            traced = whole.copy()
            inside = (low < at) & (at < high)
            traced[piece[inside], look[inside]] = True
            np.testing.assert_array_equal(traced, expected)
            np.testing.assert_array_equal(occluder.visible_many(here, looks), expected.T)
            facing = rng.normal(size=here.shape)
            np.testing.assert_array_equal(
                occluder.visible_many_packed(here, looks, facing_normals=facing).to_dense(),
                expected & (facing @ looks.T > 0))
        patches, seen = self.small_blocks(), []
        with patches[0], patches[1], patches[2], patches[3]:
            split = occluder.visible_lines(
                starts, ends, looks, progress_callback=lambda *step: seen.append(step))
        self.assertEqual(seen[-1], (len(looks), len(looks)))
        self.assertGreater(len(seen), 5)
        parts = [split.looks(i, i + 1) for i in range(len(looks))]
        np.testing.assert_array_equal(np.hstack([part[0] for part in parts]), whole)
        for column, values in ((1, piece), (3, low), (4, high)):
            np.testing.assert_array_equal(np.concatenate([part[column] for part in parts]), values)
        with self.assertRaises(InterruptedError):
            occluder.visible_lines(starts, ends, looks, cancel_check=lambda: True)
        # Edge-on looks, from three heights at once and from each one: along the skin, from that height.
        up = rng.normal(size=starts.shape)
        up /= np.linalg.norm(up, axis=1)[:, None]
        heights, angle = np.array([0.0, 0.1, 0.4]), 8.0
        rise = up @ looks.T
        level = np.abs(rise) <= np.sin(np.radians(angle))
        self.assertGreater(level.sum(), 50)
        middle = 0.5 * (starts + ends)
        with patches[0], patches[1], patches[2], patches[3]:
            lines = occluder.visible_lines(starts, ends, looks, facing_normals=up, edge_on=(heights, angle))
            points = occluder.visible_many_packed(
                middle, looks, facing_normals=up, edge_on=(middle, up, np.outer(heights, np.ones(len(up))), angle))
        for i, height in enumerate(heights):
            expected = np.array([[not blocked(middle[row] + height * up[row], look - (look @ up[row]) * up[row])
                                  if level[row, column] else rise[row, column] > 0 and not blocked(middle[row], look)
                                  for column, look in enumerate(looks)] for row in range(len(up))])
            whole, piece, look, low, high = lines.at(i).looks(0, len(looks))
            traced, inside = whole.copy(), (low < 0.5) & (0.5 < high)
            traced[piece[inside], look[inside]] = True
            np.testing.assert_array_equal(traced, expected)
            np.testing.assert_array_equal(points.at(i).to_dense(), expected)
            alone = occluder.visible_lines(starts, ends, looks, facing_normals=up, edge_on=(height, angle))
            for column, values in zip(alone.looks(0, len(looks)), (whole, piece, look, low, high)):
                np.testing.assert_allclose(column, values, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
