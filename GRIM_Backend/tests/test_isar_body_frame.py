"""Check that ISAR places scatterers where the dataset's declared frame puts them."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

from GRIM_Backend.datasets.constants import SENTRI_FAR_FIELD_METADATA
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import crop_dataset, flip_phase, regrid_axis, time_gate, translate_phase_center
from GRIM_Backend.io.csv import load_flat_csv, write_flat_csv
from GRIM_Backend.isar import source_frame
from GRIM_Backend.isar.geometry import image_axis_labels
from GRIM_Backend.isar.mask_geometry import load_mask, save_mask
from GRIM_Backend.isar.masking import image_from_band
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest

GHOST_ROOT = Path(__file__).resolve().parents[2] / "tools" / "GHOST"
C0 = 299_792_458.0
FREQUENCY = np.linspace(8.0e9, 12.0e9, 41)
FULL_CIRCLE = np.arange(0.0, 360.0, 1.0)
POINT = (0.30, 0.12)
BOR = {"phase_reference": "drawing origin (0,0,0), exp(+jwt), monostatic exp(+2jk d.r)"}
GHOST_2D = {"imaging_coordinate_convention": source_frame.GHOST_FRAME}


def point_field(azimuth, *, receding=False, point=POINT):
    """Two-way field of a unit point: toward the radar, or GRIM's undeclared law."""
    a, (x, y) = np.deg2rad(azimuth)[:, None], point
    path = -(x * np.sin(a) + y * np.cos(a)) if receding else x * np.cos(a) + y * np.sin(a)
    return np.exp(4j * np.pi / C0 * FREQUENCY[None, :] * path)


def dataset(azimuth, field, extra=None):
    return RcsGrid(azimuth, [0.0], FREQUENCY / 1.0e9, ["VV"], rcs=field[:, None, :, None],
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}, extra=dict(extra or {}))


def image(grid, **options):
    options.setdefault("scene_half_extent_m", (0.6, 0.6))
    return form_isar(grid, **options)[0][0]


def peak(band):
    """Return the peak in the image's own axes and in body X/Y."""
    magnitude = np.nan_to_num(np.abs(np.asarray(band["magnitude"])))
    i, j = np.unravel_index(magnitude.argmax(), magnitude.shape)
    local = np.array([band["x_range"][i], band["y_range"][j]])
    contract = band["image_contract"]
    return local, local @ np.array([contract["cross_range_basis"][:2], contract["range_basis"][:2]])


class PositionChecks(unittest.TestCase):
    def assertNear(self, actual, expected, tolerance=0.012):
        self.assertLess(np.max(np.abs(np.asarray(actual) - expected)), tolerance, (actual, expected))


