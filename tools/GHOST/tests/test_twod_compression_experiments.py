"""Opt-in H-matrix experiments must preserve the standard solver and its gates."""
import os
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.compressed import hmatrix as hm
from ghost_backend.linalg.hierarchical import spatial_order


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
