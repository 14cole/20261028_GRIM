"""Automatic on small bodies: the P2/P3 pair, and the field of a gap less the same skin without it.

    python -m unittest tests.test_twod_small_bodies      # from the GHOST folder
"""
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy import special as sp

from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.runs.quality import scale_snapshot_panel_density
from ghost_backend.twod import solver
from ghost_backend.twod.adaptive_geometry import SMALL_REFERENCE_PANELS, starting_coarsening
from ghost_backend.twod.geometry import _build_panels, _mesh_wavelength_for_snapshot
from ghost_backend.twod.preparation import prepare_geometry

FILL = 3.1-.09j


def snapshot(*parts, resistance=''):
    """Segments (properties, points) in meters."""
    text = 'Title: small body\n'
    for i, (properties, points) in enumerate(parts):
        text += 'Segment: part{} {}\nproperties: {}\n'.format(i, properties.split()[0], properties)
        text += ''.join('{:.17g} {:.17g} {:.17g} {:.17g}\n'.format(*a, *b) for a, b in zip(points, points[1:]))
    return build_geometry_snapshot(*parse_geometry(
        text+'IBCS_Resistances:\n'+resistance+'\n\nDielectrics:\n1 3.1 -0.09 1 0\n'))


def fields(body, frequency, angles, **options):
    """Amplitudes (HH and VV by angle) of a checked run, and its metadata."""
    options = dict(automatic_options(), assembly_threads=2, blas_threads=1, **options)
    result = solver.solve_monostatic_rcs_2d_certified(body, [frequency], list(map(float, angles)),
                                                      geometry_units='meters', execution_options=options)
    return amplitudes(result), result['metadata']


def amplitudes(result):
    return np.array([[complex(row['rcs_amp_real'], row['rcs_amp_imag']) for row in result['co_solved_samples'][pol]]
                     for pol in ('HH', 'VV')])


def off(value, exact):
    """Largest difference of each polarization over the largest exact value."""
    return abs(value-exact).max(axis=1)/abs(exact).max(axis=1)


def skin_with_gap(width, depth, kind, length=.18, height=.064, middle=.007):
    """A metal panel, with a gap in its upper side or without it."""
    a, b, x, y = middle-width/2, middle+width/2, length/2, height/2
    skin = [(b, y), (x, y), (x, -y), (-x, -y), (-x, y), (a, y)]
    walls = [(a, y), (a, y-depth), (b, y-depth), (b, y)]
    if kind == 'filled':
        return snapshot(('2 0 0 0 0', skin), ('3 0 0 1 0', [walls[0], walls[3]]), ('4 0 0 1 0', walls))
    return snapshot(('2 0 0 0 0', skin+(walls[1:] if kind == 'open' else [skin[0]])))


def arc(radius, start, stop, sides):
    """A polygon with the mean radius of the arc."""
    turn = np.linspace(start, stop, sides+1)
    return radius/(1-((stop-start)/sides/2)**2/3)*np.column_stack((np.cos(turn), np.sin(turn)))


def power_series(order, x):
    """0F1(order; -x^2/4) and x times its derivative: a Bessel function without its power of x."""
    term = np.ones(len(order), complex)
    value, slope = term.copy(), 0*term
    for i in range(1, 40):
        term = -term*x**2/4/(i*(order+i-1))
        value, slope = value+term, slope+2*i*term
    return value, slope


