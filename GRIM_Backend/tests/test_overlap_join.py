"""Check that Overlap takes azimuths one turn apart as the same direction."""
import itertools
import unittest

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from test_align import FULL, SIGNED, field, grid
from test_plot_window import WindowTestCase

FULL_CLOSED, SIGNED_CLOSED = np.arange(0.0, 361.0, 5.0), np.arange(-180.0, 181.0, 5.0)
STORAGES = "complex", "solver field", "power and phase", "power"
BY_NAME = [1, 0]  # Overlap sorts the channels: HH, VV


class Overlap(unittest.TestCase):
    def check(self, grids, expected, **options):
        """All results lie at ``expected`` and hold the field of their directions."""
        results = RcsGrid.overlap_many(*grids, **options)
        self.assertEqual(len(results), len(grids))
        for source, result in zip(grids, results):
            np.testing.assert_allclose(result.azimuths, expected, atol=1e-5)
            np.testing.assert_array_equal(result.azimuths, results[0].azimuths)
            self.assertEqual(result.storage_kind, source.storage_kind)
        return results

    def test_the_same_circle_in_two_numberings(self):
        # A closed sweep stays closed only beside another closed one.
        for one, other, expected in ((FULL, SIGNED, SIGNED), (FULL_CLOSED, SIGNED, SIGNED), (FULL, SIGNED_CLOSED, FULL),
                                     (FULL_CLOSED, SIGNED_CLOSED, SIGNED_CLOSED)):
            for storage, unit, order in itertools.product(STORAGES, ("deg", "rad"), (1, -1)):
                with self.subTest(one=one[[0, -1]], other=other[[0, -1]], storage=storage, unit=unit, order=order):
                    grids = [grid(azimuth, unit=unit, storage=storage) for azimuth in (one, other)][::order]
                    for result in self.check(grids, expected if unit == "deg" else np.deg2rad(expected)):
                        np.testing.assert_allclose(result.power, np.abs(field(expected)[..., BY_NAME]) ** 2, rtol=2e-5)
                        if storage != "power":
                            np.testing.assert_allclose(result.rcs, field(expected)[..., BY_NAME], rtol=2e-5)

    def test_a_sector_stays_in_one_piece(self):
        for sector, circle in ((np.arange(150.0, 211.0, 5.0), SIGNED), (np.arange(-30.0, 31.0, 5.0), FULL),
                               (np.arange(330.0, 391.0, 5.0), FULL)):
            for grids in ((grid(sector), grid(circle)), (grid(circle), grid(sector))):
                with self.subTest(sector=sector[[0, -1]], first=len(grids[0].azimuths)):
                    for result in self.check(grids, sector):
                        np.testing.assert_allclose(result.rcs, field(sector)[..., BY_NAME], rtol=1e-5)

    def test_three_datasets_and_missing_samples(self):
        samples = field(FULL)
        samples[60, 0, 1, 0] = np.nan   # 300 deg, one frequency and channel
        samples[62] = np.nan            # 310 deg
        holed = RcsGrid(FULL, [0.0], np.linspace(9.0, 11.0, 3), ["VV", "HH"], rcs=samples, units=grid(FULL).units)
        expected = np.setdiff1d(np.arange(-90.0, 91.0, 10.0), [-50.0])
        for grids in itertools.permutations((holed, grid(SIGNED), grid(np.arange(-90.0, 91.0, 10.0)))):
            for result in self.check(grids, expected):
                wanted = field(expected)
                wanted[list(expected).index(-60.0), 0, 1, 0] = np.nan
                np.testing.assert_allclose(result.rcs, wanted[..., BY_NAME], rtol=1e-5)

    def test_what_plain_numbers_match_stays_as_it_was(self):
        long = np.arange(-180.0, 361.0, 5.0)  # a sweep that passes half of the circle twice
        for one, other, expected in ((FULL, FULL[3:9], FULL[3:9]), (FULL_CLOSED, FULL_CLOSED, FULL_CLOSED),
                                     (FULL_CLOSED, FULL, FULL), (long, SIGNED, SIGNED), (long, FULL_CLOSED, FULL_CLOSED)):
            with self.subTest(one=one[[0, -1]], other=other[[0, -1]]):
                for result in self.check((grid(one), grid(other)), expected):
                    self.assertEqual(operation_notes(result), [])
        with self.assertRaisesRegex(ValueError, "no overlap"):
            RcsGrid.overlap_many(grid(FULL[:10]), grid(FULL[20:30]))

    def test_the_tolerance_holds_for_every_azimuth(self):
        moved = grid(SIGNED + 0.004)
        with self.assertRaisesRegex(ValueError, "no overlap"):
            RcsGrid.overlap_many(grid(FULL), moved)
        for result in self.check((grid(FULL), moved), SIGNED + 0.004, tol=0.01):
            self.assertEqual(result.shape, (72, 1, 3, 2))

    def test_the_result_says_that_azimuths_were_turned(self):
        for result in RcsGrid.overlap_many(grid(FULL), grid(SIGNED)):
            self.assertEqual(operation_notes(result), ["Azimuths a full turn apart were matched, such as 180 for -180 deg"])


class DatasetsTab(WindowTestCase):
    def test_overlap(self):
        window = self.window
        self.add(grid(FULL), "SENTRi")
        self.add(grid(SIGNED), "PO")
        self.select(0, 1)
        window.btn_overlap.click()
        self.assertTrue(self.wait(lambda: "Overlap created" in window.status.currentMessage()))
        self.assertEqual(window.status.currentMessage(), "Overlap created 2 dataset(s). Azimuths a full turn apart "
                                                         "were matched, such as 180 for -180 deg.")
        one, other = (window.table.item(row, 0).data(256) for row in (2, 3))
        np.testing.assert_allclose(one.coherent_subtract(other).rcs, 0.0, atol=1e-5)
        self.assertEqual(one.shape, (72, 1, 3, 2))


if __name__ == "__main__":
    unittest.main()
