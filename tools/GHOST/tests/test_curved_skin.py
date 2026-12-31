"""Check what a part in a flat skin returns from a round one, against exact cylinders.

    python -m unittest tests.test_curved_skin      # from the GHOST folder
"""
import math
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.special import h2vp, hankel2, jv, jvp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ghost_backend.assembly.curved_skin import (
    ELEVATIONS, FlatSkin, bends_at, flat_skin_json, read_flat_skin, settling_way)
from ghost_backend.assembly.fields import (
    C0, _load_pattern, point_pattern_convention_metadata, point_scatterer_amplitude, prepare_point_pattern)

WAVENUMBER = 2.0 * math.pi                  # lengths are in wavelengths
RISES = np.array([0.5, 2.0, 5.0, 10.0, 15.0, 20.0, 30.0, 45.0, 60.0, 90.0])


def on_a_cylinder(radius, z, elevations):
    """The exact field along the skin for V and H, over the arriving one, exp(+jwt)."""
    x, turn = WAVENUMBER * radius, np.radians(90.0 - elevations)[:, None]
    m = np.arange(-int(x + 25), int(x + 25) + 1)
    waves = 1j ** m * np.exp(1j * m * turn)
    j, dj, h, dh = jv(m, x), jvp(m, x), hankel2(m, x), h2vp(m, x)
    v = j - h * (dj - 1j * z * j) / (dh - 1j * z * h)
    current = -1j * (dj - dh * (j + 1j * z * dj) / (h + 1j * z * dh))
    return tuple((waves * field).sum(axis=1) / np.exp(1j * x * np.cos(turn[:, 0])) for field in (v, current))


def two_ways(field, exact):
    return 40.0 * np.log10(np.abs(field / exact))


def skin(z=0.0):
    return FlatSkin(np.full((len(ELEVATIONS), 2), z, complex), WAVENUMBER)


class FieldTests(unittest.TestCase):
    def test_exact_cylinders(self):
        """Within 3 dB both ways from a radius of a sixth of a wavelength on, where the flat skin is up to 60 dB off."""
        rise = np.sin(np.radians(RISES))
        for z in (0.0, 0.05 + 0.25j, 0.3 + 0.5j, 1.0):
            held = skin(z)
            for radius, limit in ((0.16, 3.0), (0.4, 2.2), (1.27, 1.0), (5.0, 0.6), (50.0, 0.3)):
                for channel, exact in enumerate(on_a_cylinder(radius, z, RISES)):
                    with self.subTest(z=z, radius=radius, channel="VH"[channel]):
                        off = two_ways(held.bent(channel, rise, np.full(len(rise), 1.0 / radius)), exact)
                        self.assertLess(np.abs(off).max(), limit, off)
        flat = [np.abs(two_ways(skin().flat(channel, rise), exact)).max()
                for channel, exact in enumerate(on_a_cylinder(1.27, 0.0, RISES))]
        self.assertGreater(flat[0], 6.0)
        self.assertGreater(flat[1], 50.0)

    def test_a_flat_skin_stays_as_it_is(self):
        rise = np.sin(np.radians(RISES))
        for z in (0.0, 0.05 + 0.25j):
            held = skin(z)
            for channel in range(2):
                flat = held.flat(channel, rise)
                np.testing.assert_array_equal(held.bent(channel, rise, np.zeros(len(rise))), flat)
                np.testing.assert_allclose(held.bent(channel, rise, np.full(len(rise), 1e-6))[1:], flat[1:], rtol=1e-3)
        np.testing.assert_allclose(skin().flat(0, np.array([0.0, 0.5])), [2.0, 2.0])
        np.testing.assert_allclose(skin().flat(1, np.array([0.0, 0.5])), [0.0, 1.0])
        self.assertEqual((skin().shows_from(0, 0), skin().shows_from(1, 1)), (0.0, 10.0))

    def test_the_bend_that_counts(self):
        """It is measured farther out for a longer wave and a flatter skin."""
        self.assertAlmostEqual(settling_way(1.0, WAVENUMBER), 0.4 * (2.0 / WAVENUMBER) ** (1 / 3))
        self.assertGreater(settling_way(0.1, WAVENUMBER), 4.0 * settling_way(1.0, WAVENUMBER))
        distances = [0.05, 0.1, 0.2, 0.4, 0.8, 1.6]
        measured = np.array([distances, [1.0] * 6, [0.0] * 6, [0.0, 0.0, 0.0, 0.0, 0.5, 0.5], [0.02] * 6])
        found = bends_at(measured, WAVENUMBER)
        np.testing.assert_allclose(found[[0, 1, 3]], [1.0, 0.0, 0.0])      # the last one would count from 3.7 on
        self.assertTrue(0.0 < found[2] < 0.5)
        self.assertAlmostEqual(bends_at(measured, 50.0 * WAVENUMBER)[3], 0.02)

    def test_the_impedance_in_a_file(self):
        impedances = [[(0.1j * row, 0.2 + row) for row in range(len(ELEVATIONS))], [(1.0, 2.0)] * len(ELEVATIONS)]
        text = flat_skin_json([8.0, 10.0], impedances)
        held = read_flat_skin(text, [10.0])
        self.assertEqual(held.shape, (len(ELEVATIONS), 1, 2))
        np.testing.assert_allclose(held[:, 0], impedances[1])
        np.testing.assert_allclose(read_flat_skin(text, [8.0, 10.0])[:, 0], impedances[0])
        self.assertIsNone(read_flat_skin(text, [9.0]))


