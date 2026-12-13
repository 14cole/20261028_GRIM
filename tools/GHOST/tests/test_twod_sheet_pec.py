"""Regressions for the mixed sheet and closed PEC formulation on both CPU paths."""
import os
import unittest
from unittest.mock import patch

import numpy as np
from scipy import special

from ghost_backend.compressed.coefficients import NativeOracle
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import sheet


def scene(chords, circular_sheet=False):
    def circle(radius):
        t = -2*np.pi*np.arange(chords)/chords
        pts = radius*np.column_stack((np.cos(t), np.sin(t)))
        return np.vstack((pts, pts[0]))

    x = np.linspace(-.56, 1.14, chords//4 + 1)
    card = circle(1.6) if circular_sheet else np.column_stack((x, 1.51 + .18*x + .105*x*x))
    lines = ['Title: Mixed PEC and sheet']
    for name, props, pts in [('body', '2 1 0 0 0', circle(1.)), ('sheet', '1 1 10 0 0', card)]:
        lines += ['Segment: ' + name, 'properties: ' + props]
        lines += [' '.join(f'{v:.15g}' for v in (*p, *q)) for p, q in zip(pts, pts[1:])]
    text = '\n'.join(lines + ['IBCS_Resistances:', '10 constant 120 -35 0 0', '', 'Dielectrics:', ''])
    return build_geometry_snapshot(*parse_geometry(text))


def fields(geometry, f, method, bistatic=False):
    fn = solver.solve_bistatic_rcs_2d if bistatic else solver.solve_monostatic_rcs_2d
    extra = dict(observation_angles_deg=[22., 67., 191.]) if bistatic else {}
    opts = dict(factorization=method, basis_order=1, mesh_strategy='global',
                assembly_threads=1, blas_threads=1)
    with execution_scope(opts, limit_blas=True):
        result = fn(geometry, [f], [0., 47., 113.], geometry_units='meters',
                    compute_condition_number=True, strict_quality_gate=True, **extra)
    assert result['metadata']['quality_gate']['passed']
    return {ch: np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag'])
                          for r in result['co_solved_samples'][ch]]) for ch in ('VV', 'HH')}


def concentric(f, pol):
    """Cylindrical modes with PEC at r=1 and impedance jump at r=1.6 metres."""
    n = np.arange(-32, 33)
    k = 2*np.pi*f*1.e9/299792458.
    z = 120 - 35j
    eta = 376.730313668
    # The standing wave in the annulus satisfies the inner boundary exactly.
    c, d = ((special.yv(n, k), special.jv(n, k)) if pol == 'TM'
            else (special.yvp(n, k), special.jvp(n, k)))
    x = 1.6*k
    u = c*special.jv(n, x) - d*special.yv(n, x)
    v = c*special.jvp(n, x) - d*special.yvp(n, x)
    # Continue the scalar field and derivative with respect to kr into air.
    if pol == 'TM':
        v = v + 1j*eta/z*u
    else:
        u = u + eta/(1j*z)*v
    coeff = ((special.jv(n, x)*v - special.jvp(n, x)*u) /
             (special.h2vp(n, x)*u - special.hankel2(n, x)*v))
    return -4j*np.sum(coeff*(-1.)**n)


class MixedConductorTests(unittest.TestCase):
    def test_strict_near_interior_resonances(self):
        n = 96
        theta = 2*np.pi/n
        correction = np.sqrt(theta/np.sin(theta))
        for root in (special.jn_zeros(0, 1)[0], special.jnp_zeros(1, 1)[0]):
            f = root*correction*299792458/(2*np.pi*1.e9)
            reference = fields(scene(n), f, 'dense')
            for threshold in ('1', '1024'):
                with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS=threshold):
                    trial = fields(scene(n), f, 'compressed')
                for ch in reference:
                    np.testing.assert_allclose(trial[ch], reference[ch], rtol=1e-10, atol=1e-11)

    def test_permuted_queries_and_bistatic_projection(self):
        original = sheet.assemble_system
        checked = []
        def verify(mesh, infos, pol, k, *args, **kwargs):
            dense, ends = original(mesh, infos, pol, k, *args, **kwargs)
            oracle = NativeOracle(mesh, infos, pol, k, 'sheet')
            self.assertIsNotNone(oracle.combination)
            np.testing.assert_array_equal(ends, oracle.endpoints)
            ids = np.random.default_rng(3).permutation(len(mesh.nodes))
            src = oracle.combination['node_sigma'][ids]
            for rows, cols in [(ids, ids[::-1]), (ids[::2], ids[1::3]),
                               (ids, ids[src == 0]), (ids, ids[src != 0]),
                               (ids[:0], ids), (ids, ids[:0])]:
                actual, tail = oracle.get_with_error(rows, cols)
                np.testing.assert_array_equal(tail, 0.)
                np.testing.assert_allclose(actual, dense[np.ix_(rows, cols)], rtol=1e-11,
                                           atol=1e-13*np.max(abs(dense)))
            checked.append(pol)
            return dense, ends
        with patch.object(sheet, 'assemble_system', side_effect=verify):
            reference = fields(scene(64), .11, 'dense', True)
        self.assertCountEqual(checked, ['TE','TM'])
        for threshold in ('1', '1024'):
            with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS=threshold):
                trial = fields(scene(64), .11, 'compressed', True)
            for ch in reference:
                self.assertEqual(reference[ch].size, 9)
                np.testing.assert_allclose(trial[ch], reference[ch], rtol=1e-10, atol=1e-11)

    def test_circular_sheet_converges_to_independent_series(self):
        f = .11474303351679863
        coarse, fine = (fields(scene(n, True), f, 'compressed') for n in (64, 128))
        for ch, pol in [('HH', 'TM'), ('VV', 'TE')]:
            exact = concentric(f, pol)
            error = np.max(abs(fine[ch]/exact-1))
            self.assertLess(error, .002)
            self.assertLess(error, .35*np.max(abs(coarse[ch]/exact-1)))
