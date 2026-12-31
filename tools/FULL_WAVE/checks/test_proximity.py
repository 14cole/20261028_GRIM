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

    def test_rims(self):
        from fullwave.proximity import thin_rims,RimSizing
        t = bodies.box([-.12,-.08,-.0005],[.12,.08,.0005])
        m = prepare_pec(t)
        edges,info = thin_rims(m,np.ones(len(t),int),.025)
        self.assertEqual(info['lines'],8)
        self.assertAlmostEqual(info['minimum_m'],.001)
        sizing = RimSizing(None,edges,.025)
        np.testing.assert_allclose(sizing.sizes_at(edges[:,0]),.42*.025)
        self.assertGreater(sizing.sizes_at(np.zeros((1,3)))[0],.025)
        self.assertIsNone(thin_rims(m,np.zeros(len(t),int),.025)[0])
        self.assertIsNone(thin_rims(m,np.ones(len(t),int),.0004)[0])
        with self.assertRaises(InterruptedError):
            thin_rims(m,np.ones(len(t),int),.025,cancel=lambda:True)

    def test_rim_plan(self):
        t = bodies.box([-.12,-.08,-.001],[.12,.08,.001])
        def run(**extra):
            return solve(t,[1.],[0.],progress=None,plan=True,
                         options=dict(minimum=100,threads=1,**extra))[0]
        former = run()
        newer = run(fin_refine=True)
        self.assertGreater(newer['dof'],former['dof'])
        self.assertAlmostEqual(newer['fin_refinement']['minimum_m'],.002)
        self.assertLess(newer['target_m'],former['target_m'])
        self.assertEqual(run(fin_refine=True,spacing=.175)['target_m'],former['target_m'])
        self.assertNotIn('fin_refinement',former)

    def test_automatic_rims_and_verification(self):
        t = bodies.box([-.12,-.08,-.001],[.12,.08,.001])
        def plan(**options):
            return solve(t,[1.],[0.],progress=None,plan=True,options=options)
        first,finer = plan(verify=True)
        self.assertTrue(first['fin_refinement']['automatic'])
        self.assertIn('fin_refinement',finer)
        self.assertEqual(first['target_m'],finer['fin_refinement']['scan_m'])
        self.assertAlmostEqual(.42*finer['target_m'],finer['fin_refinement']['target_m'])
        self.assertLess(finer['target_m'],first['target_m'])
        self.assertEqual(first['dof'],plan(fin_refine=True)[0]['dof'])
        for override in (dict(quality='survey'),dict(fin_refine=False),
                         dict(spacing=.175),dict(grading=.65)):
            self.assertNotIn('fin_refinement',plan(**override)[0])
        with self.assertRaisesRegex(ValueError,'fin_refine'):
            plan(fin_refine=1)

    def test_verification_keeps_inward_test_radius(self):
        # At 1 GHz 56 mm lies between the coarse and fine search ranges.
        t = bodies.box([-.12,-.08,-.028],[.12,.08,.028])
        coarse,fine = solve(t,[1.],[0.],progress=None,plan=True,options={
            'minimum':40,'spacing':.16,'verify':True,'fin_refine':True})
        self.assertLess(fine['target_m']*1.4,.056)
        self.assertGreater(coarse['target_m']*1.4,.056)
        self.assertEqual(coarse['fin_refinement']['lines'],fine['fin_refinement']['lines'])

    def test_coarse_wall_warning(self):
        t = bodies.box([-.12,-.08,-.001],[.12,.08,.001])
        z = {'*':dict(minus='pec',plus='air',impedance=[100.,15.])}
        for spec in (None,z):
            def plan(**kw):
                opts = dict(threads=1,quality='survey',minimum=100,**kw)
                return solve(t,[1.],[0.],progress=None,plan=True,blocks=spec,options=opts)[0]
            q = plan()
            self.assertAlmostEqual(q['thin_wall_check']['minimum_m'],.002)
            self.assertTrue(any('coarse ungraded crease' in a for a in q['alerts']))
            self.assertNotIn('fin_refinement',q)
            for fine in (plan(fin_refine=True),plan(spacing=.15)):
                self.assertNotIn('thin_wall_check',fine)
                self.assertFalse(any('coarse ungraded crease' in a for a in fine['alerts']))

    def test_clearance_and_rims(self):
        t = bodies.box([-.07,-.04,-.002],[.07,.04,0.])
        b = np.vstack([t,t+[0.,0.,.003]])
        plan = solve(b,[1.],[0.],progress=None,plan=True,
                     options=dict(minimum=160,threads=1,fin_refine=True))[0]
        self.assertAlmostEqual(plan['clearance']['minimum_original_m'],.001,places=9)
        self.assertAlmostEqual(plan['fin_refinement']['minimum_m'],.002,places=9)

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
