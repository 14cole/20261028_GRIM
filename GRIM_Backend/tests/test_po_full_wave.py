"""Full wave: the currents on the whole skin at once, against exact solutions and GHOST's."""
import ctypes
from itertools import combinations
import multiprocessing
import time
from types import SimpleNamespace
import unittest
from unittest import mock

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.special import spherical_jn, spherical_yn

from GRIM_Backend.geometry.frames import CAD2AXIS
from GRIM_Backend.po.calculation import full_wave, mesh_estimate, round_body
from GRIM_Backend.po.calculation.full_wave import Size, System, even, skin_of, solved_fields
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, estimate_body_from_mesh
from GRIM_Backend.po.calculation.native import build
from GRIM_Backend.tests.test_assembly_features import Files, amplitude, box, load, write_stl
from GRIM_Backend.tests.test_assembly_mesh import in_four, round_mesh
from GRIM_Backend.tests.test_assembly_round_body import OUTLINE, by_hand, grown
from ghost_backend.assembly.line_expansion import C0, _pol_unit_vectors


def level(field):
    return 20.0 * np.log10(np.abs(field))


def sphere_field(k, radius):
    """F of a metal sphere toward the radar, in meters, from the series of Mie."""
    x = k * radius
    n = np.arange(1, int(x + 4.0 * x ** (1.0 / 3.0) + 12.0))
    j, y = spherical_jn(n, x), spherical_yn(n, x)
    p, q = x * j, x * (j - 1j * y)
    dp = j + x * spherical_jn(n, x, True)
    dq = (j - 1j * y) + x * (spherical_jn(n, x, True) - 1j * spherical_yn(n, x, True))
    return -1j / (2.0 * k) * np.sum((-1.0) ** n * (2 * n + 1) * (p / q - dp / dq))


def ball(count, radius):
    """20 count^2 even triangles of a sphere."""
    golden = 0.5 * (1.0 + 5.0 ** 0.5)
    points = np.array([(a, b * golden, 0.0) for a in (-1, 1) for b in (-1, 1)])
    points = np.concatenate([np.roll(points, turn, axis=1) for turn in range(3)])
    near = np.abs(np.linalg.norm(points[:, None] - points[None], axis=2) - 2.0) < 1e-6
    found = []
    for a, b, c in combinations(range(12), 3):
        if near[a, b] and near[b, c] and near[a, c]:
            at = lambda i, j: points[a] + ((points[b] - points[a]) * i + (points[c] - points[a]) * j) / count
            for i in range(count):
                for j in range(count - i):
                    found.append((at(i, j), at(i + 1, j), at(i, j + 1)))
                    if i + j < count - 1:
                        found.append((at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)))
    found = np.array(found)
    return radius * found / np.linalg.norm(found, axis=2)[..., None]


def toward_radar(*from_axis, around=20.0):
    """Looks at these angles from the +z axis, in degrees."""
    down, turn = np.radians(from_axis), np.radians(around)
    return np.stack([np.sin(down) * np.cos(turn), np.sin(down) * np.sin(turn), np.cos(down)], axis=1)


