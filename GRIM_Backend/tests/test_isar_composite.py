"""Check that Composite reads a flash the same wherever it falls."""
import unittest

import numpy as np

from GRIM_Backend.isar.geometry import angular_sublooks
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.tests.test_isar_formation import C0, dataset, field

FREQUENCY = np.linspace(9.0e9, 11.0e9, 41)
POINT = (0.3, 0.2)


def flash(azimuth, center, width=3.0):
    """One point seen only near one azimuth; ``width`` is its -3 dB width."""
    away = (azimuth - center + 180.0) % 360.0 - 180.0
    return field(azimuth, FREQUENCY, ((*POINT, 1.0),)) * np.exp(-2.0 * np.log(2.0) * (away / width) ** 2)[:, None]


def composite(azimuth, samples, **options):
    bands = form_isar(dataset(azimuth, FREQUENCY, samples=samples), reconstruction="fast",
                      aperture_mode="composite", scene_half_extent_m=(0.6, 0.6), composite_side=256, **options)[0]
    assert len(bands) == 1, len(bands)
    return bands[0]


def level_db(band, point=POINT):
    near = np.ix_(abs(band["x_range"] - point[0]) < 0.1, abs(band["y_range"] - point[1]) < 0.1)
    return 20.0 * np.log10(np.nanmax(band["magnitude"][near]))


class Looks(unittest.TestCase):
    def check(self, azimuth, count, widest_hop, closed):
        looks = angular_sublooks(range(len(azimuth)), azimuth)
        self.assertEqual(len(looks), count)
        centers = []
        for look in looks:
            angles = azimuth[look] - azimuth[look[0]]
            angles = np.where(angles < 0.0, angles + 360.0, angles)
            self.assertTrue(np.all(np.diff(angles) > 1.0e-9))  # each direction once, in order
            self.assertLessEqual(angles[-1], 10.0 + 1.0e-6)
            centers.append(azimuth[look[0]] + angles.mean())
        directions = {round(value % 360.0, 6) for value in azimuth}
        self.assertEqual({round(value % 360.0, 6) for look in looks for value in azimuth[look]}, directions)
        hops = np.diff(centers + [centers[0] + 360.0] if closed else centers)
        self.assertLessEqual(hops.max(initial=0.0), widest_hop + 1.0e-6)

    def test_looks_overlap_and_a_full_circle_has_no_ends(self):
        for name, azimuth, count, hop, closed in (
            ("circle", np.arange(0.0, 360.0, 0.5), 144, 2.5, True),
            ("circle with 0 and 360", np.arange(0.0, 360.1, 0.5), 144, 2.5, True),
            ("circle from -180", np.arange(-180.0, 180.1, 0.5), 144, 2.5, True),
            ("coarse circle", np.arange(0.0, 360.0, 5.0), 72, 5.0, True),
            ("sector", np.arange(0.0, 60.1, 0.5), 21, 2.5, False),
            ("narrow sector", np.arange(0.0, 8.1, 0.5), 1, 0.0, False),
            ("sector short of a circle", np.arange(0.0, 350.1, 1.0), 171, 2.0, False),
            ("sector through 360", np.arange(345.0, 375.1, 0.5), 9, 2.5, False),
        ):
            with self.subTest(name):
                self.check(azimuth, count, hop, closed)

    def test_a_lone_sample_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no second sample"):
            angular_sublooks(range(30), np.arange(0.0, 360.0, 12.0))


class Flashes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.circle = np.arange(0.0, 360.0, 0.5)

    def test_level_does_not_depend_on_where_the_flash_falls(self):
        levels = [level_db(composite(self.circle, flash(self.circle, center)))
                  for center in (0.0, 1.25, 5.0, 90.0, 181.0, 270.0, 359.0)]
        self.assertLess(np.ptp(levels), 1.0)
        self.assertGreater(min(levels), -4.5)

    def test_level_does_not_depend_on_where_the_sweep_starts(self):
        expected = level_db(composite(self.circle, flash(self.circle, 0.0)))
        for azimuth in (np.arange(0.0, 360.1, 0.5), np.arange(-180.0, 180.1, 0.5), np.arange(-7.0, 353.0, 0.5)):
            with self.subTest(start=azimuth[0], samples=len(azimuth)):
                self.assertAlmostEqual(level_db(composite(azimuth, flash(azimuth, 0.0))), expected, delta=0.7)

    def test_a_constant_point_keeps_its_level_and_place(self):
        band = composite(self.circle, field(self.circle, FREQUENCY, ((*POINT, 1.0),)))
        x, y = np.unravel_index(np.nanargmax(band["magnitude"]), band["magnitude"].shape)
        np.testing.assert_allclose((band["x_range"][x], band["y_range"][y]), POINT, atol=0.012)
        self.assertAlmostEqual(level_db(band), 0.0, delta=0.2)


