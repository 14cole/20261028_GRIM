"""Check that Align takes azimuths one turn apart as the same direction."""
import itertools
import unittest
from unittest.mock import patch

import numpy as np
from PySide6.QtWidgets import QDialog

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from test_plot_window import WindowTestCase

FREQUENCY = np.linspace(9.0, 11.0, 3)
FULL, SIGNED = np.arange(0.0, 360.0, 5.0), np.arange(-180.0, 180.0, 5.0)


def field(azimuth):
    """A field that depends on the direction alone, for degrees in any numbering."""
    angle = np.deg2rad(np.asarray(azimuth, float))[:, None, None, None]
    frequency = FREQUENCY[None, None, :, None]
    return (2.0 + np.exp(2j * angle) + 0.5 * np.exp(-3j * angle)) * np.exp(0.3j * frequency) * np.array([1.0, 0.4j])


def grid(azimuth, *, unit="deg", storage="complex", channels=("VV", "HH")):
    samples = field(azimuth)
    if storage == "power and phase":
        samples = {"rcs_power": np.abs(samples) ** 2, "rcs_phase": np.angle(samples)}
    elif storage == "power":
        samples = {"rcs_power": np.abs(samples) ** 2}
    elif storage == "solver field":
        samples = {"rcs": samples / np.sqrt(4.0 * np.pi), "rcs_storage_domain": "raw_field"}
    else:
        samples = {"rcs": samples}
    azimuth = np.asarray(azimuth, float)
    if unit == "rad":
        azimuth = np.round(np.deg2rad(azimuth), 6)  # as a text file stores it
    return RcsGrid(azimuth, [0.0], FREQUENCY, list(channels), **samples,
                   units={"azimuth": unit, "elevation": unit, "frequency": "GHz"})


