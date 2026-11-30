"""Regression for excessive adaptive refinement between almost collinear P1 panels."""
from fractions import Fraction
import unittest
from unittest.mock import patch

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.special import hankel2

from ghost_backend.twod import operators
from ghost_backend.twod.assembly.native import near
from ghost_backend.twod.geometry import LinearElement


WAVENUMBER = 2 * np.pi * 2.5e9 / 299792458.0


def make_panel(start, end):
    start, end = np.asarray(start), np.asarray(end)
    length = np.linalg.norm(end - start)
    tangent = (end - start) / length
    return LinearElement(name='edge', seg_type=2, ibc_flag=0, pos_mat=0,
                         neg_mat=0, node_ids=(0, 1), p0=start, p1=end,
                         center=(start + end) / 2, tangent=tangent,
                         normal=np.array([-tangent[1], tangent[0]]),
                         length=length, panel_index=0)


def signed_distance(point, line):
    # Compute the determinant exactly for the binary input endpoints. Even
    # where long double has double precision this resolves the near-zero flux.
    x0, y0 = map(Fraction, line.p0)
    x1, y1 = map(Fraction, line.p1)
    x, y = map(Fraction, point)
    return float((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / line.length


def reference_blocks(obs, src, observer_derivative):
    # The signed normal distance varies linearly along the opposite panel.
    x, weights = leggauss(64)
    t = (1 + x) / 2
    basis_weights = np.column_stack((1 - t, t)) * (weights / 2)[:, None]
    difference = (obs.p0 - src.p0 + t[:, None, None] * (obs.p1 - obs.p0)
                  - t[None, :, None] * (src.p1 - src.p0))
    r = np.linalg.norm(difference, axis=-1)
    other, line = (src, obs) if observer_derivative else (obs, src)
    height = (1 - t) * signed_distance(other.p0, line) + t * signed_distance(other.p1, line)
    # Swapping the differentiated endpoint reverses both the projection and
    # the Hankel derivative sign, so the two signs cancel in this expression.
    height = height[None, :] if observer_derivative else height[:, None]
    s_kernel = 0.25j * hankel2(0, WAVENUMBER * r)
    k_kernel = 0.25j * WAVENUMBER * hankel2(1, WAVENUMBER * r) * height / r
    area = obs.length * src.length
    return tuple(area * (basis_weights.T @ kernel @ basis_weights)
                 for kernel in (s_kernel, k_kernel))


class TestP1NearQuadrature(unittest.TestCase):
    def check_pairs(self, integrate):
        # Coordinates of two disjoint, slanted elements from a coated polygon.
        # The shifted controls keep real normal offsets, including 0.2 nm.
        obs = make_panel((-.037, -.031), (-.036342525, -.030891625))
        start = np.array([-.03568505, -.03078325])
        end = np.array([-.029265, -.029725])
        for offset in (0., 2e-10, 1.8e-4):
            src = make_panel(start + offset * obs.normal, end + offset * obs.normal)
            for observer_derivative in (True, False):
                with self.subTest(offset=offset, observer_derivative=observer_derivative):
                    actual = integrate(obs, src, observer_derivative)
                    expected = reference_blocks(obs, src, observer_derivative)
                    np.testing.assert_allclose(actual, expected, rtol=2e-11, atol=1e-20)

    def test_scalar(self):
        def integrate(obs, src, derivative):
            # Unequal quadrature orders select the scalar path. Both adaptive
            # APIs must converge within two subdivisions at the default rtol.
            return operators._integrate_linear_pair_adaptive_sk(
                obs, src, WAVENUMBER, derivative, 16, 15, max_depth=2)
        self.check_pairs(integrate)

    @staticmethod
    def integrate_batch(obs, src, derivative):
        s, k = operators._integrate_linear_pairs_adaptive_sk_batched(
            [obs], [src], WAVENUMBER, derivative, 16, max_depth=2)
        return s[0], k[0]

    def test_numpy_batch(self):
        with patch.object(near, 'ENABLED', False):
            self.check_pairs(self.integrate_batch)

    @unittest.skipUnless(near.available(), 'compatible native near library unavailable')
    def test_native_batch(self):
        with patch.object(near, 'box_blocks', wraps=near.box_blocks) as blocks:
            self.check_pairs(self.integrate_batch)
            self.assertTrue(blocks.called)