class Sectors(unittest.TestCase):
    METHODS = ("auto", "accurate", "fast")

    def form(self, azimuth, frequency, samples, reconstruction, mode="composite", side=256):
        return form_isar(dataset(azimuth, frequency, samples=samples), reconstruction=reconstruction,
                         aperture_mode=mode, composite_side=side, length_unit="m")[0][0]

    def test_what_a_look_supports_is_shown_and_nothing_else(self):
        """Up to one pixel all around each look was once left out, 4% of the area in the first sweep."""
        for azimuth, frequency in ((np.linspace(-30.0, 30.0, 61), np.linspace(2.0e9, 4.0e9, 41)),
                                   (np.linspace(-15.0, 15.0, 61), FREQUENCY), (np.linspace(20.0, 25.0, 21), FREQUENCY)):
            across = C0 / (4.0 * frequency[-1] * np.deg2rad(azimuth[1] - azimuth[0]))
            along = C0 / (4.0 * (frequency[1] - frequency[0]))
            for reconstruction in self.METHODS:
                with self.subTest(span=np.ptp(azimuth), method=reconstruction):
                    band = self.form(azimuth, frequency, field(azimuth, frequency, ((0.0, 0.0, 1.0),)), reconstruction)
                    x, y = band["x_range"][:, None], band["y_range"]
                    # 1 on the border of the area that every azimuth of at least one look supports.
                    border = np.min([np.max([np.maximum(abs(x * cos - y * sin) / across, abs(x * sin + y * cos) / along)
                                             for angle in np.deg2rad(azimuth[look["source_indices"]])
                                             for sin, cos in ((np.sin(angle), np.cos(angle)),)], axis=0)
                                     for look in band["composite_sublooks"]], axis=0)
                    shown = np.isfinite(band["magnitude"])
                    # A PFA image ends up to one pixel before its limit, which only the tip of a look reaches.
                    self.assertGreater(shown[border < 1.0].mean(), 0.999)
                    self.assertFalse(shown[border > 1.0 + 1.0e-6].any())

    def test_a_target_is_in_its_place_if_the_azimuth_step_changes_inside_a_look(self):
        """PFA forms such a look around its middle, not around the mean of its samples."""
        for fine in (0.05, 0.1):
            azimuth = np.r_[np.arange(-5.0, -fine / 2.0, fine), np.arange(0.0, 4.9, 0.4)]
            for point in ((0.0, 1.2), (0.3, -1.1)):
                for reconstruction in self.METHODS:
                    with self.subTest(fine=fine, point=point, method=reconstruction):
                        band = self.form(azimuth, FREQUENCY, field(azimuth, FREQUENCY, ((*point, 1.0),)),
                                         reconstruction, side=512)
                        row, column = np.unravel_index(np.nanargmax(band["magnitude"]), band["magnitude"].shape)
                        away = np.hypot(band["x_range"][row] - point[0], band["y_range"][column] - point[1])
                        self.assertLess(away, 0.012)

    def test_too_few_azimuths_or_frequencies_with_samples_are_named(self):
        azimuth = np.linspace(-10.0, 10.0, 41)
        everything = np.ones((len(azimuth), len(FREQUENCY)), bool)
        one_look, one_frequency, one_frequency_each = ~everything, ~everything, ~everything
        one_look[7], one_frequency[:, 30] = True, True
        one_frequency_each[azimuth < 0.0, 12] = one_frequency_each[azimuth >= 0.0, 30] = True
        for name, measured in (("one azimuth", one_look), ("one frequency", one_frequency),
                               ("one frequency in some looks", one_frequency_each)):
            samples = np.where(measured, field(azimuth, FREQUENCY, ((*POINT, 1.0),)), np.nan)
            for mode in ("composite", "coherent")[:1 if measured is one_frequency_each else 2]:
                for reconstruction in self.METHODS:
                    with self.subTest(name, mode=mode, method=reconstruction):
                        with self.assertRaisesRegex(ValueError, "two or more azimuths and two or more frequencies"):
                            self.form(azimuth, FREQUENCY, samples, reconstruction, mode)


