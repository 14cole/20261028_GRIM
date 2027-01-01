"""Checks on geometric symmetry before sampling any constitutive tensors."""
from unittest import TestCase

import numpy as np

from fullwave import solve,topology
from fullwave.grid_boundary import _group,refine
from orchestration.checks.full_wave.bodies import ball_mesh
from .volume_cuts import job


class GridBoundary(TestCase):
    def setUp(self):
        self.mesh = topology.index(ball_mesh(1.,1))
        self.shape = np.full(3,4)

    def test_correspondence(self):
        def count():
            return len(_group(self.mesh,np.zeros(3),self.shape,None))
        self.assertEqual(count(),24)
        self.mesh.block[0] = 1
        self.assertLess(count(),24)
        self.mesh.block[0] = 0
        self.mesh.faces[0] = self.mesh.faces[0,::-1]
        self.assertLess(count(),24)
        self.mesh.faces[0] = self.mesh.faces[0,::-1]
        self.mesh.points[0,0] += 1.e-7
        self.assertLess(count(),24)
        self.assertEqual(len(_group(self.mesh,np.array([.01,.03,.05]),self.shape,None)),1)

    def test_forbid_large_change(self):
        idx = np.argwhere(np.ones(self.shape))
        points = (idx-1.5)*.5
        normals = np.zeros_like(points)
        normals[:,0] = 1.
        projections = points+np.array([0.,.2,0.])
        v = np.full(len(idx),.5)
        v[0] += .01
        def use():
            return refine(self.mesh,np.zeros(3),self.shape,idx,v,normals,points,projections,.5,None)
        n0,v0 = normals.copy(),v.copy()
        self.assertTrue(use()['unmatched'])
        np.testing.assert_array_equal(normals,n0)
        np.testing.assert_array_equal(v,v0)
        v[0] = .5+2.e-14
        state = use()
        self.assertLess(state['max_fill_change'],5.e-13)
        self.assertEqual(state['point'],0)
        np.testing.assert_array_equal(normals,n0)
        self.assertLess(np.max(abs(v-.5)),1.e-14)
        projections[:] = points
        self.assertEqual(use()['point'],0)
        np.testing.assert_array_equal(normals,n0)

    def test_real_grid(self):
        for name,expected in [('sphere',24),('mapped',1)]:
            with self.subTest(name=name):
                a = job(name)
                a.update(azimuths=np.arange(8)*45.,frequencies=a['frequencies'][:1])
                result = solve(**a)
                d = result.diagnostics[0]
                self.assertEqual(d['interface_projection']['geometry'],24)
                self.assertGreater(d['interface_projection']['point'],0)
                self.assertEqual(d['volume_symmetry']['order'],expected)
                if expected==1:
                    self.assertEqual(d['independent_looks'],8)
                else:
                    a['options'].update(symmetry=False)
                    direct = solve(**a)
                    np.testing.assert_allclose(result.field,direct.field,rtol=1.e-7,atol=1.e-10)
