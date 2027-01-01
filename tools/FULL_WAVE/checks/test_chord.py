"""Analytic midpoint checks for the experimental source-geometry diagnostic."""
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from fullwave.topology import edge_index,index,norm
from .chord import distance,reconstruct,shape


class Chord(unittest.TestCase):
    def test_closed(self):
        for name,n in (('sphere',2),('ellipsoid',3),('box',1),('can',36)):
            m = index(shape(name,n))
            c = reconstruct(m,mode='crease')
            p = m.points[c.edge]
            self.assertAlmostEqual(float(c.weight.sum()),
                .5*norm(np.cross(*(m.triangles[:,i]-m.triangles[:,0] for i in (1,2)))).sum())
            s = c.split(m)
            np.testing.assert_array_equal(np.diff(edge_index(s.faces)[-1]),2)
            np.testing.assert_array_equal(s.block.reshape(-1,4),np.repeat(m.block[:,None],4,axis=1))
            np.testing.assert_allclose(np.einsum('ij,ij->i',c.shift,p[:,1]-p[:,0]),0.,atol=1.e-14)
            if name=='box':
                np.testing.assert_allclose(c.shift,0.,atol=1.e-15)
                continue
            before = distance(name,c.middle,None)
            after = distance(name,c.middle+c.shift,None)
            self.assertLess(np.linalg.norm(after),np.linalg.norm(before))
            if name=='sphere':
                exact = .1-np.sqrt(.01-norm(p[:,1]-p[:,0])**2/4.)
                np.testing.assert_allclose(before,exact,atol=1.e-14)
            if name=='can':
                # This cylinder has only two end rings about the y axis.
                np.testing.assert_allclose(before.max(),.1*(1.-np.cos(np.pi/n)),atol=1.e-14)
                np.testing.assert_allclose(abs(m.points[:,1]),.25)
                self.assertEqual(np.sum(~c.smooth),2*n)
            if name=='ellipsoid':
                xyz = np.diag([.1,.2,.085])
                np.testing.assert_allclose(distance(name,xyz,None),0.,atol=1.e-14)
                np.testing.assert_allclose(distance(name,xyz*1.01,None),np.diag(xyz)*.01)

    def test_basis(self):
        rng = np.random.default_rng(194311)
        rot = Rotation.from_rotvec([.7,.4,-.8]).as_matrix()
        m = index(shape('can',24))
        for mode in ('tangent','crease'):
            c = reconstruct(m,mode=mode)
            changed = type(m)(m.points@rot+np.array([1.,-.5,.6]),
                              rng.permutation(m.faces[:,::-1]),m.block)
            d = reconstruct(changed,mode=mode)
            np.testing.assert_allclose(c.shift@rot,d.shift,atol=1.e-14)
            np.testing.assert_array_equal(c.smooth,d.smooth)
            np.testing.assert_allclose(c.weight,d.weight,atol=1.e-14)
        with self.assertRaises(InterruptedError):
            reconstruct(m,cancel=lambda:True)
