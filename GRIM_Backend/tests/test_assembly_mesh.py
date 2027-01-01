"""The estimate of a body from its mesh, and Assembly with that mesh."""
import itertools
import multiprocessing
from multiprocessing.context import SpawnProcess
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock

import numpy as np
from scipy.spatial.transform import Rotation

from GRIM_Backend.assembly.calculation import workflow
from GRIM_Backend.assembly.model import UNIT_SCALE_M
from GRIM_Backend.geometry.frames import CAD2AXIS, to_axis_frame
from GRIM_Backend.geometry.surface import read_surface_mesh
from GRIM_Backend.po.calculation import coated_skin, estimate_advice, look_workers, mesh_estimate
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape, estimate_body_from_mesh
from GRIM_Backend.po.calculation.ray_view import RayView
from GRIM_Backend.po.calculation.round_body import RoundBody, solved_fields
from GRIM_Backend.po.calculation.small_roundings import Roundings, rungs_of
from GRIM_Backend.tests import test_assembly_features as shared
from GRIM_Backend.tests.test_assembly_features import amplitude, box, load, write_stl
from GRIM_Backend.tests.test_assembly_surface_files import CORNERS, QUADS, TOP, write_exodus
from ghost_backend.assembly import fields
from ghost_backend.assembly.line_expansion import C0
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.assembly.native import phase as native_phase


def slab(x0, x1, chord, thick, sweep=0.0):
    """A closed wing panel of constant chord between two spanwise positions."""
    unit = box((1.0, 1.0, 1.0))
    x = x0 + (x1 - x0) * (unit[..., 0] + 0.5)
    return np.stack([x, unit[..., 1] * chord - sweep * (x - x0), unit[..., 2] * thick], axis=-1)


def prism(outline, start, stop):
    """A closed solid with this (y, z) outline, convex, between two places along x."""
    ends = [np.insert(outline, 0, at, axis=1) for at in (start, stop)]
    after = np.roll(np.arange(len(outline)), -1)
    caps = [np.stack([np.broadcast_to(end[0], (len(outline) - 2, 3)), end[1:-1], end[2:]], 1)
            for end in ends]
    return np.concatenate([np.stack([ends[0], ends[0][after], ends[1][after]], 1),
                           np.stack([ends[0], ends[1][after], ends[1]], 1), caps[0][:, ::-1], caps[1]])


def level(field):
    return 10.0 * np.log10(4.0 * np.pi * np.mean(np.abs(field) ** 2) + 1e-30)


def round_mesh(profile, sides=64):
    """A closed mesh of (radius, axis) points from the front tip to the tail, axis frame."""
    turn = np.linspace(0.0, 2.0 * np.pi, sides + 1)
    turn[-1] = 0.0
    radius, axis = np.asarray(profile, float).T
    ring = np.stack([radius[:, None] * np.cos(turn), radius[:, None] * np.sin(turn),
                     np.repeat(axis[:, None], sides + 1, axis=1)], axis=-1)
    a, b, c, d = ring[:-1, :-1], ring[1:, :-1], ring[1:, 1:], ring[:-1, 1:]
    mesh = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3),
                           np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    area = np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1)
    return mesh[area > 1e-12]


def offset_mesh(profile, sides=40, regular_row=False):
    """The same body with every other ring of corners turned by half a side, as a mesher draws it.

    Its triangles lean from the round skin, those at the rear rim away from the nose. With a
    ``regular_row`` those there are flat strips again, as where a mesher joins two pieces.
    """
    line = [np.array(profile[0], float)]
    for point in np.asarray(profile[1:], float):
        steps = max(1, round(np.linalg.norm(point - line[-1]) / (2.0 * np.pi * max(profile)[0] / sides)))
        line += [line[-1] + (point - line[-1]) * step / steps for step in range(1, steps + 1)]
        line[-1] = point
    radius, axis = np.array(line).T[..., None]
    turned = np.arange(len(line)) + (regular_row and np.cumsum(axis[:, 0] == axis[-1, 0]) > 0)
    turn = 2.0 * np.pi * (np.arange(sides + 1) + 0.5 * (turned % 2)[:, None]) / sides
    ring = np.stack([radius * np.cos(turn), radius * np.sin(turn), axis + 0.0 * turn], axis=-1)
    ring[:, -1] = ring[:, 0]
    parts = []
    for number, one, two in zip(turned, ring, ring[1:]):
        a, b, c, d = one[:-1], one[1:], two[:-1], two[1:]
        parts += ([np.stack([a, c, d], 1), np.stack([a, d, b], 1)] if number % 2 else
                  [np.stack([a, c, b], 1), np.stack([b, c, d], 1)])
    mesh = np.concatenate(parts)
    area = np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1)
    return mesh[area > 1e-12]


def at_a_slant(mesh, degrees, over):
    """A tube along z whose end at z = 0 is cut at a slant. Its corners move along the tube only."""
    share = np.clip(1.0 - mesh[..., 2] / over, 0.0, 1.0) * np.tan(np.radians(degrees))
    return np.stack([mesh[..., 0], mesh[..., 1], mesh[..., 2] + share * mesh[..., 0]], axis=-1)


def swept(outline, span, sweep, rows):
    """A panel with this convex (chord, thickness) outline, swept back in degrees, in so many rows."""
    places = np.linspace(-0.5 * span, 0.5 * span, rows + 1)
    solid = np.concatenate([prism(np.asarray(outline, float), *ends) for ends in zip(places, places[1:])])
    inside = (np.ptp(solid[..., 0], axis=1) < 1e-12) & (np.abs(solid[:, 0, 0]) < 0.5 * span - 1e-9)
    solid = solid[~inside]
    solid[..., 1] -= np.tan(np.radians(sweep)) * solid[..., 0]
    return solid


def with_a_post(outline, post, height, corners=()):
    """A solid with this convex (y, z) outline from x = -0.5 to 0.5, and a post on its upper flat side.

    ``post`` is where that stands, (x, x, z, z). With a height below 0 it is a pocket. The straight sides along
    x go from end to end, or have corners at these places.
    """
    places = [-0.5, *corners, 0.5]
    mesh = np.concatenate([prism(np.asarray(outline[::-1], float), *ends) for ends in zip(places, places[1:])])
    top = mesh[..., 1].max()
    upper = (mesh[..., 1] == top).all(axis=1)
    inside = (np.ptp(mesh[..., 0], axis=1) == 0.0) & (np.abs(mesh[:, 0, 0]) < 0.5)
    back, front = np.unique(mesh[upper][..., 2])
    foot = np.array([[post[one], top, post[two]] for one, two in ((0, 2), (0, 3), (1, 3), (1, 2))])
    sides = [[(-0.5, back), (-0.5, front)], [(place, front) for place in places],
             [(0.5, front), (0.5, back)], [(place, back) for place in places[::-1]]]
    parts = [mesh[~upper & ~inside]]
    for number, side in enumerate(sides):
        one, two = foot[number], foot[(number + 1) % 4]
        side = np.array([[x, top, z] for x, z in side])
        parts += [np.array([[begin, end, two] for begin, end in zip(side, side[1:])] + [[side[0], two, one]])]
        raised = np.array([0.0, height, 0.0])
        parts += [np.array([[one, two, two + raised], [one, two + raised, one + raised]])]
    foot = foot + [0.0, height, 0.0]
    return np.concatenate([*parts, foot[[[0, 1, 2], [0, 2, 3]]]])


def toward(theta, phi=0.0):
    theta, phi = np.radians(theta), np.radians(phi)
    return np.stack(np.broadcast_arrays(np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi),
                                        np.cos(theta)), axis=-1).reshape(-1, 3)


