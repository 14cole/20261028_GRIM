"""mirrored.py: a trial of mirror symmetry in "Full wave", outside GRIM.

A body that K planes mirror onto itself falls into 2^K problems of their own, each with the currents of one
2^K-th of the skin. Every pair of triangles is integrated once, the problems are solved in the place of the
blocks that this gives, and they share the waves of the looks. So the matrix takes a half (one plane) or a
quarter (two planes) of the memory of the whole body's, and its solution a quarter or a sixteenth of the time.

mirrored.py CHECKOUT MESH.npy GHZ [name=value …]
mirrored.py CHECKOUT check

CHECKOUT      ``main`` from UPD-278 on, or the one before with finer_edges.diff
MESH.npy      closed triangles (n, 3, 3) in meters
nose=z        the axis of the mesh that the nose points along: z (up is x, as in cad_*.npy) or y (as in the tab)
side=0.22     length of the triangles' sides in wavelengths; ``tab`` as the PO Solver tab takes it
cuts=1        so often are the triangles beside sharp edges, tips and corners cut; 2 for a reference
share=0.01    the share of the magnetic field equation on bare metal; without it the checkout's own
coat=OHM      coats the skin with this impedance, such as 1.4+65j
within=M      coats only what lies within this distance of the body's axis (the fins stay bare)
planes=2      at most so many mirror planes; 0 solves the body as a whole
single        each problem's matrix by itself: a further 2^K less memory, 2^K times the filling
out=FILE.npz  keeps the fields: "F" (look, VV HH) in meters, elevations 0, 10, 20 and 30, each with 181
              azimuths from the nose to the tail

``check`` holds the parts against the solution of the whole body on the same triangles.
"""
import math
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

CHECKOUT = os.path.abspath(sys.argv[1])
sys.path[:0] = [CHECKOUT, os.path.join(CHECKOUT, "tools", "GHOST")]
from GRIM_Backend.po.calculation import full_wave as fw  # noqa: E402
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape  # noqa: E402

LOOKS = 64                                  # so many at once


# ---- the planes ----------------------------------------------------------


def _off(points, corners):
    """How far each point lies from the nearest of its own triangles (points, some, 3, 3)."""
    way = np.roll(corners, -1, axis=2) - corners
    off = points[:, None, None] - corners
    along = np.clip((off * way).sum(-1) / np.maximum((way ** 2).sum(-1), 1e-300), 0.0, 1.0)
    sides = np.linalg.norm(off - along[..., None] * way, axis=-1).min(axis=-1)
    normal = np.cross(way[:, :, 0], way[:, :, 1])
    normal /= np.linalg.norm(normal, axis=-1)[..., None]
    above = (np.cross(way, off) * normal[:, :, None]).sum(-1) >= 0.0
    return np.where(above.all(-1), np.abs((off[:, :, 0] * normal).sum(-1)), sides).min(axis=1)


