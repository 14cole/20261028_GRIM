"""Sheet and impedance coupling to volume cells, including contact limits."""
import contextlib
import io
import json
from types import SimpleNamespace
import unittest

import numpy as np
from fullwave import solve
from fullwave.assembly import fluxes
from fullwave.boundary import opaque_maps
from fullwave.hybrid import Skin,coupling
from fullwave.sheet_cells import average
from fullwave.topology import index,prepare_pec
from orchestration.checks.full_wave.bodies import box
from .hybrid_link import direct
from .sheet_volumes import run,shape
from .test_embedded import crossing


class SheetCells(unittest.TestCase):
    def test_magnetic_transfer(self):
        m = prepare_pec(box([-.03,-.035,-.028],[.03,.035,.028]))
        j,b,_ = opaque_maps(fluxes(m)[0],np.ones(len(m.faces)))
        points = np.array([[.045,.008,.012],[.071,.013,-.045],[.085,-.045,-.011]])
        k = 9.3
        ej,hj = direct(m.triangles,j,points,k,44)
        em,hm = direct(m.triangles,b,points,k,44)
        wall = Skin(m,j,.01,k,magnetic=b)
        taps = points,np.arange(len(points)),np.ones(len(points)),0,0
        c,_ = coupling(wall,points,.01,6,1,None,taps)
        e,h = np.split(c.reshape(len(points),6,-1),2,axis=1)
        for value,ref in [(1j*k*e.reshape(9,-1).T,ej+hm),(-1j*k*h.reshape(9,-1).T,hj-em)]:
            self.assertLess(np.linalg.norm(value-ref)/np.linalg.norm(ref),1.e-8)

    def test_cut_average(self):
        # The oblique sheet passes exactly through several Gauss points.
        x = np.array([[-1.,-1.,1.],[1.,1.,1.],[1.,1.,-1.],[-1.,-1.,-1.]])
        m = index(x[[[0,1,2],[0,2,3]]])
        wall = SimpleNamespace(mesh=m,order=2,closed=np.zeros(2,bool),sided=np.zeros(2))
        centers = np.array([[0.,0.,0.],[.2,-.3,0.],[.1,.1,.3]])
        taps,p,w,near,tiny = average(wall,centers,.1,None)
        self.assertEqual(near,2)
        self.assertEqual(tiny,0)
        self.assertEqual(p[0],1)
        self.assertGreater(len(w),17)
        self.assertGreater(np.min(abs(taps[:,0]-taps[:,1])),1.e-7)
        for i,point in enumerate(centers):
            mask = p==i
            self.assertAlmostEqual(w[mask].sum(),1.)
            np.testing.assert_allclose(w[mask]@taps[mask],point,atol=1.e-14)
        with self.assertRaises(InterruptedError):
            average(wall,centers,.1,lambda:True)

    def test_sphere(self):
        for kind in ('film','opaque','embedded'):
            with self.subTest(kind=kind),contextlib.redirect_stdout(io.StringIO()):
                result = run(kind,cells=6,looks=1)
                self.assertIsNotNone(result)
                self.assertLess(result['worst_dB'],1.)
                self.assertLess(result['relative_complex_peak'],.2)

    def test_shields(self):
        opts = dict(minimum=120,volume_cells=6,threads=1)
        def evaluate(obj,data,plan):
            return solve(obj,[.43],[17.],progress=None,options=opts,plan=plan,**data)
        obj,data = shape('film',0.,4.,1.5)
        out = evaluate(obj,data,False)
        ref = solve(obj,[.43],[17.],progress=None,options=dict(minimum=120,threads=1))
        self.assertTrue(out.diagnostics[0]['shielded_bulk'])
        np.testing.assert_allclose(out.field,ref.field,rtol=1.e-12,atol=1.e-14)
        # The inner sheet also excludes any disconnected object it surrounds.
        (tri,tag,names),data = shape('embedded',[0.,0.],1.5,1.)
        small = box([-.018]*3,[.018]*3)
        combined = np.concatenate([tri,small]),np.r_[tag,np.full(len(small),2)],(*names,'inside')
        data['blocks']['inside'] = dict(minus='pec',plus='host')
        d, = evaluate(combined,data,True)
        self.assertTrue(any('1 enclosed' in n for n in d['notes']))
        self.assertNotIn('surface_law',d)
        self.assertEqual(d['method'],'hybrid')

    def test_unreliable_impedance(self):
        cfg = dict(minimum=110,volume_cells=8,threads=1)
        for z in (270j,-135j,dict(diagonal=[20.,25.,270j])):
            obj,data = shape('embedded',z,2.35-.08j,1.15-.04j)
            with self.assertRaisesRegex(ValueError,'Strong reactance'):
                solve(obj,[.68],[0.],plan=True,options=cfg,progress=None,**data)
        obj,data = shape('embedded',300.+25j,5.3-.52j,1.18-.2j)
        with self.assertRaisesRegex(ValueError,'high volume contrast'):
            solve(obj,[.7],[0.],options=dict(cfg,volume_cells=10),progress=None,**data)

    def test_reciprocal_anisotropic(self):
        obj,data = crossing(dict(diagonal=[40,68,93]))
        material = dict(eps=dict(axis='x',at_m=[-.08,.08],values=[1.6,2.1]),
                        mu=dict(diagonal=[1.05,1.12,1.06]))
        data['materials']['d'] = material
        def field(transmit,receive):
            out = solve(obj,[.6],[receive[0]],[receive[1]],transmitter=transmit,progress=None,
                        options=dict(minimum=90,threads=1,volume_cells=6),**data)
            d = out.diagnostics[0]
            json.dumps(d,allow_nan=False)
            self.assertEqual(d['conductor']['fit_points'],0)
            self.assertGreater(d['conductor']['cut_cells'],0)
            self.assertLess(d['relative_residual'],2.1e-7)
            return out.field.reshape(4)
        a,b = (13.,-20.),(83.,26.)
        x,y = field(a,b),field(b,a)
        self.assertGreater(abs(x[2:]).max(),1.e-5)
        self.assertLess(abs(x-y[[0,1,3,2]]).max()/abs(x).max(),2.e-6)


if __name__=='__main__':
    unittest.main()
