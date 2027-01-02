"""Check that a dataset's declared axes, phase laws and V direction survive the operations on it."""
from datetime import datetime
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import warnings

import numpy as np

from GRIM_Backend.datasets.constants import CONIC_VH_BASIS_CONVENTION, SENTRI_FAR_FIELD_METADATA
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.metadata import canonical_time_convention
from GRIM_Backend.datasets.phase_conventions import plot_phase_conventions
from GRIM_Backend.datasets.transforms import (coherent_divide, crop_dataset, offset_db, shift_dataset,
                                              translate_phase_center)
from GRIM_Backend.io.csv import load_flat_csv, write_flat_csv
from GRIM_Backend.isar.comparison import comparison_issues
from GRIM_Backend.isar.source_frame import GHOST_FRAME, VEHICLE_FRAME, source_frame
from GRIM_Backend.plotting.engineering_tools import dataset_cut
from GRIM_Backend.plotting.iq_tools import compare_iq
from GRIM_Backend.plotting.modes.az_vs_range_mode import _range_convention
from GRIM_Backend.plotting.modes.common import coherent_metadata_plot_warnings
from GRIM_Backend.plotting.modes.isar_mode import form_isar

C0 = 299_792_458.0
FREQUENCY = np.linspace(8.0, 12.0, 33)
TURN = np.arange(0.0, 360.0, 2.0)
POINT = (0.18, 0.06)
SENTRI = dict(SENTRI_FAR_FIELD_METADATA)
DRAWING = {"polarization_basis": "earth V/H",
           "phase_reference": "drawing origin (0,0,0), exp(+jwt), monostatic exp(+2jk d.r)"}
GHOST_2D = {"complex_field_domain": "2d_layer_potential_bare_integral_amplitude_B", "time_convention": "exp(+jwt)"}


def dataset(extra=None, azimuth=TURN, *, field=None, units=None, channels=("VH",)):
    look = np.deg2rad(azimuth)[:, None]
    if field is None:
        field = np.exp(4e9j * np.pi / C0 * FREQUENCY * (POINT[0] * np.cos(look) + POINT[1] * np.sin(look)))
    samples = np.broadcast_to(field, (len(azimuth), len(FREQUENCY)))[:, None, :, None]
    return RcsGrid(azimuth, [0.0], FREQUENCY, list(channels), rcs=np.repeat(samples, len(channels), axis=3),
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz", **(units or {})},
                   extra=dict(extra or {}))


def peak(grid):
    band = form_isar(grid, aperture_mode="coherent", reconstruction="backprojection",
                     scene_half_extent_m=(0.32, 0.32))[0][0]
    row, column = np.unravel_index(np.nanargmax(band["magnitude"]), band["magnitude"].shape)
    return band["x_range"][row], band["y_range"][column]


def through_csv(grid, **options):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "table.csv"
        write_flat_csv(grid, path, include_phase=True, **options)
        return load_flat_csv(path, RcsGrid, None), path.read_text(encoding="utf-8").splitlines()[0]


