"""The last discarded projection must fit inside the requested block error."""
import unittest
import numpy as np
from fullwave.lowrank import approximate,trim_projection


class Trim(unittest.TestCase):
    def test_bound(self):
        rng = np.random.default_rng(145)
        b = (rng.normal(size=(40,242))+1j*rng.normal(size=(40,242)))*np.geomspace(1,1.e-12,40)[:,None]
        for tol in [1.e-3,1.e-6,1.e-10]:
            m = np.linalg.norm(b)
            k,limit = trim_projection(b,m,tol*.05,tol)
            self.assertGreater(k,0)
            self.assertLess(k,len(b))
            self.assertLessEqual(limit,tol)
            self.assertLessEqual(np.linalg.norm(b[k:])/m,limit)

    def test_matrix(self):
        rng = np.random.default_rng(1340)
        a = rng.normal(size=(207,44))*np.geomspace(1.,1.e-8,44)
        z = a@(rng.normal(size=(44,443))+1j*rng.normal(size=(44,443)))
        for dtype,tol in [(np.complex64,4.5e-6),(np.complex128,1.e-9)]:
            for adaptive in [False,True]:
                trial = z.astype(dtype)
                u,v,bound = approximate(trial,tol,110,None,64,trim=True,adaptive=adaptive)
                self.assertLessEqual(bound,tol)
                self.assertLess(len(v),64)
                self.assertLess(np.linalg.norm(u.astype(complex)@v-z)/np.linalg.norm(z),tol)
                np.testing.assert_array_equal(trial,z.astype(dtype))
