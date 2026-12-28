"""Shared Qt-free form values and loaded Assembly recipe records."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import math
from typing import Any, Mapping


MIRROR_AXES = ("x", "y", "z")
LINE_RESPONSE_DEFAULTS = {
    "psi_tm_deg": 180.0,
    "psi_te_deg": 0.0,
    "grazing_taper_deg": 0.0,
    "slant_correction": False,
    "mirror": False,  # or the axis whose sign its mirror image has the other way around
    "flip_drawing": False,  # the 2-D drawing has left and right the other way around
}

LEGACY_LINE_RESPONSE_DEFAULTS = {
    "psi_tm_deg": 166.9, "psi_te_deg": -9.2, "grazing_taper_deg": 10.0,
}
# Recipes up to version 9 faded lines over 10 degrees without saying so.
VERSION_9_LINE_RESPONSE_DEFAULTS = {"grazing_taper_deg": 10.0}


def mirror_axis(value: Any, label: str) -> str | bool:
    """The axis across which a part is mirrored, or False. Older vehicles have true for x."""
    if value is True:
        return "x"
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


def kept_turn_text(turn: float) -> str:
    """Why a vehicle from before version 13 has a turn that nobody entered."""
    return (f"This vehicle was saved without saying how its body's file lies on the mesh. It keeps what it was "
            f"built with: turned from the mesh by {turn:g} deg, so that azimuth 0 is at +y. If the file and the "
            "mesh have the same axes, as when both come from one mesh, clear Turned from mesh in the body's "
            "More options.")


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
    allow_legacy_base_metadata: bool = True
    require_feature_manifests: bool = False
    require_body_mesh_certification: bool = False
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
    # Spatial feature-definition state. These stable CSV IDs are independent
    # from both preview visibility and whole-response dataset arithmetic.
    excluded_point_placement_ids: set[str] = field(default_factory=set)
    excluded_line_ids: set[str] = field(default_factory=set)

@dataclass(frozen=True)
class LoadedFeatureAssemblyRecipe:
    """One validated recipe plus non-fatal source-integrity observations."""

    path: Path
    name: str
    variant: str
    values: FeatureAssemblyValues
    source_warnings: tuple[str, ...] = ()
    # Names of the wings that a vehicle saved as parts. They belong in the body's mesh now.
    wings_left_out: tuple[str, ...] = ()
    # The turn that a vehicle from before the default was "same axes as the mesh" keeps, if it has to.
    kept_turn_deg: float | None = None
