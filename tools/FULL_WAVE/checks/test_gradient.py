"""Checks for the experimental thickness spaces and the independent slanted transfer."""
import unittest

import numpy as np

from fullwave import prisms,direct
from fullwave.symmetry import Symmetry
from fullwave.topology import index
from orchestration.checks.full_wave.bodies import ball_mesh
from . import gradient_stack as stack
from .gradient_prism import element,options,EXTRA
from .plane_prism import STACKS,reflection,cell
from .sheared import parallel,quadratic


class Gradient(unittest.TestCase):
    def test_identity(self):
        k = 2.*np.pi
        theta = np.zeros(2)
        for key in ('thin','matched','air'):
            d = STACKS[key]
            for n in (1,3):
                target = reflection(k,d,theta,n)[0,0]
                for method in ('linear',*EXTRA):
                    for s in (0.,5.25):
                        cfg = {} if method=='linear' else options(method)
                        x,r = cell(k,d,theta,np.array([0.,90.]),.047,n,shear=s,**cfg)
                        a,b = target,target
                        if method=='quadratic':
                            a,b = quadratic(k,d,n,0.),quadratic(k,d,n,s)
                        if method=='linear':
                            b = parallel(k,d,n,s)
                        np.testing.assert_allclose(x,[np.diag([a,b]),np.diag([b,a])],atol=1.e-9)
                        self.assertLess(r,1.e-8)

    def test_cell(self):
        bottom = np.array([[[0.,0.,0.],[1.,0.,0.],[.3,1.,0.]]])
        top = bottom+np.array([[[.14,0.,.2],[.47,.05,.1],[.2,.07,.16]]])
        args = (bottom,top,7.,3.-.1j,1.2-.11j,4)
        old = prisms.element(*args)
        for method in EXTRA:
            a,v,m = element(*args,method=method)
            np.testing.assert_allclose(a[:,:9,:9],old[0],atol=1.e-12)
            self.assertAlmostEqual(v,old[1])
            self.assertAlmostEqual(m,old[2])
            np.testing.assert_allclose(a,a.transpose(0,2,1),atol=1.e-12)
            self.assertTrue(np.all(np.linalg.eigvalsh(a.imag)>0.))
            if method!='normal':
                curl = element(bottom,top,0.,1.,1.,3,method=method)[0]
                np.testing.assert_allclose(curl[:,9:12],0.,atol=1.e-14)

    def test_complete_system(self):
        m = index(ball_mesh(.08,0))
        x = m.points
        dom = prisms.shell([x,1.03*x,1.07*x],m.faces)
        props = [(2.-.12j,1.11),(3.2-.13j,1.21-.02j)]
        k = 17.
        sym = Symmetry(np.zeros(3),(0,1,2))
        old = prisms.assemble(dom,k,props)[0].toarray()
        for method in EXTRA:
            new = stack.Shell(dom,method)
            a = stack.assemble(new,k,props)[0].toarray()
            np.testing.assert_allclose(a[:len(old),:len(old)],old,atol=1.e-11)
            with stack.use(method):
                (op,j,u,groups),stats = prisms.system(dom,sym,k,props,False)
            op.ops[0].reciprocal()
            z = op.submatrix(np.arange(op.size))
            self.assertEqual(z.shape,(new.unknowns+dom.m,)*2)
            self.assertEqual(stats['dof'],len(z))
            self.assertEqual(len(op.locations),len(z))
            for side in (j,u):
                self.assertEqual(side[:,2*dom.m:].nnz,0)
            sectors = direct.assemble(op,groups,1,None,direct.Stats())
            for g,local in zip(groups,sectors):
                for q in g.lifts:
                    np.testing.assert_allclose(z@q,q@local,rtol=1.e-9,atol=2.e-10)
