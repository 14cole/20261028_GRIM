"""Faults between tile compression and the release of 2D solutions."""
import pickle
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from scipy import sparse

from ghost_backend.compressed.factor import CompressedFactor
from ghost_backend.compressed.operator import StreamedOperator, _array_crc
from ghost_backend.compressed.polarization_cache import SpooledOperator
from ghost_backend.compressed.projection import project_operator
from ghost_backend.compressed.retained_storage import RetainedOperatorSpool
from ghost_backend.compressed.tile_processes import _compressor
from ghost_backend.execution.errors import OperatorIntegrityError


class Source:
    calls = entries = dropped_routes = 0

    def __init__(self, matrix):
        self.n = len(matrix)
        self.matrix = matrix

    def get_with_error(self, rows, cols):
        self.calls += 1
        self.entries += len(rows)*len(cols)
        return self.matrix[np.ix_(rows, cols)], np.zeros((len(rows), len(cols)))


class Tiles(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(275)
        self.n = n = 96
        a = rng.normal(size=(n, 2)) + 1j*rng.normal(size=(n, 2))
        matrix = a @ rng.normal(size=(2, n)) / n + np.diag(3. + 1j*rng.random(n))
        self.xy = rng.normal(size=(n, 2))
        self.b = rng.normal(size=(n, 3)) + 1j*rng.normal(size=(n, 3))
        self.src = Source(matrix)

    def operator(self, **kwargs):
        return StreamedOperator(self.src, self.xy, tile=24, **kwargs)

    def test_prepared_worker_and_reused_pilot_preserve_the_checksum(self):
        for pilot in (True, False):
            h = self.operator(assemble=False)
            worker = pickle.loads(pickle.dumps(_compressor(h)))
            ids = h.groups[0]
            block = worker.compress_tile(0, 0, *self.src.get_with_error(ids, ids))
            block = pickle.loads(pickle.dumps(block))
            block[3][0][0, 0] += .01
            with self.subTest(pilot=pilot), self.assertRaisesRegex(OperatorIntegrityError, 'during assembly'):
                if pilot:
                    h.pilot_tiles[0, 0] = block
                    h.assemble_tiles(self.src)
                else:
                    h.store_tile(block)
                    for j, cols in enumerate(h.groups):
                        for i, rows in enumerate(h.groups):
                            if i or j:
                                h.add_tile(i, j, *self.src.get_with_error(rows, cols))
                    h.finalize(self.src)

    def test_unchanged_operator_and_storage_accounting(self):
        checked, original = self.operator(), self.operator(verify_tiles=False)
        self.assertEqual(checked.bytes-original.bytes, 4*len(checked.tiles))
        self.assertIn('tile_integrity', checked.evidence)
        self.assertNotIn('tile_integrity', original.evidence)
        count = self.src.calls
        for trans in (0, 1, 2):
            np.testing.assert_array_equal(checked.matmul(self.b, trans), original.matmul(self.b, trans))
        checked.verify_integrity('test')
        self.assertEqual(count, self.src.calls)
        x = CompressedFactor(checked).solve(self.b)
        np.testing.assert_allclose(self.src.matrix @ x, self.b, rtol=1e-11, atol=1e-12)

    def test_dense_and_both_factors_before_factorization(self):
        for key, side in (((0, 0), 0), ((1, 0), 0), ((1, 0), 1)):
            h = self.operator()
            self.assertEqual(h.tiles[key][1] is None, key == (0, 0))
            h.tiles[key][side][0, 0] += .01
            with self.subTest(key=key, side=side), self.assertRaisesRegex(OperatorIntegrityError, 'before factorization'):
                CompressedFactor(h)

    def test_changed_indices_or_tile_placement(self):
        for name in ('order', 'local_id', 'group_id', 'groups', 'group_slices', 'tiles'):
            h = self.operator()
            data = getattr(h, name)
            if name == 'tiles':
                data[0, 0], data[1, 1] = data[1, 1], data[0, 0]
            elif name == 'group_slices':
                h.group_slices = data[::-1]
            elif name == 'groups':
                data.reverse()
            else:
                data[0] += 1
            with self.subTest(name=name), self.assertRaises(OperatorIntegrityError):
                h.verify_integrity('test')

    def test_late_damage_after_last_residual(self):
        h = self.operator()
        f = CompressedFactor(h)
        original = f.relative_errors

        def damaged(*args):
            answer = original(*args)
            h.tiles[0, 0][0][0, 0] += .01
            return answer

        with patch.object(f, 'relative_errors', damaged), self.assertRaisesRegex(
                OperatorIntegrityError, 'before solution release'):
            f.solve(self.b)

    def test_streamed_reconstruction_checks_each_cut(self):
        from ghost_backend.twod import fields, solver
        from ghost_backend.linalg import sweep
        h = self.operator()
        cuts = []

        def reconstruct(factor, rhs, *args, **kwargs):
            if cuts:
                factor.a.tiles[0, 0][0][0, 0] += .01
            factor.relative_residual = np.zeros(rhs.shape[1])
            return rhs

        with patch.object(fields, 'configured_batch_size', return_value=1), \
             patch('ghost_backend.twod.assembly.kernels.GridProjection'), \
             patch.object(solver, '_farfield_linear_density_many', return_value=np.ones((1, 2))), \
             patch.object(sweep, 'solve', reconstruct), self.assertRaisesRegex(
                 OperatorIntegrityError, 'before solution release'):
            fields.solve_fields(SimpleNamespace(nodes=list(range(self.n))), h, 1., [0., 1.],
                                lambda a: self.b[:, :1], None, 'test', observation_angles=[0., 1.],
                                receive_cut=lambda i, *args: cuts.append(i))
        self.assertEqual(cuts, [0])

    def test_partner_and_polynomial_spools_do_not_reset_worker_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            class DamageBeforeWrite(SpooledOperator):
                def store_tile(self, block):
                    if block[:2] == (0, 0):
                        block[3][0][0, 0] += .01
                    super().store_tile(block)
            disk = DamageBeforeWrite(self.src, self.xy, directory=directory, tile=24)
            with self.assertRaisesRegex(OperatorIntegrityError, 'partner reload'):
                disk.load()
            h = self.operator()
            h.tiles[0, 0][0][0, 0] += .01
            spool = RetainedOperatorSpool(h, directory)
            with self.assertRaisesRegex(OperatorIntegrityError, 'polynomial reload'):
                spool.restore()
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_projection_does_not_certify_damaged_source(self):
        h = self.operator()
        h.tiles[0, 0][0][0, 0] += .01
        with self.assertRaisesRegex(OperatorIntegrityError, 'polynomial projection'):
            project_operator(h, sparse.eye(self.n), self.xy, 2**24, tile=24)

    def test_canonical_bytes_for_strided_and_empty_factors(self):
        for a in (np.empty((0, 8), complex), np.empty((8, 0), complex),
                  np.arange(128*1024, dtype=np.float64).reshape(1024, 128).T[:, ::2]):
            self.assertEqual(_array_crc(a, 0), _array_crc(a.copy(), 0))
