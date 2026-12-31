"""Verify exact, transpose-only symmetric storage and budget accounting."""
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np
from fullwave.disk import Files,Spool,Triangle
from fullwave.hierarchy import Budget,Settings


class TestTriangle(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.files = Files(tmp.name)
        self.addCleanup(self.files.close)

    @staticmethod
    def matrix(n,dtype):
        rng = np.random.default_rng(79)
        a = (rng.normal(size=(n,n))+1j*rng.normal(size=(n,n))).astype(dtype)
        return a+a.T

    def test_leaf(self):
        for dtype in (np.complex64,np.complex128):
            for n in (1,35,753):
                a = self.matrix(n,dtype)
                size = n*(n+1)//2*a.dtype.itemsize
                pool = Spool(self.files,size)
                cfg = Settings(a.dtype,1.e-5,128,96,Budget(100_000_000),None,spool=pool,
                               symmetric=True,pack_scratch=dtype==np.complex64)
                tri = cfg.store(a,diagonal=True)
                self.assertIs(type(tri),Triangle)
                self.assertEqual(size,pool.end)
                self.assertEqual(pool.room,0)
                self.assertEqual(tri.nbytes,a.nbytes)
                if n>700:
                    self.assertGreater(len(tri.buffers),1)
                b = tri.read()
                np.testing.assert_array_equal(a,b)
                self.assertTrue(b.flags.f_contiguous)
                self.assertEqual(pool.report()['triangle_output_bytes'],size)
                self.assertEqual(pool.report()['triangle_input_bytes'],a.nbytes)
                tri.release()
                self.assertEqual(pool.live,0)
                with self.assertRaisesRegex(ValueError,'released'):
                    tri.read()
                with self.assertRaisesRegex(ValueError,'twice'):
                    tri.release()

    def test_hard_cap_and_exact_test(self):
        a = self.matrix(602,complex)
        with self.assertRaisesRegex(ValueError,'disk space'):
            Triangle(Spool(self.files,Triangle.size(a)-1),a)
        pool = Spool(self.files,Triangle.size(a))
        with self.assertRaisesRegex(ValueError,'square'):
            Triangle(pool,a[:-1])
        a[0,-1] += 1.e-12
        with self.assertRaisesRegex(ValueError,'symmetry'):
            Triangle(pool,a)
        self.assertEqual(pool.live,0)
        self.assertEqual(pool.triangle_raw,0)
        a[0,-1] = a[-1,0]
        statuses = iter([False,False,True])
        pool.cancel = lambda:next(statuses)
        with self.assertRaises(InterruptedError):
            Triangle(pool,a)
        self.assertEqual(pool.live,0)
        pool.cancel = None
        p = Triangle(pool,a)
        pool.cancel = lambda:True
        with self.assertRaises(InterruptedError):
            p.read()
        p.release()
        self.assertEqual(pool.live,0)