def groove(outer, inner, half, frequency, pol, looks, eps, basis=10, modes=3000, orders=45000):
    """Exact field of a metal cylinder with a groove less that of the plain cylinder, by mode matching.

    The groove fills inner < radius < outer within ``half`` radians of its middle. The unknown on its mouth,
    u = Ez (HH) or du/dr/eps with u = Hz (VV), is a sum of Gegenbauer polynomials with the weight of a metal edge.
    """
    hard = pol == 'VV'
    k = 2*np.pi*frequency*1e9/299792458.
    x, inside = k*outer, k*np.sqrt(eps+0j)
    alpha, degree = (1/6 if hard else 7/6), np.arange(basis)

    def transform(order):       # integral of every basis function times exp(j order phi)
        t = np.asarray(order, float)[:, None]*half
        size = np.maximum(abs(t), 1e-9)
        return half*1j**degree*np.where(t < 0, (-1.)**degree, 1)*sp.jv(degree+alpha, size)*(2/size)**alpha

    # Outside: a field H_n(kr) exp(jn phi) for each order, n and -n together.
    n = np.arange(orders+1)
    ratio = np.empty(orders+1, complex)
    ratio[1] = sp.hankel2(0, x)/sp.hankel2(1, x)
    for i in range(1, orders):
        ratio[i+1] = 1/(2*i/x-ratio[i])
    slope = np.append(-k/ratio[1], k*(ratio[1:]-n[1:]/x))
    t = transform(n)
    weight = (1/slope if hard else slope)*np.where(n == 0, 1, 2)/(2*np.pi)
    outside = (np.conj(t)*weight[:, None]).T@t*((degree[:, None]+degree) % 2 == 0)
    # In the groove: sines (HH) or cosines (VV) that meet its walls, and powers of the radius that meet its floor.
    m = np.arange(0 if hard else 1, modes+1)
    order = m*np.pi/(2*half)
    v = np.where(m == 0, .5, order)
    v = np.where(abs(v-np.round(v)) < 1e-6, np.round(v)+1e-6, v)      # a whole order divides by zero below
    shrink = (inner/outer)**(2*v)
    (p, dp), (q, dq) = power_series(v+1, inside*outer), power_series(1-v, inside*outer)
    (p0, dp0), (q0, dq0) = power_series(v+1, inside*inner), power_series(1-v, inside*inner)
    if hard:
        p0, q0 = v*p0+dp0, dq0-v*q0
    value, change = p*q0-shrink*q*p0, ((v*p+dp)*q0-shrink*(dq-v*q)*p0)/outer
    if hard:
        response = eps*value/change
        a, b = inside*outer, inside*inner
        response[0] = eps*((sp.jv(0, a)*sp.yvp(0, b)-sp.yv(0, a)*sp.jvp(0, b))
                           / (sp.jvp(0, a)*sp.yvp(0, b)-sp.yvp(0, a)*sp.jvp(0, b))/inside)
    else:
        response = change/value
    turn = np.exp(1j*m*np.pi/2)[:, None]
    up, down = turn*transform(order), np.conj(turn)*transform(-order)
    shape = (up+down)/2 if hard else (up-down)/2j
    groove_part = (np.conj(shape)*(response/np.where(m == 0, 2*half, half))[:, None]).T@shape
    n = np.arange(-60, 61)
    t, wave = transform(n), sp.h2vp(n, x) if hard else sp.hankel2(n, x)
    out = []
    for look in np.radians(looks):
        incident = 1j**n*np.exp(-1j*n*look)*(-1 if hard else k)*2j/(np.pi*x*wave)
        mouth = np.conj(t)@np.linalg.solve(groove_part-outside, t.T@incident)/(2*np.pi)
        out.append(-4j*np.sum(mouth*1j**n*np.exp(1j*n*look)/(wave*(k if hard else 1))))
    return np.array(out)


