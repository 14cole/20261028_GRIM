"""Controlled RAM caps, disk reclamation, sign and transpose of spilled factors."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from fullwave.hierarchy import Budget,Settings,plan,plan_factor_disk
from fullwave.direct import Stats
from fullwave.disk import Files,Spool
from .factor_budget import build,generate


class FactorLimits(unittest.TestCase):
    def test_forecast(self):
        general = dict(n=474408,sizes=[59301,59301,118602,59301,59301],looks=181,threads=4,
                       precision='auto',tolerance=1.e-5,leaf=2048,limit=13743895347,
                       axial_rows=60720,symmetric=True)
        ref = plan(**general,spill=False)
        self.assertFalse(plan_factor_disk(ref,1_000_000,0))
        cfg = plan(**general,spill=True)
        self.assertFalse(plan_factor_disk(cfg.copy(),1_000_000,0))
        planned = cfg['estimate']
        self.assertTrue(plan_factor_disk(cfg,general['limit'],0))
        self.assertEqual(cfg['in_memory_forecast'],planned)
        self.assertLess(cfg['minimum_with_disk'],cfg['estimate'])
        self.assertEqual(cfg['estimate'],general['limit'])

    def test_swap(self):
        for symmetric in (True,False):
            with self.subTest(symmetric=symmetric),TemporaryDirectory() as folder:
                u,v,d,b,x = generate(2048,18,12,symmetric)
                files = Files(folder)
                try:
                    budget = Budget(100_000_000)
                    pool = Spool(files,100_000_000)
                    cfg = Settings(np.complex128,1.e-8,256,32,budget,None,pool,symmetric)
                    tree = build(u,v,d,cfg)
                    stats = Stats()
                    budget.enter('factorization',8_000_000)
                    fact = tree.factor(stats,None)
                    budget.enter('substitution',5_000_000)
                    first = tree.solve(b,stats,None,fact)
                    second = tree.solve(b[:,::2],stats,None,fact)
                    np.testing.assert_allclose(first,x,atol=1.e-9)
                    np.testing.assert_allclose(second,x[:,::2],atol=1.e-9)
                    budget.finish_factor(fact)
                    self.assertLessEqual(budget.high_water['factorization'],8_000_000)
                    self.assertGreater(budget.factor_disk['deferred_bytes'],0)
                    self.assertLessEqual(budget.high_water['substitution'],5_000_000)
                    self.assertGreater(budget.factor_disk['arrays'],1)
                    self.assertGreater(pool.reused,0)
                    self.assertEqual(budget.bytes,0)
                    self.assertEqual(pool.live,0)
                finally:
                    files.close()
                self.assertEqual(list(Path(folder).iterdir()),[])


if __name__=='__main__':
    unittest.main()
