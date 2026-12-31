#!/usr/bin/env python3
"""Qt-free orchestration for coherent point and line feature placement."""


import csv
import copy
import hashlib
import json
import math
import os
from ghost_backend.execution.runtime import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Sequence, Union
import zipfile
from contextlib import suppress

import numpy as np

from GRIM_Backend.assembly.calculation.mirrored_placements import (
    flip_drawings,
    ids_without_image,
    image_questions,
    mirrored_point_pattern,
    shared_stretch,
    with_images,
)
from GRIM_Backend.assembly.calculation.placed_response import load_placed_response
from GRIM_Backend.assembly.calculation.workload import (
    RecordNote,
    estimate_assembly_workload,
    warnings_require_workload_acknowledgment,
    workload_review_warning,
)
from GRIM_Backend.assembly.values import mirror_axis, reading
from GRIM_Backend.geometry.frames import (
    CAD2AXIS,
    AXIS_EL_DEG,
    ROLL_DEG,
    scale_for,
    to_axis_frame,
)
from GRIM_Backend.geometry.surface import TriangleSurface, read_surface_mesh
from ghost_backend.assembly.fields import (
    ASSEMBLY_RADAR_ANGULAR_CONTRACT,
    PreparedPointPattern,
    _LEGACY_BASE_ASSUMPTIONS_KEY,
    _attitude,
    _canonical_3d_channel_indices,
    _decoded_feature_provenance,
    _load_grim,
    _validate_declared_coherent_base,
    declares_v_up_basis,
    polarization_conversion_note,
    two_bases_note,
    add_features_to_monostatic_grim,
    feature_only_output_path,
    exact_assembly_subset,
    load_body_profile_grim,
    load_body_requested_radar_grid,
    same_body_angle,
    preflight_feature_assembly_capacity,
    phase_center_move,
    phase_center_words,
    response_elevations,
    surface_of_revolution_distance,
    validate_assembly_base_grid_metadata,
    validate_radar_grid,
)
from ghost_backend.assembly.line_expansion import (
    C0,
    GRAZING_TAPER_DEG,
    PSI_HH_DEG,
    PSI_VV_DEG,
    constant_normal_piece_length,
    lit_pieces,
    prepare_perimeter_frame,
    surface_of_revolution_normal,
)
from ghost_backend.execution.provenance import sha256_file
from ghost_backend.geometry.line_visibility import skin_height_along_pieces
from ghost_backend.geometry.occlusion import Occluder
from ghost_backend.io.naming import parse_variation


POINT_CSV_COLUMNS = (
    "placement_id", "dataset_id",
    "x", "y", "z",
    "nx", "ny", "nz",
    "roll_x", "roll_y", "roll_z",
)
POINT_PLACEMENT_SCHEMA = "ghost.point-placement.v1"

LINE_CSV_COLUMNS = (
    "line_id", "dataset_id", "segment_index",
    "x1", "y1", "z1", "x2", "y2", "z2",
    "n1x", "n1y", "n1z", "n2x", "n2y", "n2z",
)
LINE_PLACEMENT_SCHEMA = "ghost.line-placement.v1"

FEATURE_ASSEMBLY_REQUEST_SCHEMA = "ghost.feature-assembly-request.v1"
DECLARED_FEATURE_DELTA_RESPONSE_SCHEMA = (
    "ghost.declared-feature-delta-response.v1"
)
SURFACE_BINDING_SCHEMA = "ghost.assembly-surface-binding.v1"
_OUTWARD_ALIGNMENT_EPS = 1.0e-12
_FACES_INWARD = (
    " If the mesh has holes and its triangles face inward there, turn on Flip mesh normals."
)
_IMAGE_INSIDE = " The mirror image would be inside the body there: uncheck Mirror."

PathValue = Union[str, os.PathLike]


@dataclass(frozen=True)
class FeatureAssemblyRequest:
    """All user selections needed to validate and assemble placed features.

    Relative paths are resolved against ``base_dir``.  When it is ``None``,
    they are resolved against the process working directory.  The point and
    line dataset mappings use the exact ``dataset_id`` strings found in their
    respective CSV files.
    """

    base_grim: 'PathValue'
    output_grim: 'PathValue'


    coordinate_units: 'Optional[str]' = None

    surface_mesh: 'Optional[PathValue]' = None


    surface_units: 'Optional[str]' = None
    flip_surface_normals: 'bool' = False
    shadow: 'bool' = False
    shadow_bias_m: 'Optional[float]' = None

    point_locations_csv: 'Optional[PathValue]' = None
    point_datasets: 'Mapping[str, PathValue]' = field(default_factory=dict)
    line_locations_csv: 'Optional[PathValue]' = None
    line_datasets: 'Mapping[str, PathValue]' = field(default_factory=dict)

    skin_tol_m: 'float' = 1.0e-3
    skin_phase_tol_deg: 'float' = 15.0
    normal_tol_deg: 'float' = 15.0

    base_dir: 'Optional[PathValue]' = None
    history: 'str' = "feature_workflow.py coherent platform line/compact placement"


    enabled_point_placement_ids: 'Optional[tuple[str, ...]]' = None
    enabled_line_ids: 'Optional[tuple[str, ...]]' = None
    study_frequencies_ghz: 'Optional[tuple[float, ...]]' = None
    study_azimuths_deg: 'Optional[tuple[float, ...]]' = None
    study_elevations_deg: 'Optional[tuple[float, ...]]' = None

    # Azimuth, in the external body's own data, of the mesh's +y axis.
    # None means as the file records it, else 90: the file has the axes of the mesh.
    nose_azimuth_deg: 'Optional[float]' = None

    # Per-response controls; omitted settings preserve existing recipe results.
    line_response_settings: 'Mapping[str, Mapping[str, Any]]' = field(default_factory=dict)
    point_response_settings: 'Mapping[str, Mapping[str, Any]]' = field(default_factory=dict)

    # Gaps around a round body, from two solved files; see GRIM_Backend.assembly.calculation.ring_gaps.
    rings: 'tuple[Mapping[str, Any], ...]' = ()

    # Parts solved in 3-D in the vehicle's axes; see GRIM_Backend.assembly.calculation.pieces.
    pieces: 'tuple[Mapping[str, Any], ...]' = ()


@dataclass(frozen=True)
class FeatureDatasetRequirements:
    """Dataset IDs discovered from already schema-validated placement CSVs."""

    point_dataset_ids: 'tuple[str, ...]' = ()
    line_dataset_ids: 'tuple[str, ...]' = ()
    point_placement_count: 'int' = 0
    line_path_count: 'int' = 0
    line_segment_count: 'int' = 0


    point_instances: 'tuple[tuple[str, str], ...]' = ()
    line_instances: 'tuple[tuple[str, str, int], ...]' = ()
    # For each axis, the placements whose mirror image the CSV does not hold itself.
    points_without_image: 'dict[str, tuple[str, ...]]' = field(default_factory=dict)
    lines_without_image: 'dict[str, tuple[str, ...]]' = field(default_factory=dict)


@dataclass(frozen=True)
class FeaturePreviewGeometry:
    """Validated full-resolution geometry in the user-visible CAD frame.

    Coordinates are meters.  The body profile remains the frame-free BoR
    ``rho,z`` generatrix.  GRIM may decimate a copy for display, but the full
    surface stored here is the same geometry from which the physics surface
    was constructed.
    """

    surface_triangles_cad_m: 'Optional[np.ndarray]'
    body_profile_rho_z_m: 'Optional[np.ndarray]'
    point_locations_cad_m: 'dict[str, np.ndarray]'
    line_paths_cad_m: 'dict[str, dict[str, np.ndarray]]'


    point_normals_cad: 'dict[str, np.ndarray]' = field(default_factory=dict)
    point_roll_references_cad: 'dict[str, np.ndarray]' = field(default_factory=dict)
    line_endpoint_normals_cad: 'dict[str, dict[str, np.ndarray]]' = field(
        default_factory=dict
    )


    point_placement_ids: 'dict[str, tuple[str, ...]]' = field(default_factory=dict)


    ring_paths_cad_m: 'dict[str, list[np.ndarray]]' = field(default_factory=dict)


@dataclass(frozen=True)
class FeatureInputPreview:
    """Strictly parsed placement geometry for interactive 3-D setup.

    This preview deliberately stops before response loading, skin/normal
    checks, and coherent assembly. It lets a user verify file choice,
    units, CAD orientation, IDs, and location paths while completing the form;
    :func:`prepare_feature_assembly` remains the authoritative physical gate.
    """

    preview_geometry: 'FeaturePreviewGeometry'
    dataset_requirements: 'FeatureDatasetRequirements'
    body_source: 'str'
    preview_stage: 'str' = "input"

    @property
    def surface_triangles_cad_m(self) -> 'Optional[np.ndarray]':
        return self.preview_geometry.surface_triangles_cad_m

    @property
    def body_profile_rho_z_m(self) -> 'Optional[np.ndarray]':
        return self.preview_geometry.body_profile_rho_z_m

    @property
    def point_locations_cad_m(self) -> 'dict[str, np.ndarray]':
        return self.preview_geometry.point_locations_cad_m

    @property
    def line_paths_cad_m(self) -> 'dict[str, dict[str, np.ndarray]]':
        return self.preview_geometry.line_paths_cad_m

    @property
    def point_normals_cad(self) -> 'dict[str, np.ndarray]':
        return self.preview_geometry.point_normals_cad

    @property
    def point_roll_references_cad(self) -> 'dict[str, np.ndarray]':
        return self.preview_geometry.point_roll_references_cad

    @property
    def line_endpoint_normals_cad(self) -> 'dict[str, dict[str, np.ndarray]]':
        return self.preview_geometry.line_endpoint_normals_cad

    @property
    def point_placement_ids(self) -> 'dict[str, tuple[str, ...]]':
        return self.preview_geometry.point_placement_ids

    @property
    def ring_paths_cad_m(self) -> 'dict[str, list[np.ndarray]]':
        return self.preview_geometry.ring_paths_cad_m


@dataclass(frozen=True)
class FeatureAssemblyPlan:
    """Prepared, physically validated inputs ready for coherent execution."""

    request: 'FeatureAssemblyRequest'
    base_path: 'Path'
    output_path: 'Path'
    radar_grid: 'dict[str, Any]'
    surface_path: 'Optional[Path]'
    surface: 'Optional[TriangleSurface]'
    surface_normal_fn: 'Callable[[np.ndarray], np.ndarray]'
    occluder: 'Optional[Occluder]'
    line_placements: 'list[dict[str, Any]]'
    point_placements: 'list[dict[str, Any]]'
    line_records: 'list[dict[str, Any]]'
    point_records: 'list[dict[str, Any]]'
    dataset_requirements: 'FeatureDatasetRequirements'
    preview_geometry: 'FeaturePreviewGeometry'
    skin_limit_m: 'float'
    highest_frequency_wavelength_m: 'float'
    feature_provenance: 'dict[str, Any]'


    prepared_source_sha256: 'dict[str, str]' = field(default_factory=dict)


    validation_warnings: 'tuple[str, ...]' = ()
    # Those of validation_warnings that ask for nothing and change nothing.
    record_notes: 'tuple[str, ...]' = ()




    prepared_output_sha256: 'Optional[str]' = None
    prepared_output_absent: 'bool' = True


    prepared_plan_sha256: 'str' = ""


    prepared_features_only_output_sha256: 'Optional[str]' = None
    prepared_features_only_output_absent: 'bool' = True

    @property
    def surface_triangles_cad_m(self) -> 'Optional[np.ndarray]':
        return self.preview_geometry.surface_triangles_cad_m

    @property
    def body_profile_rho_z_m(self) -> 'Optional[np.ndarray]':
        return self.preview_geometry.body_profile_rho_z_m

    @property
    def point_locations_cad_m(self) -> 'dict[str, np.ndarray]':
        return self.preview_geometry.point_locations_cad_m

    @property
    def line_paths_cad_m(self) -> 'dict[str, dict[str, np.ndarray]]':
        return self.preview_geometry.line_paths_cad_m

    @property
    def point_normals_cad(self) -> 'dict[str, np.ndarray]':
        return self.preview_geometry.point_normals_cad

    @property
    def point_roll_references_cad(self) -> 'dict[str, np.ndarray]':
        return self.preview_geometry.point_roll_references_cad

    @property
    def line_endpoint_normals_cad(self) -> 'dict[str, dict[str, np.ndarray]]':
        return self.preview_geometry.line_endpoint_normals_cad

    @property
    def point_placement_ids(self) -> 'dict[str, tuple[str, ...]]':
        return self.preview_geometry.point_placement_ids

    @property
    def ring_paths_cad_m(self) -> 'dict[str, list[np.ndarray]]':
        return self.preview_geometry.ring_paths_cad_m

    @property
    def preview_stage(self) -> 'str':
        """Identify this scene as physically prepared, not an input-only view."""

        return "validated"

    @property
    def features_only_output_path(self) -> 'Path':
        return Path(feature_only_output_path(str(self.output_path)))