class RangeCal(unittest.TestCase):
    def test_a_declared_negative_time_sign_is_refused(self):
        ones = np.ones((1, 1), dtype=complex)
        for time in ("exp(-jwt)", "exp(-iwt)", "exp(-i*omega*t)", "exp(-iωt)", "-jwt", "-iwt", "exp(−jωt)",
                     "e^{-jwt}", "e^(-jwt)", "exp(-j2*pi*f*t)"):
            for key in ("time_convention", "phase_reference", "amplitude_convention"):
                grid = dataset({key: time}, field=ones)
                with self.subTest(time=time, key=key), self.assertRaisesRegex(ValueError, "Range Cal uses GRIM's"):
                    grid.range_calibrate(grid, grid, 0.4)
        for time in ("exp(+jwt)", "exp(iwt)", "+iwt"):
            grid = dataset({"time_convention": time}, field=ones)
            with self.subTest(time=time):
                self.assertEqual(grid.range_calibrate(grid, grid, 0.0).rcs.shape, grid.rcs.shape)
        mixed = dataset({"time_convention": "exp(+jwt)", "phase_reference": "exp(-iwt)"}, field=ones)
        with self.assertRaisesRegex(ValueError, "contradictory"):
            mixed.range_calibrate(mixed, mixed, 0.4)

    def test_an_unrecognized_time_convention_is_refused(self):
        """It once counted as exp(+jwt), which put every return twice the offset away."""
        ones = np.ones((1, 1), dtype=complex)
        plain = dataset(field=ones)
        for time in ("physics", "exp(st)", "exp(+jwt) or exp(-jwt)"):
            odd = dataset({"time_convention": time}, field=ones)
            for trio in ((odd, plain, plain), (plain, odd, plain), (plain, plain, odd)):
                with self.subTest(time=time), self.assertRaisesRegex(ValueError, "time.convention.*Range Cal requires"):
                    trio[0].range_calibrate(*trio[1:], 0.4)
        self.assertEqual(plain.range_calibrate(plain, dataset({"time_convention": "unknown"}, field=ones), 0.4).rcs.shape,
                         plain.rcs.shape)


