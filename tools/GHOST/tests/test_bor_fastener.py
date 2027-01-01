"""Check the response of a round fastener in a flat skin: its drawing, the plates' edges, and the file for Assembly.

    python -m unittest tests.test_bor_fastener      # from the GHOST folder
"""
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy.special import spherical_jn, spherical_yn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ghost_backend.assembly.curved_skin import ELEVATIONS
from ghost_backend.assembly.fields import point_scatterer_amplitude, prepare_point_pattern, save_fastener_grim
from ghost_backend.bor import fastener
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.bor.factor import IllConditioned
from ghost_backend.bor.kernels import C0
from ghost_backend.execution.frequency_sweep import _plan_bor, _solver_name
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.twod.preparation import prepare_geometry

WAVE = C0 / 10.0e9                                          # at 10 GHz, in meters
COAT = (4.0, -0.4, 1.2, -0.3)


def drawing(*segments, materials=(), n=0, impedances=""):
    """Segments are ``(type, first material, second material, points)``."""
    text = "Title: fastener\n"
    for index, (kind, positive, negative, points) in enumerate(segments):
        lines = "\n".join("{:.12g} {:.12g} {:.12g} {:.12g}".format(*a, *b) for a, b in zip(points, points[1:]))
        text += f"Segment: s{index} {kind}\nproperties: {kind} {n} 0 {positive} {negative}\n{lines}\n"
    text += "IBCS_Resistances:\n" + impedances + "Dielectrics:\n"
    text += "".join("{} {:g} {:g} {:g} {:g}\n".format(index, *material) for index, material in enumerate(materials, 1))
    return build_geometry_snapshot(*parse_geometry(text))


def half_sphere(radius, n=0, skin=1.3):
    turns = np.radians(np.linspace(90.0, 0.0, 9))
    points = [(radius * math.cos(turn), radius * math.sin(turn)) for turn in turns]
    points[0] = (0.0, radius)
    return drawing((2, 0, 0, points + [(skin * radius, 0.0)]), n=n)


def on_a_mirror(aspects_deg, radius, wavenumber):
    """The exact VV and HH amplitudes of a metal half sphere on an endless metal skin, exp(+jwt)."""
    x = wavenumber * radius
    orders = np.arange(1, int(x + 12))
    j, dj = spherical_jn(orders, x), spherical_jn(orders, x, True)
    h, dh = j + 1j * spherical_yn(orders, x), dj + 1j * spherical_yn(orders, x, True)
    electric, magnetic = (j + x * dj) / (h + x * dh), j / h

    def sphere(angle):
        legendre = [0.0, 1.0]
        for m in range(2, len(orders) + 1):
            legendre.append((2 * m - 1) / (m - 1) * math.cos(angle) * legendre[-1] - m / (m - 1) * legendre[-2])
        legendre = np.array(legendre)
        pi, tau = legendre[1:], orders * math.cos(angle) * legendre[1:] - (orders + 1) * legendre[:-1]
        weight = (2 * orders + 1) / (orders * (orders + 1))
        return (weight * (electric * pi + magnetic * tau)).sum(), (weight * (electric * tau + magnetic * pi)).sum()

    result = []
    for aspect in np.radians(aspects_deg):
        back, image = sphere(math.pi), sphere(2.0 * aspect)         # the sphere, and its mirrored look
        result.append(((back[1] + image[1]) * 1j, (back[0] - image[0]) * -1j))
    return np.conj(np.array(result)).T * -1.0 / wavenumber


