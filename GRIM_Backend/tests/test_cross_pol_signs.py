"""Check that files that store V in opposite directions are combined with the right VH and HV."""
import itertools
import json
from pathlib import Path
import tempfile
import tracemalloc
import unittest
from unittest.mock import patch

import numpy as np

from GRIM_Backend.assembly.tree import _match_cross_pol_signs
from GRIM_Backend.datasets.constants import CONIC_VH_BASIS_CONVENTION as UP
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from GRIM_Backend.datasets.transforms import coherent_divide, join_datasets, stitch_datasets
from GRIM_Backend.ui import dataset_actions
from test_plot_window import WindowTestCase

DOWN = "earth V/H"
CHANGED = "the sign of its VH/HV was changed"
STATED = r"input 2(, input 3)? stores? V in the opposite direction from input 1; the sign of (its|their) VH/HV was changed"
SIGN = np.array([1.0, 1.0, -1.0, -1.0])
AZIMUTH, FREQUENCY = np.arange(4.0), np.array([9.0, 10.0, 11.0])
FIELD = np.random.default_rng(3).normal(size=(4, 1, 3, 4, 2)) @ [1.0, 1.0j]


def grid(basis, *, storage="complex", frequency=FREQUENCY, polarizations=("VV", "HH", "VH", "HV"), **extra):
    """The same field each time, written the way the basis demands."""
    field = (FIELD * (SIGN if basis == UP else 1.0))[..., :len(polarizations)]
    samples = {"rcs": field}
    if storage == "power and phase":
        samples = {"rcs_power": np.abs(field) ** 2, "rcs_phase": np.angle(field)}
    elif storage == "solver field":
        amplitude = field / np.sqrt(4.0 * np.pi)
        extra.update(rcs_amp_real=amplitude.real.copy(), rcs_amp_imag=amplitude.imag.copy())
    if basis:
        extra["polarization_basis"] = basis
    return RcsGrid(AZIMUTH, [0.0], frequency, list(polarizations), **samples, extra=extra,
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})


class DatasetFunctions(unittest.TestCase):
    ACTIONS = {
        "add": (lambda a, b: a.coherent_add(b), 2.0),
        "add many": (lambda a, b: a.coherent_add_many(b, b), 3.0),
        "subtract": (lambda a, b: a.coherent_subtract(b), 0.0),
        "coherent mean": (lambda a, b: stitch_datasets(a, b, policy="coherent-mean"), 1.0),
        "first": (lambda a, b: stitch_datasets(a, b, policy="priority-first"), 1.0),
        "last": (lambda a, b: stitch_datasets(a, b, policy="priority-last"), 1.0),
        "join": (join_datasets, 1.0),
    }

    def test_every_action_uses_one_direction(self):
        for storage in ("complex", "power and phase", "solver field"):
            for first, second in ((DOWN, UP), (UP, DOWN)):
                inputs = grid(first, storage=storage), grid(second, storage=storage)
                before = [np.array(item.rcs) for item in inputs]
                expected = FIELD * (SIGN if first == UP else 1.0)
                for name, (action, factor) in self.ACTIONS.items():
                    with self.subTest(name, storage=storage, first=first):
                        result = action(*inputs)
                        np.testing.assert_allclose(result.rcs, factor * expected, atol=1e-6)
                        self.assertEqual(result._declared_scalar_metadata("polarization_basis"), first)
                        self.assertRegex(result.history, STATED)
                with self.subTest("divide", storage=storage, first=first):
                    np.testing.assert_allclose(coherent_divide(*inputs).rcs, 1.0, atol=1e-6)
                with self.subTest("support reference", storage=storage, first=first):
                    result = inputs[0].support_referenced_difference(inputs[1])
                    np.testing.assert_allclose(result.rcs, 0.0, atol=1e-6)
                    self.assertIn(CHANGED, result.history)
                for item, samples in zip(inputs, before):
                    np.testing.assert_array_equal(item.rcs, samples)

    def test_two_bands_are_joined_with_one_sign(self):
        joined = join_datasets(grid(DOWN), grid(UP, frequency=FREQUENCY + 3.0))
        np.testing.assert_allclose(joined.rcs, np.concatenate([FIELD, FIELD], axis=2), atol=1e-6)

    def test_no_changed_copies_of_the_files_are_kept(self):
        def peak(action, basis):
            inputs = [grid(DOWN, storage=storage), *(grid(basis, storage=storage) for _ in range(5))]
            tracemalloc.start()
            try:
                action(*inputs)
                return tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()

        def grid(basis, *, storage):
            field = np.ones((90, 1, 101, 4), dtype=complex)
            samples = {"rcs_power": np.abs(field), "rcs_phase": np.where(
                np.arange(4) == 0, np.nan, 0.0) + np.angle(field)} if storage == "power and phase" else {"rcs": field}
            return RcsGrid(np.arange(90.0), [0.0], np.linspace(8.0, 12.0, 101), ["VV", "HH", "VH", "HV"], **samples,
                           extra={"polarization_basis": basis})

        one_file = 90 * 101 * 4 * 16
        actions = {"add": RcsGrid.coherent_add_many, "join": lambda *inputs: RcsGrid.join_many(*inputs, overlap="last"),
                   "merge": lambda *inputs: stitch_datasets(*inputs, policy="priority-first")}
        for storage, (name, action) in itertools.product(("complex", "power and phase"), actions.items()):
            with self.subTest(name, storage=storage):
                # Five changed files; the changed block of one file at a time is the size of a file here.
                self.assertLess(peak(action, UP) - peak(action, DOWN), 2.5 * one_file)

    def test_an_undeclared_direction_is_reported_and_never_guessed(self):
        for inputs in ((grid(UP), grid("")), (grid(""), grid(UP)), (grid(UP), grid("unknown"))):
            total = inputs[0].coherent_add(inputs[1])
            np.testing.assert_allclose(total.rcs, inputs[0].rcs + inputs[1].rcs, atol=1e-6)
            self.assertIn("check the sign of VH/HV: no recognized V/H basis is stored in input", total.history)
            self.assertNotIn(CHANGED, total.history)

    def test_nothing_is_said_where_no_sign_can_differ(self):
        for inputs in ((grid(DOWN), grid("VV/HH/VH")), (grid(UP), grid(UP)), (grid(DOWN), grid("")), (grid(""), grid("")),
                       (grid(DOWN, polarizations=("VV", "HH")), grid(UP, polarizations=("VV", "HH")))):
            total = inputs[0].coherent_add(inputs[1])
            np.testing.assert_allclose(total.rcs, inputs[0].rcs + inputs[1].rcs, atol=1e-6)
            self.assertNotIn("VH/HV", total.history)

    def test_a_result_without_a_basis_remembers_the_direction_of_its_inputs(self):
        # The same direction in two wordings, or one input without any.
        for other in (grid("radar earth-frame V/H"), grid("")):
            total = grid(DOWN).coherent_add(other)
            self.assertFalse(total._declared_scalar_metadata("polarization_basis"))
            np.testing.assert_allclose(total.coherent_subtract(grid(UP)).rcs, FIELD, atol=1e-6)
            opposite = grid(UP).coherent_subtract(total)
            np.testing.assert_allclose(opposite.rcs, -FIELD * SIGN, atol=1e-6)
            np.testing.assert_allclose(opposite.coherent_add(grid(DOWN)).rcs, 0.0, atol=1e-6)


