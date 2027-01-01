"""The lines of a line part: their points from a CSV, laid on the surface of the body.

A CSV has one row per point, in the order of the line, with the columns ``x, y, z``. A column
``line`` tells several lines apart, and a line that ends at its first point is a closed loop.
``nx, ny, nz`` give the outward direction where there is no surface to take it from, and the side
of a sheet, such as a fin without thickness.

Everything here is in meters and CAD axes, except the points as they stand in a CSV.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
import math
from pathlib import Path
import re

import numpy as np

from .model import UNIT_ABBREVIATIONS, UNIT_SCALE_M

COLUMNS = "line, x, y, z"
MAX_FEATURE_ROWS = 10_000
MAX_CSV_BYTES = 16 * 1024 * 1024
_LINE_NAMES = ("line", "line_id", "line_name", "name")
# What only the CSV of a 3-D part has, one row per copy; see placed_points.
OF_COPIES = {"placement_id", "dataset_id", "angle", "roll_x", "roll_y", "roll_z"}
_PIECES = 32            # of each segment that are checked against the surface, as the build does
_DEEPEST = 9            # at most 2**9 pieces between two points
_NEARBY = 0.02          # share of the body's size up to which points may be moved onto the surface
_HALF_AROUND = 0.42     # rise of the surface over the middle of a chord, as a share of it
_JUST_INSIDE = 0.01     # of a segment, where its outward directions are taken: past a sharp edge
_ROUND = 20.0           # degrees between two triangles up to which they stand for a round surface
_AROUND = 16            # places around a point where the slope of the surface is measured
_WORTH_A_WORD = 0.35    # the least part of a direction along an axis that gets a word
_LEAST_FACING = 0.3     # of a loop toward the outside, or it goes around the body

RIGHT_SIDE_COLOR = ("#4338ca", "#818cf8")      # of the mark on that side in the 3-D view, on a light and on a dark theme


# ---- the CSV ----------------------------------------------------------------

def _number(cell):
    try:
        value = float(cell)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


@dataclass(frozen=True)
class PointTable:
    """A CSV of points: where each of its columns is, and its rows with their numbers."""

    path: Path
    columns: dict[str, int]
    rows: list[tuple[int, list[str]]]

    def cell(self, row, what) -> str:
        column = self.columns.get(what, len(row))
        return row[column] if column < len(row) else ""

    def column_of(self, names) -> str:
        return next((name for name in names if name in self.columns), "")

    def numbers(self, number, row, group) -> list[float]:
        values = []
        for what in group:
            cell = self.cell(row, what)
            values.append(_number(cell))
            if values[-1] is None:
                raise ValueError(f"Row {number} of {self.path.name}: {what} is "
                                 + (f"not a number: {cell}." if cell else "missing."))
        return values


def read_table(path) -> PointTable | None:
    """The table of a CSV of points, or None if it has no columns x, y and z.

    A file of plain numbers, three in a row, needs no names.
    """

    source = Path(path)
    if not source.is_file():
        raise ValueError(f"{source.name} was not found.")
    if source.stat().st_size > MAX_CSV_BYTES:
        raise ValueError(f"{source.name} is larger than 16 MiB.")
    try:
        with source.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            rows = [(reader.line_num, [cell.strip() for cell in row]) for row in reader]
    except UnicodeDecodeError:
        raise ValueError(f"{source.name} holds letters that can't be read. "
                         "In Excel, save it as \"CSV UTF-8\".") from None
    except csv.Error as exc:
        raise ValueError(f"{source.name} can't be read: {exc}.") from None
    rows = [row for row in rows if any(row[1])]
    if not rows:
        return None
    cells = [re.sub(r"\(.*?\)|\[.*?\]", "", cell).strip().casefold().replace(" ", "_") for cell in rows[0][1]]
    if len(cells) == 3 and all(_number(cell) is not None for cell in cells):
        columns = {"x": 0, "y": 1, "z": 2}
    else:
        columns, rows = {name: index for index, name in reversed(list(enumerate(cells))) if name}, rows[1:]
    if not {"x", "y", "z"} <= columns.keys():
        return None
    if len(rows) > MAX_FEATURE_ROWS:
        raise ValueError(f"{source.name} has more than {MAX_FEATURE_ROWS:,} points.")
    return PointTable(source, columns, rows)


def csv_kind(path) -> str:
    """What the points of a CSV are for: a "line", the "copies" of a 3-D part, "either", or "" for neither."""

    table = read_table(path)
    if table is None:
        return ""
    if OF_COPIES & table.columns.keys():
        return "copies"
    named = table.column_of(_LINE_NAMES)
    # A line has two points at least.
    if named in ("", "name") and len({table.cell(row, "name") for _number, row in table.rows}) == len(table.rows):
        return "copies"
    ends = [[table.cell(row, axis) for axis in "xyz"] for _number, row in table.rows]
    return "line" if named or ends and ends[0] == ends[-1] else "either"


@dataclass(frozen=True)
class CsvLine:
    """One line as a CSV has it, in the units of the file."""

    name: str                       # "" if the CSV gives none
    points: np.ndarray
    outward: np.ndarray | None      # at both ends of each segment


def read_lines(path) -> list[CsvLine]:
    """The lines of a CSV, or a ValueError that says which row to correct."""

    table, file = read_table(path), Path(path).name
    if table is None or OF_COPIES & table.columns.keys():
        raise ValueError(f"{file} needs the columns {COLUMNS}, with one row per point. "
                         "The line column is for several lines.")
    named = table.column_of(_LINE_NAMES)
    facing = {"nx", "ny", "nz"} <= table.columns.keys()
    if not table.rows:
        raise ValueError(f"{file} has no points.")
    lines, last = {}, None
    for number, row in table.rows:
        name = table.cell(row, named)
        if name != last and name in lines:
            raise ValueError(f"Row {number} of {file}: the rows of line {name} are not together.")
        values = table.numbers(number, row, ("x", "y", "z", *(("nx", "ny", "nz") if facing else ())))
        last, points = name, lines.setdefault(name, [])
        if points and points[-1][1][:3] == values[:3]:
            raise ValueError(f"Rows {points[-1][0]} and {number} of {file} are the same point.")
        points.append((number, values))
    result = []
    for name, points in lines.items():
        if len(points) < 2:
            raise ValueError(f"{'Line ' + name if name else file} has only one point. A line needs two.")
        held = np.array([values for _number, values in points])
        steps = np.diff(held[:, :3], axis=0)
        steps /= np.linalg.norm(steps, axis=1)[:, None]
        back = np.flatnonzero(np.einsum("ij,ij->i", steps[:-1], steps[1:]) < -1.0 + 1e-10)
        if len(back):
            raise ValueError(f"The line in {file} turns back on itself at row {points[back[0] + 1][0]}.")
        if np.linalg.norm(held[0, :3] - held[-1, :3]) <= 1e-6 * np.ptp(held[:, :3], axis=0).max():
            held[-1, :3] = held[0, :3]
        if facing and np.any(np.linalg.norm(held[:, 3:], axis=1) < 1e-9):
            raise ValueError(f"{file}: an outward direction nx, ny, nz is 0, 0, 0.")
        result.append(CsvLine(name, held[:, :3],
                              np.stack((held[:-1, 3:], held[1:, 3:]), axis=1) if facing else None))
    return result


# ---- on the surface ---------------------------------------------------------

class Skin:
    """The surface of the body: a mesh, or the outline of a round body. False without either."""

    def __init__(self, surface=None, profile=None):
        self.surface, self.profile = surface, profile

    def __bool__(self):
        return self.surface is not None or self.profile is not None

    @property
    def size(self):
        return float(np.ptp(self.profile if self.surface is None else self.surface.triangles.reshape(-1, 3), axis=0).max())

    @property
    def near(self):
        """How far points may be off and still be moved onto it."""

        return _NEARBY * self.size

    def nearest(self, points, hints=None):
        """The nearest places and the outward directions there.

        ``hints`` decide at a sharp edge, and which side of a sheet counts.
        """

        if self.surface is not None:
            _distances, places, outward, _faces = self.surface.nearest(points, normal_hints=hints)
            return places, outward
        return _on_outline(np.asarray(points, float), np.asarray(self.profile, float))

    def piece_widths(self, points, hints=None):
        """How wide the flat piece at each of the points is: its triangle at its narrowest, or a line of the outline."""

        if self.surface is not None:
            return self._narrowest(self.surface.nearest(points, normal_hints=hints)[3])[0]
        places = _on_outline(np.asarray(points, float), np.asarray(self.profile, float))[0]
        level = np.stack([np.hypot(places[:, 0], places[:, 2]), places[:, 1]], axis=1)
        start, along = self.profile[:-1], np.diff(self.profile, axis=0)
        lengths = np.linalg.norm(along, axis=1)
        share = np.einsum("ijk,jk->ij", level[:, None] - start, along) / lengths ** 2
        off = np.linalg.norm(level[:, None] - start - np.clip(share, 0.0, 1.0)[..., None] * along, axis=2)
        return lengths[off.argmin(axis=1)]

    def _narrowest(self, faces):
        """How wide these triangles are at their narrowest, and their longest sides."""

        sides = np.roll(self.surface.triangles[faces], -1, axis=1) - self.surface.triangles[faces]
        longest = np.linalg.norm(sides, axis=2).max(axis=1)
        return np.linalg.norm(np.cross(sides[:, 0], sides[:, 1]), axis=1) / longest, longest

    def outward(self, points, hints=None, *, limit):
        """The outward directions at the nearest places, with the flat triangles of a mesh rounded off.

        A mesh stands for a round surface that its triangles only touch: the direction of one is
        off by up to half its angle to the next. Here it is that of the mean slope within a small
        circle, unless an edge of the body is near, or the round surface would be more than twice
        ``limit`` off the triangle. Then the triangle is meant as it is. From once to twice
        ``limit`` the turn fades out, by the same share all over a triangle. Triangles that taper
        toward a pointed nose or tail get a circle that tapers with them.
        """

        if self.surface is None:
            return self.nearest(points)[1]
        _distances, places, flat, faces = self.surface.nearest(points, normal_hints=hints)
        outward = flat.copy()
        # As wide as the triangle is at its narrowest: one flat piece of a tube, however long it is.
        radius, longest = self._narrowest(faces)
        # And as wide as it is at this place, seen from its nearest corner.
        tapered = np.linalg.norm(self.surface.triangles[faces] - places[:, None], axis=2).min(axis=1) * radius / longest
        across = np.cross(flat, np.eye(3)[np.argmin(np.abs(flat), axis=1)])
        across /= np.linalg.norm(across, axis=1)[:, None]
        turn = 2.0 * np.pi * np.arange(_AROUND) / _AROUND
        rays = (np.cos(turn)[:, None] * across[:, None] + np.sin(turn)[:, None] * np.cross(flat, across)[:, None])
        left = np.arange(len(places))
        for sizes in (radius, 0.5 * radius, 0.25 * radius, tapered, 0.5 * tapered):
            left = left[sizes[left] > 1e-9]
            if not len(left):
                break
            size, up = sizes[left], flat[left]
            around = places[left, None] + size[:, None, None] * rays[left]
            _distances, feet, facing, _faces = self.surface.nearest(
                around.reshape(-1, 3), normal_hints=np.repeat(up, _AROUND, axis=0))
            feet, facing = feet.reshape(around.shape), facing.reshape(around.shape)
            alike = np.einsum("ijk,ik->ij", facing, up)
            bend = np.arccos(np.clip(alike.min(axis=1), -1.0, 1.0))
            smooth = bend < math.radians(_ROUND)
            # The mean slope within a circle is the sum of the heights around it, each times its direction.
            heights = np.einsum("ijk,ijk->ij", feet - around, facing)[smooth] / alike[smooth]
            slope = 2.0 / _AROUND * np.einsum("ij,ijk->ik", heights, rays[left[smooth]]) / size[smooth, None]
            # A round surface over a piece this wide that bends so much toward the next is that high above it.
            height = bend[smooth] * radius[left[smooth]] / 8.0
            slope *= np.clip(2.0 - height / max(limit, 1e-12), 0.0, 1.0)[:, None]
            turned = np.linalg.norm(slope, axis=1) > 1e-9       # not where the skin is flat
            chosen = left[smooth][turned]
            outward[chosen] -= slope[turned]
            outward[chosen] /= np.linalg.norm(outward[chosen], axis=1)[:, None]
            left = left[~smooth]
        return outward


    def at_tips(self, points, *, limit):
        """The outward directions of the points at the tip of a pointed nose or tail, else NaN."""

        if self.surface is not None:
            return self.surface.at_tips(points, limit=limit)
        outward = _on_outline(np.asarray(points, float), np.asarray(self.profile, float))[1]
        found = np.full(outward.shape, np.nan)
        ends = (np.hypot(points[:, 0], points[:, 2]) <= 1e-6 * self.near) & (np.abs(outward[:, 1]) > 1e-6)
        found[ends] = np.sign(outward[ends, 1])[:, None] * [0.0, 1.0, 0.0]
        return found


def _on_outline(points, profile):
    """The nearest places on a round body, whose axis is y, and the outward directions there."""

    nearest, outward = np.empty_like(points), np.empty_like(points)
    start, along = profile[:-1], np.diff(profile, axis=0)
    lengths = np.linalg.norm(along, axis=1)
    if np.any(lengths <= 0):
        raise ValueError("The outline of the body has a piece without a length.")
    for first in range(0, len(points), 128):
        batch = slice(first, first + 128)
        local = points[batch]
        rho = np.hypot(local[:, 0], local[:, 2])
        radial = np.column_stack((local[:, 0], local[:, 2])) / np.maximum(rho[:, None], 1e-280)
        radial[rho < 1e-12] = [0.0, 1.0]
        place = np.column_stack((rho, local[:, 1]))
        share = np.clip(np.sum((place[:, None] - start) * along, axis=-1) / lengths**2, 0.0, 1.0)
        feet = start + share[:, :, None] * along
        index = np.argmin(np.sum((feet - place[:, None])**2, axis=-1), axis=1)
        foot = feet[np.arange(len(local)), index]
        facing = np.column_stack((-along[index, 1], along[index, 0])) / lengths[index, None]
        nearest[batch] = np.column_stack((foot[:, 0] * radial[:, 0], foot[:, 1], foot[:, 0] * radial[:, 1]))
        outward[batch] = np.column_stack((facing[:, 0] * radial[:, 0], facing[:, 1], facing[:, 0] * radial[:, 1]))
    return nearest, outward


@dataclass(frozen=True)
class LaidLine:
    """One line in meters, with the points that it takes to follow the surface."""

    name: str
    points: np.ndarray
    outward: np.ndarray             # at both ends of each segment
    own: np.ndarray                 # which of the points are those of the CSV
    off: np.ndarray | None          # how far each point is above (> 0) or below the surface
    farthest: np.ndarray | None     # the same where each segment is farthest from it
    places: np.ndarray | None       # and where that is


def measure(points, skin, sides=None):
    """How far a path is off the surface: at its points, and where each segment is farthest off.

    ``sides`` are the outward directions at the ends of each segment, which tell above from below on a sheet.
    """

    points = np.asarray(points, float)
    return _measure_segments(np.stack((points[:-1], points[1:]), axis=1), skin, sides)


def _measure_segments(segments, skin, sides=None):
    share = np.linspace(0.0, 1.0, _PIECES + 1)[:, None]
    samples = segments[:, :1] * (1.0 - share) + segments[:, 1:] * share
    hints = None
    if sides is not None:
        middle = sides.sum(axis=1)
        around = np.linalg.norm(middle, axis=1) < 1e-6      # its ends face opposite ways
        middle[around] = sides[around, 0]
        hints = np.repeat(middle, _PIECES + 1, axis=0)
    places, outward = (each.reshape(samples.shape) for each in skin.nearest(samples.reshape(-1, 3), hints))
    away = samples - places
    off = np.copysign(np.linalg.norm(away, axis=-1), np.einsum("ijk,ijk->ij", away, outward))
    worst = np.argmax(np.abs(off), axis=1)
    rows = np.arange(len(off))
    return np.append(off[:, 0], off[-1, -1]), off[rows, worst], samples[rows, worst]


def _follow(points, off, skin, limit):
    """The points with others between them that keep the line on the surface; and which are the given ones.

    ``off`` is how far each point is off the surface. Between two on opposite sides of the body
    the way is not known, so nothing is added there.
    """

    own, active = np.arange(len(points)), np.maximum(off[:-1], off[1:]) <= limit
    for _depth in range(_DEEPEST):
        chosen = np.flatnonzero(active)
        if not len(chosen) or len(points) > MAX_FEATURE_ROWS:
            break
        steps = points[chosen + 1] - points[chosen]
        tries = points[chosen, None] + np.array([0.25, 0.5, 0.75])[:, None] * steps[:, None]
        nearest = skin.nearest(tries.reshape(-1, 3))[0].reshape(tries.shape)
        rise = np.linalg.norm(nearest - tries, axis=-1).max(axis=1)
        # Straight between two points that are a little off is as good as they are.
        close = np.minimum(np.maximum(off[chosen], off[chosen + 1]) + 0.25 * limit, 0.9 * limit)
        bent = (rise > close) & (rise <= np.maximum(_HALF_AROUND * np.linalg.norm(steps, axis=1), close))
        active[chosen[~bent]] = False
        split = chosen[bent]
        points = np.insert(points, split + 1, nearest[bent, 1], axis=0)
        off = np.insert(off, split + 1, 0.0)
        active = np.insert(active, split + 1, True)
        own = own + np.searchsorted(split, own)
    return points, own


def _across(directions, along):
    """Unit directions made perpendicular to a line that runs along ``along``."""

    across = directions - np.einsum("...i,...i", directions, along)[..., None] * along
    size = np.linalg.norm(across, axis=-1, keepdims=True)
    # A line that leaves the surface can run straight along its outward direction.
    other = np.cross(along, np.eye(3)[np.argmin(np.abs(along), axis=-1)])
    across = np.where(size > 1e-6, across, np.broadcast_to(other, across.shape))
    return across / np.linalg.norm(across, axis=-1, keepdims=True)


def lay_line(line, skin, *, scale, limit, onto_surface=False) -> LaidLine:
    """Lay one line of a CSV on the surface of the body.

    Its points stay where they are, or are moved ``onto_surface``. Between two that are within
    ``limit`` of the surface the line follows it.
    """

    points, given = line.points * scale, line.outward
    if not skin:
        if given is None:
            raise ValueError("Choose the body's surface mesh first: the line gets its outward direction from it. "
                             "Or add the columns nx, ny, nz to the CSV.")
        own, segments = np.arange(len(points)), points[1:] - points[:-1]
        outward = _across(given, (segments / np.linalg.norm(segments, axis=1)[:, None])[:, None])
        return LaidLine(line.name, points, outward, own, None, None, None)
    if onto_surface:
        places = skin.nearest(points)[0]
        if np.linalg.norm(points - places, axis=1).max() > skin.near:
            raise ValueError("The points are too far from the surface to be moved onto it. Check the units.")
        points = places
        if np.any(np.linalg.norm(np.diff(points, axis=0), axis=1) < 1e-9):
            raise ValueError("Two points of the line would be at the same place on the surface.")
    before = points
    points, own = _follow(points, np.linalg.norm(points - skin.nearest(points)[0], axis=1), skin, limit)
    steps = np.diff(points, axis=0)
    hints = None
    if given is not None:
        segment = np.clip(np.searchsorted(own, np.arange(len(steps)), side="right") - 1, 0, len(before) - 2)
        hints = given[segment].reshape(-1, 3)
    ends = np.stack((points[:-1] + _JUST_INSIDE * steps, points[1:] - _JUST_INSIDE * steps), axis=1)
    outward = skin.outward(ends.reshape(-1, 3), hints, limit=limit).reshape(ends.shape)
    outward = _across(outward, (steps / np.linalg.norm(steps, axis=1)[:, None])[:, None])
    return LaidLine(line.name, points, outward, own, *measure(points, skin, outward))


def line_rows(laid, dataset_id, line_id, *, scale):
    """Rows of the placement CSV for one laid line."""

    # Twelve digits: a point of the CSV reads as it was entered, whatever its units.
    points = [[f"{value / scale:.12g}" for value in point] for point in laid.points]
    outward = [[[f"{value:.15g}" for value in end] for end in ends] for ends in laid.outward]
    return [[line_id, dataset_id, str(index + 1), *points[index], *points[index + 1], *ends[0], *ends[1]]
            for index, ends in enumerate(outward)]


# ---- what the check says ----------------------------------------------------

def place_words(place_m, units) -> str:
    return ", ".join(plain(value / UNIT_SCALE_M[units], 3) for value in place_m)


def plain(value, decimals) -> str:
    """A number without useless zeros."""

    text = f"{value:.{decimals}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text == "-0" else text


def distance_words(distance_m, units) -> str:
    """A length such as "0.42 in", with two digits that count."""

    value = abs(distance_m) / UNIT_SCALE_M[units]
    decimals = min(6, max(0, 1 - math.floor(math.log10(value)))) if value else 0
    return f"{plain(value, decimals)} {UNIT_ABBREVIATIONS[units]}"


def off_words(distance_m, units) -> str:
    return f"{distance_words(distance_m, units)} {'above' if distance_m > 0.0 else 'below'} the surface"


def _numbers(items, limit=5):
    items = [str(item) for item in items]
    if len(items) > limit:
        return ", ".join(items[:limit]) + f" and {len(items) - limit} more"
    return " and ".join(filter(None, (", ".join(items[:-1]), items[-1])))


def _allowed(limit, units) -> str:
    return f" (allowed: {distance_words(limit, units)})"


def loose_points(off, limit, units, of="") -> str:
    """Which points are off the surface, all told by their numbers from 1, or ""."""

    loose = np.flatnonzero(np.abs(off) > limit)
    if not len(loose):
        return ""
    worst = off[np.argmax(np.abs(off))]
    if len(loose) == 1:
        which = "The point is" if len(off) == 1 else f"Point {loose[0] + 1}{of} is"
        return f"{which} {off_words(worst, units)}{_allowed(limit, units)}."
    which = f"All {len(off)} points" if len(loose) == len(off) else "Points " + _numbers(loose + 1)
    return f"{which} are off the surface, by up to {distance_words(worst, units)}{_allowed(limit, units)}."


def check_lines(laid, limit, units) -> tuple[str, bool]:
    """What the check of a CSV's points against the surface found, and whether all is well."""

    if any(line.off is None for line in laid):
        return "", True
    total = sum(len(line.own) for line in laid)
    offs = [line.off[line.own] for line in laid]
    count = sum(int(np.count_nonzero(np.abs(off) > limit)) for off in offs)
    if count:
        worst = max(range(len(laid)), key=lambda each: np.abs(offs[each]).max())
        if len(laid) == 1 or count == 1:
            return loose_points(offs[worst], limit, units, f" of {laid[worst].name}" if len(laid) > 1 else ""), False
        which = f"All {total}" if count == total else f"{count} of {total}"
        return (f"{which} points are off the surface, by up to "
                f"{distance_words(np.abs(offs[worst]).max(), units)}{_allowed(limit, units)}."), False
    line = max(laid, key=lambda each: np.abs(each.farthest).max())
    worst = int(np.argmax(np.abs(line.farthest)))
    if abs(line.farthest[worst]) > limit:
        after = int(np.searchsorted(line.own, worst, side="right"))
        return (f"Between points {after} and {after + 1}{f' of {line.name}' if len(laid) > 1 else ''} the line is "
                f"{off_words(line.farthest[worst], units)}{_allowed(limit, units)}. Add a point there."), False
    return ("Both points are" if total == 2 else f"All {total} points are") + " on the surface.", True