class CopyTests(unittest.TestCase):
    """A part of which a flat skin of metal shows the same at every look: V as strong as H is out along the normal."""

    FREQUENCY = C0 / 1.0e9 / 0.03                   # 3 cm

    def pattern(self, flat_skin=True):
        elevations = np.arange(0.0, 91.0, 1.0)
        rise = np.sin(np.radians(elevations))
        field = np.zeros((5, len(elevations), 1, 3), complex)
        field[:, :, 0, 0], field[:, :, 0, 1] = 1.0, -rise ** 2
        field[:, -1, 0, 1] = 1.0                    # at 90 degrees V and H are x and y
        pattern = prepare_point_pattern(dict(
            azimuths=np.arange(0.0, 361.0, 90.0), elevations=elevations, frequencies=[self.FREQUENCY], amp=field,
            polarizations=("VV", "HH", "VH"), time_convention="exp(+jwt)", **point_pattern_convention_metadata()))
        self.assertIsNone(pattern.flat_skin)
        return pattern._replace(flat_skin=np.zeros((len(ELEVATIONS), 1, 2), complex)) if flat_skin else pattern

    @staticmethod
    def bends(radius):
        """A cylinder along y, for a part with its x along x."""
        turn = np.radians(np.arange(16) * 22.5)
        distances = 0.0015 * 1.4 ** np.arange(16)
        return np.concatenate([distances[None], np.repeat(np.cos(turn)[:, None] ** 2 / radius, 16, axis=1)])

    def test_a_copy_on_a_tube(self):
        radius, pattern = 0.0381, self.pattern()
        elevations = np.array([0.5, 5.0, 20.0, 60.0])
        a = np.radians(elevations)
        across = np.stack([np.cos(a), 0.0 * a, np.sin(a)], axis=1)
        options = dict(roll_ref=[1.0, 0.0, 0.0], skin_bends=self.bends(radius))
        found = point_scatterer_amplitude(pattern, np.zeros(3), [0.0, 0.0, 1.0], across, self.FREQUENCY, **options)
        exact = on_a_cylinder(radius / 0.03, 0.0, elevations)
        for channel, name in enumerate(("F_vv", "F_hh")):
            level = 20.0 * np.log10(np.abs(found[name] / (exact[channel] / 2.0) ** 2))
            self.assertLess(np.abs(level).max(), 1.0, level)
        straight = point_scatterer_amplitude(pattern, np.zeros(3), [0.0, 0.0, 1.0], [[0.0, 0.0, 1.0]], self.FREQUENCY, **options)
        np.testing.assert_allclose([straight["F_vv"], straight["F_hh"]], 1.0, atol=1e-12)
        # Along the tube the skin is flat, and without the bends or the flat skin nothing changes.
        along = across[:, [1, 0, 2]]
        for looks, changes in ((along, {}), (across, dict(skin_bends=None)), (across, dict(pattern=self.pattern(False)))):
            choice = dict(options, pattern=pattern, **changes) if "pattern" not in changes else dict(options, **changes)
            placed = point_scatterer_amplitude(location=np.zeros(3), aperture_normal=[0.0, 0.0, 1.0], directions=looks,
                                               frequency_ghz=self.FREQUENCY, **choice)
            as_solved = point_scatterer_amplitude(self.pattern(False), np.zeros(3), [0.0, 0.0, 1.0], looks, self.FREQUENCY,
                                                  roll_ref=[1.0, 0.0, 0.0])
            for name in placed:
                np.testing.assert_allclose(placed[name], as_solved[name], atol=1e-12)

    def test_every_way_to_compute_it_agrees(self):
        class Open:
            def visible(self, points, look, cancel_check=None):
                return np.ones(len(points), bool)

        pattern, rng = self.pattern(), np.random.default_rng(4)
        looks = rng.normal(size=(40, 3))
        looks /= np.linalg.norm(looks, axis=1)[:, None]
        arguments = (pattern, [0.01, 0.02, 0.03], [0.6, 0.0, 0.8], looks, self.FREQUENCY)
        options = dict(roll_ref=[0.0, 1.0, 0.0], skin_bends=self.bends(0.05))
        wanted = point_scatterer_amplitude(*arguments, **options)
        one_by_one = point_scatterer_amplitude(*arguments, occluder=Open(), **options)
        caches = dict(_interpolator_cache={}, _oriented_pattern_cache={})
        point_scatterer_amplitude(*arguments, **dict(options, skin_bends=self.bends(0.5)), **caches)
        cached = point_scatterer_amplitude(*arguments, **options, **caches)
        self.assertGreater(np.abs(wanted["F_vh"]).max(), 0.1)
        for name in wanted:
            np.testing.assert_allclose(one_by_one[name], wanted[name], atol=1e-12)
            np.testing.assert_allclose(cached[name], wanted[name], atol=1e-12)

    def test_a_pattern_is_read_as_before(self):
        self.assertEqual(len(_load_pattern(self.pattern())), 5)


if __name__ == "__main__":
    unittest.main()
