"""Gate the independent singular/static split and both currents."""
import contextlib
import io
import unittest
import numpy as np

from .dual_reference import gradient
from .reference import rules
from .random_runs import sample


class Dual(unittest.TestCase):
    def test_gradient(self):
        t = np.array([[[.01,0.,0.],[.1,.02,0.],[.04,.05,.081]]])
        x = np.array([[[.15,.17,-.08],[.3,-.10,.18],[-.13,-.14,.16]]])
        q,w = rules(22)
        d = x[:,:,None]-(q@t)[:,None]
        r = np.linalg.norm(d,axis=3)
        k = 9.-.2j
        exact = np.einsum('ijkl,ijk,k->ijl',d,(-1-1j*k*r)*np.exp(-1j*k*r)/r**3,w)
        for tri in (t,t[:,::-1]):
            np.testing.assert_allclose(gradient(x,tri,k,14),exact,rtol=1.e-11)

    def test_hull(self):
        # Independent excitation, integration, basis order and linear solve.
        with contextlib.redirect_stdout(io.StringIO()):
            for name in ('cfie','opaque','solid'):
                row = sample(913,name,count=8,order=6)
                self.assertLess(row['relative_complex_peak'],.0002)
                self.assertLess(row['worst_dB'],.02)
