"""Check that Overlap, Join and Merge take azimuths one turn apart as the same direction."""
import itertools
import unittest
from unittest.mock import patch

import numpy as np
from PySide6.QtWidgets import QDialog

from GRIM_Backend.datasets.combine import combine_datasets
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from GRIM_Backend.datasets.transforms import join_datasets, stitch_datasets
from GRIM_Backend.ui.dataset_dialogs import JoinDialog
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


def changed(source, change):
    """The dataset with ``change`` applied to its field."""
    samples = np.array(source.rcs)
    change(samples)
    return RcsGrid(source.azimuths, source.elevations, source.frequencies, source.polarizations, rcs=samples,
                   units=dict(source.units))


class Join(unittest.TestCase):
    def test_each_direction_is_stored_once(self):
        # Only a closed sweep has its first look again at the end.
        for one, other, expected in ((FULL, SIGNED, SIGNED), (FULL_CLOSED, SIGNED, FULL_CLOSED),
                                     (FULL, SIGNED_CLOSED, SIGNED_CLOSED), (FULL_CLOSED, SIGNED_CLOSED, SIGNED_CLOSED),
                                     (FULL[36:], SIGNED[:36], SIGNED[:36]), (FULL[40:], SIGNED[20:50], np.arange(-160.0, 70.0, 5.0)),
                                     (np.arange(170.0, 191.0, 5.0), np.arange(-175.0, -150.0, 5.0), np.arange(170.0, 210.0, 5.0))):
            for storage, unit, order in itertools.product(STORAGES, ("deg", "rad"), (1, -1)):
                with self.subTest(one=one[[0, -1]], other=other[[0, -1]], storage=storage, unit=unit, order=order):
                    grids = [grid(azimuth, unit=unit, storage=storage) for azimuth in (one, other)][::order]
                    result = join_datasets(*grids)
                    self.assertEqual(result.storage_kind, grids[0].storage_kind)
                    np.testing.assert_allclose(result.azimuths, expected if unit == "deg" else np.deg2rad(expected), atol=2e-6)
                    np.testing.assert_allclose(result.power, np.abs(field(expected)) ** 2, rtol=2e-5)
                    if storage != "power":
                        np.testing.assert_allclose(result.rcs, field(expected), rtol=2e-5)
                    note, = operation_notes(result)
                    self.assertRegex(note, "^Azimuths a full turn apart were matched, such as")

    def test_missing_samples_come_from_the_other_dataset(self):
        def hole(samples):
            samples[60:63, 0, 1] = np.nan  # 300 to 310 deg
        for grids in itertools.permutations((changed(grid(FULL), hole), grid(SIGNED))):
            result = join_datasets(*grids)
            np.testing.assert_array_equal(result.azimuths, SIGNED)
            np.testing.assert_allclose(result.rcs, field(SIGNED), rtol=1e-5)

    def test_different_looks_are_all_kept(self):
        def weaker(samples):
            samples[4] *= 0.9  # -160 deg, which the other file has as 200
        one, other = grid(FULL), changed(grid(SIGNED), weaker)
        both = np.arange(-180.0, 360.0, 5.0)
        for grids, options in itertools.product(((one, other), (other, one)), ({}, {"overlap": "first"}, {"overlap": "last"})):
            with self.subTest(first=grids[0].azimuths[0], **options):
                result = RcsGrid.join_many(*grids, **options)
                np.testing.assert_array_equal(result.azimuths, both)
                np.testing.assert_allclose(result.rcs[[4, 76]], [other.rcs[4], one.rcs[40]], rtol=1e-6)
                self.assertEqual(operation_notes(result), ["Azimuths a full turn apart, such as 200 and -160 deg, "
                                                           "were kept side by side, because the samples differ"])

    def test_a_sweep_of_several_turns_survives_crop_and_join(self):
        azimuth = np.arange(0.0, 721.0, 5.0)
        drift = field(azimuth) * np.exp(-1e-3 * azimuth)[:, None, None, None]
        sweep = RcsGrid(azimuth, [0.0], np.linspace(9.0, 11.0, 3), ["VV", "HH"], rcs=drift, units=grid(FULL).units)
        parts = [sweep.axis_crop(azimuths=azimuth[part]) for part in (slice(0, 73), slice(72, 110), slice(110, None))]
        for options in ({}, {"overlap": "first"}, {"overlap": "last"}):
            result = RcsGrid.join_many(*parts, **options)
            np.testing.assert_array_equal(result.azimuths, azimuth)
            np.testing.assert_array_equal(result.rcs, sweep.rcs)
        # A sweep that is longer than one turn on its own keeps its numbers in any case.
        result = join_datasets(grid(np.arange(0.0, 400.0, 5.0)), grid(SIGNED))
        self.assertEqual((result.azimuths[0], result.azimuths[-1]), (-180.0, 395.0))
        self.assertEqual(operation_notes(result), [])

    def test_the_last_look_of_a_closed_sweep_is_not_lost(self):
        def drift(samples):
            samples[-1] *= 1.1
        closed = changed(grid(FULL_CLOSED), drift)
        for grids in ((closed, grid(SIGNED)), (grid(SIGNED), closed)):
            result = join_datasets(*grids)
            np.testing.assert_array_equal(result.azimuths, FULL_CLOSED)
            np.testing.assert_allclose(result.rcs[[0, -1]], closed.rcs[[0, -1]], rtol=1e-6)

    def test_what_plain_numbers_join_stays_as_it_was(self):
        for one, other, expected in ((FULL[:37], FULL_CLOSED[36:], FULL_CLOSED), (SIGNED_CLOSED[36:], SIGNED[:37], SIGNED_CLOSED),
                                     (FULL[60:], FULL[:12], np.r_[FULL[:12], FULL[60:]]), (FULL, FULL, FULL)):
            result = join_datasets(grid(one), grid(other))
            np.testing.assert_array_equal(result.azimuths, expected)
            np.testing.assert_allclose(result.rcs, field(expected), rtol=1e-6)
            self.assertEqual(operation_notes(result), [])

        def weaker(samples):
            samples[40] *= 0.9  # 20 deg, which both files have
        for other in (FULL, SIGNED):
            with self.assertRaisesRegex(ValueError, "^conflicting finite samples overlap during join$") as refused:
                join_datasets(grid(other), changed(grid(SIGNED), weaker))
            self.assertIs(type(refused.exception), ValueError)  # a script shows this name
        with self.assertRaisesRegex(ValueError, "^overlap must be"):
            RcsGrid.join_many(grid(FULL), grid(SIGNED), overlap="average")

    def test_solver_fields_that_differ_by_rounding_are_one_look(self):
        # The solver computed 350 and -10 deg apart from each other.
        def raw(azimuth, factor):
            return RcsGrid(azimuth, [0.0], np.linspace(9.0, 11.0, 3), ["VV", "HH"], rcs=factor * field(azimuth),
                           rcs_storage_domain="raw_field", units=grid(FULL).units)
        result = join_datasets(raw(FULL, 1.0), raw(SIGNED, 1.0 + 1e-8))
        np.testing.assert_array_equal(result.azimuths, SIGNED)

    def test_the_tolerance_holds_for_every_azimuth(self):
        def moved(azimuth):
            return RcsGrid(azimuth + 0.004, [0.0], np.linspace(9.0, 11.0, 3), ["VV", "HH"], rcs=field(azimuth), units=grid(FULL).units)
        result = combine_datasets([grid(FULL), moved(SIGNED)], "join", tol=0.01)
        self.assertEqual(result.shape, (72, 1, 3, 2))
        np.testing.assert_allclose(result.azimuths, SIGNED, atol=0.0041)
        self.assertEqual(join_datasets(grid(FULL), moved(SIGNED)).shape, (144, 1, 3, 2))
        with self.assertRaisesRegex(ValueError, "collapse within the matching"):
            join_datasets(grid(FULL), grid(SIGNED), tol=6.0)


