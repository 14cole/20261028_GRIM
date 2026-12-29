"""The places of a 3-D part that stands at several points: from a CSV, with the way it is turned.

A CSV has one row per copy, with the columns ``x, y, z``. ``angle`` turns a copy: the direction
in which the +X of the solved model points on the vehicle, in degrees as seen from above,
counted like the azimuth from +x toward +y. Where nothing is given it points toward +y.
On a wall that angle says too little; ``roll_x, roll_y, roll_z`` give the direction there.
``nx, ny, nz`` give the outward direction where the surface of the body does not, and the side of
a sheet, such as a fin without thickness.

Everything here is in meters and CAD axes, except the points as they stand in a CSV.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .line_points import loose_points, read_table

COLUMNS = "x, y, z, angle"
_OUTWARD, _TURN = ("nx", "ny", "nz"), ("roll_x", "roll_y", "roll_z")
_NAMES = ("placement_id", "name", "id", "point")
_PART = "dataset_id"            # of the CSVs that held several parts at once
_WALL = 0.17                    # the upward part of an outward direction, 10 degrees from vertical
_ALONG = 0.35                   # of a direction out of a wall, below which it counts as along it


@dataclass(frozen=True)
class CsvPoints:
    """The points as a CSV has them, in the units of the file; what is not given is NaN."""

    names: tuple[str, ...]
    points: np.ndarray
    outward: np.ndarray
    angle_deg: np.ndarray
    toward: np.ndarray          # +X of the model, as a direction
    rows: tuple[int, ...]


@dataclass(frozen=True)
class LaidPoints:
    """The points in meters, with where +Z and +X of the solved model point."""

    names: tuple[str, ...]
    points: np.ndarray
    outward: np.ndarray
    toward: np.ndarray
    off: np.ndarray | None      # how far each is above (> 0) or below the surface


def read_points(path) -> CsvPoints:
    """The points of a CSV, or a ValueError that says which row to correct."""

    table, file = read_table(path), Path(path).name
    if table is None:
        raise ValueError(f"{file} needs the columns x, y, z, with one row per copy. The angle column is "
                         "for a part that isn't round.")
    if {"line", "line_id"} & table.columns.keys():
        raise ValueError(f"{file} has a line column, so it holds the points of lines. Use "
                         "+ Add part → Line expansion…, or remove that column.")
    if not table.rows:
        raise ValueError(f"{file} has no points.")
    parts = [name for name in dict.fromkeys(table.cell(row, _PART) for _number, row in table.rows) if name]
    if len(parts) > 1:
        raise ValueError(f"{file} holds the points of {len(parts)} parts, such as {parts[0]} and {parts[1]}. "
                         "Make one CSV for each.")
    named, names, held, seen = table.column_of(_NAMES), [], [], {}
    for number, row in table.rows:
        def given(group):
            """The numbers of columns that may be missing or left empty."""

            return (table.numbers(number, row, group) if any(table.cell(row, what) for what in group)
                    else [np.nan] * len(group))

        place = table.numbers(number, row, ("x", "y", "z"))
        outward, turn, (angle,) = given(_OUTWARD), given(_TURN), given(("angle",))
        for what, direction in (("nx, ny, nz", outward), ("roll_x, roll_y, roll_z", turn)):
            if np.linalg.norm(direction) < 1e-9:
                raise ValueError(f"Row {number} of {file}: the direction {what} is 0, 0, 0.")
        if np.isfinite(angle) and np.isfinite(turn[0]):
            raise ValueError(f"Row {number} of {file} gives the turn twice, as angle and as roll_x, roll_y, "
                             "roll_z. Keep one of them.")
        # The two sides of a sheet, such as a fin without thickness, are two places.
        for other, there in seen.setdefault(tuple(place), []):
            if not np.dot(outward, there) < 0.0:
                raise ValueError(f"Rows {other} and {number} of {file} are the same point.")
        seen[tuple(place)].append((number, outward))
        names.append(table.cell(row, named))
        held.append([*place, *outward, angle, *turn])
    held = np.array(held)
    return CsvPoints(tuple(names), held[:, :3], held[:, 3:6], held[:, 6], held[:, 7:],
                     tuple(number for number, _row in table.rows))


def lay_points(found, skin, *, scale, limit, onto_surface=False) -> LaidPoints:
    """The points of a CSV on the surface of the body, where they are or moved ``onto_surface``.

    ``limit`` is how far off the surface a point may be.
    """

    points, outward, off = found.points * scale, found.outward.copy(), None
    given = np.isfinite(outward[:, 0])
    if skin:
        # Where the CSV gives the outward direction, it also decides on which side of an edge a point is.
        places, facing = np.empty_like(points), np.empty_like(points)
        for chosen, hints in ((~given, None), (given, outward[given])):
            if np.any(chosen):
                places[chosen], facing[chosen] = skin.nearest(points[chosen], hints)
        away = points - places
        distance = np.linalg.norm(away, axis=1)
        if onto_surface:
            if distance.max() > skin.near:
                raise ValueError("The points are too far from the surface to be moved onto it. Check the units.")
            points, off = places, np.zeros(len(places))
        else:
            off = np.copysign(distance, np.einsum("ij,ij->i", away, facing))
        if not np.all(given):
            tips = skin.at_tips(points[~given], limit=limit)
            outward[~given] = np.where(np.isnan(tips), skin.outward(points[~given], limit=limit), tips)
    elif not np.all(given):
        raise ValueError("Choose the body's surface mesh first: the part gets its outward direction from it. "
                         "Or add the columns nx, ny, nz to the CSV.")
    outward /= np.linalg.norm(outward, axis=1)[:, None]
    toward = np.empty_like(points)
    for index, facing in enumerate(outward):
        try:
            toward[index] = _toward(facing, found.angle_deg[index], found.toward[index])
        except ValueError as exc:
            raise ValueError(f"Row {found.rows[index]}: {exc}") from None
    return LaidPoints(found.names, points, outward, toward, off)


def _toward(outward, angle_deg, given):
    """Where the +X of the model points on a surface that faces ``outward``."""

    if np.isfinite(given[0]):
        along = given / np.linalg.norm(given)
        flat = along - (along @ outward) * outward
        if np.linalg.norm(flat) < 1e-3:
            raise ValueError("roll_x, roll_y, roll_z point straight out of the surface.")
        return flat / np.linalg.norm(flat)
    if not np.isfinite(angle_deg):
        flat = np.array([0.0, 1.0, 0.0]) - outward[1] * outward
        if np.linalg.norm(flat) < _WALL:
            raise ValueError("the surface faces straight along y here, so the +X of the part can't point toward +y. "
                             "Give its direction with the columns roll_x, roll_y, roll_z.")
        return flat / np.linalg.norm(flat)
    angle = np.radians(angle_deg)
    level = np.array([np.cos(angle), np.sin(angle), 0.0])
    if abs(outward[2]) >= _WALL:
        # Seen from above it has the angle; how steep it is follows from the surface.
        along = level - np.array([0.0, 0.0, (level @ outward) / outward[2]])
    elif abs(level @ outward) <= _ALONG:
        along = level - (level @ outward) * outward
    else:
        raise ValueError("the surface is a wall here, where an angle seen from above does not tell up from down. "
                         "Give the direction of the part's +X with the columns roll_x, roll_y, roll_z.")
    return along / np.linalg.norm(along)


def point_rows(laid, dataset_id, names, *, scale):
    """Rows of the placement CSV for the points of one part."""

    # Twelve digits: a point of the CSV reads as it was entered, whatever its units.
    return [[name, dataset_id, *(f"{value / scale:.12g}" for value in point),
             *(f"{value:.15g}" for value in (*outward, *toward))]
            for name, point, outward, toward in zip(names, laid.points, laid.outward, laid.toward)]


def check_points(laid, limit, units) -> tuple[str, bool]:
    """What the check of the points against the surface found, and whether all is well."""

    if laid.off is None:
        return "", True
    loose = loose_points(laid.off, limit, units)
    if loose:
        return loose, False
    count = len(laid.points)
    return ("The point is" if count == 1 else f"{'Both' if count == 2 else f'All {count}'} points are"
            ) + " on the surface.", True
