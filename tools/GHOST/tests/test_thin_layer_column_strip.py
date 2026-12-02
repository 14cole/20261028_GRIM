"""Ordered column-strip reuse for the nonlocal thin-layer tile operator."""
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.compressed.coefficients import NativeOracle, PairedNativeOracle
from ghost_backend.twod.geometry import Panel, _build_linear_mesh


def open_strip():
    vertices = np.asarray([(0., 0.), (.07, .01), (.16, .02), (.20, .01)])
    panels = []
    for a, b in zip(vertices, vertices[1:]):
        length = np.linalg.norm(b - a)
        tangent = (b - a) / length
        panels.append(Panel('layer', 1, 0, 0, 0, a, b, (a + b) / 2, tangent,
                            np.array([-tangent[1], tangent[0]]), length))
    return _build_linear_mesh(panels)


def oracle(mesh, pol):
    return NativeOracle(mesh, None, pol, 12., 'thin', layer=(2.5, 1.7, .0003))


class TestThinLayerColumnStrip(unittest.TestCase):
    def test_owned_ordered_columns_and_distinct_row_tiles(self):
        source = oracle(open_strip(), 'TE')
        cols = np.array([5, 1, 0])
        rows = np.arange(source.n)
        with patch.object(source, 'primitive', wraps=source.primitive) as assemble:
            original = source.get(rows, cols)
            initial = assemble.call_count
            self.assertGreater(initial, 0)
            for group in np.array_split(rows, 2):
                source.prepare_columns(cols.copy())
                tile = source.get(group, cols)
                np.testing.assert_array_equal(tile, original[group])
                tile[:] = 0
            self.assertEqual(assemble.call_count, initial)
            with self.assertRaises(ValueError):
                source.prepare_columns(cols.astype(float))
            # Mutate the original integer array in place. The same set now
            # requires a different ordering of the stored coefficients.
            cols[:] = cols[::-1]
            np.testing.assert_allclose(source.get(rows, cols), original[:, ::-1], rtol=1e-13, atol=1e-14)
            self.assertGreater(assemble.call_count, initial)

    def test_paired_material_laws_and_failed_replacement(self):
        mesh = open_strip()
        sources = [oracle(mesh, pol) for pol in ('TE', 'TM')]
        pair = PairedNativeOracle(*sources)
        cols, rows = [1, 5], [2, 6]
        expected = [oracle(mesh, pol).get(rows, cols) for pol in ('TE', 'TM')]
        self.assertFalse(np.array_equal(*expected))
        pair.prepare_columns(cols)
        for (tile, _), reference in zip(pair.get_with_error(rows, cols), expected):
            np.testing.assert_array_equal(tile, reference)
        with patch.object(sources[0], 'primitive', side_effect=MemoryError):
            with self.assertRaises(MemoryError):
                pair.prepare_columns([0, 6])
        self.assertIsNone(sources[0].cached)
        self.assertTrue(all(s.query_cache is None for s in sources))
        for (tile, _), reference in zip(pair.get_with_error(rows, cols), expected):
            np.testing.assert_array_equal(tile, reference)


if __name__ == '__main__':
    unittest.main()
