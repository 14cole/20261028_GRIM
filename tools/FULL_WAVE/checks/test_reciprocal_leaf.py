"""Transpose without conjugation, pivot faults, hard caps and factor paging."""
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from fullwave.blocked import subtract_view
from fullwave.disk import Files,Spool,Stored
from fullwave.hierarchy import Budget,Settings,Node
from fullwave.lowrank import Dense
from fullwave.reciprocal import PackedLDL,attempt,workspace


class ReciprocalLeaf(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(1971)

    def matrix(self,n,m,dtype):
        return np.array(self.rng.standard_normal((n,m))+1j*self.rng.standard_normal((n,m)),
                        order='F',dtype=dtype)

    def system(self,n,dtype=complex):
        a = self.matrix(n,n,dtype)
        a = np.asfortranarray(a+a.T)
        a[np.diag_indices(n)] += 8*np.sqrt(n)+.3j
        return a

    def test_views(self):
        for dtype in (np.complex64,np.complex128):
            a = self.matrix(39,16,dtype)[2:-4,3:14]
            b = self.matrix(29,11,dtype)[:17].T
            for left in (a,a.T.copy().T,a[::-1]):
                for right in (b,b.copy(order='F'),b[:,::-1]):
                    dest = self.matrix(70,17,dtype)
                    ref = dest.copy()
                    ref[10:43] -= left@right
                    with patch('fullwave.blocked._PRODUCT_WORK',1300):
                        subtract_view(left,right,dest[10:43])
                    np.testing.assert_allclose(dest,ref,atol=8.e-6 if dtype==np.complex64 else 1.e-12)
        a = self.matrix(21,21,complex)
        for bad in (a,a.real,a[1:],a.T):
            with self.assertRaises(ValueError):
                subtract_view(a,a,bad)

    def test_solve(self):
        for dtype,tol in [(np.complex64,7.e-6),(np.complex128,1.e-12)]:
            for n,regional in ((32,False),(64,False),(97,False),(147,False),(137,True),(257,True)):
                a = self.system(n,dtype)
                copy = a.copy()
                factor = PackedLDL(a,panel=32,regional=regional)
                np.testing.assert_array_equal(a,copy)
                for k in (1,13):
                    x = self.matrix(n,k,dtype)
                    b = np.asfortranarray(a@x)
                    data = self.matrix(2*n,k,dtype)
                    data[:n] = b
                    other = data[n:].copy()
                    answer = factor.solve(data[:n],overwrite=True)
                    np.testing.assert_array_equal(data[n:],other)
                    self.assertTrue(np.shares_memory(answer,data))
                    np.testing.assert_allclose(answer,x,rtol=tol,atol=tol)
                    np.testing.assert_allclose(factor.solve(b),x,rtol=tol,atol=tol)

    def test_verify_and_stop(self):
        a = self.system(131)
        factor = PackedLDL(a,panel=63)
        with self.assertRaises(InterruptedError):
            factor.solve(a,cancel=lambda:True)
        with self.assertRaises(InterruptedError):
            PackedLDL(a,panel=62,cancel=lambda:True)
        with self.assertRaises(ValueError):
            PackedLDL(a.conj()+np.triu(a,1))
        with self.assertRaises(ValueError):
            PackedLDL(a,panel=0)
        with self.assertRaises(ValueError):
            factor.solve(a[1:])

    @patch('fullwave.reciprocal.MIN_SIZE',1)
    def test_pivots(self):
        # Exactly nonsingular but the first diagonal block is singular.
        a = np.eye(512,dtype=complex,order='F')
        a[[0,256]] = a[[256,0]]
        budget = Budget(64_000_000)
        cfg = Settings(np.complex128,1.e-7,len(a),64,budget,None,symmetric=True)
        copy = a.copy()
        node = Node(0,len(a),0)
        node.diag = a
        budget.add(a.nbytes)
        factor = node.factor(cfg)
        self.assertIsInstance(factor,Dense)
        self.assertEqual(budget.reciprocal['fallbacks'],1)
        np.testing.assert_array_equal(factor.solve(copy),np.eye(len(a)))
        self.assertEqual(budget.bytes,factor.bytes)
        # Nonsingular panel, with one unacceptably large multiplier.
        copy[0,0] = 1.e-6
        self.assertIsNone(attempt(copy,budget,None))
        self.assertEqual(budget.reciprocal['fallbacks'],2)

    @patch('fullwave.reciprocal.MIN_SIZE',1)
    def test_physical(self):
        from fullwave import solve
        from orchestration.checks.full_wave.bodies import ball_mesh
        shape = ball_mesh(.08,1)
        for props in [dict(blocks={'*':dict(minus='pec',plus='air',impedance=[70.,19.])}),
                      dict(blocks={'*':dict(minus='core',plus='air')},
                           materials=dict(core=dict(eps=[2.3,-.16],mu=[1.11,-.07])))]:
            def all_fields():
                return solve(shape,[.42],[11.,43.],options=dict(algorithm='symmetric',
                             threads=1,minimum=120,quality='survey',symmetry=False),
                             progress=None,**props)
            packed = all_fields()
            test = packed.diagnostics[0]['hierarchy']['reciprocal_leaves']
            self.assertGreater(test['attempts'],0)
            self.assertEqual(test['fallbacks'],0)
            with patch('fullwave.reciprocal.MIN_SIZE',2**31):
                dense = all_fields()
            np.testing.assert_allclose(packed.field,dense.field,atol=1.e-6)

    @patch('fullwave.reciprocal.MIN_SIZE',1)
    def test_disk_budget(self):
        a = self.system(515,np.complex64)
        with TemporaryDirectory() as tmp:
            files = Files(tmp)
            try:
                pool = Spool(files,64_000_000)
                budget = Budget(workspace(len(a),a.dtype)-1)
                self.assertIsNone(attempt(a,budget,None))
                self.assertEqual(budget.reciprocal['memory_skips'],1)
                budget.enter('factorization',budget.limit+1)
                budget.start_factor(pool)
                f = budget.register(attempt(a,budget,None))
                self.assertIsInstance(f,PackedLDL)
                self.assertLess(f.bytes,a.nbytes)
                budget.add(f.bytes)
                # One displaced object must leave space for its own read.
                budget.store.fit(2*f.bytes,f.bytes)
                self.assertIsInstance(f.lu,Stored)
                x = self.matrix(len(a),9,a.dtype)
                np.testing.assert_allclose(f.solve(a@x),x,atol=9.e-6,rtol=8.e-6)
                budget.finish_factor(f)
                self.assertEqual((pool.live,budget.bytes),(0,0))
            finally:
                files.close()


if __name__=='__main__':
    unittest.main()
