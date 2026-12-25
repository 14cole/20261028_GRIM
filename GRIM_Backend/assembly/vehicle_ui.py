"""The vehicle's parts list and the settings of the selected part.

The form/model stays the single authority for response mappings, membership and
validation. These controls show that state as one list of parts: the body, wings,
and the point and line features named by the placement CSVs.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .model import is_estimate
from .wings import normalize_wings, wing_problem

GOOD, TODO = "#22a45a", "#d97706"
REVIEW = ("review", "")
# What the body estimate is told about the skin.
_ESTIMATE_FILES = ("coating", "coated_area", "block_coatings")


@dataclass(frozen=True)
class VehiclePart:
    kind: str           # body, wing, point or line
    name: str           # wing name or dataset_id; "" for the body or an unread CSV
    label: str
    placed: str
    response: str
    source: str = ""    # full path behind the response text
    used: int | None = None  # 0 no, 1 some, 2 yes; None when it is not a choice
    problem: str = ""

    @property
    def key(self):
        return self.kind, self.name


def part_label(name):
    """A dataset_id as it reads in the parts list."""
    return str(name).replace("_", " ")


def _short_list(names, limit=3):
    names = list(names)
    extra = len(names) - limit
    return ", ".join(names[:limit]) + (f" and {extra} more" if extra > 0 else "")


class VehicleAssemblyUiMixin:
    # ---- building ----------------------------------------------------------

    def _build_vehicle_header(self, outer):
        from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QPushButton
        from GRIM_Backend.ui.no_wheel import NoWheelComboBox
        from .model import UNIT_CHOICES

        row = QHBoxLayout()
        self.vehicle_title = QLabel("Vehicle", self)
        self.vehicle_title.setObjectName("featurePanelIntro")
        row.addWidget(self.vehicle_title, 1)
        units_label = QLabel("Units", self)
        self.coordinate_units = NoWheelComboBox(self)
        self.coordinate_units.addItem("Choose…", "")
        for label, value in UNIT_CHOICES:
            self.coordinate_units.addItem(label, value)
        self.coordinate_units.setToolTip(
            "Units of every position on this vehicle: point and line CSVs and wings. "
            "CAD axes: +x right, +y nose, +z up."
        )
        units_label.setBuddy(self.coordinate_units)
        row.addWidget(units_label)
        row.addWidget(self.coordinate_units)
        self.file_button = QPushButton("File", self)
        menu = QMenu(self.file_button)
        self.new_vehicle_action = menu.addAction("New vehicle", self._new_vehicle)
        self.new_vehicle_action.setToolTip(
            "Start an empty vehicle. Source files and saved results are kept.")
        menu.addSeparator()
        # The recipe dialog's buttons own what each action does and when it can run.
        self._file_actions = {
            menu.addAction("Open…"): "load_recipe_button",
            menu.addAction("Save"): "save_recipe_button",
            menu.addAction("Save as…"): "save_recipe_as_button",
            menu.addAction("Save a variant…"): "create_variant_button",
        }
        for action, name in self._file_actions.items():
            action.triggered.connect(lambda _checked=False, name=name: getattr(self, name).click())
        menu.addSeparator()
        menu.addAction("Name and file changes…", lambda: self.recipe_dialog.show())
        self.resume_draft_action = menu.addAction("Resume a draft…", self._resume_draft)
        menu.aboutToShow.connect(self._sync_file_menu)
        self.file_button.setMenu(menu)
        row.addWidget(self.file_button)
        outer.addLayout(row)

    def _sync_file_menu(self):
        for action, name in self._file_actions.items():
            action.setEnabled(getattr(self, name).isEnabled())
        self.resume_draft_action.setVisible(any(self._draft_path.parent.glob("*.assembly.json")))

    def _new_vehicle(self):
        """Clear the form, first keeping unsaved work as a recipe or a draft."""

        if self._thread is None and self._recipe_dirty:
            if self._recipe_path is not None:
                if not self._confirm_dirty_recipe("start a new vehicle"):
                    return
            else:
                try:
                    self._retain_draft()
                except (OSError, ValueError):
                    pass  # A half-typed form must not block starting again.
        self.clear_all()

    def _build_parts_area(self, outer):
        """A layout for the parts list and the settings, which scroll together in a low window."""

        from PySide6.QtWidgets import QFrame, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

        area = self.parts_area = QScrollArea(self)
        area.setObjectName("featureReviewScroll")
        area.setFrameShape(QFrame.NoFrame)
        area.setWidgetResizable(True)
        content = QWidget(area)
        content.setObjectName("featureAssemblyContent")
        # As wide as the panel: a long name or hint is cut off, not the buttons beside it.
        content.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(outer.spacing())
        area.setWidget(content)
        outer.addWidget(area, 1)
        return layout

    def _build_parts_list(self, outer):
        from PySide6.QtCore import QSize, Qt
        from PySide6.QtWidgets import (
            QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QMenu, QPushButton, QTableWidget,
        )

        table = self.parts_table = QTableWidget(0, 5, self)
        table.setObjectName("vehicleParts")
        table.setHorizontalHeaderLabels(["Use", "Part", "Placed", "Response", ""])
        table.verticalHeader().hide()
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.setIconSize(QSize(12, 12))
        table.setSizeAdjustPolicy(QAbstractItemView.AdjustToContents)
        table.setToolTip("Click a part to see its settings. Untick Use to leave it out.")
        header = table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for column, mode in enumerate((
            QHeaderView.ResizeToContents, QHeaderView.Stretch, QHeaderView.ResizeToContents,
            QHeaderView.Stretch, QHeaderView.ResizeToContents,
        )):
            header.setSectionResizeMode(column, mode)
        table.itemChanged.connect(self._part_use_changed)
        table.itemSelectionChanged.connect(self._part_row_selected)
        table.cellDoubleClicked.connect(lambda *_: self._browse_selected_part())
        outer.addWidget(table)

        row = QHBoxLayout()
        self.add_part_button = QPushButton("+ Add part", self)
        menu = QMenu(self.add_part_button)
        self.add_part_actions = {
            "body": menu.addAction("Body…", self._add_body),
            "wing": menu.addAction("Wing or fin…", self._add_wing),
            "point": menu.addAction("Points from CSV…", lambda: self._import_vehicle_placements("point")),
            "line": menu.addAction("Lines from CSV…", lambda: self._import_vehicle_placements("line")),
        }
        menu.addSeparator()
        self.add_part_actions["point by hand"] = menu.addAction(
            "Points by hand…", lambda: self._add_vehicle_feature("point"))
        self.add_part_actions["line by hand"] = menu.addAction(
            "Line by hand…", lambda: self._add_vehicle_feature("line"))
        self.add_part_button.setMenu(menu)
        row.addWidget(self.add_part_button)
        self.add_part_hint = QLabel("Body · Wing or fin · Points or lines from a CSV", self)
        self.add_part_hint.setObjectName("featureHint")
        self.add_part_hint.setMinimumWidth(1)  # in a narrow panel it gives way before the buttons do
        row.addWidget(self.add_part_hint)
        row.addStretch(1)
        self.review_button = QPushButton("Checks and options", self)
        self.review_button.setToolTip(
            "What was checked, what can change the result, a smaller set of frequencies and angles, "
            "and placement tolerances.")
        self.review_button.clicked.connect(lambda: self.show_part(*REVIEW))
        row.addWidget(self.review_button)
        outer.addLayout(row)

    def _build_part_card(self, outer):
        """The settings of the selected part; returns a content layout per page."""

        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QStackedWidget,
            QVBoxLayout, QWidget,
        )

        card = QFrame(self)
        card.setObjectName("vehiclePartCard")
        card.setStyleSheet(
            "QFrame#vehiclePartCard { border: 1px solid rgba(100, 130, 200, 0.45); border-radius: 6px; }"
            "QStackedWidget, QWidget#featureAssemblyContent { border: none; }")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(8, 6, 8, 6)
        row = QHBoxLayout()
        self.part_title = QLabel(card)
        self.part_title.setObjectName("featurePanelIntro")
        row.addWidget(self.part_title, 1)
        self.remove_part_button = QPushButton("Remove", card)
        self.remove_part_button.clicked.connect(self._remove_selected_part)
        row.addWidget(self.remove_part_button)
        card_layout.addLayout(row)
        self.part_pages = QStackedWidget(card)
        self.part_pages.setMinimumHeight(150)  # a few rows; below that the parts area scrolls
        self._part_scrolls, layouts = {}, {}
        for kind in ("body", "wing", "point", "line", "review"):
            scroll = QScrollArea(self.part_pages)
            scroll.setObjectName("featureReviewScroll")
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            content = QWidget(scroll)
            content.setObjectName("featureAssemblyContent")
            layouts[kind] = QVBoxLayout(content)
            layouts[kind].setContentsMargins(0, 0, 0, 0)
            layouts[kind].setSpacing(7)
            scroll.setWidget(content)
            self.part_pages.addWidget(scroll)
            self._part_scrolls[kind] = scroll
        card_layout.addWidget(self.part_pages, 1)
        outer.addWidget(card, 1)
        return layouts

    def _build_feature_page(self, kind, layout, picker_type, more_section):
        """Settings of one point or line feature; returns the More options section."""

        from PySide6.QtWidgets import (
            QCheckBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QWidget,
        )
        from GRIM_Backend.ui.no_wheel import NoWheelComboBox

        page = layout.parentWidget()
        host = QWidget(page)
        form = QFormLayout(host)
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        response = picker_type(
            caption="Choose the response of this feature",
            file_filter="GRIM response (*.grim);;All files (*)", allow_loaded_dataset=True, parent=host)
        response.setToolTip("What this feature adds: its installed response minus the clean skin's.")
        response.editing_finished.connect(lambda: self._part_response_chosen(kind))
        response.catalog_notice.connect(self._loaded_dataset_notice)
        form.addRow("Response file:", response)
        placement = QLabel(host)
        placement.setWordWrap(True)
        edit = QPushButton("Edit…", host)
        edit.setToolTip("Change positions and directions in a table.")
        edit.clicked.connect(lambda: self._edit_selected_placements(kind))
        single = QPushButton("Choose which…", host)
        single.setToolTip("Leave out single placements of this part.")
        single.clicked.connect(self._choose_single_placements)
        row = QHBoxLayout()
        row.addWidget(placement, 1)
        row.addWidget(single)
        row.addWidget(edit)
        form.addRow("Placement:", row)
        mirror = QCheckBox("Also on the other side (left ↔ right)", host)
        mirror.setToolTip(
            f"Adds the mirror image of each {kind}, x → −x. A {kind} on the center line, or one "
            "whose other side is in the CSV too, still counts once.")
        mirror.toggled.connect(lambda on: self._change_part_settings(kind, mirror=on))
        form.addRow("", mirror)
        if kind == "point":
            model = NoWheelComboBox(host)
            model.addItem("Outside the skin only", True)
            model.addItem("Every direction in the file", False)
            model.setToolTip(
                "Outside the skin only leaves out looks from behind the feature's own skin. "
                "Whether the body hides it is a setting of the body.")
            model.activated.connect(
                lambda _index: self._change_part_settings(kind, one_sided=bool(model.currentData())))
            form.addRow("Seen from:", model)
        else:
            model = QPushButton(host)
            model.setToolTip("How the 2-D response is turned into a 3-D one.")
            model.clicked.connect(lambda: self._edit_part_response_model(kind))
            form.addRow("Response model:", model)
        info = QLabel(host)
        info.setWordWrap(True)
        info.setObjectName("featureHint")
        form.addRow(info)
        layout.addWidget(host)
        more = more_section("More options", page, expanded=False)
        layout.addWidget(more)
        layout.addStretch(1)
        if not hasattr(self, "vehicle_feature_controls"):
            self.vehicle_feature_controls = {}
        self.vehicle_feature_controls[kind] = {
            "form": host, "response": response, "placement": placement, "edit": edit,
            "single": single, "mirror": mirror, "model": model, "info": info, "advanced": more,
        }
        return more

    def _build_next_step_bar(self, outer):
        from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton

        bar = self.next_step_bar = QFrame(self)
        bar.setObjectName("vehicleNextStep")
        bar.setStyleSheet(
            "QFrame#vehicleNextStep { border-radius: 6px; border: 1px solid rgba(34, 164, 90, 0.55); "
            "background: rgba(34, 164, 90, 0.12); }"
            "QFrame#vehicleNextStep[todo=\"true\"] { border-color: rgba(217, 119, 6, 0.75); "
            "background: rgba(217, 119, 6, 0.18); }"
            "QLabel { background: transparent; }")
        row = QHBoxLayout(bar)
        row.setContentsMargins(8, 5, 8, 5)
        self.next_step_label = QLabel(bar)
        self.next_step_label.setObjectName("featureNextStep")
        self.next_step_label.setWordWrap(True)
        row.addWidget(self.next_step_label, 1)
        self.next_step_action = QPushButton("Show me", bar)
        self.next_step_action.setToolTip("Go to the next thing to fill in.")
        self.next_step_action.clicked.connect(self._fix_next_requirement)
        row.addWidget(self.next_step_action)
        outer.addWidget(bar)

    def _announce(self, text):
        """Show a message that the redraw it causes must not wipe."""

        self._keep_status = True
        self.status_changed.emit(text)

    def _set_next_step(self, text, *, todo):
        self.next_step_label.setText(text)
        if bool(self.next_step_bar.property("todo")) != todo:
            self.next_step_bar.setProperty("todo", todo)
            style = self.next_step_bar.style()
            style.unpolish(self.next_step_bar)
            style.polish(self.next_step_bar)

    # ---- the list ----------------------------------------------------------

    def part_color(self, kind, name):
        """The color of a part here and in the 3-D view."""

        from .workspace import part_color
        names = {
            "wing": [wing["name"] for wing in self.model.values.wings],
            "point": self.model.point_dataset_ids, "line": self.model.line_dataset_ids,
        }.get(kind, ())
        return part_color(kind, list(names).index(name) if name in names else 0)

    def vehicle_parts(self):
        """Every part of the vehicle, in list order."""

        values, problems = self.model.values, getattr(self, "_part_problems", {})
        alone = self.model.is_wings_alone()
        body = values.base_grim or values.surface_mesh
        parts = [VehiclePart(
            "body", "", "Body (estimate)" if is_estimate(values.base_grim, base_dir=values.base_dir)
            else "Body", "1" if body else "",
            Path(values.base_grim).name if values.base_grim else "none" if alone else "Choose file…",
            values.base_grim, None, problems.get(("body", ""), ""),
        )]
        for wing in values.wings:
            files = list(dict.fromkeys(s["geometry"] for s in wing["sections"] if s["geometry"]))
            parts.append(VehiclePart(
                "wing", wing["name"], wing["name"], "2" if wing["mirror"] else "1",
                Path(files[0]).name if len(files) == 1 else f"{len(files)} files" if files else "Choose file…",
                "\n".join(files), 2 if wing["enabled"] else 0, problems.get(("wing", wing["name"]), ""),
            ))
        for kind, ids, instances, excluded, picker, mapping in (
            ("point", self.model.point_dataset_ids, self.model.point_instances,
             values.excluded_point_placement_ids, self.point_csv_picker, self.point_mapping),
            ("line", self.model.line_dataset_ids, self.model.line_instances,
             values.excluded_line_ids, self.line_csv_picker, self.line_mapping),
        ):
            if picker.path() and not ids:
                parts.append(VehiclePart(
                    kind, "", f"{kind.title()}s", "not read", Path(picker.path()).name,
                    picker.path(), None, problems.get((kind, ""), "")))
            members, mirrored = {}, set(self.model.mirrored_instance_ids(kind, enabled_only=False))
            for instance in instances:
                members.setdefault(instance[1], []).extend(
                    [instance[0] not in excluded] * (2 if instance[0] in mirrored else 1))
            files = mapping.mapping()
            for dataset_id in ids:
                on = members.get(dataset_id, ())
                word = "" if kind == "point" else " line" if len(on) == 1 else " lines"
                parts.append(VehiclePart(
                    kind, dataset_id, part_label(dataset_id),
                    (f"{len(on)}{word}" if all(on) else f"{sum(on)} of {len(on)}{word}") if on else "",
                    Path(files.get(dataset_id, "")).name or "Choose file…", files.get(dataset_id, ""),
                    2 if all(on) else 1 if any(on) else 0, problems.get((kind, dataset_id), ""),
                ))
        return parts

    def _refresh_vehicle_ui(self):
        """Show the current parts, and the settings of the selected one."""

        if not hasattr(self, "part_pages") or not hasattr(self, "line_mapping"):
            return
        parts = self.vehicle_parts()
        keys = [part.key for part in parts]
        if self._selected_part != REVIEW and self._selected_part not in keys:
            kind = self._selected_part[0]
            self._selected_part = next((key for key in keys if key[0] == kind), keys[0])
        if parts != getattr(self, "_shown_parts", None):
            self._shown_parts = parts
            self._draw_parts_table(parts)
        self.parts_table.blockSignals(True)
        if self._selected_part in keys:
            self.parts_table.selectRow(keys.index(self._selected_part))
        else:
            self.parts_table.clearSelection()
            self.parts_table.setCurrentCell(-1, -1)
        self.parts_table.blockSignals(False)
        self._refresh_part_card(parts)

    def _draw_parts_table(self, parts):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
        from PySide6.QtWidgets import QTableWidgetItem

        table = self.parts_table
        table.blockSignals(True)
        try:
            table.setRowCount(len(parts))
            for row, part in enumerate(parts):
                use = QTableWidgetItem()
                use.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                if part.used is not None:
                    use.setFlags(use.flags() | Qt.ItemIsUserCheckable)
                    use.setCheckState((Qt.Unchecked, Qt.PartiallyChecked, Qt.Checked)[part.used])
                pixmap = QPixmap(24, 24)
                pixmap.fill(Qt.transparent)
                painter = QPainter(pixmap)
                painter.setRenderHint(QPainter.Antialiasing)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(self.part_color(part.kind, part.name)))
                painter.drawEllipse(3, 3, 18, 18)
                painter.end()
                icon = QIcon(pixmap)
                icon.addPixmap(pixmap, QIcon.Selected)  # keep the color on the selected row
                name = QTableWidgetItem(icon, part.label)
                name.setToolTip(part.label if part.name in ("", part.label) else f"dataset_id: {part.name}")
                response = QTableWidgetItem(part.response)
                response.setToolTip(part.source or "Double-click to choose the file.")
                if part.response == "Choose file…":
                    response.setForeground(QColor(TODO))
                left_out = part.used == 0
                status = QTableWidgetItem("" if left_out else "●" if part.problem else "✓")
                status.setForeground(QColor(TODO if part.problem else GOOD))
                status.setToolTip("Left out of this vehicle." if left_out else
                                  part.problem[:1].upper() + part.problem[1:] + "." if part.problem
                                  else "Nothing left to fill in.")
                status.setTextAlignment(Qt.AlignCenter)
                for column, item in enumerate((use, name, QTableWidgetItem(part.placed), response, status)):
                    table.setItem(row, column, item)
        finally:
            table.blockSignals(False)
        # Every part shows when there is room; a small window scrolls the list.
        def height(rows):
            return (table.horizontalHeader().sizeHint().height() + 2 * table.frameWidth() + 2
                    + sum(table.rowHeight(row) for row in range(min(rows, len(parts)))))
        table.setMinimumHeight(height(4))
        table.setMaximumHeight(height(8))

    def show_part(self, kind, name=""):
        """Select one part, or the checks and options, and show its settings."""

        self._selected_part = (kind, name)
        self._refresh_vehicle_ui()

    def pick_part(self, kind, name):
        """Select a part that was clicked in the 3-D view."""

        # The drawing may still hold a part that has just been removed.
        if (kind, name) in [part.key for part in self.vehicle_parts()]:
            self.show_part(kind, name)

    def part_label(self, kind, name):
        """The name that the parts list shows for a part."""

        return next((part.label for part in self._shown_parts if part.key == (kind, name)), name or "Body")

    def _part_row_selected(self):
        row = self.parts_table.currentRow()
        if 0 <= row < len(self._shown_parts):
            self._selected_part = self._shown_parts[row].key
            self._refresh_part_card(self._shown_parts)

    # ---- the selected part -------------------------------------------------

    def _refresh_part_card(self, parts):
        kind, name = self._selected_part
        part = next((part for part in parts if part.key == self._selected_part), None)
        self.part_pages.setCurrentWidget(self._part_scrolls[kind])
        self.part_title.setText("Checks and options" if part is None else part.label)
        self.part_selected.emit(kind, name)
        unlocked = not self.job_is_running() and not self._placement_editors
        self.remove_part_button.setVisible(part is not None and bool(kind != "body" or part.placed))
        self.remove_part_button.setEnabled(unlocked)
        self.add_part_button.setEnabled(unlocked)
        self.add_part_hint.setVisible(len(parts) < 3)
        if kind == "wing":
            wing = self._wing_record(name)
            if wing is not None:
                self.wing_page.set_wing(wing)
        elif kind in ("point", "line"):
            self._refresh_feature_page(kind, name, part, unlocked)

    def _refresh_feature_page(self, kind, name, part, unlocked):
        from .model import response_brief, response_summary
        controls = self.vehicle_feature_controls[kind]
        controls["form"].setVisible(bool(name))
        if not name:
            controls["advanced"].header.setChecked(True)
            return
        mapping = self.point_mapping if kind == "point" else self.line_mapping
        picker = self.point_csv_picker if kind == "point" else self.line_csv_picker
        if not controls["response"].edit.hasFocus() or controls["response"].path() != part.source:
            controls["response"].set_path(part.source)
        summary = response_summary(part.source, base_dir=self.model.values.base_dir) if part.source else ""
        controls["info"].setToolTip(summary)
        controls["info"].setText(
            response_brief(summary) if summary else
            "Choose this feature's installed response minus the clean skin's. "
            + ("It needs VV, HH and cross-pol." if kind == "point" else "It needs TE and TM from a 2-D solve."))
        counted = f"{part.placed} point{'' if part.placed == '1' else 's'}" if kind == "point" else part.placed
        settings = mapping.response_settings().get(name, {})
        instances = self.model.point_instances if kind == "point" else self.model.line_instances
        members = [instance[0] for instance in instances if instance[1] == name]
        images = len(set(members) & set(self.model.mirrored_instance_ids(kind)))
        if images:
            counted += f", {images} of them {'a mirror image' if images == 1 else 'mirror images'}"
        elif settings.get("mirror", False) and members:
            counted += ", the same on both sides already"
        controls["mirror"].blockSignals(True)
        controls["mirror"].setChecked(settings.get("mirror", False))
        controls["mirror"].blockSignals(False)
        controls["mirror"].setEnabled(unlocked)
        source = Path(picker.path())
        managed = source.parent == self._draft_path.parent
        controls["placement"].setText(counted + ("" if managed else f", from {source.name}"))
        controls["placement"].setToolTip(picker.path())
        controls["edit"].setEnabled(unlocked)
        controls["single"].setVisible(len(members) > 1)
        if kind == "point":
            controls["model"].setCurrentIndex(0 if settings.get("one_sided", True) else 1)
        else:
            controls["model"].setText(mapping._model_buttons[name].text())
            controls["model"].setToolTip(mapping._model_buttons[name].toolTip())

    def _mapping_editor(self, kind):
        return self.point_mapping if kind == "point" else self.line_mapping

    def _part_response_chosen(self, kind):
        selected, name = self._selected_part
        path = self.vehicle_feature_controls[kind]["response"].path()
        if selected == kind and name and path != self._mapping_editor(kind).mapping().get(name, ""):
            self._mapping_editor(kind).set_path(name, path)

    def _change_part_settings(self, kind, **changes):
        """Store one setting of the selected points or lines; the others stay."""

        selected, name = self._selected_part
        if selected != kind or not name:
            return
        mapping = self._mapping_editor(kind)
        mapping.set_response_settings(name, {**mapping.response_settings().get(name, {}), **changes})
        if "mirror" in changes:
            self._mark_preview_stale()
            self._schedule_geometry_preview()

    def _edit_part_response_model(self, kind):
        if self._selected_part[0] == kind and self._selected_part[1]:
            self._mapping_editor(kind)._edit_response_settings(self._selected_part[1])
            self._refresh_vehicle_ui()

    def _browse_selected_part(self):
        kind, name = self._selected_part
        if self.job_is_running() or self._placement_editors:
            return
        if kind == "body":
            self.base_picker._browse()
        elif kind == "wing":
            self.wing_page._choose_section_file(0, 0)
        elif name:
            self.vehicle_feature_controls[kind]["response"]._browse()

    def _edit_selected_placements(self, kind):
        selected, dataset_id = self._selected_part
        if self.job_is_running() or self._placement_editors or selected != kind:
            return
        self._edit_placements(kind)
        editor = self._placement_editors.get(kind)
        if editor is not None:
            for row, values in enumerate(editor.rows()):
                if values[1] == dataset_id:
                    editor.table.selectRow(row)
                    editor.table.scrollToItem(editor.table.item(row, 0))
                    break

    def _choose_single_placements(self):
        _kind, name = self._selected_part
        self.show_part(*REVIEW)
        self.feature_selection_section.header.setChecked(True)
        self.spatial_feature_filter.setText(name)
        self._scroll_to(self.spatial_feature_tree)

    def _part_use_changed(self, item):
        from PySide6.QtCore import Qt
        if item.column() != 0:
            return
        part = self._shown_parts[item.row()]
        included = item.checkState() != Qt.Unchecked
        self._shown_parts = None
        if self.job_is_running() or self._placement_editors:
            # Reset the view so an ignored click cannot misrepresent membership.
            self._refresh_vehicle_ui()
            return
        if part.kind == "wing":
            self._wing_record(part.name)["enabled"] = included
        else:
            instances = self.model.point_instances if part.kind == "point" else self.model.line_instances
            for instance in instances:
                if instance[1] == part.name:
                    self.model.set_feature_instance_enabled(part.kind, instance[0], included)
            self._refresh_spatial_feature_tree()
        self._mark_preview_stale()
        self._schedule_geometry_preview()

    def _remove_selected_part(self):
        kind, name = self._selected_part
        try:
            self._ensure_vehicle_editable()
            if kind == "body":
                self.base_picker.set_path("")
                self.surface_picker.set_path("")
                self._surface_path_changed()
                self._base_path_changed()
            elif kind == "wing":
                self.model.values.wings = [w for w in self.model.values.wings if w["name"] != name]
                self._wings_changed()
            elif name:
                self.remove_vehicle_feature(kind, name)
            else:
                self._clear_placement_csv(kind)
        except Exception as exc:
            self._show_error(str(exc))

    # ---- estimating the body -----------------------------------------------

    def _open_body_estimate(self):
        from PySide6.QtWidgets import QDialog
        from .body_estimate import BodyEstimateDialog
        try:
            self._ensure_vehicle_editable()
        except ValueError as exc:
            self._show_error(str(exc))
            return
        dialog = BodyEstimateDialog(
            type(self.surface_picker), parent=self, **self._body_estimate_entries())
        if dialog.exec() == QDialog.Accepted:
            self.start_body_estimate(dialog.settings())

    def _body_estimate_entries(self):
        """What the dialog opens with: an estimate that did not finish, else this vehicle."""

        from .model import format_study_samples
        from .body_estimate import AXES
        chosen = (self.base_picker.path(), self.surface_picker.path())
        before, settings = getattr(self, "_unfinished_estimate", None) or (None, None)
        if before == chosen:
            return dict(
                mesh=settings["mesh"], units=settings["units"], output=settings["output_grim"],
                **{kind: settings[kind] for kind in _ESTIMATE_FILES if kind in settings},
                axes={key: format_study_samples(settings[key]) for key, _label, _name in AXES})
        return dict(
            mesh=chosen[1], axes=self._body_estimate_axes(), **self._body_estimated_with(),
            units=str(self.surface_units.currentData() or self.coordinate_units.currentData() or ""))

    def _body_estimated_with(self):
        """The files that the estimate in use was made with; bare names where none is found."""

        from hashlib import sha256
        from .model import _resolved_user_path, estimate_files
        if not self.base_picker.path():
            return {}
        try:
            body = _resolved_user_path(self.base_picker.path(), base_dir=self.model.values.base_dir)
        except (OSError, ValueError):
            return {}
        used = getattr(self, "_estimated_with", {})
        if used.get("output") != self.base_picker.path():
            used = {}
        folders = body.parent, Path(self.surface_picker.path()).parent

        def found(file, before):
            name, contents = file
            files = [path for path in (Path(before or ""), *(folder / name for folder in folders))
                     if name and path.name == name and path.is_file()]
            # Another vehicle's file may have this name. One that was changed since will do.
            same = [path for path in files if sha256(path.read_bytes()).hexdigest() == contents]
            return str((same + files + [name])[0])

        files = estimate_files(body)
        blocks, before = files.pop("block_coatings"), used.get("block_coatings", {})
        return {**{kind: found(file, used.get(kind)) for kind, file in files.items()},
                "block_coatings": {
                    block: found(file, before.get(block)) for block, file in blocks.items()}}

    def _body_estimate_axes(self):
        """What is entered for this vehicle, else what its body file holds, else a waterline cut."""

        import zipfile
        import numpy as np
        from .model import _resolved_user_path, format_study_samples
        from .body_estimate import AXES
        found = {"azimuths_deg": "0:359:1", "elevations_deg": "0"}
        if self.base_picker.path():
            try:
                source = _resolved_user_path(self.base_picker.path(), base_dir=self.model.values.base_dir)
                with np.load(source, allow_pickle=False) as payload:
                    found = {key: format_study_samples(tuple(np.asarray(payload[name], float)))
                             for key, _label, name in AXES}
            except (OSError, ValueError, KeyError, zipfile.BadZipFile):
                pass
        return {**found, **{key: self.study_fields["study_" + key].text().strip()
                            for key, _label, _name in AXES
                            if self.study_fields["study_" + key].text().strip()}}

    def start_body_estimate(self, settings):
        """Estimate the body in the background; the finished file becomes its response."""

        from PySide6.QtCore import QTimer
        from GRIM_Backend.integrations.ghost import load_ghost_module
        if self.job_is_running():
            # Only a short read of the inputs can have started behind the open dialog.
            QTimer.singleShot(100, lambda: self.start_body_estimate(settings))
            return
        self._unfinished_estimate = (
            (self.base_picker.path(), self.surface_picker.path()), settings)
        flip = self.flip_normals.isChecked()

        def operation(cancel_check, progress_callback):
            result = load_ghost_module("ghost_backend.assembly.mesh_estimate").estimate_body_from_mesh(
                **settings, flip_normals=flip, cancel_check=cancel_check,
                progress_callback=progress_callback)
            return {**result, "settings": settings}

        self._start_operation("estimate", operation, cooperative=True)

    def _body_estimated(self, result):
        """Use the estimate and its mesh as the vehicle's body."""

        settings = result["settings"]
        self._unfinished_estimate = None
        self._estimated_with = {"output": result["output"], **{
            kind: settings[kind] for kind in _ESTIMATE_FILES if kind in settings}}
        self.surface_units.setCurrentIndex(self.surface_units.findData(settings["units"]))
        if self.surface_picker.path() != settings["mesh"]:
            self.surface_picker.set_path(settings["mesh"])
            self._surface_path_changed()
        # The nose is at azimuth 0 by construction, and earlier choices of looks may not fit.
        self.nose_azimuth.clear()
        for control in self.study_fields.values():
            control.clear()
        self.base_picker.set_path(result["output"])
        self._base_path_changed()
        self.show_part("body")
        count = len(result["warnings"])
        self._announce(
            f"Estimated the body and saved {Path(result['output']).name}."
            + (f" {count} thing{'s' if count > 1 else ''} to check, listed under the response file."
               if count else ""))

    # ---- adding parts ------------------------------------------------------

    def _add_body(self):
        self.show_part("body")
        self.base_picker._browse()

    def _import_vehicle_placements(self, kind):
        """Add the points or lines of a CSV, or let it replace the current ones."""

        from PySide6.QtWidgets import QFileDialog, QMessageBox
        if self.job_is_running() or self._placement_editors:
            return
        picker = self.point_csv_picker if kind == "point" else self.line_csv_picker
        path, _ = QFileDialog.getOpenFileName(self, picker.caption, "", picker.file_filter)
        if not path:
            return
        if picker.path():
            question = QMessageBox(self)
            question.setWindowTitle(f"Add {kind}s")
            question.setText(f"This vehicle already has {kind}s from {Path(picker.path()).name}.")
            question.setInformativeText(
                f"Add the {kind}s of {Path(path).name} to them, or use them instead? "
                "Both files must use the vehicle's units.")
            add = question.addButton("Add", QMessageBox.AcceptRole)
            replace = question.addButton("Use instead", QMessageBox.DestructiveRole)
            question.addButton(QMessageBox.Cancel)
            question.exec()
            if question.clickedButton() is add:
                try:
                    self.add_placement_csv(kind, path)
                except Exception as exc:
                    self._show_error(str(exc))
                return
            if question.clickedButton() is not replace:
                return
        self.show_part(kind)
        picker.set_path(path)
        picker.editing_finished.emit()

    def _add_wing(self):
        from PySide6.QtWidgets import QFileDialog
        from .wing_page import GEO_FILTER
        if self.job_is_running() or self._placement_editors:
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Choose the wing's 2-D section file (one per section)", "", GEO_FILTER)
        if paths:
            self.add_wing(paths)
            self._focus_wing_gap()

    def add_wing(self, section_files, name="Wing"):
        """Add a wing with one section per file; return its unique name."""

        from .wing_page import new_section
        self._ensure_vehicle_editable()
        used = {wing["name"].casefold() for wing in self.model.values.wings}
        unique, number = name, 2
        while unique.casefold() in used:
            unique, number = f"{name} {number}", number + 1
        self.model.values.wings = normalize_wings([
            *self.model.values.wings,
            {"name": unique, "sections": [new_section(path) for path in section_files]}])
        self._selected_part = ("wing", unique)
        self._wings_changed()
        return unique

    def _wing_record(self, name):
        return next((wing for wing in self.model.values.wings if wing["name"] == name), None)

    def _wing_edited(self, name, record):
        """Store the record handed back by the wing's page."""

        others = {wing["name"].casefold() for wing in self.model.values.wings if wing["name"] != name}
        if record["name"].casefold() in others:
            self._announce(f"Another wing is already named {record['name']}.")
            record["name"] = name
        self.model.values.wings = [
            record if wing["name"] == name else wing for wing in self.model.values.wings]
        if self._selected_part == ("wing", name):
            self._selected_part = ("wing", record["name"])
        self._wings_changed()

    def _wings_changed(self):
        self._mark_preview_stale()
        self._schedule_geometry_preview()

    def _wing_problems(self):
        """(part key, what to do) for every wing that is in use and incomplete."""

        found = []
        for wing in self.model.active_wings():
            problem = wing_problem(wing, base_dir=self.model.values.base_dir)
            if problem:
                found.append((("wing", wing["name"]), problem))
        return found
