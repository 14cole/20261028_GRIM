"""Family-first vehicle authoring, backed by the existing strict CSV workflow.

Edits are staged in a new managed file and parsed before the live form changes.
Imported placements are source documents and are never modified by these actions.
"""
from __future__ import annotations

import copy
import csv
from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import tempfile
import uuid

from .model import (
    FeatureAssemblyFormModel, LINE_PLACEMENT_COLUMNS, POINT_PLACEMENT_COLUMNS,
    UNIT_SCALE_M, _resolved_user_path, coerce_feature_workflow,
)
from .gaps import (
    highest_frequency_ghz, lay_on_skin, normalize_rings, response_traits, ring_problem, subtract_gap,
)
from .vehicle_ui import _short_list, part_label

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
    exclusions = (candidate_values.excluded_point_placement_ids if kind == "point"
                  else candidate_values.excluded_line_ids)
    exclusions.difference_update(row[0] for row in removed)
    return _stage_rows(candidate_values, kind, [row for row in rows if row[1] != dataset_id],
                       directory=directory, service=service, dataset_id=dataset_id,
                       instance_count=len({row[0] for row in removed}))


def prepare_moved_line(values, dataset_id, vertices, normals, *, directory, service):
    """Lay the only line of a response family along other vertices, in a newly staged document."""
    from .feature_composer import compose_line_rows
    rows = _read_rows(values, "line")
    places = [index for index, row in enumerate(rows) if row[1] == dataset_id]
    line_id = rows[places[0]][0]
    new = [[line_id, *map(str, row[1:])]
           for row in compose_line_rows(line_id, dataset_id, vertices, normals)]
    kept = [row for row in rows if row[1] != dataset_id]
    first = sum(row[1] != dataset_id for row in rows[:places[0]])
    return _stage_rows(values, "line", kept[:first] + new + kept[first:], directory=directory,
                       service=service, dataset_id=dataset_id, instance_count=1)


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
        self.model.__dict__.update(edit.model.__dict__)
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

    # ---- gaps and seams ----------------------------------------------------

    def _body_skin(self):
        """The skin that parts are laid on: a surface or a profile, or neither without a shape."""

        values = self.model.values
        adapter = coerce_feature_workflow(self._service)
        paths = [_resolved_user_path(path, base_dir=values.base_dir) if path else None
                 for path in (values.base_grim, values.surface_mesh)]
        if values.surface_units not in UNIT_SCALE_M:
            paths[1] = None
        if not callable(adapter.preview_inputs) or not any(path and path.is_file() for path in paths):
            return None, None
        stamps = [(str(path), path.stat().st_size, path.stat().st_mtime_ns)
                  if path and path.is_file() else None for path in paths]
        key = (*stamps, values.surface_units, bool(values.flip_surface_normals))
        if getattr(self, "_skin", (None,))[0] != key:
            from GRIM_Backend.integrations.ghost import load_ghost_module
            preview = adapter.preview_inputs(
                base_grim=stamps[0] and stamps[0][0], surface_mesh=stamps[1] and stamps[1][0],
                surface_units=values.surface_units or None, base_dir=values.base_dir)
            triangles = preview.surface_triangles_cad_m
            surface = None if triangles is None else load_ghost_module(
                "ghost_backend.geometry.surface").TriangleSurface(
                    triangles, flip_normals=bool(values.flip_surface_normals))
            self._skin = key, surface, preview.body_profile_rho_z_m
        return self._skin[1:]

    def _laid_line(self, entries):
        """The vertices in the vehicle's units and the outward directions of a line on the skin."""

        values = self.model.values
        if values.coordinate_units not in UNIT_SCALE_M:
            raise ValueError("Choose the vehicle's units first, above the parts list.")
        for key, which in (("start", "starts"), ("end", "ends")):
            if entries[key] is None:
                raise ValueError(f"Enter where the gap {which}: x, y and z.")
        scale = UNIT_SCALE_M[values.coordinate_units]
        surface, profile = self._body_skin()
        # A quarter of how far off the skin the build accepts a line.
        closeness = values.skin_tol_m
        highest = highest_frequency_ghz(values.base_grim, base_dir=values.base_dir)
        if highest > 0.0:
            closeness = min(closeness, values.skin_phase_tol_deg / 720.0 * 0.299792458 / highest)
        points, normals, moved = lay_on_skin(
            [value * scale for value in entries["start"]], [value * scale for value in entries["end"]],
            surface=surface, profile=profile, faces=entries["faces"], closeness=0.25 * closeness)
        far = float(max(moved)) / scale
        said = "" if far < 5e-4 * float(max(1.0, abs(points / scale).max())) else (
            f" An end was moved {far:.3g} {values.coordinate_units} onto the skin.")
        return (points / scale).tolist(), normals.tolist(), said

    def add_gap(self, entries):
        """Add a gap from its two files; ``entries`` are those of the gap dialog."""

        self._ensure_vehicle_editable()
        self._pull_values()
        if not entries["name"]:
            raise ValueError("Give the gap a name.")
        if entries["around"]:
            return self.add_ring(entries["with_gap"], entries["without_gap"], entries["name"])
        with_gap, without_gap = entries["with_gap"], entries["without_gap"]
        if not with_gap:
            raise ValueError("Choose the response with the gap.")
        traits = response_traits(with_gap)
        if "2-D" not in traits:
            raise ValueError(
                f"{Path(with_gap).name} is not a 2-D response from GHOST, which a gap along a line needs.")
        if not without_gap and "whole" in traits:
            raise ValueError(f"{Path(with_gap).name} is a whole solution, not a difference. "
                             "Choose the response without the gap too.")
        vertices, normals, said = self._laid_line(entries)
        response = subtract_gap(with_gap, without_gap) if without_gap else with_gap
        from .feature_composer import compose_line_rows
        dataset_id = self.add_vehicle_feature({
            "kind": "line", "name": entries["name"], "response": response,
            "units": self.model.values.coordinate_units,
            "rows": compose_line_rows(entries["name"], entries["name"], vertices, normals)})
        if entries["mirror"]:
            self._change_part_settings("line", mirror=True)
        self._announce(f"Added {part_label(dataset_id)}." + (
            f" The difference is saved as {Path(response).name}." if without_gap else "") + said)
        return dataset_id

    def add_ring(self, with_gap, without_gap, name="Gap"):
        """Add a gap that goes all the way around the body; return its unique name."""

        used = {ring["name"].casefold() for ring in self.model.values.rings}
        unique, number = name, 2
        while unique.casefold() in used:
            unique, number = f"{name} {number}", number + 1
        ring, = normalize_rings([{"name": unique, "with_gap": with_gap, "without_gap": without_gap}])
        problem = ring_problem(ring, base_dir=self.model.values.base_dir)
        if problem:
            raise ValueError(problem[:1].upper() + problem[1:] + ".")
        self.model.values.rings = [*self.model.values.rings, ring]
        self._selected_part = ("ring", unique)
        self._wings_changed()
        self._announce(f"Added {unique}, all the way around the body.")
        return unique

    def _move_selected_line(self):
        """Ask for another start and end of the selected line."""

        kind, dataset_id = self._selected_part
        try:
            self._ensure_vehicle_editable()
            self._pull_values()
            rows = [row for row in _read_rows(self.model.values, "line") if row[1] == dataset_id]
            if kind != "line" or len({row[0] for row in rows}) != 1:
                raise ValueError("Choose a part that is a single line.")
            rows.sort(key=lambda row: int(row[2]))
            start, end = ([float(value) for value in values] for values in (rows[0][3:6], rows[-1][6:9]))
            if start == end:
                raise ValueError("This line is a closed loop. Use Edit… to change it.")

            def submit(entries):
                vertices, normals, said = self._laid_line(entries)
                edit = prepare_moved_line(self.model.values, dataset_id, vertices, normals,
                                          directory=self._draft_path.parent, service=self._service)
                self._adopt_vehicle_edit(edit, "line")
                self.show_part("line", dataset_id)
                self._announce(f"Moved {part_label(dataset_id)}.{said}")

            self._gap_dialog(submit, line=(part_label(dataset_id), start, end)).exec()
        except Exception as exc:
            self._show_error(str(exc))

    def add_placement_csv(self, kind, path):
        """Add another CSV's placements to the ones this vehicle already has."""
        self._ensure_vehicle_editable()
        self._pull_values()
        edit = prepare_added_placements(self.model.values, kind, path,
            directory=self._draft_path.parent, service=self._service)
        self._adopt_vehicle_edit(edit, kind)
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