def feature_assembly_plan_sha256(plan: 'FeatureAssemblyPlan') -> 'str':
    """Return the canonical execution-input digest for a prepared plan."""

    digest = hashlib.sha256()
    digest.update(b"ghost-feature-assembly-plan-v1\0")

    def normalize(value: 'Any') -> 'Any':
        if isinstance(value, Mapping):
            return {
                str(key): normalize(child)
                for key, child in sorted(
                    value.items(), key=lambda item: str(item[0])
                )
            }
        if isinstance(value, (list, tuple)):
            return [normalize(child) for child in value]
        if isinstance(value, (Path, os.PathLike)):
            return str(value)
        if isinstance(value, np.generic):
            return value.item()
        if isinstance(value, float):
            if math.isnan(value):
                raise ValueError("Feature Assembly plan contains NaN metadata.")
            if math.isinf(value):
                return "+Infinity" if value > 0.0 else "-Infinity"
            return value
        if value is None or isinstance(value, (str, int, bool)):
            return value
        return str(value)

    request_state = {
        name: normalize(value)
        for name, value in vars(plan.request).items()
    }
    state = {
        "base_path": str(plan.base_path),
        "output_path": str(plan.output_path),
        "request": request_state,
        "line_records": normalize(plan.line_records),
        "point_records": normalize(plan.point_records),
        "feature_provenance": normalize(plan.feature_provenance),
        "prepared_source_sha256": normalize(plan.prepared_source_sha256),
        "prepared_output_sha256": plan.prepared_output_sha256,
        "prepared_output_absent": bool(plan.prepared_output_absent),
        "prepared_features_only_output_sha256": (
            plan.prepared_features_only_output_sha256
        ),
        "prepared_features_only_output_absent": bool(
            plan.prepared_features_only_output_absent
        ),
        "validation_warnings": normalize(plan.validation_warnings),
    }
    digest.update(json.dumps(
        state, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8"))

    def update_array(label: 'str', value: 'Any') -> 'None':
        raw = np.asarray(value)
        array = np.ascontiguousarray(
            raw, dtype="<c16" if np.iscomplexobj(raw) else "<f8"
        )
        digest.update(label.encode("utf-8") + b"\0")
        digest.update(json.dumps(array.shape).encode("ascii") + b"\0")


        digest.update(memoryview(array).cast("B"))

    for key in (
        "frequencies_ghz",
        "azimuths_deg",
        "elevations_deg",
        "axis_az_deg",
        "axis_el_deg",
        "roll_deg",
    ):
        if key in plan.radar_grid:
            update_array(f"radar_grid:{key}", plan.radar_grid[key])
    if plan.occluder is not None:
        update_array("occluder:triangles", plan.occluder.tris)
        update_array("occluder:bias", [plan.occluder.bias])
    for index, placement in enumerate(plan.line_placements):
        update_array(f"line:{index}:perimeter", placement["perimeter"])
        update_array(
            f"line:{index}:segment_normals", placement["segment_normals"]
        )
        if placement.get("shadow_points") is not None:
            update_array(
                f"line:{index}:shadow_points", placement["shadow_points"]
            )
        digest.update(json.dumps(normalize({
            key: value
            for key, value in placement.items()
            if key not in {"perimeter", "segment_normals", "shadow_points"}
        }), sort_keys=True, separators=(",", ":")).encode("utf-8"))
    unique_patterns: 'dict[int, int]' = {}
    for index, placement in enumerate(plan.point_placements):
        digest.update(json.dumps({"one_sided": placement.get("one_sided", True)},
                                 sort_keys=True).encode("utf-8"))
        for key in (
            "location", "aperture_normal", "roll_ref", "shadow_location", "edge_on_shadow_location", "skin_bends"
        ):
            if key not in placement:
                continue
            update_array(f"point:{index}:{key}", placement[key])
        pattern = placement.get("pattern")
        if pattern is not None:
            pattern_identity = id(pattern)
            pattern_index = unique_patterns.get(pattern_identity)
            if pattern_index is None:
                pattern_index = len(unique_patterns)
                unique_patterns[pattern_identity] = pattern_index
                for key in (
                    "azimuths", "elevations", "frequencies", "amplitude", "flat_skin"
                ):
                    if getattr(pattern, key, None) is not None:
                        update_array(
                            f"pattern:{pattern_index}:{key}", getattr(pattern, key)
                        )
                if hasattr(pattern, "channel_indices"):
                    digest.update(json.dumps(
                        normalize(dict(pattern.channel_indices)),
                        sort_keys=True,
                        separators=(",", ":"),
                    ).encode("utf-8"))
            digest.update(
                f"point:{index}:pattern:{pattern_index}\0".encode("ascii")
            )
    return digest.hexdigest()


def resolve_path(value: 'PathValue', *, base_dir: 'Optional[PathValue]' = None) -> 'Path':
    """Resolve one user path without imposing a repository-specific root."""

    path = Path(value).expanduser()
    if path.is_absolute():
        return path.resolve()
    root = Path.cwd() if base_dir is None else Path(base_dir).expanduser()
    return (root.resolve() / path).resolve()


def _canonical_grim_output_path(
    value: 'PathValue', *, base_dir: 'Optional[PathValue]' = None
) -> 'Path':
    """Resolve the path exactly as the GRIM writer will publish it."""

    resolved = resolve_path(value, base_dir=base_dir)
    if str(resolved).lower().endswith(".grim"):
        return resolved
    return Path(str(resolved) + ".grim")


def _paths_alias(first: 'Path', second: 'Path') -> 'bool':
    """Return whether two resolved paths name the same filesystem target."""

    if first == second:
        return True
    try:
        return first.samefile(second)
    except (FileNotFoundError, OSError):
        return False


def _reject_output_aliases(
    request: 'FeatureAssemblyRequest', *, base: 'Path', output: 'Path'
) -> 'None':
    """Protect every selected input from accidental output overwrite."""

    outputs = (
        ("output_grim", output),
        ("feature-only sibling", Path(feature_only_output_path(str(output)))),
    )
    for output_label, candidate in outputs:
        if _paths_alias(candidate, base):
            raise ValueError(
                f"{output_label} must differ from base_grim so the clean-body "
                "response is not overwritten."
            )
    for kind, datasets in (
        ("point", request.point_datasets),
        ("line", request.line_datasets),
    ):
        for dataset_id, value in datasets.items():
            response = resolve_path(value, base_dir=request.base_dir)
            for output_label, candidate in outputs:
                if _paths_alias(candidate, response):
                    raise ValueError(
                        f"{output_label} must differ from every mapped response "
                        f"input; it aliases {kind} dataset_id "
                        f"{str(dataset_id)!r}: {response}"
                    )

    for role, value in (
        ("surface mesh", request.surface_mesh),
        ("point-placement CSV", request.point_locations_csv),
        ("line-placement CSV", request.line_locations_csv),
    ):
        if value is None:
            continue
        source = resolve_path(value, base_dir=request.base_dir)
        for output_label, candidate in outputs:
            if _paths_alias(candidate, source):
                raise ValueError(
                    f"{output_label} must differ from every selected Assembly "
                    f"input; it aliases the {role}: {source}"
                )
    for ring in request.rings:
        for key in ("with_gap", "without_gap"):
            if not str(ring.get(key) or "").strip():
                continue
            source = resolve_path(ring[key], base_dir=request.base_dir)
            for output_label, candidate in outputs:
                if _paths_alias(candidate, source):
                    raise ValueError(
                        f"{output_label} must differ from every selected Assembly "
                        f"input; it aliases a file of a gap: {source}"
                    )
    for piece in request.pieces:
        if not str(piece.get("response") or "").strip():
            continue
        source = resolve_path(piece["response"], base_dir=request.base_dir)
        for output_label, candidate in outputs:
            if _paths_alias(candidate, source):
                raise ValueError(
                    f"{output_label} must differ from every selected Assembly "
                    f"input; it aliases the response of a part: {source}"
                )


def _csv_rows(path: 'Path', *, label: 'str') -> 'list[tuple[list[str], int]]':
    try:
        with path.open(newline="", encoding="utf-8-sig") as stream:
            return [
                ([cell.strip() for cell in row], line_number)
                for line_number, row in enumerate(csv.reader(stream), 1)
                if row and any(cell.strip() for cell in row)
            ]
    except FileNotFoundError:
        raise FileNotFoundError(f"{label.capitalize()} CSV not found: {path}") from None
    except OSError as exc:
        raise OSError(f"{path}: cannot read {label} CSV: {exc}") from exc


_CSV_ERROR_DISPLAY_LIMIT = 25


def _raise_csv_row_errors(
    source: 'Path',
    *,
    label: 'str',
    errors: 'Sequence[tuple[int, str]]',
) -> 'None':
    """Raise one bounded, actionable report for independent CSV row errors."""

    if not errors:
        return
    count = len(errors)
    shown = list(errors[:_CSV_ERROR_DISPLAY_LIMIT])
    lines = [
        f"{source}: {label} CSV has {count} validation error(s):",
        *(f"  - line {number}: {message}" for number, message in shown),
    ]
    omitted = count - len(shown)
    if omitted:
        lines.append(
            f"  - ... {omitted} additional error(s) omitted; fix the listed "
            "rows, then validate again to reveal any remainder."
        )
    else:
        lines.append("Fix the listed rows, then validate the CSV again.")
    raise ValueError("\n".join(lines))


def _compact_csv_values(values: 'Sequence[Any]', *, limit: 'int' = 12) -> 'str':
    """Render a bounded sequence inside a CSV validation message."""

    selected = list(values[:limit])
    if len(values) <= limit:
        return repr(selected)
    return f"{selected!r} ... ({len(values)} values total)"


def read_point_placement_csv(
    path: 'PathValue',
    *,
    base_dir: 'Optional[PathValue]' = None,
) -> 'list[dict[str, Any]]':
    """Read the one strict point-placement CSV schema."""

    source = resolve_path(path, base_dir=base_dir)
    rows = _csv_rows(source, label="point-placement")
    if not rows:
        raise ValueError(f"{source}: placement CSV is empty.")
    header, header_line = rows.pop(0)
    if tuple(header) != POINT_CSV_COLUMNS:
        raise ValueError(
            f"{source}:{header_line}: header must be exactly "
            f"{','.join(POINT_CSV_COLUMNS)}."
        )
    if not rows:
        raise ValueError(f"{source}: placement CSV has a header but no placements.")

    parsed: 'list[dict[str, Any]]' = []
    errors: 'list[tuple[int, str]]' = []
    seen: 'set[str]' = set()
    numeric_columns = POINT_CSV_COLUMNS[2:]
    for row, number in rows:
        if len(row) != len(POINT_CSV_COLUMNS):
            errors.append((
                number,
                f"expected exactly {len(POINT_CSV_COLUMNS)} columns; "
                f"found {len(row)}.",
            ))
            continue
        placement_id, dataset_id = row[:2]
        row_errors: 'list[str]' = []
        if not placement_id or not dataset_id:
            row_errors.append("placement_id and dataset_id are required")
        if placement_id:
            if placement_id in seen:
                row_errors.append(
                    f"duplicate placement_id {placement_id!r}"
                )
            else:
                seen.add(placement_id)

        numeric: 'list[float]' = []
        nonnumeric: 'list[str]' = []
        for column, value in zip(numeric_columns, row[2:]):
            try:
                numeric.append(float(value))
            except ValueError:
                nonnumeric.append(column)
        if nonnumeric:
            row_errors.append(
                "coordinates and vectors must be numeric; invalid column(s) "
                + ", ".join(nonnumeric)
            )
        elif not np.all(np.isfinite(numeric)):
            nonfinite = [
                column
                for column, value in zip(numeric_columns, numeric)
                if not math.isfinite(value)
            ]
            row_errors.append(
                "NaN/infinite value in column(s) " + ", ".join(nonfinite)
            )
        if row_errors:
            errors.extend((number, message) for message in row_errors)
            continue
        values: 'dict[str, Any]' = {
            "placement_id": placement_id,
            "dataset_id": dataset_id,
        }
        values.update(dict(zip(numeric_columns, numeric)))
        values["_csv_line"] = number
        parsed.append(values)
    _raise_csv_row_errors(source, label="point-placement", errors=errors)
    return parsed


def read_line_placement_csv(
    path: 'PathValue',
    *,
    base_dir: 'Optional[PathValue]' = None,
) -> 'list[dict[str, Any]]':
    """Read the one strict ordered-segment line-placement CSV schema."""

    source = resolve_path(path, base_dir=base_dir)
    rows = _csv_rows(source, label="line-placement")
    if not rows:
        raise ValueError(f"{source}: line-placement CSV is empty.")
    header, header_line = rows.pop(0)
    if tuple(header) != LINE_CSV_COLUMNS:
        raise ValueError(
            f"{source}:{header_line}: header must be exactly "
            f"{','.join(LINE_CSV_COLUMNS)}."
        )
    if not rows:
        raise ValueError(f"{source}: line-placement CSV has a header but no segments.")

    parsed: 'list[dict[str, Any]]' = []
    errors: 'list[tuple[int, str]]' = []
    semantic_rows: 'list[dict[str, Any]]' = []
    sequence_tainted_line_ids: 'set[str]' = set()
    identity_tainted_line_ids: 'set[str]' = set()
    numeric_columns = LINE_CSV_COLUMNS[3:]
    for row, number in rows:
        if len(row) != len(LINE_CSV_COLUMNS):
            errors.append((
                number,
                f"expected exactly {len(LINE_CSV_COLUMNS)} columns; "
                f"found {len(row)}.",
            ))
            if row and row[0]:
                sequence_tainted_line_ids.add(row[0])
                identity_tainted_line_ids.add(row[0])
            continue
        line_id, dataset_id, raw_index = row[:3]
        row_errors: 'list[str]' = []
        if not line_id or not dataset_id:
            row_errors.append("line_id and dataset_id are required")

        segment_index: 'Optional[int]'
        try:
            segment_index = int(raw_index)
        except ValueError:
            segment_index = None
        if (
            segment_index is None
            or str(segment_index) != raw_index
            or segment_index < 1
        ):
            row_errors.append(
                "segment_index must be a canonical positive integer"
            )
            if line_id:
                sequence_tainted_line_ids.add(line_id)

        numeric: 'list[float]' = []
        nonnumeric: 'list[str]' = []
        for column, value in zip(numeric_columns, row[3:]):
            try:
                numeric.append(float(value))
            except ValueError:
                nonnumeric.append(column)
        if nonnumeric:
            row_errors.append(
                "endpoints and normals must be numeric; invalid column(s) "
                + ", ".join(nonnumeric)
            )
        elif not np.all(np.isfinite(numeric)):
            nonfinite = [
                column
                for column, value in zip(numeric_columns, numeric)
                if not math.isfinite(value)
            ]
            row_errors.append(
                "NaN/infinite value in column(s) " + ", ".join(nonfinite)
            )

        semantic_rows.append({
            "line_id": line_id,
            "dataset_id": dataset_id,
            "segment_index": segment_index,
            "_csv_line": number,
        })
        if row_errors:
            errors.extend((number, message) for message in row_errors)
            continue
        values: 'dict[str, Any]' = dict(semantic_rows[-1])
        values.update(dict(zip(numeric_columns, numeric)))
        parsed.append(values)


    completed_line_ids: 'set[str]' = set()
    start = 0
    while start < len(semantic_rows):
        line_id = str(semantic_rows[start]["line_id"])
        end = start + 1
        while (
            end < len(semantic_rows)
            and str(semantic_rows[end]["line_id"]) == line_id
        ):
            end += 1
        group = semantic_rows[start:end]
        if line_id:
            first_line = int(group[0]["_csv_line"])
            if (
                line_id not in identity_tainted_line_ids
                and line_id in completed_line_ids
            ):
                errors.append((
                    first_line,
                    f"rows for line_id {line_id!r} must be contiguous",
                ))
            completed_line_ids.add(line_id)
            dataset_ids = tuple(dict.fromkeys(
                str(item["dataset_id"])
                for item in group
                if str(item["dataset_id"])
            ))
            if len(dataset_ids) > 1:
                errors.append((
                    first_line,
                    f"every segment of line_id {line_id!r} must use the same "
                    "dataset_id; found " + _compact_csv_values(dataset_ids),
                ))
            if line_id not in sequence_tainted_line_ids:
                indices = [int(item["segment_index"]) for item in group]
                expected = list(range(1, len(group) + 1))
                if indices != expected:
                    errors.append((
                        first_line,
                        f"line_id {line_id!r} requires one consecutive "
                        "segment_index sequence in CSV row order; expected "
                        + _compact_csv_values(expected)
                        + ", found "
                        + _compact_csv_values(indices),
                    ))
        start = end

    _raise_csv_row_errors(source, label="line-placement", errors=errors)
    return parsed


def _ordered_dataset_ids(rows: 'Sequence[Mapping[str, Any]]') -> 'tuple[str, ...]':
    return tuple(dict.fromkeys(str(row["dataset_id"]) for row in rows))


def _line_instance_descriptors(
    rows: 'Sequence[Mapping[str, Any]]',
) -> 'tuple[tuple[str, str, int], ...]':
    """Return one stable descriptor for each already validated line path."""
    descriptors: 'list[tuple[str, str, int]]' = []
    start = 0
    while start < len(rows):
        line_id = str(rows[start]["line_id"])
        dataset_id = str(rows[start]["dataset_id"])
        end = start + 1
        while end < len(rows) and str(rows[end]["line_id"]) == line_id:
            end += 1
        descriptors.append((line_id, dataset_id, end - start))
        start = end
    return tuple(descriptors)


def _filter_enabled_rows(
    rows: 'Sequence[Mapping[str, Any]]',
    *,
    id_key: 'str',
    enabled_ids: 'Optional[Sequence[str]]',
    label: 'str',
) -> 'list[Mapping[str, Any]]':
    """Filter after strict parsing and reject stale selections fail-closed."""
    parsed = list(rows)
    if enabled_ids is None:
        return parsed
    if isinstance(enabled_ids, (str, bytes)):
        raise TypeError(
            f"enabled {label} IDs must be a sequence of complete IDs, not text."
        )
    requested = tuple(str(value).strip() for value in enabled_ids)
    if any(not value for value in requested):
        raise ValueError(f"enabled {label} IDs must be nonempty strings.")
    if len(set(requested)) != len(requested):
        raise ValueError(f"enabled {label} IDs must be unique.")
    available = tuple(dict.fromkeys(str(row[id_key]) for row in parsed))
    unknown = sorted(set(requested) - set(available))
    if unknown:
        raise ValueError(
            f"enabled {label} ID(s) {unknown} are not present in the parsed "
            f"placement CSV; available IDs are {list(available)}. Refresh the "
            "feature configuration before validating or building."
        )
    selected = set(requested)
    return [row for row in parsed if str(row[id_key]) in selected]


def discover_feature_dataset_ids(
    *,
    point_locations_csv: 'Optional[PathValue]' = None,
    line_locations_csv: 'Optional[PathValue]' = None,
    base_dir: 'Optional[PathValue]' = None,
) -> 'FeatureDatasetRequirements':
    """Validate selected CSVs and return dataset IDs in first-use order."""

    point_rows = (
        read_point_placement_csv(point_locations_csv, base_dir=base_dir)
        if point_locations_csv is not None else []
    )
    line_rows = (
        read_line_placement_csv(line_locations_csv, base_dir=base_dir)
        if line_locations_csv is not None else []
    )
    return FeatureDatasetRequirements(
        point_dataset_ids=_ordered_dataset_ids(point_rows),
        line_dataset_ids=_ordered_dataset_ids(line_rows),
        point_placement_count=len(point_rows),
        line_path_count=len({str(row["line_id"]) for row in line_rows}),
        line_segment_count=len(line_rows),
        point_instances=tuple(
            (str(row["placement_id"]), str(row["dataset_id"]))
            for row in point_rows
        ),
        line_instances=_line_instance_descriptors(line_rows),
        points_without_image=ids_without_image(point_rows, "point"),
        lines_without_image=ids_without_image(line_rows, "line"),
    )


def _input_line_preview_paths(
    rows: 'Sequence[Mapping[str, Any]]',
    *,
    coordinate_scale: 'float',
) -> 'dict[str, dict[str, np.ndarray]]':
    """Build CAD-meter polylines from already schema-validated line rows."""

    result: 'dict[str, dict[str, np.ndarray]]' = {}
    start = 0
    while start < len(rows):
        line_id = str(rows[start]["line_id"])
        end = start + 1
        while end < len(rows) and str(rows[end]["line_id"]) == line_id:
            end += 1
        group = rows[start:end]
        dataset_id = str(group[0]["dataset_id"])
        segments = np.asarray(
            [
                [
                    [row["x1"], row["y1"], row["z1"]],
                    [row["x2"], row["y2"], row["z2"]],
                ]
                for row in group
            ],
            dtype=float,
        ) * float(coordinate_scale)
        lengths = np.linalg.norm(segments[:, 1] - segments[:, 0], axis=1)
        if np.any(lengths <= 0.0):
            index = int(np.flatnonzero(lengths <= 0.0)[0])
            raise ValueError(
                f"line-placement row {group[index]['_csv_line']} has a "
                "zero-length segment."
            )
        extent = float(np.max(np.ptp(segments.reshape(-1, 3), axis=0)))
        continuity_tolerance = max(
            1.0e-12,
            1.0e-6 * max(extent, float(np.max(lengths))),
        )
        for index in range(len(segments) - 1):
            gap = float(np.linalg.norm(
                segments[index, 1] - segments[index + 1, 0]
            ))
            if gap > continuity_tolerance:
                raise ValueError(
                    f"line-placement rows {group[index]['_csv_line']} and "
                    f"{group[index + 1]['_csv_line']} of line_id {line_id!r} "
                    f"are not head-to-tail (gap {gap:.3e} m)."
                )
        path = np.concatenate(
            [segments[:, 0, :], segments[-1:, 1, :]], axis=0
        )
        result.setdefault(dataset_id, {})[line_id] = np.array(
            path, dtype=float, copy=True
        )
        start = end
    return result


def _input_line_preview_normals(
    rows: 'Sequence[Mapping[str, Any]]',
) -> 'dict[str, dict[str, np.ndarray]]':
    """Collect supplied line endpoint normals without checking them.

    Input preview is intentionally visual QA only.  The authoritative line
    placement path still performs every nonzero, interpolation, and surface
    agreement check in :func:`prepare_line_placements`.
    """

    result: 'dict[str, dict[str, np.ndarray]]' = {}
    start = 0
    while start < len(rows):
        line_id = str(rows[start]["line_id"])
        end = start + 1
        while end < len(rows) and str(rows[end]["line_id"]) == line_id:
            end += 1
        group = rows[start:end]
        dataset_id = str(group[0]["dataset_id"])
        normals = np.asarray(
            [
                [
                    [row["n1x"], row["n1y"], row["n1z"]],
                    [row["n2x"], row["n2y"], row["n2z"]],
                ]
                for row in group
            ],
            dtype=float,
        )
        result.setdefault(dataset_id, {})[line_id] = np.array(
            normals, dtype=float, copy=True
        )
        start = end
    return result


def prepare_feature_input_preview(
    *,
    base_grim: 'Optional[PathValue]' = None,
    surface_mesh: 'Optional[PathValue]' = None,
    coordinate_units: 'Optional[str]' = None,
    surface_units: 'Optional[str]' = None,
    point_locations_csv: 'Optional[PathValue]' = None,
    line_locations_csv: 'Optional[PathValue]' = None,
    enabled_point_placement_ids: 'Optional[Sequence[str]]' = None,
    enabled_line_ids: 'Optional[Sequence[str]]' = None,
    base_dir: 'Optional[PathValue]' = None,
    rings: 'Sequence[Mapping[str, Any]]' = (),
    mirrored_point_datasets: 'Optional[Mapping[str, str]]' = None,
    mirrored_line_datasets: 'Optional[Mapping[str, str]]' = None,
    flipped_line_datasets: 'Sequence[str]' = (),
) -> 'FeatureInputPreview':
    """Prepare an input-only CAD preview without response-dataset mappings.

    The same strict placement parsers and unit conversions used by local/HPC
    feature assembly are used here. No electromagnetic result is produced and
    this preview is not evidence that skin distance, outward normals, response
    metadata, or coherent compatibility have passed.
    """

    if not any((base_grim, surface_mesh, point_locations_csv, line_locations_csv, rings)):
        raise ValueError(
            "Select a base GRIM, surface mesh, placement CSV or gap to preview."
        )

    surface_scale: 'Optional[float]' = None
    if surface_mesh is not None:
        surface_scale = _required_unit_scale(
            surface_units,
            label="surface_units",
            used_for="surface_mesh",
        )
    coordinate_scale = 1.0
    if point_locations_csv is not None or line_locations_csv is not None:
        coordinate_scale = _required_unit_scale(
            coordinate_units,
            label="coordinate_units",
            used_for="a point or line placement CSV",
        )

    profile: 'Optional[np.ndarray]' = None
    body_source = "none"
    if base_grim is not None:
        base = resolve_path(base_grim, base_dir=base_dir)
        if not base.is_file():
            raise FileNotFoundError(f"Base monostatic GRIM not found: {base}")
        with reading(base):
            embedded_grid = load_body_requested_radar_grid(str(base))
            if embedded_grid is not None:
                profile = np.array(
                    load_body_profile_grim(str(base)), dtype=float, copy=True
                )
                body_source = "embedded_bor_profile"

    surface_triangles: 'Optional[np.ndarray]' = None
    if surface_mesh is not None:
        surface_path = resolve_path(surface_mesh, base_dir=base_dir)
        if not surface_path.is_file():
            raise FileNotFoundError(f"Surface mesh not found: {surface_path}")
        assert surface_scale is not None
        surface_triangles = (
            np.asarray(read_surface_mesh(str(surface_path)), dtype=float)
            * surface_scale
        )
        body_source = "surface_mesh"

    point_rows = (
        read_point_placement_csv(point_locations_csv, base_dir=base_dir)
        if point_locations_csv is not None else []
    )
    line_rows = (
        read_line_placement_csv(line_locations_csv, base_dir=base_dir)
        if line_locations_csv is not None else []
    )
    all_point_rows = list(point_rows)
    all_line_rows = list(line_rows)
    point_rows = _filter_enabled_rows(
        point_rows,
        id_key="placement_id",
        enabled_ids=enabled_point_placement_ids,
        label="point placement",
    )
    line_rows = _filter_enabled_rows(
        line_rows,
        id_key="line_id",
        enabled_ids=enabled_line_ids,
        label="line path",
    )
    point_rows = with_images(point_rows, all_point_rows, "point", mirrored_point_datasets)
    line_rows = with_images(
        flip_drawings(line_rows, flipped_line_datasets), all_line_rows, "line", mirrored_line_datasets)

    point_groups: 'dict[str, list[np.ndarray]]' = {}
    point_id_groups: 'dict[str, list[str]]' = {}
    point_normal_groups: 'dict[str, list[np.ndarray]]' = {}
    point_roll_groups: 'dict[str, list[np.ndarray]]' = {}
    for row in point_rows:
        dataset_id = str(row["dataset_id"])
        point_id_groups.setdefault(dataset_id, []).append(
            str(row["placement_id"])
        )
        point_groups.setdefault(dataset_id, []).append(
            np.asarray([row["x"], row["y"], row["z"]], dtype=float)
            * coordinate_scale
        )
        point_normal_groups.setdefault(dataset_id, []).append(
            np.asarray([row["nx"], row["ny"], row["nz"]], dtype=float)
        )
        point_roll_groups.setdefault(dataset_id, []).append(
            np.asarray(
                [row["roll_x"], row["roll_y"], row["roll_z"]], dtype=float
            )
        )
    point_locations = {
        dataset_id: np.asarray(locations, dtype=float).reshape(-1, 3)
        for dataset_id, locations in point_groups.items()
    }
    line_paths = _input_line_preview_paths(
        line_rows, coordinate_scale=coordinate_scale
    )
    line_normals = _input_line_preview_normals(line_rows)
    requirements = FeatureDatasetRequirements(
        point_dataset_ids=_ordered_dataset_ids(all_point_rows),
        line_dataset_ids=_ordered_dataset_ids(all_line_rows),
        point_placement_count=len(all_point_rows),
        line_path_count=len({str(row["line_id"]) for row in all_line_rows}),
        line_segment_count=len(all_line_rows),
        point_instances=tuple(
            (str(row["placement_id"]), str(row["dataset_id"]))
            for row in all_point_rows
        ),
        line_instances=_line_instance_descriptors(all_line_rows),
        points_without_image=ids_without_image(all_point_rows, "point"),
        lines_without_image=ids_without_image(all_line_rows, "line"),
    )
    geometry = FeaturePreviewGeometry(
        surface_triangles_cad_m=(
            None
            if surface_triangles is None
            else np.array(surface_triangles, dtype=float, copy=True)
        ),
        body_profile_rho_z_m=profile,
        point_locations_cad_m=point_locations,
        line_paths_cad_m=line_paths,
        point_normals_cad={
            dataset_id: np.asarray(vectors, dtype=float).reshape(-1, 3)
            for dataset_id, vectors in point_normal_groups.items()
        },
        point_roll_references_cad={
            dataset_id: np.asarray(vectors, dtype=float).reshape(-1, 3)
            for dataset_id, vectors in point_roll_groups.items()
        },
        line_endpoint_normals_cad=line_normals,
        point_placement_ids={
            dataset_id: tuple(placement_ids)
            for dataset_id, placement_ids in point_id_groups.items()
        },
        ring_paths_cad_m={
            str(ring["name"]): open_ring(ring, base_dir=base_dir).rings_cad_m()
            for ring in rings if ring.get("enabled", True)
        },
    )
    return FeatureInputPreview(
        preview_geometry=geometry,
        dataset_requirements=requirements,
        body_source=body_source,
    )


def unit_vector(value: 'Any', label: 'str') -> 'np.ndarray':
    vector = np.asarray(value, dtype=float)
    magnitude = float(np.linalg.norm(vector))
    if (
        vector.shape != (3,)
        or not np.all(np.isfinite(vector))
        or magnitude <= 1.0e-12
    ):
        raise ValueError(f"{label} must be one finite nonzero 3-vector.")
    return vector / magnitude


def validate_normal_tolerance(value: 'float') -> 'float':
    tolerance = float(value)
    if not math.isfinite(tolerance) or not 0.0 <= tolerance <= 180.0:
        raise ValueError(
            "normal_tol_deg must be finite and between 0 and 180."
        )
    return tolerance


def compute_skin_limit(
    frequencies_ghz: 'Sequence[float]',
    *,
    skin_tol_m: 'float',
    skin_phase_tol_deg: 'float',
) -> 'tuple[float, float]':
    """Return the enforced distance and highest-frequency wavelength."""

    frequencies = np.asarray(frequencies_ghz, dtype=float).ravel()
    if (
        frequencies.size == 0
        or not np.all(np.isfinite(frequencies))
        or np.any(frequencies <= 0.0)
    ):
        raise ValueError("frequencies_ghz must contain positive finite values.")
    distance_limit = float(skin_tol_m)
    phase_limit = float(skin_phase_tol_deg)
    if (
        not math.isfinite(distance_limit)
        or not math.isfinite(phase_limit)
        or distance_limit < 0.0
        or phase_limit < 0.0
    ):
        raise ValueError("Skin tolerances must be finite and nonnegative.")
    wavelength = C0 / (float(np.max(frequencies)) * 1.0e9)
    limit = min(distance_limit, phase_limit * wavelength / 720.0)
    return limit, wavelength


def _surface_distances_points_and_normals(
    surface: 'TriangleSurface',
    points: 'np.ndarray',
    *,
    normal_hints: 'Optional[np.ndarray]' = None,
) -> 'tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray | None]':
    """Query surface distance, registration, normal and, of a mesh, the facet.

    TriangleSurface performs one nearest-facet query. Objects exposing distance and
    normal methods are queried through those methods.
    """

    query = np.atleast_2d(np.asarray(points, dtype=float))
    if isinstance(surface, TriangleSurface):
        distances, nearest_points, normals, facets = surface.nearest(
            query, normal_hints=normal_hints
        )
    else:
        facets = None
        distances = surface.distance(query)
        normals = surface.normal(query)


        nearest_points = query
    return (
        np.asarray(distances, dtype=float),
        np.asarray(nearest_points, dtype=float),
        np.asarray(normals, dtype=float),
        facets,
    )


def _validate_bor_surface_agreement(
    profile: 'np.ndarray',
    surface: 'TriangleSurface',
    *,
    skin_limit_m: 'float',
    shadow_requested: 'bool',
    cancel_check: 'Optional[Callable[[], bool]]' = None,
) -> 'dict[str, Any]':
    """Bind a selected mesh geometrically to the embedded analytic BoR skin."""

    triangles = np.asarray(surface.triangles, dtype=float)
    extent = max(1.0, float(surface.extent))
    agreement_limit = max(
        1.0e-9 * extent,
        float(skin_limit_m),
    )
    maximum_surface_error = 0.0


    for start in range(0, len(triangles), 1024):
        if cancel_check is not None and cancel_check():
            raise InterruptedError("Feature placement validation canceled.")
        chunk = triangles[start:start + 1024]
        samples = np.concatenate((
            chunk.reshape(-1, 3),
            (0.5 * (chunk[:, 0] + chunk[:, 1])),
            (0.5 * (chunk[:, 1] + chunk[:, 2])),
            (0.5 * (chunk[:, 2] + chunk[:, 0])),
            np.mean(chunk, axis=1),
        ), axis=0)
        distances = surface_of_revolution_distance(
            profile, samples
        )
        maximum_surface_error = max(
            maximum_surface_error, float(np.max(distances))
        )
    if maximum_surface_error > agreement_limit + 1.0e-12:
        raise ValueError(
            "The surface mesh is not the skin of this round body: it reaches up to "
            f"{maximum_surface_error / 0.0254:.3g} in away from it (allowed "
            f"{agreement_limit / 0.0254:.2g} in). Choose a mesh of the round body alone, without wings "
            "or an inlet, in the right units, or leave the surface mesh empty: "
            "a round body from GHOST brings its own outline."
        )

    analytic_normal = surface_of_revolution_normal(profile)
    minimum_alignment = 1.0
    centroids = np.asarray(surface.centroids, dtype=float)
    for start in range(0, len(centroids), 4096):
        if cancel_check is not None and cancel_check():
            raise InterruptedError("Feature placement validation canceled.")
        derived = analytic_normal(centroids[start:start + 4096])
        alignment = np.sum(
            derived * surface.face_normals[start:start + 4096], axis=1
        )
        minimum_alignment = min(
            minimum_alignment, float(np.min(alignment))
        )
    if minimum_alignment <= _OUTWARD_ALIGNMENT_EPS:
        raise ValueError(
            "Selected BoR surface mesh has inward or incompatible face "
            f"orientation (minimum analytic-normal alignment "
            f"{minimum_alignment:.6g}). Closed pieces are turned outward already; "
            "Flip mesh normals is for a mesh with holes that is consistently inward."
        )

    maximum_coverage_error = None
    if shadow_requested:
        gen = np.asarray(profile, dtype=float)
        profile_samples = np.concatenate((
            gen,
            0.5 * (gen[:-1] + gen[1:]),
        ))
        phi = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
        rho = profile_samples[:, 0, None]
        z = profile_samples[:, 1, None]
        coverage_points = np.stack((
            np.broadcast_to(rho * np.cos(phi)[None, :], (len(profile_samples), len(phi))),
            np.broadcast_to(rho * np.sin(phi)[None, :], (len(profile_samples), len(phi))),
            np.broadcast_to(z, (len(profile_samples), len(phi))),
        ), axis=-1).reshape(-1, 3)
        coverage_distances = []
        for start in range(0, len(coverage_points), 512):
            if cancel_check is not None and cancel_check():
                raise InterruptedError("Feature placement validation canceled.")
            distances, _points, _normals, _indices = surface.nearest(
                coverage_points[start:start + 512]
            )
            coverage_distances.append(np.asarray(distances, dtype=float))
        maximum_coverage_error = float(np.max(np.concatenate(coverage_distances)))
        if maximum_coverage_error > agreement_limit + 1.0e-12:
            raise ValueError(
                "Selected shadow mesh does not cover the embedded BoR skin "
                f"within {agreement_limit:.6g} m (maximum sampled gap "
                f"{maximum_coverage_error:.6g} m). Use a closed, sufficiently "
                "fine revolution mesh derived from this exact profile."
            )
    return {
        "schema": SURFACE_BINDING_SCHEMA,
        "status": "analytic_embedded_bor_geometry_match",
        "maximum_mesh_sample_to_profile_m": float(maximum_surface_error),
        "maximum_profile_to_mesh_sample_m": maximum_coverage_error,
        "agreement_limit_m": float(agreement_limit),
        "minimum_outward_normal_alignment": float(minimum_alignment),
        "shadow_coverage_checked": bool(shadow_requested),
    }


def _resolved_dataset_paths(
    datasets: 'Mapping[str, PathValue]',
    *,
    kind: 'str',
    base_dir: 'Optional[PathValue]',
) -> 'tuple[dict[str, Path], dict[str, str]]':
    paths: 'dict[str, Path]' = {}
    hashes: 'dict[str, str]' = {}
    for dataset_id, value in datasets.items():
        if not isinstance(dataset_id, str):
            raise ValueError(f"{kind}_datasets keys must be strings.")
        if not dataset_id or dataset_id != dataset_id.strip():
            raise ValueError(
                f"{kind}_datasets keys must be nonempty strings without "
                "leading/trailing whitespace."
            )
        dataset = resolve_path(value, base_dir=base_dir)
        if not dataset.is_file():
            raise FileNotFoundError(
                f"{kind.capitalize()} dataset {dataset_id!r} does not exist: "
                f"{dataset}"
            )
        paths[dataset_id] = dataset
        hashes[dataset_id] = sha256_file(str(dataset))
    return paths, hashes


def validate_declared_feature_delta_response(
    dataset: 'PathValue',
) -> 'dict[str, Any]':
    """Describe the response behind an Assembly mapping for its placement record.

    That is the role that a canonical file name states (OPN or FRD), and the file's own
    ``rcs_domain`` tag. Neither decides anything: the response loader checks the file itself.
    """

    path = resolve_path(dataset)
    variation, filename_role = parse_variation(str(path))
    domain: 'Optional[str]' = None
    with suppress(OSError, EOFError, TypeError, ValueError, zipfile.BadZipFile):
        with np.load(path, allow_pickle=False) as stored:
            if "rcs_domain" in stored.files:
                domain = str(np.asarray(stored["rcs_domain"]).item()).strip()
    return {
        "schema": DECLARED_FEATURE_DELTA_RESPONSE_SCHEMA,
        "filename_role": (filename_role.lower() if filename_role else "role_free"),
        "filename_variation": variation,
        "embedded_rcs_domain": domain,
    }


def _require_known_dataset_ids(
    rows: 'Sequence[Mapping[str, Any]]',
    dataset_paths: 'Mapping[str, Path]',
    *,
    coordinates: 'Path',
) -> 'None':
    unknown = sorted(
        {str(row["dataset_id"]) for row in rows} - set(dataset_paths)
    )
    if unknown:
        raise ValueError(
            f"{coordinates}: unknown dataset_id value(s) {unknown}; configured "
            f"IDs are {sorted(dataset_paths)}."
        )


# Shadow origins sit this far above the highest skin under their line piece.
_SHADOW_CLEARANCE_WAVELENGTHS = 1.0e-6
# A whole straight segment is traced as one piece while its single shadow offset
# stays this close to the skin everywhere along it.
_SHADOW_OFFSET_SPREAD_WAVELENGTHS = 0.01
# Shadow rays along the skin start this far above it, all others of a point at most this far.
_EDGE_ON_SHADOW_RISE_WAVELENGTHS = 1.0 / 16.0


def _line_shadow_origins(
    perimeter,
    segment_normals,
    sample_counts,
    skin_points,
    skin_normals,
    skin_triangles=None,
    *,
    fine_length_m,
    analytic_length_m,
    wavelength_m,
):
    """Choose solver pieces and the skin-clearing shadow origin of each one.

    ``skin_points``/``skin_normals`` hold the nearest skin at the validation
    samples: first ``count + 1`` evenly spaced points per segment, then the
    ``count`` points midway between them. The physical phase keeps the authored
    coordinates; only the shadow rays start from the returned points.

    The normals are those of the round skin. A look just above that skin can be just below the
    flat triangle under the line, which would then hide its own line. So a piece also starts level
    with the corners of the triangles under it, ``skin_triangles``, as a point does.
    """

    counts = np.asarray(sample_counts, dtype=int)
    closed_start = np.concatenate([[0], np.cumsum(counts + 1)])
    open_start = closed_start[-1] + np.concatenate([[0], np.cumsum(counts)])
    clearance = _SHADOW_CLEARANCE_WAVELENGTHS * wavelength_m

    def above_corners(start, end, normals, parameters, triangles, breaks, highest, lowest):
        """The heights of the pieces' starts, and how low they could be, with the corners cleared."""
        most = highest + _EDGE_ON_SHADOW_RISE_WAVELENGTHS * wavelength_m
        top, bottom = np.full(len(normals), -np.inf), np.full(len(normals), np.inf)
        places = start + (end - start) * parameters[:, None]
        for piece in (np.searchsorted(breaks, parameters + 1e-12, side="right") - 1,
                      np.searchsorted(breaks, parameters - 1e-12, side="left") - 1):    # at a break: both
            piece = np.clip(piece, 0, len(normals) - 1)
            rise = np.einsum("ijk,ik->ij", triangles - places[:, None], normals[piece]).max(axis=1)
            rise = np.minimum(rise, most[piece])
            np.maximum.at(top, piece, rise)
            np.minimum.at(bottom, piece, rise)
        return np.maximum(highest, top), np.where(np.isfinite(bottom), np.maximum(lowest, bottom), lowest)

    def origins(maximum_length):
        _starts, _tangents, lengths, midpoints, normals, _frame = prepare_perimeter_frame(
            perimeter, maximum_length, segment_normals=segment_normals
        )
        highest, lowest = np.empty(len(midpoints)), np.empty(len(midpoints))
        first = 0
        for index, (start, end) in enumerate(perimeter):
            count = int(counts[index])
            order = np.empty(2 * count + 1, dtype=int)
            order[::2] = closed_start[index] + np.arange(count + 1)
            order[1::2] = open_start[index] + np.arange(count)
            pieces = max(1, int(math.ceil(
                float(np.linalg.norm(end - start)) / maximum_length)))
            rows = slice(first, first + pieces)
            highest[rows], lowest[rows] = skin_height_along_pieces(
                start, end, normals[rows],
                np.linspace(0.0, 1.0, 2 * count + 1),
                skin_points[order], skin_normals[order],
                np.linspace(0.0, 1.0, pieces + 1),
            )
            if skin_triangles is not None:
                highest[rows], lowest[rows] = above_corners(
                    start, end, normals[rows], np.linspace(0.0, 1.0, 2 * count + 1), skin_triangles[order],
                    np.linspace(0.0, 1.0, pieces + 1), highest[rows], lowest[rows])
            first += pieces
        if first != len(midpoints):
            raise RuntimeError("line shadow pieces do not match the solver pieces.")
        points = midpoints + (highest + clearance)[:, None] * normals
        points.setflags(write=False)
        return points, float(np.max(highest - lowest))

    if analytic_length_m is not None:
        points, spread = origins(analytic_length_m)
        if spread <= _SHADOW_OFFSET_SPREAD_WAVELENGTHS * wavelength_m:
            return analytic_length_m, points
    return fine_length_m, origins(fine_length_m)[0]


def _point_shadow_origin(surface, place, normal, wavelength_m):
    """Where the shadow rays of a point start: level with the corners of its triangle.

    Its normal is that of the round skin. A look just above that skin can be just below the
    flat triangle, which would then hide its own point.
    """

    (face,) = surface.nearest(place[None, :], normal_hints=normal[None, :])[3]
    rise = float(np.max((surface.triangles[face] - place) @ normal))
    start = place + min(max(rise, 0.0), _EDGE_ON_SHADOW_RISE_WAVELENGTHS * wavelength_m) * normal
    start.setflags(write=False)
    return start


def _row_place(coordinates, row):
    """Where a message points: the file and line, and that it is about the mirror image."""

    image = " (mirror image)" if "_mirror_of" in row else ""
    return f"{coordinates}:line {row['_csv_line']}{image}"


def _refuse_shared_stretch(rows, responses, scale, limit_m):
    """A response counts once along each stretch of the skin, whichever line it belongs to."""

    found = shared_stretch(rows, responses, limit_m / scale)
    if found:
        line, other, length, place = found
        row_of = {row["line_id"]: row for row in rows}
        parts = [str(row_of[name]["dataset_id"]) for name in (line, other)]

        def words(name, part):
            if parts[0] == parts[1]:
                return name
            own = row_of[name].get("_mirror_of", name)          # a part with one line has it under its own name
            return name.replace(own, _part_words(part), 1) if own.casefold() == part.casefold() else (
                f"{name} of {_part_words(part)}")

        at = ", ".join(f"{axis} {value:.4g}" for axis, value in zip("xyz", np.round(place * scale / 0.0254, 3) + 0.0))
        mirrored = any("_mirror_of" in row_of[name] for name in (line, other))
        lines = " and ".join(map(words, (line, other), parts))
        raise ValueError(
            f"{f'Line {line} overlaps itself' if line == other else f'Lines {lines} overlap'} for "
            f"{length * scale / 0.0254:.3g} in near {at} in, so this stretch would count twice. Draw it "
            f"{'once' if line == other else 'in one of them only'}{', or uncheck Mirror' if mirrored else ''}.")


def prepare_line_placements(
    profile: 'Optional[np.ndarray]',
    surface: 'Optional[TriangleSurface]',
    *,
    coordinate_scale: 'float',
    skin_limit_m: 'float',
    wavelength_m: 'float',
    normal_tolerance_deg: 'float',
    locations_csv: 'Optional[PathValue]',
    datasets: 'Mapping[str, PathValue]',
    enabled_line_ids: 'Optional[Sequence[str]]' = None,
    base_dir: 'Optional[PathValue]' = None,
    preview_paths_cad_m: 'Optional[dict[str, dict[str, np.ndarray]]]' = None,
    preview_endpoint_normals_cad: 'Optional[\n        dict[str, dict[str, np.ndarray]]\n    ]' = None,
    prepare_shadow_origins: 'bool' = False,
    cancel_check: 'Optional[Callable[[], bool]]' = None,
    mirrored_datasets: 'Optional[Mapping[str, str]]' = None,
    flipped_datasets: 'Sequence[str]' = (),
    questions: 'Optional[list[str]]' = None,
) -> 'tuple[list[dict[str, Any]], list[dict[str, Any]]]':
    """Validate and prepare line-expanded feature placements."""

    if locations_csv is None:
        if enabled_line_ids:
            raise ValueError(
                "enabled line path IDs require line_locations_csv."
            )
        if datasets:
            raise ValueError(
                "line_datasets is configured but line_locations_csv is None."
            )
        return [], []
    normal_tolerance = validate_normal_tolerance(normal_tolerance_deg)
    coordinates = resolve_path(locations_csv, base_dir=base_dir)
    every_row = read_line_placement_csv(coordinates)
    rows = _filter_enabled_rows(
        every_row,
        id_key="line_id",
        enabled_ids=enabled_line_ids,
        label="line path",
    )
    if not rows:
        return [], []
    rows = with_images(flip_drawings(rows, flipped_datasets), every_row, "line", mirrored_datasets)
    if not datasets:
        raise ValueError(
            "enabled line paths require at least one mapped line response."
        )
    coordinates_sha256 = sha256_file(str(coordinates))
    active_dataset_ids = set(_ordered_dataset_ids(rows))
    dataset_paths, dataset_hashes = _resolved_dataset_paths(
        {
            dataset_id: value
            for dataset_id, value in datasets.items()
            if dataset_id in active_dataset_ids
        },
        kind="line",
        base_dir=base_dir,
    )
    _require_known_dataset_ids(rows, dataset_paths, coordinates=coordinates)
    dataset_role_validations = {
        dataset_id: validate_declared_feature_delta_response(dataset)
        for dataset_id, dataset in dataset_paths.items()
    }

    if surface is None:
        if profile is None:
            raise ValueError(
                "Line placement requires a BoR body profile or triangle surface."
            )
        normal_fn = surface_of_revolution_normal(profile)
    else:
        normal_fn = surface.normal

    scale = float(coordinate_scale)
    if not math.isfinite(scale) or scale <= 0.0:
        raise ValueError("coordinate_scale must be positive and finite.")
    if questions is not None:
        questions.extend(image_questions(rows, "line", scale))
    limit = float(skin_limit_m)
    wavelength = float(wavelength_m)
    if (
        not math.isfinite(limit)
        or limit < 0.0
        or not math.isfinite(wavelength)
        or wavelength <= 0.0
    ):
        raise ValueError("Skin limit and wavelength are invalid.")

    placements: 'list[dict[str, Any]]' = []
    records: 'list[dict[str, Any]]' = []
    start = 0
    while start < len(rows):
        if cancel_check is not None and cancel_check():
            raise InterruptedError("Feature placement validation canceled.")
        line_id = str(rows[start]["line_id"])
        end = start + 1
        while end < len(rows) and rows[end]["line_id"] == line_id:
            end += 1
        group = rows[start:end]
        dataset_id = str(group[0]["dataset_id"])
        dataset = dataset_paths[dataset_id]
        perimeter_cad = np.asarray([
            [
                [row["x1"], row["y1"], row["z1"]],
                [row["x2"], row["y2"], row["z2"]],
            ]
            for row in group
        ], dtype=float) * scale
        normal_cad = np.asarray([
            [
                [row["n1x"], row["n1y"], row["n1z"]],
                [row["n2x"], row["n2y"], row["n2z"]],
            ]
            for row in group
        ], dtype=float)
        perimeter = to_axis_frame(perimeter_cad)
        segment_normals = to_axis_frame(normal_cad)
        lengths = np.linalg.norm(perimeter[:, 1] - perimeter[:, 0], axis=1)
        if np.any(lengths <= 0.0):
            index = int(np.flatnonzero(lengths <= 0.0)[0])
            raise ValueError(
                f"{_row_place(coordinates, group[index])} has a "
                "zero-length segment."
            )
        extent = float(np.max(np.ptp(perimeter.reshape(-1, 3), axis=0)))
        continuity_tolerance = max(
            1.0e-12,
            1.0e-6 * max(extent, float(np.max(lengths))),
        )
        for index in range(len(perimeter) - 1):
            gap = float(np.linalg.norm(
                perimeter[index, 1] - perimeter[index + 1, 0]
            ))
            if gap > continuity_tolerance:
                raise ValueError(
                    f"{coordinates}: lines {group[index]['_csv_line']} and "
                    f"{group[index + 1]['_csv_line']} of line_id {line_id!r} "
                    f"are not head-to-tail (gap {gap:.3e} m)."
                )
        path_tangents = (
            perimeter[:, 1] - perimeter[:, 0]
        ) / lengths[:, None]
        tangent_pairs = [
            (index, index + 1) for index in range(len(perimeter) - 1)
        ]
        if (
            len(perimeter) > 1
            and float(np.linalg.norm(perimeter[-1, 1] - perimeter[0, 0]))
            <= continuity_tolerance
        ):
            tangent_pairs.append((len(perimeter) - 1, 0))
        for left_index, right_index in tangent_pairs:
            tangent_dot = float(
                path_tangents[left_index] @ path_tangents[right_index]
            )
            if tangent_dot <= -1.0 + 1.0e-10:
                raise ValueError(
                    f"{coordinates}: line_id {line_id!r} immediately "
                    f"backtracks between segments {left_index + 1} and "
                    f"{right_index + 1}. This double-counts the same physical "
                    "line; remove the overlapping return segment or split the "
                    "intended geometry into independently validated features."
                )

        normal_magnitudes = np.linalg.norm(segment_normals, axis=2)
        if np.any(normal_magnitudes <= 1.0e-12):
            segment_index, endpoint_index = np.argwhere(
                normal_magnitudes <= 1.0e-12
            )[0]
            raise ValueError(
                f"{_row_place(coordinates, group[int(segment_index)])} "
                f"endpoint {int(endpoint_index) + 1} has a zero-length normal."
            )
        segment_normals = segment_normals / normal_magnitudes[:, :, None]


        maximum_solver_piece_m = 0.05 * wavelength
        validation_piece_counts = np.maximum(
            32,
            np.ceil(lengths / maximum_solver_piece_m).astype(np.int64),
        )
        distance_points_list = []
        normal_points_list = []
        supplied_list = []
        normal_parameters = []
        normal_segment_indices = []
        for segment_index, sample_count in enumerate(validation_piece_counts):
            count = int(sample_count)
            closed = np.linspace(0.0, 1.0, count + 1)
            opened = (np.arange(count, dtype=float) + 0.5) / count
            start_point, end_point = perimeter[segment_index]
            start_normal, end_normal = segment_normals[segment_index]
            distance_points_list.append(
                start_point[None, :] * (1.0 - closed[:, None])
                + end_point[None, :] * closed[:, None]
            )
            normal_points_list.append(
                start_point[None, :] * (1.0 - opened[:, None])
                + end_point[None, :] * opened[:, None]
            )
            supplied_list.append(
                start_normal[None, :] * (1.0 - opened[:, None])
                + end_normal[None, :] * opened[:, None]
            )
            normal_parameters.extend(float(value) for value in opened)
            normal_segment_indices.extend([segment_index] * count)
        distance_points = np.concatenate(distance_points_list, axis=0)
        normal_points = np.concatenate(normal_points_list, axis=0)
        supplied = np.concatenate(supplied_list, axis=0)
        normal_parameters = np.asarray(normal_parameters, dtype=float)
        normal_segment_indices = np.asarray(normal_segment_indices, dtype=int)
        supplied_magnitudes = np.linalg.norm(supplied, axis=1)
        if np.any(supplied_magnitudes <= 1.0e-12):
            raise ValueError(
                f"{coordinates}: line_id {line_id!r} endpoint-normal "
                "interpolation becomes singular; subdivide the line and "
                "supply the outward normal at the added vertex."
            )
        supplied /= supplied_magnitudes[:, None]
        shadow_points = None
        if surface is None:
            surface_distances = surface_of_revolution_distance(
                profile, distance_points
            )
            offset = float(np.max(surface_distances))
            derived = np.asarray(normal_fn(normal_points), dtype=float)
        else:


            query_groups = [distance_points, normal_points]
            hint_groups = []
            distance_hints_list = []
            for segment_index, sample_count in enumerate(
                validation_piece_counts
            ):
                closed = np.linspace(0.0, 1.0, int(sample_count) + 1)
                start_normal, end_normal = segment_normals[segment_index]
                distance_hints_list.append(
                    start_normal[None, :] * (1.0 - closed[:, None])
                    + end_normal[None, :] * closed[:, None]
                )
            distance_hints = np.concatenate(distance_hints_list, axis=0)
            distance_hint_magnitudes = np.linalg.norm(distance_hints, axis=1)
            if np.any(distance_hint_magnitudes <= 1.0e-12):
                raise ValueError(
                    f"{coordinates}: line_id {line_id!r} endpoint-normal "
                    "interpolation becomes singular; subdivide the line and "
                    "supply the outward normal at the added vertex."
                )
            distance_hints /= distance_hint_magnitudes[:, None]
            hint_groups.extend((distance_hints, supplied))
            query_points = np.concatenate(query_groups)
            query_hints = np.concatenate(hint_groups)
            (
                surface_distances,
                nearest_points,
                query_normals,
                query_facets,
            ) = _surface_distances_points_and_normals(
                surface, query_points, normal_hints=query_hints
            )
            if (
                surface_distances.shape != (len(query_points),)
                or not np.all(np.isfinite(surface_distances))
                or np.any(surface_distances < 0.0)
            ):
                raise ValueError("surface distance query returned invalid values.")
            offset = float(np.max(surface_distances[:len(distance_points)]))
            derived = query_normals[len(distance_points):]
        if offset > limit:
            raise ValueError(
                f"{coordinates}: line_id {line_id!r} is {offset / .0254:.6g} in "
                f"off the skin ({720.0 * offset / wavelength:.1f} deg two-way "
                f"phase); allowed {limit / .0254:.6g} in."
            )

        if derived.shape != normal_points.shape or not np.all(np.isfinite(derived)):
            raise ValueError("surface normal query returned invalid vectors.")
        derived_magnitudes = np.linalg.norm(derived, axis=1)
        if np.any(derived_magnitudes <= 1.0e-12):
            raise ValueError("surface normal query returned a zero-length vector.")
        derived /= derived_magnitudes[:, None]
        alignments = np.clip(
            np.sum(supplied * derived, axis=1), -1.0, 1.0
        )
        differences = np.degrees(np.arccos(alignments))
        if np.any(alignments <= _OUTWARD_ALIGNMENT_EPS):
            flat_index = int(np.argmin(alignments))
            segment_index = int(normal_segment_indices[flat_index])
            raise ValueError(
                f"{_row_place(coordinates, group[segment_index])} "
                "supplied normal interpolation is not an outward skin normal "
                f"({differences[flat_index]:.2f} deg at segment fraction "
                f"{normal_parameters[flat_index]:.5g}); outward normals must "
                "have a positive dot product with the body normal."
                + _IMAGE_INSIDE * ("_mirror_of" in group[0]) + _FACES_INWARD
            )
        if np.any(differences > normal_tolerance):
            flat_index = int(np.argmax(differences))
            segment_index = int(normal_segment_indices[flat_index])
            raise ValueError(
                f"{_row_place(coordinates, group[segment_index])} "
                "supplied normal interpolation differs from the outward skin "
                f"normal by {differences[flat_index]:.2f} deg at segment "
                f"fraction {normal_parameters[flat_index]:.5g}."
            )

        analytic_length = constant_normal_piece_length(perimeter, segment_normals)
        if prepare_shadow_origins and surface is not None:
            maximum_solver_piece_m, shadow_points = _line_shadow_origins(
                perimeter,
                segment_normals,
                validation_piece_counts,
                nearest_points,
                query_normals,
                None if query_facets is None else surface.triangles[query_facets],
                fine_length_m=maximum_solver_piece_m,
                analytic_length_m=analytic_length,
                wavelength_m=wavelength,
            )
        elif analytic_length is not None and not prepare_shadow_origins:
            maximum_solver_piece_m = analytic_length
        placements.append({
            "delta": str(dataset),
            "perimeter": perimeter,
            "segment_normals": segment_normals,
            "line_id": line_id,
            "kind": "delta",
            "delta_sign": 1.0,
            "max_piece_length_m": float(maximum_solver_piece_m),
            **({} if shadow_points is None else {
                "shadow_points": shadow_points,
                "edge_on_shadow_rise_wavelengths": _EDGE_ON_SHADOW_RISE_WAVELENGTHS}),
        })
        records.append({
            "schema": LINE_PLACEMENT_SCHEMA,
            "kind": "line_2d_delta",
            "dataset": str(dataset),
            "dataset_sha256": dataset_hashes[dataset_id],
            "line_id": line_id,
            "dataset_id": dataset_id,
            "segment_count": len(group),
            "coordinates": str(coordinates),
            "first_csv_line": group[0]["_csv_line"],
            "last_csv_line": group[-1]["_csv_line"],
            "coordinates_sha256": coordinates_sha256,
            "max_skin_offset_m": float(offset),
            "max_normal_error_deg": float(np.max(differences)),
            "input_subtraction_order": "OPN-FRD (featured-clean)",
            "response_role_validation": dict(
                dataset_role_validations[dataset_id]
            ),
            "normal_source": "csv_endpoint_interpolation",
            "skin_validation_sample_count": int(len(distance_points)),
            "normal_validation_sample_count": int(len(normal_points)),
            "maximum_solver_piece_length_m": float(maximum_solver_piece_m),
            **({"mirror_of": group[0]["_mirror_of"]} if "_mirror_of" in group[0] else {}),
        })
        if preview_paths_cad_m is not None:
            line_path = np.concatenate(
                [perimeter_cad[:, 0, :], perimeter_cad[-1:, 1, :]],
                axis=0,
            )
            preview_paths_cad_m.setdefault(dataset_id, {})[line_id] = np.array(
                line_path, dtype=float, copy=True
            )
        if preview_endpoint_normals_cad is not None:
            preview_endpoint_normals_cad.setdefault(dataset_id, {})[
                line_id
            ] = np.array(normal_cad, dtype=float, copy=True)
        start = end
    _refuse_shared_stretch(rows, dataset_hashes, scale, limit)
    return placements, records


def prepare_point_placements(
    profile: 'Optional[np.ndarray]',
    surface: 'Optional[TriangleSurface]',
    *,
    coordinate_scale: 'float',
    skin_limit_m: 'float',
    wavelength_m: 'float',
    normal_tolerance_deg: 'float',
    locations_csv: 'Optional[PathValue]',
    datasets: 'Mapping[str, PathValue]',
    enabled_point_placement_ids: 'Optional[Sequence[str]]' = None,
    base_dir: 'Optional[PathValue]' = None,
    pattern_loader: 'Optional[Callable[..., Any]]' = None,
    preview_locations_cad_m: 'Optional[dict[str, list[np.ndarray]]]' = None,
    preview_normals_cad: 'Optional[dict[str, list[np.ndarray]]]' = None,
    preview_roll_references_cad: 'Optional[\n        dict[str, list[np.ndarray]]\n    ]' = None,
    prepare_shadow_origins: 'bool' = False,
    cancel_check: 'Optional[Callable[[], bool]]' = None,
    mirrored_datasets: 'Optional[Mapping[str, str]]' = None,
    standing_datasets: 'Sequence[str]' = (),
    questions: 'Optional[list[str]]' = None,
) -> 'tuple[list[dict[str, Any]], list[dict[str, Any]]]':
    """Validate and prepare compact 3-D point-feature placements.

    ``standing_datasets`` are round parts to stand up, as GHOST solved them lying on their side.
    """

    if locations_csv is None:
        if enabled_point_placement_ids:
            raise ValueError(
                "enabled point placement IDs require point_locations_csv."
            )
        if datasets:
            raise ValueError(
                "point_datasets is configured but point_locations_csv is None."
            )
        return [], []
    normal_tolerance = validate_normal_tolerance(normal_tolerance_deg)
    coordinates = resolve_path(locations_csv, base_dir=base_dir)
    every_row = read_point_placement_csv(coordinates)
    rows = _filter_enabled_rows(
        every_row,
        id_key="placement_id",
        enabled_ids=enabled_point_placement_ids,
        label="point placement",
    )
    if not rows:
        return [], []
    rows = with_images(rows, every_row, "point", mirrored_datasets)
    if not datasets:
        raise ValueError(
            "enabled point placements require at least one mapped point response."
        )
    coordinates_sha256 = sha256_file(str(coordinates))
    active_dataset_ids = set(_ordered_dataset_ids(rows))
    dataset_paths, dataset_hashes = _resolved_dataset_paths(
        {
            dataset_id: value
            for dataset_id, value in datasets.items()
            if dataset_id in active_dataset_ids
        },
        kind="point",
        base_dir=base_dir,
    )
    _require_known_dataset_ids(rows, dataset_paths, coordinates=coordinates)
    dataset_role_validations = {
        dataset_id: validate_declared_feature_delta_response(dataset)
        for dataset_id, dataset in dataset_paths.items()
    }

    if surface is None:
        if profile is None:
            raise ValueError(
                "Point placement requires a BoR body profile or triangle surface."
            )
        normal_fn = surface_of_revolution_normal(profile)
    else:
        normal_fn = surface.normal

    scale = float(coordinate_scale)
    if not math.isfinite(scale) or scale <= 0.0:
        raise ValueError("coordinate_scale must be positive and finite.")
    if questions is not None:
        questions.extend(image_questions(rows, "point", scale))
    limit = float(skin_limit_m)
    wavelength = float(wavelength_m)
    if (
        not math.isfinite(limit)
        or limit < 0.0
        or not math.isfinite(wavelength)
        or wavelength <= 0.0
    ):
        raise ValueError("Skin limit and wavelength are invalid.")

    load_pattern = load_placed_response if pattern_loader is None else pattern_loader
    points: 'list[dict[str, Any]]' = []
    records: 'list[dict[str, Any]]' = []
    patterns: 'dict[str, Any]' = {}
    mirrored_patterns: 'dict[str, Any]' = {}
    if isinstance(surface, TriangleSurface):
        tips = surface.at_tips(
            to_axis_frame([[row["x"], row["y"], row["z"]] for row in rows]) * scale, limit=limit)
    for row_index, row in enumerate(rows, 1):
        if cancel_check is not None and cancel_check():
            raise InterruptedError("Feature placement validation canceled.")
        csv_line = int(row["_csv_line"])
        dataset_id = str(row["dataset_id"])
        dataset = dataset_paths[dataset_id]
        if dataset_id not in patterns:
            patterns[dataset_id] = load_pattern(
                str(dataset),
                delta_sign=1.0,
                assume_missing_cross_pol_zero=False,
                notes=questions,
                **({"stand_up": True} if dataset_id in standing_datasets else {}),
            )
        pattern = patterns[dataset_id]
        if "_mirror_of" in row:
            if dataset_id not in mirrored_patterns:
                mirrored_patterns[dataset_id] = mirrored_point_pattern(pattern)
            pattern = mirrored_patterns[dataset_id]
        location_cad_m = (
            np.array([row["x"], row["y"], row["z"]], dtype=float) * scale
        )
        location = to_axis_frame(location_cad_m)
        normal = unit_vector(
            to_axis_frame([row["nx"], row["ny"], row["nz"]]),
            "supplied normal",
        )
        if surface is None:
            offset = float(
                surface_of_revolution_distance(profile, location[None, :])[0]
            )
            derived_value = normal_fn(location[None, :])[0]
            if np.hypot(*location[:2]) <= 1e-9 * np.ptp(profile[:, 1]) and abs(derived_value[2]) > 1e-6:
                derived_value = np.array([0.0, 0.0, np.sign(derived_value[2])])     # the tip of a round body
            shadow_location = location
        else:
            (
                surface_distances,
                nearest_points,
                surface_normals,
                _facets,
            ) = _surface_distances_points_and_normals(
                surface, location[None, :], normal_hints=normal[None, :]
            )
            if (
                surface_distances.shape != (1,)
                or not np.all(np.isfinite(surface_distances))
                or surface_distances[0] < 0.0
            ):
                raise ValueError("surface distance query returned invalid values.")
            offset = float(surface_distances[0])
            if surface_normals.shape != (1, 3):
                raise ValueError("surface normal query returned invalid vectors.")
            derived_value = surface_normals[0]
            if isinstance(surface, TriangleSurface) and np.isfinite(tips[row_index - 1, 0]):
                derived_value = tips[row_index - 1]
            shadow_location = np.array(
                nearest_points[0], dtype=float, copy=True
            )
        if offset > limit:
            raise ValueError(
                f"{_row_place(coordinates, row)} is {offset / .0254:.6g} in off "
                f"the skin ({720.0 * offset / wavelength:.1f} deg two-way phase)."
            )
        derived = unit_vector(derived_value, "derived normal")
        alignment = float(np.clip(float(normal @ derived), -1.0, 1.0))
        difference = math.degrees(math.acos(alignment))
        if alignment <= _OUTWARD_ALIGNMENT_EPS:
            raise ValueError(
                f"{_row_place(coordinates, row)} supplied normal is not an "
                f"outward skin normal ({difference:.2f} deg); outward normals "
                "must have a positive dot product with the body normal."
                + _IMAGE_INSIDE * ("_mirror_of" in row) + _FACES_INWARD
            )
        if difference > normal_tolerance:
            raise ValueError(
                f"{_row_place(coordinates, row)} supplied normal differs "
                f"from the outward skin normal by {difference:.2f} deg."
            )
        shadow_starts = {}
        if prepare_shadow_origins:
            start = shadow_location
            if isinstance(surface, TriangleSurface):
                start = _point_shadow_origin(surface, start, normal, wavelength)
            shadow_starts = dict(shadow_location=start, edge_on_shadow_location=shadow_location,
                                 edge_on_shadow_rise_wavelengths=_EDGE_ON_SHADOW_RISE_WAVELENGTHS)
        roll = unit_vector(to_axis_frame([
            row["roll_x"], row["roll_y"], row["roll_z"]
        ]), "roll reference")
        if np.linalg.norm(roll - float(roll @ normal) * normal) <= 1.0e-9:
            raise ValueError(
                f"{_row_place(coordinates, row)} roll reference is parallel "
                "to the supplied normal."
            )
        points.append({
            "pattern": pattern,
            "location": location,
            "aperture_normal": normal,
            "roll_ref": roll,
            "placement_id": str(row["placement_id"]),
            "stood_up": dataset_id in standing_datasets,
            **shadow_starts,
        })
        records.append({
            "schema": POINT_PLACEMENT_SCHEMA,
            "kind": "compact_3d_delta",
            "dataset": str(dataset),
            "dataset_sha256": dataset_hashes[dataset_id],
            "placement_id": row["placement_id"],
            "dataset_id": dataset_id,
            "coordinates": str(coordinates),
            "row": row_index,
            "csv_line": csv_line,
            "coordinates_sha256": coordinates_sha256,
            "skin_offset_m": offset,
            "max_normal_error_deg": float(difference),
            "input_subtraction_order": "OPN-FRD (featured-clean)",
            "response_role_validation": dict(
                dataset_role_validations[dataset_id]
            ),
            "assumed_missing_cross_pol_zero": False,
            "roll_reference": "csv",
            **({"mirror_of": row["_mirror_of"]} if "_mirror_of" in row else {}),
        })
        if preview_locations_cad_m is not None:
            preview_locations_cad_m.setdefault(dataset_id, []).append(
                np.array(location_cad_m, dtype=float, copy=True)
            )
        if preview_normals_cad is not None:
            preview_normals_cad.setdefault(dataset_id, []).append(
                np.asarray([row["nx"], row["ny"], row["nz"]], dtype=float)
            )
        if preview_roll_references_cad is not None:
            preview_roll_references_cad.setdefault(dataset_id, []).append(
                np.asarray(
                    [row["roll_x"], row["roll_y"], row["roll_z"]],
                    dtype=float,
                )
            )
    _follow_the_skin(points, records, profile, surface, questions)
    return points, records


def _follow_the_skin(points, records, profile, surface, notes):
    """Give the copies of parts that were solved in a flat skin the bends of the skin around them."""

    from GRIM_Backend.assembly.calculation.skin_bends import measured_bends
    from GRIM_Backend.assembly.line_points import Skin

    of_pattern: 'dict[int, list[int]]' = {}
    for index, point in enumerate(points):
        if getattr(point["pattern"], "flat_skin", None) is not None:
            of_pattern.setdefault(id(point["pattern"]), []).append(index)
    if not of_pattern or (profile is None and not isinstance(surface, TriangleSurface)):
        return
    # An outline is that of a round body along y.
    skin, turn = (Skin(surface), np.eye(3)) if profile is None else (Skin(None, np.asarray(profile, float)), CAD2AXIS)
    files = {}
    for chosen in of_pattern.values():
        frequencies = np.asarray(points[chosen[0]]["pattern"].frequencies, float)
        found = measured_bends(
            skin,
            *(np.stack([points[index][key] for index in chosen]) @ turn for key in ("location", "aperture_normal", "roll_ref")),
            2.0e9 * math.pi * frequencies / C0,
        )
        for index, bends in zip(chosen, found):
            if bends[1:].any():         # flat all around it otherwise
                points[index]["skin_bends"] = bends
                records[index]["corrected_for_skin_bend"] = True
                files[Path(records[index]["dataset"]).name] = None
    if files and notes is not None:
        notes.append(RecordNote(f"Corrected for the curve of the skin: {', '.join(files)}."))


def _library_unit_scale(units: 'str', *, label: 'str') -> 'float':
    """Use the canonical frame conversion without allowing a library exit."""

    try:
        return float(scale_for(units))
    except SystemExit as exc:
        raise ValueError(f"Invalid {label}: {exc}") from exc


def _required_unit_scale(
    units: 'Optional[str]',
    *,
    label: 'str',
    used_for: 'str',
) -> 'float':
    """Return a unit scale only after a deliberate physical-unit choice."""

    if units is None or not str(units).strip():
        raise ValueError(
            f"{label} must be selected explicitly when {used_for} is configured."
        )
    return _library_unit_scale(str(units), label=label)


def assembly_sampling_warnings(radar_grid, lines, points):
    """At most one note: the steps that would follow every lobe between looks.

    Parts far from the origin turn the phase fastest. The bound is conservative
    and says nothing about how finely the body or a feature response was solved.
    """
    extent = max([float(np.linalg.norm(p["location"])) for p in points]
                 + [float(np.max(np.linalg.norm(p["perimeter"], axis=-1))) for p in lines] + [0.])
    if extent == 0:
        return []
    frequency = np.asarray(radar_grid["frequencies_ghz"], float)
    # Steps that move the two-way phase of a part at that distance by half a turn.
    angle_step = math.degrees(C0/(float(np.max(frequency))*1e9)/(4*extent))
    finer = []
    for key, axis, limit, unit in (("azimuths_deg", "azimuth", angle_step, "\u00b0"),
                                   ("elevations_deg", "elevation", angle_step, "\u00b0"),
                                   ("frequencies_ghz", "frequency", C0/(4*extent)/1e9, " GHz")):
        values = np.asarray(radar_grid[key], float)
        if len(values) > 1 and float(np.max(np.diff(values))) > limit:
            finer.append(f"{limit:.2g}{unit} in {axis}")
    if not finer:
        return []
    return [RecordNote(
        "The result holds the chosen frequencies and angles and nothing between them. The "
        f"pattern of parts {extent:.3g} m from the origin has lobes narrower than that spacing, "
        "so peaks and nulls can be missed. Following every lobe would take steps of "
        + " and ".join(finer) + ".")]


def _vehicle_radar_directions(radar_grid: 'Mapping[str, Any]') -> 'np.ndarray':
    azimuths, elevations = validate_radar_grid(
        radar_grid["azimuths_deg"], radar_grid["elevations_deg"]
    )
    R, _axis = _attitude(
        float(radar_grid["axis_az_deg"]),
        float(radar_grid["axis_el_deg"]),
        float(radar_grid.get("roll_deg", 0.0)),
    )
    az, el = np.meshgrid(np.deg2rad(azimuths), np.deg2rad(elevations), indexing="ij")
    earth = np.stack((np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)), axis=-1).reshape(-1, 3)
    return earth @ R


def _line_applicability_metrics(
    placement: 'Mapping[str, Any]',
    radar_directions: 'np.ndarray',
    *,
    requested_frequencies_ghz: 'Sequence[float]',
    cancel_check: 'Optional[Callable[[], bool]]' = None,
) -> 'dict[str, Any]':
    """Measure the exact installed line frame over every requested solve.

    The returned cut-angle ranges are calculated from the same piece grid and
    local ``(t,n,b)`` frame consumed by :func:`expand_perimeter`; validation can
    therefore prove that each coefficient table is sampleable before Build.
    """

    perimeter = np.asarray(placement["perimeter"], dtype=float)
    normals = np.asarray(placement["segment_normals"], dtype=float)
    frequencies = np.asarray(requested_frequencies_ghz, dtype=float).reshape(-1)
    if (
        frequencies.size == 0
        or not np.all(np.isfinite(frequencies))
        or np.any(frequencies <= 0.0)
    ):
        raise ValueError("requested line frequencies must be positive and finite.")
    fixed_piece_length = placement.get("max_piece_length_m")
    fade_deg = float(placement.get("grazing_taper_deg", GRAZING_TAPER_DEG))
    def measure_frame(
        maximum_piece_length: 'float',
    ) -> 'tuple[float, float | None, float | None, int, int]':
        (
            _starts,
            _path_tangents,
            _piece_lengths,
            _midpoints,
            sampled_normals,
            frame_tangents,
        ) = prepare_perimeter_frame(
            perimeter,
            maximum_piece_length,
            segment_normals=normals,
        )


        binormals = np.cross(frame_tangents, sampled_normals)
        lit_maximum_conical, low, high = 0.0, math.inf, -math.inf
        lit_count = lit_look_count = 0
        for look_start in range(0, len(radar_directions), 32):
            looks = radar_directions[look_start:look_start+32]
            lit_any = np.zeros(len(looks), dtype=bool)
            for piece_start in range(0, len(sampled_normals), 256):
                if cancel_check is not None and cancel_check():
                    raise InterruptedError("Line applicability validation canceled.")
                sl = slice(piece_start, piece_start+256)
                binormal_projection = looks @ binormals[sl].T
                lit, normal_projection = lit_pieces(
                    looks @ sampled_normals[sl].T, binormal_projection, fade_deg)
                lit_any |= np.any(lit, axis=1)
                if not np.any(lit):
                    continue
                conical_projection = np.abs(looks @ frame_tangents[sl].T)
                lit_maximum_conical = max(lit_maximum_conical, float(np.degrees(
                    np.arcsin(np.clip(np.max(conical_projection[lit]), 0.0, 1.0)))))
                installed_phi = np.degrees(np.arctan2(normal_projection[lit], binormal_projection[lit]))
                low = min(low, float(np.min(installed_phi)))
                high = max(high, float(np.max(installed_phi)))
                lit_count += int(installed_phi.size)
            lit_look_count += int(np.count_nonzero(lit_any))
        cut_min = low if lit_count else None
        cut_max = high if lit_count else None
        return (
            lit_maximum_conical,
            cut_min,
            cut_max,
            lit_count,
            lit_look_count,
        )

    maximum_conical = 0.0
    cut_ranges = []
    if fixed_piece_length is not None:


        (
            maximum_conical,
            cut_min,
            cut_max,
            lit_count,
            lit_look_count,
        ) = measure_frame(
            float(fixed_piece_length)
        )
        measurements = [(
            cut_min,
            cut_max,
            lit_count,
            lit_look_count,
        )] * len(frequencies)
    else:
        measurements = []
        for frequency in frequencies:
            (
                measured_conical,
                cut_min,
                cut_max,
                lit_count,
                lit_look_count,
            ) = measure_frame(
                0.05 * C0 / (float(frequency) * 1.0e9)
            )
            maximum_conical = max(maximum_conical, measured_conical)
            measurements.append((
                cut_min,
                cut_max,
                lit_count,
                lit_look_count,
            ))

    for frequency, (
        cut_min,
        cut_max,
        lit_count,
        lit_look_count,
    ) in zip(frequencies, measurements):
        cut_ranges.append({
            "frequency_ghz": float(frequency),
            "minimum_deg": cut_min,
            "maximum_deg": cut_max,
            "lit_query_count": lit_count,
            "illuminated_requested_look_count": lit_look_count,
        })

    return {
        "requested_look_count": int(len(radar_directions)),


        "illuminated_requested_look_count": int(max(
            (measurement[3] for measurement in measurements),
            default=0,
        )),
        "maximum_requested_conical_incidence_deg": maximum_conical,
        "required_cut_angle_ranges_deg": cut_ranges,
    }


def _component_signature(
    feature_kind: 'str', dataset_sha256: 'str', *arrays: 'np.ndarray'
) -> 'str':
    digest = hashlib.sha256()
    digest.update(b"ghost-feature-component-v1\0")
    digest.update(feature_kind.encode("ascii") + b"\0")
    digest.update(str(dataset_sha256).lower().encode("ascii") + b"\0")
    for value in arrays:
        array = np.ascontiguousarray(np.asarray(value, dtype="<f8"))
        digest.update(str(array.shape).encode("ascii") + b"\0")
        digest.update(array.tobytes())
    return digest.hexdigest()


def _canonical_point_roll(
    aperture_normal: 'np.ndarray', roll_reference: 'np.ndarray'
) -> 'np.ndarray':
    """Return the solver-effective local point-pattern ``+x`` direction."""

    normal = unit_vector(aperture_normal, "point aperture normal")
    roll = np.asarray(roll_reference, dtype=float)
    projected = roll - float(roll @ normal) * normal
    return unit_vector(projected, "point roll reference projected onto skin")


def _update_physics_digest_array(
    digest: 'Any', label: 'str', value: 'Any'
) -> 'None':
    raw = np.asarray(value)
    array = np.ascontiguousarray(
        raw,
        dtype="<c16" if np.iscomplexobj(raw) else "<f8",
    )
    digest.update(label.encode("utf-8") + b"\0")
    digest.update(json.dumps(array.shape).encode("ascii") + b"\0")
    digest.update(array.tobytes())


def _prepared_point_response_physics_sha256(pattern: 'Any') -> 'str':
    """Hash the canonical point Jones pattern actually consumed by physics."""

    digest = hashlib.sha256()
    digest.update(b"ghost-prepared-point-response-v1\0")
    for key in ("azimuths", "elevations", "frequencies"):
        _update_physics_digest_array(digest, key, getattr(pattern, key))
    indices = dict(pattern.channel_indices)
    order = [indices[key] for key in ("VV", "HH", "VH")]
    _update_physics_digest_array(
        digest,
        "canonical_vv_hh_vh_amplitude",
        np.asarray(pattern.amplitude, dtype=np.complex128)[..., order],
    )
    return digest.hexdigest()


def _prepared_line_response_physics_sha256(coefficients: 'Sequence[Any]') -> 'str':
    """Hash canonical TM/TE seam samples at every requested frequency."""

    digest = hashlib.sha256()
    digest.update(b"ghost-prepared-line-response-v1\0")
    for index, coefficient in enumerate(coefficients):
        _update_physics_digest_array(
            digest, f"{index}:frequency_ghz", [coefficient.frequency_ghz]
        )
        _update_physics_digest_array(
            digest, f"{index}:cut_angle_deg", coefficient.phi_deg
        )
        _update_physics_digest_array(
            digest, f"{index}:tm", coefficient.dA_tm
        )
        _update_physics_digest_array(
            digest, f"{index}:te", coefficient.dA_te
        )
    return digest.hexdigest()


def _part_words(dataset_id):
    return str(dataset_id).replace("_", " ")


def _validate_point_requested_support(
    placement: 'Mapping[str, Any]',
    radar_directions: 'np.ndarray',
    requested_frequencies: 'np.ndarray',
    *,
    dataset_id: 'str',
) -> "tuple[dict[str, int], Optional[tuple[float, float]]]":
    """Preflight exact point frequency and lit-elevation support.

    Returns the look counts and the range of pattern elevations that lit looks
    read, or None for the range when no look is lit.
    """

    pattern = placement["pattern"]
    try:
        frequencies = np.asarray(pattern.frequencies, dtype=float)
        elevations = np.asarray(pattern.elevations, dtype=float)
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError(
            f"point dataset {dataset_id!r} is not a prepared point pattern."
        ) from exc
    for requested in requested_frequencies:
        if not np.any(np.isclose(
            frequencies, float(requested), rtol=0.0, atol=1.0e-6
        )):
            raise ValueError(
                f"The response of {_part_words(dataset_id)} has no {requested:.10g} GHz, only "
                f"{', '.join(f'{value:g}' for value in frequencies[:8])}{', ...' if len(frequencies) > 8 else ''} "
                "GHz. Solve it at the body's frequencies."
            )

    normal = unit_vector(
        np.asarray(placement["aperture_normal"], dtype=float),
        "point aperture normal",
    )
    local_x = _canonical_point_roll(
        normal, np.asarray(placement["roll_ref"], dtype=float)
    )
    local_y = np.cross(normal, local_x)
    rotation = np.column_stack((local_x, local_y, normal))
    local_directions = radar_directions @ rotation
    lit, queried_elevation = response_elevations(
        local_directions[:, 2], placement.get("one_sided", True))
    outside = lit & (
        (queried_elevation < elevations[0] - 1.0e-9)
        | (queried_elevation > elevations[-1] + 1.0e-9)
    )
    if np.any(outside):
        if placement.get("stood_up"):           # its file counts from the axis, which points out of the skin
            raise ValueError(
                f"The response of {_part_words(dataset_id)} holds looks up to {90.0 - elevations[0]:g} deg off the "
                f"axis of the part, but the radar also sees it {90.0 - queried_elevation[outside].min():.3g} deg off "
                "the axis. Solve it at azimuths 0 to 180 deg."
            )
        low, high = (f"{value:.3g}" for value in (queried_elevation[outside].min(), queried_elevation[outside].max()))
        raise ValueError(
            f"The response of {_part_words(dataset_id)} holds elevations {elevations[0]:g} to {elevations[-1]:g} "
            f"deg, but the radar also sees this part at {low if low == high else f'{low} to {high}'} "
            "deg above its own horizon. Solve it at elevations "
            f"{'0' if placement.get('one_sided', True) else '-90'} to 90 deg."
        )
    seen = queried_elevation[lit]
    return {
        "requested_look_count": int(len(radar_directions)),
        "illuminated_requested_look_count": int(np.count_nonzero(lit)),
    }, (None if not len(seen) else (float(seen.min()), float(seen.max())))


def point_sampling_advisory(pattern, dataset_id, frequencies, elevation_range, stood_up=False):
    """Warn when a point response is stored too coarsely to interpolate, or None.

    The elevations of a part that was ``stood_up`` are the azimuths in its file.
    """

    from ghost_backend.assembly.fields import SAMPLING_ERROR_LIMIT, point_pattern_sampling

    worst, error = None, -1.0
    for frequency in frequencies:
        found = point_pattern_sampling(pattern, float(frequency), elevation_range)
        total = found["azimuth_error"] + (found["elevation_error"] or 0.0)
        if total > error:
            worst, error, at = found, total, float(frequency)
    if worst is None:
        return None
    label = f"Point response {dataset_id!r}"
    if error <= SAMPLING_ERROR_LIMIT:
        if worst["elevation_error"] is not None:
            return None
        angles = "azimuths" if stood_up else "elevations"
        return (f"{label}: only two {angles} are stored, {worst['elevation_step_deg']:g} deg "
                f"apart, so the field between them is a guess. Store more {angles}.")
    steps = [(worst[axis + "_step_deg"], "azimuth" if stood_up else axis) for axis in ("azimuth", "elevation")
             if (worst[axis + "_error"] or 0.0) > 0.2 * error]
    return _coarse_response_message(label, at, error, steps)


def line_sampling_advisory(dataset_id, reads):
    """Warn when a line response is stored too coarsely to interpolate, or None.

    ``reads`` holds one (coefficients, lowest cut angle, highest cut angle) for
    each requested frequency at which a line using the response is lit.
    """

    from ghost_backend.assembly.fields import SAMPLING_ERROR_LIMIT, line_response_sampling

    found = [(*line_response_sampling(coefficients, angles), float(coefficients.frequency_ghz))
             for coefficients, *angles in reads]
    error, step, at = max(found, default=(0.0, 0.0, 0.0))
    if error <= SAMPLING_ERROR_LIMIT:
        return None
    return _coarse_response_message(f"Line response {dataset_id!r}", at, error, [(step, "cut angle")])


def _coarse_response_message(label, frequency_ghz, error, steps):
    """Say how far off interpolation can be, and which steps would cure it."""

    from ghost_backend.assembly.fields import SAMPLING_ERROR_LIMIT as limit

    stored = " and ".join(f"{step:.3g} deg in {axis}" for step, axis in steps)
    message = (f"{label}: its stored angles are too far apart at {frequency_ghz:g} GHz ({stored}). "
               "Between them the interpolated field can be off by ")
    if error > 0.25:                                # the estimate reads low from here on
        return message + "25% of its peak or more. Solve it again with much smaller steps."
    finer = " and ".join(f"{step * math.sqrt(limit / error):.2g} deg in {axis}"
                         for step, axis in steps)
    return message + (f"about {100 * error:.0f}% of its peak. Steps of about {finer} "
                      f"would keep that near {100 * limit:g}%.")


def _prepared_assembly_workload(
    radar_grid: 'Mapping[str, Any]',
    lines: 'Sequence[Mapping[str, Any]]',
    points: 'Sequence[Mapping[str, Any]]',
    *,
    triangle_count: 'int',
    shadow_enabled: 'bool',
):
    """Count the exact field grid and a conservative shadow-ray upper bound."""

    look_count = (
        len(radar_grid.get("azimuths_deg", ()))
        * len(radar_grid.get("elevations_deg", ()))
    )
    frequency_count = len(radar_grid.get("frequencies_ghz", ()))
    line_piece_count = 0
    line_segment_count = 0
    pieces_exact = True
    for placement in lines:
        segment_count = 1
        segments_counted = False
        try:
            perimeter = np.asarray(placement["perimeter"], dtype=float)
            if perimeter.ndim == 2 and perimeter.shape == (2, 3):
                perimeter = perimeter.reshape(1, 2, 3)
            if perimeter.ndim != 3 or perimeter.shape[1:] != (2, 3):
                raise ValueError
            segment_count = len(perimeter)
            line_segment_count += segment_count
            segments_counted = True
            shadow_points = placement.get("shadow_points")
            if shadow_points is not None:
                line_piece_count += len(shadow_points)
                continue
            maximum_piece_length = float(placement["max_piece_length_m"])
            if not math.isfinite(maximum_piece_length) or maximum_piece_length <= 0.0:
                raise ValueError
            lengths = np.linalg.norm(perimeter[:, 1] - perimeter[:, 0], axis=1)
            if not np.all(np.isfinite(lengths)) or np.any(lengths <= 0.0):
                raise ValueError
            line_piece_count += sum(
                max(1, int(math.ceil(float(length) / maximum_piece_length)))
                for length in lengths
            )
        except (KeyError, TypeError, ValueError, OverflowError):


            pieces_exact = False
            if not segments_counted:
                line_segment_count += segment_count
            line_piece_count += max(1, segment_count)

    return estimate_assembly_workload(
        look_count=look_count,
        frequency_count=frequency_count,
        point_count=len(points),
        line_path_count=len(lines),
        line_segment_count=line_segment_count,
        line_piece_count=line_piece_count,
        mesh_triangle_count=triangle_count,
        shadow_enabled=shadow_enabled,
        quantities_validated=True,
        line_piece_count_exact=pieces_exact,
        mesh_triangle_count_exact=True,
    )


def bor_shadow_triangles(profile, *, max_sag_m, normal_tolerance_deg):
    """Revolve the authoritative profile with an explicit radial sag bound."""
    profile = np.asarray(profile, float)
    if profile.ndim != 2 or profile.shape[1] != 2 or len(profile) < 2 or not np.all(np.isfinite(profile)) or np.any(profile[:, 0] < 0):
        raise ValueError("BoR shadow profile must contain finite nonnegative rho,z vertices.")
    radius = float(np.max(profile[:, 0]))
    if radius <= 0 or max_sag_m <= 0:
        raise ValueError("BoR shadow tessellation needs a positive radius and sag tolerance.")
    step = min(2*math.acos(max(-1., 1.-min(float(max_sag_m)/radius, 1.))), math.radians(float(normal_tolerance_deg)))
    count = max(64, int(math.ceil(2*math.pi/max(step, 1e-12))))
    if 2*(len(profile)-1)*count > 1_000_000:
        raise MemoryError("Auto BoR shadow surface exceeds one million facets at the requested tolerance. Supply a reviewed surface mesh or use a smaller study with justified geometry tolerances.")
    phi = np.arange(count)*(2*math.pi/count)
    ring = np.stack((profile[:, 0, None]*np.cos(phi), profile[:, 0, None]*np.sin(phi), np.broadcast_to(profile[:, 1, None], (len(profile), count))), axis=-1)
    a, b = ring[:-1], ring[1:]
    an, bn = np.roll(a, -1, axis=1), np.roll(b, -1, axis=1)
    triangles = np.stack((np.stack((a, b, bn), axis=-2), np.stack((a, bn, an), axis=-2)), axis=2).reshape(-1, 3, 3)
    valid = np.linalg.norm(np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0]), axis=1) > 0
    return triangles[valid], {"azimuth_sector_count": count, "maximum_radial_sag_m": radius*(1-math.cos(math.pi/count)), "source": "authoritative embedded BoR profile"}


