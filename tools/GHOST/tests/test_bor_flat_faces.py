"""Round bodies with flat faces.

On a flat face the rotated principal-value blocks (MFIE and IBC) of two elements are exactly zero, and on any straight face
one of their four components is. What is left is rounding, and no refinement of the quadrature makes it converge.
"""
import os
import sys
import unittest
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
import numpy as np

from ghost_backend.bor import solver
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.bor.kernels import Generatrix
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry

FREQUENCY = 6.
WAVE = .299792458/FREQUENCY
K = 2*np.pi/WAVE
METAL, SKIN, GLASS = '2 -10 0 0 0', '2 -10 20 0 0', '3 -10 0 1 0'


def face(slope, height, rng=None):
    """Part of a face next to a sharp edge. The nodes may be off by one unit in the last place, as after meshing."""
    nodes = np.array([[2.3, 0.], [2.2875, 0.], [2.275, 0.], [2.25, 0.], [2.2, 0.]])*WAVE
    nodes[:, 1] = height*WAVE+slope*nodes[:, 0]
    if rng is not None:
        nodes[:, 1] = np.nextafter(nodes[:, 1], nodes[:, 1]+rng.choice([-1, 0, 1], len(nodes)))
    return Generatrix(nodes)


def puck(properties, lean=0., skin='377 0'):
    """A disc half a wavelength across the axis, whose lower face leans by ``lean`` wavelengths."""
    points = np.array([(0., .15), (.5, .15), (.6, -.1), (0., -.1-lean)])*WAVE
    lines = ''.join('{:.12g} {:.12g} {:.12g} {:.12g}\n'.format(*a, *b) for a, b in zip(points, points[1:]))
    text = f'title: puck\nsegment: puck {properties[0]}\nproperties: {properties}\n{lines}IBCS_Resistances:\n20 constant {skin} 0 0\nDielectrics:\n1 3.2 -0.03 1 0\n'
    found = solve_monostatic_rcs_bor(build_geometry_snapshot(*parse_geometry(text)), [FREQUENCY], [0., 40., 90., 180.], geometry_units='meters')
    return np.array([[row['rcs_amp_real']+1j*row['rcs_amp_imag'] for row in found['co_solved_samples'][p]] for p in ('VV', 'HH')])


class NearPairs(unittest.TestCase):
    def blocks(self, surface, kinds, pairs=((2, 0), (0, 2), (3, 1)), **options):
        return solver._converged_disjoint_batch(surface, surface, list(pairs), K, 8, kinds, signed=False, **options)

    def test_blocks_of_one_plane_are_zero(self):
        rng = np.random.default_rng(1)
        for height in (0., -.1, -300.):
            for kinds in (('efie', 'mfie', 'ibc'), ('efie', 'ibc'), ('ibc',), ('mfie', 'ibc')):
                with self.subTest(height=height, kinds=kinds):
                    for blocks, order, _ in self.blocks(face(0., height, rng), kinds):
                        self.assertEqual((set(blocks), order), (set(kinds), 12))
                        for kind in set(kinds)-{'efie'}:
                            self.assertEqual((blocks[kind].shape, np.any(blocks[kind])), ((4, 9, 2, 2), False))
        extension = self.blocks(face(0., -.1, rng), ('efie', 'ibc'), mode_start=5)
        self.assertTrue(all(b['ibc'].shape == (4, 4, 2, 2) and not b['ibc'].any() for b, _, _ in extension))

    def test_faces_that_are_almost_flat(self):
        """The first level is enough, and the blocks grow in proportion to the slope."""
        rng = np.random.default_rng(2)
        exact = [b for b, _, _ in self.blocks(face(1e-2, 0.), ('mfie', 'ibc'))]
        for slope in 10.**-np.arange(3, 17):
            for height in (0., -2.7, -300.):
                with self.subTest(slope=slope, height=height):
                    for (blocks, order, _), wanted in zip(self.blocks(face(slope, height, rng), ('mfie', 'ibc')), exact):
                        self.assertEqual(order, 12)
                        for kind in blocks:
                            size = abs(wanted[kind]).max()*1e2           # of a block at slope one
                            self.assertLess(abs(blocks[kind]-wanted[kind]*slope/1e-2).max(), size*(1e-4*slope+1e-12*(1+abs(height))))

    def test_a_real_error_still_stops(self):
        """Two parallel faces 1e-4 wavelengths apart need more than a few points."""
        near = Generatrix(np.array([[2., 0.], [2.1, 0.]])*WAVE), Generatrix(np.array([[2., 1e-4], [2.1, 1.5e-4]])*WAVE)
        for kind in ('mfie', 'ibc'):
            with self.assertRaisesRegex(ValueError, 'did not converge'):
                solver._converged_disjoint_batch(*near, [(0, 0)], K, 8, (kind,), order=2, max_order=4, signed=False)


class Bodies(unittest.TestCase):
    def test_a_matched_skin_reflects_nothing_along_the_axis(self):
        """Weston's theorem: a body of revolution with the impedance of free space has no echo on its axis."""
        matched, metal = abs(puck(SKIN)), abs(puck(METAL))
        self.assertLess(matched[:, [0, 3]].max(), 2e-3*metal[:, [0, 3]].min())

    def test_flat_and_almost_flat(self):
        for name, properties in (('metal', METAL), ('impedance', SKIN), ('glass', GLASS)):
            with self.subTest(name):
                flat, almost, leaning = (puck(properties, lean, '60 -200') for lean in (0., 2e-6, 1e-4))
                self.assertLess(abs(almost-flat).max(), 2e-4*abs(flat).max())
                self.assertLess(abs(leaning-flat).max(), 1e-3*abs(flat).max())


if __name__ == '__main__':
    unittest.main()
