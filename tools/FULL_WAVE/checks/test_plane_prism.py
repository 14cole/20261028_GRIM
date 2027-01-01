"""Plane-wave transfer controls independent of the exterior integral equations."""
from unittest import TestCase

import numpy as np

from .plane_prism import reflection,cell,STACKS


class Planar(TestCase):
    def test_empty_and_split(self):
        k,d = 31.,.046
        theta = np.linspace(0,87,17)
        line = reflection(k,[(d,1.,1.)],theta)
        air = -np.exp(-2j*k*d*np.cos(np.deg2rad(theta)))
        for i in (0,1):
            np.testing.assert_allclose(line[:,i],air,atol=1.e-12)
        a = d,2.41-.1j,1.27-.02j
        halves = [(a[0]*.5,*a[1:])]*2
        for n in (0,1,2):
            np.testing.assert_allclose(reflection(k,[a],theta,2*n),
                                       reflection(k,halves,theta,n),atol=1.e-12)

    def test_normal(self):
        theta = np.zeros(5)
        phi = np.array([0.,16.,31.,89.,126.])
        for name in ('matched','magnetic','resonant'):
            for n in (1,3):
                m,r = cell(2.*np.pi,STACKS[name],theta,phi,.057,n)
                a = reflection(2.*np.pi,STACKS[name],theta,n)
                np.testing.assert_allclose(m,a[:,:,None]*np.eye(2),atol=1.e-11)
                self.assertLess(r,1.e-9)

    def test_grazing_and_passivity(self):
        k = 2.*np.pi
        theta = np.array([0.,40.,45.,64.,82.])
        phi = np.array([0.,30.,61.,97.,157.])
        for layers in (STACKS['air'],[(.04,.5,1.)],STACKS['thick'],STACKS['matched']):
            errors = []
            control = reflection(k,layers,theta,2)[:,:,None]*np.eye(2)
            for h in (.045,.015,.005):
                matrix,r = cell(k,layers,theta,phi,h,2)
                errors.append(abs(matrix-control).max())
                s = np.linalg.svd(matrix,compute_uv=False)
                self.assertLess(s.max(),1.+1.e-10)
                if all(not e.imag and not u.imag for _,e,u in layers):
                    np.testing.assert_allclose(s,1.,atol=1.e-11)
                self.assertLess(r,1.e-9)
            self.assertLess(errors[2],errors[1]*.15)
            self.assertLess(errors[1],errors[0]*.15)
        self.assertTrue(np.isfinite(reflection(k,[(10.,7.-1.e6j,1.)],theta)).all())

    def test_resonance(self):
        # One exact quarter-wave coating at normal incidence.
        layer = [(.0625,16.,1.)]
        np.testing.assert_allclose(reflection(2.*np.pi,layer,[0.]),1.,atol=1.e-13)
        err = [abs(reflection(2.*np.pi,layer,[0.],n)-1.).max() for n in (1,4,16)]
        self.assertGreater(err[0],.5)
        self.assertLess(err[2],.02*err[0])