def fitting_units(lines, skin, limit, units) -> str:
    """Other units in which all points of the CSV would be on the surface, or ""."""

    points = np.concatenate([line.points for line in lines])
    for other, scale in UNIT_SCALE_M.items():
        if other != units:
            tried = points * scale
            if np.linalg.norm(tried - skin.nearest(tried)[0], axis=1).max() <= limit:
                return other
    return ""


@dataclass(frozen=True)
class Offsets:
    """How far the points or lines of one part are off the surface, each where it is farthest."""

    ids: tuple[str, ...]
    off: np.ndarray
    places: np.ndarray

    def beyond(self, limit):
        return np.flatnonzero(np.abs(self.off) > limit)

    def words(self, kind, part, limit, units) -> str:
        """A sentence without its period on what is wrong with a part, or ""."""

        loose = self.beyond(limit)
        if not len(loose):
            return ""
        worst = loose[np.argmax(np.abs(self.off[loose]))]
        off, where = self.off[worst], place_words(self.places[worst], units)
        if len(self.ids) == 1:
            return f"{part} is {off_words(off, units)} at {where}"
        name = self.ids[worst].replace("_", " ")
        if len(loose) == 1:
            return f"{kind} {name} of {part} is {off_words(off, units)} at {where}"
        return (f"{len(loose)} of {len(self.ids)} {kind}s of {part} are off the surface, by up to "
                f"{distance_words(off, units)} at {where}")


