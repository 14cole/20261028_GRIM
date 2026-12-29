#!/usr/bin/env python3
"""Self-contained STL body-shadowing (geometric occlusion) for feature placement."""

import struct
import threading
from typing import Callable, Optional

import numpy as np

from ghost_backend.geometry.triangle_tree import TriangleTree
from ghost_backend.twod.assembly.native import rays as native_rays


def _immutable_array(values):
    """Copy numeric values into a buffer that cannot be made writable."""
    array = np.ascontiguousarray(values)


    buffer = memoryview(array.tobytes())
    return np.frombuffer(buffer, dtype=array.dtype).reshape(array.shape)


def _unpack_little_endian(packed):
    """Unpack each byte least-significant-bit first on NumPy 1.14+."""


    bits = np.unpackbits(packed, axis=-1).reshape(packed.shape + (8,))
    shape = packed.shape[:-1] + (packed.shape[-1] * 8,)
    return bits[..., ::-1].reshape(shape)


def read_stl(path: 'str') -> 'np.ndarray':
    """Read a binary or ASCII STL into an (n_tri, 3, 3) array of vertices."""
    with open(path, "rb") as fh:
        raw = fh.read()

    if len(raw) >= 84:
        n = struct.unpack("<I", raw[80:84])[0]
        if len(raw) == 84 + 50 * n:
            dt = np.dtype([("n", "<3f4"), ("v1", "<3f4"), ("v2", "<3f4"),
                           ("v3", "<3f4"), ("attr", "<u2")])
            recs = np.frombuffer(raw, dtype=dt, count=n, offset=84)
            return np.stack([recs["v1"], recs["v2"], recs["v3"]], axis=1).astype(float)

    verts = []
    for line in raw.decode("ascii", errors="ignore").splitlines():
        s = line.strip().split()
        if len(s) == 4 and s[0] == "vertex":
            verts.append([float(s[1]), float(s[2]), float(s[3])])
    v = np.asarray(verts, dtype=float)
    if v.size == 0 or v.shape[0] % 3 != 0:
        raise ValueError(f"{path}: could not parse as binary or ASCII STL.")
    return v.reshape(-1, 3, 3)


