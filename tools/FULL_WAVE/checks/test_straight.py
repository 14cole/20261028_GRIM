"""CAD line cleanup must not remove any physical feature or material seam."""
from dataclasses import replace
import unittest
import numpy as np

from fullwave import solve
from fullwave.cyclic import Profile,reduce_lines
from orchestration.checks.full_wave import bodies


def meridian():
    pts = np.column_stack([np.ones(9),np.linspace(-1.,1.,9)])
    edges = [(i,i+1,0) for i in range(8)]
    return Profile(np.zeros(3),2,32,0.,pts,edges,0.)


class Straight(unittest.TestCase):
    def test_overresolved(self):
        g = meridian()
        q,info = reduce_lines(g,1.)
        self.assertEqual(q.strips,[(0,8,0)])
        self.assertEqual(info['chains'],1)
        self.assertEqual(info['maximum_deviation_m'],0.)
        self.assertEqual(len(g.strips),8)
        self.assertEqual(reduce_lines(g,.3)[0].strips,g.strips)
        g.strips.reverse()
        q,info = reduce_lines(g,.6)
        self.assertEqual(q.strips,[(0,8,0)])

    def test_locks(self):
        g = meridian()
        # Two media, a junction and a shallow corner all pin the central ring.
        g.strips[4:] = [(u,v,2) for u,v,_ in g.strips[4:]]
        self.assertEqual(reduce_lines(g,.8)[0].strips,[(0,4,0),(4,8,2)])
        g = meridian()
        branch = replace(g,points=np.vstack([g.points,[2.,0.]]),strips=g.strips+[(4,9,0)])
        q,d = reduce_lines(branch,1.)
        self.assertEqual(q.strips,[(0,4,0),(4,8,0),(4,9,0)])
        g.points[4,0] += 1.e-10
        q,d = reduce_lines(g,1.)
        self.assertIn((3,4,0),q.strips)
        self.assertIn((4,5,0),q.strips)
        self.assertEqual(d['maximum_deviation_m'],0.)
        # Two fans at a pole must stay separate.
        g = meridian()
        g.points[:,0] = np.abs(g.points[:,1])
        self.assertEqual(reduce_lines(g,1.)[0].strips,[(0,4,0),(4,8,0)])

    def test_no_fold(self):
        g = meridian()
        g.points[3,1] = .05
        q,_ = reduce_lines(g,1.)
        self.assertIn((3,4,0),q.strips)
        # Collinear local steps may still accumulate a real bow.
        g = meridian()
        g.points[:,0] += 5.e-13*(1.-g.points[:,1]**2)
        self.assertEqual(reduce_lines(g,1.)[0].strips,g.strips)

    def test_plan(self):
        p = [[0.,-.1]]+[[.05,t] for t in np.linspace(-.1,.1,65)]+[[0.,.1]]
        t = bodies.turned(np.array(p),32)
        def plan(smooth):
            return solve(t,[.7],[0.],plan=True,options=dict(
                smooth_rings=smooth,minimum=100,threads=1),progress=None)[0]
        p = plan(False)
        self.assertEqual(p['rings']['input_strips'],66)
        self.assertEqual(p['rings']['mesh_strips'],3)
        self.assertTrue(any('oversampled' in s for s in p['notes']))
        self.assertFalse(plan(True)['rings'].get('chains'))
