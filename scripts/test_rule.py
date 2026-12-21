"""Small invariants for the isolated intervention. No product files are written."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace as Obj
import numpy as np
import allocate

def layout():
    return dict(ifaces=[dict(r_m=0,r_p=1),dict(r_m=2,r_p=1)],
                region_props={i:dict(has_incident=i==0) for i in range(3)},
                dof_map={(1,'minus'):(2,1)})

class Allocation(unittest.TestCase):
    def setUp(self):
        class Toy:
            def __init__(self):
                self.n=4
                self.order=np.array([1,2,3,0])
                self.oracle=Obj(layout=layout(),pol='TE')
                self.tolerance=1.e-12
                self.a=self.factor=self
                self.gain=1.
                self.veto=False
                self.widths=[]
                self.scale_calls=0
            def equilibrate(self):
                self.scale_calls+=1
                return np.ones(4),np.ones(4),1.
            def checkpoint(self):pass
            def inverse(self,rhs,trans,return_residual,limit):
                x=rhs+1.e-8
                return x,x-rhs
            def apply(self,r,solve,trans):
                self.widths.append(r.shape[1])
                return self.gain*r
            def matmul(self,x):return x
            def reconstruction_errors(self,x,b,r):
                return np.full(b.shape[1],float(self.veto)),None
        self.hm=Obj(_fit_scales=lambda t:(np.ones(t.n),np.ones(t.n)))
        self.t=Toy()
        self.enterContext(patch.object(allocate,'HF',Toy))
        self.enterContext(patch.dict(allocate.os.environ,{}))
        self.ev=allocate.change(self.hm,'Nq')
        self.b=np.ones((4,150),complex)
    def exercise(self):
        x=self.b.copy()
        x[:,1:132]+=1.e-8
        r=x-self.b
        self.t.reconstruction_errors(x,self.b,r)
        np.testing.assert_array_equal(r,x-self.b)
        return x
    def test_source_in_permuted_order(self):
        r,c=self.hm._fit_scales(self.t)
        np.testing.assert_array_equal(c,[1,32,1,1])
        np.testing.assert_array_equal(r,[1]*4)
    def test_selected_only_and_chunks(self):
        np.testing.assert_array_equal(self.exercise(),self.b)
        self.assertEqual(self.t.widths,[64,64,3])
        self.assertEqual(self.ev[-1][3:5],[131,131])
    def test_cache_follows_tightening(self):
        self.exercise(); self.exercise()
        self.assertEqual(self.t.scale_calls,1)
        self.t.tolerance/=10
        self.exercise()
        self.assertEqual(self.t.scale_calls,2)
    def test_skip_exposed(self):
        self.t.oracle.layout['region_props'][2]['has_incident']=True
        self.exercise()
        np.testing.assert_array_equal(self.hm._fit_scales(self.t)[1],[1]*4)
        self.assertFalse(self.ev)
    def test_worse_correction(self):
        self.t.gain=-1.
        self.assertFalse(np.array_equal(self.exercise(),self.b))
        self.assertEqual(self.ev[-1][4],0)
    def test_rejection_veto(self):
        self.t.veto=True
        self.assertFalse(np.array_equal(self.exercise(),self.b))
        self.assertEqual(self.ev[-1][4],0)
    def test_solve_scope(self):
        x,_=self.t.inverse(self.b,return_residual=True)
        np.testing.assert_array_equal(x,self.b)
        self.t.inverse(self.b,trans=1,return_residual=True)
        self.t.inverse(self.b,limit=1.e-13,return_residual=True)
        self.assertEqual(len(self.ev),1)
    def test_abort(self):
        for exc in [KeyboardInterrupt,MemoryError]:
            with patch.object(self.t,'checkpoint',side_effect=exc),self.assertRaises(exc):
                self.exercise()

if __name__=='__main__':unittest.main()
