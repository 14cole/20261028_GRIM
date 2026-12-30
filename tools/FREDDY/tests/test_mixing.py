"""Effective-medium rules against exact laminates and defining equations."""
import math
import unittest

import numpy as np

from ibc.compute import C0, EPS0, MIX_RULES, combine_mix, compute_angle_metrics_many

from test_stack_solver import slab

EPS = (2.5 - 0.05j, 9 - 1.5j)
MU = (1 + 0j, 3 - 1.2j)
FRACTIONS = (0.35, 0.65)


def mix(rule, eps=EPS, mu=MU, fractions=FRACTIONS):
    table = combine_mix([10.0], [[e] for e in eps], [[m] for m in mu], list(fractions), rule)
    return table.eps_r[0], table.mu_r[0]


class Laminates(unittest.TestCase):
    def test_parallel_rule_matches_a_fine_laminate(self):
        """Broadside incidence puts both fields in the laminae."""
        eps, mu = mix('linear')
        period, count, f = 2e-6, 1500, [10.0]
        fine = [slab(e, m, w*period) for _ in range(count) for e, m, w in zip(EPS, MU, FRACTIONS)]
        solid = [slab(eps, mu, period*count)]
        a, b = (compute_angle_metrics_many(f, 0.0, s, 'te') for s in (fine, solid))
        for key in ('metal_loss_db', 'air_loss_db', 'insertion_loss_db'):
            self.assertAlmostEqual(a[key][0], b[key][0], delta=2e-3)

    def test_series_rule_matches_a_wave_traveling_along_the_laminae(self):
        """E is normal and H is parallel to the laminae.

        With the correct effective index the exact periodic (Bloch) solution
        has no phase change across the laminae.
        """
        eps, mu = mix('harmonic')
        omega = 2*math.pi*10e9
        k0 = omega/C0
        kx2 = eps*mu*k0*k0
        cell, period = np.eye(2, dtype=complex), C0/10e9/500
        for e, m, w in zip(EPS, MU, FRACTIONS):
            kz, d = np.sqrt(k0*k0*e*m - kx2), w*period
            z = kz/(omega*EPS0*e)
            cell = cell @ np.array([[np.cos(kz*d), 1j*z*np.sin(kz*d)], [1j*np.sin(kz*d)/z, np.cos(kz*d)]])
        across = 2*(1 - np.trace(cell)/2)/(period*k0)**2
        self.assertLess(abs(across)/abs(eps*mu), 1e-3)

    def test_series_rule_uses_the_parallel_mean_for_permeability(self):
        eps, mu = mix('harmonic')
        self.assertAlmostEqual(eps, 1/sum(w/e for w, e in zip(FRACTIONS, EPS)), places=12)
        self.assertEqual(mu, mix('linear')[1])


class Rules(unittest.TestCase):
    def test_pure_and_identical_components_are_unchanged(self):
        for rule in MIX_RULES:
            with self.subTest(rule=rule):
                same = mix(rule, eps=(4 - 0.3j,)*2, mu=(1.4 - 0.2j,)*2)
                self.assertLess(abs(same[0] - (4 - 0.3j)) + abs(same[1] - (1.4 - 0.2j)), 1e-9)
                only = mix(rule, fractions=(1.0, 0.0))
                self.assertLess(abs(only[0] - EPS[0]) + abs(only[1] - MU[0]), 1e-9)

    def test_a_material_without_a_share_does_not_matter(self):
        """-2 is the sphere resonance in a host of 1, and logarithms refuse negative values."""
        for rule in MIX_RULES:
            for absent in (-2, -3 - 0.1j, 1e-9):
                with self.subTest(rule=rule, absent=absent):
                    eps, mu = mix(rule, eps=(1, absent, 4 - 1j), mu=(1, absent, 2 - 1j), fractions=(0.8, 0.0, 0.2))
                    self.assertEqual((eps, mu), mix(rule, eps=(1, 4 - 1j), mu=(1, 2 - 1j), fractions=(0.8, 0.2)))

    def test_every_rule_gives_each_material_its_own_share(self):
        """Against the closed formulas, so that swapped shares or materials show."""
        def bruggeman(p, q, a, b):  # passive root of 2x^2 - cx - ab = 0
            c = (3*p - 1)*a + (3*q - 1)*b
            return max(((c + sign*np.sqrt(c*c + 8*a*b))/4 for sign in (1, -1)), key=lambda x: x.real)

        def maxwell_garnett(p, q, host, b):
            s = q*(b - host)/(b + 2*host)
            return host*(1 + 2*s)/(1 - s)

        formulas = {
            'linear': lambda p, q, a, b: p*a + q*b,
            'harmonic': lambda p, q, a, b: a*b/(p*b + q*a),
            'log': lambda p, q, a, b: a**p*b**q,
            'looyenga': lambda p, q, a, b: (p*a**(1/3) + q*b**(1/3))**3,
            'maxwell-garnett': maxwell_garnett,
            'bruggeman': bruggeman,
        }
        self.assertEqual(set(formulas), set(MIX_RULES))
        for rule, formula in formulas.items():
            for shares in (FRACTIONS, (0.8, 0.2)):
                with self.subTest(rule=rule, shares=shares):
                    eps, mu = mix(rule, fractions=shares)
                    self.assertAlmostEqual(eps, formula(*shares, *EPS), places=9)
                    # Laminae in series: E crosses them, H runs along them.
                    along = formulas['linear'] if rule == 'harmonic' else formula
                    self.assertAlmostEqual(mu, along(*shares, *MU), places=9)

    def test_bruggeman_solves_its_equation_on_the_passive_branch(self):
        for eps in (EPS, (2.2 - 0.01j, 1 - 5e4j), (3 - 0.1j, -6 - 0.8j)):
            for fraction in (0.1, 0.3, 0.6, 0.9):
                effective, _ = mix('bruggeman', eps=eps, fractions=(1 - fraction, fraction))
                residual = sum(w*(e - effective)/(e + 2*effective)
                               for w, e in zip((1 - fraction, fraction), eps))
                self.assertLess(abs(residual), 1e-8)
                self.assertLessEqual(effective.imag, 0)


if __name__ == '__main__':
    unittest.main()
