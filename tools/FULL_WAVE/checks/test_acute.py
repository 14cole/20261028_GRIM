"""Check wedge angles without relying on a particular triangulation or block direction."""
from unittest import TestCase

import numpy as np

from fullwave import regions,solve
from fullwave.topology import index
from orchestration.checks.full_wave import bodies
from .bevel_wave import surface
from .test_regions import divided_box


class Acute(TestCase):
    def test_bicone(self):
        for n in (24,72):
            p = np.array([[0.,.4],[1.,0.],[0.,-.4]])
            t = bodies.turned(p,n)
            other = index(t)
            setup = [('solid','air')]
            out = regions.acute_wedges(other,setup)
            self.assertEqual(out['edges_by_material'],n)
            self.assertAlmostEqual(out['length_by_material_m'],2.*n*np.sin(np.pi/n))
            self.assertAlmostEqual(out['minimum_deg'],np.degrees(2.*np.arctan(.4/np.cos(np.pi/n))))
            self.assertIsNone(regions.acute_wedges(other,[('air','air')]))
            self.assertIsNone(regions.acute_wedges(other,[('pec','air')]))
            with self.assertRaises(InterruptedError):
                regions.acute_wedges(other,setup,lambda:True)

    def test_junction(self):
        t,b,spec = divided_box()
        m,_ = regions.prepare_regions(t,b,spec)
        names = regions.sides(spec)
        self.assertIsNone(regions.acute_wedges(m,names))
        m.points[:,0] += 2.*m.points[:,2]
        d = regions.acute_wedges(m,names)
        self.assertEqual(d['regions'],2)
        self.assertAlmostEqual(d['minimum_deg'],np.degrees(np.arctan(.5)))
        self.assertAlmostEqual(d['length_by_material_m'],.4)
        # Change the declared side of the shared interface.
        m.faces[m.block==2] = m.faces[m.block==2,::-1]
        names[2] = names[2][::-1]
        self.assertEqual(d,regions.acute_wedges(m,names))

    def test_drawn_and_automatic(self):
        for declared in (False,True):
            obj,props = surface('point',72,declared)
            opt = dict(minimum=120,miter_limit=12.,threads=1)
            info, = solve(obj,[1.7],[0.],**props,options=opt,progress=None,plan=True)
            self.assertLess(info['acute_wedges']['minimum_deg'],12.)
            self.assertIn('edge',' '.join(info['alerts']))
        obj,props = surface('point',72,False)
        obj[:,:,2] *= 4.
        info, = solve(obj,[1.7],[0.],**props,options=dict(opt,prism_intervals=1),
                      progress=None,plan=True)
        self.assertIn('acute',' '.join(info['alerts']))
        obj[:,:,2] *= 2.5
        info, = solve(obj,[1.7],[0.],**props,options=opt,progress=None,plan=True)
        self.assertNotIn('acute_wedges',info)
