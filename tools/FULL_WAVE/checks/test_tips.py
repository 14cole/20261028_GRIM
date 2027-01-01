"""Tip protection at sector boundaries and with a separate gap constraint."""
from unittest import TestCase

import numpy as np

from fullwave import solve
from fullwave.proximity import TipSizing
from fullwave.remesh import cone_tips,fit_surface
from fullwave.symmetry import detect,sector,symmetric_mesh
from fullwave.topology import index,norm
from orchestration.checks.full_wave.bodies import turned,box


def target():
    return turned([(0.,.22),(.051,0.),(.051,-.13),(0.,-.13)],48) + [.11,.23,-.25]


class TipProtection(TestCase):
    def test_before_cut(self):
        mesh = index(target())
        tips = cone_tips(mesh)
        self.assertEqual(len(tips),1)
        sym = detect(mesh)
        self.assertGreater(sym.order,1)
        self.assertEqual(len(cone_tips(sector(mesh,sym))),0)
        h = .04
        sizing = TipSizing(None,tips,h)
        part = symmetric_mesh(mesh,sym,h,clearance=sizing)
        new = fit_surface(part,mesh,sym,h,None,sizing)
        self.assertLess(norm(new.points-tips[0]).min(),1.e-11)
        # Compare neighborhoods instead of relying on a particular edge order.
        t = new.triangles
        close = norm(t.mean(axis=1)-tips[0]) < 2*h
        self.assertGreater(close.sum(),24)
        self.assertLess(np.median(norm(np.roll(t[close],1,axis=1)-t[close]).max(axis=1)),.5*h)

    def test_multiple_size_limits(self):
        class Cap:
            pins = np.array([[.1,.8,0.]])
            def sizes_at(self,p):
                return np.full(len(p),.21)
            def motion(self,p):
                return np.full(len(p),.065)
        tip = TipSizing(Cap(),np.zeros((1,3)),1.)
        p = np.array([[0.,0.,0.],[0.,.5,0.],[1.,1.,1.]])
        np.testing.assert_allclose(tip.sizes_at(p),[.16,.1875,.21])
        np.testing.assert_allclose(tip.motion(p),[0.,.05,.065])
        self.assertEqual(len(tip.pins),2)

    def test_public(self):
        args = dict(quality='survey',minimum=100,tip_refine=True,band_mesh=True,threads=1)
        data = solve(target(),[.61,.63],[13.],plan=True,options=args,progress=None)
        self.assertTrue(data[1]['mesh_reused'])
        for row in data:
            tips = row['tip_refinement']
            self.assertEqual(tips['count'],1)
            self.assertAlmostEqual(tips['target_m'],.16*row['target_m'])
            self.assertNotEqual(row['algorithm'],'cyclic')
        cube = box([0.,0.,0.],[.08,.07,.12])
        box_plan = solve(cube,[.6],[0.],plan=True,options=args,progress=None)[0]
        self.assertEqual(box_plan['tip_refinement']['count'],0)
        for kw in [dict(algorithm='cyclic'),dict(tip_refine=1),dict(mirror_rings=True),dict(smooth_rings=True)]:
            with self.assertRaisesRegex(ValueError,'tip_refine'):
                solve(target(),[.6],[0.],options={**args,**kw},plan=True,progress=None)