class DrawingTests(unittest.TestCase):
    def test_the_skin_of_a_drawing(self):
        head = [(0, -1), (2, -1), (2, 0), (3, 0), (5, 0)]
        skin = fastener.read_drawing(drawing((2, 0, 0, head)))
        self.assertEqual((skin.radius, skin.lowest, skin.detail, skin.size, skin.media), (2.0, -1.0, 1.0, 2.0, []))
        self.assertEqual([(height, outward) for _, height, outward in skin.lines], [(0.0, True)])
        pair = skin.fastener[0]["point_pairs"][-1]
        self.assertEqual((pair["x2"], pair["y2"]), (2.0, 0.0))
        # Coated, with its lines drawn in both directions, and an air gap whose walls end at different heights.
        coated = drawing((2, 0, 0, [(0, 1), (2, 1), (2, -1), (3, -1), (3, 0)]), (3, 2, 0, [(3, 1), (3, 1.5), (5, 1.5)]),
                         (5, 1, 2, [(5, 1), (3, 1)]), (3, 1, 0, [(3, 0), (3, 1)]), (4, 1, 0, [(3, 0), (5, 0)]),
                         materials=(COAT, COAT))
        skin = fastener.read_drawing(coated)
        self.assertEqual((skin.radius, skin.size, skin.media), (3.0, math.hypot(3.0, 1.5), [2, 1]))
        self.assertEqual([(height, outward) for _, height, outward in skin.lines],
                         [(1.5, True), (1.0, False), (0.0, True)])
        for present in (True, False):
            body = fastener.plate(coated, skin, 30.0, 10.0, present)
            ends = [(pair[a], pair[b]) for segment in body["segments"] for pair in segment["point_pairs"]
                    for a, b in (("x1", "y1"), ("x2", "y2"))]
            open_ends = [end for end in ends if ends.count(end) == 1]
            self.assertTrue(all(x == 0.0 for x, _ in open_ends), open_ends)
            prepare_geometry(body, ".", "inches", mode="bor")

    def test_both_plates_share_the_mesh_of_their_skin(self):
        snapshot = half_sphere(0.1)
        skin = fastener.read_drawing(snapshot)
        outside = []
        for present in (True, False):
            pairs = [tuple(pair[key] for key in ("x1", "y1", "x2", "y2"))
                     for segment in fastener.plate(snapshot, skin, 2.0, 3.0, present)["segments"]
                     for pair in segment["point_pairs"]]
            outside.append({pair for pair in pairs if min(pair[0], pair[2]) >= 0.1 - 1e-12 and pair[1] == pair[3] == 0.0})
        self.assertEqual(outside[0], outside[1])
        self.assertGreater(len(outside[0]), 3)

    def test_the_bare_skin_keeps_the_panels_of_level_faces(self):
        """Wherever the fastener lies in the skin, such as a flush head, or a coating that goes on over it."""
        flush = drawing((2, 0, 0, [(0, 0), (2, 0), (2, -1), (2.1, -1), (2.1, 0), (3, 0)]))
        covered = drawing((3, 1, 0, [(0, 0.3), (1, 0.3)]), (3, 1, 0, [(1, 0.3), (4, 0.3)]), (4, 1, 0, [(0, -0.1), (2, -0.1)]),
                          (4, 1, 0, [(2, -0.1), (2.2, 0)]), (4, 1, 0, [(2.2, 0), (4, 0)]), materials=(COAT,), n=-15)
        for snapshot, height, mouths in ((flush, 0.0, [(2.0, 2.1)]), (covered, 0.3, []), (covered, 0.0, [(0.0, 2.2)])):
            skin = fastener.read_drawing(snapshot)
            level = []
            for present in (True, False):
                pairs = [(pair, segment["properties"][1]) for segment in fastener.plate(snapshot, skin, 40.0, 10.0, present)["segments"]
                         for pair in segment["point_pairs"]]
                level.append({(*sorted((pair["x1"], pair["x2"])), n) for pair, n in pairs if pair["y1"] == pair["y2"] == height})
            self.assertGreater(len(level[0]), 7)
            self.assertLessEqual(level[0], level[1])                        # all that the fastener's plate has, and the mouths
            added = sorted(pair[:2] for pair in level[1] - level[0])
            self.assertEqual([pair for pair in added if not any(a <= pair[0] and pair[1] <= b for a, b in mouths)], [])
            self.assertAlmostEqual(sum(b - a for a, b in added), sum(b - a for a, b in mouths))

    def test_panels_of_the_skin(self):
        """Ten per wavelength in a dense coating, but for a light one as many as weak looks need in air."""
        light, dense = (1.05, 0.0, 1.0, 0.0), (8.0, -0.5, 1.5, -0.8)
        for materials, panels in (((), [20]), ((dense,), [10, 10]), ((light,), [20, 20]), ((dense, light), [20, 10, 10])):
            lines = [(3 if height == len(materials) else 5 if height else 4, *flags, [(0, 0.1 * height), (3, 0.1 * height)])
                     for height, flags in ((2, (2, 0)), (1, (1, 2) if len(materials) > 1 else (1, 0)), (0, (1, 0)))
                     if height <= len(materials)] if materials else [(2, 0, 0, [(0, 1), (2, 0), (3, 0)])]
            if materials:
                lines[0][3].insert(1, (1, 0.1 * len(materials) + 0.1))
            snapshot = drawing(*lines, materials=materials)
            skin = fastener.read_drawing(snapshot)
            *_, library, _ = prepare_geometry(fastener.plate(snapshot, skin, 5.0, 1.0), ".", "meters", mode="bor")
            self.assertEqual(fastener.skin_panels(skin, library, 10.0), panels)
            body = fastener.plate(snapshot, skin, 5.0, 1.0, panels=panels)["segments"]
            self.assertEqual({segment["properties"][1] for segment in body if segment["point_pairs"][-1]["x2"] == 5.0
                              or segment["point_pairs"][0]["x1"] == 5.0}, {str(-n) for n in {*panels, 10}})

    def test_small_panels_at_the_corners(self):
        """Where the outline turns, but not on a round head, and not where the drawing counts the panels itself."""
        gap = [(0, 1), (2, 1), (2, 0), (3, 0)]
        for n, pieces in ((0, 11), (-12, 11), (3, 2)):
            snapshot = drawing((2, 0, 0, gap), n=n)
            skin = fastener.read_drawing(snapshot)
            self.assertEqual(skin.corners, {(2.0, 1.0): 1.0, (2.0, 0.0): 1.0})
            head = fastener.plate(snapshot, skin, 100.0, 40.0)["segments"][0]["point_pairs"]
            self.assertEqual(len(head), pieces)
            if n <= 0:
                lengths = [math.hypot(pair["x2"] - pair["x1"], pair["y2"] - pair["y1"]) for pair in head]
                np.testing.assert_allclose(lengths, [0.68125, 0.50625, 0.3375, 0.225, 0.15, 0.1, 0.1, 0.15, 0.5, 0.15, 0.1])
        self.assertEqual(list(fastener.read_drawing(half_sphere(1.0)).corners), [(1.0, 0.0)])
        # At the mouth of a deep gap the width counts, not the length of its walls.
        mouth = fastener.read_drawing(drawing((2, 0, 0, [(0, 1), (2, 1), (2, 0), (2.1, 0), (2.1, 1), (3, 1)]), (2, 0, 0, [(3, 1), (3, 0), (4, 0)])))
        np.testing.assert_allclose([mouth.corners[point] for point in ((2.0, 1.0), (2.1, 1.0), (3.0, 1.0))], [0.1, 0.1, 0.9])

    def test_the_drawings_in_the_guide(self):
        from ghost_backend.geometry.validation import GeometryAudit
        guide = (Path(__file__).resolve().parents[1] / "GEOMETRY_INPUT_CHEATSHEET.md").read_text(encoding="utf-8")
        part = guide.split("## BoR: a fastener in a flat skin")[1].split("\n## ")[0]
        texts = part.split("```")[1::2]
        self.assertEqual(len(texts), 2)
        for text in texts:
            _, segments, impedances, materials = parse_geometry(text.strip())
            findings, rows = GeometryAudit(segments, impedances, materials, ".", mode="bor", meters_scale=0.0254,
                                           fastener=True).run()
            self.assertEqual(({level for level, *_ in findings}, rows), ({"INFO"}, set()), findings)

    def test_what_is_wrong_with_a_drawing(self):
        level = [(1, 0), (2, 0)]
        for name, problem, *segments in (
                ("closed", "The outline is closed", (2, 0, 0, [(0, 1), (1, 0), (0, -1)])),
                ("two ends", "A line ends at X = 1.5", (3, 1, 0, [(0, 0.1), (1.5, 0.1)]), (4, 1, 0, [(0, 0), (2, 0)])),
                ("no metal", "TYPE 4 at the metal", (3, 1, 0, [(0, 0.1), (2, 0.1)])),
                ("elsewhere", "must lie at Y = 0. This drawing has it at Y = 1", (2, 0, 0, [(0, 2), (1, 1), (2, 1)])),
                ("only skin", "holds only skin", (2, 0, 0, [(0, 0), *level])),
                ("wrong layer", "must have material 1", (3, 1, 0, [(0, 0.1), (2, 0.1)]), (4, 2, 0, [(0, 0), (2, 0)]))):
            with self.subTest(name), self.assertRaisesRegex(ValueError, problem):
                fastener.read_drawing(drawing(*segments, materials=(COAT, COAT)))
        with self.assertRaisesRegex(ValueError, "elevations from 0 to 90"):
            fastener.solve_fastener_rcs_bor(half_sphere(0.1), [1.0], [0.0, 95.0])


