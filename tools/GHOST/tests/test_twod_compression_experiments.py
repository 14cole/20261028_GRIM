"""Opt-in H-matrix experiments must preserve the standard solver and its gates."""
import os
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.compressed import hmatrix as hm
from ghost_backend.linalg.hierarchical import spatial_order


class TruncationTests(unittest.TestCase):
    @staticmethod
    def target(mode, *interfaces, junction=False):
        from types import SimpleNamespace
        tree = SimpleNamespace(experiment=mode)
        layout = dict(ifaces=[dict(r_m=m, r_p=p) for m, p in interfaces],
                      combined_junctions=junction)
        return SimpleNamespace(tree=tree, oracle=SimpleNamespace(layout=layout))

    def test_weighted_multi_interface_only(self):
        for mode in ('standard', 'weighted', 'contact', 'both'):
            for interfaces in [((0, 1), (2, 0)), ((0, 1), (1, 2))]:
                t = self.target(mode, *interfaces)
                expected = .05 if mode == 'weighted' else .5
                self.assertEqual(hm._truncation_fraction([t, t]), expected)

    def test_exclusions_and_mixed_pair(self):
        t = self.target('weighted', (0, 1), (1, 2))
        for interfaces in [(), ((0, 1),), ((0, 1), (1, -1)), ((-1, 0), (1, 2))]:
            other = self.target('weighted', *interfaces)
            self.assertEqual(hm._truncation_fraction([other]), .5)
            self.assertEqual(hm._truncation_fraction([t, other]), .5)
        del t.oracle.layout
        self.assertEqual(hm._truncation_fraction([t]), .5)

    def test_junction_override_preserved(self):
        for mode in ('standard', 'weighted', 'contact', 'both'):
            pair = [self.target(mode), self.target(mode, junction=True)]
            self.assertEqual(hm._truncation_fraction(pair), .05)


class DensitySampleTests(unittest.TestCase):
    def test_trace_and_flux_share_sites_in_tree_order(self):
        x = np.arange(16., dtype=float)
        xy = np.column_stack((x, x*x))
        coords = np.vstack((xy, xy))
        order = (np.arange(32) * 7) % 32
        columns = np.arange(32)[::-1]
        sample = hm._density_sample(coords, order, columns, 10)
        self.assertEqual(len(sample), 10)
        _, counts = np.unique(coords[order[columns[sample]]], axis=0, return_counts=True)
        np.testing.assert_array_equal(counts, np.full(5, 2))
        # Rotation must not replace the supplied order with a coordinate sort.
        rotated = np.column_stack((-coords[:, 1], coords[:, 0]))
        np.testing.assert_array_equal(sample, hm._density_sample(rotated, order, columns, 10))

    def test_mixed_multiplicities_and_split_pairs(self):
        x = np.repeat(np.arange(7), [2, 1, 1, 3, 1, 2, 2])
        coords = np.column_stack((x, x))
        ids = np.arange(len(coords))
        for n in range(len(coords) + 1):
            for count in range(n + 1):
                sample = hm._density_sample(coords, ids, ids[:n], count)
                self.assertEqual(sample.shape, (count,))
                self.assertTrue(np.all(np.diff(sample) > 0))
                self.assertTrue(np.all((0 <= sample) & (sample < n)))

    def test_close_distinct_sites_keep_spread(self):
        x = np.arange(12., dtype=float)
        x[5] = np.nextafter(x[4], np.inf)
        ids = np.arange(len(x))
        coords = np.column_stack((x, x))
        np.testing.assert_array_equal(hm._density_sample(coords, ids, ids, 7), hm._spread(7, 12))

    def test_rotated_gap_against_all_dense_rows(self):
        from scripts.benchmark_twod_asymmetric import audit
        with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT='weighted'):
            report = audit('rotated80')
        self.assertEqual(report['experiment'], 'weighted')
        self.assertEqual(sum(r['columns'] for r in report['checks']), 144)
        for batch in report['checks']:
            self.assertLessEqual(batch['physical'], 1e-12)
            self.assertLessEqual(batch['equilibrated'], 1e-12)
        for error in report['relative_peak_error'].values():
            self.assertLessEqual(error, 1e-10)


