"""Normal displacement moments and exact limiting cases."""
from unittest import TestCase
import numpy as np

from fullwave.assembly import quadrature
from fullwave.topology import normals
from .radius_motion import weighted
from .traction import forms
from .translation_test import gram


class Radial(TestCase):
    def test_constant(self):
        t = np.random.default_rng(17).normal(size=(5,3,3))
        k = 22.5
        active = np.array([1,0,1,1,0],bool)
        eps = 3.4-.28j*np.ones(len(t))
        mu = 1.1-.05j*np.ones(len(t))
        medium = active,eps,mu
        normal = normals(t)
        _,pe,pm,_,_ = forms(t,k,normal,medium)
        for order in ['three','twelve']:
            rule = quadrature(order)
            y = np.ones((len(t),len(rule)))
            a,b = weighted(t,k,rule,dict(trial=y),medium)
            np.testing.assert_allclose(a['trial'],pe,atol=3.e-11)
            np.testing.assert_allclose(b['trial'],pm,atol=3.e-11)
            a,b = weighted(t,k,rule,dict(trial=-2.*y),None)
            np.testing.assert_allclose(a['trial'],-2.*gram(t,k),atol=3.e-11)
            np.testing.assert_allclose(b['trial'],2.*gram(t,k),atol=3.e-11)

    def test_internal_cut(self):
        t = np.eye(3)[None]
        rule = quadrature('seven')
        load = np.arange(7,dtype=float)[None]
        air = np.ones(1)
        a,b = weighted(t,70.,rule,dict(load=load),(air>0,air,air))
        np.testing.assert_array_equal(a['load'],0.)
        np.testing.assert_array_equal(b['load'],0.)