from GRIM_Backend.assembly.calculation.body_axes import (
    MESH_AXES_AZIMUTH_DEG, attitudes_of_parts, counts_as_phi, file_lies_on_its_side, recorded_azimuth,
    rests_on_an_assumption, turn_from_mesh,
)
from GRIM_Backend.assembly.calculation.pieces import active_pieces, bind_pieces, piece_record
from GRIM_Backend.assembly.calculation.preparation import (
    capture_assembly_sources,
    prepare_assembly_placements,
)
from GRIM_Backend.assembly.calculation.response_checks import check_placed_responses
from GRIM_Backend.assembly.calculation.ring_gaps import active_rings, bind_rings, open_ring, ring_record
from GRIM_Backend.po.calculation.mesh_estimate import (
    estimate_is_unchanged, mesh_estimate_record, nose_azimuth_of, what_is_counted,
)


def _normalized_response_settings(settings, *, kind):
    """Validate numeric controls without requiring a particular solver preset."""
    if not isinstance(settings, Mapping):
        raise TypeError(f"{kind}_response_settings must map dataset IDs to settings.")
    defaults = (dict(psi_tm_deg=float(PSI_HH_DEG), psi_te_deg=float(PSI_VV_DEG),
                     grazing_taper_deg=float(GRAZING_TAPER_DEG),
                     slant_correction=False)
                if kind == "line" else dict(one_sided=True))
    result = {}
    for dataset_id, values in settings.items():
        if not isinstance(dataset_id, str) or not isinstance(values, Mapping):
            raise TypeError(f"{kind} response settings need string dataset IDs and setting objects.")
        switches = ("mirror", "flip_drawing" if kind == "line" else "stand_up")
        unknown = set(values) - set(defaults) - set(switches)
        if unknown:
            raise ValueError(f"Unknown {kind} response settings for {dataset_id!r}: {sorted(unknown)}")
        clean = dict(defaults)
        clean.update(values)
        chosen = {key: clean.pop(key, False) for key in switches}
        mirrored = mirror_axis(chosen.pop("mirror"), f"{dataset_id!r}")
        for key, value in chosen.items():
            if not isinstance(value, (bool, np.bool_)):
                raise ValueError(f"{dataset_id!r} {key} must be True or False.")
        if kind == "line":
            if not isinstance(clean["slant_correction"], (bool, np.bool_)):
                raise ValueError(f"{dataset_id!r} slant_correction must be True or False.")
            clean["slant_correction"] = bool(clean["slant_correction"])
            for key, value in clean.items():
                if key == "slant_correction":
                    continue
                if isinstance(value, (bool, np.bool_)):
                    raise ValueError(f"{dataset_id!r} {key} must be finite degrees.")
                try:
                    number = float(value)
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"{dataset_id!r} {key} must be finite degrees.") from exc
                if not math.isfinite(number):
                    raise ValueError(f"{dataset_id!r} {key} must be finite degrees.")
                clean[key] = number
            if clean["grazing_taper_deg"] < 0.0:
                raise ValueError("Line grazing taper must be nonnegative (0 disables it).")
        else:
            if not isinstance(clean["one_sided"], (bool, np.bool_)):
                raise ValueError(f"{dataset_id!r} one_sided must be True or False.")
            clean["one_sided"] = bool(clean["one_sided"])
        clean.update({key: True for key, value in chosen.items() if value})
        if mirrored:
            clean["mirror"] = mirrored
        result[dataset_id] = clean
    return result


