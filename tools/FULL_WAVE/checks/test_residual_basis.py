"""Stress right singular spaces with unequal illumination norms."""
import unittest

import numpy as np

from .residual_basis import direction


class DefectSpace(unittest.TestCase):
    def test_scaled(self):
        rng = np.random.default_rng(625)
        a = rng.standard_normal((5000,7))+1j*rng.standard_normal((5000,7))
        b = rng.standard_normal((7,53))+1j*rng.standard_normal((7,53))
        scale = np.geomspace(.004,3.,53)
        data = (a@b+3.e-9*(rng.standard_normal((5000,53))+1j*rng.standard_normal((5000,53))))*scale
        log = []
        x,c = direction(data,scale,1.e-4,'eigen',log)
        self.assertEqual(x.shape[1],7)
        self.assertEqual(log[0]['kept'],7)
        self.assertLess(np.max(np.linalg.norm((data-x@c)/scale,axis=0)),.35e-4)
        with self.assertRaises(InterruptedError):
            direction(data,scale,1.e-4,'eigen',log,cancel=lambda:True)

    def test_drop(self):
        a = np.diag([2.,1.e-4,1.e-7]).astype(complex)
        scale = np.array([1.,1.,.01])
        for method in ('eigen','subset'):
            sub,matrix = direction(a,scale,1.e-4,method,[])
            self.assertEqual(sub.shape,(3,2))
            np.testing.assert_allclose(sub@matrix,np.diag([2.,1.e-4,0.]),atol=1.e-14)