class LaterSteps(unittest.TestCase):
    """A result declares the direction that its VH and HV really have, so the next step is right as well."""
    CHANNELS, TURN = ["VV", "HH", "VH", "HV"], np.arange(0.0, 360.0, 30.0)

    def file(self, seed, basis, *, polarizations=CHANNELS, storage="complex", elevations=(0.0,)):
        field = np.random.default_rng(seed).normal(size=(12, len(elevations), 3, 4, 2)) @ [1.0, 1.0j]
        field = (field * (SIGN if basis == UP else 1.0))[..., [self.CHANNELS.index(name) for name in polarizations]]
        return RcsGrid(self.TURN, elevations, FREQUENCY, polarizations, extra={"polarization_basis": basis},
                       **({"rcs": field} if storage == "complex" else {"rcs_power": np.abs(field) ** 2}),
                       units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})

    def assertSameField(self, result, seed_or_files):
        """The difference to the same field is 0, whichever way that field stores V."""
        others = ([self.file(seed_or_files, basis) for basis in (UP, DOWN)] if isinstance(seed_or_files, int)
                  else seed_or_files)
        for other in others:
            left = result.axis_crop(polarizations=self.CHANNELS)
            np.testing.assert_allclose(left.coherent_subtract(other).rcs, 0.0, atol=1e-5)

    def test_channels_put_side_by_side(self):
        actions = {"join": join_datasets, **{policy: lambda a, b, policy=policy: stitch_datasets(a, b, policy=policy)
                                             for policy in ("priority-first", "power-mean", "coherent-mean")}}
        for bases in itertools.product((UP, DOWN, "VV/HH/VH"), repeat=2):
            for split in ((["VV", "HH"], ["VH", "HV"]), (["VH", "HV"], ["VV", "HH"]), (["HH", "VH"], ["VV", "HV"]),
                          (["VV", "HH"], self.CHANNELS)):
                inputs = [self.file(1, basis, polarizations=names) for basis, names in zip(bases, split)]
                for name, action in actions.items():
                    if name == "power-mean" and split[1] is self.CHANNELS:
                        continue  # it keeps no phase where both have a sample
                    with self.subTest(name, bases=bases, split=split):
                        self.assertSameField(action(*inputs), 1)

    def test_a_ratio_has_no_direction(self):
        ratios = [coherent_divide(self.file(1, first), self.file(2, second)) for first, second in
                  itertools.product((UP, DOWN), repeat=2)]
        for first, second in itertools.product(ratios, repeat=2):
            self.assertSameField(first, [second])

    def test_range_cal_gives_the_direction_of_the_dut(self):
        expected, fingerprints = None, {}
        for bases in itertools.product((UP, DOWN), repeat=3):
            inputs = [self.file(seed, basis) for seed, basis in enumerate(bases, start=1)]
            result = inputs[0].range_calibrate(*inputs[1:], 0.4, measured_label="disc", exact_label="theory")
            expected = expected or result
            with self.subTest(bases):
                self.assertSameField(result, [expected])
                self.assertEqual(result._declared_scalar_metadata("polarization_basis"), bases[0])
                self.assertEqual(bool(operation_notes(result)), len(set(bases)) > 1)
                # The record names the files that were chosen, not changed copies of them.
                record = json.loads(result.extra["range_calibration_json"])
                for role, basis in zip(("measured_calibration", "exact_reference"), bases[1:]):
                    fingerprint = record[f"{role}_content_sha256"]
                    self.assertEqual(fingerprints.setdefault((role, basis), fingerprint), fingerprint)

    def test_range_cal_of_undeclared_measurements_gives_the_direction_of_the_theory(self):
        def undeclared(seed):
            return RcsGrid(self.TURN, [0.0], FREQUENCY, self.CHANNELS, rcs=self.file(seed, UP).rcs,
                           units=self.file(seed, UP).units)
        # The same turntable, whose V points up, measured the wing and the disc.
        conic = [undeclared(1).range_calibrate(undeclared(2), self.file(3, theory), 0.0).convert_wedge_to_conic()
                 for theory in (UP, DOWN)]
        np.testing.assert_allclose(conic[0].rcs, conic[1].rcs, atol=1e-5)
        self.assertEqual([len(operation_notes(item)) for item in conic], [0, 1])

    def test_wedge_to_conic_changes_a_file_that_declares_the_other_direction(self):
        for elevations in ((0.0,), (-20.0, 0.0, 20.0)):
            conic = [self.file(1, basis, elevations=elevations).convert_wedge_to_conic() for basis in (UP, DOWN)]
            np.testing.assert_allclose(conic[0].rcs, conic[1].rcs, atol=1e-6)
            self.assertEqual([len(operation_notes(item)) for item in conic], [0, 1])

    def test_files_without_phase_have_no_sign(self):
        one, two = (self.file(1, basis, storage="power") for basis in (UP, DOWN))
        for joined in (join_datasets(one, two), join_datasets(one, one)):
            self.assertEqual(operation_notes(joined), [])
            np.testing.assert_allclose(joined.power, one.power)