class ContactOrderingTests(unittest.TestCase):
    def test_parallel_faces(self):
        y = np.linspace(-1., 1., 160)
        face = np.column_stack([np.full_like(y, .002), y])
        edge = np.column_stack([np.full_like(y, 2.), y])
        original = np.vstack([edge, face, -face, -edge] * 2)
        for xy in (original, original[:, ::-1], original*4.2 + 37.):
            ids = np.arange(len(xy))
            with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT='standard'):
                baseline = hm.ClusterTree(xy, np.zeros(len(xy)), 128)
            np.testing.assert_array_equal(baseline.order, spatial_order(xy, ids))
            axis = np.argmax(np.ptp(xy, axis=0))
            self.assertTrue(np.all(xy[baseline.order[:640], axis] < np.mean(xy[:, axis])))
            with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT='contact'):
                tree = hm.ClusterTree(xy, np.zeros(len(xy)), 128)
            np.testing.assert_array_equal(tree.order, spatial_order(xy, ids, contact=True))
            np.testing.assert_array_equal(np.sort(tree.order), ids)
            side = tree.position < len(xy)//2
            np.testing.assert_array_equal(side, np.tile(np.repeat([False, True, True, False], 160), 2))

    def test_distant_or_misaligned_faces_keep_their_axis(self):
        y = np.linspace(-1., 1., 300)
        for gap, dy in ((.2, 0.), (.002, 3.)):
            edge = np.column_stack([np.full_like(y, 5.), y])
            face = np.column_stack([np.full_like(y, gap), y])
            xy = np.vstack([edge, face, -face + [0., dy], -edge])
            ids = np.arange(len(xy))
            np.testing.assert_array_equal(spatial_order(xy, ids, 600, contact=True),
                                          spatial_order(xy, ids, 600))

    def test_crossings_are_not_extended_faces(self):
        # Eight unrelated crossings with many density copies per point.
        y = np.repeat(np.linspace(-1., 1., 8), 40)
        xy = np.vstack([np.column_stack((np.full_like(y, x), y))
                        for x in (-2., -.002, .002, 2.)])
        ids = np.arange(len(xy))
        np.testing.assert_array_equal(spatial_order(xy, ids, 640, contact=True),
                                      spatial_order(xy, ids, 640))

    def test_middle_child_must_not_cut_two_other_gaps(self):
        y = np.linspace(-1., 1., 160)
        xy = np.vstack([np.column_stack((np.full_like(y, x), y))
                        for x in (-4., -3.001, -2.999, -.001, .001, 2.999, 3.001, 4.)])
        ids = np.random.default_rng(641).permutation(len(xy))
        for points in (xy, xy[:, ::-1], 1.e-3*xy + 5.):
            np.testing.assert_array_equal(spatial_order(points, ids, 640, contact=True),
                                          spatial_order(points, ids, 640))

    def test_mode_checked_before_backend_selection(self):
        from ghost_backend.execution.options import from_environment, validate_options
        with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT='typo'):
            with self.assertRaisesRegex(ValueError, 'GHOST_HMATRIX_EXPERIMENT'):
                from_environment()
            with self.assertRaisesRegex(ValueError, 'GHOST_HMATRIX_EXPERIMENT'):
                validate_options({'factorization': 'dense'})


    def test_long_strip_and_odd_size(self):
        y = np.linspace(-1., 1., 270)
        face = np.column_stack([np.full_like(y, .002), y])
        xy = np.vstack([[-3., 0.], face, -face, [3., 0.], [4., 0.]])
        ids = np.arange(len(xy))
        order = spatial_order(xy, ids, 300, contact=True)
        np.testing.assert_array_equal(np.sort(order), ids)
        self.assertLess(np.max(xy[order[:271], 1]), .001)
        self.assertGreater(np.min(xy[order[271:], 1]), -.001)

    def test_odd_and_degenerate_clusters(self):
        rng = np.random.default_rng(1)
        for n in (511, 512, 513, 1095):
            for dims in (2, 3):
                points = rng.normal(size=(n, dims))
                points[:n//2] = 0
                ids = rng.permutation(n)
                old = ids.copy()
                perm = spatial_order(points, ids, contact=True)
                np.testing.assert_array_equal(np.sort(perm), np.arange(n))
                np.testing.assert_array_equal(ids, old)
                np.testing.assert_array_equal(perm, spatial_order(points, ids, contact=True))
                np.testing.assert_array_equal(spatial_order(points*0, ids, contact=True), ids)
                if dims == 3:
                    np.testing.assert_array_equal(perm, spatial_order(points, ids))

    def test_unknown_mode_is_rejected(self):
        with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT='typo'):
            with self.assertRaisesRegex(ValueError, 'GHOST_HMATRIX_EXPERIMENT'):
                hm.ClusterTree(np.zeros((4, 2)), np.zeros(4), 2)


class MatrixOracle:
    def __init__(self, matrix):
        self.matrix = matrix
        self.n = len(matrix)

    def get_with_error(self, rows, columns):
        block = self.matrix[np.ix_(rows, columns)]
        return block, np.zeros(block.shape)