def _apply_response_settings(request, placements):
    """Bind effective controls to every calculation and its provenance record."""
    effective = {"line": {}, "point": {}}
    for kind, items, records, configured, defaults in (
        ("line", placements.lines, placements.line_records, request.line_response_settings,
         dict(psi_tm_deg=float(PSI_HH_DEG), psi_te_deg=float(PSI_VV_DEG),
              grazing_taper_deg=float(GRAZING_TAPER_DEG),
              slant_correction=False)),
        ("point", placements.points, placements.point_records, request.point_response_settings,
         dict(one_sided=True)),
    ):
        for placement, record in zip(items, records):
            dataset_id = str(record["dataset_id"])
            controls = dict(defaults, **configured.get(dataset_id, {}))
            # The mirror images are placements of their own by now. Lines are flipped, and parts stood up.
            placement.update({key: value for key, value in controls.items()
                              if key not in ("mirror", "flip_drawing", "stand_up")})
            record["response_settings"] = dict(controls)
            effective[kind][dataset_id] = controls
    return effective


def _requested_azimuth(value):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("The azimuth of the mesh's +y axis must be a number of degrees.")
    angle = float(value)
    if not math.isfinite(angle) or abs(angle) > 360.0:
        raise ValueError("The azimuth of the mesh's +y axis must be between -360 and 360 degrees.")
    return angle