POLICIES = "priority-first", "priority-last", "power-mean", "coherent-mean"


def scaled(azimuth, factor, **options):
    """A measurement whose field is ``factor`` times the common one."""
    with patch("test_align.field", lambda azimuth: factor * field(azimuth)):
        return grid(azimuth, **options)


class Merge(unittest.TestCase):
    def check(self, result, azimuth, looks, policy, unit="deg"):
        """``looks``: for each file the factor of its look at every azimuth of the result, NaN without one."""
        looks = np.array(looks, complex)
        some = np.any(np.isfinite(looks), axis=0)
        pick = looks if policy == "priority-first" else looks[::-1]
        chosen = pick[np.argmax(np.isfinite(pick), axis=0), np.arange(looks.shape[1])]
        count = np.sum(np.isfinite(looks), axis=0)
        level = np.nansum(np.abs(looks) ** 2, axis=0) / np.maximum(count, 1)
        if policy == "coherent-mean":
            chosen = np.nansum(looks, axis=0) / np.maximum(count, 1)
        if policy != "power-mean":
            level = np.abs(chosen) ** 2
        np.testing.assert_allclose(result.azimuths, azimuth if unit == "deg" else np.deg2rad(azimuth), atol=2e-6)
        power = np.where(some, level, np.nan)[:, None, None, None] * np.abs(field(azimuth)) ** 2
        np.testing.assert_allclose(result.power, power, rtol=3e-5)
        phase = some & (count == 1) if policy == "power-mean" else some
        if policy == "power-mean":
            chosen = np.nansum(looks, axis=0)
        np.testing.assert_array_equal(np.isfinite(result.phase).all(axis=(1, 2, 3)), phase)
        turned = np.exp(1j * result.phase[phase]) * np.exp(-1j * np.angle(chosen[phase, None, None, None] * field(azimuth)[phase]))
        np.testing.assert_allclose(turned, 1.0, atol=3e-5)

    def test_each_direction_is_merged_and_stored_once(self):
        sector, wrapped = SIGNED[20:50], np.arange(-160.0, 70.0, 5.0)
        everywhere = lambda azimuth: np.ones(len(azimuth), bool)
        for one, other, expected, has_one, has_other in (
                (FULL, SIGNED, SIGNED, everywhere, everywhere),
                (FULL_CLOSED, SIGNED, FULL_CLOSED, everywhere, everywhere),
                (FULL, SIGNED_CLOSED, SIGNED_CLOSED, everywhere, everywhere),
                (FULL_CLOSED, SIGNED_CLOSED, SIGNED_CLOSED, everywhere, everywhere),
                (FULL_CLOSED, FULL, FULL_CLOSED, everywhere, everywhere),
                (FULL[40:], sector, wrapped, lambda azimuth: azimuth < 0.0, lambda azimuth: azimuth >= -80.0)):
            for policy, storage, unit, order in itertools.product(
                    POLICIES, ("complex", "solver field", "power and phase"), ("deg", "rad"), (1, -1)):
                with self.subTest(one=one[[0, -1]], other=other[[0, -1]], policy=policy, storage=storage, unit=unit, order=order):
                    files = [scaled(one, 1.0, unit=unit, storage=storage), scaled(other, 0.5j, unit=unit, storage=storage)][::order]
                    result, report = stitch_datasets(*files, policy=policy, return_report=True)
                    looks = [np.where(has_one(expected), 1.0, np.nan), np.where(has_other(expected), 0.5j, np.nan)][::order]
                    self.check(result, expected, looks, policy, unit)
                    both = 6 * int(np.sum(has_one(expected) & has_other(expected)))
                    self.assertEqual((report["overlap_count"], report["conflict_count"], report["max_contributors"]), (both, both, 2))

    def test_three_files_and_missing_samples(self):
        def hole(samples):
            samples[60] = np.nan  # 300 deg
        files = [(changed(scaled(FULL, 1.0), hole), 1.0), (scaled(SIGNED, 0.5j), 0.5j), (scaled(np.arange(-90.0, 91.0, 5.0), -2.0), -2.0)]
        for policy, order in itertools.product(POLICIES, itertools.permutations(range(3))):
            with self.subTest(policy=policy, order=order):
                looks = np.array([np.full(72, factor, complex) for _file, factor in files])
                looks[0, SIGNED == -60.0] = np.nan
                looks[2, np.abs(SIGNED) > 90.0] = np.nan
                self.check(stitch_datasets(*(files[index][0] for index in order), policy=policy), SIGNED, looks[list(order)], policy)

    def test_a_file_counts_once_for_each_direction(self):
        # The closed sweep has the direction 0 at 0 and at 360, and it changed meanwhile.
        def drift(samples):
            samples[-1] *= 3.0
        def no_start(samples):
            samples[0] = np.nan
        closed, other = changed(grid(FULL_CLOSED), drift), scaled(SIGNED_CLOSED, 0.5)
        for policy, factor in zip(POLICIES, (1.0, 0.5, np.sqrt((1.0 + 0.25) / 2.0), 0.75)):
            result = stitch_datasets(closed, other, policy=policy)
            np.testing.assert_array_equal(result.azimuths, SIGNED_CLOSED)
            np.testing.assert_allclose(result.power[36], factor ** 2 * np.abs(field([0.0])[0]) ** 2, rtol=1e-5)
            # Without a look at 0, the one at 360 stands in for it.
            result = stitch_datasets(other, changed(closed, no_start), policy=policy)
            factor = dict(zip(POLICIES, (0.5, 3.0, np.sqrt((9.0 + 0.25) / 2.0), 1.75)))[policy]
            np.testing.assert_allclose(result.power[36], factor ** 2 * np.abs(field([0.0])[0]) ** 2, rtol=1e-5)
            # A closed result keeps both looks of the closed file, and each is merged with the other file.
            result = stitch_datasets(closed, scaled(SIGNED, 0.5), policy=policy)
            np.testing.assert_array_equal(result.azimuths, FULL_CLOSED)
            ends = dict(zip(POLICIES, ((1.0, 3.0), (0.5, 0.5), np.sqrt((0.625, 4.625)), (0.75, 1.75))))[policy]
            np.testing.assert_allclose(result.power[[0, -1]], np.array(ends)[:, None, None, None] ** 2 * np.abs(field([0.0, 0.0])) ** 2,
                                       rtol=1e-5)

    def test_two_halves_that_meet_at_both_ends(self):
        for first, second, expected in ((FULL_CLOSED[:37], FULL_CLOSED[36:], FULL_CLOSED), (FULL_CLOSED[:37], SIGNED_CLOSED[:37], SIGNED_CLOSED)):
            for policy in POLICIES:
                looks = np.full((2, 73), np.nan, complex)
                in_first = (expected % 360.0 <= 180.0)
                looks[0, in_first], looks[1, ~in_first | np.isin(expected % 360.0, (0.0, 180.0))] = 1.0, 0.5j
                self.check(stitch_datasets(scaled(first, 1.0), scaled(second, 0.5j), policy=policy), expected, looks, policy)

    def test_what_plain_numbers_merge_stays_as_it_was(self):
        long = np.arange(-180.0, 361.0, 5.0)  # a sweep that passes half of the circle twice
        for one, other, expected in ((FULL, FULL, FULL), (FULL[60:], FULL[:12], np.r_[FULL[:12], FULL[60:]]),
                                     (long, FULL, long), (FULL_CLOSED, FULL_CLOSED, FULL_CLOSED)):
            for policy in POLICIES:
                looks = [np.where(np.isin(expected, azimuth), factor, np.nan) for azimuth, factor in ((one, 1.0), (other, 0.5j))]
                result = stitch_datasets(scaled(one, 1.0), scaled(other, 0.5j), policy=policy)
                self.check(result, expected, looks, policy)
                self.assertEqual(operation_notes(result), [])
        single = scaled(FULL_CLOSED, 1.0)
        for policy in POLICIES:
            np.testing.assert_allclose(stitch_datasets(single, policy=policy).rcs, single.rcs, rtol=1e-6)

    def test_the_tolerance_holds_for_every_azimuth(self):
        moved = RcsGrid(SIGNED + 0.004, [0.0], np.linspace(9.0, 11.0, 3), ["VV", "HH"], rcs=field(SIGNED), units=grid(FULL).units)
        self.assertEqual(combine_datasets([grid(FULL), moved], "stitch", tol=0.01).shape, (72, 1, 3, 2))
        self.assertEqual(combine_datasets([grid(FULL), moved], "stitch").shape, (144, 1, 3, 2))
        with self.assertRaisesRegex(ValueError, "collapse within the matching"):
            stitch_datasets(grid(FULL), grid(SIGNED), tol=6.0)


