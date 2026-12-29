"""Flakes and fibers in the mixing rules against exact limits and defining equations."""
import math
import unittest

import numpy as np

from ibc.compute import (MIX_RULES, MaterialTable, MixComponent, UncertaintyConfig, combine_mix,
                         mix_material_tables, mix_model_advisories)
from ibc.design_search import MixSearchRequest, build_mix_display, run_mix_search
from ibc.particle_shape import (FIBER, FLAKE, IN_PLANE, RANDOM, SPHERES, ParticleShape, bruggeman,
                                component_shape, depolarization_factor, maxwell_garnett, shape_fields)

RNG = np.random.default_rng(4)


def values(count, low=1.0, high=20.0, loss=8.0):
    return low + (high - low)*RNG.random(count) - 1j*loss*RNG.random(count)


def one(rule, columns, fractions, shapes):
    return rule([np.array([complex(z)]) for z in columns], fractions, shapes)[0]


def integral(ratio):
    """Defining integral of the depolarization factor, with s = x/(1 - x)."""
    nodes, weights = np.polynomial.legendre.leggauss(400)
    t = (nodes + 1)/2
    x = t*t*(3 - 2*t)  # cluster nodes at both ends
    s, ds = x/(1 - x), 6*t*(1 - t)/(1 - x)**2
    return float(np.sum(weights/2*ds*ratio/2/((s + ratio**2)**1.5*(s + 1))))


class DepolarizationFactor(unittest.TestCase):
    def test_matches_the_defining_integral(self):
        for ratio in (0.05, 0.3, 0.985, 0.995, 1.0, 1.004, 1.02, 1.8, 6.0):
            self.assertAlmostEqual(depolarization_factor(ratio), integral(ratio), places=8, msg=ratio)

    def test_limits(self):
        self.assertAlmostEqual(depolarization_factor(1.0), 1/3, places=15)
        self.assertGreater(depolarization_factor(1e-4), 0.9998)
        self.assertLess(depolarization_factor(1e4), 1e-6)

    def test_weights_and_factors_are_complete(self):
        for kind in (FLAKE, FIBER):
            terms = ParticleShape(kind, 20).factors()
            self.assertAlmostEqual(sum(w for w, _ in terms), 1.0)
            self.assertAlmostEqual(3*sum(w*n for w, n in terms), 1.0)


class MaxwellGarnett(unittest.TestCase):
    def test_spheres_match_the_classical_rule(self):
        columns = [values(30), values(30), values(30)]
        got = maxwell_garnett(columns, [0.6, 0.3, 0.1], [SPHERES]*3)
        table = combine_mix(list(range(1, 31)), columns, columns, [0.6, 0.3, 0.1], 'maxwell-garnett')
        np.testing.assert_allclose(got, table.eps_r, rtol=1e-13)

    def test_wide_flakes_in_the_plane_reach_the_parallel_laminate(self):
        host, filler = 3 - 0.02j, 40 - 25j
        flat = one(maxwell_garnett, (host, filler), [0.7, 0.3], [SPHERES, ParticleShape(FLAKE, 1e4, IN_PLANE)])
        self.assertLess(abs(flat - (0.7*host + 0.3*filler))/abs(flat), 2e-3)

    def test_long_flat_fibers_average_the_two_exact_directions(self):
        """Dilute fibers: arithmetic mean along them, 2-D dipoles across them."""
        host, filler, f = 2.5, 9 - 4j, 1e-4
        flat = one(maxwell_garnett, (host, filler), [1 - f, f], [SPHERES, ParticleShape(FIBER, 1e4, IN_PLANE)])
        slope = ((filler - host) + 2*host*(filler - host)/(filler + host))/2
        self.assertLess(abs((flat - host)/f - slope)/abs(slope), 1e-3)

    def test_host_shape_is_unused(self):
        shape = ParticleShape(FLAKE, 30)
        a = one(maxwell_garnett, (3, 9 - 1j), [0.7, 0.3], [SPHERES, shape])
        self.assertEqual(a, one(maxwell_garnett, (3, 9 - 1j), [0.7, 0.3], [shape, shape]))


