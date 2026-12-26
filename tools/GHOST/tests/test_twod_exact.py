"""Round cylinders against their exact series: Dense and the FMM, and the series themselves.

    python -m unittest tests.test_twod_exact      # from the GHOST folder
"""
import unittest
import warnings

import numpy as np

from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
from ghost_backend.validation import cylinder, sphere

# A wave loses about 40 dB on its way through the absorber and back.
ABSORBER, CORE = (6-5j, 1.6-1.2j), (2.5-.05j, 1.)
TABLES = 'IBCS_Resistances:\n1 constant 150 80 0 0\n\nDielectrics:\n1 6 -5 1.6 -1.2\n2 2.5 -0.05 1 0\n'
OUTER, INNER, CENTRE, FREQUENCY = .05, .044, np.array([.03, -.05]), 8.     # metres and GHz; off centre, so that phases count
# name: (segments as (properties, radius), core and layers of the series)
BODIES = {
    'metal': ([('2 -5 0 0 0', OUTER)], (OUTER,), []),
    'impedance': ([('2 -5 1 0 0', OUTER)], (OUTER, 150+80j), []),
    'glass': ([('3 -5 0 2 0', OUTER)], (OUTER, *CORE), []),
    'absorber on metal': ([('3 -5 0 1 0', OUTER), ('4 -5 0 1 0', INNER)], (INNER,), [(OUTER, *ABSORBER)]),
    'absorber on impedance': ([('3 -5 0 1 0', OUTER), ('4 -5 1 1 0', INNER)], (INNER, 150+80j), [(OUTER, *ABSORBER)]),
    'absorber on glass': ([('3 -5 0 1 0', OUTER), ('5 -5 0 1 2', INNER)], (INNER, *CORE), [(OUTER, *ABSORBER)]),
}


def geometry(name, sides=512):
    sides //= len(BODIES[name][0])
    text = 'Title: '+name+'\n'
    angles = np.pi-2*np.pi*np.arange(sides+1)/sides
    for i, (properties, radius) in enumerate(BODIES[name][0]):
        # A polygon with the circle's area.
        points = CENTRE+radius*np.sqrt((2*np.pi/sides)/np.sin(2*np.pi/sides))*np.column_stack((np.cos(angles), np.sin(angles)))
        points[-1] = points[0]
        text += 'Segment: part{} {}\nproperties: {}\n'.format(i, properties.split()[0], properties)
        text += ''.join('{:.15g} {:.15g} {:.15g} {:.15g}\n'.format(*a, *b) for a, b in zip(points, points[1:]))
    return build_geometry_snapshot(*parse_geometry(text+TABLES))


def exact(name, incident, observed):
    """Amplitudes by angle for VV (TE) and HH (TM), with the phase of a body beside the origin."""
    a, b = np.radians(incident), np.radians(observed)
    path = CENTRE[0]*(np.cos(a)+np.cos(b))+CENTRE[1]*(np.sin(a)+np.sin(b))
    phase = np.exp(2j*np.pi*FREQUENCY*1e9/cylinder.C0*path)
    return np.array([[cylinder.layered_cylinder_amplitude(*BODIES[name][1:], FREQUENCY*1e9, pol, turn) for turn in observed-incident]
                     for pol in ('TE', 'TM')])*phase


class ExactCylinders(unittest.TestCase):
    """The amplitude and phase of both solvers, with the settings of a specified mesh in GHOST's window."""
    def solve(self, name, factorization, observed=None):
        options = dict(basis_order=2 if observed is None else 1, mesh_strategy='global', factorization=factorization,
                       assembly_threads=2, blas_threads=2)
        angles = np.array([0., 33., 201.])
        with execution_scope(options, limit_blas=True), warnings.catch_warnings():
            warnings.simplefilter('ignore')
            if observed is None:
                result = solver.solve_monostatic_rcs_2d(geometry(name), [FREQUENCY], angles.tolist(), geometry_units='meters')
            else:
                result = solver.solve_bistatic_rcs_2d(geometry(name, 1024), [FREQUENCY], [33.], observed.tolist(), geometry_units='meters')
        self.assertEqual(result['metadata']['linear_backend'], dict(dense='cpu', compressed='cpu_fmm')[factorization])
        fields = np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')])
        wanted = exact(name, angles, angles) if observed is None else exact(name, np.full(len(observed), 33.), observed)
        return (abs(fields-wanted).max(1)/abs(wanted).max(1)).max()

    def test_both_solvers_match_the_series(self):
        for name in BODIES:
            for factorization in ('dense', 'compressed'):
                with self.subTest(body=name, solver=factorization):
                    self.assertLess(self.solve(name, factorization), 2e-5)

    def test_separate_receivers(self):
        for factorization in ('dense', 'compressed'):
            with self.subTest(solver=factorization):
                self.assertLess(self.solve('metal', factorization, np.array([33., 90., 170., 213.])), 2e-5)