class Gaps(unittest.TestCase):
    """Azimuths stored without data must act as if they had been left out."""

    circle = np.arange(0.0, 360.1, 0.5)  # 0 and 360 are both stored

    @staticmethod
    def far_db(band):
        away = np.hypot(band["x_range"][:, None] - POINT[0], band["y_range"][None] - POINT[1]) > 0.3
        return 20.0 * np.log10(np.nan_to_num(band["magnitude"])[away].max())

    @classmethod
    def setUpClass(cls):
        cls.expected_far_db = cls.far_db(composite(cls.circle, field(cls.circle, FREQUENCY, ((*POINT, 1.0),))))

    def check(self, missing, notes=1, **options):
        samples = field(self.circle, FREQUENCY, ((*POINT, 1.0),))
        samples[missing] = np.nan
        band = composite(self.circle, samples, **options)
        self.assertAlmostEqual(self.far_db(band), self.expected_far_db, delta=0.5)
        self.assertAlmostEqual(level_db(band), 0.0, delta=0.2)
        self.assertEqual(len(band.get("isar_metadata_notes", ())), notes)
        np.testing.assert_allclose(band["az_values"][[0, -1]], self.circle[[0, -1]])
        used = {index for look in band["composite_sublooks"] for index in look["source_indices"]}
        self.assertFalse(used & set(np.flatnonzero(missing)))
        self.assertEqual(band["composite"], len(band["composite_sublooks"]))
        return band

    def test_a_point_stays_a_point(self):
        for first, width in ((50.0, 8.0), (51.0, 15.0), (52.5, 30.0), (350.0, 9.0)):
            with self.subTest(first=first, width=width):
                band = self.check((self.circle >= first) & (self.circle < first + width))
                self.assertRegex(band["isar_metadata_notes"][0], f"^{2 * width:g} of 721 selected azimuths have little or no phase")

    def test_a_single_sample_between_two_gaps_is_left_out(self):
        missing = (self.circle >= 50.0) & (self.circle < 80.0) & (self.circle != 65.0)
        self.check(missing)

    def test_a_short_stretch_between_gaps_is_left_out(self):
        for name, missing, stranded in (
            ("two small gaps", np.isin(self.circle, [100.0, 100.5, 102.5, 103.0]), 3),
            ("two gaps of 3 degrees", (abs(self.circle - 101.5) < 1.6) | (abs(self.circle - 107.5) < 1.6), 5),
            ("at the seam", np.isin(self.circle, [358.5, 359.0, 1.5, 2.0]), 4),
        ):
            with self.subTest(name):
                band = self.check(missing)
                self.assertIn(f"and so were {stranded} on short stretches", band["isar_metadata_notes"][0])
        # What is narrow because it was selected so stays.
        sector = np.arange(0.0, 4.1, 0.5)
        self.assertEqual(composite(sector, field(sector, FREQUENCY, ((*POINT, 1.0),)))["composite"], 1)

    def test_an_edge_frequency_shared_by_two_bands_is_no_look(self):
        missing = (self.circle >= 100.0) & (self.circle < 130.0)
        samples = field(self.circle, FREQUENCY, ((*POINT, 1.0),))
        samples[np.ix_(missing, np.arange(1, len(FREQUENCY)))] = np.nan
        for reconstruction in ("fast", "accurate"):
            with self.subTest(reconstruction):
                band = form_isar(dataset(self.circle, FREQUENCY, samples=samples), reconstruction=reconstruction,
                                 aperture_mode="composite", scene_half_extent_m=(0.6, 0.6), composite_side=256)[0][0]
                self.assertLess(self.far_db(band), -35.0)
                self.assertIn("60 of 721", band["isar_metadata_notes"][0])

    def test_a_flash_at_the_seam_keeps_its_level(self):
        samples = flash(self.circle, 0.0)
        expected = level_db(composite(self.circle, samples))
        samples[(self.circle > 100.0) & (self.circle < 117.0)] = np.nan
        self.assertAlmostEqual(level_db(composite(self.circle, samples)), expected, delta=0.7)

    def test_only_samples_in_the_chosen_band_matter(self):
        samples = field(self.circle, FREQUENCY, ((*POINT, 1.0),))
        gap = (self.circle >= 50.0) & (self.circle < 80.0)
        samples[np.ix_(gap, FREQUENCY > 9.6e9)] = np.nan
        band = composite(self.circle, samples, frequency_indices=np.flatnonzero(FREQUENCY > 9.6e9).tolist())
        self.assertIn("60 of 721", band["isar_metadata_notes"][0])

    def test_no_data_at_all_is_refused(self):
        with self.assertRaisesRegex(ValueError, "phase"):
            composite(self.circle, np.full((len(self.circle), len(FREQUENCY)), np.nan + 0j))


if __name__ == "__main__":
    unittest.main()