class CoherentSums(unittest.TestCase):
    """Add and subtract read the time convention where ISAR, Range Cal and the exports read it."""

    def test_opposite_time_conventions_are_refused_in_every_field_and_spelling(self):
        """Two identical 0 dBsm targets once left up to +6 dBsm."""
        plus = dataset({"time_convention": "exp(+jwt)", "phase_reference": "origin"})
        for extra in ({"phase_reference": "origin, exp(-jwt)"}, {"amplitude_convention": "sqrt(sigma), exp(-iωt)"},
                      {"time_convention": "exp(−jwt)"}, {"time_convention": "e^{-jwt}"},
                      {"time_convention": "unknown", "phase_reference": "origin, exp(-jwt)"},
                      {"phase_reference": "arbitrary origin, exp(-jwt)"}, {"time_convention": "exp(-jwt), unverified"}):
            minus = dataset(extra, field=np.conj(plus.rcs[:, 0, :, 0]))
            for combine in (plus.coherent_subtract, plus.coherent_add, plus.coherent_add_many,
                            lambda other: coherent_divide(plus, other),
                            lambda other: RcsGrid.stitch_many(plus, other, policy="coherent-mean")):
                with self.subTest(**extra), self.assertRaisesRegex(ValueError, "different time conventions"):
                    combine(minus)

    def test_only_the_coherent_mean_of_an_overlap_needs_the_same_time_convention(self):
        plus, none = dataset({"time_convention": "exp(+jwt)"}, TURN[:4]), dataset({}, TURN[:4])
        minus = dataset({"time_convention": "exp(-jwt)"}, TURN[:4], field=np.conj(plus.rcs[:, 0, :, 0]))
        for policy, files in (("priority-first", (plus, minus)), ("priority-last", (plus, minus)),
                              ("power-mean", (plus, minus)), ("coherent-mean", (plus, none))):
            with self.subTest(policy):
                np.testing.assert_allclose(RcsGrid.stitch_many(*files, policy=policy).rcs_power, 1.0, rtol=1e-5)

    def test_opposite_range_phase_signs_are_refused(self):
        """Their samples are complex conjugates, as with opposite time conventions."""
        operations = {
            "add": lambda a, b: a.coherent_add(b), "add many": lambda a, b: a.coherent_add_many(a, b),
            "subtract": lambda a, b: a.coherent_subtract(b), "divide": coherent_divide,
            "mean": lambda a, b: RcsGrid.stitch_many(a, b, policy="coherent-mean")}
        minus, plus = "S~exp(-j*2*k*R)", "S~exp(+j*2*k*R)"
        both = {"time_convention": "exp(+jwt)"}
        for first, second, refused in (
                ({"range_phase_convention": minus}, {"range_phase_convention": plus}, True),
                ({"phase_law": "exp(-j2kR)"}, {"phase_law": "exp(+j2kR)"}, True),
                ({"range_phase_convention": plus}, {"phase_law": "negative two way range phase"}, True),
                ({"range_phase_convention": minus, **both}, {"range_phase_convention": plus, **both}, True),
                ({"range_phase_convention": plus}, {"phase_law": "exp(+j2kR)"}, False),
                ({"range_phase_convention": plus}, {}, False),
                ({"range_phase_convention": plus}, {"range_phase_convention": minus, "phase_law": plus}, False),
                ({"range_phase_convention": plus}, both, False)):
            for files in ((dataset(first), dataset(second)), (dataset(second), dataset(first))):
                for name, combine in operations.items():
                    with self.subTest(name, first=first, second=second):
                        if refused:
                            with self.assertRaisesRegex(ValueError, "opposite two-way range-phase signs"):
                                combine(*files)
                        else:
                            self.assertTrue(np.isfinite(combine(*files).rcs_power).all())

    def test_powers_need_no_range_phase_sign(self):
        files = [dataset({"range_phase_convention": f"S~exp({sign}j*2*k*R)"}) for sign in "-+"]
        for name, combine, expected in (
                ("add", lambda a, b: a.incoherent_add(b), 2.0), ("subtract", lambda a, b: a.incoherent_subtract(b), 0.0),
                ("mean", lambda a, b: RcsGrid.stitch_many(a, b, policy="power-mean"), 1.0),
                ("priority", lambda a, b: RcsGrid.stitch_many(a, b, policy="priority-first"), 1.0)):
            with self.subTest(name):
                np.testing.assert_allclose(combine(*files).rcs_power, expected, atol=1e-5)

    def test_range_cal_data_declares_its_convention_without_a_known_phase_center(self):
        """The phase reference then says "unspecified phase center", and once counted as no declaration at all."""
        one = dataset(field=np.ones((1, 1), dtype=complex))
        calibrated = one.range_calibrate(one, one, 0.0)
        self.assertIn("unspecified", calibrated.extra["phase_reference"])
        with self.assertRaisesRegex(ValueError, "different time conventions"):
            calibrated.coherent_subtract(dataset({"time_convention": "exp(-jwt)"}))
        self.assertEqual(plot_phase_conventions(calibrated.coherent_add(calibrated))[0], "+jwt")

    def test_the_result_keeps_a_time_convention_that_its_inputs_share(self):
        first = dataset({"time_convention": "exp(-jwt)", "phase_reference": "origin"})
        for extra in ({"time_convention": "exp(−jwt)"}, {"time_convention": "exp(-iwt)"},
                      {"phase_reference": "model origin, exp(-jwt)"}):
            for pair in ((first, dataset(extra)), (dataset(extra), first)):
                for combined in (pair[0].coherent_subtract(pair[1]), pair[0].coherent_add(pair[1]), coherent_divide(*pair)):
                    with self.subTest(**extra):
                        self.assertEqual(plot_phase_conventions(combined)[0], "-jwt")

    def test_an_analysis_cut_names_the_convention_of_any_field(self):
        for extra, named in (({"phase_reference": "origin, exp(-jwt)"}, "-jwt"), ({"time_convention": "exp(−jωt)"}, "-jwt"),
                             ({"time_convention": "exp(+jwt)", "phase_reference": "origin"}, "+jwt"), ({}, "")):
            cut = dataset_cut(dataset(extra), polarization="VH")
            with self.subTest(**extra):
                self.assertEqual(canonical_time_convention(cut.time_convention), named)

    def test_notes_on_two_datasets_go_by_the_meaning(self):
        first = dataset({"time_convention": "exp(-jwt)", "phase_reference": "origin"})
        for extra, differ in (({"time_convention": "exp(−iωt)"}, False), ({"phase_reference": "origin, exp(-jwt)"}, False),
                              ({"time_convention": "exp(+jwt)"}, True), ({"phase_reference": "origin, exp(+jwt)"}, True)):
            second = dataset(extra)
            notes = compare_iq(*(dataset_cut(grid, polarization="VH") for grid in (first, second)))["notes"]
            warned = coherent_metadata_plot_warnings([("A", first), ("B", second)])
            with self.subTest(**extra):
                self.assertEqual(any("Time-convention declarations differ" in note for note in notes), differ)
                self.assertEqual(any("time convention declarations differ" in note for note in warned), differ)
                self.assertFalse(any("time convention is unspecified" in note for note in warned))