class EstimateFields(unittest.TestCase):
    """The estimate against closed forms and an exactly solved body."""

    def test_flat_plate(self):
        across, along, frequency = 0.5, 0.3, 6.0
        x, y = across / 2.0, along / 2.0
        a, b, c, d = np.array([[-x, -y, 0.1], [x, -y, 0.1], [x, y, 0.1], [-x, y, 0.1]])
        shape = MeshShape(np.array([[a, b, c], [a, c, d]]))
        theta = np.array([0.0, 1.0, 7.0, 20.0, 60.0])
        found = MeshBody(shape).fields(toward(theta), [frequency])[:, 0]
        k = 2.0 * np.pi * frequency * 1e9 / C0
        s, c = np.sin(np.radians(theta)), np.cos(np.radians(theta))
        wanted = (-1j * k / (2.0 * np.pi) * across * along * c * np.exp(2j * k * 0.1 * c)
                  * np.sinc(k * across * s / np.pi))
        np.testing.assert_allclose(found[:, 0], wanted, atol=1e-10)
        np.testing.assert_allclose(found[:, 1], wanted, atol=1e-10)
        # Broadside: 4 pi area^2 / wavelength^2.
        self.assertAlmostEqual(4.0 * np.pi * abs(found[0, 0]) ** 2,
                               4.0 * np.pi * (across * along * frequency * 1e9 / C0) ** 2, places=9)
        self.assertEqual(np.abs(MeshBody(shape).fields(toward([120.0]), [frequency])).max(), 0.0)

    def test_triangle_integral(self):
        rng = np.random.default_rng(4)
        steps = 200
        u, v = np.meshgrid(*[(np.arange(steps) + 0.5) / steps] * 2)
        fold = u + v > 1.0
        u, v = np.where(fold, 1.0 - u, u).ravel(), np.where(fold, 1.0 - v, v).ravel()
        for size in (0.0, 1e-6, 1e-3, 0.3, 8.0):
            corner = rng.uniform(-size, size, (6, 3))
            corner[3, 1] = corner[3, 0]
            corner[4] = corner[4, 0]
            phase = corner[:, :1] + (corner[:, 1:2] - corner[:, :1]) * u + (
                corner[:, 2:] - corner[:, :1]) * v
            np.testing.assert_allclose(mesh_estimate._phase_integral(*corner.T),
                                       np.exp(1j * phase).mean(axis=1), atol=3e-4)

    @unittest.skipUnless(native_phase.available(), "the phase library is for 64-bit Windows and Linux")
    def test_phase_sums_in_the_library_equal_those_in_numpy(self):
        rng, count = np.random.default_rng(5), 1000
        corners = rng.uniform(-2.0, 2.0, (3, count))
        corners[1:] = corners[0] + rng.normal(size=(2, count)) * 10.0 ** rng.uniform(-8.0, 0.0, count)
        # Around the limit below which a series takes over, equal phases, and very large ones.
        corners[1:, :100] = corners[0, :100] + 1e-5 * rng.uniform(-1.02, 1.02, (2, 100))
        corners[1, 100:120], corners[2, 120:140] = corners[0, 100:120], corners[0, 120:140]
        corners[1, 140:160], corners[:, 160:180] = corners[2, 140:160], corners[0, 160:180]
        corners[:, 180:190] *= 1e6
        k = np.array([100.0, 0.0, 700.0, 30.0])
        order = np.argsort(k)
        first = rng.integers(0, 4, count)
        last = np.minimum(first + rng.integers(0, 4, count), 4)
        weight = rng.normal(size=(count, 4, 2, 2)) + 1j * rng.normal(size=(count, 4, 2, 2))
        for used in (slice(None), slice(180), slice(100, 101), slice(0)):
            for own in (weight, weight[:, :1], weight[:, :1, 0, 0].real):
                for some in ((), (order, first[used], last[used])):
                    given = (corners[:, used], k, own[used], None, *some)
                    found = mesh_estimate._phase_sums(*given)
                    with mock.patch.object(native_phase, "ENABLED", False):
                        wanted = mesh_estimate._phase_sums(*given)
                    self.assertEqual(found.shape, (4, *own.shape[2:]))
                    np.testing.assert_allclose(found, wanted, rtol=0.0, atol=1e-12 * count)
        # A few triangles at a time between two looks for a cancellation.
        with mock.patch.object(native_phase, "_AT_ONCE", 1500):
            np.testing.assert_array_equal(native_phase.sums(corners, k, weight), native_phase.sums(
                corners, k, weight, cancel_check=lambda: False))
            asked = []
            with self.assertRaises(InterruptedError):
                native_phase.sums(corners, k, weight, cancel_check=lambda: asked.append(1) or len(asked) > 2)
            self.assertEqual(len(asked), 3)
        with self.assertRaisesRegex(ValueError, "do not fit"):
            native_phase.sums(corners, k, weight[:-1])

    @unittest.skipUnless(native_phase.available(), "the phase library is for 64-bit Windows and Linux")
    def test_a_body_is_the_same_without_the_phase_library(self):
        hollow = round_mesh([(0, 0.35), (0.1, 0.1), (0.1, -0.4), (0.09, -0.4), (0.09, -0.3), (0, -0.3)], 24)
        looks, frequencies = toward([0.0, 60.0, 125.0, 155.0]), [5.0, 2.0, 12.0]
        for name, shape, impedance in (
                ("metal", MeshShape(hollow), None),
                ("coated", MeshShape(hollow, skin=np.ones(len(hollow), int)), np.array([0.3 + 0.2j, 0.8, 0.5j]))):
            with self.subTest(name):
                body = MeshBody(shape)
                found = body.fields(looks, frequencies, impedance=impedance, workers=1)
                with mock.patch.object(native_phase, "ENABLED", False):
                    wanted = body.fields(looks, frequencies, impedance=impedance, workers=1)
                np.testing.assert_allclose(found, wanted, rtol=0.0, atol=1e-12 * np.abs(wanted).max())

    def test_round_body_against_the_exact_solution(self):
        """A cone on a cylinder: the skin from the side, the edges from the front."""
        profile = [(0.0, 0.25), (0.06, 0.1), (0.06, -0.1), (0.0, -0.1)]
        text = "title: b\nsegment: body 2\nproperties: 2 -20 0 0 0\n" + "".join(
            f"{r0} {z0} {r1} {z1}\n" for (r0, z0), (r1, z1) in zip(profile, profile[1:]))
        with shared.tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "body.geo")
            with open(path, "w") as stream:
                stream.write(text)
            snapshot = load_geometry_snapshot(path, {})
        snapshot = snapshot[0] if isinstance(snapshot, tuple) else snapshot
        aspects = np.arange(0.0, 181.0, 3.0)
        solved = solve_monostatic_rcs_bor(snapshot, [6.0], list(aspects), geometry_units="meters")
        exact = np.stack([[complex(row["rcs_amp_real"], row["rcs_amp_imag"])
                           for row in solved["co_solved_samples"][name]] for name in ("VV", "HH")], 1)
        found = MeshBody(MeshShape(round_mesh(profile))).fields(toward(aspects), [6.0])[:, 0]
        self.assertLess(np.abs(found[:, 2]).max(), 1e-3)
        for name, use, within in (
                ("front", aspects <= 30, 3.0), ("front side", (aspects > 30) & (aspects < 75), 0.6),
                ("side", np.abs(aspects - 90) <= 15, 0.5),
                ("rear side", (aspects > 105) & (aspects < 150), 3.0), ("tail", aspects >= 150, 0.3)):
            for channel in (0, 1):
                with self.subTest(name, channel=channel):
                    self.assertAlmostEqual(
                        level(found[use, channel]), level(exact[use, channel]), delta=within)
        # Phase and sign too, or added parts would combine wrongly.
        self.assertLess(level(found[:, :2] - exact) - level(exact), -18.0)

    def test_a_look_along_a_side_is_like_the_looks_beside_it(self):
        """From the very nose the radar looks along the side to the edge at its far end."""
        profile = [(0.0, 0.25), (0.06, 0.1), (0.06, -0.1), (0.0, -0.1)]
        body = round_mesh(profile)
        cone = body[body[:, :, 2].min(axis=1) > 0.09]
        for name, area, impedance in (("metal", None, None), ("coated", None, (120 + 150j) / 376.73),
                                      ("coated nose", cone, (120 + 150j) / 376.73)):
            with self.subTest(name):
                found = MeshBody(MeshShape(body, coated_area=area)).fields(
                    toward([0.0, 0.01, 0.1], 0.2), [6.0], impedance=impedance)[:, 0, :2]
                np.testing.assert_allclose(found, np.broadcast_to(found[:1], found.shape),
                                           atol=0.04 * np.abs(found[0, 0]))
        # Over a flat side it is the mean of a look from above it and one from below.
        looks = toward(90.0, [1e-3, 0.0, -1e-3])
        above, along, below = MeshBody(MeshShape(box((1.0, 0.3, 1.0)))).fields(looks, [3.0])[:, 0, :2]
        np.testing.assert_allclose(along, 0.5 * (above + below), atol=1e-3 * np.abs(along).max())

    def test_a_look_in_the_plane_of_a_wing_is_like_the_looks_beside_it(self):
        """Both faces beside the front edge are equally near there, from the front and from behind. If only one
        of them sees past the body, half of the edge counts, however rounding falls."""
        wing, body = prism(rounded_fin(0.006, 12, 0.25), -0.6, 0.6), box((0.1, 0.5, 0.1)) + [0.0, 0.0, 0.05]
        wing[..., 1] -= 0.2 * wing[..., 0]
        around, up = np.radians([20.0, 40.0, 60.0, 130.0, 150.0]), np.radians([1e-3, 0.0, -1e-3])[:, None]
        looks = np.stack(np.broadcast_arrays(
            np.cos(up) * np.sin(around), np.cos(up) * np.cos(around), np.sin(up)), axis=-1)
        for turn in (np.eye(3), *Rotation.random(3, random_state=1).as_matrix()):
            with self.subTest(turn=turn):
                above, along, below = MeshBody(MeshShape(np.concatenate([wing, body]) @ turn.T), bounces=1).fields(
                    (looks @ turn.T).reshape(-1, 3), [3.0]).reshape(3, 5, 3)
                off = np.abs(along - 0.5 * (above + below)).max(axis=1)
                self.assertLess((off / np.abs(along).max(axis=1)).max(), 2e-3)

    def test_the_rear_rim_in_a_mesh_of_leaning_triangles(self):
        """Near the nose it returns as much as in a mesh of straight strips, and as GHOST has it."""
        profile = [(0.0, 0.5), (0.05, 0.35), (0.05, 0.0), (0.0, 0.0)]
        body, straight = offset_mesh(profile), round_mesh(profile, 40)
        shape = MeshShape(body)
        rim = (np.hypot(*shape.edges.mean(axis=1)[:, :2].T) > 0.049) & (shape.edges[..., 2].max(axis=1) < 1e-9)
        self.assertEqual(np.count_nonzero(rim), 40)
        lean = lambda normals: np.degrees(np.arcsin(np.abs(np.where(
            np.abs(normals[..., 2]) < 0.5, normals[..., 2], 0.0)))).max()
        self.assertGreater(lean(shape.normals[shape.edge_faces[rim]]), 1.0)
        self.assertLess(lean(shape.edge_normals[rim]), 0.02)
        np.testing.assert_allclose(np.degrees(shape.edge_angle[rim]), 270.0, atol=0.02)
        # So does the skin on both sides of the place where a coating ends on the tube.
        ends = MeshShape(body, skin=(body[..., 2].mean(axis=1) > 0.2).astype(int))
        ring = np.abs(ends.edge_angle - np.pi) < 1e-9
        self.assertGreater(lean(ends.normals[ends.edge_faces[ring]]), 1.0)
        self.assertLess(lean(ends.edge_normals[ring]), 0.05)
        looks, lossy = toward(np.arange(0.0, 3.05, 0.1), 20.0), (120 + 150j) / 376.73
        for name, coated in (("metal", 0), ("coated nose", 1)):
            with self.subTest(name):
                exact = solved_fields(
                    RoundBody(np.array([0.0, 0.0, 1.0]), np.zeros(3), np.array(profile),
                              np.array([coated, 0, 0]), 1.0, 0.0, 40),
                    looks, [6.0], impedance=np.array([[0.0], [lossy]]))[:, 0, :2]
                found, joined, wanted = (
                    MeshBody(MeshShape(mesh, skin=coated * (mesh[..., 2].min(axis=1) > 0.349))).fields(
                        looks, [6.0], impedance=lossy)[:, 0, :2]
                    for mesh in (body, offset_mesh(profile, regular_row=True), straight))
                np.testing.assert_allclose(found, wanted, atol=0.1 * np.abs(exact).max())
                np.testing.assert_allclose(joined, wanted, atol=0.1 * np.abs(exact).max())
                np.testing.assert_allclose(level(found), level(exact), atol=3.0)
        # A wall with a rounding beside it does not lean, however its rim is drawn.
        turn = np.radians(np.arange(0.0, 91.0, 9.0))[:, None]
        wall = MeshShape(prism(np.vstack([[[-0.3, -0.3], [0.1, -0.3]], np.hstack(
            [np.cos(turn), np.sin(turn)]) * 0.1, [[-0.3, 0.1]]]), -0.5, 0.5))
        flat = np.abs(wall.normals[wall.edge_faces]).max(axis=2) > 1.0 - 1e-9
        np.testing.assert_allclose(wall.edge_normals[flat], wall.normals[wall.edge_faces][flat], atol=1e-12)

    def test_the_direction_at_a_rim_that_is_cut_at_a_slant(self):
        """The skin turns away from such an edge too, and a corner off it is not over its middle."""
        profile = [(0.0, 0.5), (0.05, 0.35), (0.05, 0.0), (0.0, 0.0)]
        for degrees in (15.0, 45.0):
            for name, mesh, leaning in (("leaning", offset_mesh(profile), True),
                                        ("strips", round_mesh(profile, 40), False)):
                with self.subTest(name, degrees=degrees):
                    shape = MeshShape(at_a_slant(mesh, degrees, 0.3))
                    middle = shape.edges.mean(axis=1)
                    rim = np.hypot(*middle[:, :2].T) > 0.049
                    rim &= np.abs(middle[:, 2] - np.tan(np.radians(degrees)) * middle[:, 0]) < 1e-9
                    self.assertEqual(np.count_nonzero(rim), 40)
                    along = shape.edges[rim, 1] - shape.edges[rim, 0]
                    along /= np.linalg.norm(along, axis=1)[:, None]
                    skin = middle[rim] * [1.0, 1.0, 0.0]
                    skin -= np.einsum("ij,ij->i", skin, along)[:, None] * along
                    skin /= np.linalg.norm(skin, axis=1)[:, None]
                    off = lambda normals: np.degrees(np.arccos(np.clip(np.einsum(
                        "efi,ei->ef", normals, skin).max(axis=1), -1.0, 1.0))).max()
                    flat = off(shape.normals[shape.edge_faces[rim]])
                    self.assertGreater(flat, 1.0) if leaning else self.assertLess(flat, 1e-3)
                    self.assertLess(off(shape.edge_normals[rim]), 0.2 if leaning else 1e-3)

    def test_long_strips_return_what_short_ones_do(self):
        """Both lie in the skin, however far the third corner of a triangle is from its edge."""
        turn = np.radians(np.linspace(-90.0, 90.0, 13))
        rounded = np.vstack([np.stack([0.1 + 0.01 * np.cos(turn), 0.01 * np.sin(turn)], 1),
                             [[-0.1, 0.002], [-0.1, -0.002]]])
        four_faces = [[0.1, 0.0], [0.03, 0.006], [-0.1, 0.0], [0.03, -0.006]]
        angles = np.arange(-30.0, 31.0, 2.0)
        ahead = np.stack([np.sin(np.radians(angles)), np.cos(np.radians(angles)), 0.05 + 0.0 * angles], 1)
        ahead /= np.linalg.norm(ahead, axis=1)[:, None]
        tube = [(0.0, 0.5), (0.05, 0.35), (0.05, 0.3), (0.05, 0.0), (0.0, 0.0)]
        rows = tube[:3] + [(0.05, z) for z in np.linspace(0.3, 0.0, 11)[1:]] + tube[-1:]
        for name, looks, long, short in (
                ("swept wing", ahead, swept(rounded, 0.6, 35.0, 1), swept(rounded, 0.6, 35.0, 10)),
                ("fin of four faces", ahead, swept(four_faces, 0.3, 35.0, 1), swept(four_faces, 0.3, 35.0, 10)),
                ("slanted tube", toward(np.arange(0.0, 31.0), 20.0), *(
                    at_a_slant(round_mesh(profile, 40), 45.0, 0.3) for profile in (tube, rows)))):
            with self.subTest(name):
                one, many = (MeshBody(MeshShape(mesh)).fields(looks, [6.0])[:, 0, :2] for mesh in (long, short))
                np.testing.assert_allclose(one, many, atol=0.02 * np.abs(many).max())

    def test_the_rear_edge_of_a_twisted_or_a_bent_wing_is_no_rounding(self):
        """It bends a little from panel to panel. Each panel keeps the direction of its triangles."""
        flat = swept([[0.1, 0.0], [0.03, 0.006], [-0.1, 0.0], [0.03, -0.006]], 0.6, 35.0, 5)
        turn = np.radians(6.0) * (flat[..., 0] / 0.6 + 0.5)
        chord = flat[..., 1] + np.tan(np.radians(35.0)) * flat[..., 0]
        twisted = flat + np.stack([
            0.0 * turn, chord * (np.cos(turn) - 1.0) - flat[..., 2] * np.sin(turn),
            chord * np.sin(turn) + flat[..., 2] * (np.cos(turn) - 1.0)], axis=-1)
        bent = flat + np.stack([
            0.0 * turn, 0.0 * turn, 0.07 * np.maximum(np.abs(flat[..., 0]) - 0.06, 0.0)], axis=-1)
        for name, wing in (("twisted", twisted), ("bent", bent)):
            with self.subTest(name):
                shape = MeshShape(wing)
                along = np.ptp(shape.edges[..., 0], axis=1) > 1e-6
                self.assertGreaterEqual(np.count_nonzero(along), 10)
                np.testing.assert_allclose(
                    shape.edge_normals[along], shape.normals[shape.edge_faces[along]], atol=1e-9)
                self.assertEqual(shape.edge_rise[along].max(), 0.0)

    def test_as_many_points_are_traced_as_may_be(self):
        """Where there are more pieces of skin than that, near ones that face alike share a point."""
        line = [(0.0, 0.5), *((0.05, height) for height in np.linspace(0.3, -0.5, 80)), (0.0, -0.5)]
        shape = MeshShape(np.concatenate([round_mesh(line, 48), box((0.3, 0.004, 0.1))]))
        for most in (1000, 2500, 6000):
            with self.subTest(most), mock.patch.object(mesh_estimate, "_MAX_TRACED", most):
                body = MeshBody(shape, bounces=1)
                self.assertGreater(len(body._group), most)
                self.assertLessEqual(len(body._traced), most)
                self.assertGreater(len(body._traced), 0.75 * most)

    def test_hidden_faces_and_inner_parts_return_nothing(self):
        looks = toward(np.arange(0.0, 26.0, 5.0), 30.0)
        big = box((1.0, 1.0, 0.2))
        small = box((0.3, 0.3, 0.1))
        alone = MeshBody(MeshShape(big)).fields(looks, [3.0])
        behind = MeshBody(MeshShape(np.concatenate([big, small + [0.0, 0.0, -0.2]]))).fields(looks, [3.0])
        inside = MeshBody(MeshShape(np.concatenate([big, small]))).fields(looks, [3.0])
        front = MeshBody(MeshShape(np.concatenate([big, small + [0.0, 0.0, 0.5]]))).fields(looks, [3.0])
        np.testing.assert_allclose(behind, alone, atol=1e-9)
        np.testing.assert_allclose(inside, alone, atol=1e-9)
        # In front it covers its own size of the big face.
        ahead = MeshBody(MeshShape(small + [0.0, 0.0, 0.5])).fields(looks[:1], [3.0])[0, 0, 0]
        k = 2.0 * np.pi * 3e9 / C0
        hidden = -1j * k / (2.0 * np.pi) * 0.09 * np.exp(0.2j * k)
        self.assertAlmostEqual(abs(front[0, 0, 0] - (alone[0, 0, 0] + ahead - hidden)), 0.0, delta=0.05)

    def test_how_the_mesh_is_written_does_not_matter(self):
        mesh = np.concatenate([box((0.4, 1.0, 0.2)), slab(0.2, 0.6, 0.12, 0.016)])
        looks = toward(np.arange(5.0, 180.0, 25.0), 40.0)
        wanted = MeshBody(MeshShape(mesh)).fields(looks, [3.0])
        mixed = mesh.copy()
        mixed[::3] = mixed[::3, ::-1]
        for name, other in (("inward", mesh[:, ::-1]), ("mixed", mixed),
                            ("doubled", np.concatenate([mesh, mesh[::2]])),
                            ("rounded", mesh.astype(np.float32).astype(float))):
            with self.subTest(name):
                np.testing.assert_allclose(
                    MeshBody(MeshShape(other)).fields(looks, [3.0]), wanted,
                    # Rounding moves which rays just miss an edge.
                    atol=5e-3 if name == "rounded" else 1e-9)
        both = MeshShape(np.concatenate([mesh, mesh[:, ::-1]]))
        self.assertEqual(len(both.triangles), len(mesh))
        np.testing.assert_allclose(MeshBody(both).fields(looks, [3.0]), wanted, atol=1e-9)
        shape = MeshShape(mesh[:-1])
        self.assertEqual((shape.open_part_count, shape.inward_open_parts), (1, 0))
        self.assertEqual(MeshShape(mesh[:-1, ::-1]).inward_open_parts, 1)
        self.assertEqual(MeshShape(mesh[:-1, ::-1], flip_normals=True).inward_open_parts, 0)
        band = np.linspace(0.0, 2.0 * np.pi, 13)[:, None]
        half = 0.5 * band
        middle = np.hstack([np.cos(band), np.sin(band), 0.0 * band])
        out = 0.3 * np.hstack([np.cos(half) * np.cos(band), np.cos(half) * np.sin(band), np.sin(half)])
        left, right = middle - out, middle + out
        left[-1], right[-1] = right[0], left[0]
        moebius = np.concatenate([np.stack([left[:-1], right[:-1], right[1:]], 1),
                                  np.stack([left[:-1], right[1:], left[1:]], 1)])
        with self.assertRaisesRegex(ValueError, "outside of the mesh is unclear"):
            MeshShape(moebius)
        with self.assertRaisesRegex(ValueError, "no triangles"):
            MeshShape(np.zeros((0, 3, 3)))


    def test_triangles_without_height(self):
        """CAD programs write them where a corner lies on another face's side."""
        looks, mesh = toward(np.arange(5.0, 90.0, 7.0), 25.0), box((0.4, 1.0, 0.2))
        wanted = MeshBody(MeshShape(mesh)).fields(looks, [10.0])
        a, b, c = mesh[0]
        for height in (0.0, 1e-7, 1e-5):
            with self.subTest(height):
                middle = 0.5 * (a + b) + [0.0, height, height]
                shape = MeshShape(np.concatenate(
                    [mesh[1:], [[a, middle, c], [middle, b, c], [a, b, middle]]]))
                self.assertEqual(mesh_estimate._shape_warnings(shape, np.array([10.0])), [])
                np.testing.assert_allclose(
                    MeshBody(shape).fields(looks, [10.0]), wanted, atol=1e-3)
        # To the radar a tiny rounding is the sharp edge that it replaces.
        turn = np.radians(np.arange(0.0, 91.0, 15.0))[:, None]
        for radius, edges in ((3e-5, 1), (0.02, 0)):
            arc = np.hstack([np.cos(turn), np.sin(turn)]) * radius - radius
            corners = np.vstack([[[-0.2, 0.0], [-0.2, -0.2], [0.0, -0.2]], arc])
            shape = MeshShape(prism(corners, -0.5, 0.5))
            along = shape.edges[:, 1] - shape.edges[:, 0]
            near = np.hypot(*shape.edges.mean(axis=1)[:, 1:].T) < 0.05
            self.assertEqual(np.count_nonzero(near & (np.abs(along[:, 0]) > 0.9)), edges)

    def test_sheets_drawn_with_both_sides(self):
        """A fin without thickness returns from either side, at any fineness, as a plate does."""
        looks, fields_ = toward(np.arange(5.0, 180.0, 13.0), 70.0), []
        for steps in (1, 5):
            at = np.linspace(0.0, 1.0, steps + 1)
            sheet = np.concatenate([plate((0.3 * x, 0.0, 0.4 * z), (0.3 / steps, 0.0, 0.0),
                                          (0.0, 0.0, 0.4 / steps)) for x in at[:-1] for z in at[:-1]])
            shape = MeshShape(np.concatenate([sheet, sheet[:, ::-1]]))
            self.assertEqual((shape.open_part_count, len(shape.edges)), (0, 4 * steps))
            np.testing.assert_allclose(shape.edge_angle, 2.0 * np.pi)
            fields_.append(MeshBody(shape).fields(np.concatenate([looks, looks * [1, -1, 1]]), [5.0]))
        np.testing.assert_allclose(fields_[0], fields_[1], atol=1e-9)
        ahead, behind = np.split(fields_[0], 2)
        np.testing.assert_allclose(np.abs(ahead), np.abs(behind), atol=1e-9)
        broad = MeshBody(shape).fields(np.array([[0.0, 1.0, 0.0], [0.0, -1.0, 0.0]]), [5.0])
        np.testing.assert_allclose(np.abs(broad[:, 0, 0]), 0.3 * 0.4 * 5e9 / C0, rtol=1e-3)

    def test_the_rims_of_a_sheet_do_not_hang_on_rounding(self):
        sheet = plate((0.0, 0.0, 0.0), (0.3, 0.0, 0.0), (0.0, 0.0, 0.4))
        draw = np.random.default_rng(4)
        for turn in np.linalg.qr(draw.normal(size=(60, 3, 3)))[0]:
            moved = (sheet @ turn + draw.uniform(-5.0, 5.0, 3)) / 0.0254
            shape = MeshShape(np.concatenate([moved, moved[:, ::-1]]) * 0.0254)
            self.assertEqual(len(shape.edges), 4)

    def test_solids_that_share_a_face(self):
        """Each solid draws the face between them, and the estimate is that of both as one."""
        looks = toward(np.arange(5.0, 360.0, 25.0), 70.0)
        whole = box((0.6, 1.0, 0.2))
        half = box((0.3, 1.0, 0.2)) + [0.15, 0.0, 0.0]
        other = (half * [-1.0, 1.0, 1.0])[:, ::-1]
        wanted = MeshBody(MeshShape(whole)).fields(looks, [3.0])
        for name, second in (("right", other), ("inside out", other[:, ::-1])):
            with self.subTest(name):
                shape = MeshShape(np.concatenate([half, second]))
                self.assertEqual((shape.part_count, shape.open_part_count, len(shape.triangles)), (1, 0, 20))
                np.testing.assert_allclose(MeshBody(shape).fields(looks, [3.0]), wanted, atol=1e-9)
        # A wall across a duct ends at its skin in the same way, but it can be seen.
        across = np.isclose(half[..., 1], 0.5).all(axis=1) | np.isclose(half[..., 1], -0.5).all(axis=1)
        front = half[~across] * [1.0, 0.5, 1.0]
        wall = plate((0.0, 0.25, -0.1), (0.3, 0.0, 0.0), (0.0, 0.0, 0.2))
        duct = np.concatenate([front, front + [0.0, 0.5, 0.0], wall, wall[:, ::-1]])
        self.assertEqual(len(MeshShape(duct).triangles), len(duct))

    def test_shallow_edges(self):
        """A crease between flat or straight skin is an edge; the sides of a curve are not."""
        for sides in (16, 24, 96):
            shape = MeshShape(round_mesh([(0.0, 0.25), (0.06, 0.1), (0.06, -0.1), (0.0, -0.1)], sides))
            self.assertEqual(len(shape.edges), 2 * sides)
            self.assertEqual(np.count_nonzero(shape.edge_angle < np.radians(210.0)), sides)
        # A flat disk with a shallow chamfer around it.
        disk = round_mesh([(0.0, 0.05), (0.4, 0.05), (0.5, 0.01), (0.5, -0.05), (0.0, -0.05)], 40)
        self.assertEqual(len(MeshShape(disk).edges), 120)
        along = np.linspace(-1.0, 1.0, 13)
        for sides in (16, 64):
            ogive = round_mesh(np.stack([0.3 * (1.0 - along ** 2), -along], 1), sides)
            self.assertEqual(len(MeshShape(ogive).edges), 0)
        for steps in (8, 12, 30):
            turn = np.linspace(0.0, np.pi, steps + 1)
            ball = round_mesh(np.stack([np.sin(turn), np.cos(turn)], axis=1), 2 * steps)
            self.assertEqual(len(MeshShape(ball).edges), 0)

    def test_what_is_called_too_coarse(self):
        said = lambda profile, sides, ghz=10.0: " ".join(mesh_estimate._shape_warnings(
            MeshShape(round_mesh(profile, sides)), np.array([ghz])))
        barrel = [(0.0, 0.5), (0.06, 0.5), (0.06, -0.5), (0.0, -0.5)]
        for sides in (8, 10, 12):       # one that is not round has edges there, and no more to say
            self.assertIn("Facets that the body really has need none", said(barrel, sides))
        self.assertEqual(said(barrel, 96), "")
        # Cones and creases drawn exactly need no finer mesh.
        self.assertEqual(said([(0.0, 0.5), (0.06, 0.25), (0.06, -0.5), (0.0, -0.5)], 96), "")
        wing = prism([(-0.5, 0.0), (0.0, 0.03), (0.5, 0.0), (0.0, -0.03)], 0.0, 2.0)
        self.assertEqual(MeshShape(wing).coarse_above_ghz(), np.inf)

    def test_up_to_which_frequency_a_mesh_is_fine_enough(self):
        """Its flats may lie 1/250 of a wavelength below the round skin."""
        below = lambda radius, turn: 0.004 * C0 / (radius * (1.0 - np.cos(0.5 * turn))) / 1e9
        tube = lambda sides, *nose: round_mesh([*nose, (0.1, 1.0), (0.1, -1.0), (0.0, -1.0)], sides)
        nose = lambda steps: [(0.1 * np.sin(at), 1.0 + 0.1 * np.cos(at))
                              for at in np.linspace(0.0, 0.5 * np.pi, steps + 1)[:-1]]
        wing = prism(rounded_fin(0.01, 4), 0.0, 1.0)
        bevels = prism([(-0.25, 0.0), (-0.2, 0.0125), (0.2, 0.0125), (0.25, 0.0), (0.2, -0.0125),
                        (-0.2, -0.0125)], 0.0, 1.0)
        octagon = tube(8, (0.0, 1.0))
        for name, mesh, good_to in (
                ("tube", tube(48, (0.0, 1.0)), below(0.1, np.pi / 24)),
                ("round nose drawn coarser than the tube, 4% of it", tube(96, *nose(3)), below(0.1, np.pi / 6)),
                ("round nose drawn as finely", tube(96, *nose(24)), below(0.1, np.pi / 48)),
                ("round front of a flat wing", wing, below(0.01, np.pi / 4)),
                ("the same of a deeper one, less than 1% of the whole skin",
                 prism(rounded_fin(0.01, 4, 2.0), 0.0, 1.0), below(0.01, np.pi / 4)),
                ("a tube that hardly bends from side to side beside it",
                 np.concatenate([tube(720, (0.0, 1.0)), 0.01 * wing + [0.0, 2.0, 0.0]]), below(0.1, np.pi / 360)),
                ("flat bevels", bevels, np.inf),
                ("octagon, which may be a round body", octagon, below(0.1, np.pi / 4)),
                ("octagon with corners inside its sides", in_four(in_four(octagon)), np.inf)):
            with self.subTest(name):
                np.testing.assert_allclose(MeshShape(mesh).coarse_above_ghz(), good_to, rtol=0.03)
        # What is shown is rounded down, so a mesh that is called good to 18 GHz is.
        self.assertEqual([mesh_estimate.two_digits(ghz) for ghz in (0.789, 17.99, 18.0, 344.0, np.inf)],
                         [0.78, 17.0, 18.0, 340.0, np.inf])


def rounded_fin(radius, steps, chord=0.2):
    """The (chord, thickness) outline of a flat fin with a round front in so many steps."""
    turn = np.radians(np.linspace(-90.0, 90.0, steps + 1))
    front = 0.5 * chord - radius + radius * np.cos(turn)
    return np.vstack([[[-0.5 * chord, radius], [-0.5 * chord, -radius]],
                      np.stack([front, radius * np.sin(turn)], axis=1)])


def with_a_fillet(radius, steps, length=0.2):
    """The (radius, axis) outline of a cone on a tube whose rear rim is rounded in so many steps."""
    turn = np.radians(np.linspace(0.0, -90.0, steps + 1))
    rim = np.stack([0.05 - radius + radius * np.cos(turn), radius + radius * np.sin(turn)], axis=1)
    return [(0.0, length + 0.15), (0.05, length), *map(tuple, rim), (0.0, 0.0)]


def with_a_step(corners, rounded=0.0, steps=4):
    """The (radius, axis) outline of a cone on a tube that ends in these square corners, each cut round
    by this radius but the last one."""
    line = [np.array(point) for point in [(0.0, 0.35), (0.05, 0.2), *corners, (0.0, 0.0)]]
    outline = line[:2]
    for before, corner, after in zip(line[1:], line[2:-2], line[3:]):
        back, on = ((point - corner) / np.linalg.norm(point - corner) for point in (before, after))
        turn = np.radians(np.linspace(0.0, 90.0, steps + 1)[:, None])
        outline += [*(corner + rounded * ((1.0 - np.sin(turn)) * back + (1.0 - np.cos(turn)) * on))
                    ] if rounded else [corner]
    return [tuple(point) for point in outline + line[-2:]]


def in_four(mesh):
    """The same skin with each triangle cut into four."""
    middle = 0.5 * (mesh + np.roll(mesh, -1, axis=1))
    return np.concatenate([middle] + [np.stack(
        [mesh[:, corner], middle[:, corner], middle[:, corner - 1]], axis=1) for corner in range(3)])


