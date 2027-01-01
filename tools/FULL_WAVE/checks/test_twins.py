"""Direct entry checks for signed electric and magnetic symmetry lifts."""
from unittest import TestCase
from types import SimpleNamespace

import numpy as np
from scipy.sparse import csr_matrix

from fullwave.boundary import surface_system
from fullwave.symmetry import Symmetry
from fullwave.topology import index

from .bem_shapes import K, ETA, WALL, shape
from . import orbit, twins


def fixture():
    mesh = index(shape('wall',2))
    op,_,_,_ = surface_system(mesh,Symmetry(np.zeros(3)),K,'skin',np.asarray([WALL/ETA]),0.,False)
    op.sheet[::3] *= 1.17
    op.reciprocal()
    return op


def apply(views,raw):
    """Independent interpreter for the signed gather passed to the native kernel."""
    for dest,start,packed,probe,gain,data,_ in views.arrays:
        assert probe is None
        col = packed & np.iinfo(np.int32).max
        sign = np.where(packed<0,-1.,1.)
        for i,d in enumerate(dest):
            if d>=0:
                row = raw[i,col]*sign
                data[d] = np.add.reduceat(row,start[:-1])*gain[i]


class TwinTest(TestCase):
    def test_rectangular_and_missing_source_partners(self):
        op = fixture()
        rng = np.random.default_rng(1467)
        twin = twins.Pairs(op)
        n = twin.n
        r = rng.choice(n,50,replace=False)
        rows = rng.permutation(np.r_[r[:45],r[5:]+n])
        cols = rng.choice(2*n,85,replace=False)
        keep,other,src,switch,_ = twin.select(rows,cols)
        self.assertGreater(len(src),len(cols))
        self.assertLess(len(keep),len(rows))
        self.assertEqual(len(keep)+sum(other>=0),len(rows))
        # Exactly two terms per orbit plus an unpaired source.
        m = 43
        lift = csr_matrix((rng.choice([-1.,1.],len(cols)),(np.arange(len(cols)),rng.permutation(len(cols))%m)),
                          shape=(len(cols),m))
        d = rng.permutation(len(rows))
        g = rng.choice([-4.,-1.,2.,4.],len(rows))
        dst = np.full((len(rows),m),np.nan,np.complex64)
        t = SimpleNamespace(data=dst,transforms=[(d,np.arange(len(rows)),g,None,None)],projections=[lift],
                            cfg=SimpleNamespace(symmetric=True))
        views,_ = orbit.prepare([t],len(rows),len(cols))
        work = twins.project(views,keep,other,switch)
        apply(work,op.submatrix(rows[keep],src))
        ref = (op.submatrix(rows,cols)@lift)*g[:,None]
        self.assertTrue(np.isfinite(dst).all())
        np.testing.assert_allclose(dst[d],ref,rtol=1.e-6,atol=1.e-7)

    def test_local_terms(self):
        op = fixture()
        p = twins.Pairs(op)
        # A J source coupling to either of its two triangles prohibits
        # restoration of an M test on every edge of those faces.
        i = p.edge[0,0]
        touch = np.unique(p.edge[(p.edge==i).any(axis=1)])
        others = np.setdiff1d(np.arange(p.n),touch)[:3]
        rows = np.r_[touch,others,touch+p.n,others+p.n]
        keep,other,src,switch,_ = p.select(rows,np.array([i]))
        self.assertEqual(len(keep),2*len(touch)+len(others))
        np.testing.assert_array_equal(src,[i,i+p.n])
        np.testing.assert_array_equal(switch,[1])
        np.testing.assert_array_equal(rows[other[other>=0]],others+p.n)
        with self.assertRaises(ValueError):
            p.select(rows,np.array([i,i]))

    def test_ineligible(self):
        op = fixture()
        op.par[3] *= 2.
        with self.assertRaisesRegex(ValueError,'equal'):
            twins.Pairs(op)
        op.par[3] = 1.
        op.map.data[-1] *= -1
        with self.assertRaisesRegex(ValueError,'unmatched'):
            twins.Pairs(op)
        with self.assertRaises(ValueError):
            twins.Pairs(SimpleNamespace())
