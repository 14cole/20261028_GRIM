"""Family-first vehicle authoring, backed by the existing strict CSV workflow.

Edits are staged in a new managed file and parsed before the live form changes.
Imported placements are source documents and are never modified by these actions.
"""
from __future__ import annotations

import copy
import csv
from dataclasses import dataclass, replace
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import re
import shutil
import tempfile
import uuid

import numpy as np

from .model import (
    FeatureAssemblyFormModel, LINE_PLACEMENT_COLUMNS, POINT_PLACEMENT_COLUMNS,
    UNIT_SCALE_M, _resolved_user_path, coerce_feature_workflow,
)
from .gaps import highest_frequency_ghz, normalize_rings, response_traits, ring_problem, subtract_gap
from .feature_composer import feature_identifier
from .line_points import (
    Skin, check_lines, fitting_units, lay_line, line_rows, placed_offsets, read_lines,
)
from .pieces import normalize_pieces, piece_name, piece_problem
from .vehicle_ui import _same_file, _short_list, part_label

MAX_AUTHORED_ROWS = 10_000
MAX_SOURCE_BYTES = 16 * 1024 * 1024


def _kind(kind):
    if kind not in ("point", "line"):
        raise ValueError("Feature kind must be point or line.")
    return kind


def _unique_name(name, used):
    stem = re.sub(r"[^\w-]+", "_", str(name).strip()).strip("_") or "feature"
    candidate, suffix = stem, 2
    while candidate in used:
        candidate, suffix = f"{stem}_{suffix}", suffix + 1
    return candidate


def free_name(name, records):
    """The name itself, or with a number after it if one of the records has it."""

    used, unique, number = {record["name"].casefold() for record in records}, name, 2
    while unique.casefold() in used:
        unique, number = f"{name} {number}", number + 1
    return unique


def _read_rows(values, kind):
    raw = getattr(values, f"{kind}_locations_csv")
    if not raw:
        return []
    source = _resolved_user_path(raw, base_dir=values.base_dir)
    if source.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError("The placement editor supports files up to 16 MiB.")
    columns = POINT_PLACEMENT_COLUMNS if kind == "point" else LINE_PLACEMENT_COLUMNS
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        if tuple(next(reader, ())) != columns:
            raise ValueError(f"The {kind} placement CSV has an unsupported header.")
        rows = list(reader)
    if any(len(row) != len(columns) for row in rows):
        raise ValueError(f"The {kind} placement CSV contains an incomplete row.")
    if len(rows) > MAX_AUTHORED_ROWS:
        raise ValueError("The placement editor supports at most 10,000 rows.")
    return rows


@dataclass(frozen=True)
class VehicleFeatureEdit:
    model: FeatureAssemblyFormModel
    dataset_id: str
    created_path: Path | None
    instance_count: int


def _stage_rows(values, kind, rows, *, directory, service, dataset_id, instance_count):
    """Create and validate a candidate without touching the supplied values."""
    created = None
    candidate = FeatureAssemblyFormModel(copy.deepcopy(values))
    try:
        if rows:
            if len(rows) > MAX_AUTHORED_ROWS:
                raise ValueError("This addition exceeds the 10,000-row placement editor limit.")
            directory = Path(directory)
            directory.mkdir(parents=True, exist_ok=True)
            columns = POINT_PLACEMENT_COLUMNS if kind == "point" else LINE_PLACEMENT_COLUMNS
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                    prefix=f"vehicle_{kind}_", suffix=".csv", dir=directory,
                    delete=False) as stream:
                created = Path(stream.name)
                writer = csv.writer(stream)
                writer.writerow(columns)
                writer.writerows(rows)
                stream.flush()
                os.fsync(stream.fileno())
            setattr(candidate.values, f"{kind}_locations_csv", str(created.resolve()))
        else:
            setattr(candidate.values, f"{kind}_locations_csv", "")
        if candidate.values.point_locations_csv or candidate.values.line_locations_csv:
            candidate.discover_dataset_ids(coerce_feature_workflow(service))
        else:
            candidate.update_dataset_requirements({"point_dataset_ids": (), "line_dataset_ids": ()})
        return VehicleFeatureEdit(candidate, dataset_id, created, instance_count)
    except Exception:
        if created is not None:
            created.unlink(missing_ok=True)
        raise


