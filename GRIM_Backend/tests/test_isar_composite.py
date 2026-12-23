"""Check that Composite reads a flash the same wherever it falls."""
import unittest
import warnings

import numpy as np

from GRIM_Backend.isar.geometry import angular_sublooks
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.tests.test_isar_formation import dataset, field

FREQUENCY = np.linspace(9.0e9, 11.0e9, 41)
POINT = (0.3, 0.2)


def flash(azimuth, centre, width=3.0):
    """One point seen only near one azimuth; ``width`` is its -3 dB width."""
    away = (azimuth - centre + 180.0) % 360.0 - 180.0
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
        centres = []
        for look in looks:
            angles = azimuth[look] - azimuth[look[0]]
            angles = np.where(angles < 0.0, angles + 360.0, angles)
            self.assertTrue(np.all(np.diff(angles) > 1.0e-9))  # each direction once, in order
            self.assertLessEqual(angles[-1], 10.0 + 1.0e-6)
            centres.append(azimuth[look[0]] + angles.mean())
        directions = {round(value % 360.0, 6) for value in azimuth}
        self.assertEqual({round(value % 360.0, 6) for look in looks for value in azimuth[look]}, directions)
        hops = np.diff(centres + [centres[0] + 360.0] if closed else centres)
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
        levels = [level_db(composite(self.circle, flash(self.circle, centre)))
                  for centre in (0.0, 1.25, 5.0, 90.0, 181.0, 270.0, 359.0)]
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

    def test_an_unmeasured_sector_leaves_out_only_its_own_looks(self):
        samples = flash(self.circle, 0.0)
        samples[(self.circle > 100.0) & (self.circle < 117.0)] = np.nan
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            band = composite(self.circle, samples)
        self.assertLess(band["composite"], 144)
        self.assertEqual(band["composite"], len(band["composite_sublooks"]))
        self.assertIn("no measured phase", band["isar_metadata_notes"][0])
        self.assertAlmostEqual(level_db(band), level_db(composite(self.circle, flash(self.circle, 0.0))), places=5)


if __name__ == "__main__":
    unittest.main()