_BASE_FIELD_CONVENTIONS = {
    "phase_reference": "phase origin",
    "amplitude_convention": "amplitude convention",
    "complex_field_domain": "kind of field",
    "angular_coordinate_system": "angle convention",
}


def _unstated_base_metadata(keys, file="The body file", added="the parts are"):
    """What a file leaves unsaid; only its field conventions can matter."""

    messages = []
    # The kind of field settles the amplitude, which Plotting takes out of a file that it changes.
    unsaid = [name for key, name in _BASE_FIELD_CONVENTIONS.items() if key in keys
              and (key != "amplitude_convention" or "complex_field_domain" in keys)]
    if unsaid:
        messages.append(
            f"{file} does not state its {', '.join(unsaid)}. It is used as if it "
            "followed Assembly's own conventions, without conversion. If its solver used "
            f"others, {added} added in the wrong place or with the wrong phase.")
    if any(key not in _BASE_FIELD_CONVENTIONS for key in keys):
        messages.append(RecordNote(
            f"{file} does not state all its units. They are taken as degrees, GHz and dBsm."))
    return messages


def _moved_in_vehicle(moved, attitude):
    """How far Phase Center moved a file of the vehicle, in words.

    ``moved`` is in the axes of the file, whose azimuth 0 need not be the vehicle's x.
    """

    if moved is None:
        return phase_center_words(None)
    turned, _axis = _attitude(attitude["axis_az_deg"], attitude["axis_el_deg"], attitude.get("roll_deg", 0.0))
    return f"{phase_center_words(moved @ turned @ CAD2AXIS)}, in the vehicle's axes"


