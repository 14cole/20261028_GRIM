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
        from fullwave.alignment import align
        from fullwave import Options
        from scipy.spatial.transform import Rotation
        rot = Rotation.from_rotvec([.14,.82,-.32]).as_matrix()
        transformed,_ = align(t@rot.T+[1.,.32,.55],Options())
        self.assertEqual(detect(prepare_pec(transformed)).order,8)
        v = symmetric_mesh(m, s, .022)
        orient(v)
        self.assertFalse(len(contacts(v)))


    def test_power(self):
        from .balance import balance
        for name in ['sphere','can','sheet','resistive','loaded','reactive','hard',
                     'solid','loss','layer','joint','tensor','aperture','film','film_loss','step','step_loss']:
            with self.subTest(name=name):
                result = balance(name)
                self.assertLess(result['violation'],.012)
                self.assertGreater(min(result['extinction_m2']),0.)
                if result['lossy']:
                    self.assertGreater(min(result['residual_fraction']),.01)

    def test_rigid(self):
        import io
        import contextlib
        from .rigid import transformed
        for name in ('pec','solid','sheet','opaque'):
            with self.subTest(name=name),contextlib.redirect_stdout(io.StringIO()):
                for row in transformed(name,300,.82):
                    self.assertLess(row['worst_dB'],.5)
                    self.assertLess(row['relative_complex_peak'],.015)
                    if row['transform']!='reciprocal':
                        self.assertEqual(row['dof'],row['original_dof'])
                        self.assertLess(row['relative_complex_peak'],1.e-10)


if __name__ == '__main__':
    unittest.main()
