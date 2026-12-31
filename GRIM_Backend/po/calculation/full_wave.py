"""A body solved in full wave: the currents of its whole skin at once.

So it has every wave that the estimate misses, such as those that run along and around a body and
its fins. Even triangles are made on the skin of the mesh, and all of them act on all others, so the
memory grows with the fourth power of the frequency and the time with up to the sixth. See "Full wave"
in GRIM_Backend/docs/PO_SOLVER_METHOD.md.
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

from ghost_backend.assembly.line_expansion import C0, _pol_unit_vectors

# The side that the triangles aim at, in wavelengths: the long one, and down to the short one where
# that leaves the body below so many unknowns. No side is longer than about 1.4 of it. A body that is
# small to the wave gets at least the last number of unknowns, for its shape.
_SIDE, _FINE, _FEW, _LEAST = 0.22, 0.11, 12000, 2000
# How far the triangles may leave the skin of the mesh, per side, and the turn that makes an edge.
_ALLOW, _SHARP_DEG = 0.03, 22.0
_ROUNDS = 6
# The share of the magnetic field equation on bare metal. The electric one alone has false resonances
# of the closed body, at single frequencies.
_SHARE = 0.05
# Solids nearer to each other than this, per body size, touch.
_MEET = 1e-5
# Frequencies this near to each other are solved on the same triangles.
_ALIKE = 0.95
# So many looks at once, and triangles whose rows are filled at once.
_LOOKS, _ROWS = 256, 48
# Triangles for each square of a side on the skin, and for each side along a sharp edge, about.
_ON_SKIN, _AT_EDGES = 2.6, 10.0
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
    for function in (library.fw_mesh_take, library.fw_mesh_free):
        function.argtypes = [ctypes.c_void_p] * (4 if function is library.fw_mesh_take else 1)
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
    right hand. ``part`` numbers the solid of each, and ``coat`` what covers it."""

    points: np.ndarray
    faces: np.ndarray
    part: np.ndarray
    coat: np.ndarray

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
    """The same skin in even triangles with sides of about this length, as a ``Skin``. ``stop`` is a
    ``ctypes.c_int`` that ends it when it is set to 1. ValueError if solids are too near for them."""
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
    finally:
        library.fw_mesh_free(mesh)
    part, coat = np.divmod(number, int(skin.coat.max()) + 1)
    if _touches(found := Skin(points, faces, part, coat), 2.0 * _ALLOW * side):
        raise _joined_needed()
    return found


def _touches(skin, reach):
    """Whether two solids come nearer to each other than this."""
    if skin.part.max() == 0:
        return False
    found = _library().fw_contact(_at(np.ascontiguousarray(skin.triangles)), len(skin.faces),
                                  _at(np.ascontiguousarray(skin.part, dtype=np.int32)), ctypes.c_double(reach))
    if found < -1:
        raise MemoryError
    return found >= 0


def _unknowns(skin):
    """(triangles, 3) numbers of the currents that cross the side across from each corner, from 1, with
    the sign of their way through it; and how many there are."""
    begin, end = np.roll(skin.faces, -1, axis=1).ravel(), np.roll(skin.faces, 1, axis=1).ravel()
    side = np.minimum(begin, end).astype(np.int64) * len(skin.points) + np.maximum(begin, end)
    found, number = np.unique(side, return_inverse=True)
    sign = np.where(begin < end, 1, -1)
    return ((number.ravel() + 1) * sign).reshape(-1, 3).astype(np.int32), len(found)


