"""The round body in a mesh: how it is found, and how GHOST's solution takes the place of the estimate."""
import threading
import unittest
from unittest import mock

import numpy as np
from scipy.spatial import Delaunay
from scipy.spatial.transform import Rotation

from GRIM_Backend.geometry.frames import CAD2AXIS
from GRIM_Backend.po.calculation import mesh_estimate, round_body
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape, estimate_body_from_mesh
from GRIM_Backend.po.calculation.round_body import RoundBody, find_round_body, solved_fields
from GRIM_Backend.tests import test_assembly_features as shared
from GRIM_Backend.tests.test_assembly_features import amplitude, box, load, write_stl
from GRIM_Backend.tests.test_assembly_mesh import prism, round_mesh, toward
from GRIM_Backend.tests.test_assembly_surface_files import write_exodus
from ghost_backend.assembly import fields
from ghost_backend.assembly.line_expansion import C0
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor

# A nose, a tube and a flat base, (radius, height) from the top down, in meters.
NOSE = [(0.05 * np.sin(turn), 0.15 + 0.15 * np.cos(turn)) for turn in np.linspace(0.0, np.pi / 2.0, 13)]
OUTLINE = np.array([*NOSE, (0.05, -0.2), (0.0, -0.2)])
OUTLINE[0, 0] = 0.0


def fins(count=4, height=0.05, thick=0.003):
    """Closed plates that stand on the tube, near its base; the mesh of the body goes on below them."""
    plate = box((1.0, 1.0, 1.0)) * [height, thick, 0.06] + [0.048 + 0.5 * height, 0.0, -0.16]
    return np.concatenate([plate @ Rotation.from_euler("z", 90.0 * turn, degrees=True).as_matrix().T
                           for turn in range(count)])


def grown(profile, sides, row, every, height):
    """``round_mesh`` with every ``every``th facet of one row pulled out: fins that are one solid with it."""
    mesh, radii, heights = round_mesh(profile, sides), *np.asarray(profile, float)[row:row + 2].T
    turn = np.arctan2(mesh[..., 1].mean(axis=1), mesh[..., 0].mean(axis=1)) % (2.0 * np.pi)
    facet = np.floor(turn / (2.0 * np.pi) * sides).astype(int)
    pulled = (facet % every == 0) & np.isclose(mesh[..., 2].max(axis=1), heights[0]) & np.isclose(
        mesh[..., 2].min(axis=1), heights[1])
    parts = [mesh[~pulled]]
    for first in 2.0 * np.pi / sides * np.unique(facet[pulled]):
        second = first + 2.0 * np.pi / sides
        root = np.array([[radius * np.cos(at), radius * np.sin(at), up] for radius, up, at in (
            (radii[0], heights[0], first), (radii[1], heights[1], first),
            (radii[1], heights[1], second), (radii[0], heights[0], second))])
        tip = root + height * np.array([np.cos(0.5 * (first + second)), np.sin(0.5 * (first + second)), 0.0])
        parts.append(tip[[[0, 1, 2], [0, 2, 3]]])
        for one in range(4):
            other = (one + 1) % 4
            parts.append(np.array([[root[one], root[other], tip[other]], [root[one], tip[other], tip[one]]]))
    return np.concatenate(parts)


def irregular_tube(sides, seed=1, length=0.5, radius=0.05):
    """A tube with flat ends, its middle at 0, of irregular triangles as most meshers make them."""
    step, draw = 2.0 * np.pi / sides, np.random.default_rng(seed)
    rows = round(length / (radius * step))
    row, at = np.divmod(np.arange(sides * (rows + 1)), sides)
    moved = draw.uniform(-0.35, 0.35, (2, len(row))) * ((row > 0) & (row < rows))
    turn, up = (at + 0.5 * (row % 2) + moved[0]) * step, ((row + moved[1]) / rows - 0.5) * length
    # Around the tube the points go on as they begin.
    plane = Delaunay(np.concatenate([np.stack([turn + lap, up / radius], axis=1)
                                     for lap in (-2.0 * np.pi, 0.0, 2.0 * np.pi)]))
    middle = plane.points[plane.simplices][..., 0].mean(axis=1)
    points = np.stack([radius * np.cos(turn), radius * np.sin(turn), up], axis=1)
    mesh = points[plane.simplices[(middle >= 0.0) & (middle < 2.0 * np.pi)] % len(points)]
    inward = np.einsum("ij,ij->i", np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])[:, :2],
                       mesh.mean(axis=1)[:, :2]) < 0.0
    mesh[inward] = mesh[inward, ::-1]
    return np.concatenate([mesh, *(
        np.stack([np.broadcast_to(ring.mean(axis=0), ring.shape), ring, np.roll(ring, 1, axis=0)], axis=1)
        for ring in (points[:sides], points[-sides:][::-1]))])


def by_hand(axis=(0.0, 0.0, 1.0), foot=(0.0, 0.0, 0.0), skin=0):
    return RoundBody(np.array(axis, float), np.array(foot, float), OUTLINE,
                     np.broadcast_to(skin, len(OUTLINE) - 1), 1.0, 0.0, 180)


def dyads(directions, found):
    """(F_vv, F_hh, F_vh) as matrices that do not depend on what V and H are."""
    basis = np.stack(fields._pol_unit_vectors(directions), axis=1)
    parts = found[:, 0]
    matrix = np.stack([np.stack([parts[:, 0], parts[:, 2]], 1), np.stack([parts[:, 2], parts[:, 1]], 1)], 1)
    return np.einsum("nai,nab,nbj->nij", basis, matrix, basis)


