"""Element pairs that differ only by a shift along the axis, as on a straight tube, share one near integration."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
import numpy as np

from ghost_backend.bor import near_storage
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.bor.kernels import Generatrix
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry

FREQUENCY = 6.
WAVE = .299792458/FREQUENCY
METAL, SKIN, GLASS, COAT, CORE = '2 0 0 0 0', '2 0 20 0 0', '3 0 0 1 0', '3 0 0 1 0', '4 0 0 1 0'


def each_alone(gp, gq, pairs, joins):
    return [np.array([index]) for index in range(len(pairs))]


def body(segments, group=near_storage.equal_pairs):
    """The fields of a body, and how many near pairs it has and integrates. Lengths in wavelengths."""
    text = 'title: body\n'
    for name, (properties, points) in enumerate(segments):
        points = np.array(points)*WAVE
        lines = ''.join('{:.12g} {:.12g} {:.12g} {:.12g}\n'.format(*a, *b) for a, b in zip(points, points[1:]))
        text += f'segment: s{name} {properties[0]}\nproperties: {properties}\n{lines}'
    text += 'IBCS_Resistances:\n20 constant 60 -200 0 0\nDielectrics:\n1 3.2 -0.03 1 0\n'
    counted = []

    def grouped(gp, gq, pairs, joins):
        groups = group(gp, gq, pairs, joins)
        counted.append((len(pairs), len(groups)))
        return groups

    with mock.patch.object(near_storage, 'equal_pairs', grouped):
        found = solve_monostatic_rcs_bor(build_geometry_snapshot(*parse_geometry(text)), [FREQUENCY], [0., 40., 90., 180.],
                                         geometry_units='meters', workers=1)
    return (np.array([[row['rcs_amp_real']+1j*row['rcs_amp_imag'] for row in found['co_solved_samples'][p]] for p in ('VV', 'HH')]),
            *np.sum(counted, axis=0))


def tube(radius, top, bottom):
    return [(0., top), (radius, top), (radius, bottom), (0., bottom)]


class Groups(unittest.TestCase):
    def groups(self, nodes, pairs, other=None):
        gen = Generatrix(np.array(nodes, float))
        found = near_storage.equal_pairs(gen, gen if other is None else Generatrix(np.array(other, float)), pairs,
                                         [min(max(f-e, -2), 2) for e, f in pairs])
        return [list(group) for group in found]

    def test_a_tube_and_its_ends(self):
        # Far from the origin, where the lengths of the elements differ by rounding.
        z = 700.+.1*np.arange(9)[::-1]
        straight = [(.3, value) for value in z]
        self.assertGreater(len(np.unique(np.diff(z))), 1)
        pairs = [(e, e) for e in range(8)]+[(e, e+1) for e in range(7)]+[(e+1, e) for e in range(7)]
        self.assertEqual(self.groups(straight, pairs), [list(range(8)), list(range(8, 15)), list(range(15, 22))])
        # One longer element, one of another radius: neither equals the rest.
        self.assertEqual(self.groups([(.3, 1.), (.3, .9), (.3, .8), (.3, .6), (.4, .5)], [(e, e) for e in range(4)]), [[0, 1], [2], [3]])
        self.assertEqual(self.groups([(.3, 1.), (.3, .9), (.3+1e-9, .8)], [(0, 0), (1, 1)]), [[0], [1]])
        self.assertEqual(self.groups(straight, []), [])

    def test_two_tubes_one_inside_the_other(self):
        z = np.linspace(1., 0., 6)
        inner, outer = [(.3, value) for value in z], [(.35, value) for value in z]
        self.assertEqual(self.groups(inner, [(0, 0), (1, 1), (1, 2), (2, 3), (3, 2)], outer), [[0, 1], [2, 3], [4]])


class Bodies(unittest.TestCase):
    CASES = {
        'metal, far from the origin': [(METAL, tube(.3, 60., 58.8))],
        'impedance': [(SKIN, tube(.25, .4, -.4))],
        'glass': [(GLASS, tube(.2, .35, -.35))],
        'coated': [(COAT, tube(.24, .29, -.29)), (CORE, tube(.2, .25, -.25))],
        'coated in part': [(METAL, [(0., .4), (.2, .4), (.2, .25)]), (COAT, [(.2, .25), (.24, .25), (.24, -.25), (.2, -.25)]),
                           (CORE, [(.2, .25), (.2, -.25)]), (METAL, [(.2, -.25), (.2, -.4), (0., -.4)])],
        'grooves': [(METAL, [(0., .6), (.2, .6), *[(r, .6-.3*i-dz) for i in range(3) for r, dz in ((.2, .2), (.15, .2), (.15, .3), (.2, .3))],
                             (.2, -.6), (0., -.6)])],
    }

    def test_the_fields_are_the_same(self):
        for name, segments in self.CASES.items():
            with self.subTest(name):
                found, pairs, integrated = body(segments)
                self.assertLess(integrated, .8*pairs)
                wanted, pairs, integrated = body(segments, each_alone)
                self.assertEqual(integrated, pairs)
                self.assertLess(abs(found-wanted).max(), 1e-10*abs(wanted).max())


if __name__ == '__main__':
    unittest.main()
