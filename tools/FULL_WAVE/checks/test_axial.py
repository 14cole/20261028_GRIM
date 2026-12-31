"""Numerical controls for the aligned, sampled HODLR variant."""
import unittest
import numpy as np
from scipy.sparse import csr_matrix

from fullwave import solve
from fullwave.axial import assemble_stream,Interactions
from fullwave.hierarchy import plan,Settings,Budget
from fullwave.symmetry import Symmetry,_decompose
from fullwave.direct import Stats
from orchestration.checks.full_wave import bodies


class Synthetic:
    """D4-invariant complex matrix with known low-rank factors and arbitrary signs."""
    def __init__(self):
        self.k0 = 2*np.pi
        n = self.n = 649
        self.size = n*8
        sym = Symmetry(np.zeros(3),(0,2),(0,2))
        axes = np.array([r@np.array([.4,0.,.7]) for r in sym.transforms()])
        rng = np.random.default_rng(201)
        self.sign = rng.choice([-1.,1.],self.size)
        def action(r):
            index = np.argmin(np.linalg.norm((axes@r.T)[:,None]-axes,axis=2),axis=1)
            perm = (index[:,None]*n+np.arange(n)).ravel()
            return perm,self.sign*self.sign[perm]
        self.blocks = _decompose(sym,action,self.size)
        points = np.repeat(axes,n,axis=0)
        points[:,1] = np.tile(np.linspace(0.,60.,n),8)
        self.t = np.repeat(points[:,None],3,axis=1)
        entries = np.arange(self.size)
        self.map = csr_matrix((np.ones(len(entries)),(3*entries,entries)),shape=(self.size*3,self.size))
        self.both = False
        self.u,self.v = [(rng.normal(size=(n,10))+1j*rng.normal(size=(n,10)))/np.sqrt(n) for _ in range(2)]
        self.all = np.arange(self.size)

    def submatrix(self,rows,cols=None,**kwargs):
        if cols is None:
            cols = self.all
        f = self.u[rows%self.n]@self.v[cols%self.n].T
        f *= .1+.7*(rows[:,None]//self.n==cols//self.n)
        f *= self.sign[rows,None]*self.sign[cols]
        return f+2.*(rows[:,None]==cols)

    def apply(self,b):
        x = (self.sign[:,None]*b).reshape(8,self.n,-1)
        y = self.v.T@x
        w = self.u@(.7*y+.1*y.sum(0))
        return 2*b+self.sign[:,None]*w.reshape(b.shape)


class Axial(unittest.TestCase):
    def test_close_on_disk(self):
        from tempfile import TemporaryDirectory
        from fullwave.disk import Files
        op = Synthetic()
        cfg = plan(op.size,[len(q.rows) for q in op.blocks],6,1,'double',1.e-7,
                   128,1_000_000_000,spill=True,axial_rows=op.n)
        cfg['forecast_disk'] = cfg['disk']*2
        stats = Stats()
        with TemporaryDirectory() as directory:
            files = Files(directory)
            try:
                matrices = assemble_stream(op,op.blocks,1,None,stats,cfg,files)
                report = stats.axial['early_merge']
                self.assertGreater(report['completed'],report['partial'])
                self.assertGreater(report['partial'],0)
                self.assertLess(report['output_bytes'],.75*report['input_bytes'])
                pool = matrices[0].cfg.spool
                self.assertEqual(pool.written-pool.live,report['input_bytes'])
                rng = np.random.default_rng(273)
                for q,h in zip(op.blocks,matrices):
                    b = rng.normal(size=(len(q.rows),6))+1j*rng.normal(size=(len(q.rows),6))
                    x = h.solve(b,stats,None)
                    for lift in q.lifts:
                        np.testing.assert_allclose(op.apply(lift@x),lift@b,atol=2.e-7)
                self.assertEqual(stats.hierarchy.bytes,0)
                self.assertEqual(pool.live,0)
            finally:
                files.close()

    def test_recompression_preserves_fields(self):
        # Extra directions appear only in the completely even sector.
        # Its presence increases the physical rank for every lift.
        class Shared(Synthetic):
            def __init__(self):
                super().__init__()
                rng = np.random.default_rng(293)
                self.c,self.d = [rng.normal(size=(self.n,42))/np.sqrt(self.n) for _ in range(2)]

            def submatrix(self,rows,cols=None,**kwargs):
                if cols is None:
                    cols = self.all
                base = super().submatrix(rows,cols,**kwargs)
                shared = self.c[rows%self.n]@self.d[cols%self.n].T
                return base+.1*shared*self.sign[rows,None]*self.sign[cols]

            def apply(self,b):
                x = (self.sign[:,None]*b).reshape(8,self.n,-1).sum(0)
                y = self.c@(self.d.T@x)
                return super().apply(b)+.1*self.sign[:,None]*np.tile(y,(8,1))

        op = Shared()
        cfg = plan(op.size,[len(q.rows) for q in op.blocks],6,1,'double',1.e-7,
                   384,1_000_000_000,axial_rows=op.n)
        stats = Stats()
        matrices = assemble_stream(op,op.blocks,1,None,stats,cfg)
        self.assertGreater(stats.axial['compacted'],0)
        self.assertLess(stats.axial['compact_output_bytes'],.6*stats.axial['compact_input_bytes'])
        rng = np.random.default_rng(45)
        for q,h in zip(op.blocks,matrices):
            b = rng.normal(size=(len(q.rows),5))+1j*rng.normal(size=(len(q.rows),5))
            x = h.solve(b,stats,None)
            for lift in q.lifts:
                np.testing.assert_allclose(op.apply(lift@x),lift@b,rtol=2.e-7,atol=1.e-7)
        self.assertEqual(stats.hierarchy.bytes,0)

    def test_whole(self):
        op = Synthetic()
        cfg = plan(op.size,[len(q.rows) for q in op.blocks],6,1,'double',1.e-7,
                   384,1_000_000_000,axial_rows=op.n)
        stats = Stats()
        matrices = assemble_stream(op,op.blocks,1,None,stats,cfg)
        self.assertGreaterEqual(stats.axial['accepted'],2)
        self.assertLess(stats.axial['integrated_entries'],stats.axial['full_entries'])
        rng = np.random.default_rng(741)
        for q,h in zip(op.blocks,matrices):
            b = rng.normal(size=(len(q.rows),7))+1j*rng.normal(size=(len(q.rows),7))
            x = h.solve(b,stats,None)
            for lift in q.lifts:
                np.testing.assert_allclose(op.apply(lift@x),lift@b,atol=1.e-7)
        self.assertEqual(stats.hierarchy.bytes,0)
        self.assertLess(stats.residual,1.e-7)

    def test_reject_high_rank(self):
        class Random:
            @staticmethod
            def submatrix(i,j,**kwargs):
                return np.random.default_rng(268).normal(size=(len(i),len(j))).astype(complex)
        cfg = Settings(np.complex128,1.e-6,512,96,Budget(1.e8),None)
        trial = Interactions(Random(),np.arange(176),np.arange(16),1,cfg,Stats(),
                             dict(integrated_entries=0,trials=0),np.random.default_rng(228))
        self.assertIsNone(trial.pilot(np.arange(1800),True))

    def test_fallback(self):
        opts = dict(minimum=120,threads=2,algorithm='axial',precision='double')
        f = solve(bodies.box([0.]*3,[.1]*3),[.5],[0.],options=opts,progress=None)
        self.assertFalse(f.diagnostics[0]['hierarchy']['axial']['enabled'])


if __name__=='__main__':
    unittest.main()