def _moved_part_notes(sources):
    notes = []
    for source in dict.fromkeys(map(str, sources)):
        if not source.casefold().endswith(".grim"):
            continue
        with np.load(source, allow_pickle=False) as archive:
            moved = phase_center_words(phase_center_move({
                key: archive[key] for key in ("phase_reference", "phase_center_translation_json")
                if key in archive.files}, source)[1])
        if moved:
            notes.append(RecordNote(f"{Path(source).name} was {moved}. Its origin is now there."))
    return notes


def _lying_part_notes(records, settings):
    """Which round parts GHOST solved lying on their side, and whether they are stood up."""

    notes = []
    for dataset_id, source in {str(record["dataset_id"]): str(record["dataset"]) for record in records}.items():
        if source.casefold().endswith(".grim") and file_lies_on_its_side(source):
            stood = settings.get(dataset_id, {}).get("stand_up", False)
            notes.append(RecordNote(f"GHOST solved {Path(source).name} lying on its side. "
                                    f"It is {'stood up' if stood else 'placed that way'}."))
    return notes


def _turned(axis_az_deg):
    turn = turn_from_mesh(axis_az_deg)
    return f"turned by {turn:g} deg from the mesh" if turn else "not turned from the mesh"


def _body_axes_advisories(base_payload, records, label, *, requested, used):
    """Say what the azimuth of the parts rests on when the body file cannot.

    ``requested`` is the entered azimuth of the mesh's +y axis, and ``used`` the one that counts.
    """

    others = sorted({turn_from_mesh(angle) for angle in attitudes_of_parts(records)
                     if not same_body_angle("axis_az_deg", angle, used)})
    if others:
        return [
            f"{label} holds parts that were placed with it turned by {', '.join(f'{turn:g}' for turn in others)} deg "
            f"from the mesh. This build takes it as {_turned(used)}. Enter the same turn for the body, unless the "
            "azimuths of the file were changed since."]
    recorded = recorded_azimuth(base_payload)
    if requested is not None:
        if recorded is None:
            return [RecordNote(f"{label} is taken as {_turned(used)}, as entered.")] if turn_from_mesh(used) else []
        return [] if same_body_angle("axis_az_deg", recorded, used) else [
            f"{label} says that it is {_turned(recorded)}, but it was entered as {_turned(used)}. "
            "Leave the entry blank to go by the file."]
    same = (f"{label} is taken to have the same axes as the mesh: azimuth 0 is +x and 90 is +y. "
            "If its model was turned before it was solved, enter the turn under the body's More options.")
    if counts_as_phi(base_payload):
        return [RecordNote(same)]
    return [
        f"{same} The file does not say how it counts azimuth. Enter 0 to confirm this, or -90 if its azimuth 0 "
        "is at +y."]


