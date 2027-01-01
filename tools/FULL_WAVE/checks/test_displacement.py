"""Independent geometry traps for the remeshed surfaces."""
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import displacement as audit
from fullwave.topology import index
from orchestration.checks.full_wave.bodies import box


def tile(xs, ys, peak=0.):
    data, blocks = [], []
    for i, (x, r) in enumerate(zip(xs, xs[1:])):
        for y, s in zip(ys, ys[1:]):
            corners = [[u, v, peak if (u, v) == (.1, .1) else 0.]
                       for u, v in [(x, y), (r, y), (r, s), (x, s)]]
            data += [corners[:3], corners[2:]+[corners[0]]]
            blocks += [i]*2
    return np.array(data), np.array(blocks)


class Displacement(TestCase):
    def test_reverse_distance(self):
        steps = [0., .1, .2, 1.]
        cap = index(tile(steps, steps, .05)[0])
        coarse = index(tile([0., 1.], [0., 1.])[0])
        cost = audit.compare(cap, coarse)
        self.assertAlmostEqual(cost['mesh_to_input']['center_m'], 0.)
        self.assertAlmostEqual(cost['input_to_mesh']['max_m'], .05)
        self.assertEqual(cost['input_to_mesh']['kind'], 'vertex')
        np.testing.assert_allclose(cost['input_to_mesh']['source_m'], [.1, .1, .05])
        np.testing.assert_allclose(cost['input_to_mesh']['closest_m'], [.1, .1, 0.])
        with patch.object(audit, '_BATCH', 3):
            reverse = audit.compare(coarse, cap)
        self.assertEqual(reverse['mesh_to_input'], cost['input_to_mesh'])
        self.assertEqual(reverse['input_to_mesh'], cost['mesh_to_input'])
        notes = []
        audit.warnings(audit.describe(cost, 1.), notes)
        self.assertEqual(len(notes), 0)
        audit.warnings(audit.describe(cost, 2.), notes)
        self.assertEqual(len(notes), 1)

    def test_label_shift(self):
        a, b = tile([0., .4, 1.], [0., 1.])
        x, y = tile([0., .51, 1.], [0., 1.])
        self.assertLess(audit.compare(index(a), index(x))['max_m'], 1.e-14)
        moved = audit.compare(index(a, b), index(x, y))
        self.assertAlmostEqual(moved['max_m'], .11)
        self.assertAlmostEqual(moved['mesh_to_input']['rim_midpoint_m'], .11)
        self.assertEqual(moved['unmatched_rims'], [])
        with self.assertRaisesRegex(ValueError, 'lost'):
            audit.compare(index(a, b), index(x))

    def test_opposite_layers(self):
        a = tile([0., 1.], [0., 1.])[0]
        d = np.array([0., 0., .0001])
        b = np.array([0, 0, 1, 1])
        earlier = index(np.vstack([a, a+d]), b)
        # Exactly the same point set, but the two surfaces have traded labels.
        swapped = index(np.vstack([a+d, a]), b)
        self.assertAlmostEqual(audit.compare(earlier, swapped)['max_m'], d[2])
        with self.assertRaises(InterruptedError):
            audit.compare(earlier, swapped, lambda: True)

    def test_rim(self):
        a = box([0.]*3, [1.]*3)
        cost = audit.compare(index(a), index(a[1:]))
        self.assertEqual(cost['unmatched_rims'], [0])
        messages = []
        audit.warnings(audit.describe(cost, .01), messages)
        self.assertIn('rim', messages[0])
        original = audit.describe(cost, 1.)
        original['input_to_mesh']['closest_m'] = []
        self.assertEqual(len(cost['input_to_mesh']['closest_m']), 3)

    def test_same_surface(self):
        a, _ = tile(np.linspace(0., 1., 7), np.linspace(0., 1., 4))
        b, _ = tile([0., 1.], [0., 1.])
        cost = audit.compare(index(a), index(b))
        self.assertLess(cost['max_m'], 1.e-14)
        self.assertIn('center_m', cost['input_to_mesh'])
        self.assertGreater(cost['mesh_to_input']['samples'], len(b))
        self.assertEqual(cost['unmatched_rims'], [])


    def test_public_frame_and_reuse(self):
        from fullwave import solve
        import json
        offset = np.array([2., -3., .7])
        a = box([0., 0., 0.], [.081, .106, .068]) + offset
        d = solve(a, [.85, .96], [0., 70.], plan=True, progress=None,
                  options=dict(quality='survey', minimum=80, band_mesh=True, threads=1))
        self.assertTrue(d[1]['mesh_reused'])
        self.assertFalse(d[0]['mesh_reused'])
        for i, row in enumerate(d):
            stat = row['geometry_change']
            self.assertEqual(stat['mesh_to_input']['center_m'], row['max_centroid_error_m'])
            self.assertEqual(stat['seconds'] == 0., i == 1)
            self.assertLess(stat['max_m'], 1.e-8)
            for side in ('input_to_mesh', 'mesh_to_input'):
                for key in ('source_m', 'closest_m'):
                    point = np.asarray(stat[side][key])
                    self.assertTrue(np.all(point >= offset - 1.e-9))
                    self.assertTrue(np.all(point <= offset + .107))
        for side in ('input_to_mesh', 'mesh_to_input'):
            self.assertEqual(d[0]['geometry_change'][side],d[1]['geometry_change'][side])
        json.dumps(d, allow_nan=False)

