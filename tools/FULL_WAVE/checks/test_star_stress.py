"""Rotation polarization law, principal curvatures and Maxwell stress."""
from unittest import TestCase

import numpy as np

from .star_cases import AXES
from .star_series import Surface,quadrature,solve
from .star_stress import AZ,EL,curvature,probe,rotate


class Rotation(TestCase):
    def test_sphere(self):
        shape = Surface()
        v = quadrature(7)[0]
        shear = curvature(shape,v)
        # Only the tangential part of the contraction vanishes on a sphere.
        p = np.eye(3)-v[:,:,None]*v[:,None,:]
        np.testing.assert_allclose(p@shear@p,0.,atol=1.e-7)
        np.testing.assert_allclose(shear@v[:,:,None],-2*v[:,:,None]/shape.scale,atol=1.e-7)

    def test_polarization(self):
        f = np.random.default_rng(55).normal(size=(7,4))
        a = f[:,[0,2,3,1]].reshape(-1,2,2)
        d = np.array([[0.,1.],[-1.,0.]])
        slope = d.T@a+a@d
        np.testing.assert_allclose(rotate(f),slope[:,[0,1,0,1],[0,1,1,0]])

    def test_boundary(self):
        result = {}
        def save(*args):
            result.update(probe(AXES,121.+32j,6,*args))
        f,_ = solve(AXES,121.+32j,1.,AZ,EL,6,probe=save)
        slope = rotate(f)
        peak = abs(slope).max()
        self.assertLess(abs(slope-result['torque']).max(),.01*peak)
        self.assertLess(abs(slope-result['rotation']).max(),.01*peak)
        self.assertGreater(abs(slope-result['rotation_flat']).max(),.025*peak)