def prepare_vehicle_feature(values, definition, *, directory, service):
    """Stage one new response family, assigning collision-free stable IDs."""
    kind = _kind(definition.get("kind"))
    name = str(definition.get("name", "")).strip()
    if not name:
        raise ValueError("Name this feature family.")
    units = str(definition.get("units", ""))
    if units not in UNIT_SCALE_M:
        raise ValueError("Choose placement units before adding a feature.")
    if values.coordinate_units and units != values.coordinate_units:
        raise ValueError("New features must use the Assembly placement units.")
    if (values.point_locations_csv or values.line_locations_csv) and not values.coordinate_units:
        raise ValueError("Choose the units of the existing placements before adding a feature.")
    response_text = str(definition.get("response", "")).strip()
    if not response_text:
        raise ValueError("Choose a response file for this feature.")
    response = _resolved_user_path(response_text, base_dir=values.base_dir)
    if response.suffix.lower() != ".grim" or not response.is_file():
        raise ValueError("Choose an existing .grim response file for this feature.")
    previous = _read_rows(values, kind)
    columns = POINT_PLACEMENT_COLUMNS if kind == "point" else LINE_PLACEMENT_COLUMNS
    added = [list(map(str, row)) for row in definition.get("rows", ())]
    if not added or any(len(row) != len(columns) for row in added):
        raise ValueError(f"Provide complete {kind} placements for this feature.")
    mappings = dict(getattr(values, f"{kind}_datasets"))
    dataset_id = _unique_name(name, set(mappings) | {row[1] for row in previous})
    used_ids = {row[0] for row in previous}
    translated = {}
    for index, row in enumerate(added):
        original_id = row[0]
        if not original_id.strip():
            raise ValueError("Every placement needs an identifier.")
        if kind == "point" or original_id not in translated:
            new_id = _unique_name(original_id, used_ids)
            used_ids.add(new_id)
            if kind == "line":
                translated[original_id] = new_id
        else:
            new_id = translated[original_id]
        row[0], row[1] = new_id, dataset_id
    candidate_values = copy.deepcopy(values)
    candidate_values.coordinate_units = units
    mappings[dataset_id] = str(response)
    setattr(candidate_values, f"{kind}_datasets", mappings)
    return _stage_rows(candidate_values, kind, previous + added, directory=directory,
                       service=service, dataset_id=dataset_id,
                       instance_count=len({row[0] for row in added}))


def prepare_added_placements(values, kind, path, *, directory, service):
    """Stage the rows of another placement CSV after the current ones.

    A dataset_id used by both files stays one part. Placement IDs that are
    already taken get a new suffix. Neither file is changed.
    """
    kind = _kind(kind)
    previous = _read_rows(values, kind)
    other = copy.copy(values)
    setattr(other, f"{kind}_locations_csv", str(path))
    added = _read_rows(other, kind)
    if not added:
        raise ValueError(f"{Path(path).name} holds no {kind}s.")
    used, translated = {row[0] for row in previous}, {}
    taken = used | {row[0] for row in added}
    for row in added:
        if row[0] in used and (kind == "point" or row[0] not in translated):
            translated[row[0]] = _unique_name(row[0], taken)
            taken.add(translated[row[0]])
        row[0] = translated.get(row[0], row[0])
    return _stage_rows(values, kind, previous + added, directory=directory, service=service,
                       dataset_id=added[0][1], instance_count=len({row[0] for row in added}))


def prepare_vehicle_feature_removal(values, kind, dataset_id, *, directory, service):
    """Remove a whole response family from a newly staged placement document."""
    kind = _kind(kind)
    rows = _read_rows(values, kind)
    removed = [row for row in rows if row[1] == dataset_id]
    if not removed:
        raise ValueError("Select a feature family that has placements.")
    candidate_values = copy.deepcopy(values)
    for name in ("datasets", "response_settings"):
        getattr(candidate_values, f"{kind}_{name}").pop(dataset_id, None)
    if kind == "line":
        candidate_values.line_sources.pop(dataset_id, None)
    exclusions = (candidate_values.excluded_point_placement_ids if kind == "point"
                  else candidate_values.excluded_line_ids)
    exclusions.difference_update(row[0] for row in removed)
    return _stage_rows(candidate_values, kind, [row for row in rows if row[1] != dataset_id],
                       directory=directory, service=service, dataset_id=dataset_id,
                       instance_count=len({row[0] for row in removed}))


