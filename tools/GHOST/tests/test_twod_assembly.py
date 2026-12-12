"""Far-quadrature dispatch, independent panel reference and streaming checks."""
import unittest
from unittest.mock import patch
import numpy as np

from ghost_backend.twod import operators as op
from ghost_backend.twod.assembly.native import far
from scripts.check_twod_far_quadrature import compare, table
from scripts.benchmark_twod_matrix_free import StreamedProduct
from scripts.benchmark_twod_asymmetric import geometry
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod.solver import solve_monostatic_rcs_2d


class SeparationMasks(unittest.TestCase):
    def test_calibrated_boundaries_and_holes(self):
        ratios = np.tile([2., 3., 4.999, 5., 7., 9.999, 10., 13.], (128, 1))
        mask = ratios >= 3.
        mask[::3, 6:] = False
        previous = mask.copy()
        groups = list(op._far_order_masks(mask, ratios, 3., 7, lambda r: 6 if r < 10 else 5))
        self.assertEqual([q for q, _ in groups], [5, 6, 7])
        np.testing.assert_array_equal(sum(m.astype(int) for _, m in groups), mask.astype(int))
        for order, selected in groups:
            correct = np.where(ratios >= 10, 5, np.where(ratios >= 5, 6, 7))
            self.assertTrue(np.all(correct[selected] == order))
        np.testing.assert_array_equal(mask, previous)

    def test_no_split_for_equal_orders_small_tiles_or_uncalibrated_spacing(self):
        for n, minimum in [(32, 3.), (128, 1.), (128, 10.), (128, 3.)]:
            mask = np.ones((n, 9), bool)
            groups = list(op._far_order_masks(mask, np.full(mask.shape, 14.), minimum, 8,
                                              lambda r: 8 if n == 128 and minimum == 3. else 5))
            self.assertEqual(len(groups), 1)
            self.assertIs(groups[0][1], mask)


@unittest.skipUnless(far.library() is not None, 'native far kernel unavailable')
class NativeComparisons(unittest.TestCase):
    def test_independent_integrals(self):
        for degree, k, ratio in ((1, .45, 5.), (2, .75-.3j, 10.), (3, .25-1.2j, 12.)):
            _, errors = compare(k, ratio, degree, .2, 1.2, .5)
            self.assertLess(max(errors.values()), 1e-12)

    def test_disjoint_masks_share_output(self):
        rng = np.random.default_rng(933)
        for q in (4, 5, 6, 7, 8, 9):
            nodes, weights = op._get_quadrature(q)
            phi = op._polynomial_values(nodes, 1)
            obs = rng.random((11, q, 2))
            src = rng.random((9, q, 2))+3.
            args = (table(.4), .4, obs, src, weights, phi, obs[:, 0], src[:, 0])
            flags = (True, True, True, True)
            mask = rng.random((11, 9)) < .6
            select = rng.random((11, 9)) < .5
            full = far.far_block(*args, mask, *flags)
            first = far.far_block(*args, mask & select, *flags)
            result = far.far_block(*args, mask & ~select, *flags, out=first)
            self.assertIs(result, first)
            for a, b in zip(full, result):
                np.testing.assert_array_equal(a, b)
            with self.assertRaises(ValueError):
                far.far_block(*args, mask, *flags, out=(first[0][:, :, ::-1], *first[1:]))
            with self.assertRaises(ValueError):
                far.far_block(*args, mask, *flags, out=(None, *first[1:]))

    def test_late_fallback_replaces_all_masks_and_respects_fixed_order(self):
        scene, directory, _, units = geometry('step')
        original = far.far_block
        calls = []

        def fail_after_first(*args, out=None):
            calls.append((len(args[4]), out is not None))
            if out is not None:
                for block in out:
                    if block is not None:
                        block.fill(np.nan)
                return None
            return original(*args)

        def solve(kernel, **settings):
            opts = dict(basis_order=1, mesh_strategy='global', factorization='dense',
                        assembly_threads=1, blas_threads=1, **settings)
            with patch.object(far, 'far_block', kernel), execution_scope(opts, limit_blas=True):
                result = solve_monostatic_rcs_2d(scene, [15.], [15., 73.],
                                                material_base_dir=directory, geometry_units=units)
            self.assertTrue(result['metadata']['quality_gate']['passed'])
            return np.array([complex(row['rcs_amp_real'], row['rcs_amp_imag'])
                             for row in result['samples']])

        fallback = solve(fail_after_first)
        self.assertTrue(any(second for _, second in calls))
        reference = solve(lambda *args, **kwargs: None)
        np.testing.assert_allclose(fallback, reference, rtol=1e-12, atol=1e-14)
        calls.clear()
        fixed = solve(fail_after_first, far_grading=False, far_quadrature_order=16)
        self.assertEqual(set(calls), {(16, False)})
        self.assertLess(np.max(abs(fixed-reference)), 1e-10*np.max(abs(reference)))

    def test_below_table_discards_partial_tile(self):
        nodes, weights = op._get_quadrature(5)
        phi = op._polynomial_values(nodes, 1)
        obs, src = np.zeros((1, 5, 2)), np.ones((2, 5, 2))
        src[1] = 0.
        tab = table(.5)
        bounds = tab.bounds.copy()
        bounds[0] = 1.1e-12
        with patch.object(tab, 'bounds', bounds):
            result = far.far_block(tab, .5, obs, src, weights, phi, obs[:, 0], src[:, 0],
                                   np.ones((1, 2), bool), False, True, True, False)
            self.assertIsNone(result)


class StreamedChecks(unittest.TestCase):
    def test_disordered_complex_action_and_cancellation(self):
        rng = np.random.default_rng(712)
        matrix = rng.normal(size=(29, 29))+1j*rng.normal(size=(29, 29))

        class Oracle:
            def get_with_error(self, rows, cols):
                return matrix[np.ix_(rows, cols)], np.zeros((len(rows), len(cols)))

        op = StreamedProduct(Oracle(), rng.permutation(29), lambda: None, width=8)
        for shape in ((29,), (29, 3)):
            x = rng.normal(size=shape)+1j*rng.normal(size=shape)
            np.testing.assert_allclose(op(x), matrix @ x, rtol=1e-13, atol=1e-13)
            self.assertEqual(op.max_tile_bytes, 8*8*24)

        def cancel():
            raise InterruptedError()

        op.checkpoint = cancel
        with self.assertRaises(InterruptedError):
            op(x)


if __name__ == '__main__':
    unittest.main()
