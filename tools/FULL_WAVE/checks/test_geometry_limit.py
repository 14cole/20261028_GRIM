"""Optional geometry target, including cache use and failed improvement."""
from unittest import TestCase
import json
import numpy as np

from fullwave import Options,solve
from fullwave.displacement import Local,Misses,refine
from fullwave.topology import index
from .test_displacement import tile


def bump():
    v = np.linspace(0.,.2,17)
    t,_ = tile(v,v)
    t[:,:,2] = .0031*np.exp(-((t[:,:,0]-.071)**2+(t[:,:,1]-.129)**2)/.00027)
    return t


class Limit(TestCase):
    def test_public_plan(self):
        args = dict(minimum=100,geometry_tolerance=.012,algorithm='dense',threads=1,band_mesh=True)
        data = solve(bump(),np.linspace(.94,1.,36),[0.],options=args,plan=True,progress=None,blocks={'*':dict(sheet=50)})
        self.assertTrue(data[1]['mesh_reused'])
        for d in data:
            g = d['geometry_change']
            self.assertLessEqual(g['max_rad'],args['geometry_tolerance'])
            r = g['refinement']
            steps = r['passes']
            self.assertGreater(len(steps),1)
            self.assertGreater(steps[0]['max_rad'],r['limit_rad'])
            self.assertEqual(steps[-1]['max_m'],g['max_m'])
            self.assertLessEqual(steps[-1]['max_rad'],r['limit_rad'])
            self.assertAlmostEqual(steps[0]['max_rad'],r['wave_number']*steps[0]['max_m'])
            self.assertTrue(all(p['sites']>0 for p in steps[:-1]))
        self.assertEqual(data[0]['geometry_change']['refinement'],data[1]['geometry_change']['refinement'])
        json.dumps(data,allow_nan=False)

    def test_failure_and_cancel(self):
        original = index(bump())
        flat = index(tile([0.,.2],[0.,.2])[0])
        seen = []
        def build(bounds):
            seen.append(bounds)
            return flat
        with self.assertRaisesRegex(ValueError,'Best was'):
            refine(original,.05,20.,.02,None,build,attempts=2)
        self.assertEqual(len(seen),3)
        self.assertIsNone(seen[0])
        self.assertIsInstance(seen[-1],Local)
        self.assertLess(seen[-1].size,seen[1].size)
        with self.assertRaises(InterruptedError):
            refine(original,.05,20.,.02,None,build,cancel=lambda:True)
        self.assertEqual(len(seen),3)

    def test_safety_and_sampling(self):
        for v in [True,0.,-1.,float('inf'),float('nan'),'auto']:
            with self.assertRaisesRegex(ValueError,'geometry_tolerance'):
                Options(geometry_tolerance=v).settings()
        with self.assertRaisesRegex(ValueError,'geometry_tolerance'):
            Options(geometry_tolerance=.04,algorithm='cyclic').settings()
        p = np.arange(900.).reshape(-1,3)
        missed = Misses(.5,16)
        for shift in [0.,3.,6.]:
            missed(p+shift,p+shift+1.,np.full(len(p),1.))
        self.assertLessEqual(len(missed.points()),16)
        self.assertGreater(len(missed.points()),0)
        a = Local(None,p[:1],1.,.5,False)
        b = Local(a,p[-1:],.25,.5,True)
        self.assertTrue(np.all(b.sizes_at(p)<=a.sizes_at(p)))
        self.assertTrue(np.all(b.motion(p)<=a.motion(p)))
        self.assertEqual(b.motion(p[-1:])[0],0.)
