"""Verify the physical jump, electromagnetic duality and both assembly paths."""
import unittest

import numpy as np

from fullwave import Options,solve
from fullwave.trace_law import dual_terms
from .test_trace_law import example,SMALL
from .wall_duality import exchange,inputs,R


class WallDuality(unittest.TestCase):
    def test_jumps(self):
        z = np.array([[.17+.32j,.1-.15j],[.1-.15j,.43+.17j]])
        a,c,b = dual_terms(z)
        j = np.eye(2,dtype=complex)
        m = -R@z
        np.testing.assert_allclose(a@j+c@m,.5*R@m,atol=1.e-14)
        np.testing.assert_allclose(c.T@j+b@m,.5*R@j,atol=1.e-14)
        other = dual_terms(-R@np.linalg.inv(z)@R)
        for p,q in zip(other,[-b,c.T,-a]):
            np.testing.assert_allclose(p,q,atol=1.e-14)

    def test_scalar_and_tensor(self):
        opts = dict(align=False,symmetry=False,dual_wall=True)
        scalar = example(70.+35j,'skin',**opts)
        matrix = example(dict(diagonal=[70.+35j]*3),'skin',**opts)
        self.assertTrue(scalar.diagnostics[0]['dual_wall'])
        self.assertTrue(matrix.diagnostics[0]['surface_law']['dual_wall'])
        np.testing.assert_allclose(scalar.field,matrix.field,rtol=1.e-11,atol=1.e-14)
        base = example(70.+35j,'skin',align=False,symmetry=False)
        self.assertGreater(abs(scalar.field-base.field).max(),1.e-8)

    def test_reactive_mesh(self):
        # This law sizes by bound wavelength. Tiny changes to the edge
        # target used to select different meshes on the symmetric ball.
        opts = dict(dual_wall=True,minimum=700,threads=1,interior_points=0)
        def sample(native):
            spec = inputs('hard',False,native)
            d = solve(**spec,plan=True,progress=None,options=opts)[0]
            return d['target_m'],d['dof']
        self.assertEqual(sample(True),sample(False))

    def test_mono_and_bistatic(self):
        for name,tx in [('pair',None),('tensor',(28.,-10.)),('radial',None)]:
            with self.subTest(name=name):
                def field(invert):
                    args = inputs(name,invert,True)
                    args.update(azimuths=[3.,49.,83.],elevations=[-17.,24.],
                                options=dict(SMALL,dual_wall=True),transmitter=tx,progress=None)
                    return solve(**args).field
                a,b = field(False),field(True)
                self.assertGreater(abs(a[...,2:]).max(),1.e-6)
                np.testing.assert_allclose(a,exchange(b),rtol=1.e-10,atol=1.e-13)

    def test_other_conditions(self):
        with self.assertRaisesRegex(ValueError,'dual_wall'):
            Options(dual_wall=1).settings()
        for kind in ('sheet','film'):
            a = example(20.+3j,kind)
            b = example(20.+3j,kind,dual_wall=True)
            np.testing.assert_array_equal(a.field,b.field)
            self.assertFalse(b.diagnostics[0].get('dual_wall'))