class Finding(unittest.TestCase):
    """The outline of the body in a mesh with fins."""

    def test_the_outline_between_the_fins(self):
        mesh = np.concatenate([round_mesh(OUTLINE, 48), fins()])
        turned = Rotation.from_euler("xyz", (20.0, 35.0, 10.0), degrees=True).as_matrix()
        for name, triangles, axis, foot in (
                ("as it is", mesh, np.array([0.0, 0.0, 1.0]), np.zeros(3)),
                ("lying", mesh @ CAD2AXIS, np.array([0.0, 1.0, 0.0]), np.zeros(3)),
                ("aside", mesh + [0.3, -0.2, 0.7], np.array([0.0, 0.0, 1.0]), np.array([0.3, -0.2, 0.0])),
                ("tilted", mesh @ turned.T, turned[:, 2], np.zeros(3)),
                ("in millimeters", 1000.0 * mesh, np.array([0.0, 0.0, 1.0]), np.zeros(3))):
            with self.subTest(name):
                size = np.ptp(triangles.reshape(-1, 3), axis=0).max()
                body = find_round_body(triangles)
                np.testing.assert_allclose(body.axis, axis, atol=2e-4)
                np.testing.assert_allclose(body.foot, foot, atol=1e-4 * size)
                scale = 1000.0 if "milli" in name else 1.0
                line = body.outline / scale - [0.0, 0.7 if name == "aside" else 0.0]
                for radius, height in OUTLINE[:-2]:
                    self.assertLess(abs(np.interp(-height, -line[:, 1], line[:, 0]) - radius), 2e-4)
                np.testing.assert_allclose(line[-1], (0.0, -0.2), atol=2e-4)
                self.assertGreater(body.shown, 0.98)

    def test_several_solids_are_one_body(self):
        """As a CAD assembly draws them: the outline goes around them all, or they are refused."""
        line = OUTLINE.tolist()
        nose, tube = [*line[:13], [0.0, 0.15]], [[0.0, 0.15], *line[12:]]
        shoulder = [*line[:13], [0.045, 0.15], [0.045, 0.1], [0.0, 0.1]]
        bored = lambda play: [[0.0, 0.1 - play], [0.045 + play, 0.1 - play], [0.045 + play, 0.15], *line[12:]]
        hollow = [[0.05, 0.15], [0.05, -0.15], [0.045, -0.15], [0.045, 0.15], [0.05, 0.15]]
        tail = [[0.0, -0.1], [0.045, -0.1], [0.045, -0.15], [0.05, -0.15], [0.05, -0.2], [0.0, -0.2]]
        moved = lambda mesh, up: mesh + [0.0, 0.0, up]
        one = find_round_body(round_mesh(OUTLINE, 48))
        self.assertEqual(len(one.drawn), 0)
        for name, parts in (
                ("flat faces with other triangles", [round_mesh(nose, 48), round_mesh(tube, 40)]),
                ("shoulder", [round_mesh(shoulder, 48), round_mesh(bored(0.0), 40)]),
                ("shoulder with play", [round_mesh(shoulder, 48), round_mesh(bored(2e-4), 40)]),
                ("pushed in", [moved(round_mesh(nose, 48), -5e-4), round_mesh(tube, 40)]),
                # The same triangles around the joint, so the solids have corners in common there.
                ("flat faces with the same triangles", [round_mesh(nose, 48), round_mesh(tube, 48)]),
                ("shoulder with the same triangles", [round_mesh(shoulder, 48), round_mesh(bored(0.0), 48)]),
                ("hollow with the same triangles", [
                    round_mesh(shoulder, 48), round_mesh(hollow, 48), round_mesh(tail, 48)]),
                ("three, one of them open", [round_mesh(shoulder, 48), round_mesh(hollow, 40), round_mesh(tail, 48)])):
            for more in ([], [fins()]):
                with self.subTest(name, fins=bool(more)):
                    body = find_round_body(np.concatenate(parts + more))
                    self.assertGreater(body.shown, 0.98)
                    np.testing.assert_allclose(body.outline[[0, -1]], [[0.0, 0.3], [0.0, -0.2]], atol=6e-4)
                    away, _ = round_body._nearest_piece(OUTLINE / 0.5, round_body._dotted(body.outline / 0.5, 0.01)[0])
                    self.assertLess(away.max(), 2e-3)
                    # What the estimate says for the body is what it says for these solids.
                    np.testing.assert_array_equal(body.drawn, np.arange(sum(map(len, parts))))
        # The mesh reader drops the triangles that two solids have in common, here the ends of the shoulder.
        read = MeshShape(np.concatenate([round_mesh(shoulder, 48), round_mesh(bored(0.0), 48)])).triangles
        body = find_round_body(read)
        self.assertGreater(body.shown, 0.98)
        away, _ = round_body._nearest_piece(OUTLINE / 0.5, round_body._dotted(body.outline / 0.5, 0.01)[0])
        self.assertLess(away.max(), 2e-3)
        self.assertLess(np.linalg.norm(np.diff(body.outline, axis=0), axis=1).sum(), 1.01 * np.linalg.norm(
            np.diff(OUTLINE, axis=0), axis=1).sum())
        whole = round_mesh(OUTLINE, 48)
        for name, parts, longest, whole in (
                # The open skin of a nose and tube is no solid, and the plug at the rear not the body.
                ("open skin", [whole[whole[..., 2].mean(axis=1) > -0.1999], round_mesh(
                    [[0.0, -0.1], [0.045, -0.1], [0.045, -0.2], [0.0, -0.2]], 40)], 0.1, 0.5),
                ("apart", [moved(round_mesh(nose, 48), 0.05), round_mesh(tube, 40)], 0.35, 0.55),
                ("plug in a pipe", [round_mesh([*line[:-1], [0.04, -0.2], [0.04, 0.0], [0.0, 0.0]], 48), round_mesh(
                    [[0.0, -0.05], [0.02, -0.05], [0.02, -0.15], [0.0, -0.15]], 48)], 0.5, 0.5)):
            with self.subTest(name), self.assertRaisesRegex(round_body.PartsApart, "lies? apart") as refused:
                find_round_body(np.concatenate(parts))
            self.assertAlmostEqual(refused.exception.longest, longest, delta=1e-3)
            self.assertAlmostEqual(refused.exception.whole, whole, delta=1e-3)
        # The wall around a closed hollow space is one solid with one outline.
        hole = 0.5 * round_mesh(OUTLINE, 48)[:, ::-1]
        np.testing.assert_array_equal(
            find_round_body(np.concatenate([round_mesh(OUTLINE, 48), hole])).outline, one.outline)

    def test_layers_steps_and_rings(self):
        """Thin layers and small steps are in the outline, a ring wing on its struts is not."""
        line = OUTLINE.tolist()
        nose, tube = line[:13], round_mesh([[0.0, 0.15], *line[12:]], 40)
        ring = lambda inner, outer, low, high: round_mesh(
            [[outer, high], [outer, low], [inner, low], [inner, high], [outer, high]], 48)
        raised = lambda outer, low, high: [
            *nose, [0.05, high], [outer, high], [outer, low], [0.05, low], [0.05, -0.2], [0.0, -0.2]]
        wider = [[0.0504 / 0.05 * radius, height] for radius, height in nose]
        whole = round_mesh(OUTLINE, 48)
        row = np.concatenate([fins() @ Rotation.from_euler("z", turn, degrees=True).as_matrix().T
                              for turn in (0.0, 30.0, 60.0)])
        # Three solids with the same triangles at the joints, and a sleeve over one of these, lying along x.
        # The triangles of the tube go from end to end, and the sleeve covers one of them.
        middle = [[0.0, 0.15], [0.05, 0.15], [0.05, 0.0], [0.045, 0.0], [0.045, -0.05], [0.0, -0.05]]
        rear = [[0.0, -0.05], [0.045, -0.05], [0.045, 0.0], [0.05, 0.0], [0.05, -0.2], [0.0, -0.2]]
        joined = np.concatenate([
            round_mesh([*nose, [0.0, 0.15]], 48), round_mesh(middle, 48), round_mesh(rear, 48),
            ring(0.05, 0.052, -0.05, 0.05)]) @ Rotation.from_euler("y", 90.0, degrees=True).as_matrix().T
        joined = MeshShape(joined.astype(np.float32).astype(float)).triangles
        for name, solids, more, outline in (
                ("layer of 0.05% of the length", [whole, ring(0.05, 0.05025, -0.1, 0.1)], [],
                 raised(0.05025, -0.1, 0.1)),
                ("layer of 0.1% of the length", [whole, ring(0.05, 0.0505, -0.1, 0.1)], [],
                 raised(0.0505, -0.1, 0.1)),
                ("fin can", [whole, ring(0.05, 0.0506, -0.2, -0.1)], [fins()],
                 [*nose, [0.05, -0.1], [0.0506, -0.1], [0.0506, -0.2], [0.0, -0.2]]),
                ("band farther off than it is thick", [whole, ring(0.0506, 0.0509, -0.05, 0.05)], [],
                 [*nose, [0.05, 0.05], [0.0509, 0.05], [0.0509, -0.05], [0.05, -0.05], [0.05, -0.2], [0.0, -0.2]]),
                ("nose wider than the tube", [round_mesh([*wider, [0.0, 0.15]], 48), tube], [], [*wider, *line[12:]]),
                ("sleeve over a joint", [joined], [], raised(0.052, -0.05, 0.05)),
                ("two rows of twelve fins", [whole], [row, row + [0.0, 0.0, 0.2]], line),
                ("ring wing", [whole], [fins(), ring(0.095, 0.098, -0.19, -0.13)], line)):
            with self.subTest(name):
                body = find_round_body(np.concatenate(solids + more))
                self.assertGreater(body.shown, 0.98)
                found, right = body.outline / 0.5, np.array(outline) / 0.5
                for one, other in ((found, right), (right, found)):
                    away, _ = round_body._nearest_piece(one, round_body._dotted(other, 0.01)[0])
                    self.assertLess(away.max(), 3e-4)
                # It never turns back, which GHOST refuses.
                side = np.diff(found, axis=0) / np.linalg.norm(np.diff(found, axis=0), axis=1)[:, None]
                self.assertGreater(np.einsum("ij,ij->i", side[1:], side[:-1]).min(), -0.99)
                drawn = 0 if len(solids) == 1 and name != "sleeve over a joint" else sum(map(len, solids))
                np.testing.assert_array_equal(body.drawn, np.arange(drawn))

    def test_fins_of_one_solid_with_the_tube(self):
        """The outline goes along the tube between them, not out to their tips."""
        rows = [[0.05, -0.05], [0.05, -0.19], [0.05, -0.2], [0.0, -0.2]]
        nose = OUTLINE[:13].tolist()
        for sides, height in ((36, 0.02), (36, 0.06), (48, 0.02), (48, 0.06)):
            split = [round_mesh([*nose, [0.0, 0.15]], sides),
                     grown([[0.0, 0.15], [0.05, 0.15], *rows], sides, 2, sides // 4, height)]
            for name, parts in (("one solid", [grown([*nose, *rows], sides, 13, sides // 4, height)]),
                                ("nose and tube", split)):
                with self.subTest(name, sides=sides, height=height):
                    body = find_round_body(np.concatenate(parts))
                    away, _ = round_body._nearest_piece(OUTLINE / 0.5, round_body._dotted(body.outline / 0.5, 0.01)[0])
                    self.assertLess(away.max(), 1e-3)
                    # The estimate of the body is not that of a solid with fins.
                    self.assertEqual(len(body.drawn), 0)

    def test_solids_that_reach_into_each_other(self):
        """The outline goes over to another solid where it goes into it, and never around one twice."""
        nose, rear = OUTLINE[:13].tolist(), [[0.05, -0.2], [0.0, -0.2]]
        whole = round_mesh(OUTLINE, 48)
        band = lambda deep: [[0.05 - deep, 0.05 + deep], [0.055, 0.045], [0.055, -0.045],
                             [0.05 - deep, -0.05 - deep], [0.05 - deep, 0.05 + deep]]
        shown = [*nose, [0.05, 0.05], [0.055, 0.045], [0.055, -0.045], [0.05, -0.05], *rear]
        cases = [(f"chamfered band {1e3 * deep:g} mm in the tube", [whole, round_mesh(band(deep), 40)], shown)
                 for deep in (1e-6, 1e-5, 1e-4, 1e-3, 5e-3)]
        # Two bands meet at the bottom of a notch, a little inside the tube.
        cases.append(("two bands", [
            whole, round_mesh(band(1e-5), 40), round_mesh(np.array(band(1e-3)) - [0.0, 0.1], 36)], [
                *nose, [0.05, 0.05], [0.055, 0.045], [0.055, -0.045], [0.05, -0.05], [0.055, -0.055],
                [0.055, -0.145], [0.05, -0.15], *rear]))
        # A plate in a tube with a wall thinner than what counts as near, and a ring around both.
        pipe = [[0.05, 0.15], [0.05, -0.2], [0.0494, -0.2], [0.0494, 0.15], [0.05, 0.15]]
        inside = [[0.05, 0.15], [0.04934, 0.15], [0.04934, 0.12], [0.0, 0.12]]
        ring = [[0.05, -0.172], [0.051, -0.177], [0.05, -0.177], [0.05, -0.172]]
        cases.append(("thin wall", [
            round_mesh([*nose[:-1], *inside], 48), round_mesh(pipe, 48),
            round_mesh([[0.0, -0.171], [0.04934, -0.171], [0.04934, -0.176], [0.0, -0.176]], 48),
            round_mesh(ring, 36)], [
                *nose, [0.05, -0.172], [0.051, -0.177], [0.05, -0.177], [0.05, -0.2], [0.0494, -0.2],
                [0.0494, -0.176], [0.0, -0.176]]))
        for name, solids, outline in cases:
            for up in (1.0, -1.0):
                with self.subTest(name, up=up):
                    mesh = np.concatenate(solids) * [1.0, up, up]
                    body = find_round_body(mesh.astype(np.float32).astype(float))
                    found, right = body.outline * [1.0, up] / 0.5, np.array(outline) / 0.5
                    for one, other in ((found, right), (right, found)):
                        away, _ = round_body._nearest_piece(one, round_body._dotted(other, 0.01)[0])
                        self.assertLess(away.max(), 3e-4)
                    long = lambda line: np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
                    self.assertAlmostEqual(long(found), long(right), delta=2e-3)
                    np.testing.assert_array_equal(body.drawn, np.arange(len(mesh)))

    def test_parts_that_are_drawn_too_long(self):
        """The end of one lies inside of the other one, or the rear faces of both lie in one plane."""
        tube, turn = [[0.0, 1.7], [0.1, 1.7], [0.1, 0.0], [0.0, 0.0]], lambda lean: np.tan(np.radians(lean))
        cases = []
        for lean, inside in ((60.0, 0.005), (60.0, 0.04), (45.0, 0.04)):
            end = 1.7 - inside
            cone = [[0.0, end + 0.1 / turn(lean)], [0.1, end], [0.0, end]]
            cut = 0.1 - inside * turn(lean)
            cases.append((f"nose cone of {lean:g} degrees, {1e3 * inside:g} mm", cone, [
                cone[0], [cut, 1.7], *tube[1:]]))
        for lean, inside in ((10.0, 0.012), (20.0, 0.012), (45.0, 0.005)):
            long = 0.04 / turn(lean)
            tail = [[0.0, inside], [0.1, inside], [0.06, inside - long], [0.0, inside - long]]
            cases.append((f"boat tail of {lean:g} degrees, {1e3 * inside:g} mm", tail, [
                *tube[:2], [0.1, 0.0], [0.1 - inside * turn(lean), 0.0], *tail[2:]]))
        for lean in (20.0, 45.0):
            for below in (0.0, 0.001):
                flare = [[0.0, 0.2], [0.1, 0.2], [0.1 + (0.2 + below) * turn(lean), -below], [0.0, -below]]
                cases.append((f"flare of {lean:g} degrees, {1e3 * below:g} mm longer", flare, [*tube[:2], *flare[1:]]))
        for name, part, outline in cases:
            for precision in (np.float64, np.float32):
                with self.subTest(name, precision=precision.__name__):
                    mesh = np.concatenate([round_mesh(tube, 72), round_mesh(part, 72)])
                    body = find_round_body(mesh.astype(precision).astype(float))
                    size = np.ptp(np.array(outline)[:, 1])
                    found, right = body.outline / size, np.array(outline) / size
                    for one, other in ((found, right), (right, found)):
                        away, _ = round_body._nearest_piece(one, round_body._dotted(other, 0.01)[0])
                        self.assertLess(away.max(), 3e-4)
                    np.testing.assert_array_equal(body.drawn, np.arange(len(mesh)))

    def test_an_end_a_little_wider_than_the_tube_it_goes_into(self):
        """A boat tail and a nose cone whose wide end shows by less than a millimeter around the tube."""
        lean, radius, tube = np.tan(np.radians(23.0)), 0.088, (0.045, 1.35)
        for wider, inside in ((1e-4, 5e-3), (1e-4, 0.012), (2e-4, 7e-4), (3e-4, 1e-3), (2e-3, 5e-3)):
            tail = [[radius + wider, tube[0] + inside], [radius + wider - (tube[0] + inside) * lean, 0.0]]
            rim = tail[1][0] + tube[0] * lean
            right = [[0.0, tube[1]], [radius, tube[1]], [radius, tail[0][1]], tail[0],
                     [radius, tail[0][1] - wider / lean], [radius, tube[0]], [rim, tube[0]], tail[1], [0.0, 0.0]]
            solids = [[[0.0, tube[1]], [radius, tube[1]], [radius, tube[0]], [0.0, tube[0]]],
                      [[0.0, tail[0][1]], *tail, [0.0, 0.0]]]
            for up in (1.0, -1.0):
                with self.subTest(wider=wider, inside=inside, up=up):
                    mesh = np.concatenate([round_mesh(part, 48) for part in solids]) * [1.0, up, up]
                    found = find_round_body(mesh).outline * [1.0, up]
                    for one, other in ((found, np.array(right)), (np.array(right), found)):
                        away, _ = round_body._nearest_piece(one, round_body._dotted(other, 1e-3)[0])
                        self.assertLess(away.max(), 1e-3 * tube[1])

    def test_what_the_estimate_takes_out_is_what_ghost_adds(self):
        """A flat strip on the skin stays, and a skirt of one solid with its fins is not counted twice."""
        parts = [round_mesh([*OUTLINE[:13], [0.0, 0.15]], 48), round_mesh([[0.0, 0.15], *OUTLINE[12:]], 40)]
        strip = box((1.0, 1.0, 1.0)) * [6e-4, 0.004, 0.25] + [0.0501, 0.0, 0.0]
        body = find_round_body(np.concatenate([*parts, strip]))
        self.assertLess(body.outline[:, 0].max(), 0.0501)
        np.testing.assert_array_equal(body.drawn, np.arange(sum(map(len, parts))))
        skirt = [[0.05, -0.17], [0.054, -0.175], [0.054, -0.18], [0.05, -0.18], [0.05, -0.17]]
        for height, solids in ((0.0, sum(map(len, parts)) + len(round_mesh(skirt, 36))), (0.04, 0)):
            with self.subTest(fins=height):
                ring = grown(skirt, 36, 1, 9, height) if height else round_mesh(skirt, 36)
                body = find_round_body(np.concatenate([*parts, ring]))
                self.assertAlmostEqual(body.outline[:, 0].max(), 0.054, delta=1e-4)
                np.testing.assert_array_equal(body.drawn, np.arange(solids))

    def test_a_body_a_little_beside_an_axis_of_the_mesh(self):
        """Its own axis counts there, and not the one of the mesh beside it."""
        mesh = np.concatenate([round_mesh(OUTLINE, 48), fins()])
        for beside, tilt in ((1e-4, 0.0), (5e-4, 0.0), (1.5e-3, 0.0), (0.0, 0.05), (4e-3, 0.2)):
            turned = Rotation.from_euler("x", tilt, degrees=True).as_matrix()
            place = 0.5 * beside * np.array([0.8, 0.6, 0.0])
            with self.subTest(beside=beside, tilt=tilt):
                body = find_round_body((mesh @ turned.T + place).astype(np.float32).astype(float))
                self.assertGreater(body.shown, 0.98)
                np.testing.assert_allclose(np.cross(body.axis, body.foot - place), 0.0, atol=1e-5)
                np.testing.assert_allclose(body.axis, turned[:, 2], atol=1e-5)
                away, _ = round_body._nearest_piece(body.outline, OUTLINE)
                self.assertLess(away.max(), 3e-4)

    def test_the_axis_of_a_turned_mesh(self):
        """It is exact, however the flat faces are cut into triangles, and also with fins of one solid with it."""
        def cylinder(radius, height, sides):
            return round_mesh([[0.0, height], [radius, height], [radius, 0.0], [0.0, 0.0]], sides)

        rows = [*OUTLINE[:13].tolist(), [0.05, -0.05], [0.05, -0.19], [0.05, -0.2], [0.0, -0.2]]
        shapes = [("short", cylinder(0.05, 0.12, 16)), ("shorter", cylinder(0.05, 0.09, 16)),
                  ("longer", cylinder(0.05, 0.15, 24)), ("three fins", grown(rows, 48, 13, 16, 0.06)),
                  ("one fin", grown(rows, 24, 13, 24, 0.06))]
        for number, (name, mesh) in enumerate(4 * shapes):
            turned = Rotation.random(random_state=number).as_matrix()
            moved = np.array([0.1, -0.2, 0.05]) * (number % 3)
            with self.subTest(name, number=number):
                # As in an STL file, in single precision.
                body = find_round_body((mesh @ turned.T + moved).astype(np.float32).astype(float))
                self.assertIsNotNone(body)
                self.assertLess(np.linalg.norm(np.cross(body.axis, turned[:, 2])), 2e-5)
                self.assertLess(np.linalg.norm(np.cross(moved - body.foot, body.axis)), 2e-6)
                self.assertAlmostEqual(body.outline[:, 0].max(), 0.05, delta=2e-6)

    def test_large_fins_on_a_fine_mesh(self):
        """The search looks at a part of a fine mesh only. Fins of a few large triangles count no more by that,
        also where they stand on one side only."""
        rows = [*NOSE, *((0.05, height) for height in np.linspace(0.15, -0.2, 30)[1:]), (0.0, -0.2)]
        tube = round_mesh(rows, 96)
        for number, (count, height) in enumerate(
                ((1, 0.1), (1, 0.1), (2, 0.08), (3, 0.1), (4, 0.05), (4, 0.1), (4, 0.15))):
            turned = Rotation.random(random_state=number).as_matrix()
            mesh = (np.concatenate([tube, fins(count, height)]) @ turned.T).astype(np.float32).astype(float)
            with self.subTest(count=count, height=height), mock.patch.object(round_body, "_MOST_TRIED", 500):
                body = find_round_body(mesh)
                self.assertIsNotNone(body)
                self.assertGreater(body.shown, 0.98)
                self.assertLess(np.linalg.norm(np.cross(body.axis, turned[:, 2])), 1e-4)
                # The axis can point to either end.
                along = np.sign(body.axis @ turned[:, 2])
                away, _ = round_body._nearest_piece(body.outline * [1.0, along], OUTLINE)
                self.assertLess(away.max(), 3e-4)

    def test_a_wing_larger_than_the_body(self):
        """One straight or swept wing has more skin than the body, faces two ways only, and can carry a round pod."""
        tube, pod = round_mesh(OUTLINE, 48), 0.4 * round_mesh(OUTLINE, 24) + [0.15, -0.03, 0.0]
        for number, (half, chord, height, sweep, parts) in enumerate((
                (0.25, 0.08, 0.0, 0.0, [tube]), (0.4, 0.08, 0.045, 0.0, [tube]), (0.35, 0.25, 0.0, 0.2, [tube]),
                (0.4, 0.3, -0.03, 0.4, [tube]), (0.3, 0.1, 0.0, 0.3, [tube, pod]), (0.4, 0.25, 0.0, 0.0, [pod, tube]))):
            # Each half is a wedge, thick at the rear.
            one = box((1.0, 1.0, 1.0)) * [half, 0.014, chord] + [0.5 * half, 0.0, 0.0]
            one[..., 1] *= 0.55 - 0.9 * one[..., 2] / chord
            one += [0.0, height, -0.05]
            one[..., 2] -= sweep * one[..., 0]
            mesh = np.concatenate([*parts, one, (one * [-1.0, 1.0, 1.0])[:, ::-1]])
            for name, turned in (("as it is", np.eye(3)), ("turned", Rotation.random(random_state=number).as_matrix())):
                with self.subTest(half=half, chord=chord, height=height, solids=len(parts) + 2, name=name):
                    body = find_round_body((mesh @ turned.T).astype(np.float32).astype(float))
                    self.assertIsNotNone(body)
                    self.assertGreater(body.shown, 0.98)
                    self.assertLess(np.linalg.norm(np.cross(body.axis, turned[:, 2])), 1e-4)
                    self.assertLess(np.linalg.norm(np.cross(body.foot, turned[:, 2])), 1e-4)
                    self.assertAlmostEqual(body.outline[:, 0].max(), 0.05, delta=1e-4)
                    self.assertAlmostEqual(np.ptp(body.outline[:, 1]), 0.5, delta=1e-4)

    def test_other_shapes_have_none(self):
        rng = np.random.default_rng(3)
        ribbon = round_mesh(OUTLINE, 48) * [1.6, 1.0, 1.0]
        for name, triangles in (("box", box()), ("flat", ribbon), ("one triangle", box()[:1]),
                                ("disk", round_mesh([[0.0, 0.0], [0.05, 0.0], [0.0, 0.0]], 48)),
                                ("no shape", rng.uniform(size=(300, 3, 3)))):
            with self.subTest(name):
                self.assertIsNone(find_round_body(triangles))
        with self.assertRaises(InterruptedError):
            find_round_body(round_mesh(OUTLINE, 48), cancel_check=lambda: True)

    def test_the_skin_along_the_outline(self):
        mesh = round_mesh(OUTLINE, 48)
        nose = (mesh[..., 2].min(axis=1) > 0.149).astype(int)
        body = find_round_body(mesh, nose)
        middle = 0.5 * (body.outline[1:, 1] + body.outline[:-1, 1])
        np.testing.assert_array_equal(body.skin, middle > 0.15)
        self.assertEqual(body.mixed, 0.0)
        half = (mesh[..., 0].mean(axis=1) > 0.0).astype(int)
        self.assertAlmostEqual(find_round_body(mesh, half).mixed, 0.5, delta=0.03)
        # A thin layer around the tube with a coating of its own hides the bare skin below it.
        for thick in (3e-4, 1e-3):
            layer = round_mesh([[0.05 + thick, 0.1], [0.05 + thick, -0.1], [0.05, -0.1], [0.05, 0.1],
                                [0.05 + thick, 0.1]], 48)
            body = find_round_body(np.concatenate([mesh, layer]), np.repeat([0, 1], [len(mesh), len(layer)]))
            self.assertLess(body.mixed, 1e-3)
            middle = 0.5 * (body.outline[1:, 1] + body.outline[:-1, 1])
            long = np.abs(np.diff(body.outline[:, 1])) > 0.01
            np.testing.assert_array_equal(body.skin[long], np.abs(middle[long]) < 0.1)

    def test_a_mesh_of_the_body_alone(self):
        """It has the sides of the mesh that it comes from, so the estimate of both is the same."""
        mesh = round_mesh(OUTLINE, 48)
        body = find_round_body(np.concatenate([mesh, fins()]))
        self.assertEqual(body.sides, 48)
        looks = toward([0.0, 25.0, 60.0, 90.0, 140.0, 180.0], 15.0)
        again, skin = round_body.mesh_of(body, 1e-5)
        self.assertEqual(len(again), len(skin))
        one, other = (MeshBody(MeshShape(each)).fields(looks, [4.0]) for each in (mesh, again))
        self.assertLess(np.abs(one - other).max(), 0.01 * np.abs(one).max())


class Edges(unittest.TestCase):
    """Which edges of the estimate count beside GHOST's solution."""

    def taken_and_kept(self, mesh, skin=None):
        """The edges of this mesh, and those of them that the body has."""
        shape = MeshShape(mesh, skin=skin)
        edges = MeshBody(shape, bounces=1).edges_at([5.0])
        body = find_round_body(shape.triangles, shape.skin)
        return edges, mesh_estimate._real_edges(edges, body, shape.triangles)

    def test_irregular_triangles_make_none(self):
        turned = Rotation.from_euler("xyz", (20.0, 35.0, 10.0), degrees=True).as_matrix()
        for sides in (24, 32):
            with self.subTest(sides):
                taken, kept = self.taken_and_kept(irregular_tube(sides) @ turned.T + [0.3, -0.2, 0.1])
                self.assertGreater(len(taken.length), 3 * sides)
                self.assertEqual(len(kept.length), 2 * sides)               # the rims of both ends
                np.testing.assert_allclose(np.abs((kept.middle - [0.3, -0.2, 0.1]) @ turned[:, 2]), 0.25, atol=1e-9)
        # Triangles get narrow where the body does, and lean more. What stays runs around the axis.
        for sides, seed in ((24, 3), (32, 1)):
            with self.subTest("nose", sides=sides):
                body = irregular_tube(sides, seed)
                body[..., :2] *= 0.5 + 0.5 * np.sqrt(1.0 - np.clip(body[..., 2:] / 0.25, 0.0, 1.0) ** 2)
                taken, kept = ((np.abs(edges.along[:, 2]) > 0.32).sum() for edges in self.taken_and_kept(body))
                self.assertGreater(taken, 50)
                self.assertEqual(kept, 0)

    def test_those_that_the_body_has_stay(self):
        tube = irregular_tube(24)
        # A strap along the tube, so thin that its top lies as near to the outline as the skin does.
        strap = box((1.0, 1.0, 1.0)) * [0.002, 0.016, 0.3] + [0.0495, 0.0, 0.0]
        kept = self.taken_and_kept(np.concatenate([tube, strap]))[1]
        of_it = (kept.face >= len(tube)).any(axis=1) & (np.abs(kept.along[:, 2]) > 0.99)
        self.assertAlmostEqual(kept.length[of_it].sum(), 4.0 * 0.3, places=6)
        # A real flat, in two long triangles as a CAD export has it, and with narrow ones along its edges, which
        # lie as near to the outline as the skin does.
        around = np.linspace(np.pi / 6.0, 11.0 * np.pi / 6.0, 49)
        line = 0.05 * np.stack([np.cos(around), np.sin(around)], axis=1)
        for name, more in (("long", []), ("narrow", [line[-1] + [0.0, 0.001], line[0] - [0.0, 0.001]])):
            with self.subTest(name):
                taken, kept = (edges.length[np.abs(edges.along[:, 0]) > 0.99].sum() for edges in self.taken_and_kept(
                    prism(np.array([*line, *more]), -0.25, 0.25)))
                self.assertAlmostEqual(taken, 1.0, places=6)
                self.assertEqual(kept, taken)
        # Where a coating ends, on no straight line.
        taken, kept = ((edges.skins[:, 0] != edges.skins[:, 1]).sum() for edges in self.taken_and_kept(
            tube, (tube[..., 2].mean(axis=1) > 0.05).astype(int)))
        self.assertGreater(taken, 24)
        self.assertEqual(kept, taken)


    def test_a_plate_through_a_pointed_tip_is_no_skin(self):
        """There the skin turns a lot from corner to corner, so that alone would let any triangle pass."""
        body = by_hand()._replace(outline=np.array([(0.0, 0.3), (0.05, 0.1), (0.05, -0.2), (0.0, -0.2)]),
                                  skin=np.zeros(3, int))
        tip, one, other, beside = np.array([[0.0, 0.0, 0.3], [7e-4, 0.0, 0.2972], [-7e-4, 0.0, 0.2972],
                                            [3.5e-4, 6.06e-4, 0.2972]])
        self.assertEqual(round_body.pieces_of(body, np.array([[tip, other, one], [tip, one, beside]])).tolist(),
                         [False, True])


class Solving(unittest.TestCase):
    """GHOST's field in the frame of the mesh."""

    def test_a_body_that_is_turned_and_moved(self):
        """The field turns with the body, and its phase follows the place."""
        looks = toward([10.0, 50.0, 90.0, 90.0, 130.0], [0.0, 70.0, 20.0, 200.0, 310.0])
        own = dyads(looks, solved_fields(by_hand(), looks, [2.0]))
        turned = Rotation.from_euler("xyz", (70.0, 25.0, 40.0), degrees=True).as_matrix()
        foot = np.array([0.4, -0.3, 0.2])
        moved = looks @ turned.T
        found = dyads(moved, solved_fields(by_hand(turned[:, 2], foot), moved, [2.0]))
        wanted = np.einsum("ij,njk,lk->nil", turned, own, turned) * np.exp(
            2j * (2.0 * np.pi * 2e9 / C0) * (moved @ foot))[:, None, None]
        np.testing.assert_allclose(found, wanted, atol=1e-6 * np.abs(wanted).max())

    def test_the_same_phase_and_level_as_the_estimate(self):
        """Broadside the skin alone decides, and both agree there; so one may take the other's place."""
        axis, foot = np.array([0.0, 1.0, 0.0]), np.array([0.1, 0.0, -0.2])
        body = by_hand(axis, foot)
        looks = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.6, 0.0, -0.8]])
        mesh, _skin = round_body.mesh_of(body, 1e-5)
        exact = solved_fields(body, looks, [6.0])[:, 0]
        estimate = MeshBody(MeshShape(mesh)).fields(looks, [6.0])[:, 0]
        for channel in (0, 1):
            np.testing.assert_allclose(estimate[:, channel] / exact[:, channel], 1.0, atol=0.2)
        self.assertLess(np.abs(exact[:, 2]).max(), 1e-3 * np.abs(exact).max())

    def test_many_angles_come_from_a_few(self):
        """GHOST solves no more angles than the size of the body needs."""
        body, looks = by_hand(), toward(np.linspace(0.0, 180.0, 1441))
        asked = []

        def solve(*args, **options):
            asked.append(len(args[2]))
            return solve_monostatic_rcs_bor(*args, **options)

        with mock.patch("ghost_backend.bor.dispatch.solve_monostatic_rcs_bor", solve):
            many = solved_fields(body, looks, [3.0])
            some = solved_fields(body, looks[7::48], [3.0])
        self.assertEqual(asked[1], 30)
        self.assertLess(asked[0], 100)
        np.testing.assert_allclose(many[7::48], some, atol=1e-5 * np.abs(many).max())

    def test_the_tube_of_a_tilted_mesh_is_straight(self):
        """The rounding in a file does not keep GHOST from using what repeats along a tube."""
        turned = Rotation.from_euler("xyz", (20.0, 35.0, 10.0), degrees=True).as_matrix()
        body = find_round_body((round_mesh(OUTLINE, 48) @ turned.T).astype(np.float32).astype(float))
        self.assertGreater(np.ptp(body.outline[np.abs(body.outline[:, 0] - 0.05) < 1e-6, 0]), 0.0)
        drawn, draw = [], round_body._drawing

        def drawing(line, *args):
            drawn.append(line)
            return draw(line, *args)

        with mock.patch.object(round_body, "_drawing", drawing):
            solved_fields(body, turned[:, 2:].T, [1.0])
        line = drawn[0]
        # The nose joins the tube, and keeps its shape.
        self.assertEqual(np.count_nonzero(np.diff(line[:, 0]) == 0.0), 1)
        self.assertAlmostEqual(line[:, 0].max(), 0.05, places=7)
        sloped = np.array([(0.0, 1.0), (0.05, 0.5), (0.0502, 0.0), (0.0504, -0.5), (0.0, -0.5)])
        np.testing.assert_array_equal(round_body._leveled(sloped, 1e-4), sloped)

    def test_the_time_told_is_shorter_for_a_tube(self):
        tube = by_hand()
        bent = tube._replace(outline=np.array([(0.0, 0.3), (0.03, 0.05), (0.05, -0.2), (0.0, -0.2)]))
        self.assertLess(1.5 * round_body.seconds_of(tube, [10.0]), round_body.seconds_of(bent, [10.0]))
        self.assertAlmostEqual(round_body.seconds_of(tube, [2.0, 3.0]), sum(
            round_body.seconds_of(tube, [each]) for each in (2.0, 3.0)))

    def test_can_be_canceled(self):
        begun = threading.Event()
        with self.assertRaises(InterruptedError):
            solved_fields(by_hand(), toward([0.0]), [3.0, 4.0], cancel_check=lambda: True,
                          report=lambda _left: begun.set())
        self.assertFalse(begun.is_set())


class RoundBodyFile(shared.BuildFiles):
    """The written result of a body with fins."""

    LOOKS = dict(frequencies_ghz=[3.0], azimuths_deg=[0.0, 40.0, 85.0, 90.0, 270.0], elevations_deg=[0.0, 20.0])

    def setUp(self):
        super().setUp()
        body = round_mesh(OUTLINE, 48)
        for name, mesh in (("tube", body), ("rocket", np.concatenate([body, fins()]))):
            write_stl(self.dir / f"{name}.stl", mesh @ CAD2AXIS)

    def estimate(self, mesh, **options):
        made = estimate_body_from_mesh(self.dir / f"{mesh}", **{
            **self.LOOKS, "units": "meters", "output_grim": self.dir / "out.grim", **options})
        payload = load(made["output"])
        return amplitude(payload), mesh_estimate.mesh_estimate_record(payload), payload

    def exact(self, segments, ibcs=()):
        """GHOST's VV and HH of the tube, without help of the code that is tested."""
        away = np.array([[np.cos(np.radians(up)) * np.sin(np.radians(around)) for up in (0.0, 20.0)]
                         for around in self.LOOKS["azimuths_deg"]])
        angle = np.degrees(np.arccos(np.clip(away, -1.0, 1.0)))
        each = np.unique(np.round(angle, 6))
        drawing = dict(title="t", segment_count=len(segments), ibcs=list(ibcs), dielectrics=[], segments=[
            dict(name=str(flag), seg_type=2, properties=[2, -20, flag, 0, 0], point_pairs=[
                dict(x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(line, line[1:])])
            for line, flag in segments])
        solved = fields.bodies_from_bor_solver_result(solve_monostatic_rcs_bor(
            drawing, [3.0], each.tolist(), geometry_units="meters"))[3.0]
        at = np.searchsorted(each, np.round(angle, 6))
        return np.stack([solved["amp_vv"][at], solved["amp_hh"][at]], axis=-1)

    def test_ghost_gives_the_body_and_the_estimate_the_fins(self):
        seen = []
        tube, record, payload = self.estimate("tube.stl", round_body=True, progress_callback=(
            lambda done, total, _text: seen.append((done, total))))
        self.assertEqual(seen, sorted(seen))
        self.assertEqual(seen[-1], (100, 100))
        # The nose is at azimuth 90. There VV and HH are those of the plane of the axis only at
        # elevation 0, so the rest is compared as a whole.
        exact = self.exact([(OUTLINE, 0)])
        np.testing.assert_allclose(np.abs(tube[:, 0, 0, 1]), np.abs(exact[:, 0, 0]), rtol=0.02)
        np.testing.assert_allclose(np.abs(tube[:, 0, 0, 0]), np.abs(exact[:, 0, 1]), rtol=0.02)
        whole = (np.abs(tube[..., :2]) ** 2).sum(-1) + 2.0 * np.abs(tube[..., 2]) ** 2
        np.testing.assert_allclose(whole[:, :, 0], (np.abs(exact) ** 2).sum(-1), rtol=0.04)
        # What the fins add is what the estimate says that they add.
        rocket = self.estimate("rocket.stl", round_body=True)[0]
        wanted = self.estimate("rocket.stl")[0] - self.estimate("tube.stl")[0]
        self.assertGreater(np.abs(wanted).max(), 0.1 * np.abs(tube).max())
        np.testing.assert_allclose(rocket - tube, wanted, atol=0.01 * np.abs(tube).max())
        self.assertTrue(record["round_body"])
        self.assertEqual(mesh_estimate.what_is_counted(record),
                         "bare metal, the round body solved by GHOST, all bounces")
        self.assertIn("solved by GHOST", str(payload["history"]))
        self.assertIn("5 dB", record["limits"])
        self.assertTrue(mesh_estimate.estimate_is_unchanged(payload, record))
        self.assertNotIn("round_body", self.estimate("tube.stl")[1])

    def test_irregular_triangles_change_nothing(self):
        """Of one solid the estimate takes out even strips, and of two their own triangles."""
        line = [(0.0, 0.25), (0.05, 0.25), (0.05, -0.25), (0.0, -0.25)]
        half = [irregular_tube(32, seed, length=0.25) + [0.0, 0.0, up] for seed, up in ((1, 0.125), (2, -0.125))]
        looks = dict(self.LOOKS, azimuths_deg=np.arange(0.0, 91.0, 10.0).tolist())
        with mock.patch.object(self, "LOOKS", looks):
            exact = np.abs(self.exact([(line, 0)]))[:, 0, ::-1]
            for name, mesh, most in (("one", irregular_tube(32), 1.0), ("two", np.concatenate(half), 0.5)):
                write_stl(self.dir / f"{name}.stl", mesh @ CAD2AXIS)
                found = np.abs(self.estimate(f"{name}.stl", round_body=True)[0][:, 0, 0, :2])
                with self.subTest(name):
                    self.assertLess(np.abs(20.0 * np.log10(found / exact)).max(), most)

    def test_each_block_with_its_material(self):
        """A coated nose on a metal tube, and what goes not all the way around."""
        table = self.dir / "ram.csv"
        table.write_text("frequency_hz,resistance_ohm,reactance_ohm\n2e9,100,140\n4e9,140,160\n", encoding="utf-8")
        mesh = np.concatenate([round_mesh(OUTLINE, 48), fins()]) @ CAD2AXIS
        points, corner = np.unique(mesh.reshape(-1, 3).round(9), axis=0, return_inverse=True)
        nose, body = mesh[..., 1].min(axis=1) > 0.149, np.arange(len(mesh)) < len(mesh) - len(fins())
        left = ~nose & (mesh[..., 0].mean(axis=1) < 0.0)

        def export(name, **blocks):
            write_exodus(self.dir / name, points, [
                (number, "TRI3", corner.reshape(-1, 3)[which]) for number, which in enumerate(blocks.values(), 1)],
                list(blocks))

        export("rocket.exo", nose=nose, rest=~nose)
        export("tube.exo", nose=nose, rest=~nose & body)
        coated = dict(block_coatings={"nose": str(table), "rest": None})
        rocket, record, _payload = self.estimate("rocket.exo", round_body=True, **coated)
        line = OUTLINE.tolist()
        exact = self.exact([(line[:13], 1), (line[12:], 0)], [["1", "constant", "120.0", "150.0", "120.0", "150.0"]])
        added = self.estimate("rocket.exo", **coated)[0] - self.estimate("tube.exo", **coated)[0]
        found = (rocket - added)[:, 0, 0]
        np.testing.assert_allclose(np.abs(found[:, 1]), np.abs(exact[:, 0, 0]), rtol=0.03)
        np.testing.assert_allclose(np.abs(found[:, 0]), np.abs(exact[:, 0, 1]), rtol=0.03)
        self.assertIn("coated as in ram.csv on nose", mesh_estimate.what_is_counted(record))
        export("halves.exo", nose=nose, left=left, right=~nose & ~left)
        with self.assertRaisesRegex(ValueError, "all the way around"):
            self.estimate("halves.exo", round_body=True, block_coatings={
                "nose": None, "left": str(table), "right": None})
        self.estimate("halves.exo", round_body=True, block_coatings=dict.fromkeys(("nose", "left", "right")))

    def test_a_mesh_without_a_round_body_is_refused(self):
        (self.dir / "out.grim").unlink(missing_ok=True)
        with self.assertRaisesRegex(ValueError, "this mesh has none"):
            self.estimate("box.stl", round_body=True)
        begun = []

        def cancel():
            return bool(begun)

        with mock.patch.object(round_body, "solved_fields", side_effect=lambda *args, **options: (
                begun.append(1), solved_fields(*args, **options))[1]), self.assertRaises(InterruptedError):
            self.estimate("rocket.stl", round_body=True, cancel_check=cancel)
        self.assertFalse((self.dir / "out.grim").exists())