class Bruggeman(unittest.TestCase):
    def test_two_kinds_of_spheres_match_the_closed_form(self):
        a, b = values(30), values(30)
        for f in (0.05, 0.3, 0.6, 0.95):
            linear = (3*(1 - f) - 1)*a + (3*f - 1)*b
            root = np.sqrt(linear**2 + 8*a*b)
            both = np.stack([linear + root, linear - root])/4
            expected = np.take_along_axis(both, both.imag.argmin(axis=0)[None], axis=0)[0]
            np.testing.assert_allclose(bruggeman([a, b], [1 - f, f], [SPHERES]*2), expected, rtol=1e-10)

    def test_lossless_negative_constituents_follow_the_only_lossy_root(self):
        """Trace the root from strong loss, where one is passive, down to none."""
        rng = np.random.default_rng(5)
        for _ in range(12):
            z = np.array([-10**rng.uniform(0, 1.5), rng.uniform(1, 12), -10**rng.uniform(0, 1.5)])
            f = rng.dirichlet(np.ones(3))
            traced = None
            for loss in np.r_[np.linspace(1, 0.01, 300), np.geomspace(0.01, 1e-9, 300)]:
                turned = np.abs(z)*np.exp(-1j*np.pi*(np.where(z > 0, 0, 1)*(1 - loss) + loss/2))
                poly = np.zeros(1, complex)
                for i in range(3):
                    product = f[i]*np.array([-1, turned[i]])
                    for j in range(3):
                        if j != i:
                            product = np.polymul(product, [2, turned[j]])
                    poly = np.polyadd(poly, product)
                roots = np.roots(poly)
                traced = roots[roots.imag.argmin() if traced is None else np.abs(roots - traced).argmin()]
            table = combine_mix([1.0], [[complex(v)] for v in z], [[1 + 0j]]*3, list(f), 'bruggeman')
            self.assertLess(abs(table.eps_r[0] - traced), 1e-3*abs(traced))
            self.assertEqual(table.mu_r[0], 1)

    def test_root_is_the_only_one_between_the_constituents(self):
        """Compare with every root of the equivalent polynomial."""
        shapes = [SPHERES, ParticleShape(FLAKE, 25)]
        for filler in (30 - 10j, 1 - 2e5j, 400, -12 - 0.4j):
            for f in (0.02, 0.1, 0.4, 0.8):
                host = 2.8 - 0.01j
                terms = [(share*w, n, z) for z, share, shape in zip((host, filler), (1 - f, f), shapes)
                         for w, n in shape.factors()]
                poly = np.zeros(1, complex)
                for i, (share, _n, z) in enumerate(terms):
                    product = share*np.array([-1, z])
                    for j, (_s, n, other) in enumerate(terms):
                        if j != i:
                            product = np.polymul(product, [1 - n, n*other])
                    poly = np.polyadd(poly, product)
                roots = np.roots(poly)
                low, high = sorted((np.angle(host), -np.pi + abs(np.pi - abs(np.angle(filler)))
                                    if np.imag(filler) < 0 else 0.0))
                inside = roots[(np.angle(roots) >= low - 1e-6) & (np.angle(roots) <= high + 1e-6)]
                self.assertEqual(len(inside), 1)
                got = one(bruggeman, (host, filler), [1 - f, f], shapes)
                self.assertLess(abs(got - inside[0]), 1e-7*abs(got))

    def test_lossless_metal_like_filler_is_the_limit_of_small_loss(self):
        """Real roots then sit exactly on the edge of the allowed half-plane."""
        self.assertLess(abs(one(bruggeman, (2.436, -39.29), [0.847, 0.153], [SPHERES, ParticleShape(FLAKE, 77.7)])
                            - (-0.204814 - 2.152691j)), 2e-3)
        rng, worst = np.random.default_rng(1), 0.0
        for _ in range(300):
            host, filler, f = rng.uniform(1, 10), -10**rng.uniform(0, 2), rng.uniform(0.02, 0.98)
            shape = ParticleShape(FLAKE if rng.random() < 0.5 else FIBER, 10**rng.uniform(0.3, 3))
            terms = [(share*w, n, z) for z, share, s in ((host, 1 - f, SPHERES), (filler - 1e-9j*abs(filler), f, shape))
                     for w, n in s.factors()]
            poly = np.zeros(1, complex)
            for i, (share, _n, z) in enumerate(terms):
                product = share*np.array([-1, z])
                for j, (_s, n, other) in enumerate(terms):
                    if j != i:
                        product = np.polymul(product, [1 - n, n*other])
                poly = np.polyadd(poly, product)
            roots = np.roots(poly)
            inside = roots[roots.imag < 0]
            if len(inside) == 1:
                got = one(bruggeman, (host, filler), [1 - f, f], [SPHERES, shape])
                worst = max(worst, abs(got - inside[0])/abs(inside[0]))
        self.assertLess(worst, 1e-3)

    def test_two_lossless_roots_that_meet(self):
        """Spheres of -8 in 1: both roots of e^2 - 4e + 4 at 2/27, two conjugate ones just above."""
        def closed(a, b, f):
            linear = (2 - 3*f)*a + (3*f - 1)*b
            return (linear + np.sqrt(complex(linear**2 + 8*a*b)).conjugate())/4
        got = one(bruggeman, (1, -8), [25/27, 2/27], [SPHERES]*2)
        self.assertLess(abs(got - 2), 1e-7)
        self.assertLessEqual(got.imag, 0)
        for a, b, f in ((1, -8, 2/27 + 1e-7), (9.781889399429945, -1.9080446447920358, 0.263828286113737),
                        (6.98200109553507, -0.8337188891777817, 0.34006818120791676)):
            expected = closed(a, b, f)
            self.assertLess(expected.imag, 0)
            self.assertLess(abs(one(bruggeman, (a, b), [1 - f, f], [SPHERES]*2) - expected), 1e-7*abs(expected))

    def test_conducting_flakes_connect_at_the_analytic_threshold(self):
        flakes = ParticleShape(FLAKE, 50)
        mean = sum(w/n for w, n in flakes.factors())
        threshold = 1.5/(1.5 + mean)
        self.assertLess(threshold, 0.04)  # spheres need 1/3
        below, above = (one(bruggeman, (3, 1 - 1e9j), [1 - f, f], [SPHERES, flakes])
                        for f in (0.8*threshold, 1.2*threshold))
        self.assertLess(abs(below), 1e3)
        self.assertGreater(abs(above), 1e6)

    def test_aligned_particles_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'Maxwell-Garnett or random'):
            one(bruggeman, (3, 9), [0.7, 0.3], [SPHERES, ParticleShape(FLAKE, 5, IN_PLANE)])


