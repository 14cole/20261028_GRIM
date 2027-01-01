"""Both the boundary Schur product and restored interior edge loads must agree."""
import unittest
import numpy as np

from . import edge_fem
from .fem_cases import sphere
from .fronts import Fronts
from .tensor_reference import PROFILES, R, material


class TestFronts(unittest.TestCase):
    def setUp(self):
        self.dom = sphere(1, False)
        p = PROFILES['radial']
        self.a = edge_fem.interior(self.dom, material(p.eps,'linear'),
                                   material(p.mu,'linear'), 1.32/R)

    def test_condensation(self):
        m = self.dom.m
        base, factor = edge_fem.reduce(self.a, m, 32)
        rng = np.random.default_rng(85)
        b = rng.standard_normal((self.a.shape[0]-m, 3, 2)).view(complex)[...,0]
        expected = factor.solve(b)
        for leaf, mode in [(6,'small'), (23,'span'), (1000,'small')]:
            with self.subTest(leaf=leaf, order=mode):
                block = Fronts(self.dom, self.a, leaf, mode)
                np.testing.assert_allclose(block.schur, base, atol=1.e-9, rtol=1.e-10)
                np.testing.assert_allclose(block.solve(b), expected, atol=1.e-10, rtol=1.e-10)
                np.testing.assert_allclose(block.solve(b[:,1]), expected[:,1], atol=1.e-10, rtol=1.e-10)
                self.assertGreater(block.summary()['pivot'], 0.)

    def test_asymmetric(self):
        a = self.a.copy()
        j = next(i for i,v in enumerate(a.indices) if v != 0)
        self.assertLess(j, a.indptr[1])
        a.data[j] += 1j
        with self.assertRaisesRegex(ValueError, 'reciprocal'):
            Fronts(self.dom, a)


if __name__ == '__main__':
    unittest.main()
