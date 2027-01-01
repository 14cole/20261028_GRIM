"""Do not confuse a fin with air. Keep the aperture and its original corners."""
from pathlib import Path
from dataclasses import replace
import unittest

import numpy as np

from fullwave import solve
from fullwave.cyclic import Profile
from fullwave.slots import grooves,parallel_air
from fullwave.topology import prepare_pec
from .groove import profile,THETA,SIDES,bodies
from .rocket_report import read
from .slot_survey import data,sample


def route(p,seed=12):
    rng = np.random.default_rng(seed)
    strips = [(j,j+1,0) if rng.random()>.5 else (j+1,j,0) for j in range(len(p)-1)]
    rng.shuffle(strips)
    return Profile(np.zeros(3),2,64,0.,np.asarray(p),strips,0.)


class Slots(unittest.TestCase):
    def test_meridian_splits(self):
        p = profile(2.)
        for n in (1,4):
            t = np.linspace(0.,1.,n,endpoint=False)
            q = (p[:-1,None,:]*(1.-t[:,None])+p[1:,None,:]*t[:,None]).reshape(-1,2)
            old = route(np.vstack((q,p[-1])),n)
            out,d = grooves(old,.008,25.,True)
            self.assertEqual(d['count'],1)
            self.assertAlmostEqual(d['minimum_m'],.002)
            self.assertAlmostEqual(d['maximum_depth_m'],.06)
            self.assertGreater(d['extra_rings'],4)
            np.testing.assert_array_equal(out.points[:len(old.points)],old.points)
            def length(g):
                x,y,_ = np.asarray(g.strips).T
                segment = np.linalg.norm(g.points[x]-g.points[y],axis=1)
                self.assertGreater(segment.min(),0.)
                return segment.sum()
            self.assertAlmostEqual(length(old),length(out))
            unchanged,d = grooves(old,.008,25.,False)
            self.assertIs(old,unchanged)
            self.assertFalse(d['enabled'])

    def test_skip_metal_channel_or_short_recess(self):
        fin = np.array([[0.,.043],[.034,.043],[.034,.103],[.036,.103],
                        [.036,.043],[.064,.043],[.064,-.043],[0.,-.043]])
        short = profile(2.)
        short[2:4,1] = .039
        for p in (profile(0.),profile(8.),fin,short):
            old = route(p)
            out,d = grooves(old,.008,25.,True)
            self.assertIs(old,out)
            self.assertIsNone(d)
        with self.assertRaises(InterruptedError):
            grooves(route(profile(2.)),.008,25.,True,lambda:True)
        out,d = grooves(route(profile(.0027)),.008,25.,True)
        self.assertTrue(d['limited'])
        self.assertLess(d['extra_rings'],100)
        for sectors in (49000,51000):
            with self.assertRaisesRegex(ValueError,'face limit'):
                grooves(replace(route(profile(2.)),count=sectors),.008,25.,True)

    def test_parallel_patches(self):
        for tag in ('thin','flat','open','notch','outside'):
            t,_ = data(tag,0.)
            m = prepare_pec(t)
            sign = np.ones(len(m.faces),int)
            expected = sample(m,sign,.008,25.,None)
            d = parallel_air(m,sign,.008,25.)
            self.assertEqual(expected,d)
            if tag in ('open','notch'):
                self.assertTrue(d['warn'])
                self.assertAlmostEqual(d['minimum_m'],.002 if tag=='open' else .0000027)
            else:
                self.assertIsNone(d)
            self.assertIsNone(parallel_air(m,0*sign,.008,25.))
            with self.assertRaises(InterruptedError):
                parallel_air(m,sign,.008,25.,lambda:True)

    def test_qualification(self):
        t = bodies.turned(profile(2.),SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
        def plan(**options):
            return solve(t,[1.2],[0.],options=options,plan=True,progress=None)[0]
        d = plan(gap_refine=False)
        self.assertFalse(d['grooves']['enabled'])
        self.assertIn('without lip refinement',' '.join(d['alerts']))
        self.assertFalse(plan(quality='survey')['grooves']['enabled'])
        fine = plan()
        self.assertGreater(fine['dof'],d['dof'])
        self.assertIn('quarter wavelength',' '.join(fine['alerts']))
        self.assertTrue(fine['opposed_air']['warn'])
        self.assertNotIn('grooves',plan(algorithm='dense'))
        metal = solve(data('open',0.)[0],[1.2],[0.],plan=True,progress=None)[0]
        self.assertIn('Broad facing',' '.join(metal['alerts']))

    def test_resonant_return(self):
        # The independent GHOST comparison supplies just the two co-pols.
        records = read(Path(__file__).resolve().parents[1]/'results/groove_peak.jsonl')
        ref, = [r for r in records if r['method']=='288' and r['mm']==2.]
        y = np.array(ref['fields']).view(complex)
        t = bodies.turned(profile(2.),SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
        r = solve(t,[1.2],[0.],90.-THETA,options={'threads':1},progress=None)
        x = r.field[0,:,0,:2]
        self.assertLess(float(np.max(abs(20.*np.log10(abs(x/y))))),1.5)
        self.assertLess(abs(x-y).max()/abs(y).max(),.015)
