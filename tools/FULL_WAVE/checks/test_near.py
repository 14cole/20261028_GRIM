"""Projected-edge partitions, refinement limits and aggregate diagnostics."""
import unittest
import numpy as np
from scipy.sparse import eye

from fullwave import solve
from fullwave.assembly import Operator
from fullwave.topology import index
from orchestration.checks.full_wave.bodies import box
from .thin_pairs import pair


class Near(unittest.TestCase):
    def test_limit(self):
        simple = pair(1.e-8,True,'fixed',unsplit=True)
        split = pair(1.e-8,True,'fixed')
        adapt = pair(1.e-8,True,.00001)
        self.assertGreater(simple['relative_to_limit'],.005)
        self.assertLess(split['relative_to_limit'],1.e-6)
        self.assertLess(adapt['relative_to_limit'],1.e-6)
        self.assertEqual(adapt['unresolved'],0)
        self.assertEqual(adapt['partitioned'],1)
        self.assertLessEqual(adapt['maximum_change'],.00001)

    def test_both_permutations(self):
        t = np.array([[[0.,0.,0.],[1.,0.,0.],[.15,.8,0.]],
                      [[.13,.15,.002],[.96,-.12,.002],[.47,1.,.002]]])
        rows = np.arange(3)
        for tol in (None,.0001):
            results = []
            for i,j in ((rows,rows),(rows[::-1],np.roll(rows,1)),(np.roll(rows,2),rows[::-1])):
                mesh = index(np.stack([t[0,i],t[1,j]]))
                op = Operator(mesh,eye(12),1.22,both=True,eps=1.7-.2j,mu=1.1)
                if tol:
                    op.control_near(tol)
                results.append(op.submatrix(i.argsort(),j.argsort()+9))
            np.testing.assert_allclose(results,[results[0]]*3,atol=2.e-12,rtol=5.e-10)

    def test_guard(self):
        t = box([0.,0.,0.],[.09,.12,.01])
        args = dict(mesh=t,frequencies=[1.],azimuths=[0.,30.],elevations=[24.],
                    progress=None)
        f = solve(**args,options=dict(minimum=20,near_tolerance=1.e-8))
        note = f.diagnostics[0]
        info = note['near_integrals'][0]
        self.assertGreater(info['unresolved'],0)
        self.assertEqual(info['largest_order'],28)
        self.assertTrue(any('integration tolerance' in msg for msg in note['alerts']))
        with self.assertRaisesRegex(ValueError,'near-pair tolerance'):
            solve(**args,options=dict(near_tolerance=0.))
