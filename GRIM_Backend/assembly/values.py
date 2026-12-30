"""Shared Qt-free form values, and what is read from the file of a vehicle."""
from __future__ import annotations

from contextlib import contextmanager
import csv
from dataclasses import dataclass, field
import errno
from functools import lru_cache, wraps
from pathlib import Path
import math
import os
from typing import Any, Mapping
import zipfile

from .folders import PartFolders


MIRROR_AXES = ("x", "y", "z")
LINE_RESPONSE_DEFAULTS = {
    "psi_tm_deg": 180.0,
    "psi_te_deg": 0.0,
    "grazing_taper_deg": 0.0,
    "slant_correction": False,
    "mirror": False,  # or the axis whose sign its mirror image has the other way around
    "flip_drawing": False,  # the 2-D drawing has left and right the other way around
}
LINE_ADVANCED = ("psi_tm_deg", "psi_te_deg", "grazing_taper_deg")   # those that are rarely changed

def damaged_response(path: Any) -> str:
    """What to say of a response file that can't be opened. NumPy and zipfile don't name it."""
    return f"{Path(path).name} is damaged or not a .grim response. Export it again, or choose another file."


IN_USE = "can't be opened now. Another program may be using it."


def in_words(problem: Any) -> str:
    """What to say of an error, or a text as it is."""
    if isinstance(problem, FileNotFoundError) and problem.filename:
        folder, name = os.path.split(problem.filename)
        return f"The folder {folder} was not found." if folder and not os.path.isdir(folder) else f"{name} was not found."
    if isinstance(problem, OSError) and problem.errno == errno.ENOSPC:
        file, needed = problem.filename2 or problem.filename, getattr(problem, "needed_bytes", 0) / 1024 ** 3
        drive = "the drive"
        if file:
            folder = os.path.dirname(os.path.abspath(file))
            root = os.path.splitdrive(folder)[0]
            drive = f"drive {root[:-1]}" if root.endswith(":") else root or f"the drive of {folder}"
        return (f"There is not enough space on {drive}" + (f": the build needs about {needed:.2g} GB" if needed else "")
                + ". Free some, or choose another folder.")
    if not (isinstance(problem, PermissionError) and problem.filename):
        return str(problem)
    names = [Path(name) for name in (problem.filename2, problem.filename) if name]
    for name in names:
        try:
            name.stat()
        except FileNotFoundError:       # it was to be written
            continue
        except OSError:                 # nor may its folder be opened
            pass
        return f"{name.name} {IN_USE}"
    return f"GRIM can't write to {names[-1].parent}. Choose another folder."


@contextmanager
def writing(path: Any) -> Any:
    """Let the error say where there was no space left: a write does not tell its file."""
    try:
        yield
    except OSError as problem:
        if problem.errno == errno.ENOSPC and not problem.filename:
            problem.filename = str(path)
        raise


class DamagedResponse(ValueError):
    """A response file that can't be read, or another kind of file."""


@lru_cache(maxsize=64)
def _is_whole(path: str, _size: int, _modified: int) -> bool:
    with open(path, "rb") as file:
        if file.read(4) != b"PK\x03\x04":
            return False
        try:
            with zipfile.ZipFile(file) as archive:
                return archive.testzip() is None
        except OSError:                 # it can also be the drive: this is not kept
            raise
        except Exception:               # many kinds, by what is damaged
            return False


def _is_damaged(file: Any) -> bool:
    try:
        found = os.stat(file)
        return not _is_whole(str(file), found.st_size, found.st_mtime_ns)
    except (PermissionError, FileNotFoundError):
        return False
    except OSError:
        return True


def refuse_damaged(file: Any) -> None:
    if _is_damaged(file):
        raise DamagedResponse(damaged_response(file))


def responses_of(plan: Any) -> list[str]:
    """The responses among the files that a plan was made from. A family study has none."""
    return [path for path in getattr(plan, "prepared_source_sha256", ()) if path.lower().endswith(".grim")]


@contextmanager
def reading(*files: Any) -> Any:
    """Around code that reads these responses: an error from a damaged one, or from another kind of file, names it."""
    try:
        yield
    except (PermissionError, FileNotFoundError, InterruptedError):
        raise
    except Exception:
        for file in files:
            refuse_damaged(file)
        raise


def is_there(path: Path) -> bool:
    """Whether this file can be found. In a folder without rights it can't."""
    try:
        return path.is_file()
    except OSError:
        return False


def placement_rows(source: Any) -> list[list[str]]:
    """The rows of a placement CSV, its header first. Someone may have edited it: blanks around a cell don't count."""
    with open(source, encoding="utf-8-sig", newline="") as stream:
        rows = [[cell.strip() for cell in row] for row in csv.reader(stream)]
    return [row for row in rows if any(row)]


def remembered(function: Any) -> Any:
    """Keep the answer about a file with this path, size and time, but not that it is in use."""
    kept = lru_cache(maxsize=64)(function)

    @wraps(function)
    def answer(*given):
        try:
            return kept(*given)
        except PermissionError as problem:
            return in_words(problem).rstrip(".")

    return answer


def mirror_axis(value: Any, label: str) -> str | bool:
    """The axis across which a part is mirrored, or False."""
    if value is False or value in MIRROR_AXES:
        return value
    raise ValueError(f"{label} mirror must be x, y or z, or false.")