class SentriImport(unittest.TestCase):
    """One tilted wire, solved with SENTRi and measured on a turntable, in the vectors of each."""
    CHANNELS = ("VV", "HH", "VH", "HV")
    WIRE, PLACE = np.array([0.6, 0.48, 0.64]), np.array([0.02, -0.01, 0.03])

    def scattered(self, look, v, h, frequency):
        k = 2.0 * np.pi * frequency * 1e9 / 299_792_458.0
        along = {"V": v @ self.WIRE, "H": h @ self.WIRE}
        return {name: along[name[0]] * along[name[1]] * np.exp(2j * k * (look @ self.PLACE)) for name in self.CHANNELS}

    def solved(self, folder):
        columns = {"pp": "HH", "tt": "VV", "pt": "HV", "tp": "VH"}  # scattered, then incident
        lines = ["freq_MHz,theta_deg,phi_deg," + ",".join(
            f"rcs_{pair}_dBsm,efield_phase_{pair}_deg" for pair in columns)]
        for frequency in (9.0, 10.0):
            for phi in range(0, 180, 10):
                sin, cos = np.sin(np.deg2rad(phi)), np.cos(np.deg2rad(phi))
                field = self.scattered(np.array([cos, sin, 0.0]), np.array([0.0, 0.0, -1.0]),  # theta vector at 90 degrees
                                       np.array([-sin, cos, 0.0]), frequency)
                cells = [1000.0 * frequency, 90.0, phi]
                for name in columns.values():
                    cells += [20.0 * np.log10(abs(field[name])), np.degrees(np.angle(field[name]))]
                lines.append(",".join(repr(float(cell)) for cell in cells))
        table = Path(folder, "wire.csv")
        table.write_text("\n".join(lines) + "\n")
        return RcsGrid.read_SENTRi(str(table)).convert_sentri_elevation_to_grim()

    def measured(self):
        turn, frequencies = np.arange(0.0, 360.0, 10.0), np.array([9.0, 10.0])
        field = np.empty((len(turn), 1, 2, 4), complex)
        for i, angle in enumerate(np.deg2rad(turn)):
            for j, frequency in enumerate(frequencies):
                sample = self.scattered(np.array([np.cos(angle), -np.sin(angle), 0.0]), np.array([0.0, 0.0, 1.0]),
                                        np.array([np.sin(angle), np.cos(angle), 0.0]), frequency)
                field[i, 0, j] = [sample[name] for name in self.CHANNELS]
        conic = RcsGrid(turn, [0.0], frequencies, list(self.CHANNELS), rcs=field,
                        units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}).convert_wedge_to_conic()
        return conic.axis_crop(azimuths=np.arange(0.0, 180.0, 10.0))

    def test_it_agrees_with_a_conic_measurement(self):
        with tempfile.TemporaryDirectory() as folder:
            solved = self.solved(folder)
            solved.save(str(Path(folder, "wire.grim")))
            reopened = RcsGrid.load(str(Path(folder, "wire.grim")))
        measured = self.measured()
        order = [[str(name) for name in solved.polarizations].index(name) for name in self.CHANNELS]
        np.testing.assert_allclose(measured.azimuths, solved.azimuths)
        np.testing.assert_allclose(measured.rcs, solved.rcs[..., order] * SIGN, atol=1e-6)
        self.assertGreater(np.abs(measured.rcs[..., 2]).max(), 0.3)
        for grid_ in (solved, reopened):
            self.assertEqual(grid_._declared_scalar_metadata("polarization_basis"), DOWN)
            grid_ = grid_.axis_crop(polarizations=list(self.CHANNELS))
            for first, second in ((measured, grid_), (grid_, measured)):
                difference = first.coherent_subtract(second)
                np.testing.assert_allclose(difference.rcs, 0.0, atol=1e-6)
                self.assertIn(CHANGED, difference.history)
                (one, two), notes = _match_cross_pol_signs((first, second), ("first", "second"))
                np.testing.assert_allclose(one.coherent_subtract(two).rcs, 0.0, atol=1e-6)
                self.assertEqual(len(notes), 1)


