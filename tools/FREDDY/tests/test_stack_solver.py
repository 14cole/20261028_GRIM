"""Planar solver against an independent global field-matching solution."""
import cmath
import math
import random
import unittest

import numpy as np

from ibc.compute import (
    C0, EPS0, ETA0, INCH_TO_M, MU0, ConstantMaterial, LoadedLayer, MaterialTable, _db_from_power_many,
    compute_angle_metrics, compute_angle_metrics_many,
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
                _db_from_power_many(np.array([0.5, value]))


class HardLimits(unittest.TestCase):
    def test_air_reflects_nothing_near_grazing(self):
        for theta in (45.0, 80.0, 89.9999, 89.999999):
            for pol in ('te', 'tm'):
                result = compute_angle_metrics_many([1.0, 100.0], theta, [slab(1, 1, 1.0)], pol)
                self.assertLess(max(result['air_loss_db']), -260)

    def test_near_grazing_matches_the_closed_form(self):
        """A half-space reflects by Fresnel's formula; heavy loss hides the back of the slab."""
        eps, theta = 1.0002 - 0.0001j, 89.999
        cosine, root = math.cos(math.radians(theta)), np.sqrt(eps - 1 + math.cos(math.radians(theta))**2)
        for pol, ratio in (('te', cosine/root), ('tm', root/(eps*cosine))):
            result = compute_angle_metrics(10.0, theta, [slab(eps, 1, 40.0)], pol)
            actual = 10**(result['air_loss_db']/20)*np.exp(1j*np.radians(result['air_phase_deg']))
            self.assertLess(abs(actual - (ratio - 1)/(ratio + 1)), 1e-9)

    def test_transmission_has_no_floor(self):
        """A layer with eps = mu reflects nothing and only attenuates."""
        for thickness in (0.05, 0.25, 0.5):
            loss = -20*math.log10(math.e)*2*math.pi*1e10/C0*thickness
            for value in (compute_angle_metrics(10.0, 0.0, [slab(1 - 1j, 1 - 1j, thickness)], 'te'),
                          compute_angle_metrics(10.0, 0.0, [slab(1 - 1j, 1 - 1j, thickness/9)]*9, 'tm')):
                self.assertAlmostEqual(value['insertion_loss_db'], loss, delta=1e-9*abs(loss))


class CancelledDecay(unittest.TestCase):
    """Lossless layers of negative epsilon and negative mu that undo each other pass everything."""

    @staticmethod
    def pair(thickness, loss=0.0):
        return [slab(-1 - 1j*loss, 1, thickness), slab(1, -1 - 1j*loss, thickness)]

    def test_thin_pairs_pass_everything(self):
        result = compute_angle_metrics_many([10.0], 0.0, self.pair(0.01), 'te')
        self.assertAlmostEqual(result['insertion_loss_db'][0], 0, delta=1e-9)
        self.assertLess(result['air_absorption_db'][0], -90)

    def test_rounding_is_never_shown_as_a_result(self):
        f = [9.0, 10.0]
        for thickness in (0.05, 0.07, 0.1, 0.3):
            pair = self.pair(thickness)
            for call in (lambda: compute_angle_metrics_many(f, 0.0, pair, 'te'),
                         lambda: compute_angle_metrics(10.0, 0.0, pair, 'te'),
                         lambda: compute_metal_loss_db_many(f, 0.0, pair, 'tm'),
                         lambda: compute_stack_impedance_many(f, pair, 'pec')):
                with self.assertRaisesRegex(ValueError, "cancel each other's decay"):
                    call()

    def test_loss_and_thick_layers_are_no_reason_to_refuse(self):
        f = np.linspace(2, 40, 30).tolist()
        for layers in (self.pair(0.1, 0.01), [slab(-5, 1, 0.1)], [slab(-5, 1, 0.1), sheet(377), slab(-2, 1, 0.1)],
                       [slab(20 - 10j, 2 - 2j, 0.1)]*3):
            for pol, theta in (('te', 0.0), ('te', 70.0), ('tm', 70.0)):
                result = compute_angle_metrics_many(f, theta, layers, pol)
                self.assertTrue(np.all(np.isfinite(result['insertion_loss_db'])))
                compute_stack_impedance_many(f, layers, 'pec')


class AbsoluteUnits(unittest.TestCase):
    """The other references here use the solver's own constants."""

    def test_a_coating_in_inches_and_ohms(self):
        eps, mu, thickness = 4 - 0.4j, 1.5 - 0.3j, 2.54e-3  # 0.1 in
        for f, z in zip((2.0, 9.0), compute_stack_impedance_many([2.0, 9.0], [slab(eps, mu, 0.1*INCH_TO_M)], 'pec')):
            phase = 2*cmath.pi*f*1e9/299792458*cmath.sqrt(eps*mu)*thickness
            self.assertAlmostEqual(z/(1j*376.730313*cmath.sqrt(mu/eps)*cmath.tan(phase)), 1, places=7)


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

    def test_the_limit_of_nonmagnetic_data(self):
        for mu in (1.019, 0.981, 1 - 0.019j):
            compute_angle_metrics_many([5.0], 30.0, [directional(4 - 0.1j, mu, 3 - 0.1j, 1)], 'te')
        for mu in (1.021, 0.979, 1 - 0.021j):
            self.assert_oblique_te_refused(directional(4 - 0.1j, mu, 3 - 0.1j, 1))

    def test_supported_directional_cases_still_run(self):
        magnetic = directional(4 - 0.1j, 1.5 - 0.3j, 3 - 0.1j, 1.2 - 0.1j)
        for pol in ('te', 'tm'):
            compute_angle_metrics_many([5.0, 10.0], 0.0, [magnetic], pol)
        measured = directional(4 - 0.1j, 1.01 - 0.005j, 3 - 0.1j, 0.99)
        equivalent = slab(4 - 0.1j, 1.01 - 0.005j, 0.003)
        self.assertEqual(compute_angle_metrics_many([5.0, 10.0], 60.0, [measured], 'te'),
                         compute_angle_metrics_many([5.0, 10.0], 60.0, [equivalent], 'te'))
        compute_angle_metrics_many([5.0, 10.0], 60.0, [slab(4, 2 - 1j, 0.003)], 'te')

    def test_a_tolerance_on_mu_scales_every_direction(self):
        """Nonmagnetic data have mu_z = 1, so mu_z is known under the scale too."""
        layer, scaled = directional(4 - 0.1j, 1, 3 - 0.1j, 1), slab(4 - 0.1j, 1.05, 0.003)
        for actual, expected in ((compute_angle_metrics(5.0, 60.0, [layer], 'te', mu_scale=1.05),
                                  compute_angle_metrics(5.0, 60.0, [scaled], 'te')),):
            for name in actual:
                self.assertAlmostEqual(actual[name], expected[name], places=9)

    def test_only_requested_frequencies_are_checked(self):
        table = MaterialTable([1.0, 10.0, 11.0, 20.0], [4 + 0j]*4, [1 + 0j, 1 + 0j, 3 - 1j, 3 - 1j])
        layer = LoadedLayer(0.003, True, 0.0, table, table)
        compute_angle_metrics_many([2.0, 9.0], 30.0, [layer], 'te')
        self.assert_oblique_te_refused(LoadedLayer(0.003, True, 0.0, table, MaterialTable(
            [1.0, 20.0], [4 + 0j]*2, [3 - 1j]*2)))


if __name__ == '__main__':
    unittest.main()
