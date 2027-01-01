"""Checks on the independent auxiliary-source and meridional trace controls."""
import unittest

import numpy as np

from . import meridian_trace as trace,ring_sources as rings
from .equations import transmission


class MeridianChecks(unittest.TestCase):
    def test_signs_and_units(self):
        r = .052
        eps,mu = 2.35-.102j,1.48-.05j
        k = 30.2
        target = r*transmission(np.array([r*k]),eps,mu,'exact')[0][0]
        theta = np.array([.4,15.,33.,82.,90.,142.,175.])
        probe,_ = rings.fields(theta,rings.ball(r,14),k,eps,mu,last=7,quad=50)
        second,_ = trace.fields(theta,trace.Profile(r,6,1),k,eps,mu,last=7,
                                p=4,quad=30,order=10)
        self.assertLess(abs(probe-target).max(),2.e-7)
        self.assertLess(abs(second-target).max(),2.e-7)

    def test_air_disappears(self):
        r = .052
        f,_ = trace.fields([23.,71.],trace.Profile(r,7,1.),25.,1.,1.,
                           last=6,p=5,quad=18,order=8)
        self.assertLess(abs(f).max(),2.e-12)

    def test_kernel_cancellation(self):
        # The 1/d^3 factors outside these coefficients do not prevent
        # loss of significance between the two Helmholtz kernels.
        k,h = 3.,4.-1j
        d = 1.e-11*np.array([1.,2.,3.])
        a,b,_,_ = trace.changes(k,h,d)
        wanted = .5j*(k*k-h*h)/k
        linear = 2.*(k**3-h**3)/(3.*k)
        np.testing.assert_allclose(a/d**2,wanted+d*linear,rtol=2.e-14)
        np.testing.assert_allclose(b/d**2,wanted,rtol=2.e-14)
