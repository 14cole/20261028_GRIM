"""Conservation, adjoint consistency and geometry of the nonmatching disk test."""
import unittest

import numpy as np
from fullwave.assembly import Operator
from fullwave.topology import edge_index
from .discontinuous import RADIUS,geometry,assembly,response,far
from .dg_cases import closure


class Nonmatching(unittest.TestCase):
    def test_segments(self):
        for n in [2,5,9]:
            a,M,S = geometry(n,n+1,'central')
            b,P,_ = geometry(n,n+1,'conform')
            def area(m):
                t = m.triangles
                z = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]
                self.assertTrue(np.all(z>0.))
                return z.sum()/2.
            self.assertAlmostEqual(area(a),area(b))
            edges,_,off = edge_index(b.faces)
            seam = (b.points[edges,1]==0).all(1)
            np.testing.assert_array_equal(np.diff(off)[seam],2)
            np.testing.assert_array_equal(np.asarray(P.sum(0)),0.)
            self.assertLess(M.shape[1],P.shape[1])
            self.assertAlmostEqual(S.length.sum(),4.*RADIUS)
            self.assertAlmostEqual(S.overlap.sum(),4.*RADIUS)
            self.assertEqual(S.size,4*n+2)

    def test_conservation(self):
        _,M,S = geometry(6,7,'central')
        u = np.random.default_rng(141).standard_normal(M.shape[1])
        v = u[-S.size:]
        self.assertAlmostEqual((M@u).sum()+(S.lifting@v).sum(),0.,places=12)
        self.assertGreater(v@S.penalty@v,0.)
        # Constant through-flow has opposite outward traces even for
        # incompatible parent edges. The lift and jump must vanish.
        flow = np.where(S.sides,-1.,1.)*S.length
        for a in (S.jump,S.lifting,S.penalty):
            np.testing.assert_allclose(a@flow,0.,atol=1.e-14)

    def test_corrected_scalar(self):
        m,M,S = geometry(2,3,'central')
        k = 19.
        central = assembly(m,M,S,k,0.)
        raw = assembly(m,M,None,k,0.)
        # Independently isolate scalar moments by changing the vector
        # prefactor at fixed propagation constant.
        op = Operator(m,M,k,high=True)
        op.reciprocal()
        op.par[5] = 2.
        scalar = 2*raw-op.submatrix(np.arange(op.size))
        t = np.eye(op.size)
        t[-S.size:,-S.size:] += S.lifting
        np.testing.assert_allclose(central,raw-scalar+t.T@scalar@t,atol=2.e-13)
        np.testing.assert_allclose(central,central.T,atol=2.e-13)
        b = response(m,M,k,[0.,77.],[-43.,60.])
        x,d = closure(m,M,S,central,b,1.)
        f = far(k,b,x)
        np.testing.assert_allclose(f[:,2],f[:,3],atol=1.e-14)
        self.assertLess(d['residual'],1.e-13)
        self.assertLess(d['corrected_charge'],1.e-13)
        self.assertGreater(d['integrated_charge'],.001)


if __name__=='__main__':
    unittest.main()