class DatasetsTab(WindowTestCase):
    def test_merge(self):
        window = self.window
        self.add(scaled(FULL, 1.0), "SENTRi")
        self.add(scaled(SIGNED, 0.5), "PO")
        for policy, factor in zip(POLICIES[:3], (1.0, 0.5, np.sqrt(0.625))):
            with self.subTest(policy=policy):
                self.select(0, 1)
                rows = window.table.rowCount()
                with (patch.object(JoinDialog, "exec", return_value=QDialog.Accepted),
                      patch.object(JoinDialog, "get_params", return_value={"policy": policy, "tol": 1e-6})):
                    window.btn_join.click()
                self.assertTrue(self.wait(lambda: window.table.rowCount() > rows and policy in window.status.currentMessage()))
                self.assertEqual(window.status.currentMessage(), (
                    "Overlap merge created 1 dataset from 2 operands. Azimuths a full turn apart were matched, such as 180 for "
                    f"-180 deg. 432 overlap cell(s), 432 conflict(s) resolved by {policy}, 0 missing output cell(s), maximum 2 "
                    "contributor(s) per cell."))
                result = window.table.item(rows, 0).data(256)
                np.testing.assert_array_equal(result.azimuths, SIGNED)
                np.testing.assert_allclose(result.power, factor ** 2 * np.abs(field(SIGNED)) ** 2, rtol=1e-5)

    def test_join(self):
        window = self.window
        self.add(grid(FULL), "SENTRi")
        self.add(grid(SIGNED), "PO")
        self.select(0, 1)
        with patch.object(JoinDialog, "exec", return_value=QDialog.Accepted):
            window.btn_join.click()
        self.assertTrue(self.wait(lambda: "Join created" in window.status.currentMessage()))
        self.assertIn("Join created. Azimuths a full turn apart were matched, such as 180 for -180 deg. Equal or",
                      window.status.currentMessage())
        self.assertEqual(window.table.item(2, 0).data(256).shape, (72, 1, 3, 2))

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