class SmallBodies(unittest.TestCase):
    def test_gap_less_skin(self):
        # Far below the panel's peak, so that the errors of the two runs show. With linear elements the filled
        # gap was off by 100, 52 and 11 % in HH, or 20, 9 and 5 dB.
        for frequency, width, depth, limit in ((1., .001, .022, .02), (3., .0005, .01, .01), (1., .003, .022, .005)):
            angles = np.arange(0, 181, 12)
            skin, gaps = skin_with_gap(width, depth, 'none'), {k: skin_with_gap(width, depth, k) for k in ('open', 'filled')}
            fixed = dict(basis_order=3, mesh_strategy='global', factorization='dense')
            fine = fields(skin, frequency, angles, **fixed)[0]
            value, _ = fields(skin, frequency, angles)
            for kind, body in gaps.items():
                with self.subTest(kind, frequency=frequency, width=width):
                    result, meta = fields(body, frequency, angles)
                    self.assertTrue(meta['mesh_convergence_certified'])
                    self.assertEqual((meta['adaptive_mesh']['used'], meta['polynomial_degree']), (True, 3))
                    errors = off(result-value, fields(body, frequency, angles, **fixed)[0]-fine)
                    self.assertLess(errors[0], 3*limit)
                    self.assertLess(errors[1], limit)

    def test_groove_in_a_cylinder_against_its_series(self):
        outer, depth, frequency, sides = .05, .01, 3., 240
        looks, up = np.arange(-90, 91, 30), np.pi/2
        # 2 mm and, at 9 degrees, 8 mm wide. There the orders of the fields in the groove are whole numbers.
        for half, pieces in ((.0203, 4), (np.pi/40, 8)):
            skin = arc(outer, up-half, up+half-2*np.pi, sides)
            mouth, floor = arc(outer, up+half, up-half, pieces), arc(outer-depth, up+half, up-half, pieces)
            mouth[[0, -1]] = skin[[-1, 0]]
            walls = [skin[-1], *floor, skin[0]]
            plain, _ = fields(snapshot(('2 0 0 0 0', [*skin, *mouth[1:]])), frequency, looks+90)
            for eps, body in ((1., snapshot(('2 0 0 0 0', [*skin, *walls[1:]]))),
                              (FILL, snapshot(('2 0 0 0 0', skin), ('3 0 0 1 0', mouth), ('4 0 0 1 0', walls)))):
                with self.subTest(half=half, eps=eps):
                    exact = np.array([groove(outer, outer-depth, half, frequency, pol, looks, eps) for pol in ('HH', 'VV')])
                    errors = off(fields(body, frequency, looks+90)[0]-plain, exact)
                    self.assertLess(errors[0], 5e-3)        # HH of the narrow one is 55 dB below the cylinder
                    self.assertLess(errors[1], 2e-3)

    def test_sheet_that_ends_on_a_dielectric(self):
        # GHOST's example of a card between two blocks. Linear elements were off by 0.04 % in VV, and
        # cubic ones without smaller panels at the ends of the card by 0.2 %.
        path = Path(solver.__file__).parents[1]/'geometry/geometries/material_examples/type1_dielectric_bridge.geo'
        body = build_geometry_snapshot(*parse_geometry(path.read_text(encoding='utf-8')))
        value, meta = fields(body, 1., [0., 45., 90., 135.])
        self.assertTrue(meta['adaptive_mesh']['used'])
        fine = fields(scale_snapshot_panel_density(body, 1.5), 1., [0., 45., 90., 135.],
                      basis_order=3, mesh_strategy='global', factorization='dense')[0]
        self.assertLess(off(value, fine).max(), 1e-4)

    def test_a_fixed_mesh_is_the_same_with_and_without_the_gap(self):
        # The usual choices of the window. The filling has shorter waves than air, but only its own sides
        # get shorter panels. The panel is long enough for Automatic to start with a coarser mesh.
        frequency, size = 2.97, (.0005, .01)
        bodies = [skin_with_gap(*size, kind, .62, .095, .027) for kind in ('filled', 'none')]
        meshes = []
        for body in bodies:
            with execution_scope(dict(mesh_strategy='local')):
                _, _, materials, scale = prepare_geometry(body, None, 'meters')
                wavelength = _mesh_wavelength_for_snapshot(body, materials, frequency)[0]
                meshes.append(_build_panels(body, scale, wavelength, materials=materials, frequencies_ghz=[frequency],
                                            segment_wavelengths=solver.segment_wavelengths(body, materials, [frequency], scale, wavelength)))
        sides = [{(*p.p0, *p.p1) for p in mesh if p.center[1] < .0474} for mesh in meshes]
        in_gap = {(*p.p0, *p.p1) for p in meshes[0] if abs(p.center[0]-.027) < .0003 and p.center[1] < .0474}
        self.assertGreater(len(sides[1]), 100)
        self.assertEqual(sides[0]-in_gap, sides[1])
        self.assertLess(max(p.length for p in meshes[0]), .299792458/frequency/20*1.02)
        fixed = dict(basis_order=3, mesh_strategy='local')
        fine = [fields(scale_snapshot_panel_density(body, 1.5), frequency, range(0, 181, 12), **fixed)[0] for body in bodies]
        value = [amplitudes(solver.solve_monostatic_rcs_2d(
            body, [frequency], list(map(float, range(0, 181, 12))), geometry_units='meters',
            execution_options=dict(automatic_options(), assembly_threads=2, blas_threads=1, **fixed))) for body in bodies]
        errors = off(value[0]-value[1], fine[0]-fine[1])
        self.assertLess(errors[0], .05)             # HH is 102 dB below the panel
        self.assertLess(errors[1], 1e-3)

    def test_first_candidate(self):
        def first(body, frequency):
            _, _, materials, scale = prepare_geometry(body, None, 'meters')
            return starting_coarsening(body, materials, [frequency], scale)[0]
        square = [(0, 0), (0, .1), (.1, .1), (.1, 0), (0, 0)]
        for n, frequency, expected in ((0, 1., 1.), (0, 60., 8.), (-10, 30., 1.), (-10, 60., 4.),
                                       (20, 1., 1.), (SMALL_REFERENCE_PANELS, 1., None)):
            with self.subTest(n=n, frequency=frequency):
                self.assertEqual(first(snapshot(('2 {} 0 0 0'.format(n), square)), frequency), expected)
        # A tapered resistance is sampled once per panel.
        self.assertIsNone(first(snapshot(('1 0 1 0 0', square[:2]), resistance='1 linear 50 0 400 0'), 1.))

    def test_linear_pair_if_the_candidate_fails(self):
        body, angles = skin_with_gap(.003, .01, 'none'), [0., 40., 90.]
        solve = solver.solve_monostatic_rcs_2d
        linear, _ = fields(body, 1., angles, basis_order=1, mesh_strategy='global', factorization='dense')

        def refuse(problem):
            def low_level(*args, **kwargs):
                if '_2d_hp_coarsening' in kwargs['geometry_snapshot']:
                    raise problem
                return solve(*args, **kwargs)
            return low_level
        from ghost_backend.execution.errors import BackendNumericalError
        for problem in (ValueError('No such integral.'), BackendNumericalError('Residual too large.'), MemoryError('Full.')):
            with self.subTest(type(problem).__name__), patch.object(solver, 'solve_monostatic_rcs_2d', refuse(problem)):
                value, meta = fields(body, 1., angles)
                self.assertEqual((meta['adaptive_mesh']['fallback'], meta['polynomial_degree']), (True, 1))
                np.testing.assert_array_equal(value, linear)
        with patch.object(solver, 'solve_monostatic_rcs_2d', refuse(InterruptedError('Stopped.'))):
            self.assertRaises(InterruptedError, fields, body, 1., angles)


if __name__ == '__main__':
    unittest.main()
