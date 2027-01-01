"""Worker and panel order cannot mix signs or change the represented block."""
import unittest
import numpy as np

from fullwave import axial
from fullwave.boundary import surface_system
from fullwave.direct import support_points,Stats
from fullwave.hierarchy import Budget,Hierarchy,Settings
from fullwave.symmetry import Symmetry
from fullwave.topology import prepare_pec
from .test_axial import Synthetic
from .tiling import edges,column_workers,direct
from orchestration.checks.full_wave import bodies


class Tiling(unittest.TestCase):
    def test_unequal(self):
        cuts = np.array([0,10,32,43,50,65,115,124])
        self.assertEqual(list(edges(1,5,cuts,7,35*7)),[(1,3),(3,5)])
        self.assertEqual(list(edges(5,7,cuts,7,35*7)),[])

    def test_workers(self):
        rng = np.random.default_rng(817)
        m = prepare_pec(bodies.ball_mesh(.1,1))
        m.block = (m.triangles.mean(1)[:,2]>0).astype(int)
        for z in ([0.,.5-.08j],[.32,.4+.01j]):
            op,*_ = surface_system(m,Symmetry(np.zeros(3)),8.,'opaque',np.array(z),0.,False)
            op.reciprocal()
            rows = rng.choice(op.size,39,replace=False)
            cols = rng.choice(op.size,op.size-3,replace=False)
            ref = op.submatrix(rows,cols,threads=2)
            for n in (1,5,41,len(cols)):
                value = column_workers(op,rows,cols[:n],threads=3,cancel=None)
                np.testing.assert_allclose(value,ref[:,:n],rtol=1.e-12,atol=1.e-13)
            with self.assertRaises(InterruptedError):
                column_workers(op,rows,cols,threads=1,cancel=lambda:True)

    def test_tiles(self):
        op = Synthetic(221)
        points = support_points(op)
        for sym in (True,False):
            count = 8
            raw,cuts,parts,_,sources,ends = axial._layout(op,op.blocks,count,sym)
            for i in [2] if sym else [2,5]:
                a,b = (4,8) if i<4 else (0,4)
                cols = sources[ends[a]:ends[b]]
                rows = raw[cuts[i]:cuts[i+1]]
                cfg = Settings(np.complex128,1.e-6,128,96,Budget(9000000),None,symmetric=sym)
                samples = np.arange(len(rows))
                gold = None
                for mode in ('rows','tiles','joint','cluster'):
                    stats = Stats()
                    for k,part in enumerate(parts):
                        part.matrix = Hierarchy(part.order,cfg,cuts=part.cuts)
                        if sym:
                            part.matrix.weight = op.blocks[k].multiplicity[part.order].astype(float)
                    targets = [axial.Target(p,i,count,cuts,samples,stats,1) for p in parts]
                    it = axial.Interactions(op,rows,samples,1,cfg,stats,dict(integrated_entries=0),None)
                    direct(it,targets,cols,a,b,method=mode,ends=ends,positions=points,cap=7000)
                    self.assertEqual(it.info['integrated_entries'],len(rows)*len(cols))
                    result = [v for t in targets for v in (t.data,t.h.sketch)]
                    if gold is None:
                        gold = result
                    for x,y in zip(result,gold,strict=True):
                        np.testing.assert_allclose(x,y,rtol=2.e-12,atol=1.e-13)