class BodyAxes(unittest.TestCase):
    def check(self, grid):
        self.assertEqual(source_frame(grid), VEHICLE_FRAME)
        np.testing.assert_allclose(peak(grid), POINT, atol=0.008)

    def test_range_cal_keeps_the_axes_of_the_dut(self):
        ones = dataset(SENTRI, field=np.ones((1, 1), dtype=complex))
        dut = dataset(SENTRI)
        calibrated = dut.range_calibrate(ones, ones, 0.0)
        np.testing.assert_allclose(calibrated.rcs, dut.rcs, atol=1e-12)
        for name, result in (("calibrated", calibrated), ("cropped", crop_dataset(calibrated, frequency_range=(8.5, 12.0))),
                             ("twice", calibrated.range_calibrate(ones, ones, 0.0)),
                             ("added to another file", calibrated.coherent_add(dut)),
                             ("CSV", through_csv(calibrated)[0])):
            with self.subTest(name):
                self.check(result)
        with tempfile.TemporaryDirectory() as folder:
            self.check(RcsGrid.load(calibrated.save(str(Path(folder) / "calibrated.grim"))))
        moved = translate_phase_center(dut, x_m=0.1, y_m=0.0, z_m=0.0).range_calibrate(ones, ones, 0.0)
        record = json.loads(moved.extra["phase_center_translation_json"])
        self.assertNotIn("total_offset_m", record)   # the phase center is now that of the exact reference
        self.assertIsNone(source_frame(dataset().range_calibrate(ones, ones, 0.0)))

    def test_two_declarations_of_the_same_axes(self):
        sentri, drawing = dataset(SENTRI), dataset(DRAWING)
        for first, second in ((sentri, drawing), (drawing, sentri)):
            low, high = (crop_dataset(grid, frequency_range=bounds) for grid, bounds in (
                (first, (8.0, 10.0)), (second, (10.1, 12.0))))
            for name, result, level in (
                    ("sum", first.coherent_add(second), 2.0),
                    ("sum of three", first.coherent_add_many(second, first), 3.0),
                    ("mean", RcsGrid.stitch_many(first, second, policy="coherent-mean"), 1.0),
                    ("priority", RcsGrid.stitch_many(first, second, policy="priority-first"), 1.0),
                    ("join", RcsGrid.join_many(low, high), 1.0)):
                with self.subTest(name, first=first.extra["phase_reference"]):
                    np.testing.assert_allclose(np.abs(result.rcs), level, atol=1e-9)
                    self.check(result)
        # The same text in all inputs stays, so nothing else has to be recorded.
        self.assertNotIn("phase_center_translation_json", sentri.coherent_add(sentri).extra)
        self.assertIsNone(source_frame(sentri.coherent_add(dataset())))

    def test_merged_ghost_2d_files_keep_their_axes(self):
        whole = dataset(GHOST_2D, channels=("VV",))
        for start in (16, 10):  # without and with common frequencies
            low = crop_dataset(whole, frequencies=FREQUENCY[:16])
            high = crop_dataset(whole, frequencies=FREQUENCY[start:])
            for policy in ("priority-first", "priority-last", "coherent-mean", "power-mean"):
                with self.subTest(policy, common=16 - start):
                    merged = RcsGrid.stitch_many(low, high, policy=policy)
                    self.assertEqual(source_frame(merged), GHOST_FRAME)
                    if merged.phase_coverage() == "full":
                        np.testing.assert_allclose(peak(merged), POINT, atol=0.008)
        self.assertIsNone(source_frame(RcsGrid.stitch_many(low, dataset(), policy="priority-first")))

    def test_swapped_angles_declare_no_body_axes(self):
        ones = dataset(SENTRI, TURN[:3], field=np.ones((1, 1), dtype=complex))
        moved = translate_phase_center(dataset({}, TURN[:3]), x_m=0.1, y_m=0.0, z_m=0.0)
        for name, grid, frame in (
                ("SENTRi", dataset(SENTRI, TURN[:3]), VEHICLE_FRAME),
                ("drawing", dataset(DRAWING, TURN[:3]), VEHICLE_FRAME),
                ("in the units", dataset(DRAWING, TURN[:3], units={"phase_reference": DRAWING["phase_reference"]}),
                 VEHICLE_FRAME),
                ("GHOST 2-D", dataset(GHOST_2D, TURN[:3], channels=("VV",)), GHOST_FRAME),
                ("Phase Center", moved, VEHICLE_FRAME),
                ("Range Cal", dataset(SENTRI, TURN[:3]).range_calibrate(ones, ones, 0.0), VEHICLE_FRAME)):
            swapped = grid.swap_elevation_azimuth()
            with tempfile.TemporaryDirectory() as folder:
                saved = RcsGrid.load(swapped.save(str(Path(folder) / "swapped.grim")))
            for step, result in (("swap", swapped), ("crop", crop_dataset(swapped, frequency_range=(8.0, 10.0))),
                                 ("CSV", through_csv(swapped)[0]), (".grim", saved)):
                with self.subTest(name, step=step):
                    self.assertIsNone(source_frame(result))
                    back = result.swap_elevation_azimuth()
                    self.assertEqual(source_frame(back), frame)
            with self.subTest(name, step="back"):
                back = swapped.swap_elevation_azimuth()
                for key in ("phase_reference", "complex_field_domain", "phase_center_translation_json"):
                    self.assertEqual(back.extra.get(key), grid.extra.get(key))

    def test_phase_center_reads_swapped_angles_from_their_axes(self):
        offset = dict(x_m=0.1, y_m=-0.05, z_m=0.2)
        for extra in (SENTRI, GHOST_2D):
            with self.subTest(sorted(extra)):
                grid = dataset(extra, TURN[:5], channels=("VV",))
                moved = translate_phase_center(grid.swap_elevation_azimuth(), **offset)
                self.assertIsNone(source_frame(moved))
                back, wanted = moved.swap_elevation_azimuth(), translate_phase_center(grid, **offset)
                np.testing.assert_allclose(back.rcs, wanted.rcs, atol=1e-6)
                self.assertEqual(source_frame(back), source_frame(grid))
        # Without a declaration nothing says that the swapped angles are the wrong ones.
        grid = dataset({"phase_reference": "sphere center"}, TURN[:5]).swap_elevation_azimuth()
        moved = translate_phase_center(grid, x_m=0.0, y_m=0.0, z_m=0.1)
        ramp = np.exp(-4e9j * np.pi / C0 * 0.1 * FREQUENCY * np.sin(np.deg2rad(TURN[:5]))[:, None])
        np.testing.assert_allclose(moved.rcs[0, :, :, 0], grid.rcs[0, :, :, 0] * ramp, atol=1e-6)


