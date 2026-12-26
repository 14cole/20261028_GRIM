"""Planar solver against an independent global field-matching solution."""
import math
import random
import unittest

import numpy as np

from ibc.compute import (
    C0, EPS0, ETA0, MU0, ConstantMaterial, LoadedLayer, MaterialTable, _db_from_power,
    _db_from_power_many, compute_angle_metrics, compute_angle_metrics_many,
    compute_metal_loss_db_many, compute_stack_impedance_many, prepare_layer_wave_terms_many,
)


def slab(eps, mu, thickness):
    return LoadedLayer(thickness, False, 0.0, ConstantMaterial(complex(eps), complex(mu)), None)


def sheet(resistance):
    return LoadedLayer(0.0, False, 0.0, None, None, True, resistance)


def directional(eps_0, mu_0, eps_90, mu_90, thickness=0.003):
    tables = [MaterialTable([1.0, 20.0], [complex(eps)]*2, [complex(mu)]*2)
              for eps, mu in ((eps_0, mu_0), (eps_90, mu_90))]
    return LoadedLayer(thickness, True, 0.0, *tables)


def matched_fields(f_ghz, theta_deg, layers, pol, backing):
    """Solve all interface field conditions at once: no impedances are cascaded.

    Each region has a forward wave referenced to its top and a backward wave
    referenced to its bottom, so neither grows. Unknowns are the reflected
    wave, both waves in every slab, and the transmitted wave for air backing.
    """
    omega = 2*math.pi*f_ghz*1e9
    k0 = omega/C0
    kx = k0*math.sin(math.radians(theta_deg))

    def region(eps, mu, thickness):
        kz = np.sqrt(complex(k0*k0*eps*mu - kx*kx))
        if kz.imag > 0:
            kz = -kz
        z = omega*MU0*mu/kz if pol == 'te' else kz/(omega*EPS0*eps)
        return z, np.exp(-1j*kz*thickness)

    slabs, shunts = [], [0.0]
    for layer in layers:
        if layer.is_sheet:
            shunts[-1] += 1/layer.sheet_resistance
        else:
            slabs.append(region(layer.table_0deg.eps_r, layer.table_0deg.mu_r, layer.thickness_m))
            shunts.append(0.0)
    z0, _phase = region(1.0, 1.0, 0.0)
    size = 1 + 2*len(slabs) + (backing == 'air')
    matrix, rhs = np.zeros((size, size), complex), np.zeros(size, complex)
    row = 0
    for boundary, shunt in enumerate(shunts):
        last = boundary == len(slabs)
        # Tangential E and H*eta0 above: known part, then unknown coefficients.
        above_e, above_h = np.zeros(size, complex), np.zeros(size, complex)
        if boundary:
            z, phase = slabs[boundary - 1]
            above_e[2*boundary-1:2*boundary+1] = phase, 1
            above_h[2*boundary-1:2*boundary+1] = phase*ETA0/z, -ETA0/z
        else:
            above_e[0], above_h[0] = 1, -ETA0/z0
        if last and backing == 'pec':
            matrix[row] = above_e
            rhs[row] = 0 if boundary else -1
            row += 1
            continue
        below_e, below_h = np.zeros(size, complex), np.zeros(size, complex)
        if last:
            below_e[-1], below_h[-1] = 1, ETA0/z0
        else:
            z, phase = slabs[boundary]
            below_e[2*boundary+1:2*boundary+3] = 1, phase
            below_h[2*boundary+1:2*boundary+3] = ETA0/z, -phase*ETA0/z
        matrix[row], matrix[row+1] = above_e - below_e, above_h - below_h - shunt*ETA0*below_e
        if not boundary:
            rhs[row], rhs[row+1] = -1, -ETA0/z0
        row += 2
    solution = np.linalg.solve(matrix, rhs)
    return solution[0], solution[-1]


def random_stack(rng):
    layers = []
    for _ in range(rng.randint(1, 6)):
        kind = rng.random()
        if kind < 0.2:
            layers.append(sheet(rng.uniform(50, 2000)))
            continue
        loss = rng.choice((0.0, 10**rng.uniform(-3, 0.7)))
        eps, mu = rng.uniform(1.1, 12) - 1j*loss, 1.0
        if kind > 0.8:
            eps = -rng.uniform(0.2, 8) - 1j*loss  # Plasma below its plasma frequency.
        elif kind > 0.6:
            mu = rng.uniform(0.5, 4) - 1j*rng.uniform(0, 2)
        layers.append(slab(eps, mu, 10**rng.uniform(-4, -2)))
    return layers


