"""Compare all rows, all reflected lifts and fields with an explicitly condensed shell."""
import unittest
from unittest.mock import patch

import numpy as np

from fullwave import direct,solver
from fullwave.symmetry import Symmetry
from fullwave.topology import index
from orchestration.checks.full_wave.bodies import ball_mesh,box
from . import prisms,prism_sparse
from .coated_suite import model


class SparseSkin(unittest.TestCase):
    def test_two_materials(self):
        m = index(ball_mesh(.075,0))
        a = m.points
        dom = prisms.shell([a,1.07*a,1.19*a],m.faces)
        media = [(2.45-.1j,1.1),(2.-.03j,1.-.02j)]
        k = 18.
        az = [7.,38.,147.]
        el = [6.,-14.,70.]
        sym = Symmetry(np.zeros(3),(0,1,2))
        args,stats = prism_sparse.system(dom,sym,k,media,high=True)
        op,j,u,groups = args
        op.ops[0].reciprocal()
        z = op.submatrix(np.arange(op.size))
        self.assertEqual(stats['dof'],len(z))
        self.assertEqual(len(groups),sym.order)
        self.assertEqual(len(op.locations),len(z))
        np.testing.assert_allclose(z,z.T,rtol=1.e-10,atol=1.e-11)
        with patch.object(direct,'support_points',lambda x:x.locations):
            sectors = direct.assemble(op,groups,1,None,direct.Stats())
        for g,local in zip(groups,sectors):
            for q in g.lifts:
                np.testing.assert_allclose(z@q,q@local,rtol=1.e-9,atol=2.e-11)
        for tx in (None,(14.,-18.)):
            y,x,b = prisms.trace(z,dom.boundary,j,u,k,az,el,tx,1)
            alt,d = prisms.solve(dom,k,media,az,el,tx=tx,threads=1)
            np.testing.assert_allclose(z@x,b,atol=2.e-12)
            np.testing.assert_allclose(y,alt,rtol=1.e-11,atol=2.e-12)
            self.assertEqual(d['dof'],len(z))

    def test_bonded_box(self):
        t = box([-.05]*3,[.05]*3)
        values = []
        log = []
        with prism_sparse.active(1,log):
            for sym in (False,True):
                cfg = dict(algorithm='dense',minimum=64,quality='survey',symmetry=sym,threads=1)
                out = solver.solve(t,[.75],[21.,40.],**model('layer'),options=cfg,progress=None)
                values.append(out.field)
                self.assertLess(out.diagnostics[0]['relative_residual'],1.e-10)
        self.assertEqual(log[0]['dof'],log[1]['dof'])
        self.assertGreater(len(log[1]['sector_sizes']),4)
        np.testing.assert_allclose(*values,rtol=1.e-8,atol=1.e-11)

    def test_incomplete(self):
        m = index(ball_mesh(.075,0))
        with self.assertRaisesRegex(ValueError,'complete'):
            prism_sparse.traces(m,[('pec','air')],{},1)
