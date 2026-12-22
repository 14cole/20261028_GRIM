"""Return to stock sampling: every failure mode, with stock as the reference. One process, small systems."""
import unittest,sys,os,run,numpy as np
from ghost_backend.compressed import nested as N, hmatrix as H
CASE=('notch',2,1.);KEEP={}
def solve(case=CASE):
    F,m,w=run.call(*case[:2],'compressed',2,case[2]);found=[]
    def dig(d):
        if isinstance(d,dict):
            if 'far_construction' in d:found.append(d['far_construction'])
            for v in d.values():dig(v)
        elif isinstance(d,list):[dig(v) for v in d]
    dig(m);return F,m['linear_backend'],found
class patch:
    def __init__(self,owner,name,value):self.a=owner,name,value
    def __enter__(self):o,n,v=self.a;self.old=getattr(o,n);setattr(o,n,v)
    def __exit__(self,*e):setattr(self.a[0],self.a[1],self.old)
def stock(case=CASE):
    if case not in KEEP:
        def no(*a):raise N.Unsupported('test')
        with patch(N,'Plan',no):KEEP[case]=solve(case)[0]
    return KEEP[case]
def failing(exc,after=True):
    fill=N.fill
    def f(*a,**k):
        if after:fill(*a,**k)
        raise exc
    return patch(N,'fill',f)
class Return(unittest.TestCase):
    def check(self,exc,word,case=CASE,after=True):
        with failing(exc,after):F,be,e=solve(case)
        self.assertEqual(be,'cpu_hmatrix');self.assertTrue(e)
        for x in e:
            self.assertEqual(x['method'],'sampled');self.assertTrue(x['reason'].startswith(word),x);self.assertGreater(x['abandoned_seconds'],0)
        self.assertTrue(np.array_equal(F,stock(case)))
    def test_nested_used(self):
        F,be,e=solve();self.assertTrue(e and all(x['method']=='nested' for x in e));self.assertLess(abs(F-stock()).max()/abs(F).max(),1e-10)
    def test_gate(self):self.check(H.HMatrixRejected('gate'),'rejected')
    def test_wave_range(self):self.check(N.Unsupported('wave range'),'rejected',after=False)
    def test_lapack(self):self.check(np.linalg.LinAlgError('svd'),'rejected',after=False)
    def test_storage(self):self.check(MemoryError('cap'),'storage')
    def test_sheet_partner_file(self):self.check(H.HMatrixRejected('gate'),'rejected',case=('strips',2,1.))
    def test_mixed_sheet(self):self.check(H.HMatrixRejected('gate'),'rejected',case=('loose',1.5,1.))
    def test_real_storage_cap(self):
        old=H._Ledger.reserve;hit=[]
        def reserve(self,count):
            f=sys._getframe(1)
            while f and f.f_code.co_name!='fill':f=f.f_back
            if f and not hit:hit.append(1);self.budget,keep=self.bytes,self.budget
            else:keep=self.budget
            try:old(self,count)
            finally:self.budget=keep
        with patch(H._Ledger,'reserve',reserve):F,be,e=solve()
        self.assertTrue(hit and all(x['reason'].startswith('storage: Hierarchical operator exceeded') for x in e),e);self.assertTrue(np.array_equal(F,stock()))
    def test_real_gate(self):
        old=H.BlockRow.__init__;n=[0]
        fill=N.fill
        def f(plan,oracle,targets,*a):
            fill(plan,oracle,targets,*a);r=targets[0].far[0];targets[0].far[0]=H.BlockRow(r.row,r.start,r.stop,r.ranges,r.u*(1+1e-6),r.v,1)
        with patch(N,'fill',f):F,be,e=solve()
        self.assertTrue(e and any('error exceeds' in (x['reason'] or '') or 'row error' in (x['reason'] or '') for x in e),e);self.assertTrue(np.array_equal(F,stock()))
    def test_integrity_not_retried(self):
        calls=[];lists=H._assemble_lists
        def count(o,t,plan,s):calls.append(plan is not None);return lists(o,t,plan,s)
        with patch(H,'_assemble_lists',count),failing(H.OperatorIntegrityError('changed')):
            try:F,be,e=solve()
            except Exception:be=None
        self.assertNotIn(False,calls);self.assertNotEqual(be,'cpu_hmatrix')
    def test_cancel_not_retried(self):
        calls=[];lists=H._assemble_lists
        def count(o,t,plan,s):calls.append(plan is not None);return lists(o,t,plan,s)
        with patch(H,'_assemble_lists',count),failing(InterruptedError('stop')),self.assertRaises(InterruptedError):solve()
        self.assertEqual(calls,[True])
    def test_retry_happens_once(self):
        calls=[];lists=H._assemble_lists
        def always(o,t,plan,s):calls.append(plan is not None);raise H.HMatrixRejected('always')
        with patch(H,'_assemble_lists',always):solve()
        for a,b in zip(calls,calls[1:]):self.assertNotEqual((a,b),(False,False),calls)
        print('attempts nested/sampled',calls)
    def test_rebuild_is_sampled(self):
        calls=[];lists=H._assemble_lists;limit=[0]
        def count(o,t,plan,s):calls.append(plan is not None);return lists(o,t,plan,s)
        old=H.HMatrixOperator.rebuild
        from ghost_backend.compressed import hmatrix_factor as Q
        errors=Q.HMatrixFactor.sampled_errors
        def bad(self,x,b):
            e=errors(self,x,b)
            if not limit[0]:limit[0]=1;return e+1
            return e
        with patch(H,'_assemble_lists',count),patch(Q.HMatrixFactor,'sampled_errors',bad):F,be,e=solve()
        self.assertEqual(calls,[True,False]);self.assertEqual(be,'cpu_hmatrix')
if __name__=='__main__':unittest.main()