class Drawn:
    """The drawn skin, to ask how far points lie from it."""

    def __init__(self, corners, most):
        from scipy.spatial import cKDTree

        self.whole = corners
        while (long := np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2)).max() > most:
            split = long.max(axis=1) > most
            some, at = corners[split], long[split].argmax(axis=1)
            a, b, c = (some[np.arange(len(some)), (at + k) % 3] for k in range(3))     # the longest runs from c to a
            middle = 0.5 * (a + c)
            corners = np.concatenate([corners[~split], np.stack([a, b, middle], 1), np.stack([middle, b, c], 1)])
        self.corners, self.tree = corners, cKDTree(corners.mean(axis=1))

    def off(self, points):
        """How far each point lies off, or a little more: only the triangles with the nearest middles count."""
        some = self.tree.query(points, k=min(16, len(self.corners)))[1].reshape(len(points), -1)
        return np.concatenate([_off(points[at:at + 2000], self.corners[some[at:at + 2000]])
                               for at in range(0, len(points), 2000)])

    def within(self, points, slack):
        """Whether all of them lie on the skin, but for ``slack``."""
        found, step = self.off(points), max(1, 500_000 // len(self.whole))
        ask = np.flatnonzero(found > slack)                 # another triangle may still be nearer
        ask = points[ask[np.argsort(-found[ask])]]
        return all(_off(each := ask[at:at + step], np.broadcast_to(
            self.whole, (len(each),) + self.whole.shape)).max() <= slack for at in range(0, len(ask), step))


def planes_of(skin, slack, most=3):
    """The planes that mirror the skin onto itself, at right angles to each other: a frame (3, 3) in rows,
    where along its first axes the planes lie, as a list. ``slack`` is what a point may lie off the skin."""
    corners = skin.triangles
    area = 0.5 * np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    middle = area @ corners.mean(axis=1) / area.sum()
    v = corners - middle
    spread = np.einsum("t,tij,tik->jk", area, v, v) + 9.0 * np.einsum("t,tj,tk->jk", area, v.mean(1), v.mean(1))
    value, axes = np.linalg.eigh(spread / 12.0)
    points = np.concatenate([skin.points, corners.mean(axis=1)]) - middle
    drawn = Drawn(v, 0.03 * np.ptp(points, axis=0).max())

    def mirrors(normal):
        return drawn.within(points - 2.0 * (points @ normal)[:, None] * normal, slack)

    def cut(normal):
        """How long the line is that the plane cuts into the skin. It is shorter between fins than through
        them, where it would run along their thin edges."""
        height = v @ normal
        ends = []
        for k in range(3):
            a, b = height[:, k], height[:, (k + 1) % 3]
            at = np.clip(a / np.where(a == b, 1.0, a - b), 0.0, 1.0)[:, None]
            ends.append(np.where((a * b < 0.0)[:, None], v[:, k] + at * (v[:, (k + 1) % 3] - v[:, k]), np.nan))
        return float(np.nansum(np.linalg.norm(np.nanmax(ends, axis=0) - np.nanmin(ends, axis=0), axis=1)))

    # Every plane goes through the middle, and its normal is an axis of the second moments. Where two of these
    # are alike the normal lies anywhere across the third axis: there the corners farthest from it tell.
    alone = 2 if value[1] - value[0] < value[2] - value[1] else 0
    along, across = axes[:, alone], axes[:, [k for k in range(3) if k != alone]]
    flat = skin.points @ across - middle @ across
    radius, angle = np.hypot(*flat.T), np.arctan2(flat[:, 1], flat[:, 0])
    far, half = np.sort(angle[radius > 0.98 * radius.max()]), 0.5 * math.pi
    tried = np.concatenate([[0.0], 0.5 * (far[0] + far)]) % half
    tried = tried[np.unique(np.round(tried, 4), return_index=True)[1]]      # not rounded: a plane must meet its edges
    found = [turn for turn in tried[np.linspace(0, len(tried) - 1, min(len(tried), 48)).astype(int)]
             for turn in (turn, turn + half) if mirrors(across @ (math.cos(turn), math.sin(turn)))]
    normals = []
    if found:
        both = [across @ (math.cos(turn), math.sin(turn)) for turn in found]
        with np.errstate(all="ignore"):
            normals.append(both[int(np.argmin([cut(each) for each in both]))])
    for normal in ([np.cross(along, normals[0])] if normals else []) + [along]:
        if mirrors(normal):
            normals.append(normal)
    normals = normals[:most]
    frame = np.array(normals).reshape(-1, 3)
    if len(frame) < 3:                      # and some axes across them
        left = np.linalg.svd(frame, full_matrices=True)[2][len(frame):] if len(frame) else np.eye(3)
        frame = np.concatenate([frame, left])
    if np.linalg.det(frame) < 0.0:
        frame[2] *= -1.0
    return frame, [float(frame[k] @ middle) for k in range(len(normals))]


def _cut_along(skin, axis, where, slack):
    """The same skin with its triangles cut where they cross a plane."""
    points, faces = skin.points.copy(), skin.faces
    points[np.abs(points[:, axis] - where) <= slack, axis] = where
    height = points[:, axis] - where
    begin, end = np.roll(faces, -1, axis=1).ravel(), np.roll(faces, 1, axis=1).ravel()
    _, first, number = np.unique(np.minimum(begin, end).astype(np.int64) * len(points) + np.maximum(begin, end),
                                 return_index=True, return_inverse=True)
    begin, end = begin[first], end[first]
    crosses = height[begin] * height[end] < 0.0
    begin, end, new = begin[crosses], end[crosses], np.full(len(crosses), -1)
    new[crosses] = len(points) + np.arange(crosses.sum())
    at = height[begin] / (height[begin] - height[end])
    more = points[begin] + at[:, None] * (points[end] - points[begin])
    more[:, axis] = where
    points = np.concatenate([points, more])
    new = new[number.ravel()].reshape(-1, 3).astype(np.int32)
    skin = skin._replace(points=points)
    return fw._divided(skin, new) if fw._divided.__code__.co_argcount == 2 else fw._divided(skin, points, new)


def one_part(skin, side, planes):
    """Even triangles on the side of every plane where the points lie above it, and which planes each of
    their points lies on (points, planes)."""
    many = 1 << len(planes)
    for axis, where in enumerate(planes):
        skin = _cut_along(skin, axis, where, 1e-7 * np.ptp(skin.points))
    middle = skin.triangles.mean(axis=1)
    code = sum(((middle[:, axis] < where).astype(np.int32) << axis for axis, where in enumerate(planes)),
               np.zeros(len(middle), np.int32))
    # ``even`` keeps an edge where the coating changes, so for it each part has one of its own.
    found = fw.even(skin._replace(coat=(skin.coat * many + code).astype(np.int32)), side)
    code, coat = found.coat % many, found.coat // many
    used, faces = np.unique(found.faces[code == 0], return_inverse=True)
    points, on = found.points[used].copy(), np.zeros((len(used), len(planes)), bool)
    for axis, where in enumerate(planes):
        beyond = np.unique(found.faces[(code >> axis & 1) == 1])
        on[:, axis] = np.isin(used, beyond) & (np.abs(points[:, axis] - where) < 1e-3 * side)
        points[on[:, axis], axis] = where
    return fw.Skin(points, faces.reshape(-1, 3).astype(np.int32), found.part[code == 0],
                   coat[code == 0].astype(np.int32)), on


# ---- the solution --------------------------------------------------------


def _odd(number):
    return bin(number).count("1") % 2 == 1


class Mirrored(fw.System):
    """The 2^K problems of a body with K mirror planes. Image g of the part lies beyond the planes whose bits
    are set in g, and problem s has currents that change their sign at the planes whose bits are set in s."""

    def __init__(self, part, on, planes, frequency_ghz, threads=1, impedance=None):
        images = range(1 << len(planes))
        faces = part.faces
        begin, end = np.roll(faces, -1, axis=1).ravel(), np.roll(faces, 1, axis=1).ravel()
        sides, number, count = np.unique(np.minimum(begin, end).astype(np.int64) * len(part.points)
                                         + np.maximum(begin, end), return_inverse=True, return_counts=True)
        number, way = number.ravel(), np.where(begin < end, 1, -1)
        lies = on[sides // len(part.points)] & on[sides % len(part.points)]
        rim = count == 1                                    # the image of its triangle lies beyond the side
        if (count > 2).any() or not lies[rim].any(axis=1).all():
            raise ValueError("The triangles of the part do not meet its images.")
        plane = np.where(rim, lies.argmax(axis=1) if len(planes) else 0, -1)
        z = np.zeros(len(faces), complex) if impedance is None else np.asarray(impedance, complex)[part.coat]
        self.metal, self.each, self.plane = len(sides), len(sides), plane
        currents = [((number + 1) * way).reshape(-1, 3)]
        if (z != 0.0).any():
            coated = np.bincount(number, np.repeat(z != 0.0, 3)) == count
            currents.append((np.where(coated, len(sides) + np.cumsum(coated), 0)[number] * way).reshape(-1, 3))
            self.each += int(coated.sum())
            self.plane = np.concatenate([plane, plane[coated]])

        def images_of(some):
            """The same in every image, with numbers of its own. A mirror turns the corners' order."""
            all_of = [np.where(some == 0, 0, np.sign(some) * (np.abs(some) + g * self.each)) for g in images]
            return np.ascontiguousarray(np.concatenate(
                [each[:, [0, 2, 1]] if _odd(g) else each for g, each in enumerate(all_of)]), dtype=np.int32)

        corners = []
        for g in images:
            corner = part.triangles.copy()
            for axis, where in enumerate(planes):
                if g >> axis & 1:
                    corner[..., axis] = 2.0 * where - corner[..., axis]
            corners.append(corner[:, [0, 2, 1]] if _odd(g) else corner)
        self.corners = np.ascontiguousarray(np.concatenate(corners), dtype=float)
        self.electric = images_of(currents[0])
        self.magnetic = images_of(currents[1]) if len(currents) > 1 else None
        self.coat = None if self.magnetic is None else fw._coat(np.tile(z, len(images)))
        self.k = 2.0 * math.pi * frequency_ghz * 1e9 / fw.C0
        self.images, self.size, self.own, self.threads = images, self.each * len(images), len(faces), threads

    def _forbidden(self, s):
        """Which currents problem s does not have: those across a plane where the two sides would add up
        to nothing. A magnetic current has the other sign in the mirror."""
        minus = np.where(self.plane >= 0, s >> np.maximum(self.plane, 0) & 1, 1).astype(bool)
        minus[self.metal:] = np.where(self.plane[self.metal:] >= 0, ~minus[self.metal:], True)
        return np.flatnonzero(~minus)

    def _sums(self, blocks, columns):
        """Turns what the images give, in place, into what the problems need: the sums with the signs of each.
        ``columns`` picks the last axis of a block."""
        for axis in range(len(self.images).bit_length() - 1):
            for g in self.images:
                if not g >> axis & 1:
                    one, other = blocks[g], blocks[g | 1 << axis]
                    for at in range(0, len(one), 256):
                        a, b = one[at:at + 256], other[at:at + 256]
                        kept = a.copy()
                        a += b
                        np.subtract(kept, b, out=b)
        last = len(self.images) - 1
        for s in self.images:                               # the magnetic ones belong to the opposite signs
            if s < last - s and self.each > self.metal:
                one, other = blocks[s][..., columns], blocks[last - s][..., columns]
                kept = one.copy()
                one[...] = other
                other[...] = kept

    def _add(self, keep):
        """Each triangle of the part against every one. ``keep`` gets the rows and what they add."""
        def add(first):
            keep(*self.rows(np.arange(first, min(first + fw._ROWS, self.own))))

        with ThreadPoolExecutor(self.threads) as pool:
            for _ in pool.map(add, range(0, self.own, fw._ROWS)):
                pass

    def solve(self, *looks, single=False, told=lambda *_: None):
        """(looks, 2): F of VV and HH in meters for directions, and their V and H."""
        n, lock, spent = self.each, threading.Lock(), np.zeros(3)
        result = 0.0
        # ``single``: the matrix of each problem by itself. Otherwise all come from the same blocks.
        for problems in ([[s] for s in self.images] if single else [list(self.images)]):
            begun = time.time()
            blocks = [np.zeros((n, n), np.complex64) for _ in problems]

            def keep(rows, found):
                if single:
                    s = problems[0]
                    whole = 0.0
                    for g in self.images:
                        each = found[:, g * n:(g + 1) * n]
                        each[:, :self.metal] *= -1.0 if _odd(s & g) else 1.0
                        each[:, self.metal:] *= -1.0 if _odd(~s & g) else 1.0
                        whole = whole + each
                    with lock:
                        blocks[0][rows] += whole
                else:
                    with lock:
                        for g in self.images:
                            blocks[g][rows] += found[:, g * n:(g + 1) * n]

            self._add(keep)
            if not single:
                self._sums(blocks, slice(self.metal, None))
            middle = time.time()
            factors = []
            for at, s in enumerate(problems):
                none = self._forbidden(s)
                blocks[at][none] = 0.0
                blocks[at][:, none] = 0.0
                blocks[at][none, none] = 1.0
                self.matrix, blocks[at] = blocks[at], None
                self.factor()
                factors.append((s, none, self.factors, self.order))
                self.factors = None
            solved = time.time()
            result = result + self._far(factors, *looks)
            factors = None                                  # or the next matrix would stand beside it
            spent += (middle - begun, solved - middle, time.time() - solved)
            told(spent)
        return result * (-1j * self.k / (4.0 * math.pi * len(self.images))), spent

    def _far(self, factors, directions, vertical, horizontal):
        from scipy.linalg.lapack import cgetrs

        n, many, library = self.each, len(self.images), fw._library()
        looks = [np.ascontiguousarray(each, dtype=float) for each in (directions, vertical, horizontal)]
        result = np.zeros((len(directions), 2), complex)
        with ThreadPoolExecutor(self.threads) as pool:
            for first in range(0, len(directions), LOOKS):
                count = min(LOOKS, len(directions) - first)
                wave, sides = (np.zeros((2, count, self.size), kind) for kind in (complex, np.complex64))
                steps = np.linspace(0, count, min(self.threads, count) + 1).astype(int)

                def some(at):
                    begin, end = steps[at], steps[at + 1]
                    out, right = (np.zeros((2, end - begin, self.size), kind) for kind in (complex, np.complex64))
                    library.fw_waves(
                        fw._at(self.corners), fw.ctypes.c_int64(len(self.corners)), fw._at(self.electric),
                        fw._at(self.magnetic), fw._at(self.coat),
                        *(fw._at(each[first + begin:first + end]) for each in looks),
                        fw.ctypes.c_int64(end - begin), fw.ctypes.c_int64(self.size), fw.ctypes.c_double(self.k),
                        fw.ctypes.c_double(fw._SHARE), fw._at(out), fw._at(right))
                    wave[:, begin:end], sides[:, begin:end] = out, right

                list(pool.map(some, range(len(steps) - 1)))
                parts = [each.reshape(2 * count, many, n).transpose(1, 0, 2) for each in (wave, sides)]
                for each in parts:
                    self._sums(each, slice(self.metal, None))
                for s, none, factor, order in factors:
                    out, right = parts[0][s].copy(), parts[1][s].copy()
                    out[:, self.metal:] *= -1.0             # what a magnetic current sends has the other sign
                    right[:, none] = 0.0
                    current, _problem = cgetrs(factor, order, right.T, trans=1, overwrite_b=True)
                    result[first:first + count] += np.einsum("ln,nl->l", out, current).reshape(2, count).T
        return result


# ---- called from the command line ----------------------------------------


def looks_of(azimuth, elevation):
    """Directions to the radar and the V and H of the tab, in the tab's axes."""
    a, e = np.radians(azimuth), np.radians(elevation)
    return (np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1),
            np.stack([-np.sin(e) * np.cos(a), -np.sin(e) * np.sin(a), np.cos(e)], 1),
            np.stack([-np.sin(a), np.cos(a), 0.0 * a], 1))


def solved(skin, ghz, side, looks, *, slack, most=2, impedance=None, threads=4, single=False, say=print):
    """The fields of the skin, with triangles of this side in meters."""
    begun = time.time()
    frame, planes = planes_of(skin, slack, most) if most else (np.eye(3), [])
    found = time.time()
    part, on = one_part(skin._replace(points=skin.points @ frame.T), side, planes)
    system = Mirrored(part, on, planes, ghz, threads, impedance)
    meshed = time.time()
    fields, spent = system.solve(*(each @ frame.T for each in looks), single=single)
    n, many = system.each, len(system.images)
    say(f"{len(planes)} mirror plane{'s' * (len(planes) != 1)}, {system.own * many:,} triangles, {n * many:,} "
        f"unknowns in {many} part{'s' * (many > 1)} of {n:,}, matrix {8e-9 * n * n * (1 if single else many):.2f} "
        f"GB; planes {found - begun:.1f}, triangles {meshed - found:.1f}, matrix {spent[0]:.1f}, solution "
        f"{spent[1]:.1f}, {len(looks[0])} looks {spent[2]:.1f} s", flush=True)
    return fields, system


def check():
    """Box, tube and wedge, bare and coated: the parts against the whole body on the same triangles."""
    wave, z = fw.C0 / 2e9, np.array([0.0, 0.3 + 0.4j, 0.05 + 0.2j])
    square = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * (0.1, 0.15)
    ring = 0.08 * np.stack([np.cos(q := np.arange(48) * math.pi / 24.0), np.sin(q)], 1)
    wedge = np.array([[-0.1, 0.0], [0.05, -0.08], [0.12, 0.0], [0.05, 0.08]])
    azimuth, elevation = (each.ravel() for each in np.meshgrid(np.arange(0.0, 360.0, 7.0), [0.0, 23.0, -50.0]))
    looks, worst = looks_of(azimuth, elevation), -999.0
    for name, outline, high in (("box", square, 0.02), ("tube", ring, 0.15), ("wedge", wedge, 0.03)):
        begin, end = outline, np.roll(outline, -1, axis=0)
        flat = np.concatenate([np.stack([0.0 * begin, begin, end], 1)])
        at = lambda some, height: np.concatenate([some, np.full(some.shape[:-1] + (1,), height)], -1)  # noqa: E731
        body = np.concatenate([
            np.stack([at(begin, -high), at(end, -high), at(end, high)], 1),
            np.stack([at(begin, -high), at(end, high), at(begin, high)], 1), at(flat, high), at(flat[:, ::-1], -high)])
        turned = np.linalg.qr(np.random.default_rng(5).normal(size=(3, 3)))[0]
        body = body @ (turned * np.linalg.det(turned)).T + (0.02, -0.03, 0.05)
        skin = fw.skin_of(MeshShape(body))
        ends = np.abs((skin.triangles.mean(1) - (0.02, -0.03, 0.05)) @ (turned * np.linalg.det(turned))[:, 2]) > 0.99 * high
        for coat, some in (("bare", None), ("coated", 1), ("two coatings", np.where(ends, 2, 1)),
                           ("bare ends", np.where(ends, 0, 1))):
            covered = skin if some is None else skin._replace(coat=np.broadcast_to(some, len(ends)).astype(np.int32))
            for most in range(1, 4):
                quiet = dict(slack=1e-5, impedance=None if some is None else z, say=lambda *_, **__: None)
                found, system = solved(covered, 2.0, 0.2 * wave, looks, most=most, **quiet)
                if len(system.images) != 1 << most:
                    print(f"{name}, {coat}: fewer than {most} planes found")
                    continue
                alone = solved(covered, 2.0, 0.2 * wave, looks, most=most, single=True, **quiet)[0]
                # The whole body on the same triangles, in the frame of the planes.
                corners = system.corners
                points, faces = np.unique(np.round(corners.reshape(-1, 3), 9), axis=0, return_inverse=True)
                frame, _ = planes_of(covered, 1e-5, most)
                whole = fw.Skin(points, faces.reshape(-1, 3).astype(np.int32), np.zeros(len(corners), np.int32),
                                np.zeros(len(corners), np.int32))
                if some is not None:
                    drawn = [Drawn(covered.triangles[covered.coat == c] @ frame.T, 0.02) if (covered.coat == c).any()
                             else None for c in range(3)]
                    away = np.stack([np.full(len(corners), 9.0) if d is None else d.off(corners.mean(1)) for d in drawn])
                    whole = whole._replace(coat=away.argmin(0).astype(np.int32))
                empty = np.zeros((len(points), 0), bool)
                right = Mirrored(whole, empty, [], 2.0, 4, None if some is None else z).solve(
                    *(each @ frame.T for each in looks))[0]
                off = [20.0 * math.log10(max(np.abs(each - right).max() / np.abs(right).max(), 1e-12))
                       for each in (found, alone)]
                worst = max(worst, *off)
                print(f"{name}, {coat}, {most} plane{'s' * (most > 1)}: {system.each * len(system.images):,} unknowns; "
                      f"the parts are {off[0]:.0f} dB from the whole body, each by itself {off[1]:.0f} dB", flush=True)
    print(f"at most {worst:.0f} dB below the largest field apart: {'RIGHT' if worst < -90.0 else 'WRONG'}")


def main():
    given = dict(each.partition("=")[::2] for each in sys.argv[4:])
    ghz, wave = float(sys.argv[3]), fw.C0 / (float(sys.argv[3]) * 1e9)
    mesh = np.load(sys.argv[2])
    if given.get("nose", "z") == "z":
        mesh = mesh @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])           # into the axes of the tab
    shape = MeshShape(mesh)
    skin, impedance, coated = fw.skin_of(shape), None, 0.0
    if "coat" in given:
        impedance = np.array([0.0, complex(given["coat"]) / 376.730313668])
        corners = skin.triangles
        some = np.linalg.norm(corners[..., [0, 2]], axis=2).max(axis=1) < float(given.get("within", 1e9))
        area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
        skin, coated = skin._replace(coat=some.astype(np.int32)), area[some].sum() / area.sum()
    if "share" in given:                                                    # else the checkout's own
        fw._SHARE = float(given["share"])
    cuts = int(given.get("cuts", 1))
    if hasattr(fw, "_CUTS"):                                                # the diff
        fw._CUTS = cuts
    elif hasattr(fw, "_finer_at_edges"):                                    # ``main``, which cuts once
        once = fw._finer_at_edges

        def finer_at_edges(skin, shortest):
            for _ in range(cuts):
                skin = once(skin, shortest)
            return skin

        fw._finer_at_edges = finer_at_edges
    else:
        raise SystemExit("needs ``main`` from UPD-278 on, or the one before with finer_edges.diff")
    side = given.get("side", "0.22")
    if side == "tab":
        edges = fw._AT_EDGES
        if hasattr(fw, "_CUTS"):                                            # the diff changes this number for the count only
            fw._AT_EDGES = 10.0
        side = fw.Size.of(shape, coated).side(ghz)                          # as the tab chooses it
        fw._AT_EDGES = edges
    else:
        side = float(side) * wave
    azimuth, elevation = (q.ravel() for q in np.meshgrid(np.arange(90.0, -91.0, -1.0), [0.0, 10.0, 20.0, 30.0]))
    print(f"{os.path.basename(sys.argv[2])} at {ghz:g} GHz, sides of {side / wave:.3f} wavelengths, {cuts} cuts, share "
          f"{fw._SHARE:g}, {100.0 * coated:.0f}% coated: ", end="", flush=True)
    found, system = solved(skin, ghz, side, looks_of(azimuth, elevation), slack=5e-4, most=int(given.get("planes", 2)),
                           impedance=impedance, threads=int(given.get("threads", 4)), single="single" in given)
    if "out" in given:
        np.savez(given["out"], F=found, N=system.size, triangles=len(system.corners))


if __name__ == "__main__":
    check() if sys.argv[2] == "check" else main()
