"""Surface tensors, projections and continuity tests."""
import tempfile
from pathlib import Path
import unittest

import numpy as np

from fullwave import solve
from fullwave.spatial import sampler
from fullwave.trace_law import terms,mass,tangent
from fullwave.assembly import quadrature
from orchestration.checks.full_wave import bodies

BOX = bodies.box([-.04]*3,[.04]*3)
PLATE = np.array([[[-.05,-.05,0.],[.05,-.05,0.],[.05,.05,0.]],
                  [[-.05,-.05,0.],[.05,.05,0.],[-.05,.05,0.]]])
SMALL = dict(threads=1,minimum=48,precision='double',interior_points=0,fit=False)


def example(law,kind='sheet',plan=False,root='.',**options):
    block = ({'impedance':law,'minus':'pec','plus':'air'} if kind=='skin' else
             {'sheet':law,'minus':'m','plus':'air'} if kind=='film' else {'sheet':law})
    mat = {'m':dict(eps=2.4-.03j)} if kind=='film' else {}
    return solve(PLATE if kind=='sheet' else BOX,[.55],[9.,35.],[24.],root=root,
                 blocks={'*':block},materials=mat,options=dict(SMALL,**options),
                 progress=None,plan=plan)


class TensorSurface(unittest.TestCase):
    def test_material_symmetry(self):
        from scipy.sparse import csr_matrix
        from fullwave.symmetry import verify_load,IncompatibleBasis
        a = csr_matrix([[1.,.1,0.],[.1,1.,0.],[0.,0.,1.e10]])
        perm = np.array([1,0,2])
        sign = np.ones(3)
        verify_load(a,perm,sign)
        with self.assertRaises(IncompatibleBasis):
            verify_load(a,perm,np.array([1,-1,1]))
        a[0,0] += 1.e-6
        with self.assertRaises(IncompatibleBasis):
            verify_load(a,perm,sign)
        from .test_joint_symmetry import JointSymmetry
        # Compare projected rows to every row on a fixed remesh.
        radial = lambda p,f: 25.+800.*(p[:,0]**2+p[:,1]**2)
        JointSymmetry().compare(PLATE,{'*':dict(sheet=radial)},{},8)
        result = example(lambda p,f:50.+600*p[:,0])
        self.assertEqual(result.diagnostics[0]['sectors'],1)
        self.assertIn('integrated surface impedance',' '.join(result.diagnostics[0]['notes']))

    def test_cyclic(self):
        from .directional import surface
        mesh,blocks = surface('disk',24)
        def run(**extra):
            return solve(mesh,[.6],[11.,37.],[39.],blocks=blocks,options=dict(SMALL,**extra),progress=None)
        a = run()
        self.assertEqual(a.diagnostics[0]['sectors'],24)
        blocks['*']['sheet'] = {'diagonal':[40.,80.,100.]}
        b = run()
        self.assertEqual(b.diagnostics[0]['sectors'],1)
        self.assertIn('Replanned without cyclic',' '.join(b.diagnostics[0]['notes']))
        from fullwave.forecast import sweep_bytes
        self.assertEqual(b.diagnostics[0]['sweep_bytes'],sweep_bytes(b.field.shape,False))
        ref = run(symmetry=False)
        np.testing.assert_allclose(b.field,ref.field,atol=1.e-12)
        with self.assertRaisesRegex(ValueError,'changes the integrated'):
            run(algorithm='cyclic')

    def test_same_law(self):
        for kind in ('sheet','skin','film'):
            with self.subTest(kind=kind):
                a = example([70.,35.],kind,align=False,symmetry=False)
                b = example(dict(diagonal=[[70.,35.]]*3),kind,symmetry=False)
                self.assertEqual(a.diagnostics[0]['dof'],b.diagnostics[0]['dof'])
                self.assertEqual(b.diagnostics[0]['sectors'],1)
                np.testing.assert_allclose(a.field,b.field,atol=1.e-12)

    def test_fields(self):
        z = dict(axis='x',at_m=[-.05,.05],values=[20.,80.])
        a = example(z)
        b = example(lambda p,f:50.+600*p[:,0])
        with tempfile.TemporaryDirectory() as tmp:
            p = [-.05,.05]
            data = np.repeat([20.,80.],2).reshape(2,2,1)
            np.savez(Path(tmp)/'law.npz',x_m=p,y_m=p,z_m=[0.],sheet=data)
            c = example(dict(grid='law.npz'),root=tmp)
        np.testing.assert_allclose(a.field,b.field,atol=1.e-13)
        np.testing.assert_allclose(a.field,c.field,atol=1.e-13)

    def test_rotation(self):
        # A rigid rotation of the material axes and panel leaves the
        # weak forms unchanged, even with out-of-plane couplings.
        t = PLATE[:1]*[1.,.6,1.]
        u = np.linalg.qr(np.random.default_rng(5).normal(size=(3,3)))[0]
        z = np.array([[220.,45.,18.],[45.,50.,8.],[18.,8.,90.]])+1j*np.diag([80.,10.,30.])
        def matrices(t,z):
            frame = tangent(t)
            a = (frame@z@frame.swapaxes(1,2))[:,None]
            return np.stack([mass(t,frame,quadrature('six'),w) for w in terms(a,'skin')])
        np.testing.assert_allclose(matrices(t@u,u.T@z@u),matrices(t,z),rtol=1.e-12,atol=1.e-13)
        w = example({'diagonal':[20.,100.,70.]})
        v = example({'diagonal':[100.,20.,70.]})
        self.assertGreater(np.max(abs(v.field-w.field)),1.e-4)
        y = example({'diagonal':[20.,100.,-5.]}) # normal component vanishes
        np.testing.assert_allclose(w.field,y.field,atol=1.e-13)

    def test_jumps(self):
        # Neither the surface tensor nor the auxiliary load commutes with R.
        z = np.array([[.17+.32j,.1-.15j],[.1-.15j,.43+.17j]])
        j = np.array([.4+.1j,-.3j])
        r = np.array([[0.,-1.],[1.,0.]])
        m = -r@z@j
        a,c,b = terms(z,'skin')
        np.testing.assert_allclose(a@j+c@m,.5*r@m,atol=1.e-14)
        np.testing.assert_allclose(c.T@j+b@m,.5*r@j,atol=1.e-14)
        a,_,b = terms(z,'film')
        np.testing.assert_allclose(a@j,.5*r@m,atol=1.e-14)
        np.testing.assert_allclose(b@m,.5*r@j,atol=1.e-14)

    def test_refuse(self):
        for model,message in [({'tensor':[[10,8,0],[0,10,0],[0,0,10]]},'reciprocal'),
                              ({'diagonal':[35,-1,20]},'Active'),
                              ({'diagonal':[0,50,20]},'Singular'),
                              ({'axis':'x','at_m':[0.,.05],'values':[20,30]},'cover'),
                              (lambda p,f:np.where(p[:,1]>0,10.,0.),'Split'),
                              (lambda p,f:np.nan,'finite'),
                              ({'diagonal':[[1,1900],60,50]},'resolution')]:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError,message):
                example(model,plan=True)
        with self.assertRaisesRegex(ValueError,'Cyclic|changes the integrated'):
            example({'diagonal':[50,70,60]},plan=True,algorithm='cyclic')
        with self.assertRaisesRegex(ValueError,'coordinates'):
            sampler(dict(axis='x',at_m=[1,0],values=[1,1]),.5,'.','sheet')
