"""Dielectric round bodies with tips and sharp edges: a body of (almost) air scatters (almost) nothing.

    python -m unittest tests.test_bor_tips_and_edges      # from the GHOST folder
"""
import unittest

import numpy as np

from ghost_backend.bor.dispatch import (_chains_from_snapshot, _mesh_generatrix, _prepare_bor_groups, _run_element_count,
                                        solve_monostatic_rcs_bor, solve_monostatic_rcs_bor_certified)
from ghost_backend.bor.solver import BorPecSolver
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry

BICONE = [(0., .065), (.042, 0.), (0., -.065)]
CYLINDER = [(0., .065), (.042, .065), (.042, -.065), (0., -.065)]
CONE = [(0., .12), (.06, -.12), (0., -.12)]
_Z = np.linspace(.065, -.065, 13)
SPINDLE = [(max(0., .042 * (1 - (z / .065) ** 2)), z) for z in _Z]


def solve(points, eps, density=0, aspects=(30., 60., 90.), solver=solve_monostatic_rcs_bor, frequency=1.):
    lines = "\n".join("%.17g %.17g %.17g %.17g" % (*a, *b) for a, b in zip(points, points[1:]))
    text = (f"Title: tips\nSegment: body 3\nproperties: 3 {density} 0 1 0\n{lines}\n"
            f"IBCS_Resistances:\nDielectrics:\n1 {eps} 0 1 0\n")
    result = solver(build_geometry_snapshot(*parse_geometry(text)), [frequency], list(aspects), geometry_units="meters")
    return np.array([[complex(row["rcs_amp_real"], row["rcs_amp_imag"]) for row in result["co_solved_samples"][pol]]
                     for pol in ("VV", "HH")])


def first_order(points, eps, aspects, frequency=1.):
    """k^2 (eps - 1) / (4 pi) times the Fourier transform of the volume, exact as eps goes to 1."""
    from scipy.special import j1
    k, (x, w), out = 2 * np.pi * frequency * 1e9 / 299792458., np.polynomial.legendre.leggauss(24), []
    for angle in np.radians(aspects):
        total = 0.
        for (r0, z0), (r1, z1) in zip(points, points[1:]):
            z, r = (z0 + z1) / 2 + (z1 - z0) / 2 * x, (r0 + r1) / 2 + (r1 - r0) / 2 * x
            q = 2 * k * np.sin(angle)
            total += abs(z1 - z0) / 2 * np.sum(w * 2 * np.pi * r * j1(q * r) / q * np.exp(2j * k * np.cos(angle) * z))
        out.append(k * k * (eps - 1) / (4 * np.pi) * total)
    return np.array(out)


class TipsAndEdges(unittest.TestCase):
    def test_a_body_of_air_scatters_nothing(self):
        for name, points, density in (("bicone", BICONE, -40), ("cylinder", CYLINDER, 0), ("cone", CONE, 0)):
            with self.subTest(name):
                self.assertLess(abs(solve(points, 1.0000001, density)).max(), 3e-6)     # meters; of metal: 5e-2

    def test_weak_contrast_against_the_first_order_volume_integral(self):
        for name, points, eps, limit in (("spindle", SPINDLE, 1.001, .02), ("spindle", SPINDLE, 1.01, .01),
                                         ("cylinder", CYLINDER, 1.01, .01), ("cone", CONE, 1.01, .01)):
            with self.subTest(name, eps=eps):
                reference = first_order(points, eps, (30., 60., 90.))
                difference = abs(abs(solve(points, eps, -40)) - abs(reference))
                self.assertLess(difference.max() / abs(reference).max(), limit)

    def test_the_certified_answer_at_one_angle(self):
        reference = abs(first_order(SPINDLE, 1.01, (60.,)))
        fields = abs(solve(SPINDLE, 1.01, 0, (60.,), solve_monostatic_rcs_bor_certified))
        self.assertLess((abs(fields - reference) / reference).max(), .01)

    def test_the_certificate_compares_the_whole_pattern_of_a_weak_body(self):
        # At 9 degrees alone the two meshes agree by chance, 10 % off before the short elements at the edges.
        with self.assertRaisesRegex(RuntimeError, "weak material, the field changes by"):
            solve(CYLINDER, 1.001, 8, (9.,), solve_monostatic_rcs_bor_certified)

    def test_the_short_elements_at_the_edges(self):
        lines = "\n".join("%g %g %g %g" % (*a, *b) for a, b in zip(CYLINDER, CYLINDER[1:]))
        text = f"Title: t\nSegment: body 3\nproperties: %s 10 0 1 0\n{lines}\nIBCS_Resistances:\nDielectrics:\n1 2 0 1 0\n"
        meshes = {}
        for kind in (3, 2):
            snapshot = build_geometry_snapshot(*parse_geometry((text % kind).replace("0 1 0\n", "0 0 0\n", 1)
                                                               if kind == 2 else text % kind))
            groups, _tol, axis = _prepare_bor_groups(_chains_from_snapshot(snapshot, 1.), "conductor" if kind == 2 else "dielectric")
            points = _mesh_generatrix(groups[0], .3, 1000, axis)[0]
            meshes[kind] = np.linalg.norm(np.diff(points, axis=0), axis=1)
            self.assertEqual(_run_element_count(groups[0], .3), len(points) - 1)
        self.assertEqual(len(meshes[3]), 34)
        np.testing.assert_allclose(np.sort(meshes[3])[:4], [.05 * .0042] * 2 + [.05 * .013] * 2)
        self.assertGreater(len(meshes[2]), 34, "conductors keep their own rule")

    def test_flat_ends_keep_their_relation_and_tips_have_a_finite_charge(self):
        flat = BorPecSolver([(0., .05), (.03, .05), (.03, -.05), (0., -.05)], 1e9)
        tip = BorPecSolver([(0., .04), (.03, 0.), (0., -.04)], 1e9)
        for m in (1, -1):
            for body, slopes in ((flat, (1., -1.)), (tip, (.6, -.6))):
                transform = body.basis_transform(m).toarray()
                for end, slope in zip((0, body.Nn - 1), slopes):
                    column = np.flatnonzero(transform[end])[0]
                    self.assertAlmostEqual(transform[body.Nn + end, column], 1j * m * slope, places=14)


if __name__ == "__main__":
    unittest.main()