def normalize_response_settings(value: Any, kind: str) -> dict[str, dict[str, Any]]:
    """Validate user-entered settings without constraining the source convention."""
    if not isinstance(value, Mapping):
        raise ValueError(f"{kind.capitalize()} response settings must be an object.")
    result = {}
    for dataset_id, settings in value.items():
        if not isinstance(dataset_id, str) or not dataset_id.strip() or not isinstance(settings, Mapping):
            raise ValueError(f"{kind.capitalize()} response settings require a dataset ID and settings object.")
        if kind == "point":
            switches = {"one_sided": settings.get("one_sided", True), "stand_up": settings.get("stand_up", False)}
            for key, switch in switches.items():
                if not isinstance(switch, bool):
                    raise ValueError(f"Point response {dataset_id}: {key} must be true or false.")
            result[dataset_id] = {**switches, "mirror": mirror_axis(
                settings.get("mirror", False), f"Point response {dataset_id}:")}
        else:
            normalized = {}
            for key, default in LINE_RESPONSE_DEFAULTS.items():
                if key == "mirror":
                    normalized[key] = mirror_axis(settings.get(key, default), f"Line response {dataset_id}:")
                    continue
                if isinstance(default, bool):
                    normalized[key] = settings.get(key, default)
                    if not isinstance(normalized[key], bool):
                        raise ValueError(f"Line response {dataset_id}: {key} must be true or false.")
                    continue
                try:
                    number = float(settings.get(key, default))
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"Line response {dataset_id}: {key} must be a finite number.") from exc
                if not math.isfinite(number):
                    raise ValueError(f"Line response {dataset_id}: {key} must be a finite number.")
                if key == "grazing_taper_deg" and number < 0:
                    raise ValueError(f"Line response {dataset_id}: the fade toward edge-on must be nonnegative.")
                normalized[key] = number
            result[dataset_id] = normalized
    return result


def parse_body_turn(value: Any) -> float | None:
    """Blank, or how far the body's file is turned from the mesh in degrees."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        angle = math.nan if isinstance(value, bool) else float(value)
    except (TypeError, ValueError):
        angle = math.nan
    if not math.isfinite(angle) or abs(angle) > 360.0:
        raise ValueError("The body's turn from the mesh must be blank or a number from -360 to 360 degrees.")
    return angle


def normalize_point_sources(sources: Any) -> dict[str, dict[str, Any]]:
    """Checked copies of ``{dataset_id: {path, sha256, onto_surface}}``.

    The build does not need them: the placements themselves are in the placement CSV. They tell
    the CSV of points that belongs to a part, whether it was changed since it was read, and
    whether its points are moved onto the surface.
    """
    if not isinstance(sources, dict):
        raise ValueError("The CSV files of the parts must map IDs to objects.")
    result = {}
    for name, source in sources.items():
        if not isinstance(source, dict) or not all(isinstance(source.get(key), str) for key in ("path", "sha256")):
            raise ValueError(f"The CSV file of part {name!r} needs a path and a checksum.")
        result[str(name)] = {"path": source["path"], "sha256": source["sha256"],
                             "onto_surface": bool(source.get("onto_surface", False))}
    return result


@dataclass
class FeatureAssemblyValues:
    """User-editable values, independent of any GUI toolkit."""

    base_grim: str = ""
    output_grim: str = ""
    # Placement and mesh formats do not reliably encode length units.  Empty
    # defaults force a deliberate choice instead of silently assuming inches.
    coordinate_units: str = ""
    surface_mesh: str = ""
    surface_units: str = ""
    flip_surface_normals: bool = False
    shadow: bool = True
    shadow_bias_m: float | None = None
    point_locations_csv: str = ""
    line_locations_csv: str = ""
    skin_tol_m: float = 1.0e-3
    skin_phase_tol_deg: float = 15.0
    normal_tol_deg: float = 15.0
    study_frequencies_ghz: tuple[float, ...] | None = None
    study_azimuths_deg: tuple[float, ...] | None = None
    study_elevations_deg: tuple[float, ...] | None = None
    # How far the body's file is turned from the mesh, counterclockwise seen from above.
    # None means as the file records it, else not turned: both have the same axes.
    body_turn_deg: float | None = None
    base_dir: str | None = None
    point_datasets: dict[str, str] = field(default_factory=dict)
    line_datasets: dict[str, str] = field(default_factory=dict)
    point_response_settings: dict[str, dict[str, Any]] = field(default_factory=dict)
    line_response_settings: dict[str, dict[str, Any]] = field(default_factory=dict)
    # Gaps that go all the way around the body; see GRIM_Backend.assembly.gaps.
    rings: list[dict[str, Any]] = field(default_factory=list)
    # Parts solved in 3-D where they are, such as an inlet; see GRIM_Backend.assembly.pieces.
    pieces: list[dict[str, Any]] = field(default_factory=list)
    # {dataset_id: record} of the CSV that the points of a part came from; see normalize_point_sources.
    point_sources: dict[str, dict[str, Any]] = field(default_factory=dict)
    line_sources: dict[str, dict[str, Any]] = field(default_factory=dict)
    folders: PartFolders = field(default_factory=PartFolders)       # those of the parts list
    # Spatial feature-definition state. These stable CSV IDs are independent
    # from both preview visibility and whole-response dataset arithmetic.
    excluded_point_placement_ids: set[str] = field(default_factory=set)
    excluded_line_ids: set[str] = field(default_factory=set)

@dataclass(frozen=True)
class LoadedFeatureAssemblyRecipe:
    """One vehicle as it was saved, and what became of its files since."""

    path: Path
    values: FeatureAssemblyValues
    source_warnings: tuple[str, ...] = ()       # in words: files that are gone or have changed
    changed_files: tuple[str, ...] = ()         # the names of those that have changed
    result_is_current: bool = False             # its result is there, and was built from the vehicle as it is
