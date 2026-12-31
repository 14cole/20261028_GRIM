import unittest
import numpy as np

from fullwave.topology import (contacts, index, orient, prepare_pec, signed_volume, winding)
from orchestration.checks.full_wave.bodies import box, odd_meshes, turned, CAN


class Topology(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.odd = odd_meshes()

    def test_union(self):
        for key, expected in [('boxes_cross', .015), ('box_stands_on_box', .009),
                              ('fins_go_into_can', None), ('fin_touches_can', None)]:
            with self.subTest(key=key):
                t = self.odd[key]
                m = prepare_pec(t)
                _, closed = orient(m)
                self.assertEqual(len(closed), 1)
                self.assertEqual(len(contacts(m)), 0)
                vol = signed_volume(m.triangles)
                if expected:
                    self.assertAlmostEqual(vol, expected, 12)
                else:
                    self.assertGreater(vol, signed_volume(turned(CAN, 36)))
                    self.assertLess(vol, signed_volume(t))
                with self.assertRaisesRegex(ValueError, 'touch'):
                    prepare_pec(t, join=False)

    def test_unresolved(self):
        for key in ('boxes_meet_at_corner', 'boxes_meet_at_edge', 'can_one_triangle_missing',
                    'can_without_lid', 'open_square_plate'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                prepare_pec(self.odd[key])
        m = index(self.odd['open_square_plate'])
        self.assertFalse(orient(m, allow_open=True)[1].any())

    def test_winding(self):
        for key in ('can_inside_out', 'can_some_triangles_twice', 'can_some_faces_turned'):
            m = prepare_pec(self.odd[key])
            self.assertAlmostEqual(signed_volume(m.triangles), signed_volume(turned(CAN, 36)))
            np.testing.assert_allclose(winding(m.triangles, np.array([[0., 0, 0], [2., 1, 0]])), [1, 0], atol=1e-13)

    def test_nested(self):
        m = prepare_pec(self.odd['ball_in_ball'])
        self.assertEqual(len(m.faces), len(self.odd['ball_in_ball'])//2)
        m = prepare_pec(self.odd['two_balls_apart'])
        self.assertEqual(len(m.faces), len(self.odd['two_balls_apart']))

    def test_gap(self):
        a = box([0.]*3, [1.]*3)
        m = prepare_pec(np.concatenate([a, a+[1.00001, 0., 0.]]))
        self.assertEqual(len(orient(m)[1]), 2)

    def test_cancel(self):
        with self.assertRaises(InterruptedError):
            prepare_pec(self.odd['boxes_cross'], cancel=lambda: True)