class FullWave(unittest.TestCase):
    def test_the_library_is_built_from_its_sources(self):
        library = full_wave._library()
        library.fw_sources.restype = ctypes.c_char_p
        self.assertEqual(library.fw_sources().decode(), build.digest())

    def test_a_sphere_returns_what_the_exact_solution_says(self):
        """Level and phase, below, at and above the first resonance of a sphere, at every look alike."""
        radius = 0.1
        ghz = np.array([1.0, 2.744 * C0 / (2.0 * np.pi * radius) / 1e9, 2.0])
        looks = toward_radar(0.0, 37.0, 80.0, 143.0)
        field, unknowns = solved_fields(MeshShape(ball(24, radius)), looks, ghz)
        for column, frequency in enumerate(ghz):
            exact = sphere_field(2.0 * np.pi * frequency * 1e9 / C0, radius)
            np.testing.assert_allclose(field[:, column, :2], exact, atol=0.012 * abs(exact))
            self.assertLess(np.abs(field[:, column, 2]).max(), 0.005 * abs(exact))
        self.assertEqual(len(unknowns), 3)
        self.assertLess(max(unknowns), 12_000)

    def test_a_resonance_inside_the_body_does_not_show(self):
        """The electric field equation alone has a second solution there, and the turned magnetic one takes
        it away."""
        skin = even(skin_of(MeshShape(ball(6, 0.1))), 0.03)
        # Of these triangles the first resonance is a bit above that of the sphere, at 1.309 GHz.
        band = np.linspace(1.30, 1.36, 9)

        def least(share):
            """The least singular value over the band, per the middle one."""
            with mock.patch.object(full_wave, "_SHARE", share):
                found = []
                for ghz in band:
                    system = System(skin, ghz, full_wave.threads_here())
                    system.fill()
                    values = np.linalg.svd(system.matrix, compute_uv=False)
                    found.append(values[-1] / np.median(values))
            return min(found) / np.median(found)

        self.assertLess(least(0.0), 0.35)
        self.assertGreater(least(full_wave._SHARE), 0.6)

    def test_a_round_body_returns_what_ghost_says(self):
        """Along its whole turn, with its phase and with the polarizations across its axis."""
        ghz, tilt = np.array([2.0]), Rotation.from_euler("xz", (35.0, 20.0), degrees=True).as_matrix()
        looks = toward_radar(*np.arange(0.0, 181.0, 7.5), around=50.0)
        field, _unknowns = solved_fields(MeshShape(round_mesh(OUTLINE, 90) @ tilt.T), looks, ghz)
        exact = round_body.solved_fields(by_hand(axis=tilt[:, 2]), looks, ghz)
        self.assertLess(np.linalg.norm(field - exact), 0.05 * np.linalg.norm(exact))
        self.assertGreater(np.abs(exact[..., 2]).max(), 0.1 * np.abs(exact).max())      # VH counts
        strong = np.abs(exact[..., :2]) > 0.1 * np.abs(exact[..., :2]).max()
        self.assertLess(np.abs(level(field[..., :2]) - level(exact[..., :2]))[strong].max(), 1.0)

    def test_a_turned_body_returns_the_same_in_its_own_axes(self):
        shape, ghz = grown(OUTLINE, 24, 12, 6, 0.05), np.array([1.5])
        looks = toward_radar(20.0, 75.0, 160.0)
        turn = Rotation.from_euler("zyx", (40.0, 65.0, -25.0), degrees=True).as_matrix()
        here, _count = solved_fields(MeshShape(shape), looks, ghz)
        there, _count = solved_fields(MeshShape(shape @ turn.T), looks @ turn.T, ghz)

        def dyads(directions, field):
            v, h = _pol_unit_vectors(directions)
            vv, hh, vh = field[:, 0].T
            outer = lambda a, b: np.einsum("li,lj->lij", a, b)
            return (vv[:, None, None] * outer(v, v) + hh[:, None, None] * outer(h, h)
                    + vh[:, None, None] * (outer(v, h) + outer(h, v)))

        first = turn @ dyads(looks, here) @ turn.T
        self.assertLess(np.linalg.norm(first - dyads(looks @ turn.T, there)), 0.04 * np.linalg.norm(first))

    def test_even_triangles_keep_the_shape(self):
        """Closed, of the wanted size and with the volume of the body, with its edges where they were."""
        volume = lambda t: np.einsum("ti,ti->", t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6.0
        for triangles, side in ((box((0.4, 1.0, 0.2)), 0.05), (round_mesh(OUTLINE, 48), 0.012),
                                (grown(OUTLINE, 48, 12, 12, 0.05), 0.012)):
            shape = MeshShape(triangles)
            skin = even(skin_of(shape), side)
            faces, corners = skin.faces, skin.triangles
            ways = {(a, b) for face in faces for a, b in zip(face, np.roll(face, -1))}
            self.assertEqual(len(ways), 3 * len(faces))
            self.assertTrue(all((b, a) in ways for a, b in ways))
            self.assertLess(np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2).max(), 1.5 * side)
            self.assertAlmostEqual(volume(corners) / volume(shape.triangles), 1.0, delta=0.003)
            np.testing.assert_allclose(np.ptp(skin.points, axis=0), np.ptp(shape.triangles.reshape(-1, 3), axis=0),
                                       atol=0.06 * side)
            # The rule that sets the side comes near the number of them.
            self.assertTrue(0.5 < Size.of(shape)._triangles(side, 1.0) / len(faces) < 2.0)
        for corner in box((0.4, 1.0, 0.2)).reshape(-1, 3):
            skin = even(skin_of(MeshShape(box((0.4, 1.0, 0.2)))), 0.1)
            self.assertLess(np.linalg.norm(skin.points - corner, axis=1).min(), 1e-9)

    def test_triangles_without_height_go(self):
        """CAD programs write them, and their direction is rounding noise."""
        a, b, c = box()[0]
        middle = 0.5 * (a + b) + [1e-9, -1e-9, 1e-9]
        mesh = np.concatenate([[[a, middle, c], [middle, b, c], [a, b, middle]], box()[1:]])
        skin = even(skin_of(MeshShape(mesh)), 0.08)
        t = skin.triangles
        height = (np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
                  / np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2).max(axis=1))
        self.assertGreater(height.min(), 0.01)

    def test_takes_a_mesh_of_very_many_triangles(self):
        """Numbers of sides that need more than 32 bits, from 46,341 corners on."""
        mesh = box()
        for _ in range(7):
            mesh = in_four(mesh)
        skin = skin_of(MeshShape(mesh))
        self.assertEqual((len(skin.faces), len(skin.points)), (196_608, 98_306))

    def test_a_solid_inside_another_does_not_count(self):
        inside = np.concatenate([box((0.1, 0.1, 0.1)), box()])
        skin = skin_of(MeshShape(inside))
        self.assertEqual((len(skin.faces), len(skin.points)), (12, 8))

    def test_says_what_it_cannot_solve(self):
        def refused(mesh):
            with self.assertRaises(ValueError) as raised:
                skin_of(MeshShape(mesh))
            return str(raised.exception)

        self.assertIn("This mesh has holes.", refused(box()[1:]))
        self.assertIn("1 of the 2 parts of this mesh have holes.", refused(
            np.concatenate([box(), box()[1:] + [2.0, 0.0, 0.0]])))
        beside = lambda gap: np.concatenate([box(), box() * [0.5, 0.5, 0.5] + [0.3 + gap, 0.0, 0.0]])
        for gap in (0.0, 1e-6, -0.05):
            self.assertIn("Join them to one solid in CAD.", refused(beside(gap)))
        self.assertEqual(len(skin_of(MeshShape(beside(0.05))).faces), 24)
        # So near for these triangles that the two would not be told apart.
        with self.assertRaisesRegex(ValueError, "nearly touch"):
            solved_fields(MeshShape(beside(1e-3)), toward_radar(0.0), [0.3])

    def test_says_when_the_memory_is_too_small(self):
        memory = SimpleNamespace(available=2e9, total=16e9)
        with mock.patch.object(full_wave.psutil, "virtual_memory", return_value=memory):
            with self.assertRaises(ValueError) as raised:
                solved_fields(MeshShape(box()), toward_radar(0.0), [20.0])
            self.assertEqual(full_wave.too_much(1.9e9, 3.0), "")
            self.assertEqual(full_wave.too_much(15e9, 3.0, idle=False), "")
            self.assertIn("16 GB are in this computer", full_wave.too_much(32e9, 3.0, idle=False))
        self.assertRegex(str(raised.exception), "of memory for this body at 20 GHz, and 2 GB are free. "
                                                "It fits up to about [0-9.]+ GHz.$")


