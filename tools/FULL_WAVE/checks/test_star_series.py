"""The auxiliary series must resolve normals, phase, loss and polarization."""
from unittest import TestCase

import numpy as np

from .multipoles import Ball,fields
from .star_series import Surface,solve


class Series(TestCase):
    def test_sphere(self):
        shape = Surface()
        az = np.array([0.,-29.,48.,160.])
        el = np.array([23.,-71.,5.,90.])
        for load,tx in [(0.,None),(67.+33j,(60.,13.)),((3.5-.02j,1.14-.09j),None)]:
            with self.subTest(load=load):
                ball = (Ball(shape.center,shape.scale,load) if isinstance(load,tuple)
                        else Ball(shape.center,shape.scale,impedance=load))
                f,d = solve(shape,load,.55,az,el,5,tx=tx)
                y = fields([ball],.55,az,el,degree=7,tx=tx)
                self.assertLess(d['max_trace'],1.e-4)
                np.testing.assert_allclose(f,y,atol=2.e-9*abs(y).max(),rtol=0.)

    def test_metric(self):
        shape = Surface(axes=(1.07,.936,.99),terms=((.19,(1,1,1)),(-.018,(2,1,0))))
        v = np.random.default_rng(311).normal(size=(35,3))
        unit = lambda a:a/np.linalg.norm(a,axis=1,keepdims=True)
        v = unit(v)
        radius,normal,area = shape.boundary(v)
        a = unit(np.cross(v,np.array([.54,.21,.67])))
        b = np.cross(v,a)
        def tangent(w,h=1.e-5):
            return (shape.point(unit(v+h*w))-shape.point(unit(v-h*w)))/(2.*h)
        oriented = np.cross(tangent(a),tangent(b))
        np.testing.assert_allclose(oriented,normal*area[:,None],rtol=1.e-8,atol=2.e-12)
        np.testing.assert_allclose(radius,np.linalg.norm(shape.point(v)-shape.center,axis=1))

    def test_reciprocity(self):
        shape = Surface(axes=(1.02,.973,1.))
        a,b = (17.,44.),(-34.,71.)
        def one(s,r):
            return solve(shape,0.,1.05,np.array([r[0]]),np.array([r[1]]),6,tx=s)[0][0]
        np.testing.assert_allclose(one(a,b),one(b,a)[[0,1,3,2]],atol=5.e-8,rtol=0.)
