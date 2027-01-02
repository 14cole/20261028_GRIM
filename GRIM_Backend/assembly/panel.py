"""The window of the Assembly tab for coherent feature assembly.

The physics and placement validation deliberately do not live here, but in
``GRIM_Backend.assembly.calculation``. ``FeatureWorkflowAdapter`` names what the
window takes from its ``workflow`` module, while ``FeatureAssemblyFormModel``
keeps request construction testable without Qt or GHOST on the import path.
The fixed CSV headers are mirrored here only so the
GUI can explain the contract and write blank templates before a backend is
connected; ``workflow`` remains the authoritative parser.

Preview visibility is intentionally absent from the request model.  Hiding a
point or line group in the Assembly 3-D view must never remove that response
from the coherent physical assembly.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
import threading
import uuid
from typing import Any, Callable, Iterable, Mapping

from GRIM_Backend.assembly import status_colors
from GRIM_Backend.assembly.built_from import BuiltFrom, built_from
from GRIM_Backend.assembly.model import (
    AssemblyWorkEstimate,
    BaseGrimPreflight,
    DEFAULT_NORMAL_TOL_DEG,
    DEFAULT_SKIN_PHASE_TOL_DEG,
    DEFAULT_SKIN_TOL_MM,
    FeatureAssemblyFormModel,
    LoadedDatasetEntry,
    SURFACE_MESH_FILTER,
    SURFACE_MESH_SUFFIXES,
    UNIT_ABBREVIATIONS,
    UNIT_CHOICES,
    UNIT_SCALE_M,
    WORKLOAD_REVIEW_WARNING_PREFIX,
    _VerifiedInputPreview,
    _clean_path,
    _coerce_loaded_dataset_catalog,
    _features_only_grim_output_path,
    _normalized_grim_output_path,
    _path_key,
    _paths_alias,
    _publication_snapshot,
    _resolved_user_path,
    _surface_dimensions_summary,
    _surface_preview_identity_key,
    assembly_build_confirmation_required,
    coerce_feature_workflow,
    estimate_validated_assembly_plan_workload,
    format_assembly_work_estimate,
    parse_study_samples,
    preflight_base_grim,
    response_brief,
    response_summary,
    solved_mesh,
)
from GRIM_Backend.assembly.skin_view import solid_skin
from GRIM_Backend.assembly.vehicle_builder import VehicleBuilderMixin
from GRIM_Backend.assembly.vehicle_file import VehicleFileMixin, proposed_output
from GRIM_Backend.assembly.vehicle_ui import VehicleAssemblyUiMixin, _same_file, _short_list, part_label
from GRIM_Backend.assembly.values import (
    IN_USE, in_words, normalize_response_settings, parse_body_turn, writing,
)


_GUI_IMPORT_ERROR: Exception | None = None
try:  # Keep the model importable on headless/minimal installations.
    from GRIM_Backend.assembly.line_table import fit_height
    from PySide6.QtCore import QObject, QSize, QThread, QTimer, Qt, Signal, Slot
    from PySide6.QtGui import QPainter
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QApplication,
        QCheckBox,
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
                self.failed.emit(in_words(exc) or type(exc).__name__)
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


    class _PlacementTable(QTableWidget):
        """Checked points and lines, one per row. Hidden without any."""

        picked = Signal(str, str)

        def __init__(self, parent: QWidget | None = None) -> None:
            super().__init__(0, 5, parent)
            self.setHorizontalHeaderLabels(["Name", "Part", "Off the surface", "Normal error", "Result"])
            self.horizontalHeader().setStretchLastSection(True)
            self.verticalHeader().setVisible(False)
            self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.setAlternatingRowColors(True)
            self.setStyleSheet(status_colors.PLAIN_AT_MOUSE)
            self.setToolTip("Click a row to find it in the view.")
            self.setVisible(False)
            self.cellClicked.connect(
                lambda row, _column: self.picked.emit(*self.item(row, 0).data(Qt.ItemDataRole.UserRole)))

        def show_rows(self, rows: list[tuple[str, ...]]) -> None:
            """(kind, name, part, distance, normal error, result) of each placement."""

            self.setRowCount(len(rows))
            self.setVisible(bool(rows))
            for at, (kind, name, part, *rest) in enumerate(rows):
                for column, text in enumerate((part_label(name), part_label(part), *rest)):
                    self.setItem(at, column, QTableWidgetItem(text))
                self.item(at, 0).setData(Qt.ItemDataRole.UserRole, (kind, name))
            # Once at the end and for one row only: a vehicle can have thousands.
            self.resizeColumnsToContents()
            self.resizeRowToContents(0)
            self.verticalHeader().setDefaultSectionSize(self.rowHeight(0))
            fit_height(self, 6)

        def resizeEvent(self, event: Any) -> None:
            super().resizeEvent(event)
            if event.size().width() != event.oldSize().width():
                fit_height(self, 6)


    class _Title(QLabel):
        """A line of text that leaves out its middle where there is no room for all of it."""

        def minimumSizeHint(self) -> QSize:
            return QSize(0, super().minimumSizeHint().height())

        def paintEvent(self, _event: Any) -> None:
            shown = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideMiddle, self.contentsRect().width())
            painter = QPainter(self)
            self.style().drawItemText(painter, self.contentsRect(), self.alignment(), self.palette(),
                                      self.isEnabled(), shown, self.foregroundRole())
            painter.end()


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


    class _ExactBox(NoWheelDoubleSpinBox):
        """A number that is kept as it is and shown with four decimals at most."""

        def __init__(self, lowest: float, highest: float, suffix: str, parent: QWidget | None = None) -> None:
            super().__init__(parent)
            self.setDecimals(12)
            self.setRange(lowest, highest)
            self.setSuffix(suffix)

        def textFromValue(self, value: float) -> str:
            return f"{value:.4f}".rstrip("0").rstrip(".")

        def valueFromText(self, text: str) -> float:
            unchanged = self.cleanText() == self.textFromValue(self.value())
            return self.value() if unchanged else super().valueFromText(text)


    from GRIM_Backend.assembly.workflow import AssemblyWorkflowMixin

    class _PartResponses(QObject):
        """The response file and the settings of each point or line part, by its dataset_id."""

        mapping_changed = Signal()
        response_settings_changed = Signal()

        def __init__(self, kind: str, parent: QWidget) -> None:
            super().__init__(parent)
            self.kind = kind
            self._paths: dict[str, str] = {}
            self._response_settings: dict[str, dict[str, Any]] = {}

        def mapping(self) -> dict[str, str]:
            return dict(self._paths)

        def response_settings(self) -> dict[str, dict[str, Any]]:
            return {key: dict(value) for key, value in self._response_settings.items()}

        def set_response_settings(self, dataset_id: str, settings: Mapping[str, Any]) -> None:
            if dataset_id not in self._paths:
                raise KeyError(f"Unknown dataset_id {dataset_id!r}.")
            self._response_settings[dataset_id] = normalize_response_settings({dataset_id: settings}, self.kind)[dataset_id]
            self.response_settings_changed.emit()

        def set_dataset_ids(
            self,
            dataset_ids: Iterable[str],
            mapping: Mapping[str, str] | None = None,
            response_settings: Mapping[str, Mapping[str, Any]] | None = None,
        ) -> None:
            """The parts there are now. Those that were there before keep what is not given."""

            paths = {**self._paths, **{str(key): _clean_path(value) for key, value in (mapping or {}).items()}}
            self._paths = {str(value): paths.get(str(value), "") for value in dataset_ids}
            if response_settings is not None:
                self._response_settings = normalize_response_settings(response_settings, self.kind)
            self._response_settings = {
                key: value for key, value in self._response_settings.items() if key in self._paths}

        def set_path(self, dataset_id: str, path: str) -> None:
            if dataset_id not in self._paths:
                raise KeyError(f"Unknown dataset_id {dataset_id!r}.")
            if self._paths[dataset_id] != _clean_path(path):
                self._paths[dataset_id] = _clean_path(path)
                self.mapping_changed.emit()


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
            # The names are shown whole where the list is wide enough. A long file name gives way.
            header, modes = self.header(), QHeaderView.ResizeMode
            header.setStretchLastSection(False)
            for column, mode in enumerate((modes.ResizeToContents, modes.Stretch, modes.ResizeToContents)):
                header.setSectionResizeMode(column, mode)
            self.headerItem().setToolTip(
                self._USE_COLUMN,
                "Uncheck to leave it out of the vehicle.",
            )
            self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.setMinimumHeight(190)
            self._syncing = False
            self._filter_text = ""
            self._instance_items: dict[tuple[str, str], QTreeWidgetItem] = {}
            self.itemChanged.connect(self._on_item_changed)

        def resizeEvent(self, event) -> None:
            """Keep the Use boxes in view beside a very long name."""
            header = self.header()
            header.setMaximumSectionSize(max(
                100, self.viewport().width() - header.sectionSize(self._USE_COLUMN) - header.minimumSectionSize()))
            super().resizeEvent(event)

        @staticmethod
        def _search_text(item: QTreeWidgetItem) -> str:
            return part_label(" ".join(item.text(column) for column in (0, 1))).casefold()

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

            query = part_label(text or "").strip().casefold()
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
                    f"Response: {_clean_path(model.values.base_grim) or 'not chosen'}\n"
                    f"Surface: {_clean_path(model.values.surface_mesh) or 'none'}",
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
            root = QTreeWidgetItem([f"{label} ({len(descriptors):,})", "", ""])
            root.setData(0, self._ROLE_KIND, f"{kind}_root")
            self._checkable_flags(root)
            parent.addChild(root)
            by_dataset: dict[str, list[tuple]] = {}
            for descriptor in descriptors:
                by_dataset.setdefault(str(descriptor[1]), []).append(descriptor)
            for dataset_id, instances in by_dataset.items():
                mapped_path = _clean_path(mappings.get(dataset_id))
                mapped = Path(mapped_path).name or "no file chosen"
                group = QTreeWidgetItem(
                    [f"{part_label(dataset_id)} ({len(instances):,})", mapped, ""]
                )
                group.setData(0, self._ROLE_KIND, f"{kind}_dataset")
                group.setToolTip(0, group.text(0))
                group.setToolTip(
                    1,
                    mapped_path or "No response is chosen for this part.",
                )
                self._checkable_flags(group)
                root.addChild(group)
                for descriptor in instances:
                    instance_id = str(descriptor[0])
                    segments = 0 if kind == "point" else int(descriptor[2])
                    suffix = f" ({segments:,} segment{'' if segments == 1 else 's'})" if segments else ""
                    leaf = QTreeWidgetItem([part_label(instance_id) + suffix, "", ""])
                    leaf.setToolTip(0, leaf.text(0))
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


    class FeatureAssemblyPanel(
            VehicleBuilderMixin, VehicleFileMixin, VehicleAssemblyUiMixin, AssemblyWorkflowMixin, QWidget):
        """New-user-facing feature assembly form with background execution."""

        preview_ready = Signal(object)
        preview_stale = Signal()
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
        # What is left to do was looked up again, as after every change.
        readiness_updated = Signal()
        # Whether the 3-D view shows the normals of the mesh, and whether they are flipped.
        normals_changed = Signal(bool, bool)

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
            self._loading_recipe = False
            self._surface_dimensions_key: tuple[Any, ...] | None = None
            self._surface_dimensions_text = ""
            self._calculate_pending = False
            self._saved_output = ""             # what the bar says after a build
            self._built_output = ""             # what the checked plan has been built to
            self._building_from: BuiltFrom | None = None    # the vehicle of the build that runs
            self._built_from: BuiltFrom | None = None       # that of the last one
            self._next_requirement = ""
            self._selected_part = ("body", "")
            self._waiting_files: list[Callable[[], None]] = []
            self._using_files = False
            self._csv_errors: list[str] = []
            self._drop_problems: list[str] = []         # why some dropped files were left out
            self._keep_status = False
            self._part_problems: dict[tuple[str, str], str] = {}
            self._offsets: dict[tuple[str, str], Any] = {}      # see surface_offsets
            self._known_files: dict[str, tuple | None] = {}     # see _file_stamps()
            self._a_file_is_in_use = False                      # by another program, when it was to be read
            self._changed_sources: list[tuple[str, str]] = []       # see changed_sources
            self._geometry_preview_pending = False
            self._can_draw = False
            self._geometry_preview_timer = QTimer(self)
            self._geometry_preview_timer.setSingleShot(True)
            self._geometry_preview_timer.setInterval(250)
            self._geometry_preview_timer.timeout.connect(self._try_geometry_preview)
            draft_root = Path(os.environ.get("GRIM_ASSEMBLY_DRAFT_DIR") or
                              str(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "GRIM" / "AssemblyDrafts"))
            self._draft_path = draft_root / (uuid.uuid4().hex + ".assembly.json")
            self._point_files: set[Path] = set()        # see _drop_point_files
            self._held_placements: dict[str, tuple] = {}        # see _hold_placements
            QApplication.instance().aboutToQuit.connect(self._drop_last_point_files)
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

            parts = self._build_parts_area(outer)
            self._build_parts_list(parts)
            pages = self._build_part_card(parts)
            body_content_layout, review_content_layout = pages["body"], pages["review"]
            body_content = body_content_layout.parentWidget()
            review_content = review_content_layout.parentWidget()
            for kind in ("point", "line"):
                self._build_feature_page(kind, pages[kind], _PathPicker)
            from GRIM_Backend.assembly.gap_page import RingPage

            self._picker_type = _PathPicker
            self.ring_page = RingPage(_PathPicker, pages["ring"].parentWidget())
            self.ring_page.changed.connect(self._ring_edited)
            pages["ring"].addWidget(self.ring_page)
            pages["ring"].addStretch(1)
            from GRIM_Backend.assembly.piece_page import PiecePage

            self.piece_page = PiecePage(_PathPicker, pages["piece"].parentWidget())
            self.piece_page.changed.connect(self._piece_edited)
            self.piece_page.points_chosen.connect(self._piece_points_chosen)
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
            self.mesh_normals = QCheckBox("Show mesh normals", body_group)
            self._mesh_flips: bool | None = None        # whether a flip turns any of it, once it is drawn
            self.shadow = QCheckBox("Shadowing: the body hides parts behind it", body_group)
            self.shadow.setChecked(self.model.values.shadow)
            self.shadow.setToolTip(
                "A point or line does not count at angles where the body blocks the view of it."
            )
            self.base_picker.setToolTip(
                "The clean body's response, from any solver. The vehicle gets its frequencies and angles."
            )
            self.surface_picker.setToolTip(
                "The body's surface as an STL, facet or Exodus mesh. Points and lines have to lie on it."
            )
            self.surface_units.setToolTip(
                "Units of the mesh file."
            )
            body_form.addRow("Response file:", self.base_picker)
            self.body_response_summary = QLabel(body_group)
            self.body_response_summary.setWordWrap(True)
            self.body_response_summary.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self.body_response_summary.setObjectName("featureHint")
            body_form.addRow(self.body_response_summary)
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
                "For an open mesh whose triangles face inward. A closed one is turned right by itself."
            )
            self.mesh_normals.setToolTip(
                "Blue where the normals point to you, red where they point away. A body that is right is "
                "blue all around."
            )
            body_form.addRow(self.mesh_normals)
            body_form.addRow(self.flip_normals)
            self.body_turn = QLineEdit(body_more)
            self.body_turn.setPlaceholderText("Blank: same axes as the mesh")
            self.body_turn.setToolTip(
                "How far the model was turned before it was solved, counterclockwise seen from above.\n"
                "-90: azimuth 0 of the file is at the mesh's +y axis."
            )
            body_form.addRow("Turned from mesh (deg):", self.body_turn)
            body_content_layout.addStretch(1)

            feature_group = QWidget(review_content)
            feature_layout = QVBoxLayout(feature_group)
            self.point_mapping = _PartResponses("point", self)
            self.line_mapping = _PartResponses("line", self)
            filter_row = QHBoxLayout()
            filter_label = QLabel("Find:", feature_group)
            self.spatial_feature_filter = QLineEdit(feature_group)
            self.spatial_feature_filter.setPlaceholderText(
                "Part, point, line or response file"
            )
            self.spatial_feature_filter.setClearButtonEnabled(True)
            self.spatial_feature_filter.setToolTip(
                "Shortens the list only. The Use box of a part still counts for all of it."
            )
            filter_row.addWidget(filter_label)
            filter_row.addWidget(self.spatial_feature_filter, 1)
            feature_layout.addLayout(filter_row)
            self.spatial_feature_tree = _SpatialFeatureTree(feature_group)
            feature_layout.addWidget(self.spatial_feature_tree)
            self.spatial_feature_filter.textChanged.connect(
                self.spatial_feature_tree.set_filter_text
            )
            # What only some vehicles need stands under Advanced, closed.
            self.advanced_section = _DisclosureSection("Advanced", review_content)
            self.feature_selection_section = _DisclosureSection(
                "Single points and lines", self.advanced_section)
            self.feature_selection_section.addWidget(feature_group)

            advanced = QWidget(self.advanced_section)
            advanced_form = QFormLayout(advanced)
            advanced_form.setContentsMargins(0, 0, 0, 0)
            advanced_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            # The highest value is rounded down, to stay within 0.1 m when converted back.
            self.skin_tol = _ExactBox(0.0, 3.937007874015, " in", advanced)
            self.skin_tol.setSingleStep(0.001)
            self.skin_tol.setValue(DEFAULT_SKIN_TOL_MM / 25.4)
            self.skin_tol.setToolTip(
                "How far a point or line may lie from the surface."
            )
            self.phase_tol = NoWheelDoubleSpinBox(advanced)
            self.phase_tol.setDecimals(1)
            self.phase_tol.setRange(0.1, 90.0)
            self.phase_tol.setSingleStep(1.0)
            self.phase_tol.setValue(DEFAULT_SKIN_PHASE_TOL_DEG)
            self.phase_tol.setSuffix("°")
            self.phase_tol.setToolTip(
                "Tightens the distance at high frequencies: the phase error it may cause, there and back."
            )
            self.normal_tol = NoWheelDoubleSpinBox(advanced)
            self.normal_tol.setDecimals(1)
            self.normal_tol.setRange(0.1, 89.9)
            self.normal_tol.setSingleStep(1.0)
            self.normal_tol.setValue(DEFAULT_NORMAL_TOL_DEG)
            self.normal_tol.setSuffix("°")
            self.shadow_bias = QLineEdit(advanced)
            self.shadow_bias.setPlaceholderText("Auto (recommended)")
            self.reset_qa_defaults_button = QPushButton(
                "Reset placement-check defaults", advanced
            )
            advanced_form.addRow("Maximum skin distance:", self.skin_tol)
            advanced_form.addRow("Maximum two-way phase error:", self.phase_tol)
            advanced_form.addRow("Maximum normal mismatch:", self.normal_tol)
            advanced_form.addRow("Shadow ray bias (in):", self.shadow_bias)
            advanced_form.addRow("", self.reset_qa_defaults_button)
            self.tolerance_section = _DisclosureSection(
                "Placement tolerances", self.advanced_section)
            self.tolerance_section.addWidget(advanced)

            review_group = QWidget(review_content)
            review_form = QFormLayout(review_group)
            review_form.setContentsMargins(0, 0, 0, 0)
            review_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            self.study_fields, self._study_said = {}, None
            study_group = QGroupBox("Frequencies and angles", review_content)
            study_form = QFormLayout(study_group)
            for key, label in (("study_frequencies_ghz", "Frequencies (GHz):"), ("study_azimuths_deg", "Azimuths (deg):"), ("study_elevations_deg", "Elevations (deg):")):
                control = QLineEdit(study_group)
                control.setPlaceholderText("All")
                control.setToolTip("Values of the body file, as a list (1, 2, 3) or as start:stop:step.")
                control.editingFinished.connect(self._study_changed)
                self.study_fields[key] = control
                study_form.addRow(label, control)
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
                "Any change to the vehicle clears it."
            )
            self.validation_warning_ack.setVisible(False)
            review_form.addRow(self.validation_warning_ack)
            # The placements that ask for a look. All of them are listed under Advanced.
            self.problem_table = _PlacementTable(review_group)
            self.problem_table.setColumnHidden(2, True)
            self.problem_table.setColumnHidden(3, True)
            review_form.addRow(self.problem_table)
            self.validation_qa_table = _PlacementTable(self.advanced_section)
            self.checks_section = _DisclosureSection("Every placement check", self.advanced_section)
            self.checks_section.body_layout.setContentsMargins(0, 0, 0, 0)
            self.checks_section.addWidget(self.validation_qa_table)
            self.checks_section.setVisible(False)
            # Messages that ask for nothing.
            self.record_notes_section = _DisclosureSection("Notes for the record", self.advanced_section)
            self.record_notes_label = QLabel(self.record_notes_section)
            self.record_notes_label.setWordWrap(True)
            self.record_notes_label.setTextFormat(Qt.TextFormat.PlainText)
            self.record_notes_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            self.record_notes_section.addWidget(self.record_notes_label)
            self.record_notes_section.setVisible(False)
            review_content_layout.addWidget(review_group)
            review_content_layout.addWidget(study_group)
            review_content_layout.addWidget(self.advanced_section)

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
            self.operation_progress.setVisible(False)
            operation_row.addWidget(self.operation_progress, 1)
            self.cancel_operation_button = QPushButton("Cancel", self)
            self.cancel_operation_button.setToolTip(
                "Stops after the current step. Nothing is saved."
            )
            self.cancel_operation_button.setVisible(False)
            self.cancel_operation_button.setEnabled(False)
            operation_row.addWidget(self.cancel_operation_button)
            outer.addLayout(operation_row)

            self.preview_button = QPushButton("Check placements", self)
            self.preview_button.setToolTip("Checks the vehicle without building it. Build vehicle does this too.")
            check_row = QHBoxLayout()
            check_row.addWidget(self.preview_button)
            check_row.addStretch(1)
            self.advanced_section.addLayout(check_row)
            for section in (self.feature_selection_section, self.tolerance_section, self.checks_section,
                            self.record_notes_section):
                self.advanced_section.addWidget(section)
            self.build_button = QPushButton("Build vehicle", self)
            self.build_button.setObjectName("featureWorkflowAction")
            self.build_button.setToolTip("Checks every part, adds them to the body and saves the result.")
            self.build_button.setDefault(True)
            output_row = QFormLayout()
            output_row.setRowWrapPolicy(QFormLayout.WrapLongRows)
            output_row.addRow("Save as:", self.output_picker)
            outer.addLayout(output_row)
            outer.addWidget(self.build_button)
            review_content_layout.addStretch(1)
            # The parts list stays live while a job runs, so progress can be
            # followed from any page.
            self._busy_form_widgets = (
                *(scroll.widget() for kind, scroll in self._part_scrolls.items() if kind != "folder"),
                self.coordinate_units,
                self.output_picker,
            )

            self.status_changed.connect(self._show_status)
            self.base_picker.editing_finished.connect(self._base_path_changed)
            self.surface_picker.editing_finished.connect(self._surface_path_changed)
            self.output_picker.editing_finished.connect(self._output_path_changed)
            self.coordinate_units.currentIndexChanged.connect(
                self._mark_preview_stale
            )
            self.surface_units.currentIndexChanged.connect(self._mark_preview_stale)
            self.coordinate_units.currentIndexChanged.connect(self._lay_points_again)
            self.coordinate_units.currentIndexChanged.connect(self._schedule_geometry_preview)
            self.surface_units.currentIndexChanged.connect(self._schedule_geometry_preview)
            for control in (self.mesh_normals, self.flip_normals):
                control.toggled.connect(lambda _on: self.normals_changed.emit(
                    self.mesh_normals.isChecked(), self.flip_normals.isChecked()))
            self.flip_normals.clicked.connect(lambda: self.mesh_normals.setChecked(True))
            self.flip_normals.toggled.connect(self._mark_preview_stale)
            self.flip_normals.toggled.connect(self._schedule_geometry_preview)
            self.shadow.toggled.connect(self._mark_checks_stale)
            self.skin_tol.valueChanged.connect(self._mark_checks_stale)
            self.phase_tol.valueChanged.connect(self._mark_checks_stale)
            self.normal_tol.valueChanged.connect(self._mark_checks_stale)
            self.shadow_bias.editingFinished.connect(self._mark_checks_stale)
            self.body_turn.editingFinished.connect(self._mark_checks_stale)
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
            self.validation_qa_table.picked.connect(self._show_placement)
            self.problem_table.picked.connect(self._show_placement)
            self.preview_button.clicked.connect(self.validate_and_preview)
            self.build_button.clicked.connect(self.calculate_and_save)
            self.cancel_operation_button.clicked.connect(
                self.request_cancel
            )
            self._refresh_spatial_feature_tree()
            self._update_title()
            self._update_workflow_readiness()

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

        def request_close(self, parent: QWidget | None = None) -> bool:
            """Whether nothing runs anymore, and what is not saved was dealt with."""
            self._geometry_preview_timer.stop()
            self._geometry_preview_pending = False
            if self.is_busy():
                if self._active_kind in {"preview", "build"}:
                    self.request_cancel()
                else:
                    self.status_changed.emit(
                        "Files are still being read or copied. Close GRIM when that is done."
                    )
                return False
            return self._confirm_dirty_recipe("close GRIM")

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

        @staticmethod
        def _open_issues(*requirements) -> list[tuple[str, str]]:
            """(what it is about, what to do) for every requirement not yet met."""

            return [(row, text) for ready, row, text in requirements if not ready]

        def _describe_missing_preview(
            self, body_has_shape, mesh_ready, mesh_units_ready, has_body,
            has_placements, placement_units_ready, missing=(),
        ) -> str:
            """Say why chosen inputs cannot be drawn yet."""

            waiting = []
            if has_placements and not placement_units_ready:
                counts = [
                    f"{count} {word}{'' if count == 1 else 's'}"
                    for count, word in (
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
            elif missing:                       # the files that hold the shape
                waiting.append(f"{Path(missing[0]).name} was not found")
            elif has_body and not body_has_shape and not mesh_ready:
                waiting.append("This body file holds no shape; choose its surface mesh to see it")
            return "\n".join(waiting)

        def _update_workflow_readiness(self) -> None:
            """Say what is left to do, and enable what can be done."""

            input_error = ""
            try:
                self._pull_values()
            except ValueError as exc:
                input_error = str(exc)
            self._hold_placements()
            values = self.model.values

            point_selected = bool(values.point_locations_csv)
            line_selected = bool(values.line_locations_csv)
            rings, ring_problems = self.model.active_rings(), self._ring_problems()
            pieces, piece_problems = self.model.active_pieces(), self._piece_problems()
            placement_problems, narrow = self._placement_problems(), self._narrow_responses()
            placement_units_ready = bool(
                not (point_selected or line_selected)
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
                and not existing_file(values.point_datasets.get(dataset_id, ""))
            )
            line_unusable = tuple(
                dataset_id
                for dataset_id in active_line_ids
                if _clean_path(values.line_datasets.get(dataset_id))
                and not existing_file(values.line_datasets.get(dataset_id, ""))
            )

            has_body = bool(values.base_grim)
            missing = self.files_to_find()
            not_found = lambda *paths: (
                f"{_short_list(dict.fromkeys(Path(path).name for path in paths))} "
                f"{'was' if len(set(paths)) == 1 else 'were'} not found")
            csv_missing = [path for path in (values.point_locations_csv, values.line_locations_csv) if path in missing]
            # A file that is missing now is to be read once it is there again.
            self._known_files = {path: stamp and self._known_files.get(path, stamp)
                                 for path, stamp in self._file_stamps().items()}
            base_preflight = preflight_base_grim(
                values.base_grim, base_dir=values.base_dir
            )
            body_ready = base_preflight.valid
            self._a_file_is_in_use = any(IN_USE.rstrip(".") in text for text in (
                base_preflight.summary, *(text for _part, text in (*ring_problems, *piece_problems, *narrow))))
            self.surface_picker.edit.setPlaceholderText(
                "Not needed: the body file holds the shape"
                if base_preflight.embedded_bor else ""
            )
            for control in (self.surface_units, self.surface_dimensions_label):
                self.body_form.setRowVisible(control, bool(values.surface_mesh))
            self.body_response_summary.setToolTip(
                response_summary(values.base_grim, base_dir=values.base_dir)
                if values.base_grim else ""
            )
            self.body_response_summary.setText(
                response_brief(self.body_response_summary.toolTip())
                if values.base_grim else
                "The clean body's response, from any solver. Without one, solve its "
                "mesh in the PO Solver or Full Wave tab."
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
                mappings_complete and not point_unusable and not line_unusable and not narrow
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
                parse_body_turn(self.body_turn.text())
                turn_ready = True
            except ValueError:
                turn_ready = False
            full_ready = all(
                (
                    service_ready,
                    body_ready,
                    not channel_problem,
                    not ring_problems,
                    not piece_problems,
                    not placement_problems,
                    scans_current,
                    response_files_ready,
                    output_ready,
                    surface_ready,
                    placement_units_ready,
                    surface_units_ready,
                    settings_ready,
                    turn_ready,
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
            warnings_reviewed = bool(
                not self._validation_warning_count
                or self.validation_warning_ack.isChecked()
            )

            issues = self._open_issues(
                (service_ready, "GHOST feature backend",
                 "the GHOST backend is unavailable; repair the GRIM installation"),
                (has_body, "Clean-body response",
                 "choose the body's response file, or solve its mesh in the PO Solver or Full Wave tab"),
                (body_ready or not has_body, "Clean-body response",
                 not_found(values.base_grim) if values.base_grim in missing else base_preflight.summary),
                (not channel_problem, "Clean-body response", channel_problem),
                (turn_ready, "Body turn valid",
                 "enter the turn from the mesh as a number, or leave it blank"),
                (surface_ready, "Surface mesh",
                 not_found(values.surface_mesh) if values.surface_mesh in missing
                 else "choose the body's surface mesh (.stl, .facet, .exo or .e)"),
                (surface_units_ready or not surface_ready, "Surface mesh units",
                 "choose the units of the surface mesh"),
                (placement_units_ready, "Placement coordinate units",
                 "choose the vehicle's units, above the parts list"),
                *((False, f"Gap: {name}", text) for (_kind, name), text in ring_problems),
                *((False, f"Part: {name}", text) for (_kind, name), text in piece_problems),
                *((False, f"{kind.capitalize()}: {name}", text) for (kind, name), text in placement_problems),
                (scans_current, "Placement CSV read",
                 not_found(*csv_missing) if csv_missing else
                 "read the placement CSV again, and correct any error it reports"),
                (mappings_complete, "Every dataset_id mapped",
                 "choose a response file for "
                 + _short_list(part_label(name) for name in point_missing + line_missing)),
                (not (point_unusable or line_unusable) or not mappings_complete,
                 "Mapped response files available",
                 not_found(*(values.point_datasets[name] for name in point_unusable),
                           *(values.line_datasets[name] for name in line_unusable))),
                *((False, "Mapped response files available", text) for _part, text in narrow),
                (settings_ready, "Advanced settings valid",
                 "enter the shadow ray bias as a number of 0 or more, or leave it blank"),
                (has_output, "Output response selected", "choose where to save the result"),
                (output_ready or not has_output, "Output response selected",
                 "save the result under a name that is not one of the inputs"),
                (not input_error or not (turn_ready and settings_ready), "Study scope",
                 input_error),
            )
            body_rows = {"Clean-body response", "Body turn valid", "Surface mesh", "Surface mesh units"}
            self._part_problems = {
                **{("body", ""): text.rstrip(".") for row, text in reversed(issues) if row in body_rows},
                **dict(ring_problems), **dict(piece_problems), **dict(narrow), **dict(placement_problems),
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
                    "" if has_enabled_features or rings or pieces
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
            self.find_files_button.setVisible(bool(missing) and not busy)
            self.next_step_action.setVisible(bool(self._next_requirement) and not (
                csv_missing and self._next_requirement == "Placement CSV read"))
            self.next_step_action.setText("Read again" if self._next_requirement == "Placement CSV read" else "Show me")
            self.next_step_action.setEnabled(not busy)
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
                        len(rings) > len(ring_problems),
                    )
                )
            )
            self._can_draw = service_ready and preview_possible and not input_error
            self.preview_hint.emit(self._describe_missing_preview(
                body_ready and base_preflight.embedded_bor, surface_file_ready,
                surface_units_ready, has_body, has_placements, placement_units_ready,
                missing=[path for path in (values.base_grim, values.surface_mesh) if path in missing]))
            self.preview_button.setEnabled(not busy and full_ready)
            self.build_button.setEnabled(
                not busy and full_ready and (not validation_current or warnings_reviewed)
            )
            for widget in (self.base_picker, self.surface_picker, self.coordinate_units, self.surface_units,
                           self.add_part_button, self.remove_part_button):
                widget.setEnabled(not busy)
            closed = surface_selected and self._mesh_flips is False
            self.mesh_normals.setEnabled(surface_selected)
            self.flip_normals.setEnabled(not busy and not (closed and not self.flip_normals.isChecked()))
            self.flip_normals.setText("Flip mesh normals" + (" (not needed: the mesh is closed)" if closed else ""))
            if input_error:
                self.preview_button.setEnabled(False)
                self.build_button.setEnabled(False)
            self._style_build_button()
            self._refresh_vehicle_ui()
            self.readiness_updated.emit()

        def changed_since_build(self) -> bool:
            """Whether the vehicle that is open was built, and would give another result now."""

            if self._built_from is None:
                return False
            try:
                return bool(self.changed_sources()) or built_from(self.model, self._built_from) != self._built_from
            except (OSError, ValueError, KeyError):     # its points can't be read as they were
                return True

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

            return not self.is_busy()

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
                self.output_picker.set_path(proposed_output(base))
            self.model.values.base_grim = base
            if base != previous:
                self._enter_solved_mesh(beside=True)
                if self.body_turn.text().strip():       # entered for the file before: let it be seen
                    self.body_more_section.header.setChecked(True)
            self._refresh_spatial_feature_tree()
            self._update_workflow_readiness()

        def _enter_solved_mesh(self, *, beside: bool) -> None:
            """Fill in the mesh that the body was solved from in GRIM, and its units.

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

        def tell_flips(self, flips: bool) -> None:
            """Whether Flip mesh normals turns any of the mesh that was just drawn."""

            self._mesh_flips = flips

        def _surface_path_changed(self) -> None:
            """Default a newly selected mesh to physically safer shadowing."""

            self._mesh_flips = None
            self._schedule_geometry_preview()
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

        def _file_stamps(self, files=None) -> dict[str, tuple | None]:
            """The files in use, or these (role, path), as they are on the disk now; None for one that can't be found.

            A placement CSV is only there or not: it is read again when the user asks for it.
            """

            values, stamps = self.model.values, {}
            for role, file in self.model.files_in_use() if files is None else files:
                path = _resolved_user_path(file, base_dir=values.base_dir)
                try:
                    found = path.stat()
                    stamp = ("there",) if role.endswith("CSV") else (found.st_mtime_ns, found.st_size)
                except OSError:
                    stamp = None
                stamps.setdefault(str(path), stamp)
            return stamps

        def files_changed(self) -> bool:
            """Whether a response or the mesh was saved again under the same name since it was read.

            Also if a file is still to be read, because it was missing or another program was using it.
            """

            return self._a_file_is_in_use or self._differ_from(self._known_files)

        def _differ_from(self, known) -> bool:
            """Whether a file in use is there, but not as it was ``known``."""

            return any(stamp and known.get(path, stamp) != stamp for path, stamp in self._file_stamps().items())

        def _read_files_again(self) -> None:
            if self.files_changed() and not self.job_is_running():
                self._known_files = self._file_stamps()
                modified = self._recipe_dirty
                self._base_path_changed()
                self._recipe_dirty = modified       # the vehicle names the same files as before
                self._update_title()

        def _try_geometry_preview(self) -> None:
            if not self._geometry_preview_pending or self._thread is not None:
                return
            self._geometry_preview_pending = False
            if self._can_draw and not self._validated_plan_current:
                self.preview_inputs()

        def _output_path_changed(self) -> None:
            self.model.values.output_grim = self.output_picker.path()
            self._saved_output = ""
            self._set_recipe_dirty()
            self._update_workflow_readiness()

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
                self.preview_stale.emit()

        def _clear_placement_csv(self, kind: str) -> None:
            """Remove all points or lines, such as those of a CSV that can't be read."""

            values = self.model.values
            self.model.clear_feature_selection(kind)
            setattr(values, f"{kind}_locations_csv", "")
            getattr(values, f"{kind}_sources").clear()
            self._mark_preview_stale()
            self.model.invalidate_dataset_requirements(kind)
            self._mapping_editor(kind).set_dataset_ids(())
            self._refresh_spatial_feature_tree()
            self.status_changed.emit(f"Removed the {kind}s from this vehicle.")
            self._update_workflow_readiness()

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

        def select_feature_instance(self, kind: str, identifier: str) -> None:
            """Select the part of a point or line that was clicked in the 3-D view."""
            instances = self.model.point_instances if kind == "point" else self.model.line_instances
            if identifier not in {instance[0] for instance in instances}:
                identifier = identifier.removesuffix(" (mirror)")  # its row is the original's
            for instance in instances:
                if instance[0] == identifier:
                    self.show_part(kind, instance[1])
                    break

        def _pull_study(self) -> list[ValueError]:
            """Take over the frequencies and angles; what is wrong with those that can't be read, which stay."""

            problems = []
            for key, control in self.study_fields.items():
                try:
                    setattr(self.model.values, key, parse_study_samples(control.text()))
                except ValueError as exc:
                    problems.append(exc)
            return problems

        def _study_changed(self) -> None:
            values = self.model.values
            before = [getattr(values, key) for key in self.study_fields]
            problems = self._pull_study()
            if not problems or before != [getattr(values, key) for key in self.study_fields]:
                self._mark_checks_stale()
            if problems:
                self._show_error(problems[0])
                self._study_said = self.status_label.text()
            elif self.status_label.text() == self._study_said:
                self.status_changed.emit("")            # it is corrected

        def _pull_values(self) -> None:
            """Take over the form. What can't be read stays as it was, and is told once the rest is taken."""

            values, problems = self.model.values, self._pull_study()

            def take(key, read, wrong=""):
                try:
                    setattr(values, key, read())
                except ValueError as exc:
                    problems.append(ValueError(wrong) if wrong else exc)

            values.base_grim = self.base_picker.path()
            values.output_grim = self.output_picker.path()
            values.coordinate_units = str(self.coordinate_units.currentData())
            values.surface_mesh = self.surface_picker.path()
            values.surface_units = str(self.surface_units.currentData())
            values.flip_surface_normals = self.flip_normals.isChecked()
            values.shadow = self.shadow.isChecked()
            take("body_turn_deg", lambda: parse_body_turn(self.body_turn.text()))
            bias = self.shadow_bias.text().strip()
            take("shadow_bias_m", lambda: float(bias) * UNIT_SCALE_M["inches"] if bias else None,
                 "Shadow bias must be a number in inches or blank.")
            values.point_datasets = self.point_mapping.mapping()
            values.line_datasets = self.line_mapping.mapping()
            self._pull_response_settings(values)
            values.skin_tol_m = self.skin_tol.value() * UNIT_SCALE_M["inches"]
            values.skin_phase_tol_deg = self.phase_tol.value()
            values.normal_tol_deg = self.normal_tol.value()
            if problems:
                raise problems[0]

        @Slot(str)
        def _show_status(self, text: str) -> None:
            self.status_label.setText(text)
            # The bar above already says it.
            self.status_label.setVisible(bool(text.strip()) and text != self.next_step_label.text())

        def _show_error(self, problem: Any) -> None:
            message = in_words(problem).strip() or "Feature assembly failed."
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
                self._show_error(exc)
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
                self.status_changed.emit(" ".join(notices))
                self.membership_notice.setText(" ".join(notices))
                self.membership_notice.show()
                self.advanced_section.header.setChecked(True)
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
            self._update_spatial_selection_summary()

        def _clear_validation_qa(self, message: str) -> None:
            self._validated_plan_current = False
            self._validation_warning_count = 0
            self._things_to_check = 0
            self._list_placements([], [])
            self.validation_qa_label.setText(str(message))
            self.validation_warning_label.clear()
            self.validation_warning_label.setVisible(False)
            self.record_notes_label.clear()
            self.record_notes_section.setVisible(False)
            self.validation_warning_ack.blockSignals(True)
            self.validation_warning_ack.setChecked(False)
            self.validation_warning_ack.blockSignals(False)
            self.validation_warning_ack.setVisible(False)

        def _list_placements(self, rows: list, problems: list) -> None:
            self.validation_qa_table.show_rows(rows)
            self.checks_section.setVisible(bool(rows))
            self.problem_table.show_rows(problems)

        def _show_validation_qa(self, plan: Any) -> None:
            """Present backend-produced pass records without redoing physics."""

            validation_warnings = tuple(
                str(value).strip()
                for value in (getattr(plan, "validation_warnings", ()) or ())
                if str(value).strip()
            )
            routine = {str(value).strip() for value in getattr(plan, "record_notes", ()) or ()}
            checks = [text for text in validation_warnings if text not in routine]
            notes = [text for text in validation_warnings if text in routine]
            review_required = any(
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
            skin_limit = getattr(plan, "skin_limit_m", None)
            try:
                skin_limit_value = float(skin_limit)
            except (TypeError, ValueError):
                skin_limit_value = float("nan")
            normal_limit = float(self.model.values.normal_tol_deg)
            qa_unit = self.model.values.coordinate_units or "meters"
            qa_scale = UNIT_SCALE_M.get(qa_unit, 1.0)
            qa_suffix = UNIT_ABBREVIATIONS.get(qa_unit, "m")
            rows: list[tuple[str, ...]] = []
            problems: list[tuple[str, ...]] = []
            for kind, record in raw_rows:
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
                    offset_text = f"{round(offset / qa_scale, 5):g} {qa_suffix}"
                    if math.isfinite(ratio):
                        offset_text += f" ({ratio:.0f}%)"
                else:
                    offset_text = "checked"
                normal_raw = record.get("max_normal_error_deg")
                try:
                    normal_error = float(normal_raw)
                except (TypeError, ValueError):
                    normal_error = float("nan")
                if math.isfinite(normal_error):
                    normal_text = f"{normal_error:.2g}° / {normal_limit:.3g}°"
                else:
                    normal_text = "outward ✓"
                illumination_raw = record.get(
                    "illuminated_requested_look_count"
                )
                try:
                    illuminated_looks = int(illumination_raw)
                except (TypeError, ValueError):
                    illuminated_looks = -1
                not_illuminated = (
                    "illuminated_requested_look_count" in record
                    and illuminated_looks == 0
                )
                row = (kind, identifier, dataset_id, offset_text, normal_text,
                       "Not seen" if not_illuminated else "PASS")
                rows.append(row)
                if not_illuminated:
                    problems.append((*row[:-1], "Not seen from any angle"))
            self._list_placements(rows, problems)
            counts = [
                f"{count} {word}{'' if count == 1 else 's'}"
                for word in ("point", "line") if (count := sum(row[0] == word for row in rows))
            ]
            self.validation_qa_label.setText(
                f"✓ Checks passed: {', '.join(counts)}." if counts else "✓ Checks passed.")

        @Slot(str, str)
        def _show_placement(self, kind: str, name: str) -> None:
            """Find a checked point or line in the view, and in the list of single ones."""

            self.spatial_feature_filter.clear()
            self.spatial_feature_tree.select_instance(kind, name)
            self.feature_instance_selected.emit(kind, name)
            self.show_part("review")

        def _update_spatial_selection_summary(self) -> None:
            excluded_count = (
                len(self.model.values.excluded_point_placement_ids)
                + len(self.model.values.excluded_line_ids)
            )
            self.feature_selection_section.set_title(
                f"Single points and lines ({excluded_count} left out)"
                if excluded_count else "Single points and lines"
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
                self._show_error(exc)
                self._refresh_spatial_feature_tree()
                return
            self._update_spatial_selection_summary()
            self._mark_preview_stale()

        @Slot()
        def preview_inputs(self) -> None:
            """Show geometry/locations without requiring response mappings."""

            if self.job_is_running():
                self.status_changed.emit("A feature operation is already running.")
                return
            try:
                self._pull_values()
                adapter = coerce_feature_workflow(self._service)
                if not any(
                    (
                        self.model.values.base_grim,
                        self.model.values.surface_mesh,
                        self.model.values.point_locations_csv,
                        self.model.values.line_locations_csv,
                        self.model.active_rings(),
                    )
                ):
                    raise ValueError("Add a part first.")
            except Exception as exc:
                self._show_error(exc)
                return
            self._known_files = self._file_stamps()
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
                self._show_error(exc)
                return
            self._known_files = self._file_stamps()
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
                self._restore_placements()
                self._pull_values()
                current = self.model.validated_plan_is_current(self._service, verify_sources=True)
                output = _normalized_grim_output_path(
                    self.model.values.output_grim, base_dir=self.model.values.base_dir)
            except Exception as exc:
                self._show_error(exc)
                return
            # The last check did not see the files that a build saved under this name after it.
            built = bool(self._built_output) and _paths_alias(output, Path(self._built_output))
            if current and self._validated_plan_current and not built:
                self.assemble_and_save()
            else:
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
                self._building_from = built_from(self.model)
            except Exception as exc:
                self._show_error(exc)
                return
            output = _normalized_grim_output_path(
                self.model.values.output_grim,
                base_dir=self.model.values.base_dir,
            )
            features_only_output = _features_only_grim_output_path(
                self.model.values.output_grim,
                base_dir=self.model.values.base_dir,
            )
            vehicle = self._vehicle_of(output)
            existing_outputs = [
                path for path in (output, features_only_output, vehicle)
                if path.exists() and not _same_file(str(path), str(self._recipe_path or ""))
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
            output = self.model.values.output_grim

            def build(cancel_check, progress_callback):
                with writing(output):
                    return self.model.assemble_validated(
                        adapter,
                        publication_snapshots=publication_snapshots,
                        acknowledged_plan_sha256=acknowledged_plan_sha256,
                        cancel_check=cancel_check,
                        progress_callback=progress_callback,
                    )

            self._start_operation("build", build, cooperative=True)

        def _set_busy(self, busy: bool) -> None:
            # Keep step navigation, progress, and cooperative cancellation live
            # while preventing edits that would invalidate the running plan.
            for widget in self._busy_form_widgets:
                widget.setEnabled(not busy)
            self._allow_file_actions(not busy)
            if busy:
                self.add_part_button.setEnabled(False)
                self.remove_part_button.setEnabled(False)
                self.next_step_action.setVisible(False)
                self.find_files_button.setVisible(False)
                if self._active_kind == "build" or self._calculate_pending:
                    self._set_next_step("Building the vehicle…", todo=False)
                elif self._active_kind == "preview":
                    self._set_next_step("Checking the placements…", todo=False)
                self.preview_button.setEnabled(False)
                self.build_button.setEnabled(False)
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
                self._update_title()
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
                "copy": "Copying the files…",
            }.get(kind)
            if status is not None:
                self.status_changed.emit(status)
            elif cooperative:                   # the bar says what goes on
                self.status_changed.emit("")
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
                self._clear_validation_qa(
                    "Not checked: the check was canceled."
                )
                self._announce(text or "Check canceled.")
                self._schedule_geometry_preview()       # nothing changed: the view is not out of date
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
                self._operation_failed("Could not apply the Assembly result: " + in_words(exc))

        def _apply_operation_result(self, result: Any) -> None:
            kind = self._active_kind
            if kind == "discover":
                current_paths = (
                    self.model.values.point_locations_csv,
                    self.model.values.line_locations_csv,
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
                self._announce(" ".join((*self._opened_notes, *getattr(self.model, "membership_advisories", ()))))
                self._opened_notes = ()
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
                self._validated_plan_current, self._built_output = True, ""
                if not self._result_files():        # it is from before a file was saved again
                    self._saved_output = ""
                self.status_changed.emit("")
                self._remember_surface_dimensions(result)
                self.preview_ready.emit(result)
                self._update_workflow_readiness()
            elif kind == "copy":
                self._copy_saved(result)
            elif kind == "build":
                dispatch = result
                self._built_from = self._building_from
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
                self._built_output = str(dispatch.output_path)
                self._saved_output = Path(dispatch.output_path).name + (
                    f" and {Path(features_only_path).name}" if features_only_saved else "")
                self._result_stamp = self._stamp_of_result(), self._known_files
                self.status_changed.emit(self._save_with_result(dispatch.output_path))
                self._update_workflow_readiness()

        @Slot(str)
        def _operation_failed(self, text: str) -> None:
            self._keep_status = False           # what is told now goes with the next success
            if not (self.model.point_dataset_ids or self.model.line_dataset_ids):
                pass        # no CSV was read yet: the responses that an opened vehicle names stay until one is
            elif self._active_kind == "discover":
                changed = False
                for kind, chosen in (
                    ("point", self.model.values.point_locations_csv),
                    ("line", self.model.values.line_locations_csv),
                ):
                    if chosen and not self.model.requirements_look_current(kind):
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
            if IN_USE in text:          # a mesh or response is read again at the next return to the window
                self._known_files = {path: None if Path(path).name in text else stamp
                                     for path, stamp in self._known_files.items()}
            self._show_error(text)

        @Slot()
        def _operation_thread_finished(self) -> None:
            kind = self._active_kind
            self._thread = None
            self._worker = None
            self._active_kind = ""
            self._set_busy(False)
            if kind == "copy":
                self._read_files_again()
                self._keep_status = self._geometry_preview_pending      # what was said about the copy stays
            if self._calculate_pending:
                self._calculate_pending = False
                if kind == "preview" and self._validated_plan_current:
                    if self._validation_warning_count and not self.validation_warning_ack.isChecked():
                        self._go_to_requirement("Validation warnings reviewed")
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
