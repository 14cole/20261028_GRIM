"""Check that operations on several files match their channels by name and use the common ones."""
import itertools
import json
import unittest
import warnings
from unittest.mock import patch

import numpy as np
from PySide6.QtWidgets import QDialogButtonBox

from GRIM_Backend.assembly.tree import _align_grids_for_assembly
from GRIM_Backend.datasets.constants import CONIC_VH_BASIS_CONVENTION as UP
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from GRIM_Backend.datasets.transforms import coherent_divide
from GRIM_Backend.ui.dataset_dialogs import SupportReferenceDifferenceDialog
from test_plot_window import WindowTestCase

GRIM, SENTRI = ["VV", "HH", "VH", "HV"], ["VV", "HV", "VH", "HH"]
PO = ["VV", "HH", "VH"]
DOWN = "earth V/H"
AZIMUTH, FREQUENCY = np.arange(6.0), np.linspace(9.0, 11.0, 5)
FIELDS = np.random.default_rng(8).normal(size=(4, 6, 1, 5, 4, 2)) @ [1.0, 1.0j]
FIELDS[0] *= 6.0 / np.abs(FIELDS[0])  # the strongest, so a difference of powers is positive
UNITS = {"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}


def grid(index, channels, *, basis=DOWN, storage="complex"):
    """Field ``index``, stored with these channels in this order and with V in this direction."""
    field = FIELDS[index] * (np.array([1.0, 1.0, -1.0, -1.0]) if basis == UP else 1.0)
    field = field[..., [GRIM.index(channel) for channel in channels]]
    extra = {"polarization_basis": basis}
    samples = {"rcs": field}
    if storage == "power and phase":
        phase = np.angle(field)
        phase[0, 0, 0, [channel == "VH" for channel in channels]] = np.nan
        samples = {"rcs_power": np.abs(field) ** 2, "rcs_phase": phase}
    elif storage == "solver field":
        samples = {"rcs": field / np.sqrt(4.0 * np.pi), "rcs_storage_domain": "raw_field"}
    elif storage == "field and raw I/Q":
        raw = field / np.sqrt(4.0 * np.pi)
        extra.update(rcs_amp_real=raw.real.copy(), rcs_amp_imag=raw.imag.copy())
    return RcsGrid(AZIMUTH, [0.0], FREQUENCY, channels, **samples, extra=extra, units=dict(UNITS))


ACTIONS = {"add": RcsGrid.coherent_add, "add many": RcsGrid.coherent_add_many, "subtract": RcsGrid.coherent_subtract,
           "divide": coherent_divide, "support reference": RcsGrid.support_referenced_difference,
           "incoherent add": RcsGrid.incoherent_add, "incoherent add many": RcsGrid.incoherent_add_many,
           "incoherent subtract": RcsGrid.incoherent_subtract, "difference in dB": RcsGrid.arithmetic_db_subtract}
POWER_ONLY = ("incoherent add", "incoherent add many", "incoherent subtract", "difference in dB")


class ChannelOrder(unittest.TestCase):
    def test_the_order_does_not_change_the_result(self):
        for storage in ("complex", "power and phase", "solver field", "field and raw I/Q"):
            for name, action in ACTIONS.items():
                others = (1, 2, 3) if name.endswith("add many") else (1,)
                expected = action(grid(0, GRIM, storage=storage), *(grid(index, GRIM, storage=storage) for index in others))
                for channels, basis in itertools.product((GRIM, SENTRI, GRIM[::-1]), (DOWN, UP)):
                    with self.subTest(name, storage=storage, channels=channels, basis=basis):
                        inputs = [grid(0, SENTRI, storage=storage),
                                  *(grid(index, channels, basis=basis, storage=storage) for index in others)]
                        before = [np.array(item.rcs) for item in inputs]
                        result = action(*inputs)
                        self.assertEqual(result.polarizations.tolist(), SENTRI)
                        samples = "power" if name in POWER_ONLY else "rcs"
                        np.testing.assert_allclose(getattr(result.axis_crop(polarizations=GRIM), samples),
                                                   getattr(expected, samples), rtol=1e-5)
                        if name in POWER_ONLY:
                            # Power has no sign, so there is nothing to report or to change.
                            self.assertNotIn("sign of", str(result.extra) + str(result.history))
                        for item, samples in zip(inputs, before):
                            np.testing.assert_array_equal(item.rcs, samples)
                        if name == "support reference":
                            quality = [json.loads(item.extra["support_reference_difference_json"])["qa"]
                                       for item in (result, expected)]
                            for key in ("complex_coherence", "post_to_pre_energy_db"):
                                self.assertAlmostEqual(quality[0][key], quality[1][key], places=9)

    def test_part_of_a_channel_block(self):
        # Blocks can hold some of the channels only.
        with patch("GRIM_Backend.datasets.arithmetic._COHERENT_OPERATION_BLOCK_CELLS", 3):
            difference = grid(0, GRIM).coherent_subtract(grid(0, SENTRI, basis=UP))
            total = grid(0, GRIM).incoherent_add(grid(1, SENTRI))
            ratio = grid(0, GRIM).arithmetic_db_subtract(grid(1, SENTRI))
        np.testing.assert_allclose(difference.rcs, 0.0, atol=1e-5)
        first, second = np.abs(FIELDS[:2]) ** 2
        np.testing.assert_allclose(total.power, first + second, rtol=1e-5)
        np.testing.assert_allclose(ratio.power, first / second, rtol=1e-5)

    def test_the_assembly_check_still_needs_one_order(self):
        # "Strict" adds the samples of its inputs by position.
        with self.assertRaisesRegex(ValueError, "polarization axis mismatch"):
            _align_grids_for_assembly([grid(0, GRIM), grid(1, SENTRI)], "strict")

    def test_the_common_channels_are_combined(self):
        # A PO result has no HV, a SENTRi file has.
        for storage, (name, action) in itertools.product(
                ("complex", "power and phase", "solver field", "field and raw I/Q"), ACTIONS.items()):
            others = (1, 2, 3) if name.endswith("add many") else (1,)
            whole = action(*(grid(index, GRIM, storage=storage) for index in (0, *others)))
            for first, second, basis in ((SENTRI, PO, DOWN), (PO, SENTRI, UP), (GRIM, ["VH", "VV"], UP),
                                         (["HH", "HV"], ["VH", "HH"], UP)):
                with self.subTest(name, storage=storage, first=first, second=second):
                    inputs = [grid(0, first, storage=storage),
                              *(grid(index, second, basis=basis, storage=storage) for index in others)]
                    with self.assertWarnsRegex(UserWarning, "left out "):
                        result = action(*inputs)
                    common = [channel for channel in first if channel in second]
                    self.assertEqual(result.polarizations.tolist(), common)
                    samples = "power" if name in POWER_ONLY else "rcs"
                    np.testing.assert_allclose(getattr(result, samples),
                                               getattr(whole.axis_crop(polarizations=common), samples), rtol=1e-5)
                    if first == SENTRI:
                        lacking = ", ".join(f"input {index + 1}" for index in others)
                        self.assertIn(f"Left out HV (not in {lacking})", operation_notes(result))
                    # Nothing is said about the sign of a channel that is not in the result.
                    signed = basis == UP and "VH" in common and name not in POWER_ONLY
                    self.assertEqual("sign of" in result.history, signed)

    def test_equal_channels_leave_nothing_out(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            for name, action in ACTIONS.items():
                self.assertNotIn("left_out", action(grid(0, GRIM), grid(1, SENTRI)).history or "", name)

    def test_the_support_reference_reads_the_common_channels(self):
        record = lambda result: json.loads(result.extra["support_reference_difference_json"])
        result = grid(0, SENTRI).support_referenced_difference(grid(1, PO))
        expected = grid(0, PO).support_referenced_difference(grid(1, PO))
        self.assertEqual(record(result)["channels_left_out"], "HV (not in support-only)")
        self.assertNotIn("channels_left_out", record(expected))
        for key, value in record(expected)["qa"].items():
            if isinstance(value, float):
                self.assertAlmostEqual(record(result)["qa"][key], value, places=9, msg=key)
            elif isinstance(value, int):
                self.assertEqual(record(result)["qa"][key], value, key)

    def test_no_common_channel_is_refused(self):
        other = RcsGrid(AZIMUTH, [0.0], FREQUENCY, ["LL", "RR"], rcs=FIELDS[1][..., :2], units=dict(UNITS))
        for name, action in ACTIONS.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, r"no channel in common: VV, HH, VH \| LL, RR"):
                action(grid(0, PO), other)
        for action in (RcsGrid.coherent_add_many, RcsGrid.incoherent_add_many):
            with self.assertRaisesRegex(ValueError, r"no channel in common: VV, HH \| VV \| HH"):
                action(grid(0, ["VV", "HH"]), grid(1, ["VV"]), grid(2, ["HH"]))

    def test_other_angles_are_still_refused(self):
        other = grid(1, GRIM).axis_crop(azimuths=AZIMUTH[1:])
        for name, action in ACTIONS.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, "azimuth axis mismatch"):
                action(grid(0, GRIM), other)


