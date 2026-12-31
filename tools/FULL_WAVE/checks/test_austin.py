"""Geometry tests need no third-party download."""
import unittest
import numpy as np

from .austin import almond_surface, plate, compare
from fullwave.topology import prepare_pec, signed_volume
from fullwave.symmetry import detect


class Targets(unittest.TestCase):
    def test_almond(self):
        t,n,j = almond_surface(32)
        for body in (np.r_[t,n],np.r_[t,j],np.r_[n,j[:,::-1]]):
            self.assertGreater(signed_volume(body),0.)
            self.assertEqual(detect(prepare_pec(body)).axes,(1,2))
        size = np.ptp(np.concatenate([t,n]).reshape(-1,3),axis=0)
        np.testing.assert_allclose(size,.0254*9.936*np.array([1,29/75,29/225]))

    def test_plate(self):
        t,_ = plate('IIA',0)
        np.testing.assert_allclose(np.ptp(t.reshape(-1,3),axis=0),.0254*np.array([0,10.5,6]))

    def test_scores(self):
        truth = np.array([[0., -4.],[-10.,-42.]])
        value = np.exp(.4j)*10**((truth+[[.1,1.2],[3.1,-4.1]])/20)/np.sqrt(4*np.pi)
        sc = compare(value,[0.,.5],truth)
        self.assertEqual(sc['over_3dB'],1)
        self.assertEqual(sc['weak_over_3dB'],1)
        self.assertAlmostEqual(sc['signed_dB'],3.1)
        self.assertEqual(sc['over_3dB_samples'][1],[.5,'HH',-4.1,True])
