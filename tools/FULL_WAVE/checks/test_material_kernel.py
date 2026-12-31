"""Dense and sparse two-current blocks with complex propagation constants."""
import unittest

import numpy as np
from scipy.sparse import vstack
from fullwave.assembly import Operator,fluxes
from fullwave.boundary import opaque_maps
from fullwave.topology import prepare_pec
from orchestration.checks.full_wave import bodies


class MaterialKernel(unittest.TestCase):
    def test_paired_loss(self):
        box = bodies.box([-.01,-.008,-.01],[.01,.008,.01])
        # Include near, far, deeply attenuated and effectively zero entries.
        mesh = prepare_pec(np.concatenate([box+[x,0.,0.] for x in [0.,.024,.3,4.,46.]]))
        j,m,_ = opaque_maps(fluxes(mesh)[0],np.ones(len(mesh.faces)))
        both = vstack([j,m],format='csr')
        rng = np.random.default_rng(177)
        rows = rng.permutation(both.shape[1])[:87]
        cols = rng.permutation(both.shape[1])[:109]
        for ep,mu in [(1.,1.),(2.72-.08j,1.15-.02j),(2.8-2.j,1.3-2.2j)]:
            for high in [True,False]:
                with self.subTest(eps=ep,high=high):
                    op = Operator(mesh,both,23.,high=high,both=True,eps=ep,mu=mu)
                    op.par[11]=op.par[13]=0.
                    direct = op.submatrix(rows,cols)
                    op.par[11]=op.par[13]=2.
                    fast = op.submatrix(rows,cols)
                    rel = np.linalg.norm(fast-direct)/np.linalg.norm(direct)
                    self.assertLess(rel,2.e-13)
                    np.testing.assert_allclose(fast,direct,atol=2.e-13,rtol=2.e-11)

    def test_partial_layer(self):
        mesh = prepare_pec(bodies.box([-.09,-.02,-.02],[.09,.02,.02]))
        z = np.where(mesh.triangles.mean(1)[:,0]<0.,.2+.045j,0.)
        j,m,_ = opaque_maps(fluxes(mesh)[0],z)
        op = Operator(mesh,vstack([j,m]),7.,both=True,sheet=z)
        rows = np.arange(op.size)
        op.par[11]=op.par[13]=0.
        direct = op.submatrix(rows)
        op.par[11]=op.par[13]=2.
        np.testing.assert_allclose(op.submatrix(rows,threads=2),direct,atol=1.e-13,rtol=1.e-12)
