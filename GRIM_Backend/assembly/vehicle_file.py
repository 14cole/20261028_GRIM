"""The file of the vehicle: new, open, recent, save, a copy with all files, and files that were moved.

A vehicle has one file, ``NAME.assembly.json``, with its points and lines beside it. A build saves it
too, so that every result can be opened, changed and built again. What was never saved is kept in
GRIM's own folder, and can be opened again under **Recent**.
"""
from __future__ import annotations

import copy
from datetime import datetime
import json
import os
from pathlib import Path
import tempfile
import time
import uuid

from .model import (
    FEATURE_RECIPE_SUFFIX, FEATURE_RECIPE_VERSION, FeatureAssemblyFormModel, UNIT_SCALE_M,
    _normalized_grim_output_path, _path_key, _publication_snapshot, _resolved_user_path, coerce_feature_workflow,
    format_study_samples,
)
from .recipe import (
    PLACED, _recipe_target_path, all_files, built_vehicle, changed_since_saved, files_as_saved, find_by_name,
    missing_files, read_feature_assembly_recipe, save_vehicle, saved_files, used_by_others, vehicle_name,
    with_other_paths, write_feature_assembly_recipe,
)
from .values import LINE_ADVANCED, LINE_RESPONSE_DEFAULTS, in_words, is_there
from .vehicle_builder import MAX_SOURCE_BYTES
from .vehicle_copy import copy_with_files, result_files
from .vehicle_ui import _same_file, _short_list, _short_names

VEHICLE_FILTER = "GRIM vehicle (*.assembly.json);;All files (*)"
RECENT = 8          # that many vehicles are listed


def proposed_output(body):
    """The result that is proposed for a body, beside it."""

    source = Path(body)
    return str(source.with_name(source.stem + "_vehicle.grim"))


def _on(seconds):
    """A time as it reads in the menu, such as Dec 28, 2:05 PM."""

    at = datetime.fromtimestamp(seconds)
    return f"{at:%b} {at.day}, {at.hour % 12 or 12}:{at:%M} {'AM' if at.hour < 12 else 'PM'}"


def _same_path(one, other):
    """Whether two paths are the same as text. Nothing is asked of their drives: one that can't be reached waits."""

    return len({os.path.normcase(os.path.abspath(path)) for path in (one, other)}) == 1