class BodyFrame(PositionChecks):
    def test_composite_uses_each_declared_body_frame(self):
        for name, extra in (("vehicle", SENTRI_FAR_FIELD_METADATA), ("bor", BOR), ("ghost 2d", GHOST_2D)):
            with self.subTest(name):
                band = image(dataset(FULL_CIRCLE, point_field(FULL_CIRCLE), extra), aperture_mode="composite")
                self.assertNear(peak(band)[0], POINT)
                self.assertEqual(image_axis_labels(band, "m"),
                                 ("Body X → azimuth 0° (m)", "Body Y → azimuth 90° (m)"))

    def test_full_circle_backprojection_uses_the_body_frame(self):
        azimuth = np.arange(0.0, 360.0, 2.0)
        band = image(dataset(azimuth, point_field(azimuth), SENTRI_FAR_FIELD_METADATA),
                     aperture_mode="coherent", scene_half_extent_m=(0.35, 0.2))
        self.assertNear(peak(band)[0], POINT)

    def test_sectors_map_back_to_the_same_body_point(self):
        for center in (0.0, 37.0, 250.0):
            azimuth = np.linspace(center - 6.0, center + 6.0, 61)
            grid = dataset(azimuth, point_field(azimuth), SENTRI_FAR_FIELD_METADATA)
            for reconstruction in ("fast", "accurate", "backprojection"):
                for flip_x in (False, True):
                    with self.subTest(center=center, reconstruction=reconstruction, flip_x=flip_x):
                        band = image(grid, reconstruction=reconstruction, aperture_mode="coherent", flip_x=flip_x)
                        self.assertNear(peak(band)[1], POINT, 0.02)
                        self.assertEqual(image_axis_labels(band, "m")[1], f"Range at {center:g}° (m)")
                        np.testing.assert_allclose(band["az_values"][[0, -1]], azimuth[[0, -1]])

    def test_phase_center_and_image_share_axes(self):
        for name, extra, field in (
            ("undeclared", {}, point_field(FULL_CIRCLE)),
            ("vehicle", SENTRI_FAR_FIELD_METADATA, point_field(FULL_CIRCLE)),
            ("-jwt", {"time_convention": "exp(-jwt)"}, point_field(FULL_CIRCLE).conj()),
        ):
            with self.subTest(name):
                moved = translate_phase_center(dataset(FULL_CIRCLE, field, extra), x_m=0.1, y_m=0.05, z_m=0.0)
                self.assertNear(peak(image(moved, aperture_mode="composite"))[0], (0.20, 0.07))

    def moved(self, x=0.1, y=0.05, azimuth=FULL_CIRCLE, frequency=slice(None)):
        grid = dataset(azimuth, point_field(azimuth))
        grid = grid.axis_crop(frequencies=grid.frequencies[frequency])
        return translate_phase_center(grid, x_m=x, y_m=y, z_m=0.0)

    def test_later_operations_keep_the_frame_of_moved_data(self):
        moved = self.moved()
        results = {
            "crop": crop_dataset(moved, frequency_range=(8.5, 11.5)),
            "wrap": moved.wrap_azimuth("-180_180"),
            "regrid": regrid_axis(moved, "frequency", start=8.0, stop=12.0, step=0.1),
            "time gate": time_gate(moved, start_m=-0.7, stop_m=0.7),
            "join": RcsGrid.join_many(self.moved(frequency=slice(0, 21)), self.moved(frequency=slice(21, None))),
            "stitch": RcsGrid.stitch_many(self.moved(frequency=slice(0, 25)), self.moved(frequency=slice(20, None))),
            "coherent sum": moved.coherent_add(self.moved()),
        }
        for unit, scale in (("deg", 1.0), ("rad", np.pi / 180.0)):
            with tempfile.TemporaryDirectory() as folder:
                source = moved if unit == "deg" else moved.convert_axis_units(azimuth="rad")
                path = Path(folder) / "moved.csv"
                write_flat_csv(source, path, include_phase=True)
                results[f"csv {unit}"] = load_flat_csv(path, RcsGrid, None)
        for name, result in results.items():
            with self.subTest(name):
                self.assertNear(peak(image(result, aperture_mode="composite"))[0], (0.20, 0.07))
                record = json.loads(result.extra["phase_center_translation_json"])
                np.testing.assert_allclose(record["total_offset_m"], [0.1, 0.05, 0.0])

    def test_offsets_that_no_longer_hold_are_forgotten(self):
        for name, result in (("other offset", self.moved().coherent_add(self.moved(x=0.2))),
                             ("shifted", self.moved().shift_azimuth(30.0)),
                             ("mirrored", self.moved().mirror_about_azimuth(0.0))):
            with self.subTest(name):
                self.assertNotIn("total_offset_m", json.loads(result.extra["phase_center_translation_json"]))
                self.assertEqual(source_frame.source_frame(result), source_frame.VEHICLE_FRAME)
        shifted = self.moved().shift_azimuth(30.0)
        self.assertNear(peak(image(shifted, aperture_mode="composite"))[0],
                        np.array([[np.cos(np.pi / 6), -0.5], [0.5, np.cos(np.pi / 6)]]) @ (0.20, 0.07))

        flipped = translate_phase_center(self.moved(), x_m=0.1, y_m=0.0, z_m=0.0)
        for name, result in (("flipped", flip_phase(flipped)),
                             ("shifted and moved again", translate_phase_center(shifted, x_m=0.1, y_m=0.0, z_m=0.0))):
            with self.subTest(name):
                self.assertNotIn("total_offset_m", json.loads(result.extra["phase_center_translation_json"]))

    def test_swapped_angles_are_not_the_body_axes(self):
        grid = translate_phase_center(dataset(FULL_CIRCLE[:3], point_field(FULL_CIRCLE[:3])), x_m=0.1, y_m=0.0, z_m=0.0)
        self.assertIsNone(source_frame.source_frame(grid.swap_elevation_azimuth()))

    def test_a_sum_with_another_declaration_of_the_same_frame(self):
        moved = self.moved()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "moved.csv"
            write_flat_csv(moved, path, include_phase=True)
            table = load_flat_csv(path, RcsGrid, None)
        body = dataset(FULL_CIRCLE, point_field(FULL_CIRCLE, point=(0.20, 0.07)), SENTRI_FAR_FIELD_METADATA)
        for name, other in (("table without a time convention", table), ("declared vehicle frame", body)):
            for order, result in (("moved first", moved.coherent_add(other)), ("moved second", other.coherent_add(moved))):
                with self.subTest(name, order=order):
                    self.assertNear(peak(image(result, aperture_mode="composite"))[0], (0.20, 0.07))
        opposite = translate_phase_center(dataset(
            FULL_CIRCLE, point_field(FULL_CIRCLE).conj(), {"time_convention": "exp(-jwt)"}), x_m=0.1, y_m=0.05, z_m=0.0)
        self.assertIsNone(RcsGrid._shared_phase_center_translation([moved, opposite]))

    def test_one_input_without_the_frame_declares_none(self):
        plain = dataset(FULL_CIRCLE, point_field(FULL_CIRCLE))
        self.assertIsNone(source_frame.source_frame(self.moved().coherent_add(plain)))

    def test_a_table_without_moved_data_keeps_its_columns(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "plain.csv"
            write_flat_csv(dataset(FULL_CIRCLE[:2], point_field(FULL_CIRCLE[:2])), path, include_phase=True)
            self.assertNotIn("direction_convention", path.read_text(encoding="utf-8").splitlines()[0])

    def test_undeclared_data_keeps_the_existing_frame(self):
        band = image(dataset(FULL_CIRCLE, point_field(FULL_CIRCLE, receding=True)), aperture_mode="composite")
        self.assertNear(peak(band)[0], POINT)
        self.assertEqual(image_axis_labels(band, "m"), ("Cross-Range at 0° (m)", "Down-Range at 0° (m)"))

    def test_other_declarations_are_not_guessed(self):
        roll_axis = "origin=(0,0,0) vehicle frame, convention=exp(+jwt), coherent total far-field amplitude (body+features)"
        for extra in ({"phase_reference": roll_axis},
                      dict(SENTRI_FAR_FIELD_METADATA, range_phase_convention="exp(+j2kR)"),
                      dict(SENTRI_FAR_FIELD_METADATA, time_convention="exp(-jwt)"),
                      {"phase_center_translation_json": "not json"}):
            grid = dataset(FULL_CIRCLE, point_field(FULL_CIRCLE), extra)
            self.assertIsNone(source_frame.source_frame(grid), extra)

    def test_masks_do_not_cross_body_frames(self):
        masks = []
        for extra in (SENTRI_FAR_FIELD_METADATA, {}):
            grid = dataset(FULL_CIRCLE, point_field(FULL_CIRCLE), extra)
            masks.append(image_from_band(image(grid, aperture_mode="composite"),
                                         dict(dataset=grid, pol_idx=0, elevation_deg=0.0, unit_name="m")))
        square = np.array([[0.2, 0.0], [0.4, 0.0], [0.4, 0.2], [0.2, 0.2]])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "mask.csv"
            save_mask(path, masks[0], square)
            np.testing.assert_allclose(load_mask(path, masks[0])[0][:4], square, atol=1e-12)
            with self.assertRaisesRegex(ValueError, "different body X/Y frame"):
                load_mask(path, masks[1])


class DownRange(PositionChecks):
    """Down-range is positive away from the radar, whatever kind of file holds the data."""

    def downrange(self, grid, **options):
        """Range of the peak in Azimuth vs. Downrange, at the azimuth in the middle."""
        selection = np.arange(len(grid.azimuths)), [0], np.arange(len(grid.frequencies)), [0]
        request = PlotRequest("az_vs_range", grid, (PlotPlan("file", grid, selection),),
                              options=dict({"window": "Hanning", "unit_scale": 1.0}, **options))
        panel = prepare_azimuth_range(request).items[0]
        return panel["range_axis"][panel["display"][len(grid.azimuths) // 2].argmax()]

    def test_a_point_is_on_the_same_side_in_every_plot_and_in_the_time_gate(self):
        azimuth = np.arange(-6.0, 6.1, 0.5)
        toward = point_field(azimuth, point=(0.3, 0.0))
        solver = {"complex_field_domain": "2d_layer_potential_bare_integral_amplitude_B",
                  "phase_reference": "origin=(0,0), convention=exp(+jwt)"}
        reverse = {"time_convention": "exp(-jwt)"}
        for name, field, extra in (
                ("undeclared", toward, {}), ("vehicle", toward, SENTRI_FAR_FIELD_METADATA), ("bor", toward, BOR),
                ("ghost 2d", toward, GHOST_2D), ("ghost 2d by its field", toward, solver),
                ("exp(-jwt)", toward.conj(), reverse), ("ghost 2d, exp(-jwt)", toward.conj(), {**GHOST_2D, **reverse})):
            with self.subTest(name):
                grid = dataset(azimuth, field, extra)
                self.assertEqual(source_frame.is_ghost_frame(grid), name.startswith("ghost"))
                self.assertNear(self.downrange(grid), -0.3)
                self.assertNear(self.downrange(grid, flip_y=True), 0.3)
                self.assertNear(peak(image(grid))[0], (0.0, -0.3))
                near, far = (np.nanmean(time_gate(grid, start_m=start, stop_m=start + 0.4).power) for start in (-0.5, 0.1))
                self.assertGreater(near, 0.5)
                self.assertLess(far, 0.01)

    def test_a_cylinder_from_the_ghost_solver(self):
        sys.path.insert(0, str(GHOST_ROOT))
        self.addCleanup(sys.path.remove, str(GHOST_ROOT))
        from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
        from ghost_backend.io.grim import export_result_to_grim
        from ghost_backend.twod.solver import solve_monostatic_rcs_2d
        angle = -2.0 * np.pi * np.arange(24) / 24
        corners = np.column_stack((0.3 + 0.01 * np.cos(angle), 0.01 * np.sin(angle)))
        lines = [" ".join(f"{value:.12g}" for value in (*a, *b)) for a, b in zip(corners, np.roll(corners, -1, axis=0))]
        geometry = build_geometry_snapshot(*parse_geometry("\n".join(
            ["Title: cylinder", "Segment: metal", "properties: 2 1 0 0 0", *lines, "IBCS_Resistances:", "", "Dielectrics:", ""])))
        for middle, expected in ((0.0, -0.31), (180.0, 0.29)):
            with self.subTest(azimuth=middle), tempfile.TemporaryDirectory() as folder:
                result = solve_monostatic_rcs_2d(geometry, (FREQUENCY[::2] / 1.0e9).tolist(),
                                                 [middle - 1.0, middle, middle + 1.0], geometry_units="meters")
                grid = RcsGrid.load(export_result_to_grim(result, str(Path(folder) / "cylinder.grim"))[0])
                self.assertTrue(source_frame.is_ghost_frame(grid))
                self.assertNear(self.downrange(grid), expected)


class AssemblyExport(PositionChecks):
    """Use GHOST's exporter so a changed producer convention fails here."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(GHOST_ROOT))
        cls.addClassCleanup(sys.path.remove, str(GHOST_ROOT))
        from ghost_backend.assembly import fields
        from ghost_backend.geometry.frames import to_axis_frame
        cls.fields, cls.to_solver = fields, staticmethod(to_axis_frame)

    def test_producer_phase_references_are_recognized(self):
        self.assertEqual(set(source_frame._VEHICLE_PHASE_REFERENCES),
                         {self.fields.RADAR_COMPONENT_PHASE_REFERENCE, self.fields.BOR_BODY_PHASE_REFERENCE})

    def test_exported_points_image_at_their_cad_positions(self):
        azimuth, elevation = np.arange(0.0, 361.0, 30.0), np.arange(-90.0, 91.0, 10.0)
        amplitude = np.zeros((len(azimuth), len(elevation), len(FREQUENCY), 3), complex)
        amplitude[..., :2] = 1.0 / np.sqrt(4.0 * np.pi)
        pattern = dict(azimuths=azimuth, elevations=elevation, frequencies=FREQUENCY / 1.0e9,
                       polarizations=["VV", "HH", "VH"], amp=amplitude,
                       **self.fields.point_pattern_convention_metadata())
        # CAD +y is the nose (azimuth 0°); CAD +x is right (azimuth -90°).
        for cad, body in (((0.0, 0.35, 0.0), (0.35, 0.0)), ((0.20, 0.0, 0.0), (0.0, -0.20))):
            with self.subTest(cad=cad), tempfile.TemporaryDirectory() as folder:
                point = dict(pattern=pattern, location=self.to_solver(np.array(cad)),
                             aperture_normal=self.to_solver(np.array([0.0, 0.0, 1.0])))
                path = self.fields.export_radar_grim(
                    str(Path(folder) / "point"), bor_result=None, placements=(), points=[point],
                    frequencies_ghz=FREQUENCY / 1.0e9, azimuths_deg=FULL_CIRCLE, elevations_deg=[10.0])
                band = image(RcsGrid.load(path), aperture_mode="composite", polarization_index=1)
                self.assertNear(peak(band)[0], body)


if __name__ == "__main__":
    unittest.main()