class FullWaveFiles(Files):
    """The run that writes a body file."""

    def solve(self, mesh=None, **more):
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)) if mesh is None else mesh)
        given = dict(units="m", output_grim=self.dir / "out.grim", frequencies_ghz=[1.0], full_wave=True,
                     azimuths_deg=[0.0, 40.0, 90.0], elevations_deg=[0.0, 25.0])
        return estimate_body_from_mesh(self.dir / "body.stl", **{**given, **more})

    def test_writes_a_body_file(self):
        said = []
        result = self.solve(progress_callback=lambda done, _all, _message: said.append(done))
        self.assertEqual((said[0], said[-1], said), (0, 100, sorted(said)))
        payload = load(result["output"])
        record = mesh_estimate.mesh_estimate_record(payload)
        self.assertTrue(record["full_wave"])
        self.assertGreater(record["unknowns"], 300)
        self.assertNotIn("bounces", record)
        self.assertEqual(mesh_estimate.what_is_counted(record), "bare metal, full wave")
        self.assertTrue(mesh_estimate.estimate_is_unchanged(payload, record))
        self.assertEqual(result["warnings"], [])            # small bodies are no matter here
        # The axes are those of the mesh, as with physical optics: at 90 the radar sees the +y end.
        shape = MeshShape(box((0.1, 0.3, 0.05)) @ CAD2AXIS.T)
        end, _count = solved_fields(shape, np.array([[0.0, 0.0, 1.0]]), [1.0])
        self.assertAlmostEqual(level(amplitude(payload)[2, 0, 0, 1]), level(np.abs(end[0, 0, :2])).max(), delta=0.1)
        self.assertGreater(level(amplitude(payload)[0, 0, 0, 0]), level(amplitude(payload)[2, 0, 0, 0]))

    def test_keeps_the_file_when_it_is_canceled_or_refused(self):
        (self.dir / "out.grim").write_text("before")
        begun = lambda: any(each.name == "grim-full-wave" for each in multiprocessing.active_children())
        with self.assertRaises(InterruptedError):
            self.solve(frequencies_ghz=[6.0], cancel_check=begun)
        self.assertFalse(begun())
        (self.dir / "ram.csv").write_text("frequency_hz,resistance_ohm,reactance_ohm\n5e8,100,140\n4e9,140,160\n")
        for more, said in ((dict(coating=self.dir / "ram.csv"), "bare metal only"),
                           (dict(round_body=True), "no round body left for GHOST"),
                           (dict(mesh=box()[1:]), "has holes")):
            with self.assertRaisesRegex(ValueError, said):
                self.solve(**more)
        self.assertEqual((self.dir / "out.grim").read_text(), "before")

    def test_says_when_its_process_ends(self):
        """As when the computer runs out of memory: GRIM goes on."""
        def killed():
            for each in multiprocessing.active_children():
                if each.name == "grim-full-wave":
                    each.kill()
            return time.monotonic() > until

        spawn = multiprocessing.get_context("spawn")
        pipe = spawn.Pipe

        def open_here():
            """On Windows the end of a process that is just starting is still open here."""
            here, there = pipe()
            there.close = lambda: None
            return here, there

        for ends in (pipe, open_here):
            until = time.monotonic() + 30.0
            with self.subTest(ends.__name__), mock.patch.object(spawn, "Pipe", ends), \
                    self.assertRaisesRegex(RuntimeError, "ran out of memory"):
                self.solve(frequencies_ghz=[6.0], cancel_check=killed)


if __name__ == "__main__":
    unittest.main()
