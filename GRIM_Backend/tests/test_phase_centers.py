"""Check that combining files with different phase centers is told, and only then."""
import json
import unittest
from unittest.mock import patch
import warnings

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from GRIM_Backend.datasets.transforms import (
    coherent_divide, join_datasets, offset_db, stitch_datasets, translate_phase_center)
from GRIM_Backend.plotting.engineering_tools import dataset_cut
from GRIM_Backend.ui import dataset_actions
from test_plot_window import WindowTestCase

AZIMUTH, FREQUENCY = np.linspace(-20.0, 20.0, 11), np.linspace(8.0, 12.0, 21)
MOVED = "moved by (0.1, 0, 0) m with Phase Center"
NOTE = f"check the phase centers: input 2 was {MOVED}; input 1 was not moved"


def grid(low=0, high=21, *, reference=None, power=False):
    """Two points in part of the band."""
    frequency, angle = FREQUENCY[low:high], np.deg2rad(AZIMUTH)[:, None]
    wavenumber = 4.0e9 * np.pi * frequency / 299792458.0
    field = sum(level * np.exp(1j * wavenumber * (x * np.cos(angle) + y * np.sin(angle)))
                for x, y, level in ((0.3, 0.0, 1.0), (-0.2, 0.1, 0.5)))[:, None, :, None]
    return RcsGrid(AZIMUTH, [0.0], frequency, ["VV"], **({"rcs_power": np.abs(field) ** 2} if power else {"rcs": field}),
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"},
                   extra={} if reference is None else {"phase_reference": reference})


def moved(item, x_m=0.1):
    return translate_phase_center(item, x_m=x_m, y_m=0.0, z_m=0.0)


def offset(item):
    """How far the origin was moved in x, or None."""
    record = item.extra.get("phase_center_translation_json")
    return None if record is None else json.loads(str(np.asarray(record).item())).get("total_offset_m", [None])[0]


