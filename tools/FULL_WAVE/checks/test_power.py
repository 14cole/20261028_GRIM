"""Test the energy ledger with analytic fields and independent illuminations."""
import unittest
import numpy as np

from fullwave import solve
from fullwave.power import evaluate,plan,assess,sphere
from .balance import subject
from .power_cases import full_grid,matrix,CASES


class Power(unittest.TestCase):
    def test_full_form(self):
        # Pure V and H individually balance. A coherent combination shows gain.
        e = np.array([[1.,.5j],[-.5j,1.]])
        p = assess(-1j*e,[np.eye(2)]*2,4*np.pi,np.eye(3)[0],np.eye(3)[1:],'passive')
        np.testing.assert_allclose(p['absorbed_m2']['diagonal'],0.)
        self.assertAlmostEqual(p['relative_violation'],1/3.)
        v = np.array([complex(*q) for q in p['worst_state']])
        self.assertAlmostEqual(np.vdot(v,(e-np.eye(2))@v).real,-.5)

    def test_dipole(self):
        k = 15.
        law = plan(k,np.full(3,.12),'lossless',200)
        info = dict(alerts=[])
        src,pol = np.eye(3)[0],np.eye(3)[1:]
        axis = np.array([0.,.6,.8])
        def radiation(r,basis):
            return -1.5j/k*(basis@axis)[:,:,None]*(pol@axis)
        evaluate(law,k,src,pol,radiation,info,None)
        result = info['power_check']
        self.assertEqual(info['alerts'],[])
        self.assertLess(result['relative_violation'],1.e-13)
        expected = 6*np.pi/k**2*np.outer(axis[1:],axis[1:])
        np.testing.assert_allclose(matrix(result['extinction_m2']),expected)
        np.testing.assert_allclose(matrix(result['scattered_m2']),expected)
        with self.assertRaises(InterruptedError):
            evaluate(law,k,src,pol,radiation,info,lambda: True)

    def test_warning(self):
        obj,model,_ = subject('resistive')
        opts = dict(minimum=65)
        kwargs = dict(progress=None,transmitter=(16.,31.),**model)
        a = solve(obj,[.52],[0.,17.],options=opts,**kwargs)
        for test in ['passive','lossless']:
            q = solve(obj,[.52],[0.,17.],options=dict(opts,power_check=test),**kwargs)
            d = q.diagnostics[0]
            self.assertTrue(np.isfinite(d['power_check']['relative_violation']))
            np.testing.assert_allclose(a.field,q.field,atol=1.e-13)
            self.assertEqual(any('imbalance' in x for x in d['alerts']),test=='lossless')
        with self.assertRaisesRegex(ValueError,'power_check'):
            solve(obj,[.52],[0.],options=dict(power_check=True),**kwargs)

    def test_projection(self):
        for key in ['pec','mirror','cyclic','chief','tensor']:
            with self.subTest(solver=key):
                name,config = CASES[key]
                obj,model,lossy = subject(name)
                opts = dict(minimum=84,threads=1,**config)
                out = solve(obj,[.53],[-21.,18.],[12.],progress=None,
                            options=dict(opts,power_check='passive'),**model)
                audit = out.diagnostics[0]['power_check']
                x,y,_ = full_grid(obj,model,.53,audit['direction'],audit['basis'],opts,11)
                self.assertLess(np.linalg.norm(matrix(audit['extinction_m2'])-x)/audit['scale_m2'],2.e-6)
                self.assertLess(np.linalg.norm(matrix(audit['scattered_m2'])-y)/audit['scale_m2'],2.e-6)
