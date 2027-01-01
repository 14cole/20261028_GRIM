"""Table-aware wavelength estimates, exact reductions and bounded profile coverage."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import solve
from fullwave.grid_data import GridInput,_stream
from fullwave.materials import C0
from fullwave.spatial import support
from .test_volume import CUBE,SIDE


class GridWaves(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'property.npz'
        self.x = np.array([-.45,-.18,-.01,.025,.14,.8])
        self.axes = dict(x_m=self.x,y_m=self.x,z_m=self.x)
        self.law = dict(grid=self.path.name)

    def job(self,eps=None,mu=1.,*,mesh=CUBE,plan=True,freq=(1.,),**settings):
        prop = dict(eps=self.law if eps is None else eps,mu=mu)
        return solve(mesh,freq,[13.,42.],[12.],materials=dict(m=prop),blocks=SIDE,
                     root=self.path.parent,progress=None,plan=plan,
                     options=dict(threads=1,minimum=80,**settings))

    def test_scalar_field(self):
        z = 2.1-.01j
        v = np.full((6,)*3,z)
        ref = self.job(z,freq=[.5],plan=False)
        for values in (v,np.asfortranarray(v[:,:,:,None,None]*np.eye(3))):
            np.savez_compressed(self.path,**self.axes,eps=values)
            trial = self.job(freq=[.5],plan=False)
            np.testing.assert_allclose(trial.field,ref.field,rtol=1.e-12,atol=1.e-14)
            d = trial.diagnostics[0]
            self.assertEqual(d['constant_bulk_properties'],['m.eps'])
            self.assertIn('material_grid_bytes',d)
            self.assertEqual(d['dof'],ref.diagnostics[0]['dof'])

    def test_support(self):
        # Different media can have disjoint support and share a file.
        a = np.vstack([CUBE,CUBE+[2.,0.,0.]])
        labels = np.repeat([0,1],len(CUBE))
        names = ('a','b')
        blocks = dict(a=dict(minus='m',plus='air'),b=dict(minus='air',plus='v'))
        box = support(a,labels,names,blocks,None)
        np.testing.assert_allclose(box['m'],[[-.1]*3,[.1]*3])
        np.testing.assert_allclose(box['v'],[[1.9,-.1,-.1],[2.1,.1,.1]])
        with self.assertRaises(InterruptedError):
            support(a,labels,names,blocks,lambda:True)
        self.assertFalse(support(a,labels,names,dict(blocks,b=dict(layers=[])),None))

    def test_coverage(self):
        np.savez(self.path,**self.axes,eps=np.full((6,)*3,2.))
        shifted = CUBE+[3.,0.,0.]
        for key in (self.law,dict(axis='x',at_m=self.x,values=[2.]*6)):
            for plan in (True,False):
                with self.assertRaisesRegex(ValueError,'overlap|cover'):
                    self.job(key,mesh=shifted,plan=plan)
        # Partly covered support cannot be contracted to a constant.
        with self.assertRaisesRegex(ValueError,'cover'):
            self.job(mesh=CUBE+[.75,0.,0.],plan=False)

    def test_not_constant(self):
        v = np.full((6,)*3,2.)
        v[0,0,0] = np.nextafter(2.,3.)
        np.savez(self.path,**self.axes,eps=v)
        d = self.job()[0]
        self.assertEqual(d['method'],'volume')
        self.assertNotIn('constant_bulk_properties',d)
        self.assertEqual(d['volume_resolution']['unresolved'],[])

    def test_support_bound(self):
        # At x=-.45 neither this knot nor any segment reaching it
        # intersects the material. At x=.14 the adjacent segment does.
        v = np.full((6,)*3,2.)
        v[0,:,:] = 8.
        v[-2,:,:] = 4.
        np.savez(self.path,**self.axes,eps=v)
        d = self.job()[0]['volume_resolution']
        self.assertEqual(d['index'],2.)
        self.assertEqual(d['base_cells'],int(np.ceil(.2*1.e9*24*2/C0)))
        self.assertEqual(d['unresolved'],[])

    def test_tensor_norm_and_cache(self):
        p = np.array([[1.4,.24+.012j,-.18],[.24+.012j,2.35,.035],[-.18,.035,1.8]])
        p -= np.eye(3)*.07j
        e = np.broadcast_to(p,(6,6,6,3,3)).copy()
        e[3,2,3] = np.eye(3)
        u = np.full((6,6,6),1.4-.015j)
        np.savez_compressed(self.path,**self.axes,eps=np.asfortranarray(e),mu=u)
        expected = np.sqrt(np.linalg.norm(p,2)*abs(u[0,0,0]))
        from fullwave.subcell import classify
        with patch('fullwave.grid_data._stream',wraps=_stream) as stream, \
                patch('fullwave.subcell.classify',wraps=classify) as scan:
            plans = self.job(mu=self.law,freq=(.52,.64,.8))
            self.assertEqual(stream.call_count,8)
            self.assertEqual(scan.call_count,2)
        for d in plans:
            profile = d['volume_resolution']
            self.assertEqual(profile['unresolved'],[])
            self.assertAlmostEqual(profile['index'],expected)

    def test_grid_passivity_and_budget(self):
        v = np.full((6,)*3,2.+0j)
        v[0,0,0] += .01j
        np.savez(self.path,**self.axes,eps=v)
        with self.assertRaisesRegex(ValueError,'Active'):
            self.job()
        axis = np.linspace(-1.,1.,150)
        np.savez_compressed(self.path,x_m=axis,y_m=axis,z_m=axis,eps=np.ones((150,)*3,np.int8))
        with patch('fullwave.grid_data._stream',side_effect=AssertionError('Premature read')):
            with self.assertRaisesRegex(ValueError,"Material grids"):
                self.job(memory_gb=.05)

    def test_constant_explicit(self):
        v = np.full((6,)*3,3.5)
        np.savez(self.path,**self.axes,eps=v)
        with patch('fullwave.grid_data._stream',side_effect=AssertionError('Premature read')):
            d, = self.job(volume_cells=12)
            self.assertEqual(d['volume_resolution']['unresolved'],['m.eps'])
        for setting in (dict(volume_iteration='compact'),dict(volume_extrapolate=False)):
            d = self.job(**setting)[0]
            self.assertEqual(d['method'],'volume')
            self.assertAlmostEqual(d['volume_resolution']['index'],np.sqrt(3.5))

    def test_cancel(self):
        np.savez(self.path,**self.axes,eps=np.ones((6,)*3))
        law = GridInput('.',self.path,'eps',None)
        law.evaluator()
        law.cancel = lambda:True
        for f in [law.uniform_scalar,lambda:law.norm_bound([[-.1]*3,[.1]*3])]:
            with self.assertRaises(InterruptedError):
                f()
