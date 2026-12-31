import unittest
import numpy as np
from scipy.sparse import csr_matrix

from fullwave.assembly import reduce_rows


class Projection(unittest.TestCase):
    def test_contiguous_orbits(self):
        from fullwave.assembly import _orbit_columns
        rng = np.random.default_rng(113)
        n,k = 96,1200
        sizes = np.resize([4,8,0,2,1,6,5],k)
        dest = np.repeat(np.arange(k),sizes)
        w = len(dest)
        sign = rng.choice([-1.,1.],w)
        p = csr_matrix((sign,(np.arange(w),dest)),shape=(w,k))
        self.assertIsNotNone(_orbit_columns(p,n))
        self.assertIsNone(_orbit_columns(p,2))
        self.assertIsNone(_orbit_columns(p[rng.permutation(w)],n))
        matrix = rng.normal(size=(n,w))+1j*rng.normal(size=(n,w))
        oracle = matrix@p
        np.testing.assert_array_equal(reduce_rows(matrix,p,3,None),oracle)
        np.testing.assert_array_equal(reduce_rows(matrix[:3],p,1,None),oracle[:3])
        ix = rng.permutation(w)
        random_map = p[ix].tocsr()
        np.testing.assert_array_equal(reduce_rows(matrix,random_map,3,None),matrix@random_map)
        scatter = np.arange(n,0,-1,dtype=np.int32)
        scatter[1::2] *= -1
        scatter[0] = 0
        out = np.full_like(oracle,np.nan,order='C')
        reduce_rows(matrix,p,3,None,out,scatter)
        self.assertTrue(np.isnan(out[-1]).all())
        np.testing.assert_array_equal(out[-2::-1],oracle[1:]*np.sign(scatter[1:,None]))
        with self.assertRaises(InterruptedError):
            reduce_rows(matrix,p,2,lambda:True)
        with self.assertRaisesRegex(ValueError,'signed'):
            reduce_rows(matrix,p*1j,1,None)

    def test_signed_scatter(self):
        n,w,k = 24, 391, 51
        rng = np.random.default_rng(9893)
        data = rng.normal(size=(n,w)) + 1j*rng.normal(size=(n,w))
        p = csr_matrix((rng.choice([-1., 1.],size=w-18),
                        (np.arange(w-18),rng.integers(k,size=w-18))),shape=(w,k))
        reduced = reduce_rows(data,p,3,None)
        np.testing.assert_allclose(reduced, data@p, atol=1.e-14)
        dest = np.arange(n,0,-1)*rng.choice([-1,1],size=n)
        dest[0] = 0
        out = np.full((n,k),np.nan,complex)
        reduce_rows(data,p,3,None,out,dest)
        self.assertTrue(np.isnan(out[-1]).all())
        np.testing.assert_allclose(out[-2::-1],reduced[1:]*np.sign(dest[1:,None]))
        with self.assertRaisesRegex(ValueError,"row index"):
            reduce_rows(data,p,3,None,out,np.ones(n,int))
        with self.assertRaises(InterruptedError):
            reduce_rows(data,p,3,lambda:True)

    def test_rhs_reconstruction(self):
        from fullwave.direct import rhs_subset, expand_rhs
        rng = np.random.default_rng(4298)
        def random(m,n):
            return rng.normal(size=(m,n))+1j*rng.normal(size=(m,n))
        b = random(300,21)@random(21,301)
        v, subset, error = rhs_subset(b,None)
        self.assertEqual(v.shape[1],21)
        self.assertLess(error,1.e-11)
        np.testing.assert_allclose(expand_rhs(v,subset,None),b,atol=1.e-11)
        # A row missed by the sample must force a fallback if it changes rank.
        b[0] = random(1,301)[0]
        v, subset, error = rhs_subset(b,None)
        np.testing.assert_allclose(expand_rhs(v,subset,None),b,atol=1.e-11)
        self.assertIsNone(rhs_subset(random(320,300),None)[1])

    def test_paired(self):
        # Isolated panels separated by thousands of radians and a narrow gap.
        from fullwave.assembly import Operator,fluxes
        from fullwave.topology import index
        from orchestration.checks.full_wave.bodies import box
        from scipy.sparse import block_diag
        base = box([0.,0.,0.],[.08,.07,.003])
        m = index(np.concatenate([base,base+[0.,0.,.0032],base+[9.,-138.,540.]]))
        a = fluxes(m)[0]
        for params, mapping in [
            ({},a),({'share':.035},a),({'both':True},block_diag((a,a))),
            ({'eps':2.25,'mu':1.21,'both':True},block_diag((a,a)))]:
            op = Operator(m,mapping,13.,**params)
            rows = np.arange(op.size)
            paired = op.submatrix(rows)
            op.par[11] = 0.
            scalar = op.submatrix(rows)
            mask = np.nonzero(abs(scalar)>1.e-12)
            np.testing.assert_allclose(paired[mask],scalar[mask],rtol=2.e-9,atol=2.e-14)