class Series(unittest.TestCase):
    """The series themselves, at 10 GHz and in metres."""
    def test_values_computed_with_forty_digits(self):
        # From a series written apart from GHOST's, with mpmath: J and Y, 40 digits more than the absorption takes away.
        for core, layers, te, tm in (
                ((.12,), [(.126, 4-1.5j, 1.5-.3j)], 7.25198625868+1.21677444749j, -7.27907109669-1.01881110132j),
                ((.1, 150+80j), [(.12, 8-8j, 2-1j)], -5.49056740726-4.32910030665j, 5.6059903198+4.14369713796j),
                ((.12, 30-20j, 1.), [(.13, 2.5-.05j, 1.)], -.181559547901+12.5870458604j, -.179509101957-12.5318223262j),
                ((.51, 8-8j, 2-1j), [], -10.4052777268-9.94941478376j, 10.4694982166+9.86598813932j),
                ((.12,), [(.123, 8-8j, 2-1j), (.13, 3-.1j, 1.)], -3.47395451391+5.61985780873j, 3.34850760644-5.75582179533j),
                ((.02,), [(.2, 1.5, 1.)], 5.75175491145+5.71754847706j, -4.78914880772-9.10520188869j)):
            for pol, wanted in (('TE', te), ('TM', tm)):
                with self.subTest(core=core, pol=pol):
                    self.assertLess(abs(cylinder.layered_cylinder_amplitude(core, layers, 10e9, pol)-wanted), 1e-9*abs(wanted))
        for found, wanted in (
                (sphere.sigma_coated_pec_sphere(.12, .126, 4-1.5j, 1.5-.3j, 10e9), .00806616068032),
                (sphere.sigma_dielectric_sphere(.51, 8-8j, 2-1j, 10e9), .125995284589),
                (sphere.sigma_multilayer_pec_sphere([.12, .123, .13], [8-8j, 3-.1j], [2-1j, 1.], 10e9), .00676368697352)):
            self.assertLess(abs(found/wanted-1), 1e-9)

    def test_orders_too_high_for_a_small_wave_number(self):
        # Orders up to about 300 count in air. Inside this material J is then too small for a number.
        material, frequency = (.001, 1.), 250*cylinder.C0/(2*np.pi)     # k0*a = 250; 40 digits as above
        for pol, wanted in (('TE', -18.644221482505-50.416688036921j), ('TM', 14.187848012332+50.916924842892j)):
            for core, layers in (((1., *material), []), ((.5, *material), [(1., *material)]), ((.9, *material), [(1., *material)])):
                with self.subTest(core=core, pol=pol):
                    self.assertLess(abs(cylinder.layered_cylinder_amplitude(core, layers, frequency, pol)-wanted), 1e-9*abs(wanted))
        self.assertLess(abs(sphere.sigma_dielectric_sphere(1., *material, frequency)/2.7101982012392-1), 1e-9)

    def test_layers_that_change_nothing(self):
        coat = (5-2j, 1.4-.6j)
        for pol in ('TE', 'TM'):
            def amplitude(core, *layers):
                return cylinder.layered_cylinder_amplitude(core, list(layers), 10e9, pol)
            pairs = {
                'air': (amplitude((.1,), (.15, 1, 1)), cylinder.pec_cylinder_backscatter_amplitude(.1, 10e9, pol)),
                'a coating in two parts': (amplitude((.1,), (.103, *coat), (.108, *coat)), amplitude((.1,), (.108, *coat))),
                'a core of the same material': (amplitude((.1, *coat), (.108, *coat)), amplitude((.108, *coat))),
                'metal deep in an absorber': (amplitude((.1,), (.3, *coat)), amplitude((.3, *coat)))}
            for name, (one, other) in pairs.items():
                with self.subTest(name=name, pol=pol):
                    self.assertLess(abs(one-other), 1e-10*abs(other))
            self.assertAlmostEqual(cylinder.sigma_impedance_cylinder(.1, 150+80j, 10e9, pol),
                                   abs(amplitude((.1, 150+80j)))**2/(8*np.pi*10e9/cylinder.C0), places=12)

    def test_what_cannot_be_computed_is_refused(self):
        for core, layers in (((.2,), [(.1, 2, 1)]), ((1.,), [(1.0005, 1e-4, 1e-3)]), ((1.98, .001, 1), [(2., .001, 1)])):
            with self.assertRaises(ValueError):
                cylinder.layered_cylinder_amplitude(core, layers, 10e9, 'TE')


if __name__ == '__main__':
    unittest.main()