def placed_offsets(geometry, skin) -> dict[tuple[str, str], Offsets]:
    """The offsets of every part that was drawn, by its key."""

    found = {}
    if not skin:
        return found
    for name, points in geometry.point_locations_cad_m.items():
        points = np.asarray(points, float).reshape(-1, 3)
        if len(points):
            places, outward = skin.nearest(points, geometry.point_normals_cad.get(name))
            away = points - places
            found["point", name] = Offsets(
                tuple(geometry.point_placement_ids.get(name, ())) or tuple(map(str, range(1, len(points) + 1))),
                np.copysign(np.linalg.norm(away, axis=1), np.einsum("ij,ij->i", away, outward)), points)
    for name, paths in geometry.line_paths_cad_m.items():
        if paths:
            # All in one go: a query for each of many short lines would be slow.
            segments = [np.stack((path[:-1], path[1:]), axis=1) for path in (np.asarray(each, float) for each in paths.values())]
            sides = [geometry.line_endpoint_normals_cad[name][each] for each in paths]
            _off, farthest, places = _measure_segments(np.concatenate(segments), skin, np.concatenate(sides))
            last = np.cumsum([len(each) for each in segments])
            worst = [first + int(np.argmax(np.abs(farthest[first:end])))
                     for first, end in zip(np.append(0, last), last)]
            found["line", name] = Offsets(tuple(map(str, paths)), farthest[worst], places[worst])
    return found