class RangeLaw(unittest.TestCase):
    def test_a_table_keeps_the_law_and_the_field_domain(self):
        for name, extra, expected in (
                ("positive", {"time_convention": "exp(+jwt)", "range_phase_convention": "S~exp(+j*2*k*R)"}, ("+jwt", 1)),
                ("in another text", {"amplitude_convention": "field ~ exp(-j2kR)/R"}, (None, -1)),
                ("not declared", {}, (None, None))):
            with self.subTest(name):
                table, header = through_csv(dataset(extra, TURN[:2]))
                self.assertEqual(plot_phase_conventions(table), expected)
                self.assertEqual("range_phase_convention" in header, bool(extra))
        table, _header = through_csv(dataset(GHOST_2D, TURN[:2], channels=("VV",)))
        self.assertEqual(source_frame(table), GHOST_FRAME)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "power.csv"
            write_flat_csv(dataset({"range_phase_convention": "exp(+j2kR)"}, TURN[:2]), path)
            self.assertNotIn("range_phase_convention", path.read_text(encoding="utf-8"))

    def test_operations_keep_the_law(self):
        extra = {"time_convention": "exp(+jwt)", "range_phase_convention": "S~exp(+j*2*k*R)"}
        grid, other = dataset(extra, TURN[:4]), dataset({**extra, "range_phase_convention": "exp(-j2kR)"}, TURN[:4])
        for name, result in (
                ("crop", crop_dataset(grid, frequency_range=(8.0, 10.0))), ("sum", grid.coherent_add(grid)),
                ("mean", RcsGrid.stitch_many(grid, grid, policy="coherent-mean")),
                ("join", RcsGrid.join_many(grid.axis_crop(azimuths=TURN[:2]), grid.axis_crop(azimuths=TURN[2:4])))):
            with self.subTest(name):
                self.assertEqual(plot_phase_conventions(result), ("+jwt", 1))
        merged = RcsGrid.stitch_many(grid, other, policy="priority-first")       # A sum of the two is refused.
        self.assertEqual(plot_phase_conventions(merged), ("+jwt", None))
        table, _header = through_csv(grid)
        self.assertEqual(plot_phase_conventions(grid.coherent_add(table)), ("+jwt", 1))
        self.assertEqual(plot_phase_conventions(grid.coherent_add(dataset({}, TURN[:4]))), (None, None))

    def test_operations_keep_what_only_a_dropped_text_declares(self):
        """The image of such data once turned by 180 degrees after an offset."""
        text = "sqrt(sigma_3d) exp(-jwt), S~exp(+j2kR)"
        grid = dataset({"amplitude_convention": text}, TURN[:4])
        other = dataset({"amplitude_convention": text + " from another file"}, TURN[:4])
        for name, result in (
                ("offset", offset_db(grid, 3.0)), ("phase shift", shift_dataset(grid, phase_degrees=30.0)),
                ("move", translate_phase_center(grid, x_m=0.1, y_m=0.0, z_m=0.0)),
                ("sum", grid.coherent_add(other)), ("mean", RcsGrid.stitch_many(grid, other, policy="coherent-mean")),
                ("join", RcsGrid.join_many(grid.axis_crop(azimuths=TURN[:2]), other.axis_crop(azimuths=TURN[2:4])))):
            with self.subTest(name):
                self.assertEqual(plot_phase_conventions(result), ("-jwt", 1))
                self.assertEqual(canonical_time_convention(result.extra["time_convention"]), "-jwt")
        plain = offset_db(dataset({"amplitude_convention": "sqrt(sigma_3d)"}, TURN[:4]), 3.0)
        self.assertEqual(plot_phase_conventions(plain), (None, None))

    def test_phase_center_follows_the_declared_law(self):
        azimuth, offset = TURN[::9], (0.1, -0.05)
        look = np.deg2rad(azimuth)[:, None]

        def field(x, y, sign):
            return np.exp(sign * 4e9j * np.pi / C0 * FREQUENCY * (x * np.cos(look) + y * np.sin(look)))
        for time in ("exp(+jwt)", "exp(-jwt)", None):
            for law in (1, -1, None):
                # The range to a point is the opposite of its distance toward the radar.
                sign = -law if law else -1 if time == "exp(-jwt)" else 1
                extra = {"time_convention": time} if time else {}
                if law:
                    extra["range_phase_convention"] = "exp(+j2kR)" if law > 0 else "exp(-j2kR)"
                with self.subTest(time=time, law=law):
                    grid = dataset(extra, azimuth, field=field(*POINT, sign))
                    moved = translate_phase_center(grid, x_m=offset[0], y_m=offset[1], z_m=0.0)
                    np.testing.assert_allclose(
                        moved.rcs[:, 0, :, 0], field(POINT[0] - offset[0], POINT[1] - offset[1], sign), atol=1e-6)
                    self.assertEqual(plot_phase_conventions(moved)[0], time and time[4:-1])
                    record = json.loads(moved.extra["phase_center_translation_json"])
                    self.assertEqual(record["time_convention"], time or "exp(+jwt)")
                    mirrored = law is not None and (law > 0) != (time == "exp(-jwt)")
                    self.assertEqual(source_frame(moved), None if mirrored else VEHICLE_FRAME)
        both = dataset({"range_phase_convention": "exp(+j2kR)", "phase_law": "exp(-j2kR)"}, azimuth)
        with self.assertRaisesRegex(ValueError, "contradictory two-way range-phase"):
            translate_phase_center(both, x_m=0.1, y_m=0.0, z_m=0.0)

    def test_i_and_j_name_the_same_time_convention(self):
        """An image of exp(-iwt) samples once showed the target mirrored through the origin."""
        look = np.deg2rad(TURN)[:, None]
        field = np.exp(-4e9j * np.pi / C0 * FREQUENCY * (POINT[0] * np.cos(look) + POINT[1] * np.sin(look)))
        for time in ("exp(-jwt)", "exp(-iwt)", "exp(-i*omega*t)", "exp(-iωt)", "-iwt", "exp(−jωt)", "e^{-iωt}",
                     "exp(-j 2π f t)", "exp(-1j*omega*t)"):
            with self.subTest(time):
                self.assertEqual(canonical_time_convention(time), "-jwt")
                grid = dataset({"time_convention": time, "phase_reference": GHOST_FRAME}, field=field)
                self.assertEqual(plot_phase_conventions(grid)[0], "-jwt")
                expected = peak(dataset({"time_convention": "exp(-jwt)", "phase_reference": GHOST_FRAME}, field=field))
                self.assertEqual(peak(grid), expected)

    def test_both_mirrored_pairs_of_laws_are_noted(self):
        for time in ("exp(+jwt)", "exp(-jwt)"):
            for law in ("exp(+j2kR)", "exp(-j2kR)"):
                grid = dataset({"time_convention": time, "range_phase_convention": law}, np.arange(-5.0, 6.0))
                mirrored = (time == "exp(+jwt)") == (law == "exp(+j2kR)")
                with self.subTest(time=time, law=law):
                    notes = []
                    _range_convention(grid, notes=notes)
                    image = form_isar(grid)[0][0]["isar_metadata_notes"]
                    for texts in (notes, image):
                        self.assertEqual(any("may be mirrored" in text for text in texts), mirrored, texts)
                    turned = []
                    _range_convention(grid, flip_y=True, notes=turned)
                    turned += form_isar(grid, flip_x=True, flip_y=True)[0][0]["isar_metadata_notes"]
                    self.assertFalse(any("may be mirrored" in text for text in turned))

    def test_images_with_opposite_laws_are_not_compared(self):
        def issues(*pair):
            manifests = [{"source": {"units": {}, "metadata": extra}} for extra in pair]
            return [text for text in comparison_issues(
                manifests[0], {"image_contract": {"version": 1}}, manifests[1], {"image_contract": {"version": 1}})
                if "range phase" in text]
        away, toward = {"range_phase_convention": "exp(-j2kR)"}, {"range_phase_convention": "exp(+j2kR)"}
        negative_time = {"time_convention": "exp(-jwt)"}
        self.assertTrue(issues(away, toward))
        self.assertTrue(issues({}, toward))
        self.assertFalse(issues(away, {}))
        self.assertFalse(issues(toward, toward))
        self.assertFalse(issues(away, {**toward, **negative_time}))
        self.assertTrue(issues(toward, {**toward, **negative_time}))


