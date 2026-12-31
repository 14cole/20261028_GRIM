import unittest
import numpy as np

from fullwave.blocked import decompose, substitute


class Blocked(unittest.TestCase):
    def test_qr(self):
        from fullwave.blocked import thin_qr
        rng = np.random.default_rng(310)
        for m,n in ((33,30),(794,773)):
            z = rng.normal(size=(m,n))+1j*rng.normal(size=(m,n))
            before = z.copy()
            q,r = thin_qr(z,panel=77)
            np.testing.assert_array_equal(before,z)
            np.testing.assert_array_equal(r,np.triu(r))
            np.testing.assert_allclose(q.conj().T@q,np.eye(n),atol=2.e-13)
            np.testing.assert_allclose(q@r,z,atol=2.e-13)
        for when in (3,27):
            calls = 0
            def cancel():
                nonlocal calls
                calls += 1
                return calls>=when
            with self.assertRaises(InterruptedError):
                thin_qr(z,cancel,panel=77)
        with self.assertRaisesRegex(ValueError,'tall'):
            thin_qr(z.T)

    def test_rhs(self):
        rng = np.random.default_rng(733)
        for n in [1,32,83,127,245]:
            a = rng.normal(size=(n,n))+1j*rng.normal(size=(n,n))
            b = rng.normal(size=(n,7))+1j*rng.normal(size=(n,7))
            for dtype in (np.complex64,np.complex128):
                f = np.array(a,dtype=dtype,order='F',copy=True)
                piv = decompose(f,panel=29)
                for x in [substitute(f,piv,b,panel=31),substitute(f,piv,b,panel=60)]:
                    err = np.linalg.norm(a@x-b)/np.linalg.norm(b)
                    self.assertLess(err, 3.e-4 if dtype==np.complex64 else 1.e-11)

    def test_invalid(self):
        with self.assertRaisesRegex(ValueError,'column-major'):
            decompose(np.ones((5,5),complex))
        with self.assertRaisesRegex(ValueError,'Singular'):
            decompose(np.zeros((7,7),complex,order='F'))
        with self.assertRaises(InterruptedError):
            decompose(np.eye(10,dtype=complex,order='F'),cancel=lambda:True)

    def test_parent_slice(self):
        from fullwave.blocked import subtract_product
        rng = np.random.default_rng(679)
        for dtype in [np.complex64,np.complex128]:
            for nb in [1,11]:
                def rand(shape):
                    return np.array(rng.normal(size=shape)+1j*rng.normal(size=shape),
                                    dtype=dtype,order='F')
                a = rand((103,103))
                f = a.copy(order='F')
                piv = decompose(f,29)
                dst = rand((293,nb))
                original = dst.copy()
                part = dst[22:125]
                rhs = part.copy()
                result = substitute(f,piv,part,17,overwrite=True)
                self.assertTrue(np.shares_memory(dst,result))
                np.testing.assert_allclose(a@part,rhs,rtol=.00012,atol=.00012)
                expected = part-a@rhs
                subtract_product(a,rhs,part)
                np.testing.assert_allclose(part,expected,rtol=.00012,atol=.00012)
                np.testing.assert_array_equal(dst[:22],original[:22])
                np.testing.assert_array_equal(dst[125:],original[125:])
                with self.assertRaises(ValueError):
                    substitute(f,piv,part[::-1],overwrite=True)
                with self.assertRaises(ValueError):
                    substitute(f,piv,f,overwrite=True)

    def test_iterative_refinement(self):
        from fullwave.direct import Stats,factor_and_solve
        rng = np.random.default_rng(744)
        n = 829
        a = rng.normal(size=(n,n))+1j*rng.normal(size=(n,n))
        a += np.eye(n)*np.sqrt(n)*2.3
        b = rng.normal(size=(n,8))+1j*rng.normal(size=(n,8))
        stats = Stats()
        x = factor_and_solve(a,b,stats,precision='mixed',panel=112)
        self.assertGreaterEqual(stats.corrections,1)
        self.assertLess(np.linalg.norm(a@x-b)/np.linalg.norm(b),1.e-9)
        self.assertEqual(stats.fallbacks,0)
        calls = 0
        def stop():
            nonlocal calls
            calls += 1
            return calls>=5
        with self.assertRaises(InterruptedError):
            factor_and_solve(a,b,Stats(),precision='double',panel=112,cancel=stop)