# ---- how the 2-D drawing lies across a line ---------------------------------

def right_of_drawing(points, facing, *, flipped=False):
    """Where the right side (+x) of the 2-D drawing points, halfway along a line.

    ``points`` are the vertices of the line and ``facing`` the outward directions there. Seen
    from outside, and going from the start to the end, it is the right-hand side. ``flipped``
    is for a drawing that has left and right the other way around.
    """

    points, facing = np.asarray(points, float), np.asarray(facing, float)
    steps = np.diff(points, axis=0)
    lengths = np.linalg.norm(steps, axis=1)
    middle = int(np.searchsorted(np.cumsum(lengths), 0.5 * lengths.sum()))
    side = np.cross(steps[middle], facing[middle] + facing[middle + 1])
    side /= max(float(np.linalg.norm(side)), 1e-300)
    return -side if flipped else side


def direction_words(direction) -> str:
    """A direction as axes, the strongest first, such as "+x and \u2212z"; "" for none."""

    named = []
    for axis, words in enumerate((("+x", "\u2212x"), ("+y", "\u2212y"), ("+z", "\u2212z"))):
        part = float(direction[axis])
        named.append((-abs(part), axis, words[part < 0.0]))
    *most, last = [word for size, _axis, word in sorted(named) if -size > _WORTH_A_WORD] or [""]
    return f"{', '.join(most)} and {last}" if most else last


