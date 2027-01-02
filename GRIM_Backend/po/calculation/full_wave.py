"""A body solved in full wave: the currents of its whole skin at once.

So it has every wave that the estimate misses, such as those that run along and around a body and
its fins. Even triangles are made on the skin of the mesh, and all of them act on all others, so the
memory grows with the fourth power of the frequency and the time with up to the sixth. See
GRIM_Backend/docs/FULL_WAVE.md.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import ctypes
from functools import lru_cache
import math
import multiprocessing
from pathlib import Path
import platform
import threading
import time
from typing import NamedTuple

import numpy as np
import psutil

from GRIM_Backend.po.calculation.ringing import Ringing
from ghost_backend.assembly.line_expansion import C0, _pol_unit_vectors

# The side that the triangles aim at, in wavelengths: the long one, and down to the short one where
# that leaves the body below so many unknowns. No side is longer than about 1.4 of it. A body that is
# small to the wave gets at least the last number of unknowns, for its shape.
_SIDE, _FINE, _FEW, _LEAST = 0.22, 0.11, 12000, 2000
# How far the triangles may leave the skin of the mesh, per side, and the turn that makes an edge.
_ALLOW, _SHARP_DEG = 0.03, 22.0
_ROUNDS = 6
# The currents peak at edges that turn outward by more than this, and at tips and corners, where the angles
# fall short of a full turn by more than the second number. The sides of a round body drawn with nine or more
# turn by less.
_CUT_DEG, _TIP = 42.0, 0.5
# The triangles there are cut at this part of their height, but no side below the second, per wanted side.
_CUT, _SHORTEST = 0.33, 0.15
# The least resistance of the inner side of a coating, per size of its impedance, but no more than the second number
# times that of free space. It is the conductance where the impedance is larger than that of free space.
_LOSS, _MOST_LOSS = 0.3, 0.1
# Waves along a coating that lose more than this per 1/k are gone before they matter, and no triangles
# are finer for one than by the second number.
_DAMPED, _FINEST = 0.5, 2.5
# How much longer a pair of triangles takes on coated skin, over that on metal.
_COATED_PAIR = 1.0
# Solids nearer to each other than this, per body size, touch.
_MEET = 1e-5
# Frequencies this near to each other are solved on the same triangles.
_ALIKE = 0.95
# So many looks at once, and triangles whose rows are filled at once.
_LOOKS, _ROWS = 256, 48
# Triangles for each square of a side on the skin, and for each side along a sharp edge, about: before they are
# cut there, which the side goes by, and after it.
_ON_SKIN, _AT_EDGES, _AT_CUT_EDGES = 2.6, 10.0, 20.0
# Seconds until the process has started and has its triangles, about.
_START = 5.0
# What the process needs besides the matrix and the looks.
_PROCESS_BYTES = 400 * 1024 ** 2
_NOT_CLOSED = ("Full wave needs a closed skin, in which every side of a triangle meets one other. ")


@lru_cache(maxsize=1)
def _library():
    """The compiled part. Its source, and how it is built, stand beside it."""
    system, machine = platform.system().lower(), platform.machine().lower()
    name = {"windows": "full_wave.windows-amd64.dll", "linux": "full_wave.linux-x86_64.so"}.get(system)
    if name is None or machine not in ("amd64", "x86_64"):
        raise ValueError("Full wave runs on Windows and Linux computers with 64-bit Intel or AMD processors only.")
    try:
        library = ctypes.CDLL(str(Path(__file__).parent / "native" / name))
    except OSError as exc:
        raise ValueError(f"Full wave cannot start, as {name} cannot be loaded ({exc}).") from exc
    points = _toward_the_sides(4)
    library.fw_points(_at(points), len(points))
    library.fw_mesh.restype = ctypes.c_void_p
    library.fw_mesh_take.argtypes = [ctypes.c_void_p] * 4
    library.fw_mesh_beside.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
    library.fw_mesh_free.argtypes = [ctypes.c_void_p]
    return library


def _at(array):
    return None if array is None else array.ctypes.data_as(ctypes.c_void_p)


def _toward_the_sides(count):
    """Points of a triangle, dense at its sides, with their weights: (points, 4)."""
    x, w = np.polynomial.legendre.leggauss(count)
    x, w = 0.5 * (x + 1.0), 0.5 * w
    out = 1.0 - (1.0 - x) ** 2                  # from the middle to a side
    found = []
    for side in range(3):
        for a, wa in zip(out, 2.0 * (1.0 - x) * w):
            for b, wb in zip(x, w):
                point = np.full(3, (1.0 - a) / 3.0)
                point[side] += a * (1.0 - b)
                point[(side + 1) % 3] += a * b
                found.append([*point, 2.0 / 3.0 * a * wa * wb])
    return np.array(found)


class Skin(NamedTuple):
    """The closed skin of a body: ``faces`` number their three ``points``, with the outer side to the
    right hand. ``part`` numbers the solid of each, and ``coat`` what covers it. ``beside`` (faces, 7) is how
    far outside its seven points the drawn skin lies that an even triangle stands for."""

    points: np.ndarray
    faces: np.ndarray
    part: np.ndarray
    coat: np.ndarray
    beside: np.ndarray = None

    @property
    def triangles(self):
        return self.points[self.faces]


def skin_of(shape, cancel_check=None):
    """The skin of a ``MeshShape``; ValueError where it cannot be solved in full wave."""
    from GRIM_Backend.geometry.orientation import welded

    _library()                                  # or say now that it cannot be loaded
    if shape.open_part_count:
        raise ValueError(_NOT_CLOSED + (
            "This mesh has holes." if shape.part_count == 1 else
            f"{shape.open_part_count} of the {shape.part_count} parts of this mesh have holes."))
    corner = welded(shape.triangles, shape.extent)
    # Solids that share a corner or a side have it each for itself.
    _, first, number = np.unique(corner.ravel() * shape.part_count + np.repeat(shape.part, 3),
                                 return_index=True, return_inverse=True)
    faces = number.reshape(-1, 3).astype(np.int32)
    begin, end = (each.ravel().astype(np.int64) for each in (faces, faces[:, [1, 2, 0]]))
    ways = np.sort(begin * len(first) + end)
    if (np.diff(ways) == 0).any() or not np.array_equal(ways, np.sort(end * len(first) + begin)):
        raise ValueError(_NOT_CLOSED + "Here more than two meet at some sides.")
    seen = np.ones(len(faces), bool)
    if shape.part_count > 1:
        _refuse_crossing(shape, cancel_check)
        seen = _outermost(shape)
    used, faces = np.unique(faces[seen], return_inverse=True)
    skin = Skin(shape.triangles.reshape(-1, 3)[first[used]], faces.reshape(-1, 3).astype(np.int32),
                shape.part[seen].astype(np.int32), shape.skin[seen].astype(np.int32))
    if _touches(skin, _MEET * shape.extent):
        raise _joined_needed()
    return skin


def _outermost(shape):
    """Which triangles belong to no solid that lies inside another one: no current gets there."""
    from GRIM_Backend.geometry.orientation import _surrounded

    parts = [shape.triangles[shape.part == part] for part in range(shape.part_count)]
    low, high = (np.array([way(part.reshape(-1, 3), axis=0) for part in parts]) for way in (np.min, np.max))
    inside = [part for part in range(len(parts)) if any(
        _surrounded(parts[part][0, 0], parts[other]) > 0.5
        for other in np.flatnonzero((low < low[part]).all(axis=1) & (high > high[part]).all(axis=1)))]
    return ~np.isin(shape.part, inside)


def _joined_needed():
    return ValueError(
        "Full wave needs one skin around solids that touch, nearly touch or run into each other. Join "
        "them to one solid in CAD.")


def _refuse_crossing(shape, cancel_check):
    """Solids that run into each other: a side of one goes through the skin of another."""
    from ghost_backend.geometry.occlusion import Occluder

    begin = shape.triangles.reshape(-1, 3)
    way = shape.triangles[:, [1, 2, 0]].reshape(-1, 3) - begin
    length = np.linalg.norm(way, axis=1)
    slack = 1e-6 * shape.extent
    hit, reach = Occluder(shape.triangles).nearest(begin, way / length[:, None], slack, cancel_check)
    through = (hit >= 0) & (reach < length - slack)
    through[through] = shape.part[hit[through]] != np.repeat(shape.part, 3)[through]
    if through.any():
        raise _joined_needed()


def even(skin, side, stop=None):
    """The same skin in even triangles with sides of about this length, finer at sharp edges, as a ``Skin``.
    ``stop`` is a ``ctypes.c_int`` that ends it when it is set to 1. ValueError if solids are too near."""
    library = _library()
    stop = ctypes.c_int(0) if stop is None else stop
    # An edge stays where the solid or what covers it changes, too.
    number = np.ascontiguousarray(skin.part * (int(skin.coat.max()) + 1) + skin.coat, dtype=np.int32)
    points, faces = np.ascontiguousarray(skin.points, dtype=float), np.ascontiguousarray(skin.faces, dtype=np.int32)
    still_open, found, count = ctypes.c_int(0), ctypes.c_int(0), ctypes.c_int(0)
    mesh = library.fw_mesh(
        _at(points), len(points), _at(faces), len(faces), _at(number), ctypes.c_double(side),
        ctypes.c_double(_ALLOW * side), ctypes.c_double(math.cos(math.radians(_SHARP_DEG))), _ROUNDS,
        ctypes.byref(stop), ctypes.byref(still_open), ctypes.byref(found), ctypes.byref(count))
    if not mesh:
        if stop.value:
            raise InterruptedError
        raise ValueError(_NOT_CLOSED) if still_open.value else MemoryError
    points, faces = np.empty((found.value, 3)), np.empty((count.value, 3), np.int32)
    number = np.empty(count.value, np.int32)
    try:
        if library.fw_mesh_take(mesh, _at(points), _at(faces), _at(number)):
            raise MemoryError
        part, coat = np.divmod(number, int(skin.coat.max()) + 1)
        if _touches(found := Skin(points, faces, part, coat), 2.0 * _ALLOW * side):
            raise _joined_needed()
        found = _finer_at_edges(found, _SHORTEST * side)
        beside, corners = np.empty((len(found.faces), 7)), np.ascontiguousarray(found.triangles)
        library.fw_mesh_beside(mesh, _at(corners), len(corners), _at(beside))
        return found._replace(beside=beside)
    finally:
        library.fw_mesh_free(mesh)


def _finer_at_edges(skin, shortest):
    """The skin with a first row of low triangles along its sharp edges that turn outward and around its tips
    and corners. It keeps its shape. Sides below ``shortest`` stay whole."""
    points, faces, corner = skin.points, skin.faces, skin.triangles
    way = np.roll(corner, -1, axis=1) - corner              # from each corner to the next one
    normal = np.cross(way[:, 0], way[:, 1])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    way /= np.linalg.norm(way, axis=2)[..., None]
    angle = np.arccos(np.clip(-(way * np.roll(way, 1, axis=1)).sum(axis=2), -1.0, 1.0))
    tip = 2.0 * math.pi - np.bincount(faces.ravel(), angle.ravel(), len(points)) > _TIP
    # The sides: their ends, the number of the one across from each corner, and the two corners across from it.
    begin, end = np.roll(faces, -1, axis=1).ravel(), np.roll(faces, 1, axis=1).ravel()
    _, first, number = np.unique(np.minimum(begin, end).astype(np.int64) * len(points) + np.maximum(begin, end),
                                 return_index=True, return_inverse=True)
    begin, end, across = begin[first], end[first], np.argsort(number.ravel(), kind="stable").reshape(-1, 2)
    one, other = normal[across // 3].swapaxes(0, 1)
    edge = (one * other).sum(axis=1) < math.cos(math.radians(_CUT_DEG))
    outward = edge & (((points[faces.ravel()[across[:, 1]]] - points[begin]) * one).sum(axis=1) < 0.0)
    at_edge = np.zeros(len(points), bool)
    at_edge[begin[outward]] = at_edge[end[outward]] = True
    # Those that leave a tip are cut near it, even along an edge, and others where they leave an edge.
    from_tip = tip[begin] | tip[end]
    from_begin, from_end = np.where(from_tip, (tip[begin], tip[end]), (at_edge[begin], at_edge[end]) & ~edge)
    cut = (from_begin | from_end) & (np.linalg.norm(points[begin] - points[end], axis=1) > shortest)
    begin, end = points[begin[cut]], points[end[cut]]
    at = np.where(from_begin & from_end, 0.5, np.where(from_begin, _CUT, 1.0 - _CUT))[cut, None]
    new = np.full(len(cut), -1, np.int32)
    new[cut] = np.arange(len(points), len(points) + len(begin))
    return _divided(skin._replace(points=np.concatenate([points, begin + at * (end - begin)])),
                    new[number].reshape(-1, 3))


# Into what a triangle is divided, by its corners 0 to 2 and the new points 3 to 5 across from them: with no
# side cut, only the one across from 0, all but that one, with either diagonal of the rest, and all.
_PIECES = (((0, 1, 2),), ((0, 1, 3), (0, 3, 2)), ((0, 5, 4), (5, 1, 4), (1, 2, 4)),
           ((0, 5, 4), (5, 1, 2), (5, 2, 4)), ((0, 5, 4), (1, 3, 5), (2, 4, 3), (3, 4, 5)))


def _divided(skin, new):
    """The skin with some sides cut: ``new`` numbers the point on the side across from each corner, or is -1."""
    count = (new >= 0).sum(axis=1)
    turn = ((new < 0) == (count == 2)[:, None]).argmax(axis=1)[:, None] + np.arange(3)
    corner = np.hstack([np.take_along_axis(each, turn % 3, axis=1) for each in (skin.faces, new)])
    place = skin.points[corner]
    longer = np.linalg.norm(place[:, 1] - place[:, 4], axis=1) > np.linalg.norm(place[:, 2] - place[:, 5], axis=1)
    kind = count + ((count == 3) | (count == 2) & longer)
    old = [np.repeat(np.flatnonzero(kind == each), len(pieces)) for each, pieces in enumerate(_PIECES)]
    faces = [corner[kind == each][:, pieces].reshape(-1, 3) for each, pieces in enumerate(_PIECES)]
    old = np.concatenate(old)
    order = np.argsort(old, kind="stable")          # neighbors stay together
    return skin._replace(faces=np.concatenate(faces)[order], part=skin.part[old[order]], coat=skin.coat[old[order]])


def _touches(skin, reach):
    """Whether two solids come nearer to each other than this."""
    if skin.part.max() == 0:
        return False
    found = _library().fw_contact(_at(np.ascontiguousarray(skin.triangles)), len(skin.faces),
                                  _at(np.ascontiguousarray(skin.part, dtype=np.int32)), ctypes.c_double(reach))
    if found < -1:
        raise MemoryError
    return found >= 0


def _unknowns(skin, coated=None):
    """(triangles, 3) numbers of the currents that cross the side across from each corner, from 1, with
    the sign of their way through it: the electric ones, the magnetic ones or None, and how many there
    are. A magnetic one runs on coated skin only, and does not cross its border with metal."""
    begin, end = np.roll(skin.faces, -1, axis=1).ravel(), np.roll(skin.faces, 1, axis=1).ravel()
    side = np.minimum(begin, end).astype(np.int64) * len(skin.points) + np.maximum(begin, end)
    found, number = np.unique(side, return_inverse=True)
    number, count = number.ravel(), len(found)
    sign = np.where(begin < end, 1, -1).astype(np.int32)
    electric = ((number + 1) * sign).reshape(-1, 3).astype(np.int32)
    if coated is None or not coated.any():
        return electric, None, count
    both = np.bincount(number, np.repeat(coated, 3)) == 2
    magnetic = np.where(both, count + np.cumsum(both), 0)[number] * sign
    return electric, magnetic.reshape(-1, 3).astype(np.int32), count + int(both.sum())


def _coat(z):
    """What ``fw_rows`` needs of the impedances of the triangles, zero for metal.

    The closed skin has a field inside, too, which must be zero. It is, as the inner side of a coating
    has an impedance as well and takes its energy, if it has enough loss. With too little the wave that the coating
    guides runs along both sides in step, and uneven triangles let one leak into the other."""
    outside = np.where(z == 0.0, 1.0, z)
    large = np.abs(outside) > 1.0
    inside = np.where(large, 1.0 / outside, outside)
    inside = np.maximum(inside.real, np.minimum(_LOSS * np.abs(inside), _MOST_LOSS)) + 1j * inside.imag
    inside = np.where(large, 1.0 / inside, inside)
    both, found = outside + inside, np.zeros((len(z), 3), complex)
    found[:] = np.stack([z * inside / both, 1.0 / both, 0.5 * (inside - z) / both], axis=1)
    found[z == 0.0] = 0.0
    return np.ascontiguousarray(found.view(float).reshape(-1, 6))


class System:
    """The equations of a body on given triangles at one frequency, and their solution.

    ``impedance`` is that of the skin over that of free space for each number in ``skin.coat``, with zero
    for metal. Without it all is metal."""

    def __init__(self, skin, frequency_ghz, threads=1, impedance=None):
        self.skin, self.corners = skin, np.ascontiguousarray(skin.triangles, dtype=float)
        self.beside = None if skin.beside is None else np.ascontiguousarray(skin.beside, dtype=float)
        self.k = 2.0 * math.pi * frequency_ghz * 1e9 / C0
        z = np.zeros(len(skin.faces), complex) if impedance is None else np.asarray(impedance, complex)[skin.coat]
        self.electric, self.magnetic, self.size = _unknowns(skin, z != 0.0)
        self.metal = int(np.abs(self.electric).max())       # so many electric currents, before the others
        self.coat, self.bare = None if self.magnetic is None else _coat(z), z == 0.0
        self.threads = threads
        self.matrix = self.factors = self.ringing = None

    def against_all(self, some, place, turned=False):
        """Some triangles against every one: the rows that they add to, and what. ``place`` has the row of
        each unknown, from 1 on, or -1."""
        magnetic = None if turned else self.magnetic
        currents = [self.electric] if magnetic is None else [self.electric, magnetic]
        rows, into = np.unique(place[np.abs([each[some] for each in currents])], return_inverse=True)
        first = int(rows[0] < 0)
        into = np.ascontiguousarray(into.reshape(len(currents), -1, 3) - first, dtype=np.int32)
        found = np.zeros((len(rows) - first, self.size), np.complex64)
        if _library().fw_rows(
                _at(self.corners), ctypes.c_int64(len(self.corners)), _at(self.electric), _at(self.magnetic),
                _at(self.coat), _at(self.beside), _at(some.astype(np.int64)), ctypes.c_int64(len(some)), _at(into[0]),
                None if magnetic is None else _at(into[1]), ctypes.c_int64(self.size), ctypes.c_double(self.k),
                int(turned), _at(found)):
            raise MemoryError
        return rows[first:], found

    def rows(self, numbers, turned=False, told=lambda share: None):
        """The rows of these unknowns, or with ``turned`` those of the turned magnetic equation for currents on
        bare metal. ``told`` hears the share that is done."""
        place = np.full(self.size + 1, -1, np.int32)        # the first is no current
        place[numbers + 1] = np.arange(len(numbers))
        currents = [self.electric] if turned or self.magnetic is None else [self.electric, self.magnetic]
        wanted = np.flatnonzero(np.any([(place[np.abs(each)] >= 0).any(axis=1) for each in currents], axis=0))
        found, lock, done = np.zeros((len(numbers), self.size), np.complex64), threading.Lock(), [0]

        def add(first):
            some = wanted[first:first + _ROWS]
            rows, part = self.against_all(some, place, turned)
            with lock:
                found[rows] += part
                done[0] += len(some)
                told(done[0] / len(wanted))

        with ThreadPoolExecutor(self.threads) as pool:
            for _ in pool.map(add, range(0, len(wanted), _ROWS)):
                pass
        return found

    def waves(self, *looks, numbers=None):
        """(2, looks, unknowns): the right sides of the equations for a wave from each look, first with V and
        then with H. ``looks`` are the ways toward the radar, and V and H. With ``numbers`` those of ``rows`` with
        ``turned``."""
        corners, electric, magnetic, size = self.corners, self.electric, self.magnetic, self.size
        if turned := numbers is not None:
            place = np.zeros(size + 1, np.int32)
            place[numbers + 1] = np.arange(1, len(numbers) + 1)
            electric = np.sign(electric) * place[np.abs(electric)]
            some = electric.any(axis=1)
            corners, electric, magnetic, size = corners[some], electric[some], None, len(numbers)
        steps = np.linspace(0, len(looks[0]), min(self.threads, len(looks[0])) + 1).astype(int)
        found = np.empty((2, len(looks[0]), size), complex)

        def some_looks(begin, end):
            # V and H lie apart in the results, so they come one after the other here.
            out = np.zeros((2, end - begin, size), complex)
            _library().fw_waves(
                _at(corners), ctypes.c_int64(len(corners)), _at(electric), _at(magnetic),
                *(_at(each[begin:end]) for each in looks), ctypes.c_int64(end - begin), ctypes.c_int64(size),
                ctypes.c_double(self.k), int(turned), _at(out))
            found[:, begin:end] = out

        with ThreadPoolExecutor(self.threads) as pool:
            list(pool.map(some_looks, steps[:-1], steps[1:]))
        return found

    def fill(self, told=lambda share: None):
        """Every triangle against every other. ``told`` hears the share that is done."""
        self.matrix = self.rows(np.arange(self.size), told=told)

    def factor(self):
        from scipy.linalg.lapack import cgetrf

        # Its rows are the columns that the library wants, so it works in place.
        self.factors, self.order, problem = cgetrf(self.matrix.T, overwrite_a=True)
        self.matrix = None
        if problem:
            raise ArithmeticError("The equations of this body have no solution at this frequency.")
        if self.bare.any():
            self.ringing = Ringing(self)

    def solved(self, sides):
        """The currents for these right sides, (unknowns, some), which are used up."""
        from scipy.linalg.lapack import cgetrs

        return cgetrs(self.factors, self.order, sides, trans=1, overwrite_b=True)[0]

    def fields(self, directions, told=lambda share: None):
        """(looks, 3): F of VV, HH and VH in meters, in the frame of the mesh."""
        looks = [np.ascontiguousarray(each, dtype=float) for each in (directions, *_pol_unit_vectors(directions))]
        result = np.empty((len(directions), 3), complex)
        for first in range(0, len(directions), _LOOKS):
            some = [each[first:first + _LOOKS] for each in looks]
            wave = self.waves(*some)
            current = self.solved(wave.reshape(-1, self.size).astype(np.complex64).T)
            wave[..., self.metal:] *= -1.0          # what a magnetic current sends has the other sign
            left = None
            if self.ringing is not None:
                current, left = self.ringing.cleared(current, wave, some)
            current = current.T.reshape(wave.shape)
            for column, (got, by) in enumerate(((0, 0), (1, 1), (1, 0))):
                found = np.einsum("ln,ln->l", wave[got], current[by])
                if left is not None:
                    found -= np.einsum("ln,ln->l", current[got], left[by])
                result[first:first + _LOOKS, column] = found
            told((first + len(wave[0])) / len(looks[0]))
        return result * (-1j * self.k / (4.0 * math.pi))


# ---- time and memory -----------------------------------------------------


def _bytes(unknowns, looks):
    return 8.0 * unknowns ** 2 + 100.0 * unknowns * min(looks, _LOOKS) + _PROCESS_BYTES


class Size(NamedTuple):
    """What sets the time and the memory of a body in full wave: its skin and its sharp edges, in units
    of the mesh, and the share of the skin that is coated."""

    area: float
    edges: float
    coated: float = 0.0
    more: float = 1.0       # the number of the triangles per the one that the rule here gives

    @classmethod
    def of(cls, shape, coated=0.0):
        ends = shape.edges[shape.edge_angle > math.pi + math.radians(_CUT_DEG)]
        return cls(float(shape.area.sum()), float(np.linalg.norm(ends[:, 0] - ends[:, 1], axis=1).sum()), coated)

    def side(self, frequency_ghz, finer=1.0, scale=1.0):
        """The side of the triangles, in meters. ``finer`` is as from ``finer_for``, ``scale`` the unit of
        the mesh."""
        wave = C0 / (frequency_ghz * 1e9)
        count = 1.5 * self._triangles(_SIDE * wave / scale, _AT_EDGES)
        return wave * min(_SIDE * max(_FINE / _SIDE, math.sqrt(count / _FEW)),
                          _SIDE * math.sqrt(count / _LEAST), _SIDE / finer)

    def _triangles(self, side, at_edges=_AT_CUT_EDGES):
        return _ON_SKIN * self.area / side ** 2 + at_edges * self.edges / side

    def triangles(self, side):
        """How many there are with this side, in units of the mesh."""
        return self.more * self._triangles(side)

    def counted(self, triangles, side):
        """The same for a body that has so many triangles with this side."""
        return self._replace(more=triangles / self._triangles(side))


class Speed(NamedTuple):
    """Seconds of this computer for a pair of triangles of a body, and for a step of the solution."""

    pair: float
    step: float


class Plan:
    """The triangles of a run at each of its frequencies, and the time and the memory that they take."""

    def __init__(self, size, frequencies_ghz, looks, impedance=None, scale=1.0):
        self.size, self.looks, self.scale = size, looks, scale
        finer = finer_for(impedance, len(frequencies_ghz))
        self.groups = []                    # (columns, frequency, side in meters), from the highest down
        for group in _groups(frequencies_ghz):
            top = float(frequencies_ghz[group[0]])
            self.groups.append((group, top, size.side(top, max(finer[group]), scale)))

    def counted(self, triangles, side):
        """Take note that the body has so many triangles with this side, in meters."""
        self.size = self.size.counted(triangles, side / self.scale)

    def triangles(self, side):
        return self.size.triangles(side / self.scale)

    def unknowns(self, side):
        return 1.5 * self.triangles(side) * (1.0 + self.size.coated)

    def largest(self):
        """The frequency that needs the most memory, and its side."""
        return min(((top, side) for _group, top, side in self.groups), key=lambda each: each[1])

    def bytes(self):
        return _bytes(self.unknowns(self.largest()[1]), self.looks)

    def too_much(self, **more):
        """As ``too_much`` says it."""
        return too_much(self.bytes(), self.largest()[0], **more)

    def parts(self, speed):
        """Seconds of each frequency, in the order of the groups: the matrix, its factors and the looks."""
        found = []
        for group, _top, side in self.groups:
            triangles, unknowns = self.triangles(side), self.unknowns(side)
            pair = speed.pair * (1.0 + _COATED_PAIR * self.size.coated)
            found += [(pair * triangles ** 2, speed.step * unknowns ** 3 / 3.0, self.looks * (
                2.0 * speed.step * unknowns ** 2 + 1.5 * speed.pair * triangles))] * len(group)
        return found

    def seconds(self, speed):
        """How long the run takes, about."""
        return _START + sum(map(sum, self.parts(speed)))


def finer_for(impedance, count):
    """How much shorter than in air the waves along the skin are at each of ``count`` frequencies.

    ``impedance`` (coating, frequency) is over that of free space. A coating with a positive reactance
    guides one kind of wave, and one with a negative reactance the other.
    """
    if impedance is None:
        return np.ones(count)
    z = np.asarray(impedance, complex)
    z = np.where(z == 0.0, 1.0, z)
    along = np.sqrt(np.where(z.imag > 0.0, 1.0 - z ** 2, 1.0 - 1.0 / z ** 2))
    return np.clip(np.where(np.abs(along.imag) < _DAMPED, along.real, 1.0), 1.0, _FINEST).max(axis=0, initial=1.0)


def threads_here():
    from ghost_backend.execution.options import fresh_cpu_budget, physical_core_count
    return max(1, min(fresh_cpu_budget(interactive=True), physical_core_count()))


def _groups(frequencies):
    """The columns of the frequencies that share their triangles, from the highest down."""
    order = np.argsort(-np.asarray(frequencies, float), kind="stable")
    found = []
    for column in order:
        if found and frequencies[column] >= _ALIKE * frequencies[found[-1][0]]:
            found[-1].append(int(column))
        else:
            found.append([int(column)])
    return found


def too_much(needed, frequency_ghz, *, sure=1.0, idle=True):
    """What to say if a frequency needs more memory than is free, or than there is while another run
    still has its part (not ``idle``); else an empty text. ``sure`` is by how much more it must be."""
    memory = psutil.virtual_memory()
    free = memory.available if idle else memory.total
    if needed <= sure * free:
        return ""
    return (f"Full wave needs about {needed / 1e9:,.0f} GB of memory for this body at {frequency_ghz:g} GHz, and "
            f"{free / 1e9:,.0f} GB are {'free' if idle else 'in this computer'}. It fits up to about "
            f"{frequency_ghz * (free / needed) ** 0.25:.2g} GHz.")


def measured_speed(skin, frequency_ghz):
    """Try some of the triangles of a body, and a small system of equations, on this computer. It takes
    about a second."""
    threads, count = threads_here(), len(skin.faces)
    system, begin = System(skin, frequency_ghz, threads), np.linspace(0, max(0, count - _ROWS), 2 * threads)
    some = [np.arange(first, min(first + _ROWS, count)) for first in begin.astype(int)]
    every = np.arange(-1, system.size)
    with ThreadPoolExecutor(threads) as pool:
        begun = time.perf_counter()
        for _ in pool.map(lambda each: system.against_all(each, every), some):
            pass
        spent = time.perf_counter() - begun
    return Speed(spent / (sum(map(len, some)) * count), _measured_step())


@lru_cache(maxsize=1)
def _measured_step(size=3200):
    from scipy.linalg.lapack import cgetrf

    trial = np.full((size, size), 0.1 + 0.1j, np.complex64, order="F")
    trial += np.arange(size, dtype=np.float32) ** 2 % 7.0
    trial[np.arange(size), np.arange(size)] += 30.0 * size
    begun = time.perf_counter()
    cgetrf(trial, overwrite_a=True)
    return (time.perf_counter() - begun) / (size ** 3 / 3.0)


# ---- the run ---------------------------------------------------------------


class _Left:
    """How long a run still takes, told twice a second while it goes on."""

    def __init__(self, parts, tell):
        self._parts = parts                 # of each frequency, as from Plan.parts
        self._rate, self._at, self._share, self._begun = [1.0, 1.0, 1.0], (0, 0), 0.0, time.monotonic()
        self._over = threading.Event()
        self._tell, self._thread = tell, threading.Thread(target=self._watch, daemon=True)
        self._thread.start()

    def begin(self, frequency, part):
        self._share, self._begun, self._at = 0.0, time.monotonic(), (frequency, part)

    def share(self, done):
        self._share = done

    def end(self):
        """The part that ends says how well its time was known, for those that follow."""
        (frequency, part), spent = self._at, time.monotonic() - self._begun
        if spent > 1.0:
            self._rate[part] = spent / max(self._parts[frequency][part], 1e-9)

    def seconds(self):
        (frequency, part), spent = self._at, time.monotonic() - self._begun
        expected = self._rate[part] * self._parts[frequency][part]
        if self._share > 0.05:
            expected = spent / self._share
        left = max(expected - spent, 0.05 * expected)
        left += sum(self._rate[each] * self._parts[frequency][each] for each in range(part + 1, 3))
        return left + sum(self._rate[each] * parts[each] for parts in self._parts[frequency + 1:]
                          for each in range(3))

    def _watch(self):
        while not self._over.wait(0.5):
            self._tell(self.seconds())

    def close(self):
        self._over.set()
        self._thread.join()


def _run(skin, size, directions, frequencies, impedance, threads, tell, found):
    """Solve all frequencies. ``found(column, field, unknowns)`` gets each of them."""
    plan = Plan(size, frequencies, len(directions), impedance)
    layers = None if impedance is None else np.concatenate([np.zeros((1, len(frequencies))), impedance])
    left, at = None, 0
    try:
        for group, top, side in plan.groups:
            triangles = even(skin, side)
            for column in group:
                system = System(triangles, frequencies[column], threads,
                                None if layers is None else layers[:, column])
                if said := too_much(_bytes(system.size, plan.looks), frequencies[column]):
                    raise ValueError(said)
                if left is None:
                    plan.counted(len(triangles.faces), side)
                    left = _Left(plan.parts(measured_speed(triangles, top)), tell)
                left.begin(at, 0)
                system.fill(left.share)
                left.end()
                left.begin(at, 1)
                system.factor()
                left.end()
                left.begin(at, 2)
                field = system.fields(directions, left.share)
                left.end()
                found(column, field, system.size)
                at += 1
                del system
    finally:
        if left is not None:
            left.close()


def serve(connection):
    """In the process: solve what comes through the connection, and send back what is found."""
    lock = threading.Lock()

    def send(*message):
        with lock:
            connection.send(message)

    try:
        send("ready")
        skin, size, *rest = connection.recv()
        _run(Skin(*skin), Size(*size), *rest, lambda seconds: send("left", seconds),
             lambda column, field, size: send("found", column, field, size))
        send("done")
    except ValueError as exc:
        send("refused", str(exc))
    except MemoryError:
        send("refused", "The computer has too little free memory for this body in full wave.")
    except Exception as exc:
        send("failed", f"{type(exc).__name__}: {exc}")


@contextmanager
def _process(threads):
    """A process of its own: to end it is all it takes to cancel, and its memory is free at once."""
    from GRIM_Backend.po.calculation.full_wave_process import begin
    from ghost_backend.compressed.tile_processes import _without_main_module

    spawn = multiprocessing.get_context("spawn")
    here, there = spawn.Pipe()
    process = spawn.Process(target=begin, args=(there, threads), name="grim-full-wave", daemon=True)
    try:
        with _without_main_module():
            process.start()
        there.close()
        yield here, process
    finally:
        here.close()
        if process.pid is not None:
            process.terminate()
            process.join()


def solved_fields(shape, directions, frequencies_ghz, *, impedance=None, cancel_check=None, report=None):
    """(F_vv, F_hh, F_vh) of a ``MeshShape`` in meters, as an array (look, frequency, 3), and the number
    of unknowns at each frequency.

    ``directions`` point at the radar. V and H are those of the frame of the mesh, V in the plane of its
    z axis. ``impedance`` is that of the coatings at each frequency, over that of free space, (coating,
    frequency): the first for the triangles with 1 in ``shape.skin``. Zero is metal, and so is all without
    it. ``report(seconds)`` hears how long it still takes.
    """
    from GRIM_Backend.po.calculation.mesh_estimate import _coated_share

    looks, frequencies = np.asarray(directions, float), [float(each) for each in frequencies_ghz]
    skin = skin_of(shape, cancel_check)
    size = Size.of(shape, 0.0 if impedance is None else _coated_share(shape))
    # No need to make the triangles first where it is far too much.
    if said := Plan(size, frequencies, len(looks), impedance).too_much(sure=2.0):
        raise ValueError(said)
    result, sizes = np.empty((len(looks), len(frequencies), 3), complex), [0] * len(frequencies)
    with _process(threads := threads_here()) as (connection, process):
        try:
            while True:
                if cancel_check is not None and cancel_check():
                    raise InterruptedError("Mesh estimate canceled; existing file kept.")
                if not connection.poll(0.1):
                    # Until the process has taken over its end of the connection, Windows keeps that open here,
                    # and the connection does not tell that the process has ended.
                    if process.is_alive() or connection.poll():
                        continue
                    raise EOFError
                what, *told = connection.recv()
                if what == "ready":             # sent before, it could wait for a reader that never comes
                    connection.send((tuple(skin), tuple(size), looks, frequencies, impedance, threads))
                elif what == "left":
                    if report is not None:
                        report(told[0])
                elif what == "found":
                    column, field, sizes[told[0]] = told
                    result[:, column] = field
                elif what == "done":
                    return result, sizes
                elif what == "refused":
                    raise ValueError(told[0])
                else:
                    raise RuntimeError(f"The full-wave solution failed. {told[0]}")
        except (EOFError, BrokenPipeError, ConnectionResetError):
            raise RuntimeError("The full-wave solution ended without a result, most likely as the computer "
                               "ran out of memory. Close other programs, or solve lower frequencies.") from None
