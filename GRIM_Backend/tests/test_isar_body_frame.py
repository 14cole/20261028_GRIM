"""Check that ISAR places scatterers where the dataset's declared frame puts them."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

from GRIM_Backend.datasets.constants import SENTRI_FAR_FIELD_METADATA
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import translate_phase_center
from GRIM_Backend.isar import source_frame
from GRIM_Backend.isar.geometry import image_axis_labels
from GRIM_Backend.isar.mask_geometry import load_mask, save_mask
from GRIM_Backend.isar.masking import image_from_band
from GRIM_Backend.plotting.modes.isar_mode import form_isar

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
