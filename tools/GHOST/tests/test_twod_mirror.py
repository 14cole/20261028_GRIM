"""Check full-space accuracy and safe fallback of the 2D reflection split."""
import os
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import mirror, residual_spool
from ghost_backend.linalg.dense import DenseFactor
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.solver import solve_bistatic_rcs_2d
from scripts.benchmark_twod import geometry


class ReflectionChecks(unittest.TestCase):
    def setUp(self):
        # Two densities share the same positions, including fixed points on
        # y = 3. Nonuniform x values prevent an alternative x reflection.
        self.xy = np.tile([[0., 2.], [1., -1.], [4., 3.], [0., 4.], [1., 7.]], (2, 1))
        self.blocks = ((0, 5), (5, 5))
        self.target = np.array([3, 4, 2, 0, 1, 8, 9, 7, 5, 6])
        rng = np.random.default_rng(1003)
        a = rng.normal(size=(10, 10)) + 1j*rng.normal(size=(10, 10))
        a += a[np.ix_(self.target, self.target)]
        a += 25*np.eye(10)
        # Non-Hermitian with different row and column scales.
        a[5:] *= 1.e-2
        a[:, [1, 4]] *= 1.e-2
        self.a = np.asfortranarray(a)
        self.b = rng.normal(size=(10, 6)) + 1j*rng.normal(size=(10, 6))
        self.b[:, -1] = 0.
        self.b[:, -2] *= 1.e-9
        for setting in (patch.object(mirror, 'MIN_UNKNOWNS', 1),
                        patch.dict(os.environ, GHOST_2D_MIRROR_LU='1', GHOST_HIERARCHICAL_MIN_UNKNOWNS='0')):
            setting.start()
            self.addCleanup(setting.stop)

    def factor(self, storage='memory', owned=True):
        with execution_scope(dict(factorization='dense', dense_residual_storage=storage)):
            f = DenseFactor(self.a, {}, coordinates=self.xy, coordinate_blocks=self.blocks, owned_matrix=owned)
        self.addCleanup(f.close)
        return f

    def test_matching_and_duplicate_interface_points(self):
        target, axis = mirror.reflection(self.xy, self.blocks)
        self.assertEqual(axis, 1)
        np.testing.assert_array_equal(target, self.target)
        self.assertIsNone(mirror.reflection(self.xy, ((0, 10),)))
        self.xy[:, :] = self.xy[:, ::-1]
        target, axis = mirror.reflection(self.xy, self.blocks)
        self.assertEqual(axis, 0)
        np.testing.assert_array_equal(target, self.target)
        self.xy[0, 0] += .01
        self.assertIsNone(mirror.reflection(self.xy, self.blocks))

    def test_full_space_inverse_and_condition_probes(self):
        original = self.a.copy()
        f = self.factor()
        self.assertEqual(f.event['factor_variant'], 'mirror_lu')
        self.assertEqual(f.event['factor_rebuilds'], 0)
        self.assertEqual(f.mirror.evidence['factor_bytes'], 16 * (6**2 + 4**2))
        for op, trans in ((original, 0), (original.T, 1), (original.conj().T, 2)):
            expected = np.linalg.solve(op, self.b)
            for b, x in ((self.b, expected), (self.b[:, 0], expected[:, 0])):
                np.testing.assert_allclose(f.mirror.solve(b, trans), x, rtol=1.e-12, atol=0.)
                np.testing.assert_allclose(f.mirror.probe(original, b, trans), x, rtol=1.e-12, atol=0.)
                if trans == 0:
                    np.testing.assert_allclose(f.solve(b), x, rtol=1.e-12, atol=0.)
        np.testing.assert_array_equal(self.a, original)
        full = self.factor(owned=False)
        self.assertIsNone(full.mirror)
        self.assertAlmostEqual(f.diagnostics['condition_est']/full.diagnostics['condition_est'], 1., places=12)

    def test_coefficients_override_symmetric_geometry(self):
        # Break a single fixed-column interaction, leaving all points symmetric.
        self.a[4, 7] += .002j
        f = self.factor()
        self.assertIsNone(f.mirror)
        self.assertIn('defect', f.fallback_reason)
        np.testing.assert_allclose(f.solve(self.b), np.linalg.solve(self.a, self.b), rtol=1.e-12)

    def test_ineligible_solvers_and_opt_out(self):
        with patch.dict(os.environ, GHOST_2D_MIRROR_LU='0'):
            self.assertIsNone(self.factor().mirror)
        with patch.object(mirror, 'MIN_UNKNOWNS', 11):
            self.assertIsNone(self.factor().mirror)
        with linear_precision('mixed'):
            self.assertIsNone(self.factor().mirror)
        a = self.a.copy()
        f = self.factor('disk')
        self.assertIsNone(f.mirror)
        self.assertEqual(f.event['residual_storage'], 'disk')
        np.testing.assert_allclose(f.solve(self.b), np.linalg.solve(a, self.b), rtol=1.e-12)
        f.restore_original()
        np.testing.assert_array_equal(a, self.a)

    def test_failed_allocation_and_singular_half_release_reservation(self):
        pending = residual_spool._PENDING_WORKSPACE_BYTES
        for stage, error in (('_project', MemoryError()), ('strict_lu_factor', np.linalg.LinAlgError('zero pivot'))):
            with self.subTest(stage=stage), patch.object(mirror, stage, side_effect=error):
                f = self.factor()
                self.assertIsNone(f.mirror)
                self.assertEqual(residual_spool._PENDING_WORKSPACE_BYTES, pending)
                np.testing.assert_allclose(self.a @ f.solve(self.b), self.b, rtol=1.e-11)

    def test_admission_refusal_and_cancellation_are_not_bypassed(self):
        pending = residual_spool._PENDING_WORKSPACE_BYTES
        with patch.object(residual_spool, 'copy_fits', return_value=False), patch.object(mirror, '_project') as pack:
            with self.assertRaises(MemoryError):
                self.factor()
            pack.assert_not_called()
        with patch.object(mirror, '_project', side_effect=InterruptedError('canceled')):
            with self.assertRaises(InterruptedError):
                self.factor()
        self.assertEqual(residual_spool._PENDING_WORKSPACE_BYTES, pending)

    def test_failed_condition_and_rhs_rebuild_full_lu(self):
        with patch.object(mirror.MirrorLU, 'probe', side_effect=np.linalg.LinAlgError('stalled')):
            f = self.factor()
            self.assertIsNone(f.mirror)
            self.assertIn('condition check', f.fallback_reason)
            self.assertIn('scaled_lu', f.diagnostics['condition_method'])
        f = self.factor()
        with patch.object(f.mirror, 'solve', side_effect=lambda b: np.zeros_like(b)):
            x = f.solve(self.b)
        self.assertIsNone(f.mirror)
        self.assertEqual(f.event['factor_rebuilds'], 1)
        self.assertIn('full LU', f.event['mirror']['fallback'])
        np.testing.assert_allclose(x, np.linalg.solve(self.a, self.b), rtol=1.e-12)

    def test_full_space_refinement_corrects_projection_error(self):
        f = self.factor()
        original = f.mirror.solve
        with patch.object(f.mirror, 'solve', side_effect=lambda b: original(b) * (1. + 1.e-10)):
            x = f.solve(self.b)
        self.assertIsNotNone(f.mirror)
        self.assertGreater(f.diagnostics['linear_refinement_steps'], 0)
        self.assertLess(f.relative_residual.max(), 1.e-12)
        np.testing.assert_allclose(x, np.linalg.solve(self.a, self.b), rtol=1.e-12)

    def test_real_airfoil_bistatic_with_nonsymmetric_looks(self):
        snapshot, directory = geometry(case='airfoil-bistatic')
        with execution_scope(dict(factorization='dense', assembly_threads=1, blas_threads=1,
                                  angle_batch_size=2, mesh_strategy='global'), limit_blas=True):
            def run():
                return solve_bistatic_rcs_2d(snapshot, [.5], [17., 32., 88.], [5., 12., 39., 207.],
                    material_base_dir=directory, compute_condition_number=True)
            with patch.dict(os.environ, GHOST_2D_MIRROR_LU='0'):
                full = run()
            split = run()
        self.assertTrue(split['metadata']['quality_gate']['passed'])
        for ch in ('VV', 'HH'):
            evidence = split['metadata']['mirror_factors'][ch]
            self.assertEqual(len(evidence), 1)
            self.assertNotIn('fallback', evidence[0])
            def fields(result):
                return [complex(r['rcs_amp_real'], r['rcs_amp_imag'])
                        for r in result['co_solved_samples'][ch]]
            np.testing.assert_allclose(fields(split), fields(full), rtol=1.e-10, atol=1.e-12)
