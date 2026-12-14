"""Exercise the sheet-only compressed solve correction without geometry I/O."""
import unittest
from unittest.mock import Mock
import numpy as np

from ghost_backend.compressed.hmatrix import HMatrixOperator, HMatrixRejected, SheetCorrectionRejected
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor


class DiagonalOracle:
    def __init__(self, n, sheet):
        self.n = n
        self.kind = 'sheet_dielectric' if sheet else 'test'
        self.diagonal = np.geomspace(.1, 10, n)

    def get_with_error(self, rows, cols):
        a = (rows[:, None] == cols)*self.diagonal[cols]
        return a.astype(complex), np.zeros_like(a)


class CorrectionChecks(unittest.TestCase):
    def setUp(self):
        self.xy = np.column_stack((np.arange(96), np.zeros(96)))
        self.oracle = DiagonalOracle(len(self.xy), True)
        self.a = HMatrixOperator(self.oracle, self.xy, leaf=32)
        self.f = HMatrixFactor.__new__(HMatrixFactor)
        self.f.a = self.a
        self.f.checkpoint = lambda: None
        self.f.event = {'max_backward_error': 0., 'max_sampled_backward_error': 0.}
        self.f.factor = Mock()
        self.f.factor.apply.side_effect = lambda r, **kw: r/self.oracle.diagonal[:, None]
        self.x = np.ones((len(self.xy), 3), complex)
        self.b = self.a.matmul(self.x)
        self.x[2, 1] += .01

    def test_cached_scales_and_rebuild(self):
        base = HMatrixOperator(DiagonalOracle(len(self.xy), False), self.xy, leaf=32)
        self.assertEqual(self.a.bytes - base.bytes, 16*len(self.xy))
        old = self.a.equilibrate()
        self.assertIs(self.a.equilibrate(), old)
        self.oracle.diagonal *= 2
        self.a.rebuild(self.a.tolerance/10)
        self.assertIsNone(self.a._sheet_scaling)
        new = self.a.equilibrate()
        np.testing.assert_allclose(new[0], old[0]*2)
        self.assertEqual(self.a.bytes - base.bytes, 16*len(self.xy))

    def test_reuse_without_extra_products(self):
        self.x.fill(1)
        old = self.a.matmul
        r = old(self.x) - self.b
        self.a.matmul = Mock(side_effect=AssertionError('extra matmul'))
        self.f._sheet_refine(self.x, self.b, r)
        self.f.factor.apply.assert_not_called()

    def test_batch_correction(self):
        r = self.a.matmul(self.x) - self.b
        self.assertGreater(self.f._sheet_errors(self.x, self.b, r).max(), 1e-12)
        self.f._sheet_refine(self.x, self.b, r)
        np.testing.assert_allclose(self.x, 1.)
        self.assertEqual(self.f.event['sheet_corrected_columns'], 3)
        self.assertLess(self.f.event['sheet_checked_error'], 1e-12)

    def test_fail_closed(self):
        r = self.a.matmul(self.x) - self.b
        self.f.factor.apply.side_effect = lambda r, **kw: np.zeros_like(r)
        with self.assertRaises(SheetCorrectionRejected):
            self.f._sheet_refine(self.x, self.b, r)
        with self.assertRaises(HMatrixRejected) as invalid:
            self.f._sheet_refine(self.x, self.b, r*np.nan)
        self.assertNotIsInstance(invalid.exception, SheetCorrectionRejected)

    def test_bad_sample_on_corrected_solution(self):
        r = self.a.matmul(self.x) - self.b
        self.f.sampled_errors = Mock(return_value=np.full(3, 1e-9))
        with self.assertRaises(HMatrixRejected):
            self.f._sheet_refine(self.x, self.b, r)

    def test_equilibrated_errors_handle_zero_and_invalid_norms(self):
        from ghost_backend.linalg.workspace import equilibrated_backward_errors
        x = np.zeros((2, 4), complex)
        r = np.zeros_like(x)
        r[0, 1] = 1.e-305
        x[1, 2] = np.inf
        r[0, 3] = np.nan
        errors = equilibrated_backward_errors(x, np.zeros_like(x), r, (np.ones(2), np.ones(2), 1.))
        np.testing.assert_array_equal(errors, [0., np.inf, np.inf, np.inf])

    def test_reconstruction_checks_weak_equations(self):
        # A weak row can pass both infinity-norm tests on this diagonal
        # operator and still miss the equilibrated 1-norm target.
        self.x.fill(1.)
        self.x[0, 0] += 1.5e-10
        self.x[1, 0] += 1.5e-10
        r = self.a.matmul(self.x) - self.b
        checked, sampled = self.f.reconstruction_errors(self.x, self.b, r)
        self.assertLess(max(sampled), 1.e-12)
        self.assertGreater(max(checked), 1.e-12)

    def test_tile_correction_and_reconstruction(self):
        from ghost_backend.compressed.factor import CompressedFactor
        from ghost_backend.compressed.operator import StreamedOperator
        from ghost_backend.linalg.hierarchical import HierarchicalRejected
        def tiled(sheet):
            source = DiagonalOracle(len(self.xy), sheet)
            source.calls = source.entries = source.dropped_routes = 0
            return StreamedOperator(source, self.xy, tile=len(self.xy))
        operator = tiled(True)
        self.assertEqual(operator.bytes - tiled(False).bytes, len(self.xy)*16)
        self.assertIs(operator.equilibrate(), operator.equilibrate())
        f = CompressedFactor.__new__(CompressedFactor)
        f.a, f.checkpoint, f.factor = operator, self.f.checkpoint, self.f.factor
        f.event = {'max_backward_error': 0.}
        r = operator.matmul(self.x) - self.b
        errors, sampled = f.reconstruction_errors(self.x, self.b, r)
        self.assertIsNone(sampled)
        self.assertGreater(max(errors), 1.e-12)
        f._sheet_refine(self.x, self.b, r)
        self.assertEqual(f.event['sheet_corrected_columns'], 3)
        np.testing.assert_allclose(self.x, 1.)
        self.assertLess(max(f.reconstruction_errors(self.x, self.b, r)[0]), 1.e-12)
        f.factor.apply.side_effect = lambda x, **kw: np.zeros_like(x)
        self.x[0, 0] += .01
        with self.assertRaises(HierarchicalRejected):
            f._sheet_refine(self.x, self.b, operator.matmul(self.x) - self.b)

    def test_high_contrast_bridge_against_full_dense_matrix(self):
        from scripts import benchmark_twod_asymmetric as benchmark
        result = benchmark.audit('sheet40')
        self.assertEqual(result['dofs'], 1571)
        self.assertEqual(sum(c['columns'] for c in result['checks']), 144)
        for check in result['checks']:
            self.assertLessEqual(check['equilibrated'], 1.e-12)
            self.assertLessEqual(check['physical'], 1.e-12)
        for error in result['relative_peak_error'].values():
            self.assertLessEqual(error, 1.e-10)
