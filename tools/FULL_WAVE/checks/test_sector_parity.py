"""Test paired compression with known sparse exceptions and directly integrated rows."""
from unittest import TestCase

import numpy as np

from fullwave.boundary import surface_system
from fullwave.symmetry import detect,symmetric_mesh
from fullwave.topology import index,orient
from orchestration.checks.full_wave.bodies import turned

from .sector_parity import aligned,match,opposite,repeated,halve


class SectorParity(TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(734)

    def relabel(self,n,self_pair):
        if not self_pair:
            return self.rng.permutation(n),self.rng.choice(np.array([-1,1],np.int8),n)
        u,v = self.rng.permutation(n).reshape(2,-1)
        p = np.empty(n,int)
        s = np.empty(n,np.int8)
        p[u],p[v] = v,u
        s[u] = self.rng.choice([-1,1],len(u))
        s[v] = s[u]
        return p,s

    def low(self,m,n,k):
        def a(r,c):
            return self.rng.normal(size=(r,c))+1j*self.rng.normal(size=(r,c))
        return a(m,k)@a(k,n)

    def test_distinct(self):
        m,n = 132,196
        rows,cols = self.relabel(m,False),self.relabel(n,False)
        i,s = rows
        j,t = cols
        for dtype,tol in [(np.complex64,1.e-5),(complex,1.e-9)]:
            a = self.low(m,n,6).astype(dtype)
            b = np.empty_like(a)
            b[np.ix_(i,j)] = -a*s[:,None]*t
            victims = np.arange(7,11)
            b[victims,5:9] += 5.
            info = {}
            one,two = opposite(a,b,rows,cols,tol,82,16,None,info)
            self.assertEqual(info['retained'],4)
            self.assertLessEqual(info['bound'],tol)
            self.assertEqual(one.v.shape,two.v.shape)
            for p,v in [(one,a),(two,b)]:
                self.assertLess(np.linalg.norm(p.full()-v),tol*np.linalg.norm(v))
            np.testing.assert_array_equal(two.full()[victims],b[victims])

    def test_prefix(self):
        from fullwave.hierarchy import Piece
        from .paired_sweep import reorder
        a,b = self.low(57,23,6),self.low(23,98,5)
        b[6] = 0.
        for locked in (0,6,23):
            out = reorder(Piece(a,b),locked)
            np.testing.assert_allclose(out.full(),a@b,atol=1.e-12)
            np.testing.assert_array_equal(out.q[:,:locked],a[:,:locked])
            np.testing.assert_array_equal(out.v[:locked],b[:locked])
            self.assertTrue(np.all(np.diff(np.linalg.norm(out.v[locked:],axis=1))<=0.))

    def test_repeated(self):
        rows,cols = self.relabel(220,True),self.relabel(316,True)
        i,s = rows
        j,t = cols
        for dtype,tol in [(np.complex64,1.e-5),(complex,1.e-9)]:
            a = self.low(len(i),len(j),5)
            a = (a-a[np.ix_(i,j)]*s[:,None]*t).astype(dtype)
            u = halve(rows)[0][:5]
            a[u,6] += 1.-.3j
            info = {}
            piece, = repeated(a,rows,cols,tol,122,16,None,info)
            self.assertEqual(info['retained'],10)
            self.assertLessEqual(info['bound'],tol)
            self.assertLess(np.linalg.norm(piece.full()-a),tol*np.linalg.norm(a))
            np.testing.assert_array_equal(piece.full()[u],a[u])
            self.assertIsNone(repeated(a,rows,cols,tol,30,16,None,{}))
            with self.assertRaises(InterruptedError):
                repeated(a,rows,cols,tol,122,16,lambda: True,{})

    def test_lift_identity(self):
        t = turned([(0.,.22),(.044,.2),(.044,-.15),(0.,-.15)],48)
        m = index(t)
        sym = detect(m)
        m = symmetric_mesh(m,sym,.04)
        orient(m)
        op,_,_,blocks = surface_system(m,sym,24.,'skin',np.asarray([.3+.01j]),0.,False)
        op.reciprocal()
        raw,cuts,parts,x,source,ends = aligned(op,blocks,4)
        pairs = match(parts)
        self.assertEqual(len(pairs),3)
        self.assertEqual(sum(p.left==p.right for p in pairs),1)
        self.assertTrue(np.all(np.diff(x[raw])>=0))
        self.assertEqual(len(source),op.size)
        first = source[:ends[1]]
        last = source[ends[3]:]
        z = op.submatrix(first,last)
        def restrict(q):
            p = parts[q]
            a = p.lifts[0][first,:p.cuts[1]]
            b = p.lifts[0][last,p.cuts[3]:]
            return a.T@z@b
        for p in pairs:
            a,b = restrict(p.left),restrict(p.right)
            i,s = p.interval(parts,0,1)
            j,t = p.interval(parts,3,4)
            np.testing.assert_allclose(a,-b[np.ix_(i,j)]*s[:,None]*t,atol=1.e-13)