def prepare_feature_assembly(
    request: 'FeatureAssemblyRequest',
    *,
    cancel_check: 'Optional[Callable[[], bool]]' = None,
    progress_callback: 'Optional[Callable[[int, int, str], None]]' = None,
) -> 'FeatureAssemblyPlan':
    """Resolve, validate, and prepare one feature-assembly request."""

    request = replace(request,
        line_response_settings=_normalized_response_settings(request.line_response_settings, kind="line"),
        point_response_settings=_normalized_response_settings(request.point_response_settings, kind="point"))
    sources = capture_assembly_sources(request, cancel_check=cancel_check, progress_callback=progress_callback)
    rings_selected, pieces_selected = active_rings(request), active_pieces(request)

    with np.load(str(sources.base), allow_pickle=False) as archive:
        capacity_grid = {
            "frequencies_ghz": archive["frequencies"],
            "azimuths_deg": archive["azimuths"],
            "elevations_deg": archive["elevations"],
        }
    preflight_feature_assembly_capacity(str(sources.base), str(sources.output), radar_grid=capacity_grid)
    base_payload = _load_grim(str(sources.base))
    existing_feature_records = _decoded_feature_provenance(
        base_payload, sources.base.name
    )
    validated_base_payload = _validate_declared_coherent_base(base_payload, str(sources.base))
    body_channels, body_order = _canonical_3d_channel_indices(
        validated_base_payload["polarizations"],
        str(sources.base),
        cross_pol=bool(sources.active_features),
    )
    coherent_base_missing_metadata = tuple(
        validated_base_payload.get(_LEGACY_BASE_ASSUMPTIONS_KEY, ())
    )

    embedded_grid = load_body_requested_radar_grid(str(sources.base))
    nose_azimuth = _requested_azimuth(request.nose_azimuth_deg)
    pre_validation_warnings: 'list[str]' = []
    if declares_v_up_basis(base_payload, sources.base.name):
        pre_validation_warnings.append(
            RecordNote(polarization_conversion_note(sources.base.name)))
    opposite_bases = two_bases_note(base_payload, sources.base.name)
    if opposite_bases:
        pre_validation_warnings.append(opposite_bases)
    if (rings_selected or pieces_selected) and "VH" not in body_channels:
        pre_validation_warnings.append(RecordNote(
            f"{sources.base.name} holds VV and HH only, so the "
            f"{'gaps' if rings_selected else 'parts'}' cross-pol is not in "
            "the saved vehicle. The parts-only file keeps it."))
    body_move = phase_center_move(base_payload, sources.base.name)[1]
    body_moved = bool(phase_center_words(body_move))
    if body_moved and rings_selected:
        raise ValueError(
            f"{sources.base.name} was moved with Phase Center, but a gap around the body stays where it was solved. "
            "Choose the body's file from before the move, and move the finished vehicle instead.")
    surface_geometry_contract: 'dict[str, Any]' = {
        "schema": "ghost.assembly-surface-geometry-binding.v1",
        "status": "not_applicable_embedded_bor",
    }
    profile: 'Optional[np.ndarray]' = None
    estimate = mesh_estimate_record(base_payload)
    file_azimuth = recorded_azimuth(base_payload)
    if embedded_grid is not None:
        profile = load_body_profile_grim(
            str(sources.base), require_feature_surface=bool(sources.active_features))
        grid = dict(embedded_grid)
        if nose_azimuth is not None and not same_body_angle(
            "axis_az_deg", nose_azimuth, grid["axis_az_deg"]
        ):
            raise ValueError(
                f"{sources.base.name} records how it lies on the mesh, and it is not {_turned(nose_azimuth)}. "
                "Leave the body's turn from the mesh blank."
            )
        base_grid_contract = {
            "schema": "ghost.assembly-base-grid-contract.v1",
            "status": "embedded_body_model",
            "angular_contract": ASSEMBLY_RADAR_ANGULAR_CONTRACT,
            "legacy_missing_metadata": [],
        }
    else:
        external_attitude = {
            "axis_az_deg": (
                nose_azimuth if nose_azimuth is not None
                else file_azimuth if file_azimuth is not None else MESH_AXES_AZIMUTH_DEG
            ),
            "axis_el_deg": float(AXIS_EL_DEG),
            "roll_deg": float(ROLL_DEG),
        }
        grid = {
            "frequencies_ghz": np.asarray(
                base_payload["frequencies"], dtype=float
            ),
            "azimuths_deg": np.asarray(base_payload["azimuths"], dtype=float),
            "elevations_deg": np.asarray(
                base_payload["elevations"], dtype=float
            ),
            **external_attitude,
        }
    estimate_unchanged = estimate is not None and estimate_is_unchanged(
        base_payload, estimate, sources.base.name)
    if estimate is not None:
        pre_validation_warnings.append(RecordNote(
            f"The body response is a physical-optics estimate from the mesh {estimate.get('mesh')}, "
            f"not a full-wave result: {what_is_counted(estimate)}. The vehicle is an estimate too."))
    if estimate_unchanged and nose_azimuth is not None and not same_body_angle(
            "axis_az_deg", nose_azimuth, nose_azimuth_of(base_payload)):
        raise ValueError(
            f"{sources.base.name} records how it lies on the mesh, and it is not {_turned(nose_azimuth)}. "
            "Leave the body's turn from the mesh blank.")
    if body_moved:
        pre_validation_warnings.append(
            f"{sources.base.name} was {_moved_in_vehicle(body_move, grid)}. The mesh and the parts must have "
            "their origin there too.")
    nose_azimuth_source = (
        "body file" if embedded_grid is not None or estimate_unchanged
        else "stated" if nose_azimuth is not None
        else "assumed" if file_azimuth is None or rests_on_an_assumption(base_payload) else "body file"
    )
    if embedded_grid is None:
        base_grid_contract = validate_assembly_base_grid_metadata(
            base_payload,
            grid,
            str(sources.base),
        )

    for request_key, grid_key in (("study_frequencies_ghz", "frequencies_ghz"),
                                  ("study_azimuths_deg", "azimuths_deg"),
                                  ("study_elevations_deg", "elevations_deg")):
        selected = getattr(request, request_key)
        if selected is not None:
            grid[grid_key] = selected


    _subset_payload, grid = exact_assembly_subset({key: base_payload[key] for key in ("frequencies", "azimuths", "elevations")}, grid)
    del _subset_payload

    estimated_from_this_mesh = False
    if estimate is not None and sources.surface_path is not None:
        estimated_from_this_mesh = (
            estimate.get("mesh_sha256") == sources.prepared_source_sha256[str(sources.surface_path)])
        if not estimated_from_this_mesh:
            pre_validation_warnings.append(
                f"The body response was estimated from another mesh ({estimate.get('mesh')}) than "
                f"{Path(sources.surface_path).name}. Parts are placed on the chosen mesh. Choose "
                "the mesh of the estimate, or solve the body again in the PO Solver tab.")
        elif sources.surface_scale != scale_for(estimate["mesh_units"]):
            raise ValueError(
                f"The body was estimated with its mesh in {estimate['mesh_units']}, but the mesh "
                f"units are now {request.surface_units}. Use the same units, or solve the "
                "body again in the PO Solver tab.")
        elif body_moved:
            raise ValueError(
                f"{sources.base.name} was moved with Phase Center, but its mesh was not, so parts would be out of "
                "place. Choose the file from before the move.")

    placements = prepare_assembly_placements(
        request, sources, embedded_grid=embedded_grid, grid=grid, profile=profile,
        pre_validation_warnings=pre_validation_warnings, surface_geometry_contract=surface_geometry_contract,
        cancel_check=cancel_check, progress_callback=progress_callback,
    )
    response_settings = _apply_response_settings(request, placements)

    bound_rings = bind_rings(request, grid)
    ring_records = []
    for ring in bound_rings:
        for source in ring.paths:
            digest = sha256_file(source)
            sources.prepared_source_sha256[source] = digest
            sources.prepared_input_sources[f"gap {Path(source).name}"] = {
                "path": source, "sha256": digest}
        ring_records.append(ring_record(ring, sources.prepared_source_sha256))
        if placements.surface is None and profile is None:
            pre_validation_warnings.append(
                f"No surface mesh is chosen, so it was not checked that gap {ring.name!r} lies on "
                "the body's skin.")
            continue
        pre_validation_warnings.extend(ring.on_body(
            (lambda points: placements.surface.nearest(points)[0]) if placements.surface is not None
            else lambda points: surface_of_revolution_distance(profile, points),
            placements.skin_limit, solved_with_this_shape=estimated_from_this_mesh or profile is not None))
    bound_pieces = bind_pieces(request, grid)
    piece_records = []
    if bound_pieces:
        at_these_looks, _ = exact_assembly_subset(
            {key: validated_base_payload[key] for key in ("azimuths", "elevations", "frequencies", "_amp")}, grid)

        def body_samples(frequency):
            layer = int(np.argmin(np.abs(np.asarray(at_these_looks["frequencies"], float) - frequency)))
            return np.asarray(at_these_looks["_amp"], complex)[:, :, layer][..., body_order].reshape(-1, len(body_order))
    for piece in bound_pieces:
        digest = sha256_file(piece.path)
        sources.prepared_source_sha256[piece.path] = digest
        sources.prepared_input_sources[f"part {piece.file}"] = {"path": piece.path, "sha256": digest}
        piece_records.append(piece_record(piece, sources.prepared_source_sha256))
        pre_validation_warnings.extend(piece.advisories(
            body_samples, body_channels, RecordNote, body_known=nose_azimuth_source == "body file"))
        pre_validation_warnings.extend(_unstated_base_metadata(piece.unsaid, piece.file, f"{piece.name} is"))
        if phase_center_words(piece.moved_m):
            pre_validation_warnings.append(RecordNote(
                f"{piece.file} was {_moved_in_vehicle(piece.moved_m, {**grid, **piece.used_attitude})}. "
                "Its origin is now there."))
    pre_validation_warnings.extend(_moved_part_notes(
        record["dataset"] for record in placements.line_records + placements.point_records))
    pre_validation_warnings.extend(_lying_part_notes(placements.point_records, request.point_response_settings))

    if embedded_grid is None and (placements.lines or placements.points):
        placements.surface_geometry_contract = {
            "schema": SURFACE_BINDING_SCHEMA,
            "status": "taken_to_share_units_axes_and_origin",
            "surface_mesh": str(sources.surface_path),
        }

    response_warnings = check_placed_responses(
        line_placements=placements.lines,
        line_records=placements.line_records,
        point_placements=placements.points,
        point_records=placements.point_records,
        radar_grid=grid,
        cancel_check=cancel_check,
    )
    # It does not matter to a part that stays where it was solved and counts azimuth as the body does.
    if nose_azimuth_source != "body file" and (sources.active_features or rings_selected or any(
            piece.attitude is not None or piece.counts_as_phi != counts_as_phi(base_payload)
            for piece in bound_pieces)):
        pre_validation_warnings.extend(_body_axes_advisories(
            base_payload, existing_feature_records, sources.base.name,
            requested=nose_azimuth, used=float(grid["axis_az_deg"]),
        ))
    validation_warnings = pre_validation_warnings + response_warnings
    validation_warnings.extend(assembly_sampling_warnings(grid, placements.lines, placements.points))
    if progress_callback is not None:
        progress_callback(88, 100, "Checking the surface mesh")
    validation_warnings.extend(_unstated_base_metadata(
        (*coherent_base_missing_metadata, *base_grid_contract.get("legacy_missing_metadata", ()))))
    if placements.mesh_topology_report is not None:
        # The report describes the mesh as it is used, after pieces of it were turned.
        turned = 0 if placements.surface is None else placements.surface.turned_count
        if turned:
            validation_warnings.append(RecordNote(
                f"{turned:,} of the {placements.mesh_topology_report.triangle_count:,} triangles of "
                "the surface mesh faced inward. They were turned, so that its outer side counts."))
        validation_warnings.extend(
            placements.mesh_topology_report.messages(
                shadow_requested=bool(request.shadow),
            )
        )

    normal_fn = (
        placements.surface.normal
        if placements.surface is not None
        else (surface_of_revolution_normal(profile) if profile is not None else None)
    )
    occluder = None
    maximum_shadow_registration_offset = 0.0
    if request.shadow and sources.active_features and placements.surface is not None:
        occluder = Occluder(placements.surface.triangles, bias=request.shadow_bias_m)
        maximum_shadow_registration_offset = max(
            [float(record.get("max_skin_offset_m", 0.0)) for record in placements.line_records]
            + [float(record.get("skin_offset_m", 0.0)) for record in placements.point_records]
            + [0.0]
        )
        if (
            occluder.median_edge > 0.0
            and occluder.bias > 0.05 * occluder.median_edge
        ):
            validation_warnings.append(
                "Body-shadow bias exceeds 5% of the median mesh edge. It may "
                "skip a real nearby blocker; refine/register the mesh and use "
                "the smallest supported bias."
            )
    assembly_workload = _prepared_assembly_workload(
        grid,
        placements.lines,
        placements.points,
        triangle_count=(0 if placements.surface is None else len(placements.surface.triangles)),
        shadow_enabled=bool(request.shadow),
    )
    workload_warning = workload_review_warning(assembly_workload)
    if workload_warning is not None:
        validation_warnings.append(workload_warning)

    requirements = FeatureDatasetRequirements(
        point_dataset_ids=tuple(dict.fromkeys(
            str(record["dataset_id"]) for record in placements.point_records
        )),
        line_dataset_ids=tuple(dict.fromkeys(
            str(record["dataset_id"]) for record in placements.line_records
        )),
        point_placement_count=len(placements.point_records),
        line_path_count=len(placements.line_records),
        line_segment_count=sum(
            int(record["segment_count"]) for record in placements.line_records
        ),
        point_instances=tuple(
            (str(record["placement_id"]), str(record["dataset_id"]))
            for record in placements.point_records
        ),
        line_instances=tuple(
            (
                str(record["line_id"]),
                str(record["dataset_id"]),
                int(record["segment_count"]),
            )
            for record in placements.line_records
        ),
    )
    preview = FeaturePreviewGeometry(
        surface_triangles_cad_m=(
            None
            if placements.surface_triangles_cad_m is None
            else np.asarray(placements.surface_triangles_cad_m, dtype=float)
        ),
        body_profile_rho_z_m=(
            None
            if profile is None
            else np.array(profile, dtype=float, copy=True)
        ),
        point_locations_cad_m={
            dataset_id: np.asarray(locations, dtype=float).reshape(-1, 3)
            for dataset_id, locations in placements.point_preview_lists.items()
        },
        line_paths_cad_m={
            dataset_id: {
                line_id: np.array(path, dtype=float, copy=True)
                for line_id, path in paths.items()
            }
            for dataset_id, paths in placements.line_preview_paths.items()
        },
        point_normals_cad={
            dataset_id: np.asarray(vectors, dtype=float).reshape(-1, 3)
            for dataset_id, vectors in placements.point_preview_normals.items()
        },
        point_roll_references_cad={
            dataset_id: np.asarray(vectors, dtype=float).reshape(-1, 3)
            for dataset_id, vectors in placements.point_preview_roll_references.items()
        },
        line_endpoint_normals_cad={
            dataset_id: {
                line_id: np.array(vectors, dtype=float, copy=True)
                for line_id, vectors in groups.items()
            }
            for dataset_id, groups in placements.line_preview_endpoint_normals.items()
        },
        point_placement_ids={
            dataset_id: tuple(placement_ids)
            for dataset_id, placement_ids in placements.point_preview_ids.items()
        },
        ring_paths_cad_m={ring.name: ring.rings_cad_m() for ring in bound_rings},
    )
    provenance = {
        "request_schema": FEATURE_ASSEMBLY_REQUEST_SCHEMA,
        "study_grid": {key: np.asarray(grid[key]).tolist() for key in ("frequencies_ghz", "azimuths_deg", "elevations_deg")},
        "coordinate_units": request.coordinate_units,
        "surface_mesh": None if sources.surface_path is None else str(sources.surface_path),
        "surface_units": (
            None if sources.surface_path is None else request.surface_units
        ),
        "nose_azimuth_source": nose_azimuth_source,
        "body_counts_as_phi": counts_as_phi(base_payload),
        "surface_normals_flipped": bool(request.flip_surface_normals),
        "surface_triangles_turned_outward": (
            0 if placements.surface is None else placements.surface.turned_count),
        "surface_mesh_topology": (
            None
            if placements.mesh_topology_report is None
            else placements.mesh_topology_report.as_dict()
        ),
        "shadow": bool(request.shadow),
        "shadow_bias_m": (
            None if occluder is None else float(occluder.bias)
        ),
        "shadow_visibility_origin": (
            None
            if occluder is None
            else "points: nearest validated point on the selected body surface; "
                 "lines: each piece shifted along its normal until it just clears "
                 "that surface; authored CSV coordinates remain the coherent "
                 "phase locations"
        ),
        "maximum_shadow_registration_offset_m": (
            None
            if occluder is None
            else float(maximum_shadow_registration_offset)
        ),
        "surface_geometry_binding": placements.surface_geometry_contract,
        "enabled_selection": {
            "point_placement_ids": [
                str(record["placement_id"]) for record in placements.point_records
            ],
            "line_ids": [str(record["line_id"]) for record in placements.line_records],
        },
        "line_response_settings": response_settings["line"],
        "point_response_settings": response_settings["point"],
        "line_phase_mapping_deg": (
            dict(TM=next(iter(response_settings["line"].values()))["psi_tm_deg"],
                 TE=next(iter(response_settings["line"].values()))["psi_te_deg"])
            if response_settings["line"] and len({(s["psi_tm_deg"], s["psi_te_deg"])
                for s in response_settings["line"].values()}) == 1
            else (None if response_settings["line"] else dict(TM=float(PSI_HH_DEG), TE=float(PSI_VV_DEG)))
        ),
        "line_grazing_taper_deg": (
            next(iter(response_settings["line"].values()))["grazing_taper_deg"]
            if response_settings["line"] and len({s["grazing_taper_deg"]
                for s in response_settings["line"].values()}) == 1
            else (None if response_settings["line"] else float(GRAZING_TAPER_DEG))
        ),
        "assembly_workload_preflight": assembly_workload.as_dict(),
        "base_grid_contract": base_grid_contract,
        "base_metadata_advisories": json.loads(str(validated_base_payload.get("metadata_advisories_json", "[]"))),
        "feature_field_assumptions": "Selected point/line datasets are installed-minus-clean local fields in the documented placement frames. No conversion is inferred from optional solver annotations.",
        "validation_warnings": [str(text) for text in validation_warnings],
        "model_scope": {
            "body_feature_mutual_coupling": False,
            "multiple_scattering": False,
            "line_mapping_validation_scope": "per-response engineer selection",
            "point_pattern_semantics": (
                "installed-feature-minus-clean-skin local complex Jones field"
            ),
        },
        "prepared_input_sources": {
            role: dict(source)
            for role, source in sources.prepared_input_sources.items()
        },
        "placements": placements.line_records + placements.point_records,
        **({"rings": ring_records} if ring_records else {}),
        **({"pieces": piece_records} if piece_records else {}),
    }
    for record in placements.line_records + placements.point_records:
        source = str(resolve_path(record["dataset"], base_dir=request.base_dir))
        digest = str(record["dataset_sha256"])
        previous = sources.prepared_source_sha256.get(source)
        if previous is not None and previous != digest:
            raise ValueError(
                f"Prepared response source has conflicting hashes: {source}."
            )
        sources.prepared_source_sha256[source] = digest


    for source, expected in sources.prepared_source_sha256.items():
        if cancel_check is not None and cancel_check():
            raise InterruptedError("Feature placement validation canceled.")
        try:
            actual = sha256_file(source)
        except OSError as exc:
            raise RuntimeError(
                "Feature-assembly source became unavailable during "
                f"preparation: {source}. Revalidate the assembly."
            ) from exc
        if actual != expected:
            raise RuntimeError(
                "Feature-assembly source changed during preparation: "
                f"{source}. Revalidate the assembly."
            )
    if sources.prepared_output_absent:
        if sources.output.exists():
            raise RuntimeError(
                f"Assembly output was created during validation: {sources.output}. "
                "Review the current destination and validate again."
            )
    elif (
        not sources.output.is_file()
        or sha256_file(str(sources.output)) != sources.prepared_output_sha256
    ):
        raise RuntimeError(
            f"Assembly output changed during validation: {sources.output}. Review "
            "the newer destination and validate again."
        )
    if sources.prepared_features_only_output_absent:
        if sources.features_only_output.exists():
            raise RuntimeError(
                "Feature-only Assembly output was created during validation: "
                f"{sources.features_only_output}. Review the current destination and "
                "validate again."
            )
    elif (
        not sources.features_only_output.is_file()
        or sha256_file(str(sources.features_only_output))
        != sources.prepared_features_only_output_sha256
    ):
        raise RuntimeError(
            "Feature-only Assembly output changed during validation: "
            f"{sources.features_only_output}. Review the newer destination and "
            "validate again."
        )
    if progress_callback is not None:
        progress_callback(100, 100, "Placement validation complete")
    plan = FeatureAssemblyPlan(
        request=request,
        base_path=sources.base,
        output_path=sources.output,
        radar_grid=grid,
        surface_path=sources.surface_path,
        surface=placements.surface,
        surface_normal_fn=normal_fn,
        occluder=occluder,
        line_placements=placements.lines,
        point_placements=placements.points,
        line_records=placements.line_records,
        point_records=placements.point_records,
        dataset_requirements=requirements,
        preview_geometry=preview,
        skin_limit_m=float(placements.skin_limit),
        highest_frequency_wavelength_m=float(placements.wavelength),
        feature_provenance=provenance,
        validation_warnings=tuple(str(text) for text in validation_warnings),
        record_notes=tuple(
            str(text) for text in validation_warnings if isinstance(text, RecordNote)),
        prepared_source_sha256=sources.prepared_source_sha256,
        prepared_output_sha256=sources.prepared_output_sha256,
        prepared_output_absent=bool(sources.prepared_output_absent),
        prepared_features_only_output_sha256=(
            sources.prepared_features_only_output_sha256
        ),
        prepared_features_only_output_absent=bool(
            sources.prepared_features_only_output_absent
        ),
    )
    object.__setattr__(
        plan, "prepared_plan_sha256", feature_assembly_plan_sha256(plan)
    )
    return plan


