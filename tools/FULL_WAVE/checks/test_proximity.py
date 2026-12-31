"""A sampled air gap and the back face of a metal fin have different roles."""
import unittest
import numpy as np

from fullwave import solve
from fullwave.proximity import discover,facing
from fullwave.topology import prepare_pec
from orchestration.checks.full_wave import bodies
from .gaps import model,geometry,GHZ


class Proximity(unittest.TestCase):
    def test_facing(self):
        tri = np.array([[[-1.,-1.,0.],[-1.,1.,0.],[1.,0.,0.]]])
        up = np.array([[0.,0.,1.]])
        p = -up*.002
        hit,j = facing(tri,p,up,.003)
        self.assertEqual(j[0],0)
        np.testing.assert_allclose(hit,0.,atol=1.e-15)
        for t,a,r in [(tri[:,::-1],up,.01),(tri,-up,.01),(tri,up,.001)]:
            self.assertEqual(facing(t,p,a,r)[1][0],-1)
        with self.assertRaises(InterruptedError):
            facing(tri,p,up,.01,lambda:True)
        with self.assertRaises(ValueError):
            facing(tri,p,up[:,:2],.01)

    def test_single_fin(self):
        t = bodies.box([-.12,-.08,-.0005],[.12,.08,.0005])
        m = prepare_pec(t)
        self.assertIsNone(discover(m,np.ones(len(t),int),.025))

    def test_clearance(self):
        balls,specs = model('pec',.00025)
        t = geometry(balls,'ico')
        plan = solve(t,[GHZ,GHZ+.01],[4.],**specs,plan=True,progress=None)
        self.assertTrue(plan[1]['mesh_reused'])
        for d in plan:
            self.assertIn('clearance',d)
            c = d['clearance']
            self.assertAlmostEqual(c['minimum_original_m'],.00025,places=9)
            self.assertAlmostEqual(c['minimum_fitted_m'],.00025,places=7)
            self.assertLess(c['maximum_fractional_change'],.25)
            self.assertLess(d['dof'],4000)

    def test_symmetric_gap(self):
        # The refinement map lives in world coordinates while meshing
        # a reflected sector subtracts the symmetry center.
        t = bodies.ball_mesh(.05,2)
        gap = .00025
        pair = np.concatenate([t+[0.,0.,s*(.05+gap/2)] for s in [-1.,1.]])+[.3,-.7,.2]
        plan = solve(pair,[GHZ],[2.],plan=True,progress=None,options=dict(align=False,minimum=550))
        self.assertGreater(plan[0]['sectors'],1)
        self.assertAlmostEqual(plan[0]['clearance']['minimum_fitted_m'],gap,places=8)
