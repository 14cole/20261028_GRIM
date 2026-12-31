import unittest
import numpy as np
from scipy.sparse import csr_matrix

from fullwave.assembly import reduce_rows


class Projection(unittest.TestCase):
    def test_signed_scatter(self):
        n,w,k = 24, 391, 51
        rng = np.random.default_rng(9893)
        data = rng.normal(size=(n,w)) + 1j*rng.normal(size=(n,w))
        p = csr_matrix((rng.choice([-1., 1.],size=w-18),
                        (np.arange(w-18),rng.integers(k,size=w-18))),shape=(w,k))
        reduced = reduce_rows(data,p,3,None)
        np.testing.assert_allclose(reduced, data@p, atol=1.e-14)
        dest = np.arange(n,0,-1)*rng.choice([-1,1],size=n)
        dest[0] = 0
        out = np.full((n,k),np.nan,complex)
        reduce_rows(data,p,3,None,out,dest)
        self.assertTrue(np.isnan(out[-1]).all())
        np.testing.assert_allclose(out[-2::-1],reduced[1:]*np.sign(dest[1:,None]))
        with self.assertRaisesRegex(ValueError,"row index"):
            reduce_rows(data,p,3,None,out,np.ones(n,int))
        with self.assertRaises(InterruptedError):
            reduce_rows(data,p,3,lambda:True)
