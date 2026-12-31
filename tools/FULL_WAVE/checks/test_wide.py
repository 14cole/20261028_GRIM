"""All available vector widths and the scalar path on the same sparse supports."""
import unittest
import numpy as np
from scipy.sparse import vstack

from fullwave.assembly import Operator,fluxes
from fullwave.boundary import opaque_maps
from fullwave.native import library
from fullwave.topology import prepare_pec
from orchestration.checks.full_wave import bodies


class Batches(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(841)
        one = bodies.box([-.007,-.009,-.015],[.007,.009,.015])
        # Include closed- and far-field interactions, sloped edges, cut
        # batches, mixed near/far groups and nonunit local parameters.
        self.mesh = prepare_pec(np.concatenate(
            [one+[x,.04*rng.normal(),.03*rng.normal()] for x in [0.,.023,.23,.6,.9,4.,10.]]))
        self.map = fluxes(self.mesh)[0]
        self.rng = rng

    def compare(self,op):
        self.assertIn(library().fw_lanes(),(2,4,8))
        rows = self.rng.permutation(op.size)[:113]
        cols = self.rng.permutation(op.size)[:157]
        op.par[11]=0.
        op.par[12]=29
        truth = op.submatrix(rows,cols)
        for k in (2.,3.,4.):
            op.par[11]=k
            fast = op.submatrix(rows,cols,threads=2)
            self.assertLess(np.linalg.norm(fast-truth),np.linalg.norm(truth)*5.e-13)
            np.testing.assert_allclose(fast,truth,rtol=1.e-10,atol=2.e-13)

    def test_air(self):
        for share in [0.,.03,.5]:
            self.compare(Operator(self.mesh,self.map,26.,share=share))

    def test_dual(self):
        z = np.where(np.arange(len(self.mesh.faces))%9==0,0.,.21-.1j)
        j,m,_ = opaque_maps(self.map,z)
        for eps,mu in ((1.,1.),(2.5,1.8),(2.4-.1j,1.07),(1.4-.9j,1.15-.6j),
                       (1.-3.j,1.-3.j),(1.9-.03j,1.3-.05j)):
            self.compare(Operator(self.mesh,vstack([j,m]),26.,eps=eps,mu=mu,both=True,sheet=z))

    def test_lossy_single(self):
        for share in (0.,.04):
            self.compare(Operator(self.mesh,self.map,26.,share=share,eps=2.6-.6j,mu=1.-.27j))

    def test_six(self):
        j,m,_ = opaque_maps(self.map,np.ones(len(self.mesh.faces)))
        for eps,mu in ((1.,1.),(3.1,1.45),(2.72-.08j,1.15-.02j),(1.5-2.j,1.3-.4j)):
            params = dict(eps=eps,mu=mu,high=True)
            self.compare(Operator(self.mesh,vstack([j,m]),26.,both=True,**params))
            self.compare(Operator(self.mesh,self.map,26.,share=.03,**params))
        self.compare(Operator(self.mesh,self.map,26.,high=True))


if __name__=='__main__':
    unittest.main()
