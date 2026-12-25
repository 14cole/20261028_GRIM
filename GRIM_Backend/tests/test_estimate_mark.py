"""Check that results from a body response estimated from a mesh stay marked as an estimate."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from GRIM_Backend.datasets import transforms
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.statistics_bands import band_statistics_dataset
from GRIM_Backend.isar.masking import _cut_results, image_from_band
from test_isar_formation import image

KEY = "component_provenance_json"
AZIMUTH, FREQUENCY = np.linspace(-5.0, 5.0, 21), np.linspace(9.0e9, 11.0e9, 21)


def record(mesh):
    return json.dumps({"schema": "ghost.assembly.mesh-estimate.v1", "mesh": mesh})


def grid(level=1.0, mark=None, azimuth=AZIMUTH):
    turn = np.exp(1j * np.arange(len(azimuth)))[:, None, None, None]
    extra = {"phase_reference": "origin", "time_convention": "exp(+jwt)"}
    if mark is not None:
        extra[KEY] = np.asarray(mark)
    return RcsGrid(azimuth, [-1.0, 0.0], FREQUENCY, ["VV", "HH"], rcs=level * turn * np.ones((1, 2, 21, 2)),
                   extra=extra, units={"azimuth": "deg", "elevation": "deg", "frequency": "Hz"})


def mesh_of(result):
    """The mesh named by a result's mark, also after it was saved and opened again."""
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "result.grim"
        result.save(str(file))
        kept = [json.loads(str(np.asarray(item.extra[KEY]).item()))["mesh"] if KEY in item.extra else None
                for item in (result, RcsGrid.load(str(file)))]
    assert kept[0] == kept[1], kept
    return kept[0]


class EstimateMark(unittest.TestCase):
    def setUp(self):
        self.body, self.solved = grid(2.0, record("body.stl")), grid()

    def test_results_of_one_file(self):
        body = self.body
        actions = {
            "crop": lambda: body.axis_crop(azimuths=AZIMUTH[2:9]),
            "shift": lambda: body.shift_azimuth(30.0),
            "wrap": lambda: body.wrap_azimuth("0_360"),
            "mirror": lambda: body.mirror_about_azimuth(0.0),
            "decimate": lambda: transforms.decimate_axis(body, axis="azimuth", factor=2),
            "regrid": lambda: transforms.regrid_axis(body, "azimuth", values=np.arange(-4.0, 4.0, 0.3)),
            "medianize": lambda: transforms.medianize_azimuth(body, window_degrees=2.0, slide_degrees=1.0),
            "offset": lambda: transforms.offset_db(body, 3.0),
            "time gate": lambda: transforms.time_gate(body, start_m=-0.3, stop_m=0.3),
            "phase center": lambda: transforms.translate_phase_center(body, x_m=0.1, y_m=0.0, z_m=0.0),
            "statistics": lambda: body.statistics_dataset("mean", axes=("azimuth",)),
            "band statistics": lambda: band_statistics_dataset(body),
            "2-D": lambda: transforms.convert_extrusion(body, to="dbke", length_m=1.0),
        }
        for name, action in actions.items():
            with self.subTest(name):
                self.assertEqual(mesh_of(action()), "body.stl")

    def test_results_of_several_files(self):
        body, solved = self.body, self.solved
        beside = grid(azimuth=AZIMUTH + 20.0)
        actions = {
            "coherent add": lambda a, b: a.coherent_add(b),
            "coherent add many": lambda a, b: a.coherent_add_many(solved, b),
            "coherent subtract": lambda a, b: a.coherent_subtract(b),
            "coherent divide": transforms.coherent_divide,
            "support reference": lambda a, b: a.support_referenced_difference(b),
            "incoherent add": lambda a, b: a.incoherent_add(b),
            "difference in dB": lambda a, b: a.arithmetic_db_subtract(b),
            "join": lambda a, b: RcsGrid.join_many(beside, a, b, overlap="first"),
            "merge": lambda a, b: RcsGrid.stitch_many(a, b, policy="power-mean"),
        }
        for name, action in actions.items():
            for order in ((body, solved), (solved, body)):
                with self.subTest(name, estimate_first=order[0] is body):
                    self.assertEqual(mesh_of(action(*order)), "body.stl")
                    self.assertIsNone(mesh_of(action(solved, grid(0.5))))
        two = body.coherent_add(grid(1.0, record("wing.stl")))
        self.assertEqual(mesh_of(two), "body.stl")
        self.assertNotIn(KEY, self.solved.extra)

    def test_a_file_that_gives_only_its_axes_marks_nothing(self):
        cropped = self.body.axis_crop(azimuths=AZIMUTH[:9])
        self.assertIsNone(mesh_of(self.solved.align_to(cropped, mode="intersect")))
        self.assertEqual(mesh_of(cropped.align_to(self.solved, mode="intersect")), "body.stl")
        self.assertEqual([mesh_of(item) for item in RcsGrid.overlap_many(self.solved, cropped)], [None, "body.stl"])

    def test_other_records_are_not_an_estimate(self):
        for other in ("not json", json.dumps({"schema": "another.v1"}), json.dumps(["a", "list"])):
            with self.subTest(other):
                total = grid(1.0, other).coherent_add(self.solved)
                self.assertNotIn("mesh-estimate", str(total.extra.get(KEY)))
                self.assertEqual(mesh_of(grid(1.0, other).coherent_add(self.body)), "body.stl")

    def test_mask_cut(self):
        corners = np.array([[-0.3, -0.3], [0.3, -0.3], [0.3, 0.3], [-0.3, 0.3]])
        for source, mesh in ((self.body, "body.stl"), (self.solved, None)):
            band = image_from_band(image(source, "fast"), dict(
                dataset=source, pol_idx=0, elevation_deg=-1.0, window_name="Hanning", unit_name="m",
                freq_hz=FREQUENCY))
            for _picture, radar in _cut_results(band, corners, name="cut"):
                self.assertEqual(mesh_of(radar), mesh)


if __name__ == "__main__":
    unittest.main()