class FilesWithoutATimeConvention(unittest.TestCase):
    """PIO and PTM hold only samples, which every reader takes as exp(+jwt)."""

    def setUp(self):
        # PTM also holds the time of writing.
        clock = patch("GRIM_Backend.io.ptm.datetime", now=lambda: datetime(2026, 1, 2, 3, 4, 5))
        clock.start()
        self.addCleanup(clock.stop)

    def through(self, kind, grid, **options):
        with tempfile.TemporaryDirectory() as folder, warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            path = Path(folder) / f"file.{kind}"
            try:
                getattr(grid, f"save_{kind}")(str(path), **options)
            except ValueError:
                self.assertEqual(list(Path(folder).iterdir()), [])
                raise
            samples = getattr(RcsGrid, f"load_{kind}")(str(path)).rcs[:, 0, :, 0]
            return samples, [str(item.message) for item in caught], path.read_bytes()

    def test_samples_are_written_as_the_reader_takes_them(self):
        def field(sign):
            look = np.deg2rad(azimuth)[:, None]
            return np.exp(sign * 4e9j * np.pi / C0 * frequency * (POINT[0] * np.cos(look) + POINT[1] * np.sin(look)))
        azimuth, frequency = np.arange(-10.0, 11.0), np.linspace(8.0, 12.0, 41)

        def grid(sign, extra):
            return RcsGrid(azimuth, [0.0], frequency, ["VV"], rcs=field(sign)[:, None, :, None],
                           units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}, extra=extra)
        for kind, options in (("pio", {}), ("pio", {"precision": "double"}), ("ptm", {})):
            with self.subTest(kind=kind, **options):
                _samples, said, plain = self.through(kind, grid(1, {}), **options)
                self.assertEqual(said, [])
                for time in ("exp(+jwt)", "exp(jwt)", "exp(iwt)", "+iwt", "unknown"):
                    samples, said, data = self.through(kind, grid(1, {"time_convention": time}), **options)
                    self.assertEqual((said, data), ([], plain))
                    np.testing.assert_allclose(samples, field(1), atol=2e-6)
                # The sign counts in every field where ISAR reads it.
                for extra in ({"time_convention": "exp(-j*omega*t)"}, {"phase_reference": "model origin; exp(-jwt)"},
                              {"time_convention": "exp(-i*omega*t)"}, {"time_convention": "-iwt"},
                              {"amplitude_convention": "sqrt(sigma), exp(-jwt)", "time_convention": "unknown"}):
                    samples, said, _data = self.through(kind, grid(-1, extra), **options)
                    np.testing.assert_allclose(samples, field(1), atol=2e-6)
                    self.assertEqual(len(said), 1)
                    self.assertIn(f"{kind.upper()} has no time-convention field, so samples are conjugated", said[0])
                with self.assertRaisesRegex(ValueError, f"save_{kind}: dataset declares contradictory time conventions"):
                    self.through(kind, grid(1, {"time_convention": "exp(+jwt)", "phase_reference": "exp(-jwt)"}), **options)
                with self.assertRaisesRegex(ValueError, f"save_{kind}: unrecognized time_convention 'exp\\(st\\)'"):
                    self.through(kind, grid(1, {"time_convention": "exp(st)"}), **options)


class Ratio(unittest.TestCase):
    def test_a_ratio_has_no_v_direction(self):
        channels = ["VV", "VH", "HV", "HH"]
        ones = np.ones((4, 1, 1, 4), dtype=complex)

        def grid(basis):
            return RcsGrid([0.0, 90.0, 180.0, 270.0], [0.0], [10.0], channels, rcs=ones.copy(),
                           units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"},
                           extra={"polarization_basis": basis})
        for basis in ("earth V/H", CONIC_VH_BASIS_CONVENTION):
            ratio = coherent_divide(grid(basis), grid(basis)).convert_wedge_to_conic()
            np.testing.assert_allclose(ratio.rcs, ones)
            self.assertEqual(ratio._declared_scalar_metadata("polarization_basis"), CONIC_VH_BASIS_CONVENTION)
        np.testing.assert_allclose(grid("earth V/H").convert_wedge_to_conic().rcs[0, 0, 0], [1.0, -1.0, -1.0, 1.0])


if __name__ == "__main__":
    unittest.main()