class EdgeTests(unittest.TestCase):
    ASPECTS = np.arange(0.0, 91.0, 5.0)

    def test_the_impedance_goes_into_the_file(self):
        """For copies on a round skin: of the coat or the flag around the fastener, at each frequency."""
        eps, mu = complex(*COAT[:2]), complex(*COAT[2:])
        thin = 1e-4 * WAVE
        snapshot = drawing((3, 1, 0, [(0, 0.1), (0.5, 0.1), (0.5, thin), (2, thin)]), (4, 1, 0, [(0, 0), (2, 0)]),
                           materials=(COAT,))
        skin = fastener.read_drawing(snapshot)
        *_, materials, scale = prepare_geometry(fastener.plate(snapshot, skin, 5.0, 1.0), ".", "meters", mode="bor")
        impedances = {frequency: list(zip(*fastener.skin_impedances(skin, materials, frequency, scale, 90.0 - ELEVATIONS)))
                      for frequency in (5.0, 10.0)}
        body = dict(theta_deg=self.ASPECTS, amp_vv=np.ones(len(self.ASPECTS)), amp_hh=np.ones(len(self.ASPECTS)))
        with tempfile.TemporaryDirectory() as folder:
            path = save_fastener_grim({5.0: body, 10.0: body}, str(Path(folder) / "rivet"), skin_impedances=impedances)
            held = prepare_point_pattern(path).flat_skin
            plain = prepare_point_pattern(save_fastener_grim({10.0: body}, str(Path(folder) / "plain")))
        self.assertIsNone(plain.flat_skin)
        along = np.cos(np.radians(ELEVATIONS)) ** 2
        for column, share in enumerate((0.5, 1.0)):
            k0 = 2.0 * math.pi / WAVE * share
            np.testing.assert_allclose(held[:, column, 0], 1j * k0 * thin * (mu - along / eps), rtol=1e-3)
            np.testing.assert_allclose(held[:, column, 1], 1j * k0 * thin * mu, rtol=1e-3)

    def test_the_impedance_of_a_skin(self):
        """A thin coat turns metal into an inductor; a deep lossy one hides the metal."""
        def of(thickness):
            snapshot = drawing((3, 1, 0, [(0, 0.1), (0.5, 0.1), (0.5, thickness), (2, thickness)]), (4, 1, 0, [(0, 0), (2, 0)]),
                               materials=(COAT,))
            *_, materials, scale = prepare_geometry(fastener.plate(snapshot, fastener.read_drawing(snapshot), 5.0, 1.0),
                                                    ".", "meters", mode="bor")
            return fastener.skin_admittances(fastener.read_drawing(snapshot), materials, 10.0, scale, self.ASPECTS)

        eps, mu = complex(*COAT[:2]), complex(*COAT[2:])
        thin = 1e-4 * WAVE
        impedance, admittance = of(thin)
        k0, along = 2.0 * math.pi / WAVE, np.sin(np.radians(self.ASPECTS)) ** 2
        np.testing.assert_allclose(1.0 / admittance, 1j * k0 * thin * mu, rtol=1e-4)
        np.testing.assert_allclose(impedance, 1j * k0 * thin * (mu - along / eps), rtol=1e-4)
        impedance, admittance = of(20.0 * WAVE)
        normal = np.sqrt(eps * mu - along)
        np.testing.assert_allclose(impedance, normal / eps, rtol=1e-6)
        np.testing.assert_allclose(admittance, normal / mu, rtol=1e-6)

    def test_a_wave_along_a_layer_of_air(self):
        """The metal lies that much deeper: nothing for VV, whose field is square to it, and an inductor for HH."""
        for materials in (((1.0, 0.0, 1.0, 0.0),), ((1.0, 0.0, 1.0, 0.0), COAT)):
            lines = [(4, 1, 0, [(0, 0), (2, 0)]), (3, len(materials), 0, [(0, 0.012), (1, 0.011), (2, 0.011)])]
            if len(materials) > 1:
                lines.append((5, 1, 2, [(0, 0.01), (2, 0.01)]))
            snapshot = drawing(*lines, materials=materials)
            skin = fastener.read_drawing(snapshot)
            *_, library, scale = prepare_geometry(fastener.plate(snapshot, skin, 5.0, 1.0), ".", "meters", mode="bor")
            (nearly, impedance), (almost, admittance) = fastener.skin_admittances(skin, library, 10.0, scale, [89.99, 90.0])
            np.testing.assert_allclose([nearly, almost], [impedance, admittance], rtol=1e-5, atol=1e-7)
            if len(materials) == 1:
                self.assertEqual(impedance, 0.0)
                np.testing.assert_allclose(1.0 / admittance, 2j * math.pi * 0.011 / WAVE, rtol=1e-9)

    def test_the_edges_are_told_from_the_fastener(self):
        """Four plates whose edges add the waves that the fit expects, with sizes and phases that it doesn't know."""
        radii, k = 2.3 + np.arange(4) / 3.0, 2.0 * math.pi
        sine, cosine = np.sin(np.radians(self.ASPECTS)), np.cos(np.radians(self.ASPECTS))
        true = 1.0 + 0.4j * cosine
        for name, admittance in (("metal, VV", np.zeros(19)), ("coated", np.full(19, 0.3 + 0.2j)),
                                 ("metal, HH", np.full(19, np.inf))):
            plates = []
            for radius in radii:
                ray = 1.0 / np.sqrt(4.0 * math.pi * k * radius * (sine + 2.0 / (math.pi * k * radius)))
                plates.append(true * (1.0 + (1.0 + 1.0j) * ray * cosine * np.exp(-1j * k * radius * (1.0 - sine))
                                      + 0.7j * ray * np.exp(-1j * k * radius * (1.0 + sine))))
            with self.subTest(name):
                shallow = 0.0 if name != "metal, VV" else true[-1]
                found, misfit = fastener.endless_skin(plates, radii, k, self.ASPECTS, admittance)
                self.assertEqual(misfit[-1] == 0.0, name != "metal, VV")
                self.assertEqual(found[-1] == 0.0, name != "metal, VV", shallow)
                steep = self.ASPECTS <= 40.0            # the wave off the front edge is weak there
                self.assertLess(np.abs(found - true)[steep].max(), 0.12)
                self.assertLess(np.linalg.norm(misfit[steep]), np.linalg.norm(found[steep]))
                # A slower wave that comes back from the edge has a phase of its own.
                guided = [plate + 0.7 * np.exp(-2.2j * k * radius) for plate, radius in zip(plates, radii)]
                found, wrong = fastener.endless_skin(guided, radii, k, self.ASPECTS, admittance)
                self.assertGreater(np.linalg.norm(wrong[steep]), 3.0 * np.linalg.norm(misfit[steep]))
                self.assertGreater(np.abs(np.mean(plates, axis=0) - true)[steep].max(), 0.0)

    def test_the_plates_own_errors_cancel(self):
        """A ring of almost the skin's own material returns almost nothing, although it changes the plate's equations."""
        coat, ring = 0.006 * WAVE, 0.03 * WAVE
        snapshot = drawing((3, 2, 0, [(0, coat), (ring, coat)]), (4, 2, 0, [(0, 0), (ring, 0)]), (5, 1, 2, [(ring, coat), (ring, 0)]),
                           (3, 1, 0, [(ring, coat), (2 * ring, coat)]), (4, 1, 0, [(ring, 0), (2 * ring, 0)]),
                           materials=((8.0, -0.5, 1.5, -0.8), (7.999, -0.5, 1.5, -0.8)))
        skin = fastener.read_drawing(snapshot)
        self.assertEqual(skin.materials, [1, 2])
        plates = [fastener._amplitudes(solve_monostatic_rcs_bor(fastener.plate(snapshot, skin, 0.2 * WAVE, WAVE, present), [10.0],
                                                                [0.0, 40.0, 80.0], geometry_units="meters"))
                  for present in (True, False)]
        self.assertLess(np.abs(plates[0] - plates[1]).max() / np.abs(plates[1]).max(), 2e-5)      # 2e-4 with weights of their own

    def test_a_gap_full_of_almost_air(self):
        """It returns the same as the empty gap, whose drawing has only metal."""
        inside, outside, deep, end = 0.05 * WAVE, 0.06 * WAVE, -0.02 * WAVE, 0.065 * WAVE
        gap = [(0.0, 0.0), (inside, 0.0), (inside, deep), (outside, deep), (outside, 0.0), (end, 0.0)]
        found = []
        for snapshot in (drawing((2, 0, 0, gap)),
                         drawing((2, 0, 0, gap[:2]), (4, 1, 0, gap[1:5]), (3, 1, 0, [gap[1], gap[4]]), (2, 0, 0, gap[4:]),
                                 materials=((1.0001, 0.0, 1.0, 0.0),))):
            skin = fastener.read_drawing(snapshot)
            plates = [fastener._amplitudes(solve_monostatic_rcs_bor(fastener.plate(snapshot, skin, 0.25 * WAVE, WAVE, present, [20]),
                                                                    [10.0], [0.0, 40.0, 80.0], geometry_units="meters"))
                      for present in (True, False)]
            found.append(plates[0] - plates[1])
        error = np.abs(found[1] - found[0]) / np.abs(found[0]).max()
        self.assertLess(error.max(), 0.04, error)           # 0.37 with larger panels on the skin's side of the gap

    def test_a_half_sphere_on_metal_is_exact(self):
        radius, aspects = 0.15 * WAVE, [0.0, 30.0, 60.0, 80.0, 90.0]
        result = fastener.solve_fastener_rcs_bor(half_sphere(radius, n=-12), [10.0], aspects, geometry_units="meters",
                                                 mesh_certification=False)
        found = fastener._amplitudes(result)
        exact = on_a_mirror(aspects, radius, 2.0 * math.pi / WAVE)
        error = np.abs(found - exact) / np.abs(exact).max()
        self.assertLess(error.max(), 0.08, error)
        level = 20.0 * np.log10(np.abs(found[:, :4] / exact[:, :4]))
        self.assertLess(np.abs(level).max(), 1.0, level)
        self.assertEqual(found[1, -1], 0.0)
        self.assertEqual(found[0, 0], found[1, 0])
        metadata = result["metadata"]
        self.assertTrue(metadata["quality_gate"]["passed"])
        self.assertTrue(metadata["survey_mode"])
        self.assertEqual(metadata["geometry_kind"], "fastener")
        self.assertEqual(len(metadata["fastener_in_flat_skin"][0]["plate_radii"]), 4)


