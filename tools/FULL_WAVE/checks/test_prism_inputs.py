"""World coordinates, fallback from incompatible symmetry, grids and verification."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from fullwave import solve
from fullwave.prism_laws import media_at
from .test_prism_api import OPT,cube
from .coated_suite import model


AZ,EL = [-15.,27.,58.],[-17.,31.]
OFFSET = [.0625,-.125,.25]


def run(eps,mu=1.,*,opt=None,tx=None,shift=OFFSET,ghz=(.6,),root='.',plan=False,extra=False):
    desc = model('layer')
    desc['materials']['outer'] = dict(eps=eps,mu=mu)
    if extra:
        desc['materials']['top'] = dict(eps=[2.,-.05])
        desc['blocks']['*']['layers'].append(dict(material='top',thickness_m=.003))
    return solve(cube()+shift,ghz,AZ,EL,**desc,root=root,transmitter=tx,progress=None,plan=plan,
                 options=dict(OPT,**(opt or {})))


class LayerInputs(TestCase):
    def test_equivalence(self):
        q = media_at({'first':dict(eps=dict(diagonal=[2.,2.,2.])),
                      'second':dict(eps=2.),'third':dict(mu=dict(tensor=np.eye(3)))},'.',.5)
        self.assertEqual(q['first'],q['second'])
        self.assertEqual(q['third'],q['air'])
        iso = run(2.11,1.01,opt=dict(align=False))
        t = run(lambda x,g:np.full(len(x),2.11),1.01)
        np.testing.assert_allclose(t.field,iso.field,rtol=1.e-9,atol=1.e-12)
        d = t.diagnostics[0]
        self.assertGreater(d['sectors'],1)
        self.assertIn('tensor_check',d['prisms'])
        self.assertNotIn('depth_check',d['prisms'])
        self.assertTrue(any('tensor coating' in s for s in d['alerts']))

    def test_call_gradient_grid(self):
        spec = dict(axis='x',at_m=[0.,.125],values=[2.,3.])
        mu = dict(diagonal=[1.,1.1,1.13])
        opts = dict(tx=(15.,-12.),extra=True)
        a = run(lambda x,g:2.+8.*x[:,0],mu,**opts)
        b = run(spec,mu,**opts)
        d = a.diagnostics[0]
        self.assertEqual(d['sectors'],1)
        self.assertTrue(any('integrated prism' in s for s in d['notes']))
        self.assertEqual(d['prisms']['materials'],2)
        self.assertEqual(len(d['prisms']['tensor_intervals']),1)
        with TemporaryDirectory() as folder:
            x = np.linspace(0.,.125,4)
            eps = np.broadcast_to((2.+8.*x)[:,None,None],(4,2,2))
            np.savez_compressed(Path(folder)/'law.npz',x_m=x,y_m=[-1.,1.],z_m=[-1.,1.],eps=eps)
            c = run(dict(grid='law.npz'),mu,root=folder,**opts)
        self.assertGreater(c.diagnostics[0]['material_grid_bytes'],eps.nbytes)
        for solution in (b,c):
            np.testing.assert_allclose(solution.field,a.field,rtol=1.e-9,atol=1.e-12)
        same = run(lambda x,g:2.+8.*(x[:,0]+OFFSET[0]),mu,shift=[0.]*3,**opts)
        from fullwave.files import frame
        from fullwave.materials import C0
        rx = frame(np.repeat(AZ,len(EL)),np.tile(EL,len(AZ)))[0]
        tx = frame(*opts['tx'])[0]
        phase = np.exp(2j*np.pi*.6e9/C0*((rx+tx)@OFFSET))
        np.testing.assert_allclose(a.field,same.field*phase.reshape(len(AZ),len(EL),1,1),
                                   atol=1.e-10,rtol=1.e-7)

    def test_frequency(self):
        def law(p,g):
            return 2.+g+np.zeros(len(p))
        a = run(law,ghz=(.9,.6))
        for i,f in enumerate((.9,.6)):
            b = run(2.+f,ghz=(f,),opt=dict(align=False))
            np.testing.assert_allclose(a.field[:,:,i],b.field[:,:,0],atol=1.e-10,rtol=1.e-8)
            self.assertAlmostEqual(a.diagnostics[i]['prisms']['tensor_check']['planning_index'],
                                   np.sqrt(2.+f))
        coarse,fine = run(law,opt=dict(verify=True),plan=True)
        self.assertEqual(coarse['prisms']['intervals'],1)
        self.assertEqual(fine['prisms']['intervals'],2)

    def test_exclusions(self):
        eps = dict(diagonal=[2.,2.,2.1])
        for opt in (dict(frequency_tolerance=.01),dict(band_mesh=True)):
            with self.assertRaisesRegex(ValueError,'direct frequencies'):
                run(eps,opt=opt,plan=True)
        with self.assertRaisesRegex(ValueError,'Active'):
            run(dict(diagonal=[1.,2.,[1.,.1]]),plan=True)
        with self.assertRaisesRegex(ValueError,'cover'):
            run(dict(axis='x',at_m=[-1.,0.],values=[1.5,3.]),plan=True)
        with self.assertRaisesRegex(ValueError,'Strict verification failed'):
            run(eps,opt=dict(strict=True))