def turned(mesh, degrees):
    """The same mesh, turned about the axis of a round body."""
    turn = np.radians(degrees)
    return mesh @ np.array([[np.cos(turn), np.sin(turn), 0.0], [-np.sin(turn), np.cos(turn), 0.0], [0.0, 0.0, 1.0]])


class Joints(unittest.TestCase):
    """Bodies put together from solids, as in a CAD assembly, return what one solid does."""

    NOSE = [(0.1 * (1.0 - at ** 2), 1.2 + 0.4 * at) for at in np.linspace(1.0, 0.0, 9)]
    TUBE = [(0.0, 1.2), (0.1, 1.2), (0.1, 0.0), (0.0, 0.0)]
    GHZ = [1.5, 6.0]

    def setUp(self):
        self.looks = toward(np.arange(0.13, 180.0, 2.0))

    def fields(self, *parts, skins=None):
        skin = None if skins is None else np.concatenate(
            [np.broadcast_to(one, len(part)) for one, part in zip(skins, parts)])
        impedance = None if skins is None else np.tile([[0.35 + 0.25j], [0.8 - 0.3j]], len(self.GHZ))
        body = MeshBody(MeshShape(np.concatenate(parts), skin=skin), bounces=1)
        return body.fields(self.looks, self.GHZ, impedance=impedance)[:, :, :2]

    def around(self, height, *parts, skin=None):
        """How long the edges across the axis are that count near this height, at each frequency."""
        edges = MeshBody(MeshShape(np.concatenate(parts), skin=skin), bounces=1).edges_at(np.array(self.GHZ))
        here = (np.abs(edges.middle[:, 2] - height) < 0.01) & (np.abs(edges.along[:, 2]) < 0.1)
        return edges.length[here] @ edges.share[here] @ edges.rungs

    def assert_alike(self, found, wanted, average=0.3, single=3.0, share=0.9):
        """In the average near the nose and the tail, and in most single looks, in dB."""
        for ends in (slice(0, 15), slice(75, 90)):
            mean = [10.0 * np.log10(np.mean(np.abs(each[ends]) ** 2, axis=0)) for each in (found, wanted)]
            np.testing.assert_allclose(*mean, atol=average)
        apart = np.abs(20.0 * np.log10(np.abs(found) / np.abs(wanted)))
        self.assertGreaterEqual(np.mean(apart < single), share)

    def test_a_smooth_joint_is_no_edge(self):
        """However the hidden faces lie: flat on each other, a shoulder with some play, or a pipe."""
        whole = self.fields(round_mesh(self.NOSE + self.TUBE[2:], 36))
        nose, tube = round_mesh(self.NOSE + [(0.0, 1.2)], 36), turned(round_mesh(self.TUBE, 36), 3.0)
        shoulder = round_mesh(self.NOSE + [(0.0959, 1.2), (0.0959, 1.1), (0.0, 1.1)], 36)
        cup = turned(round_mesh([(0.0, 1.1), (0.096, 1.1), (0.096, 1.2)] + self.TUBE[1:], 36), 3.0)
        inner = turned(round_mesh([(0.0, 1.21), (0.098, 1.21), (0.098, 0.0), (0.0, 0.0)], 36), 3.0)
        thin = round_mesh([(0.098, 1.2), (0.1, 1.2), (0.1, 0.0), (0.098, 0.0), (0.098, 1.2)], 36)
        for name, parts in (("flat", (nose, tube)), ("shoulder", (shoulder, cup)), ("pipe", (nose, thin, inner))):
            with self.subTest(name):
                self.assert_alike(self.fields(*parts), whole)

    def test_nearer_to_the_exact_solution(self):
        """The body of two solids, against GHOST's solution for round bodies."""
        line = np.array(self.NOSE + self.TUBE[2:])
        exact = solved_fields(RoundBody(np.array([0.0, 0.0, 1.0]), np.zeros(3), line, np.zeros(len(line) - 1, int),
                                        1.0, 0.0, 36), self.looks, self.GHZ)[:, :, :2]
        found = self.fields(round_mesh(self.NOSE + [(0.0, 1.2)], 36), turned(round_mesh(self.TUBE, 36), 3.0))
        apart = np.abs(20.0 * np.log10(np.abs(found) / np.abs(exact)))
        self.assertLess(np.median(apart), 1.5)              # with an edge at the joint about 2 dB
        self.assertGreater(np.mean(apart < 3.0), 0.7)       # and 62%

    def test_a_flare_behind_the_end_of_a_tube(self):
        """It begins a little inside or outside of the tube's edge. Such a low step is no edge, also where the
        flare leans over it."""
        nose = [(across, along - 0.4) for across, along in self.NOSE] + [(0.1, 0.0)]
        solids = lambda start, lean: ([*nose, (0.0, 0.0)], [
            (0.0, 0.0), (start, 0.0), (start + 0.2 * np.tan(np.radians(lean)), -0.2), (0.0, -0.2)])
        for start, lean in ((0.099, 16.0), (0.099, 30.0), (0.096, 50.0), (0.101, 35.0), (0.102, 60.0)):
            with self.subTest(start=start, lean=lean):
                self.assertLess(self.around(0.0, *(round_mesh(each, 36) for each in solids(start, lean)))[0], 0.01)

        front, rear = solids(0.098, 20.0)
        line = np.array(nose + rear[1:])
        exact = solved_fields(RoundBody(np.array([0.0, 0.0, 1.0]), np.zeros(3), line, np.zeros(len(line) - 1, int),
                                        1.0, 0.0, 36), self.looks, [2.0])[:, 0, :2]
        body = MeshBody(MeshShape(np.concatenate([round_mesh(front, 36), round_mesh(rear, 36)])), bounces=1)
        apart = np.abs(20.0 * np.log10(np.abs(body.fields(self.looks, [2.0])[:, 0, :2]) / np.abs(exact)))
        self.assertLess(np.median(apart), 1.5)              # with an edge at the joint 2.1 dB
        self.assertGreater(np.mean(apart < 3.0), 0.65)      # and 62%

    def test_a_flat_corner_at_a_joint(self):
        """The flat skin turns right where one solid ends and the next one begins."""
        low = [(-0.15, -1.0), (0.15, -1.0), (0.15, 0.0), (-0.15, 0.0)]
        for lean in (32.0, 45.0, 59.0):
            high = 0.05 / np.tan(np.radians(lean))
            top = [(0.15, 0.0), (0.1, high), (-0.1, high), (-0.15, 0.0)]
            wanted = self.around(0.0, prism(np.array(low[:2] + top), 0.0, 0.2))
            np.testing.assert_allclose(wanted, 0.4, atol=1e-6)
            for gap in (0.0, 0.0005):
                with self.subTest(lean=lean, gap=gap):
                    found = self.around(0.0, prism(np.array(low), 0.0, 0.2),
                                        prism(np.array(top[-1:] + top[:-1]) + [0.0, gap], 0.0, 0.2))
                    np.testing.assert_allclose(found, wanted, atol=0.004)

    def test_a_slanted_corner_where_one_solid_is_shifted(self):
        """The joint is cut at 60 degrees, and the upper solid stands half a level off along the cut."""
        rise, high = 0.15 * np.tan(np.radians(60.0)), 0.4
        for below, above in ((20.0, 15.0), (25.0, 10.0), (25.0, 20.0)):
            foot = -0.15 + np.tan(np.radians(below)) * (0.6 - rise)
            low = [(foot, -0.6), (0.15, -0.6), (0.15, rise), (-0.15, -rise)]
            top = [low[3], low[2], (0.15, high), (-0.15 + np.tan(np.radians(above)) * (high + rise), high)]
            for level in (-0.5, 0.0, 0.5):
                with self.subTest(below=below, above=above, level=level):
                    shifted = np.array(top) + level * 2.5e-4 * np.array([0.5, 0.75 ** 0.5])
                    found = self.around(-rise, prism(np.array(low), 0.0, 0.2), prism(shifted, 0.0, 0.2))
                    np.testing.assert_allclose(found, 0.2, atol=0.002)

    def test_solids_that_go_into_each_other(self):
        """The parts are drawn a little too long or short. A corner outside is one whole edge, a flare has none."""
        rim = 2.0 * 72 * 0.1 * np.sin(np.pi / 72)
        for lean in (15.0, 45.0, 60.0, -30.0):
            for inside in (-0.0011, 0.0, 0.0002, 0.0008, 0.003, 0.02):
                end = 1.2 - inside
                cone = [(0.0, end + 0.1 / np.tan(np.radians(lean))), (0.1, end), (0.0, end)] if lean > 0.0 else [
                    (0.0, end + 0.1), (0.1 + 0.1 * np.tan(np.radians(-lean)), end + 0.1), (0.1, end), (0.0, end)]
                with self.subTest(lean=lean, inside=inside):
                    found = self.around(1.2, round_mesh(cone, 72), round_mesh(self.TUBE, 72))
                    np.testing.assert_allclose(found / rim, float(lean > 0.0), atol=0.02)

    def test_two_coatings_where_one_solid_is_a_little_wider(self):
        """By just as much as still counts as level: the seam is one edge, and none of it is lost."""
        level = 2.5e-4 * 2.0
        square = lambda wide, low, high: np.array([(-wide, low), (wide, low), (wide, high), (-wide, high)])
        for more in (0.0, 0.5, 1.0 - 1e-6, 1.0, 1.0 + 1e-6, 1.5):
            for gap in (0.0, 0.001):
                with self.subTest(more=more, gap=gap):
                    parts = [prism(square(0.15 + more * level, -1.0, 0.0), 0.0, 0.2),
                             prism(square(0.15, gap, 1.0), 0.0, 0.2)]
                    skin = np.repeat([0, 1], [len(part) for part in parts])
                    np.testing.assert_allclose(self.around(0.0, *parts, skin=skin), 1.0, atol=0.01)

    def test_joints_close_to_another_edge(self):
        """The inner edge of a thin pipe is not that of the next one, nor are the two sides of a thin disk one."""
        rim, wall, tip = 72 * 0.1 * np.sin(np.pi / 36), 0.098, [*self.NOSE, (0.0, 1.2)]
        pipes = [[(wall, high), (0.1, high), (0.1, low), (wall, low), (wall, high)]
                 for high, low in ((1.2, 0.6), (0.6, 0.0))]
        for lean in (0.0, 0.001):
            pipes[0][3], pipes[1][0], pipes[1][4] = (wall - lean, 0.6), (wall - lean, 0.6), (wall - lean, 0.6)
            with self.subTest("pipes", lean=lean):
                found = self.around(0.6, *(round_mesh(each, 36) for each in [tip, *pipes]))
                np.testing.assert_allclose(found, 0.0, atol=0.01)
        for thick in (0.0006, 0.001, 0.002):
            solid = lambda high, low: round_mesh([(0.0, high), (0.1, high), (0.1, low), (0.0, low)], 36)
            parts = [round_mesh(tip, 36), solid(1.2, 0.6 + thick), turned(solid(0.6 + thick, 0.6), 3.0),
                     solid(0.6, 0.0)]
            with self.subTest("disk", thick=thick):
                skin = np.repeat([0, 0, 1, 2], [len(part) for part in parts])
                np.testing.assert_allclose(self.around(0.6, *parts, skin=skin) / rim, 2.0, atol=0.01)

    def test_an_edge_at_a_joint_stays_one(self):
        """Where the skin turns there, or its coating ends."""
        for name, tip, skins in (("cone", [(0.0, 1.32), (0.1, 1.2)], (0, 0)), ("coated tube", self.NOSE, (0, 1)),
                                 ("two coatings", self.NOSE, (2, 1))):
            whole = round_mesh(tip + self.TUBE[2:], 36)
            wanted = self.fields(whole, skins=[np.where(whole[..., 2].min(axis=1) > 1.2 - 1e-9, *skins)])
            nose = round_mesh(tip + [(0.0, 1.2)], 36)
            for degrees in (0.0, 3.0):
                with self.subTest(name, degrees=degrees):
                    tube = turned(round_mesh(self.TUBE, 36), degrees)
                    # Flat triangles that are turned to each other hide some of the skin beside the joint.
                    self.assert_alike(self.fields(nose, tube, skins=skins), wanted, average=1.0 if degrees else 0.3)

    def test_rims_with_the_same_corners(self):
        """Only the hidden faces have other triangles. Each solid is closed, and they are two."""
        for name, tip, skins in (("smooth", self.NOSE, (0, 1)), ("cone", [(0.0, 1.32), (0.1, 1.2)], (0, 0))):
            whole = round_mesh(tip + self.TUBE[2:], 36)
            wanted = self.fields(whole, skins=[np.where(whole[..., 2].min(axis=1) > 1.2 - 1e-9, *skins)])
            for hidden in ([(0.05, 1.2), (0.0, 1.2)], [(0.096, 1.2), (0.096, 1.1), (0.0, 1.1)]):
                nose = round_mesh(tip + hidden, 36)
                tube = round_mesh((self.TUBE[:1] if len(hidden) == 2 else hidden[::-1]) + self.TUBE[1:], 36)
                with self.subTest(name, hidden=len(hidden)):
                    shape = MeshShape(np.concatenate([nose, tube]))
                    self.assertEqual((shape.part_count, shape.open_part_count), (2, 0))
                    self.assert_alike(self.fields(nose, tube, skins=skins), wanted, 0.01, 0.1, 1.0)

    def test_a_sleeve_keeps_its_edges(self):
        """As in one solid: at 6 GHz a step of 8 mm is one, and at 1.5 GHz it is not."""
        ring = [(0.108, 0.8), (0.108, 0.5)]
        one = round_mesh(self.NOSE + [(0.1, 0.8), *ring, (0.1, 0.5)] + self.TUBE[2:], 36)
        body = round_mesh(self.NOSE + self.TUBE[2:], 36)
        sleeve = turned(round_mesh([(0.1, 0.8), *ring, (0.1, 0.5), (0.1, 0.8)], 36), 3.0)
        self.assert_alike(self.fields(body, sleeve), self.fields(one), average=1.0)

    def test_a_low_step_at_the_rear_corner(self):
        """It has one edge, as in one solid, and each of the two solids half of it."""
        nose, body = self.NOSE, round_mesh(self.NOSE + self.TUBE[2:], 36)
        for deep, high in ((0.0003, 0.008), (0.002, 0.008), (0.004, 0.003), (0.012, 0.004)):
            low, motor = 0.1 - high, [(0.0, 0.0), (0.1 - high, 0.0), (0.1 - high, -deep), (0.0, -deep)]
            ring = [(0.1, 0.2), (0.1 + high, 0.2), (0.1 + high, deep), (0.1, deep), (0.1, 0.2)]
            for name, part, one in (("motor", motor, [(0.1, 0.0), (low, 0.0), *motor[2:]]),
                                    ("ring", ring, ring[:4] + self.TUBE[2:])):
                with self.subTest(name, deep=deep, high=high):
                    self.assert_alike(self.fields(body, round_mesh(part, 36)),
                                      self.fields(round_mesh(nose + one, 36)), average=0.7)

    def test_a_thin_sleeve_that_ends_a_little_before_the_rear(self):
        """However thin it is and wherever it ends there, the rear edge is a whole one."""
        rim = 72 * 0.1 * np.sin(np.pi / 36)
        body = round_mesh(self.NOSE + self.TUBE[2:], 36)
        for thick, ends in ((0.00001, 0.0), (0.0001, 0.0), (0.0003, 0.0002), (0.0003, 0.0004), (0.0004, 0.0003),
                            (0.0002, 0.0008), (0.0006, 0.0002)):
            with self.subTest(thick=thick, ends=ends):
                ring = [(0.1, 0.3), (0.1 + thick, 0.3), (0.1 + thick, ends), (0.1, ends), (0.1, 0.3)]
                np.testing.assert_allclose(self.around(0.0, body, round_mesh(ring, 36)) / rim, 1.0, atol=0.02)

    def test_a_low_step_beside_a_thin_ring(self):
        """The ring has the outer face at the rear there, and not the tube under it."""
        ring = [(0.1, 0.3), (0.101, 0.3), (0.101, 0.0), (0.1, 0.0)]
        motor = [(0.0, 0.0), (0.09, 0.0), (0.09, -0.008), (0.0, -0.008)]
        parts = [round_mesh(each, 36) for each in (self.NOSE + self.TUBE[2:], [*ring, ring[0]], motor)]
        self.assert_alike(self.fields(*parts), self.fields(round_mesh(self.NOSE + ring[:3] + motor[1:], 36)),
                          average=0.5)

    def test_solids_that_touch_all_around(self):
        """A ray through two faces in the same place may meet the one of the next solid first."""
        for name, high, low, flush in (("low ring", 0.002, 0.1, False), ("at a step down", 0.004, 0.094, False),
                                       ("thin layer at the rear", 0.0003, 0.1, True),
                                       ("layer at the rear", 0.0006, 0.1, True)):
            ends = (0.6, 0.0) if flush else (0.8, 0.6)
            ring = [(0.1, ends[0]), (0.1 + high, ends[0]), (0.1 + high, ends[1]), (0.1, ends[1])]
            parts = [[*self.NOSE, (0.0, 1.2)], [(0.0, 1.2), (0.1, 1.2), (0.1, 0.8), (0.0, 0.8)],
                     [(0.0, 0.8), (0.1, 0.8), (0.1, 0.6), (0.0, 0.6)], [(0.0, 0.6), (low, 0.6), (low, 0.0), (0.0, 0.0)],
                     [*ring, ring[0]]]
            one = [*self.NOSE, *ring, *([(0.0, 0.0)] if flush else [(low, 0.6), (low, 0.0), (0.0, 0.0)])]
            if flush:
                one.remove(ring[3])
            with self.subTest(name):
                lengths = []
                for mesh in (np.concatenate([round_mesh(each, 36) for each in parts]), round_mesh(one, 36)):
                    edges = MeshBody(MeshShape(mesh), bounces=1).edges_at(self.GHZ)
                    height = np.round(edges.middle[:, 2] / 0.01)
                    lengths.append([np.where(height == each, edges.length, 0.0) @ edges.share for each in range(121)])
                np.testing.assert_allclose(*lengths, atol=0.01)

    def test_other_frequencies_of_the_run_change_nothing(self):
        """Also where a step is just as high as what counts as one edge."""
        high = 0.1 * rungs_of(np.array([C0 / 1.5e9]))[0].max()
        for off in np.linspace(-1e-4, 1e-4, 9):
            low = 0.1 - (high + off) / np.cos(np.pi / 36)       # from the middle of an edge to the next solid
            solids = [round_mesh(self.NOSE + [(0.0, 1.2)], 36),
                      round_mesh([(0.0, 1.2), (low, 1.2), (low, 0.0), (0.0, 0.0)], 36)]
            body = MeshBody(MeshShape(np.concatenate(solids)), bounces=1)
            alone = body.fields(self.looks, [1.5])[:, 0]
            for others in ([0.4], [0.7, 1.1, 6.0]):
                with self.subTest(off=off, others=others):
                    at = sorted([1.5, *others])
                    np.testing.assert_allclose(body.fields(self.looks, at)[:, at.index(1.5)], alone,
                                               rtol=0.0, atol=1e-9 * np.abs(alone).max())

    def test_other_frequencies_do_not_change_which_edges_meet_at_a_step(self):
        """A tube stands on a plate and over its border. A longer wave finds edges farther in as well."""
        tube = round_mesh([(0.0, 0.2), (0.15, 0.2), (0.15, 0.0), (0.0, 0.0)], 12) + [0.06, 0.02, 0.005]
        body = MeshBody(MeshShape(np.concatenate([box((0.3, 0.3, 0.01)), tube])), bounces=1)
        looks = toward(np.arange(5.0, 180.0, 25.0), 40.0)
        for frequency in (1.8, 2.5):
            with self.subTest(frequency):
                alone = body.fields(looks, [frequency])[:, 0]
                np.testing.assert_allclose(body.fields(looks, [1.0, frequency])[:, 1], alone,
                                           rtol=0.0, atol=1e-9 * np.abs(alone).max())

    def test_a_thin_pipe_on_the_end_of_a_tube(self):
        """However thin its wall is, the rim beside it is an edge or not as in one solid."""
        wide, end, sides = 0.1, 0.2, 12

        def rim(*outlines):
            """How much of the rim of the tube counts, at each frequency."""
            mesh = np.concatenate([round_mesh(outline, sides) for outline in outlines])
            edges = MeshBody(MeshShape(mesh), bounces=1).edges_at(np.array([2.8, 3.4, 4.0]))
            here = (np.abs(edges.middle[:, 2] - end) < 1e-6) & (
                np.linalg.norm(edges.middle[:, :2], axis=1) > (wide - 0.001) * np.cos(np.pi / sides))
            around = 2.0 * sides * wide * np.sin(np.pi / sides)
            return edges.length[here] @ edges.share[here] @ edges.rungs / around

        tube = [(0.0, end), (wide, end), (wide, 0.0), (0.0, 0.0)]
        lid = [(0.0, end), (wide, end), (wide, 0.19), (0.0, 0.19)]
        below = [(0.0, 0.19), (wide, 0.19), *tube[2:]]
        for step, wall, lean, gap in (
                (0.0087, 0.0004, 0.0, 0.0), (0.0087, 0.003, 0.0, 0.0), (0.0087, 0.001, 0.0, 0.0002),
                (0.0074, 0.001, 0.02, 0.0), (0.0074, 0.001, -0.02, 0.0), (0.011, 0.001, 0.0, 0.0),
                (0.00001, 0.00004, 0.0, 0.0)):
            outer = wide - step / np.cos(np.pi / sides)     # from the middle of an edge to the pipe
            top = [(outer - wall + lean, 0.24), (outer + lean, 0.24)]
            wanted = rim([*top, (outer, end), (outer - wall, end), *tube])
            pipe = [*top, (outer, end + gap), (outer - wall, end + gap), top[0]]
            for name, solids in (("on the tube", (tube, pipe)), ("on a lid", (below, lid, pipe))):
                with self.subTest(name, step=step, wall=wall, lean=lean, gap=gap):
                    np.testing.assert_allclose(rim(*solids), wanted, atol=0.01)