class DatasetFunctions(unittest.TestCase):
    def told(self, action, *inputs, **options):
        """The result and what it says; a script gets the same words at its own line."""
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result = action(*inputs, **options)
        notes = [note for note in operation_notes(result) if "phase center" in note]
        self.assertEqual([str(item.message) for item in caught if "phase center" in str(item.message)],
                         [note[0].upper() + note[1:] + "." for note in notes])
        self.assertTrue(all(item.filename == __file__ for item in caught))
        self.assertEqual(result.history.count("check the phase centers"), len(notes))
        return result, notes

    def test_every_sum_of_fields_names_the_moved_file(self):
        actions = {"+": RcsGrid.coherent_add, "-": RcsGrid.coherent_subtract, "/": coherent_divide,
                   "support": lambda *files: files[0].support_referenced_difference(
                       files[1], metadata_attested=True, assumptions_attested=True),
                   "mean": lambda *files: stitch_datasets(*files, policy="coherent-mean")}
        for reference in (None, "the origin of the CAD axes"):
            body = grid(reference=reference)
            for name, action in actions.items():
                with self.subTest(name, reference=reference):
                    result, notes = self.told(action, body, moved(body))
                    self.assertEqual((notes, offset(result)), ([NOTE], None))
                    self.assertNotIn("one-sided", result.history)
                    result, notes = self.told(action, moved(body), moved(body))
                    self.assertEqual(notes, [])
                    if name != "/":     # The origin cancels out in a ratio of two fields.
                        self.assertAlmostEqual(offset(result), 0.1)
                    self.assertEqual(self.told(action, body, grid(reference=reference))[1], [])

    def test_files_side_by_side(self):
        for reference in (None, "the origin of the CAD axes"):
            low, high = grid(0, 11, reference=reference), grid(11, 21, reference=reference)
            for name, action in (("join", join_datasets), *((policy, lambda *files, policy=policy: stitch_datasets(
                    *files, policy=policy)) for policy in ("priority-first", "priority-last", "power-mean", "coherent-mean"))):
                with self.subTest(name, reference=reference):
                    self.assertEqual(self.told(action, low, moved(high))[1], [NOTE])
                    result, notes = self.told(action, moved(low), moved(high))
                    self.assertEqual(notes, [])
                    self.assertAlmostEqual(offset(result), 0.1)
                    self.assertEqual(self.told(action, grid(0, 11, power=True), moved(high))[1], [])

    def test_a_merge_counts_only_the_files_whose_phase_is_in_the_result(self):
        """A file that another one covers gives nothing, and power-mean leaves no phase where files overlap."""
        body, other, part = grid(), moved(grid()), moved(grid(5, 15))
        for policy, files, expected, x in (
                ("priority-first", (body, other), [], None), ("priority-first", (other, body), [], 0.1),
                ("priority-last", (body, other), [], 0.1), ("priority-last", (other, body), [], None),
                ("priority-first", (body, part), [], None), ("priority-last", (body, part), [NOTE], None),
                ("power-mean", (body, other), [], None), ("power-mean", (body, part), [], None),
                ("power-mean", (grid(0, 15), other), [], 0.1)):
            with self.subTest(policy, files=[len(item.frequencies) for item in files], first_moved=files[0] is other):
                result, notes = self.told(stitch_datasets, *files, policy=policy)
                self.assertEqual(notes, expected)
                self.assertEqual(offset(result) if x is None else round(offset(result), 9), x)

    def test_history_does_not_call_a_different_reference_missing(self):
        body = grid(reference="the origin of the CAD axes")
        difference, _notes = self.told(RcsGrid.coherent_subtract, body, moved(body))
        joined, _notes = self.told(join_datasets, grid(0, 11, reference="the origin of the CAD axes"),
                                   moved(grid(11, 21, reference="the origin of the CAD axes")))
        self.assertIn("The inputs declare different values of phase_reference; samples unchanged", joined.history)
        for result in (difference, joined):
            for line in result.history.splitlines():
                if "unspecified" in line:
                    self.assertNotIn("phase_reference", line)

    def test_many_files_and_different_moves(self):
        body = grid()
        for files, expected in (
                ((body, moved(body), moved(body, 0.2)),
                 f"input 1 was not moved; input 2 was {MOVED}; input 3 was moved by (0.2, 0, 0) m with Phase Center"),
                ((body, moved(body), moved(body)), f"input 2, input 3 were {MOVED}; input 1 was not moved"),
                ((moved(body), body, body, body, body), f"input 1 was {MOVED}; 4 of 5 inputs were not moved")):
            with self.subTest(len(files)):
                (note,) = self.told(files[0].coherent_add_many, *files[1:])[1]
                self.assertEqual(sorted(note.removeprefix("check the phase centers: ").split("; ")), sorted(expected.split("; ")))
        back = moved(moved(body), -0.1)
        self.assertEqual(self.told(RcsGrid.coherent_subtract, body, back)[1], [])

    def test_powers_have_no_phase_center(self):
        body, power = grid(), grid(power=True)
        for action in (RcsGrid.incoherent_add, RcsGrid.incoherent_subtract):
            self.assertEqual(self.told(action, body, moved(body))[1], [])
        self.assertEqual(self.told(stitch_datasets, power, moved(grid(0, 11)), policy="priority-first")[1], [])

    def test_range_cal(self):
        """The result has the phase center of the theory. The DUT and the calibration target have to agree."""
        body = grid()
        for files, expected in (((body, moved(body), body), [f"check the phase centers: 'disk' was {MOVED}; the DUT was not moved"]),
                                ((moved(body), moved(body), body), []), ((body, body, moved(body)), [])):
            result, notes = self.told(lambda dut, *others: dut.range_calibrate(
                *others, 0.0, measured_label="disk", exact_label="theory"), *files)
            self.assertEqual(notes, expected)

    def test_later_steps_do_not_say_it_again(self):
        body = grid()
        difference, _notes = self.told(RcsGrid.coherent_subtract, body, moved(body))
        self.assertEqual([note for note in operation_notes(offset_db(difference, 1.0)) if "phase center" in note], [])

    def test_a_move_whose_axes_were_changed_later(self):
        for reference, words in ((None, []), ("the origin of the CAD axes", ["moved with Phase Center before its angles were changed"])):
            body = grid(reference=reference)
            turned = moved(body)
            RcsGrid._forget_phase_center_offsets(turned.extra)
            notes = self.told(RcsGrid.coherent_subtract, body, turned)[1]
            self.assertEqual(notes, [f"check the phase centers: input 2 was {text}; input 1 was not moved" for text in words])

    def test_a_cut_says_that_its_file_was_moved(self):
        notes = dataset_cut(grid(), polarization="VV").notes
        self.assertIn("phase_reference: unspecified", notes)
        self.assertIn(f"phase_reference: unspecified; {MOVED}", dataset_cut(moved(grid()), polarization="VV").notes)


