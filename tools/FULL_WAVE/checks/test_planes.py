"""Numerical checks of the independent iterative comparison."""
import unittest
import numpy as np
from .plane_tree import FMM, Jacobi, NearFactor, gmres, relative
from .fmm_trial import geometry,directions
from fullwave.files import frame
from fullwave.assembly import waves


class Translation(unittest.TestCase):
    def test_near_fill(self):
        rng = np.random.default_rng(3119)
        n = 69
        ids = np.array_split(rng.permutation(n),5)
        z = np.zeros((n,n),complex)
        for i,g in enumerate(ids):
            for j,h in enumerate(ids):
                if i==j or not i or not j or (i,j)==(3,2):
                    shape = len(g),len(h)
                    z[np.ix_(g,h)] = rng.normal(size=shape)+1j*rng.normal(size=shape)
        z += 30.*np.eye(n)
        graph = {(i,j):z[np.ix_(g,h)] for i,g in enumerate(ids) for j,h in enumerate(ids)
                 if z[np.ix_(g,h)].any()}
        pre = NearFactor(ids,graph)
        self.assertGreater(pre.extra,0)
        b = rng.normal(size=(n,12))+1j*rng.normal(size=(n,12))
        np.testing.assert_allclose(z@pre(b),b,atol=1.e-13)

    def test_complete_operator(self):
        mesh,op,partition,_ = geometry('balls',0)
        r,pol = frame(*(q[:4] for q in directions()))
        b,_ = waves(mesh,op.map,op.k0,r,pol,share=op.share,threads=1)
        eye = np.eye(op.size,dtype=complex)
        direct = op.submatrix(np.arange(op.size),threads=1)
        sampled = []
        for order in (3,9):
            mat = FMM(mesh,op,partition,order)
            self.assertEqual(len(mat.far),12)
            sampled.append(relative(mat.apply(eye)-direct,direct))
        self.assertLess(sampled[1],8.e-7)
        self.assertLess(sampled[1],sampled[0]*.01)
        pre = Jacobi(mat.ids,mat.diagonal())
        u,steps,res = gmres(mat.apply,pre,b,1.e-8)
        self.assertLess(steps,10)
        self.assertLess(res,1.e-8)
        self.assertLess(relative(direct@u-b,b),2.e-6)
        near = FMM(mesh,op,partition,3,separation=10.)
        self.assertEqual(len(near.far),0)
        np.testing.assert_allclose(near.apply(b),direct@b,atol=1.e-13)

    def test_deflation(self):
        rng = np.random.default_rng(433)
        z = rng.normal(size=(33,33))+1j*rng.normal(size=(33,33))+20.*np.eye(33)
        b = rng.normal(size=(33,4))+1j*rng.normal(size=(33,4))
        b[:,2] = b[:,1]
        b[:,3] = b[:,0]-2*b[:,1]
        result,it,rel = gmres(z.__matmul__,lambda x:x,b,tol=1.e-10)
        np.testing.assert_allclose(z@result,b,atol=1.e-9)
        self.assertLessEqual(it,18)
        self.assertLess(rel,1.e-10)
        self.assertEqual(gmres(z.__matmul__,lambda x:x,b*0)[1],0)


if __name__=='__main__':
    unittest.main()
