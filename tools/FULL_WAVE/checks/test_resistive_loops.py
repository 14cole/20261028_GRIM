"""Small-body resistive sheets. Coupling, forest priorities, power and end-to-end tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from fullwave import loop_tree as lt,solve
from fullwave.assembly import Operator,fluxes
from fullwave.materials import C0
from fullwave.screens import panel_loading
from orchestration.checks.full_wave.bodies import ball_mesh

from .flange import model
from .loaded_report_low import check_series
from .loaded_loops import geometry,truth,CENTER,R
from .tensor_cases import directions


class LowSheets(TestCase):
    def test_jump(self):
        check_series()

    def test_minimum_forest(self):
        for name in ('fin','split','sphere'):
            q = geometry(name,True)
            j,_ = fluxes(q)
            l,t = lt.cycles(j,sheet=q.block*(14.+3.j),scale=1.e-11)
            d = sum(j[i::3] for i in range(3))
            self.assertFalse((d@l).nnz)
            restriction = j[np.repeat(q.block==1,3)]@l
            # Independent columns of the loaded restriction leave a basis
            # of the entire zero-loss cycle space, with exact zero entries.
            a = restriction.toarray()
            self.assertEqual((abs(a).max(0)>0).sum(),np.linalg.matrix_rank(a))
            self.assertEqual(l.shape[1]+len(t),j.shape[1])
            self.assertLess(abs(l.data).min(),1.e-5)
        with self.assertRaises(InterruptedError):
            lt.forest(2,np.array([[0,1]]),np.ones(1),lambda:True)

    def test_projection(self):
        q = geometry('fin',True)
        j,_ = fluxes(q)
        sheet = q.block*(.64-.037j)
        k,h = .75,.025
        scale = k*h
        l,t = lt.cycles(j,sheet=sheet,scale=scale)
        op = Operator(q,j,k,sheet=sheet)
        v,s = lt.potentials(op,h,1,None)
        mass = panel_loading(q,sheet,j,None,None)
        z = lt.transform(v,s,l,t,scale,None)
        lt.add_sheet(z,mass,l,t,scale,None)
        u = np.column_stack([l.toarray(),scale*np.eye(len(z))[:,t]])
        direct = op.submatrix(np.arange(len(z)))
        np.testing.assert_allclose(direct,scale*v+s/scale+mass.toarray(),atol=1.e-12)
        np.testing.assert_allclose(z,u.T@direct@u/scale,rtol=2.e-9,atol=5.e-11)
        np.testing.assert_allclose(lt.physical(l,t,scale,np.eye(len(z))),u)
        with self.assertRaises(InterruptedError):
            lt.add_sheet(z,mass,l,t,scale,lambda:True)

    def test_sphere(self):
        az,el,tx = directions(False)
        sites = [2.e-10,2.e-6]
        z = 185.+38j
        out = solve(ball_mesh(R,2)+CENTER,[x*C0/(R*2.e9*np.pi) for x in sites],az,el,
                    transmitter=tx,blocks={'*':dict(sheet=z)},progress=None,
                    options=dict(minimum=220,threads=1,power_check='passive'))
        for i,(x,d) in enumerate(zip(sites,out.diagnostics)):
            self.assertEqual(d['algorithm'],'loop_tree')
            p = d['loop_tree']
            self.assertTrue(p['resistive_sheet'])
            self.assertEqual(p['loaded_loops'],p['loops'])
            self.assertLess(d['relative_residual'],1.e-10)
            f = out.field[:,:,i].reshape(-1,4)
            ref = truth(x,z)
            self.assertLess(abs(f-ref).max(),.06*abs(ref).max())
            self.assertLess(d['power_check']['relative_sheet_mismatch'],2.e-4)
            self.assertGreater(min(d['power_check']['sheet_loss_m2']['diagonal']),0.)
            self.assertLess(d['dipole_check']['relative_change'],1.e-4)

    def test_sheet_against_direct(self):
        # Use the same mesh and include the junction between a free
        # resistive fin and a closed conducting drum.
        data,blocks = model('sheet',0.,10)
        for mesh,law in ((data,blocks),(data[0][-20:],{'*':dict(sheet=110.)})):
            def field(algorithm):
                return solve(mesh,[.015],[16.,58.],[21.],progress=None,blocks=law,
                             options=dict(threads=1,symmetry=False,minimum=100,
                                          algorithm=algorithm,share=0.,precision='double'))
            a,b = field('dense'),field('loop_tree')
            self.assertEqual(a.diagnostics[0]['dof'],b.diagnostics[0]['dof'])
            self.assertLess(abs(a.field-b.field).max(),1.e-7*abs(a.field).max())

    def test_mixed_and_zero(self):
        # Check the mesh can be shared when a table switches the load
        # on and off, preserving block labels, the input and the fluxes.
        with TemporaryDirectory() as directory:
            table = Path(directory,'test.csv')
            table.write_text('f_ghz,resistance_ohm,reactance_ohm\n0.000001,0,0\n0.000002,85,15\n')
            mesh,law = model('sheet',0.,10)
            law['2']['sheet'] = table.name
            settings = dict(threads=1,minimum=100,band_mesh=True,symmetry=False)
            out = solve(mesh,[1.e-6,2.e-6],[60.],[21.],blocks=law,root=directory,
                        progress=None,options=settings)
            self.assertEqual([d['loop_tree']['resistive_sheet'] for d in out.diagnostics],[False,True])
            self.assertEqual(law['2']['sheet'],table.name)
            self.assertTrue(out.diagnostics[1]['mesh_reused'])
            for i,load in enumerate((0.,85.+15j)):
                fixed = dict(law)
                fixed['2'] = dict(sheet=load)
                control = solve(mesh,[(i+1)*1.e-6],[60.],[21.],blocks=fixed,progress=None,
                                options=dict(settings,band_mesh=False))
                np.testing.assert_allclose(out.field[:,:,i],control.field[:,:,0],rtol=2.e-7,atol=1.e-23)

    def test_limits(self):
        for load in (1.+200j,-150j,dict(diagonal=[5.,5.,5.])):
            with self.subTest(load=load),self.assertRaises(ValueError):
                solve(ball_mesh(R,1),[1.e-6],[3.],progress=None,blocks={'*':dict(sheet=load)},
                      options=dict(minimum=50),plan=True)
