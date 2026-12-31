import unittest
import numpy as np

from fullwave.hierarchy import Hierarchy, Budget, Settings
from fullwave.direct import Stats
from fullwave import solve
from orchestration.checks.full_wave import bodies


class LowRank(unittest.TestCase):
    def test_stream(self):
        n = 1139
        rng = np.random.default_rng(7305)
        a = (rng.normal(size=(n,21))@rng.normal(size=(21,n))+
             1j*rng.normal(size=(n,11))@rng.normal(size=(11,n)))/n
        a += np.diag(1.+rng.random(n))
        # Include a locally dense near-field diagonal block.
        a[:260,:260] += .02*rng.normal(size=(260,260))
        b = rng.normal(size=(n,7))+1j*rng.normal(size=(n,7))
        order = rng.permutation(n)
        for dtype,tol in ((np.complex64,2.e-5),(np.complex128,1.e-9)):
            cfg = Settings(dtype,tol,350,48,Budget(1.e8),None)
            h = Hierarchy(order,cfg)
            for start in range(0,n,73):
                h.put(start,a[start:start+73])
            stats = Stats()
            x = h.solve(b,stats,None)
            err = np.linalg.norm(a@x[order]-b[order])/np.linalg.norm(b)
            self.assertLess(err,tol*1.5)
            self.assertLess(stats.residual,tol*2)
            self.assertGreater(cfg.budget.compressed,0)
            self.assertEqual(cfg.budget.bytes,0)

    def test_physical(self):
        a = bodies.turned(bodies.CAN,16)
        args = dict(mesh=a,frequencies=[1.],azimuths=[-75.,14.],progress=None)
        opts = dict(minimum=950,leaf_size=128)
        dense = solve(**args,options=opts)
        reduced = solve(**args,options=dict(opts,algorithm='hierarchical',precision='double'))
        np.testing.assert_allclose(reduced.field,dense.field,rtol=2.e-5,atol=1.e-7)

    def test_limit(self):
        b = Budget(400)
        b.add(200)
        with self.assertRaisesRegex(ValueError,"exceeded"):
            b.need(300)
