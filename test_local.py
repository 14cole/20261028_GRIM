"""Independent small matrix checks and driver-launch safety tests."""
import unittest
import ctypes as ct
from types import SimpleNamespace
import numpy as np
import scipy.linalg as la
from nested import Nested
from reuse import Responses
from nvidia_check import check

class Fake:
    def __init__(self,n=1,error=False):
        self.cuInit=lambda zero:35 if error else 0
        self.cuDriverGetVersion=lambda v:setattr(v._obj,'value',12020) or 0
        self.cuDeviceGetCount=lambda c:setattr(c._obj,'value',n) or 0
        self.cuDeviceGet=lambda ptr,device:setattr(ptr._obj,'value',device) or 0
        self.cuDeviceGetName=lambda buf,size,index:setattr(buf,'value',('model'+str(index)).encode()) or 0
        self.cuDeviceTotalMem_v2=lambda ptr,index:setattr(ptr._obj,'value',8*1024**3) or 0
        self.cuDeviceGetAttribute=lambda ptr,key,index:setattr(ptr._obj,'value',{75:8,76:9}[key]) or 0

class Device(unittest.TestCase):
    def load(self,*args,**kw):
        def select(name,winmode):
            self.assertEqual((name,winmode),('nvcuda.dll',0x800))
            return Fake(*args,**kw)
        return check('win32',8,select)
    def test_non_target(self):
        for p,a in [('linux',8),('win32',4)]:
            self.assertEqual(check(p,a,lambda *a,**k:self.fail('driver load'))['status'],'requires_windows_x64')
    def test_missing(self):
        def absent(*a,**k):raise OSError()
        self.assertEqual(check('win32',8,absent)['status'],'driver_api_unavailable')
        self.assertEqual(check('win32',8,lambda *a,**k:None)['status'],'driver_api_unavailable')
    def test_failures(self):
        self.assertEqual(self.load(error=True)['code'],35)
        self.assertEqual(self.load(n=0)['status'],'no_device')
        self.assertEqual(self.load(n=200)['status'],'driver_error')
    def test_cards(self):
        out=self.load(n=2)
        self.assertEqual(out['status'],'inventory_only')
        self.assertEqual(out['devices'][1],dict(model='model1',vram_bytes=8589934592,compute_capability=[8,9]))

class Math(unittest.TestCase):
    def setUp(self):
        self.rng=np.random.default_rng(37)
    def random(self,m,n):return self.rng.normal(size=(m,n))+1j*self.rng.normal(size=(m,n))
    def tearDown(self):pass
    def make(self,empty=False):
        t=SimpleNamespace(start=[0,0,0,4,9,9,13],stop=[19,9,4,9,19,13,19],
                          left=[1,2,-1,-1,5,-1,-1],right=[4,3,-1,-1,6,-1,-1])
        t.leaf=lambda k:t.left[k]<0
        order=self.rng.permutation(19)
        op=SimpleNamespace(tree=t,n=19,order=order,near=[],dense_far=[],far=[])
        dense=np.zeros((19,19),complex)
        for k,js in ((1,[4]),(4,[1]),(2,[3]),(3,[2]),(5,[6]),(6,[5]),
                     (2,[2]),(3,[3]),(5,[5]),(6,[6])):
            a,b=t.start[k],t.stop[k]
            spans=[(t.start[j],t.stop[j]) for j in js]
            columns=np.concatenate([np.arange(i,h) for i,h in spans])
            r=SimpleNamespace(row=k,start=a,stop=b,columns=columns,ranges=spans,offsets=[0,len(columns)])
            if empty or k in js or k==6:
                r.u=self.random(b-a,len(columns))
                op.near.append(r)
                actual=r.u
            else:
                r.u=self.random(b-a,2)
                r.v=self.random(2,len(columns))
                if k==3:r.u[:]=0
                r.rank=r.u.shape[1]
                op.far.append(r)
                actual=r.u@r.v
            dense[a:b,columns]=actual
        inv=np.argsort(order)
        return op,dense[np.ix_(inv,inv)]
    def exercise(self,empty):
        op,a=self.make(empty)
        h=Nested(op)
        for k in [1,2,17]:
            x=self.random(19,k)
            before=x.copy()
            for i,m in enumerate((a,a.T,a.conj().T)):
                np.testing.assert_allclose(h.apply(x,i),m@x,atol=2e-12,rtol=1e-12)
                np.testing.assert_allclose(h.apply(x[:,0],i),m@x[:,0],atol=2e-12,rtol=1e-12)
            np.testing.assert_array_equal(x,before)
    def test_tree(self):self.exercise(False)
    def test_no_far(self):self.exercise(True)
    def test_responses(self):
        class N:pass
        a,b=self.random(15,15)+20*np.eye(15),self.random(16,16)+20*np.eye(16)
        def node(m):
            x=N()
            x.checkpoint=lambda:None
            x.leaf=True
            x.n=len(m)
            x.lu=la.lu_factor(m)
            return x
        u,v,w,z=self.random(15,3),self.random(3,16),self.random(16,4),self.random(4,15)
        e1,e2=la.solve(a,u),la.solve(b,w)
        m=np.block([[a,u@v],[w@z,b]])
        root=node(np.block([[np.eye(3),v@e2],[z@e1,np.eye(4)]]))
        root.left,root.right,root.leaf=node(a),node(b),False
        root.e1,root.e2,root.v12,root.v21=e1,e2,v,z
        root.solve=lambda x,t:la.solve(m.T if t==1 else m.conj().T,x)
        raw=root.lu[0].copy()
        h=Responses(SimpleNamespace(root=root,evidence={'bytes':1}))
        for k in [1,24,361]:
            rhs=self.random(31,k)
            before=rhs.copy()
            for i,mat in enumerate((m,m.T,m.conj().T)):
                np.testing.assert_allclose(mat@h.solve(rhs,i),rhs,atol=2e-12,rtol=1e-12)
            np.testing.assert_array_equal(before,rhs)
        np.testing.assert_array_equal(raw,root.lu[0])
        def stop():raise InterruptedError()
        root.checkpoint=stop
        with self.assertRaises(InterruptedError):h.solve(rhs)
        with self.assertRaises(InterruptedError):Responses(SimpleNamespace(root=root,evidence={'bytes':1}))
if __name__=='__main__':unittest.main()
