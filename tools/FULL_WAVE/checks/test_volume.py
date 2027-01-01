"""Cell integration, convolution parity, constitutive and coordinate invariants."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

import numpy as np
from fullwave import solve
from fullwave.volume import fraction, _static, kernel, Convolution, properties
from fullwave.topology import signed_volume
from orchestration.checks.full_wave.bodies import box, ball_mesh
from .test_regions import divided_box

SIDE = {'*':dict(minus='m', plus='air')}
CUBE = box([-.1]*3,[.1]*3)


class Volume(unittest.TestCase):
    def test_cell_fill(self):
        for t,tol in [(CUBE,1.e-12), (ball_mesh(.1,2),.004)]:
            d = .01
            filled = fraction(t,(20,)*3, np.full(3,-.1),d,3)
            self.assertLess(abs(filled.sum()*d**3/signed_volume(t)-1),tol)
        a = _static(np.array([[0.,0.,0.],[.0,1.,.0],[7.,4.,3.]]))
        np.testing.assert_allclose(a[0],-np.eye(3)/3,atol=1.e-14)
        np.testing.assert_allclose(a[1:].trace(axis1=1,axis2=2),0.,atol=1.e-14)

    def test_free_space_fft(self):
        xyz = np.array([[0,0,0],[0,0,1],[3,2,1],[1,3,0],[2,1,4]])
        diff = xyz[:,None,:]-xyz[None,:,:]
        d,c = kernel(diff.reshape(-1,3), .23)
        d,c = d.reshape(5,5,3,3),c.reshape(5,5,3)
        rng = np.random.default_rng(1326)
        for magnetic in [False,True]:
            conv = Convolution((4,4,5),.23,xyz,magnetic)
            z = rng.normal(size=(5,6))+1j*rng.normal(size=(5,6))
            expected = np.einsum('lkij,ksj->lsi', d,z.reshape(5,2,3)).reshape(5,6)
            if magnetic:
                expected[:,:3] += np.cross(c,z[:,3:]).sum(1)
                expected[:,3:] -= np.cross(c,z[:,:3]).sum(1)
            else:
                z,expected = z[:,:3],expected[:,:3]
            np.testing.assert_allclose(conv.apply(z),expected,atol=1.e-14)

    def test_rotation(self):
        def run(theta, diag):
            return solve(CUBE,[.43],[theta],[18.],blocks=SIDE,materials={'m':dict(
                eps={'diagonal':diag},mu=1.12)},options=dict(volume_cells=6),progress=None).field
        a = run(21.,[2.,2.4,2.1])
        b = run(111.,[2.4,2.,2.1])
        self.assertGreater(abs(a).max(),.001)
        np.testing.assert_allclose(a,b,atol=5e-10)

    def test_spatial(self):
        def run(spec):
            return solve(CUBE,[.4],[0.,30.],[10.],blocks=SIDE,materials={'m':dict(eps=spec)},
                         transmitter=(45.,30.),options=dict(volume_cells=6),progress=None).field
        a = run({'axis':'x','at_m':[-.1,.1],'values':[1.5,2.5]})
        b = run(lambda p, ghz: 2.+5*p[:,0])
        with TemporaryDirectory() as tmp:
            file = Path(tmp)/'mat.npz'
            u = [-.1,.1]
            np.savez(file,x_m=u,y_m=u,z_m=u,eps=np.repeat([1.5,2.5],4).reshape(2,2,2))
            c = run({'grid':str(file)})
        np.testing.assert_allclose(a,b,atol=1.e-12)
        np.testing.assert_allclose(a,c,atol=1.e-12)

    def test_equal_regions(self):
        t, labels, spec = divided_box()
        names = ('a','b','cut')
        opts = dict(volume_cells=7)
        media = dict(left={'eps':2.},right={'eps':2.})
        # Odd count forces partially filled cells on the common plane.
        divided = solve((t,labels,names),[.5],[15.],blocks=dict(zip(names,spec)),progress=None,
                        options=opts,materials=media)
        full = solve(t[:-2],[.5],[15.],blocks={'*':spec[0]},materials={'left':media['left']},
                     options=opts,progress=None)
        np.testing.assert_allclose(divided.field, full.field, atol=2.e-12)

    def test_identical_array_laws(self):
        t, labels, spec = divided_box()
        names = ('a','b','cut')
        args = dict(frequencies=[.5],azimuths=[8.,71.],options=dict(volume_cells=7),
                    transmitter=(41.,29.),progress=None)
        diag = np.array([2.-.05j,2.3,1.8])
        z = dict(diagonal=diag)
        linear = dict(axis='x',at_m=np.array([-.2,.2]),values=np.array([1.9,2.3]))
        for left,right in [(z,dict(diagonal=diag.copy())),(z,dict(tensor=np.diag(diag))),
                           (2.,dict(diagonal=np.full(3,2.))),
                           (linear,dict(axis='x',at_m=[-.2,.2],values=[1.9,2.3]))]:
            media = dict(left=dict(eps=left),right=dict(eps=right))
            if left is not z:
                media['right']['mu'] = 1.
            divided = solve((t,labels,names),blocks=dict(zip(names,spec)),materials=media,**args)
            full = solve(t[:-2],blocks={'*':spec[0]},materials={'left':media['left']},**args)
            np.testing.assert_array_equal(divided.field,full.field)
            self.assertEqual(divided.diagnostics[0]['alerts'],full.diagnostics[0]['alerts'])

    def test_grid_coordinates(self):
        p = np.array([[.02,0.,0.]])
        with TemporaryDirectory() as tmp:
            fn = Path(tmp)/'bad.npz'
            for bad in (np.array([-1.,1.j]),['-1','1'],[0.,True]):
                with self.assertRaisesRegex(ValueError,'coordinates'):
                    properties(dict(axis='x',at_m=bad,values=[2.,3.]),p,.7,tmp,'eps')
            for bad in (np.array([-1.,1.j]),['-1','1'],[False,True]):
                np.savez(fn,x_m=bad,y_m=[-.1,.1],z_m=[-.1,.1],eps=np.ones((2,2,2)))
                with self.assertRaisesRegex(ValueError,'coordinates'):
                    properties(dict(grid=fn.name),p,.7,tmp,'eps')
            np.savez(fn,x_m=[-.1,.1],y_m=[-.1,.1],z_m=[-.1,.1],
                     eps=np.full((2,2,2),'2.5'))
            with self.assertRaisesRegex(ValueError,'numeric'):
                properties(dict(grid=fn.name),p,.7,tmp,'eps')

    def test_refuse(self):
        for spec in [{'diagonal':[1.,1.,[2.,.2]]}, {'diagonal':[1.,-1.,2.]},
                     {'tensor':[[2.,1.,0.],[0.,2.,0.],[0.,0.,3.]]}, 20., {'axis':'x'}]:
            with self.assertRaises(ValueError):
                properties(spec,np.ones((4,3)),.5,'.','eps')
        with self.assertRaisesRegex(ValueError, 'thin direction'):
            solve(CUBE*[1,1,.01],[.5],[0.],blocks=SIDE,materials={'m':{'eps':2.}},
                  options=dict(volume_cells=8),progress=None)
