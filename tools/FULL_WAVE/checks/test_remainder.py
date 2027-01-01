"""Static-free dyadic cross terms at tiny and ordinary wave numbers."""
from copy import copy
from unittest import TestCase

import numpy as np
from scipy.sparse import eye

from fullwave.assembly import Operator
from fullwave.topology import index


def panels(separation):
    first = [[0.,0.,0.], [1.,0.,0.], [.15,.8,0.]]
    second = np.array([[.13,.15,0.], [.96,-.12,.002], [.47,1.,.0014]])
    second[:,2] += separation
    return index(np.stack([first,second]))


def evaluated(base, ratio, dynamic):
    trial = copy(base)
    trial.par = base.par.copy()
    trial.par[1:3] *= ratio
    trial.dynamic_curl = dynamic
    return trial.submatrix(np.arange(12),threads=1)


class Remainder(TestCase):
    def test_ordinary_subtraction(self):
        for gap in (1.e-5, .13, 2.5, 8.):
            for high, eps in ((False,1.),(True,1.8-.23j)):
                op = Operator(panels(gap),eye(12),.19,both=True,high=high,eps=eps)
                dynamic = evaluated(op,1.,True)
                whole = evaluated(op,1.,False)
                static = evaluated(op,0.,False)
                # Same vector and scalar potentials in either mode.
                for sl in (slice(0,6),slice(6,12)):
                    np.testing.assert_allclose(dynamic[sl,sl],whole[sl,sl],rtol=2.e-12,atol=2.e-14)
                np.testing.assert_allclose(dynamic[:6,6:],(whole-static)[:6,6:],
                                           rtol=5.e-9,atol=5.e-15)
                np.testing.assert_allclose(dynamic[:6,6:],dynamic[6:,:6],atol=1.e-15)

    def test_quadratic_limit(self):
        for gap in (1.e-5,.5,3.,9.):
            op = Operator(panels(gap),eye(12),.8,both=True,eps=2.35-.23j,mu=1.2-.03j)
            def f(t):
                return evaluated(op,t,True)[:6,6:]/t**2
            ref = 2*f(1.e-6)-f(2.e-6)
            self.assertGreater(np.linalg.norm(ref),0.)
            self.assertLess(np.linalg.norm(ref-f(1.e-12))/np.linalg.norm(ref),2.e-9)

    def test_control(self):
        op = Operator(panels(.01),eye(12),.33,both=True)
        op.control_near(1.e-4)
        x = evaluated(op,1.e-12,True)
        self.assertGreater(op.near_report()['partitioned'],0)
        self.assertGreater(np.linalg.norm(x[:6,6:]),0.)
        self.assertLess(np.linalg.norm(x[:6,6:]),1.e-24)
        bad = Operator(panels(.5),eye(6),.56)
        with self.assertRaisesRegex(ValueError,'both'):
            evaluated(bad,1.,True)
