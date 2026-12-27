"""Qt presentation and compatibility exports for coherent feature assembly.

The physics and placement validation deliberately do not live here.
``FeatureWorkflowAdapter`` accepts the authoritative GHOST
``feature_workflow`` module (or a compatible injected service), while
``FeatureAssemblyFormModel`` keeps request construction testable without Qt or
GHOST on the import path.  The fixed CSV headers are mirrored here only so the
GUI can explain the contract and write blank templates before a backend is
connected; GHOST remains the authoritative parser.

Preview visibility is intentionally absent from the request model.  Hiding a
point or line group in the Assembly 3-D view must never remove that response
from the coherent physical assembly.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from functools import lru_cache
import hashlib
import inspect
import io
import json
import math
import os
from pathlib import Path
import struct
import tempfile
import threading
import uuid
from typing import Any, Callable, Iterable, Mapping, Protocol, runtime_checkable
import zipfile


from GRIM_Backend.assembly.model import (
    ASSEMBLY_REVIEW_LARGE_MESH_SHADOW_RAYS,
    ASSEMBLY_REVIEW_LARGE_MESH_TRIANGLES,
    ASSEMBLY_REVIEW_LINE_FIELD_CELLS,
    ASSEMBLY_REVIEW_POINT_FIELD_CELLS,
    ASSEMBLY_REVIEW_RADAR_GRID_CELLS,
    ASSEMBLY_REVIEW_SHADOW_RAYS,
    AssemblyWorkEstimate,
    BaseGrimPreflight,
    DEFAULT_NORMAL_TOL_DEG,
    DEFAULT_SKIN_PHASE_TOL_DEG,
    DEFAULT_SKIN_TOL_MM,
    FEATURE_RECIPE_HASH_LIMIT_BYTES,
    FEATURE_RECIPE_SCHEMA,
    FEATURE_RECIPE_SUFFIX,
    FEATURE_RECIPE_VERSION,
    FEATURE_SELECTION_DISPLAY_ID_LIMIT,
    FeatureAssemblyFormModel,
    FeatureAssemblyValues,
    FeatureBuildDispatch,
    FeatureWorkflowAdapter,
    LINE_PLACEMENT_COLUMNS,
    LINE_PLACEMENT_EXAMPLE,
    LoadedDatasetEntry,
    LoadedFeatureAssemblyRecipe,
    POINT_PLACEMENT_COLUMNS,
    POINT_PLACEMENT_EXAMPLE,
    SURFACE_MESH_FILTER,
    SURFACE_MESH_SUFFIXES,
    SurfaceBindingReadiness,
    UNIT_ABBREVIATIONS,
    UNIT_CHOICES,
    UNIT_SCALE_M,
    VALIDATION_PROFILES,
    WORKLOAD_REVIEW_WARNING_PREFIX,
    _BASE_GRIM_REQUIRED_KEYS,
    _DatasetDiscovery,
    _FeatureWorkflowModule,
    _FileFingerprint,
    _PREVALIDATION_LINE_PIECES_PER_SEGMENT,
    _PreparedPlanCache,
    _VerifiedInputPreview,
    _axis_size,
    _callable_accepts_keyword,
    _callable_accepts_runtime_hooks,
    _callable_key,
    _clean_path,
    _coerce_loaded_dataset_catalog,
    _coerce_loaded_dataset_entry,
    _entry_value,
    _features_only_grim_output_path,
    _fingerprint_file,
    _format_binary_bytes,
    _normalized_grim_output_path,
    _npy_member_vector_count,
    _path_key,
    _paths_alias,
    _preflight_base_grim_zip,
    _publication_snapshot,
    _published_during_execution,
    _recipe_absolute_path,
    _recipe_id_set,
    _recipe_relative_path,
    _recipe_source_items,
    _recipe_string_mapping,
    _recipe_target_path,
    _require_finite_nonnegative,
    _requirements_count,
    _requirements_ids,
    _requirements_line_instances,
    _requirements_point_instances,
    _resolved_user_path,
    _response_summary_cached,
    _surface_binding_identity_key,
    _surface_binding_sidecar_path,
    _surface_dimensions_summary,
    _surface_mesh_triangle_hint_cached,
    _surface_preview_identity_key,
    assembly_build_confirmation_required,
    assess_surface_binding_readiness,
    coerce_feature_workflow,
    estimate_assembly_workload,
    estimate_validated_assembly_plan_workload,
    feature_assembly_recipe_payload,
    format_assembly_work_estimate,
    format_study_samples,
    parse_study_samples,
    placement_csv_template_text,
    preflight_base_grim,
    read_feature_assembly_recipe,
    response_brief,
    response_summary,
    solved_mesh,
    surface_mesh_triangle_hint,
    write_feature_assembly_recipe,
    write_placement_csv_template,
)
from GRIM_Backend.assembly.skin_view import solid_skin
from GRIM_Backend.assembly.vehicle_builder import VehicleBuilderMixin
from GRIM_Backend.assembly.vehicle_ui import VehicleAssemblyUiMixin, _short_list, part_label
from GRIM_Backend.assembly.values import LINE_RESPONSE_DEFAULTS, normalize_response_settings, parse_nose_azimuth


_GUI_IMPORT_ERROR: Exception | None = None
try:  # Keep the model importable on headless/minimal installations.
    from PySide6.QtCore import QObject, QThread, QTimer, Qt, Signal, Slot
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QApplication,
        QCheckBox,
        QDialog,
        QDialogButtonBox,
        QFileDialog,
        QFormLayout,
        QGroupBox,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QMenu,
        QMessageBox,
        QProgressBar,
        QPushButton,
        QSizePolicy,
        QTableWidget,
        QTableWidgetItem,
        QToolButton,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
        QWidget,
    )
    from GRIM_Backend.ui.no_wheel import NoWheelComboBox, NoWheelDoubleSpinBox
except (ImportError, RuntimeError) as exc:  # pragma: no cover - environment-specific
    _GUI_IMPORT_ERROR = exc


GUI_AVAILABLE = _GUI_IMPORT_ERROR is None
DEFAULT_VEHICLE_NAME = "Vehicle feature assembly"


if GUI_AVAILABLE:

    class _OperationWorker(QObject):
        succeeded = Signal(object)
        failed = Signal(str)
        cancelled = Signal(str)
        progress = Signal(int, str)

        def __init__(
            self,
            operation: Callable[..., Any],
            *,
            cooperative: bool = False,
        ) -> None:
            super().__init__()
            self._operation = operation
            self._cooperative = bool(cooperative)
            self._cancel_event = threading.Event()
            self._last_percent = -1

        def request_cancel(self) -> None:
            """Thread-safe direct call from the GUI thread."""

            self._cancel_event.set()

        def is_cancelled(self) -> bool:
            return self._cancel_event.is_set()

        def report_progress(self, done: int, total: int, message: str) -> None:
            count = max(1, int(total))
            percent = max(0, min(100, int(round(100.0 * int(done) / count))))
            # Avoid flooding the Qt event queue on dense direction grids.
            if percent != self._last_percent or percent in (0, 100):
                self._last_percent = percent
                self.progress.emit(percent, str(message))

        @Slot()
        def run(self) -> None:
            try:
                result = (
                    self._operation(self.is_cancelled, self.report_progress)
                    if self._cooperative
                    else self._operation()
                )
            except InterruptedError as exc:
                self.cancelled.emit(
                    str(exc) or "Feature assembly canceled; existing output kept."
                )
            except Exception as exc:  # The UI reports authoritative validation errors.
                self.failed.emit(str(exc) or type(exc).__name__)
            else:
                self.succeeded.emit(result)


    def _drawn_ahead(result: Any) -> Any:
        """Prepare the picture of a large body in the worker, or the window would wait for it."""

        triangles = getattr(getattr(result, "preview", result), "surface_triangles_cad_m", None)
        if triangles is not None:
            solid_skin(triangles)
        return result


    class _DisclosureSection(QWidget):
        """Small local disclosure; avoids importing the shell and a Qt cycle."""

        def __init__(
            self,
            title: str,
            parent: QWidget | None = None,
            *,
            expanded: bool = False,
        ) -> None:
            super().__init__(parent)
            self._title = str(title)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            self.header = QToolButton(self)
            self.header.setObjectName("sectionHeader")
            self.header.setCheckable(True)
            self.header.setChecked(bool(expanded))
            self.header.setCursor(Qt.CursorShape.PointingHandCursor)
            self.header.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
            )
            self.body = QWidget(self)
            self.body.setObjectName("sectionBody")
            self.body_layout = QVBoxLayout(self.body)
            self.body_layout.setContentsMargins(8, 8, 8, 8)
            self.body_layout.setSpacing(6)
            layout.addWidget(self.header)
            layout.addWidget(self.body)
            self.header.toggled.connect(self._sync)
            self._sync(bool(expanded))

        def _sync(self, expanded: bool) -> None:
            self.header.setText(("−  " if expanded else "+  ") + self._title)
            self.body.setVisible(bool(expanded))

        def set_title(self, title: str) -> None:
            self._title = str(title)
            self._sync(self.header.isChecked())

        def addWidget(self, widget: QWidget, stretch: int = 0) -> None:
            self.body_layout.addWidget(widget, stretch)

        def addLayout(self, layout: Any, stretch: int = 0) -> None:
            self.body_layout.addLayout(layout, stretch)


    class _ChooseResponseButton(QPushButton):
        """Lists the loaded datasets and Browse…; with nothing loaded a click is Browse… itself."""

        path_selected = Signal(str)
        browse_requested = Signal()

        def __init__(self, parent: QWidget | None = None) -> None:
            super().__init__("Choose…", parent)
            self._list = QMenu(self)
            self.clicked.connect(self._clicked)

        def set_catalog(
            self, entries: tuple[LoadedDatasetEntry, ...]
        ) -> None:
            self._list.clear()
            for entry in sorted(entries, key=lambda entry: not entry.usable_path):
                path = entry.usable_path
                text = Path(path).name if path else entry.unavailable_reason
                if not path or entry.name not in (text, Path(path).stem):
                    text = f"{entry.name} — {text}"
                action = self._list.addAction(text.replace("&", "&&"))
                action.setStatusTip(path)
                action.setEnabled(bool(path))
                action.triggered.connect(
                    lambda _checked=False, path=path: self.path_selected.emit(path)
                )
            self._list.addSeparator()
            self._list.addAction("Browse…").triggered.connect(
                lambda _checked=False: self.browse_requested.emit()
            )
            self.setMenu(self._list if entries else None)

        def _clicked(self) -> None:
            if self.menu() is None:
                self.browse_requested.emit()


    class _PathPicker(QWidget):
        editing_finished = Signal()

        def __init__(
            self,
            *,
            caption: str,
            file_filter: str,
            save: bool = False,
            allow_loaded_dataset: bool = False,
            parent: QWidget | None = None,
        ) -> None:
            super().__init__(parent)
            self.caption = caption
            self.file_filter = file_filter
            self.save = bool(save)
            self.edit = QLineEdit(self)
            self.button = _ChooseResponseButton(self) if allow_loaded_dataset else QPushButton("Browse…", self)
            self.button.setAutoDefault(False)
            layout = QHBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(self.edit, 1)
            layout.addWidget(self.button)
            if allow_loaded_dataset:
                self.button.path_selected.connect(self._use_loaded_path)
                self.button.browse_requested.connect(self._browse)
            else:
                self.button.clicked.connect(self._browse)
            self.edit.editingFinished.connect(self.editing_finished.emit)

        def path(self) -> str:
            return self.edit.text().strip()

        def set_path(self, path: str) -> None:
            self.edit.setText(_clean_path(path))

        def set_loaded_dataset_catalog(
            self, entries: tuple[LoadedDatasetEntry, ...]
        ) -> None:
            self.button.set_catalog(entries)

        @Slot(str)
        def _use_loaded_path(self, path: str) -> None:
            self.set_path(path)
            self.editing_finished.emit()

        def _browse(self) -> None:
            start = self.path()
            if self.save:
                path, _ = QFileDialog.getSaveFileName(
                    self, self.caption, start, self.file_filter
                )
            else:
                path, _ = QFileDialog.getOpenFileName(
                    self, self.caption, start, self.file_filter
                )
            if not path:
                return
            if self.save and Path(path).suffix == "":
                path += ".grim"
            self.set_path(path)
            self.editing_finished.emit()


    class _SurfaceBindingDialog(QDialog):
        """Small attestation form for one exact external body/mesh pair."""

        def __init__(
            self,
            parent: QWidget,
            *,
            geometry_id: str = "",
            attestation_case_id: str = "",
        ) -> None:
            super().__init__(parent)
            self.setWindowTitle("Bind clean-body solve to surface mesh")
            self.setModal(True)
            layout = QVBoxLayout(self)
            explanation = QLabel(
                "Create the canonical reviewed registration record for the exact "
                "clean-body GRIM, selected mesh bytes, and selected mesh units.",
                self,
            )
            explanation.setWordWrap(True)
            layout.addWidget(explanation)
            form = QFormLayout()
            self.geometry_id_edit = QLineEdit(self)
            self.geometry_id_edit.setPlaceholderText("Example: vehicle-door-mesh-r7")
            self.geometry_id_edit.setText(str(geometry_id))
            self.case_id_edit = QLineEdit(self)
            self.case_id_edit.setPlaceholderText("Example: solver-registration-042")
            self.case_id_edit.setText(str(attestation_case_id))
            form.addRow("Team geometry revision ID:", self.geometry_id_edit)
            form.addRow("Reviewed registration / case ID:", self.case_id_edit)
            layout.addLayout(form)
            attestation_text = QLabel(
                "Required review: a responsible team member confirmed that this "
                "exact mesh, selected units, CAD axes, and origin match the exact "
                "clean-body solve.",
                self,
            )
            attestation_text.setWordWrap(True)
            layout.addWidget(attestation_text)
            self.attestation = QCheckBox(
                "I attest that the required registration review is complete.", self
            )
            layout.addWidget(self.attestation)
            limitation = QLabel(
                "This records the review and exact file identities; it does not "
                "independently prove electromagnetic or solve-to-CAD correctness.",
                self,
            )
            limitation.setObjectName("featureHint")
            limitation.setWordWrap(True)
            layout.addWidget(limitation)
            self.buttons = QDialogButtonBox(
                QDialogButtonBox.StandardButton.Ok
                | QDialogButtonBox.StandardButton.Cancel,
                parent=self,
            )
            self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
                "Create reviewed binding"
            )
            self.buttons.accepted.connect(self.accept)
            self.buttons.rejected.connect(self.reject)
            layout.addWidget(self.buttons)
            self.geometry_id_edit.textChanged.connect(self._update_accept_enabled)
            self.case_id_edit.textChanged.connect(self._update_accept_enabled)
            self.attestation.toggled.connect(self._update_accept_enabled)
            self._update_accept_enabled()

        def _update_accept_enabled(self, *_args: Any) -> None:
            self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(
                bool(
                    self.geometry_id_edit.text().strip()
                    and self.case_id_edit.text().strip()
                    and self.attestation.isChecked()
                )
            )

        def binding_values(self) -> tuple[str, str]:
            return (
                self.geometry_id_edit.text().strip(),
                self.case_id_edit.text().strip(),
            )


    from GRIM_Backend.assembly.workflow import MappingWorkflowMixin, AssemblyWorkflowMixin

    class _ResponseModelDialog(QDialog):
        """Edit the physical assumptions applied to one supplied response."""

        def __init__(self, kind: str, dataset_id: str, settings: Mapping[str, Any], parent=None):
            super().__init__(parent)
            self.kind = kind
            self.setWindowTitle(f"Response model · {dataset_id}")
            self.resize(460, 340 if kind == "line" else 220)
            layout = QVBoxLayout(self)
            form = QFormLayout()
            layout.addLayout(form)
            self.fields = {}
            if kind == "point":
                self.sidedness = NoWheelComboBox(self)
                self.sidedness.addItem("Front only (flush aperture)", True)
                self.sidedness.addItem("Full supplied pattern", False)
                self.sidedness.setCurrentIndex(0 if settings.get("one_sided", True) else 1)
                form.addRow("Pattern coverage:", self.sidedness)
                help_text = (
                    "Front only discards directions behind the feature's outward normal. "
                    "Full supplied pattern uses backside data when available; it does not "
                    "invent missing angular coverage. Body shadowing is a separate setting "
                    "and can still block either pattern."
                )
            else:
                self.preset = NoWheelComboBox(self)
                self.preset.setMinimumHeight(26)
                self.preset.addItems(["Native 2-D → 3-D convention", "No phase correction", "Custom", "Legacy empirical correction"])
                form.addRow("Phase preset:", self.preset)
                for key, label in (("psi_tm_deg", "TM phase (deg):"), ("psi_te_deg", "TE phase (deg):"), ("grazing_taper_deg", "Fade toward edge-on (deg; 0 = none):")):
                    field = QLineEdit(str(settings.get(key, LINE_RESPONSE_DEFAULTS[key])), self)
                    field.setMinimumHeight(26)
                    self.fields[key] = field
                    form.addRow(label, field)
                    if key != "grazing_taper_deg":
                        field.textEdited.connect(lambda _text: self.preset.setCurrentIndex(2))
                self.slant_correction = QCheckBox("Correct slanted looks (bare-metal features)", self)
                self.slant_correction.setChecked(bool(settings.get("slant_correction", False)))
                self.slant_correction.setToolTip(
                    "For a look slanted along the line, read the response at frequency × "
                    "cos(slant). Exact for a long bare-metal feature; not for coated, "
                    "filled or dielectric ones. The response file must hold lower "
                    "frequencies: half the look frequency covers slants to 60°."
                )
                form.addRow("Slant:", self.slant_correction)
                phase = tuple(float(self.fields[key].text()) for key in ("psi_tm_deg", "psi_te_deg"))
                self.preset.setCurrentIndex(0 if phase == (180, 0) else 3 if phase == (166.9, -9.2) else 1 if phase == (0, 0) else 2)
                self.preset.currentIndexChanged.connect(self._apply_preset)
                help_text = (
                    "Native GHOST 2-D B coefficients require TM 180° and TE 0° for 3-D electric fields. "
                    "These are absolute rotations, applied before projection into radar VV/HH. "
                    "No correction is for already-converted coefficients; legacy preserves historical results. "
                    "The fade weakens the response when it is seen less than that angle above the skin: "
                    "by 6 dB halfway and 20 dB at a fifth. Leave it at 0 to use the response as supplied."
                )
            help_label = QLabel(help_text, self)
            help_label.setWordWrap(True)
            layout.addWidget(help_label)
            self.error_label = QLabel(self)
            self.error_label.setWordWrap(True)
            layout.addWidget(self.error_label)
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
            buttons.accepted.connect(self._accept_settings)
            buttons.rejected.connect(self.reject)
            layout.addWidget(buttons)

        def _apply_preset(self, index):
            if index in (0, 1, 3):
                phases = {0: (180.0, 0.0), 1: (0.0, 0.0), 3: (166.9, -9.2)}[index]
                for key, value in zip(("psi_tm_deg", "psi_te_deg"), phases):
                    self.fields[key].setText(str(value))

        def settings(self):
            raw = ({"one_sided": bool(self.sidedness.currentData())} if self.kind == "point"
                   else {**{key: field.text() for key, field in self.fields.items()},
                         "slant_correction": self.slant_correction.isChecked()})
            return normalize_response_settings({"response": raw}, self.kind)["response"]

        def _accept_settings(self):
            try:
                self.settings()
            except ValueError as exc:
                self.error_label.setText(str(exc))
                return
            self.accept()

    class _DatasetMappingEditor(MappingWorkflowMixin, QWidget):
        mapping_changed = Signal()
        response_settings_changed = Signal()
        catalog_notice = Signal(str)

        def __init__(self, empty_text: str, parent: QWidget | None = None, *, kind: str = "point") -> None:
            super().__init__(parent)
            self.kind = kind
            self._response_settings = {}
            self._model_buttons = {}
            self._empty_text = empty_text
            self._ids: tuple[str, ...] = ()
            self._required_ids: tuple[str, ...] = ()
            self._catalog: tuple[LoadedDatasetEntry, ...] = ()
            self._choose_buttons: dict[str, _ChooseResponseButton] = {}
            self.table = QTableWidget(0, 4, self)
            self.table.setHorizontalHeaderLabels(
                [
                    "Dataset ID",
                    "Response (.grim)",
                    "",
                    "Model",
                ]
            )
            self.table.horizontalHeaderItem(0).setToolTip("dataset_id from the placement CSV")
            self.table.horizontalHeaderItem(1).setToolTip(
                "Coherent OPN − FRD feature response (.grim)"
            )
            self.table.setToolTip(
                "Every dataset_id used by the placement CSV must map to the "
                "matching coherent OPN-FRD .grim response."
            )
            self.table.verticalHeader().setVisible(False)
            self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            self.table.setAlternatingRowColors(True)
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
            header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
            header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
            header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
            self.empty_label = QLabel(empty_text, self)
            self.empty_label.setWordWrap(True)
            self.completeness_label = QLabel(self)
            self.completeness_label.setWordWrap(True)
            self.completeness_label.setObjectName("featureMappingStatus")
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(self.empty_label)
            layout.addWidget(self.table)
            layout.addWidget(self.completeness_label)
            self.suggest_folder_button = QPushButton('Suggest files from library folder…', self)
            self.suggest_folder_button.clicked.connect(self._suggest_library_folder)
            layout.addWidget(self.suggest_folder_button)
            self.response_summary_label = QLabel(self)
            self.response_summary_label.setWordWrap(True)
            self.response_summary_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            layout.addWidget(self.response_summary_label)
            self.table.itemSelectionChanged.connect(self._show_selected_response_summary)
            self.table.cellChanged.connect(self._table_changed)
            self.set_dataset_ids(())

        def _show_selected_response_summary(self):
            row = self.table.currentRow()
            item = self.table.item(row, 1) if row >= 0 else None
            self.response_summary_label.setText(response_summary(item.text()) if item is not None and item.text().strip() else "Select a response row to inspect its grid and field convention.")

        @property
        def dataset_ids(self) -> tuple[str, ...]:
            return self._ids

        def mapping(self) -> dict[str, str]:
            result: dict[str, str] = {}
            for row, dataset_id in enumerate(self._ids):
                item = self.table.item(row, 1)
                result[dataset_id] = "" if item is None else item.text().strip()
            return result

        def response_settings(self) -> dict[str, dict[str, Any]]:
            return {key: dict(value) for key, value in self._response_settings.items() if key in self._ids}

        def set_response_settings(self, dataset_id: str, settings: Mapping[str, Any]) -> None:
            if dataset_id not in self._ids:
                raise KeyError(f"Unknown dataset_id {dataset_id!r}.")
            self._response_settings[dataset_id] = normalize_response_settings({dataset_id: settings}, self.kind)[dataset_id]
            self._update_model_button(dataset_id)
            self.response_settings_changed.emit()

        def _update_model_button(self, dataset_id: str) -> None:
            settings = self._response_settings.get(dataset_id, {})
            if self.kind == "point":
                summary = "Front only" if settings.get("one_sided", True) else "Full pattern"
                tooltip = "Feature pattern coverage, independent of body shadowing."
            else:
                values = {**LINE_RESPONSE_DEFAULTS, **settings}
                phase = (values["psi_tm_deg"], values["psi_te_deg"])
                summary = "Native 2-D → 3-D" if phase == (180, 0) else "Legacy" if phase == (166.9, -9.2) else "No phase offset" if phase == (0, 0) else "Custom phase"
                taper = values["grazing_taper_deg"]
                summary += "" if taper == 0 else f" / fades below {taper:g}°"
                tooltip = f"TM {phase[0]:g}°, TE {phase[1]:g}°. Fade toward edge-on {taper:g}° (0 = none)."
                if values["slant_correction"]:
                    summary += " / slant"
                tooltip += f" Slant correction {'on' if values['slant_correction'] else 'off'}."
            self._model_buttons[dataset_id].setText(summary + "…")
            self._model_buttons[dataset_id].setToolTip(tooltip)

        def _edit_response_settings(self, dataset_id: str) -> None:
            settings = self._response_settings.get(dataset_id, {})
            dialog = _ResponseModelDialog(self.kind, dataset_id, settings, self)
            if dialog.exec() == QDialog.Accepted:
                kept = {key: settings[key] for key in ("mirror", "flip_drawing") if key in settings}
                self.set_response_settings(dataset_id, {**dialog.settings(), **kept})

        def missing_ids(self) -> tuple[str, ...]:
            current = self.mapping()
            return tuple(
                dataset_id
                for dataset_id in self._required_ids
                if not _clean_path(current.get(dataset_id))
            )

        def _update_completeness(self) -> None:
            missing = self.missing_ids()
            if not self._ids:
                self.completeness_label.setText("")
                self.completeness_label.setVisible(False)
            elif missing:
                self.completeness_label.setText(
                    f"○ {len(missing)} response file(s) still required: "
                    + ", ".join(missing)
                )
                self.completeness_label.setVisible(True)
            else:
                self.completeness_label.setText(
                    f"✓ All {len(self._required_ids)} enabled response(s) mapped."
                )
                self.completeness_label.setVisible(True)

        def _table_changed(self, *_args: Any) -> None:
            self._update_completeness()
            self.mapping_changed.emit()

        def set_dataset_ids(
            self,
            dataset_ids: tuple[str, ...] | list[str],
            mapping: Mapping[str, str] | None = None,
            response_settings: Mapping[str, Mapping[str, Any]] | None = None,
        ) -> None:
            existing = self.mapping() if self._ids else {}
            if mapping is not None:
                existing.update({str(key): _clean_path(value) for key, value in mapping.items()})
            self._ids = tuple(str(value) for value in dataset_ids)
            if response_settings is not None:
                self._response_settings = normalize_response_settings(response_settings, self.kind)
            self._response_settings = {key: value for key, value in self._response_settings.items() if key in self._ids}
            self._model_buttons = {}
            self._required_ids = self._ids
            self._choose_buttons = {}
            self.table.blockSignals(True)
            self.table.setRowCount(len(self._ids))
            for row, dataset_id in enumerate(self._ids):
                id_item = QTableWidgetItem(dataset_id)
                id_item.setFlags(
                    id_item.flags() & ~Qt.ItemFlag.ItemIsEditable
                )
                self.table.setItem(row, 0, id_item)
                self.table.setItem(
                    row, 1, QTableWidgetItem(existing.get(dataset_id, ""))
                )
                button = _ChooseResponseButton(self.table)
                button.set_catalog(self._catalog)
                button.path_selected.connect(
                    lambda path, key=dataset_id: self.set_path(key, path)
                )
                button.browse_requested.connect(
                    lambda key=dataset_id: self._browse(key)
                )
                self._choose_buttons[dataset_id] = button
                self.table.setCellWidget(row, 2, button)
                model_button = QPushButton(self.table)
                model_button.clicked.connect(lambda _checked=False, key=dataset_id: self._edit_response_settings(key))
                self._model_buttons[dataset_id] = model_button
                self.table.setCellWidget(row, 3, model_button)
                self._update_model_button(dataset_id)
            self.table.blockSignals(False)
            has_rows = bool(self._ids)
            self.suggest_folder_button.setEnabled(has_rows)
            self.empty_label.setVisible(not has_rows)
            self.table.setVisible(has_rows)
            self.table.setMinimumHeight(112 if has_rows else 0)
            self._update_completeness()

        def set_required_dataset_ids(self, dataset_ids: Iterable[str]) -> None:
            required = tuple(dict.fromkeys(str(value) for value in dataset_ids))
            unknown = sorted(set(required) - set(self._ids))
            if unknown:
                raise ValueError(
                    f"Enabled spatial features reference unknown dataset IDs {unknown}."
                )
            self._required_ids = required
            self._update_completeness()

        def set_loaded_dataset_catalog(
            self, entries: tuple[LoadedDatasetEntry, ...]
        ) -> None:
            self._catalog = tuple(entries)
            for button in self._choose_buttons.values():
                button.set_catalog(self._catalog)

        def set_path(self, dataset_id: str, path: str) -> None:
            try:
                row = self._ids.index(str(dataset_id))
            except ValueError as exc:
                raise KeyError(f"Unknown dataset_id {dataset_id!r}.") from exc
            self.table.item(row, 1).setText(_clean_path(path))

        def _browse(self, dataset_id: str) -> None:
            current = self.mapping().get(dataset_id, "")
            path, _ = QFileDialog.getOpenFileName(
                self,
                f"Choose OPN-FRD response for {dataset_id}",
                current,
                "GRIM response (*.grim);;All files (*)",
            )
            if path:
                self.set_path(dataset_id, path)


    class _SpatialFeatureTree(QTreeWidget):
        """Checkable spatial definition tree, separate from response math."""

        selection_changed = Signal()
        _ROLE_KIND = Qt.ItemDataRole.UserRole
        _ROLE_INSTANCE_ID = Qt.ItemDataRole.UserRole + 1
        _USE_COLUMN = 2

        def __init__(self, parent: QWidget | None = None) -> None:
            super().__init__(parent)
            self.setColumnCount(3)
            self.setHeaderLabels(["Part", "Response", "Use"])
            self.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            self.header().setSectionResizeMode(
                1, QHeaderView.ResizeMode.ResizeToContents
            )
            self.header().setSectionResizeMode(
                2, QHeaderView.ResizeMode.ResizeToContents
            )
            self.headerItem().setToolTip(
                self._USE_COLUMN,
                "Include this spatial feature in preview, physical validation, "
                "response loading, and assembly.",
            )
            self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.setMinimumHeight(190)
            self._syncing = False
            self._filter_text = ""
            self._instance_items: dict[tuple[str, str], QTreeWidgetItem] = {}
            self.itemChanged.connect(self._on_item_changed)

        @staticmethod
        def _search_text(item: QTreeWidgetItem) -> str:
            return " ".join(item.text(column) for column in (0, 1)).casefold()

        def _set_default_expansion(self) -> None:
            """Expand structural roots while leaving response groups compact."""

            for top_index in range(self.topLevelItemCount()):
                body = self.topLevelItem(top_index)
                body.setExpanded(True)
                for kind_index in range(body.childCount()):
                    kind_root = body.child(kind_index)
                    kind_root.setExpanded(True)
                    for dataset_index in range(kind_root.childCount()):
                        kind_root.child(dataset_index).setExpanded(False)

        def set_filter_text(self, text: str) -> None:
            """Filter by instance, dataset ID, or mapped response text.

            Filtering is display-only. Hidden leaves remain part of recursive
            ``Use`` operations and :meth:`excluded_ids`, so searching can never
            silently change assembly membership.
            """

            query = str(text or "").strip().casefold()
            self._filter_text = query

            def visit(item: QTreeWidgetItem, ancestor_matches: bool = False) -> bool:
                own_match = bool(query) and query in self._search_text(item)
                reveal_subtree = ancestor_matches or own_match
                child_visible = False
                for index in range(item.childCount()):
                    child_visible = (
                        visit(item.child(index), reveal_subtree) or child_visible
                    )
                visible = not query or reveal_subtree or child_visible
                item.setHidden(not visible)
                if query and visible and item.childCount():
                    item.setExpanded(True)
                return visible

            for top_index in range(self.topLevelItemCount()):
                visit(self.topLevelItem(top_index))
            if not query:
                self._set_default_expansion()

        @staticmethod
        def _checkable_flags(item: QTreeWidgetItem) -> None:
            item.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsUserCheckable
            )

        def _set_checked(self, item: QTreeWidgetItem, enabled: bool) -> None:
            item.setCheckState(
                self._USE_COLUMN,
                Qt.CheckState.Checked if enabled else Qt.CheckState.Unchecked,
            )

        def _set_subtree(self, item: QTreeWidgetItem, enabled: bool) -> None:
            if item.data(0, self._ROLE_KIND) != "body":
                self._set_checked(item, enabled)
            for index in range(item.childCount()):
                self._set_subtree(item.child(index), enabled)

        def _sync_ancestors(self, item: QTreeWidgetItem | None) -> None:
            current = item
            while current is not None:
                # The body is the required host response, not a switchable
                # feature group. Keep its Use cell labeled ``Required`` while
                # its point/line children summarize their own selections.
                if current.data(0, self._ROLE_KIND) == "body":
                    break
                states = [
                    current.child(index).checkState(self._USE_COLUMN)
                    for index in range(current.childCount())
                ]
                if states:
                    if all(state == Qt.CheckState.Checked for state in states):
                        state = Qt.CheckState.Checked
                    elif all(state == Qt.CheckState.Unchecked for state in states):
                        state = Qt.CheckState.Unchecked
                    else:
                        state = Qt.CheckState.PartiallyChecked
                    current.setCheckState(self._USE_COLUMN, state)
                current = current.parent()

        @Slot(QTreeWidgetItem, int)
        def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
            if self._syncing or column != self._USE_COLUMN:
                return
            if item.data(0, self._ROLE_KIND) == "body":
                return
            state = item.checkState(self._USE_COLUMN)
            self._syncing = True
            try:
                if state in (Qt.CheckState.Checked, Qt.CheckState.Unchecked):
                    enabled = state == Qt.CheckState.Checked
                    for index in range(item.childCount()):
                        self._set_subtree(item.child(index), enabled)
                self._sync_ancestors(item.parent())
            finally:
                self._syncing = False
            self.selection_changed.emit()

        def set_configuration(self, model: FeatureAssemblyFormModel) -> None:
            """Rebuild from parsed descriptors while honoring model exclusions."""
            self._syncing = True
            self.setUpdatesEnabled(False)
            try:
                self.clear()
                self._instance_items.clear()
                body_name = Path(_clean_path(model.values.base_grim)).name
                body = QTreeWidgetItem(
                    ["Body", body_name or "clean-body response not selected", "Required"]
                )
                body.setData(0, self._ROLE_KIND, "body")
                body.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                body.setToolTip(
                    0,
                    "The clean-body response is always required. Feature checkboxes "
                    "control installed-minus-clean deltas added to it.\n"
                    f"Response: {_clean_path(model.values.base_grim) or 'not selected'}\n"
                    f"Surface: {_clean_path(model.values.surface_mesh) or 'embedded/not selected'}\n"
                    f"Surface units: {model.values.surface_units}; "
                    f"flip normals: {bool(model.values.flip_surface_normals)}",
                )
                self.addTopLevelItem(body)

                self._add_kind(
                    model,
                    parent=body,
                    kind="point",
                    label="Point features",
                    descriptors=model.point_instances,
                    mappings=model.values.point_datasets,
                    excluded=model.values.excluded_point_placement_ids,
                )
                self._add_kind(
                    model,
                    parent=body,
                    kind="line",
                    label="Line features",
                    descriptors=model.line_instances,
                    mappings=model.values.line_datasets,
                    excluded=model.values.excluded_line_ids,
                )
                self.set_filter_text(self._filter_text)
            finally:
                self._syncing = False
                self.setUpdatesEnabled(True)

        def _add_kind(
            self,
            model: FeatureAssemblyFormModel,
            *,
            parent: QTreeWidgetItem,
            kind: str,
            label: str,
            descriptors: tuple,
            mappings: Mapping[str, str],
            excluded: set[str],
        ) -> None:
            root = QTreeWidgetItem([f"{label} ({len(descriptors)})", "", ""])
            root.setData(0, self._ROLE_KIND, f"{kind}_root")
            self._checkable_flags(root)
            parent.addChild(root)
            by_dataset: dict[str, list[tuple]] = {}
            for descriptor in descriptors:
                by_dataset.setdefault(str(descriptor[1]), []).append(descriptor)
            for dataset_id, instances in by_dataset.items():
                mapped_path = _clean_path(mappings.get(dataset_id))
                mapped = Path(mapped_path).name or "not mapped"
                group = QTreeWidgetItem(
                    [f"dataset_id: {dataset_id} ({len(instances)})", mapped, ""]
                )
                group.setData(0, self._ROLE_KIND, f"{kind}_dataset")
                group.setToolTip(
                    1,
                    mapped_path or "No OPN-FRD response is mapped for this dataset ID.",
                )
                self._checkable_flags(group)
                root.addChild(group)
                for descriptor in instances:
                    instance_id = str(descriptor[0])
                    suffix = (
                        ""
                        if kind == "point"
                        else f" ({int(descriptor[2])} segment(s))"
                    )
                    leaf = QTreeWidgetItem([instance_id + suffix, "", ""])
                    leaf.setData(0, self._ROLE_KIND, kind)
                    leaf.setData(0, self._ROLE_INSTANCE_ID, instance_id)
                    self._instance_items[(kind, instance_id)] = leaf
                    self._checkable_flags(leaf)
                    self._set_checked(leaf, instance_id not in excluded)
                    group.addChild(leaf)
                self._sync_ancestors(group)
            self._sync_ancestors(root)

        def excluded_ids(self) -> tuple[set[str], set[str]]:
            point_ids: set[str] = set()
            line_ids: set[str] = set()
            iterator = self.invisibleRootItem()
            pending = [iterator.child(index) for index in range(iterator.childCount())]
            while pending:
                item = pending.pop()
                pending.extend(
                    item.child(index) for index in range(item.childCount())
                )
                kind = item.data(0, self._ROLE_KIND)
                instance_id = item.data(0, self._ROLE_INSTANCE_ID)
                if (
                    kind in {"point", "line"}
                    and instance_id
                    and item.checkState(self._USE_COLUMN) == Qt.CheckState.Unchecked
                ):
                    (point_ids if kind == "point" else line_ids).add(
                        str(instance_id)
                    )
            return point_ids, line_ids

        def select_instance(self, kind: str, instance_id: str) -> bool:
            """Reveal and select one QA-linked spatial feature leaf."""

            normalized = str(kind).strip().lower()
            target = str(instance_id).strip()
            if normalized not in {"point", "line"} or not target:
                return False
            item = self._instance_items.get((normalized, target))
            if item is None:
                return False
            self.setCurrentItem(item)
            current = item.parent()
            while current is not None:
                current.setExpanded(True)
                current = current.parent()
            self.scrollToItem(
                item, QAbstractItemView.ScrollHint.PositionAtCenter
            )
            return True


    class FeatureAssemblyPanel(VehicleBuilderMixin, VehicleAssemblyUiMixin, AssemblyWorkflowMixin, QWidget):
        """New-user-facing feature assembly form with background execution."""

        preview_ready = Signal(object)
        preview_stale = Signal(str)
        feature_built = Signal(str)
        build_failed = Signal(str)
        status_changed = Signal(str)
        feature_instance_selected = Signal(str, str)
        comparison_ready = Signal(str, str, str)
        assembly_cleared = Signal()
        # Another saved vehicle takes the place of the current one.
        vehicle_opened = Signal()
        # Kind and name of the part whose settings now show.
        part_selected = Signal(str, str)
        # What an empty 3-D view is waiting for ("" when nothing is missing).
        preview_hint = Signal(str)
        # The drawn geometry still holds, but its placement checks do not.
        checks_stale = Signal()

        def __init__(
            self,
            parent: QWidget | None = None,
            *,
            service: Any = None,
        ) -> None:
            super().__init__(parent)
            self.model = FeatureAssemblyFormModel()
            self._service: Any = service
            self._thread: QThread | None = None
            self._worker: _OperationWorker | None = None
            self._active_kind = ""
            self._discovery_paths: tuple[str, str] | None = None
            self._preview_is_current = False
            self._validated_plan_current = False
            self._validation_warning_count = 0
            self._things_to_check = 0
            self._loaded_dataset_catalog: tuple[LoadedDatasetEntry, ...] = ()
            self._recipe_path: Path | None = None
            self._recipe_dirty = False
            self._recipe_source_warnings: tuple[str, ...] = ()
            self._loading_recipe = False
            self._surface_binding_checked_key: tuple[Any, ...] | None = None
            self._surface_binding_checked: Mapping[str, Any] | None = None
            self._surface_binding_error_key: tuple[Any, ...] | None = None
            self._surface_binding_error = ""
            self._surface_dimensions_key: tuple[Any, ...] | None = None
            self._surface_dimensions_text = ""
            self._current_work_estimate = AssemblyWorkEstimate(available=False)
            self._placement_editors = {}
            self._calculate_pending = False
            self._saved_output = ""
            self._next_requirement = ""
            self._selected_part = ("body", "")
            self._waiting_files: list[Callable[[], None]] = []
            self._using_files = False
            self._csv_errors: list[str] = []
            self._keep_status = False
            self._part_problems: dict[tuple[str, str], str] = {}
            self._offsets: dict[tuple[str, str], Any] = {}      # see surface_offsets
            self._changed_sources: list[str] = []               # see changed_line_sources
            # Placement kinds whose CSV was just chosen, and responses that
            # were then filled in by file name.
            self._match_kinds: set[str] = set()
            self._name_matched: dict[tuple[str, str], str] = {}
            self._geometry_preview_pending = False
            self._geometry_preview_timer = QTimer(self)
            self._geometry_preview_timer.setSingleShot(True)
            self._geometry_preview_timer.setInterval(250)
            self._geometry_preview_timer.timeout.connect(self._try_geometry_preview)
            draft_root = Path(os.environ.get("GRIM_ASSEMBLY_DRAFT_DIR") or
                              str(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "GRIM" / "AssemblyDrafts"))
            self._draft_path = draft_root / (uuid.uuid4().hex + ".assembly.json")
            self._build_ui()
            self.membership_notice = QLabel(self)
            self.membership_notice.setWordWrap(True)
            self.membership_notice.hide()
            self.feature_selection_section.addWidget(self.membership_notice)
            for form in self.findChildren(QFormLayout):
                form.setRowWrapPolicy(QFormLayout.WrapLongRows)

        def _build_ui(self) -> None:
            self.setObjectName("vehicleAssemblyPanel")
            outer = QVBoxLayout(self)
            outer.setContentsMargins(6, 6, 6, 6)
            outer.setSpacing(6)

            self._build_vehicle_header(outer)

            recipe_group = QGroupBox(self)
            recipe_group.setObjectName("featureRecipeBar")
            recipe_layout = QVBoxLayout(recipe_group)
            recipe_layout.setContentsMargins(8, 6, 8, 6)
            recipe_layout.setSpacing(5)
            recipe_fields = QHBoxLayout()
            recipe_fields.addWidget(QLabel("Assembly:"))
            self.recipe_name_edit = QLineEdit(recipe_group)
            self.recipe_name_edit.setPlaceholderText(DEFAULT_VEHICLE_NAME)
            self.recipe_name_edit.setText(DEFAULT_VEHICLE_NAME)
            self.recipe_name_edit.setToolTip(
                "A human-readable name stored in the portable recipe."
            )
            recipe_fields.addWidget(self.recipe_name_edit, 2)
            recipe_fields.addWidget(QLabel("Variant:"))
            self.recipe_variant_edit = QLineEdit(recipe_group)
            self.recipe_variant_edit.setPlaceholderText("Baseline / Option A")
            self.recipe_variant_edit.setText("Baseline")
            self.recipe_variant_edit.setToolTip(
                "Name this exact feature membership for repeatable trade studies."
            )
            recipe_fields.addWidget(self.recipe_variant_edit, 2)
            recipe_layout.addLayout(recipe_fields)
            recipe_actions = QHBoxLayout()
            self.recipe_status_label = QLabel(recipe_group)
            self.recipe_status_label.setObjectName("featureRecipeStatus")
            self.recipe_status_label.setWordWrap(True)
            recipe_actions.addWidget(self.recipe_status_label, 1)
            self.load_recipe_button = QPushButton("Load…", recipe_group)
            self.load_recipe_button.setToolTip(
                "Restore body, placements, response mappings, tolerances, and exact "
                "enabled/disabled feature membership from a versioned recipe."
            )
            recipe_actions.addWidget(self.load_recipe_button)
            self.save_recipe_button = QPushButton("Save", recipe_group)
            self.save_recipe_button.setToolTip(
                "Save changes to the current recipe. Source identities are recorded "
                "so moved, missing, or modified inputs can be reported on load."
            )
            recipe_actions.addWidget(self.save_recipe_button)
            self.save_recipe_as_button = QPushButton("Save as…", recipe_group)
            self.save_recipe_as_button.setToolTip(
                "Save this named variant as a separate portable .assembly.json file."
            )
            recipe_actions.addWidget(self.save_recipe_as_button)
            recipe_layout.addLayout(recipe_actions)
            self.create_variant_button = QPushButton('Create variant…', recipe_group)
            self.create_variant_button.clicked.connect(self._create_variant)
            recipe_layout.addWidget(self.create_variant_button)
            self.recipe_dialog = QDialog(self)
            self.recipe_dialog.setWindowTitle("Vehicle name, file and variants")
            self.recipe_dialog.resize(600, 310)
            recipe_dialog_layout = QVBoxLayout(self.recipe_dialog)
            recipe_dialog_layout.addWidget(recipe_group)
            recipe_close = QDialogButtonBox(QDialogButtonBox.Close, self.recipe_dialog)
            recipe_close.rejected.connect(self.recipe_dialog.hide)
            recipe_dialog_layout.addWidget(recipe_close)

            parts = self._build_parts_area(outer)
            self._build_parts_list(parts)
            pages = self._build_part_card(parts)
            body_content_layout, review_content_layout = pages["body"], pages["review"]
            body_content = body_content_layout.parentWidget()
            review_content = review_content_layout.parentWidget()
            point_more = self._build_feature_page(
                "point", pages["point"], _PathPicker, _DisclosureSection)
            line_more = self._build_feature_page(
                "line", pages["line"], _PathPicker, _DisclosureSection)
            point_page, point_layout = point_more.body, point_more.body_layout
            line_page, line_layout = line_more.body, line_more.body_layout
            from GRIM_Backend.assembly.wing_page import WingPage

            self.wing_page = WingPage(_DisclosureSection, pages["wing"].parentWidget())
            self.wing_page.changed.connect(self._wing_edited)
            self.wing_page.message.connect(self._announce)
            pages["wing"].addWidget(self.wing_page)
            from GRIM_Backend.assembly.gap_page import RingPage

            self._picker_type = _PathPicker
            self.ring_page = RingPage(_PathPicker, pages["ring"].parentWidget())
            self.ring_page.changed.connect(self._ring_edited)
            pages["ring"].addWidget(self.ring_page)
            pages["ring"].addStretch(1)
            from GRIM_Backend.assembly.piece_page import PiecePage

            self.piece_page = PiecePage(_PathPicker, pages["piece"].parentWidget())
            self.piece_page.changed.connect(self._piece_edited)
            pages["piece"].addWidget(self.piece_page)
            pages["piece"].addStretch(1)

            body_group = QWidget(body_content)
            body_form = QFormLayout(body_group)
            body_form.setContentsMargins(0, 0, 0, 0)
            body_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            self.base_picker = _PathPicker(
                caption="Choose the body's response",
                file_filter="GRIM response (*.grim);;All files (*)",
                allow_loaded_dataset=True,
            )
            self.surface_picker = _PathPicker(
                caption="Choose body surface mesh",
                file_filter=SURFACE_MESH_FILTER,
            )
            self.output_picker = _PathPicker(
                caption="Save assembled GRIM",
                file_filter="GRIM response (*.grim);;All files (*)",
                save=True,
            )
            self.surface_units = NoWheelComboBox(body_group)
            self.surface_units.addItem("Choose…", "")
            for label, value in UNIT_CHOICES:
                self.surface_units.addItem(label, value)
            self.surface_units.setCurrentIndex(self.surface_units.findData("inches"))
            self.flip_normals = QCheckBox("Flip mesh normals", body_group)
            self.shadow = QCheckBox("The body hides parts behind it", body_group)
            self.shadow.setToolTip(
                "Leave out a point, line or wing where the body blocks the view of it."
            )
            self.base_picker.setToolTip(
                "The clean body's response, from any solver. Its frequencies and "
                "angles are the ones the vehicle gets, and every part is added to it."
            )
            self.surface_picker.setToolTip(
                "The body's surface as an STL, facet or Exodus mesh. Points and lines are "
                "checked against it. Not needed when the body file holds the shape."
            )
            self.surface_units.setToolTip(
                "Units of the mesh file. They can differ from the vehicle's units."
            )
            body_form.addRow("Response file:", self.base_picker)
            self.body_response_summary = QLabel(body_group)
            self.body_response_summary.setWordWrap(True)
            self.body_response_summary.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self.body_response_summary.setObjectName("featureHint")
            body_form.addRow(self.body_response_summary)
            self.nose_azimuth = QLineEdit(body_group)
            self.nose_azimuth.setPlaceholderText("Blank: as recorded, else 0")
            self.nose_azimuth.setToolTip(
                "Azimuth in the body data at which the radar sees the nose "
                "(CAD +y). It places point, line and wing features at the right "
                "azimuth; the body data itself is not changed.\n"
                "0: azimuth starts at the nose (GRIM and GHOST).\n"
                "90: azimuth is phi measured from CAD +x, the usual case for "
                "SENTRi and other solvers run in the CAD axes.\n"
                "Azimuth must increase from the nose toward the left side. "
                "Leave this blank for a BoR body or a result of the PO Solver tab; the file "
                "records the value."
            )
            body_form.addRow("Nose azimuth (deg):", self.nose_azimuth)
            body_form.addRow("Surface mesh:", self.surface_picker)
            body_form.addRow("Mesh units:", self.surface_units)
            self.surface_dimensions_label = QLabel(body_group)
            self.surface_dimensions_label.setObjectName("featureSummary")
            self.surface_dimensions_label.setWordWrap(True)
            self.surface_dimensions_label.setText(
                "No mesh chosen."
            )
            body_form.addRow("Mesh size:", self.surface_dimensions_label)
            body_form.addRow(self.shadow)
            self.body_form = body_form
            body_content_layout.addWidget(body_group)
            self.body_more_section = _DisclosureSection(
                "More options", body_content, expanded=False
            )
            body_content_layout.addWidget(self.body_more_section)
            body_more = QWidget(self.body_more_section)
            body_form = QFormLayout(body_more)
            body_form.setContentsMargins(0, 0, 0, 0)
            body_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            self.body_more_section.addWidget(body_more)
            self.flip_normals.setToolTip(
                "For a mesh with holes whose triangles face inward. Closed pieces are "
                "turned the right way on their own."
            )
            body_form.addRow(self.flip_normals)
            binding_box = QWidget(body_group)
            binding_layout = QVBoxLayout(binding_box)
            binding_layout.setContentsMargins(0, 0, 0, 0)
            binding_layout.setSpacing(4)
            self.surface_binding_status = QLabel(binding_box)
            self.surface_binding_status.setObjectName("featureSurfaceBindingStatus")
            self.surface_binding_status.setWordWrap(True)
            binding_layout.addWidget(self.surface_binding_status)
            binding_actions = QHBoxLayout()
            binding_actions.setContentsMargins(0, 0, 0, 0)
            self.check_surface_binding_button = QPushButton(
                "Check binding integrity", binding_box
            )
            self.check_surface_binding_button.setToolTip(
                "Hash-check the exact clean-body response, mesh, units, frame "
                "declaration, and reviewer attestations recorded by the binding. "
                "This does not independently prove solve-to-CAD registration."
            )
            self.bind_surface_button = QPushButton(
                "Bind / refresh…", binding_box
            )
            self.bind_surface_button.setToolTip(
                "Create the canonical <surface>.assembly.json after a responsible "
                "team member reviews solve-to-CAD registration."
            )
            binding_actions.addWidget(self.check_surface_binding_button)
            binding_actions.addWidget(self.bind_surface_button)
            binding_actions.addStretch(1)
            binding_layout.addLayout(binding_actions)
            body_form.addRow("Solve ↔ mesh registration:", binding_box)
            self.body_preview_help = QLabel(
                "Body preview: selected mesh, or the base file's embedded BoR. "
                "A 3-D base without embedded geometry needs its matching mesh.",
                body_group,
            )
            self.body_preview_help.setWordWrap(True)
            self.body_preview_help.setObjectName("featureHint")
            body_form.addRow(self.body_preview_help)
            body_content_layout.addStretch(1)

            feature_group = QWidget(review_content)
            feature_layout = QVBoxLayout(feature_group)
            self.point_csv_picker = _PathPicker(
                caption="Choose point placement CSV",
                file_filter="CSV placement file (*.csv);;All files (*)",
            )
            self.point_csv_picker.setToolTip(
                "Strict GHOST point-placement CSV. This is the same file used "
                "by local scripts and the HPC workflow."
            )
            point_layout.addWidget(QLabel("CSV of every point on this vehicle:"))
            point_layout.addWidget(self.point_csv_picker)
            self.point_csv_summary = QLabel("No point CSV selected.", point_page)
            self.point_csv_summary.setObjectName("featureCsvSummary")
            self.point_csv_summary.setWordWrap(True)
            point_layout.addWidget(self.point_csv_summary)
            self.point_help_label = QLabel(
                "This is the same strict GHOST CSV used locally and on HPC. The "
                "header is followed directly by data rows—no units row or comments. "
                "Normal is local +z; projected roll is local +x / azimuth zero. "
                "placement_id values must be unique.",
                point_page,
            )
            self.point_help_label.setWordWrap(True)
            self.point_help_label.setVisible(False)
            point_layout.addWidget(self.point_help_label)
            point_format_row = QHBoxLayout()
            self.point_edit_button = QPushButton("Edit all…", point_page)
            self.point_edit_button.clicked.connect(lambda: self._edit_placements("point"))
            point_format_row.addWidget(self.point_edit_button)
            self.point_format_button = QPushButton(
                "CSV guide", point_page
            )
            self.point_format_button.setCheckable(True)
            point_format_row.addWidget(self.point_format_button)
            self.point_schema_label = QLabel(
                "Exact header (column order is fixed):\n"
                + ",".join(POINT_PLACEMENT_COLUMNS)
                + "\nExample row:\n"
                + POINT_PLACEMENT_EXAMPLE,
                point_page,
            )
            self.point_schema_label.setWordWrap(True)
            self.point_schema_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            self.point_schema_label.setObjectName("featureCsvSchema")
            self.point_template_button = QPushButton(
                "Save template…", point_page
            )
            self.point_template_button.setToolTip(
                "Write the exact required point header to a new .csv file."
            )
            point_format_row.addWidget(self.point_template_button)
            self.point_clear_button = QPushButton("Remove all points", point_page)
            self.point_clear_button.setToolTip(
                "Remove the point CSV and its response mappings from this build."
            )
            point_format_row.addWidget(self.point_clear_button)
            point_format_row.addStretch(1)
            point_layout.addLayout(point_format_row)
            self.point_schema_label.setVisible(False)
            point_layout.addWidget(self.point_schema_label)
            point_response_help = QLabel(
                "Response contract: each dataset_id maps to a coherent OPN − FRD "
                "delta (installed/featured minus clean skin), with VV, HH, and "
                "reciprocal cross-polar response.",
                point_page,
            )
            point_response_help.setWordWrap(True)
            point_response_help.setObjectName("featureContract")
            point_layout.addWidget(point_response_help)
            point_response_help.setVisible(True)
            self.point_mapping = _DatasetMappingEditor(
                "Choose a point CSV; one response row will appear per dataset_id.",
                point_page,
            )
            point_layout.addWidget(QLabel("Responses of every point feature:"))
            point_layout.addWidget(self.point_mapping)
            self.line_csv_picker = _PathPicker(
                caption="Choose line placement CSV",
                file_filter="CSV placement file (*.csv);;All files (*)",
            )
            self.line_csv_picker.setToolTip(
                "Strict GHOST ordered-segment line-placement CSV. This is the "
                "same file used by local scripts and the HPC workflow."
            )
            line_layout.addWidget(QLabel("CSV of every line on this vehicle:"))
            line_layout.addWidget(self.line_csv_picker)
            self.line_csv_summary = QLabel("No line CSV selected.", line_page)
            self.line_csv_summary.setObjectName("featureCsvSummary")
            self.line_csv_summary.setWordWrap(True)
            line_layout.addWidget(self.line_csv_summary)
            self.line_help_label = QLabel(
                "For one part a CSV with the columns line, x, y, z is enough: choose it as "
                "Points CSV above. This one holds every line, as GRIM and the HPC workflow "
                "write it. The header is followed directly by data rows—no units row or "
                "comments. Rows for each line_id stay together, segment_index starts at 1, "
                "segments meet head-to-tail, and endpoint normals point outward.",
                line_page,
            )
            self.line_help_label.setWordWrap(True)
            self.line_help_label.setVisible(False)
            line_layout.addWidget(self.line_help_label)
            line_format_row = QHBoxLayout()
            self.line_edit_button = QPushButton("Edit all…", line_page)
            self.line_edit_button.clicked.connect(lambda: self._edit_placements("line"))
            line_format_row.addWidget(self.line_edit_button)
            self.line_format_button = QPushButton(
                "CSV guide", line_page
            )
            self.line_format_button.setCheckable(True)
            line_format_row.addWidget(self.line_format_button)
            self.line_schema_label = QLabel(
                "Exact header (column order is fixed):\n"
                + ",".join(LINE_PLACEMENT_COLUMNS)
                + "\nExample row:\n"
                + LINE_PLACEMENT_EXAMPLE,
                line_page,
            )
            self.line_schema_label.setWordWrap(True)
            self.line_schema_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            self.line_schema_label.setObjectName("featureCsvSchema")
            self.line_template_button = QPushButton(
                "Save template…", line_page
            )
            self.line_template_button.setToolTip(
                "Write the exact required line header to a new .csv file."
            )
            line_format_row.addWidget(self.line_template_button)
            self.line_clear_button = QPushButton("Remove all lines", line_page)
            self.line_clear_button.setToolTip(
                "Remove the line CSV and its response mappings from this build."
            )
            line_format_row.addWidget(self.line_clear_button)
            line_format_row.addStretch(1)
            line_layout.addLayout(line_format_row)
            self.line_schema_label.setVisible(False)
            line_layout.addWidget(self.line_schema_label)
            line_response_help = QLabel(
                "Response contract: each dataset_id maps to a coherent OPN − FRD "
                "delta (installed/featured minus clean skin) containing TE and TM.",
                line_page,
            )
            line_response_help.setWordWrap(True)
            line_response_help.setObjectName("featureContract")
            line_layout.addWidget(line_response_help)
            line_response_help.setVisible(True)
            self.line_mapping = _DatasetMappingEditor(
                "Choose a line CSV; one response row will appear per dataset_id.",
                line_page,
                kind="line",
            )
            line_layout.addWidget(QLabel("Responses of every line feature:"))
            line_layout.addWidget(self.line_mapping)
            scan_row = QHBoxLayout()
            self.scan_button = QPushButton("Read the CSVs again", feature_group)
            self.scan_button.setToolTip(
                "Parse the selected CSVs with the authoritative GHOST parser "
                "and list every response dataset that must be supplied."
            )
            scan_row.addWidget(self.scan_button)
            scan_hint = QLabel(
                "Only needed after changing a CSV in another program.", feature_group
            )
            scan_hint.setObjectName("featureHint")
            scan_hint.setWordWrap(True)
            scan_row.addWidget(scan_hint, 1)
            feature_layout.addLayout(scan_row)
            hierarchy_help = QLabel(
                "Uncheck a feature or a single placement to leave it out. The CSV "
                "itself is not changed.",
                feature_group,
            )
            hierarchy_help.setWordWrap(True)
            hierarchy_help.setObjectName("featureHint")
            feature_layout.addWidget(hierarchy_help)
            filter_row = QHBoxLayout()
            filter_label = QLabel("Find feature:", feature_group)
            self.spatial_feature_filter = QLineEdit(feature_group)
            self.spatial_feature_filter.setPlaceholderText(
                "Instance ID, dataset ID, or response file"
            )
            self.spatial_feature_filter.setClearButtonEnabled(True)
            self.spatial_feature_filter.setToolTip(
                "Filters the displayed hierarchy only. A parent Use checkbox still "
                "applies recursively to its complete subtree, including hidden items."
            )
            filter_row.addWidget(filter_label)
            filter_row.addWidget(self.spatial_feature_filter, 1)
            feature_layout.addLayout(filter_row)
            self.spatial_feature_tree = _SpatialFeatureTree(feature_group)
            feature_layout.addWidget(self.spatial_feature_tree)
            self.spatial_feature_filter.textChanged.connect(
                self.spatial_feature_tree.set_filter_text
            )
            self.spatial_selection_summary = QLabel(feature_group)
            self.spatial_selection_summary.setWordWrap(True)
            self.spatial_selection_summary.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            self.spatial_selection_summary.setToolTip(
                "Large disabled-ID lists are shortened here. Use Copy full selection "
                "to record exact trade-study membership."
            )
            self.spatial_selection_summary.setObjectName("featureSummary")
            summary_row = QHBoxLayout()
            summary_row.addWidget(self.spatial_selection_summary, 1)
            self.copy_spatial_selection_button = QPushButton(
                "Copy full selection", feature_group
            )
            self.copy_spatial_selection_button.setToolTip(
                "Copy the complete unshortened enabled/disabled membership summary."
            )
            self.copy_spatial_selection_button.clicked.connect(
                self._copy_full_spatial_selection_summary
            )
            summary_row.addWidget(self.copy_spatial_selection_button)
            feature_layout.addLayout(summary_row)
            self.feature_selection_section = _DisclosureSection(
                "Single points and lines", review_content,
                expanded=False,
            )
            self.feature_selection_section.addWidget(feature_group)

            advanced = QWidget(review_content)
            advanced_form = QFormLayout(advanced)
            advanced_form.setContentsMargins(8, 8, 8, 8)
            advanced_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            self.skin_tol = NoWheelDoubleSpinBox(advanced)
            self.skin_tol.setDecimals(12)
            # Round down at the displayed precision to stay within the 0.1 m
            # physical limit when the maximum is converted back to SI.
            self.skin_tol.setRange(0.0, 3.937007874015)
            self.skin_tol.setSingleStep(0.001)
            self.skin_tol.setValue(DEFAULT_SKIN_TOL_MM / 25.4)
            self.skin_tol.setSuffix(" in")
            self.skin_tol.setToolTip(
                "Maximum accepted distance from a feature to the host skin. This "
                "control is displayed in inches."
            )
            self.phase_tol = NoWheelDoubleSpinBox(advanced)
            self.phase_tol.setDecimals(1)
            self.phase_tol.setRange(0.1, 90.0)
            self.phase_tol.setSingleStep(1.0)
            self.phase_tol.setValue(DEFAULT_SKIN_PHASE_TOL_DEG)
            self.phase_tol.setSuffix("°")
            self.phase_tol.setToolTip(
                "Maximum two-way phase error used to derive a frequency-aware "
                "skin-distance limit. Values above 90° are intentionally blocked."
            )
            self.normal_tol = NoWheelDoubleSpinBox(advanced)
            self.normal_tol.setDecimals(1)
            self.normal_tol.setRange(0.1, 89.9)
            self.normal_tol.setSingleStep(1.0)
            self.normal_tol.setValue(DEFAULT_NORMAL_TOL_DEG)
            self.normal_tol.setSuffix("°")
            self.shadow_bias = QLineEdit(advanced)
            self.shadow_bias.setPlaceholderText("Auto (recommended)")
            self.validation_profile = NoWheelComboBox(advanced)
            for (
                label,
                key,
                allow_legacy,
                require_manifests,
                require_body_certification,
            ) in VALIDATION_PROFILES:
                self.validation_profile.addItem(
                    label,
                    (
                        key,
                        allow_legacy,
                        require_manifests,
                        require_body_certification,
                    ),
                )
            self.validation_profile.setCurrentIndex(1)
            self.validation_profile.setToolTip(
                "General body accepts compatible 3-D responses from any solver, "
                "with advisory metadata and no required source certificates or "
                "feature manifests. Numerical units, samples and placement "
                "geometry remain checked. Strict library and certified GHOST "
                "BoR checks are optional."
            )
            self.reset_qa_defaults_button = QPushButton(
                "Reset placement-check defaults", advanced
            )
            self.reset_qa_defaults_button.setToolTip(
                "Restore 0.03937007874 in skin distance, 15° phase, and 15° normal limits."
            )
            advanced_form.addRow("Maximum skin distance:", self.skin_tol)
            advanced_form.addRow("Maximum two-way phase error:", self.phase_tol)
            advanced_form.addRow("Maximum normal mismatch:", self.normal_tol)
            advanced_form.addRow("Shadow ray bias (in):", self.shadow_bias)
            advanced_form.addRow("Validation profile:", self.validation_profile)
            advanced_form.addRow("", self.reset_qa_defaults_button)
            self.advanced_section = _DisclosureSection(
                "Placement tolerances and strict checks",
                review_content,
                expanded=False,
            )
            self.advanced_section.addWidget(advanced)
            self.advanced_section.header.setToolTip(
                "The displayed defaults remain active while this section is collapsed."
            )

            self.preview_help_label = QLabel(
                "The view shows where each part is, in the colors of the parts list. "
                "Its badge says whether the points and lines are on the surface, and after "
                "a check or a build that all placements were checked: distance to the skin, "
                "outward normals and matching responses. "
                "With Display → Show orientation frames, magenta arrows are normals and "
                "lavender arrows are the points' roll references; along a line, cyan +t "
                "follows increasing segment_index and blue +b is the across-line axis "
                "(+t × +n).",
                review_content,
            )
            self.preview_help_label.setWordWrap(True)
            self.preview_guide = _DisclosureSection(
                "How to read the 3-D preview", review_content, expanded=False
            )
            self.preview_guide.addWidget(self.preview_help_label)

            review_group = QWidget(review_content)
            review_form = QFormLayout(review_group)
            review_form.setContentsMargins(0, 0, 0, 0)
            review_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            self.study_fields = {}
            study_group = QWidget(review_content)
            study_form = QFormLayout(study_group)
            self.study_note = QLabel(study_group)
            self.study_note.setWordWrap(True)
            study_form.addRow(self.study_note)
            for key, label in (("study_frequencies_ghz", "Frequencies (GHz):"), ("study_azimuths_deg", "Azimuths (deg):"), ("study_elevations_deg", "Elevations (deg):")):
                control = QLineEdit(study_group)
                control.editingFinished.connect(self._study_changed)
                self.study_fields[key] = control
                study_form.addRow(label, control)
            self.study_section = _DisclosureSection("Frequencies and angles", review_content, expanded=False)
            self.study_section.addWidget(study_group)
            self.readiness_checklist = QTreeWidget(review_group)
            self.readiness_checklist.setObjectName("featureReadinessChecklist")
            self.readiness_checklist.setHeaderLabels(["Requirement", "Status"])
            self.readiness_checklist.setRootIsDecorated(True)
            self.readiness_checklist.setSelectionMode(
                QAbstractItemView.SelectionMode.NoSelection
            )
            self.readiness_checklist.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.readiness_checklist.header().setSectionResizeMode(
                0, QHeaderView.ResizeMode.Stretch
            )
            self.readiness_checklist.header().setSectionResizeMode(
                1, QHeaderView.ResizeMode.ResizeToContents
            )
            self.readiness_checklist.setMinimumHeight(245)
            self.readiness_checklist.setToolTip(
                "Updates immediately when an Assembly input, mapping, option, or "
                "validation result changes. Every required row must be ready before "
                "the final run is enabled."
            )
            self.readiness_section = _DisclosureSection(
                "Input checklist", review_content, expanded=False
            )
            self.readiness_section.addWidget(self.readiness_checklist)
            self.readiness_checklist.itemDoubleClicked.connect(self._go_to_requirement)
            self.build_summary_label = QLabel(review_group)
            self.build_summary_label.setObjectName("featureBuildSummary")
            self.build_summary_label.setWordWrap(True)
            review_form.addRow(self.build_summary_label)
            self.effective_physics_label = QLabel(review_group)
            self.effective_physics_label.setObjectName("featureEffectivePhysics")
            self.effective_physics_label.setWordWrap(True)
            self.effective_physics_label.setToolTip(
                "The settings that will actually be sent to validation and assembly."
            )
            self.work_estimate_label = QLabel(review_group)
            self.work_estimate_label.setObjectName("featureWorkEstimate")
            self.work_estimate_label.setWordWrap(True)
            self.work_estimate_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            self.work_estimate_label.setToolTip(
                "A broad static workload model, not a runtime benchmark. It "
                "uses radar looks/frequencies, enabled features, solver line "
                "pieces, mesh triangles, and optional body-shadow rays."
            )
            self.model_scope_label = QLabel(
                "Model boundary: Assembly coherently superposes reviewed local "
                "feature deltas. It does not solve body–feature mutual coupling, "
                "feature–feature multiple scattering, diffraction, or creeping "
                "waves. Production validation checks the inputs and declared "
                "applicability envelope—not full-vehicle Maxwell accuracy.",
                review_group,
            )
            self.model_scope_label.setWordWrap(True)
            self.model_scope_label.setObjectName("featureModelBoundary")
            self.model_scope_section = _DisclosureSection(
                "Settings, model limits and workload", review_content, expanded=False
            )
            self.model_scope_section.addWidget(self.effective_physics_label)
            self.model_scope_section.addWidget(self.model_scope_label)
            self.model_scope_section.addWidget(self.work_estimate_label)
            self.validation_qa_label = QLabel(
                "Not checked yet.",
                review_group,
            )
            self.validation_qa_label.setWordWrap(True)
            self.validation_qa_label.setObjectName("featureValidationSummary")
            review_form.addRow(self.validation_qa_label)
            # Messages that can change the result, in full view.
            self.validation_warning_label = QLabel(review_group)
            self.validation_warning_label.setWordWrap(True)
            self.validation_warning_label.setTextFormat(Qt.TextFormat.PlainText)
            self.validation_warning_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            self.validation_warning_label.setObjectName("featureValidationWarning")
            self.validation_warning_label.setVisible(False)
            review_form.addRow(self.validation_warning_label)
            self.validation_warning_ack = QCheckBox(
                "I have read these and accept them for this result.",
                review_group,
            )
            self.validation_warning_ack.setToolTip(
                "Applies to this check only. Any change to the vehicle, or another check, "
                "clears it."
            )
            self.validation_warning_ack.setVisible(False)
            review_form.addRow(self.validation_warning_ack)
            # Messages that ask for nothing, out of the way.
            self.record_notes_section = _DisclosureSection("Notes for the record", review_group)
            self.record_notes_label = QLabel(self.record_notes_section)
            self.record_notes_label.setWordWrap(True)
            self.record_notes_label.setTextFormat(Qt.TextFormat.PlainText)
            self.record_notes_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            self.record_notes_section.addWidget(self.record_notes_label)
            self.record_notes_section.setVisible(False)
            review_form.addRow(self.record_notes_section)
            self.validation_qa_table = QTableWidget(0, 6, review_group)
            self.validation_qa_table.setHorizontalHeaderLabels(
                ["Type", "Instance", "Response ID", "Skin offset", "Normal error", "Result"]
            )
            self.validation_qa_table.horizontalHeader().setSectionResizeMode(
                0, QHeaderView.ResizeMode.ResizeToContents
            )
            self.validation_qa_table.horizontalHeader().setSectionResizeMode(
                1, QHeaderView.ResizeMode.Stretch
            )
            self.validation_qa_table.horizontalHeader().setSectionResizeMode(
                2, QHeaderView.ResizeMode.Stretch
            )
            for column in (3, 4, 5):
                self.validation_qa_table.horizontalHeader().setSectionResizeMode(
                    column, QHeaderView.ResizeMode.ResizeToContents
                )
            self.validation_qa_table.verticalHeader().setVisible(False)
            self.validation_qa_table.setEditTriggers(
                QAbstractItemView.EditTrigger.NoEditTriggers
            )
            self.validation_qa_table.setSelectionBehavior(
                QAbstractItemView.SelectionBehavior.SelectRows
            )
            self.validation_qa_table.setSelectionMode(
                QAbstractItemView.SelectionMode.SingleSelection
            )
            self.validation_qa_table.setAlternatingRowColors(True)
            self.validation_qa_table.setMinimumHeight(135)
            self.validation_qa_table.setToolTip(
                "Authoritative placement records. WARN means the placement "
                "passed physical checks but is not illuminated by any requested "
                "look and therefore contributes zero. Click a row to show it in "
                "the 3-D view and under Single points and lines."
            )
            self.validation_qa_table.setVisible(False)
            review_form.addRow(self.validation_qa_table)
            review_content_layout.addWidget(review_group)
            review_content_layout.addWidget(self.readiness_section)
            review_content_layout.addWidget(self.study_section)
            review_content_layout.addWidget(self.feature_selection_section)
            review_content_layout.addWidget(self.advanced_section)
            review_content_layout.addWidget(self.model_scope_section)
            review_content_layout.addWidget(self.preview_guide)

            self._build_next_step_bar(outer)
            # Reports what just happened; the bar above says what to do next.
            self.status_label = QLabel(self)
            self.status_label.hide()
            self.status_label.setObjectName("featureAssemblyStatus")
            self.status_label.setWordWrap(True)
            self.status_label.setMargin(2)
            outer.addWidget(self.status_label)

            operation_row = QHBoxLayout()
            self.operation_progress = QProgressBar(self)
            self.operation_progress.setRange(0, 100)
            self.operation_progress.setValue(0)
            self.operation_progress.setTextVisible(True)
            self.operation_progress.setFormat("Preparing…")
            self.operation_progress.setToolTip(
                "Live progress for the current Assembly operation. Cancellation "
                "is cooperative and never publishes a partial response."
            )
            self.operation_progress.setVisible(False)
            operation_row.addWidget(self.operation_progress, 1)
            self.cancel_operation_button = QPushButton("Cancel", self)
            self.cancel_operation_button.setToolTip(
                "Cooperatively stop validation or assembly after the current safe "
                "physics step. Cancellation never publishes a partial output or "
                "retains a partially validated plan."
            )
            self.cancel_operation_button.setVisible(False)
            self.cancel_operation_button.setEnabled(False)
            operation_row.addWidget(self.cancel_operation_button)
            outer.addLayout(operation_row)

            action_row = QHBoxLayout()
            self.input_preview_button = QPushButton("Redraw", self)
            self.input_preview_button.setObjectName("featureWorkflowAction")
            self.input_preview_button.setToolTip(
                "Show available body geometry and enabled CSV locations without "
                "requiring response mappings or an output path. This is visual QA only."
            )
            self.preview_button = QPushButton("Check placements", self)
            self.preview_button.setObjectName("featureWorkflowAction")
            self.preview_button.setToolTip(
                "Validate body skin, normals, and response mapping completeness, then "
                "show the prepared body and features in the 3-D Assembly view."
            )
            self.build_button = QPushButton("Build vehicle", self)
            self.build_button.setObjectName("featureWorkflowAction")
            self.build_button.setToolTip(
                "Check every part, add them all to the body and save the result, with a "
                "second file that holds the added parts on their own."
            )
            self.build_button.setDefault(True)
            # Building checks everything by itself; these only repeat one step.
            action_row.addWidget(self.input_preview_button)
            action_row.addWidget(self.preview_button)
            action_row.addStretch(1)
            review_form.insertRow(0, action_row)
            output_row = QFormLayout()
            output_row.setRowWrapPolicy(QFormLayout.WrapLongRows)
            output_row.addRow("Save as:", self.output_picker)
            outer.addLayout(output_row)
            outer.addWidget(self.build_button)
            review_content_layout.addStretch(1)
            # The parts list stays live while a job runs, so progress can be
            # followed from any page.
            self._busy_form_widgets = (
                *(scroll.widget() for scroll in self._part_scrolls.values()),
                self.coordinate_units,
                self.output_picker,
            )

            self.status_changed.connect(self._show_status)
            self.recipe_name_edit.textEdited.connect(self._recipe_metadata_changed)
            self.recipe_variant_edit.textEdited.connect(self._recipe_metadata_changed)
            self.load_recipe_button.clicked.connect(self._load_recipe_dialog)
            self.save_recipe_button.clicked.connect(self._save_recipe)
            self.save_recipe_as_button.clicked.connect(self._save_recipe_as)
            self.base_picker.editing_finished.connect(self._base_path_changed)
            self.surface_picker.editing_finished.connect(self._surface_path_changed)
            self.output_picker.editing_finished.connect(self._output_path_changed)
            self.point_csv_picker.editing_finished.connect(
                lambda: self._placement_csv_changed("point")
            )
            self.line_csv_picker.editing_finished.connect(
                lambda: self._placement_csv_changed("line")
            )
            self.coordinate_units.currentIndexChanged.connect(
                self._mark_preview_stale
            )
            self.surface_units.currentIndexChanged.connect(self._mark_preview_stale)
            self.coordinate_units.currentIndexChanged.connect(self._lay_lines_again)
            self.coordinate_units.currentIndexChanged.connect(self._schedule_geometry_preview)
            self.surface_units.currentIndexChanged.connect(self._schedule_geometry_preview)
            self.check_surface_binding_button.clicked.connect(
                self.check_selected_surface_binding
            )
            self.bind_surface_button.clicked.connect(
                self.bind_selected_surface
            )
            self.flip_normals.toggled.connect(self._mark_preview_stale)
            self.flip_normals.toggled.connect(self._schedule_geometry_preview)
            self.shadow.toggled.connect(self._mark_checks_stale)
            self.skin_tol.valueChanged.connect(self._mark_checks_stale)
            self.phase_tol.valueChanged.connect(self._mark_checks_stale)
            self.normal_tol.valueChanged.connect(self._mark_checks_stale)
            self.shadow_bias.editingFinished.connect(self._mark_checks_stale)
            self.nose_azimuth.editingFinished.connect(self._mark_checks_stale)
            self.validation_profile.currentIndexChanged.connect(
                self._validation_profile_changed
            )
            self.reset_qa_defaults_button.clicked.connect(
                self._reset_qa_defaults
            )
            self.validation_warning_ack.toggled.connect(
                self._update_workflow_readiness
            )
            self.point_mapping.mapping_changed.connect(self._mapping_changed)
            self.line_mapping.mapping_changed.connect(self._mapping_changed)
            self.point_mapping.response_settings_changed.connect(self._response_settings_changed)
            self.line_mapping.response_settings_changed.connect(self._response_settings_changed)
            self.spatial_feature_tree.selection_changed.connect(
                self._spatial_selection_changed
            )
            self.validation_qa_table.cellClicked.connect(self._qa_row_clicked)
            self.point_mapping.catalog_notice.connect(
                self._loaded_dataset_notice
            )
            self.line_mapping.catalog_notice.connect(
                self._loaded_dataset_notice
            )
            self.point_format_button.toggled.connect(
                lambda checked: self._toggle_schema_help("point", checked)
            )
            self.line_format_button.toggled.connect(
                lambda checked: self._toggle_schema_help("line", checked)
            )
            self.point_template_button.clicked.connect(
                lambda _checked=False: self._save_template("point")
            )
            self.line_template_button.clicked.connect(
                lambda _checked=False: self._save_template("line")
            )
            self.point_clear_button.clicked.connect(
                lambda _checked=False: self._clear_placement_csv("point")
            )
            self.line_clear_button.clicked.connect(
                lambda _checked=False: self._clear_placement_csv("line")
            )
            self.scan_button.clicked.connect(self.refresh_dataset_ids)
            self.input_preview_button.clicked.connect(self.preview_inputs)
            self.preview_button.clicked.connect(self.validate_and_preview)
            self.build_button.clicked.connect(self.calculate_and_save)
            self.cancel_operation_button.clicked.connect(
                self.request_cancel
            )
            self._refresh_spatial_feature_tree()
            self._update_recipe_status()
            self._update_workflow_readiness()

        def _validation_profile_flags(self) -> tuple[bool, bool, bool]:
            data = self.validation_profile.currentData()
            if not isinstance(data, (tuple, list)) or len(data) != 4:
                return False, True, True
            return bool(data[1]), bool(data[2]), bool(data[3])

        def _set_validation_profile_from_values(
            self, values: FeatureAssemblyValues
        ) -> None:
            target = (
                bool(values.allow_legacy_base_metadata),
                bool(values.require_feature_manifests),
                bool(values.require_body_mesh_certification),
            )
            index = 0
            for candidate in range(self.validation_profile.count()):
                data = self.validation_profile.itemData(candidate)
                if (
                    isinstance(data, (tuple, list))
                    and len(data) == 4
                    and (
                        bool(data[1]),
                        bool(data[2]),
                        bool(data[3]),
                    ) == target
                ):
                    index = candidate
                    break
            self.validation_profile.setCurrentIndex(index)

        @Slot()
        def _validation_profile_changed(self, *_args: Any) -> None:
            (
                allow_legacy,
                require_manifests,
                require_body_certification,
            ) = self._validation_profile_flags()
            self.model.values.allow_legacy_base_metadata = allow_legacy
            self.model.values.require_feature_manifests = require_manifests
            self.model.values.require_body_mesh_certification = (
                require_body_certification
            )
            self._mark_preview_stale()

        @Slot()
        def _reset_qa_defaults(self) -> None:
            self.skin_tol.setValue(DEFAULT_SKIN_TOL_MM / 25.4)
            self.phase_tol.setValue(DEFAULT_SKIN_PHASE_TOL_DEG)
            self.normal_tol.setValue(DEFAULT_NORMAL_TOL_DEG)
            self.shadow_bias.clear()
            self.status_changed.emit(
                "Restored the default placement checks."
            )

        def set_service(self, service: Any) -> None:
            coerce_feature_workflow(service)  # Fail early with an actionable API error.
            self._service = service
            self._update_workflow_readiness()

        def service(self) -> Any:
            return self._service

        def _update_recipe_status(self) -> None:
            name = self.recipe_name_edit.text().strip() or "Unnamed assembly"
            variant = self.recipe_variant_edit.text().strip() or "Unnamed variant"
            state = "modified — save to keep changes" if self._recipe_dirty else "saved"
            if self._recipe_path is None:
                text = f"{name} · {variant} · not saved yet"
            else:
                text = (
                    f"{name} · {variant} · {state} · "
                    f"{self._recipe_path.name}"
                )
            if self._recipe_source_warnings:
                count = len(self._recipe_source_warnings)
                text += f" · ⚠ {count} source warning(s)"
                self.recipe_status_label.setToolTip(
                    "\n".join(self._recipe_source_warnings)
                )
            else:
                self.recipe_status_label.setToolTip(
                    "Recipes preserve all effective paths, units, mappings, "
                    "tolerances, and feature membership."
                )
            self.recipe_status_label.setText(text)
            title = variant if name in ("Unnamed assembly", DEFAULT_VEHICLE_NAME) else f"{name} · {variant}"
            changed = self._recipe_dirty and self._recipe_path is not None
            self.vehicle_title.setText(f"Vehicle: {title}" + (" (not saved)" if changed else ""))
            self.vehicle_title.setToolTip(text)
            self.save_recipe_button.setEnabled(
                not self.job_is_running() and self._recipe_path is not None
            )

        @Slot(str)
        def _recipe_metadata_changed(self, _text: str) -> None:
            self._set_recipe_dirty()

        def _set_recipe_dirty(self) -> None:
            if self._loading_recipe:
                return
            self._recipe_dirty = True
            # Once edited, the saved source warning snapshot no longer exactly
            # describes the live configuration. The next save records a new one.
            self._recipe_source_warnings = ()
            self._update_recipe_status()

        def _recipe_default_path(self) -> str:
            anchor = self.output_picker.path() or self.base_picker.path()
            parent = Path(anchor).expanduser().parent if anchor else Path.cwd()
            raw_name = self.recipe_variant_edit.text().strip() or "baseline"
            safe_name = "_".join(raw_name.split())
            safe_name = "".join(
                character
                for character in safe_name
                if character.isalnum() or character in {"-", "_"}
            ) or "baseline"
            return str(parent / f"{safe_name}{FEATURE_RECIPE_SUFFIX}")

        def save_recipe_path(self, path: str | Path) -> Path:
            """Save the live form to ``path``; exposed for integration tests."""

            if self.job_is_running():
                raise RuntimeError(
                    "Wait for the current feature operation before saving its recipe."
                )
            self._pull_values()
            recipe_values = self.recipe_values_with_vehicle_placements(path)
            saved = write_feature_assembly_recipe(
                recipe_values,
                path,
                name=self.recipe_name_edit.text(),
                variant=self.recipe_variant_edit.text(),
            )
            self._recipe_path = saved
            self._recipe_dirty = False
            self._recipe_source_warnings = ()
            self._update_recipe_status()
            self.status_changed.emit(
                f"Saved recipe {saved.name}."
            )
            return saved

        @Slot()
        def _save_recipe(self) -> None:
            if self._recipe_path is None:
                self._save_recipe_as()
                return
            try:
                self.save_recipe_path(self._recipe_path)
            except Exception as exc:
                self._show_error(str(exc))

        @Slot()
        def _save_recipe_as(self) -> None:
            if self.job_is_running():
                self.status_changed.emit(
                    "Wait for the current feature operation before saving a recipe."
                )
                return
            path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Assembly recipe",
                self._recipe_default_path(),
                "GRIM Assembly recipe (*.assembly.json);;JSON file (*.json);;All files (*)",
            )
            if not path:
                return
            try:
                self.save_recipe_path(path)
            except Exception as exc:
                self._show_error(str(exc))

        @Slot()
        def _load_recipe_dialog(self) -> None:
            if self.job_is_running():
                self.status_changed.emit(
                    "Wait for the current feature operation before loading a recipe."
                )
                return
            path, _ = QFileDialog.getOpenFileName(
                self,
                "Load Assembly recipe",
                str(self._recipe_path or Path.cwd()),
                "GRIM Assembly recipe (*.assembly.json *.json);;All files (*)",
            )
            if path:
                self._load_recipe_file(path)

        def _load_recipe_file(self, path: str) -> None:
            if not self._confirm_dirty_recipe("load another recipe"):
                return
            try:
                self.load_recipe_path(path)
            except Exception as exc:
                self._show_error(str(exc))

        def _confirm_dirty_recipe(self, action: str) -> bool:
            """Offer Save/Discard/Cancel before losing edited recipe state."""

            if not self._recipe_dirty:
                return True
            if self._recipe_path is None:
                try:
                    self._retain_draft()
                    return True
                except Exception as exc:
                    self._show_error("Could not retain the Assembly draft: " + str(exc))
                    return False
            answer = QMessageBox.warning(
                self,
                "Unsaved Assembly recipe",
                "This Assembly recipe has unsaved changes. Save them before you "
                f"{action}?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                return False
            if answer == QMessageBox.StandardButton.Discard:
                self._recipe_dirty = False
                self._recipe_source_warnings = ()
                self._update_recipe_status()
                return True
            if answer != QMessageBox.StandardButton.Save:
                return False
            if self._recipe_path is not None:
                try:
                    self.save_recipe_path(self._recipe_path)
                except Exception as exc:
                    self._show_error(str(exc))
                    return False
            else:
                self._save_recipe_as()
            return not self._recipe_dirty

        def _retain_draft(self) -> None:
            self._pull_values()
            self._draft_path.parent.mkdir(parents=True, exist_ok=True)
            write_feature_assembly_recipe(self.model.values, self._draft_path,
                name=self.recipe_name_edit.text().strip() or "Assembly draft",
                variant=self.recipe_variant_edit.text().strip() or "Draft",
                include_source_manifest=False)
            self._recipe_dirty = False
            self.status_changed.emit("Kept as a draft.")

        def _resume_draft(self) -> None:
            path, _ = QFileDialog.getOpenFileName(self, "Resume Assembly draft",
                str(self._draft_path.parent), "Assembly draft (*.assembly.json)")
            if path and self._confirm_dirty_recipe("resume a draft"):
                try:
                    self.load_recipe_path(path)
                    self._draft_path, self._recipe_path = Path(path), None
                    self._update_recipe_status()
                except Exception as exc:
                    self._show_error(str(exc))

        def request_close(self, parent: QWidget | None = None) -> bool:
            """Return True only when active work and unsaved recipes are resolved."""
            self._geometry_preview_timer.stop()
            self._geometry_preview_pending = False
            for mapping in (self.point_mapping, self.line_mapping):
                worker = getattr(mapping, '_library_scan', None)
                if worker is not None:
                    worker.cancel.set()
            for editor in tuple(self._placement_editors.values()):
                editor.reject()
                if editor.isVisible() or editor._thread is not None:
                    return False
            if self.is_busy():
                if self._active_kind in {"preview", "build"}:
                    self.request_cancel()
                else:
                    self.status_changed.emit(
                        "Feature validation is still running; wait before closing."
                    )
                return False
            return self._confirm_dirty_recipe("close GRIM")

        def load_recipe_path(
            self,
            path: str | Path,
            *,
            refresh: bool = True,
        ) -> LoadedFeatureAssemblyRecipe:
            """Restore one recipe and optionally parse its placement CSVs."""

            if self.job_is_running():
                raise RuntimeError(
                    "Wait for the current feature operation before loading a recipe."
                )
            if self._placement_editors:
                raise RuntimeError("Close the placement editor before loading another Assembly context.")
            loaded = read_feature_assembly_recipe(path)
            previous_preview = self._preview_is_current
            self._loading_recipe = True
            try:
                self.model = FeatureAssemblyFormModel(loaded.values)
                values = self.model.values
                self.base_picker.set_path(values.base_grim)
                self.surface_picker.set_path(values.surface_mesh)
                self.output_picker.set_path(values.output_grim)
                self.point_csv_picker.set_path(values.point_locations_csv)
                self.line_csv_picker.set_path(values.line_locations_csv)
                # Units that were not chosen are asked for only where they count.
                placed = values.point_locations_csv or values.line_locations_csv or values.wings
                coordinate_index = self.coordinate_units.findData(
                    values.coordinate_units or ("" if placed else "inches")
                )
                surface_index = self.surface_units.findData(
                    values.surface_units or ("" if values.surface_mesh else "inches"))
                if coordinate_index < 0 or surface_index < 0:
                    raise ValueError("Recipe units are unavailable in this GRIM build.")
                self.coordinate_units.setCurrentIndex(coordinate_index)
                self.surface_units.setCurrentIndex(surface_index)
                self.flip_normals.setChecked(values.flip_surface_normals)
                self.shadow.setChecked(values.shadow)
                self.nose_azimuth.setText(
                    "" if values.nose_azimuth_deg is None else format(values.nose_azimuth_deg, ".17g")
                )
                for key, control in self.study_fields.items():
                    selected = getattr(values, key)
                    control.setText(format_study_samples(selected))
                self.skin_tol.setValue(values.skin_tol_m / UNIT_SCALE_M["inches"])
                self.phase_tol.setValue(values.skin_phase_tol_deg)
                self.normal_tol.setValue(values.normal_tol_deg)
                self._set_validation_profile_from_values(values)
                self.shadow_bias.setText(
                    "" if values.shadow_bias_m is None else format(values.shadow_bias_m / UNIT_SCALE_M["inches"], ".17g")
                )
                # Display saved mappings immediately, while readiness still
                # requires the authoritative CSV re-scan before validation.
                self.point_mapping.set_dataset_ids(
                    tuple(values.point_datasets),
                    values.point_datasets,
                    values.point_response_settings,
                )
                self.line_mapping.set_dataset_ids(
                    tuple(values.line_datasets),
                    values.line_datasets,
                    values.line_response_settings,
                )
                self.spatial_feature_filter.clear()
                self.recipe_name_edit.setText(loaded.name)
                self.recipe_variant_edit.setText(loaded.variant)
                self._recipe_path = loaded.path
                self._recipe_dirty = False
                self._recipe_source_warnings = loaded.source_warnings
                self._saved_output = ""
                self._preview_is_current = False
                self._validated_plan_current = False
                self._validation_warning_count = 0
                self._refresh_spatial_feature_tree()
                self._clear_validation_qa(
                    "Not checked since the recipe was loaded."
                )
                self._update_recipe_status()
                self._update_workflow_readiness()
            finally:
                self._loading_recipe = False

            self.vehicle_opened.emit()
            if previous_preview:
                self.preview_stale.emit("This is still the previous vehicle.")

            warning_text = ""
            if loaded.source_warnings:
                warning_text = (
                    f" {len(loaded.source_warnings)} input file(s) moved or changed "
                    "since it was saved; see Recipe."
                )
            self.status_changed.emit(
                f"Loaded recipe {loaded.name} · {loaded.variant}."
                + warning_text
            )

            placement_paths = tuple(
                value
                for value in (
                    loaded.values.point_locations_csv,
                    loaded.values.line_locations_csv,
                )
                if value
            )
            can_refresh = bool(
                refresh
                and placement_paths
                and all(Path(value).is_file() for value in placement_paths)
            )
            if can_refresh:
                try:
                    coerce_feature_workflow(self._service)
                except (RuntimeError, TypeError):
                    can_refresh = False
            if can_refresh:
                self.refresh_dataset_ids()
            return loaded

        def set_loaded_dataset_catalog(self, entries: Iterable[Any]) -> None:
            """Offer saved, file-backed GRIM rows without replacing Browse.

            The combined shell may pass its existing stable dataset catalog.
            Entries can be :class:`LoadedDatasetEntry` instances, mappings,
            ``(dataset_id, name, path[, dirty])`` tuples, or objects exposing
            equivalent attributes. Dirty/in-memory/missing entries remain
            visible as disabled explanations so users know to save first.
            """

            catalog = _coerce_loaded_dataset_catalog(entries)
            self._loaded_dataset_catalog = catalog
            self.base_picker.set_loaded_dataset_catalog(catalog)
            for controls in self.vehicle_feature_controls.values():
                controls["response"].set_loaded_dataset_catalog(catalog)
            for picker in (*self.ring_page.pickers.values(), self.piece_page.picker):
                picker.set_loaded_dataset_catalog(catalog)
            self.point_mapping.set_loaded_dataset_catalog(catalog)
            self.line_mapping.set_loaded_dataset_catalog(catalog)

        def loaded_dataset_catalog(self) -> tuple[LoadedDatasetEntry, ...]:
            """Return the last normalized catalog snapshot."""

            return self._loaded_dataset_catalog

        def set_base_grim(self, path: str) -> None:
            self.base_picker.set_path(path)
            self._base_path_changed()

        def set_surface_mesh(self, path: str) -> None:
            self.surface_picker.set_path(path)
            self._surface_path_changed()

        def set_point_csv(self, path: str, *, discover: bool = True) -> None:
            self.point_csv_picker.set_path(path)
            if discover:
                self._placement_csv_changed("point")
            else:
                if self.model.feature_selection_source_changed("point", path):
                    self.model.clear_feature_selection("point")
                self.model.values.point_locations_csv = _clean_path(path)
                self.model.invalidate_dataset_requirements("point")
                self.point_mapping.set_dataset_ids(())
                self._refresh_spatial_feature_tree()
                self._mark_preview_stale()

        def set_line_csv(self, path: str, *, discover: bool = True) -> None:
            self.line_csv_picker.set_path(path)
            if discover:
                self._placement_csv_changed("line")
            else:
                if self.model.feature_selection_source_changed("line", path):
                    self.model.clear_feature_selection("line")
                self.model.values.line_locations_csv = _clean_path(path)
                self.model.invalidate_dataset_requirements("line")
                self.line_mapping.set_dataset_ids(())
                self._refresh_spatial_feature_tree()
                self._mark_preview_stale()

        def set_output_grim(self, path: str) -> None:
            self.output_picker.set_path(path)
            self._output_path_changed()

        @Slot(str)
        def _loaded_dataset_notice(self, message: str) -> None:
            self.status_changed.emit(message)

        def _surface_binding_inputs(
            self,
        ) -> tuple[FeatureWorkflowAdapter, Path, Path, str]:
            """Return validated absolute inputs for an explicit binding action."""

            self._pull_values()
            values = self.model.values
            preflight = preflight_base_grim(
                values.base_grim, base_dir=values.base_dir
            )
            if not preflight.valid:
                raise ValueError(preflight.summary)
            if preflight.embedded_bor:
                raise ValueError(
                    "This clean-body GRIM embeds its BoR geometry; an external "
                    "solve-to-mesh binding is not required."
                )
            base = _resolved_user_path(values.base_grim, base_dir=values.base_dir)
            surface = _resolved_user_path(
                values.surface_mesh, base_dir=values.base_dir
            )
            if (not surface.is_file()
                    or surface.suffix.casefold() not in SURFACE_MESH_SUFFIXES):
                raise ValueError("Choose the matching surface mesh of the body first.")
            if values.surface_units not in UNIT_SCALE_M:
                raise ValueError(
                    "Choose the physical units of the selected surface mesh "
                    "before checking or creating its binding."
                )
            adapter = coerce_feature_workflow(self._service)
            return adapter, base, surface, str(values.surface_units)

        def _prompt_surface_binding_details(
            self,
            sidecar: Path,
        ) -> tuple[str, str] | None:
            """Collect reviewed IDs and a deliberate attestation in one dialog."""

            geometry_id = ""
            case_id = ""
            if isinstance(self._surface_binding_checked, Mapping):
                geometry_id = str(
                    self._surface_binding_checked.get("geometry_id", "")
                ).strip()
                case_id = str(
                    self._surface_binding_checked.get("attestation_case_id", "")
                ).strip()
            elif sidecar.is_file():
                # Prefill human IDs only. This is convenience, never validation;
                # the backend hashes and validates again after the dialog.
                try:
                    if sidecar.stat().st_size <= 1024 * 1024:
                        raw = json.loads(sidecar.read_text(encoding="utf-8-sig"))
                        if isinstance(raw, Mapping):
                            geometry_id = str(raw.get("geometry_id", "")).strip()
                            case_id = str(
                                raw.get("attestation_case_id", "")
                            ).strip()
                except (OSError, UnicodeError, json.JSONDecodeError):
                    pass
            dialog = _SurfaceBindingDialog(
                self,
                geometry_id=geometry_id,
                attestation_case_id=case_id,
            )
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return None
            return dialog.binding_values()

        @Slot()
        def check_selected_surface_binding(self) -> None:
            """Integrity-check the current reviewed external-body binding."""

            if self.job_is_running():
                self.status_changed.emit("An Assembly operation is already running.")
                return
            try:
                adapter, base, surface, units = self._surface_binding_inputs()
                if not callable(adapter.check_surface_binding):
                    raise RuntimeError(
                        "The connected GHOST backend cannot check external-body "
                        "surface bindings."
                    )
            except Exception as exc:
                self._show_error(str(exc))
                return

            def operation() -> Mapping[str, Any]:
                binding, sidecar = adapter.check_surface_binding(
                    base,
                    surface,
                    surface_units=units,
                )
                return {
                    "binding": dict(binding),
                    "sidecar": str(sidecar),
                    "base": str(base),
                    "surface": str(surface),
                    "surface_units": units,
                    "identity_key": _surface_binding_identity_key(
                        base, surface, units
                    ),
                }

            self._start_operation("binding_check", operation)

        @Slot()
        def bind_selected_surface(self) -> None:
            """Create or refresh one explicitly reviewed exact-file binding."""

            if self.job_is_running():
                self.status_changed.emit("An Assembly operation is already running.")
                return
            try:
                adapter, base, surface, units = self._surface_binding_inputs()
                if not callable(adapter.write_surface_binding):
                    raise RuntimeError(
                        "The connected GHOST backend cannot create external-body "
                        "surface bindings."
                    )
                sidecar = _surface_binding_sidecar_path(surface)
                if sidecar is None:  # Defensive; surface is validated above.
                    raise RuntimeError("Could not resolve the canonical binding path.")
                details = self._prompt_surface_binding_details(sidecar)
                if details is None:
                    self.status_changed.emit("Surface binding was not changed.")
                    return
                geometry_id, case_id = details
                overwrite = sidecar.exists()
                if overwrite:
                    answer = QMessageBox.warning(
                        self,
                        "Replace reviewed surface binding?",
                        f"{sidecar.name} already exists. Replace it with a new "
                        "binding for the exact current body, mesh, units, and "
                        "reviewed IDs?",
                        QMessageBox.StandardButton.Yes
                        | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.No,
                    )
                    if answer != QMessageBox.StandardButton.Yes:
                        self.status_changed.emit(
                            "Surface binding refresh canceled; existing sidecar kept."
                        )
                        return
            except Exception as exc:
                self._show_error(str(exc))
                return

            def operation() -> Mapping[str, Any]:
                binding, written = adapter.write_surface_binding(
                    base,
                    surface,
                    surface_units=units,
                    geometry_id=geometry_id,
                    attestation_case_id=case_id,
                    attest_reviewed_registration=True,
                    overwrite=overwrite,
                )
                return {
                    "binding": dict(binding),
                    "sidecar": str(written),
                    "base": str(base),
                    "surface": str(surface),
                    "surface_units": units,
                    "identity_key": _surface_binding_identity_key(
                        base, surface, units
                    ),
                }

            self._start_operation("binding_write", operation)

        def _refresh_work_estimate(
            self,
            base_preflight: BaseGrimPreflight,
            *,
            validation_current: bool,
        ) -> AssemblyWorkEstimate:
            """Refresh the displayed estimate from current or reviewed inputs."""

            estimate = AssemblyWorkEstimate(available=False)
            plan = self.model.prepared_plan if validation_current else None
            if plan is not None:
                estimate = estimate_validated_assembly_plan_workload(plan)
            if not estimate.available:
                enabled_points = self.model.enabled_point_placement_ids
                enabled_lines = self.model.enabled_line_ids
                point_count = (
                    len(enabled_points)
                    if enabled_points is not None
                    else self.model.point_placement_count
                ) + len(self.model.mirrored_instance_ids("point"))
                line_count = (
                    len(enabled_lines)
                    if enabled_lines is not None
                    else self.model.line_path_count
                ) + len(self.model.mirrored_instance_ids("line"))
                segment_count = self.model.enabled_line_segment_count
                line_piece_count = max(
                    line_count,
                    segment_count * _PREVALIDATION_LINE_PIECES_PER_SEGMENT,
                )
                triangle_count, triangle_exact = surface_mesh_triangle_hint(
                    self.model.values.surface_mesh,
                    base_dir=self.model.values.base_dir,
                )
                values = self.model.values
                azimuth_count = len(values.study_azimuths_deg) if values.study_azimuths_deg else int(base_preflight.azimuth_count)
                elevation_count = len(values.study_elevations_deg) if values.study_elevations_deg else int(base_preflight.elevation_count)
                frequency_count = len(values.study_frequencies_ghz) if values.study_frequencies_ghz else int(base_preflight.frequency_count)
                estimate = estimate_assembly_workload(
                    look_count=azimuth_count * elevation_count,
                    frequency_count=frequency_count,
                    point_count=point_count,
                    line_path_count=line_count,
                    line_segment_count=segment_count,
                    line_piece_count=line_piece_count,
                    mesh_triangle_count=triangle_count,
                    shadow_enabled=bool(self.model.values.shadow),
                    quantities_validated=False,
                    line_piece_count_exact=False,
                    mesh_triangle_count_exact=triangle_exact,
                )
            self._current_work_estimate = estimate
            self.work_estimate_label.setText(
                format_assembly_work_estimate(estimate)
            )
            return estimate

        @staticmethod
        def _open_issues(*requirements) -> list[tuple[str, str]]:
            """(checklist row, what to do) for every requirement not yet met."""

            return [(row, text) for ready, row, text in requirements if not ready]

        def _describe_missing_preview(
            self, body_has_shape, mesh_ready, mesh_units_ready, has_body,
            has_placements, placement_units_ready, wing_count=0,
        ) -> str:
            """Say why chosen inputs cannot be drawn yet."""

            waiting = []
            if (has_placements or wing_count) and not placement_units_ready:
                counts = [
                    f"{count} {word}{'' if count == 1 else 's'}"
                    for count, word in (
                        (wing_count, "wing"),
                        (self.model.point_placement_count, "point"),
                        (self.model.line_path_count, "line"),
                    ) if count
                ]
                waiting.append(
                    "Choose the vehicle's units, above the parts list, to see the "
                    + (" and ".join(counts) or "parts")
                )
            if mesh_ready and not mesh_units_ready:
                waiting.append("Choose the mesh units to see the body")
            elif has_body and not body_has_shape and not mesh_ready:
                waiting.append("This body file holds no shape; choose its surface mesh to see it")
            return "\n".join(waiting)

        def _set_readiness_checklist(self, groups) -> None:
            """Render the live, grouped run gate shown under Checks and options."""

            if groups == getattr(self, "_readiness_groups", None):
                return
            self._readiness_groups = groups
            tree = self.readiness_checklist
            tree.setUpdatesEnabled(False)
            try:
                tree.clear()
                for group_label, requirements in groups:
                    required_rows = [row for row in requirements if row[2]]
                    group_ready = bool(required_rows) and all(
                        bool(row[1]) for row in required_rows
                    )
                    group = QTreeWidgetItem(
                        [
                            str(group_label),
                            "✓ Ready" if group_ready else "○ Action needed",
                        ]
                    )
                    group.setData(0, Qt.ItemDataRole.UserRole, bool(group_ready))
                    tree.addTopLevelItem(group)
                    for label, ready, required in requirements:
                        if not required:
                            status = "— Not required"
                        else:
                            status = "✓ Ready" if ready else "○ Needed"
                        child = QTreeWidgetItem([str(label), status])
                        child.setData(0, Qt.ItemDataRole.UserRole, bool(ready))
                        child.setData(1, Qt.ItemDataRole.UserRole, bool(required))
                        group.addChild(child)
                    group.setExpanded(True)
            finally:
                tree.setUpdatesEnabled(True)

        def _update_workflow_readiness(self) -> None:
            """Keep the compact step summary and actions honest and actionable."""

            input_error = ""
            try:
                self._pull_values()
            except ValueError as exc:
                input_error = str(exc)
            values = self.model.values

            point_selected = bool(values.point_locations_csv)
            line_selected = bool(values.line_locations_csv)
            wings = self.model.active_wings()
            wing_problems = self._wing_problems()
            rings, ring_problems = self.model.active_rings(), self._ring_problems()
            pieces, piece_problems = self.model.active_pieces(), self._piece_problems()
            placement_problems = self._placement_problems()
            wings_alone = self.model.is_wings_alone()
            missing_axes = self.model.missing_grid_axes() if wings_alone else ()
            placement_units_ready = bool(
                not (point_selected or line_selected or wings)
                or values.coordinate_units in UNIT_SCALE_M
            )
            try:
                point_current = (
                    point_selected and self.model.requirements_look_current("point")
                )
                line_current = (
                    line_selected and self.model.requirements_look_current("line")
                )
            except Exception:
                point_current = False
                line_current = False

            point_ids = len(self.model.point_dataset_ids)
            line_ids = len(self.model.line_dataset_ids)
            point_count = self.model.point_placement_count
            line_count = self.model.line_path_count
            segment_count = self.model.line_segment_count
            missing_mappings = self.model.missing_dataset_mappings()
            point_missing = tuple(
                value.split(":", 1)[1]
                for value in missing_mappings
                if value.startswith("point:")
            )
            line_missing = tuple(
                value.split(":", 1)[1]
                for value in missing_mappings
                if value.startswith("line:")
            )
            active_point_ids = self.model.active_point_dataset_ids()
            active_line_ids = self.model.active_line_dataset_ids()
            enabled_point_count = len(
                self.model.enabled_point_placement_ids or ()
            )
            enabled_line_count = len(self.model.enabled_line_ids or ())
            try:
                adapter = coerce_feature_workflow(self._service)
                service_ready = True
            except (RuntimeError, TypeError):
                adapter = None
                service_ready = False

            def existing_file(path: str) -> bool:
                if not _clean_path(path):
                    return False
                try:
                    return _resolved_user_path(
                        path, base_dir=values.base_dir
                    ).is_file()
                except OSError:
                    return False

            def existing_grim_file(path: str) -> bool:
                if not _clean_path(path):
                    return False
                try:
                    resolved = _resolved_user_path(path, base_dir=values.base_dir)
                    return (
                        resolved.is_file()
                        and resolved.suffix.casefold() == ".grim"
                    )
                except OSError:
                    return False

            def existing_surface_file(path: str) -> bool:
                if not _clean_path(path):
                    return False
                try:
                    resolved = _resolved_user_path(path, base_dir=values.base_dir)
                    return (
                        resolved.is_file()
                        and resolved.suffix.casefold() in SURFACE_MESH_SUFFIXES
                    )
                except OSError:
                    return False

            point_unusable = tuple(
                dataset_id
                for dataset_id in active_point_ids
                if _clean_path(values.point_datasets.get(dataset_id))
                and not existing_grim_file(values.point_datasets.get(dataset_id, ""))
            )
            line_unusable = tuple(
                dataset_id
                for dataset_id in active_line_ids
                if _clean_path(values.line_datasets.get(dataset_id))
                and not existing_grim_file(values.line_datasets.get(dataset_id, ""))
            )

            if not point_selected:
                point_text = "No point CSV selected."
            elif not point_current:
                point_text = "Point CSV needs refresh."
            else:
                count_label = (
                    f"{point_count} placement(s)"
                    if point_count
                    else f"{point_ids} response type(s)"
                )
                mapping_label = (
                    f"{len(point_missing)} response(s) missing"
                    if point_missing
                    else (
                        f"{len(point_unusable)} response file(s) not found"
                        if point_unusable
                        else "response files ready"
                    )
                )
                point_text = f"Point CSV ready — {count_label}; {mapping_label}."

            if not line_selected:
                line_text = "No line CSV selected."
            elif not line_current:
                line_text = "Line CSV needs refresh."
            else:
                count_label = (
                    f"{line_count} path(s), {segment_count} segment(s)"
                    if line_count or segment_count
                    else f"{line_ids} response type(s)"
                )
                mapping_label = (
                    f"{len(line_missing)} response(s) missing"
                    if line_missing
                    else (
                        f"{len(line_unusable)} response file(s) not found"
                        if line_unusable
                        else "response files ready"
                    )
                )
                line_text = f"Line CSV ready — {count_label}; {mapping_label}."

            self.point_csv_summary.setText(point_text)
            self.line_csv_summary.setText(line_text)
            selected_parts = []
            if point_selected:
                selected_parts.append(
                    f"{enabled_point_count} of {point_count or '?'} points"
                )
            if line_selected:
                selected_parts.append(
                    f"{enabled_line_count} of {line_count or '?'} lines "
                    f"({segment_count or '?'} segments)"
                )
            strict_feature_library = bool(values.require_feature_manifests)
            production_profile = bool(
                strict_feature_library and not values.allow_legacy_base_metadata
            )
            certified_body_profile = bool(
                values.require_body_mesh_certification
            )
            if certified_body_profile:
                qa_mode = (
                    "Production — certified fine-mesh body, strict metadata, "
                    "certified response manifests"
                )
            elif production_profile:
                qa_mode = (
                    "General body — strict metadata and response manifests"
                )
            else:
                qa_mode = ""
            self.build_summary_label.setText(
                f"In use: {', '.join(selected_parts)}." + (f" Checks: {qa_mode}." if qa_mode else "")
                if selected_parts else ""
            )
            shadow_state = "on" if values.shadow else "off"
            normals_state = (
                "flipped" if values.flip_surface_normals else "as stored"
            )
            self.effective_physics_label.setText(
                "Effective settings — "
                f"body shadowing: {shadow_state}; mesh normals: {normals_state}; "
                "nose azimuth: "
                + ("not set" if values.nose_azimuth_deg is None else f"{values.nose_azimuth_deg:g}°")
                + "; "
                f"skin distance ≤ {values.skin_tol_m / UNIT_SCALE_M['inches']:.6g} in; "
                f"two-way phase error ≤ {values.skin_phase_tol_deg:.4g}°; "
                f"normal mismatch ≤ {values.normal_tol_deg:.4g}°."
            )
            self.advanced_section.set_title(
                "Placement tolerances and strict checks"
                + (
                    " · certified BoR" if certified_body_profile
                    else " · strict" if strict_feature_library else ""
                )
            )

            has_body = bool(values.base_grim)
            base_preflight = preflight_base_grim(
                values.base_grim, base_dir=values.base_dir
            )
            body_ready = base_preflight.valid
            self.surface_picker.edit.setPlaceholderText(
                "Not needed: the body file holds the shape"
                if base_preflight.embedded_bor else ""
            )
            for control in (self.surface_units, self.surface_dimensions_label):
                self.body_form.setRowVisible(control, bool(values.surface_mesh))
            self.body_preview_help.setText(base_preflight.summary)
            self.body_response_summary.setToolTip(
                response_summary(values.base_grim, base_dir=values.base_dir)
                if values.base_grim else ""
            )
            self.body_response_summary.setText(
                response_brief(self.body_response_summary.toolTip())
                if values.base_grim else
                "The clean body's response, from any solver. Without one, solve its "
                "mesh in the PO Solver tab."
                + (
                    " For wings on their own, leave this out and enter the frequencies "
                    "and angles under Checks and options." if wings_alone else ""
                )
            )
            self.study_note.setText(
                "There is no body file, so enter every frequency and angle here, as a "
                "list (1, 2, 3) or as start:stop:step."
                if wings_alone else
                "Blank uses everything in the body file. To use less, enter some of its "
                "stored values as a list (1, 2, 3) or as start:stop:step. Nothing is "
                "interpolated."
            )
            has_placements = point_selected or line_selected
            has_enabled_features = bool(
                self.model.enabled_point_placement_ids
                or self.model.enabled_line_ids
                or (
                    not self.model.point_instances
                    and not self.model.line_instances
                    and has_placements
                )
            )
            channel_problem = (
                base_preflight.channel_problem(placed=has_enabled_features) if body_ready else "")
            placement_files_ready = (
                (not point_selected or existing_file(values.point_locations_csv))
                and (not line_selected or existing_file(values.line_locations_csv))
            )
            scans_current = (
                placement_files_ready
                and (not point_selected or point_current)
                and (not line_selected or line_current)
            )
            mappings_complete = not point_missing and not line_missing
            response_files_ready = (
                mappings_complete and not point_unusable and not line_unusable
            )
            surface_selected = bool(values.surface_mesh)
            surface_units_ready = bool(
                not surface_selected or values.surface_units in UNIT_SCALE_M
            )
            surface_file_ready = existing_surface_file(values.surface_mesh)
            surface_required = bool(
                body_ready
                and has_enabled_features
                and (base_preflight.requires_surface_mesh or (self.shadow.isChecked() and not base_preflight.embedded_bor))
            )
            surface_ready = (
                surface_file_ready
                if surface_required
                else not surface_selected or surface_file_ready
            )
            self._update_surface_dimensions_display(base_preflight)
            binding_status = assess_surface_binding_readiness(
                base_grim=values.base_grim,
                surface_mesh=values.surface_mesh,
                surface_units=values.surface_units,
                production_profile=production_profile,
                base_dir=values.base_dir,
                checked_key=self._surface_binding_checked_key,
                checked_binding=self._surface_binding_checked,
                error_key=self._surface_binding_error_key,
                check_error=self._surface_binding_error,
                tools_available=bool(
                    adapter is not None
                    and callable(adapter.check_surface_binding)
                ),
            )
            self.surface_binding_status.setText(binding_status.message)
            self.surface_binding_status.setProperty(
                "bindingState", binding_status.code
            )
            if self.surface_binding_status.property("styledBindingState") != binding_status.code:
                self.surface_binding_status.setProperty(
                    "styledBindingState", binding_status.code
                )
                style = self.surface_binding_status.style()
                style.unpolish(self.surface_binding_status)
                style.polish(self.surface_binding_status)
            binding_action_ready = bool(
                not self.job_is_running()
                and binding_status.external_body
                and surface_file_ready
                and surface_units_ready
            )
            self.check_surface_binding_button.setEnabled(
                binding_action_ready
                and adapter is not None
                and callable(adapter.check_surface_binding)
                and binding_status.sidecar_path is not None
                and binding_status.sidecar_path.is_file()
            )
            self.bind_surface_button.setEnabled(
                binding_action_ready
                and adapter is not None
                and callable(adapter.write_surface_binding)
            )
            self.bind_surface_button.setText(
                "Refresh binding…"
                if binding_status.sidecar_path is not None
                and binding_status.sidecar_path.is_file()
                else "Bind body to mesh…"
            )
            has_output = bool(values.output_grim)
            output_ready = has_output
            if has_output:
                try:
                    self.model._validate_output_target()
                except (OSError, ValueError):
                    output_ready = False
            bias_text = self.shadow_bias.text().strip()
            settings_ready = True
            if bias_text:
                try:
                    bias_value = float(bias_text)
                    settings_ready = math.isfinite(bias_value) and bias_value >= 0.0
                except ValueError:
                    settings_ready = False
            try:
                parse_nose_azimuth(self.nose_azimuth.text())
                nose_ready = True
            except ValueError:
                nose_ready = False
            self.build_summary_label.setVisible(
                has_placements and (point_current or line_current)
            )
            full_ready = all(
                (
                    service_ready,
                    body_ready or (wings_alone and not missing_axes),
                    not channel_problem,
                    not wing_problems,
                    not ring_problems,
                    not piece_problems,
                    not placement_problems,
                    scans_current,
                    response_files_ready,
                    output_ready,
                    surface_ready,
                    placement_units_ready,
                    surface_units_ready,
                    binding_status.ready or not has_enabled_features,
                    settings_ready,
                    nose_ready,
                )
            )
            validation_current = bool(
                self._validated_plan_current
                and service_ready
                and adapter is not None
                and self.model.validated_plan_is_current(adapter)
            )
            if not validation_current:
                self._validated_plan_current = False
            self._refresh_work_estimate(
                base_preflight,
                validation_current=validation_current,
            )

            warnings_reviewed = bool(
                not self._validation_warning_count
                or self.validation_warning_ack.isChecked()
            )
            self._set_readiness_checklist(
                (
                    (
                        "Body",
                        (
                            ("GHOST feature backend", service_ready, True),
                            ("Clean-body response", body_ready and not channel_problem, not wings_alone),
                            ("Frequencies and angles", not missing_axes, wings_alone),
                            ("Nose azimuth valid", nose_ready, True),
                            (
                                "Surface mesh",
                                surface_ready,
                                bool(surface_selected or surface_required),
                            ),
                            (
                                "Surface mesh units",
                                surface_units_ready,
                                bool(surface_selected),
                            ),
                            (
                                "Reviewed solve ↔ mesh binding",
                                binding_status.ready,
                                bool(binding_status.required and has_enabled_features),
                            ),
                        ),
                    ),
                    (
                        "Parts",
                        (
                            ("Wings complete", not wing_problems, bool(wings)),
                            ("Gaps around the body complete", not ring_problems, bool(rings)),
                            ("3-D parts complete", not piece_problems, bool(pieces)),
                            ("Placement CSV selected", has_placements, has_placements),
                            ("Placement coordinate units", placement_units_ready, bool(has_placements or wings)),
                            ("Placement CSV read", scans_current, has_placements),
                            ("Body-only baseline when no features enabled", True,
                             not (has_enabled_features or wings or rings or pieces)),
                            ("Every dataset_id mapped", mappings_complete, True),
                            ("Mapped response files available", response_files_ready, True),
                        ),
                    ),
                    (
                        "Build",
                        (
                            ("Advanced settings valid", settings_ready, True),
                            ("Output response selected", output_ready, True),
                            ("Placements validated", validation_current, True),
                            (
                                "Body mesh certificate",
                                validation_current,
                                bool(certified_body_profile),
                            ),
                            (
                                "Validation warnings reviewed",
                                warnings_reviewed,
                                bool(self._validation_warning_count),
                            ),
                        ),
                    ),
                )
            )

            issues = self._open_issues(
                (service_ready, "GHOST feature backend",
                 "the GHOST backend is unavailable; repair the GRIM installation"),
                (has_body or wings_alone, "Clean-body response", "choose the body's response file, or solve its mesh in the PO Solver tab"),
                (len(missing_axes) < 3, "Clean-body response",
                 "choose the body's response file, or enter frequencies and angles for wings "
                 "on their own"),
                (not missing_axes or len(missing_axes) == 3, "Frequencies and angles",
                 "enter the " + " and ".join(missing_axes)),
                (body_ready or not has_body, "Clean-body response", base_preflight.summary),
                (not channel_problem, "Clean-body response", channel_problem),
                (nose_ready, "Nose azimuth valid",
                 "enter the nose azimuth as a number, or leave it blank"),
                (surface_ready, "Surface mesh",
                 "choose the body's surface mesh (.stl, .facet, .exo or .e)"),
                (surface_units_ready or not surface_ready, "Surface mesh units",
                 "choose the units of the surface mesh"),
                (placement_units_ready, "Placement coordinate units",
                 "choose the vehicle's units, above the parts list"),
                *((False, f"Wing: {name}", text) for (_kind, name), text in wing_problems),
                *((False, f"Gap: {name}", text) for (_kind, name), text in ring_problems),
                *((False, f"Part: {name}", text) for (_kind, name), text in piece_problems),
                *((False, f"{kind.capitalize()}: {name}", text) for (kind, name), text in placement_problems),
                (scans_current, "Placement CSV read",
                 "read the placement CSV again, and correct any error it reports"),
                (mappings_complete, "Every dataset_id mapped",
                 "choose a response file for "
                 + _short_list(part_label(name) for name in point_missing + line_missing)),
                (response_files_ready or not mappings_complete,
                 "Mapped response files available",
                 "find the missing response file for "
                 + _short_list(part_label(name) for name in point_unusable + line_unusable)),
                (binding_status.ready or not (has_enabled_features and binding_status.required),
                 "Reviewed solve ↔ mesh binding", binding_status.message.lstrip("✗⚠○ ")),
                (settings_ready, "Advanced settings valid",
                 "enter the shadow ray bias as a number of 0 or more, or leave it blank"),
                (has_output, "Output response selected", "choose where to save the result"),
                (output_ready or not has_output, "Output response selected",
                 "save the result under a name that is not one of the inputs"),
                (not input_error or not (nose_ready and settings_ready), "Study scope",
                 input_error),
            )
            body_rows = {"Clean-body response", "Nose azimuth valid", "Surface mesh",
                         "Surface mesh units", "Reviewed solve ↔ mesh binding"}
            self._part_problems = {
                **{("body", ""): text.rstrip(".") for row, text in reversed(issues) if row in body_rows},
                **dict(wing_problems), **dict(ring_problems), **dict(piece_problems), **dict(placement_problems),
                **{(kind, ""): "read the CSV again, and correct any error it reports"
                   for kind, unread in (("point", point_selected and not point_current),
                                        ("line", line_selected and not line_current)) if unread},
                **{(kind, name): text
                   for kind, names, text in (
                       ("point", point_missing, "choose its response file"),
                       ("line", line_missing, "choose its response file"),
                       ("point", point_unusable, "its response file was not found"),
                       ("line", line_unusable, "its response file was not found"))
                   for name in names},
            }
            if issues:
                self._next_requirement, first = issues[0]
                next_step = (
                    f"{len(issues)} things left. Next: " if len(issues) > 1 else "1 thing left: "
                ) + first.rstrip(".") + "."
            elif not validation_current:
                self._next_requirement = ""
                next_step = "Ready to build." + (
                    "" if has_enabled_features or wings or rings or pieces
                    else " This saves the body alone; add other parts first if you want them."
                )
            elif self._validation_warning_count and not self.validation_warning_ack.isChecked():
                self._next_requirement = "Validation warnings reviewed"
                next_step = "Next: read what can change the result and accept it."
            else:
                # Accepting the messages above also settles what is left to check.
                count = 0 if self._validation_warning_count else self._things_to_check
                self._next_requirement = "Things to check" if count else ""
                things = f"{count} thing{'' if count == 1 else 's'} to check"
                if self._saved_output:
                    next_step = f"Done. Saved {self._saved_output}. " + (
                        f"{things}." if count else "Change anything and build again.")
                else:
                    next_step = "Placements checked. " + (
                        f"{things}, or build now." if count else "Ready to build.")
            self._set_next_step(next_step, todo=bool(self._next_requirement))

            busy = self.job_is_running()
            self.next_step_action.setVisible(bool(self._next_requirement))
            self.next_step_action.setEnabled(not busy and not self._placement_editors)
            input_preview_supported = bool(
                service_ready
                and adapter is not None
                and callable(adapter.preview_inputs)
            )
            preview_possible = bool(
                (not has_body or body_ready)
                and placement_units_ready
                and surface_units_ready
                and any(
                    (
                        body_ready,
                        surface_file_ready,
                        point_selected and existing_file(values.point_locations_csv),
                        line_selected and existing_file(values.line_locations_csv),
                        len(wings) > len(wing_problems),
                        len(rings) > len(ring_problems),
                    )
                )
            )
            self.scan_button.setEnabled(not busy and service_ready and has_placements)
            self.input_preview_button.setEnabled(
                not busy
                and input_preview_supported
                and preview_possible
            )
            self.preview_hint.emit(self._describe_missing_preview(
                body_ready and base_preflight.embedded_bor, surface_file_ready,
                surface_units_ready, has_body, has_placements, placement_units_ready, len(wings)))
            self.preview_button.setEnabled(not busy and full_ready)
            self.build_button.setEnabled(
                not busy and full_ready and (not validation_current or warnings_reviewed)
            )
            self.point_clear_button.setEnabled(not busy and point_selected)
            self.line_clear_button.setEnabled(not busy and line_selected)
            self._sync_editor_context_lock()
            if input_error:
                self.preview_button.setEnabled(False)
                self.build_button.setEnabled(False)
                self.input_preview_button.setEnabled(False)
                self.build_button.setToolTip(input_error)
            self._style_build_button()
            self._refresh_vehicle_ui()

        def _style_build_button(self) -> None:
            """Only a build button that can be pressed stands out."""

            primary = self.build_button.isEnabled()
            if bool(self.build_button.property("primaryAction")) != primary:
                self.build_button.setProperty("primaryAction", primary)
                style = self.build_button.style()
                style.unpolish(self.build_button)
                style.polish(self.build_button)

        def job_is_running(self) -> bool:
            # A thread that has ended still counts until _operation_thread_finished has run. That
            # call would otherwise drop the worker of a job started in between, while it runs.
            return self._thread is not None

        def is_busy(self) -> bool:
            """Return whether discovery, validation, or assembly is active."""

            return self.job_is_running()

        def busy_operation(self) -> str:
            return str(self._active_kind)

        def can_close(self) -> bool:
            """Closing is safe after any active worker reaches a safe boundary."""

            return not self.is_busy() and all(editor._thread is None for editor in self._placement_editors.values())

        @Slot()
        def request_cancel(self) -> None:
            """Request cooperative cancellation of validation or assembly."""

            if self._active_kind not in {"preview", "build"} or self._worker is None:
                return
            self._worker.request_cancel()
            self.cancel_operation_button.setEnabled(False)
            if self._active_kind == "preview":
                self.operation_progress.setFormat("Canceling validation safely…")
                self.status_changed.emit(
                    "Validation cancellation requested. Finishing the current safe "
                    "check; no reviewed plan will be retained."
                )
            else:
                self.operation_progress.setFormat("Canceling assembly safely…")
                self.status_changed.emit(
                    "Assembly cancellation requested. Finishing the current safe "
                    "numerical step; no partial output will be published."
                )

        def closeEvent(self, event: Any) -> None:
            if not self.request_close(self):
                event.ignore()
                return
            super().closeEvent(event)

        def _base_path_changed(self) -> None:
            self._schedule_geometry_preview()
            base = self.base_picker.path()
            previous = self.model.values.base_grim
            if base and base != previous and not self._loading_recipe and preflight_base_grim(base, base_dir=self.model.values.base_dir).embedded_bor:
                self.shadow.setChecked(True)
            self._mark_preview_stale()
            if base and not self.output_picker.path():
                source = Path(base)
                suggestion = source.with_name(source.stem + "_vehicle.grim")
                self.output_picker.set_path(str(suggestion))
            self.model.values.base_grim = base
            if base != previous:
                self._enter_solved_mesh(beside=True)
            self._refresh_spatial_feature_tree()
            self._update_workflow_readiness()

        def _enter_solved_mesh(self, *, beside: bool) -> None:
            """Fill in the mesh that the PO solver made the body from, and its units.

            It is the chosen one, or else the one ``beside`` the response.
            """

            solved = None if self._loading_recipe else solved_mesh(
                self.base_picker.path(), self.surface_picker.path(),
                beside=beside, base_dir=self.model.values.base_dir)
            if solved is None:
                return
            self.surface_units.setCurrentIndex(self.surface_units.findData(solved["units"]))
            self.flip_normals.setChecked(solved["flip_normals"])
            if self.surface_picker.path() != solved["mesh"]:
                self.surface_picker.set_path(solved["mesh"])
                self._surface_path_changed()

        def _surface_path_changed(self) -> None:
            self._schedule_geometry_preview()
            """Default a newly selected mesh to physically safer shadowing."""

            selected = self.surface_picker.path()
            previous = _clean_path(self.model.values.surface_mesh)
            newly_selected = bool(selected and selected != previous)
            if newly_selected and not self._loading_recipe:
                self.shadow.blockSignals(True)
                try:
                    self.shadow.setChecked(True)
                finally:
                    self.shadow.blockSignals(False)
            self.model.values.surface_mesh = selected
            if newly_selected:
                self._enter_solved_mesh(beside=False)
            self._mark_preview_stale()

        def _schedule_geometry_preview(self, *_args) -> None:
            if not self._loading_recipe:
                self._geometry_preview_pending = True
                self._geometry_preview_timer.start()

        def _try_geometry_preview(self) -> None:
            if not self._geometry_preview_pending or self._thread is not None:
                return
            self._geometry_preview_pending = False
            if self.input_preview_button.isEnabled() and not self._validated_plan_current:
                self.preview_inputs()

        def _output_path_changed(self) -> None:
            try:
                supports_retarget = coerce_feature_workflow(self._service).retarget_output is not None
            except (RuntimeError, TypeError):
                supports_retarget = False
            if supports_retarget:
                self.model.values.output_grim = self.output_picker.path()
                self._saved_output = ""
                self._set_recipe_dirty()
                self._update_workflow_readiness()
            else:
                self._mark_preview_stale()

        def _drop_review(self) -> None:
            """Forget the checked plan after any input change."""

            self.model.invalidate_prepared_plan()
            self._validated_plan_current = False
            self._saved_output = ""
            self._clear_validation_qa("Not checked since the last change.")
            self._set_recipe_dirty()
            self._update_workflow_readiness()

        @Slot()
        def _mark_checks_stale(self, *_args: Any) -> None:
            """A response or setting changed: the drawing holds, the checks do not."""

            if self._loading_recipe:
                return
            self._drop_review()
            self.checks_stale.emit()

        @Slot()
        def _mark_preview_stale(self, *_args: Any) -> None:
            if self._loading_recipe:
                return
            had_current_review = bool(
                self._preview_is_current or self._validated_plan_current
            )
            self._preview_is_current = False
            self._drop_review()
            if had_current_review:
                self.preview_stale.emit("The inputs changed since this was drawn.")

        def _placement_csv_changed(self, kind: str) -> None:
            selected_path = (
                self.point_csv_picker.path()
                if kind == "point"
                else self.line_csv_picker.path()
            )
            if self.model.feature_selection_source_changed(kind, selected_path):
                self.model.clear_feature_selection(kind)
            if kind == "point":
                self.model.values.point_locations_csv = selected_path
            else:
                self.model.values.line_locations_csv = selected_path
                if not selected_path or Path(selected_path).parent != self._draft_path.parent:
                    self.model.values.line_sources.clear()      # its lines are read from that file itself

            if self.model.requirements_look_current(kind):
                self._update_workflow_readiness()
                return

            self._mark_preview_stale()
            self.model.invalidate_dataset_requirements(kind)
            if selected_path and not self._loading_recipe:
                self._match_kinds.add(kind)
            if kind == "point":
                self.point_mapping.set_dataset_ids(())
            else:
                self.line_mapping.set_dataset_ids(())
            self._refresh_spatial_feature_tree()
            picker = self.point_csv_picker if kind == "point" else self.line_csv_picker
            if picker.path():
                self.refresh_dataset_ids()
            else:
                self.status_changed.emit(
                    f"Removed the {kind}s from this vehicle."
                )
                self._update_workflow_readiness()

        def _match_responses_by_name(self, beside: str = "") -> list[str]:
            """Fill blank responses from files named exactly like the feature.

            Looks beside the CSV that was just chosen or added and among the loaded
            datasets. Two different files with the name leave it blank, and a
            response that is already set is never replaced.
            """

            kinds, self._match_kinds = self._match_kinds, set()
            filled = []
            for kind in sorted(kinds, reverse=True):
                editor = self.point_mapping if kind == "point" else self.line_mapping
                missing = editor.missing_ids()
                picker = self.point_csv_picker if kind == "point" else self.line_csv_picker
                if not missing or not picker.path():
                    continue
                candidates = [
                    Path(entry.usable_path) for entry in self._loaded_dataset_catalog
                    if entry.usable_path
                ]
                folder = _resolved_user_path(
                    beside or picker.path(), base_dir=self.model.values.base_dir
                ).parent
                try:
                    candidates.extend(
                        Path(entry.path) for entry in os.scandir(folder)
                        if entry.name.casefold().endswith(".grim")
                    )
                except OSError:
                    pass
                taken = {
                    _path_key(_resolved_user_path(path, base_dir=self.model.values.base_dir))
                    for path in (self.base_picker.path(), self.output_picker.path()) if path
                }
                by_name: dict[str, dict[str, Path]] = {}
                for path in candidates:
                    if _path_key(path) not in taken:
                        by_name.setdefault(path.stem.casefold(), {})[_path_key(path)] = path
                for dataset_id in missing:
                    matches = list(by_name.get(dataset_id.casefold(), {}).values())
                    if len(matches) == 1:
                        editor.set_path(dataset_id, str(matches[0]))
                        self._name_matched[(kind, dataset_id)] = str(matches[0])
                        filled.append(matches[0].name)
            return filled

        def _clear_placement_csv(self, kind: str) -> None:
            picker = self.point_csv_picker if kind == "point" else self.line_csv_picker
            picker.set_path("")
            self.model.clear_feature_selection(kind)
            self._placement_csv_changed(kind)

        def _pull_response_settings(self, values) -> None:
            """Settings of names that are missing for now stay: a CSV that is chosen again empties the table first."""
            values.point_response_settings = {**values.point_response_settings, **self.point_mapping.response_settings()}
            values.line_response_settings = {**values.line_response_settings, **self.line_mapping.response_settings()}

        def _response_settings_changed(self) -> None:
            self._pull_response_settings(self.model.values)
            self._mark_checks_stale()

        def _mapping_changed(self) -> None:
            self.model.values.point_datasets = self.point_mapping.mapping()
            self.model.values.line_datasets = self.line_mapping.mapping()
            self._refresh_spatial_feature_tree()
            self._mark_checks_stale()

        def _toggle_schema_help(self, kind: str, checked: bool) -> None:
            if kind == "point":
                button = self.point_format_button
                label = self.point_schema_label
                help_label = self.point_help_label
            else:
                button = self.line_format_button
                label = self.line_schema_label
                help_label = self.line_help_label
            label.setVisible(bool(checked))
            help_label.setVisible(bool(checked))
            button.setText("Hide guide" if checked else "CSV guide")

        def _remember_surface_dimensions(self, preview: Any) -> None:
            """Cache physical mesh spans only for the exact previewed selection."""

            geometry = getattr(preview, "preview_geometry", preview)
            triangles = getattr(geometry, "surface_triangles_cad_m", None)
            text = _surface_dimensions_summary(
                triangles,
                surface_units=self.model.values.surface_units,
            )
            try:
                key = _surface_preview_identity_key(
                    self.model.values.surface_mesh,
                    self.model.values.surface_units,
                    base_dir=self.model.values.base_dir,
                )
            except OSError:
                key = None
            self._surface_dimensions_key = key if text else None
            self._surface_dimensions_text = text

        def _update_surface_dimensions_display(
            self,
            base_preflight: BaseGrimPreflight | None = None,
        ) -> None:
            values = self.model.values
            if not _clean_path(values.surface_mesh):
                preflight = base_preflight or preflight_base_grim(
                    values.base_grim, base_dir=values.base_dir
                )
                text = (
                    "The body file holds the shape."
                    if preflight.embedded_bor else "No mesh chosen."
                )
                self.surface_dimensions_label.setText(text)
                return
            if values.surface_units not in UNIT_SCALE_M:
                self.surface_dimensions_label.setText(
                    "Choose the mesh units to see its size."
                )
                return
            if (
                self._surface_dimensions_key is None
                or not self._surface_dimensions_text
            ):
                self.surface_dimensions_label.setText(
                    "Shown once the mesh has been read."
                )
                return
            try:
                current_key = _surface_preview_identity_key(
                    values.surface_mesh,
                    values.surface_units,
                    base_dir=values.base_dir,
                )
            except OSError:
                current_key = None
            if (
                current_key is not None
                and current_key == self._surface_dimensions_key
                and self._surface_dimensions_text
            ):
                self.surface_dimensions_label.setText(
                    self._surface_dimensions_text
                )
                return
            self.surface_dimensions_label.setText(
                "Shown once the mesh has been read."
            )

        def _save_template(self, kind: str) -> None:
            default_name = (
                "point_features_template.csv"
                if kind == "point"
                else "line_features_template.csv"
            )
            path, _ = QFileDialog.getSaveFileName(
                self,
                f"Save blank {kind} placement CSV template",
                default_name,
                "CSV placement file (*.csv);;All files (*)",
            )
            if not path:
                return
            try:
                saved = write_placement_csv_template(kind, path)
            except Exception as exc:
                self._show_error(str(exc))
                return
            self.status_changed.emit(
                f"Saved a blank {kind} CSV: {saved}. Add a row per placement, then choose it here."
            )

        def _edit_placements(self, kind: str) -> None:
            """Open a modeless editor so existing 3-D selection stays usable."""
            try:
                existing = self._placement_editors.get(kind)
                if existing is not None:
                    existing.show()
                    existing.raise_()
                    return
                self._pull_values()
                values = self.model.values
                if values.coordinate_units not in UNIT_SCALE_M:
                    raise ValueError("Choose placement coordinate units before authoring geometry.")
                adapter = coerce_feature_workflow(self._service)
                from GRIM_Backend.assembly.placement_editor import PlacementEditor
                preview_arguments = {
                    "base_grim": values.base_grim or None,
                    "surface_mesh": values.surface_mesh or None,
                    "surface_units": values.surface_units or None,
                    "base_dir": values.base_dir,
                }
                scale = UNIT_SCALE_M[values.coordinate_units]
                flip = values.flip_surface_normals
                editor_context = self._placement_context()
                def validate_context():
                    if self._placement_context() != editor_context:
                        raise ValueError("Assembly units or body geometry changed while this editor was open. Restore the original context before saving or projecting these coordinates.")
                def surface_loader():
                    if adapter.preview_inputs is None:
                        raise ValueError("Surface helper requires the current GHOST preview service.")
                    preview = adapter.preview_inputs(**preview_arguments)
                    from ghost_backend.geometry.surface import TriangleSurface
                    triangles = preview.surface_triangles_cad_m
                    surface = None if triangles is None else TriangleSurface(triangles, flip_normals=flip)
                    return surface, preview.body_profile_rho_z_m, scale
                def validate_csv(path):
                    adapter.discover(**{f"{kind}_locations_csv": path})
                editor = PlacementEditor(kind,
                    columns=POINT_PLACEMENT_COLUMNS if kind == "point" else LINE_PLACEMENT_COLUMNS,
                    units=values.coordinate_units,
                    path=values.point_locations_csv if kind == "point" else values.line_locations_csv,
                    base_dir=values.base_dir, surface_loader=surface_loader,
                    validator=validate_csv, context_validator=validate_context, parent=self)
                if editor.path is None or editor.path.resolve().parent == self._draft_path.parent.resolve():
                    self._draft_path.parent.mkdir(parents=True, exist_ok=True)
                    editor.save_path = editor.path or self._draft_path.with_name(self._draft_path.stem + f"_{kind}.csv")
                    editor.dialog_buttons.button(QDialogButtonBox.Save).setText("Apply placements")
                editor.instance_selected.connect(self.feature_instance_selected.emit)
                if kind == "line":
                    before = editor.rows()
                    editor.saved.connect(lambda _path: self._lines_edited(before, editor.rows()))
                editor.saved.connect(self.set_point_csv if kind == "point" else self.set_line_csv)
                def finished(_result):
                    self._placement_editors.pop(kind, None)
                    self._sync_editor_context_lock()
                    self._update_workflow_readiness()
                editor.finished.connect(finished)
                editor.finished.connect(editor.deleteLater)
                self._placement_editors[kind] = editor
                self._sync_editor_context_lock()
                editor.show()
            except Exception as exc:
                self._show_error(str(exc))

        def _placement_context(self) -> tuple:
            return (self.base_picker.path(), self.surface_picker.path(),
                    self.coordinate_units.currentData(), self.surface_units.currentData(),
                    self.flip_normals.isChecked(), self.model.values.base_dir)

        def _sync_editor_context_lock(self) -> None:
            locked = bool(self._placement_editors)
            busy = self._thread is not None
            self.new_vehicle_action.setEnabled(not locked and not busy)
            for widget in (self.base_picker, self.surface_picker, self.coordinate_units,
                           self.surface_units, self.flip_normals, self.load_recipe_button,
                           self.create_variant_button):
                widget.setEnabled(not locked and not busy)
            self.add_part_button.setEnabled(not locked and not busy)
            self.remove_part_button.setEnabled(not locked and not busy)
            if locked:
                self.preview_button.setEnabled(False)
                self.build_button.setEnabled(False)
                self._style_build_button()
                self._set_next_step(
                    "Apply or close the placement editor before building the vehicle.", todo=True
                )

        def select_feature_instance(self, kind: str, identifier: str) -> None:
            """Select the matching authoring row after a 3-D pick."""
            instances = self.model.point_instances if kind == "point" else self.model.line_instances
            if identifier not in {instance[0] for instance in instances}:
                identifier = identifier.removesuffix(" (mirror)")  # its row is the original's
            editor = self._placement_editors.get(kind)
            if editor is not None:
                for index, row in enumerate(editor.rows()):
                    if row[0] == identifier:
                        editor.table.selectRow(index)
                        editor.table.scrollToItem(editor.table.item(index, 0))
                        break
            for instance in instances:
                if instance[0] == identifier:
                    self.show_part(kind, instance[1])
                    break

        def _study_changed(self) -> None:
            try:
                for key, control in self.study_fields.items():
                    setattr(self.model.values, key, parse_study_samples(control.text()))
                self._mark_checks_stale()
            except ValueError as exc:
                self._show_error(str(exc))

        def _pull_values(self) -> None:
            for key, control in self.study_fields.items():
                setattr(self.model.values, key, parse_study_samples(control.text()))
            values = self.model.values
            values.base_grim = self.base_picker.path()
            values.output_grim = self.output_picker.path()
            values.coordinate_units = str(self.coordinate_units.currentData())
            values.surface_mesh = self.surface_picker.path()
            values.surface_units = str(self.surface_units.currentData())
            values.flip_surface_normals = self.flip_normals.isChecked()
            values.shadow = self.shadow.isChecked()
            values.nose_azimuth_deg = parse_nose_azimuth(self.nose_azimuth.text())
            bias = self.shadow_bias.text().strip()
            try:
                values.shadow_bias_m = None if not bias else float(bias) * UNIT_SCALE_M["inches"]
            except ValueError as exc:
                raise ValueError("Shadow bias must be a number in inches or blank.") from exc
            values.point_locations_csv = self.point_csv_picker.path()
            values.line_locations_csv = self.line_csv_picker.path()
            values.point_datasets = self.point_mapping.mapping()
            values.line_datasets = self.line_mapping.mapping()
            self._pull_response_settings(values)
            values.skin_tol_m = self.skin_tol.value() * UNIT_SCALE_M["inches"]
            values.skin_phase_tol_deg = self.phase_tol.value()
            values.normal_tol_deg = self.normal_tol.value()
            (
                values.allow_legacy_base_metadata,
                values.require_feature_manifests,
                values.require_body_mesh_certification,
            ) = self._validation_profile_flags()

        @Slot(str)
        def _show_status(self, text: str) -> None:
            self.status_label.setText(text)
            # The bar above already says it.
            self.status_label.setVisible(bool(text.strip()) and text != self.next_step_label.text())

        def _show_error(self, text: str) -> None:
            message = str(text).strip() or "Feature assembly failed."
            if message in self.status_label.text():     # it stands there, with what follows from it
                message = self.status_label.text()
            self.status_changed.emit(message)
            self.build_failed.emit(message)
            self._update_workflow_readiness()

        @Slot()
        def refresh_dataset_ids(self) -> None:
            if self.job_is_running():
                self.status_changed.emit("A feature operation is already running.")
                return
            try:
                self._pull_values()
                if not (
                    self.model.values.point_locations_csv
                    or self.model.values.line_locations_csv
                ):
                    self.model.update_dataset_requirements(
                        {"point_dataset_ids": (), "line_dataset_ids": ()}
                    )
                    self._apply_requirements_to_tables()
                    self.status_changed.emit("Select a placement CSV to discover IDs.")
                    return
                adapter = coerce_feature_workflow(self._service)
            except Exception as exc:
                self._show_error(str(exc))
                return
            self._discovery_paths = (
                self.model.values.point_locations_csv,
                self.model.values.line_locations_csv,
            )
            self._start_operation(
                "discover",
                lambda: self.model.query_dataset_ids(adapter),
            )

        def _apply_requirements_to_tables(self) -> None:
            notices = getattr(self.model, "membership_advisories", ())
            if notices:
                self._recipe_source_warnings = tuple(dict.fromkeys((*self._recipe_source_warnings, *notices)))
                self.status_changed.emit(" ".join(notices))
                self.membership_notice.setText(" ".join(notices))
                self.membership_notice.show()
                self.feature_selection_section.header.setChecked(True)
            self.point_mapping.set_dataset_ids(
                self.model.point_dataset_ids,
                self.model.values.point_datasets,
                self.model.values.point_response_settings,
            )
            self.line_mapping.set_dataset_ids(
                self.model.line_dataset_ids,
                self.model.values.line_datasets,
                self.model.values.line_response_settings,
            )
            self._refresh_spatial_feature_tree()

        def _refresh_spatial_feature_tree(self) -> None:
            self.spatial_feature_tree.set_configuration(self.model)
            self.point_mapping.set_required_dataset_ids(
                self.model.active_point_dataset_ids()
            )
            self.line_mapping.set_required_dataset_ids(
                self.model.active_line_dataset_ids()
            )
            self._update_spatial_selection_summary()

        def _clear_validation_qa(self, message: str) -> None:
            self._validated_plan_current = False
            self._validation_warning_count = 0
            self._things_to_check = 0
            self.validation_qa_table.setRowCount(0)
            self.validation_qa_table.setVisible(False)
            self.validation_qa_label.setText(str(message))
            self.validation_warning_label.clear()
            self.validation_warning_label.setVisible(False)
            self.record_notes_label.clear()
            self.record_notes_section.setVisible(False)
            self.validation_warning_ack.blockSignals(True)
            self.validation_warning_ack.setChecked(False)
            self.validation_warning_ack.blockSignals(False)
            self.validation_warning_ack.setVisible(False)

        def _show_validation_qa(self, plan: Any) -> None:
            """Present backend-produced pass records without redoing physics."""

            validation_warnings = tuple(
                str(value).strip()
                for value in (getattr(plan, "validation_warnings", ()) or ())
                if str(value).strip()
            )
            # A strict profile asks for everything to be read and accepted.
            strict = bool(self.model.values.require_feature_manifests
                          or self.model.values.require_body_mesh_certification)
            routine = () if strict else {
                str(value).strip() for value in getattr(plan, "record_notes", ()) or ()}
            checks = [text for text in validation_warnings if text not in routine]
            notes = [text for text in validation_warnings if text in routine]
            review_required = strict or any(
                text.startswith(WORKLOAD_REVIEW_WARNING_PREFIX) for text in checks)
            self._validation_warning_count = len(checks) if review_required else 0
            self._things_to_check = len(checks)
            self.validation_warning_ack.blockSignals(True)
            self.validation_warning_ack.setChecked(False)
            self.validation_warning_ack.blockSignals(False)
            self.validation_warning_ack.setVisible(bool(self._validation_warning_count))
            things = f"{len(checks)} thing{'' if len(checks) == 1 else 's'}"
            self.validation_warning_label.setText(
                f"{things} to read and accept before building:" if review_required
                else f"{things} can change the result:")
            if checks:
                self.validation_warning_label.setText(
                    self.validation_warning_label.text() + "\n\n• " + "\n\n• ".join(checks))
            self.validation_warning_label.setVisible(bool(checks))
            self.record_notes_section.set_title(f"Notes for the record ({len(notes)})")
            self.record_notes_label.setText("\n\n".join(notes))
            self.record_notes_section.setVisible(bool(notes))

            raw_rows: list[tuple[str, Mapping[str, Any]]] = []
            for kind, attribute in (
                ("line", "line_records"),
                ("point", "point_records"),
            ):
                records = getattr(plan, attribute, ()) or ()
                for record in records:
                    if isinstance(record, Mapping):
                        raw_rows.append((kind, record))
            self.validation_qa_table.setRowCount(len(raw_rows))
            self.validation_qa_table.setVisible(bool(raw_rows))
            skin_limit = getattr(plan, "skin_limit_m", None)
            try:
                skin_limit_value = float(skin_limit)
            except (TypeError, ValueError):
                skin_limit_value = float("nan")
            normal_limit = float(self.model.values.normal_tol_deg)
            qa_unit = self.model.values.coordinate_units or "meters"
            qa_scale = UNIT_SCALE_M.get(qa_unit, 1.0)
            qa_suffix = UNIT_ABBREVIATIONS.get(qa_unit, "m")
            offsets: list[float] = []
            normal_errors: list[float] = []
            not_illuminated_count = 0
            for row, (kind, record) in enumerate(raw_rows):
                identifier_key = "line_id" if kind == "line" else "placement_id"
                identifier = str(record.get(identifier_key, "")).strip()
                dataset_id = str(record.get("dataset_id", "")).strip()
                offset_raw = record.get(
                    "max_skin_offset_m" if kind == "line" else "skin_offset_m"
                )
                try:
                    offset = float(offset_raw)
                except (TypeError, ValueError):
                    offset = float("nan")
                if math.isfinite(offset):
                    offsets.append(offset)
                    ratio = (
                        0.0
                        if skin_limit_value == 0.0 and offset == 0.0
                        else (
                            100.0 * offset / skin_limit_value
                            if math.isfinite(skin_limit_value)
                            and skin_limit_value > 0.0
                            else float("nan")
                        )
                    )
                    offset_text = f"{offset / qa_scale:.4g} {qa_suffix}"
                    if math.isfinite(ratio):
                        offset_text += f" ({ratio:.1f}%)"
                else:
                    offset_text = "checked"
                normal_raw = record.get("max_normal_error_deg")
                try:
                    normal_error = float(normal_raw)
                except (TypeError, ValueError):
                    normal_error = float("nan")
                if math.isfinite(normal_error):
                    normal_errors.append(normal_error)
                    normal_text = f"{normal_error:.3g}° / {normal_limit:.3g}°"
                else:
                    normal_text = "outward ✓"
                illumination_raw = record.get(
                    "illuminated_requested_look_count"
                )
                requested_raw = record.get("requested_look_count")
                try:
                    illuminated_looks = int(illumination_raw)
                except (TypeError, ValueError):
                    illuminated_looks = -1
                try:
                    requested_looks = int(requested_raw)
                except (TypeError, ValueError):
                    requested_looks = -1
                not_illuminated = (
                    "illuminated_requested_look_count" in record
                    and illuminated_looks == 0
                )
                if not_illuminated:
                    not_illuminated_count += 1
                result_text = (
                    "WARN: not illuminated" if not_illuminated else "PASS"
                )
                values = (
                    "Line" if kind == "line" else "Point",
                    identifier,
                    dataset_id,
                    offset_text,
                    normal_text,
                    result_text,
                )
                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    if column == 0:
                        item.setData(Qt.ItemDataRole.UserRole, (kind, identifier))
                    if column == 5:
                        if not_illuminated:
                            requested_text = (
                                str(requested_looks)
                                if requested_looks >= 0
                                else "the"
                            )
                            item.setToolTip(
                                "Not illuminated: 0 of " + requested_text
                                + " requested looks illuminate this enabled "
                                "feature, so it contributes zero on this radar "
                                "grid. Physical placement checks passed; review "
                                "the normal/aperture if this is unexpected."
                            )
                        else:
                            item.setToolTip(
                                "Passed the authoritative skin, outward-normal, "
                                "frame, response-mapping, illumination, and "
                                "source-integrity checks."
                            )
                    self.validation_qa_table.setItem(row, column, item)

            if not raw_rows:
                self.validation_qa_label.setText(
                    "✓ Checked. There are no points or lines to compare with the body."
                )
                return
            point_count = sum(kind == "point" for kind, _record in raw_rows)
            line_count = len(raw_rows) - point_count
            summary = (
                "✓ Placements passed: "
                + ", ".join(
                    f"{count} {word}{'' if count == 1 else 's'}"
                    for count, word in ((point_count, "point"), (line_count, "line")) if count
                )
                + "."
            )
            if not_illuminated_count:
                summary += (
                    f" ⚠ {not_illuminated_count} not seen from any requested angle, "
                    "so adding nothing."
                )
            if offsets:
                summary += f" Farthest from the skin: {max(offsets) / qa_scale:.3g} {qa_suffix}."
            if normal_errors:
                summary += f" Largest normal error: {max(normal_errors):.3g}°."
            summary += " Click a row to find it in the view."
            self.validation_qa_label.setText(summary)

        @Slot(int, int)
        def _qa_row_clicked(self, row: int, _column: int) -> None:
            item = self.validation_qa_table.item(int(row), 0)
            payload = None if item is None else item.data(Qt.ItemDataRole.UserRole)
            if isinstance(payload, (tuple, list)) and len(payload) == 2:
                kind = str(payload[0])
                identifier = str(payload[1])
                # A QA result is an explicit navigation request. Clear a
                # display-only filter so the selected authoritative row cannot
                # remain hidden behind stale search text.
                self.spatial_feature_filter.clear()
                found_in_tree = self.spatial_feature_tree.select_instance(
                    kind, identifier
                )
                self.feature_instance_selected.emit(kind, identifier)
                self.show_part("review")
                if found_in_tree:
                    self.feature_selection_section.header.setChecked(True)
                self.status_changed.emit(
                    f"Selected {kind} {identifier}."
                )

        def _update_spatial_selection_summary(self) -> None:
            excluded_count = (
                len(self.model.values.excluded_point_placement_ids)
                + len(self.model.values.excluded_line_ids)
            )
            self.feature_selection_section.set_title(
                f"Single points and lines ({excluded_count} left out)"
                if excluded_count else "Single points and lines"
            )
            self.spatial_selection_summary.setText(
                self.model.feature_selection_summary(
                    max_disabled_ids_per_kind=FEATURE_SELECTION_DISPLAY_ID_LIMIT
                )
            )
            self.copy_spatial_selection_button.setEnabled(
                bool(self.model.point_instances or self.model.line_instances)
            )

        @Slot()
        def _copy_full_spatial_selection_summary(self) -> None:
            summary = self.model.feature_selection_summary()
            QApplication.clipboard().setText(summary)
            self.status_changed.emit(
                "Copied the full list to the clipboard."
            )

        @Slot()
        def _spatial_selection_changed(self) -> None:
            point_ids, line_ids = self.spatial_feature_tree.excluded_ids()
            try:
                self.model.set_excluded_feature_instances(
                    point_ids=point_ids,
                    line_ids=line_ids,
                )
            except Exception as exc:
                self._show_error(str(exc))
                self._refresh_spatial_feature_tree()
                return
            self._update_spatial_selection_summary()
            self.point_mapping.set_required_dataset_ids(
                self.model.active_point_dataset_ids()
            )
            self.line_mapping.set_required_dataset_ids(
                self.model.active_line_dataset_ids()
            )
            self._mark_preview_stale()
            if not (
                self.model.enabled_point_placement_ids
                or self.model.enabled_line_ids
            ):
                self.status_changed.emit(
                    "Every feature is switched off, so the result is the body alone."
                )

        @Slot()
        def preview_inputs(self) -> None:
            """Show geometry/locations without requiring response mappings."""

            if self.job_is_running():
                self.status_changed.emit("A feature operation is already running.")
                return
            try:
                self._pull_values()
                adapter = coerce_feature_workflow(self._service)
                if not callable(adapter.preview_inputs):
                    raise RuntimeError(
                        "This GHOST backend does not support staged input preview. "
                        "Use Check placements after choosing the responses."
                    )
                if not any(
                    (
                        self.model.values.base_grim,
                        self.model.values.surface_mesh,
                        self.model.values.point_locations_csv,
                        self.model.values.line_locations_csv,
                        self.model.active_wings(),
                        self.model.active_rings(),
                    )
                ):
                    raise ValueError("Add a part first.")
            except Exception as exc:
                self._show_error(str(exc))
                return
            self._start_operation(
                "input_preview",
                lambda: self._with_offsets(_drawn_ahead(self.model.prepare_input_preview(adapter))),
            )

        @Slot()
        def validate_and_preview(self) -> None:
            if self.job_is_running():
                self.status_changed.emit("A feature operation is already running.")
                return
            try:
                self._ensure_vehicle_editable()
                self._pull_values()
                adapter = coerce_feature_workflow(self._service)
            except Exception as exc:
                self._show_error(str(exc))
                return
            self._clear_validation_qa(
                "Checking placements…"
            )
            self.model.invalidate_prepared_plan()
            self._update_workflow_readiness()
            self._start_operation(
                "preview",
                lambda cancel_check, progress_callback: _drawn_ahead(self.model.prepare_preview(
                    adapter,
                    cancel_check=cancel_check,
                    progress_callback=progress_callback,
                )),
                cooperative=True,
            )

        def _validated_build_work_estimate(self) -> AssemblyWorkEstimate:
            plan = self.model.prepared_plan
            if plan is None:
                return AssemblyWorkEstimate(available=False)
            return estimate_validated_assembly_plan_workload(plan)

        @Slot()
        def calculate_and_save(self) -> None:
            """Validate as needed, then publish using the existing review guards."""
            if self.job_is_running():
                return
            try:
                self._ensure_vehicle_editable()
                self._pull_values()
                current = self.model.validated_plan_is_current(self._service, verify_sources=True)
            except Exception as exc:
                self._show_error(str(exc))
                return
            if current and self._validated_plan_current and not self._saved_output:
                self.assemble_and_save()
            else:
                # The last check did not see the files that the last build saved.
                self._saved_output = ""
                self._calculate_pending = True
                self.validate_and_preview()
                if self._thread is None:
                    self._calculate_pending = False

        @Slot()
        def assemble_and_save(self) -> None:
            if self.job_is_running():
                self.status_changed.emit("A feature operation is already running.")
                return
            try:
                self._ensure_vehicle_editable()
                self._pull_values()
                adapter = coerce_feature_workflow(self._service)
                if not self._validated_plan_current:
                    raise ValueError(
                        "Check the placements and read the result before building."
                    )
                if not self.model.validated_plan_is_current(
                    adapter, verify_sources=True
                ):
                    self._validated_plan_current = False
                    raise ValueError(
                        "An Assembly input changed after validation. Validate and "
                        "review the current configuration again."
                    )
                if (
                    self._validation_warning_count
                    and not self.validation_warning_ack.isChecked()
                ):
                    raise ValueError(
                        "Read what can change the result under Checks and options, and "
                        "accept it before building."
                    )
            except Exception as exc:
                self._show_error(str(exc))
                return
            output = _normalized_grim_output_path(
                self.model.values.output_grim,
                base_dir=self.model.values.base_dir,
            )
            features_only_output = _features_only_grim_output_path(
                self.model.values.output_grim,
                base_dir=self.model.values.base_dir,
            )
            existing_outputs = [
                path for path in (output, features_only_output) if path.exists()
            ]
            publication_snapshots = {str(path): _publication_snapshot(path)
                                     for path in (output, features_only_output)}
            if existing_outputs:
                listed = "\n".join(f"• {path.name}" for path in existing_outputs)
                answer = QMessageBox.question(
                    self,
                    "Replace the saved result?",
                    "These files exist already and will be replaced:\n\n"
                    + listed
                    + "\n\nContinue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    self.status_changed.emit(
                        "Canceled. The existing files were kept."
                    )
                    return
            build_estimate = self._validated_build_work_estimate()
            prepared_plan = self.model.prepared_plan
            plan_warnings = tuple(
                str(value)
                for value in (
                    getattr(prepared_plan, "validation_warnings", ()) or ()
                )
            )
            sealed_workload_warning = any(
                value.startswith(WORKLOAD_REVIEW_WARNING_PREFIX)
                for value in plan_warnings
            )
            if (
                assembly_build_confirmation_required(build_estimate)
                and not sealed_workload_warning
            ):
                answer = QMessageBox.warning(
                    self,
                    "Review large Assembly workload",
                    format_assembly_work_estimate(build_estimate)
                    + "\n\nThese are operation counts, not an elapsed-time "
                    "prediction. Continue with this reviewed plan? You can "
                    "cancel cooperatively without publishing a partial output.",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    self.status_changed.emit(
                        "Canceled. The existing files were kept."
                    )
                    return
            acknowledged_plan_sha256 = (
                str(getattr(prepared_plan, "prepared_plan_sha256", "")).strip()
                if self._validation_warning_count
                and self.validation_warning_ack.isChecked()
                else None
            )
            self._start_operation(
                "build",
                lambda cancel_check, progress_callback: self.model.assemble_validated(
                    adapter,
                    publication_snapshots=publication_snapshots,
                    acknowledged_plan_sha256=acknowledged_plan_sha256,
                    cancel_check=cancel_check,
                    progress_callback=progress_callback,
                ),
                cooperative=True,
            )

        def _set_busy(self, busy: bool) -> None:
            # Keep step navigation, progress, and cooperative cancellation live
            # while preventing edits that would invalidate the running plan.
            for widget in self._busy_form_widgets:
                widget.setEnabled(not busy)
            self.load_recipe_button.setEnabled(not busy)
            self.save_recipe_as_button.setEnabled(not busy)
            self.create_variant_button.setEnabled(not busy)
            self.new_vehicle_action.setEnabled(not busy and not self._placement_editors)
            if busy:
                self.add_part_button.setEnabled(False)
                self.remove_part_button.setEnabled(False)
                self.next_step_action.setVisible(False)
                if self._active_kind == "build" or self._calculate_pending:
                    self._set_next_step("Building the vehicle…", todo=False)
                elif self._active_kind == "preview":
                    self._set_next_step("Checking the placements…", todo=False)
                self.scan_button.setEnabled(False)
                self.input_preview_button.setEnabled(False)
                self.preview_button.setEnabled(False)
                self.build_button.setEnabled(False)
                self.save_recipe_button.setEnabled(False)
                self._style_build_button()
                self.operation_progress.setVisible(True)
                if self._active_kind in {"preview", "build"}:
                    self.operation_progress.setRange(0, 100)
                    self.operation_progress.setValue(0)
                    if self._active_kind == "preview":
                        self.operation_progress.setFormat(
                            "0% · Checking Assembly inputs"
                        )
                        self.cancel_operation_button.setText("Cancel")
                    else:
                        self.operation_progress.setFormat("0% · Preparing assembly")
                        self.cancel_operation_button.setText("Cancel")
                    self.cancel_operation_button.setVisible(True)
                    self.cancel_operation_button.setEnabled(True)
                else:
                    self.operation_progress.setRange(0, 0)
                    self.operation_progress.setFormat("Working…")
                    self.cancel_operation_button.setVisible(False)
                    self.cancel_operation_button.setEnabled(False)
            else:
                self.operation_progress.setVisible(False)
                self.operation_progress.setRange(0, 100)
                self.cancel_operation_button.setVisible(False)
                self.cancel_operation_button.setEnabled(False)
                self._update_recipe_status()
                self._update_workflow_readiness()

        def _start_operation(
            self,
            kind: str,
            operation: Callable[..., Any],
            *,
            cooperative: bool = False,
        ) -> None:
            if self.job_is_running():
                raise RuntimeError("A feature operation is already running.")
            thread = QThread(self)
            worker = _OperationWorker(operation, cooperative=cooperative)
            worker.moveToThread(thread)
            thread.started.connect(worker.run)
            worker.succeeded.connect(self._operation_succeeded)
            worker.failed.connect(self._operation_failed)
            worker.cancelled.connect(self._operation_cancelled)
            worker.progress.connect(self._operation_progress)
            worker.succeeded.connect(thread.quit)
            worker.failed.connect(thread.quit)
            worker.cancelled.connect(thread.quit)
            # The window drops the worker once the thread has ended. A worker that deletes
            # itself in its own thread can freeze GRIM: Qt then holds a connection lock while
            # PySide waits for Python's lock, which the window may hold.
            thread.finished.connect(thread.deleteLater)
            thread.finished.connect(self._operation_thread_finished)
            self._thread = thread
            self._worker = worker
            self._active_kind = kind
            self._set_busy(True)
            status = {
                "discover": "Reading the placement CSV…",
                "binding_check": "Checking exact body-to-mesh binding integrity…",
                "binding_write": "Writing and integrity-checking reviewed body binding…",
                "preview": "Checking the placements…",
                "build": "Building the vehicle…",
            }.get(kind)
            if status is not None:
                self.status_changed.emit(status)
            thread.start()

        @Slot(int, str)
        def _operation_progress(self, percent: int, message: str) -> None:
            if self._active_kind not in {"preview", "build"}:
                return
            value = max(0, min(100, int(percent)))
            self.operation_progress.setRange(0, 100)
            self.operation_progress.setValue(value)
            self.operation_progress.setFormat(f"{value}% · {message}")

        @Slot(str)
        def _operation_cancelled(self, text: str) -> None:
            if self._active_kind == "preview":
                self.model.invalidate_prepared_plan()
                self._preview_is_current = False
                stale_message = "The placement check was canceled."
                self._clear_validation_qa(
                    "Not checked: the check was canceled."
                )
                self.status_changed.emit(
                    text
                    or "Check canceled."
                )
                self.preview_stale.emit(stale_message)
                return
            self.status_changed.emit(text or "Canceled. The existing file was kept.")

        @Slot(object)
        def _operation_succeeded(self, result: Any) -> None:
            try:
                self._apply_operation_result(result)
            except Exception as exc:
                self._preview_is_current = False
                self._validated_plan_current = False
                self.model.invalidate_prepared_plan()
                self._operation_failed("Could not apply the Assembly result: " + str(exc))

        def _apply_operation_result(self, result: Any) -> None:
            kind = self._active_kind
            if kind in {"binding_check", "binding_write"}:
                try:
                    values = self.model.values
                    current_base = _resolved_user_path(
                        self.base_picker.path(), base_dir=values.base_dir
                    )
                    current_surface = _resolved_user_path(
                        self.surface_picker.path(), base_dir=values.base_dir
                    )
                    current_units = str(self.surface_units.currentData())
                    current_key = _surface_binding_identity_key(
                        current_base, current_surface, current_units
                    )
                    result_key = result.get("identity_key")
                    same_selection = (
                        _path_key(current_base) == _path_key(Path(result["base"]))
                        and _path_key(current_surface)
                        == _path_key(Path(result["surface"]))
                        and current_units == str(result["surface_units"])
                    )
                    if not same_selection or current_key != result_key:
                        raise RuntimeError(
                            "Body binding inputs changed while the operation was "
                            "finishing. Check the current selection again."
                        )
                    binding = result["binding"]
                    if not isinstance(binding, Mapping):
                        raise RuntimeError(
                            "The backend returned an invalid binding result."
                        )
                except Exception as exc:
                    self._surface_binding_error_key = None
                    self._surface_binding_error = str(exc)
                    self.status_changed.emit(str(exc))
                    self._update_workflow_readiness()
                    return
                self._surface_binding_checked_key = current_key
                self._surface_binding_checked = dict(binding)
                self._surface_binding_error_key = None
                self._surface_binding_error = ""
                if kind == "binding_write":
                    self.model.invalidate_prepared_plan()
                    self._preview_is_current = False
                    self._clear_validation_qa(
                        "Body binding refreshed. Check the placements again so the "
                        "reviewed plan includes the new exact sidecar."
                    )
                    self.preview_stale.emit(
                        "The body binding changed; the prior Assembly review is stale."
                    )
                    verb = "Created and integrity-checked"
                else:
                    verb = "Integrity-checked"
                self.status_changed.emit(
                    f"✓ {verb} reviewed body-binding record: geometry "
                    f"{binding.get('geometry_id')!r}; attested registration case "
                    f"{binding.get('attestation_case_id')!r}. The hash check does "
                    "not independently prove solve-to-CAD registration."
                )
                self._update_workflow_readiness()
            elif kind == "discover":
                current_paths = (
                    self.point_csv_picker.path(),
                    self.line_csv_picker.path(),
                )
                if current_paths != self._discovery_paths:
                    self.model.invalidate_dataset_requirements()
                    self._apply_requirements_to_tables()
                    self.status_changed.emit(
                        "Another CSV was chosen while this one was read. Read it again."
                    )
                    return
                recipe_state_before = (
                    dict(self.model.values.point_datasets),
                    dict(self.model.values.line_datasets),
                    set(self.model.values.excluded_point_placement_ids),
                    set(self.model.values.excluded_line_ids),
                )
                self.model.update_dataset_requirements(result)
                recipe_state_after = (
                    dict(self.model.values.point_datasets),
                    dict(self.model.values.line_datasets),
                    set(self.model.values.excluded_point_placement_ids),
                    set(self.model.values.excluded_line_ids),
                )
                if recipe_state_after != recipe_state_before:
                    self._set_recipe_dirty()
                self._apply_requirements_to_tables()
                matched = self._match_responses_by_name()
                counts = [
                    f"{count} {word}{'' if count == 1 else 's'}"
                    for count, word in (
                        (self.model.point_placement_count, "point"),
                        (self.model.line_path_count, "line"),
                    ) if count
                ]
                self._announce(
                    f"Read {' and '.join(counts) or 'the placement CSV'}."
                    + (
                        f" Filled in by file name: {_short_list(matched)}. Check that they are right."
                        if matched else ""
                    )
                )
                self._update_workflow_readiness()
            elif kind == "input_preview":
                preview_result = (
                    result.preview
                    if isinstance(result, _VerifiedInputPreview)
                    else result
                )
                requirements = (
                    result.discovery
                    if isinstance(result, _VerifiedInputPreview)
                    else getattr(preview_result, "dataset_requirements", None)
                )
                if requirements is not None:
                    self.model.update_dataset_requirements(requirements)
                    self._apply_requirements_to_tables()
                self._preview_is_current = True
                self._offsets = getattr(result, "offsets", None) or {}
                self._clear_validation_qa("Not checked yet.")
                if not self._keep_status:
                    self.status_changed.emit("")
                self._keep_status = False
                self._remember_surface_dimensions(preview_result)
                self.preview_ready.emit(preview_result)
                self._update_workflow_readiness()
            elif kind == "preview":
                self._preview_is_current = True
                self._show_validation_qa(result)
                self._validated_plan_current = True
                self.status_changed.emit("Placements checked.")
                self._remember_surface_dimensions(result)
                self.preview_ready.emit(result)
                self._update_workflow_readiness()
            elif kind == "build":
                dispatch = result
                self._preview_is_current = True
                self._show_validation_qa(dispatch.plan)
                self._validated_plan_current = True
                self._remember_surface_dimensions(dispatch.plan)
                self.preview_ready.emit(dispatch.plan)
                self.feature_built.emit(str(dispatch.output_path))
                features_only_path = str(
                    dispatch.features_only_output_path or ""
                ).strip()
                features_only_saved = bool(
                    dispatch.features_only_output_published
                    and features_only_path
                    and _path_key(Path(features_only_path))
                    != _path_key(Path(dispatch.output_path))
                    and Path(features_only_path).is_file()
                )
                if features_only_saved:
                    # Preserve the existing one-path signal contract while
                    # routing both published artifacts through GRIM's normal
                    # dataset loader for immediate before/after plotting.
                    self.feature_built.emit(features_only_path)
                self.comparison_ready.emit(str(getattr(dispatch.plan, "base_path", self.model.values.base_grim)), features_only_path if features_only_saved else "", str(dispatch.output_path))
                self._saved_output = Path(dispatch.output_path).name + (
                    f" and {Path(features_only_path).name}" if features_only_saved else "")
                self.status_changed.emit("")
                self._update_workflow_readiness()

        @Slot(str)
        def _operation_failed(self, text: str) -> None:
            if self._active_kind in {"binding_check", "binding_write"}:
                try:
                    self._surface_binding_error_key = (
                        _surface_binding_identity_key(
                            self.base_picker.path(),
                            self.surface_picker.path(),
                            str(self.surface_units.currentData()),
                            base_dir=self.model.values.base_dir,
                        )
                    )
                except OSError:
                    self._surface_binding_error_key = None
                self._surface_binding_error = str(text)
            elif self._active_kind == "discover":
                self._csv_errors.append(str(text))
                changed = False
                for kind, picker in (
                    ("point", self.point_csv_picker),
                    ("line", self.line_csv_picker),
                ):
                    if picker.path() and not self.model.requirements_look_current(kind):
                        self.model.invalidate_dataset_requirements(kind)
                        changed = True
                if changed:
                    self._apply_requirements_to_tables()
            elif self._active_kind in {"input_preview", "preview", "build"}:
                # A worker invalidates only the CSV rows whose bytes changed
                # during its operation. Mirror that safe model state into the
                # mapping tables before readiness is recomputed.
                self._apply_requirements_to_tables()
                if self._active_kind in {"preview", "build"}:
                    self._validated_plan_current = False
                    self.validation_qa_label.setText(
                        "The check stopped at the error shown below."
                    )
            self._show_error(text)

        @Slot()
        def _operation_thread_finished(self) -> None:
            kind = self._active_kind
            self._thread = None
            self._worker = None
            self._active_kind = ""
            self._set_busy(False)
            if self._calculate_pending:
                self._calculate_pending = False
                if kind == "preview" and self._validated_plan_current:
                    if self._validation_warning_count and not self.validation_warning_ack.isChecked():
                        self._go_to_requirement("Validation warnings reviewed")
                        self.status_changed.emit("Placements checked. Accept what can change the result to go on.")
                    else:
                        QTimer.singleShot(0, self.assemble_and_save)
            elif kind == "discover":
                self._schedule_geometry_preview()
            elif self._geometry_preview_pending:
                self._geometry_preview_timer.start()
            if self._waiting_files:
                QTimer.singleShot(0, self._use_waiting_files)


else:

    class FeatureAssemblyPanel:  # pragma: no cover - exercised only without Qt
        """Placeholder that preserves an actionable import-time API."""

        def __init__(self, *_args: Any, **_kwargs: Any) -> None:
            raise RuntimeError(
                "FeatureAssemblyPanel requires PySide6. "
                f"Original import error: {_GUI_IMPORT_ERROR}"
            )


__all__ = [
    "GUI_AVAILABLE",
    "ASSEMBLY_REVIEW_LARGE_MESH_SHADOW_RAYS",
    "ASSEMBLY_REVIEW_LARGE_MESH_TRIANGLES",
    "ASSEMBLY_REVIEW_LINE_FIELD_CELLS",
    "ASSEMBLY_REVIEW_POINT_FIELD_CELLS",
    "ASSEMBLY_REVIEW_RADAR_GRID_CELLS",
    "ASSEMBLY_REVIEW_SHADOW_RAYS",
    "WORKLOAD_REVIEW_WARNING_PREFIX",
    "FEATURE_RECIPE_SCHEMA",
    "FEATURE_RECIPE_SUFFIX",
    "FEATURE_RECIPE_VERSION",
    "LINE_PLACEMENT_COLUMNS",
    "LINE_PLACEMENT_EXAMPLE",
    "POINT_PLACEMENT_COLUMNS",
    "POINT_PLACEMENT_EXAMPLE",
    "UNIT_CHOICES",
    "VALIDATION_PROFILES",
    "BaseGrimPreflight",
    "AssemblyWorkEstimate",
    "SurfaceBindingReadiness",
    "FeatureAssemblyFormModel",
    "FeatureAssemblyPanel",
    "FeatureAssemblyValues",
    "FeatureBuildDispatch",
    "FeatureWorkflowAdapter",
    "LoadedDatasetEntry",
    "LoadedFeatureAssemblyRecipe",
    "coerce_feature_workflow",
    "assess_surface_binding_readiness",
    "assembly_build_confirmation_required",
    "estimate_assembly_workload",
    "estimate_validated_assembly_plan_workload",
    "feature_assembly_recipe_payload",
    "format_assembly_work_estimate",
    "placement_csv_template_text",
    "preflight_base_grim",
    "read_feature_assembly_recipe",
    "surface_mesh_triangle_hint",
    "write_feature_assembly_recipe",
    "write_placement_csv_template",
]