class Solver(unittest.TestCase):
    def test_random_stacks_match_field_matching(self):
        rng = random.Random(20261)
        for case in range(150):
            layers, theta = random_stack(rng), rng.choice((0.0, 20.0, 45.0, 70.0, 85.0))
            pol, frequencies = rng.choice(('te', 'tm')), sorted(rng.uniform(1, 30) for _ in range(3))
            with self.subTest(case=case, theta=theta, pol=pol):
                vector = compute_angle_metrics_many(frequencies, theta, layers, pol)
                for i, f in enumerate(frequencies):
                    metal, _ = matched_fields(f, theta, layers, pol, 'pec')
                    air, through = matched_fields(f, theta, layers, pol, 'air')
                    for result in ({k: v[i] for k, v in vector.items()},
                                   compute_angle_metrics(f, theta, layers, pol)):
                        for name, expected in (('metal', metal), ('air', air), ('insertion', through)):
                            actual = 10**(result[f'{name}_loss_db']/20)*np.exp(
                                1j*np.radians(result[f'{name}_phase_deg']))
                            self.assertLess(abs(actual - expected), 1e-9, name)
                        absorbed = 1 - abs(air)**2 - abs(through)**2
                        self.assertAlmostEqual(10**(result['air_absorption_db']/10), absorbed, delta=1e-9)

    def test_impedance_matches_field_matching(self):
        layers = [sheet(300), slab(4 - 0.5j, 1, 0.003), slab(-3 - 0.2j, 1.5 - 0.4j, 0.002)]
        frequencies = [2.0, 9.0, 17.0]
        for backing in ('pec', 'air'):
            for f, z in zip(frequencies, compute_stack_impedance_many(frequencies, layers, backing)):
                expected, _ = matched_fields(f, 0.0, layers, 'te', backing)
                self.assertLess(abs((z - ETA0)/(z + ETA0) - expected), 1e-11)

    def test_reflection_only_kernel_is_identical(self):
        layers, frequencies = [slab(3 - 0.1j, 1, 0.004), sheet(377), slab(5, 2 - 1j, 0.002)], [3.0, 8.0, 15.0]
        for pol in ('te', 'tm'):
            full = compute_angle_metrics_many(frequencies, 40.0, layers, pol)['metal_loss_db']
            self.assertEqual(compute_metal_loss_db_many(frequencies, 40.0, layers, pol).tolist(), full)


class PowerBalance(unittest.TestCase):
    def test_lossless_near_grazing_stacks_are_accepted(self):
        rng = random.Random(11)
        frequencies = np.linspace(1, 40, 200).tolist()
        for _ in range(150):
            layers = [slab(rng.uniform(1, 30), rng.choice((1, rng.uniform(1, 5))), 10**rng.uniform(-4, -1))
                      for _ in range(rng.randint(1, 16))]
            result = compute_angle_metrics_many(frequencies, rng.choice((89.9, 89.99)), layers,
                                                rng.choice(('te', 'tm')))
            self.assertLess(max(result['air_absorption_db']), -90)

    def test_real_power_imbalance_is_still_refused(self):
        for value in (-1e-6, 1 + 1e-6, math.nan):
            with self.assertRaises(ValueError):
                _db_from_power(value)
            with self.assertRaises(ValueError):
                _db_from_power_many(np.array([0.5, value]))


class DirectionalLayers(unittest.TestCase):
    def assert_oblique_te_refused(self, layer):
        for call in (compute_angle_metrics_many, compute_metal_loss_db_many, prepare_layer_wave_terms_many):
            with self.assertRaisesRegex(ValueError, 'out-of-plane permeability'):
                call([5.0, 10.0], 30.0, [layer], 'te')
        with self.assertRaisesRegex(ValueError, 'out-of-plane permeability'):
            compute_angle_metrics(5.0, 30.0, [layer], 'te')

    def test_oblique_te_needs_nonmagnetic_axes(self):
        self.assert_oblique_te_refused(directional(4 - 0.1j, 1.5 - 0.3j, 3 - 0.1j, 1.2 - 0.1j))
        self.assert_oblique_te_refused(directional(4 - 0.1j, 1, 3 - 0.1j, 1.2 - 0.1j))

    def test_supported_directional_cases_still_run(self):
        magnetic = directional(4 - 0.1j, 1.5 - 0.3j, 3 - 0.1j, 1.2 - 0.1j)
        for pol in ('te', 'tm'):
            compute_angle_metrics_many([5.0, 10.0], 0.0, [magnetic], pol)
        measured = directional(4 - 0.1j, 1.01 - 0.005j, 3 - 0.1j, 0.99)
        equivalent = slab(4 - 0.1j, 1.01 - 0.005j, 0.003)
        self.assertEqual(compute_angle_metrics_many([5.0, 10.0], 60.0, [measured], 'te'),
                         compute_angle_metrics_many([5.0, 10.0], 60.0, [equivalent], 'te'))
        compute_angle_metrics_many([5.0, 10.0], 60.0, [slab(4, 2 - 1j, 0.003)], 'te')

    def test_only_requested_frequencies_are_checked(self):
        table = MaterialTable([1.0, 10.0, 11.0, 20.0], [4 + 0j]*4, [1 + 0j, 1 + 0j, 3 - 1j, 3 - 1j])
        layer = LoadedLayer(0.003, True, 0.0, table, table)
        compute_angle_metrics_many([2.0, 9.0], 30.0, [layer], 'te')
        self.assert_oblique_te_refused(LoadedLayer(0.003, True, 0.0, table, MaterialTable(
            [1.0, 20.0], [4 + 0j]*2, [3 - 1j]*2)))


if __name__ == '__main__':
    unittest.main()
