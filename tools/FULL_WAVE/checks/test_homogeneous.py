"""Route only proven scalar volume laws to the homogeneous transmission solver."""
from unittest import TestCase

import numpy as np

from fullwave import solve,spatial
from .test_volume import CUBE,SIDE


class Homogeneous(TestCase):
    def sample(self,law,plan=False,**kw):
        return solve(CUBE,[.52],[11.,72.],[15.],progress=None,plan=plan,blocks=SIDE,
                     materials={'m':dict(eps=law,mu=1.05)},options=dict(threads=1,minimum=120,**kw))

    def test_shape(self):
        z = 5.9-.08j
        args = [dict(tensor=np.eye(3)*z),dict(diagonal=[[z.real,z.imag]]*3),
                dict(axis='z',at_m=[-.1,.05,.1],values=[z,dict(diagonal=[z]*3),z])]
        ref = self.sample(z)
        for spec in args:
            a = self.sample(spec)
            self.assertEqual(a.diagnostics[0]['constant_bulk_properties'],['m.eps'])
            self.assertEqual(a.diagnostics[0]['dof'],ref.diagnostics[0]['dof'])
            np.testing.assert_allclose(a.field,ref.field,rtol=1.e-12,atol=1.e-14)

    def test_no_rounding(self):
        m = np.eye(3)*2
        m[0,1] = m[1,0] = 1.e-20
        for law in [dict(tensor=m),dict(diagonal=[2.,2.,np.nextafter(2.,3.)]),
                    dict(axis='x',at_m=[-.1,0.,.1],values=[2.,2.001,2.])]:
            plan = self.sample(law,plan=True)
            self.assertTrue(all(d.get('method')=='volume' for d in plan))
            self.assertNotIn('constant_bulk_properties',plan[0])

    def test_no_external_probes(self):
        def fail(points,ghz):
            raise AssertionError('Cannot identify a constant from samples')
        for law in [fail,dict(grid='unseen.npz'),dict(diagonal=[2.,3.,2.])]:
            medium = dict(a=dict(eps=dict(diagonal=[2.]*3)),b=dict(mu=law))
            actual,changed = spatial.homogeneous(medium)
            self.assertIs(actual,medium)
            self.assertEqual(changed,[])

    def test_preserve_requests(self):
        spec = dict(diagonal=[2.]*3)
        for opts in [dict(volume_cells=7),dict(volume_extrapolate=False),
                     dict(volume_extrapolate=True),dict(volume_iteration='compact')]:
            plan = self.sample(spec,plan=True,**opts)
            self.assertTrue(all(d.get('method')=='volume' for d in plan))
        self.assertEqual(spec,dict(diagonal=[2.,2.,2.]))

    def test_invalid(self):
        for law in [dict(diagonal=[2.,2.]),dict(diagonal=[2.+1j]*3),
                    dict(axis='x',at_m=[0.,0.],values=[2.,2.])]:
            with self.assertRaises(ValueError):
                self.sample(law,plan=True)