class AdaptiveFitTests(unittest.TestCase):
    def test_contact_only_tightens_unweighted_regional_fits(self):
        from types import SimpleNamespace
        def region(*pairs):
            return SimpleNamespace(layout={'ifaces': [dict(r_m=a, r_p=b) for a, b in pairs]})
        regional = region((0, 1), (2, 0))
        for mode in ('contact', 'standard', 'both', 'weighted'):
            with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT=mode,
                            GHOST_HMATRIX_COATING_ACCURACY='standard'):
                expected = 1e-13 if mode == 'contact' else hm.TOLERANCE
                self.assertEqual(hm.fit_tolerance(regional), expected)
                self.assertEqual(hm.fit_tolerance(SimpleNamespace()), hm.TOLERANCE)
                self.assertEqual(hm.fit_tolerance(region((0, 1))), hm.TOLERANCE)
                mixed = region((-1, 1), (0, 1), (0, 2))
                self.assertEqual(hm.fit_tolerance(mixed), hm.TOLERANCE)
        with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT='contact',
                        GHOST_HMATRIX_COATING_ACCURACY='invalid'):
            with self.assertRaisesRegex(ValueError, 'GHOST_HMATRIX_COATING_ACCURACY'):
                hm.fit_tolerance(regional)

    def test_weight_bounds_and_unit_invariance(self):
        peaks = np.array([1., .25, 1/16, 1/256, 1.e-8, 0.])
        for scale in (1.e-100, 1., 1.e100):
            np.testing.assert_allclose(hm._fit_multiplier(peaks*scale), [1., 1., 2., 8., 8., 8.])
        np.testing.assert_array_equal(hm._fit_multiplier(np.zeros(3)), np.ones(3))

    def test_weak_equation_and_weak_source(self):
        # This direct SVD would lose the weak off-diagonal direction at
        # the standard truncation threshold. Exercise both orientations.
        n = 128
        x = np.r_[np.linspace(0., .1, n//2), np.linspace(1., 1.1, n//2)]
        xy = np.column_stack([x, np.zeros(n)])
        matrix = np.diag(np.where(np.arange(n) % 2 == 0, 1., 1.e-4)).astype(complex)
        matrix[3, -3] = 2.e-13 + 1.e-13j
        matrix[4, -1] = 1.e-3
        matrix[-4, 2] = -.01j
        ids = np.arange(n)
        for values in (matrix, matrix.T):
            with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT='weighted'):
                h = hm.HMatrixOperator(MatrixOracle(values), xy, leaf=64)
            self.assertTrue(h.direct_svd_lists)
            self.assertEqual(h.tolerance, hm.TOLERANCE)
            np.testing.assert_allclose(h.get(ids, ids), values, atol=1.e-15, rtol=1.e-13)
            np.testing.assert_array_equal(h.compression_rows, np.ones(n))
            np.testing.assert_array_equal(h.compression_columns, np.ones(n))

    def test_cross_fit_recovers_physical_coefficients(self):
        n = 384
        ids = np.arange(n)
        xy = np.column_stack([np.r_[np.linspace(0., .1, n//2),
                                    np.linspace(1., 1.1, n//2)], np.zeros(n)])
        amp = np.where(ids % 3, 1., .001)
        values = np.outer(amp * np.exp(.3j*ids), amp[::-1]) + np.diag(amp*amp[::-1])
        rng = np.random.default_rng(43)
        rhs = rng.normal(size=(n, 3)) + 1j*rng.normal(size=(n, 3))
        for mode in ('standard', 'both'):
            with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT=mode), patch.object(
                    hm, 'DENSE_LIST_ENTRIES', 0):
                h = hm.HMatrixOperator(MatrixOracle(values), xy, leaf=n//2)
            self.assertTrue(h.far)
            self.assertEqual(h.direct_svd_lists, 0)
            self.assertEqual(h.evidence['experiment'], mode)
            np.testing.assert_allclose(h @ rhs, values @ rhs, atol=1.e-11, rtol=1.e-12)

    def test_forecast_includes_scan_workspace(self):
        x = np.r_[np.linspace(0., .1, 64), np.linspace(1., 1.1, 64)]
        xy = np.column_stack([x, np.zeros(len(x))])
        with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT='standard'):
            standard = hm.forecast_storage(xy, None, 1., leaf=64)
        with patch.dict(os.environ, GHOST_HMATRIX_EXPERIMENT='weighted'):
            weighted = hm.forecast_storage(xy, None, 1., leaf=64)
        self.assertGreater(weighted['assembly_workspace_bytes'], standard['assembly_workspace_bytes'])
        self.assertEqual(weighted['operator_bytes'], standard['operator_bytes'])