class PackedVisibilityRow:
    """Read-only point visibility over looks without unpacking a dense row."""

    __slots__ = ("_packed", "_n_directions")

    def __init__(self, packed: 'np.ndarray', n_directions: int):
        self._packed = packed
        self._n_directions = int(n_directions)

    @property
    def shape(self) -> 'tuple':
        return (self._n_directions,)

    def __len__(self) -> int:
        return self._n_directions

    def __getitem__(self, direction_index: int) -> bool:
        index = int(direction_index)
        if index < 0:
            index += self._n_directions
        if index < 0 or index >= self._n_directions:
            raise IndexError("visibility direction index is out of range")
        return bool(
            int(self._packed[index // 8]) & (1 << (index % 8))
        )

    def to_dense(self) -> 'np.ndarray':
        """Materialize the point-major visibility matrix."""

        return _unpack_little_endian(self._packed)[:self._n_directions].astype(
            bool, copy=False)


class PackedVisibility:
    """Immutable point-major visibility stored as one bit per point/look pair.

    ``shape`` is ``(n_points, n_directions)``. Production point evaluation
    obtains a :class:`PackedVisibilityRow` and tests only requested lit looks;
    it never materializes the full Boolean matrix.
    """

    __slots__ = ("_packed", "_n_points", "_n_directions")

    def __init__(
        self,
        packed: 'np.ndarray',
        *,
        n_points: int,
        n_directions: int,
    ):
        point_count = int(n_points)
        direction_count = int(n_directions)
        if point_count < 0 or direction_count < 0:
            raise ValueError("Packed visibility dimensions must be nonnegative.")
        byte_count = (direction_count + 7) // 8
        raw = np.asarray(packed)
        if raw.dtype != np.uint8 or raw.shape != (point_count, byte_count):
            raise ValueError(
                "packed visibility bytes must have uint8 shape "
                "(n_points, ceil(n_directions / 8))."
            )
        unused = direction_count % 8
        if unused and point_count and np.any(
            raw[:, -1] & np.uint8(0xff ^ ((1 << unused) - 1))
        ):
            raise ValueError("Packed visibility has nonzero unused trailing bits.")
        self._packed = _immutable_array(raw)
        self._n_points = point_count
        self._n_directions = direction_count

    @property
    def shape(self) -> 'tuple':
        return (self._n_points, self._n_directions)

    @property
    def nbytes(self) -> int:
        return int(self._packed.nbytes)

    def with_pairs(self, points: 'np.ndarray', looks: 'np.ndarray') -> 'PackedVisibility':
        """A copy in which these pairs are visible, too."""

        packed = self._packed.copy()
        np.bitwise_or.at(packed, (points, looks >> 3), np.uint8(1) << (looks & 7).astype(np.uint8))
        return PackedVisibility(packed, n_points=self._n_points, n_directions=self._n_directions)

    def row(self, point_index: int) -> 'PackedVisibilityRow':
        index = int(point_index)
        if index < 0:
            index += self._n_points
        if index < 0 or index >= self._n_points:
            raise IndexError("visibility point index is out of range")
        return PackedVisibilityRow(self._packed[index], self._n_directions)

    def column(self, direction_index: int) -> 'np.ndarray':
        """Materialize one look over points without unpacking other looks."""

        index = int(direction_index)
        if index < 0:
            index += self._n_directions
        if index < 0 or index >= self._n_directions:
            raise IndexError("visibility direction index is out of range")
        return (
            self._packed[:, index // 8] & np.uint8(1 << (index % 8))
        ).astype(bool, copy=False)

    def to_dense(self) -> 'np.ndarray':
        """Materialize the point-major visibility matrix."""

        if self._n_directions == 0:
            return np.empty((self._n_points, 0), dtype=bool)
        return _unpack_little_endian(self._packed)[:, :self._n_directions].astype(
            bool, copy=False)


class PointsFromRises:
    """Visibility of points whose edge-on looks were traced from several heights.

    Only those looks differ between the heights, so the others are kept once.
    """

    def __init__(self, others, seen):
        self._others = others               # PackedVisibility without the edge-on looks
        self._seen = seen                   # per height the (points, looks) of those that see it

    def at(self, index: int) -> 'PackedVisibility':
        """The visibility for one of the heights."""

        return self._others.with_pairs(*self._seen[index])


class Occluder:
    """Test triangle-mesh shadowing with a lazily built box tree.

    Points and straight line pieces share one ray/triangle test. The tree only
    discards triangles whose slightly widened box no ray reaches.
    """

    # Rays traced together, and ray/triangle pairs tested together.
    _RAY_BLOCK = 32768
    _PAIR_BLOCK = 16384

    def __init__(self, triangles: 'np.ndarray', scale: 'float' = 1.0,
                 bias: 'Optional[float]' = None):
        tris = np.asarray(triangles, dtype=float)
        if tris.ndim != 3 or tris.shape[1:] != (3, 3) or len(tris) == 0:
            raise ValueError("triangles must have shape (n, 3, 3) with n > 0.")
        if not np.all(np.isfinite(tris)):
            raise ValueError("STL triangles contain NaN or infinite coordinates.")
        scl = float(scale)
        if not np.isfinite(scl) or scl <= 0.0:
            raise ValueError("STL scale must be finite and positive.")


        scaled = np.ascontiguousarray(tris if scl == 1.0 else tris * scl)
        self._tris = _immutable_array(scaled)
        lo = self._tris.reshape(-1, 3).min(0)
        hi = self._tris.reshape(-1, 3).max(0)
        self.diag = float(np.linalg.norm(hi - lo)) or 1.0


        _e = np.linalg.norm(
            self._tris[:, [1, 2, 0], :] - self._tris, axis=2
        ).ravel()
        _e = _e[_e > 0.0]
        self.median_edge = float(np.median(_e)) if _e.size else 0.0


        self._bias = (float(bias) if bias is not None
                      else max(
                          1e-9 * self.diag,
                          min(1e-6 * self.median_edge, 1e-6 * self.diag),
                      ))
        if not np.isfinite(self._bias) or self._bias < 0.0:
            raise ValueError("occlusion bias must be finite and non-negative.")
        self._lock = threading.Lock()
        self._mesh = self._native = None

    @property
    def tris(self) -> 'np.ndarray':
        """Read-only triangle geometry used for visibility decisions."""

        return self._tris

    @property
    def bias(self) -> float:
        """Immutable self-hit distance established at validation."""

        return float(self._bias)

    def execution_snapshot(self) -> 'Occluder':
        """Return isolated execution state sharing only immutable geometry.

        Triangle coordinates are backed by ``bytes``, so they are safe to share.
        Scalar state and the lock remain private to the snapshot: even a caller
        that mutates a reviewed object's private bias from a progress callback
        cannot alter the in-flight visibility calculation.
        """

        clone = object.__new__(type(self))
        clone._tris = self._tris
        clone.diag = float(self.diag)
        clone.median_edge = float(self.median_edge)
        clone._bias = float(self._bias)
        clone._mesh, clone._native = self._mesh, self._native
        clone._lock = threading.Lock()
        return clone

    def __getstate__(self):
        """For another process: without the lock and what the compiled library reads."""
        return dict(self.__dict__, _lock=None, _native=None)

    def __setstate__(self, state):
        self.__dict__.update(state, _lock=threading.Lock())

    @staticmethod
    def _cancelled(cancel_check: 'Optional[Callable[[], bool]]') -> bool:
        return bool(cancel_check is not None and cancel_check())

    def prepare_acceleration(
            self,
            cancel_check: 'Optional[Callable[[], bool]]' = None) -> None:
        """Build the box tree, if needed.

        This method is safe to call more than once and from competing worker
        threads.  Cancellation never publishes a partial tree.
        """
        if self._cancelled(cancel_check):
            raise InterruptedError("Body-shadow acceleration build canceled.")
        with self._lock:
            if self._mesh is None:
                corner = self.tris[:, 0]
                edge1, edge2 = self.tris[:, 1] - corner, self.tris[:, 2] - corner
                self._mesh = (TriangleTree(self.tris), corner, edge1, edge2,
                              self._cross_rows(edge1, edge2))
            if self._native is None and native_rays.available():
                self._native = native_rays.Rays(*self._mesh, self.diag)

    @staticmethod
    def _cross_rows(a: 'np.ndarray', b: 'np.ndarray') -> 'np.ndarray':
        """np.cross for (...,3) row stacks, without its per-call axis overhead."""
        a0, a1, a2 = a[..., 0], a[..., 1], a[..., 2]
        b0, b1, b2 = b[..., 0], b[..., 1], b[..., 2]
        out = np.empty(np.broadcast(a, b).shape, dtype=np.result_type(a, b))
        out[..., 0] = a1 * b2 - a2 * b1
        out[..., 1] = a2 * b0 - a0 * b2
        out[..., 2] = a0 * b1 - a1 * b0
        return out

    def crossings(self, starts, deltas, directions, minimum_t, edge_slack,
                  cancel_check=None):
        """Yield ``(query, low, high)``: where triangles block each moving ray.

        Query ``i`` is the ray along ``directions[i]`` from ``starts[i] +
        s*deltas[i]``. A triangle farther than ``minimum_t``, one distance or one
        per query, blocks it for ``low < s < high`` within 0 to 1: barycentric
        coordinates and ray distance are linear in ``s``, so clipping them is
        exact. ``edge_slack`` closes edges for rays that move parallel to them,
        or not at all.
        Queries come out in order, and one query's hits are never split.
        """
        self.prepare_acceleration(cancel_check)
        tree, corner, edge1, edge2, normal = self._mesh
        determinant_tol = 1e-14 * self.diag ** 2
        dot = lambda a, b: np.einsum("ij,ij->i", a, b)
        minimum_t = np.broadcast_to(np.asarray(minimum_t, float), len(starts))

        for queries, triangles in tree.swept(
                starts, deltas, directions, minimum_t, 4e-9 * self.diag, cancel_check):
            hits = []
            for at in range(0, len(queries), self._PAIR_BLOCK):
                query = queries[at:at + self._PAIR_BLOCK]
                face = triangles[at:at + self._PAIR_BLOCK]
                offset, step = starts[query] - corner[face], deltas[query]
                facing = -dot(directions[query], normal[face])
                usable = np.abs(facing) > determinant_tol
                inverse = 1.0 / np.where(usable, facing, 1.0)
                distance = dot(offset, normal[face]) * inverse - minimum_t[query]
                distance_step = dot(step, normal[face]) * inverse
                ahead = np.flatnonzero(
                    usable & (np.maximum(distance, distance + distance_step) > 0.0))
                query, face, inverse = query[ahead], face[ahead], inverse[ahead]
                offset, step, ray = offset[ahead], step[ahead], directions[query]
                h = self._cross_rows(ray, edge2[face])
                u, u_step = dot(offset, h) * inverse, dot(step, h) * inverse
                v = dot(self._cross_rows(offset, edge1[face]), ray) * inverse
                v_step = dot(self._cross_rows(step, edge1[face]), ray) * inverse
                low, high = np.zeros(len(query)), np.ones(len(query))
                hit = np.ones(len(query), dtype=bool)
                for value, slope, strict in (
                        (u, u_step, False), (v, v_step, False), (1 - u - v, -u_step - v_step, False),
                        (distance[ahead], distance_step[ahead], True)):
                    still = slope == 0.0
                    hit &= ~still | (value > 0.0 if strict else value >= -edge_slack)
                    with np.errstate(over="ignore"):
                        crossing = -value / np.where(still, 1.0, slope)
                    low = np.where(slope > 0.0, np.maximum(low, crossing), low)
                    high = np.where(slope < 0.0, np.minimum(high, crossing), high)
                hit &= high > low
                hits.append((query[hit], low[hit], high[hit]))
            yield tuple(np.concatenate(column) for column in zip(*hits))

    def visible_lines(self, starts, ends, directions, *, facing_normals=None, edge_on=None,
                      cancel_check=None, progress_callback=None):
        """Which parts of straight line pieces are visible from each look.

        Pairs with ``direction.normal <= 0`` are left out as not visible when
        ``facing_normals`` is given. ``edge_on`` then holds a height and an angle in
        degrees: a look closer to the skin than that angle is traced level with it from
        that height, whichever side of it the look is on. Returns a :class:`LineVisibility`,
        or for a list of heights a :class:`LinesFromRises` with one ``at`` each.
        """
        from ghost_backend.geometry.line_visibility import trace_lines
        return trace_lines(self, starts, ends, directions, facing_normals, edge_on,
                           cancel_check, progress_callback)

    def visible(self, points: 'np.ndarray', direction: 'np.ndarray',
                bias: 'Optional[float]' = None, *,
                cancel_check: 'Optional[Callable[[], bool]]' = None) -> 'np.ndarray':
        """Boolean visibility of ``points`` for a COMING-FROM look ``direction``.

        A point is False (shadowed) if the body blocks the segment from the
        point toward the radar (along +direction, to infinity)."""
        raw_points = np.asarray(points, dtype=float)
        pts = np.atleast_2d(raw_points)
        if pts.ndim != 2 or pts.shape[1] != 3:
            raise ValueError("points must have shape (n, 3) or (3,).")
        if not np.all(np.isfinite(pts)):
            raise ValueError("points contain NaN or infinite coordinates.")
        d = np.asarray(direction, dtype=float)
        if d.shape != (3,) or not np.all(np.isfinite(d)):
            raise ValueError("direction must be a finite 3-vector.")
        direction_norm = float(np.linalg.norm(d))
        if direction_norm <= 1e-15:
            raise ValueError("direction must be nonzero.")
        d = d / direction_norm
        e = self.bias if bias is None else float(bias)
        if not np.isfinite(e) or e < 0.0:
            raise ValueError("occlusion bias must be finite and non-negative.")
        if len(pts) == 0:
            return np.ones(0, dtype=bool)
        return self._rays_clear(pts, np.broadcast_to(d, pts.shape), e, cancel_check)

    def _rays_clear(self, origins, directions, minimum_t, cancel_check):
        """True for each ray, given one direction per origin, that meets no triangle."""
        self.prepare_acceleration(cancel_check)
        if native_rays.available():
            return self._native.clear(origins, directions, minimum_t, cancel_check)
        clear = np.ones(len(origins), dtype=bool)
        for query, _low, _high in self.crossings(
                origins, np.zeros_like(origins), directions, minimum_t, 1e-9, cancel_check):
            clear[query] = False
        return clear

    def nearest(self, origins, directions, minimum_t, cancel_check=None):
        """First triangle that each ray meets (-1 for none), and the distance to it.

        Of the two sides of a sheet, which lie at one place, the one that faces the ray.
        """
        self.prepare_acceleration(cancel_check)
        if native_rays.available():
            return self._native.nearest(origins, directions, minimum_t, cancel_check)
        tree, corner, edge1, edge2, normal = self._mesh
        first, reach = np.full(len(origins), -1), np.full(len(origins), np.inf)
        dot = lambda a, b: np.einsum("ij,ij->i", a, b)
        for query, face in tree.swept(
                origins, np.zeros_like(origins), directions,
                np.full(len(origins), float(minimum_t)), 4e-9 * self.diag, cancel_check):
            offset, ray = origins[query] - corner[face], directions[query]
            facing = -dot(ray, normal[face])
            usable = np.abs(facing) > 1e-14 * self.diag ** 2
            inverse = 1.0 / np.where(usable, facing, 1.0)
            distance = dot(offset, normal[face]) * inverse
            u = dot(offset, self._cross_rows(ray, edge2[face])) * inverse
            v = dot(self._cross_rows(offset, edge1[face]), ray) * inverse
            hit = np.flatnonzero(usable & (distance > minimum_t) & (u >= -1e-9)
                                 & (v >= -1e-9) & (u + v <= 1.0 + 1e-9))
            query, face, distance, behind = query[hit], face[hit], distance[hit], facing[hit] < 0.0
            order = np.lexsort((distance, query))
            begin = np.flatnonzero(np.diff(query[order], prepend=-1))
            closest = np.repeat(distance[order[begin]], np.diff(begin, append=len(order)))
            # The rounded coordinates of an STL file part the sides by some 1e-7.
            order = order[distance[order] <= closest + 1e-6 * self.diag]
            order = order[np.lexsort((distance[order], behind[order], query[order]))]
            order = order[np.diff(query[order], prepend=-1) > 0]
            first[query[order]], reach[query[order]] = face[order], distance[order]
        return first, reach

    def triangles_near(self, points, limits, cancel_check=None):
        """Yield (point, triangle) pairs whose boxes lie within each point's limit."""
        self.prepare_acceleration(cancel_check)
        return self._mesh[0].within(points, limits, cancel_check)

    def visible_many(self, points: 'np.ndarray', directions: 'np.ndarray',
                     bias: 'Optional[float]' = None, *,
                     cancel_check: 'Optional[Callable[[], bool]]' = None,
                     progress_callback: 'Optional[Callable[[int, int], None]]' = None
                     ) -> 'np.ndarray':
        """Return a ``(n_directions, n_points)`` visibility matrix."""
        return self.visible_many_packed(
            points, directions, bias, cancel_check=cancel_check,
            progress_callback=progress_callback).to_dense().T

    def visible_many_packed(
            self,
            points: 'np.ndarray',
            directions: 'np.ndarray',
            bias: 'Optional[float]' = None,
            *,
            facing_normals: 'Optional[np.ndarray]' = None,
            edge_on: 'Optional[tuple[np.ndarray, np.ndarray, np.ndarray, float]]' = None,
            cancel_check: 'Optional[Callable[[], bool]]' = None,
            progress_callback: 'Optional[Callable[[int, int], None]]' = None,
            ) -> 'PackedVisibility':
        """Trace and pack point/look visibility in bounded direction batches.

        The result is point-major and occupies one bit per pair. When
        ``facing_normals`` is supplied, pairs with ``direction.normal <= 0``
        remain False without being traced. This matches the point-scatterer's strict
        front-face gate and avoids tracing work whose field contribution is
        known to be zero.

        ``edge_on`` holds the place on the skin and the unit skin normal of each point, one
        or more heights per point as (heights, points), and an angle in degrees. A look closer
        to the skin than that angle is traced level with it from that height, whichever side
        of it the look is on. The result is then a :class:`PointsFromRises` with one ``at``
        for each height.
        """

        raw_points = np.asarray(points, dtype=float)
        pts = np.atleast_2d(raw_points)
        if pts.ndim != 2 or pts.shape[1] != 3:
            raise ValueError("points must have shape (n, 3) or (3,).")
        if not np.all(np.isfinite(pts)):
            raise ValueError("points contain NaN or infinite coordinates.")

        raw_directions = np.asarray(directions, dtype=float)
        dirs = np.atleast_2d(raw_directions)
        if dirs.ndim != 2 or dirs.shape[1] != 3:
            raise ValueError("directions must have shape (n, 3) or (3,).")
        if not np.all(np.isfinite(dirs)):
            raise ValueError("directions contain NaN or infinite coordinates.")
        direction_norms = np.linalg.norm(dirs, axis=1)
        if np.any(direction_norms <= 1e-15):
            raise ValueError("directions must contain nonzero 3-vectors.")
        dirs = dirs / direction_norms[:, None]
        query_bias = self.bias if bias is None else float(bias)
        if not np.isfinite(query_bias) or query_bias < 0.0:
            raise ValueError("occlusion bias must be finite and non-negative.")

        normals = None
        if facing_normals is not None:
            normals = np.atleast_2d(
                np.asarray(facing_normals, dtype=float)
            )
            if normals.shape != pts.shape:
                raise ValueError(
                    "facing_normals must have shape (n_points, 3)."
                )
            if not np.all(np.isfinite(normals)):
                raise ValueError(
                    "facing_normals contain NaN or infinite coordinates."
                )
            normal_norms = np.linalg.norm(normals, axis=1)
            if np.any(normal_norms <= 1e-15):
                raise ValueError(
                    "facing_normals must contain nonzero 3-vectors."
                )
            normals = normals / normal_norms[:, None]

        packed = np.zeros(
            (len(pts), (len(dirs) + 7) // 8), dtype=np.uint8
        )
        # Whole bytes of looks at a time.
        block = 8 * max(1, self._RAY_BLOCK // (8 * max(1, len(pts))))
        pairs = []
        for start in range(0, len(dirs), block):
            looks = dirs[start:start + block]
            seen = (np.ones((len(pts), len(looks)), dtype=bool)
                    if normals is None else normals @ looks.T > 0.0)
            if edge_on is not None:
                places, skin, heights, angle = edge_on
                rise = skin @ looks.T
                level = np.abs(rise) <= np.sin(np.radians(angle))
                seen &= ~level
                point, look = np.nonzero(level)
                pairs.append((point, start + look))
            point, look = np.nonzero(seen)
            seen[point, look] = self._rays_clear(pts[point], looks[look], query_bias, cancel_check)
            packed[:, start // 8:(start + block) // 8] = np.packbits(
                seen, axis=1, bitorder="little")
            if progress_callback is not None:
                progress_callback(min(start + block, len(dirs)), len(dirs))
        if self._cancelled(cancel_check):
            raise InterruptedError("Body-shadow query canceled.")
        others = PackedVisibility(
            packed,
            n_points=len(pts),
            n_directions=len(dirs),
        )
        if edge_on is None:
            return others
        point, look = (np.concatenate(column) for column in zip((np.empty(0, int),) * 2, *pairs))
        up, rays = skin[point], dirs[look]
        rays -= np.einsum("ij,ij->i", rays, up)[:, None] * up
        rays /= np.linalg.norm(rays, axis=1)[:, None]
        clear = [self._rays_clear(places[point] + each[point, None] * up, rays, query_bias, cancel_check)
                 for each in heights]
        return PointsFromRises(others, [(point[seen], look[seen]) for seen in clear])