class System:
    """The equations of a body on given triangles at one frequency, and their solution."""

    def __init__(self, skin, frequency_ghz, threads=1):
        self.corners = np.ascontiguousarray(skin.triangles, dtype=float)
        self.k = 2.0 * math.pi * frequency_ghz * 1e9 / C0
        self.electric, self.size = _unknowns(skin)
        self.threads = threads
        self.matrix = self.factors = None

    def rows(self, some):
        """Some triangles against every one: the rows of the matrix that they add to, and what."""
        wanted, place = np.unique(np.abs(self.electric[some]), return_inverse=True)
        place = np.ascontiguousarray(place.reshape(-1, 3), dtype=np.int32)
        found = np.zeros((len(wanted), self.size), np.complex64)
        if _library().fw_rows(
                _at(self.corners), ctypes.c_int64(len(self.corners)), _at(self.electric), None, None,
                _at(some.astype(np.int64)), ctypes.c_int64(len(some)), _at(place), None,
                ctypes.c_int64(self.size), ctypes.c_double(self.k), ctypes.c_double(_SHARE), _at(found)):
            raise MemoryError
        return wanted - 1, found

    def fill(self, told=lambda share: None):
        """Every triangle against every other. ``told`` hears the share that is done."""
        self.matrix = matrix = np.zeros((self.size, self.size), np.complex64)
        lock, done, count = threading.Lock(), [0], len(self.corners)

        def add(first):
            some = np.arange(first, min(first + _ROWS, count))
            rows, found = self.rows(some)
            with lock:
                matrix[rows] += found
                done[0] += len(some)
                told(done[0] / count)

        with ThreadPoolExecutor(self.threads) as pool:
            for _ in pool.map(add, range(0, count, _ROWS)):
                pass

    def factor(self):
        from scipy.linalg.lapack import cgetrf

        # Its rows are the columns that the library wants, so it works in place.
        self.factors, self.order, problem = cgetrf(self.matrix.T, overwrite_a=True)
        self.matrix = None
        if problem:
            raise ArithmeticError("The equations of this body have no solution at this frequency.")

    def fields(self, directions, told=lambda share: None):
        """(looks, 3): F of VV, HH and VH in meters, in the frame of the mesh."""
        from scipy.linalg.lapack import cgetrs

        library, looks = _library(), np.ascontiguousarray(directions, dtype=float)
        vertical, horizontal = (np.ascontiguousarray(each, dtype=float) for each in _pol_unit_vectors(looks))
        result = np.empty((len(looks), 3), complex)
        with ThreadPoolExecutor(self.threads) as pool:
            for first in range(0, len(looks), _LOOKS):
                count = min(_LOOKS, len(looks) - first)
                wave = np.zeros((2, count, self.size), complex)
                sides = np.zeros((2, count, self.size), np.complex64)
                steps = np.linspace(0, count, min(self.threads, count) + 1).astype(int)

                def some(at):
                    begin, end = steps[at], steps[at + 1]
                    # V and H lie apart in the results, so they come one after the other here.
                    out, right = (np.zeros((2, end - begin, self.size), kind) for kind in (complex, np.complex64))
                    d, v, h = (each[first + begin:first + end] for each in (looks, vertical, horizontal))
                    library.fw_waves(
                        _at(self.corners), ctypes.c_int64(len(self.corners)), _at(self.electric), None, None,
                        _at(d), _at(v), _at(h), ctypes.c_int64(end - begin), ctypes.c_int64(self.size),
                        ctypes.c_double(self.k), ctypes.c_double(_SHARE), _at(out), _at(right))
                    wave[:, begin:end], sides[:, begin:end] = out, right

                list(pool.map(some, range(len(steps) - 1)))
                current, _problem = cgetrs(self.factors, self.order, sides.reshape(-1, self.size).T,
                                           trans=1, overwrite_b=True)
                current = current.T.reshape(2, count, self.size)
                for column, (got, by) in enumerate(((0, 0), (1, 1), (1, 0))):
                    result[first:first + count, column] = np.einsum("ln,ln->l", wave[got], current[by])
                told((first + count) / len(looks))
        return result * (-1j * self.k / (4.0 * math.pi))


# ---- time and memory -----------------------------------------------------


def _bytes(unknowns, looks):
    return 8.0 * unknowns ** 2 + 100.0 * unknowns * min(looks, _LOOKS) + _PROCESS_BYTES


class Size(NamedTuple):
    """What sets the time and the memory of a body in full wave: its skin and its sharp edges, in
    units of the mesh."""

    area: float
    edges: float
    more: float = 1.0       # the number of the triangles per the one that the rule here gives

    @classmethod
    def of(cls, shape):
        return cls(float(shape.area.sum()),
                   float(np.linalg.norm(shape.edges[:, 0] - shape.edges[:, 1], axis=1).sum()))

    def side(self, frequency_ghz, scale=1.0):
        """The side of the triangles, in meters. ``scale`` is the unit of the mesh."""
        wave = C0 / (frequency_ghz * 1e9)
        count = 1.5 * self._triangles(_SIDE * wave, scale)
        return wave * _SIDE * min(
            1.0, max(_FINE / _SIDE, math.sqrt(count / _FEW)), math.sqrt(count / _LEAST))

    def _triangles(self, side, scale):
        return _ON_SKIN * self.area * scale ** 2 / side ** 2 + _AT_EDGES * self.edges * scale / side

    def triangles(self, frequency_ghz, scale=1.0):
        return self.more * self._triangles(self.side(frequency_ghz, scale), scale)

    def counted(self, triangles, frequency_ghz, scale=1.0):
        """The same for a body that has so many triangles at this frequency."""
        return self._replace(more=self.more * triangles / self.triangles(frequency_ghz, scale))

    def bytes(self, frequency_ghz, looks, scale=1.0):
        return _bytes(1.5 * self.triangles(frequency_ghz, scale), looks)