class Align(unittest.TestCase):
    def test_the_same_circle_in_two_numberings(self):
        closed = np.arange(0.0, 361.0, 5.0), np.arange(-180.0, 181.0, 5.0)
        for own, wanted in itertools.permutations((FULL, SIGNED, *closed), 2):
            for mode, storage, unit in (("intersect", "complex", "deg"), ("interp", "complex", "deg"),
                                        ("intersect", "solver field", "rad"), ("interp", "power and phase", "rad")):
                with self.subTest(own=own[[0, -1]], wanted=wanted[[0, -1]], mode=mode, unit=unit):
                    source, reference = grid(own, unit=unit, storage=storage), grid(wanted, unit=unit)
                    result = source.align_to(reference, mode=mode)
                    np.testing.assert_array_equal(result.azimuths, reference.azimuths)
                    np.testing.assert_allclose(result.rcs, field(wanted), rtol=2e-5)
                    # The two can now be compared sample by sample.
                    np.testing.assert_allclose(result.coherent_subtract(reference).rcs, 0.0, atol=1e-4)
                    np.testing.assert_allclose(source.rcs, field(own), rtol=1e-5)

    def test_the_result_says_that_azimuths_were_turned(self):
        for mode in ("intersect", "interp"):
            notes = operation_notes(grid(FULL).align_to(grid(SIGNED), mode=mode))
            self.assertEqual(notes, ["Azimuths a full turn apart were matched, such as 180 for -180 deg"])
            self.assertEqual(operation_notes(grid(FULL).align_to(grid(FULL[3:9]), mode=mode)),
                             ["Kept 6 of 72 azimuths"] if mode == "intersect" else [])

    def test_the_result_says_what_was_not_in_the_reference(self):
        result = grid(FULL).align_to(grid(np.arange(-90.0, 91.0, 10.0)).axis_crop(polarizations=["HH"]), mode="intersect")
        self.assertEqual(result.shape, (19, 1, 3, 1))
        self.assertIn("Kept 19 of 72 azimuths, 1 of 2 channels", operation_notes(result))

    def test_the_channels_that_both_have(self):
        # A SENTRi file beside a PO result, which has no HV.
        channels = {"VV": 1.0, "HH": 0.4j, "VH": 0.1, "HV": -0.2j}

        def stored(azimuth, names):
            return RcsGrid(azimuth, [0.0], FREQUENCY, names, units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"},
                           rcs=field(azimuth)[..., :1] * np.array([channels[name] for name in names]))
        sentri, po = stored(FULL, ["VV", "HV", "VH", "HH"]), stored(SIGNED, ["VV", "HH", "VH"])
        for mode in ("intersect", "interp"):
            with self.subTest(mode):
                result = sentri.align_to(po, mode=mode)
                self.assertCountEqual(result.polarizations, ["VV", "HH", "VH"])
                self.assertIn("Kept 3 of 4 channels", operation_notes(result))
                np.testing.assert_allclose(result.coherent_subtract(po).rcs, 0.0, atol=1e-5)
                result = po.align_to(sentri, mode=mode)
                self.assertCountEqual(result.polarizations, ["VV", "HH", "VH"])
                np.testing.assert_allclose(sentri.coherent_subtract(result).rcs, 0.0, atol=1e-5)
        with self.assertRaisesRegex(ValueError, r"no channel in common: HH \| VV"):
            grid(FULL).axis_crop(polarizations=["VV"]).align_to(grid(SIGNED).axis_crop(polarizations=["HH"]), mode="interp")

    def test_a_sector_beyond_the_ends_of_the_sweep(self):
        for own, wanted in ((np.arange(340.0, 381.0, 5.0), np.arange(-10.0, 11.0, 5.0)),
                            (np.arange(-20.0, 21.0, 5.0), np.arange(350.0, 371.0, 5.0)),
                            (np.arange(-20.0, 21.0, 5.0), np.array([0.0, 5.0, 350.0, 355.0]))):
            for mode in ("intersect", "interp"):
                result = grid(own).align_to(grid(wanted), mode=mode)
                np.testing.assert_array_equal(result.azimuths, wanted)
                np.testing.assert_allclose(result.rcs, field(wanted), rtol=1e-5)

    def test_interpolation_between_the_last_and_the_first_look(self):
        wanted = np.arange(-180.0, 180.0, 2.0)
        ring = np.arange(-360.0, 361.0, 5.0)
        expected = field(ring)
        expected = np.stack([np.interp(wanted, ring, line) for line in
                             expected.reshape(len(ring), -1).T], axis=-1).reshape(len(wanted), *expected.shape[1:])
        for own, storage in itertools.product((FULL, SIGNED, np.arange(0.0, 361.0, 5.0), np.arange(50.0, 410.0, 5.0)),
                                              ("complex", "solver field")):
            with self.subTest(first=own[0], storage=storage):
                result = grid(own, storage=storage).align_to(grid(wanted), mode="interp")
                np.testing.assert_allclose(result.rcs, expected, rtol=1e-5)
        power = grid(FULL, storage="power").align_to(grid(wanted), mode="interp").power
        np.testing.assert_allclose(power[90], grid([0.0]).power[0], rtol=1e-5)
        np.testing.assert_allclose(power[89], 0.6 * grid([0.0]).power[0] + 0.4 * grid([355.0]).power[0], rtol=1e-5)

    def test_nothing_is_interpolated_across_a_hole(self):
        for own, wanted, message in (
                (np.arange(-90.0, 91.0, 5.0), FULL, "none between 90 and 270 deg"),
                (np.arange(-175.0, 176.0, 5.0), FULL, "needs azimuth 180 deg, this dataset has none between 175 and 185"),
                ([0.0], [0.0, 5.0], "none between 0 and 360 deg")):
            with self.assertRaisesRegex(ValueError, "interp would require extrapolation: .*" + message):
                grid(own).align_to(grid(wanted), mode="interp")
        reference = RcsGrid([0.0, 5.0], [0.0], [9.0, 12.0], ["VV", "HH"], rcs=np.ones((2, 1, 2, 2), complex),
                            units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})
        with self.assertRaisesRegex(ValueError, "extrapolation: the reference needs frequency 9 to 12, "
                                                "this dataset has 9 to 11"):
            grid(FULL).align_to(reference, mode="interp")

    def test_a_longer_sweep_keeps_its_stored_azimuths(self):
        # Two of its looks lie in each direction, and Align can't know which one is meant.
        spiral = np.arange(0.0, 721.0, 5.0)
        result = grid(spiral).align_to(grid(SIGNED), mode="intersect")
        np.testing.assert_array_equal(result.azimuths, np.arange(0.0, 180.0, 5.0))
        with self.assertRaisesRegex(ValueError, "needs azimuth -180 to 175, this dataset has 0 to 720"):
            grid(spiral).align_to(grid(SIGNED), mode="interp")
        # As a reference it asks for the same direction twice.
        np.testing.assert_allclose(grid(SIGNED).align_to(grid(spiral), mode="intersect").rcs, field(spiral), rtol=1e-5)

    def test_no_common_direction_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no overlapping axis values"):
            grid(FULL).align_to(grid(SIGNED + 2.0), mode="intersect")

    def test_exact_still_needs_the_same_numbers(self):
        with self.assertRaisesRegex(ValueError, "azimuth axis mismatch"):
            grid(FULL).align_to(grid(SIGNED), mode="exact")


class DatasetsTab(WindowTestCase):
    def test_a_solver_file_is_compared_with_a_file_in_the_other_numbering(self):
        self.set_auto_plot(False)
        self.add(grid(SIGNED), "PO")
        self.add(grid(FULL), "SENTRi")
        for mode in ("intersect", "interp"):
            with self.subTest(mode):
                self.select(0, 1)
                rows = self.window.table.rowCount()
                with patch("GRIM_Backend.ui.dataset_actions.AlignDialog.exec", return_value=QDialog.Accepted), \
                        patch("GRIM_Backend.ui.dataset_actions.AlignDialog.get_mode", return_value=mode):
                    self.window.btn_align.click()
                self.assertTrue(self.wait(lambda: self.window.table.rowCount() > rows), self.window.status.currentMessage())
                self.assertIn("Azimuths a full turn apart were matched, such as 180 for -180 deg.",
                              self.window.status.currentMessage())
                self.select(0, rows)
                self.window.btn_coherent_sub.click()
                self.assertTrue(self.wait(lambda: self.window.table.rowCount() > rows + 1), self.window.status.currentMessage())
                difference = self.window.table.item(rows + 1, 0).data(256)
                self.assertEqual(difference.shape, (72, 1, 3, 2))
                np.testing.assert_allclose(difference.rcs, 0.0, atol=1e-5)


if __name__ == "__main__":
    unittest.main()
