"""Thin dielectric layers (TYPE 1) with open ends against the real slab, a TYPE 3 rectangle.

    python -m unittest tests.test_twod_thin_layer      # from the GHOST folder
"""
import unittest
import warnings

import numpy as np

from ghost_backend.execution.options import efficient_defaults
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
from ghost_backend.twod.formulations.thin_layer_qualification import _sheet_poles

THICKNESS, ANGLES = .0005, [0., 30., 60., 90.]


def scene(properties, points, material, layer=''):
    lines = ''.join('{:.15g} {:.15g} {:.15g} {:.15g}\n'.format(*a, *b) for a, b in zip(points, points[1:]))
    return build_geometry_snapshot(*parse_geometry(
        'Title: layer\nSegment: part {}\nproperties: {}\n{}IBCS_Resistances:\n{}\nDielectrics:\n1 {}\n'.format(
            properties.split()[0], properties, lines, layer, material)))


def strip(width, material):
    return scene('1 0 10 0 0', [(-width/2, 0), (width/2, 0)], material, '10 thin_dielectric {} 1'.format(THICKNESS))


def slab(width, material):
    x, y = width/2, THICKNESS/2
    return scene('3 -40 0 1 0', [(-x, -y), (-x, y), (x, y), (x, -y), (-x, -y)], material)


def fields(function, geometry, frequencies, **options):
    options = dict(efficient_defaults(), assembly_threads=1, blas_threads=1, **options)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        result = function(geometry, frequencies, ANGLES, geometry_units='meters', execution_options=options)
    return result, {p: np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][p]])
                    for p in ('VV', 'HH')}


class ThinLayer(unittest.TestCase):
    # The law without its bound resonates here, on the short elements at the ends, and is off by 1.6 to 7 % of the peak.
    RESONANT = (('4.2 -0.04 1 0', 3.5), ('1 0 4.2 -0.04', 3.5), ('0.4 -0.02 1 0', 6.25), ('3 0 0.4 -0.02', 5.5))

    def test_an_open_strip_scatters_like_the_real_slab(self):
        for material, frequency in self.RESONANT:
            fixed = dict(mesh_strategy='global', basis_order=1, factorization='dense')
            _, got = fields(solver.solve_monostatic_rcs_2d, strip(.06, material), [frequency], **fixed)
            _, slabs = fields(solver.solve_monostatic_rcs_2d, slab(.06, material), [frequency], **dict(fixed, basis_order=2))
            for polarization in ('VV', 'HH'):
                with self.subTest(material=material, polarization=polarization):
                    exact = slabs[polarization]
                    self.assertLess(abs(got[polarization]-exact).max(), .013*abs(exact).max())

    def test_the_checked_default_solves_a_sweep(self):
        frequencies = [3.3, 3.4, 3.5, 3.6, 3.7, 3.8]
        result, _ = fields(solver.solve_monostatic_rcs_2d_certified, strip(.15, '4.2 -0.04 1 0'), frequencies)
        self.assertTrue(result['metadata']['mesh_convergence_certified'])
        self.assertEqual(len(result['co_solved_samples']['VV']), len(frequencies)*len(ANGLES))

    def test_dense_and_compressed_agree(self):
        for material in ('4.2 -0.04 1 0', '3 0 0.4 -0.02'):
            both = [fields(solver.solve_monostatic_rcs_2d, strip(.06, material), [3.5], mesh_strategy='global',
                           basis_order=1, factorization=kind)[1] for kind in ('dense', 'compressed')]
            for polarization in ('VV', 'HH'):
                dense, compressed = (b[polarization] for b in both)
                self.assertLess(abs(dense-compressed).max(), 1e-9*abs(dense).max(), (material, polarization))

    def test_the_law_has_no_modes_shorter_than_the_slab_can_carry(self):
        for beta in (.3, .9, 1.1, 2., 4.2, 10., 80.):
            for alpha in (1., .5, 3.):
                delta = .1/max(1., (alpha*beta)**.5)
                roots = [x for _, x in _sheet_poles(complex(alpha), complex(beta), delta) if x.real > 0]
                self.assertTrue(all(abs(x) < .15 for x in roots), (alpha, beta, roots))


if __name__ == '__main__':
    unittest.main()
