"""Assembly placement checks: cross-pol sign, nose azimuth and line shadows."""
import csv
import json
from pathlib import Path
import struct
import tempfile
import unittest

import numpy as np

from ghost_backend.assembly import fields, workflow
from ghost_backend.assembly.expand_wing_sections import _load_base
from ghost_backend.assembly.inspector import ContributionInspector
from ghost_backend.assembly.line_expansion import (
    C0, SeamCoefficients, expand_perimeter, prepare_perimeter_frame,
)
from ghost_backend.data_tools.cem_tools.native_samples import decode_native_samples
from ghost_backend.geometry.line_visibility import skin_height_along_pieces
from ghost_backend.geometry.occlusion import Occluder
from ghost_backend.geometry.surface import TriangleSurface
from ghost_backend.io.grim import _save_grim_npz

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
    frequencies = np.array([frequency])
    field = np.empty((len(angles), 1, 1, 2), complex)
    field[:, 0, 0, 0] = 0.01 * (1.0 + 0.5 * np.cos(np.radians(angles)))
    field[:, 0, 0, 1] = 0.02j * np.exp(0.4j * np.radians(angles))
    k = 2.0 * np.pi * frequencies * 1e9 / C0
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
                              rcs_log_unit="dBsm", rcs_linear_quantity="sigma_2d")),
    ), str(path))


def box(size=(0.4, 1.0, 0.2)):
    """Closed CAD box centred on the origin, outward normals."""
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


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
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

    def test_wing_expansion_loads_the_same_field(self):
        conic = self.rewrite(self.native, "conic.grim", as_conic)
        _, native, _ = _load_base(str(self.native))
        payload, converted, _ = _load_base(str(conic))
        np.testing.assert_array_equal(native, converted)
        np.testing.assert_array_equal(amplitude(payload), converted)
        self.assertEqual(str(payload["polarization_basis"]), "earth V/H")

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

    def test_nose_azimuth_is_reported_until_it_is_stated(self):
        body = self.body("body.grim", [0.0, 90.0])
        self.assertTrue(any("azimuth 0 is taken as the nose" in text
                            for text in self.plan(body).validation_warnings))
        self.assertFalse(any("nose" in text.lower()
                             for text in self.plan(body, nose_azimuth_deg=0.0).validation_warnings))
        for source in ("SENTRi compact MHz RCS table", "CST wide theta/phi table"):
            solver = self.dir / "solver.grim"
            with np.load(body, allow_pickle=False) as data, open(solver, "wb") as stream:
                np.savez(stream, source_format=source,
                         elevation_coordinate_convention="grim_elevation_waterline_zero_top_positive",
                         **{key: data[key] for key in data.files})
            self.assertTrue(any("set Nose azimuth to 90" in text
                                for text in self.plan(solver).validation_warnings), source)
        with self.assertRaisesRegex(ValueError, "Nose azimuth"):
            self.plan(body, nose_azimuth_deg=float("nan"))

    def test_second_batch_reports_a_different_nose_azimuth(self):
        first = self.plan(self.body("body.grim", [0.0, 90.0]), "one.grim", nose_azimuth_deg=90.0)
        workflow.execute_feature_assembly(first)
        write_lines(self.dir / "more.csv", [
            ["rear", "seam", 1, -0.1, -0.5, 0.0, 0.1, -0.5, 0.0, 0, -1, 0, 0, -1, 0]])
        more = dict(line_locations_csv=str(self.dir / "more.csv"))
        self.assertTrue(any("at azimuth 90 deg, and this build uses 0" in text for text in
                            self.plan(self.dir / "one.grim", "two.grim", **more).validation_warnings))
        self.assertFalse(any("this build uses" in text for text in self.plan(
            self.dir / "one.grim", "two.grim", nose_azimuth_deg=90.0, **more).validation_warnings))

    def test_inspector_matches_the_saved_vehicle_for_a_conic_body(self):
        body = self.rewrite(self.body("body.grim", [0.0, 60.0]), "conic.grim", as_conic)
        plan = self.plan(body, nose_azimuth_deg=0.0)
        self.assertTrue(any("VH and HV changed sign" in text for text in plan.validation_warnings))
        workflow.execute_feature_assembly(plan)
        sample = ContributionInspector().evaluate(plan, GHZ, 60.0, 20.0)
        saved = amplitude(load(plan.output_path))[1, 2, 0]
        np.testing.assert_allclose(sample["body"] + sample["fields"].sum(axis=0), saved, atol=1e-12)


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
        count = max(1, int(np.ceil(200 / len(length))))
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
            for row, low, high in zip(*occluder.visible_line_intervals(
                    start + offset, start + offset + tangent * length[:, None], look)):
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
        options = dict(segment_normals=placement["segment_normals"],
                       max_piece_length_m=placement["max_piece_length_m"])
        free = expand_perimeter(placement["perimeter"], seam, None, directions, **options)
        shadowed = expand_perimeter(placement["perimeter"], seam, None, directions,
                                    occluder=Occluder(triangles),
                                    shadow_points=placement["shadow_points"], **options)
        for key in free:
            np.testing.assert_allclose(shadowed[key], free[key], atol=2e-2 * np.abs(free[key]).max())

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


if __name__ == "__main__":
    unittest.main()
