"""P1 assembly fast paths must preserve the original contraction order."""
from types import SimpleNamespace
import unittest

import numpy as np

from ghost_backend.twod.assembly.native import far


@unittest.skipUnless(far.library() is not None, 'native far kernel unavailable')
class P1Construction(unittest.TestCase):
    def test_interval_crossings_and_mask(self):
        rng = np.random.default_rng(390)
        shape = (3, 13, 2)
        coeff = rng.normal(size=shape) + 1j * rng.normal(size=shape)
        bounds = np.array([.01, 1., 2., 3.])

        def table(c):
            return SimpleNamespace(native_checked=True, bounds=bounds, normalized_power=c)

        # Appending an exact zero to the polynomial disables all strip kernels.
        scalar = table(np.pad(coeff, ((0, 0), (0, 1), (0, 0))))
        fast = table(coeff)
        t, w = np.polynomial.legendre.leggauss(7)
        phi = np.column_stack((1-t, 1+t)) / 2
        x = rng.uniform(-.06, .06, (4, 7, 2))
        y = rng.uniform(-.06, .06, (7, 7, 2))
        y[:, :, 0] += np.array([.45, 1., 1.5, 2., 2.5, .45, 1.])[:, None]
        x[0] = 0
        y[-1] = [1., 0.]
        mask = rng.random((len(x), len(y))) > .25
        mask[0] = True
        on, sn = rng.normal(size=(4, 2)), rng.normal(size=(7, 2))
        for reverse in (True, False):
            for mirrored in (True, False):
                args = (2-.05j, x, y, w, phi, on, sn, mask, reverse, True, True, mirrored)
                ref = far.far_block(scalar, *args)
                got = far.far_block(fast, *args)
                self.assertIsNotNone(ref)
                self.assertIsNotNone(got)
                for a, b in zip(ref, got):
                    if a is None:
                        self.assertIsNone(b)
                    else:
                        np.testing.assert_array_equal(a, b)
                        self.assertFalse(b[:, ~mask].any())
        y[-1, -1] = [.001, 0.]
        self.assertIsNone(far.far_block(fast, *args))

    def test_repeated_and_omitted_destinations(self):
        rng = np.random.default_rng(587)
        for m, n in ((7, 24), (8, 15), (8, 16), (17, 117), (19, 512), (9, 513)):
            rows = rng.integers(21, size=m)
            cols = rng.integers(21, size=(n, 2))
            rmap = rng.integers(-1, 6, size=21)
            cmap = rng.integers(-1, 8, size=21)
            weights = rng.standard_normal(21) + 1j * rng.standard_normal(21)
            scale = rng.standard_normal((m, n))
            shape = (2, m, 2*n)
            strided = (rng.standard_normal(shape) + 1j*rng.standard_normal(shape))[:, :, ::2]
            for layout in ('C', 'F'):
                test = np.ones((6, 8), complex, order=layout)
                expected = test.copy(order='K')
                for dest, values in ((expected, strided), (test, strided.copy())):
                    self.assertTrue(far.scatter_tile(dest, rows, cols, rmap, cmap, values,
                                                     scale, weights))
                np.testing.assert_array_equal(test, expected)