@lru_cache(maxsize=16)
def _lines_cached(source, _size, _modified, dataset_id):
    lines = {}
    with open(source, encoding="utf-8-sig", newline="") as stream:
        for row in csv.reader(stream):
            if len(row) == len(LINE_PLACEMENT_COLUMNS) and row[1] == dataset_id:
                lines.setdefault(row[0], []).append((int(row[2]), [float(value) for value in row[3:15]]))
    result = []
    for line_id, segments in lines.items():
        places = [place for _index, place in sorted(segments)]
        result.append((line_id,
                       tuple(tuple(place[:3]) for place in places) + (tuple(places[-1][3:6]),),
                       tuple(tuple(place[6:9]) for place in places) + (tuple(places[-1][9:]),)))
    return tuple(result)


def placed_lines(values, dataset_id):
    """The lines of one response: (line_id, vertices, outward directions there), as in the CSV."""

    try:
        source = _resolved_user_path(values.line_locations_csv, base_dir=values.base_dir)
        stat = source.stat()
        return _lines_cached(str(source), stat.st_size, stat.st_mtime_ns, dataset_id)
    except (OSError, ValueError):
        return ()


def prepare_replaced_lines(values, dataset_id, rows, *, directory, service):
    """Give a response family other lines, in a newly staged document; ``rows`` have their own line IDs."""

    before = _read_rows(values, "line")
    kept = [row for row in before if row[1] != dataset_id]
    first = next((index for index, row in enumerate(before) if row[1] == dataset_id), len(kept))
    used, names = {row[0] for row in kept}, {}
    for row in rows:
        if row[0] not in names:
            names[row[0]] = _unique_name(row[0], used)
            used.add(names[row[0]])
        row[0], row[1] = names[row[0]], dataset_id
    candidate_values = copy.deepcopy(values)
    gone = {row[0] for row in before if row[1] == dataset_id} - set(names.values())
    candidate_values.excluded_line_ids.difference_update(gone)
    return _stage_rows(candidate_values, "line", kept[:first] + rows + kept[first:], directory=directory,
                       service=service, dataset_id=dataset_id, instance_count=len(names))


# ---- the CSV that the lines of a part came from -----------------------------

@lru_cache(maxsize=64)
def _digest_cached(source, _size, _modified):
    return hashlib.sha256(Path(source).read_bytes()).hexdigest()


def file_digest(path, *, base_dir=None) -> str:
    """The SHA-256 of a file, or "" if it can't be read."""

    try:
        source = _resolved_user_path(path, base_dir=base_dir)
        stat = source.stat()
        return _digest_cached(str(source), stat.st_size, stat.st_mtime_ns)
    except (OSError, ValueError):
        return ""


@dataclass(frozen=True)
class LinesFound:
    """What is known about the lines of a CSV before they are a part; lengths in the vehicle's units."""

    laid: tuple
    lines: tuple            # (name, vertices, outward directions there)
    parts: tuple[str, ...]  # "" for lines that belong to no part yet
    off: dict | None        # how far each line is off the surface, by its name
    limit: float
    text: str
    well: bool
    near: bool              # some points are off the surface, but near enough to be moved onto it


def portable_vehicle_values(values, recipe_target, *, draft_directory):
    """Copy managed placement documents beside a recipe; leave imports intact.

    Returns a separate values object so saving does not discard a validated plan.
    Unique files preserve earlier recipe variants and support safe Save As.
    """
    result = copy.deepcopy(values)
    target = Path(recipe_target).expanduser().resolve()
    draft_directory = Path(draft_directory).resolve()
    if not target.parent.is_dir():
        raise FileNotFoundError(f"Assembly recipe folder does not exist: {target.parent}")
    created = []
    try:
        for kind in ("point", "line"):
            raw = getattr(result, f"{kind}_locations_csv")
            if not raw:
                continue
            source = _resolved_user_path(raw, base_dir=values.base_dir)
            if source.parent != draft_directory or target.parent == draft_directory:
                continue
            with tempfile.NamedTemporaryFile(prefix=f"{target.name.removesuffix('.assembly.json')}_{kind}_",
                    suffix=".csv", dir=target.parent, delete=False) as stream:
                destination = Path(stream.name)
            created.append(destination)
            shutil.copyfile(source, destination)
            setattr(result, f"{kind}_locations_csv", str(destination))
        return result
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise


