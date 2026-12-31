"""Compare the factor correction to all rows of a rectangular least squares."""
from dataclasses import replace
import tempfile
import unittest

import numpy as np
from scipy.linalg import lstsq

from fullwave import Options,solve
from fullwave.assembly import waves
from fullwave.direct import contract
from fullwave.files import frame
from fullwave.interior import locations,field_matrix
from fullwave.solver import _model,_input,_preflight,_run
from orchestration.checks.full_wave import bodies


class Chief(unittest.TestCase):
    def test_sensitive(self):
        from fullwave.interior import sensitivity
        z = np.zeros((3,2,2),complex)
        z[0,0,0] = 1.
        z[1,1,0] = -.012j
        z[2,0,1] = .002
        a = z.copy()
        a[0,0,0] = 0.
        effect = sensitivity(z,a)
        self.assertEqual(effect['over_1db_indices'],[[1,3]])
        self.assertEqual(effect['weak_over_3db_indices'],[[2,2]])
        self.assertEqual(effect['visible_weak_over_3db_count'],1)
        self.assertAlmostEqual(effect['max_db'],20*np.log10(2.))

    def compare(self,sym,impedance,tx,folder=None):
        t = bodies.box([-.11,-.11,-.137],[.11,.11,.137])
        spec = dict(minus='pec',plus='air')
        if impedance:
            spec.update(impedance=[76.,13.])
        opts = Options(threads=1,algorithm='symmetric',share=0.,symmetry=sym,
                       minimum=100,chief_points=5,interior_points=7,
                       precision='double',leaf_size=128,scratch_dir=folder)
        g = .68
        sc = _model(*_input(t,'m'),{'*':spec},{},'.',opts,None,g)
        r,e = frame([0.,90.,36.,50.,180.],[0.,0.,-20.,8.,0.])
        p = _preflight(sc,g,len(r),opts,None,None,tx is None)
        if sym:
            self.assertTrue(any(len(q.lifts)>1 for q in p.blocks))
        p.diagnostics['hierarchy']['chunk'] = 2
        transmitter = frame(*tx) if tx else None
        got = _run(p,r,e,transmitter,opts,None)
        self.assertEqual(p.diagnostics['interior']['points'],7)
        self.assertEqual(p.diagnostics['interior']['samples'],14 if tx else 70)
        self.assertEqual(p.diagnostics['chief']['points'],5)
        self.assertEqual(p.diagnostics['independent_looks'],5)
        self.assertLess(p.diagnostics['chief']['relative_gram_difference'],1.e-9)
        # Assemble every physical row. Do not impose any symmetry on
        # the rectangular solve or its receiver and incident fields.
        z = p.operator.submatrix(np.arange(p.operator.size),threads=1)
        b,w = waves(p.mesh,p.electric,p.k,r,e,magnetic=p.magnetic,threads=1)
        if tx:
            r,e = transmitter
            b = waves(p.mesh,p.electric,p.k,r,e,magnetic=p.magnetic,threads=1)[0]
        x = locations(p.mesh.triangles,p.spacing,12,None)[0]
        u = np.einsum('dl,lpj->djlp',np.exp(1j*p.k*(x@r.T)),e).reshape(3*len(x),-1)
        c = field_matrix(p.mesh,p.electric,p.magnetic,p.k,x)
        A = np.vstack([z,p.spacing*c[:15]])
        B = np.vstack([b,-p.spacing*u[:15]])
        y = lstsq(A,B,lapack_driver='gelsy')[0]
        val = -1j*p.k/(4*np.pi)*contract(w,y,tx is None)
        target = val[:,[0,1,0,1],[0,1,1,0]]
        np.testing.assert_allclose(got,target,rtol=1.e-7,atol=2.e-10)
        chk = np.linalg.norm((u[15:]+c[15:]@y).reshape(7,3,-1),axis=1).max()
        cost = np.max(np.linalg.norm(z@y-b,axis=0)/np.linalg.norm(b,axis=0))
        self.assertAlmostEqual(chk,p.diagnostics['interior']['max_field'],places=8)
        self.assertAlmostEqual(cost,p.diagnostics['chief']['boundary_correction'],places=8)

    def test_identity(self):
        self.compare(False,False,None)

    def test_repeated_block(self):
        self.compare(True,False,None)

    def test_bistatic(self):
        with tempfile.TemporaryDirectory() as folder:
            self.compare(True,False,(0.,0.),folder)

    def test_load(self):
        self.compare(True,True,None)

    def test_refusals(self):
        t = bodies.box([0.]*3,[.1]*3)
        opts = Options(algorithm='symmetric',chief_points=2,share=0.,minimum=60)
        for bad in (replace(opts,interior_points=0),replace(opts,algorithm='dense'),
                    replace(opts,chief_points=-2)):
            with self.assertRaisesRegex(ValueError,'CHIEF'):
                solve(t,[.5],[0.],options=bad,plan=True,progress=None)
        with self.assertRaisesRegex(ValueError,'CHIEF'):
            solve(t[:2],[.5],[0.],options=opts,blocks={'*':dict(sheet=40.)},plan=True,progress=None)
