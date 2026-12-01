"""Regression tests for the translated thin-gap frame and its electrical-length limit."""
import unittest
from unittest.mock import patch

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.special import hankel2

from ghost_backend.twod.assembly import thin_gap
from ghost_backend.twod.assembly.native import near


def panels(starts, ends):
    starts, ends = np.asarray(starts, dtype=float), np.asarray(ends, dtype=float)
    edge = ends - starts
    unit_normal = np.column_stack((edge[:, 1], -edge[:, 0])) / np.linalg.norm(edge, axis=1)[:, None]
    return starts, ends, unit_normal


def reference(obs, src, k, observer_derivative, degree):
    # Direct two-dimensional Gauss integration is well resolved on the end-to-end
    # fixture (gap 0.042 lengths). Form differences before evaluating any nodes.
    t, weights = leggauss(64)
    t, weights = (t + 1) / 2, weights / 2
    op, oq, on = obs
    sp, sq, sn = src
    oe, se = oq - op, sq - sp
    displacement = (op - sp) + t[:, None, None] * oe - t[None, :, None] * se
    distance = np.linalg.norm(displacement, axis=-1)
    normal = on if observer_derivative else sn
    projection = ((op - sp) @ normal + t[:, None] * (oe @ normal)
                  - t[None, :] * (se @ normal))
    sign = -1 if observer_derivative else 1
    kernels = (0.25j * hankel2(0, k * distance),
               sign * 0.25j * k * hankel2(1, k * distance) * projection / distance)
    basis = weights[:, None] * t[:, None] ** np.arange(degree + 1)
    area = np.linalg.norm(oe) * np.linalg.norm(se)
    return [area * (basis.T @ kernel @ basis) for kernel in kernels]


class TestThinGapQuadrature(unittest.TestCase):
    def check_translations(self):
        origins = np.array([[3., -1.], [30., -10.], [300., -100.]])
        edge = .001 * np.array([np.cos(np.deg2rad(219.)), np.sin(np.deg2rad(219.))])
        across = np.array([-edge[1], edge[0]])
        obs = panels(origins + (1.6 + .042) * edge + 1.3 * 7e-6 * across,
                     origins + (1.0 + .042) * edge + 7e-6 * across)
        src = panels(origins + edge, origins)
        for k, observer_derivative, degree in ((81., True, 1), (126.2 - 4.2j, False, 3)):
            with self.subTest(k=k, observer_derivative=observer_derivative, degree=degree):
                for i, (o, s) in enumerate(zip(zip(*obs), zip(*src))):
                    with self.subTest(origin=origins[i].tolist()):
                        pair_o, pair_s = (tuple(v[None] for v in side) for side in (o, s))
                        block = thin_gap.thin_gap_moments(pair_o, pair_s, k, observer_derivative,
                                                          degree=degree, max_depth=8)[0]
                        expected = reference(o, s, k, observer_derivative, degree)
                        # Apply the relative tolerance separately to every moment,
                        # including the small normal derivative on these panels.
                        np.testing.assert_allclose(block, expected, rtol=1e-8, atol=0.)

    def test_translated_pairs_numpy(self):
        with patch.object(near, 'ENABLED', False):
            self.check_translations()

    @unittest.skipUnless(near.available(), 'compatible native near library unavailable')
    def test_translated_pairs_native(self):
        with patch.object(near, 'thin_analytic', wraps=near.thin_analytic) as analytic:
            self.check_translations()
            self.assertTrue(analytic.called)

    def test_electrical_length(self):
        # The second pair has its longer panel on the source side. The first
        # pair stays within the limit even when the second pair exceeds it.
        obs = panels([[0, 0], [0, .02]], [[.5, 0], [.5, .02]])
        src = panels([[0, .01], [0, 0]], [[.25, .01], [1, 0]])
        accepted = thin_gap.thin_gap_moments(obs, src, 3., True, degree=1)
        self.assertTrue(np.isfinite(accepted).all())
        for k in (np.nextafter(3., np.inf), 2.5 - 2.j, 30.):
            for o, s in ((obs, src), (src, obs)):
                with self.subTest(k=k, observer_longer=o is src):
                    with self.assertRaisesRegex(FloatingPointError, r'\|k\|L <= 3'):
                        thin_gap.thin_gap_moments(o, s, k, True, degree=1, max_depth=2)

    def test_length_limit_matches_the_mesh_scalar_norm(self):
        # Depending on BLAS, a batched length can round one ulp to either
        # side of the length stored by the mesh. Exercise both directions.
        for delta, k in (([-.542570905763427, 1.4860886807315785], 1.8962887656244023),
                         ([-.8132907496122839, -1.1469547847031776], 2.1336526926157386)):
            with self.subTest(edge=delta, k=k):
                edge = np.array(delta)
                start = .2 * edge + .02 * np.array([-edge[1], edge[0]])
                obs = panels([start], [start + .4 * edge])
                src = panels([[0., 0.]], [edge])
                if float(np.linalg.norm(edge)) * abs(complex(k)) <= 3.:
                    block = thin_gap.thin_gap_moments(obs, src, k, True, degree=1)
                    self.assertTrue(np.isfinite(block).all())
                else:
                    with self.assertRaisesRegex(FloatingPointError, r'\|k\|L <= 3'):
                        thin_gap.thin_gap_moments(obs, src, k, True, degree=1)

    def test_near_contact(self):
        # A translated overlap with relative height 1e-12 cannot resolve the
        # endpoint layer. Keep the refusal, also for near-touching end panels.
        cases = [
            ([[76.48421872844885, 64.4217687237691]], [[77.48421872844885, 64.4217687237691]],
             [[76.68421872844885, 64.4217687237701]], [[77.68421872844885, 64.4217687237701]], 3.),
            ([[.009563047559630422, .002923717047227493]], [[.016257180851371667, .004970318980286649]],
             [[0., 0.]], [[.009563047559630354, .0029237170472273676]], 300.),
        ]
        for o0, o1, s0, s1, k in cases:
            with self.subTest(k=k):
                with self.assertRaisesRegex(FloatingPointError, 'did not converge'):
                    thin_gap.thin_gap_moments(panels(o0, o1), panels(s0, s1), k, True,
                                              degree=3, max_depth=8)

        # Both ends of this parallel face project inside the other face. Its
        # constant K moment approaches minus half the 7 mm overlap length.
        obs = panels([[.0019126095119257787, .0005847434094464299]],
                     [[.008606742803667026, .002631345342505587]])
        src = panels([[0., 0.]], [[.009563047559630354, .0029237170472273676]])
        block = thin_gap.thin_gap_moments(obs, src, 300., True, degree=3)[0]
        np.testing.assert_allclose(block[1, 0, 0], -.0035, rtol=1e-10, atol=0.)


if __name__ == '__main__':
    unittest.main()
