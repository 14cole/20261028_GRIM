"""Wings and fins of a vehicle, kept with the rest of the Assembly inputs.

A wing is a plain JSON-ready record, so recipes store it as it is:

    name, enabled, mirror, geometry_units, section_angle_step_deg, oblique
    sections  geometry (.geo path), root, tip, normal
    corners   fold_start, fold_end, n_wing, n_body, face_width

Vectors use the vehicle's placement units and CAD frame. A number that has not
been entered yet is None. The physics lives in ``ghost_backend.assembly.wings``.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import tempfile
from typing import Any, Iterable, Mapping

SECTION_VECTORS = ("root", "tip", "normal")
CORNER_VECTORS = ("fold_start", "fold_end", "n_wing", "n_body")
DIRECTIONS = {
    "up": (0.0, 0.0, 1.0), "down": (0.0, 0.0, -1.0),
    "right": (1.0, 0.0, 0.0), "left": (-1.0, 0.0, 0.0),
    "forward": (0.0, 1.0, 0.0), "aft": (0.0, -1.0, 0.0),
}


def parse_vector(text: Any, label: str = "Position") -> list[float] | None:
    """Three numbers, a direction word such as "up", or None when blank."""

    if not isinstance(text, str):
        numbers = None if text is None else list(text)
    else:
        word = text.strip().casefold()
        if not word:
            return None
        if word in DIRECTIONS:
            return list(DIRECTIONS[word])
        numbers = word.replace(",", " ").split()
    if numbers is None:
        return None
    try:
        vector = [float(value) for value in numbers]
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label}: enter three numbers, such as 4, 0, 1.5.") from exc
    if len(vector) != 3 or not all(map(math.isfinite, vector)):
        raise ValueError(f"{label}: enter three numbers, such as 4, 0, 1.5.")
    return vector


def format_vector(vector: Iterable[float] | None, *, direction: bool = False) -> str:
    if vector is None:
        return ""
    vector = tuple(float(value) for value in vector)
    if direction:
        for word, value in DIRECTIONS.items():
            if value == vector:
                return word
    return ", ".join(f"{value:.12g}" for value in vector)


def _flag(record: Mapping[str, Any], key: str, default: bool) -> bool:
    value = record.get(key, default)
    if not isinstance(value, bool):
        raise ValueError(f"Wing setting {key} must be true or false.")
    return value


def normalize_wings(wings: Any) -> list[dict[str, Any]]:
    """Checked copies with every field present; incomplete numbers stay None."""

    if not isinstance(wings, (list, tuple)):
        raise ValueError("Wings must be a list.")
    result: list[dict[str, Any]] = []
    for index, wing in enumerate(wings, 1):
        if not isinstance(wing, Mapping):
            raise ValueError(f"Wing {index} must be an object.")
        name = str(wing.get("name", "")).strip()
        if not name:
            raise ValueError(f"Wing {index} needs a name.")
        if name.casefold() in {other["name"].casefold() for other in result}:
            raise ValueError(f"Two wings are named {name!r}; give each its own name.")
        units = str(wing.get("geometry_units", "inches"))
        if units not in ("inches", "meters"):
            raise ValueError(f"{name}: section files must be in inches or meters.")
        step = float(wing.get("section_angle_step_deg", 0.5))
        if not math.isfinite(step) or not 0.0 < step <= 90.0:
            raise ValueError(f"{name}: the section angle step must be above 0 and at most 90.")
        sections, corners = wing.get("sections", ()), wing.get("corners", ())
        if any(not isinstance(rows, (list, tuple))
               or any(not isinstance(row, Mapping) for row in rows)
               for rows in (sections, corners)):
            raise ValueError(f"{name}: sections and corners must be lists of objects.")
        clean_corners = []
        for row, corner in enumerate(corners, 1):
            width = corner.get("face_width")
            clean_corners.append({
                **{key: parse_vector(corner.get(key), f"{name}, corner {row}")
                   for key in CORNER_VECTORS},
                "face_width": None if width is None else float(width),
            })
        result.append({
            "name": name,
            "enabled": _flag(wing, "enabled", True),
            "mirror": _flag(wing, "mirror", False),
            "geometry_units": units,
            "section_angle_step_deg": step,
            "oblique": _flag(wing, "oblique", False),
            "sections": [
                {"geometry": str(section.get("geometry", "") or "").strip(),
                 **{key: parse_vector(section.get(key), f"{name}, section {row}")
                    for key in SECTION_VECTORS}}
                for row, section in enumerate(sections, 1)
            ],
            "corners": clean_corners,
        })
    return result


def wing_problem(wing: Mapping[str, Any], *, base_dir: str | None = None) -> str:
    """What still has to be entered for this wing, or an empty string."""

    from GRIM_Backend.assembly.model import _resolved_user_path

    name, sections = wing["name"], wing["sections"]
    if not sections:
        return f"add a section to {name}"
    for index, section in enumerate(sections, 1):
        which = name if len(sections) == 1 else f"{name}, section {index}"
        if not section["geometry"]:
            return f"choose the section file of {which}"
        if not _resolved_user_path(section["geometry"], base_dir=base_dir).is_file():
            return f"find the missing section file of {which} ({Path(section['geometry']).name})"
        if section["root"] is None or section["tip"] is None:
            return f"enter where {which} starts and ends"
        if section["root"] == section["tip"]:
            return f"give {which} a tip away from its root"
        if section["normal"] is None or not any(section["normal"]):
            return f"say which way {which} faces"
    for index, corner in enumerate(wing["corners"], 1):
        if any(value is None for value in corner.values()):
            return f"complete corner estimate {index} of {name}"
    return ""


def wing_section_files(wings: Iterable[Mapping[str, Any]]):
    """(role key, path) of every section file chosen so far."""

    for wing in wings:
        for index, section in enumerate(wing["sections"], 1):
            if section["geometry"]:
                yield f"{wing['name']} / {index}", section["geometry"]


_BLANK_FOLDER: list[Any] = []


def blank_body(frequencies_ghz, azimuths_deg, elevations_deg) -> str:
    """A response of nothing on the given grid, for a vehicle with no body file.

    Wings are then added to it like to any other body.
    """

    from GRIM_Backend.integrations.ghost import load_ghost_module

    if not _BLANK_FOLDER:
        _BLANK_FOLDER.append(tempfile.TemporaryDirectory(prefix="grim_no_body_"))
    grid = tuple(tuple(float(value) for value in axis)
                 for axis in (frequencies_ghz, azimuths_deg, elevations_deg))
    folder = Path(_BLANK_FOLDER[0].name) / hashlib.sha256(repr(grid).encode()).hexdigest()[:16]
    path = folder / "no_body.grim"
    if not path.is_file():
        folder.mkdir(exist_ok=True)
        load_ghost_module("ghost_backend.assembly.fields").export_radar_grim(
            str(path), bor_result=None, placements=[], frequencies_ghz=grid[0],
            azimuths_deg=grid[1], elevations_deg=grid[2], history="no body",
        )
    return str(path)
