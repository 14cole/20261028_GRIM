"""Asymmetric complex operators, H-matrix assembly and inverse regressions."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import scipy.linalg as la

from ghost_backend.compressed import hmatrix as hm, hmatrix_factor as hf
from ghost_backend.compressed.inverse import PreparedAccess


class ArrayOracle:
    def __init__(self, matrix):
        self.matrix = matrix
        self.n = len(matrix)
        self.calls = 0

    def get_with_error(self, rows, cols):
        self.calls += 1
        value = self.matrix[np.ix_(rows, cols)]
        return value, np.zeros(value.shape)


def random_matrix(rng, rows, cols):
    return rng.standard_normal((rows, cols)) + 1j*rng.standard_normal((rows, cols))


class AssemblyChecks(unittest.TestCase):
    def test_two_rectangles_keep_densities_local_at_every_level(self):
        # Two independent TYPE 3 contours, with exterior and interior IDs
        # assigned in separate ranges. No sheet or reflection is needed.
        def rectangle(x0, x1, y0, y1):
            vertices = np.array([[x0, y0], [x0, y1], [x1, y1], [x1, y0]])
            return np.vstack([np.linspace(p, q, 260, endpoint=False)
                              for p, q in zip(vertices, np.roll(vertices, -1, axis=0))])

        points = np.vstack([rectangle(-120, -45, -22, 32), rectangle(55, 115, -25, 28)])
        xy = np.tile(points, (2, 1))
        tree = hm.ClusterTree(xy, np.zeros(len(xy)), hm.leaf_size(xy))
        for i, left in enumerate(tree.left):
            if left < 0:
                continue
            start, cut, stop = tree.start[i], tree.stop[left], tree.stop[i]
            a = tree.order[start:cut] % len(points)
            b = tree.order[cut:stop] % len(points)
            # The exact midpoint may fall inside one coincident pair.
            self.assertLessEqual(len(np.intersect1d(a, b)), 1)

    def test_flat_face_bisection_keeps_coincident_densities_together(self):
        # At a sheet/dielectric junction both body densities share each
        # boundary point, but their global IDs occur in separate ranges.
        # This split has the dimensions of the 1 GHz bridge's failing node.
        from ghost_backend.linalg.hierarchical import spatial_order
        boundary = np.column_stack((np.zeros(400), np.linspace(-1., 1., 400)))
        side = np.column_stack((np.full(147, 2.), np.linspace(-1., 1., 147)))
        xy = np.vstack((-side, boundary, boundary, side))
        ids = np.arange(len(xy))
        for coords in (xy, xy[:, ::-1]):
            tree = hm.ClusterTree(coords, np.zeros(len(ids)), 128)
            np.testing.assert_array_equal(tree.order, spatial_order(coords, ids))
            np.testing.assert_array_equal(np.sort(tree.order), ids)
            self.assertEqual(tree.size(tree.left[0]), 547)
            left = tree.position < 547
            np.testing.assert_array_equal(left[147:547], left[547:947])
            self.assertTrue(left[147:347].all())
            self.assertFalse(left[347:547].any())

    def test_median_ties_preserve_balance_and_stable_exact_duplicates(self):
        from ghost_backend.linalg.hierarchical import spatial_order
        xy = np.array([[-5., 0.], [0., 1.], [0., -1.], [0., 1.],
                       [0., -1.], [0., 0.], [5., 0.]])
        # One split, two coincident pairs and an odd number of nodes.
        ids = np.arange(len(xy))
        np.testing.assert_array_equal(spatial_order(xy, ids, 4), [0, 2, 4, 5, 1, 3, 6])
        # Ties wholly to one side of the cut keep their input order.
        xy[1:5, 0] = [-1., -1., 1., 1.]
        np.testing.assert_array_equal(spatial_order(xy, ids, 4), [0, 1, 2, 5, 3, 4, 6])
        np.testing.assert_array_equal(ids, np.arange(len(xy)))

    def test_separation_includes_panel_support(self):
        def pair(gap):
            # Each padded box has diameter sqrt(5) and panel length .5.
            xy = np.array([[0., 0.], [1., 0.], [2.+gap, 0.], [3.+gap, 0.]])
            tree = hm.ClusterTree(xy, np.full(4, .5), 2)
            left, right = tree.left[0], tree.right[0]
            far, near = tree.partition(hm.ETA)
            return right in far.get(left, []), right in near.get(left, [])
        self.assertEqual(pair(-.1), (False, True))
        self.assertEqual(pair(1.1), (False, True))
        self.assertEqual(pair(1.6), (True, False))
        self.assertEqual(pair(3.), (True, False))
        points = hm.ClusterTree(np.zeros((4, 2)), np.zeros(4), 2)
        self.assertFalse(points.partition(hm.ETA)[0])

    def test_wide_admission_is_limited_on_both_sides(self):
        # Each child spans one unit. At a gap of .6 only the relaxed rule
        # could accept the pair. Odd n puts the larger child on the right.
        def pair(n, gap, eta=hm.ETA):
            x = np.r_[np.linspace(0., 1., n//2), np.linspace(1.+gap, 2.+gap, n-n//2)]
            tree = hm.ClusterTree(np.column_stack((x, np.zeros(n))), np.zeros(n), hm.LEAF)
            a, b = tree.left[0], tree.right[0]
            far, _ = tree.partition(eta)
            self.assertEqual(b in far.get(a, []), a in far.get(b, []))
            return b in far.get(a, [])

        self.assertTrue(pair(2048, .6))
        self.assertFalse(pair(2048, .6, eta=1.))
        self.assertFalse(pair(2049, .6))
        self.assertFalse(pair(4096, .6))
        self.assertTrue(pair(4096, 1.2))

    def test_raw_qr_preserves_skeleton(self):
        rng = np.random.default_rng(45)
        for shape in ((29, 87), (91, 50)):
            rows = random_matrix(rng, shape[0], 12) @ random_matrix(rng, 12, shape[1])
            for keep in ([], [1, 8, 11]):
                residual = rows.copy()
                if keep:
                    q, _ = la.qr(rows[:, keep], mode='economic')
                    residual -= q @ (q.conj().T @ rows)
                    residual[:, keep] = 0.
                _, r, piv = la.qr(residual, mode='economic', pivoting=True)
                rank = np.count_nonzero(abs(np.diag(r)) > 1e-10)
                expected = np.union1d(keep, piv[:rank])
                np.testing.assert_array_equal(hm._leading_columns(rows, 1e-10, keep), expected)

    def test_duplicate_nodes_use_longest_support(self):
        nodes = [SimpleNamespace(xy=xy) for xy in ((0., 0.), (.2, 0.), (0., 0.), (0., 2.))]
        elements = [SimpleNamespace(node_ids=[0, 1], length=.2),
                    SimpleNamespace(node_ids=[2, 3], length=2.)]
        mesh = SimpleNamespace(nodes=nodes, elements=elements)
        coordinates = [[0., 0.], [.2, 0.], [0., 2.], [1., 7.]]
        np.testing.assert_array_equal(hm.support_radius(mesh, coordinates), [2., .2, 2., 2.])

    def test_svd_scaled_far_list_and_fallback(self):
        rng = np.random.default_rng(163)
        rows, columns = np.geomspace(.1, 10, 69), np.geomspace(.05, 20, 119)
        scaled = random_matrix(rng, 69, 5) @ random_matrix(rng, 5, 119)
        scaled += 1e-10*random_matrix(rng, 69, 119)
        value = scaled / rows[:, None] / columns[None, :]
        u, v = hm._compress_exact_list(value, rows, columns, 1e-7)
        self.assertEqual(u.shape[1], 5)
        self.assertLess(np.linalg.norm(scaled - (rows[:, None]*u) @ (v*columns)), 5e-8)
        for reason in (MemoryError, np.linalg.LinAlgError):
            with patch.object(hm.la, 'svd', side_effect=reason):
                u, v = hm._compress_exact_list(value, rows, columns, 1e-7)
            self.assertIs(u, value)
            self.assertIsNone(v)
        for size in (48, hm.DIRECT_SVD_WIDTH+1):
            a = np.eye(size, dtype=complex)
            u, v = hm._compress_exact_list(a, np.ones(size), np.ones(size), 1e-12)
            self.assertIs(u, a)
            self.assertIsNone(v)

    def test_failed_wide_fit_grows_even_near_target(self):
        # Mimic a first skeleton missing a weak mode. Adding probes alone
        # led to many nearly square least-squares fits on large PEC lists.
        m, n = 600, 240
        matrix = np.ones((m, n), complex)
        matrix[::2, 1] += 1e-6
        sizes = []

        def skeleton(rows, threshold, keep=None):
            sizes.append(len(rows))
            return np.arange(min(len(sizes), 2))

        with patch.object(hm, '_leading_columns', skeleton):
            [(u, v)], estimate = hm.cross_approximation(
                lambda i: [matrix[i]], None, matrix.shape, [1e-6], 100,
                np.random.default_rng(53), submatrix=lambda i, j: [matrix[np.ix_(i, j)]])
        self.assertEqual(len(sizes), 2)
        self.assertGreaterEqual(sizes[1], sizes[0] + sizes[0]//2)
        self.assertLessEqual(estimate, 1.)
        self.assertLess(np.linalg.norm(matrix-u @ v), 1e-6)

    def test_column_probes_recover_a_row_missed_by_row_probes(self):
        # Force a miss in the fit and the first row probes. A held-out
        # column must detect the isolated entry and promote the missing row.
        m, n = 137, 81
        matrix = np.zeros((m, n), complex)
        matrix[75, 6] = 1+2j
        visited = np.zeros_like(matrix, bool)

        def query(i, j):
            ix = np.ix_(i, j)
            visited[ix] = True
            return [matrix[ix]]

        random_probes = hm._fresh

        def probes(used, count, rng):
            if len(used) == n and not used[6]:
                return np.arange(1, 7)
            excluded = used.copy()
            if len(used) == m:
                excluded[75] = True
            return random_probes(excluded, count, rng)

        with patch.object(hm, '_fresh', probes):
            [(u, v)], estimate = hm.cross_approximation(
                lambda i: query(i, np.arange(n)), None, (m, n), [1e-9], 2,
                np.random.default_rng(4), submatrix=query)
        self.assertLessEqual(estimate, 1.)
        self.assertEqual(u.shape[1], 1)
        self.assertLess(visited.sum(), m*n)
        np.testing.assert_allclose(u @ v, matrix, atol=1e-12)

    def test_more_short_wide_lists_fit_direct_svd(self):
        rng = np.random.default_rng(14)
        m, n = 260, 520
        a = random_matrix(rng, m, 7) @ random_matrix(rng, 7, n)
        u, v = hm._compress_exact_list(a, np.ones(m), np.ones(n), 1e-9)
        self.assertEqual(u.shape[1], 7)
        self.assertLess(np.linalg.norm(a-u @ v), 1e-9)
        with patch.object(hm, '_cross_allocation', side_effect=MemoryError):
            exact, other = hm._compress_exact_list(a, np.ones(m), np.ones(n), 1e-9)
            self.assertIs(exact, a)
            self.assertIsNone(other)

    def test_paired_adaptive_sampling_reuses_intersections(self):
        rng = np.random.default_rng(212)
        m, n = 159, 114
        pair = [random_matrix(rng, m, k) @ random_matrix(rng, k, n) for k in (5, 30)]

        def run(partial):
            calls = []
            sampled_rows = np.zeros(m, bool)

            def query(i, j):
                if len(j) == n:
                    sampled_rows[i] = True
                elif partial:
                    self.assertFalse(sampled_rows[i].any())
                calls.append(len(i)*len(j))
                return [a[np.ix_(i, j)] for a in pair]

            factors, _ = hm.cross_approximation(
                lambda i: query(i, np.arange(n)), lambda j: query(np.arange(m), j),
                (m, n), [1e-8, 1e-8], 1, np.random.default_rng(97),
                submatrix=query if partial else None)
            for a, (u, v) in zip(pair, factors):
                self.assertLess(np.linalg.norm(a-u @ v), 1e-8)
            return calls

        full, partial = run(False), run(True)
        self.assertGreater(len(full), 3)  # The initial sample cannot span the second block.
        self.assertEqual(len(partial), len(full))
        self.assertLess(sum(partial), sum(full))


class FactorChecks(unittest.TestCase):
    def test_direct_qr_rank_tail_and_ownership(self):
        rng = np.random.default_rng(48)
        for m, n in ((63, 64), (94, 62), (64, 64)):
            a = random_matrix(rng, m, 10) @ random_matrix(rng, 10, n)
            a += 1e-10*random_matrix(rng, m, n)
            u, v, error = hf._small_qr(a, 1e-8)
            self.assertEqual(u.shape, (m, 10))
            self.assertEqual(v.shape, (10, n))
            self.assertTrue(u.flags.owndata and v.flags.owndata)
            residual = np.linalg.norm(a-u @ v)
            self.assertLessEqual(residual, .25e-8*np.linalg.norm(a))
            self.assertAlmostEqual(residual, error, delta=1e-14*np.linalg.norm(a))

    def test_qr_rank_survives_large_changes_of_units(self):
        rng = np.random.default_rng(4)
        matrix = random_matrix(rng, 49, 9) @ random_matrix(rng, 9, 51)
        for scale in (1e-180, 1e180):
            u, v, _ = hf._small_qr(scale*matrix, 1e-8)
            self.assertEqual(u.shape[1], 9)
            np.testing.assert_allclose(u @ (v/scale), matrix, atol=1e-12)

    def test_direct_qr_zero_and_rejection(self):
        u, v, error = hf._small_qr(np.zeros((11, 10), complex), 1e-8)
        self.assertEqual((u.shape, v.shape, error), ((11, 0), (0, 10), 0.))
        self.assertIsNone(hf._small_qr(np.eye(64, dtype=complex), 1e-8))
        with self.assertRaises(ValueError):
            hf._small_qr(np.array([[complex(np.nan, 1.)]]), 1e-8)


class OperatorChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(932)
        n = 513
        t = rng.random(n)
        xy = np.column_stack([t, .1*np.sin(8*t)+.2*t*t])
        matrix = random_matrix(rng, n, 6) @ random_matrix(rng, 6, n) / n
        matrix += np.diag(3.+t+1j*t)
        cls.xy, cls.matrix = xy, matrix
        cls.source = ArrayOracle(matrix)
        cls.operator = hm.HMatrixOperator(cls.source, xy, leaf=64)
        cls.b = random_matrix(rng, n, 3)

    def test_projection_checks_both_transforms_without_extra_queries(self):
        # Force both direct SVD and the sampled QR/SVD route regardless
        # of the current pilot threshold. No change to the seed streams.
        import os
        from ghost_backend.execution.options import validate_options
        with patch.dict(os.environ, GHOST_HMATRIX_PROJECTION_CHECK='x'):
            with self.assertRaisesRegex(ValueError, 'PROJECTION_CHECK'):
                validate_options({})
        for fraction in (0., 100.):
            with self.subTest(fraction=fraction), patch.object(hm, 'DENSE_LIST_FRACTION', fraction), \
                 patch.object(hm.secrets, 'randbits', return_value=411):
                def build(enabled):
                    with patch.dict(os.environ, GHOST_HMATRIX_PROJECTION_CHECK=enabled):
                        return hm.HMatrixOperator(self.source, self.xy, leaf=64)
                off, on = build('0'), build('1')
                self.assertTrue(on.far)
                self.assertEqual(off.fetch_entries, on.fetch_entries)
                self.assertEqual(off.fetch_calls, on.fetch_calls)
                self.assertTrue(on.evidence['projection_check'])
                self.assertFalse(off.evidence['projection_check'])
                np.testing.assert_array_equal(off.matmul(self.b), on.matmul(self.b))
                original = hm.BlockRow.__init__
                def corrupt(block, *args, **kwargs):
                    original(block, *args, **kwargs)
                    if block.v is not None:
                        # Sparse rank-one change in a single matrix entry.
                        block.u = np.column_stack((block.u, np.zeros(len(block.u))))
                        block.v = np.vstack((block.v, np.zeros(block.v.shape[1])))
                        block.u[0, -1] = 1.e-4
                        block.v[-1, -1] = 1j
                with patch.object(hm.BlockRow, '__init__', corrupt):
                    with self.assertRaisesRegex(hm.HMatrixRejected, 'Far-list projection'):
                        build('1')

    def test_projection_distinguishes_opposite_row_errors(self):
        import os
        verify = hm._verify_list_action
        checked = []

        def check(row, vector, expected, scales, limit):
            verify(row, vector, expected, scales, limit)
            if len(vector) > 4 and not checked:
                # Select the closest phases. With four phase choices this
                # pair would always cancel an equal and opposite error.
                ids = np.argsort(np.angle(vector))
                k = np.argmin(np.abs(np.diff(vector[ids])))
                i, j = ids[k:k+2]
                u = np.zeros((len(vector), 1), complex)
                u[i], u[j] = 1.e-4, -1.e-4
                bad = hm.BlockRow(0, 0, len(vector), [(0, 1)], u, np.ones((1, 1)), 1)
                ones = np.ones(len(vector)), np.ones(1)
                with self.assertRaisesRegex(hm.HMatrixRejected, 'Far-list projection'):
                    verify(bad, vector, np.zeros(1), ones, 1.e-12)
                checked.append(True)

        with patch.dict(os.environ, GHOST_HMATRIX_PROJECTION_CHECK='1'), \
             patch.object(hm, '_verify_list_action', check):
            hm.HMatrixOperator(self.source, self.xy, leaf=64)
        self.assertTrue(checked)

    def test_projection_zero_rank_and_nonfinite_values(self):
        row = hm.BlockRow(1, 0, 3, [(3, 7)], np.zeros((3, 0), complex),
                          np.zeros((0, 4), complex), 1)
        phase = np.ones(3) / np.sqrt(3.)
        scales = np.ones(7), np.ones(7)
        hm._verify_list_action(row, phase, np.zeros(4), scales, 0.)
        with self.assertRaisesRegex(hm.HMatrixRejected, 'Far-list projection'):
            hm._verify_list_action(row, phase, np.full(4, np.nan), scales, 1.e-8)

    def test_worker_checksum_precedes_storage_for_all_block_types(self):
        run = hm._run
        compress = hm._compress_exact_list
        for kind in (0, 1, 2):
            injected = []

            def intercept(tasks, consume, checkpoint):
                def damage(index, result):
                    for block in result[0]:
                        if not injected and isinstance(block, hm.BlockRow) and block.kind == kind:
                            block.u[0, 0] += .01
                            injected.append(kind)
                    consume(index, result)
                run(tasks, damage, checkpoint)

            exact = (lambda value, *args: (value, None)) if kind == 2 else compress
            with self.subTest(kind=kind), patch.object(hm, '_run', intercept), \
                 patch.object(hm, 'DENSE_LIST_FRACTION', 0.), \
                 patch.object(hm, '_compress_exact_list', exact):
                with self.assertRaisesRegex(hm.OperatorIntegrityError, 'during assembly'):
                    hm.HMatrixOperator(self.source, self.xy, leaf=64)
                self.assertEqual(injected, [kind])

    def test_optional_upgrade_cannot_hide_integrity_failure(self):
        from ghost_backend.twod import solver
        h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
        factor = hf.HMatrixFactor(h, storage_budget_bytes=128*1024**2)
        h.far[0].v[0, 0] += .01
        with patch.object(solver, '_solve_memory_limit_gb', return_value=1e6):
            with self.assertRaisesRegex(hm.OperatorIntegrityError, 'before factorization'):
                factor._upgrade_preconditioner()
        self.assertIn('preconditioner_upgrade', factor.event)
        with self.assertRaisesRegex(hm.OperatorIntegrityError, 'before rebuild'):
            h.rebuild(h.tolerance/10)

    def test_release_detects_damage_after_last_residual(self):
        h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
        factor = hf.HMatrixFactor(h, storage_budget_bytes=128*1024**2)
        original = factor.relative_errors

        def alter(*args):
            result = original(*args)
            h.near[0].u[0, 0] += .01
            return result

        with patch.object(factor, 'relative_errors', alter):
            with self.assertRaisesRegex(hm.OperatorIntegrityError, 'near .*before solution release'):
                factor.solve(self.b)

    def test_streamed_cut_checks_each_batch_including_reconstructed_angles(self):
        from ghost_backend.twod import fields, solver
        from ghost_backend.linalg import sweep
        h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
        mesh = SimpleNamespace(nodes=list(range(h.n)))
        cuts = []

        def reconstructed(factor, rhs, *args, **kwargs):
            # No direct factor.solve call. The driver must still check the
            # operator before delivering a cut from a reconstructed batch.
            if cuts:
                factor.a.near[0].u[0, 0] += .01
            factor.relative_residual = np.zeros(rhs.shape[1])
            return rhs

        with patch.object(fields, 'configured_batch_size', return_value=1), \
             patch('ghost_backend.twod.assembly.kernels.GridProjection'), \
             patch.object(solver, '_farfield_linear_density_many', return_value=np.ones((1, 2))), \
             patch.object(sweep, 'solve', reconstructed), \
             self.assertRaisesRegex(hm.OperatorIntegrityError, 'before solution release'):
            fields.solve_fields(mesh, h, 1., [0., 1.], lambda a: self.b[:, :1], None, 'test',
                                observation_angles=[0., 1.], receive_cut=lambda i, *args: cuts.append(i))
        self.assertEqual(cuts, [0])

    def test_release_covers_block_order_and_column_indices(self):
        h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
        h.near.reverse()
        with self.assertRaisesRegex(hm.OperatorIntegrityError, 'layout'):
            h.verify_integrity('after assembly')
        h.near.reverse()
        h.far[0].columns[0] += 1
        with self.assertRaisesRegex(hm.OperatorIntegrityError, 'low-rank'):
            h.verify_integrity('after assembly')

    def test_release_detects_postfactor_permutation_swap(self):
        for name in ('order', 'position'):
            with self.subTest(name=name):
                h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
                factor = hf.HMatrixFactor(h, storage_budget_bytes=128*1024**2)
                original = factor.relative_errors

                def swap(*args):
                    errors = original(*args)
                    mapping = getattr(h, name)
                    mapping[[1, 4]] = mapping[[4, 1]]
                    return errors

                with patch.object(factor, 'relative_errors', swap):
                    with self.assertRaisesRegex(hm.OperatorIntegrityError,
                                                'permutation layout .*before solution release'):
                        factor.solve(self.b)

    def test_product_indexes_reference_checked_blocks(self):
        from copy import copy
        h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
        key = max(h.groups, key=lambda k: len(h.groups[k]))
        rows = h.groups[key]
        starts, stops, _ = h.group_index[key]
        # A clone inherits the stored checksum but is outside the payload scan.
        clone = copy(rows[0])
        clone.u = clone.u.copy()
        clone.u[0, 0] += .01
        for field, replacement in (
                ('groups', {**h.groups, key: rows[1:]}),
                ('groups', {**h.groups, key: [clone] + rows[1:]}),
                ('groups', {**h.groups, key: rows[::-1]}),
                ('group_index', {**h.group_index, key: (starts, stops + 1, rows)}),
                ('group_index', {**h.group_index, key: (starts, stops, rows + rows[:1])}),
                ('levels', h.levels[1:])):
            with self.subTest(field=field), patch.object(h, field, replacement):
                with self.assertRaisesRegex(hm.OperatorIntegrityError, 'product layout'):
                    h.verify_integrity('after factorization')
        h.verify_integrity('after restoring the indexes')

    def test_index_baseline_is_renewed_on_rebuild(self):
        h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
        h.rebuild(h.tolerance / 2)
        h.verify_integrity('after rebuild')
        self.assertIn('layout_integrity', h.evidence)
        h.levels[0][0][0] += 1
        with self.assertRaisesRegex(hm.OperatorIntegrityError, 'product layout .*before rebuild'):
            h.rebuild(h.tolerance / 2)

    def test_sampled_row_evidence_uses_individual_norms_and_original_indices(self):
        h = self.operator
        errors = h.evidence['sampled_relative_row_errors']
        self.assertEqual(set(errors), set(h.order[h.sample_rows]))
        expected = h.sampled_row_errors*h.operator_norm/h.sample_norm
        np.testing.assert_allclose([errors[i] for i in h.order[h.sample_rows]], expected,
                                   rtol=1.e-14, atol=0.)
        self.assertEqual(max(errors.values()), h.evidence['max_sampled_relative_row_error'])
        self.assertEqual(sum(e > hm.OPERATOR_ERROR_LIMIT for e in errors.values()),
                         h.evidence['sampled_relative_row_exceedances'])

    def test_random_validation_is_stratified_replayable_and_renewed(self):
        with patch.object(hm.secrets, 'randbits', side_effect=[101, 102]):
            h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
            initial = h.sample_rows.copy()
            size = h.sample_values.nbytes
            h.rebuild(h.tolerance/10)
        self.assertFalse(np.array_equal(initial, h.sample_rows))
        self.assertEqual(h.sample_values.nbytes, size)
        info = h.evidence
        self.assertEqual(info['validation_seed'], 102)
        self.assertEqual(info['sample_leaf_count'], info['sampled_leaf_count'])
        self.assertEqual(info['uniform_single_row_miss_probability'], 1.-len(initial)/h.n)
        replay = hm._validation_rows(h.tree, len(initial), np.random.default_rng(102))
        np.testing.assert_array_equal(replay, h.sample_rows)
        np.testing.assert_array_equal(h.sample_values, self.matrix[np.ix_(h.order[replay], h.order)])

    def test_capped_validation_spreads_leaf_subset(self):
        with patch.object(hm, 'SAMPLE_BYTES', 3*16*len(self.xy)):
            h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
        self.assertEqual(h.sample_values.nbytes, 3*16*h.n)
        self.assertEqual(h.sampled_leaf_count, 3)
        self.assertTrue(h.evidence['sample_coverage_limited'])
        leaves = np.flatnonzero(h.tree.left < 0)
        edges = np.linspace(0, len(leaves), 4, dtype=np.int64)
        locations = np.searchsorted(h.tree.stop[leaves], h.sample_rows, side='right')
        self.assertTrue(np.all((edges[:-1] <= locations) & (locations < edges[1:])))

    def test_construction_fault_outside_calibration_rows(self):
        # Corrupt a completed fit before either sample gate.
        # All calibration rows must still pass. Only the fresh draw can see it.
        original = hm.HMatrixOperator._index
        injected = []

        def corrupt(h):
            block = max(h.far, key=lambda row: (row.stop-row.start)*row.rank)
            positions = np.arange(block.start, block.stop)
            mask = ~np.isin(positions, h.sample_rows)
            self.assertTrue(mask.any())
            self.assertFalse(mask.all())
            block.u[mask] *= 1.1
            injected.append((h, positions[mask]))
            original(h)

        with patch.object(hm.HMatrixOperator, '_index', corrupt), \
             patch.object(hm.secrets, 'randbits', return_value=101):
            with self.assertRaisesRegex(hm.HMatrixRejected, 'sampled hierarchical operator error'):
                hm.HMatrixOperator(self.source, self.xy, leaf=64)
        (h, damaged), = injected
        self.assertLessEqual(h.scaled_calibration_error, hm.OPERATOR_ERROR_LIMIT)
        self.assertEqual(h.validation_seed, 101)
        self.assertTrue(np.isin(h.sample_rows, damaged).any())
        self.assertGreater(h.scaled_sampled_row_error, hm.OPERATOR_ERROR_LIMIT)

    def test_isolated_change_before_validation_is_rejected_at_factorization(self):
        original = hm.HMatrixOperator._index
        damaged = []

        def corrupt(h):
            # Identify a row outside both draws, then change just one entry
            # by adding a sparse rank-one term to an assembled list.
            draw = hm._validation_rows(h.tree, len(h.sample_rows), np.random.default_rng(101))
            block = max(h.far, key=lambda row: (row.stop-row.start)*row.rank)
            positions = np.arange(block.start, block.stop)
            i = np.flatnonzero(~np.isin(positions, np.r_[h.sample_rows, draw]))[0]
            block.u = np.column_stack((block.u, np.zeros(len(positions))))
            block.v = np.vstack((block.v, np.zeros(block.v.shape[1])))
            block.u[i, -1], block.v[-1, 0] = .01, 1.
            damaged.append((h.order[positions[i]], h.order[block.columns[0]]))
            original(h)

        with patch.object(hm.HMatrixOperator, '_index', corrupt), \
             patch.object(hm.secrets, 'randbits', return_value=101):
            h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
        (r, c), = damaged
        self.assertAlmostEqual(abs(h.get(np.array([r]), np.array([c]))[0, 0] - self.matrix[r, c]), .01)
        with self.assertRaisesRegex(hm.OperatorIntegrityError, 'changed after assembly'):
            hf.HMatrixFactor(h, storage_budget_bytes=128*1024**2)

    def test_post_validation_fault_outside_every_checked_row(self):
        # An exact-row check alone is blind to this fault. Altering one
        # non-sampled row must also invalidate the factorization.
        for single in (False, True):
            h = hm.HMatrixOperator(self.source, self.xy, leaf=64)
            block = max(h.far, key=lambda row: (row.stop-row.start)*row.rank)
            other = np.flatnonzero(~np.isin(np.arange(block.start, block.stop), h.sample_rows))
            self.assertTrue(len(other))
            block.u[other[:1] if single else other] *= 1.1
            h._validate()  # Control: sampled rows still pass.
            with self.assertRaisesRegex(hm.OperatorIntegrityError, 'changed after assembly'):
                hf.HMatrixFactor(h, storage_budget_bytes=128*1024**2)

    def test_complete_validation_needs_no_second_query(self):
        matrix = self.matrix[:32, :32]
        h = hm.HMatrixOperator(ArrayOracle(matrix), self.xy[:32], leaf=64)
        self.assertEqual(h.evidence['validation_sampling'], 'all')
        self.assertEqual(h.evidence['uniform_single_row_miss_probability'], 0.)
        self.assertEqual(h.fetch_entries, 2*32**2)  # near and one sample pass

    def test_forward_transpose_adjoint(self):
        self.assertTrue(self.operator.far)
        for mode, matrix in enumerate((self.matrix, self.matrix.T, self.matrix.conj().T)):
            np.testing.assert_allclose(self.operator.matmul(self.b, mode),
                                       matrix @ self.b, atol=2e-12, rtol=2e-12)

    def test_one_partition_across_multiple_projections(self):
        h = self.operator
        split = len(self.matrix)//2
        expected = self.matrix[np.ix_(h.order[:split], h.order[split:])]
        basis = random_matrix(np.random.default_rng(91), split, hf.PROJECTION_COLUMNS+3)
        with patch.object(h, '_within', wraps=h._within) as select:
            block = hf._RangeBlock(h, 0, split, split, h.n, lambda: None)
            self.assertGreater(block.product_workspace(4), 0)
            self.assertGreater(block.product_workspace(basis.shape[1], True), 0)
            np.testing.assert_allclose(block.matmul(self.b[split:]), expected @ self.b[split:], atol=1e-12)
            np.testing.assert_allclose(block.project(basis), basis.conj().T @ expected, atol=1e-12)
            self.assertEqual(select.call_count, 1)

    def test_mixed_inverse_never_requeries_geometry(self):
        h = self.operator
        calls = self.source.calls
        system = hf.HMatrixSystem(h, self.xy, 1e-8, 128*1024**2, None)
        self.assertGreater(system.direct_qr_blocks, 0)
        self.assertGreater(system.range_blocks, 0)
        self.assertEqual(calls, self.source.calls)
        for mode, matrix in enumerate((self.matrix, self.matrix.T, self.matrix.conj().T)):
            x = system.apply(self.b, solve=True, trans=mode)
            np.testing.assert_allclose(matrix @ x, self.b, rtol=2e-12, atol=2e-12)

    def test_qr_workspace_failure_retries_sampling(self):
        h = self.operator
        system = hf.HMatrixSystem(h, self.xy, 1e-8, 128*1024**2, None)
        initial = system.range_blocks
        with patch.object(hf, '_small_qr', side_effect=MemoryError):
            u, v, _ = system.compress_block(PreparedAccess(h), h.order[:64], h.order[64:128])
        self.assertEqual(system.range_blocks, initial+1)
        np.testing.assert_allclose(u @ v, self.matrix[np.ix_(h.order[:64], h.order[64:128])],
                                   atol=1e-12)

    def test_compact_retry_and_cancellation(self):
        h = self.operator
        with patch.object(hf, '_small_qr', side_effect=AssertionError('compact retry used QR')):
            system = hf.HMatrixSystem(h, self.xy, 1e-6, 128*1024**2, None)
        self.assertEqual(system.direct_qr_blocks, 0)
        self.assertGreater(system.range_blocks, 0)
        system.tolerance = 1e-8

        def cancel():
            raise InterruptedError('cancelled')

        system.checkpoint = cancel
        with self.assertRaises(InterruptedError):
            system.compress_block(PreparedAccess(h), h.order[:64], h.order[64:128])


class JunctionChecks(unittest.TestCase):
    def test_cambered_material_interfaces_against_all_dense_rows(self):
        # A global SVD tail can obscure a weak trace equation even when
        # both far fields and the exact sample rows look accurate.
        from scripts.benchmark_twod_asymmetric import audit
        report = audit('foil')
        self.assertEqual(sum(r['columns'] for r in report['checks']), 144)
        for batch in report['checks']:
            self.assertLessEqual(batch['physical'], 1e-12)
            self.assertLessEqual(batch['equilibrated'], 1e-12)
        self.assertLess(max(report['relative_peak_error'].values()), 1e-10)


if __name__ == '__main__':
    unittest.main()
