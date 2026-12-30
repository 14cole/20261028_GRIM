"""Gaps that go all the way around the body of a feature assembly.

A ring is a mapping in ``FeatureAssemblyRequest.rings``:

    name         unique name
    with_gap     GHOST body-of-revolution result of the round body with the gap
    without_gap  the same round body without it, solved at the same looks
    enabled      optional, default True

What the gap adds is the difference of the two solved fields. GHOST measures both
from the vehicle's origin, so the difference needs no position: the outlines in the
files say where the gap is. They also show whether the gap lies on the body's skin,
and whether the body has it already.
"""
import hashlib
import json

import numpy as np


# Outlines count as different where they lie this share of the body's size apart.
_SAME_OUTLINE = 2.0e-5
# A curve drawn with other points is no gap. All points of both drawings lie on one curve there: they
# turn one way, or once the other way in between. So a gap has to go in and out again, leave a straight
# piece of the other drawing, or have a corner as sharp as this.
_CORNER = np.cos(np.deg2rad(45.0))
# Outlines that differ at more places than this were drawn with other points. The last decimal moves
# a point by up to 0.7 of it then, and one drawing against the other by up to 1.4.
_FEW_PLACES, _ROUNDED = 3, 1.5
_SAME_LOOK_DEG = 1.0e-5
_AROUND = 36        # places around the body at which a gap is compared with its skin


def active_rings(request):
    return [ring for ring in request.rings if ring.get("enabled", True)]


def _lengths(outline):
    """How far along an outline each of its points is."""

    return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(outline, axis=0), axis=1))])


