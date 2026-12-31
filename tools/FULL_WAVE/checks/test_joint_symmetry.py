"""Projection of seam and material cycles versus all physical test rows."""
import unittest
import numpy as np

from fullwave import Options
from fullwave.assembly import waves
from fullwave.files import frame
from fullwave.direct import solve_blocks
from fullwave.solver import _input,_model,_preflight
from fullwave.symmetry import sectors,Symmetry
from orchestration.checks.full_wave import bodies
from .test_regions import divided_box


class JointSymmetry(unittest.TestCase):
    def compare(self,obj,blocks,materials,expected):
        opts = Options(minimum=60,fit=False)
        sc = _model(*_input(obj,'m'),blocks,materials,'.',opts,None,.4)
        p = _preflight(sc,.4,6,opts,None,None)
        self.assertEqual(p.symmetry.order,expected)
        self.assertGreater(len(p.blocks),1)
        r,pol = frame([18.,27.,63.,98.,146.,210.],[5.,90.,23.,-11.,18.,-23.])
        rhs,w = waves(p.mesh,p.electric,p.k,r,pol,magnetic=p.magnetic)
        entire = sectors(p.mesh,Symmetry(np.zeros(3)),p.electric,None)
        def run(parts):
            return solve_blocks(p.operator,parts,rhs,w,threads=2)
        np.testing.assert_allclose(run(p.blocks),run(entire),rtol=5.e-9,atol=2.e-12)
        return p

    def test_square(self):
        t = bodies.box([0.,0.,0.],[.12,.12,.01])[[5,11]]
        self.compare(t,{'*':dict(sheet=[40,33])},{},8)

    def test_seam(self):
        t = bodies.box([-.1]*3,[.1]*3)
        fin = bodies.box([0.,-.06,.075],[.17,.06,.2])[[0,6]]
        obj = (np.vstack([t,fin]),np.repeat([0,1],[12,2]),('base','fin'))
        blocks = dict(base=dict(minus='pec',plus='air'),fin=dict(sheet=0.))
        p = self.compare(obj,blocks,{},2)
        self.assertEqual(p.symmetry.axes,(1,))

    def test_transmission(self):
        for other in ('pec','right'):
            t,b,spec = divided_box()
            spec[1]['minus'] = spec[2]['plus'] = other
            names = ('a','b','cut')
            media = dict(left=dict(eps=[2.2,-.05],mu=1.1),right=dict(eps=1.8))
            self.compare((t,b,names),dict(zip(names,spec)),media,8)
