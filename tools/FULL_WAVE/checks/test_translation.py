"""Tests of the translation identity diagnostic on closed surfaces."""
import unittest

import numpy as np
from scipy import sparse

from fullwave.assembly import quadrature
from fullwave.topology import normals
from .shape_variation import moments,reaction
from .translation_test import derivative,gram


class Translation(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(72)
        self.t = rng.normal(size=(13,3,3))
        self.k = 16.3
        self.x = rng.normal(size=(14,106))+1j*rng.normal(size=(14,106))
        self.mapping = sparse.csr_matrix(rng.normal(size=(3*len(self.t),14)))

    def test_exact_moments(self):
        ref = moments(self.t,self.k,dict(all=1),quadrature('twelve'))
        np.testing.assert_allclose(gram(self.t,self.k),ref['all'],atol=3e-12,rtol=5e-14)

    def test_shift_and_bilinear_symmetry(self):
        g = derivative(self.t,self.k,self.mapping,self.x)
        np.testing.assert_allclose(g,g.swapaxes(-1,-2),atol=3e-11)
        v = np.array([.36,-.48,.8])
        h = dict(translation=(normals(self.t)@v)[:,None])
        ref = reaction(self.mapping,self.x,moments(self.t,self.k,h,quadrature('three')))
        np.testing.assert_allclose(np.einsum('k,kijl->ijl',v,g)*2j*self.k,ref['translation'],atol=5e-10)

    def test_axial_change_of_frame(self):
        g = derivative(self.t,self.k,self.mapping,self.x)
        # Orthogonal reflections reverse the normal of each oriented triangle.
        z = np.array([[0.,1.,0.],[0.,0.,-1.],[1.,0.,0.]])
        t = self.t@z.T+np.array([.15,1.3,-3.1])
        moved = derivative(t,self.k,self.mapping,self.x)
        np.testing.assert_allclose(moved,-np.einsum('ij,j...->i...',z,g),atol=5e-11)