def _execution_plan_snapshot(plan: 'FeatureAssemblyPlan') -> 'FeatureAssemblyPlan':
    """Copy every mutable execution input away from caller-owned containers.

    The snapshot is hashed *after* copying. A concurrent mutation during the
    copy therefore either changes the hash and fails closed or occurs after its
    value has already been isolated. Progress callbacks never receive this
    private snapshot, so they cannot alter validated physics mid-build.
    """

    def frozen_array(value: 'Any') -> 'np.ndarray':
        result = np.array(value, copy=True)
        result.setflags(write=False)
        return result

    pattern_copies: 'dict[int, Any]' = {}

    def copied_pattern(pattern: 'Any') -> 'Any':
        if not isinstance(pattern, PreparedPointPattern):
            return copy.deepcopy(pattern)
        identity = id(pattern)
        existing = pattern_copies.get(identity)
        if existing is not None:
            return existing
        frozen = PreparedPointPattern(
            frozen_array(pattern.azimuths),
            frozen_array(pattern.elevations),
            frozen_array(pattern.frequencies),
            frozen_array(pattern.amplitude),
            dict(pattern.channel_indices),
            None if pattern.flat_skin is None else frozen_array(pattern.flat_skin),
        )
        pattern_copies[identity] = frozen
        return frozen

    def placement_copy(placement: 'Mapping[str, Any]') -> 'dict[str, Any]':
        result = {}
        for key, value in placement.items():
            if isinstance(value, np.ndarray):
                result[key] = frozen_array(value)
            elif key == "pattern":


                result[key] = copied_pattern(value)
            else:
                result[key] = copy.deepcopy(value)
        return result

    radar_grid = {
        key: (frozen_array(value) if isinstance(value, np.ndarray) else copy.deepcopy(value))
        for key, value in plan.radar_grid.items()
    }
    request = replace(
        plan.request,
        point_datasets=dict(plan.request.point_datasets),
        line_datasets=dict(plan.request.line_datasets),
        line_response_settings=copy.deepcopy(plan.request.line_response_settings),
        point_response_settings=copy.deepcopy(plan.request.point_response_settings),
        rings=copy.deepcopy(plan.request.rings),
        pieces=copy.deepcopy(plan.request.pieces),
    )
    occluder = (
        None
        if plan.occluder is None
        else plan.occluder.execution_snapshot()
    )
    return replace(
        plan,
        request=request,
        radar_grid=radar_grid,
        line_placements=[placement_copy(value) for value in plan.line_placements],
        point_placements=[placement_copy(value) for value in plan.point_placements],
        line_records=copy.deepcopy(plan.line_records),
        point_records=copy.deepcopy(plan.point_records),
        feature_provenance=copy.deepcopy(plan.feature_provenance),
        occluder=occluder,
        prepared_source_sha256=dict(plan.prepared_source_sha256),
        validation_warnings=tuple(plan.validation_warnings),
    )


def retarget_feature_assembly(plan, output_grim, *, cancel_check=None):
    """Reuse validated physics, sealing fresh publication guards for a new path.

    Source hashes are retained and verified by execution. This never refreshes
    the guards of an unchanged destination, which could hide an output race.
    """
    if cancel_check is not None and cancel_check():
        raise InterruptedError("Feature assembly canceled.")
    if not plan.prepared_plan_sha256 or feature_assembly_plan_sha256(plan) != plan.prepared_plan_sha256:
        raise ValueError("Prepared Assembly plan changed; validate it again.")
    output = _canonical_grim_output_path(output_grim, base_dir=plan.request.base_dir)
    if output == plan.output_path:
        return plan
    request = replace(plan.request, output_grim=str(output))
    _reject_output_aliases(request, base=plan.base_path, output=output)
    targets = (output, Path(feature_only_output_path(str(output))))
    guards = []
    for target in targets:
        if target.exists() and not target.is_file():
            raise ValueError(f"Assembly output exists but is not a file: {target}")
        for source in plan.prepared_source_sha256:
            path = Path(source)
            if target.resolve() == path.resolve() or (target.exists() and path.exists() and os.path.samefile(target, path)):
                raise ValueError(f"Assembly output aliases an input: {target}")
        absent = not target.is_file()
        guards.append((absent, None if absent else sha256_file(str(target))))
    updated = replace(plan, request=request, output_path=output,
                      prepared_output_absent=guards[0][0], prepared_output_sha256=guards[0][1],
                      prepared_features_only_output_absent=guards[1][0],
                      prepared_features_only_output_sha256=guards[1][1], prepared_plan_sha256="")
    return replace(updated, prepared_plan_sha256=feature_assembly_plan_sha256(updated))


def execute_feature_assembly(
    plan: 'FeatureAssemblyPlan', *,
    acknowledged_plan_sha256: 'Optional[str]' = None,
    cancel_check: 'Optional[Callable[[], bool]]' = None,
    progress_callback: 'Optional[Callable[[int, int, str], None]]' = None,
) -> 'str':
    """Coherently execute a prepared plan using the authoritative physics API."""

    if not isinstance(plan, FeatureAssemblyPlan):
        raise TypeError("plan must be a FeatureAssemblyPlan.")
    if cancel_check is not None and cancel_check():
        raise InterruptedError("Feature assembly canceled; existing output kept.")


    _reject_output_aliases(
        plan.request,
        base=plan.base_path,
        output=plan.output_path,
    )
    if not plan.prepared_plan_sha256:
        raise RuntimeError(
            "Feature Assembly plan predates the sealed validation contract; "
            "validate the placement configuration again before building."
        )
    if warnings_require_workload_acknowledgment(plan.validation_warnings):
        acknowledgment = str(acknowledged_plan_sha256 or "").strip().lower()
        expected = str(plan.prepared_plan_sha256).strip().lower()
        if acknowledgment != expected:
            raise RuntimeError(
                "Assembly workload review was not acknowledged. Review the "
                "operation counts in validation_warnings, then pass this exact "
                "sealed plan digest as acknowledged_plan_sha256: "
                f"{expected}. Output was not published."
            )
    capacity_estimate = preflight_feature_assembly_capacity(
        str(plan.base_path),
        str(plan.output_path),
        radar_grid=plan.radar_grid,
        placements=plan.line_placements,
        points=plan.point_placements,
        occluder=plan.occluder,
    )
    execution_plan = _execution_plan_snapshot(plan)
    actual_plan_sha256 = feature_assembly_plan_sha256(execution_plan)
    if actual_plan_sha256 != plan.prepared_plan_sha256:
        raise RuntimeError(
            "Feature Assembly plan changed after validation. Output was not "
            "published; validate the current placement configuration again."
        )
    return add_features_to_monostatic_grim(
        str(execution_plan.base_path),
        str(execution_plan.output_path),
        placements=execution_plan.line_placements,
        points=execution_plan.point_placements,
        rings=bind_rings(execution_plan.request, execution_plan.radar_grid),
        pieces=bind_pieces(execution_plan.request, execution_plan.radar_grid),
        radar_grid=execution_plan.radar_grid,
        surface_normal_fn=execution_plan.surface_normal_fn,
        occluder=execution_plan.occluder,
        psi_tm_deg=PSI_HH_DEG,
        psi_te_deg=PSI_VV_DEG,
        declared_coherent_base=True,
        feature_provenance=execution_plan.feature_provenance,
        history=str(execution_plan.request.history),
        expected_source_sha256=execution_plan.prepared_source_sha256,
        expected_output_sha256=execution_plan.prepared_output_sha256,
        expect_output_absent=execution_plan.prepared_output_absent,
        expected_features_only_output_sha256=(
            execution_plan.prepared_features_only_output_sha256
        ),
        expect_features_only_output_absent=(
            execution_plan.prepared_features_only_output_absent
        ),
        cancel_check=cancel_check,
        progress_callback=progress_callback,
        _capacity_estimate=capacity_estimate,
    )


def run_feature_assembly(
    request: 'FeatureAssemblyRequest', *,
    acknowledged_plan_sha256: 'Optional[str]' = None,
    cancel_check: 'Optional[Callable[[], bool]]' = None,
    progress_callback: 'Optional[Callable[[int, int, str], None]]' = None,
) -> 'str':
    """Prepare and execute one coherent feature assembly.

    Preparation occupies the first quarter of the public progress range and
    numerical execution/publication occupies the remainder.  This keeps a
    single GUI/headless callback monotone instead of resetting from 100 back
    to zero between the two phases.
    """

    def mapped_progress(start: 'int', span: 'int'):
        if progress_callback is None:
            return None

        def report(done: 'int', total: 'int', message: 'str') -> 'None':
            fraction = max(0.0, min(1.0, float(done) / max(1, int(total))))
            progress_callback(
                int(round(start + span * fraction)), 100, str(message)
            )

        return report

    plan = prepare_feature_assembly(
        request,
        cancel_check=cancel_check,
        progress_callback=mapped_progress(0, 25),
    )
    execute_kwargs = {
        "cancel_check": cancel_check,
        "progress_callback": mapped_progress(25, 75),
    }
    if acknowledged_plan_sha256 is not None:
        execute_kwargs["acknowledged_plan_sha256"] = (
            acknowledged_plan_sha256
        )
    return execute_feature_assembly(plan, **execute_kwargs)


__all__ = [
    "DECLARED_FEATURE_DELTA_RESPONSE_SCHEMA",
    "FEATURE_ASSEMBLY_REQUEST_SCHEMA",
    "LINE_CSV_COLUMNS",
    "LINE_PLACEMENT_SCHEMA",
    "POINT_CSV_COLUMNS",
    "POINT_PLACEMENT_SCHEMA",
    "SURFACE_BINDING_SCHEMA",
    "FeatureAssemblyPlan",
    "FeatureAssemblyRequest",
    "FeatureDatasetRequirements",
    "FeatureInputPreview",
    "FeaturePreviewGeometry",
    "compute_skin_limit",
    "discover_feature_dataset_ids",
    "execute_feature_assembly",
    "feature_assembly_plan_sha256",
    "feature_only_output_path",
    "prepare_feature_input_preview",
    "prepare_feature_assembly",
    "prepare_line_placements",
    "prepare_point_placements",
    "read_line_placement_csv",
    "read_point_placement_csv",
    "resolve_path",
    "run_feature_assembly",
    "retarget_feature_assembly",
    "unit_vector",
    "validate_declared_feature_delta_response",
    "validate_normal_tolerance",
]
