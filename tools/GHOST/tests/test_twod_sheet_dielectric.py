"""Independent circular modes and asymmetric air-side sheet junctions."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
from scipy import special

from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver


EXAMPLE = (Path(__file__).resolve().parents[1] / 'ghost_backend' / 'geometry' /
           'geometries' / 'material_examples' / 'type1_dielectric_bridge.geo')
CARD = '-0.045 0.0 0.055 0.0'
ANGLES = [7., 46., 84., 171., 217.]


def bridge(n):
    text = EXAMPLE.read_text(encoding='utf-8')
    return text.replace('3 16 0 ', f'3 {n} 0 ').replace('1 32 10 ', f'1 {2*n} 10 ')


def circular(n):
    t = -np.arange(n)*2*np.pi/n
    points = np.column_stack((np.cos(t), np.sin(t)))
    lines = ['Title: Dielectric core surrounded by an impedance sheet']
    for radius, name, props in [(1., 'core 3', '3 1 0 1 0'), (1.6, 'sheet 1', '1 1 10 0 0')]:
        lines.extend(['Segment: ' + name, 'properties: ' + props])
        for a, b in zip(points, np.roll(points, -1, axis=0)):
            lines.append(' '.join(f'{v:.15g}' for v in radius*np.r_[a, b]))
    return '\n'.join(lines + ['IBCS_Resistances:', '10 constant 120 -35 0 0',
                              'Dielectrics:', '1 2.5 -0.08 1.1 -0.01', ''])


def modes(frequency, te):
    """Match a regular core mode, an air annulus and an outgoing exterior wave."""
    eps, mu = 2.5-.08j, 1.1-.01j
    k = 2*np.pi*frequency*1.e9/299792458.
    index = np.sqrt(eps*mu)
    n = np.arange(-28, 29)
    u = special.jv(n, index*k)
    q = index/(eps if te else mu)*special.jvp(n, index*k)
    a = u*special.yvp(n, k) - q*special.yv(n, k)
    b = q*special.jv(n, k) - u*special.jvp(n, k)
    x = 1.6*k
    value = a*special.jv(n, x) + b*special.yv(n, x)
    flux = a*special.jvp(n, x) + b*special.yvp(n, x)
    ratio = 376.730313668/(120-35j)
    if te:
        value -= 1j*ratio*flux
    else:
        flux += 1j*ratio*value
    coeff = ((special.jv(n, x)*flux - special.jvp(n, x)*value) /
             (special.h2vp(n, x)*value - special.hankel2(n, x)*flux))
    return -4j*np.sum((-1.)**n*coeff)


def fields(text, backend='dense', degree=1, bistatic=False, frequency=1.):
    fn = solver.solve_bistatic_rcs_2d if bistatic else solver.solve_monostatic_rcs_2d
    opts = dict(factorization=backend, basis_order=degree, mesh_strategy='global',
                assembly_threads=1, blas_threads=1)
    extra = dict(observation_angles_deg=ANGLES) if bistatic else {}
    with execution_scope(opts, limit_blas=True):
        result = fn(build_geometry_snapshot(*parse_geometry(text)), [frequency], ANGLES,
                    geometry_units='meters', compute_condition_number=True,
                    strict_quality_gate=True, **extra)
    data = np.asarray([[complex(s['rcs_amp_real'], s['rcs_amp_imag'])
                        for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')])
    return data, result['metadata']


class SheetDielectricTests(unittest.TestCase):
    def test_cylindrical_series(self):
        ref = np.array([modes(.08, te) for te in (True, False)])[:, None]
        errors = []
        for n in (48, 96):
            vals, _ = fields(circular(n), 'compressed', frequency=.08)
            errors.append(np.max(abs(vals/ref - 1), axis=1))
        self.assertTrue(np.all(errors[1] < .3*errors[0]))
        self.assertLess(max(errors[1]), .0022)

    def test_bridge_convergence_and_independent_volume_model(self):
        # Separate Q1 volume discretization with a PML and split TE trace.
        # Reference spacing 0.8 mm with ten additional local halvings.
        ref = np.array([[-1.40044436+.65619217j, -1.50627588-1.15373377j, 2.31666953-4.08886088j,
                         -1.40654533+.60857557j, -1.34683425+.12260541j],
                        [.24787583+.20974667j, 1.60021973+.23169028j, -2.88047666+3.04553908j,
                         2.37758222-1.23359775j, 1.25432666-2.14767875j]])
        trial = [fields(bridge(n))[0] for n in (3, 8, 16)]
        peak = np.max(abs(ref), axis=1)
        self.assertLess(max(np.max(abs(trial[-1] - ref), axis=1)/peak), .0015)
        self.assertTrue(np.all(np.max(abs(trial[2]-trial[1]), axis=1)
                               < np.max(abs(trial[1]-trial[0]), axis=1)))

    def test_endpoints_direction_and_bistatic(self):
        text = bridge(3)
        ref, _ = fields(text)
        reverse, _ = fields(text.replace(CARD, '0.055 0.0 -0.045 0.0'))
        np.testing.assert_allclose(reverse, ref, atol=1.e-10)
        for limit, backend in [('1', 'cpu_hmatrix'), ('1024', 'cpu_compressed')]:
            with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS=limit):
                grid, metadata = fields(text, 'compressed', bistatic=True)
            self.assertEqual(metadata['linear_backend'], backend)
            np.testing.assert_allclose(grid.reshape(2, 5, 5).diagonal(axis1=1, axis2=2),
                                       ref, rtol=1.e-10, atol=1.e-11)

    def test_disconnected_equal_materials_and_gap(self):
        # Reassigning a material ID cannot join the two independent interiors.
        text = bridge(3).replace(CARD, '-0.04 0.0 0.05 0.0').replace(
            '2 2.2 -0.18 1.1 -0.015', '2 3.4 -0.08 1 0')
        a, _ = fields(text, degree=2)
        b, _ = fields(text.replace('3 3 0 2 0', '3 3 0 1 0'), 'compressed', degree=2)
        np.testing.assert_allclose(a, b, rtol=1e-10, atol=1e-11)

    def test_reject_embedded_or_crossing_sheet(self):
        for replacement in ('-0.1 0 -0.06 0', '-0.1 .004 .06 .004'):
            with self.assertRaisesRegex(ValueError, 'material-region|intersection'):
                fields(bridge(3).replace(CARD, replacement))