class VehicleBuilderMixin:
    def clear_all(self):
        """Start an empty vehicle without modifying any source or output file."""
        from PySide6.QtCore import QSignalBlocker
        from .model import AssemblyWorkEstimate
        from .values import FeatureAssemblyValues

        # A finished thread may still have queued results awaiting delivery.
        # Wait until the normal completion handler has released it as well.
        if self._thread is not None:
            self.status_changed.emit("Wait for the current operation before starting a new vehicle.")
            return False
        try:
            self._ensure_vehicle_editable()
        except ValueError as exc:
            self.status_changed.emit(str(exc))
            return False

        self._geometry_preview_timer.stop()
        self._geometry_preview_pending = False
        self._calculate_pending = False
        # A library search belongs to the old mapping table. Its completion
        # checks cancellation before presenting suggestions.
        for mapping in (self.point_mapping, self.line_mapping):
            scan = getattr(mapping, "_library_scan", None)
            if scan is not None:
                scan.cancel.set()
                progress = getattr(mapping, "_library_progress", None)
                if progress is not None:
                    progress.close()

        # Do not pull/validate the old form: starting again must also recover from
        # malformed entries. Suppress intermediate signals and preview jobs.
        sections = (self.body_more_section, self.wing_page.more_section, self.feature_selection_section,
                    self.advanced_section, self.readiness_section, self.study_section,
                    self.model_scope_section, self.record_notes_section, self.preview_guide)
        # Block only stable controls: mapping-row children are deleted while
        # clearing their tables and must not be retained by QSignalBlocker.
        controls_to_block = (
            self.coordinate_units, self.surface_units, self.flip_normals,
            self.shadow, self.skin_tol, self.phase_tol, self.normal_tol,
            self.validation_profile, self.point_mapping, self.line_mapping,
            self.spatial_feature_filter, self.spatial_feature_tree,
            self.recipe_name_edit, self.recipe_variant_edit,
            self.validation_warning_ack, self.point_format_button,
            self.line_format_button, self.parts_table,
            *(section.header for section in sections),
            *(controls["advanced"].header for controls in self.vehicle_feature_controls.values()),
        )
        blockers = [QSignalBlocker(control) for control in controls_to_block]
        self._loading_recipe = True
        try:
            values = FeatureAssemblyValues()
            self.model = FeatureAssemblyFormModel(values)
            for picker in (self.base_picker, self.surface_picker, self.output_picker,
                           self.point_csv_picker, self.line_csv_picker):
                picker.set_path("")
            self.coordinate_units.setCurrentIndex(self.coordinate_units.findData("inches"))
            self.surface_units.setCurrentIndex(self.surface_units.findData("inches"))
            self.flip_normals.setChecked(False)
            self.shadow.setChecked(False)
            self.shadow_bias.clear()
            self.nose_azimuth.clear()
            self.skin_tol.setValue(values.skin_tol_m / UNIT_SCALE_M["inches"])
            self.phase_tol.setValue(values.skin_phase_tol_deg)
            self.normal_tol.setValue(values.normal_tol_deg)
            self._set_validation_profile_from_values(values)
            for control in self.study_fields.values():
                control.clear()
            self.point_mapping.set_dataset_ids(())
            self.line_mapping.set_dataset_ids(())
            self.spatial_feature_filter.clear()
            self._recipe_path = None
            self._recipe_dirty = False
            self._recipe_source_warnings = ()
            self._draft_path = self._draft_path.with_name(uuid.uuid4().hex + ".assembly.json")
            self.recipe_name_edit.setText("Vehicle feature assembly")
            self.recipe_variant_edit.setText("Baseline")
            self.recipe_dialog.hide()
            self._discovery_paths = None
            self._preview_is_current = False
            self._validated_plan_current = False
            self._surface_binding_checked_key = None
            self._surface_binding_checked = None
            self._surface_binding_error_key = None
            self._surface_binding_error = ""
            self._surface_dimensions_key = None
            self._surface_dimensions_text = ""
            self._current_work_estimate = AssemblyWorkEstimate(available=False)
            self.membership_notice.clear()
            self.membership_notice.hide()
            self._clear_validation_qa("Not checked yet.")
            self._saved_output = ""
            self._keep_status = False
            self._match_kinds.clear()
            self._name_matched.clear()
            self.point_format_button.setChecked(False)
            self.line_format_button.setChecked(False)
            self._toggle_schema_help("point", False)
            self._toggle_schema_help("line", False)
            for section in sections:
                section.header.setChecked(False)
                section._sync(False)
            for controls in self.vehicle_feature_controls.values():
                controls["advanced"].header.setChecked(False)
                controls["advanced"]._sync(False)
            self._selected_part = ("body", "")
            self.operation_progress.setValue(0)
            self.operation_progress.hide()
            self.cancel_operation_button.hide()
            self.cancel_operation_button.setEnabled(False)
            self._refresh_spatial_feature_tree()
        finally:
            self._loading_recipe = False
            blockers.clear()
        self._update_recipe_status()
        self._update_workflow_readiness()
        self.assembly_cleared.emit()
        self.status_changed.emit("")
        return True

    def _ensure_vehicle_editable(self):
        if self.job_is_running():
            raise ValueError("Wait for the current operation before changing parts.")
        if getattr(self, "_placement_editors", {}):
            raise ValueError("Apply or close the open placement editor before changing parts.")

    def _add_vehicle_feature(self, kind):
        from PySide6.QtWidgets import QDialog
        from .feature_composer import AddFeatureDialog
        try:
            self._ensure_vehicle_editable()
            mapping = self.point_mapping if kind == "point" else self.line_mapping
            dialog = AddFeatureDialog(kind, units=str(self.coordinate_units.currentData() or ""),
                                      dataset_choices=mapping.mapping(), parent=self)
            if dialog.exec() == QDialog.Accepted:
                self.add_vehicle_feature(dialog.feature_definition())
        except Exception as exc:
            self._show_error(str(exc))

    def _adopt_vehicle_edit(self, edit, kind):
        # Discovery already completed on a separate model. Avoid the regular
        # CSV-setter reset, which intentionally clears exclusions on imports.
        sources = {name: self.line_source(name) for name in self.model.line_dataset_ids} if kind == "line" else {}
        self.model.__dict__.update(edit.model.__dict__)
        for name, path in sources.items():
            if path and name in self.model.line_dataset_ids and name not in self.model.values.line_sources:
                self._remember_line_source(name, path)      # its CSV is copied into GRIM's own from here on
        picker = self.point_csv_picker if kind == "point" else self.line_csv_picker
        picker.set_path(getattr(self.model.values, f"{kind}_locations_csv"))
        self.coordinate_units.blockSignals(True)
        try:
            self.coordinate_units.setCurrentIndex(self.coordinate_units.findData(self.model.values.coordinate_units))
        finally:
            self.coordinate_units.blockSignals(False)
        self._apply_requirements_to_tables()
        self._mark_preview_stale()
        self._schedule_geometry_preview()

    def add_vehicle_feature(self, definition):
        """Add a family and its response in one operation; return its stable ID."""
        self._ensure_vehicle_editable()
        self._pull_values()
        edit = prepare_vehicle_feature(self.model.values, definition,
            directory=self._draft_path.parent, service=self._service)
        self._adopt_vehicle_edit(edit, definition["kind"])
        self.show_part(definition["kind"], edit.dataset_id)
        word = definition["kind"] if edit.instance_count == 1 else definition["kind"] + "s"
        self._announce(f"Added {part_label(edit.dataset_id)}: {edit.instance_count} {word}.")
        return edit.dataset_id

    # ---- lines from a CSV and a 2-D response -------------------------------

    def _body_skin(self, preview=None):
        """The surface that parts are placed on. A ``preview`` that was just made spares reading the mesh."""

        values = self.model.values
        adapter = coerce_feature_workflow(self._service)
        paths = [_resolved_user_path(path, base_dir=values.base_dir) if path else None
                 for path in (values.base_grim, values.surface_mesh)]
        if values.surface_units not in UNIT_SCALE_M:
            paths[1] = None
        if not callable(adapter.preview_inputs) or not any(path and path.is_file() for path in paths):
            return Skin()
        stamps = [(str(path), path.stat().st_size, path.stat().st_mtime_ns)
                  if path and path.is_file() else None for path in paths]
        key = (*stamps, values.surface_units, bool(values.flip_surface_normals))
        held = getattr(self, "_skin", (None, None))         # one name, as the preview runs beside the window
        if held[0] != key:
            from GRIM_Backend.integrations.ghost import load_ghost_module
            if preview is None:
                preview = adapter.preview_inputs(
                    base_grim=stamps[0] and stamps[0][0], surface_mesh=stamps[1] and stamps[1][0],
                    surface_units=values.surface_units or None, base_dir=values.base_dir)
            triangles = preview.surface_triangles_cad_m
            surface = None if triangles is None else load_ghost_module(
                "ghost_backend.geometry.surface").TriangleSurface(
                    triangles, flip_normals=bool(values.flip_surface_normals))
            held = self._skin = key, Skin(surface, preview.body_profile_rho_z_m)
        return held[1]

    def _with_offsets(self, result):
        """Add to a preview how far its points and lines are off the surface; runs in the worker."""

        preview = getattr(result, "preview", None)
        geometry = getattr(preview, "preview_geometry", None)
        if geometry is None or not (geometry.point_locations_cad_m or geometry.line_paths_cad_m):
            return result
        try:
            return replace(result, offsets=placed_offsets(geometry, self._body_skin(preview)))
        except (ValueError, OSError, RuntimeError):         # the build checks it once more
            return result

    def _surface_limit_m(self):
        """How far off the surface the build accepts a point or line."""

        values = self.model.values
        highest = max(values.study_frequencies_ghz or (highest_frequency_ghz(
            values.base_grim, base_dir=values.base_dir),))
        phase = values.skin_phase_tol_deg / 720.0 * 0.299792458 / highest if highest > 0.0 else values.skin_tol_m
        return min(values.skin_tol_m, phase)

    def look_at_lines(self, path, onto_surface=False, *, part=""):
        """Read the CSV of a line part, lay its lines and check them against the surface.

        From a CSV with several parts only the lines of the ``part`` are taken, if one is given.
        """

        values, units = self.model.values, self.model.values.coordinate_units
        if units not in UNIT_SCALE_M:
            raise ValueError("Choose the vehicle's units first, above the parts list.")
        lines = read_lines(_resolved_user_path(path, base_dir=values.base_dir))
        parts = tuple(dict.fromkeys(line.part for line in lines))
        if part and len(parts) > 1:
            if part not in parts:
                raise ValueError(f"{Path(path).name} holds the lines of {_short_list(map(part_label, parts))}, "
                                 f"not of {part_label(part)}.")
            lines = [line for line in lines if line.part == part]
        scale, skin, limit = UNIT_SCALE_M[units], self._body_skin(), self._surface_limit_m()
        laid = tuple(lay_line(line, skin, scale=scale, limit=limit, onto_surface=onto_surface) for line in lines)
        text, well = check_lines(laid, limit, units)
        near = False
        if skin and not well:
            farthest = max(float(abs(line.off[line.own]).max()) for line in laid)
            near = limit < farthest <= skin.near
            other = "" if near else fitting_units(lines, skin, limit, units)
            text += f" In {other} they would all be on it." if other else ""
        elif not skin:
            text = "The points were not checked: the body has no surface mesh yet."
        if not part and len(parts) > 1:
            text = (f"This CSV has {len(parts)} parts, {_short_list(map(part_label, parts))}. "
                    "Each takes the response file with its name. " + text)
        return LinesFound(
            laid, tuple((line.name or "line", (line.points / scale).tolist(),
                         [*line.outward[:, 0].tolist(), line.outward[-1, 1].tolist()]) for line in laid),
            parts, {line.name or "line": float(abs(line.farthest).max()) / scale for line in laid} if skin else None,
            limit / scale, text, well, near)

    def add_line(self, entries):
        """Add a line part from its CSV and its 2-D response; ``entries`` are those of the dialog."""

        self._ensure_vehicle_editable()
        self._pull_values()
        path = entries["points_csv"]
        if not path:
            raise ValueError("Choose the CSV with the points of the line.")
        found = self.look_at_lines(path, entries["onto_surface"])
        if len(found.parts) > 1:
            return self.add_placement_csv("line", path)
        response, without_gap, name = entries["response"], entries["without_gap"], entries["name"]
        if not response:
            raise ValueError("Choose the 2-D response that is expanded along the line.")
        traits = response_traits(response, base_dir=self.model.values.base_dir)
        if "2-D" not in traits:
            raise ValueError(f"{Path(response).name} is not a 2-D response from GHOST.")
        if not without_gap and "whole" in traits:
            raise ValueError(f"{Path(response).name} is a whole solution, not a difference. "
                             "Choose the response without the gap too.")
        if not name:
            raise ValueError("Give the part a name.")
        made = subtract_gap(response, without_gap) if without_gap else response
        units = self.model.values.coordinate_units
        dataset_id = self.add_vehicle_feature({
            "kind": "line", "name": name, "response": made, "units": units,
            "rows": self._rows_of(found, name)})
        self._remember_line_source(dataset_id, path, entries["onto_surface"])
        chosen = {key: True for key in ("mirror", "flip_drawing") if entries[key]}
        if chosen:
            self._change_part_settings("line", **chosen)
        self._announce(f"Added {part_label(dataset_id)} from {Path(path).name}." + (
            f" The difference is saved as {Path(made).name}." if without_gap else "")
            + ("" if found.well else " " + found.text))
        return dataset_id

    def _rows_of(self, found, name):
        """Rows of the placement CSV; the points stay as the CSV has them, whatever the units."""

        scale, rows, used = UNIT_SCALE_M[self.model.values.coordinate_units], [], set()
        for line in found.laid:
            line_id = line.name if line.part else _unique_name(feature_identifier(line.name or name), used)
            used.add(line_id)
            rows += line_rows(line, name, line_id, scale=scale)
        return rows

    def _remember_line_source(self, dataset_id, path, onto_surface=False):
        values = self.model.values
        source = str(_resolved_user_path(path, base_dir=values.base_dir))
        values.line_sources[dataset_id] = {
            "path": source, "sha256": file_digest(source), "onto_surface": bool(onto_surface)}

    def line_source(self, dataset_id):
        """The CSV that the lines of a part came from, or "": they were typed or edited here."""

        values = self.model.values
        kept = values.line_sources.get(dataset_id)
        if kept is not None:
            return kept["path"]
        path, vehicle = Path(values.line_locations_csv), self._recipe_path
        own = path.parent == self._draft_path.parent or vehicle is not None and (       # GRIM's own copy
            path.parent == Path(vehicle).parent
            and path.name.startswith(Path(vehicle).name.removesuffix(".assembly.json") + "_line_"))
        return "" if own or not values.line_locations_csv else str(path)

    def changed_line_sources(self):
        """The parts whose CSV was changed after it was read."""

        values = self.model.values
        return [name for name in self.model.active_line_dataset_ids() if (kept := values.line_sources.get(name))
                and file_digest(kept["path"], base_dir=values.base_dir) not in ("", kept["sha256"])]

    def use_line_points(self, dataset_id, path, *, onto_surface=None):
        """Give a line part the points of another CSV, or read its own once more."""

        self._ensure_vehicle_editable()
        self._pull_values()
        kept = self.model.values.line_sources.get(dataset_id, {})
        if onto_surface is None:
            onto_surface = _same_file(kept.get("path", ""), str(path)) and kept.get("onto_surface", False)
        found = self.look_at_lines(path, onto_surface, part=dataset_id)
        self._replace_lines(dataset_id, self._rows_of(found, part_label(dataset_id)))
        self._remember_line_source(dataset_id, path, onto_surface)
        self._announce(f"{part_label(dataset_id)} has the points of {Path(path).name} now."
                       + ("" if found.well else " " + found.text))

    def _lay_lines_again(self, *_args):
        """In other units the lines bend with the surface at other places between their points."""

        if self._loading_recipe or not self.model.values.line_sources:
            return
        selected, changed = self._selected_part, self.changed_line_sources()
        for name, kept in list(self.model.values.line_sources.items()):
            if name not in changed and Path(kept["path"]).is_file():
                try:
                    self.use_line_points(name, kept["path"])
                except (ValueError, OSError, RuntimeError):
                    pass                                    # the check says what is wrong with it then
        self.show_part(*selected)

    def _replace_lines(self, dataset_id, rows):
        edit = prepare_replaced_lines(self.model.values, dataset_id, rows,
                                      directory=self._draft_path.parent, service=self._service)
        self._adopt_vehicle_edit(edit, "line")
        self.show_part("line", dataset_id)

    def move_onto_surface(self, kind, dataset_id):
        """Move the points or lines of a part to the nearest places on the surface."""

        self._ensure_vehicle_editable()
        self._pull_values()
        values, skin = self.model.values, self._body_skin()
        if kind == "line":
            source = self.line_source(dataset_id)
            if source and dataset_id not in self.changed_line_sources() and file_digest(
                    source, base_dir=values.base_dir):
                # On another mesh it may be enough to lay the line again; then its points stay.
                fits = self.look_at_lines(source, part=dataset_id).well
                self.use_line_points(dataset_id, source, onto_surface=not fits)
                self._announce(f"Moved {part_label(dataset_id)} onto the surface.")
                return
            lines = [line for line in read_lines(_resolved_user_path(
                values.line_locations_csv, base_dir=values.base_dir)) if line.part == dataset_id]
            scale, limit = UNIT_SCALE_M[values.coordinate_units], self._surface_limit_m()
            self._replace_lines(dataset_id, [row for line in lines for row in line_rows(
                lay_line(line, skin, scale=scale, limit=limit, onto_surface=True), dataset_id, line.name, scale=scale)])
        else:
            rows, scale = _read_rows(values, "point"), UNIT_SCALE_M[values.coordinate_units]
            own = [row for row in rows if row[1] == dataset_id]
            points = np.array([row[2:5] for row in own], float) * scale
            places = skin.nearest(points)[0]
            for row, point, place in zip(own, points, places):
                if np.linalg.norm(place - point) > self._surface_limit_m():
                    row[2:5] = [f"{value:.7g}" for value in place / scale]      # as exact as an STL mesh
            edit = _stage_rows(values, "point", rows, directory=self._draft_path.parent, service=self._service,
                               dataset_id=dataset_id, instance_count=len(own))
            self._adopt_vehicle_edit(edit, "point")
            self.show_part("point", dataset_id)
        self._announce(f"Moved {part_label(dataset_id)} onto the surface.")

    def _lines_edited(self, before, after):
        """Lines that were changed in the table are not those of their CSV any longer."""

        for name in list(self.model.values.line_sources):
            if [row for row in before if row[1] == name] != [row for row in after if row[1] == name]:
                del self.model.values.line_sources[name]

    # ---- gaps around the body and 3-D parts --------------------------------

    def add_ring(self, with_gap, without_gap, name="Gap"):
        """Add a gap that goes all the way around the body; return its unique name."""

        self._ensure_vehicle_editable()
        unique = free_name(name, self.model.values.rings)
        ring, = normalize_rings([{"name": unique, "with_gap": with_gap, "without_gap": without_gap}])
        problem = ring_problem(ring, base_dir=self.model.values.base_dir)
        if problem:
            raise ValueError(problem[:1].upper() + problem[1:] + ".")
        self.model.values.rings = [*self.model.values.rings, ring]
        self._selected_part = ("ring", unique)
        self._wings_changed()
        self._announce(f"Added {unique}, all the way around the body.")
        return unique

    def add_piece(self, response, name=""):
        """Add a part from its one 3-D response, already subtracted; return its unique name."""

        self._ensure_vehicle_editable()
        values, file = self.model.values, Path(response).name
        if "2-D" in response_traits(response):
            raise ValueError(f"{file} is a 2-D response, to be expanded along a line. "
                             "Use + Add part → Line expansion….")
        for other in values.pieces:
            if _same_file(other["response"], str(response)):
                raise ValueError(f"{file} is on the vehicle already, as {other['name']}.")
        unique = free_name(name or piece_name(response), values.pieces)
        piece, = normalize_pieces([{"name": unique, "response": str(response)}])
        problem = piece_problem(piece, base_dir=values.base_dir)
        if problem:
            raise ValueError(problem[:1].upper() + problem[1:] + ".")
        values.pieces = [*values.pieces, piece]
        self._selected_part = ("piece", unique)
        self._wings_changed()
        self._announce(f"Added {unique}. There is nothing to place.")
        return unique

    def add_placement_csv(self, kind, path):
        """Add another CSV's placements to the ones this vehicle already has."""
        self._ensure_vehicle_editable()
        self._pull_values()
        before, added = set(self.model.line_dataset_ids), set()
        if kind == "line" and before:
            with open(path, encoding="utf-8-sig", newline="") as stream:
                added = {str(row.get("dataset_id")).strip() for row in csv.DictReader(stream)}
        edit = prepare_added_placements(self.model.values, kind, path,
            directory=self._draft_path.parent, service=self._service)
        self._adopt_vehicle_edit(edit, kind)
        if kind == "line":
            for name in self.model.line_dataset_ids:
                if name not in before:
                    self._remember_line_source(name, path)
                elif name in added:
                    self.model.values.line_sources.pop(name, None)      # its lines are from two files now
        self._match_kinds.add(kind)
        matched = self._match_responses_by_name(beside=str(path))
        self.show_part(kind, edit.dataset_id)
        word = kind if edit.instance_count == 1 else kind + "s"
        self._announce(
            f"Added {edit.instance_count} {word} from {Path(path).name}."
            + (f" Filled in by file name: {_short_list(matched)}. Check that they are right." if matched else ""))

    def remove_vehicle_feature(self, kind, dataset_id):
        self._ensure_vehicle_editable()
        self._pull_values()
        edit = prepare_vehicle_feature_removal(self.model.values, kind, dataset_id,
            directory=self._draft_path.parent, service=self._service)
        self._adopt_vehicle_edit(edit, kind)
        self._announce(f"Removed {part_label(dataset_id)} from this vehicle. The CSV itself is not changed.")

    def recipe_values_with_vehicle_placements(self, recipe_target):
        return portable_vehicle_values(self.model.values, recipe_target,
                                       draft_directory=self._draft_path.parent)
