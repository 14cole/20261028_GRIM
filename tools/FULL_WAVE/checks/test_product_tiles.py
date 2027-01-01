"""Prototype BLAS tiles with strided operands, cancellation and a symmetric result."""
from itertools import product
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from . import product_tiles as tiles


class ProductBlocks(TestCase):
    def test_plans(self):
        for m,n,k in product((15,200,1283,60001),(40,400,4256),(93,481,9547,59231)):
            for depth in tiles.DEPTH.values():
                h,w,d = tiles.plan(m,n,k,depth)
                self.assertTrue(0<h<=m and 0<w<=n and 0<d<=k)
                self.assertLessEqual(h*w*d,tiles.WORK)

    @staticmethod
    def array(rng,n,m,dtype,order):
        a = rng.standard_normal((n,m))+1j*rng.standard_normal((n,m))
        return np.array(a,dtype=dtype,order=order)

    def test_views_and_updates(self):
        rng = np.random.default_rng(127)
        with patch.object(tiles,'WORK',65536):
            for left,right,dtype in product('CF','CF',(np.complex64,np.complex128)):
                a = self.array(rng,101,115,dtype,left)[1:-1,2:-2]
                b = self.array(rng,117,80,dtype,right)[3:-3,1:-2]
                source = self.array(rng,106,86,dtype,'F')
                ref = a@b
                tol = 1.e-4 if dtype==np.complex64 else 2.e-12
                for depth in (40,1024):
                    for sign in (False,True):
                        dst = source.copy(order='F')
                        take = dst[3:-4,4:-5]
                        result = tiles.tiled(a,b,None,depth=depth,negative=sign,dest=take)
                        self.assertIs(result,take)
                        expected = -ref if sign else ref
                        control = source.copy(order='F')
                        control[3:-4,4:-5] += expected
                        np.testing.assert_allclose(dst,control,atol=tol,rtol=tol)
                        np.testing.assert_allclose(tiles.tiled(a,b,None,depth=depth,negative=sign),expected,
                                                   atol=tol,rtol=tol)
                np.testing.assert_allclose(tiles.three(a,b,None),ref,atol=tol,rtol=tol)

    def test_half_and_stop(self):
        rng = np.random.default_rng(188)
        a = self.array(rng,97,114,np.complex128,'C')
        with patch.object(tiles,'WORK',8192):
            for depth in (32,256):
                b = tiles.tiled(a,a.T,None,depth=depth,mirror=True)
                np.testing.assert_allclose(b,a@a.T,atol=1.e-12)
                with self.assertRaises(InterruptedError):
                    tiles.tiled(a,a.T,lambda:True,depth=depth)