class SmallRoundings(unittest.TestCase):
    """A rounding much smaller than the wavelength is an edge, however finely it is drawn."""

    WAVE = 0.1      # m

    def fields(self, mesh, looks, wave=WAVE, **chosen):
        return MeshBody(MeshShape(mesh), **chosen).fields(looks, [C0 / wave / 1e9])[:, 0, :2]

    def test_the_front_of_a_fin_in_any_number_of_steps(self):
        """HH that GHOST's 2-D solver gives for 1 m of the fin, in dBsm, 0 to 60 degrees off its plane."""
        exact = {0.02: [-3.91, -3.93, -3.81, -3.00, -3.90, -0.81, -3.98],
                 0.05: [-2.56, -2.59, -2.52, -1.89, -2.77, -0.11, -3.01],
                 0.10: [-0.78, -0.83, -0.83, -0.40, -1.33, 0.95, -1.86]}
        looks = toward(np.arange(90.0, 29.0, -10.0), 90.0)
        for radius, right in exact.items():
            found = np.stack([self.fields(prism(rounded_fin(radius * self.WAVE, steps), -0.5, 0.5), looks)
                              for steps in (3, 4, 6, 12, 48)])
            with self.subTest(radius):
                np.testing.assert_allclose(10.0 * np.log10(4.0 * np.pi * np.abs(found[..., 1]) ** 2),
                                           np.tile(right, (5, 1)), atol=1.6)
                self.assertLess(np.ptp(np.abs(found), axis=0).max(), 0.12 * np.abs(found).max())

    def test_a_fillet_on_the_rear_rim_against_the_exact_solution(self):
        looks, waves = toward(np.arange(0.0, 9.0, 2.0), 20.0), np.array([0.05, self.WAVE, 0.3])
        for radius, irregular in ((0.001, ((3, 60), (3, 120), (6, 80), (6, 120))),
                                  (0.004, ((3, 60), (6, 80), (6, 120), (12, 80)))):
            exact = np.array(with_a_fillet(radius, 16))
            exact = np.abs(solved_fields(RoundBody(
                np.array([0.0, 0.0, 1.0]), np.zeros(3), exact, np.zeros(len(exact) - 1, int), 1.0, 0.0, 40),
                looks, [C0 / self.WAVE / 1e9])[:, 0, :2])
            found = 20.0 * np.log10(np.stack([np.abs(
                MeshBody(MeshShape(mesh)).fields(looks, C0 / waves / 1e9)[..., :2]) for mesh in (
                *(round_mesh(with_a_fillet(radius, steps), 40) for steps in (2, 3, 6, 12)),
                *(offset_mesh(with_a_fillet(radius, steps), sides) for steps, sides in irregular))]))
            with self.subTest(radius):
                self.assertLess(np.abs(found[:, :-1, 1] - 20.0 * np.log10(exact[:-1])).max(), 2.0)
                # In all these meshes alike, also along the axis, where each ray runs along the skin.
                np.testing.assert_array_less(np.ptp(found, axis=0).max(axis=(0, 2)), [2.2, 1.0, 1.0])

    def test_no_number_of_steps_loses_the_rear_rim_along_the_axis(self):
        """Some bends of the fillet may see the wall beside it and others not, which depends on the wave."""
        waves = 0.004 / np.geomspace(0.05, 0.2, 13)
        found = np.stack([MeshBody(MeshShape(round_mesh(with_a_fillet(0.004, steps), 40)), bounces=1).fields(
            toward([0.0, 1.0], 20.0), C0 / waves / 1e9)[..., :2] for steps in (10, 11, 12, 13, 16, 20, 48)])
        self.assertLess((np.abs(found - found[-1]) / np.abs(found[-1]).mean(axis=1)[:, None]).max(), 0.12)

    def test_a_short_wall_between_a_step_and_the_rear_rim(self):
        """Along the axis each ray runs along that wall. The level doesn't jump there."""
        turn = np.linspace(0.0, np.pi / 2.0, 7)
        for low, long in ((0.004, 0.04), (0.008, 0.04), (0.008, 0.06)):
            rim = np.stack([0.097 - low + 0.003 * np.cos(turn), 0.003 - long - 0.003 * np.sin(turn)], axis=1)
            mesh = round_mesh([(0.0, 0.6), (0.1, 0.3), (0.1, 0.0), (0.1 - low, 0.0), *rim, (0.0, -long)], 36)
            found = MeshBody(MeshShape(mesh), bounces=1).fields(toward([0.0, 0.3], 0.0), [1.0, 1.5])[..., :2]
            with self.subTest(low=low, long=long):
                np.testing.assert_allclose(*20.0 * np.log10(np.abs(found)), atol=0.6)

    def test_a_tiny_fillet_on_a_long_body_does_not_hide_its_own_edge(self):
        """Its strips are too narrow to have a direction. Some have that of the wall and do not bend."""
        looks, length = toward(np.array([0.0, 0.5, 3.0, 9.0]), 20.0), 8.0
        sharp = [(0.0, length + 0.15), (0.05, length), (0.05, 0.0), (0.0, 0.0)]
        found = 20.0 * np.log10(np.abs(np.stack([self.fields(round_mesh(outline, 80), looks, bounces=1)
                                                 for outline in (sharp, *(with_a_fillet(radius, steps, length)
                                                 for radius in (0.0011, 0.002) for steps in (3, 6, 12)))])))
        np.testing.assert_allclose(found[1:], np.tile(found[0], (6, 1, 1)), atol=0.6)

    def test_the_edge_of_a_swept_wing_goes_up_to_its_ends(self):
        """The way across the front edge runs off the wing there, which strips do not show."""
        found = []
        for pieces in (1, 80):
            place = np.linspace(-0.1, 0.1, pieces + 1)
            mesh = np.concatenate([part[(np.ptp(part[:, :, 0], axis=1) > 0.0)
                                        | (np.abs(part[:, :, 0]).min(axis=1) == 0.1)] for part in (
                prism(rounded_fin(0.006, 8), *ends) for ends in zip(place, place[1:]))])
            mesh[:, :, 0] -= 0.7 * mesh[:, :, 1]
            edges, _, _, _ = MeshShape(mesh).roundings.joined([self.WAVE])
            found.append(edges.share[:, 0] @ (edges.length * (edges.angle - np.pi)))
        self.assertAlmostEqual(found[1] / found[0], 1.0, delta=0.01)

    def test_every_frequency_alone_and_no_jump_where_the_rule_ends(self):
        body, looks = MeshBody(MeshShape(prism(rounded_fin(0.01, 12), -0.5, 0.5))), toward([90.0, 70.0], 90.0)
        together = body.fields(looks, [2.0, 7.3, 12.0])
        for column, frequency in enumerate((2.0, 7.3, 12.0)):
            np.testing.assert_allclose(body.fields(looks, [frequency])[:, 0], together[:, column], atol=1e-9)
        # The radius goes from 0.25 to 0.75 wavelengths, and the edges along it from all to none.
        frequency = C0 / 0.01 / 1e9 * np.arange(0.25, 0.75, 0.005)
        edges, _, _, rungs = body.shape.roundings.joined(C0 / frequency / 1e9)
        share = edges.length @ edges.share @ rungs
        self.assertGreater(share[0], 3.0)
        self.assertEqual(share[-1], 0.0)
        self.assertLess(np.abs(np.diff(share)).max(), 0.1 * np.max(share))

    def test_where_there_is_no_such_edge(self):
        turn, along = np.linspace(0.0, np.pi, 25), np.linspace(-1.0, 1.0, 41)
        hollow = np.radians(np.linspace(0.0, 90.0, 7))
        bodies = {
            "tube": round_mesh([(0.0, 0.35), (0.05, 0.2), (0.05, 0.0), (0.0, 0.0)], 96),
            "leaning": offset_mesh([(0.0, 0.5), (0.05, 0.35), (0.05, 0.0), (0.0, 0.0)]),
            # Its flat sides are as long as the skin is round.
            "nose in few sides": round_mesh([
                (0.0, 0.6), (0.004, 0.588), (0.0135, 0.559), (0.05, 0.4), (0.05, 0.0), (0.0, 0.0)], 18),
            # Its sides around the body are longer than 1/80 of the body, and the rows between them shorter.
            "the same in short rows": round_mesh([(0.0, 0.6), (0.004, 0.588), (0.0135, 0.559), *np.stack(
                [np.linspace(0.0135, 0.05, 42), np.linspace(0.559, 0.4, 42)], axis=1)[1:], *np.stack(
                [np.full(100, 0.05), np.linspace(0.4, 0.0, 101)[1:]], axis=1), (0.0, 0.0)], 18),
            "ball": round_mesh(0.03 * np.stack([np.sin(turn), np.cos(turn)], axis=1), 48),
            "ogive": round_mesh(np.stack([0.05 * (1.0 - along ** 2), -0.4 * along], axis=1), 48),
            "box": box((0.3, 0.2, 0.1)), "square-cut plate": box((0.5, 0.2, 0.004)),
            "bends inward": round_mesh([(0.0, 0.3), (0.03, 0.3), *zip(
                0.035 - 0.005 * np.cos(hollow), 0.005 - 0.005 * np.sin(hollow)), (0.1, 0.0), (0.1, -0.1),
                (0.0, -0.1)], 64)}
        for name, mesh in bodies.items():
            with self.subTest(name):
                edges, alone, low, _ = MeshShape(mesh).roundings.joined([0.2, 0.1, 0.05])
                self.assertEqual(np.abs(edges.share).sum(), 0.0)
                np.testing.assert_array_equal(alone, 1.0)
                self.assertEqual(len(low.height), 0)

    def test_something_small_beside_a_long_edge(self):
        """It takes strength only from the edge beside it, however long the sides of the triangles are there."""
        turn, frequencies = np.linspace(-0.5 * np.pi, 0.5 * np.pi, 9), np.array([1.0, 1.5, 3.0])
        sharp = [(0.0, 0.0), (0.0, 0.3), (0.015, 0.3), (0.015, 0.0)]
        rounded = [(0.0, 0.0), *zip(0.003 + 0.003 * np.sin(turn), 0.297 + 0.003 * np.cos(turn)), (0.006, 0.0)]
        for name, outline, post, height, wanted in (
                ("post", sharp, (-0.01, 0.01, 0.275, 0.295), 0.06, 1.98),
                ("pocket", sharp, (-0.01, 0.01, 0.275, 0.295), -0.01, 1.98),
                ("rib beside a part of it", sharp, (-0.4, -0.1, 0.275, 0.295), 0.06, 1.7),
                ("post behind a round front", rounded, (-0.01, 0.01, 0.275, 0.295), 0.06, 1.0)):
            for corners in ((), np.linspace(-0.5, 0.5, 101)[1:-1]):
                with self.subTest(name, corners=len(corners)):
                    edges = MeshBody(MeshShape(with_a_post(outline, post, height, corners)), bounces=1).edges_at(
                        frequencies)
                    here = (np.abs(edges.along[:, 0]) > 0.9) & (edges.middle[:, 2] > 0.2951) & (
                        edges.middle[:, 1] < 0.0151)
                    found = edges.length[here] @ edges.share[here] @ edges.rungs
                    np.testing.assert_allclose(found, wanted, atol=0.025)

    def test_another_solid_over_the_middle_of_a_long_rounded_edge(self):
        """A wing in one piece from tip to tip through a tube, and a box over the front of it."""
        wing = prism(rounded_fin(0.006, 12, 0.25), -0.6, 0.6)
        tube = round_mesh([(0.0, 0.9), (0.075, 0.6), (0.075, -0.6), (0.0, -0.6)], 48)[..., [1, 2, 0]]
        block = box((0.02, 0.03, 0.06)) + [0.0, 0.12, 0.0]
        for name, other, wide in (("tube", tube, 0.15), ("tube beside the middle", tube + [0.1, 0.0, 0.0], 0.15),
                                  ("box", block, 0.02), ("box beside the middle", block + [0.1, 0.0, 0.0], 0.02)):
            with self.subTest(name):
                edges = MeshBody(MeshShape(np.concatenate([wing, other])), bounces=1).edges_at(np.array([1.0, 2.0]))
                here = (np.abs(edges.along[:, 0]) > 0.9) & (edges.middle[:, 1] > 0.11) & (
                    np.abs(edges.middle[:, 2]) < 0.0065)
                found = edges.length[here] @ edges.share[here] @ edges.rungs
                np.testing.assert_allclose(found, np.array([1.0, 1.09]) * (1.2 - wide), rtol=0.012)

    def test_a_long_edge_with_nothing_beside_it_counts_alike_all_along(self):
        """A sharp corner, then a small rounding that begins with a crease, all of it in long strips."""
        lean = np.radians(np.append(120.0, 140.0 + 40.0 * (np.arange(12) + 0.5) / 12.0))
        front = np.cumsum(np.append(4.0, np.ones(12))[:, None] * np.stack([np.sin(lean), np.cos(lean)], axis=1), axis=0)
        front = [0.0, 0.3] + 0.006 * np.append([[0.0, 0.0]], front / front[-1, 0], axis=0)
        roundings = MeshShape(prism(np.array([(0.006, 0.0), *front[::-1], (0.0, 0.0)]), -0.5, 0.5)).roundings
        _, alone, _, _ = roundings.joined([0.3])
        crease = (np.abs(roundings.middle[:, 1:] - front[1]) < 1e-9).all(axis=1)
        self.assertEqual(crease.sum(), roundings.pieces.max())
        self.assertLess(np.ptp(alone[crease], axis=0).max(), 1e-9)
        self.assertLess(alone[crease].max(), 0.5)

    def test_which_part_of_a_long_edge_counts_where_a_coating_ends(self):
        """The coated face comes first there, so the edge can run the other way than the side of the mesh."""
        mesh, joined, gone = box((1.0, 0.3, 0.015)), Roundings.joined, []

        def without_a_part(bends, wavelengths, *more):
            edges, alone, low, rungs = joined(bends, wavelengths, *more)
            gone[:] = np.flatnonzero(np.linalg.norm(bends.middle - [0.3, 0.15, 0.0075], axis=1) < 0.01)
            alone[gone] = 0.0
            return edges, alone, low, rungs

        above, turned = (mesh[..., 2] > 0.0).all(axis=1), set()
        for skin in (above, ~above):
            shape = MeshShape(mesh, skin=skin.astype(int))
            with self.subTest(coated=int(skin.sum())), mock.patch.object(Roundings, "joined", without_a_part):
                edges = MeshBody(shape, bounces=1).edges_at(np.array([1.0]))
                here = (np.abs(edges.middle[:, 1:] - [0.15, 0.0075]) < 1e-9).all(axis=1)
                place = np.sort(edges.middle[here, 0])
                self.assertEqual((len(gone), len(place) + len(gone)), (2, shape.roundings.pieces.max()))
                self.assertGreater(np.abs(place - 0.3).min(), 0.018)
                turned.add(float(edges.along[here][0, 0]))
        self.assertEqual(turned, {-1.0, 1.0})

    def test_low_steps_and_gaps_with_sharp_and_round_corners(self):
        """Near the nose, against the level in dB that solve_monostatic_rcs_bor gives, VV and HH.

        A step of 0.02 wavelengths is no edge, however it is drawn, and hides no rim behind it.
        """
        thin, end = 0.048, 0.12
        cases = {
            "wider": ([(0.05, end), (0.052, end), (0.052, 0.0)],
                      [-33.6, -33.8, -34.6], [-33.6, -33.6, -33.9]),
            "narrower": ([(0.05, end), (thin, end), (thin, 0.0)],
                         [-34.9, -35.2, -36.2], [-34.9, -34.9, -35.1]),
            "gap": ([(0.05, end), (thin, end), (thin, end - 0.004), (0.05, end - 0.004), (0.05, 0.0)],
                    [-33.8, -34.2, -35.1], [-33.8, -33.9, -34.1]),
            "at the rear": ([(0.05, 0.005), (thin, 0.005), (thin, 0.0)],
                            [-36.0, -36.4, -37.4], [-36.0, -36.1, -36.3])}
        for name, (corners, *exact) in cases.items():
            with self.subTest(name):
                found = 20.0 * np.log10(np.abs([self.fields(round_mesh(with_a_step(corners, rounded), 40), toward(
                    [0.0, 2.0, 4.0], 20.0)) for rounded in (0.0, 0.0005)]))
                self.assertLess(np.abs(found - np.transpose(exact)).max(), 2.0)
                self.assertLess(np.ptp(found, axis=0).max(), 1.2)

    def test_steps_of_a_rounding_with_several_triangles_across(self):
        """The bends at both ends of it are no edges by themselves, also where no triangle reaches both."""
        mesh, looks = prism(rounded_fin(0.003, 5), -0.2, 0.2), toward([90.0, 80.0, 60.0, 20.0], 90.0)
        found = [self.fields(some, looks) for some in (mesh, in_four(mesh), in_four(in_four(mesh)))]
        for finer in found[1:]:
            np.testing.assert_allclose(finer, found[0], atol=0.01 * np.abs(found[0]).max())

    def test_a_low_step_elsewhere_does_not_hide_an_edge(self):
        """Of two low steps, only the higher one lifts the ray to the radar over the wall beside the edge.

        From the height of the lower one, the ray passes through a slot in that wall. A frequency at which
        only the higher step counts is the same alone as in a run with others.
        """
        between = lambda low, high: box(np.subtract(high, low)) + np.add(low, high) / 2.0
        middle = 0.003 + 0.016 * np.tan(np.radians(10.0))
        parts = [between((-0.1, 0.0, -0.05), (0.0, 0.15, 0.0)),
                 between((0.015, 0.0, -0.035), (0.017, 0.15, middle - 0.001)),
                 between((0.015, 0.0, middle + 0.001), (0.017, 0.15, 0.03))]
        for low, high, step in ((0.2, 0.35, 0.005), (-0.2, -0.05, 0.003)):
            parts += [between((-0.15, low, -0.05), (-0.1, high, 0.0)), between((-0.1, low, -0.05), (-0.05, high, step))]
        body = MeshBody(MeshShape(np.concatenate(parts)), bounces=1)
        self.assertEqual([len(body.edges_at(np.array(at)).low.height) for at in ([3.387], [3.387, 7.0])], [1, 2])
        azimuth, elevation = np.radians(np.arange(0.0, 360.0, 15.0)), np.radians(10.0)
        looks = np.stack([np.cos(azimuth) * np.cos(elevation), np.sin(azimuth) * np.cos(elevation),
                          np.full(len(azimuth), np.sin(elevation))], axis=1)
        alone = body.fields(looks, [3.387])[:, 0]
        for others in ([1.1], [7.0]):
            with self.subTest(others=others):
                np.testing.assert_allclose(body.fields(looks, [3.387, *others])[:, 0], alone,
                                           rtol=0.0, atol=1e-9 * np.abs(alone).max())

    def test_many_frequencies_take_no_more_memory(self):
        """What is kept for each edge is found for a few wavelengths a factor of sqrt(2) apart."""
        roundings = MeshShape(round_mesh(with_a_fillet(0.003, 6), 40)).roundings
        wavelengths = C0 / np.linspace(2e9, 18e9, 1001)
        edges, alone, low, rungs = roundings.joined(wavelengths)
        self.assertEqual(rungs.shape, (8, 1001))
        self.assertEqual({part.shape[1] for part in (edges.share, alone, low.share)}, {8})
        np.testing.assert_allclose(rungs.sum(axis=0), 1.0, rtol=1e-12)
        for column in (0, 400, 1000):
            one, one_alone, _, one_rungs = roundings.joined(wavelengths[[column]])
            np.testing.assert_allclose(alone @ rungs[:, column], one_alone @ one_rungs[:, 0], atol=1e-12)
            self.assertAlmostEqual(edges.length @ edges.share @ rungs[:, column],
                                   one.length @ one.share @ one_rungs[:, 0], places=12)

    def test_an_edge_behind_a_wall(self):
        fin = prism(rounded_fin(0.002, 12), -0.2, 0.2)
        wall = box((0.6, 0.01, 0.3)) + [0.0, 0.3, 0.0]
        for looks, hidden in ((toward([90.0, 88.0], 90.0), True), (toward([90.0, 80.0], 60.0), False)):
            apart = np.abs(self.fields(np.concatenate([fin, wall]), looks, bounces=1)
                           - self.fields(wall, looks, bounces=1))
            (self.assertLess if hidden else self.assertGreater)(apart[:, 1].max(), 1e-6)


