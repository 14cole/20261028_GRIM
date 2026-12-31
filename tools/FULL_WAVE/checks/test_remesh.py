import unittest

import numpy as np

from fullwave.native import project
from fullwave.remesh import remesh
from fullwave.symmetry import detect, symmetric_mesh
from fullwave.topology import contacts, prepare_pec, orient, signed_volume, index
from orchestration.checks.full_wave.bodies import ball_mesh, turned, box, CAN, SPINDLE


class Remesh(unittest.TestCase):
    def test_tree(self):
        t = np.array([[[0, 0, 0], [1., 0., 0.], [0., 1., 0.]]])
        q, i = project(t, np.array([[.2, .2, 1.], [1., 1., 1.], [-1., -.5, 2.]]))
        np.testing.assert_allclose(q, [[.2, .2, 0.], [.5, .5, 0.], [0., 0., 0.]])
        self.assertTrue((i==0).all())

    def test_remesh(self):
        for t in [turned(CAN), ball_mesh(.1, 3), turned(SPINDLE, 24)]:
            m = prepare_pec(t)
            sym = detect(m)
            self.assertGreaterEqual(sym.order, 8)
            v = symmetric_mesh(m, sym, .035)
            orient(v)
            self.assertEqual(len(contacts(v)), 0)
            self.assertLess(abs(signed_volume(v.triangles)/signed_volume(t)-1), .15)
            if len(t)>1000:
                self.assertLess(len(v.faces), len(t))

    def test_sheet(self):
        m = index(box([0,0,0], [.3,.3,.2])[[5, 11]])
        v = remesh(m, .05)
        self.assertGreater(len(v.faces), 40)
        self.assertEqual(len(contacts(v)), 0)
        self.assertFalse(orient(v, True)[1].any())
        np.testing.assert_allclose(v.points[:, 2], .2, atol=1.e-12)

    def test_asymmetry(self):
        t = box([-1.]*3, [1.]*3)
        t[(t==1).all(2)] += [.001, .002, .003]
        self.assertEqual(detect(prepare_pec(t)).order, 1)
