"""An iterate must exactly match the input of a real operator application."""
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import solve,illumination,volume
from .test_illumination import compact


class LastProduct(TestCase):
    def test_recorded_by_value_once(self):
        stats = dict(hits=0,checks=0,calls=0,tight=0)
        last = illumination.LastProduct(4,stats)
        u = np.arange(4,dtype=complex)+1j
        x,y = u.copy(),3*u
        last.record(x,y)
        self.assertIsNone(last.take(u))
        last.begin(False)
        last.record(x,y)
        x[0] = y[0] = 7.
        np.testing.assert_array_equal(last.take(u),3*u)
        self.assertIsNone(last.take(u))
        last.begin(True)
        last.record(u,u)
        last.record(x,y)
        self.assertIsNone(last.take(u))
        last.begin(False)
        last.record(u,u)
        v = u.copy()
        v[-1] += np.spacing(3.)
        self.assertIsNone(last.take(v))
        last.begin(False)
        self.assertIsNone(last.take(u))
        self.assertEqual(stats,dict(hits=1,checks=3,calls=4,tight=1))

    def test_storage_bounds(self):
        row = dict(estimated_bytes=20000,volume_iteration={'first':'gmres'},shape=[8,8,4])
        n = 96*2*8*8*4
        illumination.plan_last(row,20000+n-1)
        self.assertNotIn('last_product',row)
        illumination.plan_last(row,12*n-1)
        self.assertNotIn('last_product',row)
        a = dict(row,direction_basis={'reserved_bytes':1})
        illumination.plan_last(a,12*n)
        self.assertNotIn('last_product',a)
        illumination.plan_last(row,12*n)
        self.assertEqual(row['last_product']['bytes'],n)
        self.assertEqual(row['estimated_bytes'],20000+n)
        for opts in (dict(verify=True),dict(strict=True),dict(volume_iteration='compact'),
                     dict(power_check='passive'),dict(volume_basis=False),dict(volume_images=False)):
            c = compact()
            c['options'].update(opts)
            self.assertTrue(all('last_product' not in d for d in solve(**c,plan=True)))

    def test_operator_is_checked_even_without_matching_terminal_product(self):
        c = compact()
        c['azimuths'] = [23.,31.,89.]
        original = volume.gmres
        def mismatch(a,b,**opts):
            result = original(a,b,**opts)
            a.matvec(np.zeros_like(b))
            return result
        x = solve(**c)
        with patch.object(volume,'gmres',mismatch):
            y = solve(**c)
        a,b = [z.diagnostics[0]['last_product'] for z in (x,y)]
        self.assertGreater(a['calls'],0)
        self.assertEqual(b['checks'],a['calls'])
        self.assertEqual(b['hits'],0)
        self.assertNotIn('direction_basis',y.diagnostics[0])
        np.testing.assert_array_equal(x.field,y.field)
        self.assertEqual(x.diagnostics[0]['relative_residual'],y.diagnostics[0]['relative_residual'])

    def test_if_solver_returns_an_altered_iterate(self):
        c = compact()
        c['azimuths'] = [23.,31.]
        c['options']['volume_iteration'] = 'gmres'
        original = volume.gmres
        def mismatch(a,b,**opts):
            u,_ = original(a,b,**opts)
            u[:] = 0.
            return u,0
        with patch.object(volume,'gmres',mismatch):
            with self.assertRaisesRegex(ValueError,'independent residual'):
                solve(**c)

    def test_threshold(self):
        samples = dict(direction_basis={'batches':[]})
        test = lambda:illumination.tighten_after(samples)
        b = samples['direction_basis']['batches']
        self.assertFalse(test())
        b.extend([dict(rank=4,solves=2),dict(rank=0,solves=1)])
        self.assertFalse(test())
        b[-1]['solves'] += 1
        self.assertTrue(test())

    def test_tighter_failure_retries_normally(self):
        c = compact()
        c['frequencies'] = c['frequencies'][0]*np.linspace(1.,1.03,4)
        original = volume.gmres
        actual = solve(**c)
        def fail(a,b,**opts):
            if opts[volume._GMRES_RELATIVE]<2.e-7:
                return np.zeros_like(b),1
            return original(a,b,**opts)
        with patch.object(illumination,'tighten_after',return_value=True), \
                patch.object(volume,'gmres',fail):
            checked = solve(**c)
        a,*rest = checked.diagnostics
        self.assertFalse(a['direction_basis']['tighter_pivots'])
        self.assertTrue(all(q['direction_basis']['tighter_pivots'] for q in rest))
        self.assertGreater(sum(q['last_product']['tight'] for q in rest),0)
        for q in rest:
            self.assertLessEqual(q['relative_residual'],2.1e-7)
            self.assertEqual(q['volume_iteration']['reasons'].get('GMRES failed to converge',0),
                             q['last_product']['tight'])
        np.testing.assert_allclose(actual.field,checked.field,rtol=0,atol=3.e-6*abs(actual.field).max())
