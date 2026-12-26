"""Wings that the body mesh already contains.

Aircraft meshes usually hold the wings. A wing part placed there lies inside its
own mesh, which would hide it from every look. The section solve already counts
how the wing shades itself, so only what lies beyond the wing may hide it: a ray
from the wing meets nothing until it has left the wing's drawn volume. Fuselage,
tail and stores past that still hide it.

All coordinates are axis-frame meters.
"""
import math

import numpy as np

from ghost_backend.geometry.line_visibility import trace_lines

# Share of a wing's span outside the body where the mesh must hold a surface of
# this wing to call the wing its own, and the least share of the whole span.
_CONTAINED = 0.5
_LEAST_OWN = 0.1
# How far the meshed wing may differ from the drawn section and still be taken as
# the same wing: along the chord, and across it relative to the thickness.
_CHORD_SLACK = 0.25
_THICKNESS_SLACK = 0.5
_THINNEST_SLACK = 0.03
_END_SLACK = 0.05
_SAMPLES = 24


def _all_around():
    """26 looks spread over the sphere."""
    grid = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1)
                     for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float)
    # Turned a little, so that no look runs along the faces of an aligned mesh.
    a, b = 0.13, 0.21
    turn = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    turn = turn @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    return grid / np.linalg.norm(grid, axis=1)[:, None] @ turn


class _Section:
    """How far a drawn section reaches in every direction, with the slack."""

    def __init__(self, outline):
        ends = np.asarray(outline, float).reshape(-1, 2, 2)
        points = ends.reshape(-1, 2)
        turns = np.radians(np.arange(36) * 5.0)
        across = points @ np.stack([np.cos(turns), np.sin(turns)])
        widths = np.ptp(across, axis=0)
        self.chord = float(widths.max())
        thin = turns[int(np.argmin(widths))]
        angles = thin + np.radians(np.arange(24) * 15.0)
        self.planes = np.stack([np.cos(angles), np.sin(angles)])            # (2, 24)
        slack = (np.abs(np.sin(angles - thin)) * _CHORD_SLACK * self.chord
                 + np.abs(np.cos(angles - thin)) * max(
                     _THICKNESS_SLACK * float(widths.min()), _THINNEST_SLACK * self.chord))
        # The span line carries the wing's phase and need not be on the section.
        self.reach = np.maximum((points @ self.planes).max(axis=0), 0.0) + slack
        # Three points halfway between the two sides, along the chord.
        chord_axis = np.array([-math.sin(thin), math.cos(thin)])
        thin_axis = np.array([math.cos(thin), math.sin(thin)])
        along, height = ends @ chord_axis, ends @ thin_axis
        middle = []
        for share in (0.25, 0.5, 0.75):
            at = along.min() + share * np.ptp(along)
            low, high = along.min(axis=1), along.max(axis=1)
            cut = np.flatnonzero((low <= at) & (high >= at) & (high > low))
            if not len(cut):
                continue
            fraction = (at - along[cut, 0]) / (along[cut, 1] - along[cut, 0])
            sides = height[cut, 0] + fraction * (height[cut, 1] - height[cut, 0])
            middle.append(at * chord_axis + 0.5 * (sides.min() + sides.max()) * thin_axis)
        self.middle = np.array(middle).reshape(-1, 2)


