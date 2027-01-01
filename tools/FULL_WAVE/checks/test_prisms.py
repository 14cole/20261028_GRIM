"""Maxwell identities for covariant prism shapes and PEC trace elimination."""
from unittest import TestCase

import numpy as np

from fullwave.topology import edge_index
from . import prisms
from .prism_cases import build


class Wedges(TestCase):
    def test_linear_field(self):
        # An affine potential is trilinear under a nonaffine prism map.
        # Its gradient must remain the same constant Cartesian vector.
        bottom = np.array([[1.,3.,1.],[3.,3.,1.],[1.,5.,1.]])
        top = bottom+[[.1,-.2,1.],[-.25,.01,1.25],[-.16,.22,.8]]
        e = np.array([1.,-1.7,.6])
        def tangent(t):
            return (t[prisms.K]-t[prisms.J])@e
        dof = np.r_[tangent(bottom),tangent(top),(top-bottom)@e]
        for k in (0.,1.2):
            eps = 2.5-.17j
            a,v,_ = prisms.element(bottom[None],top[None],k,eps,1.,5)
            if k==0.:
                np.testing.assert_allclose(a[0]@dof,0.,atol=1.e-13)
            np.testing.assert_allclose(dof@a[0]@dof,-k*k*eps*v*(e@e),atol=2.e-12)

    def test_bad_height(self):
        b = np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]])
        # Both end triangles face up, but both covariant vectors
        # vanish halfway up the prism, between the two quadrature levels.
        with self.assertRaisesRegex(ValueError,'degenerates'):
            prisms.element(b,-b+[0.,0.,1.],1.,1.,1.,2)

    def test_gradient(self):
        dom,media,*_ = build('double',1,2,True)
        a,record = prisms.assemble(dom,0.,media,batch=17)
        np.testing.assert_allclose(record['integrated_m3'],4.*np.pi/3.*(.107**3-.1**3))
        np.testing.assert_allclose(a.toarray(),a.T.toarray(),rtol=1.e-13,atol=2.e-11)
        rng = np.random.default_rng(157)
        potential = rng.standard_normal(dom.x.shape[:2])
        potential[0] = 0.
        f = dom.boundary.faces
        _,order,ends = edge_index(f)
        row,j = np.divmod(order[ends[:-1]],3)
        start,end = f[row,(j+1)%3],f[row,(j+2)%3]
        tangent = (potential[:,end]-potential[:,start])[:0:-1]
        delta = np.concatenate([tangent.ravel(),np.diff(potential,axis=0).ravel()])
        self.assertLess(np.linalg.norm(a@delta),2.e-10*np.linalg.norm(delta))

    def test_two_sided_energy(self):
        dom,media,*_ = build('thin',1,1,False)
        a,_ = prisms.assemble(dom,31.,media)
        loss = (a.toarray().imag)
        self.assertGreater(np.linalg.eigvalsh(loss).min(),0.)
