"""Adversarial sampled media, field continuity and tensor-product integration."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.interpolate import make_interp_spline

from fullwave import solve,subcell
from fullwave.grid_data import GridInput
from orchestration.checks.full_wave.bodies import box
from .subcell import model,G,SIDE


def quadrature(x,t,n):
    """Hold E tangent and D normal fixed. Integrate E and D separately."""
    s,w = np.polynomial.legendre.leggauss(32)
    e,d = np.zeros((2,3,3),complex)
    for i,h in enumerate(np.diff(x)):
        for q,weight in zip(.5*(s+1),.5*h*w):
            law = (1.-q)*t[i]+q*t[i+1]
            a = np.eye(3,dtype=complex)
            a[n] = law[n]
            local = np.linalg.inv(a)
            e += weight*local
            d += weight*(law@local)
    return d@np.linalg.inv(e)


def average(x,p,d):
    b = make_interp_spline(x,np.eye(len(x)),k=1)
    return np.stack([b.integrate(c-.5*d,c+.5*d)/d for c in p])


class Subcell(unittest.TestCase):
    def test_tensor_continuity(self):
        rng = np.random.default_rng(723)
        x = np.array([.2,.27,.31,.41,.55,1.04])
        r = rng.normal(size=(len(x),3,3))
        t = np.eye(3)+(.3-.07j)*(r@r.transpose(0,2,1))
        t[2] = t[1]+1.e-10*np.eye(3)
        t[4,0,0] = t[3,0,0]
        for n in range(3):
            result = subcell.laminate(x,t,n)
            np.testing.assert_allclose(result,quadrature(x,t,n),atol=2.e-13,rtol=5.e-13)
            np.testing.assert_array_equal(result,result.T)

    def test_step(self):
        x = np.array([0.,.35,.35+1.e-13,1.])
        for axis in range(3):
            a,b = 1.3-.3j,4.-.1j
            t = subcell.laminate(x,np.array([a,a,b,b]),axis)
            ideal = np.eye(3)*(.35*a+.65*b)
            ideal[axis,axis] = 1./(.35/a+.65/b)
            np.testing.assert_allclose(t,ideal,rtol=0.,atol=5.e-13)
        with self.assertRaisesRegex(ValueError,'too close to zero'):
            subcell.laminate(x,np.array([1.,1.e-14,1.,1.]),0)

    def test_linear_redundant_knots(self):
        x = np.linspace(-1.,1.,33)
        p = np.array([[0.,.1,.3],[0.,.2,-.4]])
        bounds = (-np.ones(3),np.ones(3))
        spec = dict(axis='y',at_m=x,values=2.+x)
        t = subcell.table(spec,p,.5,bounds,None,'m','eps',None)
        np.testing.assert_allclose(t,(2.+p[:,1,None,None])*np.eye(3),atol=1.e-14,rtol=0.)
        with self.assertRaises(InterruptedError):
            subcell.table(spec,p,.5,bounds,None,'m','eps',lambda:True)
        spec['values'][0] = -1.
        with self.assertRaisesRegex(ValueError,'positive real'):
            subcell.table(spec,p,.5,bounds,None,'m','eps',None)

    def test_long_clipped_laminate(self):
        x = np.linspace(-1.,1.,17344)
        u = 1.5+.2*np.cos(7*x)
        t = subcell.laminate(x,u,2,interval=(3,15001,x[3],x[15001]))
        q = subcell.laminate(x[3:15002],u[3:15002],2)
        np.testing.assert_allclose(t,q,atol=1.e-15)
        calls = []
        def stop():
            calls.append(1)
            return len(calls)==3
        with self.assertRaises(InterruptedError):
            subcell.laminate(x,u,2,stop)

    def test_mixed_grid_averages(self):
        rng = np.random.default_rng(60)
        axes = [np.sort(np.r_[-1.,rng.uniform(-.9,.9,n),1.]) for n in [22,26,24]]
        data = 2.+rng.random(tuple(map(len,axes)))
        p = np.array([[0.,0.,0.],[.1,-.1,.1],[-.05,-.1,-.1]])
        # Use many knots in each cell. The first average crosses work chunks.
        d = 1.8
        weights = [average(x,q,d) for x,q in zip(axes,p.T)]
        truth = np.einsum('pi,pj,pk,ijk->p',*weights,data,optimize=True)
        bounds = (-np.ones(3),np.ones(3))
        with TemporaryDirectory() as tmp:
            file = Path(tmp)/'mixed.npz'
            for a in (data,np.asfortranarray(data[...,None,None]*np.eye(3))):
                np.savez_compressed(file,x_m=axes[0],y_m=axes[1],z_m=axes[2],mu=a)
                grid = GridInput(tmp,file.name,'mu',None)
                info = dict(alerts=[])
                t = subcell.table(dict(grid=grid),p,d,bounds,info,'m','mu',None)
                self.assertEqual(info['volume_sampling'][0]['integrated'],3)
                self.assertIsNone(grid.volume_axis)
                np.testing.assert_allclose(t,truth[:,None,None]*np.eye(3),rtol=3.e-13)
                with self.assertRaisesRegex(ValueError,'cover'):
                    subcell.table(dict(grid=grid),p+2.,d,bounds,None,'m','mu',None)
                with self.assertRaises(InterruptedError):
                    subcell.table(dict(grid=grid),p,d,bounds,None,'m','mu',lambda:True)

    def test_mixed_narrow_spike(self):
        x = [-1.,-.1,0.,.1,1.]
        p = np.array([[.25,.25,0.],[-.25,.25,0.]])
        data = np.ones((len(x),len(x),1),complex)
        data[2,2,0] = 4.
        bounds = (-np.ones(3),np.ones(3))
        with TemporaryDirectory() as tmp:
            file = Path(tmp)/'spike.npz'
            np.savez(file,x_m=x,y_m=x,z_m=[0.],eps=data)
            info = dict(alerts=[])
            t = subcell.table({'grid':file},p,.5,bounds,info,'m','eps',None)
            np.testing.assert_allclose(t[:,1,1],1.+3.*.1**2)
            self.assertTrue(info['alerts'])
            data[2,2,0] = 2.+.1j
            np.savez(file,x_m=x,y_m=x,z_m=[0.],eps=data)
            with self.assertRaisesRegex(ValueError,'Active'):
                subcell.table({'grid':file},p,.5,bounds,info,'m','eps',None)

    def test_disappearing_slab(self):
        cube = box([-.05]*3,[.05]*3)
        with TemporaryDirectory() as tmp:
            def run(source):
                return solve(cube,[G],[17.],[21.],blocks=SIDE,materials={'model':model('both',source,tmp)},
                             options=dict(verify=True,volume_cells=6,volume_extrapolate=False),
                             progress=None)
            a = run('axis')
            b = run('npz')
            self.assertGreater(abs(a.field).max(),1.e-4)
            np.testing.assert_allclose(a.field,b.field,atol=1.e-13,rtol=0.)
            for r in a,b:
                for info in r.diagnostics[0],r.diagnostics[0]['coarser']:
                    self.assertEqual(len(info['volume_sampling']),2)
                    for item in info['volume_sampling']:
                        self.assertEqual(item['axis'],'z')
                        self.assertGreater(item['corrected'],0)
                    self.assertTrue(any('varies within' in w for w in info['alerts']))
            c = run('call')
            np.testing.assert_allclose(a.field,c.field,atol=1.e-10,rtol=0.)
            for record in c.diagnostics[0]['volume_sampling']:
                self.assertEqual(record['method'],'sampled laminate')
            air = solve(cube,[G],[17.],[21.],blocks=SIDE,materials={'model':{'eps':lambda p,g:1.}},
                        options=dict(verify=True,volume_cells=6,volume_extrapolate=False),
                        progress=None)
            self.assertTrue(any('equals air' in w for w in air.diagnostics[0]['alerts']))
            self.assertTrue(any('zero contrast' in w for w in air.diagnostics[0]['alerts']))


    def test_callable_limits(self):
        p = np.array(np.meshgrid(*[[-.5,.5]]*3)).reshape(3,-1).T
        b = -np.ones(3),np.ones(3)
        info = dict(alerts=[])
        def evaluate(law,stop=None):
            return subcell.probe(law,p,1.,b,.5,'.',info,'m','eps',stop)
        def many(x,g):
            return 2.+x[:,0]**2+x[:,1]**2
        def edge(x,g):
            return 2.+x[:,0]**2+(x[:,1]**2-.25)*(.25-x[:,0]**2)
        def gain(x,g):
            return 2.+np.where(abs(x[:,0])<.1,1j,0.)
        t = evaluate(many)
        np.testing.assert_allclose(t[:,0,0],2.5)
        self.assertIn('multiple directions',info['alerts'][-1])
        evaluate(edge)
        self.assertIn('transversely',info['alerts'][-1])
        with self.assertRaisesRegex(ValueError,'Active'):
            evaluate(gain)
        with self.assertRaises(InterruptedError):
            evaluate(many,lambda:True)

    def test_callable_rotations(self):
        p = np.array(np.meshgrid(*[[-.5,.5]]*3)).reshape(3,-1).T
        bounds = -np.ones(3),np.ones(3)
        for axis in range(3):
            def layer(x,g):
                return np.where((x[:,axis]>.23)&(x[:,axis]<.43),2.-.1j,1.)
            info = dict(alerts=[])
            result = subcell.probe(layer,p,1.,bounds,.7,'.',info,'m','eps',None)
            self.assertEqual(info['volume_sampling'][0]['axis'],'xyz'[axis])
            expected = np.eye(3)*(1.2-.02j)
            expected[axis,axis] = 1./(.8+.2/(2.-.1j))
            for x,t in zip(p,result):
                np.testing.assert_allclose(t,expected if x[axis]>0 else np.eye(3),atol=1.e-8)

