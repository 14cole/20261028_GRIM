"""Full wave: the currents on the whole skin at once, against exact solutions and GHOST's."""
import ctypes
from itertools import combinations
import multiprocessing
import time
from types import SimpleNamespace
import unittest
from unittest import mock

import numpy as np
from scipy.spatial import Delaunay
from scipy.spatial.transform import Rotation
from scipy.special import spherical_jn, spherical_yn

from GRIM_Backend.geometry.frames import CAD2AXIS
from GRIM_Backend.po.calculation import full_wave, mesh_estimate, round_body
from GRIM_Backend.po.calculation.full_wave import Plan, Size, System, even, finer_for, skin_of, solved_fields
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, estimate_body_from_mesh
from GRIM_Backend.po.calculation.native import build
from GRIM_Backend.tests.test_assembly_features import Files, amplitude, box, load, write_stl
from GRIM_Backend.tests.test_assembly_mesh import in_four, round_mesh
from GRIM_Backend.tests.test_assembly_round_body import OUTLINE, by_hand, grown
from GRIM_Backend.tests.test_assembly_surface_files import CORNERS, QUADS, TOP, write_exodus
from ghost_backend.assembly.line_expansion import C0, _pol_unit_vectors


# Points of a triangle with their weights, right up to the fifth power.
SEVEN = np.array([[1 / 3, 1 / 3, 1 / 3, 0.225]] + [
    [*np.roll([1.0 - 2.0 * b, b, b], turn), weight]
    for b, weight in ((0.101286507323456, 0.125939180544827), (0.470142064105115, 0.132394152788506))
    for turn in range(3)])


def level(field):
    return 20.0 * np.log10(np.abs(field))


