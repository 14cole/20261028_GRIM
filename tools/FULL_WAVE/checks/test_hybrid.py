"""Coupled conductor and tensor volumes with independent radiation checks."""
import unittest
import numpy as np
from scipy.sparse import csr_matrix

from fullwave import solve
from fullwave.assembly import fluxes
from fullwave.interior import field_matrix
from fullwave.topology import prepare_pec
from orchestration.checks.full_wave.bodies import ball_mesh,box
from .hybrid_link import direct
from .sweeps import exact


class Hybrid(unittest.TestCase):
    def test_reaction(self):
        m = prepare_pec(box([-.03,-.035,-.028],[.03,.035,.028]))
        j = fluxes(m)[0]
        points = np.array([[.045,.008,.012],[.071,.013,-.045],[-.31,-.04,-.11]])
        k = 9.3
        ep,mq = direct(m.triangles,j,points,k,42)
        e = field_matrix(m,j,None,k,points)
        h = field_matrix(m,csr_matrix(j.shape),-j,k,points)
        for value,ref in [(1j*k*e.T,ep),(-1j*k*h.T,mq)]:
            self.assertLess(np.linalg.norm(value[:,:6]-ref[:,:6])/np.linalg.norm(ref[:,:6]),1.e-8)
            self.assertLess(np.linalg.norm(value[:,6:]-ref[:,6:])/np.linalg.norm(ref[:,6:]),2.e-6)

    def test_shell(self):
        eps,mu = 1.65-.01j,1.19-.003j
        t = ball_mesh(.1,2)
        shape = np.concatenate([t,.6*t]),np.repeat([0,1],len(t)),('a','m')
        args = dict(mesh=shape,frequencies=[.52],azimuths=[12.],elevations=[24.],
                    blocks=dict(a=dict(minus='v',plus='air'),m=dict(minus='pec',plus='v')),
                    materials=dict(v=dict(eps={'diagonal':[eps]*3},mu=mu)),progress=None)
        opts = dict(volume_cells=6,minimum=120,threads=1)
        out = solve(**args,options=opts)
        d = out.diagnostics[0]
        self.assertEqual(d['method'],'hybrid')
        self.assertGreater(d['conductor']['held_points'],0)
        self.assertLess(d['conductor']['held_max'],.13)
        self.assertLess(d['conductor']['stationary_residual'],1.e-10)
        self.assertLess(d['relative_residual'],2.1e-7)
        self.assertLessEqual(d['surface_spacing_m'],d['cell_m'])
        ref = exact.sphere(.06,[(.1,eps,mu)],.52)
        self.assertLess(abs(20*np.log10(abs(out.field.ravel()[:2]/ref))).max(),.85)
        self.assertLess(abs(out.field.ravel()[2:]).max(),.001)
        with self.assertRaisesRegex(ValueError,'memory budget'):
            solve(**args,options=dict(opts,memory_gb=.05))
        with self.assertRaisesRegex(ValueError,'dense'):
            solve(**args,options=dict(opts,algorithm='axial'),plan=True)
        with self.assertRaisesRegex(ValueError,'too large relative'):
            solve(**args,options=dict(opts,minimum=3200),plan=True)
        with self.assertRaisesRegex(ValueError,'mean thickness'):
            thin = np.concatenate([t,.96*t]),shape[1],shape[2]
            solve(**dict(args,mesh=thin),options=opts,plan=True)

    def test_ties_on_a_metal_edge(self):
        from fullwave.topology import normals
        from fullwave.hybrid import _taps
        # Three cells lie in the continuation of the y=0 face but are
        # four cell widths away along x. Force each possible tie order.
        t = box([0.]*3,[1.]*3)
        x = np.array([[-.5,0.,z] for z in (.25,.5,.75)])
        for axis in (0,1):
            face_order = np.argsort(abs(normals(t)[:,axis]))
            wall = t[face_order]
            for surfaces in (wall,np.vstack([wall,t-2.])):
                q,owner,w,cut,patch = _taps(surfaces,x,.125)
                self.assertEqual((cut,patch),(0,0))
                np.testing.assert_array_equal(q,x)
                np.testing.assert_array_equal(owner,np.arange(len(x)))
                np.testing.assert_array_equal(w,np.ones(len(x)))

    def test_inner_and_outer_corner(self):
        from fullwave.hybrid import _taps,_wall_distance
        from fullwave.topology import normals
        from fullwave.native import project
        a = box([0.]*3,[2.,1.,1.])
        b = box([0.,1.,0.],[1.,2.,1.])
        t = prepare_pec(np.vstack([a,b])).triangles
        x = np.array([[.8,.8,.5],[1.2,1.2,.5],[.8,1.,.5]])
        q,i = project(t,x)
        distances = _wall_distance(t,x,q,i,normals(t),.001,None)
        np.testing.assert_allclose(distances,[-np.sqrt(.08),.2,-.2],atol=1.e-13)
        with self.assertRaisesRegex(ValueError,'inside metal'):
            _taps(t,x,.25)

    def test_separated_reciprocity(self):
        t = box([-.04]*3,[.04]*3)
        shape = np.concatenate([t,t+[.14,.01,.02]]),np.repeat([0,1],len(t)),('a','m')
        opts = dict(volume_cells=4,minimum=76,threads=1)
        args = dict(mesh=shape,frequencies=[.66],blocks=dict(a=dict(minus='v',plus='air'),
                    m=dict(minus='pec',plus='air')),progress=None,options=opts)
        profile = dict(axis='x',at_m=[-.04,.04],values=[1.6,1.9])
        mat = dict(v=dict(eps=profile,mu=dict(diagonal=[1.,1.11,1.03])))
        def run(a,b):
            f = solve(**args,azimuths=a[0],elevations=a[1],transmitter=b,materials=mat)
            self.assertEqual(f.diagnostics[0]['conductor']['cut_cells'],0)
            return f.field.reshape(4)
        a,b = (33.,7.),(41.,-26.)
        x,y = run(a,b),run(b,a)
        self.assertLess(abs(x-y[[0,1,3,2]]).max()/abs(x).max(),2.e-6)
        self.assertGreater(abs(x[2:]).max(),1.e-4)

    def test_layer_plan(self):
        shape = box([-.04]*3,[.04]*3)
        coat = [dict(material='a',thickness_m=.025)]
        cfg = dict(minimum=80,threads=1,volume_cells=8)
        request = dict(mesh=shape,frequencies=[.53],azimuths=[0.],options=cfg,progress=None,
                       blocks={'*':dict(minus='pec',plus='air',layers=coat)},
                       materials=dict(a=dict(eps=dict(diagonal=[2.1,2.2,2.3]))))
        info = solve(**request,plan=True)[0]
        self.assertEqual(info['method'],'hybrid')
        self.assertGreater(info['surface_dof'],0)
        coarse,fine = solve(**dict(request,options=dict(cfg,verify=True)),plan=True)
        self.assertLess(fine['surface_spacing_m'],coarse['surface_spacing_m'])
        self.assertLess(fine['cell_m'],coarse['cell_m'])
        with self.assertRaisesRegex(ValueError,'bulk material boundary'):
            solve(**dict(request,blocks={'*':dict(minus='pec',plus='air',impedance=12.)}),plan=True)

    def test_applied_layer(self):
        import json
        shape = box([-.04]*3,[.04]*3)
        coat = [dict(material='a',thickness_m=.04)]
        request = dict(mesh=shape,frequencies=[.38],azimuths=[8.],progress=None,
                       options=dict(minimum=110,threads=1,volume_cells=6),
                       blocks={'*':dict(minus='pec',plus='air',layers=coat)},
                       materials=dict(a=dict(eps=dict(diagonal=[1.4,1.61,1.26]))))
        result = solve(**request)
        info = result.diagnostics[0]
        self.assertEqual(info['method'],'hybrid')
        self.assertGreaterEqual(info['conductor']['held_points'],4)
        self.assertLess(info['reciprocity_relative_peak'],1.e-6)
        self.assertLess(info['relative_residual'],2.1e-7)
        self.assertGreater(abs(result.field).max(),1.e-4)
        json.dumps(info,allow_nan=False)


if __name__=='__main__':
    unittest.main()