class VehicleFileMixin:
    _recorded_output = ""       # the result that the file of the vehicle names
    _result_stamp = None        # (the result on the disk, the files it is from), while the vehicle is as it was then
    _opened_notes = ()          # what is to be told about a vehicle once its points are read

    # ---- the menu ----------------------------------------------------------

    def _build_file_button(self):
        from PySide6.QtWidgets import QMenu, QPushButton

        self.file_button = QPushButton("File", self)
        menu = QMenu(self.file_button)
        self.new_vehicle_action = menu.addAction("New", self._new_vehicle)
        self.open_vehicle_action = menu.addAction("Open…", self._choose_vehicle)
        self.recent_menu = menu.addMenu("Recent")
        self.recent_menu.setToolTipsVisible(True)
        menu.addSeparator()
        self.save_vehicle_action = menu.addAction("Save", self._save_vehicle)
        self.save_vehicle_as_action = menu.addAction("Save as…", self._save_vehicle_as)
        self.save_copy_action = menu.addAction("Save copy with files…", self._save_copy)
        menu.aboutToShow.connect(self._list_recent)
        self.file_button.setMenu(menu)
        return self.file_button

    def _allow_file_actions(self, allowed):
        for action in (self.new_vehicle_action, self.open_vehicle_action, self.recent_menu.menuAction(),
                       self.save_vehicle_action, self.save_vehicle_as_action, self.save_copy_action):
            action.setEnabled(allowed)

    def _update_title(self):
        path = self._recipe_path
        self.vehicle_title.setText("New vehicle" if path is None else (
            f"Vehicle: {vehicle_name(path)}" + (" (not saved)" if self._recipe_dirty else "")))
        self.vehicle_title.setToolTip("" if path is None else str(path))

    def _set_recipe_dirty(self, *, result_too=True):
        """The vehicle was changed; its result does not belong to it anymore, unless ``result_too`` is not set."""

        if not self._loading_recipe:
            self._recipe_dirty = True
            self._result_stamp = None if result_too else self._result_stamp
            self._update_title()

    def _stamp_of_result(self):
        return _publication_snapshot(_normalized_grim_output_path(
            self.model.values.output_grim, base_dir=self.model.values.base_dir))

    def _result_files(self):
        """The files of the result, if it is there and from the vehicle and its files as they are."""

        output = self.output_picker.path()
        if not output or self._result_stamp is None:
            return ()
        result, made_from = self._result_stamp
        return () if result != self._stamp_of_result() or self._differ_from(made_from) else result_files(output)

    # ---- recent vehicles ---------------------------------------------------

    def _recent_file(self):
        return self._draft_path.parent / "recent.json"

    def _recent_vehicles(self):
        """{path: when it was last opened or saved}"""

        try:
            kept = json.loads(self._recent_file().read_text(encoding="utf-8"))
            return {str(path): float(when) for path, when in kept.items()}
        except (OSError, ValueError, AttributeError, TypeError):
            return {}                           # nothing was kept yet

    def _remember_vehicle(self, path, *, forget=False):
        kept = {each: when for each, when in self._recent_vehicles().items() if not _same_path(each, path)}
        if not forget:
            kept[str(path)] = time.time()
        latest = sorted(kept, key=kept.get, reverse=True)[:RECENT]
        try:
            self._recent_file().parent.mkdir(parents=True, exist_ok=True)
            self._recent_file().write_text(json.dumps({each: kept[each] for each in latest}), encoding="utf-8")
        except OSError:
            pass                                # the list is a convenience

    def _unsaved_vehicles(self):
        """[(when, name, path)] of the latest work that was left without being saved."""

        found = []
        for path in self._draft_path.parent.glob("*" + FEATURE_RECIPE_SUFFIX):
            try:
                found.append((path.stat().st_mtime, path))
            except OSError:
                continue
        listed = []
        for when, path in sorted(found, reverse=True)[:RECENT]:
            try:                                # its files are not looked at
                kept = json.loads(path.read_text(encoding="utf-8"))
                values = kept["values"]
                if kept["version"] != FEATURE_RECIPE_VERSION:
                    continue
                named = [values["base_grim"], *values["point_datasets"].values(), *values["line_datasets"].values()]
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue
            listed.append((when, next((Path(file).stem for file in named if file), "Vehicle"), path))
        return listed

    def _list_recent(self):
        """Fill the Recent menu, the latest first. The vehicle that is open is not in it."""

        self.recent_menu.clear()
        current = str(self._recipe_path or self._draft_path)
        saved = [(when, path) for path, when in self._recent_vehicles().items()]
        names = [vehicle_name(path) for _when, path in saved]
        entries = [(when, name + (f"  ({Path(path).parent.name})" if names.count(name) > 1 else ""), path, False)
                   for (when, path), name in zip(saved, names)]
        entries += [(when, f"{name}, not saved ({_on(when)})", str(path), True)
                    for when, name, path in self._unsaved_vehicles()]
        for _when, label, path, unsaved in sorted(entries, reverse=True)[:RECENT + 1]:
            if not _same_path(path, current):
                action = self.recent_menu.addAction(
                    label.replace("&", "&&"), lambda path=path, unsaved=unsaved: self._load_recipe_file(path, unsaved))
                action.setToolTip("" if unsaved else path)
        self.recent_menu.menuAction().setEnabled(
            not self.job_is_running() and not self.recent_menu.isEmpty())

    # ---- new and open ------------------------------------------------------

    def _new_vehicle(self):
        """Clear the form, first keeping work that is not saved."""

        if self._thread is not None or self._confirm_dirty_recipe("start a new one"):
            self.clear_all()

    def _choose_vehicle(self):
        from PySide6.QtWidgets import QFileDialog

        path, _ = QFileDialog.getOpenFileName(
            self, "Open a vehicle", str(self._recipe_path or self._folder()), VEHICLE_FILTER)
        if path:
            self._load_recipe_file(path)

    def _folder(self):
        """The folder that a file window starts in."""

        near = next((path for path in (self.output_picker.path(), self.base_picker.path()) if path), "")
        return Path(near).expanduser().parent if near else Path.cwd()

    def _load_recipe_file(self, path, unsaved=False):
        """Open a vehicle, or one that was ``unsaved`` when it was left."""

        if self.job_is_running():
            self.status_changed.emit("Wait for the current operation before opening a vehicle.")
            return
        if not self._confirm_dirty_recipe("open another one"):
            return
        try:
            self.load_recipe_path(path)
        except Exception as exc:
            if isinstance(exc, FileNotFoundError) and not unsaved and os.path.isdir(Path(path).anchor):
                self._remember_vehicle(path, forget=True)       # it is gone, and not just its drive or server
            self._show_error(exc)
            return
        if unsaved:
            self._draft_path, self._recipe_path = Path(path), None
            self._point_files |= {file for file in map(Path, (
                self.model.values.point_locations_csv, self.model.values.line_locations_csv)) if _same_path(
                    file.parent, self._draft_path.parent)}
            self._update_title()
        else:
            self._remember_vehicle(self._recipe_path)

    def load_recipe_path(self, path, *, refresh=True):
        """Show a saved vehicle, and read the CSVs of its points and lines."""

        if self.job_is_running():
            raise RuntimeError("Wait for the current operation before opening a vehicle.")
        loaded = read_feature_assembly_recipe(path)
        self._show_vehicle(loaded.values, path=loaded.path)
        if loaded.result_is_current:            # which parts the points and lines use is read later
            every = self._file_stamps([("", file) for file in all_files(self.model.values)])
            self._result_stamp = self._stamp_of_result(), {**every, **self._file_stamps()}
        self._start_draft()
        if loaded.changed_files:
            self._opened_notes = (f"{_short_list(loaded.changed_files)} changed since this vehicle was saved.",)
            self._announce(self._opened_notes[0])
        self._read_placements(refresh)
        return loaded

    def _show_vehicle(self, values, *, path):
        """Fill in the form from ``values``. ``path`` is the file that holds them, or None."""

        previous_preview = self._preview_is_current
        self._loading_recipe = True
        try:
            self.model, self._held_placements = FeatureAssemblyFormModel(values), {}
            values = self.model.values
            self.base_picker.set_path(values.base_grim)
            self.surface_picker.set_path(values.surface_mesh)
            self.output_picker.set_path(values.output_grim)
            # Units that were not chosen are asked for only where they count.
            placed = values.point_locations_csv or values.line_locations_csv
            coordinate_index = self.coordinate_units.findData(
                values.coordinate_units or ("" if placed else "inches")
            )
            surface_index = self.surface_units.findData(
                values.surface_units or ("" if values.surface_mesh else "inches"))
            self.coordinate_units.setCurrentIndex(coordinate_index)
            self.surface_units.setCurrentIndex(surface_index)
            self.flip_normals.setChecked(values.flip_surface_normals)
            self.shadow.setChecked(values.shadow)
            self.body_turn.setText(
                "" if values.body_turn_deg is None else format(values.body_turn_deg, ".17g")
            )
            if values.body_turn_deg:
                self.body_more_section.header.setChecked(True)
            for key, control in self.study_fields.items():
                selected = getattr(values, key)
                control.setText(format_study_samples(selected))
            self.skin_tol.setValue(values.skin_tol_m / UNIT_SCALE_M["inches"])
            self.phase_tol.setValue(values.skin_phase_tol_deg)
            self.normal_tol.setValue(values.normal_tol_deg)
            self.shadow_bias.setText(
                "" if values.shadow_bias_m is None else format(values.shadow_bias_m / UNIT_SCALE_M["inches"], ".17g")
            )
            # Display saved mappings immediately, while readiness still
            # requires the authoritative CSV re-scan before validation.
            for kind in ("point", "line"):
                datasets = getattr(values, f"{kind}_datasets")
                self._mapping_editor(kind).set_dataset_ids(
                    tuple(datasets), datasets, getattr(values, f"{kind}_response_settings"))
            if any(settings.get(key, LINE_RESPONSE_DEFAULTS[key]) != LINE_RESPONSE_DEFAULTS[key]
                   for settings in values.line_response_settings.values() for key in LINE_ADVANCED):
                self.line_advanced_section.header.setChecked(True)
            self.spatial_feature_filter.clear()
            self.part_eyes.set_hidden(())
            self._forget_folder_view()
            self._recipe_path, self._recipe_dirty, self._result_stamp, self._built_from = path, False, None, None
            self._recorded_output, self._opened_notes = values.output_grim, ()
            self._saved_output = ""
            self._preview_is_current = False
            self._validated_plan_current = False
            self._validation_warning_count = 0
            self._refresh_spatial_feature_tree()
            self._clear_validation_qa("Not checked since the vehicle was opened.")
            self._update_title()
            self._update_workflow_readiness()
        finally:
            self._loading_recipe = False

        self._drop_point_files()
        self.vehicle_opened.emit()
        if previous_preview:
            self.preview_stale.emit()
        self.status_changed.emit("")

    def _read_placements(self, refresh=True):
        """Read the points and lines of the vehicle that was just filled in."""

        values = self.model.values
        placed = [path for path in (values.point_locations_csv, values.line_locations_csv) if path]
        if refresh and placed and all(
                is_there(_resolved_user_path(path, base_dir=values.base_dir)) for path in placed):
            try:
                coerce_feature_workflow(self._service)
            except (RuntimeError, TypeError):
                pass
            else:
                self.refresh_dataset_ids()
                return
        self._schedule_geometry_preview()       # nothing is placed at points: the view shows the body

    # ---- save --------------------------------------------------------------

    def _hold_placements(self):
        """Keep what the files of the points and lines hold, for the case that one of them is deleted."""

        values = self.model.values
        for kind in PLACED:
            placed = getattr(values, f"{kind}_locations_csv")
            source = _resolved_user_path(placed, base_dir=values.base_dir) if placed else None
            try:
                found = source.stat() if source else None
                stamp = found and (str(source), found.st_size, found.st_mtime_ns)
                if stamp and stamp != self._held_placements.get(kind, (None,))[0] and found.st_size <= MAX_SOURCE_BYTES:
                    self._held_placements[kind] = stamp, source.read_bytes()
            except OSError:
                pass

    def _restore_placements(self):
        """Read the points or lines from a file of GRIM's own if theirs was deleted while the vehicle is open."""

        values = self.model.values
        for kind, (stamp, content) in self._held_placements.items():
            placed = getattr(values, f"{kind}_locations_csv")
            if not placed:
                continue
            source = _resolved_user_path(placed, base_dir=values.base_dir)
            if str(source) == stamp[0] and not is_there(source):
                folder = self._draft_path.parent
                folder.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(
                        prefix=f"vehicle_{kind}_", suffix=".csv", dir=folder, delete=False) as stream:
                    stream.write(content)
                self._point_files.add(Path(stream.name))
                self.model.read_from(kind, stream.name)
                self._set_recipe_dirty(result_too=False)

    def save_recipe_path(self, path):
        """Save the vehicle as it is on the form."""

        if self.job_is_running():
            raise RuntimeError("Wait for the current operation before saving the vehicle.")
        self._restore_placements()
        self._read_files_again()
        self._pull_values()
        saved = self._save_to(path)
        (self._announce if self._geometry_preview_pending else self.status_changed.emit)(f"Saved {saved.name}.")
        return saved

    def _save_to(self, path):
        saved = save_vehicle(self.model.values, path, built=bool(self._result_files()))
        for kind in PLACED:                 # not those of the vehicle that it was opened from
            if getattr(self.model.values, f"{kind}_locations_csv"):
                self.model.read_from(kind, saved_files(saved)[kind])
        self._hold_placements()
        self._recipe_path, self._recipe_dirty = saved, False
        self._recorded_output = self.model.values.output_grim
        self._update_title()
        try:                    # what was kept while there was no file yet has done its part
            self._draft_path.unlink(missing_ok=True)
        except OSError:
            pass
        self._drop_point_files()
        return saved

    def _drop_point_files(self, *, in_use=True):
        """Delete the points and lines that this window wrote in GRIM's own folder and that nothing needs anymore.

        The vehicle needs its own while it is open (``in_use``), also those that it was checked and built
        with, and so does one that is kept for **Recent**.
        """

        values = self.model.values
        needed = [str(values.point_locations_csv), str(values.line_locations_csv), *(
            file for plan in (self.model.prepared_plan, self.model.built_plan)
            for file in getattr(plan, "prepared_source_sha256", ()))] if in_use else []
        left = {path for path in self._point_files if not any(path.name in each for each in needed)}
        if not left:
            return
        try:
            needed = [path.read_text(encoding="utf-8")
                      for path in self._draft_path.parent.glob("*" + FEATURE_RECIPE_SUFFIX)]
        except (OSError, ValueError):
            return                              # it is not known what that one needs
        for path in left:
            if not any(path.name in each for each in needed):
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    continue                    # it is tried again later
                self._point_files.discard(path)

    def _drop_last_point_files(self):
        self._drop_point_files(in_use=False)

    def _save_vehicle(self):
        if self._recipe_path is None:
            self._save_vehicle_as()
            return
        try:
            self._remember_vehicle(self.save_recipe_path(self._recipe_path))
        except Exception as exc:
            self._show_error(exc)

    def _save_vehicle_as(self):
        from PySide6.QtWidgets import QFileDialog, QMessageBox

        output = self.output_picker.path()
        proposed = self._recipe_path or (
            built_vehicle(Path(output).expanduser()) if output else self._folder() / f"vehicle{FEATURE_RECIPE_SUFFIX}")
        path, _ = QFileDialog.getSaveFileName(self, "Save the vehicle", str(proposed), VEHICLE_FILTER)
        if not path:
            return
        dirty = self._recipe_dirty
        try:
            target = _recipe_target_path(path)
            if not _same_file(path, str(target)) and target.exists() and QMessageBox.question(
                    self, "Replace the vehicle?", f"{target.name} exists already. Replace it?"
                    ) != QMessageBox.StandardButton.Yes:
                return
            self._pull_values()
            self.output_picker.set_path(self._output_of(target))
            self._remember_vehicle(self.save_recipe_path(target))
            if self.output_picker.path() != output:
                self._saved_output, self._result_stamp = "", None       # the vehicle of this name is not built yet
        except Exception as exc:
            self.output_picker.set_path(output)
            self._recipe_dirty = dirty
            self._show_error(exc)
        self._update_workflow_readiness()

    def _save_copy(self):
        """Ask for a new folder, and save the vehicle in it with all its files. The open vehicle stays the open one."""

        from PySide6.QtWidgets import QFileDialog

        try:
            self._pull_values()
        except ValueError as exc:
            self._show_error(exc)
            return
        self._restore_placements()
        output = self.output_picker.path()
        near = self._recipe_path or (built_vehicle(Path(output).expanduser()) if output else None)
        name = vehicle_name(near) if near else "vehicle"
        first = proposed = str((near.parent if near else self._folder()) / f"{name} files")
        number = 2
        while os.path.exists(proposed):         # the window would open in it, and the copy would land there
            proposed, number = f"{first} {number}", number + 1
        folder, _ = QFileDialog.getSaveFileName(self, "Name a new folder for the copy", proposed, "New folder (*)")
        if folder:
            values, result = copy.deepcopy(self.model.values), self._result_files()
            self._start_operation("copy", lambda: copy_with_files(values, folder, name, result=result))

    def _copy_saved(self, result):
        saved, missing = result
        self._remember_vehicle(saved)
        output = self._stamp_of_result()[0] and not self._result_files()        # there, but from before a change
        self._announce(f"Saved {saved.parent.name} " + (
            f"without {_short_list(missing)}: not found." if missing else "with all files of the vehicle.") + (
            " The result is not in it: build the vehicle again first." if output else ""))

    def _same_output(self, one, other):
        paths = [_normalized_grim_output_path(path, base_dir=self.model.values.base_dir)
                 for path in (one, other) if path]
        return len(paths) == 2 and _path_key(paths[0]) == _path_key(paths[1])

    def _output_of(self, target):
        """Where the result goes once the vehicle is saved in ``target``: under the same name.

        So a copy of a vehicle does not replace the result of the first one. A name that the user gave the
        result since stays, and so does one that is that of an input.
        """

        values, before = self.model.values, self._recipe_path
        output = values.output_grim
        if before is None:
            own = not output or bool(values.base_grim) and self._same_output(output, proposed_output(values.base_grim))
        else:
            own = not _same_file(str(before), str(target)) and self._same_output(output, self._recorded_output)
        if not own:
            return output
        beside = before is None or _path_key(Path(output).parent) == _path_key(before.parent)
        folder = target.parent if beside else Path(output).parent
        inputs = {_path_key(_resolved_user_path(path, base_dir=values.base_dir)) for path in all_files(values)}
        for name in (f"{vehicle_name(target)}.grim", f"{vehicle_name(target)}_vehicle.grim"):
            if _path_key(folder / name) not in inputs:
                return str(folder / name)
        return output

    def _vehicle_of(self, output):
        """The file that the vehicle is saved in with a result.

        Its own one, or a new one beside the result where that has another name than the one before.
        """

        if self._recipe_path is not None and (
                not self._recorded_output or self._same_output(output, self._recorded_output)):
            return self._recipe_path
        return built_vehicle(output)

    def _save_with_result(self, output):
        """Save the vehicle after a build; what went wrong with that, in words."""

        try:
            self._remember_vehicle(self._save_to(self._vehicle_of(output)))
        except Exception as exc:
            return f"The vehicle itself was not saved: {in_words(exc)}"
        return ""

    def _start_draft(self):
        """Another vehicle is kept in another file while it is not saved."""

        self._draft_path = self._draft_path.with_name(uuid.uuid4().hex + FEATURE_RECIPE_SUFFIX)

    def _keep_unsaved(self):
        """Keep a vehicle that has no file yet, for **Recent**."""

        try:
            self._pull_values()
        except ValueError:
            pass                                # what can't be read, such as a number typed by halves, stays as it was
        if all_files(self.model.values):
            self._restore_placements()
            self._draft_path.parent.mkdir(parents=True, exist_ok=True)
            write_feature_assembly_recipe(self.model.values, self._draft_path, include_source_manifest=False)
        self._recipe_dirty = False

    def _confirm_dirty_recipe(self, action):
        """Whether to go on: unsaved changes are saved, kept, or given up by the user."""

        from PySide6.QtWidgets import QMessageBox

        typed = self.focusWidget()
        if typed is not None:
            typed.clearFocus()                  # what is still being typed counts, too
        self._take_folder_name()
        if not self._recipe_dirty:
            return True
        if self._recipe_path is None:
            try:
                self._keep_unsaved()
                return True
            except Exception as exc:
                self._show_error("The vehicle could not be kept: " + in_words(exc))
                return False
        answer = QMessageBox.warning(
            self, "Save the vehicle?",
            f"{vehicle_name(self._recipe_path)} has changes that are not saved. Save them before you {action}?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Save:
            self._save_vehicle()
            return not self._recipe_dirty
        return answer == QMessageBox.StandardButton.Discard     # the changes go with the vehicle, once it is replaced

    # ---- files that were moved ---------------------------------------------

    def files_to_find(self):
        """Those files of the body and of the parts in use that are not where they were."""

        from dataclasses import replace

        values, model = self.model.values, self.model
        used = lambda kind, names: {
            name: path for name, path in getattr(values, f"{kind}_datasets").items() if name in names}
        return missing_files(replace(
            values, point_datasets=used("point", model.active_point_dataset_ids()),
            line_datasets=used("line", model.active_line_dataset_ids()),
            rings=model.active_rings(), pieces=model.active_pieces(), point_sources={}, line_sources={}))

    def _find_files(self):
        from PySide6.QtWidgets import QFileDialog

        missing = self.files_to_find()
        near = next((folder for path in missing for folder in Path(path).parents if os.path.isdir(folder)), Path.cwd())
        folder = QFileDialog.getExistingDirectory(self, f"Find {_short_names(missing)}", str(near))
        if folder:
            self.find_files(folder)

    def find_files(self, folder):
        """Take every missing file from a folder, or from the folders in it, by its name."""

        from PySide6.QtCore import Qt

        self.setCursor(Qt.WaitCursor)
        try:
            self._ensure_vehicle_editable()
            self._pull_values()
            missing = missing_files(self.model.values)
            if not missing:                     # they are back where they were
                self._read_files_again()
                return
            path, recorded = self._recipe_path, self._recorded_output
            saved = files_as_saved(path) if path is not None and is_there(path) else {}
            found, unclear, whole = find_by_name(
                missing, folder, is_another=used_by_others(self.model.values, missing, saved))
            changed = changed_since_saved(saved, found)
            if found:
                self._show_vehicle(with_other_paths(
                    self.model.values, lambda path: found.get(path, path)), path=path)
                self._recorded_output = recorded
                self._set_recipe_dirty()
        except Exception as exc:
            self._show_error(exc)
            return
        finally:
            self.unsetCursor()
        place = Path(folder).name or str(folder)            # a drive has no name
        told = " ".join(filter(None, (
            f"Several files are named {_short_list(unclear)}. Choose the right one in its part." if unclear else "",
            f"{place} has too many files to look through. Choose a folder in it."
            if not whole and len(found) < len(missing) else
            "" if found or unclear else f"None of the missing files is in {place}.",
            f"{_short_list(changed)} changed since this vehicle was saved." if changed else "")))
        if found:
            self._opened_notes = (told,) if told else ()
            self._read_placements()
        if told:
            self._announce(told)
