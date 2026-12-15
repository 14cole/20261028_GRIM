"""Tests for private adjoint and correction storage in the H-matrix inverse."""
from contextlib import nullcontext
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy import linalg as la

from ghost_backend.compressed.hmatrix_factor import _RangeBlock
from ghost_backend.compressed.inverse import CompressedSystem
from ghost_backend.linalg import hierarchical as hf


class _Operator:
    def __init__(self, value):
        self.value = value

    def _within(self, *args):
        return {}

    def range_workspace_bytes(self, *args, **kwargs):
        return 0

    def range_matmul(self, *args, adjoint=False, **kwargs):
        return (self.value.conj().T if adjoint else self.value) @ args[-1]


class PrivateWorkspace(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(314)
        def z(m, n):
            return rng.normal(size=(m, n)) + 1j*rng.normal(size=(m, n))
        self.a = z(215, 47) @ z(47, 201)
        self.a.flags.writeable = False
        self.q = z(215, 75)
        self.block = _RangeBlock(_Operator(self.a), 0, 215, 0, 201, lambda: None)

    def test_owned_adjoint_detached_from_sources(self):
        previous = self.q.copy()
        out = self.block.project_adjoint(self.q)
        self.assertTrue(out.flags.owndata and out.flags.f_contiguous and out.flags.writeable)
        np.testing.assert_allclose(out, self.a.conj().T @ self.q, atol=1e-11)
        out.fill(0)
        np.testing.assert_array_equal(self.q, previous)
        np.testing.assert_allclose(self.block.project(self.q), self.q.conj().T @ self.a, atol=1e-11)

    def test_borrowed_projection_and_owned_projection(self):
        borrowed = []
        def project(q):
            p = self.block.project(q)
            p.flags.writeable = False
            borrowed.append((p, p.copy()))
            return p
        other = SimpleNamespace(shape=self.a.shape, checkpoint=lambda: None,
                                matmul=self.block.matmul, project=project,
                                product_workspace=lambda *args: 0)
        for seed in (1, 2, 3):
            def compress(block):
                return hf.compress_sampled(block, 1e-8, 100, np.random.default_rng(seed))
            left, right, error = compress(self.block)
            slow_left, slow_right, slow_error = compress(other)
            np.testing.assert_array_equal(borrowed[-1][0], borrowed[-1][1])
            self.assertEqual(error, slow_error)
            self.assertEqual(left.shape[1], 47)
            np.testing.assert_allclose(left @ right, self.a, atol=1e-10, rtol=1e-12)
            np.testing.assert_allclose(left @ right, slow_left @ slow_right, atol=1e-10, rtol=1e-12)

    def test_svd_retry_and_cancellation(self):
        svd = la.svd
        def retry(*args, **kwargs):
            if kwargs.get('lapack_driver') != 'gesvd':
                raise np.linalg.LinAlgError('forced failure')
            return svd(*args, **kwargs)
        with patch.object(hf.la, 'svd', retry):
            u, v, _ = hf.compress_sampled(self.block, 1e-8, 100, np.random.default_rng(73))
        np.testing.assert_allclose(u @ v, self.a, atol=1e-10, rtol=1e-12)
        with patch.object(self.block, 'checkpoint', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.block.project_adjoint(self.q)

    def test_lu_consumes_only_private_fortran_buffer(self):
        owner = SimpleNamespace(checkpoint=lambda: None, reserve=lambda n: None,
                                check_storage=lambda n: None,
                                construction=SimpleNamespace(step=lambda *args: nullcontext()))
        matrix = np.array([[2., 3.], [3., 5.]], complex, order='F')
        for value, consume, write in ((matrix.copy(order='F'), False, True),
                                     (matrix.copy(order='C'), True, True),
                                     (matrix.view(), True, True),
                                     (matrix.copy(order='F'), True, False),
                                     (matrix.copy(order='F'), True, True)):
            value.flags.writeable = write
            factors = CompressedSystem.factor(owner, value, consume=consume)
            if not (consume and write and value.flags.owndata and value.flags.f_contiguous):
                np.testing.assert_array_equal(value, matrix)
            np.testing.assert_allclose(la.lu_solve(factors, matrix), np.eye(2), atol=1e-13)