def sphere_field(k, radius, z=0.0):
    """F of a sphere toward the radar, in meters, from the series of Mie. ``z`` is the impedance of its
    skin over that of free space."""
    x = k * radius
    n = np.arange(1, int(x + 4.0 * x ** (1.0 / 3.0) + 12.0))
    j, y = spherical_jn(n, x), spherical_yn(n, x)
    p, q = x * j, x * (j - 1j * y)
    dp = j + x * spherical_jn(n, x, True)
    dq = (j - 1j * y) + x * (spherical_jn(n, x, True) - 1j * spherical_yn(n, x, True))
    return -1j / (2.0 * k) * np.sum((-1.0) ** n * (2 * n + 1) * (
        (p + 1j * z * dp) / (q + 1j * z * dq) - (z * p + 1j * dp) / (z * q + 1j * dq)))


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
    def beside(self, skin, radius):
        """How far outside the seven points of each triangle a sphere around the origin lies, along its normal."""
        at = np.einsum("qi,tij->tqj", SEVEN[:, :3], skin.triangles)
        normal = np.cross(*(skin.triangles[:, corner] - skin.triangles[:, 0] for corner in (1, 2)))
        up = (at * (normal / np.linalg.norm(normal, axis=1)[:, None])[:, None]).sum(axis=-1)
        return np.sqrt(up ** 2 + radius ** 2 - (at ** 2).sum(axis=-1)) - up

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
        """The electric field equation alone returns a wrong field at the frequency at which the inside of a
        thin closed box resonates. Some rows of the magnetic one say how much of that current there is."""
        skin = even(skin_of(MeshShape(box((0.15, 0.15, 0.0127)))), 0.0233)
        looks = toward_radar(20.0, 50.0, 80.0, 110.0, 140.0)

        def matrix(ghz):
            system = System(skin, ghz, full_wave.threads_here())
            system.fill()
            return system.matrix

        def solved(ghz, cleared=False):
            system = System(skin, ghz, full_wave.threads_here())
            system.fill()
            system.factor()
            if not cleared:
                system.ringing = None
            return system.fields(looks)[:, :2]

        # The resonance of these triangles: there the matrix has no inverse.
        ghz = 1.4137
        for _again in range(2):
            there, slope = matrix(ghz), (matrix(ghz + 2e-4) - matrix(ghz - 2e-4)) / 4e-4
            inverse = np.linalg.eigvals(np.linalg.solve(there.astype(complex), slope))
            ghz -= (1.0 / inverse[np.argmax(np.abs(inverse))]).real
        beside = (solved(ghz - 5e-4) + solved(ghz + 5e-4)) / 2.0
        # A kilohertz beside it: nearer, single precision decides.
        off = lambda field: np.abs(level(field) - level(beside)).max()
        self.assertGreater(off(solved(ghz + 1e-6)), 3.0)
        self.assertLess(off(solved(ghz + 1e-6, cleared=True)), 0.2)

    def test_the_currents_that_ring_are_sought_where_the_magnetic_equation_holds(self):
        """On bare metal and away from sharp edges. What the matrix turns them into is next to nothing."""
        mesh = box((0.2, 0.2, 0.1))
        skin = even(skin_of(MeshShape(mesh, skin=np.isclose(mesh[:, :, 2].mean(axis=1), 0.05).astype(int))), 0.02)
        system = System(skin, 1.5, full_wave.threads_here(), [0.0, 0.3 + 0.4j])
        system.fill()
        matrix = system.matrix.copy()
        system.factor()
        ringing, place = system.ringing, skin.points[skin.faces]
        for number in ringing.numbers:
            corners = place[(np.abs(system.electric) == number + 1).any(axis=1)]
            self.assertTrue((corners[..., 2] < 0.05 - 1e-9).all())
            self.assertTrue(((np.abs(corners) > np.array([0.1, 0.1, 0.05]) - 1e-9).sum(axis=-1) < 2).all())
        self.assertEqual(ringing.v.shape, (system.size, 16))
        found = matrix @ ringing.v
        found[system.metal:] *= -1.0
        np.testing.assert_allclose(ringing.zv, found, atol=1e-3 * np.abs(found).max())
        self.assertLess(np.linalg.norm(found, axis=0).max(), 0.05 * np.linalg.norm(matrix, axis=0).mean())

    def test_a_wave_along_flat_skin_is_summed_up_right(self):
        """What a current that runs along the skin sends to skin far ahead: little, as what its flow and its charge
        send nearly cancels there. With three points half way to the corners it would be 2% off."""
        wave, k = 0.1, 2.0 * np.pi / 0.1
        row, along = np.mgrid[-4:5, -5:6]
        points = 0.22 * wave * np.stack([along + 0.5 * (row % 2), 0.75 ** 0.5 * row], axis=-1).reshape(-1, 2)
        faces, reach = Delaunay(points).simplices, np.abs(points).max(axis=0)
        points = np.column_stack([points, np.zeros(len(points))])
        both = np.concatenate([points, points + [7.0 * wave, 0.0, 0.0]])
        faces = np.concatenate([faces, faces + len(points)]).astype(np.int32)
        count, none = len(faces) // 2, np.zeros(len(faces), np.int32)
        system = System(full_wave.Skin(both, faces, none, none), C0 / wave / 1e9)

        def flow(way, home):
            """Through the side across from each corner of each triangle, of a current that fades toward the rim."""
            a, b = (both[np.roll(faces, turn, axis=1)] for turn in (-1, 1))
            middle = 0.5 * (a + b) - home
            fades = np.prod(np.cos(0.5 * np.pi * np.clip(middle[..., :2] / reach, -1.0, 1.0)) ** 2, axis=-1)
            return fades * np.exp(-1j * way * k * middle[..., 0]) * (b - a)[..., 1]

        def numbered(through):
            found = np.zeros(system.size, complex)
            found[np.abs(system.electric) - 1] = np.sign(system.electric) * through
            return found

        here, there = flow(1, 0.0), flow(-1, [7.0 * wave, 0.0, 0.0])
        here[count:] = there[:count] = 0.0
        a, b = numbered(here), numbered(there)
        rows = np.flatnonzero(b)
        found = b[rows] @ system.rows(rows) @ a
        # The same with seven points in every triangle.
        corner = both[faces]
        at = np.einsum("qi,tij->tqj", SEVEN[:, :3], corner)
        sent = lambda through, some: (
            np.einsum("ti,tqic->tqc", through[some], at[some][:, :, None] - corner[some][:, None]) / 2.0,
            np.repeat(through[some].sum(axis=1)[:, None], 7, axis=1))
        (j, charge), (i, other) = sent(here, slice(count)), sent(there, slice(count, None))
        apart = np.linalg.norm(at[count:].reshape(-1, 1, 3) - at[:count].reshape(1, -1, 3), axis=2)
        weight = np.tile(SEVEN[:, 3], count)
        green = np.exp(-1j * k * apart) / (4.0 * np.pi * apart) * np.outer(weight, weight)
        exact = 1j * k * (np.einsum("ac,ab,bc->", i.reshape(-1, 3), green, j.reshape(-1, 3))
                          - other.ravel() @ green @ charge.ravel() / k ** 2)
        self.assertLess(abs(found - exact), 0.005 * abs(exact))

    def test_flat_triangles_count_as_the_round_skin_that_they_stand_for(self):
        """A sphere of a few triangles with their corners on it, so that all else of them lies inside."""
        radius, ghz, looks = 0.1, 2.0, toward_radar(0.0, 37.0, 80.0, 143.0)
        skin = skin_of(MeshShape(ball(6, radius), skin=np.ones(720, int)))
        for z in (0.0, 0.5, 0.3 + 0.4j):
            exact = sphere_field(2.0 * np.pi * ghz * 1e9 / C0, radius, z)
            off = []
            for beside in (None, self.beside(skin, radius)):
                system = System(skin._replace(beside=beside), ghz, full_wave.threads_here(), [0.0, z])
                system.fill()
                system.factor()
                off.append(np.abs(system.fields(looks)[:, :2] - exact).max() / abs(exact))
            with self.subTest(z):
                self.assertGreater(off[0], 0.035)
                self.assertLess(off[1], 0.01)
        # The mesher tells it.
        skin = even(skin_of(MeshShape(ball(72, radius))), 0.025)
        np.testing.assert_allclose(skin.beside, self.beside(skin, radius), atol=5e-5)
        self.assertGreater(np.ptp(skin.beside), 4e-4)
        self.assertLess(np.abs(even(skin_of(MeshShape(box())), 0.1).beside).max(), 1e-9)

    def test_a_coated_sphere_returns_what_the_exact_solution_says(self):
        """Level and phase with loss, with either sign of the reactance, and with one for each frequency."""
        radius, ghz, looks = 0.1, np.array([1.0, 1.4]), toward_radar(0.0, 37.0, 143.0)
        for impedance in ([0.5, 0.5], [0.16 + 0.45j, 0.4 + 0.6j], [0.6 - 0.4j, 2.0 - 1.0j], [0.0, 0.05 + 0.2j]):
            with self.subTest(impedance):
                field, _unknowns = solved_fields(
                    MeshShape(ball(24, radius)), looks, ghz, impedance=np.array([impedance]))
                for column, (frequency, z) in enumerate(zip(ghz, impedance)):
                    exact = sphere_field(2.0 * np.pi * frequency * 1e9 / C0, radius, z)
                    np.testing.assert_allclose(field[:, column, :2], exact, atol=0.02 * abs(exact))

    def test_a_coating_without_loss_has_no_false_resonance(self):
        """The field inside the closed skin is zero only if the inner side of the coating has a loss, which
        the outer one may lack."""
        radius, k = 0.0879391, 2.0 * np.pi * 1.5e9 / C0
        skin, looks = skin_of(MeshShape(ball(6, radius))), toward_radar(*np.arange(0.0, 181.0, 20.0))
        z = 2.7e-5 - 0.5j

        def off(loss):
            with mock.patch.object(full_wave, "_LOSS", loss):
                system = System(skin, 1.5, full_wave.threads_here(), [0.0, z])
                system.fill()
                system.factor()
                field = system.fields(looks)[:, :2]
            return np.abs(level(field) - level(sphere_field(k, radius, z))).max()

        self.assertGreater(off(0.0), 5.0)
        self.assertLess(off(full_wave._LOSS), 0.2)

    def test_a_partly_coated_body_returns_what_ghost_says(self):
        """Half of it bare, and with two coatings that meet."""
        ghz, looks = np.array([2.0]), toward_radar(*np.arange(0.0, 181.0, 7.5))
        mesh, segments = round_mesh(OUTLINE, 90), len(OUTLINE) - 1
        front = mesh[:, :, 2].mean(axis=1) > OUTLINE[segments - 2, 1]       # the nose, before the tube
        coatings = np.array([[0.16 + 0.45j], [0.9 + 0.2j]])
        for rest in (0, 2):
            with self.subTest(rest):
                field, _unknowns = solved_fields(
                    MeshShape(mesh, skin=np.where(front, 1, rest)), looks, ghz, impedance=coatings)
                exact = round_body.solved_fields(
                    by_hand(skin=[1] * (segments - 2) + [rest] * 2), looks, ghz,
                    impedance=np.concatenate([[[0.0]], coatings]))
                self.assertLess(np.linalg.norm(field - exact), 0.03 * np.linalg.norm(exact))
                strong = np.abs(exact[..., :2]) > 0.03 * np.abs(exact[..., :2]).max()
                self.assertLess(np.abs(level(field[..., :2]) - level(exact[..., :2]))[strong].max(), 1.0)

    def test_a_thin_coated_plate_returns_what_ghost_says(self):
        """As thin as a fin, 0.02 wavelengths, with the coating around it or on one side."""
        wave, looks = 0.2, toward_radar(*np.arange(0.0, 181.0, 7.5))
        ghz, half = np.array([C0 / wave / 1e9]), 0.01 * wave
        line = np.array([(0.0, half), (wave, half), (wave, -half), (0.0, -half)])
        mesh = round_mesh(line, 90)
        up = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])[:, 2] > 1e-9
        coating = np.array([[0.3 + 0.2j]])
        for skin, numbers in ((np.ones(len(mesh), int), [1, 1, 1]), (up.astype(int), [1, 0, 0])):
            with self.subTest(numbers):
                field, _unknowns = solved_fields(MeshShape(mesh, skin=skin), looks, ghz, impedance=coating)
                disk = round_body.RoundBody(np.array([0.0, 0.0, 1.0]), np.zeros(3), line, np.array(numbers), 1.0, 0.0, 180)
                exact = round_body.solved_fields(disk, looks, ghz, impedance=np.concatenate([[[0.0]], coating]))
                self.assertLess(np.linalg.norm(field - exact), 0.02 * np.linalg.norm(exact))
                strong = np.abs(exact[..., :2]) > 0.03 * np.abs(exact[..., :2]).max()
                self.assertLess(np.abs(level(field[..., :2]) - level(exact[..., :2]))[strong].max(), 1.5)

    def test_the_inner_side_of_a_coating_has_enough_loss(self):
        """A part of its size, but no more than makes the two sides too unlike."""
        z = np.array([0.0, 0.3 + 0.4j, 0.1j, 0.02 + 0.6j, 0.01 - 0.4j, 0.05 + 2j, 0.01 - 1.06j])
        a, b, c = full_wave._coat(z).view(complex).T
        self.assertEqual([a[0], b[0], c[0]], [0.0, 0.0, 0.0])
        z, a, b, c = (each[1:] for each in (z, a, b, c))
        inside = 1.0 / b - z
        np.testing.assert_allclose(a, z * inside * b, atol=1e-12)
        np.testing.assert_allclose(c, 0.5 * (inside - z) * b, atol=1e-12)
        np.testing.assert_allclose(inside[:4], [0.3 + 0.4j, 0.03 + 0.1j, 0.1 + 0.6j, 0.1 - 0.4j], atol=1e-12)
        given = 1.0 / z[4:]
        np.testing.assert_allclose(1.0 / inside[4:], 0.1 + 1j * given.imag, atol=1e-12)

    def test_what_a_coating_takes(self):
        """Finer triangles where the wave along it is shorter, and a second current where it lies."""
        shorter = finer_for(np.array([[0.5, 1j, 0.05 + 0.2j, 0.0, 0.1 - 0.3j, 0.1 - 0.5j]]), 6)
        np.testing.assert_allclose(shorter, [1.0, np.sqrt(2.0), 1.02, 1.0, 1.0, 2.16], atol=0.01)
        np.testing.assert_array_equal(finer_for(None, 2), [1.0, 1.0])
        shape = MeshShape(box((2.0, 5.0, 1.0)))
        bare, coated, slow = (Plan(Size.of(shape, share), [3.0, 1.0], 100, impedance) for share, impedance in (
            (0.0, None), (1.0, np.array([[0.5, 0.5]])), (1.0, np.array([[1j, 0.5]]))))
        self.assertEqual([top for _group, top, _side in slow.groups], [3.0, 1.0])
        self.assertEqual(coated.groups, bare.groups)
        self.assertAlmostEqual(coated.bytes() / bare.bytes(), 4.0, delta=0.2)
        self.assertAlmostEqual(bare.groups[0][2] / slow.groups[0][2], np.sqrt(2.0), places=6)
        self.assertEqual(slow.largest()[0], 3.0)
        self.assertEqual(Plan(Size.of(shape, 1.0), [1.0, 1.3], 1, np.array([[2j, 0.5]])).largest()[0], 1.0)
        skin = even(skin_of(MeshShape(box(), skin=np.arange(12) % 2)), 0.05)
        electric, magnetic, count = full_wave._unknowns(skin, skin.coat == 1)
        self.assertEqual(count, len(skin.faces) * 3 // 2 + len(np.unique(np.abs(magnetic))) - 1)
        self.assertFalse(magnetic[skin.coat == 0].any())
        self.assertTrue((electric != 0).all())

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

    def test_sharp_edges_and_a_tip_return_what_ghost_says(self):
        """The currents peak there. Without finer triangles the first would be 2.2% off, the second 0.7%."""
        ghz, looks = np.array([1.5]), toward_radar(*np.arange(0.0, 181.0, 3.0))
        for line, most in (([(0.0, 0.2), (0.1, -0.2), (0.0, -0.2)], 0.006),
                           ([(0.0, 0.002), (0.15, 0.002), (0.15, -0.002), (0.0, -0.002)], 0.004)):
            with self.subTest(line):
                line = np.array(line)
                body = round_body.RoundBody(np.array([0.0, 0.0, 1.0]), np.zeros(3), line,
                                            np.zeros(len(line) - 1, int), 1.0, 0.0, 180)
                exact = round_body.solved_fields(body, looks, ghz)
                field, _unknowns = solved_fields(MeshShape(round_mesh(line, 144)), looks, ghz)
                self.assertLess(np.linalg.norm(field - exact), most * np.linalg.norm(exact))

    def test_only_edges_that_turn_outward_have_finer_triangles(self):
        """Not the one in the corner of an L: no current peaks there."""
        side, around = 0.05, 0.5 * np.array([(0, 0), (1, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2), (0, 1)])
        at = lambda corners, z: [(*around[corner], z) for corner in corners]
        ends = [at(corners, z) for z in (0.0, 0.5) for corners in (
            (0, 1, 4), (0, 4, 7), (1, 2, 3), (1, 3, 4), (7, 4, 5), (7, 5, 6))]
        walls = [each for a in range(8) for b in [(a + 1) % 8] for each in (
            at((a, b), 0.0) + at((b,), 0.5), at((a,), 0.0) + at((b, a), 0.5))]
        t = even(skin_of(MeshShape(np.array(ends + walls))), side).triangles

        def heights(edge):
            """Of the triangles with a side on this upright edge, over the wanted side."""
            on = np.linalg.norm(t[..., :2] - edge, axis=2) < 1e-9
            there = on.sum(axis=1) == 2
            return np.linalg.norm(t[there][~on[there]][:, :2] - edge, axis=1) / side

        self.assertLess(heights(around[0]).max(), 0.5)
        self.assertGreater(np.median(heights(around[4])), 0.6)      # its ends lie on edges that turn outward

    def test_a_tube_drawn_with_few_sides_has_finer_triangles_at_its_rims_only(self):
        """Its skin turns by 30 or 22.5 degrees from side to side. Those edges stay, but are no sharp ones."""
        for sides in (12, 16):
            with self.subTest(sides):
                shape = MeshShape(round_mesh(np.array([(0.0, 0.3), (0.1, 0.3), (0.1, -0.3), (0.0, -0.3)]), sides))
                size = Size.of(shape)
                side = size.side(3.0)
                triangles = even(skin_of(shape), side).triangles
                self.assertAlmostEqual(size.triangles(side) / len(triangles), 1.0, delta=0.3)

                def heights(on):
                    """Of the triangles with one side there, over that side, per wanted side."""
                    two = on.sum(axis=1) == 2
                    ends, top = triangles[two][on[two]].reshape(-1, 2, 3), triangles[two][~on[two]]
                    along = ends[:, 1] - ends[:, 0]
                    return np.linalg.norm(np.cross(along, top - ends[:, 0]), axis=1) / np.linalg.norm(along, axis=1) / side

                rim = np.abs(triangles[..., 2]) > 0.3 - 1e-9
                edge = np.hypot(triangles[..., 0], triangles[..., 1]) > 0.1 - 1e-9
                self.assertLess(heights(rim).max(), 0.4)
                self.assertGreater(np.median(heights(edge & ~rim.any(axis=1)[:, None])), 0.6)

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
            self.assertTrue(0.5 < Size.of(shape).triangles(side) / len(faces) < 2.0)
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

    def solve(self, mesh=None, mesh_file="body.stl", **more):
        write_stl(self.dir / "body.stl", box((0.1, 0.3, 0.05)) if mesh is None else mesh)
        given = dict(units="m", output_grim=self.dir / "out.grim", frequencies_ghz=[1.0], full_wave=True,
                     azimuths_deg=[0.0, 40.0, 90.0], elevations_deg=[0.0, 25.0])
        return estimate_body_from_mesh(self.dir / mesh_file, **{**given, **more})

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

    def test_coats_the_body_a_part_of_it_or_its_blocks(self):
        """The same skin gives the same response, whichever way it is described."""
        header, size = "frequency_hz,resistance_ohm,reactance_ohm\n", (0.1, 0.3, 0.05)
        ram, foam = self.dir / "ram.csv", self.dir / "foam.csv"
        ram.write_text(header + "5e8,100,140\n4e9,100,140\n")
        foam.write_text(header + "5e8,300,-60\n4e9,300,-60\n")
        write_exodus(self.dir / "box.exo", (CORNERS - 0.5) * size, [
            (1, "SHELL4", QUADS[[0, 1, 2, 4]]), (2, "SHELL4", QUADS[[3]]), (3, "TRISHELL3", TOP)],
            ["sides", "nose", "roof"])
        write_stl(self.dir / "nose.stl", box(size)[np.isclose(box(size)[:, :, 1].min(axis=1), 0.15)])

        def made(name, words, **more):
            payload = load(self.solve(output_grim=self.dir / f"{name}.grim", **more)["output"])
            record = mesh_estimate.mesh_estimate_record(payload)
            self.assertEqual(mesh_estimate.what_is_counted(record), f"{words}, full wave")
            self.assertTrue(mesh_estimate.estimate_is_unchanged(payload, record))
            return amplitude(payload)[..., [0, 1]]

        blocks = lambda **files: dict(mesh_file="box.exo", block_coatings={
            block: files.get(block) for block in ("sides", "nose", "roof")})
        bare = made("bare", "bare metal")
        whole = made("whole", "metal coated as in ram.csv", coating=ram)
        nose = made("nose", "bare metal, coated as in ram.csv on the area of nose.stl (5% of the skin)",
                    coating=ram, coated_area=self.dir / "nose.stl")
        alike = lambda one, two: np.linalg.norm(one - two) / np.linalg.norm(two)
        self.assertLess(alike(made("one", "metal coated as in ram.csv", **blocks(sides=ram, nose=ram, roof=ram)),
                              whole), 0.02)
        self.assertLess(alike(made("part", "bare metal, coated as in ram.csv on nose (5% of the skin)",
                                   **blocks(nose=ram)), nose), 0.02)
        self.assertGreater(alike(whole, bare), 0.3)
        self.assertGreater(alike(nose, bare), 0.02)
        two = made("two", "bare metal, coated as in foam.csv on sides and as in ram.csv on nose "
                          "(70% of the skin)", **blocks(sides=foam, nose=ram))
        self.assertGreater(min(alike(two, other) for other in (bare, whole, nose)), 0.1)

    def test_keeps_the_file_when_it_is_canceled_or_refused(self):
        (self.dir / "out.grim").write_text("before")
        begun = lambda: any(each.name == "grim-full-wave" for each in multiprocessing.active_children())
        with self.assertRaises(InterruptedError):
            self.solve(frequencies_ghz=[6.0], cancel_check=begun)
        self.assertFalse(begun())
        for more, said in ((dict(round_body=True), "no round body left for GHOST"),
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