class DatasetsTab(WindowTestCase):
    def test_the_status_line_names_the_changed_file(self):
        self.add(grid(DOWN), "body")
        self.add(grid(UP), "feature")
        self.add(grid(UP, frequency=FREQUENCY + 3.0), "next band")

        class Answers:
            policy = "coherent-mean"

            def __init__(self, *_args, **_kwargs):
                pass

            def exec(self):
                return dataset_actions.QDialog.Accepted

            def get_params(self):
                return {"policy": self.policy, "tol": 1e-6}

            def deleteLater(self):
                pass

        for button, rows, policy, changed in (
                ("btn_coherent_add", (0, 1), None, "feature"), ("btn_coherent_sub", (0, 1), None, "feature"),
                ("btn_coherent_div", (0, 1), None, "feature"), ("btn_join", (0, 1), "coherent-mean", "feature"),
                ("btn_join", (0, 2), "error", "next band")):
            with self.subTest(button, policy=policy), patch.object(dataset_actions, "JoinDialog", Answers):
                Answers.policy, count = policy, self.window.table.rowCount()
                self.select(*rows)
                getattr(self.window, button).click()
                self.settle()
                self.assertEqual(self.window.table.rowCount(), count + 1)
                self.assertIn(f"'{changed}' stores V in the opposite direction from 'body'; {CHANGED}",
                              self.window.status.currentMessage())

    def test_range_cal_and_wedge_to_conic_say_it_as_well(self):
        steps = LaterSteps()
        for seed, name, basis in ((1, "wing", UP), (2, "disc", UP), (3, "theory", DOWN)):
            self.add(steps.file(seed, basis), name)

        class Answers:
            params = {}

            def __init__(self, entries=(), parent=None):
                roles = dict(zip(("measured", "exact"), entries))
                self.params = {"mode": "regrid", "assume_missing_cross_pol_zero": False, "range_offset_m": 0.0, **roles}

            def exec(self):
                return dataset_actions.QDialog.Accepted

            def get_params(self):
                return self.params

            def deleteLater(self):
                pass

        with patch.object(dataset_actions, "RangeCalibrationDialog", Answers), patch.object(
                dataset_actions, "WedgeConicDialog", Answers):
            for button, row, message in (
                    ("btn_range_cal", 0, f"'theory' stores V in the opposite direction from the DUT; {CHANGED}"),
                    ("btn_wedge_to_conic", 2, f"The input declares V toward decreasing elevation; {CHANGED}")):
                with self.subTest(button):
                    self.select(row)
                    getattr(self.window, button).click()
                    self.settle()
                    self.assertIn(message, self.window.status.currentMessage())


if __name__ == "__main__":
    unittest.main()
