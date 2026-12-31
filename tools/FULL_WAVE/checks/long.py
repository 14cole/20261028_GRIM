"""Long integration tests, executed explicitly and on Windows."""
import unittest

import numpy as np
from orchestration.checks.full_wave import bodies
from fullwave.topology import contacts, orient, prepare_pec
from fullwave.symmetry import detect, symmetric_mesh
from fullwave.files import read_surface_blocks
from .test_files import ROOT
from .reference import fields


class Long(unittest.TestCase):
    def test_dense_convergence(self):
        r, v, _ = bodies.looks_of(np.array([0., 31., 90.]), np.zeros(3))
        exact = bodies.ball_field(.1, .5)
        error = []
        for i in (0, 1, 2):
            t = bodies.ball_mesh(.1, i)
            f = fields(t, .5, r, v, order=6)
            error.append(np.max(abs(f/exact-1)))
        self.assertTrue(error[0]>error[1]>error[2])
        self.assertLess(error[-1], .014)

    @unittest.skipUnless((ROOT/'GRIM_Backend').is_dir(), 'Needs example mesh in checkout')
    def test_rocket_symmetry(self):
        t = read_surface_blocks(ROOT/'GRIM_Backend/assembly/example/rocket.stl')[0]
        m = prepare_pec(t*(.0254*100/60))
        s = detect(m)
        self.assertEqual(s.order, 8)
        v = symmetric_mesh(m, s, .022)
        orient(v)
        self.assertFalse(len(contacts(v)))


if __name__ == '__main__':
    unittest.main()
