import unittest
import contextlib
import io

import numpy as np
from fullwave import solve
from fullwave.regions import junction_fluxes, incidence_sign, prepare_regions, sides
from fullwave.topology import edge_index
from orchestration.checks.full_wave import bodies
from .material_runs import sphere


def divided_box():
    # One internal surface, directed from the left medium to the right.
    left = bodies.box([-.1,-.05,-.05], [0.,.05,.05])
    right = bodies.box([0.,-.05,-.05], [.1,.05,.05])
    i, j = [1,7], [0,6]
    t = np.concatenate([np.delete(left,i,axis=0), np.delete(right,j,axis=0),left[i]])
    labels = np.repeat([0,1,2],[10,10,2])
    spec = [dict(minus='left', plus='air'),dict(minus='right', plus='air'),
            dict(minus='left',plus='right')]
    return t, labels, spec


class Regions(unittest.TestCase):
    def test_identical(self):
        t, labels, spec = divided_box()
        names = ('a','b','cut')
        opts = dict(minimum=90)
        media = dict(left={'eps':2.},right={'eps':2.})
        result = solve((t,labels,names), [.5], [0,27], blocks=dict(zip(names, spec)),
                       materials=media, options=opts, progress=None)
        other = solve(t[:-2], [.5], [0,27], blocks={'*':spec[0]}, materials={'left':{'eps':2.}},
                      options=opts, progress=None)
        np.testing.assert_allclose(result.field, other.field, atol=1.e-12)
        air = solve((t,labels,names), [.5], [0,27], blocks=dict(zip(names, spec)),
                    materials={k:{'eps':1.} for k in media}, options=opts, progress=None)
        np.testing.assert_array_equal(air.field, 0.)

    def test_joint(self):
        t, labels, spec = divided_box()
        m, joint = prepare_regions(t,labels,spec)
        self.assertTrue(joint)
        j, mm = junction_fluxes(m, sides(spec))
        _, order, off = edge_index(m.faces)
        for name in ('air','left','right'):
            sign = np.repeat([incidence_sign(sides(spec)[k], name) for k in m.block], 3)
            for col in (j, mm):
                for i, k in zip(off[:-1],off[1:]):
                    rows = order[i:k]
                    np.testing.assert_array_equal(sign[rows]@col[rows], 0.)
        names = ('a','b','cut')
        f = solve((t,labels,names), [.5], [0,27], blocks=dict(zip(names, spec)), progress=None,
                  materials=dict(left={'eps':2.},right={'eps':3.}), options=dict(minimum=120))
        self.assertTrue(np.isfinite(f.field).all())
        self.assertGreater(abs(f.field).max(), 1.e-5)

    def test_coating_termination(self):
        t = bodies.box([0.]*3,[.1]*3)
        labels = np.zeros(len(t),int)
        labels[[5,11]] = 1
        blocks = {'base':dict(minus='pec',plus='air'),
                  'top':dict(minus='pec',plus='air',layers=[dict(material='d',thickness_m=.01)])}
        f = solve((t, labels, ('base','top')), [1],[0,10], materials={'d':dict(eps=2.)},
                  blocks=blocks, options=dict(minimum=180), progress=None)
        self.assertLess(f.diagnostics[0]['reciprocity_relative_peak'], .002)

    def test_solid(self):
        with contextlib.redirect_stdout(io.StringIO()):
            field, ref = sphere(.76,2.5-.1j,1.,'solid')
        self.assertLess(np.max(abs(field/ref-1)),.08)

    def test_reflected_components(self):
        a = bodies.box([.17,-.05,-.1],[.28,.05,.1])
        t = np.concatenate([a,a*[-1.,1.,1.]])
        args = dict(mesh=t,blocks={'*':dict(minus='d',plus='air')},materials={'d':dict(eps=2.)},
                    azimuths=[0.,89.],frequencies=[.48],progress=None)
        result = solve(**args,options=dict(minimum=300))
        self.assertGreaterEqual(result.diagnostics[0]['sectors'],8)
        self.assertLess(result.diagnostics[0]['interior']['max_field'],.15)
        other = solve(**args,options=dict(minimum=300,symmetry=False))
        self.assertLess(abs(result.field-other.field).max()/abs(other.field).max(),.045)
