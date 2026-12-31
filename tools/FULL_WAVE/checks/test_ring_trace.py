"""Periodic quadrature and a manufactured Fourier field comparison."""
from unittest import TestCase

import numpy as np
from scipy.integrate import quad_vec
from .ring_trace import C,ring_kernel,backscatter
from .reference import ETA
from .sweeps import surface
from orchestration.checks.full_wave import bodies


class MeridianTrace(TestCase):
    def test_principal_reduces_to_scalar(self):
        from .flange import geometry
        from .ring_trace import divide,loads,directional_loads
        g = divide(geometry('both',0.),.01,3)
        def equal(r,z,t,free):
            return (g.z[:,None]*ETA,)*2
        for scalar,principal in zip(loads(g),directional_loads(g,equal)):
            np.testing.assert_allclose(scalar,principal,atol=1.e-13)

    def test_kernels(self):
        r,R = np.array([.06,.04]),np.array([.0601,.07])
        dz,k = np.array([.0003,.025]),23.
        G,c,s,H,dc,ds = ring_kernel(r,R,dz,k,8,40)
        for i in range(len(r)):
            for m in (0,2,7):
                def integrand(phi):
                    co,si = np.cos(phi),np.sin(phi)
                    d = np.sqrt((r[i]-R[i])**2+dz[i]**2+4*r[i]*R[i]*np.sin(phi/2)**2)
                    g = np.exp(-1j*k*d)/(2*np.pi*d)
                    h = -g*(1.+1j*k*d)/(d*d)
                    a,b = np.cos(m*phi),1j*np.sin(m*phi)
                    return np.array([a*g,a*co*g,b*si*g,a*h,a*(co-1.)*h,b*si*h])
                ref,_ = quad_vec(integrand,0.,np.pi,epsabs=1.e-12,epsrel=1.e-13)
                values = [v[m,i] for v in (G,c,s,H,dc,ds)]
                np.testing.assert_allclose(values,ref,atol=1.e-9,rtol=1.e-9)

    def test_sphere(self):
        p = np.linspace(0.,np.pi,17)
        profile = .1*np.stack([np.sin(p),np.cos(p)],axis=-1)
        profile[[0,-1],0] = 0.
        ghz = 1.2
        for z in (0.,70.+35j):
            obj = [(2,int(bool(z)),0,0,profile)],{},{1:z}
            exact = .1*surface(np.array([2.e8*np.pi*ghz/C]),z/ETA)[0] if z else bodies.ball_field(.1,ghz)
            result,d = backscatter(obj,ghz,[0.,31.,90.,127.],per_wave=12,grading=0,modes=9,
                                   order=4,near=7,angular=20)
            self.assertLess(d['last_relative'],1.e-6)
            self.assertLess(d['relative_residual'],1.e-10)
            self.assertLess(np.max(abs(result/exact-1.)),.06)