class WingInMesh:
    """Where one wing part lies inside a mesh, and what then may hide it.

    ``stations`` are those of a ``SectionExpansion`` and ``outlines`` maps each
    geometry file to its drawn ``(n, 2, 2)`` line pieces in meters.
    """

    def __init__(self, stations, outlines, occluder, cancel_check=None):
        self.occluder = occluder
        sections = {path: _Section(outline) for path, outline in outlines.items()}
        self._root = np.array([segment[0] for _l, _g, segment, _n in stations])
        span = np.array([segment[1] - segment[0] for _l, _g, segment, _n in stations])
        self._length = np.linalg.norm(span, axis=1)
        self._span = span / self._length[:, None]
        self._normals = np.array([normals for _l, _g, _s, normals in stations])
        self._sections = [sections[path] for _l, path, _s, _n in stations]
        self._side = np.array([label.endswith("(mirror)") for label, *_rest in stations])
        self._next = self._joined()
        self.contained = np.zeros(len(stations), bool)
        hidden, deep, own = self._shares(cancel_check)
        weight = self._length
        for side in np.unique(self._side):
            mine = self._side == side
            whole, held = weight[mine].sum(), weight[mine] @ own[mine]
            outside = whole - weight[mine] @ deep[mine]
            if held >= max(_CONTAINED * outside, _LEAST_OWN * whole):
                self.contained |= mine
        loose = ~self.contained
        # Share of the wing that is inside the mesh without being the mesh's own.
        self.buried_share = float(
            weight[loose] @ hidden[loose] / weight.sum()) if loose.any() else 0.0

    def _joined(self):
        """Station and end that continue each station's root [0] and tip [1]."""
        ends = np.stack([self._root, self._root + self._span * self._length[:, None]], axis=1)
        joined = -np.ones((len(ends), 2), int)
        for station in range(len(ends)):
            for end in (0, 1):
                gap = np.linalg.norm(ends - ends[station, end], axis=2)
                gap[station] = np.inf
                other = np.unravel_index(int(np.argmin(gap)), gap.shape)
                if gap[other] <= 1e-3 * self._sections[station].chord:
                    joined[station, end] = other[0]
        return joined

    def _frame(self, station, share):
        """Chordwise (2-D +x) and normal (2-D +y) unit vectors along one station."""
        first, last = self._normals[station]
        normal = first + share[:, None] * (last - first)
        normal /= np.linalg.norm(normal, axis=1)[:, None]
        return np.cross(self._span[station], normal), normal

    def _points(self, station, share, offsets):
        x_axis, y_axis = self._frame(station, share)
        axis = self._root[station] + (share * self._length[station])[:, None] * self._span[station]
        return (axis[:, None] + offsets[None, :, :1] * x_axis[:, None]
                + offsets[None, :, 1:] * y_axis[:, None])

    def _shares(self, cancel_check):
        """Shares of each station: hidden from all around, deep inside the body, and its own.

        The mesh holds the wing itself where it has a surface within the drawn section, with
        the slack, and nothing beyond it in the same direction. A place is hidden where the
        span line, from which the looks are traced, or most of the section meets the mesh all
        around; hidden without being the wing's own is deep inside the body.
        """
        looks = _all_around()
        turns = np.radians(np.arange(16) * 22.5 + 5.0)
        count = max(3, int(math.ceil(_SAMPLES / len(self._length))))
        share = (np.arange(count) + 0.5) / count
        shares = []
        for station, section in enumerate(self._sections):
            points = self._points(
                station, share, np.concatenate([np.zeros((1, 2)), section.middle]))
            hidden = ~self.occluder.visible_many(
                points.reshape(-1, 3), looks, cancel_check=cancel_check).any(axis=0)
            hidden = hidden.reshape(count, -1)
            inside = hidden[:, 0] | (2 * hidden[:, 1:].sum(axis=1) > len(section.middle))
            x_axis, y_axis = self._frame(station, share)
            rays = (np.cos(turns)[None, :, None] * x_axis[:, None]
                    + np.sin(turns)[None, :, None] * y_axis[:, None])
            starts = np.broadcast_to(points[:, :1], rays.shape).reshape(-1, 3)
            rays = rays.reshape(-1, 3)
            clear = self.clearance(
                station, np.repeat(share * self._length[station], len(turns)), rays)
            near, far = (self.occluder._rays_clear(starts, rays, distance, cancel_check)
                         for distance in (self.occluder.bias, clear))
            mine = (far & ~near).reshape(count, -1).any(axis=1)
            shares.append([np.mean(inside), np.mean(inside & ~mine), np.mean(mine)])
        return np.array(shares).T

    def clearance(self, station, along, looks):
        """How far each look runs inside the wing, from ``along`` its span line."""
        looks = np.asarray(looks, float)
        total = np.zeros(len(looks))
        active = np.arange(len(looks))
        along, offset = np.asarray(along, float), np.zeros((len(looks), 2))
        at = np.full(len(looks), station)
        for _step in range(len(self._length)):
            following = []
            for current in np.unique(at):
                here = np.flatnonzero(at == current)
                query, section = active[here], self._sections[current]
                look, length = looks[query], self._length[current]
                x_axis, y_axis = self._frame(current, np.clip(along[here] / length, 0.0, 1.0))
                rate = np.stack([np.einsum("ij,ij->i", look, axis)
                                 for axis in (x_axis, y_axis)], axis=1) @ section.planes
                gap = section.reach - offset[here] @ section.planes
                with np.errstate(divide="ignore", invalid="ignore"):
                    leave = np.where(rate > 0.0, gap / rate, np.inf).min(axis=1)
                inside = (gap >= 0.0).all(axis=1)
                leave = np.where(inside, leave, 0.0)
                # A free end has some slack; a joint goes on in the next station.
                speed = look @ self._span[current]
                end = (speed > 0.0).astype(int)
                other = self._next[current][end]
                other = np.where((other >= 0) & self.contained[other], other, -1)
                slack = np.where(other < 0, _END_SLACK * section.chord, 0.0)
                room = np.where(end == 1, length - along[here], along[here]) + slack
                with np.errstate(divide="ignore", invalid="ignore"):
                    stop = np.where(speed != 0.0, room / np.abs(speed), np.inf)
                passes = inside & (stop < leave) & (other >= 0)
                run = np.minimum(leave, np.maximum(stop, 0.0))
                total[query] += run
                if passes.any():
                    point = (self._root[current] + along[here][:, None] * self._span[current]
                             + offset[here][:, :1] * x_axis + offset[here][:, 1:] * y_axis
                             + run[:, None] * look)[passes]
                    following.append((query[passes], other[passes], point))
            if not following:
                break
            active, at, point = (np.concatenate(part) for part in zip(*following))
            along, offset = np.empty(len(active)), np.empty((len(active), 2))
            for current in np.unique(at):
                here = np.flatnonzero(at == current)
                relative = point[here] - self._root[current]
                along[here] = np.clip(relative @ self._span[current], 0.0, self._length[current])
                axes = self._frame(current, along[here] / self._length[current])
                offset[here] = np.stack(
                    [np.einsum("ij,ij->i", relative, axis) for axis in axes], axis=1)
        return total

    def for_station(self, station):
        """The occluder that station ``station`` is traced against."""
        return _Beyond(self, station) if self.contained[station] else self.occluder

    def still_covered(self, cancel_check=None):
        """Whether the meshed wing reaches past the drawn one over half the span."""
        turns = np.radians(np.arange(16) * 22.5 + 5.0)
        covered, weight = [], []
        share = (np.arange(8) + 0.5) / 8
        for station in np.flatnonzero(self.contained):
            x_axis, y_axis = self._frame(station, share)
            looks = (np.cos(turns)[None, :, None] * x_axis[:, None]
                     + np.sin(turns)[None, :, None] * y_axis[:, None])
            points = self._points(station, share, np.zeros((1, 2)))
            starts = np.broadcast_to(points, looks.shape).reshape(-1, 3)
            looks = looks.reshape(-1, 3)
            clear = self.clearance(
                station, np.repeat(share * self._length[station], len(turns)), looks)
            near, far = (self.occluder._rays_clear(starts, looks, distance, cancel_check)
                         for distance in (clear, clear + self._sections[station].chord))
            covered.append((far & ~near).reshape(len(share), -1).any(axis=1).mean())
            weight.append(self._length[station])
        return bool(covered) and float(np.average(covered, weights=weight)) >= 0.5


class _Beyond:
    """Shadowing of one station by whatever lies beyond its own wing."""

    def __init__(self, wing, station):
        self._wing, self._station = wing, station

    def visible_lines(self, starts, ends, directions, *, facing_normals=None,
                      cancel_check=None, progress_callback=None):
        wing, station = self._wing, self._station
        along = (0.5 * (starts + ends) - wing._root[station]) @ wing._span[station]
        return trace_lines(
            wing.occluder, starts, ends, directions, facing_normals, cancel_check,
            progress_callback,
            clearance=lambda pieces, looks: wing.clearance(station, along[pieces], looks))
