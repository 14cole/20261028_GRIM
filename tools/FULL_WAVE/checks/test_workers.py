"""Check exclusivity of physical face work and of native scatter destinations."""
from unittest import TestCase

import numpy as np
from scipy.sparse import block_diag,random as sparse_random

from fullwave.assembly import fluxes,Operator
from fullwave.topology import index
from orchestration.checks.full_wave.bodies import ball_mesh
from .workers import Kernel,partition


class Workers(TestCase):
    def test_partition(self):
        rng = np.random.default_rng(882)
        for nt in (3,139):
            for q in (3,6):
                for density in (0.,.005,.08):
                    a = sparse_random(q*nt,103,format='csc',density=density,random_state=71)
                    a = a[:,rng.integers(103,size=53)]
                    xyz = rng.normal(size=(nt,3))
                    for kind in ('natural','spatial','band'):
                        r,groups,fold = partition(a,nt,7,kind,xyz)
                        if not groups:
                            self.assertEqual(a.nnz,0)
                            continue
                        used = set()
                        for group in groups:
                            start = (group[:,None]*3+np.arange(3)).ravel()
                            if q==6:
                                start = np.r_[start,start+3*nt]
                            dest = set(r.a[start].indices)
                            self.assertFalse(used&dest)
                            used.update(dest)
                        x = r.a.tocoo()
                        dest = np.r_[np.arange(a.shape[1]),fold]
                        x.col[:] = dest[x.col]
                        np.testing.assert_array_equal(x.tocsr()[:,:a.shape[1]].toarray(),a.toarray())
                        self.assertEqual(len(used),len(np.unique(a.tocoo().col))+len(fold))

    def test_matrix(self):
        m = index(ball_mesh(.03,1))
        a,_ = fluxes(m)
        rng = np.random.default_rng(671)
        for dual,sheet in ((True,False),(False,False),(True,True)):
            b = block_diag([a,a],format='csr') if dual else a
            law = np.full(len(m.faces),.31+.1j) if sheet else None
            op = Operator(m,b,21.,both=dual,sheet=law,share=0. if dual else .03)
            if dual:
                op.reciprocal()
            dev = Kernel(op,4)
            for length in (1,17,51):
                rows = rng.integers(op.size,size=length)
                cols = rng.integers(op.size,size=73)
                expect = op.submatrix(rows,cols)
                for mode in ('natural','spatial','band','row','source'):
                    result,info = dev.matrix(rows,cols,mode)
                    np.testing.assert_allclose(result,expect,atol=2.e-14,rtol=1.e-12)
                    if mode not in ('source','row'):
                        self.assertEqual(info['unique'],info['pairs'])
            with self.assertRaises(InterruptedError):
                dev.matrix(rows,cols,'natural',cancel=lambda:True)
