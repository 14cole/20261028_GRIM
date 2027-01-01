"""Numerical and dispatch checks of the weak polarization correction."""
import json
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import mean_field,solve,volume
from .depolarization_probe import input_case
from .mean_polarization import discrete
from .weak_boxes import problem,reference


class MeanField(TestCase):
    def test_prisms(self):
        for name in ('cube','brick','foil'):
            t,y = input_case(name,0)
            a = mean_field.surface(t,2,1,None)
            b = mean_field.surface(t,2,4,None)
            np.testing.assert_array_equal(a,b)
            self.assertLess(abs(a.trace()-1.),1.e-5)
            np.testing.assert_allclose(a/a.trace(),y,atol=2.e-7,rtol=0.)
            a = mean_field.surface(t[::-1],2,2,None)
            np.testing.assert_allclose(a/a.trace(),y,atol=2.e-7,rtol=0.)
        with self.assertRaises(InterruptedError):
            mean_field.surface(t,1,2,lambda:True)
        with self.assertRaisesRegex(ValueError,'positive volume'):
            mean_field.surface(t[:,::-1],1,2,None)

    def test_correlation(self):
        rng = np.random.default_rng(123)
        for shape in ((3,4,5),(4,3,7),(9,7,9),(16,17,18)):
            f = rng.uniform(size=shape)
            f[f<.2] = 1.e-12
            active = np.argwhere(f>1.e-10)
            n,_ = volume._fraction_normals(f,np.ravel_multi_index(tuple(active.T),shape),active,None)
            x = discrete(f,n,active)
            y = mean_field.correlate(f,n,active)
            np.testing.assert_allclose(x,y,atol=2.e-14,rtol=0.)
        with self.assertRaises(InterruptedError):
            mean_field.correlate(f,n,active,lambda:True)

    def test_weak_limits(self):
        for name in ('bar','strip'):
            args = problem(name,1.e-8)
            y,bd = reference(name,1.e-8)
            out = solve(**args)
            x = out.field.reshape(-1,4)
            self.assertLess(np.max((abs(x-y)+bd)/abs(y)),.005)
            state = out.diagnostics[0]['static_mean']
            self.assertTrue(state['applied'])
            self.assertEqual(state['tolerance'],1.e-14)
            json.dumps(state,allow_nan=False)

    def test_frequency_and_grid_reuse(self):
        args = problem('oblong',1.e-5,n=8)
        f, = args['frequencies']
        args['frequencies'] = [f,2*f]
        args['options'].update(verify=True)
        out = solve(**args)
        a,b = out.diagnostics
        states = [d['static_mean'] for d in (a['coarser'],a,b['coarser'],b)]
        self.assertEqual([s['reused'] for s in states],[False,True,True,True])
        self.assertEqual(states[0]['surface'],states[3]['surface'])
        self.assertNotEqual(states[0]['grid'],states[1]['grid'])
        self.assertEqual(states[0]['grid'],states[2]['grid'])
        args['materials']['body']['eps'] = 1.2
        self.assertNotIn('static_mean',solve(**args,plan=True)[0])
        args['materials']['body']['eps'] = dict(axis='x',at_m=[-.4,.4],values=[1.0001,1.001])
        self.assertNotIn('static_mean',solve(**args,plan=True)[0])

    def test_trace_guard(self):
        args = problem('oblong',1.e-5,n=8)
        with patch.object(mean_field,'surface',return_value=np.eye(3)) as trial:
            d = solve(**args).diagnostics[0]
        self.assertEqual(trial.call_count,2)
        self.assertFalse(d['static_mean']['applied'])
        self.assertTrue(any('trace or positivity' in a for a in d['alerts']))
        with patch.object(mean_field,'FACE_LIMIT',5):
            d = solve(**args).diagnostics[0]
        self.assertFalse(d['static_mean']['enabled'])
        self.assertTrue(any('Too many input' in a for a in d['alerts']))
