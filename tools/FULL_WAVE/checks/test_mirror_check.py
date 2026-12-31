"""Cross-polar nulls in rotated frames, including common bistatic planes."""
from types import SimpleNamespace
import unittest

import numpy as np
from fullwave import solve
from fullwave.files import frame
from fullwave.cyclic import mirror_check
from orchestration.checks.full_wave import bodies


def turn(a):
    return np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])


class MirrorCheck(unittest.TestCase):
    def setUp(self):
        self.g = SimpleNamespace(axis=2,phase=0.,count=12)

    def test_rotations(self):
        # Four meridian looks plus two which lie in no mirror plane.
        r,p = frame([0.,15.,30.,42.,1.e-5,-15.],[1.,21.,7.,-43.,0.,-89.99])
        d = np.broadcast_to(np.diag([1.,.2j]),(len(r),2,2)).copy()
        d[[3,4],0,1] = .5
        d[5,1,0] = 1.e-3j
        q = turn(.31)
        z = q@d@q.T
        a = mirror_check(self.g,r,q@p,None,z)
        self.assertEqual(a['directions'],4)
        self.assertEqual(a['worst_index'],5)
        self.assertEqual(a['above_minus80_db'],1)
        self.assertAlmostEqual(a['maximum_m'],1.e-3,places=13)

    def test_common_plane(self):
        r,p = frame([0.,180.,15.,42.,90.],[20.,50.,-15.,-43.,90.])
        t,w = frame(0.,-17.)
        x,y = turn(.28),turn(-.43)
        z = np.broadcast_to(np.diag([.3+1.j,-.4]),(len(r),2,2)).copy()
        z[4] = turn(-np.pi*.5)@z[4]
        z[3,0,1] = 1.
        z[1,0,1] = .015j
        a = mirror_check(self.g,r,x@p,(t,y@w),x@z@y.T)
        self.assertEqual(a['directions'],3)
        self.assertEqual(a['worst_index'],1)
        self.assertAlmostEqual(a['maximum_m'],.015,places=14)
        # No artificial plane for a transmitter between symmetry axes.
        b = mirror_check(self.g,r,p,frame(2.,0.),z)
        self.assertEqual(b['directions'],0)
        self.assertIsNone(b['worst_index'])

    def test_amplitudes(self):
        t = bodies.turned(bodies.CAN,12)[:,:,[0,2,1]]*[1.,-1.,1.]
        def run(mirror):
            return solve(t,[.53],[0.,15.,26.],[31.],progress=None,
                         options=dict(algorithm='cyclic',threads=1,quality='survey',
                                      minimum=60,mirror_rings=mirror))
        for mode in [False,True]:
            result = run(mode)
            rec, = result.diagnostics
            check = rec['mirror_check']
            self.assertEqual(check['directions'],2)
            self.assertAlmostEqual(check['maximum_m'],abs(result.field[:2,...,2:]).max(),places=12)
            if mode:
                self.assertLess(check['relative_peak'],1.e-11)
            else:
                self.assertGreater(check['relative_peak'],1.e-4)
                self.assertTrue(any('mirror_rings' in a for a in rec['alerts']))