class Speed(NamedTuple):
    """Seconds of this computer for a pair of triangles of a body, and for a step of the solution."""

    pair: float
    step: float

    def parts(self, triangles, looks):
        """Of one frequency: the matrix, its factors and the looks."""
        unknowns = 1.5 * triangles
        return (self.pair * triangles ** 2, self.step * _steps(unknowns),
                looks * (3.0 * self.step * unknowns ** 2 + 1.5 * self.pair * triangles))

    def seconds(self, triangles, looks):
        return sum(self.parts(triangles, looks))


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


def seconds_of(size, frequencies_ghz, looks, speed, scale=1.0):
    """How long the run takes, about."""
    return _START + sum(
        len(group) * speed.seconds(size.triangles(max(frequencies_ghz[at] for at in group), scale), looks)
        for group in _groups(list(frequencies_ghz)))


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
    with ThreadPoolExecutor(threads) as pool:
        begun = time.perf_counter()
        for _ in pool.map(system.rows, some):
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
    return (time.perf_counter() - begun) / _steps(size)


def _steps(unknowns):
    """How long the factors of a system take, but for the speed of the computer."""
    return unknowns ** 3 / 3.0 + 2000.0 * unknowns ** 2 / 3.0


# ---- the run ---------------------------------------------------------------


class _Left:
    """How long a run still takes, told twice a second while it goes on."""

    def __init__(self, counts, looks, speed, tell):
        self._parts = [speed.parts(count, looks) for count in counts]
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


def _run(skin, size, directions, frequencies, threads, tell, found):
    """Solve all frequencies. ``found(column, field, unknowns)`` gets each of them."""
    groups, looks = _groups(frequencies), len(directions)
    skins = {}
    for number, group in enumerate(groups):
        frequency = frequencies[group[0]]
        skins[number] = even(skin, size.side(frequency))
        if said := too_much(_bytes(1.5 * len(skins[number].faces), looks), frequency):
            raise ValueError(said)
        if number == 0:
            size = size.counted(len(skins[0].faces), frequency)
            left = _Left([size.triangles(frequencies[each[0]]) for each in groups for _ in each],
                         looks, measured_speed(skins[0], frequency), tell)
    try:
        at = 0
        for number, group in enumerate(groups):
            for column in group:
                system = System(skins[number], frequencies[column], threads)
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
                del system
                at += 1
            del skins[number]
    finally:
        left.close()


def serve(connection):
    """In the process: solve what comes through the connection, and send back what is found."""
    lock = threading.Lock()

    def send(*message):
        with lock:
            connection.send(message)

    try:
        send("ready")
        skin, size, directions, frequencies, threads = connection.recv()
        _run(Skin(*skin), Size(*size), directions, frequencies, threads, lambda seconds: send("left", seconds),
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


def solved_fields(shape, directions, frequencies_ghz, *, cancel_check=None, report=None):
    """(F_vv, F_hh, F_vh) of a ``MeshShape`` in meters, as an array (look, frequency, 3), and the number
    of unknowns at each frequency.

    ``directions`` point at the radar. V and H are those of the frame of the mesh, V in the plane of its
    z axis. ``report(seconds)`` hears how long it still takes.
    """
    looks, frequencies = np.asarray(directions, float), [float(each) for each in frequencies_ghz]
    skin = skin_of(shape, cancel_check)
    size, top = Size.of(shape), max(frequencies)
    if said := too_much(size.bytes(top, len(looks)), top, sure=2.0):    # no need to make the triangles first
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
                    connection.send((tuple(skin), tuple(size), looks, frequencies, threads))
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