class DatasetsTab(WindowTestCase):
    def test_the_status_line_names_the_moved_file(self):
        self.set_auto_plot(False)
        for item, name in ((grid(), "body"), (moved(grid()), "body moved"), (moved(grid(0, 15)), "low moved"),
                           (grid(15, 21), "high"), (moved(grid(15, 21)), "high moved")):
            self.add(item, name)

        class Answers:
            policy = "error"

            def __init__(self, *_args, **_kwargs):
                pass

            def exec(self):
                return dataset_actions.QDialog.Accepted

            def get_params(self):
                return {"policy": self.policy, "tol": 1e-6}

            def deleteLater(self):
                pass

        def told(first, second):
            return f"Check the phase centers: '{first}' was {MOVED}; '{second}' was not moved."
        both = told("body moved", "body")
        for button, rows, policy, expected in (
                ("btn_coherent_add", (0, 1), None, both), ("btn_coherent_sub", (0, 1), None, both),
                ("btn_coherent_div", (0, 1), None, both), ("btn_incoherent_add", (0, 1), None, None),
                ("btn_incoherent_sub", (0, 1), None, None), ("btn_dbdiff", (0, 1), None, None),
                ("btn_join", (0, 1), "coherent-mean", both), ("btn_join", (0, 1), "priority-first", None),
                ("btn_join", (2, 3), "error", told("low moved", "high")), ("btn_join", (2, 4), "error", None),
                ("btn_join", (2, 3), "priority-first", told("low moved", "high")),
                ("btn_join", (2, 3), "power-mean", told("low moved", "high"))):
            with self.subTest(button, policy=policy, rows=rows), patch.object(dataset_actions, "JoinDialog", Answers):
                Answers.policy, count = policy, self.window.table.rowCount()
                self.select(*rows)
                getattr(self.window, button).click()
                self.settle()
                status = self.window.status.currentMessage()
                self.assertEqual(self.window.table.rowCount(), count + 1, status)
                if expected:
                    self.assertIn(expected, status)
                else:
                    self.assertNotIn("phase center", status.lower())

    def test_range_cal(self):
        self.set_auto_plot(False)
        for item, name in ((grid(), "wing"), (moved(grid()), "wing moved"), (moved(grid()), "disk"), (grid(), "theory")):
            self.add(item, name)

        class Answers:
            def __init__(self, entries=(), parent=None):
                self.roles = {name: (name, item) for name, item in entries}

            def exec(self):
                return dataset_actions.QDialog.Accepted

            def get_params(self):
                return {"mode": "regrid", "range_offset_m": 0.0, "measured": self.roles["disk"], "exact": self.roles["theory"]}

            def deleteLater(self):
                pass
        note = f". Check the phase centers: 'disk' was {MOVED}; the DUT was not moved."
        for row, expected in ((0, note), (1, "1 dataset(s).")):
            with self.subTest(row), patch.object(dataset_actions, "RangeCalibrationDialog", Answers):
                self.select(row)
                self.window.btn_range_cal.click()
                self.settle()
                self.assertEqual(self.window.table.rowCount(), 5 + row, self.window.status.currentMessage())
                self.assertTrue(self.window.status.currentMessage().endswith(expected), self.window.status.currentMessage())


if __name__ == "__main__":
    unittest.main()
