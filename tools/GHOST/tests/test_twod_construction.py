"""Compare native hierarchical waves and shared-panel moments with their fallbacks."""
from itertools import product
import unittest
from unittest.mock import patch

import numpy as np
from ghost_backend.compressed import nested
from ghost_backend.twod import operators, polynomial_quadrature as pq
from ghost_backend.twod.assembly.native import construction as native


class NativeConstructionTests(unittest.TestCase):
    def setUp(self):
        if not native.near.available():
            self.skipTest('requires the near library and a supported complex product')

    def test_wave_normalization_boundaries(self):
        for m, radius in ((4, .1), (36, 1), (39, .01), (40, .001), (73, 6), (128, 12)):
            for k in (1.+0j, 1.-.45j):
                x = np.linspace(0, radius, 87)*k
                self.assertIsNotNone(native.recurrence(-(x/2)**2, m, m+25))
                y = nested.regular(x, m)
                with patch.object(native, 'recurrence', return_value=None):
                    expected = nested.regular(x, m)
                np.testing.assert_allclose(y, expected, rtol=2e-14, atol=2e-15)
        self.assertIsNone(native.recurrence(np.arange(3.), 1, 25))

    def test_gauss_contraction_with_repeated_indices(self):
        rng = np.random.default_rng(859)
        z = rng.uniform(-.5, .5, 48) + 1j*rng.uniform(-.5, .5, 48)
        y = nested.regular((3.-.1j)*abs(z), 35)
        ix = rng.integers(0, 6, 29, dtype=np.int64)
        w = rng.standard_normal((29, 8))
        up = np.empty_like(y)
        up[0] = 1
        for i in range(1, len(y)):
            np.multiply(up[i-1], z, out=up[i])
        for orders in [1, 35, 36]:
            got = native.moments(z, y, ix, w, orders)
            self.assertIsNotNone(got)
            for signed, answer in zip([up, up.conj()], got):
                values = (signed*y)[:orders].reshape(orders, -1, 8)
                ref = np.einsum('oeg,eg->eo', values[:, ix], w)
                np.testing.assert_allclose(answer, ref, rtol=1e-14, atol=3e-15)
        self.assertIsNone(native.moments(z, y, ix, w[:, ::-1], 2))
        self.assertIsNone(native.moments(z, y, ix, w, 37))
        for invalid in [-1, 6]:
            ix[0] = invalid
            self.assertIsNone(native.moments(z, y, ix, w, 2))

    def test_shared_duffy_moments(self):
        from types import SimpleNamespace
        def element(end, first):
            a, b = np.zeros(2), np.array(end)
            if not first:
                a, b = b, a
            dx, dy = b-a
            length = np.linalg.norm(b-a)
            return SimpleNamespace(p0=a, p1=b, length=length, panel_index=1,
                                   node_ids=(0, 1, 2, 3), normal=np.array([-dy, dx])/length)
        for left, right, obs, order, k in product(
                (True, False), (True, False), (True, False), (20, 36), (1.e-6, .7-.23j, 1.999)):
            pairs = [(element([.75, 0], left), element([-.25, 0], right)),
                     (element([.42, .08], left), element([-.01, .17], right))]
            args = (None, None, k, obs, order, 'shared', (left, right), None,
                    pq._PairGeometry(pairs), np.arange(2), np.tile([0., 1., 0., 1.], (2, 1)))
            with patch.object(native, 'shared', wraps=native.shared) as call:
                answer = pq._evaluate_chunk(*args)
                call.assert_called_once()
                self.assertIsNotNone(native.shared(*call.call_args.args))
            with patch.object(native, 'shared', return_value=None):
                ref = pq._evaluate_chunk(*args)
            np.testing.assert_allclose(answer, ref, rtol=1e-13, atol=3e-15)

    def test_unsupported_ranges_or_library_use_reference(self):
        t, w = operators._get_quadrature(20)
        a = np.array([[1., 0.]])
        def attempt(k):
            return native.shared(k, True, (True, True), t, w, a, -a, a, np.ones(1))
        for k in [0., 1.+.1j, 3., np.nan, -1.]:
            self.assertIsNone(attempt(k))
        with patch.object(native, '_bind', return_value=None):
            self.assertIsNone(attempt(.25))
        with patch.object(native.near, 'ENABLED', False):
            self.assertIsNone(attempt(.25))
            self.assertIsNone(native.recurrence(np.zeros(8, complex), 1, 25))
