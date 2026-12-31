"""Analytic and invariance tests for the independent volume controls."""
import unittest
import numpy as np
from .tensor_reference import fields,PROFILES,Profile,coefficients,mapping,R,pattern
from .equations import transmission
from orchestration.checks.full_wave.bodies import C0,ball_field


class Reference(unittest.TestCase):
    def test_regular(self):
        for key in ['constant','air']:
            for x in [.71,1.48,2.32]:
                a = coefficients(PROFILES[key],x,analytic=True)
                b = coefficients(PROFILES[key],x)
                np.testing.assert_allclose(b,a,atol=3.e-11)
        for key in ['radial','contrast']:
            slow = coefficients(PROFILES[key],2.3,tolerance=1.e-12,degree=24)
            ordinary = coefficients(PROFILES[key],2.3,tolerance=1.e-9,degree=16)
            np.testing.assert_allclose(ordinary,np.array(slow)[:,:16],atol=1.e-8)

    def test_backscatter(self):
        for ghz in [.34,.78,1.23]:
            k = 2*np.pi*ghz*1.e9/C0
            az,el = [31.,178.],[-16.,90.]
            data = dict(center=np.zeros(3))
            f = fields('air',ghz,az,el,metal=True,**data)
            np.testing.assert_allclose(f[:,:2],ball_field(R,ghz),atol=1.e-12)
            np.testing.assert_allclose(f[:,2:],0.,atol=1.e-13)
            spec = PROFILES['constant']
            g = fields('constant',ghz,az,el,**data)
            exact = transmission(np.array([R*k]),spec.eps[0],spec.mu[0],'exact')[0][0]*R
            np.testing.assert_allclose(g[:,:2],exact,atol=3.e-11)
            np.testing.assert_allclose(g[:,2:],0.,atol=1.e-13)

    def test_reciprocal(self):
        a,b = (32.,-15.),(-73.,29.)
        for key in ['constant','radial','contrast']:
            def solve(rx,tx):
                return fields(key,.69,[rx[0]],[rx[1]],tx)[0]
            np.testing.assert_allclose(solve(a,b),solve(b,a)[[0,1,3,2]],atol=1.e-13)
            np.testing.assert_allclose(solve(a,a),fields(key,.69,[a[0]],[a[1]])[0],atol=1.e-13)

    def test_optical_theorem(self):
        profile = Profile((2.17,.21,-.37),(1.11,-.06,.18))
        k = 21.
        coeff = coefficients(profile,k*R)
        mu,w = np.polynomial.legendre.leggauss(30)
        def evaluate(z):
            return pattern(coeff,k,np.zeros(len(z)),np.degrees(np.arcsin(z)),
                           (0.,90.),np.zeros(3))
        g = evaluate(mu)
        radiated = np.pi*w@(abs(g[:,:2])**2).sum(1)
        extinction = -4*np.pi/k*evaluate([-1.])[0,1].imag
        self.assertGreater(extinction,0.)
        np.testing.assert_allclose(radiated,extinction,rtol=1.e-11)

    def test_map(self):
        u = np.random.default_rng(95).normal(size=(50,3))
        u /= np.linalg.norm(u,axis=1)[:,None]
        for name in ('none','linear','smooth'):
            np.testing.assert_allclose(mapping(u,name)[0],u,atol=1.e-14)
            p = u*.61
            e = 1.e-5
            j = np.stack([(mapping(p+e*axis,name)[0]-mapping(p-e*axis,name)[0])/(2*e)
                          for axis in np.eye(3)],axis=2)
            _,det,inv = mapping(p,name)
            np.testing.assert_allclose(np.linalg.inv(j),inv,atol=1.e-10)
            np.testing.assert_allclose(np.linalg.det(j),det,atol=1.e-10)
