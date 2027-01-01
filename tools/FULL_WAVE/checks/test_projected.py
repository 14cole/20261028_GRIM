"""Test the shipped row map, double control rows and magnetic copies."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import numpy as np
from scipy.sparse import csr_matrix

from fullwave import assembly,axial,orbits
from fullwave.direct import Stats
from fullwave.hierarchy import Budget,Hierarchy,Settings
from checks.test_axial import Synthetic
from checks.test_twins import fixture


class Projection(unittest.TestCase):
    def test_separate_storage_matches_full(self):
        for sym in (False,True):
            op = Synthetic(221)
            count,i,a,b = 8,2,4,8
            raw,cuts,parts,_,sources,ends = axial._layout(op,op.blocks,count,sym)
            rows = raw[cuts[i]:cuts[i+1]]
            cols = sources[ends[a]:ends[b]]
            # Compare projections on the very same physical panel. Evaluating
            # the synthetic ZGEMM in slabs can change its rounding, especially
            # when opposite signed terms cancel in the projected element.
            panel = op.submatrix(rows,cols)
            ir = np.full(op.size,len(rows))
            ic = np.full(op.size,len(cols))
            ir[rows] = np.arange(len(rows))
            ic[cols] = np.arange(len(cols))
            def frozen(r,c,**kw):
                return panel[np.ix_(ir[r],ic[c])]
            op.submatrix = frozen
            cfg = Settings(np.dtype('complex64'),1.e-5,128,96,Budget(9000000),None,symmetric=sym)
            samples = np.arange(1,len(rows),3)
            witness = np.zeros(len(raw),bool)
            for lo,hi in zip(cuts,cuts[1:]):
                witness[lo+1:hi:3] = True
            result = []
            for fast in (False,True):
                stats = Stats()
                for k,part in enumerate(parts):
                    part.matrix = Hierarchy(part.order,cfg,cuts=part.cuts,witness=witness[part.rows])
                    if sym:
                        part.matrix.weight = op.blocks[k].multiplicity[part.order].astype(float)
                targets = [axial.Target(p,i,count,cuts,samples,stats,2) for p in parts]
                it = axial.Interactions(op,rows,samples,2,cfg,stats,dict(integrated_entries=0),None)
                if fast:
                    with patch.object(orbits,'slab_rows',return_value=7):
                        orbits.reduce(it,targets,cols,a,b,tile=71)
                else:
                    axial._reduce_separate(it,targets,cols,a,b)
                self.assertEqual(it.info['integrated_entries'],len(rows)*len(cols))
                result.append([(t.data,t.h.sketch.copy()) for t in targets])
            for (x,s),(y,t) in zip(*result,strict=True):
                np.testing.assert_array_equal(x,y)
                np.testing.assert_allclose(s,t,rtol=2.e-13,atol=1.e-13)

    def test_current_partners(self):
        op = fixture()
        n = op.size//2
        rng = np.random.default_rng(342)
        order = rng.permutation(n)
        u,v = order[:n//2],order[-n//8:]
        rows = rng.permutation(np.r_[u,n+u])
        cols = rng.permutation(np.r_[v,n+v[1:]])
        m = len(cols)//2
        signs = rng.choice([-1.,1.],len(cols))
        lift = csr_matrix((signs,(np.arange(len(cols)),np.arange(len(cols))%m)),shape=(len(cols),m))
        g = rng.choice([-2.,4.,1.,-1.],len(rows))
        d = rng.permutation(len(rows))
        dest = np.full((len(rows),m),np.nan,np.complex64)
        cfg = SimpleNamespace(symmetric=True,cancel=None)
        target = SimpleNamespace(data=dest,transforms=[(d,np.arange(len(rows)),g,None,None)],
                                 projections=[lift],cfg=cfg,direct=lambda *args:None)
        it = axial.Interactions(op,rows,np.arange(10),2,cfg,Stats(),dict(integrated_entries=0),rng)
        it.pairs = orbits.pairs(op)
        with patch.object(orbits,'slab_rows',return_value=37):
            orbits.reduce(it,[target],cols,0,1,tile=0)
        self.assertEqual(it.info['entries_saved']+it.info['integrated_entries'],len(rows)*len(cols))
        expected = op.submatrix(rows,cols)@lift
        np.testing.assert_array_equal(dest[d],(g[:,None]*expected).astype(np.complex64))
        op.control_near(1.e-5)
        self.assertIsNone(orbits.pairs(op))

    def test_sparse_selection(self):
        op = fixture()
        n = op.size
        rng = np.random.default_rng(83)
        for mixed in (False,True):
            if mixed:
                op.map.data[::5] = 0.
                op.map.eliminate_zeros()
            rows = rng.integers(n,size=39)
            cols = rng.integers(n,size=89)
            op.selection = None
            old = op.submatrix(rows,cols)
            op.selection = assembly._Lookup(op.map,op.nt)
            for k in (1,4):
                np.testing.assert_array_equal(old,op.submatrix(rows,cols,threads=k))
            # Mutating the original column vector must invalidate the hit.
            cols[:] = cols[::-1]
            new = op.submatrix(rows,cols)
            np.testing.assert_array_equal(old[:,::-1],new)

    def test_reject_invalid_views(self):
        x = np.arange(4)
        p = csr_matrix(np.eye(4))
        dst = np.zeros((4,4),np.complex64)
        plan = SimpleNamespace(data=dst,transforms=[(x,x,np.ones(4),None,None)],
                                projections=[p],cfg=SimpleNamespace(symmetric=True))
        views,_ = orbits.prepare([plan],4,4)
        with self.assertRaises(InterruptedError):
            orbits.evaluate(views,4,4,np.eye(4,dtype=complex),0,1,1,lambda:True)
        with self.assertRaisesRegex(ValueError,'Misaligned'):
            orbits.evaluate(views,4,4,np.eye(4,dtype=complex).T,0,1,1,None)
        p.data[1] = -2.
        with self.assertRaisesRegex(ValueError,'signed'):
            orbits.prepare([plan],4,4)
        p.data[1] = -1.
        x[1] = 3
        with self.assertRaisesRegex(ValueError,'injective'):
            orbits.prepare([plan],4,4)