def fake_solve(snapshot, frequencies, aspects, *, geometry_units, progress_callback=None, field=None, **controls):
    """In place of the solver of one plate: the plate returns 5, and its fastener a little more on a finer mesh.

    A wave that the coating guides adds to it with the phase of its way to the plate's edge and back.
    """
    present = any(segment["name"] == "s0" and segment["point_pairs"][0]["x1"] == 0.0
                  and segment["point_pairs"][0]["y1"] > 0.0 for segment in snapshot["segments"])
    value = 5.0 + present * (1.0 + fake_solve.finer * ("_bor_certification_refinement_factor" in snapshot))
    way = 2.2 * max(pair["x1"] for segment in snapshot["segments"] for pair in segment["point_pairs"]) * 0.0254 / WAVE
    value += present * fake_solve.guided * np.exp(-2j * math.pi * way)
    rows = lambda: [dict(frequency_ghz=frequencies[0], theta_inc_deg=a, theta_scat_deg=a, rcs_amp_real=value.real, rcs_amp_imag=value.imag,
                         rcs_linear=1.0, rcs_db=0.0, linear_residual=1e-9, linear_backward_error=1e-9) for a in aspects]
    metadata = dict(residual_norm_max=1e-9, backward_error_max=1e-9, quality_gate=dict(passed=True, violations=[]),
                    per_frequency=[dict(frequency_ghz=frequencies[0])], warnings=[])
    return dict(solver="bor_mom_rcs", scattering_mode="monostatic", polarizations=["VV", "HH"],
                polarization_mapping=dict(VV="VV", HH="HH"), rcs_log_unit="dBsm", rcs_linear_quantity="sigma_3d",
                samples=[], co_solved_samples=dict(VV=rows(), HH=rows()), metadata=metadata)


