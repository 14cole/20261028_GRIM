"""Budget-aware volume iteration, failure recovery and independent residuals."""
import unittest
from unittest.mock import patch

import numpy as np

from fullwave import Options,recurrence,solve,volume
from orchestration.checks.full_wave.bodies import ball_mesh,box


class ShortVolume(unittest.TestCase):
    def setUp(self):
        self.args = dict(mesh=box([-.07]*3,[.07]*3),frequencies=[.47],
                         azimuths=[13.,39.],elevations=[12.],transmitter=(60.,17.),
                         blocks={'*':dict(minus='v',plus='air')},progress=None,
                         materials=dict(v=dict(eps=dict(diagonal=[1.,1.9,2.1]),mu=1.15-.02j)))

    def run_case(self,mode,plan=False,**kw):
        options = dict(volume_cells=6,volume_iteration=mode,threads=1,**kw)
        return solve(**self.args,options=options,plan=plan)

    def test_selector(self):
        for value in [None,'CG',1,[],False]:
            with self.assertRaisesRegex(ValueError,'volume_iteration'):
                Options(volume_iteration=value).settings()

    def test_steps(self):
        self.assertEqual(recurrence.predicted_steps(.01,3.),20)
        self.assertEqual(recurrence.predicted_steps(2.3/np.pi,np.sqrt(5.9*1.05)),96)
        self.assertEqual(recurrence.predicted_steps(1.,1.e200),300)
        # Compare the same grid and incident directions, changing only
        # the dielectric contrast used in the preflight.
        self.args['frequencies'] = [.7]
        simple = self.run_case('auto',plan=True)[0]
        self.args['materials']['v']['eps'] = dict(diagonal=[7.]*3)
        harder = self.run_case('auto',plan=True)[0]
        self.assertEqual(simple['shape'],harder['shape'])
        self.assertGreater(harder['volume_iteration']['estimated_steps'],
                           simple['volume_iteration']['estimated_steps'])
        self.assertGreater(harder['estimated_seconds'],simple['estimated_seconds'])

    def test_compact(self):
        a = self.run_case('gmres')
        b = self.run_case('compact')
        d = b.diagnostics[0]
        self.assertLess(d['relative_residual'],2.1e-7)
        it = d['volume_iteration']
        self.assertEqual(it['first'],'cocr')
        self.assertEqual(it['recurrence_solved'],2)
        self.assertGreater(it['recurrence_products'],2)
        self.assertFalse(it['reasons'])
        self.assertLess(abs(a.field-b.field).max(),1.e-6*abs(a.field).max())

    def test_zero(self):
        self.args['materials']['v'] = dict(eps=1.)
        result = self.run_case('compact')
        self.assertFalse(np.any(result.field))
        self.assertEqual(result.diagnostics[0]['relative_residual'],0.)

    def test_memory(self):
        big = self.run_case('auto',plan=True)[0]
        small = self.run_case('compact',plan=True)[0]
        self.assertEqual(big['volume_iteration']['restart'],30)
        self.assertEqual(small['volume_iteration']['restart'],12)
        self.assertEqual(big['estimated_bytes']-small['estimated_bytes'],small['volume_iteration']['saved_bytes'])
        self.assertGreater(big['estimated_bytes'],small['estimated_bytes'])
        cap = (big['estimated_bytes']+small['estimated_bytes'])/2.e9
        with self.assertRaisesRegex(ValueError,'memory budget'):
            self.run_case('gmres',memory_gb=cap)
        d = self.run_case('auto',memory_gb=cap).diagnostics[0]
        self.assertEqual(d['estimated_bytes'],small['estimated_bytes'])
        self.assertEqual(d['volume_iteration']['first'],'cocr')
        self.assertEqual(d['volume_iteration']['recurrence_solved'],2)

    def test_breakdown(self):
        # Equal electric and magnetic response at exact normal incidence
        # on a symmetric cube makes the signed bilinear form vanish.
        self.args.update(materials=dict(v=dict(eps=1.6,mu=1.6)),transmitter=(0.,0.))
        a = self.run_case('compact')
        it = a.diagnostics[0]['volume_iteration']
        self.assertEqual(it['gmres_fallbacks'],2)
        self.assertEqual(it['recurrence_solved'],0)
        self.assertTrue(all(k.startswith('small ') for k in it['reasons']))
        b = self.run_case('gmres')
        self.assertLess(abs(a.field-b.field).max(),1.e-6*abs(b.field).max())

    def test_false_convergence(self):
        # The recurrence claims success on a bogus solution.
        def wrong(field,*args):
            return np.zeros(field.size,complex),None
        with patch.object(recurrence,'cocr',side_effect=wrong):
            out = self.run_case('compact')
            info = out.diagnostics[0]['volume_iteration']
            self.assertEqual(info['gmres_fallbacks'],2)
            self.assertEqual(info['reasons'],{'failed independent residual check':2})
            with patch.object(volume,'gmres',side_effect=lambda a,b,**kw:(b*0,0)):
                with self.assertRaisesRegex(ValueError,'independent residual'):
                    self.run_case('compact')

    def test_primary_failure(self):
        with patch.object(volume,'gmres',side_effect=lambda a,b,**kw:(b*0,1)):
            with self.assertRaisesRegex(ValueError,'GMRES'):
                self.run_case('gmres')
            candidate = self.run_case('auto')
        it = candidate.diagnostics[0]['volume_iteration']
        self.assertEqual(it['recurrence_solved'],2)
        self.assertEqual(it['recurrence_fallbacks'],2)
        self.assertEqual(it['gmres_fallbacks'],0)
        self.assertLess(candidate.diagnostics[0]['relative_residual'],2.1e-7)

    def test_wall(self):
        t = ball_mesh(.06,1)
        self.args.update(mesh=(np.concatenate([t,.5*t]),np.repeat([0,1],len(t)),('outer','inner')),
                         blocks=dict(outer=dict(minus='v',plus='air'),inner=dict(minus='pec',plus='v')),
                         materials=dict(v=dict(eps=1.4)))
        with patch.object(recurrence,'cocr',side_effect=AssertionError('Incompatible feedback')):
            a = self.run_case('compact',minimum=120)
        it = a.diagnostics[0]['volume_iteration']
        self.assertEqual(it['restart'],12)
        self.assertEqual(it['first'],'gmres')
        self.assertIsNone(it['backup'])
        self.assertLess(a.diagnostics[0]['relative_residual'],2.1e-7)


if __name__=='__main__':
    unittest.main()