def _nearest(outline, points):
    """(shortest distance of (rho, z) points to an outline, how far along it that is)"""

    start, along, before = outline[:-1], np.diff(outline, axis=0), _lengths(outline)
    square = np.maximum(np.sum(along**2, axis=1), 1.0e-300)
    found = []
    for few in np.array_split(points, 1 + len(points) // 512):
        away = few[:, None] - start
        share = np.clip(np.sum(away * along, axis=-1) / square, 0.0, 1.0)
        off = np.sum((away - share[..., None] * along)**2, axis=-1)
        each, least = np.arange(len(few)), np.argmin(off, axis=1)
        found.append(np.stack([np.sqrt(off[each, least]),
                               before[least] + share[each, least] * np.diff(before)[least]]))
    return np.concatenate(found, axis=1)


def _within(outline, point):
    """Whether a (rho, z) point lies inside the round body."""

    rho, z = np.concatenate([outline, [[0.0, outline[-1, 1]], [0.0, outline[0, 1]], outline[0]]]).T
    crossed = (z[:-1] > point[1]) != (z[1:] > point[1])
    at = rho[:-1][crossed] + (point[1] - z[:-1][crossed]) * (
        np.diff(rho)[crossed] / np.diff(z)[crossed])
    return bool(np.count_nonzero(at > point[0]) % 2)


def _places(outline, step):
    """Points along an outline, no further apart than ``step``."""

    pieces = [np.linspace(a, b, max(1, int(np.ceil(np.linalg.norm(b - a) / step))), endpoint=False)
              for a, b in zip(outline[:-1], outline[1:])]
    return np.concatenate([*pieces, outline[-1:]])


def _stretches(apart):
    """(first, last) of each run of points that are apart."""

    changes = np.flatnonzero(np.diff(np.concatenate([[False], apart, [False]]).astype(int)))
    return list(zip(changes[::2], changes[1::2]))


def _last_decimal(outline):
    """One unit of the last decimal that an outline was written with, in meters, or 0 if there is none."""

    for step in sorted((unit * 10.0**-digits for unit in (1.0, 0.0254, 0.3048) for digits in range(2, 7)), reverse=True):
        counts = outline / step
        if np.mean(np.abs(counts - np.round(counts)) < 1.0e-4) > 0.9:
            return step
    return 0.0


def _corners(outline, tolerance):
    """The corners of an outline that are more than the tolerance can make of it."""

    if tolerance > 0.0:
        outline = outline[[0, *_bends(outline, tolerance), len(outline) - 1]]
    way = np.diff(outline, axis=0)
    way = way / np.maximum(np.linalg.norm(way, axis=1), 1.0e-300)[:, None]
    return outline[1:-1][np.sum(way[:-1] * way[1:], axis=1) < _CORNER]


def _bends(path, tolerance):
    """The points of a path that it takes to stay within the tolerance of it, without the two ends."""

    kept, parts = [], [(0, len(path) - 1)]
    while parts:
        first, last = parts.pop()
        if last - first > 1:
            away, _along = _nearest(path[[first, last]], path[first + 1:last])
            if away.max() > tolerance:
                middle = first + 1 + int(np.argmax(away))
                kept.append(middle)
                parts += [(first, middle), (middle, last)]
    return np.sort(np.array(kept, int))


def _together(one, other):
    """The points of two outlines in their order along the second: the points, how far they are off it and along it."""

    off, along = np.concatenate([_nearest(other, one), [np.zeros(len(other)), _lengths(other)]], axis=1)
    order = np.argsort(along, kind="stable")
    path = np.concatenate([one, other])[order]
    own = np.concatenate([[True], np.linalg.norm(np.diff(path, axis=0), axis=1) > 1.0e-9 * along.max()])
    return path[own], off[order][own], along[order][own]


def _goes_in_and_out(path, off, along, start, end, depth, rounding):
    """Whether a path turns one way from ``start`` to ``end``, and the other way both before and after that."""

    first = max(int(np.searchsorted(along, 2.0 * start - end, "right")) - 1, 0)
    last = int(np.searchsorted(along, 2.0 * end - start)) + 1
    path, off, along = path[first:last], off[first:last], along[first:last]
    bends = _bends(path, max(0.2 * depth, rounding))
    way = np.diff(path[np.concatenate([[0], bends, [len(path) - 1]])], axis=0)
    turns = np.sign(way[:-1, 0] * way[1:, 1] - way[:-1, 1] * way[1:, 0])
    own = off[bends] < 1.01 * depth                 # and not in a deeper gap beside it
    turns, bends = turns[own], along[bends][own]
    return any(np.any(turns[:each] == -turns[each]) and np.any(turns[each + 1:] == -turns[each])
               for each in np.flatnonzero((bends >= start) & (bends <= end) & (turns != 0.0)))


def _leaves_a_straight_piece(with_gap, without_gap, start, end, same):
    """Whether an outline leaves one straight piece of the other at ``start`` and comes back to it at ``end``.

    It has to run along that piece before or after that too. On the other side the piece can end at a corner there.
    """

    off, along = _nearest(without_gap, with_gap)
    middle = _nearest(without_gap, 0.5 * (with_gap[1:] + with_gap[:-1]))[0]
    beside = np.flatnonzero((off[1:] <= same) & (off[:-1] <= same) & (middle <= same) & (np.diff(along) > same))
    before, after = beside[along[beside + 1] <= start], beside[along[beside] >= end]
    if not (len(before) and len(after)):
        return False
    first, last, places = before[-1], after[0] + 1, _lengths(without_gap)
    for one, two in ((first, last), (first, last - 1), (first + 1, last)):
        clean = without_gap[(places > along[one]) & (places < along[two])]
        between = np.concatenate([clean, with_gap[[first + 1, last - 1]]])
        if (_nearest(with_gap[[one, two]], between)[0] <= same).all():
            return True
    return False


def gap_places(with_gap, without_gap):
    """Where the outline with the gap leaves the other one.

    Returns one record per gap with its two ``edges`` on the clean skin and its
    ``deepest`` point, as (rho, z) in meters, and the ``depth`` there.
    """

    size = float(np.max(np.ptp(np.concatenate([with_gap, without_gap]), axis=0)))
    limit = _SAME_OUTLINE * size
    points = _places(with_gap, size / 4000.0)
    away, along = _nearest(without_gap, points)
    stretches = _stretches(away > limit)
    rounded = np.zeros(2)
    if max(len(stretches), len(_stretches(away > 0.01 * limit))) > _FEW_PLACES:
        rounded = _ROUNDED * np.array([_last_decimal(with_gap), _last_decimal(without_gap)])
    # Corners of one outline that the other does not pass through.
    corners = _corners(without_gap, rounded[1])
    corners = _nearest(without_gap, corners[_nearest(with_gap, corners)[0] > limit])[1]
    sharp = np.isin(points @ [1.0, 1.0j], _corners(with_gap, rounded[0]) @ [1.0, 1.0j])
    drawn = _together(with_gap, without_gap)
    found, plain = [], []
    for number, (first, last) in enumerate(stretches):
        deepest = first + int(np.argmax(away[first:last]))
        depth, before, after = float(away[deepest]), max(first - 1, 0), min(last, len(points) - 1)
        gap = {"edges": points[[before, after]], "deepest": points[deepest], "depth": depth}
        if not (sharp[first:last].any()
                or np.any((corners > along[before]) & (corners < along[after]))):
            # It begins and ends where it is a tenth as deep, but not beyond the next one.
            left = stretches[number - 1][1] if number else 0
            right = stretches[number + 1][0] - 1 if number + 1 < len(stretches) else len(points) - 1
            quiet = np.flatnonzero(away <= 0.1 * depth)
            start = along[max([left, *quiet[quiet < deepest][-1:]])]
            end = along[min([right, *quiet[quiet > deepest][:1]])]
            if not (_goes_in_and_out(*drawn, start, end, depth, min(rounded[rounded > 0.0], default=0.0))
                    or depth > rounded.min() and _leaves_a_straight_piece(
                        with_gap, without_gap, along[before], along[after], 1.0e-4 * limit)):
                plain.append(gap)
                continue
        found.append(gap)
    return found or sorted(plain, key=lambda gap: gap["depth"])[-1:]


def _around(places):
    """Points all the way around the axis at each (rho, z) place: (place, angle, 3)."""

    turn = 2.0 * np.pi * np.arange(_AROUND) / _AROUND
    rho, z = np.asarray(places, float).T
    return np.stack([rho[:, None] * np.cos(turn), rho[:, None] * np.sin(turn),
                     np.repeat(z[:, None], _AROUND, axis=1)], axis=-1)


class RingGap:
    """What a gap around a round body adds at every look of a radar grid."""

    def __init__(self, name, with_gap, without_gap):
        from ghost_backend.assembly.fields import (
            _load_grim, load_body_grim, load_body_profile_grim,
        )

        self.name, self.paths = name, (str(with_gap), str(without_gap))
        self.files = tuple(str(path).replace("\\", "/").rsplit("/", 1)[-1] for path in self.paths)
        self.directions = None
        self.bodies, self.outlines = [], []
        for path, label in zip(self.paths, self.files):
            payload = _load_grim(path)
            if "body_model_aspects_deg" not in payload or "body_profile_rho_m" not in payload:
                raise ValueError(
                    f"Gap {name!r}: {label} is not a round body from GHOST. Solve the body "
                    "with the gap and without it in GHOST's Body of Revolution page, and "
                    "choose the two files that it saves.")
            self.bodies.append(load_body_grim(path, loaded_grim=payload))
            self.outlines.append(np.asarray(load_body_profile_grim(path), float))
        self.gaps = gap_places(*self.outlines)
        if not self.gaps:
            raise ValueError(
                f"Gap {name!r}: {self.files[0]} and {self.files[1]} hold the same outline, so "
                "there is no gap between them.")

    def _solved(self, frequency_ghz):
        """The amplitudes of both files at ``directions``: two of (VV, HH)."""

        from ghost_backend.assembly.fields import _aspect_of, _pick_body

        looks = _aspect_of(self.directions, np.array([0.0, 0.0, 1.0]))
        found = []
        for bodies, label in zip(self.bodies, self.files):
            try:
                body = _pick_body(bodies, frequency_ghz)
            except ValueError:
                raise ValueError(
                    f"Gap {self.name!r}: {label} was not solved at {frequency_ghz:.10g} GHz. Solve both "
                    "round bodies at the frequencies of the vehicle's body.") from None
            angles = np.asarray(body["theta_deg"], float)
            after = np.clip(np.searchsorted(angles, looks), 0, len(angles) - 1)
            before = np.maximum(after - 1, 0)
            nearest = np.where(np.abs(angles[after] - looks) <= np.abs(angles[before] - looks), after, before)
            missing = np.unique(np.round(looks[np.abs(angles[nearest] - looks) > _SAME_LOOK_DEG], 6))
            if len(missing):
                raise ValueError(
                    f"Gap {self.name!r}: {label} was not solved at {len(missing):,} of the angles from "
                    f"+y that the vehicle's body has, such as {missing[0]:.4g} deg. Solve both "
                    "round bodies at the azimuths and elevations of the vehicle's body.")
            found.append((np.asarray(body["amp_vv"])[nearest], np.asarray(body["amp_hh"])[nearest]))
        return found

    def on_grid(self, grid):
        """Look from a radar grid, at every look of which both files must be solved."""

        from ghost_backend.assembly.fields import radar_frame_basis

        self.directions, _basis = radar_frame_basis(
            grid["azimuths_deg"], grid["elevations_deg"], grid["axis_az_deg"],
            grid["axis_el_deg"], grid.get("roll_deg", 0.0))
        for frequency in grid["frequencies_ghz"]:
            self._solved(float(frequency))

    def field(self, frequency_ghz):
        """The field with the gap less the field without it, at ``directions``.

        The two solutions already hold how the round body hides its own gap.
        """

        with_gap, without_gap = self._solved(float(frequency_ghz))
        return {"F_vv": with_gap[0] - without_gap[0], "F_hh": with_gap[1] - without_gap[1],
                "F_vh": np.zeros(len(self.directions), complex)}

    def is_cut_in(self):
        """Whether the first file is the one with the gap: it is cut deeper into the second outline than that into it."""

        first, second = self.outlines
        deep, other = (max([gap["depth"] for gap in gaps if _within(outline, gap["deepest"])], default=0.0)
                       for gaps, outline in ((self.gaps, second), (gap_places(second, first), first)))
        return deep > other

    def rings_cad_m(self, samples=72):
        """One closed path around the body per gap, in the CAD frame, to be drawn."""

        turn = 2.0 * np.pi * np.arange(samples + 1) / samples
        paths = []
        for gap in self.gaps:
            rho, z = gap["edges"].mean(axis=0)
            paths.append(np.column_stack([rho * np.cos(turn), np.full(samples + 1, z), rho * np.sin(turn)]))
        return paths

    def on_body(self, distance, limit_m, *, solved_with_this_shape=False):
        """What to check about the place of the gap.

        ``distance`` returns how far points of the vehicle frame lie from the body's skin.
        """

        found = []
        for gap in self.gaps:
            at = gap["edges"].mean(axis=0)[1] / 0.0254
            floor = float(np.median(distance(_around([gap["deepest"]])[0])))
            if floor < 0.25 * gap["depth"]:
                if not self.is_cut_in():
                    raise ValueError(
                        f"Gap {self.name!r}: the gap is in {self.files[1]}, the file without it. "
                        "Swap the two files.")
                text = (f"Gap {self.name!r} is already in the shape of the body, {at:.4g} in along "
                        "it, so it would count twice.")
                if solved_with_this_shape:
                    raise ValueError(f"{text} Uncheck Use on the gap, or solve the body without it.")
                found.append(f"{text} Uncheck Use on the gap if the body's response was solved with it.")
                continue
            off = max(float(np.median(distance(ring))) for ring in _around(gap["edges"]))
            if off > limit_m:
                raise ValueError(
                    f"Gap {self.name!r} lies {off / 0.0254:.3g} in off the skin of the body, {at:.4g} in "
                    "along it. The round body in its files must be the vehicle's own: the same "
                    "size, with its axis on the vehicle's y-axis, the same origin and its top toward +y. "
                    f"Up to {limit_m / 0.0254:.3g} in is accepted.")
        return found


def open_ring(ring, *, base_dir=None):
    """The checked :class:`RingGap` of one record."""

    from GRIM_Backend.assembly.calculation.workflow import resolve_path

    name = str(ring.get("name", "")).strip()
    if not name:
        raise ValueError("Every gap needs a name.")
    paths = []
    for key, which in (("with_gap", "with the gap"), ("without_gap", "without the gap")):
        if not str(ring.get(key) or "").strip():
            raise ValueError(f"Gap {name!r}: choose the file {which}.")
        paths.append(resolve_path(ring[key], base_dir=base_dir))
        if not paths[-1].is_file():
            raise FileNotFoundError(f"Gap {name!r}: the file {which} was not found: {paths[-1]}")
    return RingGap(name, *paths)


def bind_rings(request, grid):
    """Every ring in use, checked against one radar grid."""

    rings = active_rings(request)
    names = [str(ring.get("name", "")).strip() for ring in rings]
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ValueError("Gap names must be unique: " + ", ".join(repeated) + ".")
    bound = [open_ring(ring, base_dir=request.base_dir) for ring in rings]
    for ring in bound:
        ring.on_grid(grid)
    return bound


def ring_record(ring, digests):
    """Provenance of one ring, with a signature that identifies the same gap."""

    return {
        "schema": "ghost.assembly.ring-gap.v1",
        "gap": ring.name,
        "component_signature": hashlib.sha256(json.dumps(
            [digests[path] for path in ring.paths]).encode("utf-8")).hexdigest(),
        "with_gap": {"path": ring.paths[0], "sha256": digests[ring.paths[0]]},
        "without_gap": {"path": ring.paths[1], "sha256": digests[ring.paths[1]]},
        "places_rho_z_m": [
            {"edges": gap["edges"].tolist(), "depth": gap["depth"]} for gap in ring.gaps],
        "model_scope": "exact for the round body; not hidden by wings or fins, no coupling to them",
    }