class DatasetsTab(WindowTestCase):
    def test_a_solver_file_beside_a_file_in_another_order(self):
        self.set_auto_plot(False)
        self.add(grid(0, GRIM), "measured")
        self.add(grid(1, SENTRI), "solver")
        for button, expected in (("btn_coherent_add", FIELDS[0] + FIELDS[1]), ("btn_coherent_sub", FIELDS[0] - FIELDS[1]),
                                 ("btn_coherent_div", FIELDS[0] / FIELDS[1]),
                                 ("btn_incoherent_add", np.abs(FIELDS[0]) ** 2 + np.abs(FIELDS[1]) ** 2),
                                 ("btn_incoherent_sub", np.abs(FIELDS[0]) ** 2 - np.abs(FIELDS[1]) ** 2),
                                 ("btn_dbdiff", np.abs(FIELDS[0] / FIELDS[1]) ** 2)):
            with self.subTest(button):
                self.select(0, 1)
                rows = self.window.table.rowCount()
                getattr(self.window, button).click()
                self.assertTrue(self.wait(lambda: self.window.table.rowCount() > rows), self.window.status.currentMessage())
                result = self.window.table.item(rows, 0).data(256)
                samples = result.axis_crop(polarizations=GRIM)
                np.testing.assert_allclose(samples.rcs if np.iscomplexobj(expected) else samples.power,
                                           expected, rtol=1e-5)
        dialog = SupportReferenceDifferenceDialog([("measured", grid(0, GRIM)), ("solver", grid(1, SENTRI))])
        self.addCleanup(dialog.deleteLater)
        self.assertTrue(dialog.buttons.button(QDialogButtonBox.Ok).isEnabled())
        self.assertNotIn("Left out", dialog.compatibility_label.text())

    def test_a_file_without_one_channel(self):
        self.set_auto_plot(False)
        self.add(grid(0, SENTRI), "SENTRi")
        self.add(grid(1, PO), "PO")
        for button, expected in (("btn_coherent_add", FIELDS[0] + FIELDS[1]), ("btn_coherent_sub", FIELDS[0] - FIELDS[1]),
                                 ("btn_coherent_div", FIELDS[0] / FIELDS[1]),
                                 ("btn_incoherent_add", np.abs(FIELDS[0]) ** 2 + np.abs(FIELDS[1]) ** 2),
                                 ("btn_incoherent_sub", np.abs(FIELDS[0]) ** 2 - np.abs(FIELDS[1]) ** 2),
                                 ("btn_dbdiff", np.abs(FIELDS[0] / FIELDS[1]) ** 2)):
            with self.subTest(button):
                self.select(0, 1)
                rows = self.window.table.rowCount()
                getattr(self.window, button).click()
                self.assertTrue(self.wait(lambda: self.window.table.rowCount() > rows), self.window.status.currentMessage())
                self.assertIn("Left out HV (not in 'PO').", self.window.status.currentMessage())
                result = self.window.table.item(rows, 0).data(256).axis_crop(polarizations=PO)
                np.testing.assert_allclose(result.rcs if np.iscomplexobj(expected) else result.power,
                                           expected[..., :3], rtol=1e-5)
        dialog = SupportReferenceDifferenceDialog([("SENTRi", grid(0, SENTRI)), ("PO", grid(1, PO))])
        self.addCleanup(dialog.deleteLater)
        self.assertTrue(dialog.buttons.button(QDialogButtonBox.Ok).isEnabled())
        self.assertIn("Left out HV (not in support-only).", dialog.compatibility_label.text())


if __name__ == "__main__":
    unittest.main()