def plate(corner, along, up):
    """A flat plate as two triangles; it faces ``along`` x ``up``."""
    corner, along, up = (np.array(part, float) for part in (corner, along, up))
    return np.array([[corner, corner + along, corner + along + up],
                     [corner, corner + along + up, corner + up]])


def channel():
    """Two walls and an end, 1 m wide and high and 1.5 m deep, open to the nose.

    A ray that comes in level at 45 degrees meets the walls three times and the end once,
    wherever it comes in, and goes back to the radar.
    """
    side, up, across = np.array([0, 1.5, 0]), np.array([0, 0, 1]), np.array([1, 0, 0])
    return np.concatenate([plate(-side, side, up), plate(across - side, up, side), plate(-side, up, across)])


class EstimateBounces(unittest.TestCase):
    """What bounces from face to face, against closed forms and exact solutions."""

    def test_two_plates_in_a_corner(self):
        wide, long, frequency = 0.8, 0.5, 6.0
        mesh = np.concatenate([plate((0, 0, -long / 2), (0, 0, long), (wide, 0, 0)),
                               plate((0, 0, -long / 2), (0, wide, 0), (0, 0, long))])
        look = toward([90.0], 45.0)
        vv, hh, vh = MeshBody(MeshShape(mesh)).fields(look, [frequency])[0, 0]
        # 8 pi (area of one plate)^2 / wavelength^2, with VV and HH of opposite sign.
        peak = np.sqrt(2.0) * wide * long * frequency * 1e9 / C0
        self.assertAlmostEqual(vv / hh, -1.0, delta=0.04)
        self.assertAlmostEqual(abs(vv) / peak, 1.0, delta=0.01)
        self.assertLess(abs(vh), 0.02 * peak)
        # Turned by 45 degrees about the look, the corner returns cross-pol only.
        x, y, z = look[0]
        cross = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
        turn = np.eye(3) + np.sqrt(0.5) * cross + (1.0 - np.sqrt(0.5)) * cross @ cross
        vv, hh, vh = np.abs(MeshBody(MeshShape(mesh @ turn.T)).fields(look, [frequency])[0, 0])
        self.assertLess(max(vv, hh), 0.02 * peak)
        self.assertAlmostEqual(vh / peak, 1.0, delta=0.01)

    def test_three_plates_in_a_corner(self):
        side, x, y, z = 0.8, *(0.8 * np.eye(3))
        shape = MeshShape(np.concatenate([plate((0, 0, 0), *pair) for pair in ((x, y), (y, z), (z, x))]))
        look = np.ones((1, 3)) / np.sqrt(3.0)
        # 12 pi side^4 / wavelength^2, all of it after the third bounce.
        peak = np.sqrt(3.0) * side ** 2 * 6e9 / C0
        vv, hh, vh = MeshBody(shape).fields(look, [6.0])[0, 0]
        self.assertAlmostEqual(vv / hh, 1.0, delta=0.01)
        self.assertAlmostEqual(abs(vv) / peak, 1.0, delta=0.01)
        self.assertLess(abs(vh), 0.01 * peak)
        self.assertLess(np.abs(MeshBody(shape, bounces=2).fields(look, [6.0])).max(), 0.01 * peak)

    def test_a_fin_that_touches_triangles_of_the_skin_at_a_corner(self):
        """Where that is the farthest corner of a triangle, rounding must not choose how many rays start there."""
        tube = round_mesh([(0.0, 0.5), (0.06, 0.3), (0.06, 0.13), (0.06, -0.21), (0.06, -0.5), (0.0, -0.5)], 15)
        low, tip, top, high = np.array([(0.06, 0, -0.21), (0.12, 0, -0.21), (0.12, 0, 0.08), (0.06, 0, 0.13)])
        mesh = np.concatenate([tube, [[low, tip, top], [low, top, high]]])
        found = [len(MeshBody(MeshShape(turned(mesh, degrees)))._bounces.corners) for degrees in range(0, 56, 7)]
        self.assertEqual(found, [found[0]] * len(found))

    def test_two_fins_with_shallow_bevels(self):
        """Flat faces reflect as flat ones, also where they meet at 6.8 degrees."""
        fin = prism(np.array([(0, 0), (0.003, 0.025), (0.003, 0.275), (0, 0.3),
                              (-0.003, 0.275), (-0.003, 0.025)]), 0.1, 0.4)
        shape = MeshShape(np.concatenate([fin, fin[:, :, [1, 0, 2]]]))
        self.assertEqual((shape.part_count, shape.open_part_count, shape.inward_open_parts), (2, 0, 0))
        np.testing.assert_allclose(shape.bounce_normals, np.repeat(shape.normals[:, None], 3, 1), atol=1e-12)
        # The double reflection in closed form: each face mirrors the wave, and physical optics gives
        # what the part of the other fin that it lights returns.
        exact = np.array([[-0.0063 + 0.0036j, -0.1092 - 0.0573j, -0.1882 - 0.0504j],
                          [0.0064 - 0.0036j, 0.1097 + 0.0577j, 0.1884 + 0.0508j]]).T
        azimuth, elevation = np.radians([15.0, 30.0, 45.0]), np.radians(15.0)
        looks = np.stack([np.cos(elevation) * np.cos(azimuth), np.cos(elevation) * np.sin(azimuth),
                          np.full(3, np.sin(elevation))], axis=1)
        twice, once = (MeshBody(shape, bounces=count).fields(looks, [5.0])[:, 0, :2] for count in (2, 1))
        np.testing.assert_allclose(twice - once, exact, atol=0.003)

    def test_flat_faces_beside_shallow_creases_stay_flat_for_rays(self):
        """Hexagonal fins with narrow and wide bevels, sharp in front or with a small rounding."""
        turn = np.linspace(-np.pi / 2, np.pi / 2, 9)
        for bevel, wide, radius in itertools.product((1.5, 3.0, 7.0), (0.03, 0.1), (0.0, 0.001)):
            half = radius + wide * np.tan(np.radians(bevel))
            front = np.stack([radius * np.sin(turn), -radius * np.cos(turn)], 1) if radius else [(0.0, 0.0)]
            rear = [(radius, 0.3), (-radius, 0.3)] if radius else [(0.0, 0.3)]
            fin = prism(np.array([*front, (half, wide), (half, 0.3 - wide), *rear,
                                  (-half, 0.3 - wide), (-half, wide)]), 0.1, 0.4)
            for mesh in (fin, in_four(in_four(fin))):
                with self.subTest(bevel=bevel, wide=wide, radius=radius, triangles=len(mesh)):
                    shape = MeshShape(mesh)
                    faces = np.abs(shape.normals[:, 1]) > 0.99
                    if radius:
                        faces &= shape.triangles[:, :, 2].min(axis=1) > 1e-6
                    self.assertGreaterEqual(faces.sum(), 6)
                    lean = np.einsum("nci,ni->nc", shape.bounce_normals[faces], shape.normals[faces])
                    self.assertLess(np.degrees(np.arccos(np.minimum(lean, 1.0))).max(), 0.1)

    def test_a_curved_skin_stays_smooth_for_rays(self):
        bend = np.linspace(0.0, 1.0, 14)
        nose = [(0.1 * (1.0 - (1.0 - along) ** 2), 1.0 - 0.4 * along) for along in bend]
        ball = [(0.2 * np.sin(angle), 0.2 * np.cos(angle)) for angle in np.linspace(0.0, np.pi, 20)]
        for name, line in (("rocket", [*nose, (0.1, 0), (0, 0)]), ("ball", ball)):
            with self.subTest(name):
                shape = MeshShape(round_mesh(line, 36))
                np.testing.assert_array_equal(shape.bounce_normals, shape.corner_normals)
        # A cone on a tube is round, but the two do not run into each other.
        shape = MeshShape(round_mesh([(0, 1), (0.05, 0.52), (0.05, 0), (0, 0)], 48))
        cone = shape.triangles[:, :, 2].min(axis=1) > 0.5
        foot = np.isclose(shape.triangles[cone][:, :, 2], 0.52)
        self.assertEqual(foot.sum(), 96)
        x, y, up = np.moveaxis(shape.bounce_normals[cone], 2, 0)
        np.testing.assert_allclose(up[foot], 0.05 / np.hypot(0.05, 0.48), atol=0.002)
        place = np.arctan2(shape.triangles[cone][:, :, 1], shape.triangles[cone][:, :, 0])
        apart = np.angle(np.exp(1j * (np.arctan2(y, x) - place)))[foot]
        self.assertLess(np.degrees(np.abs(apart)).max(), 1.5)

    def test_round_corners_against_exact_solutions(self):
        """VV and HH that solve_monostatic_rcs_bor gives for these bare metal bodies."""
        cases = {
            # A cylinder that stands on a disk: the tubes widen on the round side.
            "corner": ([(0, 0.3), (0.1, 0.3), (0.1, 0), (0.3, 0), (0.3, -0.05), (0, -0.05)],
                       3.0, np.arange(20.0, 81.0, 10.0),
                       [-0.1468 + 0.2857j, -0.1886 - 0.2140j, 0.2781 - 0.0717j, 0.1327 + 0.1718j,
                        -0.1356 + 0.1092j, -0.0300 + 0.0272j, -0.0939 - 0.0149j],
                       [0.1012 - 0.2262j, 0.0887 + 0.2659j, -0.2477 + 0.1318j, -0.0679 - 0.2049j,
                        0.0767 - 0.1281j, 0.1393 + 0.0140j, 0.0007 + 0.0502j], 1.2, -12.0),
            # A hollow tail: the tubes pass through a focus.
            "hollow": ([(0, 0.35), (0.1, 0.1), (0.1, -0.4), (0.09, -0.4), (0.09, -0.3), (0, -0.3)],
                       6.0, np.arange(120.0, 166.0, 5.0),
                       [-0.0185 + 0.0038j, -0.0145 - 0.0314j, -0.0252 - 0.0646j, -0.0153 - 0.1316j,
                        -0.0473 - 0.1550j, -0.1418 - 0.1431j, -0.1686 + 0.0314j, 0.0146 + 0.1295j,
                        0.0826 - 0.0377j, -0.0465 - 0.0600j],
                       [-0.0170 + 0.0921j, -0.0897 + 0.0500j, -0.1530 + 0.0294j, -0.2000 + 0.0537j,
                        -0.1341 + 0.1476j, 0.0401 + 0.1320j, 0.1409 + 0.0107j, -0.0537 - 0.1863j,
                        -0.0820 + 0.1125j, 0.1381 - 0.0648j], 3.0, -6.0),
        }
        for name, (profile, frequency, aspects, vv, hh, within, apart) in cases.items():
            with self.subTest(name):
                exact, shape = np.stack([vv, hh], axis=1), MeshShape(round_mesh(profile))
                found = MeshBody(shape).fields(toward(aspects), [frequency])[:, 0, :2]
                for channel in (0, 1):
                    self.assertAlmostEqual(level(found[:, channel]), level(exact[:, channel]), delta=within)
                self.assertLess(level(found - exact) - level(exact), apart)
                once = MeshBody(shape, bounces=1).fields(toward(aspects), [frequency])[:, 0, :2]
                self.assertLess(level(once) - level(exact), -10.0)

    def test_each_frequency_is_the_same_alone_and_in_a_run(self):
        hollow = round_mesh([(0, 0.35), (0.1, 0.1), (0.1, -0.4), (0.09, -0.4), (0.09, -0.3), (0, -0.3)], 24)
        frequencies = np.array([5.0, 2.0, 12.0])
        looks = toward([125.0, 155.0])
        impedance = np.array([0.3 + 0.2j, 0.8 - 0.4j, 0.5j])
        for name, shape, coating in (("metal", MeshShape(hollow), None),
                                     ("coated", MeshShape(hollow, skin=np.ones(len(hollow), int)), impedance)):
            with self.subTest(name):
                body = MeshBody(shape)
                run = body.fields(looks, frequencies, impedance=coating, workers=1)
                left = body.left_over.copy()
                for number, frequency in enumerate(frequencies):
                    alone = body.fields(looks, [frequency], workers=1,
                                        impedance=None if coating is None else coating[number:number + 1])
                    np.testing.assert_allclose(run[:, number], alone[:, 0], rtol=0, atol=1e-12 * np.abs(run).max())
                    self.assertTrue((body.left_over <= left + 1e-12).all())

    def test_frequencies_share_the_tubes_of_their_rays(self):
        """All with wavenumbers between two powers of 2, so that they take no more tubes than one of them."""
        pipe = [(0.1, height) for height in np.linspace(-0.6, 0.0, 13)]
        body = MeshBody(MeshShape(round_mesh([(0, 0.7), (0.12, 0.4), (0.12, -0.6), *pipe, (0, 0)], 36)))
        looks, followed, step = toward([125.0, 155.0]), [], mesh_estimate._Bounces._next

        def counted(bounces, tubes, *rest):
            followed.append(len(tubes.face))
            return step(bounces, tubes, *rest)

        counts = []
        with mock.patch.object(mesh_estimate._Bounces, "_next", counted):
            for frequencies in ([3.2], [6.0], [3.2, 3.9, 4.8, 6.0]):
                followed.clear()
                body.fields(looks, frequencies, workers=1)
                counts.append(sum(followed))
        self.assertGreater(counts[0], 1000)
        self.assertEqual(counts, counts[:1] * 3)

    def test_a_round_pipe_in_a_long_body(self):
        """No ray is lost at the hollow wall, however finely it is meshed."""
        pipe = [(0.12, height) for height in np.linspace(-0.6, 0.0, 13)]
        # solve_monostatic_rcs_bor gives -7.1 and -7.8 dBsm for this pipe in a short body.
        aspects, exact = np.arange(117.0, 136.0, 3.0), (-7.1, -7.8)
        for sides in (36, 72):
            with self.subTest(sides=sides):
                mesh = round_mesh([(0, 3.4), (0.15, 2.8), (0.15, -0.6), *pipe, (0, 0)], sides)
                found = MeshBody(MeshShape(mesh)).fields(toward(aspects), [4.0])[:, 0]
                for channel, wanted in enumerate(exact):
                    self.assertAlmostEqual(level(found[:, channel]), wanted, delta=2.5)

    def test_rays_are_followed_until_they_leave(self):
        rays = RayView(channel()).paths(45.0, 0.0)
        self.assertGreater(len(rays.bounces), 500)
        np.testing.assert_array_equal(rays.bounces, 4)
        self.assertEqual([rays.share(count) for count in (1, 4, 5)], [1.0, 1.0, 0.0])
        np.testing.assert_allclose(rays.toward, np.array([1.0, 1.0, 0.0]) / np.sqrt(2.0), atol=1e-12)
        np.testing.assert_allclose(rays.leaving, np.tile(rays.toward, (len(rays.bounces), 1)), atol=1e-9)
        # Each point lies on a wall, and the next one 45 degrees on.
        x, y, _ = np.moveaxis(rays.points, 2, 0)
        self.assertLess(np.minimum(np.minimum(np.abs(x), np.abs(x - 1.0)), np.abs(y + 1.5)).max(), 1e-6)
        np.testing.assert_allclose(np.abs(np.diff(x)), np.abs(np.diff(y)), atol=1e-4)
        # The tubes of the estimate do the same, and it says what a chosen number leaves out.
        shape, look = MeshShape(to_axis_frame(channel())), to_axis_frame(rays.toward)[None]
        found = {}
        for chosen, most, left in ((None, 4, 0.0), (4, 4, 0.0), (3, 3, 1.0), (1, 1, 0.0)):
            body = MeshBody(shape, bounces=chosen)
            found[chosen] = np.abs(body.fields(look, [3.0])[0, 0])
            self.assertEqual(body.most_bounces.tolist(), [most])
            self.assertAlmostEqual(body.left_over[0], left, delta=0.05)
        np.testing.assert_array_equal(found[None], found[4])
        # The opening, as the radar sees it, returns like a flat plate, with the fourth bounce.
        opening = np.sqrt(0.5) * 3e9 / C0
        np.testing.assert_allclose(found[None][:2], opening, rtol=0.03)
        self.assertLess(found[3].max(), 0.1 * opening)

    def test_the_rays_in_the_view_turn_as_those_of_the_estimate(self):
        profile = [(0, 0.35), (0.1, 0.1), (0.1, -0.4), (0.09, -0.4), (0.09, -0.3), (0, -0.3)]
        body, random = MeshBody(MeshShape(round_mesh(profile, 24))), np.random.default_rng(1)
        view = RayView(round_mesh(profile, 24) @ CAD2AXIS)
        face = random.integers(len(view.shape.triangles), size=500)
        point = np.einsum("ni,nij->nj", random.dirichlet((1, 1, 1), 500), view.shape.triangles[face])
        normal, _ = body._bounces._skin(face, point, np.zeros((500, 2, 3)))
        np.testing.assert_allclose(view._normal(face, point), normal, atol=1e-9)
        # The more the tail opens to the radar, the more rays come back out of it.
        self.assertEqual(view.paths(30.0, 0.0).bounces.max(), 1)
        self.assertGreater(view.paths(-60.0, 0.0).share(2), 0.1)
        with self.assertRaises(InterruptedError):
            view.paths(-60.0, 0.0, cancel_check=lambda: True)

    def test_a_corner_of_sheets_drawn_with_both_sides(self):
        """The same as one drawn with its inner sides alone, whichever side comes first."""
        inner = np.concatenate([plate((0, 0, 0), (0.5, 0, 0), (0, 0, 0.5)),
                                plate((0, 0, 0), (0, 0, 0.5), (0, 0.5, 0))])
        inner = np.where(inner == 0.0, 0.0, inner)
        look = np.array([[1.0, 1.0, 0.0]]) / np.sqrt(2.0)
        wanted = 0.0
        for order in (inner, inner[:, ::-1]):
            sheets = np.concatenate([order, order[:, ::-1]])
            found = MeshBody(MeshShape(sheets)).fields(look, [6.0])
            one = MeshBody(MeshShape(sheets), bounces=1).fields(look, [6.0])
            strong = np.abs(found - one)[0, 0, 0]
            # Two plates return like a flat one as wide as their opening.
            self.assertAlmostEqual(strong, 0.5 * 0.5 * np.sqrt(2.0) * 6e9 / C0, delta=0.4)
            wanted = wanted or strong
            self.assertAlmostEqual(strong, wanted, places=6)

    def test_the_back_of_a_sheet_may_have_other_triangles(self):
        """A tilted corner of sheets, away from the origin, with the coordinates of an STL file."""
        turn, _ = np.linalg.qr(np.random.default_rng(2).normal(size=(3, 3)))
        turn *= np.linalg.det(turn)
        stored = lambda mesh: (mesh @ turn.T + [6.0, 3.0, -5.0]).astype(np.float32).astype(float)
        far, away = np.array([0.5, 0.0, 0.0]), np.array([0.0, 0.5, 0.0])

        def corner(cuts):
            up, part = np.array([0.0, 0.0, 0.5]), 1.0 / cuts
            return np.concatenate([
                plate(i * part * one + j * part * two, part * one, part * two)
                for one, two in ((up, far), (away, up)) for i in range(cuts) for j in range(cuts)])

        inner, looks = corner(1), toward([89.0, 90.0, 91.0], [20.0, 45.0, 65.0]) @ turn.T
        wanted = MeshBody(MeshShape(stored(inner))).fields(looks, [6.0])[:, 0, :2]
        self.assertGreater(level(wanted), 5.0)
        for cuts in (1, 3):
            sheets = np.concatenate([stored(inner), stored(corner(cuts)[:, [1, 0, 2]])])
            found = MeshBody(MeshShape(sheets)).fields(looks, [6.0])[:, 0, :2]
            self.assertLess(level(found - wanted) - level(wanted), -20.0)

    def test_both_foci_at_one_place(self):
        """Each focus turns the phase; rounding must not make two of them vanish."""
        place = np.random.default_rng(5).uniform(0.1, 3.0, 4000)
        size = np.random.default_rng(6).uniform(0.01, 1.0, 4000)
        found = mesh_estimate._roots_within(size, -2.0 * size / place, size / place ** 2, 2.0)
        self.assertGreater(np.count_nonzero(4.0 * size * size / place ** 2
                                            > (2.0 * size / place) ** 2), 100)
        np.testing.assert_array_equal(found, np.where(place < 2.0, 2.0, 0.0))

    def test_a_wing_may_overlap_the_body(self):
        """A wing drawn into the body returns the same as one that ends on its skin."""
        looks = np.concatenate([toward(np.arange(10.0, 171.0, 20.0), turn) for turn in (45.0, 65.0)])
        body = box((0.4, 1.0, 0.4))
        apart, drawn_in = (
            MeshBody(MeshShape(np.concatenate([body, slab(start, 0.7, 0.3, 0.02)]))).fields(looks, [3.0])
            for start in (0.2, 0.0))
        self.assertLess(level(drawn_in - apart) - level(apart), -28.0)

    def test_first_triangle_that_a_ray_meets(self):
        from ghost_backend.geometry.occlusion import Occluder
        rng = np.random.default_rng(7)
        mesh = rng.uniform(-1.0, 1.0, (300, 1, 3)) + rng.uniform(-0.3, 0.3, (300, 3, 3))
        start, ray = rng.uniform(-1.5, 1.5, (400, 3)), rng.normal(size=(400, 3))
        ray /= np.linalg.norm(ray, axis=1)[:, None]
        found, reach = Occluder(mesh).nearest(start, ray, 1e-9)
        a, b, c = np.moveaxis(mesh, 1, 0)
        system = np.stack(np.broadcast_arrays((b - a)[None], (c - a)[None], -ray[:, None]), axis=-1)
        u, v, t = np.moveaxis(np.linalg.solve(system, (start[:, None] - a)[..., None])[..., 0], -1, 0)
        t = np.where((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0), t, np.inf)
        self.assertTrue(100 < np.count_nonzero(found >= 0) < 400)
        np.testing.assert_array_equal(found, np.where(np.isfinite(t.min(axis=1)), t.argmin(axis=1), -1))
        np.testing.assert_allclose(reach, t.min(axis=1), rtol=1e-9)


