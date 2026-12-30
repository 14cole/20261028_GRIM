"""Keeps the entries of the Solver page from one start to the next."""
import json
from operator import attrgetter

try:
    from PySide6.QtWidgets import QCheckBox, QComboBox, QLineEdit
except ImportError:
    from PySide2.QtWidgets import QCheckBox, QComboBox, QLineEdit  # type: ignore

_REMEMBERED = "ghost/solver-entries-v2"        # v1 has the mesh choices from before the fixed mesh became the usual one
_OPTIONS = ("twod_options_widget", "bistatic_options_widget")
_ADVANCED = ("cmb_accuracy_target", "edit_cfie_alpha", "bor_options_widget.quadrature", *(
    f"{options}.{name}" for options in _OPTIONS
    for name in ("factorization", "mesh", "enforce_mesh_density", "grading")))
_ENTRIES = ("cmb_units", "chk_export_after_solve",
            "cmb_freq_mode", "edit_freq_list", "edit_freq_start", "edit_freq_stop", "edit_freq_step",
            "cmb_obs_mode", "edit_obs_angles", "edit_obs_start", "edit_obs_stop", "edit_obs_step", *(
                f"{options}.{name}" for options in _OPTIONS
                for name in ("order", "density_mode", "panels_per_wavelength", "panels_per_primitive")), *_ADVANCED)


def _value(entry):
    if isinstance(entry, QComboBox):
        return entry.currentText()
    if isinstance(entry, QCheckBox):
        return entry.isChecked()
    return entry.text() if isinstance(entry, QLineEdit) else entry.value()


def _enter(entry, value):
    """Enter a kept value. A choice that is no longer offered leaves the entry as it is."""
    if isinstance(entry, QComboBox):
        if (index := entry.findText(value)) >= 0:
            entry.setCurrentIndex(index)
    elif isinstance(entry, QCheckBox):
        entry.setChecked(value)
    elif isinstance(entry, QLineEdit):
        entry.setText(value)
    else:
        entry.setValue(value)


class RememberedEntries:
    """For the Solver page: ``use_settings`` enters what was entered last, and keeps it from then on."""

    _settings = None                            # the QSettings that keeps the entries, if any does

    def use_settings(self, settings):
        self._settings = settings
        if settings is None:
            return
        try:
            last = json.loads(settings.value(_REMEMBERED))
            _enter(self.cmb_solver_kind, last["solver"])
            _enter(self.cmb_scatter_mode, last["scattering"])
            for scattering, (mode, *values) in last["azimuths"].items():
                self._azimuth_entries[scattering] = (int(mode), *map(str, values))
            self._enter_azimuths()
            _enter(self.cmb_outline, last.get("outline", ""))
            for outline, (mode, *values) in last.get("elevations", {}).items():
                self._elevation_entries[outline] = (int(mode), *map(str, values))
            self._enter_elevations()
            for kind, workflow in last["mesh"].items():
                if self.cmb_mesh_workflow.findData(workflow) >= 0:
                    self._mesh_workflow_by_kind[kind] = workflow
            self.cmb_mesh_workflow.setCurrentIndex(
                self.cmb_mesh_workflow.findData(self._mesh_workflow_by_kind[self._mesh_workflow_kind]))
            usual = self._entries(_ADVANCED)
            for name, value in last["entries"].items():
                _enter(attrgetter(name)(self), value)
            # A setting there that changes the result does not stay out of sight.
            self.btn_tools.setChecked(self._entries(_ADVANCED) != usual)
        except (AttributeError, KeyError, TypeError, ValueError):
            pass                                # nothing was kept, or by another version

    def _entries(self, names):
        return {name: _value(attrgetter(name)(self)) for name in names}

    def _remember(self):
        """Keep the entries for the next start."""
        if self._settings is not None:
            self._settings.setValue(_REMEMBERED, json.dumps(dict(
                solver=self.cmb_solver_kind.currentText(), scattering=self.cmb_scatter_mode.currentText(),
                azimuths={**self._azimuth_entries, self._azimuths_of: self._azimuths_entered()},
                outline=self.cmb_outline.currentText(),
                elevations={**self._elevation_entries, self._elevations_of: self._elevations_entered()},
                mesh={**self._mesh_workflow_by_kind, self._mesh_workflow_kind: self.cmb_mesh_workflow.currentData()},
                entries=self._entries(_ENTRIES))))

    def hideEvent(self, event):
        super().hideEvent(event)
        self._remember()
