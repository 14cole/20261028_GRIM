"""Small independent controls for the local score, its blind spot and enrichment."""
from types import SimpleNamespace
import unittest
import numpy as np
import localfix as original
from enhanced import localfix as energy

class Tests(unittest.TestCase):
    def setUp(self):
        gen=np.random.default_rng(83)
        self.a=2
        self.b=8
        self.columns=np.array([0,2,4,6,8])
        self.u=gen.normal(size=(6,2))+1j*gen.normal(size=(6,2))
        self.v=gen.normal(size=(2,5))+1j*gen.normal(size=(2,5))
        y=np.zeros((10,10),complex)
        y[2:8,self.columns]=self.u@self.v
        r=np.array([1,3,6,9])
        self.t=SimpleNamespace(sample_rows=r,sample_values=y[r],sample_norm=abs(y[r]).sum(axis=1)+2.,
              compression_rows=np.geomspace(.2,5,10),compression_columns=np.geomspace(.1,7,10),compression_norm=53.)
    def score(self,mod,u,scaled):
        t=self.t
        pair=(u,self.v)
        if scaled:
            pair=((self.v*t.compression_columns[self.columns]).T,(u*t.compression_rows[2:8,None]).T)
        return mod.measure(t,2,8,self.columns,pair,scaled)
    def test_both_orientations(self):
        for mod in [original,energy]:
            for scaled in [True,False]:
                with self.subTest(mod=mod,scaled=scaled):
                    self.assertLess(self.score(mod,self.u,scaled)[0],1e-14)
                    a=self.u.copy()
                    a[1,0]+=.1j
                    obs=self.score(mod,a,scaled)
                    val=abs(.1*self.v[0])
                    self.assertAlmostEqual(obs[0],sum(val)/self.t.sample_norm[1])
                    self.assertAlmostEqual(obs[1],sum(val*self.t.compression_columns[self.columns])*self.t.compression_rows[3]/53.)
    def test_cannot_prove_other_rows(self):
        a=self.u.copy()
        a[2]*=100
        for mod in [original,energy]:self.assertLess(self.score(mod,a,False)[0],1e-14)
    def test_no_rows(self):
        for mod in [original,energy]:self.assertIsNone(mod.measure(self.t,4,5,self.columns,None,False))
    def test_nonfinite(self):
        a=self.u.copy()
        a[1]=np.nan
        for mod in [original,energy]:
            with self.assertRaises(FloatingPointError):self.score(mod,a,False)
    def test_enrichment(self):
        for mod in [original,energy]:
            v=np.arange(1.,33.)
            z=mod.enrich([3,4],v)
            np.testing.assert_array_equal(z,[2,3,4,7,11,15,19,23,27,31])
            self.assertEqual(v[3],4)
            np.testing.assert_array_equal(mod.enrich([3,4],v*0),[3,4])
if __name__=='__main__':unittest.main()
