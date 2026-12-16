"""Reusing a private QR input must preserve sampling, projections and caller data."""
import os
import unittest
from unittest.mock import patch
import numpy as np

from ghost_backend.compressed import hmatrix


class CompactSampling(unittest.TestCase):
    def test_selection(self):
        from ghost_backend.execution.options import hmatrix_compact_sampling, validate_options
        with patch.dict(os.environ, GHOST_HMATRIX_COMPACT_SAMPLING=''):
            self.assertTrue(hmatrix_compact_sampling())
            del os.environ['GHOST_HMATRIX_COMPACT_SAMPLING']
            self.assertTrue(hmatrix_compact_sampling())
            os.environ['GHOST_HMATRIX_COMPACT_SAMPLING'] = '0'
            self.assertFalse(hmatrix_compact_sampling())
            os.environ['GHOST_HMATRIX_COMPACT_SAMPLING'] = '1'
            self.assertTrue(hmatrix_compact_sampling())
            os.environ['GHOST_HMATRIX_COMPACT_SAMPLING'] = 'yes'
            with self.assertRaisesRegex(ValueError, 'COMPACT_SAMPLING'):
                validate_options({})

    def test_paired_samples(self):
        rng = np.random.default_rng(498)

        def random(m, n):
            return rng.normal(size=(m, n)) + 1j*rng.normal(size=(m, n))

        m, n = 337, 182
        blocks = [random(m, r) @ random(r, n) for r in (24, 40)]
        probe = random(n, 1).ravel()
        for order in ('C', 'F'):
            def fit(compact):
                visits, data, projected = [], [], []

                def fetch(i, j):
                    visits.append((i.tobytes(), j.tobytes()))
                    result = [a[np.ix_(i, j)].copy(order=order) for a in blocks]
                    for a in result:
                        a.flags.writeable = False
                        data.append((a, a.tobytes()))
                    return result

                factors, error = hmatrix.cross_approximation(
                    lambda i: fetch(i, np.arange(n)), None, (m, n), [1e-9, 1e-9],
                    3, np.random.default_rng(2026), submatrix=fetch, compact=compact,
                    projection=(probe, projected))
                for a, before in data:
                    self.assertEqual(a.tobytes(), before)
                self.assertEqual(len(projected), 2)
                return (visits, error, [a.tobytes() for pair in factors for a in pair],
                        [a.tobytes() for a in projected])

            self.assertEqual(fit(False), fit(True))