fake_solve.finer = fake_solve.guided = 0.0


class RunTests(unittest.TestCase):
    ASPECTS = [0.0, 45.0, 85.0]

    def setUp(self):
        self.addCleanup(vars(fake_solve).update, vars(fake_solve).copy())
        for name, stand_in in (("solve_monostatic_rcs_bor", fake_solve), ("_require_touching_quadrature", lambda *_: None)):
            replaced = patch(f"ghost_backend.bor.dispatch.{name}", stand_in)
            replaced.start()
            self.addCleanup(replaced.stop)

    def solve(self, frequencies=(10.0,), **options):
        return fastener.solve_fastener_rcs_bor(half_sphere(0.1), list(frequencies), self.ASPECTS, **options)

    def test_the_finer_mesh_decides(self):
        said = []
        result = self.solve(progress_callback=lambda *event: said.append(event))
        self.assertTrue(result["metadata"]["mesh_convergence"]["passed"])
        self.assertTrue(result["metadata"]["mesh_convergence_certified"])
        fake_solve.finer = 0.2
        with self.assertRaisesRegex(RuntimeError, "mesh convergence failed: VV"):
            self.solve()
        self.assertFalse(self.solve(mesh_certification=False)["metadata"]["mesh_convergence_certified"])

    def test_a_wave_from_the_edges_is_noticed(self):
        """Whatever the looks, with and without the comparison mesh."""
        misfit = lambda **options: max(self.solve(**options)["metadata"]["fastener_in_flat_skin"][0]["misfit"].values())
        self.assertLess(misfit(), 0.7)
        fake_solve.guided = 1.0
        for certified in (True, False):
            with self.assertRaisesRegex(RuntimeError, "At 10 GHz GHOST cannot tell this fastener from the edges"):
                self.solve(mesh_certification=certified)

    def test_a_material_too_thin_to_solve(self):
        full = drawing((2, 0, 0, [(0, 0), (0.1, 0)]), (4, 1, 0, [(0.1, 0), (0.1, -0.03), (0.103, -0.03), (0.103, 0)]),
                       (3, 1, 0, [(0.1, 0), (0.103, 0)]), (2, 0, 0, [(0.103, 0), (0.2, 0)]), materials=((3.0, -0.06, 1.0, 0.0),))
        with patch("ghost_backend.bor.dispatch.solve_monostatic_rcs_bor", side_effect=IllConditioned("mode m=1")):
            with self.assertRaisesRegex(RuntimeError, "one of its materials is too thin .* draw the gap empty"):
                fastener.solve_fastener_rcs_bor(full, [2.0], self.ASPECTS)
            with self.assertRaisesRegex(RuntimeError, "mode m=1"):
                self.solve()

    def test_a_file_for_the_points_of_a_vehicle(self):
        result = self.solve((8.0, 10.0), mesh_certification=False)
        self.assertEqual(result["metadata"]["geometry_kind"], "fastener")
        with tempfile.TemporaryDirectory() as folder:
            path, = export_solver_result(result, str(Path(folder) / "rivet"), context=dict(solver_kind="bor"))
            with np.load(path) as saved:
                self.assertEqual(saved["elevations"].tolist(), [5.0, 45.0, 90.0])
                self.assertEqual(saved["frequencies"].tolist(), [8.0, 10.0])
                self.assertFalse([name for name in saved.files if name.startswith("body_")])
                self.assertEqual(json.loads(str(saved["units"]))["rcs_linear_quantity"], "sigma_3d")
            pattern = prepare_point_pattern(path)
            self.assertEqual(pattern.flat_skin.shape, (len(ELEVATIONS), 2, 2))
            self.assertEqual(np.abs(pattern.flat_skin).max(), 0.0)          # metal
            amplitude = fastener._amplitudes(result)[:, 3:]                 # at 10 GHz
            normal = np.array([0.6, 0.0, 0.8])
            seen = point_scatterer_amplitude(pattern, (0.0, 0.0, 0.0), normal, [normal], 10.0)
            for channel in ("F_vv", "F_hh"):            # straight at it, whatever the vehicle calls V and H
                self.assertAlmostEqual(seen[channel][0], amplitude[0, 0], places=6)
            # In the plane of the axis and the look, V is the V of the fastener.
            look = np.array([math.sin(math.radians(45.0)), 0.0, math.cos(math.radians(45.0))])
            seen = point_scatterer_amplitude(pattern, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), [look], 10.0)
            for channel, wanted in (("F_vv", amplitude[0, 1]), ("F_hh", amplitude[1, 1]), ("F_vh", 0.0)):
                self.assertAlmostEqual(seen[channel][0], wanted, places=6)

    def test_a_sweep_knows_what_it_takes(self):
        self.assertEqual(_solver_name(fastener.solve_fastener_rcs_bor), "solve_fastener_rcs_bor")
        arguments = dict(geometry_snapshot=half_sphere(0.1), frequencies_ghz=[5.0, 10.0], elevations_deg=self.ASPECTS)
        records = _plan_bor(arguments, dict(factorization="dense"), True, [5.0, 10.0], 2, 8.0, 4, fastener=True)
        self.assertEqual({record["frequency"] for record in records}, {5.0, 10.0})
        self.assertTrue(all(record["memory_gib"] > 0.0 for record in records))


if __name__ == "__main__":
    unittest.main()
