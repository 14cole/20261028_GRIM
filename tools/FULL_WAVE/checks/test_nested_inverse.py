"""Cross-check the nested inverse experiment against an explicit matrix."""
from types import SimpleNamespace
import unittest

import numpy as np

from .nested_inverse import samples,descend,couplings,fit


def problem(seed=42):
    rng = np.random.default_rng(seed)
    n = 256
    def random(m,k):
        return (.03*(rng.normal(size=(m,k))+1j*rng.normal(size=(m,k)))).astype('F')
    h = random(n,9)
    a = h@h.T+np.eye(n,dtype='F')*(1.+.1j)
    def create(i,j):
        node = SimpleNamespace(lo=i,hi=j,n=j-i,mid=(i+j)//2,children=None)
        k = node.mid
        if j-i==32:
            t = random(32,32)
            a[i:j,i:j] += t+t.T
            node.diag = a[i:j,i:j].copy()
        else:
            node.children = create(i,k),create(k,j)
            u = i+(k-i)//2
            node.upper = [SimpleNamespace(q=h[i:u],v=h[k:j].T,n=u-i),
                          SimpleNamespace(q=None,v=a[u:k,k:j],n=k-u)]
        return node
    return create(0,n),a,random(n,11)


class Nested(unittest.TestCase):
    def test_interactions(self):
        node,a,b = problem()
        w = samples(len(a),28,19,np.random.default_rng(291))
        p,q = descend(node,w,None)
        blk = a[:128,128:]
        np.testing.assert_allclose(p,(w[:,128:]@blk.T).T,atol=2.e-7)
        np.testing.assert_allclose(q,(w[:,:128]@blk).T,atol=2.e-7)
        v = [9,105,38,76]
        k = np.array([130,141,233])
        np.testing.assert_allclose(couplings(node,np.array(v),k),a[np.ix_(v,k)],atol=2.e-7)

    def test_solve(self):
        node,a,b = problem()
        original = a.copy()
        for method in ('id','qr','lu','real','gram'):
            with self.subTest(method=method):
                z,log = fit(node,36,21,1.e-4,method)
                self.assertLess(log['largest'],100)
                self.assertLess(z.storage(),a.nbytes)
                u = z.solve(b)
                self.assertLess(np.linalg.norm(a@u-b)/np.linalg.norm(b),1.e-4)
                np.testing.assert_array_equal(a,original)
                np.testing.assert_allclose(z.solve(b[:,:1]),u[:,:1],atol=1.e-5)
                accurate,_ = fit(node,36,21,1.e-4,method,promote=True)
                v = accurate.solve(b)
                self.assertLess(np.linalg.norm(a@v-b)/np.linalg.norm(b),1.e-6)
                u = u+z.solve(b-a@u)
                self.assertLess(np.linalg.norm(a@u-b)/np.linalg.norm(b),2.e-6)
        with self.assertRaisesRegex(ValueError,'too large'):
            fit(node,3,8,1.e-7,'qr',max_front=32)