class EstimateCoating(unittest.TestCase):
    """A coated skin, described by its surface impedance over that of free space."""

    LOSSY = (120.0 + 150.0j) / coated_skin.ETA0

    @staticmethod
    def returned(cosine):
        """What the skin returns across and within the plane of incidence, against metal."""
        z = EstimateCoating.LOSSY
        return (1.0 - z * cosine) / (1.0 + z * cosine), (cosine - z) / (cosine + z)

    def test_flat_plate(self):
        shape = MeshShape(plate((0, 0, 0), (0.5, 0, 0), (0, 0.3, 0)))
        theta = np.array([0.0, 10.0, 40.0, 70.0])
        for turn, mixed in ((0.0, 0.0), (90.0, 0.0), (30.0, 1.0)):
            looks = toward(theta, turn)
            metal = MeshBody(shape).fields(looks, [2.0, 6.0])[..., 0]
            found = MeshBody(shape).fields(looks, [2.0, 6.0], impedance=[0.0, self.LOSSY])
            across, within = self.returned(np.cos(np.radians(theta)))
            # V lies in the plane of incidence of a plate that faces the axis.
            np.testing.assert_allclose(found[:, 1, 0], metal[:, 1] * within, atol=1e-9)
            np.testing.assert_allclose(found[:, 1, 1], metal[:, 1] * across, atol=1e-9)
            np.testing.assert_allclose(found[:, 1, 2], 0.0, atol=1e-9)
            np.testing.assert_allclose(found[:, 0, 1], metal[:, 0], rtol=1e-3)
        # Tilted about the look, the two polarizations mix.
        tilt = np.radians(30.0)
        axis = toward([40.0])[0]
        cross = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
        turned = np.eye(3) + np.sin(tilt) * cross + (1.0 - np.cos(tilt)) * cross @ cross
        tilted = MeshShape(shape.triangles @ turned.T)
        metal = MeshBody(tilted).fields(toward([40.0]), [6.0])[0, 0, 0]
        vv, hh, vh = MeshBody(tilted).fields(toward([40.0]), [6.0], impedance=self.LOSSY)[0, 0] / metal
        across, within = self.returned(np.cos(np.radians(40.0)))
        self.assertAlmostEqual(vv, within * 0.75 + across * 0.25, places=9)
        self.assertAlmostEqual(hh, within * 0.25 + across * 0.75, places=9)
        self.assertAlmostEqual(abs(vh), abs(across - within) * np.sqrt(3.0) / 4.0, places=9)

    def test_two_plates_in_a_corner(self):
        """Each bounce returns the closed form of its own angle."""
        mesh = np.concatenate([plate((0, 0, -0.25), (0, 0, 0.5), (0.8, 0, 0)),
                               plate((0, 0, -0.25), (0, 0.8, 0), (0, 0, 0.5))])
        shape = MeshShape(mesh)
        for turn in (20.0, 45.0):
            looks = toward([90.0], turn)
            metal, coated = (MeshBody(shape).fields(looks, [12.0], impedance=skin)[0, 0]
                             - MeshBody(shape, bounces=1).fields(looks, [12.0], impedance=skin)[0, 0]
                             for skin in (None, self.LOSSY))
            one, two = (self.returned(part(np.radians(turn))) for part in (np.sin, np.cos))
            # V lies along the fold.
            self.assertAlmostEqual(coated[0] / metal[0], one[0] * two[0], places=6)
            self.assertAlmostEqual(coated[1] / metal[1], one[1] * two[1], places=6)
        # Many frequencies are followed in batches, with the same result.
        found, frequencies = [], np.linspace(4.0, 12.0, 30)
        for most in (mesh_estimate._MAX_CARRIED, 3000):
            with (mock.patch.object(mesh_estimate, "_MAX_CARRIED", most),
                  mock.patch.object(mesh_estimate._Bounces, "_follow", autospec=True,
                                    side_effect=mesh_estimate._Bounces._follow) as follow):
                found.append(MeshBody(shape).fields(looks, frequencies, impedance=self.LOSSY))
            self.assertLessEqual(max(len(call.args[2]) for call in follow.call_args_list) * 30, most)
        self.assertGreater(follow.call_count, 5)
        np.testing.assert_allclose(*found, atol=1e-12 * np.abs(found[0]).max())

    def test_a_ball_without_any_edge(self):
        turn = np.linspace(0.0, np.pi, 61)
        shape = MeshShape(round_mesh(np.column_stack([0.3 * np.sin(turn), -0.3 * np.cos(turn)])))
        self.assertEqual(len(shape.edges), 0)
        metal, coated = (MeshBody(shape).fields(toward([50.0]), [6.0], impedance=skin)[0, 0]
                         for skin in (None, self.LOSSY))
        # The spot that returns is met straight on.
        np.testing.assert_allclose(coated[:2] / metal[:2], self.returned(1.0)[0], atol=0.02)

    def test_wedge_against_metal_and_against_itself(self):
        angle = np.radians(290.0)
        looks = np.radians([4.0, 40.0, 100.0, 145.0, 190.0, 260.0, 287.0])
        electric, magnetic = coated_skin.wedge_diffraction(angle, looks, [1e4, 1e-4]).T
        whole = mesh_estimate._fringe(np.full(7, angle), looks)
        held = (np.where(looks < np.pi, -0.5 * np.tan(looks), 0.0)
                + np.where(angle - looks < np.pi, -0.5 * np.tan(angle - looks), 0.0))
        np.testing.assert_allclose(electric, whole[0] - held, atol=5e-3)
        np.testing.assert_allclose(magnetic, whole[1] + held, atol=5e-3)
        # The same from either face.
        skins = [self.LOSSY, 1.0 / self.LOSSY, 0.02 + 0.5j]
        np.testing.assert_allclose(coated_skin.wedge_diffraction(angle, looks, skins),
                                   coated_skin.wedge_diffraction(angle, angle - looks, skins), atol=1e-6)
        # The table that the estimate reads.
        rng = np.random.default_rng(3)
        angles = np.radians(rng.uniform(195.0, 355.0, 200))
        looks = rng.uniform(0.0, 1.0, 200) * angles
        table = coated_skin.CoatedEdges(angles, np.full((2, 1), self.LOSSY))
        self.assertEqual(len(table.angles), 40)
        found = table.correction(angles, looks)[:, 0]
        for row in range(0, 200, 10):
            direct, first, _, second, _ = coated_skin._edge_parts(angles[row], looks[row:row + 1])
            one, two = (coated_skin.reflection(self.LOSSY, abs(np.sin(turn)))
                        for turn in (looks[row], angles[row] - looks[row]))
            exact = coated_skin.wedge_diffraction(
                angles[row], looks[row:row + 1], [1.0 / self.LOSSY, self.LOSSY])[0]
            np.testing.assert_allclose(
                found[row], [exact[0] - (direct + first * one[0] + second * two[0])[0],
                             exact[1] - (direct - first * one[1] - second * two[1])[0]], atol=3e-3)

    def test_round_body_against_exact_solutions(self):
        """VV and HH that solve_monostatic_rcs_bor gives for a coated cone on a cylinder."""
        aspects = np.array([0, 5, 10, 15, 20, 25, 30, 60, 85, 90, 95, 120, 165, 180], float)
        exact = {
            300 + 80j: (
                [-0.00007 - 0.00091j, 0.00020 - 0.00032j, 0.00020 + 0.00075j, -0.00048 + 0.00040j,
                 -0.00025 - 0.00015j, -0.00027 + 0.00102j, -0.00146 - 0.00008j, 0.00300 - 0.00295j,
                 0.00799 - 0.00920j, 0.01757 - 0.02026j, 0.00679 - 0.00816j, 0.00159 - 0.00051j,
                 -0.00207 + 0.00196j, -0.03013 - 0.02181j],
                [-0.00007 - 0.00091j, 0.00016 - 0.00078j, 0.00055 - 0.00028j, 0.00028 + 0.00026j,
                 -0.00016 + 0.00011j, 0.00038 + 0.00011j, -0.00004 + 0.00068j, 0.00092 - 0.00272j,
                 0.00848 - 0.00538j, 0.01887 - 0.01616j, 0.00684 - 0.00327j, -0.00173 + 0.00162j,
                 0.00282 - 0.00340j, -0.03013 - 0.02181j]),
            120 + 150j: (
                [-0.00157 - 0.00184j, 0.00014 - 0.00126j, 0.00206 + 0.00161j, -0.00081 + 0.00237j,
                 -0.00190 + 0.00035j, 0.00034 + 0.00287j, -0.00406 + 0.00148j, 0.00846 - 0.01017j,
                 0.02953 - 0.02471j, 0.06745 - 0.05929j, 0.02439 - 0.02088j, 0.00021 - 0.00065j,
                 -0.00067 + 0.00158j, -0.09812 - 0.08681j],
                [-0.00157 - 0.00184j, -0.00089 - 0.00128j, 0.00016 + 0.00023j, -0.00030 + 0.00087j,
                 -0.00114 + 0.00047j, -0.00062 + 0.00128j, -0.00180 + 0.00025j, 0.00760 - 0.00751j,
                 0.03355 - 0.02103j, 0.07474 - 0.05685j, 0.02704 - 0.01539j, -0.00088 + 0.00490j,
                 0.00249 - 0.00592j, -0.09812 - 0.08681j]),
        }
        shape = MeshShape(round_mesh([(0.0, 0.25), (0.06, 0.1), (0.06, -0.1), (0.0, -0.1)]))
        for ohms, columns in exact.items():
            exactly = np.stack(columns, axis=1)
            found = MeshBody(shape).fields(
                toward(aspects), [6.0], impedance=ohms / coated_skin.ETA0)[:, 0, :2]
            for name, use, within in (("front", aspects <= 30, 1.0), ("rest", aspects > 30, 0.6)):
                with self.subTest(ohms=ohms, looks=name):
                    for channel in (0, 1):
                        self.assertAlmostEqual(
                            level(found[use, channel]), level(exactly[use, channel]), delta=within)
            self.assertLess(level(found - exactly) - level(exactly), -18.0)

    def test_wedge_with_another_skin_on_each_face(self):
        first, second = self.LOSSY, 0.02 + 0.5j
        for angle in np.radians([180.0, 270.0, 300.0]):
            looks = angle * np.array([0.1, 0.4, 0.55, 0.8, 0.95])
            for one, two in (([first], [second]), ([1.0 / first], [1.0 / second])):
                np.testing.assert_allclose(
                    coated_skin.wedge_diffraction(angle, looks, one, two),
                    coated_skin.wedge_diffraction(angle, angle - looks, two, one), atol=1e-6)
        # A line within one skin is no edge, and one between two skins returns their difference.
        looks = np.radians([30.0, 85.0, 120.0])
        np.testing.assert_allclose(
            coated_skin.CoatedEdges([np.pi], [[first], [first]]).correction(np.full(3, np.pi), looks),
            0.0, atol=2e-3)
        close = np.radians([90.5])
        electric = coated_skin.wedge_diffraction(np.pi, close, [1.0 / first], [1.0 / second])
        turned = [coated_skin.reflection(skin, 1.0)[0] for skin in (first, second)]
        # Near the mirror direction the return grows as 1 / (distance to it).
        self.assertAlmostEqual(
            abs(electric.item()) * 2.0 * np.radians(0.5) / abs(turned[0] - turned[1]), 1.0, delta=0.05)

    def test_a_coating_on_a_part_of_the_skin(self):
        """A plate coated on one half, and a corner with one coated plate."""
        half = plate((0, 0, 0), (0.25, 0, 0), (0, 0.3, 0))
        mesh = np.concatenate([half, half + [0.25, 0.0, 0.0]])
        across, _ = self.returned(1.0)
        part = MeshShape(mesh, coated_area=half)
        self.assertEqual((part.skin.tolist(), len(part.edges)), ([1, 1, 0, 0], 1))
        metal, coated = (MeshBody(part).fields(toward([0.0]), [12.0], impedance=skin)[0, 0]
                         for skin in (None, self.LOSSY))
        np.testing.assert_allclose(coated[:2] / metal[:2], 0.5 * (1.0 + across), atol=0.02)
        # The same area drawn over the whole body is the whole body.
        looks = toward([0.0, 25.0, 60.0], 20.0)
        np.testing.assert_array_equal(*(MeshBody(MeshShape(mesh, coated_area=area)).fields(
            looks, [12.0], impedance=self.LOSSY) for area in (None, mesh)))
        plates = (plate((0, 0, -0.25), (0, 0, 0.5), (0.8, 0, 0)),
                  plate((0, 0, -0.25), (0, 0.8, 0), (0, 0, 0.5)))
        for turn in (20.0, 45.0):
            looks = toward([90.0], turn)
            angles = [self.returned(side(np.radians(turn))) for side in (np.sin, np.cos)]
            for area, returned in zip(plates, angles):
                shape = MeshShape(np.concatenate(plates), coated_area=area)
                metal, coated = (MeshBody(shape).fields(looks, [12.0], impedance=skin)[0, 0]
                                 - MeshBody(shape, bounces=1).fields(looks, [12.0], impedance=skin)[0, 0]
                                 for skin in (None, self.LOSSY))
                np.testing.assert_allclose(coated[:2] / metal[:2], returned, atol=1e-3)

    def test_a_round_body_coated_in_part_against_exact_solutions(self):
        """VV and HH that solve_monostatic_rcs_bor gives with 120 + 150j ohm on the cone alone."""
        aspects = np.array([0, 5, 10, 15, 20, 25, 30, 60, 85, 90, 95, 120, 165, 180], float)
        exact = np.stack([
            [0.00629 - 0.00693j, 0.00289 + 0.00284j, -0.00316 + 0.00662j, 0.00193 - 0.00749j,
             0.01388 - 0.00073j, 0.00325 + 0.01358j, -0.00611 - 0.00124j, 0.01034 - 0.00923j,
             0.06241 + 0.00111j, 0.15069 + 0.01469j, 0.05890 + 0.00646j, 0.00725 + 0.00303j,
             0.00048 - 0.00018j, 0.00099 - 0.22757j],
            [0.00629 - 0.00693j, 0.00598 - 0.00231j, 0.00455 + 0.00405j, 0.00296 + 0.00425j,
             0.00369 + 0.00450j, 0.00309 + 0.00695j, -0.00118 + 0.00452j, 0.00783 - 0.01129j,
             0.05906 + 0.01292j, 0.14605 + 0.03344j, 0.05691 + 0.01876j, -0.00677 + 0.00445j,
             0.01259 - 0.00737j, 0.00099 - 0.22757j]], axis=1)
        outline = [(0.0, 0.25), (0.06, 0.1), (0.06, -0.1), (0.0, -0.1)]
        body = round_mesh(outline)
        cone = round_mesh(outline, 90)
        shape = MeshShape(body, coated_area=cone[cone[:, :, 2].min(axis=1) > 0.09])
        np.testing.assert_array_equal(shape.skin, body[:, :, 2].min(axis=1) > 0.09)
        self.assertEqual(mesh_estimate._area_warning(shape), [])
        found = MeshBody(shape).fields(toward(aspects), [6.0], impedance=self.LOSSY)[:, 0, :2]
        for name, use, within in (("front", aspects <= 30, 2.2), ("rest", aspects > 30, 0.3)):
            for channel in (0, 1):
                with self.subTest(looks=name, channel=channel):
                    self.assertAlmostEqual(
                        level(found[use, channel]), level(exact[use, channel]), delta=within)
        self.assertLess(level(found - exact) - level(exact), -20.0)

    def test_finds_the_coated_area_on_the_skin(self):
        body = box((0.4, 1.0, 0.2))
        top = body[np.isclose(body[:, :, 2].min(axis=1), 0.1)]
        fin = box((0.002, 0.3, 0.3)) + [0.0, 0.0, 0.25]
        layer = np.concatenate([top, (top - [0.0, 0.0, 0.0005])[:, ::-1]])
        for name, mesh, area, count, square_meters in (
                ("one side", body, top, 2, 0.4), ("drawn from inside", body, top[:, ::-1], 2, 0.4),
                ("other triangles", body, plate((-0.2, -0.5, 0.1), (0.4, 0.0, 0.0), (0.0, 1.0, 0.0)), 2, 0.4),
                ("as a thin solid", body, layer, 2, 0.4), ("the body itself", body, body[::-1], 12, 1.36),
                ("one side of a fin", np.concatenate([body, fin]),
                 fin[fin[:, :, 0].min(axis=1) > 0.0], 2, 0.09)):
            with self.subTest(name):
                shape = MeshShape(mesh, coated_area=area)
                self.assertEqual(shape.skin.sum(), count)
                self.assertAlmostEqual(shape.coated_area_drawn, square_meters, places=6)
                self.assertEqual(mesh_estimate._area_warning(shape), [])
        # The left side drawn from inside, and one drawn off the skin.
        left, right = (body[np.isclose(body[:, :, 0].max(axis=1), -0.2)],
                       body[np.isclose(body[:, :, 0].min(axis=1), 0.2)])
        shape = MeshShape(body, coated_area=np.concatenate([left[:, ::-1], right]))
        self.assertEqual((shape.skin.sum(), mesh_estimate._area_warning(shape)), (4, []))
        shape = MeshShape(body, coated_area=np.concatenate([left - [0.01, 0.0, 0.0], right]))
        self.assertEqual(shape.skin.sum(), 2)
        self.assertRegex(" ".join(mesh_estimate._area_warning(shape)),
                         r"^0\.2 m\u00b2 of the coated area do not lie on the skin of the body")
        # Half of the side has the area of one of its two triangles, but not its outline.
        shape = MeshShape(body, coated_area=top * [1.0, 0.5, 1.0] + [0.0, 0.25, 0.0])
        self.assertEqual(shape.skin.sum(), 1)
        self.assertRegex(" ".join(mesh_estimate._area_warning(shape)),
                         r"only whole triangles are coated: 0\.05\d? m\u00b2 too much and 0\.05\d? m\u00b2 too "
                         r"little, for an area of 0\.2 m\u00b2\. Split the skin along the border")
        for area, text in ((top + [0.0, 0.0, 0.05], "does not lie on the skin"),
                           (top * [0.1, 0.1, 1.0], "lies within single triangles"),
                           (top[:0], "holds no triangles"), (top[:1] * 0.0, "holds no triangles")):
            with self.assertRaisesRegex(ValueError, text):
                MeshShape(body, coated_area=area)

    def test_finds_the_coated_side_of_a_thin_wall(self):
        """One side of a wall thinner than the distance at which an area still lies on the skin."""
        turn = Rotation.from_euler("xyz", [20.0, 35.0, 50.0], degrees=True).as_matrix().T
        inner, outer = (round_mesh([(0.0, 1.0), (radius, 1.0), (radius, -1.0), (0.0, -1.0)], 48)
                        for radius in (0.297, 0.3))
        side = lambda mesh: mesh[np.ptp(mesh[:, :, 2], axis=1) > 1.0]
        duct = np.concatenate([side(outer), side(inner)[:, ::-1]])
        coarse = [side(round_mesh([(0.0, 1.0), (radius, 1.0), (radius, -1.0), (0.0, -1.0)], 18))
                  for radius in (0.297, 0.3)]
        fin, layer = box((0.0015, 0.5, 0.4)), box((0.001, 0.5, 0.4)) + [0.00125, 0.0, 0.0]
        far = np.concatenate([box((0.3, 2.0, 0.3)) - [0.0, 0.0, 0.5], fin])
        faces = fin[np.isclose(np.abs(fin[:, :, 0].sum(axis=1)), 0.00225)]
        right = faces[:, 0, 0] > 0.0
        inside = np.repeat([False, True], len(side(inner)))
        fin_side = np.concatenate([np.zeros(12, bool), fin[:, :, 0].min(axis=1) > 0.0])
        for name, mesh, area, wanted in (
                ("inside of a duct, by a coarse mesh", duct, coarse[0], inside),
                ("outside of a duct, by a coarse mesh", duct, coarse[1], ~inside),
                ("a side of a fin", far, faces[right], fin_side),
                ("a side of a fin, from inside", far, faces[right][:, ::-1], fin_side),
                ("a side of a fin, as a solid layer", far, layer, fin_side)):
            with self.subTest(name):
                shape = MeshShape(mesh @ turn, coated_area=area @ turn)
                np.testing.assert_array_equal(shape.skin, wanted)
                self.assertEqual(mesh_estimate._area_warning(shape), [])
        with self.assertRaises(InterruptedError):
            MeshShape(far, coated_area=faces, cancel_check=lambda: True)