def _inside_is_right(lines):
    """Whether the inside of a loop is on the right of its (vertices, outward directions).

    None if they are no loop, or one that goes around the body.
    """

    ends = [(np.asarray(points[0], float), np.asarray(points[-1], float)) for points, _facing in lines]
    if any(not np.allclose(before[1], after[0], rtol=0.0, atol=1e-9 * max(1.0, float(np.abs(before[1]).max())))
           for before, after in zip(ends[-1:] + ends[:-1], ends)):
        return None
    around = np.concatenate([np.asarray(points, float)[:-1] for points, _facing in lines])
    around = around - around[0]
    area = np.cross(around, np.roll(around, -1, axis=0)).sum(axis=0)
    outward = np.concatenate([np.asarray(facing, float) for _points, facing in lines]).mean(axis=0)
    facing = float(area @ outward) / max(float(np.linalg.norm(area)), 1e-300)
    return None if abs(facing) < _LEAST_FACING else facing < 0.0


def right_side_words(lines, *, flipped=False) -> list[str]:
    """What the right side of the 2-D drawing is toward, for lines of (vertices, outward directions).

    For a closed loop, of one line or of all of them, it is the inside or the outside.
    """

    inside = _inside_is_right(lines) if lines else None
    words = []
    for line in lines:
        right = _inside_is_right([line]) if inside is None else inside
        words.append(direction_words(right_of_drawing(*line, flipped=flipped)) if right is None
                     else "inside the loop" if right != flipped else "outside the loop")
    return words
