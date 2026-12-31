"""Electric jumps inside one medium, across contacts and beside dielectric walls."""
import contextlib
import io
import unittest

import numpy as np
from fullwave import Options,solve
from fullwave.solver import _input,_model,_preflight
from fullwave.topology import edge_index
from fullwave.materials import ETA0
from orchestration.checks.full_wave import bodies
from . import embedded,screen_runs
from .test_regions import divided_box


def crossing(z):
    box = bodies.box([-.08,-.06,-.05],[.08,.06,.05])
    def sheet(x0,x1):
        corners = np.array([[x0,0.,-.03],[x0,0.,.03],[x1,0.,.03],[x1,0.,-.03]])
        return corners[[[0,1,2],[0,2,3]]]
    mesh = (np.concatenate([box,sheet(0.,.08),sheet(.08,.12)]),
            np.repeat([0,1,2],[12,2,2]),('box','inside','outside'))
    data = dict(blocks=dict(box=dict(minus='d',plus='air'),
                            inside=dict(minus='d',plus='d',sheet=z),outside=dict(sheet=z)),
                materials=dict(d=dict(eps=2.7,mu=1.2)))
    return mesh,data


def prepare(mesh,data):
    opts = Options(minimum=125,fit=False,align=False)
    scene = _model(*_input(mesh,'m'),data['blocks'],data['materials'],'.',opts,None,.4)
    return _preflight(scene,.4,1,opts,None,None)


class Embedded(unittest.TestCase):
    def test_radial_limits(self):
        x = np.array([.7,1.9,3.2])
        for z in (0.,(120.+57j)/ETA0):
            # At the outer boundary this is the ordinary interface film.
            f = embedded.reference(x,2.35-.08j,1.15-.04j,z,1.)
            g = screen_runs.screen_sphere(x,2.35-.08j,1.15-.04j,z)
            np.testing.assert_allclose(f,g,atol=1.e-12)
            # If all materials are air only the smaller sphere remains.
            f = embedded.reference(x,1.,1.,z,.7)
            g = .7*screen_runs.screen_sphere(.7*x,1.,1.,z)
            np.testing.assert_allclose(f,g,atol=1.e-12)

    def test_sphere(self):
        with contextlib.redirect_stdout(io.StringIO()):
            result = embedded.trial(170.+55j,minimum=320)
        self.assertLess(result['relative_complex_peak'],.04)
        self.assertLess(result['worst_dB'],.35)

    def test_reactive_default(self):
        mesh,data = embedded.sphere(270j,2.35-.08j,1.15-.04j)
        def trial(**opts):
            return solve(mesh,[.68],[0.],progress=None,options=dict(threads=1,**opts),
                         plan=True,**data)
        first,second = trial(verify=True)
        self.assertEqual(first['reactive_minimum'],4800)
        manual, = trial(minimum=4800)
        self.assertEqual(manual['dof'],first['dof'])
        self.assertEqual(manual['target_m'],first['target_m'])
        self.assertGreater(second['dof'],first['dof'])
        self.assertLess(second['target_m'],first['target_m'])
        coarse, = trial(minimum=600)
        self.assertNotIn('reactive_minimum',coarse)
        self.assertLess(coarse['dof'],first['dof'])

    def test_same_host_and_film(self):
        t,labels,spec = divided_box()
        spec[2].update(sheet=80.)
        spec[0].update(sheet=55.)
        names = ('left','right','cut')
        options = dict(minimum=120,fit=False,align=False,threads=1)
        def run():
            return solve((t,labels,names),[.5],[12.,127.],materials={k:dict(eps=2.) for k in names[:2]},
                         blocks=dict(zip(names,spec)),progress=None,options=options)
        ordinary = run()
        spec[2]['sheet'] = dict(diagonal=[80.]*3)
        spec[0]['sheet'] = dict(diagonal=[55.]*3)
        tensor = run()
        np.testing.assert_allclose(ordinary.field,tensor.field,rtol=1.e-8,atol=1.e-11)

    def test_crossing(self):
        for z in (0.,120.):
            p = prepare(*crossing(z))
            self.assertTrue(any('enclosing material' in m for m in p.mesh.notes))
            _,order,off = edge_index(p.mesh.faces)
            seam = np.diff(off)==4
            self.assertTrue(np.any(seam))
            for op in p.operator.ops:
                ej,mm = np.split(op.map.toarray(),2)
                for a in (ej,mm):
                    np.testing.assert_array_equal(np.add.reduceat(a[order],off[:-1],axis=0),0.)
                self.assertFalse(mm[np.repeat(p.mesh.block!=0,3)].any())
                self.assertEqual(bool(mm[order[off[:-1][seam,None]+np.arange(4)]].any()),z!=0.)

    def test_wrong_host(self):
        mesh,data = crossing(60.)
        data['blocks']['outside'] = data['blocks']['inside']
        with self.assertRaisesRegex(ValueError,'declared host'):
            prepare(mesh,data)
        mesh,data = crossing(60.)
        data['blocks']['inside'] = dict(sheet=60.)
        with self.assertRaisesRegex(ValueError,'declared host'):
            prepare(mesh,data)


if __name__=='__main__':
    unittest.main()