class EndsWhileAsking:
    """Work that ends its process while it asks whether to stop. The threads wait until one has done so."""

    def __init__(self, file):
        self.file = Path(file)

    def __call__(self, part, cancel_check):
        if multiprocessing.parent_process() is None:
            until = time.monotonic() + 60.0
            while not self.file.exists() and time.monotonic() < until:
                time.sleep(0.01)
            return part
        steps = []

        def at_each_step(*_):
            steps.append(1)
            if len(steps) == 9:                 # an Event of multiprocessing holds its lock here
                self.file.touch()
                os._exit(1)
            return at_each_step

        sys.settrace(at_each_step)
        while True:
            cancel_check()


class SharedLooks(unittest.TestCase):
    """The looks of a long run in processes of their own."""

    LOOKS = toward(np.arange(2.0, 178.0, 4.0))

    def setUp(self):
        area = box()[:4]
        self.body = MeshBody(MeshShape(box(), coated_area=area))
        self.told, compute = [], mesh_estimate._Looks.__call__

        def slowly(work, at, cancel_check):         # in this process only
            self.told.append(at)
            time.sleep(0.05)
            return compute(work, at, cancel_check)

        # As many processes as asked for, however little memory other programs leave.
        memory = SimpleNamespace(available=16e9)
        for each in (mock.patch.object(look_workers, "WORTH_SECONDS", 0.0),
                     mock.patch.object(look_workers.psutil, "virtual_memory", return_value=memory),
                     mock.patch.object(mesh_estimate._Looks, "__call__", slowly)):
            each.start()
            self.addCleanup(each.stop)

    def run_with(self, workers, **options):
        self.told.clear()
        field = self.body.fields(self.LOOKS, [3.0, 5.0], impedance=[0.4 + 0.3j, 0.5],
                                 workers=workers, **options)
        return field, self.body.most_bounces, self.body.left_over

    def test_processes_find_the_same(self):
        parts, said = len(range(0, len(self.LOOKS), mesh_estimate._LOOKS_PER_TASK)), []
        wanted = self.run_with(1)
        self.assertEqual(len(self.told), parts)
        found = self.run_with(2, report=lambda *done: said.append(done))
        self.assertLess(len(self.told), parts)
        self.assertEqual(said, [(done, parts) for done in range(1, parts + 1)])
        for one, other in zip(wanted, found):
            np.testing.assert_allclose(one, other, rtol=1e-12)
        self.assertEqual(multiprocessing.active_children(), [])

    def test_a_run_without_its_processes_goes_on(self):
        wanted = self.run_with(1)[0]
        with mock.patch.object(look_workers, "ProcessPoolExecutor", side_effect=OSError("none here")):
            np.testing.assert_allclose(self.run_with(2)[0], wanted, rtol=1e-12)
        give = look_workers._Processes.give

        def give_and_end(processes, part):
            give(processes, part)
            for process in list(processes._pool._processes.values()):
                process.kill()

        with mock.patch.object(look_workers._Processes, "give", give_and_end):
            np.testing.assert_allclose(self.run_with(2)[0], wanted, rtol=1e-12)
        self.assertEqual(multiprocessing.active_children(), [])
        given = []

        def give_the_first(processes, part):
            """The first process works on a part when the second one cannot start."""
            given.append(part)
            if len(given) > 1:
                until = time.monotonic() + 60.0
                while not any(work.running() for work in processes._pool._pending_work_items.copy().values()):
                    self.assertLess(time.monotonic(), until)
                    time.sleep(0.01)
                raise OSError("no memory")
            give(processes, part)

        with mock.patch.object(look_workers._Processes, "give", give_the_first):
            np.testing.assert_allclose(self.run_with(2)[0], wanted, rtol=1e-12)
        self.assertGreater(len(given), 1)       # it is tried again if a thread hands in a part before
        self.assertEqual(multiprocessing.active_children(), [])

    def test_a_process_that_ends_while_it_asks_to_stop(self):
        """Nothing that it held keeps the run waiting."""
        kept = []
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "ended"
            run = threading.Thread(target=look_workers.share, daemon=True, args=(
                EndsWhileAsking(file), range(8), 2, lambda part, made: kept.append(made)))
            run.start()
            run.join(60.0)
            self.assertFalse(run.is_alive())
            self.assertTrue(file.exists())
        self.assertEqual(sorted(kept), list(range(8)))
        self.assertEqual(multiprocessing.active_children(), [])

    def test_a_process_that_ends_as_another_one_starts(self):
        """Python's pool has ended the others by then, and would wait for the new one for good."""
        wanted, found, pools, started = self.run_with(1)[0], [], [], []
        give, start = look_workers._Processes.give, SpawnProcess.start

        def give_from_the_pool(processes, part):
            pools[:] = [processes._pool]
            give(processes, part)

        def start_and_end_the_first(process):
            start(process)
            started.append(process)
            if len(started) == 2:
                started[0].kill()
                # Newer versions of Python notice it only after this start, and end the new process, too.
                until = time.monotonic() + 3.0
                while not pools[0]._broken and time.monotonic() < until:
                    time.sleep(0.01)
                time.sleep(0.1)

        with (mock.patch.object(look_workers._Processes, "give", give_from_the_pool),
              mock.patch.object(SpawnProcess, "start", start_and_end_the_first)):
            run = threading.Thread(target=lambda: found.append(self.run_with(2)[0]), daemon=True)
            run.start()
            run.join(60.0)
        stuck = run.is_alive()
        for process in started:
            process.kill()
        self.assertFalse(stuck)
        self.assertTrue(pools[0]._broken)
        np.testing.assert_allclose(found[0], wanted, rtol=1e-12)
        self.assertEqual(multiprocessing.active_children(), [])

    def test_cancel_ends_the_processes(self):
        said = []
        with self.assertRaises(InterruptedError):
            self.run_with(2, report=lambda *done: said.append(done), cancel_check=lambda: len(said) > 1)
        self.assertLess(len(said), 4)
        self.assertEqual(multiprocessing.active_children(), [])


class EstimateAdvice(unittest.TestCase):
    """The run time that the tab tells."""

    def test_the_run_time(self):
        words = estimate_advice.in_words
        self.assertEqual([words(s) for s in (3, 32, 89, 91, 3500, 6000, 35900, 4e6)],
                         ["a few seconds", "30 seconds", "90 seconds", "2 minutes", "58 minutes",
                          "1.7 hours", "10 hours", "1,111 hours"])
        shape = estimate_advice.shape_of(box())
        self.assertGreater(estimate_advice.measured_speed(shape).seconds(400, 9), 0.0)
        # A step that is an edge at some frequencies only. The trial looks take fewer of them.
        shape = estimate_advice.shape_of(round_mesh(
            [(0.0, 1.0), (0.1, 1.0), (0.1, 0.5), (0.101, 0.5), (0.101, 0.4), (0.1, 0.4), (0.1, 0.0), (0.0, 0.0)], 12))
        edges = estimate_advice.tried_edges(shape)
        self.assertTrue(len(edges[0].low.height))
        self.assertGreater(estimate_advice.measured_speed(shape, edges=edges).seconds(400, 9), 0.0)
        # By a clock that only the search for edges and the looks move. A coated one takes three times
        # as long here.
        now = [0.0]

        def edges_at(*_):
            now[0] += 7.0
            return mock.MagicMock()

        def fields(directions, frequencies, impedance, **_):
            once = 2.0 + 0.1 * len(frequencies)
            now[0] += 0.5 * len(frequencies) + len(directions) * once * (1 if impedance is None else 3)

        with mock.patch.object(mesh_estimate, "MeshBody", return_value=mock.Mock(
                    fields=fields, edges_at=edges_at)), \
                mock.patch.object(estimate_advice.time, "perf_counter", lambda: now[0]):
            for coated, look in ((False, 2.9), (True, 8.7)):
                speed = estimate_advice.measured_speed(shape, coated=coated)
                for cores, spent in ((1, 400 * look), (8, 1.0 + 400 * look / 8)):
                    self.assertAlmostEqual(
                        speed._replace(cores=cores).seconds(400, 9), 7.0 + 9 * 0.5 + spent, places=6)
                # Too short for processes.
                self.assertAlmostEqual(
                    speed._replace(cores=8).seconds(0.1, 9), 11.5 + 0.1 * look / 1.5, places=6)
        with self.assertRaises(InterruptedError):
            estimate_advice.measured_speed(shape, cancel_check=lambda: True)
        # The progress tells the time left, once it is known.
        clock, said = iter(np.arange(0.0, 1e4, 6.0)), []
        body = mock.Mock(fields=lambda directions, frequencies, report, **_: (
            [report(done, 4) for done in (1, 2, 3, 4)],
            np.zeros((len(directions), len(frequencies), 3), complex))[1],
            most_bounces=np.array([1]), left_over=np.zeros(1))
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(
                mesh_estimate, "MeshBody", return_value=body), mock.patch.object(
                mesh_estimate.time, "monotonic", lambda: next(clock)):
            write_stl(os.path.join(folder, "box.stl"), box())
            estimate_body_from_mesh(
                os.path.join(folder, "box.stl"), units="m", frequencies_ghz=[3.0],
                azimuths_deg=[0.0], elevations_deg=[0.0],
                output_grim=os.path.join(folder, "x.grim"),
                progress_callback=lambda done, total, text: said.append(text))
        self.assertIn("Solving, 20 seconds left", said)


