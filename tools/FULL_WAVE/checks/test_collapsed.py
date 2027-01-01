"""Regularity, interface traces and energy of the trial bevel spaces."""
import unittest

import numpy as np

from fullwave.bevel import bevel
from fullwave.topology import index,orient
from .bevel_wave import surface
from . import collapsed as c,prisms


class Cap(unittest.TestCase):
    def test_gradient(self):
        l = np.array([.15,.5,.35])
        v = np.array([3.,-1.,5.])
        for w in (0.,.17,.89,1.):
            x,y = c.basis(l,w,[False]*3,2)
            for a,b in zip((x,y),prisms.reference(l,w)):
                np.testing.assert_allclose(a,b[3:],atol=1.e-15)
            for power in (1,2,3,8):
                for mask in ([True]*3,[True,False,False],[False,True,True]):
                    x,y = c.basis(l,w,mask,power)
                    e = np.r_[c.DIFF@v,v]
                    np.testing.assert_allclose(e@x,w*(v@c.G)+(v@l)*c.T,atol=5.e-15)
                    np.testing.assert_allclose(e@y,0.,atol=5.e-15)
                    if w==1.:
                        np.testing.assert_allclose(x[3:,:2],0.,atol=2.e-15)
                    if w==0. and all(mask):
                        np.testing.assert_allclose(y,0.,atol=2.e-15)

    def test_tangential_matching(self):
        # Two cells share the quad over 0 -> 1. Compare against the
        # same directed tangents on a neighbor with opposite face order.
        for mark in (False,True):
            left,_ = c.basis(np.array([.2,.8,0.]),.41,[True,False,mark],3)
            right,_ = c.basis(np.array([0.,.8,.2]),.41,[mark,False,False],3)
            a = np.array([c.G[1],c.T])
            b = np.array([[1.,-1.,0.],c.T])
            np.testing.assert_allclose(left[[2,3,4]]@a.T,np.vstack([-right[0],right[5],right[4]])@b.T,
                                       atol=2.e-15)
            np.testing.assert_allclose(left[[0,1,5]]@a.T,0.,atol=1.e-15)
            np.testing.assert_allclose(right[[1,2,3]]@b.T,0.,atol=1.e-15)

    def test_fold(self):
        b = np.array([[[0.,0.,0.],[1.,0.,0.],[.5,0.,0.]]])
        extension = np.array([[[0.,-.1,.2],[0.,-.1,.2],[0.,.1,.2]]])
        self.assertGreater(c.jacobian(b,extension),0.)
        extension[0,2,1] = -.2
        with self.assertRaisesRegex(ValueError,'folds'):
            c.jacobian(b,extension)
        with self.assertRaisesRegex(ValueError,'isolated point'):
            c.collapsed(b*0.)

    def test_prism_energy(self):
        t,_ = surface('flat',12,False)
        m = index(t)
        orient(m)
        cap = bevel(m,[0.,.002],3.,5.)
        faces = cap.support+.002*cap.motion
        a = index(faces)
        core = np.empty_like(a.points)
        core[a.faces] = cap.support
        dom = prisms.shell([core,a.points],a.faces)
        mask = c.Bottom(dom,2)
        self.assertTrue(mask.ridge.any())
        load,stats = prisms.assemble(dom,30.,[(2.72-.08j,1.15-.02j)],base=mask,batch=14)
        self.assertEqual(stats['cells'],len(faces))
        self.assertGreater(stats['min_det'],0.)
        self.assertLess(abs(load-load.T).max(),1.e-10)
        # Negative imaginary epsilon and mu give positive imaginary part
        # of the interior curl-curl form under exp(+jwt).
        self.assertGreater(np.linalg.eigvalsh(load.imag.toarray()).min(),0.)
