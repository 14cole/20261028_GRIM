"""Independent incident waves still require a full polarization residual on each column."""
import unittest
from unittest.mock import patch

import numpy as np
from scipy.sparse.linalg import LinearOperator

from fullwave import solve,volume,illumination,Options
from .volume_orbits import job


def compact(magnetic=True):
    a = job('cube',32,4,.002)
    a['options'].update(symmetry=False,angular_interpolation=False)
    if not magnetic:
        a['materials']['a'].pop('mu')
    return a


class Basis(unittest.TestCase):
    def test_first_product(self):
        evaluations = []
        def f(x):
            evaluations.append(x.copy())
            return 3*x
        a = LinearOperator((6,6),matvec=f,dtype=complex)
        seed = np.arange(6,dtype=complex)
        b = 3*seed
        active,error = illumination.first_product(a,seed,b,np.linalg.norm(b),1.e-8)
        self.assertIsNone(active)
        self.assertEqual(error,0.)
        self.assertEqual(len(evaluations),1)
        def start():
            return illumination.first_product(a,seed,2*b,np.linalg.norm(2*b),1.e-8)[0]
        operator = start()
        self.assertEqual(len(evaluations),2)
        np.testing.assert_array_equal(operator@seed.copy(),b)
        self.assertEqual(len(evaluations),2)
        np.testing.assert_array_equal(operator@seed.copy(),b)
        self.assertEqual(len(evaluations),3)
        probe = seed.copy()
        probe[-1] += 1.e-13
        np.testing.assert_array_equal(start()@probe,3*probe)
        self.assertEqual(len(evaluations),5)

    def test_cut(self):
        for magnetic in [False,True]:
            with self.subTest(magnetic=magnetic):
                c = compact(magnetic)
                c['mesh'] += np.array([164.,-311.,24.])
                p, = solve(**c,plan=True)
                x = solve(**c)
                d, = x.diagnostics
                self.assertEqual(d['estimated_bytes'],p['estimated_bytes'])
                batch, = d['direction_basis']['batches']
                self.assertLess(batch['rank'],batch['looks'])
                self.assertGreater(d['prechecked'],0)
                self.assertLessEqual(d['relative_residual'],2.1e-7)
                c['options']['volume_basis'] = False
                y = solve(**c)
                self.assertNotIn('direction_basis',y.diagnostics[0])
                self.assertLess(abs(x.field-y.field).max(),1.e-6*abs(y.field).max())

    def test_failed_prediction(self):
        c = compact()
        predict,gmres = illumination.Directions.guess,volume.gmres
        def bad(self,*args):
            u = predict(self,*args)
            return None if u is None else np.zeros_like(u)
        def fail(a,rhs,**kw):
            if 'x0' in kw:
                return kw['x0'],0
            return gmres(a,rhs,**kw)
        with patch.object(illumination.Directions,'guess',bad),patch.object(volume,'gmres',fail):
            x = solve(**c)
        d, = x.diagnostics
        s, = d['direction_basis']['batches']
        self.assertGreater(s['installed'],0)
        self.assertEqual(s['cold_retries'],s['installed'])
        self.assertEqual(d['volume_iteration']['reasons']['failed independent residual check'],
                         s['installed'])
        c['options']['volume_basis'] = False
        np.testing.assert_allclose(x.field,solve(**c).field,rtol=1.e-12,atol=0.)

    def test_budget(self):
        c = compact()
        c['options']['volume_basis'] = False
        normal, = solve(**c,plan=True)
        illumination.plan(normal,.02,20,normal['estimated_bytes']+1)
        self.assertNotIn('direction_basis',normal)
        illumination.plan(normal,.02,20,10**10)
        item = normal['direction_basis']
        self.assertEqual(item['direction_limit'],20)
        self.assertEqual(item['rank_limit'],15)
        self.assertIsNone(illumination.Directions.select(None,False,.1,.1,np.ones((21,3)),
                                                        None,2.e-7,normal,None))
        self.assertIsNone(illumination.degree(2.,1.e-7))

    def test_ineligible(self):
        with self.assertRaisesRegex(ValueError,'volume_basis'):
            Options(volume_basis=1).settings()
        for opts in (dict(verify=True),dict(strict=True),dict(volume_iteration='compact'),
                     dict(power_check='passive')):
            c = compact()
            c['options'].update(opts)
            self.assertTrue(all('direction_basis' not in d for d in solve(**c,plan=True)))