class EstimateFile(shared.BuildFiles):
    """The written body file, and how a vehicle uses it."""

    GRID = dict(frequencies_ghz=[3.0], azimuths_deg=np.arange(0.0, 360.0, 30.0),
                elevations_deg=[-20.0, 5.0, 40.0])

    def estimate(self, name="estimate.grim", mesh="box.stl", **options):
        return estimate_body_from_mesh(self.dir / mesh, **{
            **self.GRID, "units": "meters", "output_grim": self.dir / name, **options})

    def test_the_file_is_a_marked_body(self):
        seen = []
        made = self.estimate(progress_callback=lambda done, total, text: seen.append((done, total)))
        self.assertEqual(seen, sorted(seen))
        self.assertEqual(seen[-1], (100, 100))
        payload = load(made["output"])
        self.assertEqual(list(payload["polarizations"]), ["VV", "HH", "VH"])
        record = mesh_estimate.mesh_estimate_record(payload)
        self.assertEqual((record["mesh"], record["mesh_units"], record["triangle_count"],
                          record["sharp_edge_count"]), ("box.stl", "meters", 12, 12))
        self.assertTrue(mesh_estimate.estimate_is_unchanged(payload, record))
        # Files from before bounces were counted hold one, and say so. Later ones held six.
        self.assertEqual(mesh_estimate.what_is_counted(record), "bare metal, all bounces")
        self.assertEqual(mesh_estimate.what_is_counted({}), "bare metal, one bounce")
        self.assertEqual(mesh_estimate.what_is_counted({"bounces": 6}), "bare metal, up to 6 bounces")
        self.assertIn("estimate from the mesh box.stl", str(payload["history"]))
        self.assertIn("not a full-wave result", fields.metadata_advisories(payload)[0])
        # At elevation 0, azimuth 90 sees the front face, +y, and azimuth 0 the right side, +x.
        made = self.estimate("cardinal.grim", azimuths_deg=[0.0, 90.0], elevations_deg=[0.0])
        broadside = 4.0 * np.pi * (np.array([1.0 * 0.2, 0.4 * 0.2]) * 3e9 / C0) ** 2
        np.testing.assert_allclose(4.0 * np.pi * np.abs(
            amplitude(load(made["output"]))[:, 0, 0, 0]) ** 2, broadside, rtol=0.15)
        # A mesh in other units gives the same body.
        write_stl(self.dir / "box_mm.stl", 1000.0 * box())
        other = self.estimate("mm.grim", "box_mm.stl", units="mm")
        np.testing.assert_allclose(amplitude(load(other["output"])), amplitude(payload), atol=1e-6)
        # The file keeps the names that the tabs know, whatever a script wrote.
        for given, kept in (("mm", "millimeters"), (" M", "meters"), ("in", "inches"), ("inch", "inches"),
                            ("ft", "feet"), ("feet", "feet")):
            made = self.estimate("units.grim", units=given)
            self.assertEqual(mesh_estimate.mesh_estimate_record(load(made["output"]))["mesh_units"], kept)
            self.assertIn(kept, UNIT_SCALE_M)

    def test_the_number_of_bounces(self):
        """All are followed unless a number is chosen, and the file says which it was."""
        write_stl(self.dir / "channel.stl", channel())
        look = dict(mesh="channel.stl", azimuths_deg=[45.0], elevations_deg=[0.0])
        fields = {}
        for chosen, wanted, count, words in (
                (None, None, 4, "all bounces (up to 4)"), (4, None, 4, "up to 4 bounces"),
                (3, "After 3 bounces", 3, "up to 3 bounces"), (1, None, 1, "one bounce")):
            with self.subTest(chosen=chosen):
                made = self.estimate(bounces=chosen, **look)
                payload = load(made["output"])
                record = mesh_estimate.mesh_estimate_record(payload)
                self.assertEqual((record["bounces"], record["all_bounces"]), (count, chosen is None))
                self.assertIn(f"bare metal, {words}", str(payload["history"]))
                fields[chosen] = amplitude(payload)
                told = [text for text in made["warnings"] if "goes on to bounce again" in text]
                self.assertEqual(len(told), 0 if wanted is None else 1)
                if told:
                    self.assertRegex(told[0], wanted + r", up to 100% .*Automatic bounces follow it\.")
        np.testing.assert_array_equal(fields[None], fields[4])
        # The few rays that never leave end at the most that are followed.
        with mock.patch.object(mesh_estimate, "MAX_BOUNCES", 3):
            made = self.estimate(**look)
        np.testing.assert_array_equal(amplitude(load(made["output"])), fields[3])
        self.assertIn("After 3 bounces", " ".join(made["warnings"]))
        self.assertNotIn("Automatic", " ".join(made["warnings"]))
        self.assertIn("up to 3 bounces", str(load(made["output"])["history"]))
        for bad in (0, 51, 2.5, True):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "whole number from 1 to 50"):
                self.estimate(bounces=bad)

    def test_warnings_and_refusals(self):
        # Wide azimuth steps are the user's choice, and need no warning.
        self.assertEqual(self.estimate()["warnings"], [])
        said = " ".join(self.estimate(frequencies_ghz=[1.0])["warnings"])
        self.assertIn("only 3.3 wavelengths long at 1 GHz", said)
        write_stl(self.dir / "open.stl", box()[:-1])
        self.assertIn("The mesh has holes", " ".join(self.estimate(mesh="open.stl")["warnings"]))
        write_stl(self.dir / "in.stl", box()[:-1, ::-1])
        self.assertIn("Turn on Flip mesh normals", " ".join(self.estimate(mesh="in.stl")["warnings"]))
        write_stl(self.dir / "round.stl", round_mesh(
            [(0.0, 0.5), (0.2, 0.499), (0.2, -0.499), (0.0, -0.5)], 16) @ CAD2AXIS)
        self.assertRegex(" ".join(self.estimate(mesh="round.stl", frequencies_ghz=[12.0])["warnings"]),
                         r"too coarse for 12 GHz.*good to 0\.31 GHz")
        for changed, text in ((dict(units=""), "units"), (dict(frequencies_ghz=[]), "frequencies"),
                              (dict(frequencies_ghz=[3.0, 2.0]), "low to high"),
                              (dict(azimuths_deg=[]), "Azimuths")):
            with self.subTest(changed), self.assertRaisesRegex(ValueError, text):
                self.estimate("refused.grim", **changed)
        self.assertFalse((self.dir / "refused.grim").exists())

    def test_a_coated_body(self):
        table = self.dir / "ram.csv"
        table.write_text("Frequency (GHz),Resistance (ohm),Reactance (ohm)\n2,100,140\n4,140,160\n")
        made = self.estimate("coated.grim", coating=table, elevations_deg=[0.0])
        self.assertEqual(made["warnings"], [])
        payload = load(made["output"])
        record = mesh_estimate.mesh_estimate_record(payload)
        self.assertEqual((record["coating"], len(record["coating_sha256"])), ("ram.csv", 64))
        self.assertEqual(record["limits"], mesh_estimate.LIMITS)
        words = "metal coated as in ram.csv, all bounces"
        self.assertIn(words, str(payload["history"]))
        self.assertIn(words, fields.metadata_advisories(payload)[0])
        # Straight on, all but the edges returns what the impedance halfway between the rows gives.
        bare = amplitude(load(self.estimate("bare.grim", elevations_deg=[0.0])["output"]))
        z = (120.0 + 150.0j) / coated_skin.ETA0
        np.testing.assert_allclose(
            amplitude(payload)[[0, 3], 0, 0, :2] / bare[[0, 3], 0, 0, :2], (1 - z) / (1 + z), atol=0.08)
        # Exactly 0 ohm is metal, along the skin as well, and at some frequencies alone too.
        looks = dict(azimuths_deg=[0.0, 30.0, 89.9, 90.0], elevations_deg=[0.0, 0.01, 40.0])
        (self.dir / "zero.csv").write_text(
            "Frequency (GHz),Resistance (ohm),Reactance (ohm)\n2,0,0\n3,0,0\n4,140,160\n")
        found = [amplitude(load(self.estimate("zero.grim", frequencies_ghz=[2.0, 3.0, 4.0], coating=file, **looks)[
            "output"])) for file in (None, self.dir / "zero.csv")]
        np.testing.assert_allclose(found[0][:, :, :2], found[1][:, :, :2], atol=1e-12)
        self.assertGreater(np.abs(found[0] - found[1])[:, :, 2].max(), 0.1)
        # Many frequencies are computed in parts, which changes nothing and takes less memory.
        many, seen = dict(coating=table, frequencies_ghz=np.linspace(2.0, 4.0, 7), elevations_deg=[0.0, 40.0]), []
        whole = amplitude(load(self.estimate("many.grim", **many)["output"]))
        with mock.patch.object(mesh_estimate, "_FREQUENCIES_AT_ONCE", 3), mock.patch.object(
                coated_skin, "CoatedEdges", side_effect=coated_skin.CoatedEdges) as tables:
            parts = self.estimate("many.grim", progress_callback=lambda done, *_: seen.append(done), **many)
        self.assertEqual([call.args[1].shape for call in tables.call_args_list], [(2, 3), (2, 3), (2, 1)])
        np.testing.assert_allclose(amplitude(load(parts["output"])), whole, atol=1e-12)
        self.assertEqual(seen, sorted(seen))
        plan = self.plan(made["output"])
        self.assertIn(words + ". The vehicle is an estimate too.", " ".join(plan.validation_warnings))
        for frequencies, text in (([1.0, 3.0], "covers 2 to 4 GHz. The run needs 1 to 3 GHz"),
                                  ([5.0], "covers 2 to 4 GHz. The run needs 5 GHz")):
            with self.assertRaisesRegex(ValueError, text):
                self.estimate("refused.grim", coating=table, frequencies_ghz=frequencies)
        table.write_text("frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n3e9,4,0,1,0\n")
        with self.assertRaisesRegex(ValueError, "resistance_ohm"):
            self.estimate("refused.grim", coating=table)
        self.assertFalse((self.dir / "refused.grim").exists())

    def test_a_body_that_is_coated_in_part(self):
        table, area = self.dir / "ram.csv", self.dir / "nose.stl"
        table.write_text("frequency_hz,resistance_ohm,reactance_ohm\n3e9,120,150\n")
        body = box()
        write_stl(self.dir / "box_mm.stl", 1000.0 * body)
        write_stl(area, 1000.0 * body[np.isclose(body[:, :, 1].min(axis=1), 0.5)])
        options = dict(mesh="box_mm.stl", units="mm", coating=table, elevations_deg=[0.0])
        made = self.estimate("part.grim", coated_area=area, **options)
        self.assertEqual(made["warnings"], [])
        payload = load(made["output"])
        record = mesh_estimate.mesh_estimate_record(payload)
        self.assertEqual((record["coated_area"], len(record["coated_area_sha256"]),
                          record["coated_share"]), ("nose.stl", 64, round(0.08 / 1.36, 6)))
        self.assertEqual(record["sharp_edge_count"], 12)
        self.assertIn("on the coated area only", record["model_scope"])
        self.assertEqual(record["limits"],
                         f"{mesh_estimate.LIMITS} {mesh_estimate.LIMITS_IN_PART}")
        words = ("bare metal, coated as in ram.csv on the area of nose.stl (5.88% of the skin), "
                 "all bounces")
        self.assertIn(words, str(payload["history"]))
        self.assertIn(words, " ".join(self.plan(made["output"]).validation_warnings))
        # Nose and tail return as those of a coated and of a bare body. The edges of the nose
        # have a coating on one of their faces only.
        whole = amplitude(load(self.estimate("whole.grim", **options)["output"]))
        bare = amplitude(load(self.estimate("bare.grim", **{**options, "coating": None})["output"]))
        part = amplitude(payload)
        for look, like, other in ((3, whole, bare), (9, bare, whole)):
            near, far = (np.abs(part - body)[look, 0, 0, :2].max() for body in (like, other))
            self.assertLess(near, 0.25 * far)
        share, size, said, _skin, coated = mesh_estimate.coated_share(self.dir / "box_mm.stl", area, "mm")
        self.assertEqual(coated.sum(), 2)
        self.assertEqual((round(share, 6), round(size, 6), said), (record["coated_share"], 0.08, []))
        with self.assertRaisesRegex(ValueError, "A coated area needs a coating"):
            self.estimate("refused.grim", coated_area=area, **{**options, "coating": None})
        write_stl(area, body[:2])
        with self.assertRaisesRegex(ValueError, "same units and at the same place"):
            self.estimate("refused.grim", coated_area=area, **options)
        self.assertFalse((self.dir / "refused.grim").exists())

    def test_a_material_for_each_block(self):
        ram, foam, area = self.dir / "ram.csv", self.dir / "foam.csv", self.dir / "nose.stl"
        ram.write_text("frequency_hz,resistance_ohm,reactance_ohm\n3e9,120,150\n")
        foam.write_text("frequency_hz,resistance_ohm,reactance_ohm\n3e9,60,-200\n")
        # The box of the other tests, in mm: its nose, its tail and the rest.
        nodes = 1000.0 * (CORNERS - 0.5) * [0.4, 1.0, 0.2]
        write_exodus(self.dir / "box.exo", nodes, [
            (1, "SHELL4", QUADS[[0, 2, 4]]), (2, "SHELL4", QUADS[[3]]), (3, "SHELL4", QUADS[[1]]),
            (4, "TRISHELL3", TOP)], ["sides", "nose", "tail", "roof"])
        write_stl(self.dir / "box_mm.stl", 1000.0 * box())
        write_stl(area, 1000.0 * box()[np.isclose(box()[:, :, 1].min(axis=1), 0.5)])
        options = dict(units="mm", elevations_deg=[0.0])

        def by_block(name, **files):
            return self.estimate(name, mesh="box.exo", block_coatings={
                block: files.get(block) for block in ("sides", "nose", "tail", "roof")}, **options)

        def by_mesh(name, **files):
            return amplitude(load(self.estimate(name, mesh="box_mm.stl", **files, **options)["output"]))

        def assert_same(made, wanted):
            # The two meshes list their faces in another order, which moves the edge table a bit.
            np.testing.assert_allclose(amplitude(load(made["output"])), wanted,
                                       atol=5e-4 * np.abs(wanted).max())

        whole, part, bare = (by_mesh("w.grim", coating=ram), by_mesh("p.grim", coating=ram, coated_area=area),
                             by_mesh("b.grim"))
        cases = {"one": (dict(nose=ram), part, "bare metal, coated as in ram.csv on nose (5.88% of the skin)"),
                 "all": (dict.fromkeys(("sides", "nose", "tail", "roof"), ram), whole,
                         "metal coated as in ram.csv"),
                 "none": ({}, bare, "bare metal")}
        for name, (files, wanted, words) in cases.items():
            with self.subTest(name):
                made = by_block(f"{name}.grim", **files)
                assert_same(made, wanted)
                self.assertIn(f" {words}, all bounces", str(load(made["output"])["history"]))

        # Two materials: nose-on returns what the one does, tail-on what the other does.
        made = by_block("two.grim", nose=ram, tail=foam, sides=foam)
        self.assertEqual(made["warnings"], [])
        payload = load(made["output"])
        record = mesh_estimate.mesh_estimate_record(payload)
        self.assertEqual([(b["name"], b["coating"], len(b["coating_sha256"] or "")) for b in record["blocks"]],
                         [("sides", "foam.csv", 64), ("nose", "ram.csv", 64), ("tail", "foam.csv", 64),
                          ("roof", None, 0)])
        self.assertEqual(record["coated_share"], round(0.96 / 1.36, 6))
        words = "bare metal, coated as in foam.csv on sides, tail and as in ram.csv on nose ("
        self.assertIn(words, " ".join(self.plan(made["output"], surface_mesh=str(self.dir / "box.exo"),
                                                surface_units="mm").validation_warnings))
        two, other = amplitude(payload), by_mesh("f.grim", coating=foam)
        for look, like, unlike in ((3, whole, other), (9, other, whole)):
            near, far = (np.abs(two - body)[look, 0, 0, :2].max() for body in (like, unlike))
            self.assertLess(near, 0.25 * far)

        for text, files in (("has no block fin. Its blocks are sides, nose, tail, roof", dict(fin=None)),
                            ("has a block without a material: tail, roof", dict(sides=None, nose=ram))):
            with self.subTest(text), self.assertRaisesRegex(ValueError, text):
                self.estimate("refused.grim", mesh="box.exo", block_coatings={
                    **({} if "without" in text else dict(sides=ram, nose=ram, tail=ram, roof=ram)), **files},
                    **options)
        with self.assertRaisesRegex(ValueError, "for the body or one for each block, not both"):
            self.estimate("refused.grim", mesh="box.exo", coating=ram, block_coatings={"nose": ram}, **options)
        with self.assertRaisesRegex(ValueError, "box_mm.stl holds no blocks"):
            self.estimate("refused.grim", mesh="box_mm.stl", block_coatings={"nose": ram}, **options)
        self.assertFalse((self.dir / "refused.grim").exists())

    def test_cancel_while_the_body_is_prepared(self):
        shape = MeshShape(np.concatenate([box((0.4, 1.0, 0.4)), slab(0.1, 0.7, 0.3, 0.02)]))
        with self.assertRaises(InterruptedError):
            MeshBody(shape, cancel_check=lambda: True)

    def test_a_finished_run_is_never_lost(self):
        """What keeps the file from being saved is said before the run, or the result kept."""
        for output, wanted in ((self.dir / "gone" / "a.grim", "No file can be saved in"),
                               (self.dir / "folder.grim", "is a folder")):
            (self.dir / "folder.grim").mkdir(exist_ok=True)
            seen = []
            with self.assertRaisesRegex(ValueError, wanted):
                self.estimate(output_grim=output, progress_callback=lambda *each: seen.append(each))
            self.assertEqual(seen, [])
        usual = self.estimate("usual.grim")
        self.assertEqual((usual["output"], usual["saved_elsewhere"]), (str(self.dir / "usual.grim"), ""))
        old, replace, make = self.dir / "old.grim", os.replace, tempfile.mkstemp
        old.write_text("precious")
        (self.dir / "old_2.grim").write_text("another")

        def held(source, target):
            if Path(target) == old:
                raise PermissionError(13, "in use")
            replace(source, target)

        def full(*options, prefix=None, dir=None, **more):
            # SciPy makes such files as well on Windows, with a prefix of bytes.
            if str(prefix).startswith(".old.") and Path(dir) == self.dir:
                raise OSError(28, "No space left on device")
            return make(*options, prefix=prefix, dir=dir, **more)

        (self.dir / "temporary").mkdir()
        for name, change, kept, why in (
                ("replace", held, self.dir / "old_3.grim", "old.grim could not be replaced (in use)."),
                ("mkstemp", full, self.dir / "temporary" / "old_2.grim",
                 f"The result could not be saved in {self.dir} (No space left on device).")):
            with self.subTest(name), mock.patch.object(
                    os if name == "replace" else tempfile, name, change), mock.patch.object(
                    tempfile, "gettempdir", return_value=str(self.dir / "temporary")):
                made = self.estimate("old.grim")
                self.assertEqual((made["output"], made["saved_elsewhere"]), (str(kept), why))
                np.testing.assert_array_equal(load(kept)["rcs_power"], load(usual["output"])["rcs_power"])
        self.assertEqual(old.read_text(), "precious")
        # A caller can keep a name for something else, up to the moment when the result is saved.
        for name, kept, why in (("free.grim", "free.grim", ""), ("new.grim", "new_3.grim", (
                "new.grim was saved by another program meanwhile, and is kept."))):
            made = self.estimate(name, may_write=lambda path: Path(path).name not in ("new.grim", "new_2.grim"))
            self.assertEqual((Path(made["output"]).name, made["saved_elsewhere"]), (kept, why))
        self.assertEqual([file.name for file in self.dir.rglob(".*")], [])

    def test_one_surface_in_two_blocks_needs_one_material(self):
        """Also where each block has nodes of its own. Their order must not decide."""
        ram, nodes = self.dir / "ram.csv", (CORNERS - 0.5) * [0.4, 1.0, 0.2]
        ram.write_text("frequency_hz,resistance_ohm,reactance_ohm\n1e9,100,140\n9e9,140,160\n")
        top = np.array([[4, 5, 6, 7]])
        cells = {"hull": np.array([*QUADS]), "roof": top, "patch": top + 8, "turned": top[:, ::-1] + 8}
        for names in (("hull", "roof", "patch"), ("patch", "hull", "roof")):
            write_exodus(self.dir / "twice.exo", np.concatenate([nodes, nodes]), [
                (number, "SHELL4", cells[name]) for number, name in enumerate(names, 1)], list(names))
            coated = {name: str(ram) if name == "patch" else None for name in names}
            with self.assertRaisesRegex(ValueError, "blocks (roof and patch|patch and roof) hold the same surface"):
                self.estimate(mesh="twice.exo", block_coatings=coated)
            # With one material it is one skin, as when it is drawn twice in one block.
            made = self.estimate("same.grim", mesh="twice.exo", block_coatings=dict.fromkeys(names))
            plain = self.estimate("plain.grim")
            np.testing.assert_allclose(load(made["output"])["rcs_power"], load(plain["output"])["rcs_power"],
                                       rtol=1e-6, atol=1e-7)
        # The two sides of a sheet are two surfaces.
        write_exodus(self.dir / "sheet.exo", np.concatenate([nodes, nodes]), [
            (1, "SHELL4", cells["roof"]), (2, "SHELL4", cells["turned"])], ["up", "down"])
        self.estimate("sheet.grim", mesh="sheet.exo", block_coatings={"up": str(ram), "down": None})

    def test_cancel_keeps_the_old_file(self):
        made = self.estimate()
        before = (self.dir / "estimate.grim").read_bytes()
        steps = []
        with self.assertRaises(InterruptedError):
            self.estimate(azimuths_deg=np.arange(0.0, 360.0, 2.0), cancel_check=lambda: len(steps) > 4,
                          progress_callback=lambda done, total, text: steps.append(done))
        self.assertEqual((self.dir / "estimate.grim").read_bytes(), before)
        self.assertEqual(made["output"], str(self.dir / "estimate.grim"))
        self.assertEqual([path.name for path in self.dir.glob(".*")], [])
        # Many frequencies do not delay it: it is asked for at each one of a look.
        asked = []
        body = MeshBody(MeshShape(box()), bounces=1)
        with self.assertRaises(InterruptedError):
            body.fields(toward(45.0), np.linspace(1.0, 3.0, 200), workers=1,
                        cancel_check=lambda: asked.append(1) or len(asked) > 20)
        self.assertLess(len(asked), 30)

    def test_a_mesh_with_triangles_that_have_no_area(self):
        a, b, c = box()[0]
        middle = 0.5 * (a + b)
        write_stl(self.dir / "cad.stl", np.concatenate(
            [box()[1:], [[a, middle, c], [middle, b, c], [a, b, middle], [a, b, b]]]))
        body = self.estimate(mesh="cad.stl")
        self.assertEqual(body["warnings"], [])
        plan = self.plan(body["output"], surface_mesh=str(self.dir / "cad.stl"))
        self.assertFalse([text for text in plan.validation_warnings if "boundary" in text])
        other = self.plan(self.estimate("plain.grim")["output"], "other.grim")
        np.testing.assert_allclose(amplitude(self.features(plan)), amplitude(self.features(other)),
                                   atol=1e-9)

    def test_a_vehicle_on_an_estimated_body(self):
        body = self.estimate()["output"]
        plan = self.plan(body)
        said = " ".join(plan.validation_warnings)
        self.assertIn("is a physical-optics estimate from the mesh box.stl", said)
        self.assertIn("The vehicle is an estimate too.", said)
        self.assertNotIn(mesh_estimate.LIMITS, said)
        self.assertNotIn("same axes as the mesh", said)
        self.assertNotIn("Nothing in the files states it", said)
        workflow.execute_feature_assembly(plan)
        built = load(plan.output_path)
        self.assertEqual(mesh_estimate.mesh_estimate_record(built)["mesh"], "box.stl")
        self.assertIn("not a full-wave result", " ".join(fields.metadata_advisories(built)))
        with self.assertRaisesRegex(ValueError, "it is not turned by -90 deg from the mesh"):
            self.plan(body, nose_azimuth_deg=0.0)
        with self.assertRaisesRegex(ValueError, "estimated with its mesh in meters"):
            self.plan(body, surface_units="mm")

        def shifted(payload):       # as Plotting does it
            payload["azimuths"] = payload["azimuths"] + 30.0
            del payload["assembly_angular_coordinate_contract"]
        moved = self.rewrite(body, "moved.grim", shifted)
        self.assertIn("The file does not say how it counts azimuth", " ".join(self.plan(moved).validation_warnings))
        self.assertEqual(self.plan(moved, nose_azimuth_deg=120.0).radar_grid["axis_az_deg"], 120.0)
        self.moved(body, "away.grim", x=0.0254)
        with self.assertRaisesRegex(ValueError, "^away.grim was moved with Phase Center, but its mesh "
                                                "was not.*Choose the file from before the move"):
            self.plan(self.dir / "away.grim")
        write_stl(self.dir / "wider.stl", box((0.41, 1.0, 0.2)))
        self.assertIn("estimated from another mesh (box.stl) than wider.stl", " ".join(
            self.plan(body, surface_mesh=str(self.dir / "wider.stl"),
                      line_locations_csv=None, line_datasets={}).validation_warnings))

    def test_azimuth_counts_in_the_axes_of_the_mesh(self):
        """As phi from +x with the theta and phi vectors of any solver that is run on the mesh."""
        # A wing on the right only. The file rounds its corners.
        write_stl(self.dir / "winged.stl", np.concatenate([box(), slab(0.2, 0.6, 0.12, 0.016)]))
        body = read_surface_mesh(self.dir / "winged.stl")
        looks = np.arange(-180.0, 180.0, 15.0)
        phi = self.estimate("phi.grim", "winged.stl", azimuths_deg=looks)
        same = amplitude(load(phi["output"]))
        self.assertEqual(mesh_estimate.nose_azimuth_of(load(phi["output"])), 90.0)
        az, theta = np.radians(looks), np.pi / 2 - np.radians(self.GRID["elevations_deg"][0])
        sin, cos, one = np.sin(az), np.cos(az), np.ones(len(az))
        along = np.stack([np.sin(theta) * cos, np.sin(theta) * sin, np.cos(theta) * one], 1)
        table = np.stack([np.stack([np.cos(theta) * cos, np.cos(theta) * sin, -np.sin(theta) * one], 1),
                          np.stack([-sin, cos, 0.0 * one], 1)], 1)       # theta and phi vectors
        own = np.stack(fields._pol_unit_vectors(to_axis_frame(along)), 1) @ CAD2AXIS
        field = MeshBody(MeshShape(to_axis_frame(body))).fields(to_axis_frame(along), [3.0])[:, 0]
        turn = np.einsum("npk,nik->npi", table, own)
        field = turn @ field[:, [[0, 2], [2, 1]]] @ np.swapaxes(turn, 1, 2)
        for channel, wanted in enumerate((field[:, 0, 0], field[:, 1, 1], field[:, 0, 1])):
            np.testing.assert_allclose(same[:, 0, 0, channel], wanted, atol=2e-6 * np.abs(field).max())
        # Files from before counted from the nose. They say so, and are read that way.
        with mock.patch.object(mesh_estimate, "NOSE_AZIMUTH_DEG", 0.0):
            ahead = self.estimate("ahead.grim", "winged.stl", azimuths_deg=looks - 90.0)
        self.assertEqual(mesh_estimate.nose_azimuth_of(load(ahead["output"])), 0.0)
        np.testing.assert_allclose(same, amplitude(load(ahead["output"])), atol=1e-6 * np.abs(same).max())
        # Assembly reads how each lies on the mesh, and places the parts there.
        options = dict(surface_mesh=str(self.dir / "winged.stl"))
        plan = self.plan(phi["output"], "phi_vehicle.grim", **options)
        self.assertEqual(plan.radar_grid["axis_az_deg"], 90.0)
        self.assertNotIn("same axes as the mesh", " ".join(plan.validation_warnings))
        other = self.plan(ahead["output"], "ahead_vehicle.grim", **options)
        field = amplitude(self.features(plan))
        self.assertGreater(np.abs(field).max(), 0.0)
        np.testing.assert_allclose(field, amplitude(self.features(other)), atol=1e-6 * np.abs(field).max())
        with self.assertRaisesRegex(ValueError, "not turned by -90 deg from the mesh. Leave the body's turn from the mesh blank"):
            self.plan(phi["output"], nose_azimuth_deg=0.0, **options)

        # A crop keeps what the file says of its axes.
        def cropped(payload):
            for key in [key for key, value in payload.items() if value.ndim == 4]:
                payload[key] = payload[key][:12]
            payload["azimuths"] = payload["azimuths"][:12]
        parts = [self.rewrite(made["output"], name, cropped) for made, name in ((phi, "part.grim"), (ahead, "part_0.grim"))]
        for part, azimuth in zip(parts, (90.0, 0.0)):
            for entered in (None, azimuth):
                plan = self.plan(part, "part_vehicle.grim", nose_azimuth_deg=entered, **options)
                self.assertEqual(plan.radar_grid["axis_az_deg"], azimuth)
                self.assertNotIn("deg from the mesh", " ".join(plan.validation_warnings))
                self.assertNotIn("same axes as the mesh", " ".join(plan.validation_warnings))
        plan = self.plan(parts[0], nose_azimuth_deg=0.0, **options)
        self.assertEqual(plan.radar_grid["axis_az_deg"], 0.0)
        self.assertIn("part.grim says that it is not turned from the mesh, but it was entered as turned by -90 deg",
                      " ".join(plan.validation_warnings))
        # What moves the azimuths in Plotting keeps the record, but not the contract on the angles.
        for name in ("part.grim", "part_0.grim"):
            moved = self.rewrite(self.dir / name, "moved.grim",
                                 lambda payload: payload.pop("assembly_angular_coordinate_contract"))
            plan = self.plan(moved, "part_vehicle.grim", **options)
            self.assertEqual(plan.radar_grid["axis_az_deg"], 90.0)
            self.assertIn("The file does not say how it counts azimuth. Enter 0 to confirm this, or -90 if its "
                          "azimuth 0 is at +y.", " ".join(plan.validation_warnings))
        # A shift there and back drops the contract too, but the looks are those that were solved.
        back = self.rewrite(phi["output"], "back.grim",
                            lambda payload: payload.pop("assembly_angular_coordinate_contract"))
        plan = self.plan(back, "back_vehicle.grim", **options)
        self.assertEqual(plan.radar_grid["axis_az_deg"], 90.0)
        self.assertNotIn("same axes as the mesh", " ".join(plan.validation_warnings))
        self.plan(back, "back_vehicle.grim", nose_azimuth_deg=90.0, **options)
        with self.assertRaisesRegex(ValueError, "Leave the body's turn from the mesh blank"):
            self.plan(back, nose_azimuth_deg=0.0, **options)


if __name__ == "__main__":
    unittest.main()