class Bounds(unittest.TestCase):
    def test_random_mixtures_obey_the_hashin_shtrikman_bounds(self):
        host, filler = 2.0, 60.0
        for rule in (maxwell_garnett, bruggeman):
            for kind in (FLAKE, FIBER):
                for aspect in (1, 3, 30, 3000):
                    for f in (0.05, 0.3, 0.6, 0.95):
                        got = one(rule, (host, filler), [1 - f, f], [SPHERES, ParticleShape(kind, aspect)])
                        low = host + f/(1/(filler - host) + (1 - f)/(3*host))
                        high = filler + (1 - f)/(1/(host - filler) + f/(3*filler))
                        self.assertTrue(low*(1 - 1e-9) <= got.real <= high*(1 + 1e-9), (rule, kind, aspect, f))
                        self.assertLess(abs(got.imag), 1e-9)


def table(eps, mu=1):
    return MaterialTable([2.0, 10.0, 18.0], [complex(eps)]*3, [complex(mu)]*3)


class Recipes(unittest.TestCase):
    def components(self, shape, loading=20.0):
        return [MixComponent(table(3 - 0.05j), 100 - loading), MixComponent(table(12 - 2j, 8 - 5j), loading, shape)]

    def test_shape_changes_only_the_particle_rules(self):
        flakes = ParticleShape(FLAKE, 40)
        for rule in MIX_RULES:
            plain = mix_material_tables(self.components(SPHERES), rule, [10.0]).mu_r[0]
            shaped = mix_material_tables(self.components(flakes), rule, [10.0]).mu_r[0]
            if rule in ('bruggeman', 'maxwell-garnett'):
                self.assertGreater(shaped.real, plain.real + 0.1)
                self.assertLess(shaped.imag, plain.imag - 0.1)
            else:
                self.assertEqual(shaped, plain)

    def test_advisories(self):
        flakes = ParticleShape(FLAKE, 40)
        text = ' '.join(mix_model_advisories('bruggeman', [80, 20], [SPHERES, flakes]))
        self.assertIn('overlap above about 3.75 vol%', text)
        self.assertIn('ignores the particle shapes',
                      ' '.join(mix_model_advisories('looyenga', [80, 20], [SPHERES, flakes])))
        self.assertEqual(mix_model_advisories('bruggeman', [80, 20]),
                         mix_model_advisories('bruggeman', [80, 20], [SPHERES, SPHERES]))

    def test_aligned_particles_need_broadside_performance(self):
        flat = self.components(ParticleShape(FLAKE, 40, IN_PLANE))
        performance = dict(angles=[0.0, 30.0], wave_pol='te')
        with self.assertRaisesRegex(ValueError, '0 degrees'):
            build_mix_display(flat, 'maxwell-garnett', 0.05, [2.0, 10.0, 18.0], performance=performance)
        display = build_mix_display(flat, 'maxwell-garnett', 0.05, [2.0, 10.0, 18.0])
        self.assertEqual(display['shapes'], ['Material 2: flakes 40:1, in the layer plane'])
        self.assertTrue(display['normal_incidence_only'])
        random = build_mix_display(self.components(ParticleShape(FLAKE, 40)), 'bruggeman', 0.05, [2.0, 10.0])
        self.assertFalse(random['normal_incidence_only'])

    def test_search_names_the_reason_when_no_recipe_can_work(self):
        def component(name, **shape):
            return dict(file=name, parts=50.0, min=0.0, max=100.0, density=0.0, units='volume_percent', **shape)
        request = MixSearchRequest(
            uncertainty_cfg=UncertaintyConfig(False, 0, 0, 0),
            comp_snapshot=[component('a'), component('b', shape=FLAKE, aspect=40.0, orientation=IN_PLANE)],
            target_freqs=[2.0, 10.0], rule_norm='bruggeman', property_mode=True, performance_mode=False,
            target=dict(freqs=[2.0, 10.0], eps=[5 + 0j]*2, mu=[2 + 0j]*2, w_eps=1.0, w_mu=1.0), thickness_in=0.05,
            performance_config=None, score_mode='worst', search_seed=1, lower=[0.0, 0.0], upper=[1.0, 1.0],
            max_evals=20, top_n=3, refine=False)
        scored = []
        with self.assertRaisesRegex(ValueError, 'Maxwell-Garnett or random'):
            run_mix_search(request, read_table=lambda path: table(3), progress=lambda *args: scored.append(args))
        self.assertEqual(scored, [])

    def test_recipe_fields_round_trip(self):
        self.assertEqual(component_shape({}), SPHERES)
        self.assertEqual(shape_fields(SPHERES), {})
        for shape in (ParticleShape(FLAKE, 12.5), ParticleShape(FIBER, 200, IN_PLANE)):
            self.assertEqual(component_shape(shape_fields(shape)), shape)
        earlier = dict(shape='fibre', aspect=200, orientation=IN_PLANE)
        self.assertEqual(shape_fields(component_shape(earlier)), {**earlier, 'shape': 'fiber'})
        for bad in (dict(shape='cube'), dict(shape=FLAKE, aspect=0.5), dict(shape=FLAKE, aspect=math.nan),
                    dict(shape=FIBER, aspect=5, orientation='up')):
            with self.assertRaises(ValueError):
                component_shape(bad)


if __name__ == '__main__':
    unittest.main()
