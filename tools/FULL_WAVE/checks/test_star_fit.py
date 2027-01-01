"""The first variation must use signed, connected geometry."""
from unittest import TestCase

import numpy as np

from .star_fit import project_patch
from .star_cases import TWIST
from .star_motion import geometry


class Graph(TestCase):
    def test_paraboloid(self):
        # The central triangle is exactly horizontal. Its three
        # vertices sample a level curve of the quadratic.
        u,v = np.meshgrid(np.arange(-2,3),np.arange(-2,3))
        x,y = .008*(u-.5),.011*(v-.5)
        z = .2-3.*x*x-2.*y*y
        points = np.stack([x,y,z],axis=2).reshape(-1,3)
        i = np.arange(25).reshape(5,5)[:-1,:-1].ravel()
        faces = np.concatenate([i[:,None]+[0,1,6],i[:,None]+[0,6,5]])
        t = points[faces]
        p,n = np.array([[0.,0.,.1999]]),np.array([[0.,0.,1.]])
        for cad in (t,t[:,::-1]):
            with self.subTest(mirrored=cad is not t):
                a,h,s,m = project_patch(cad,p,n)
                self.assertLess(a[0],0.)
                self.assertAlmostEqual(h[0],.0001,places=14)
                np.testing.assert_allclose(s[0],np.diag([2.,-2.,0.]),atol=1.e-11)
                self.assertAlmostEqual(m['min_cos'],1.)

    def test_smooth_orientation(self):
        (t,*_),_,_ = geometry(TWIST,0.,3)
        n = np.random.default_rng(7).normal(size=(84,3))
        n /= np.linalg.norm(n,axis=1,keepdims=True)
        x = TWIST.point(n)-.00001*n
        for sign in [1,-1]:
            a,d,s,m = project_patch(t[::sign,::sign],x,n)
            self.assertLess(abs(d-.00001).max(),.15*abs(a-.00001).max())
            self.assertGreater(m['min_cos'],.90)
            np.testing.assert_allclose(np.trace(s,axis1=1,axis2=2),0.,atol=1.e-11)
            if sign==1:
                delta,stress = d,s
            else:
                np.testing.assert_allclose(d,delta,rtol=0.,atol=1.e-13)
                np.testing.assert_allclose(s,stress,rtol=0.,atol=1.e-10)
