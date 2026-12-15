"""Every active S and K output must match its unfused evaluation."""
import unittest
import numpy as np

from ghost_backend.twod import operators
from ghost_backend.twod.assembly.native import far
from scripts.check_twod_far_quadrature import table


@unittest.skipUnless(far.library() is not None, 'native far kernel unavailable')
class FarAccumulation(unittest.TestCase):
    def test_separate_layers_and_direct_flux(self):
        rng = np.random.default_rng(3225)
        for k in (2., 3.5-.5j):
            for q in (5, 6, 7, 8, 9, 16):
                t, w = operators._get_quadrature(q)
                obs, src = rng.random((5, q, 2)), rng.random((7, q, 2)) + 2
                mask = rng.random((5, 7)) > .2
                for degree in (1, 2, 3):
                    phi = operators._polynomial_values(t, degree)
                    for direction in (False, True):
                        args = (table(k), k, obs, src, w, phi, obs[:, 0], src[:, 0], mask, direction)
                        together = far.far_block(*args, True, True, True)
                        s = far.far_block(*args, True, False, False)
                        d = far.far_block(*args, False, True, True)
                        for got, ref in zip(together, (s[0], d[1], d[2])):
                            self.assertEqual(got.tobytes(), ref.tobytes())
                            self.assertFalse(got[:, ~mask].any())
                        if degree == 1 and far.flux_library() is not None:
                            direct = far.far_block(*args, True, True, True, direct_flux=True)
                            split = far.far_block(*args, True, False, False, direct_flux=True)
                            self.assertTrue(direct[3].any())
                            self.assertEqual(direct[3].tobytes(), split[3].tobytes())
                            for got, ref in zip(direct[:3], together):
                                self.assertEqual(got.tobytes(), ref.tobytes())
