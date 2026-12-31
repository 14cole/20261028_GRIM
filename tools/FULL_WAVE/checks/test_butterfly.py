"""Check the full complementary transfer tree, including odd cuts."""
import unittest
import numpy as np
from .butterfly import Butterfly
from .butterfly_strip import kernel


class TestButterfly(unittest.TestCase):
    def test_efie(self):
        z = kernel(95)
        q = Butterfly(z,1.e-5,depth=4)
        err = np.linalg.norm(z-q.apply(np.eye(len(z))))/np.linalg.norm(z)
        self.assertLess(err,1.e-5)
        self.assertAlmostEqual(err,q.error_bound,places=11)

    def test_nested(self):
        rng = np.random.default_rng(250)
        i = np.linspace(0.,1.,127)[:,None]
        j = np.linspace(0.,1.,113)[None]
        a = np.exp(2j*np.pi*13.*i*j)
        b = a+.00001*(rng.normal(size=a.shape)+1j*rng.normal(size=a.shape))
        for z in (a,b,a*0.):
            for depth in (0,1,3,4):
                factor = Butterfly(z,1.e-4,depth)
                out = factor.apply(np.eye(z.shape[1]))
                error = np.linalg.norm(out-z)/max(np.linalg.norm(z),1.e-100)
                self.assertLess(error,1.e-4)
                self.assertAlmostEqual(error,factor.error_bound,places=11)
                self.assertEqual(len(factor.levels),depth+1)
        with self.assertRaises(ValueError):
            Butterfly(a,depth=7)


if __name__=='__main__':
    unittest.main()
