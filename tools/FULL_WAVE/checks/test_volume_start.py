"""Every predicted column still needs a solve and a cold path to fall back to."""
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import Options,solve,volume,volume_reuse
from .test_volume_reuse import job


def sweep(reverse=False):
    args = job()
    args['frequencies'] = list(np.linspace(.142,.164,6))
    if reverse:
        args['frequencies'].reverse()
    return args


class FrequencyStarts(TestCase):
    def test_weights(self):
        def use(x,k):
            return volume_reuse.weights([(j,None) for j in x],k)
        w = use([1.,2.,3.,4.,5.],6.)
        np.testing.assert_allclose(w,[1,-5,10,-10,5],rtol=0.,atol=1.e-14)
        np.testing.assert_array_equal(use([1.,1.,1.],1.05),[1.])
        self.assertLessEqual(len(use([1.,1.+1.e-8,2.],3.)),2)
        self.assertEqual(len(use([1.,1.2],80.)),1)
        self.assertEqual(len(use([],1.)),0)
        self.assertEqual(use([1.,3.,4.],6.)@np.array([1.,9.,16.]),36.)

    def test_order_and_phase(self):
        for reverse in [False,True]:
            args = sweep(reverse)
            args['mesh'] = args['mesh']+np.array([12.,-77.,160.])
            x = solve(**args)
            info = [d['volume_prediction'] for d in x.diagnostics]
            self.assertEqual([d['max_history'] for d in info],list(range(6)))
            self.assertEqual([d['predicted'] for d in info],[0,2,2,2,2,2])
            self.assertLessEqual(max(d['maximum_gain'] for d in info),32.)
            self.assertTrue(all(d['relative_residual']<=2.1e-7 for d in x.diagnostics))
            args['options'].update(volume_prediction=False)
            cold = solve(**args)
            self.assertLess(abs(x.field-cold.field).max(),1.e-6*abs(cold.field).max())
            self.assertTrue(all('volume_prediction' not in d for d in cold.diagnostics))

    def test_skip_paths(self):
        with self.assertRaisesRegex(ValueError,'volume_prediction'):
            Options(volume_prediction='yes').settings()
        for extra in (dict(verify=True),dict(strict=True),dict(volume_iteration='compact')):
            args = sweep()
            args['options'].update(extra)
            self.assertTrue(all('volume_prediction' not in d for d in solve(**args,plan=True)))
        args = sweep()
        with TemporaryDirectory() as folder:
            self.assertTrue(all('volume_prediction' not in d
                                for d in solve(**args,plan=True,resume_dir=folder)))
        args['frequencies'][1:3] = args['frequencies'][2:0:-1]
        self.assertTrue(all('volume_prediction' not in d for d in solve(**args,plan=True)))
        args = sweep()
        with patch.object(volume_reuse,'MAX_BYTES',0):
            self.assertTrue(all('volume_prediction' not in d for d in solve(**args,plan=True)))
        args['frequencies'][-1] = .32
        d = solve(**args).diagnostics[-1]
        self.assertEqual(d['volume_prediction']['wide_steps'],2)
        self.assertEqual(d['volume_prediction']['predicted'],0)

    def test_failed_guess(self):
        args = sweep()
        unmodified = volume.gmres
        initial = volume_reuse.initial
        def inaccurate(*args):
            # Even late in the sweep, force an iteration. A good
            # extrapolation could now pass the true residual immediately.
            seed = initial(*args)
            return None if seed is None else .5*seed
        def fail_if_started(a,rhs,**kw):
            if 'x0' in kw:
                # Even a nominal success needs a true residual check.
                return np.zeros_like(rhs),0
            return unmodified(a,rhs,**kw)
        with patch.object(volume_reuse,'initial',inaccurate),patch.object(volume,'gmres',fail_if_started):
            x = solve(**args)
        args['options'].update(volume_prediction=False)
        np.testing.assert_array_equal(x.field,solve(**args).field)
        for d in x.diagnostics[1:]:
            self.assertEqual(d.get('prechecked',0),0)
            self.assertEqual(d['volume_prediction']['cold_retries'],2)
            self.assertEqual(d['volume_iteration']['recurrence_fallbacks'],0)
            self.assertEqual(d['volume_iteration']['reasons']['failed independent residual check'],2)

    def test_discontinuous_law(self):
        args = sweep()
        def variable(p,f):
            return 1.+(2. if f<.152 else 1.e-5)*np.ones(len(p))
        args['materials']['body']['eps'] = variable
        x = solve(**args)
        self.assertEqual(x.diagnostics[3]['volume_prediction']['rejected'],2)
        self.assertEqual(x.diagnostics[3]['volume_prediction']['predicted'],0)

    def test_changing_storage_budget(self):
        starts = volume_reuse.Starts(np.arange(6),2)
        def item():
            return dict(shape=(12,12,12),cell_m=.013,volume_iteration=dict(first='gmres'),
                        estimated_bytes=100_000_000,volume_resolution=dict(interface_normal='nearest_facet'))
        a = item()
        starts.plan([a],200_000_000)
        self.assertEqual(a['volume_prediction']['history_limit'],5)
        h = starts.column(a,1.,np.ones(3),np.zeros(3),(17,3))
        h.append((1.,np.ones((17,3))))
        b = item()
        starts.plan([b],101_800_000)
        self.assertEqual(b['volume_prediction']['history_limit'],3)
        self.assertFalse(starts.column(b,1.001,np.ones(3),np.zeros(3),(17,3)))
        c = item()
        starts.plan([c],100_000_001)
        self.assertFalse(starts.grids)
        self.assertNotIn('volume_prediction',c)

    def test_matched_directions(self):
        from .volume_orbits import job as cube
        args = cube('cube',120,4,.72)
        args['frequencies'] = np.linspace(1.,1.06,4)*args['frequencies'][0]
        result = solve(**args)
        d = result.diagnostics[-1]
        self.assertFalse(d['angular']['fallback'])
        state = d['volume_prediction']
        self.assertEqual(state['column_limit'],2*d['angular_plan']['estimated_looks'])
        self.assertLess(state['column_limit'],2*len(args['azimuths']))
        self.assertGreater(state['predicted'],0)
        self.assertEqual(state['cold_retries'],0)
        self.assertLessEqual(d['relative_residual'],2.1e-8)
        args['options'].update(volume_prediction=False)
        cold = solve(**args)
        self.assertLess(abs(result.field-cold.field).max(),2.e-7*abs(cold.field).max())

    def test_training_width_and_repeated_abscissa(self):
        s = volume_reuse.Starts(np.arange(5),600)
        def plan(n):
            r = dict(shape=(12,12,12),cell_m=.02,volume_iteration=dict(first='gmres'),
                     estimated_bytes=100_000_000,volume_resolution=dict(interface_normal='nearest_facet'))
            if n:
                r['angular_plan'] = dict(estimated_looks=n)
            s.plan([r],10**10)
            return r
        def get(r,k,i):
            return s.column(r,k,[1.,0.,0.],[0.,np.cos(i),np.sin(i)],(4,3))
        r = plan(1)
        h = get(r,1.,0.)
        h.append((1.,np.ones((4,3))))
        self.assertIsNone(get(r,1.,0.))
        self.assertIs(get(r,1.01,0.),h)
        self.assertFalse(get(r,1.,1.))
        self.assertIsNone(get(r,1.,2.))
        b = plan(2)
        self.assertIsNot(get(b,1.01,0.),h)
        self.assertEqual(b['volume_prediction']['column_limit'],4)
        self.assertEqual(plan(None)['volume_prediction']['column_limit'],600)
        self.assertEqual(s.columns,600)
